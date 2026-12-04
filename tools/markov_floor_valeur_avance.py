#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QUE VAUT UNE AVANCE DE N SECONDES SUR UNE FENETRE DE CINQ MINUTES ?

Le relevé du carnet en direct (521 points, `markov_floor_carnet.py`) mesure que
le carnet Polymarket suit le spot BTC avec un retard d environ **2 secondes** :
correlation 0,2447 a 2 s contre 0,1031 a 0 s, soit un ecart de 0,14 pour une
erreur type de 0,044 -- donc 3,2 ecarts-types, significatif.

Il existe donc bien une avance de latence a prendre. La question devient :
**2 secondes, ca vaut combien ?**

Ce fichier repond en mesurant, pour plusieurs avances, le taux de bonnes
reponses qu on obtient en pariant simplement dans le sens du mouvement deja
connu. 50 % = aucune information. C est la borne SUPERIEURE de ce qu une avance
peut rapporter, puisqu un vrai modele ne fera pas mieux que de connaitre le
debut du mouvement.

Et on le confronte au coût : avec un ecart de carnet de 1 cent sur un jeton a
50 cents, il faut gagner **au moins 51 % du temps** pour seulement rentrer dans
ses frais, avant les frais de 0,05 x p x (1-p).
"""
import csv
import io
import os
import sys

import numpy as np

SEC = r'C:\MT5_work\queu\resultats\btc_1s.csv'
AVANCES = (1, 2, 3, 5, 10, 20, 30, 60)


def main():
    if not os.path.exists(SEC):
        print('ABANDON : %s absent.' % SEC)
        return 1
    ts, px = [], []
    with io.open(SEC, encoding='utf-8') as f:
        rd = csv.reader(f)
        next(rd, None)
        for r in rd:
            if r:
                ts.append(int(r[0]))
                px.append(float(r[1]))
    ts = np.array(ts, dtype=np.int64)
    px = np.array(px, dtype=float)

    base = ts[0] // 300 * 300
    debuts = np.arange(base, ts[-1] - 300, 300, dtype=np.int64)
    i0 = np.searchsorted(ts, debuts)
    i300 = np.searchsorted(ts, debuts + 300)
    ok = (i0 < len(ts)) & (i300 < len(ts))
    ok &= np.abs(ts[np.clip(i0, 0, len(ts) - 1)] - debuts) <= 5
    ok &= np.abs(ts[np.clip(i300, 0, len(ts) - 1)] - (debuts + 300)) <= 5
    deb = debuts[ok]
    p0 = px[i0[ok]]
    p300 = px[i300[ok]]
    vrai = (p300 - p0) >= 0
    n = len(deb)

    print('CE QUE VAUT UNE AVANCE, SUR %d FENETRES DE CINQ MINUTES' % n)
    print('=' * 96)
    print('  Taux de bonnes reponses en pariant dans le sens du mouvement deja connu.')
    print('  C est la borne SUPERIEURE de ce qu une avance peut rapporter.')
    print()
    print('  %8s %14s %12s %14s %s'
          % ('avance', 'bonnes rep.', 'erreur type', 'au-dessus de', 'verdict'))
    print('  %8s %14s %12s %14s' % ('', '', '', '50 % de'))
    seuil = 51.0        # il faut depasser cela juste pour payer 1 cent d ecart
    for a in AVANCES:
        ia = np.searchsorted(ts, deb + a)
        bon = (ia < len(ts)) & (np.abs(ts[np.clip(ia, 0, len(ts) - 1)] - (deb + a)) <= 2)
        if bon.sum() < 1000:
            print('  %8d s  effectif insuffisant' % a)
            continue
        pa = px[ia[bon]]
        pari = (pa - p0[bon]) >= 0
        v = vrai[bon]
        taux = 100.0 * float((pari == v).mean())
        m = int(bon.sum())
        se = 100.0 * (taux / 100.0 * (1 - taux / 100.0) / m) ** 0.5
        ecarts = (taux - 50.0) / se
        verdict = 'PAYE l ecart de 1 c' if taux > seuil else 'ne paye PAS 1 c d ecart'
        print('  %8d s %12.2f %% %11.2f %12.1f et  %s' % (a, taux, se, ecarts, verdict))

    print()
    print('  LE SEUIL. Sur un jeton a 0,50 $, un ecart de carnet de 1 cent coûte')
    print('  0,5 cent par aller-retour, soit 1 %% de la mise. Il faut donc gagner plus')
    print('  de 51 %% du temps pour seulement rentrer dans ses frais -- avant les frais')
    print('  officiels de 0,05 x p x (1-p), soit 1,25 cent de plus a p = 0,50.')
    print('  En tout, le point mort est vers 53,5 %%.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
