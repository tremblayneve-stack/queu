#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lit les trois batteries de la section 82 : ecart+pic a 3000 $, l affinage, et a 2000 $."""
import glob, html, os, re, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def champs(p):
    t = open(p, encoding='utf-16', errors='replace').read()
    t = re.sub(r'<[^>]+>', '\t', t)
    t = html.unescape(t)
    c = {}
    for k, v in re.findall(r'([A-Za-z][A-Za-z /%.]{2,40}):\s*\t+\s*([^\t\n]+)', t):
        c.setdefault(k.strip().rstrip(':'), v.strip())
    return c


def num(s):
    if not s:
        return None
    m = re.search(r'-?[\d ]+\.?\d*', s.replace('\xa0', ' '))
    return float(m.group(0).replace(' ', '')) if m else None


def lis(dossier):
    d = {}
    for x in sorted(glob.glob(os.path.join(dossier, 'f2026*'))):
        h = glob.glob(os.path.join(x, 'CANAL_SCALP_GRID_V2G.htm'))
        if not h:
            continue
        c = champs(h[0])
        b = os.path.basename(x)
        bars, net = num(c.get('Bars')), num(c.get('Total Net Profit'))
        dd = num(c.get('Equity Drawdown Maximal') or '')
        d.setdefault(b[10:], {})[b[1:9]] = {
            'j': bars * 5 / 60 / 24 if bars else None,
            's': 10000 + net + (dd or 0) if net is not None else None,
            'net': net, 'tr': num(c.get('Total Trades'))}
    return d


def table(d, ordre, noms, fen, titre):
    print('  %s' % titre)
    print('  %-18s %8s %10s %10s %8s' % ('cellule', 'jours', 'sommet>=', 'net $', 'trades'))
    print('  ' + '-' * 58)
    for k in ordre:
        v = d.get(k, {}).get(fen)
        if not v:
            continue
        print('  %-18s %6.1f j %10.0f %10.0f %8.0f'
              % (noms[k], v['j'], v['s'], v['net'], v['tr']))
    print()


FEN = ('20260401', '20260801')
LIB = {'20260401': 'depart 2026.04.01', '20260801': 'depart 2026.08.01'}


def regle(d, temoin, cells, noms):
    print('  REGLE : tenue ET sommet meilleurs que le temoin, sur les DEUX fenetres')
    print('  ' + '-' * 62)
    for k in cells:
        ok, det = [], []
        for f in FEN:
            a, b = d.get(temoin, {}).get(f), d.get(k, {}).get(f)
            if not a or not b:
                ok.append(False); det.append('?'); continue
            ok.append(b['j'] >= a['j'] - 0.05 and b['s'] > a['s'])
            det.append('%+.1f j, sommet %+.0f $' % (b['j'] - a['j'], b['s'] - a['s']))
        print('  %-18s %-4s %s' % (noms[k], 'OUI' if all(ok) else 'non', '  |  '.join(det)))
    print()
