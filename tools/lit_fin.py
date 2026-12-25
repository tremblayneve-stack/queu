import sys as _s; _s.path.insert(0, r"C:\MT5_work\queu\tools")
from sommet import sommet_solde
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import glob, html, os, re, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def champs(p):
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
            c[cl] = x; cl = None
    return c

def nb(s):
    m = re.search(r'-?[\d  ]+\.?\d*', (s or '').replace(' ', ' '))
    return float(m.group(0).replace(' ', '').replace(' ', '')) if m else None

def pct(s):
    m = re.search(r'\(([\d\.]+)%\)', s or '')
    return float(m.group(1)) if m else None

DEPOT = 10000.0

def lire(dos):
    L = {}
    for d in sorted(glob.glob(os.path.join(r'C:\MT5_work\resultats', dos, 'f*'))):
        r = os.path.join(d, 'CANAL_SCALP_GRID_V2G.htm')
        if not os.path.isfile(r):
            continue
        n = os.path.basename(d)
        fen, cell = n[1:9], n[10:]
        c = champs(r)
        ddd, ddp = nb(c.get('Balance Drawdown Maximal')), pct(c.get('Balance Drawdown Maximal'))
        som = sommet_solde(DEPOT if "DEPOT" in dir() else 10000.0, net, ddd, ddp)
        L[(cell, fen)] = dict(
            net=nb(c.get('Total Net Profit')), pf=nb(c.get('Profit Factor')),
            tr=nb(c.get('Total Trades')), bars=nb(c.get('Bars')), ddp=ddp,
            gain=(som - DEPOT) if som else None,
            sig=(nb(c.get('Total Net Profit')), nb(c.get('Profit Factor')),
                 nb(c.get('Total Trades')), ddd, ddp))
    return L

def table(dos, titre, temoin):
    L = lire(dos)
    cells = sorted({k[0] for k in L}); fens = sorted({k[1] for k in L})
    print('=== %s ===' % titre)
    print('  %d cellules x %d fenetres = %d rapports' % (len(cells), len(fens), len(L)))
    # controle d identite
    dup = 0
    for f in fens:
        vus = {}
        for c in cells:
            v = L.get((c, f))
            if v: vus.setdefault(v['sig'], []).append(c)
        for k, g in vus.items():
            if len(g) > 1:
                dup += 1
                print('  IDENTIQUES %s : %s' % (f, ', '.join(g)))
    print('  controle d identite : %s' % ('AUCUN doublon' if dup == 0 else '%d groupe(s)' % dup))
    print()
    print('  %-22s %s' % ('cellule', '  '.join('%10s' % f[:6] for f in fens)))
    for c in cells:
        g = [L.get((c, f), {}).get('gain') for f in fens]
        mark = '  <- temoin' if c == temoin else ''
        print('  %-22s %s%s' % (c, '  '.join(('%+10.0f' % x) if x is not None else '%10s' % '?' for x in g), mark))
    print()
    print('  tenue (jours) et PF')
    for c in cells:
        j = [(L.get((c, f), {}).get('bars') or 0) * 5 / 1440.0 for f in fens]
        p = [L.get((c, f), {}).get('pf') for f in fens]
        n = [L.get((c, f), {}).get('net') for f in fens]
        print('  %-22s %s | PF %s | net %s' % (
            c, '  '.join('%6.1f j' % x for x in j),
            ' '.join('%.2f' % (y or 0) for y in p),
            ' '.join('%+7.0f' % (z or 0) for z in n)))
    print()
    return L, cells, fens

if __name__ == '__main__':
    import sys as s
    d = s.argv[1]; t = s.argv[2] if len(s.argv) > 2 else ''
    table(d, d, t)
