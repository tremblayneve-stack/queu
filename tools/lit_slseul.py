import sys as _s; _s.path.insert(0, r"C:\MT5_work\queu\tools")
from sommet import sommet_solde
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE SL PANIER SEUL, juge sur le gain retirable ET la tenue, ensemble.

Les deux criteres ensemble parce que le piege de la tenue sans sommet s est
presente quatre fois : un niveau qui fait durer sans faire monter n est pas un
gain (section 75 : sl0600 tient 121,7 jours avec le sommet du temoin).
"""
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

RAC = r'C:\MT5_work\resultats\pslseul'
DEPOT = 10000.0
TEMOIN = 'v2g_s0300'
NOMS = ['v2g_%s' % n for n in ('sans', 's0200', 's0300', 's0450', 's0600', 's0800', 's1000')]
LIB = {'v2g_sans': 'aucun', 'v2g_s0200': '200 $', 'v2g_s0300': '300 $ (actuel)',
       'v2g_s0450': '450 $', 'v2g_s0600': '600 $', 'v2g_s0800': '800 $',
       'v2g_s1000': '1000 $'}


def champs(p):
    t = open(p, encoding='utf-16', errors='replace').read()
    t = re.sub(r'<[^>]+>', '\t', t)
    cel = [x.strip() for x in t.split('\t') if x.strip()]
    c = {}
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
    m = re.search(r'\(([\d.]+)%\)', s or '')
    return float(m.group(1)) if m else None


def lis(p):
    c = champs(p)
    dd, dp = nb(c.get('Balance Drawdown Maximal')), pct(c.get('Balance Drawdown Maximal'))
    som = sommet_solde(10000.0, net, dd, dp)
    bars = nb(c.get('Bars'))
    return dict(ret=(som - DEPOT) if som is not None else None,
                net=nb(c.get('Total Net Profit')), pf=nb(c.get('Profit Factor')),
                tr=nb(c.get('Total Trades')), dd=dp,
                j=(bars * 5.0 / 1440.0) if bars else None,
                neg=(dp is not None and dp > 100.0))


def main():
    M = {}
    for d in sorted(glob.glob(os.path.join(RAC, 'f2025*')) + glob.glob(os.path.join(RAC, 'f2026*'))):
        r = os.path.join(d, 'CANAL_SCALP_GRID_V2G.htm')
        if os.path.exists(r):
            n = os.path.basename(d).lstrip('f')
            M.setdefault(n[:8], {})[n[9:]] = lis(r)
    fens = sorted(M)
    print('  %d fenetre(s), %d passe(s)\n' % (len(fens), sum(len(v) for v in M.values())))

    for f in fens:
        print('  === %s-%s ===' % (f[:4], f[4:6]))
        print('  %-15s %10s %9s %9s %7s %8s %7s'
              % ('SL panier', 'retirable', 'tenue j', 'net', 'PF', 'trades', 'repli'))
        for n in NOMS:
            v = M[f].get(n)
            if not v:
                print('  %-15s   (manque)' % LIB[n]); continue
            mk = '  <- temoin' if n == TEMOIN else ''
            print('  %-15s %+10.0f %9.1f %+9.0f %7s %8s %6.1f%%%s%s'
                  % (LIB[n], v['ret'] or 0, v['j'] or 0, v['net'] or 0,
                     '%.2f' % v['pf'] if v['pf'] else '?',
                     '%.0f' % v['tr'] if v['tr'] else '?', v['dd'] or 0, mk,
                     '  SOLDE NEGATIF' if v['neg'] else ''))
        print()

    if len(fens) < 2:
        return 0

    print('  === PREDICTION 6 : LA MONOTONIE DE CE MATIN SE REPRODUIT-ELLE ? ===')
    av = [n for n in NOMS if n != 'v2g_sans']
    mono = 0
    for f in fens:
        v = [M[f].get(n, {}).get('ret') for n in av]
        if any(x is None for x in v):
            print('    %s : incomplet' % f); continue
        cr = all(v[i] <= v[i + 1] for i in range(len(v) - 1))
        mono += cr
        print('    %s : %s   %s' % (f, ' '.join('%+6.0f' % x for x in v),
                                    'CROISSANT' if cr else ''))
    print('    fenetres croissantes : %d sur %d  ->  %s'
          % (mono, len(fens),
             'la monotonie TIENT' if mono >= 5 else 'la monotonie NE SE REPRODUIT PAS'))
    print()

    print('  === LA CONDITION 1 : battre le 300 $ au SOMMET *ET* A LA TENUE ===')
    for n in NOMS:
        if n == TEMOIN:
            continue
        s = t = ok = 0
        for f in fens:
            a, b = M[f].get(TEMOIN), M[f].get(n)
            if not a or not b or a['ret'] is None or b['ret'] is None:
                continue
            ds, dt = b['ret'] > a['ret'], (b['j'] or 0) > (a['j'] or 0)
            s += ds; t += dt; ok += (ds and dt)
        print('    %-15s sommet %d/%d  tenue %d/%d  LES DEUX %d/%d%s'
              % (LIB[n], s, len(fens), t, len(fens), ok, len(fens),
                 '   PASSE' if ok >= 5 else ''))
    print()

    print('  === LE CLASSEMENT SE DEPLACE-T-IL ? ===')
    cl = {}
    for f in fens:
        v = [(n, M[f].get(n, {}).get('ret')) for n in NOMS]
        v = sorted([x for x in v if x[1] is not None], key=lambda x: -x[1])
        cl[f] = [x[0] for x in v]
        print('    %s : %s' % (f, ' > '.join(LIB[x] for x in cl[f][:3])))
    prem = set(c[0] for c in cl.values())
    print('    premiers distincts : %d sur %d fenetres  ->  %s'
          % (len(prem), len(fens),
             'MEME gagnant partout' if len(prem) == 1 else 'LE PIC SE DEPLACE'))
    print()

    print('  === LE SEUL ACQUIS DE LA 75 : le stop evite-t-il le solde negatif ? ===')
    for n in ('v2g_sans', TEMOIN):
        neg = [f for f in fens if M[f].get(n, {}).get('neg')]
        print('    %-15s solde negatif sur %d fenetre(s) : %s'
              % (LIB[n], len(neg), ', '.join(neg) if neg else 'aucune'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
