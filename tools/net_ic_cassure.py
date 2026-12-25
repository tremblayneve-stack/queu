# -*- coding: utf-8 -*-
# L IC du NET ABSOLU : le seul chiffre qui dise "gagne-t-on de l argent".
# L IC de l ECART dit seulement "fait-on mieux que le hasard", ce qui n est
# pas la meme question quand les deux perdent.
import sys, os
sys.path.insert(0, r'C:\MT5_work\queu\tools')
import numpy as np, banc_signaux as B
from datetime import datetime, timezone
import cassure_btc_cout as C

ALEA = np.random.default_rng(20261202)
NB = 40000
base = B.charge(r'C:\MT5_work\bougies\BTCUSD_M5.csv')

def ic(v):
    a = np.asarray(v, float)
    m = a[ALEA.integers(0, a.size, (NB, a.size))].mean(axis=1)
    return float(np.quantile(m, .025)), float(np.quantile(m, .975))

print('%-24s %6s %22s %26s %22s' % ('configuration','n','NET absolu','IC 95 % du net','2e moitie nette'))
for nom, agg, filt in (('M5 sans filtre',1,False), ('M5 avec filtre',1,True),
                       ('M15 sans filtre',3,False), ('M15 avec filtre',3,True),
                       ('M30 avec filtre',6,True), ('H1 avec filtre',12,True)):
    d = base if agg == 1 else C.agrege(base, agg)
    jeu, haz = C.cellule(d, filt)
    if len(jeu) < 60: continue
    v = [x['Rn'] for x in jeu]
    lo, hi = ic(v)
    v2 = [x['Rn'] for x in jeu if x['ts'] >= C.MILIEU]
    l2, h2 = ic(v2) if len(v2) >= 40 else (float('nan'), float('nan'))
    verdict = 'GAGNE' if lo > 0 else ('PERD' if hi < 0 else 'indistinguable de zero')
    print('%-24s %6d %+22.4f   [%+.4f ; %+.4f]   %+7.4f [%+.4f ; %+.4f]  %s'
          % (nom, len(jeu), float(np.mean(v)), lo, hi,
             float(np.mean(v2)) if v2 else float('nan'), l2, h2, verdict))
