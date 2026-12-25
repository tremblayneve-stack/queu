#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lit les passes de `tools/csg_petit_compte.ps1`.

La question : si on depose 500 $, combien de fenetres courtes rendent du
profit, combien ruinent le compte, et combien peut-on retirer ?

On ne donne PAS une moyenne : sur une martingale la moyenne est tiree par
la queue et ne dit rien d utile. On donne la distribution -- part de
fenetres gagnantes, mediane, et part de fenetres ou le compte est mort.
"""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lit_balayage_ecart import lis  # noqa: E402

EA = 'CANAL_SCALP_GRID_V2G'
RUINE_DD = 50.0          # au-dela, le compte n est plus exploitable
NOMS = {'plat_6':     'plat      0.01 x6        (0.06 BTC)',
        'douce_6':    'douce     0.01..0.03     (0.12 BTC)',
        'lineaire_6': 'lineaire  0.01..0.06     (0.21 BTC)',
        'fibo_6':     'fibo      0.01..0.13     (0.32 BTC)',
        'x2_5':       'x2 5crans 0.01..0.16     (0.31 BTC)',
        'x3_4':       'x3 4crans 0.01..0.27     (0.40 BTC)'}


def med(v):
    if not v:
        return 0.0
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def main():
    dos = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\resultats\csg_petit_compte'
    depot = float(sys.argv[2]) if len(sys.argv) > 2 else 500.0
    par = collections.OrderedDict()
    for d in sorted(glob.glob(os.path.join(dos, 'd*_*'))):
        m = re.match(r'^d(\d{8})_([a-z0-9_]+)$', os.path.basename(d))
        if not m:
            continue
        r = lis(d, EA)
        if r:
            par.setdefault(m.group(2), []).append((m.group(1), r))
    if not par:
        print('Aucune passe trouvee dans %s' % dos)
        return 1

    print()
    print('DEPOT %.0f $ -- une ligne par variante, une fenetre courte par echantillon' % depot)
    print()
    print('  %-34s %5s %8s %9s %9s %8s %8s' % ('variante', 'fen.', 'gagnan.', 'mediane',
                                               'median+', 'ruinees', 'pire'))
    print('  ' + '-' * 86)
    detail = {}
    for v, rows in par.items():
        nets = [r['net'] for _, r in rows]
        gagn = [x for x in nets if x > 0]
        ruin = [r for _, r in rows if r['dd'] >= RUINE_DD]
        print('  %-34s %5d %7.0f%% %+9.0f %+9.0f %7.0f%% %+8.0f'
              % (NOMS.get(v, v), len(rows), 100.0 * len(gagn) / len(rows), med(nets),
                 med(gagn) if gagn else 0.0, 100.0 * len(ruin) / len(rows), min(nets)))
        detail[v] = rows
    print()
    print('  gagnan. = %% de fenetres au net positif | median+ = gain median des SEULES gagnantes')
    print('  ruinees = %% de fenetres ou le drawdown en equity depasse %.0f %%' % RUINE_DD)
    print()
    for v, rows in detail.items():
        print('  %s, fenetre par fenetre :' % NOMS.get(v, v))
        ligne = '    '
        for f, r in rows:
            mark = '!' if r['dd'] >= RUINE_DD else ' '
            ligne += '%s%+6.0f ' % (mark, r['net'])
            if len(ligne) > 92:
                print(ligne); ligne = '    '
        if ligne.strip():
            print(ligne)
        print()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
