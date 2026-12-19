# -*- coding: utf-8 -*-
"""Reproduction exacte de BlackCrows_WhiteSoldiers_RSI sur XAUUSD.s M15."""
import sys, numpy as np
from datetime import datetime, timezone
sys.path.insert(0, r'C:\MT5_work\queu\tools')
import banc_signaux as bs, banc_tf_sorties as bt

m5 = bs.charge(r'C:\MT5_work\bougies\XAUUSD_s_M5.csv')
g = bt.agrege(m5, 3)                      # M15
o, h, l, c, t = g['o'], g['h'], g['l'], g['c'], g['t']
rsi = bs.rsi_wilder(c, 37)                # InpPeriodRSI = 37
mid = (h + l) / 2.0
corps = np.abs(o - c)
n = len(c)
# AvgBody(1) a la barre courante i : moyenne des 12 corps des barres i-1 .. i-12
avg = np.full(n, np.nan)
for i in range(13, n):
    avg[i] = corps[i - 12:i].mean()

d0 = datetime(2026, 8, 1, tzinfo=timezone.utc); d1 = datetime(2026, 12, 1, tzinfo=timezone.utc)
nb = cor = sol = cnf_s = cnf_b = 0
for i in range(13, n):
    if not (d0 <= t[i] < d1) or not np.isfinite(avg[i]) or not np.isfinite(rsi[i - 1]):
        continue
    nb += 1
    a = avg[i]
    b3, b2, b1 = i - 3, i - 2, i - 1       # Open(3),Open(2),Open(1)
    noir = ((o[b3] - c[b3] > a) and (o[b2] - c[b2] > a) and (o[b1] - c[b1] > a)
            and mid[b2] < mid[b3] and mid[b1] < mid[b2])
    blanc = ((c[b3] - o[b3] > a) and (c[b2] - o[b2] > a) and (c[b1] - o[b1] > a)
             and mid[b2] > mid[b3] and mid[b1] > mid[b2])
    r = rsi[b1]
    if noir:
        cor += 1
        if r > 60: cnf_s += 1
    elif blanc:
        sol += 1
        if r < 40: cnf_b += 1

print('BlackCrows_WhiteSoldiers_RSI -- XAUUSD.s M15, fenetre du criblage')
print('  barres examinees                       : %d' % nb)
print('  « 3 corbeaux noirs » detectes          : %d' % cor)
print('  « 3 soldats blancs » detectes          : %d' % sol)
print('  -> corbeaux CONFIRMES (RSI 37 > 60)    : %d' % cnf_s)
print('  -> soldats  CONFIRMES (RSI 37 < 40)    : %d' % cnf_b)
print('  TOTAL de signaux armes                 : %d' % (cnf_s + cnf_b))
print()
print('  Les deux conditions se contredisent : trois grandes bougies noires')
print('  consecutives FONT baisser le RSI, et le robot exige RSI > 60 pour')
print('  vendre. Trois grandes bougies blanches le font monter, et il exige')
print('  RSI < 40 pour acheter.')
m = np.array([d0 <= x < d1 for x in t]) & np.isfinite(rsi)
print('  RSI(37) le jour d un motif noir  : voir ci-dessus ; RSI(37) global sur la')
print('  fenetre : median %.1f, 5e %.1f, 95e %.1f' % (np.median(rsi[m]), np.percentile(rsi[m],5), np.percentile(rsi[m],95)))
