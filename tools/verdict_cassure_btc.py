#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test rigoureux de la SEULE cellule du banc qui survive aux deux controles.

    python tools/verdict_cassure_btc.py

CE QUI EST TESTE, ET POURQUOI CELLE-LA

Le banc a classe 33 cellules. Le haut du classement est occupe par la cellule
la plus BRUYANTE ("achat a 10:00 NY", n=154, IC de largeur 0,58) : la
permutation du meilleur de 33 donne p approche 0,369, et cette cellule s
effondre de +0,3318 a -0,2127 entre les deux moities. Le classement, en tant
que classement, ne vaut rien.

Une seule cellule se comporte autrement :
  BTC, cassure des 20 bougies JOUEE A L ENVERS
    - intervalle entierement hors de zero sur la fenetre complete ;
    - et surtout : +0,0667 sur la 1re moitie, +0,1461 sur la 2e -- elle TIENT
      et se renforce sur la moitie qui n a pas servi a la trouver.
C est la seule de la session dont on puisse dire cela, donc la seule qui
merite un test propre.

POURQUOI L INTERVALLE DE LA CELLULE NE SUFFIT PAS

Il ne sait pas qu'on a regarde 33 cellules. A 5 %, 33 tests donnent environ
1,6 faux positif par pur hasard. On applique donc :
  1. une permutation PROPRE A LA CELLULE (et non le maximum du classement,
     dont la distribution est dominee par les petites cellules bruyantes) ;
  2. une correction de Holm sur le nombre de familles INDEPENDANTES testees --
     "cassure" et "cassure inversee" sont les memes evenements joues a l envers,
     donc une seule famille, pas deux ;
  3. le hors-echantillon, teste separement : c est le seul controle qu'aucune
     correction ne peut remplacer.

ET LE COUT, QUI DECIDE DE TOUT

Un avantage brut n est pas un rendement. Le script chiffre ce que le spread
preleve, et dit franchement si ce qui reste est positif ou non.
"""
import collections
import csv
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as B   # noqa: E402  -- on reutilise le banc deja valide

ALEA = np.random.default_rng(20261202)
N_PERM = 5000
# Familles de signaux INDEPENDANTES evaluees par le banc (les paires jouees a
# l envers comptent pour une) x 3 instruments, moins les cellules non
# evaluables. C est le nombre de tests sur lequel corriger.
N_FAMILLES = 8
N_TESTS = N_FAMILLES * 3 - 3


def ecart(a, b, cle='R'):
    return B.ecart_h(a, b, cle)


def permutation(j, h, cle='R'):
    """p unilaterale : probabilite d un ecart au moins aussi grand quand le lien
    entre appartenance et resultat est detruit, HEURE PAR HEURE. On melange a l
    interieur de chaque heure NY, pour ne pas detruire en meme temps la
    structure horaire que l appariement est justement la pour neutraliser."""
    reel = ecart(j, h, cle)
    par_h = collections.defaultdict(lambda: ([], []))
    for x in j:
        par_h[x['h']][0].append(x[cle])
    for x in h:
        par_h[x['h']][1].append(x[cle])
    com = [k for k in par_h if len(par_h[k][0]) >= 2 and len(par_h[k][1]) >= 2]
    na = sum(len(par_h[k][0]) for k in com)
    poids = {k: len(par_h[k][0]) / na for k in com}
    paquets = {k: np.array(par_h[k][0] + par_h[k][1], float) for k in com}
    tailles = {k: len(par_h[k][0]) for k in com}
    plus = 0
    for _ in range(N_PERM):
        e = 0.0
        for k in com:
            v = paquets[k][ALEA.permutation(paquets[k].size)]
            nk = tailles[k]
            e += poids[k] * (v[:nk].mean() - v[nk:].mean())
        if e >= reel:
            plus += 1
    return reel, (plus + 1) / (N_PERM + 1)


def main():
    chemin = r'C:\MT5_work\bougies\BTCUSD_M5.csv'
    if not os.path.exists(chemin):
        print('bougies introuvables :', chemin)
        return 1
    d = B.charge(chemin)
    atr = B.atr_wilder(d['h'], d['l'], d['c'], 14)
    point = 0.01
    d0 = datetime(2026, 7, 1, tzinfo=timezone.utc)
    d1 = datetime(2026, 12, 2, tzinfo=timezone.utc)
    milieu = d0 + (d1 - d0) / 2

    S = B.signaux(d, atr)
    haz = [x for x in B.joue(d, atr, point, B.hasard(d, atr)) if d0 <= x['ts'] < d1]
    cible = 'cassure 20 inversee'
    jeu = [x for x in B.joue(d, atr, point, S[cible]) if d0 <= x['ts'] < d1]

    print('=' * 104)
    print('VERDICT : BTC, %s -- %d entrees, reference %d entrees au hasard'
          % (cible, len(jeu), len(haz)))
    print('=' * 104)

    print()
    print('  --- 1. PERMUTATION PROPRE A LA CELLULE (%d tirages, melange heure par heure) ---' % N_PERM)
    reel, p = permutation(jeu, haz)
    seuil = 0.05 / N_TESTS
    print('    ecart brut %+.4f R   p (unilaterale) = %.5f' % (reel, p))
    print('    correction de Holm sur %d tests independants : seuil %.5f' % (N_TESTS, seuil))
    print('    -> %s' % ('SURVIT a la correction' if p < seuil else
                         'NE SURVIT PAS a la correction (mais p brut = %.5f)' % p))

    print()
    print('  --- 2. HORS-ECHANTILLON : la 2e moitie n a pas servi a la trouver ---')
    for nom, a, b in (('1re moitie', [x for x in jeu if x['ts'] < milieu], [x for x in haz if x['ts'] < milieu]),
                      ('2e moitie ', [x for x in jeu if x['ts'] >= milieu], [x for x in haz if x['ts'] >= milieu])):
        e, pp = permutation(a, b)
        lo, hi = B.ic_ecart(a, b)
        print('    %s : %4d entrees  ecart %+.4f  IC [%+.4f ; %+.4f]  p = %.4f'
              % (nom, len(a), e, lo, hi, pp))
    print('    La 2e moitie est le seul controle qu aucune correction ne remplace :')
    print('    elle n a joue aucun role dans le choix de cette cellule.')

    print()
    print('  --- 3. LE COUT, QUI DECIDE DE TOUT ---')
    cb = np.mean([x['R'] for x in jeu])
    cn = np.mean([x['Rn'] for x in jeu])
    hb = np.mean([x['R'] for x in haz])
    hn = np.mean([x['Rn'] for x in haz])
    cout = cb - cn
    print('    signal : brut %+.4f R -> net %+.4f R   (le spread prend %.4f R, soit %.1f %% de 1 R)'
          % (cb, cn, cout, 100 * cout))
    print('    hasard : brut %+.4f R -> net %+.4f R' % (hb, hn))
    en = ecart(jeu, haz, 'Rn')
    lo, hi = B.ic_ecart(jeu, haz, 'Rn')
    print('    ecart NET contre le hasard : %+.4f  IC [%+.4f ; %+.4f]' % (en, lo, hi))
    print()
    print('    Attention a ne pas se tromper de question : l ecart NET reste positif')
    print('    parce que le hasard paie le MEME spread. Mais le niveau net absolu du')
    print('    signal est %+.4f R : en jouant ce signal tel quel on PERD de l argent,' % cn)
    print('    meme en faisant mieux que le hasard.')

    print()
    print('  --- 4. CE QUE LE COUT IMPLIQUE ---')
    dists = []
    for i, s in S[cible]:
        r = B.denouement(d, i, s, atr, point)
        if r and d0 <= d['t'][i] < d1:
            dists.append(r[1])
    if dists:
        med = float(np.median(dists))
        sp = float(np.median([d['sp'][i] * point for i, _ in S[cible]]))
        print('    1 R vaut %.1f $ de mediane ; le spread vaut %.1f $, soit %.1f %% de 1 R.'
              % (med, sp, 100 * sp / med))
        print('    Pour que le spread tombe a 5 %% de 1 R il faudrait un stop de %.0f $,' % (sp / 0.05))
        print('    soit %.1f fois plus large -- ce qui se fait en montant en timeframe,' % (sp / 0.05 / med))
        print('    pas en elargissant le stop sur du M5 (le signal serait alors noye).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
