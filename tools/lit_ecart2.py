#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ECART ENTRE RENFORTS x SL PANIER, juge sur le GAIN RETIRABLE.

Le gain retirable se lit par une DIVISION, jamais par une addition :
MT5 imprime « Balance Drawdown Maximal: D $ (P %) », donc le sommet du solde
vaut D / (P/100). L addition depot+net+repli ajoutait le repli au solde FINAL
au lieu du CREUX -- elle surestimait precisement les cellules qui remontent.
"""
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

RAC = r'C:\MT5_work\resultats\pecart2'
DEPOT = 10000.0
TEMOIN = 'v2g_e05_s0300'


def champs(p):
    t = open(p, encoding='utf-16', errors='replace').read()
    t = re.sub(r'<[^>]+>', '\t', t)
    c = {}
    cel = [x.strip() for x in t.split('\t')]
    cel = [x for x in cel if x]
    for i, x in enumerate(cel):
        if x.endswith(':') and i + 1 < len(cel):
            c[x.rstrip(':')] = cel[i + 1]
    return c


def nb(s):
    if not s:
        return None
    m = re.match(r'^\s*(-?[\d\s]+(?:\.\d+)?)', s.replace('\xa0', ' ').replace(' ', ''))
    return float(m.group(1)) if m else None


def pct(s):
    if not s:
        return None
    m = re.search(r'\(([\d.]+)%\)', s)
    return float(m.group(1)) if m else None


def lis(p):
    c = champs(p)
    dd = nb(c.get('Balance Drawdown Maximal'))
    dp = pct(c.get('Balance Drawdown Maximal'))
    sommet = dd / (dp / 100.0) if (dd is not None and dp) else None
    bars = nb(c.get('Bars'))
    return dict(
        net=nb(c.get('Total Net Profit')),
        pf=nb(c.get('Profit Factor')),
        trades=nb(c.get('Total Trades')),
        ddpct=dp,
        sommet=sommet,
        retirable=(sommet - DEPOT) if sommet is not None else None,
        jours=(bars * 5.0 / 1440.0) if bars else None,
        ruine=(dp is not None and dp >= 100.0),
    )


def main():
    M = {}
    for d in sorted(glob.glob(os.path.join(RAC, 'f2026*'))):
        r = os.path.join(d, 'CANAL_SCALP_GRID_V2G.htm')
        if not os.path.exists(r):
            continue
        n = os.path.basename(d).lstrip('f')
        fen, cel = n[:8], n[9:]
        M.setdefault(fen, {})[cel] = lis(r)

    fens = sorted(M)
    noms = ['v2g_e%s_s%s' % (e, s) for e in ('05', '08', '12', '18')
            for s in ('0300', '0600', '1000')]
    lib = {}
    for n in noms:
        m = re.match(r'v2g_e(\d\d)_s(\d+)', n)
        lib[n] = '%s ATR / %d $' % (('0.' + m.group(1)[1]) if m.group(1)[0] == '0'
                                    else (m.group(1)[0] + '.' + m.group(1)[1]), int(m.group(2)))

    for fen in fens:
        t = 'TA SEMAINE' if fen.startswith('202612') else 'SEMAINE TEMOIN (choisie d avance)'
        print('  === %s %s-%s-%s ===' % (t, fen[:4], fen[4:6], fen[6:8]))
        print('  %-14s %9s %7s %7s %8s %8s %7s'
              % ('ecart / SL', 'retirable', 'net', 'PF', 'trades', 'tenue j', 'repli'))
        base = M[fen].get(TEMOIN, {}).get('retirable')
        for n in noms:
            v = M[fen].get(n)
            if not v:
                print('  %-14s   (manque)' % lib[n])
                continue
            mark = ''
            if n == TEMOIN:
                mark = '  <- temoin'
            elif base is not None and v['retirable'] is not None and base:
                f = v['retirable'] / base
                mark = '  x%.2f' % f
            print('  %-14s %+9.0f %+7.0f %7s %8s %8s %6.1f%%%s'
                  % (lib[n], v['retirable'] or 0, v['net'] or 0,
                     '%.2f' % v['pf'] if v['pf'] else '?',
                     '%.0f' % v['trades'] if v['trades'] else '?',
                     '%.1f' % v['jours'] if v['jours'] else '?',
                     v['ddpct'] or 0, mark + ('  RUINE' if v['ruine'] else '')))
        print()

    if len(fens) < 2:
        return 0

    print('  === LA CONDITION 1 : battre le temoin sur LES DEUX semaines ===')
    ok = []
    for n in noms:
        if n == TEMOIN:
            continue
        f = []
        for fen in fens:
            b = M[fen].get(TEMOIN, {}).get('retirable')
            v = M[fen].get(n, {}).get('retirable')
            f.append(v / b if (b and v is not None) else None)
        if all(x is not None and x > 1.0 for x in f):
            ok.append((n, f))
        print('    %-14s %s   %s' % (lib[n],
              '  '.join('%6.2fx' % x if x is not None else '   ?  ' for x in f),
              'PASSE 2/2' if all(x is not None and x > 1.0 for x in f) else ''))
    print()
    print('    %d cellule(s) sur %d passent les deux semaines' % (len(ok), len(noms) - 1))
    print()

    print('  === LE CLASSEMENT SE DEPLACE-T-IL ? ===')
    cl = {}
    for fen in fens:
        v = [(n, M[fen].get(n, {}).get('retirable')) for n in noms]
        v = [x for x in v if x[1] is not None]
        v.sort(key=lambda x: -x[1])
        cl[fen] = [x[0] for x in v]
        print('    %s : %s' % (fen, ' > '.join(lib[x] for x in cl[fen][:4])))
    if len(cl) == 2:
        a, b = cl[fens[0]], cl[fens[1]]
        comm = [n for n in a if n in b]
        inv = sum(1 for i in range(len(comm)) for j in range(i + 1, len(comm))
                  if b.index(comm[i]) > b.index(comm[j]))
        tot = len(comm) * (len(comm) - 1) / 2
        print('    paires inversees : %d sur %.0f  (%.0f %%)' % (inv, tot, 100 * inv / tot if tot else 0))
        print('    %s' % ('MEME classement' if inv == 0 else 'LE CLASSEMENT SE DEPLACE'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
