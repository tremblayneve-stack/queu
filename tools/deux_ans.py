# -*- coding: utf-8 -*-
# LE CHIFFRE QUI TRANCHE : les deux moities bout a bout, au meilleur reglage.
# Une configuration qui perd 12,56 % une annee et gagne 6,43 % la suivante n est
# pas une strategie, c est une piece lancee deux fois.
import sys
sys.path.insert(0, r'C:\MT5_work\queu\tools')
import numpy as np, banc_signaux as B, deux_leviers as L
from datetime import datetime, timezone

d = B.charge(r'C:\MT5_work\bougies_avant\BTCUSD_M5.csv')
atr = B.atr_wilder(d['h'], d['l'], d['c'], 14)
idx = B.signaux(d, atr)['cassure 20 inversee']
tr = L.trades_bruts(d, atr, idx, True)

AN1 = (datetime(2024,7,1,tzinfo=timezone.utc), datetime(2025,7,1,tzinfo=timezone.utc))
AN2 = (datetime(2025,7,1,tzinfo=timezone.utc), datetime(2026,7,1,tzinfo=timezone.utc))
TOUT = (AN1[0], AN2[1])
VIEUX = (datetime(2023,1,2,tzinfo=timezone.utc), AN1[0])

print('MEILLEUR REGLAGE (1 position, avec objectif, stop 4 ATR), par periode')
print()
print('%-28s %8s %12s %12s %10s' % ('periode','trades','esperance','rendement','drawdown'))
for nom, (a,b) in (('2023-01 a 2024-07 (ancien)',VIEUX),
                   ('2024-07 a 2025-07',AN1),
                   ('2025-07 a 2026-07',AN2),
                   ('LES DEUX ANNEES BOUT A BOUT',TOUT)):
    s = L.simule(tr, 1, a, b)
    print('%-28s %8d %+12.4f %+11.2f %% %9.2f %%'
          % (nom, s['pris'], s['esperance'], s['rendement'], s['dd']))
print()
s1 = L.simule(tr,1,*AN1); s2 = L.simule(tr,1,*AN2)
print('Signe du rendement : annee 1 %s, annee 2 %s.'
      % ('negatif' if s1['rendement']<0 else 'positif',
         'negatif' if s2['rendement']<0 else 'positif'))
print('Une annee sur deux. C est ce que donne une piece, pas un avantage.')
