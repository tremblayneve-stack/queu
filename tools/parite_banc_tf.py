#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PARITE : la cellule M5 / TP 2,2R / 24 bougies du nouveau banc doit rendre
EXACTEMENT les memes resultats que le banc M5 deja valide.

Les deux codes sont independants : l un parcourt les bougies de la serie
testee, l autre parcourt les bougies M5 sous-jacentes avec un pre-calcul
d horizons et huit sorties en parallele. A M5 les deux doivent coincider au
trade pres. Si ce n est pas le cas, le nouveau banc contient une erreur et
AUCUN de ses chiffres sur les autres unites de temps ne veut rien dire.

C est le seul moyen de verifier la nouvelle machinerie contre quelque chose de
connu : sur M15 et au-dessus, il n y a aucune reference a laquelle se comparer.
"""
import os
import sys
from datetime import timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs
import banc_tf_sorties as bt

K_REF = 0          # index de la sortie 'TP 2,2R / 24b' dans bt.SORTIES

def main():
    assert bt.SORTIES[K_REF]['nom'] == 'TP 2,2R / 24b', bt.SORTIES[K_REF]['nom']
    assert bt.SORTIES[K_REF]['tp'] == bs.TP_RR and bt.SORTIES[K_REF]['bars'] == bs.BARRES_MAX
    total = ecarts = 0
    pire = 0.0
    for nom, fich in [('NAS100', 'NAS100_s_M5.csv'), ('BTC', 'BTCUSD_M5.csv'),
                      ('GOLD', 'XAUUSD_s_M5.csv')]:
        chemin = os.path.join(r'C:\MT5_work\bougies', fich)
        if not os.path.exists(chemin):
            print('%s introuvable' % chemin); return 2
        m5 = bs.charge(chemin)
        atr = bs.atr_wilder(m5['h'], m5['l'], m5['c'], 14)
        agg = bt.agrege(m5, 1)
        hz = bt.horizons(agg, len(m5['c']))
        S = bs.signaux(m5, atr)
        S['__hasard__'] = bs.hasard(m5, atr)
        for sig, idx in sorted(S.items()):
            vieux = bs.joue(m5, atr, bt.POINT, idx)
            neuf = bt.joue(agg, m5, atr, idx, hz)[K_REF]
            if len(vieux) != len(neuf):
                print('  %-8s %-34s EFFECTIFS DIFFERENTS : %d vs %d'
                      % (nom, sig, len(vieux), len(neuf)))
                ecarts += 1
                continue
            v = np.array([x['R'] for x in vieux])
            n = np.array([x[2] for x in neuf])
            vn = np.array([x['Rn'] for x in vieux])
            nn = np.array([x[3] for x in neuf])
            d = np.abs(v - n).max() if v.size else 0.0
            dn = np.abs(vn - nn).max() if v.size else 0.0
            pire = max(pire, d, dn)
            total += 1
            if max(d, dn) > 1e-9:
                ecarts += 1
                print('  %-8s %-34s %6d trades  ECART MAX brut %.2e net %.2e'
                      % (nom, sig, len(v), d, dn))
    print()
    print('%d populations comparees, %d avec un ecart. Ecart maximal : %.3e'
          % (total, ecarts, pire))
    if ecarts == 0:
        print('PARITE EXACTE : le nouveau banc reproduit le banc M5 au trade pres.')
        return 0
    print('PARITE ROMPUE : ne pas se servir des chiffres du nouveau banc.')
    return 1


if __name__ == '__main__':
    sys.exit(main())
