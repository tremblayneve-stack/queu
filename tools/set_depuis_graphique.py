#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FABRIQUER UN FICHIER DE REGLAGES A PARTIR DU GRAPHIQUE DE L UTILISATEUR.

Pourquoi. Le criblage de la section 13 a tourne aux valeurs par defaut lues
dans le source (`tools/sets_defaut.py`). C etait une protection contre le
surajustement, mais ca mesure le mauvais objet quand l utilisateur a lui-meme
regle son robot : on juge alors une configuration que personne ne fait tourner.

MT5 enregistre les valeurs des `input` dans le fichier de graphique. Ce script
les en extrait et ecrit un `.set` utilisable par le testeur, donc on mesure
EXACTEMENT ce qui tourne.

CONTROLE DE VERSION, et il est obligatoire. Le graphique peut avoir ete
enregistre avec une version de l EA differente de celle dont on a le source.
Le script compare donc les deux listes de parametres et REFUSE d ecrire si
elles ne concordent pas assez : sans ce controle, on mesurerait une autre
configuration que celle de l utilisateur sans s en apercevoir.
"""
import argparse
import glob
import io
import os
import re
import sys
import time


def lire_texte(p):
    """Lit un fichier MT5 : un .chr est en UTF-16, un .mq5 souvent en UTF-8.

    DEFAUT CORRIGE le 2026-12-03 : l ancienne version lisait d abord en
    UTF-16-LE et ne basculait en UTF-8 que si le resultat contenait beaucoup
    d octets nuls. Or un .mq5 en UTF-8 lu comme de l UTF-16 n en produit
    presque aucun : il passait donc pour du texte valide, et le source
    apparaissait comme n ayant AUCUN parametre -- ce qui faisait refuser la
    comparaison. On regarde maintenant la marque d octets, qui ne ment pas.
    """
    brut = io.open(p, 'rb').read()
    if brut[:3] == b'\xef\xbb\xbf':
        return brut[3:].decode('utf-8', 'replace')
    if brut[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return brut.decode('utf-16', 'replace')
    try:
        return brut.decode('utf-8')
    except UnicodeDecodeError:
        if brut.count(b'\x00') > len(brut) / 4:
            return brut.decode('utf-16-le', 'replace')
        return brut.decode('latin-1', 'replace')


def reglages_du_graphique(p):
    txt = lire_texte(p)
    m = re.search(r'<expert>(.*?)</expert>', txt, re.S)
    if not m:
        return None, {}, None, None
    bloc = m.group(1)
    nm = re.search(r'^name=(.+)$', bloc, re.M)
    nom = nm.group(1).strip() if nm else None
    mi = re.search(r'<inputs>(.*?)</inputs>', bloc, re.S)
    vals = {}
    if mi:
        for ligne in mi.group(1).splitlines():
            ligne = ligne.strip()
            if '=' in ligne and not ligne.startswith('<'):
                k, v = ligne.split('=', 1)
                k = k.strip()
                if k:
                    vals[k] = v.strip()
    sym = re.search(r'^symbol=(.+)$', txt, re.M)
    per = re.search(r'^period=(\d+)$', txt, re.M)
    return nom, vals, (sym.group(1).strip() if sym else None), (per.group(1) if per else None)


def entrees_du_source(p):
    s = lire_texte(p)
    # On ignore les `input group "..."`, qui ne sont pas des parametres.
    return [m.group(1) for m in re.finditer(r'^\s*input\s+(?!group)\w+\s+(\w+)\s*=', s, re.M)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--graphique', required=True, help='chemin du .chr')
    ap.add_argument('--source', required=True, help='chemin du .mq5 a confronter')
    ap.add_argument('--sortie', required=True, help='.set a ecrire')
    ap.add_argument('--tolerance', type=float, default=0.90,
                    help='part minimale des parametres du source retrouves dans le graphique')
    a = ap.parse_args()

    for p in (a.graphique, a.source):
        if not os.path.exists(p):
            print('ABANDON : fichier absent : %s' % p)
            return 1

    nom, vals, sym, per = reglages_du_graphique(a.graphique)
    if not nom:
        print('ABANDON : aucun EA attache dans %s' % a.graphique)
        return 1
    src = entrees_du_source(a.source)

    print('REGLAGES EXTRAITS DU GRAPHIQUE DE L UTILISATEUR')
    print('=' * 100)
    print('  graphique : %s' % a.graphique)
    print('              enregistre le %s'
          % time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(a.graphique))))
    print('  EA        : %s   symbole %s   periode %s' % (nom, sym, per))
    print('  source    : %s  (%d parametres declares)' % (a.source, len(src)))
    print('  graphique : %d valeurs enregistrees' % len(vals))

    # Un `input group` apparait comme une cle vide ou un libelle : on les ecarte.
    vrais = dict((k, v) for k, v in vals.items() if re.match(r'^\w+$', k) and v != '')
    manquants = [k for k in src if k not in vrais]
    inconnus = [k for k in sorted(vrais) if k not in src]
    retrouves = len(src) - len(manquants)
    part = (float(retrouves) / len(src)) if src else 0.0

    print()
    print('  CONTROLE DE VERSION')
    print('    parametres du source retrouves dans le graphique : %d sur %d  (%.0f %%)'
          % (retrouves, len(src), 100 * part))
    if manquants:
        print('    absents du graphique  : %s' % ', '.join(manquants[:10]))
    if inconnus:
        print('    inconnus du source    : %s' % ', '.join(inconnus[:10]))
    if part < a.tolerance:
        print()
        print('  REFUSE : les deux listes ne concordent pas assez (%.0f %% < %.0f %%).'
              % (100 * part, 100 * a.tolerance))
        print('  Le graphique a ete enregistre avec une AUTRE version de l EA que ce')
        print('  source. Mesurer ainsi donnerait une configuration qui n est pas celle')
        print('  de l utilisateur. Rien n a ete ecrit.')
        return 1
    print('    => les deux versions concordent. On peut mesurer.')

    lignes = []
    for k in src:                       # l ordre du source, pour la lisibilite
        if k in vrais:
            lignes.append('%s=%s' % (k, vrais[k]))
    io.open(a.sortie, 'w', encoding='ascii', errors='replace',
            newline='\r\n').write('\n'.join(lignes) + '\n')
    print()
    print('  ECRIT %s  (%d reglages)' % (a.sortie, len(lignes)))
    print('  Ce fichier contient les reglages REELS de l utilisateur, pas les defauts.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
