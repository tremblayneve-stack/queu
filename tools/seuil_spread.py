# -*- coding: utf-8 -*-
# LE CHIFFRE ACTIONNABLE : quel spread faudrait-il pour que le net passe a zero ?
# net = brut_absolu - cout.  cout = spread / 1R.  Donc il faut
#   spread_cible = spread_actuel * brut_absolu / cout_actuel
# Calcule sur la moitie de CONFIRMATION, la seule qui n a servi a rien choisir.
import sys, os
sys.path.insert(0, r'C:\MT5_work\queu\tools')
import numpy as np, banc_signaux as B, cassure_btc_cout as C
from datetime import datetime, timezone

MID = datetime(2025,7,1,tzinfo=timezone.utc); FIN = datetime(2026,7,1,tzinfo=timezone.utc)
base = B.charge(r'C:\MT5_work\bougies_avant\BTCUSD_M5.csv')
atr = B.atr_wilder(base['h'], base['l'], base['c'], 14)
S = B.signaux(base, atr); idx = S['cassure 20 inversee']

def joue(smin, smax):
    v1, v2 = B.SL_MIN, B.SL_MAX
    B.SL_MIN, B.SL_MAX = smin, smax
    try:
        return [x for x in B.joue(base, atr, 0.01, idx) if MID <= x['ts'] < FIN]
    finally:
        B.SL_MIN, B.SL_MAX = v1, v2

print('MOITIE DE CONFIRMATION (2025-07 a 2026-07), spread moyen paye : 16,9 $')
print()
print('%-14s %6s %10s %9s %9s %12s %14s' % ('stop min','n','brut abs','cout R','net','1 R median','spread cible'))
for smin in (1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0):
    j = joue(smin, max(2.5, smin*2.5))
    if len(j) < 100: continue
    brut = float(np.mean([x['R'] for x in j]))
    cout = float(np.mean([x['R']-x['Rn'] for x in j]))
    net  = brut - cout
    # 1 R median en dollars : le spread moyen divise par la fraction moyenne
    r_med = 16.9/cout if cout > 0 else float('nan')
    cible = 16.9 * brut / cout if cout > 0 else float('nan')
    marque = '  <-- deja atteint' if brut >= cout else ''
    print('%-14s %6d %+10.4f %9.4f %+9.4f %12.0f $ %12.1f $%s'
          % ('>= %.1f ATR' % smin, len(j), brut, cout, net, r_med, cible, marque))
print()
print('Lecture : "spread cible" est le spread qui annulerait exactement la perte,')
print('a avantage brut inchange. Au-dessus de 16,9 $ cela veut dire que la')
print('configuration serait DEJA rentable -- en dessous, il manque la difference.')
