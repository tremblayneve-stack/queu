# -*- coding: utf-8 -*-
# POURQUOI plafonner a UNE position ameliore l esperance ?
# Hypothese : la contrainte ecarte les signaux en GRAPPE (ceux qui arrivent
# pendant qu une position est deja ouverte). Les grappes se forment en
# tendance soutenue -- exactement quand un signal de retour a la moyenne echoue.
# On teste en comparant directement les deux sous-populations.
import sys
sys.path.insert(0, r'C:\MT5_work\queu\tools')
import numpy as np, banc_signaux as B, deux_leviers as L
from datetime import datetime, timezone

d = B.charge(r'C:\MT5_work\bougies_avant\BTCUSD_M5.csv')
atr = B.atr_wilder(d['h'], d['l'], d['c'], 14)
idx = B.signaux(d, atr)['cassure 20 inversee']
tr = L.trades_bruts(d, atr, idx, True)
A = datetime(2024,7,1,tzinfo=timezone.utc); Z = datetime(2026,7,1,tzinfo=timezone.utc)
tr = [x for x in tr if A <= x['t'] < Z]

# Rejoue le plafond de 1 pour savoir QUI aurait ete pris et qui refuse.
pris, grappe, fin_ouverte = [], [], None
for x in tr:
    if fin_ouverte is not None and x['t'] < fin_ouverte:
        grappe.append(x)
    else:
        pris.append(x)
        fin_ouverte = x['fin']

def stat(nom, v):
    n = [x['R'] - x['cout'] for x in v]
    br = [x['R'] for x in v]
    se = np.std(n, ddof=1)/np.sqrt(len(n))
    print('  %-34s %6d  brut %+7.4f  net %+7.4f  IC [%+.4f ; %+.4f]'
          % (nom, len(v), float(np.mean(br)), float(np.mean(n)),
             float(np.mean(n))-1.96*se, float(np.mean(n))+1.96*se))
    return float(np.mean(n))

print('LES SIGNAUX EN GRAPPE SONT-ILS PIRES ? (2024-07 a 2026-07)')
print()
a = stat('pris (aucune position ouverte)', pris)
b = stat('en grappe (position deja ouverte)', grappe)
print()
print('  ecart %+.4f R en faveur des signaux ISOLES' % (a-b))
n1=[x['R']-x['cout'] for x in pris]; n2=[x['R']-x['cout'] for x in grappe]
se=np.sqrt(np.var(n1,ddof=1)/len(n1)+np.var(n2,ddof=1)/len(n2))
t=(a-b)/se
print('  erreur type de l ecart %.4f, t = %+.2f  ->  %s'
      % (se, t, 'ECART REEL' if abs(t)>1.96 else 'pas distinguable de zero'))
print()
print('  -> %s' % ('hypothese CONFIRMEE : la contrainte agit comme un filtre utile.'
                   if t > 1.96 else
                   'hypothese NON confirmee : le gain du plafond vient d autre chose.'))
