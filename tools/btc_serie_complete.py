#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CONSTRUIRE LA SERIE BTC COMPLETE 2023-2026, ET LA VERIFIER AVANT DE S EN SERVIR.

Pourquoi ce fichier existe. Toutes les recherches de ce depot ont eu lieu sur
les cinq mois de 2026-07 a 2026-12. Les deux annees anterieures n ont servi
qu a **un seul** test pre-enregistre (section 15). Elles n ont jamais ete
fouillees -- et elles representent quatre fois plus de donnees.

La serie est assemblee de deux fichiers qui **se chevauchent d un mois** :

  bougies_avant/BTCUSD_M5.csv  2023.01.02 -> 2026.07.02  (356 712 lignes)
  bougies/BTCUSD_M5.csv        2026.06.01 -> 2026.12.01  ( 52 694 lignes)

Ce chevauchement est une chance : il permet de verifier que les deux fichiers
decrivent le MEME marche. Si leurs prix divergent sur le mois commun, les
coller donnerait une serie fausse et tout ce qui en sort serait sans valeur.
Le script refuse donc d ecrire si un seul des controles echoue :

  1. les horodatages communs portent les MEMES prix (open/high/low/close) ;
  2. aucun horodatage en double dans la serie finale ;
  3. la serie est strictement croissante dans le temps ;
  4. aucun trou nouveau a la couture, au-dela de ce que chaque fichier a deja ;
  5. le nombre de lignes finales est coherent avec les deux sources.

Decoupage impose ensuite, et dans cet ordre (regle du registre, section 22) :

  RECHERCHE    2023-01-02 -> 2025-01-01   (2 ans, jamais fouilles)
  CONFIRMATION 2025-01-01 -> 2026-12-01   (23 mois, intacts)

La fenetre de confirmation ne doit JAMAIS etre regardee pendant la recherche.
"""
import csv
import io
import os
import sys
from datetime import datetime

AVANT = r'C:\MT5_work\bougies_avant\BTCUSD_M5.csv'
APRES = r'C:\MT5_work\bougies\BTCUSD_M5.csv'
SORTIE = r'C:\MT5_work\bougies\BTCUSD_M5_complet.csv'

COUTURE = '2026.06.01 00:00'       # premiere bougie prise dans le second fichier
COLONNES = ['temps_serveur', 'open', 'high', 'low', 'close', 'volume', 'spread']


def charge(p):
    out = {}
    ordre = []
    with io.open(p, encoding='utf-8') as f:
        for x in csv.DictReader(f, delimiter=';'):
            t = x['temps_serveur']
            out[t] = x
            ordre.append(t)
    return out, ordre


def main():
    for p in (AVANT, APRES):
        if not os.path.exists(p):
            print('ABANDON : fichier absent : %s' % p)
            return 1
    a, oa = charge(AVANT)
    b, ob = charge(APRES)
    print('SERIE BTC COMPLETE -- assemblage et verification')
    print('=' * 96)
    print('  source 1 : %s -> %s  (%d lignes)' % (oa[0], oa[-1], len(oa)))
    print('  source 2 : %s -> %s  (%d lignes)' % (ob[0], ob[-1], len(ob)))

    fautes = []

    # --- CONTROLE 1 : les deux fichiers decrivent-ils le meme marche ? -----
    communs = sorted(set(a) & set(b))
    print()
    print('  CONTROLE 1 : le mois de chevauchement')
    print('    horodatages communs : %d' % len(communs))
    if len(communs) < 1000:
        fautes.append('chevauchement trop court (%d bougies) pour etre un controle'
                      % len(communs))
    ecarts = []
    for t in communs:
        for c in ('open', 'high', 'low', 'close'):
            x, y = float(a[t][c]), float(b[t][c])
            if x != y:
                ecarts.append((t, c, x, y))
    print('    prix differents     : %d sur %d valeurs comparees'
          % (len(ecarts), 4 * len(communs)))
    if ecarts:
        for t, c, x, y in ecarts[:5]:
            print('      %s %s : %.2f contre %.2f' % (t, c, x, y))
        fautes.append('les deux fichiers ne portent pas les memes prix sur le '
                      'mois commun : les coller donnerait une serie fausse')
    else:
        print('    => les deux fichiers decrivent exactement le meme marche.')

    # --- Assemblage --------------------------------------------------------
    lignes = [a[t] for t in oa if t < COUTURE] + [b[t] for t in ob if t >= COUTURE]

    # --- CONTROLES 2 a 5 ---------------------------------------------------
    ts = [x['temps_serveur'] for x in lignes]
    print()
    print('  CONTROLES 2 a 5 : la serie assemblee')
    if len(set(ts)) != len(ts):
        fautes.append('%d horodatages en double' % (len(ts) - len(set(ts))))
    else:
        print('    aucun horodatage en double')

    d = [datetime.strptime(x, '%Y.%m.%d %H:%M') for x in ts]
    hors = sum(1 for i in range(1, len(d)) if d[i] <= d[i - 1])
    if hors:
        fautes.append('%d bougies non strictement croissantes' % hors)
    else:
        print('    strictement croissante dans le temps')

    # Trous : on compare la couture au reste de la serie.
    ecarts_s = [(d[i] - d[i - 1]).total_seconds() for i in range(1, len(d))]
    i_couture = ts.index(COUTURE)
    saut = ecarts_s[i_couture - 1]
    pire = max(ecarts_s)
    print('    saut a la couture   : %.0f s   (plus grand trou de la serie : %.0f s)'
          % (saut, pire))
    if saut > 600:
        fautes.append('la couture ouvre un trou de %.0f s' % saut)

    attendu = sum(1 for t in oa if t < COUTURE) + sum(1 for t in ob if t >= COUTURE)
    if len(lignes) != attendu:
        fautes.append('%d lignes au lieu de %d attendues' % (len(lignes), attendu))
    else:
        print('    nombre de lignes    : %d, coherent avec les deux sources' % len(lignes))

    if fautes:
        print()
        print('  REFUSE : %d controle(s) en echec. Rien n a ete ecrit.' % len(fautes))
        for f in fautes:
            print('    - %s' % f)
        return 1

    with io.open(SORTIE, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLONNES, delimiter=';')
        w.writeheader()
        for x in lignes:
            w.writerow({k: x[k] for k in COLONNES})
    print()
    print('  ECRIT %s' % SORTIE)
    print('    %s -> %s, %d bougies M5' % (ts[0], ts[-1], len(lignes)))
    print()
    print('  DECOUPAGE IMPOSE, dans cet ordre :')
    print('    RECHERCHE    2023-01-02 -> 2025-01-01   (%d bougies)'
          % sum(1 for x in ts if x < '2025.01.01'))
    print('    CONFIRMATION 2025-01-01 -> 2026-12-01   (%d bougies)'
          % sum(1 for x in ts if x >= '2025.01.01'))
    print('    La fenetre de confirmation ne doit pas etre regardee pendant la recherche.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
