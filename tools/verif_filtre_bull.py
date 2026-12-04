# -*- coding: utf-8 -*-
import sys, numpy as np
from datetime import datetime, timezone
sys.path.insert(0, r'C:\MT5_work\queu\tools')
import banc_signaux as bs, banc_tf_sorties as bt

def ema(x, n):
    a = 2.0/(n+1.0); out = np.full(len(x), np.nan)
    if len(x) < n: return out
    out[n-1] = x[:n].mean()
    for i in range(n, len(x)): out[i] = x[i]*a + out[i-1]*(1-a)
    return out

def adx(h, l, c, n=14):
    up = np.zeros(len(c)); dn = np.zeros(len(c))
    dh = np.diff(h, prepend=h[0]); dl = -np.diff(l, prepend=l[0])
    up[1:] = np.where((dh[1:] > dl[1:]) & (dh[1:] > 0), dh[1:], 0.0)
    dn[1:] = np.where((dl[1:] > dh[1:]) & (dl[1:] > 0), dl[1:], 0.0)
    tr = np.empty(len(c)); tr[0] = h[0]-l[0]
    tr[1:] = np.maximum(h[1:]-l[1:], np.maximum(np.abs(h[1:]-c[:-1]), np.abs(l[1:]-c[:-1])))
    def wil(v):
        o = np.full(len(v), np.nan)
        if len(v) <= n: return o
        o[n] = v[1:n+1].sum()
        for i in range(n+1, len(v)): o[i] = o[i-1] - o[i-1]/n + v[i]
        return o
    atr, pu, pd = wil(tr), wil(up), wil(dn)
    with np.errstate(invalid='ignore', divide='ignore'):
        pdi = 100.0*pu/atr; ndi = 100.0*pd/atr
        dx = 100.0*np.abs(pdi-ndi)/(pdi+ndi)
    out = np.full(len(c), np.nan)
    k = np.flatnonzero(np.isfinite(dx))
    if len(k) > n:
        s = k[0]+n
        if s < len(c):
            out[s] = np.nanmean(dx[k[0]:s+1])
            for i in range(s+1, len(c)): out[i] = (out[i-1]*(n-1)+dx[i])/n
    return out

m5 = bs.charge(r'C:\MT5_work\bougies\BTCUSD_M5.csv')
h1 = bt.agrege(m5, 12)
e200 = ema(h1['c'], 200); a = adx(h1['h'], h1['l'], h1['c'], 14)
d0 = datetime(2026, 8, 1, tzinfo=timezone.utc); d1 = datetime(2026, 12, 1, tzinfo=timezone.utc)
m = np.array([d0 <= t < d1 for t in h1['t']])
ok = m & np.isfinite(e200) & np.isfinite(a)
c1 = h1['c'] > e200
c2 = a >= 20.0
print('BullScalp_BTC_v21 -- filtre bull sur H1, fenetre du criblage')
print('  barres H1 dans la fenetre          : %d' % m.sum())
print('  dont indicateurs disponibles       : %d' % ok.sum())
print('  cloture > EMA200(H1)               : %d  (%.1f %%)' % ((ok & c1).sum(), 100.*(ok & c1).sum()/ok.sum()))
print('  ADX(14) H1 >= 20                   : %d  (%.1f %%)' % ((ok & c2).sum(), 100.*(ok & c2).sum()/ok.sum()))
print('  LES DEUX (marche declare bull)     : %d  (%.1f %%)' % ((ok & c1 & c2).sum(), 100.*(ok & c1 & c2).sum()/ok.sum()))
h = [t for t, v in zip(h1['t'], ok & c1 & c2) if v]
if h: print('  premiere / derniere heure ouverte  : %s -> %s' % (h[0], h[-1]))
