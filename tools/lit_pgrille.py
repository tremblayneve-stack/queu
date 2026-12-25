import sys as _s; _s.path.insert(0, r"C:\MT5_work\queu\tools")
from sommet import sommet_solde
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lecture du criblage de la grande grille.

ORDRE PRE-ENREGISTRE :
  1. controle d identite (section 44) AVANT toute lecture de resultat
  2. gain retirable par cellule et par fenetre
  3. les 12 candidates, nombre fixe d avance
"""
import glob
import html
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = r'C:\MT5_work\resultats\pgrille'


def champs(p):
    """Analyseur EPROUVE (celui de lit_trois.py) : les .htm de MT5 mettent
    l etiquette et la valeur dans des CELLULES separees, donc on apparie
    « Etiquette: » avec le jeton suivant, on ne lit pas une ligne."""
    t = open(p, encoding='utf-16', errors='replace').read()
    t = re.sub(r'<[^>]+>', '\t', t)
    t = html.unescape(t).replace('\xa0', ' ')
    c, cl = {}, None
    for x in re.split(r'[\t\r\n]+', t):
        x = x.strip()
        if not x:
            continue
        if x.endswith(':'):
            cl = x.rstrip(':')
        elif cl:
            c[cl] = x
            cl = None
    return c


def nb(s):
    if not s:
        return None
    m = re.search(r'-?[\d  ]+\.?\d*', s.replace(' ', ' '))
    if not m:
        return None
    try:
        return float(m.group(0).replace(' ', '').replace(' ', ''))
    except ValueError:
        return None


def pct(s):
    """Le pourcentage ENTRE PARENTHESES."""
    if not s:
        return None
    m = re.search(r'\(([\d\.]+)%\)', s)
    return float(m.group(1)) if m else None


DEPOT = 10000.0

lignes = {}
for d in sorted(glob.glob(os.path.join(BASE, 'f*'))):
    r = os.path.join(d, 'CANAL_SCALP_GRID_V2G.htm')
    if not os.path.isfile(r):
        continue
    n = os.path.basename(d)
    fen, cell = n[1:9], n[10:]
    c = champs(r)
    net = nb(c.get('Total Net Profit'))
    pf = nb(c.get('Profit Factor'))
    tr = nb(c.get('Total Trades'))
    bars = nb(c.get('Bars'))
    ddd = nb(c.get('Balance Drawdown Maximal'))
    ddp = pct(c.get('Balance Drawdown Maximal'))
    # LE GAIN RETIRABLE SE LIT PAR UNE DIVISION
    sommet = sommet_solde(DEPOT if "DEPOT" in dir() else 10000.0, net, ddd, ddp)
    lignes[(cell, fen)] = dict(
        net=net, pf=pf, tr=tr, bars=bars, ddp=ddp,
        gain=(sommet - DEPOT) if sommet else None,
        sig=(net, pf, tr, ddd, ddp))

cells = sorted({k[0] for k in lignes})
fens = sorted({k[1] for k in lignes})
print('  %d cellules x %d fenetres = %d rapports' % (len(cells), len(fens), len(lignes)))
print('  fenetres : %s' % ', '.join(fens))
print()

print('=== 1. CONTROLE D IDENTITE (section 44) ===')
tot = 0
for f in fens:
    vus = {}
    for c in cells:
        v = lignes.get((c, f))
        if not v:
            continue
        vus.setdefault(v['sig'], []).append(c)
    dup = {k: v for k, v in vus.items() if len(v) > 1}
    tot += len(dup)
    print('  %s : %3d signatures distinctes sur %d' % (f, len(vus), len(cells)))
    for k, v in sorted(dup.items(), key=lambda x: -len(x[1]))[:4]:
        print('      %2d cellules identiques : %s%s'
              % (len(v), ', '.join(v[:6]), ' ...' if len(v) > 6 else ''))
if tot == 0:
    print('  AUCUN DOUBLON -- les 162 cellules ont bien agi')
print()

print('=== 1b. LES DOUBLONS SONT-ILS TOUS EXPLIQUES ? ===')
print('  hypothese : v (SL de panier vert) ne peut rien faire quand m=100,')
print('  puisque 100 %% a la mediane ne laisse AUCUN runner a proteger.')
mauvais = 0
for f in fens:
    vus = {}
    for c in cells:
        v = lignes.get((c, f))
        if v:
            vus.setdefault(v['sig'], []).append(c)
    for k, g in vus.items():
        if len(g) < 2:
            continue
        # le groupe est explique si toutes ses cellules sont m100 et ne
        # different QUE par v
        m100 = all('m100' in c for c in g)
        socle = {re.sub(r'v\d+', 'v*', c) for c in g}
        if not (m100 and len(socle) == 1):
            mauvais += 1
            print('  NON EXPLIQUE %s : %s' % (f, ', '.join(g)))
print('  groupes non expliques : %d' % mauvais)
if mauvais == 0:
    print('  TOUS expliques -- v est inerte a m=100, et nulle part ailleurs')
print()

print('=== 2. GAIN RETIRABLE par cellule (criblage, 3 fenetres) ===')
TEM = 'gh0v0e05c6m80s300'
print('  temoin = %s (le reglage en service sur le 399)' % TEM)
t = {f: lignes.get((TEM, f), {}).get('gain') for f in fens}
print('  temoin : %s' % '  '.join('%s %+.0f' % (f[:6], t[f] or 0) for f in fens))
print()

bat = []
for c in cells:
    g = [lignes.get((c, f), {}).get('gain') for f in fens]
    if any(x is None for x in g):
        continue
    n = sum(1 for f, x in zip(fens, g) if t[f] is not None and x > t[f])
    bat.append((n, min(g), sum(g) / 3.0, c, g))

for n in (3, 2):
    q = [x for x in bat if x[0] == n]
    print('  %d fenetres sur 3 battues : %d cellules' % (n, len(q)))
print()

q = sorted([x for x in bat if x[0] == 3], key=lambda x: -x[1])
print('=== 3. LES 12 CANDIDATES (nombre fixe d avance) ===')
print('  classees sur le PIRE gain retirable des trois fenetres')
print('  %-22s %8s %8s %8s | %8s %8s' % ('cellule', fens[0][:6], fens[1][:6], fens[2][:6], 'pire', 'moyen'))
for n, mn, mo, c, g in q[:12]:
    print('  %-22s %8.0f %8.0f %8.0f | %8.0f %8.0f' % (c, g[0], g[1], g[2], mn, mo))
if len(q) < 12:
    print('  ... seulement %d cellules battent le temoin 3 fois sur 3' % len(q))

print()
print('=== 4. CONDITION 2 : les voisines du gagnant ===')
def gg(c):
    return [lignes.get((c, f), {}).get('gain') for f in fens]
print('  la reponse en m (part fermee a la mediane), socle gh0 v0 e05 c6')
for mm in (50, 80, 100):
    print('    m=%-4d %s' % (mm, '  '.join('%+8.0f' % (x or 0) for x in gg('gh0v0e05c6m%ds300' % mm))))
print('  les voisines en ecart et crans, a m50')
for e in ('05', '12', '18'):
    for cc in (3, 6):
        print('    e=%s c=%d  %s' % (e, cc, '  '.join('%+8.0f' % (x or 0) for x in gg('gh0v0e%sc%dm50s300' % (e, cc)))))
print('  les voisines en entree decalee, a m50')
for h in (0, 25, 50):
    print('    hors=%-3d %s' % (h, '  '.join('%+8.0f' % (x or 0) for x in gg('gh%dv0e05c6m50s300' % h))))
