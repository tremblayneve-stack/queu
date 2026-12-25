import sys as _s; _s.path.insert(0, r"C:\MT5_work\queu\tools")
from sommet import sommet_solde
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lit les 12 passes du seuil, sur la TENUE et le SOMMET ensemble."""
import glob, html, os, re, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def champs(p):
    t = open(p, encoding='utf-16', errors='replace').read()
    t = re.sub(r'<[^>]+>', '\t', t)
    t = html.unescape(t)
    cl = [c.strip() for c in t.split('\t')]
    d = {}
    for i, c in enumerate(cl):
        if c.endswith(':') and i + 1 < len(cl):
            for j in range(i + 1, min(i + 4, len(cl))):
                if cl[j]:
                    d[c.rstrip(':')] = cl[j]
                    break
    return d

def pct(s):
    """le pourcentage entre parentheses, pas les dollars devant"""
    if not s: return None
    m = re.search(r'\(([\d.]+)%\)', s)
    return float(m.group(1)) if m else None

def nb(s):
    if not s: return None
    m = re.search(r'-?[\d\s\u00a0]+\.?\d*', s.replace(',', ''))
    if not m: return None
    try: return float(m.group(0).replace(' ', '').replace('\u00a0', ''))
    except ValueError: return None

# bougies M5 de chaque fenetre, pour savoir si la tenue est BORNEE PAR LE BAS
PLEIN = {'2025': None, '2026': None}
CELL = ('s00_temoin', 's40', 's50', 's60')
LIB  = {'s00_temoin': 'temoin (aucun biais)', 's40': 'seuil 40 %',
        's50': 'seuil 50 %  <- candidat', 's60': 'seuil 60 %'}

R = {}
for d in sorted(glob.glob(r'C:\MT5_work\resultats\pseuil\f*')):
    rap = os.path.join(d, 'CANAL_SCALP_GRID_V2G.htm')
    if not os.path.isfile(rap): continue
    nom = os.path.basename(d)
    fen, cel = nom[1:9], nom[10:]
    c = champs(rap)
    bars  = nb(c.get('Bars'))
    net   = nb(c.get('Total Net Profit'))
    pf    = nb(c.get('Profit Factor'))
    tr    = nb(c.get('Total Trades'))
    # ATTENTION : le champ vaut « 12 312.75 (98.91%) ». nb() prend le PREMIER
    # nombre, donc les dollars. Le pourcentage, lui, est ce qui dit la ruine.
    ddb   = pct(c.get('Balance Drawdown Maximal'))
    dde   = nb(c.get('Equity Drawdown Maximal'))
    jours = (bars or 0) * 5.0 / 1440.0
    sommet = sommet_solde(10000.0, net, nb(c.get("Balance Drawdown Maximal")), ddb)
    R[(fen, cel)] = dict(jours=jours, bars=bars, net=net, pf=pf, tr=tr,
                         ddb=ddb, solde=10000.0 + (net or 0), sommet=sommet)

fens = sorted({k[0] for k in R})
print('  %d passe(s) lue(s)' % len(R))
print()
for f in fens:
    print('  === fenetre %s-%s-%s ===' % (f[:4], f[4:6], f[6:8]))
    print('  %-24s %8s %7s %8s %7s %8s %8s %6s'
          % ('cellule', 'net $', 'jours', 'sommet', 'solde', 'DD bal.', 'trades', 'PF'))
    for c in CELL:
        v = R.get((f, c))
        if not v:
            print('  %-24s   (pas encore)' % LIB[c]); continue
        print('  %-24s %+8.0f %7.1f %+8.0f %7.0f %7.2f%% %8.0f %6.2f'
              % (LIB[c], v['net'] or 0, v['jours'], v['sommet'] - 10000.0,
                 v['solde'], v['ddb'] or 0, v['tr'] or 0, v['pf'] or 0))
    print()

# LES DEUX CRITERES ENSEMBLE, jamais la tenue seule (section 56)
print('  === la condition 1, cellule par cellule ===')
print('  %-24s %10s %10s' % ('cellule', 'tenue', 'sommet'))
for c in CELL:
    if c == 's00_temoin': continue
    bt = bs = 0; n = 0
    for f in fens:
        v, t = R.get((f, c)), R.get((f, 's00_temoin'))
        if not v or not t: continue
        n += 1
        if v['jours'] > t['jours'] + 0.05: bt += 1
        if v['sommet'] > t['sommet'] + 1.0: bs += 1
    print('  %-24s %7d/%-2d %7d/%-2d  %s' % (LIB[c], bt, n, bs, n,
          'PASSE' if (n and bt == n and bs == n) else 'echoue'))
print()

# LE CLASSEMENT PAR SOMMET, pour la condition 3
print('  === le classement par sommet, fenetre par fenetre ===')
for f in fens:
    o = sorted([c for c in CELL if (f, c) in R],
               key=lambda c: -R[(f, c)]['sommet'])
    print('  %s : %s' % (f, ' > '.join(o)))
print()

# LA CONDITION 2 : le 50 est-il un PIC ou une PENTE ?
print('  === la condition 2 : le 50 est-il un pic ? ===')
for f in fens:
    tr = [R.get((f, c)) for c in ('s40', 's50', 's60')]
    if not all(tr): print('  %s : incomplet' % f); continue
    a, b, c3 = (x['sommet'] - 10000.0 for x in tr)
    if b > a and b > c3: v = 'PIC -- le 50 bat ses deux voisines'
    elif b < a and b < c3: v = 'CREUX -- le 50 est le PIRE des trois'
    elif a < b < c3: v = 'PENTE montante -- le vrai pic est AU-DESSUS de 60'
    else: v = 'PENTE descendante -- le vrai pic est EN DESSOUS de 40'
    print('  %s : 40=%+.0f  50=%+.0f  60=%+.0f   %s' % (f, a, b, c3, v))
