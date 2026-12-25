#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lit une batterie en comparant les cellules FENETRE PAR FENETRE.

Deux pieges que ce lecteur evite, les deux rencontres le 11 decembre :

1. Les cles du rapport MT5 portent un DEUX-POINTS ("Total Net Profit:"), donc
   une comparaison mot a mot sans le retirer ne trouve rien et affiche des
   lignes vides.
2. MT5 ecrit le drawdown "11 806.18 (96.50%)". Prendre le premier nombre donne
   des dollars qu on affiche ensuite comme un pourcentage : d ou des "DD
   10458.7 %" absurdes. Le pourcentage est entre parentheses.
"""
import glob
import html
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CLES = ('Total Net Profit', 'Profit Factor', 'Total Trades', 'Bars',
        'Gross Profit', 'Gross Loss', 'Largest loss trade')


def toks(p):
    t = open(p, encoding='utf-16', errors='replace').read()
    t = html.unescape(re.sub(r'<[^>]+>', '\n', t))
    return [x.strip().rstrip(':') for x in t.split('\n') if x.strip()]


def champ(T, cle, pct=False):
    for i, x in enumerate(T):
        if x != cle:
            continue
        for j in range(i + 1, min(i + 4, len(T))):
            s = T[j].replace(' ', '').replace(' ', '')
            if not any(c.isdigit() for c in s):
                continue
            if pct:
                mp = re.search(r'\(([\d.]+)%\)', s)
                if mp:
                    return float(mp.group(1))
                continue
            m = re.match(r'^(-?[\d.]+)', s)
            if m:
                return float(m.group(1))
    return None


def fmt(v, f='%.0f'):
    return f % v if v is not None else '?'


def main(argv=None):
    a = argv or sys.argv[1:]
    if not a:
        print('usage: lit_ecart.py <dossier>')
        return 2
    res = {}
    for d in sorted(glob.glob(os.path.join(a[0], 'f*'))):
        f = os.path.join(d, 'CANAL_SCALP_GRID_V2G.htm')
        if not os.path.exists(f):
            continue
        b = os.path.basename(d)
        T = toks(f)
        r = {k: champ(T, k) for k in CLES}
        r['DD'] = champ(T, 'Equity Drawdown Maximal', pct=True)
        res[(b[10:], b[1:9])] = r
    if not res:
        print('  aucun rapport')
        return 1
    print('  %-8s %-10s %10s %6s %7s %7s %8s %10s' %
          ('cellule', 'fenetre', 'net $', 'PF', 'DD %', 'trades', 'bougies', 'pire $'))
    print('  ' + '-' * 72)
    for k in sorted(res):
        r = res[k]
        print('  %-8s %-10s %10s %6s %7s %7s %8s %10s' % (
            k[0], k[1], fmt(r['Total Net Profit']), fmt(r['Profit Factor'], '%.2f'),
            fmt(r['DD'], '%.1f'), fmt(r['Total Trades']), fmt(r['Bars']),
            fmt(r['Largest loss trade'])))
    cells = sorted({k[0] for k in res})
    fens = sorted({k[1] for k in res})
    if len(cells) != 2:
        return 0
    A, B = cells
    print()
    print('  === %s moins %s, FENETRE PAR FENETRE ===' % (B, A))
    gagne = comptees = 0
    for fen in fens:
        x, y = res.get((A, fen)), res.get((B, fen))
        if not x or not y or x['Total Net Profit'] is None or y['Total Net Profit'] is None:
            print('  %-10s incomplete' % fen)
            continue
        comptees += 1
        dn = y['Total Net Profit'] - x['Total Net Profit']
        if dn > 0:
            gagne += 1
        print('  %-10s net %+9.0f $   trades %+5d   PF %+5.2f   DD %+6.1f pt' % (
            fen, dn, int((y['Total Trades'] or 0) - (x['Total Trades'] or 0)),
            (y['Profit Factor'] or 0) - (x['Profit Factor'] or 0),
            (y['DD'] or 0) - (x['DD'] or 0)))
    print()
    print('  %s bat %s sur %d fenetre(s) sur %d' % (B, A, gagne, comptees))
    if comptees < 2:
        print('  -> une seule fenetre : AUCUNE conclusion.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
