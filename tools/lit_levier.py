import sys as _s; _s.path.insert(0, r"C:\MT5_work\queu\tools")
from sommet import sommet_solde
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L EXPOSITION PAR DOLLAR DE DEPOT, lue en POURCENTAGE du depot.

Comparer +1428 $ sur 10 000 avec +1428 $ sur 160 000 n aurait aucun sens.
Le depot est lu DANS le rapport, pas suppose depuis le nom de la cellule.
"""
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

RAC = r'C:\MT5_work\resultats\plevier'
NOMS = ['v2g_k%02d' % k for k in (1, 2, 4, 8, 16)]
LIB = {'v2g_k01': 'x1   10k$', 'v2g_k02': 'x2   20k$', 'v2g_k04': 'x4   40k$',
       'v2g_k08': 'x8   80k$', 'v2g_k16': 'x16 160k$'}
EXPO = {'v2g_k01': 1.80, 'v2g_k02': 0.90, 'v2g_k04': 0.45,
        'v2g_k08': 0.23, 'v2g_k16': 0.11}
# duree reelle de chaque fenetre, en jours, pour savoir si elle est tenue en entier
LONG = {'20250101': 120, '20250501': 123, '20250901': 122,
        '20260101': 120, '20260501': 123, '20260901': 91}


def champs(p):
    t = re.sub(r'<[^>]+>', '\t', open(p, encoding='utf-16', errors='replace').read())
    cel = [x.strip() for x in t.split('\t') if x.strip()]
    return {x.rstrip(':'): cel[i + 1] for i, x in enumerate(cel)
            if x.endswith(':') and i + 1 < len(cel)}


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
    dep = nb(c.get('Initial Deposit')) or 10000.0
    dd, dp = nb(c.get('Balance Drawdown Maximal')), pct(c.get('Balance Drawdown Maximal'))
    som = sommet_solde(10000.0, net, dd, dp)
    net = nb(c.get('Total Net Profit'))
    bars = nb(c.get('Bars'))
    return dict(dep=dep,
                retp=100.0 * (som - dep) / dep if som is not None else None,
                ret=(som - dep) if som is not None else None,
                netp=100.0 * net / dep if net is not None else None,
                net=net, pf=nb(c.get('Profit Factor')), tr=nb(c.get('Total Trades')),
                dd=dp, j=(bars * 5.0 / 1440.0) if bars else None)


def main():
    M = {}
    for d in sorted(glob.glob(os.path.join(RAC, 'f202*'))):
        r = os.path.join(d, 'CANAL_SCALP_GRID_V2G.htm')
        if os.path.exists(r):
            n = os.path.basename(d).lstrip('f')
            M.setdefault(n[:8], {})[n[9:]] = lis(r)
    F = sorted(M)
    print('  %d fenetre(s), %d passe(s)\n' % (len(F), sum(len(v) for v in M.values())))

    for f in F:
        print('  === %s-%s  (fenetre de %d jours) ===' % (f[:4], f[4:6], LONG.get(f, 0)))
        print('  %-11s %6s %10s %9s %9s %7s %8s'
              % ('levier', 'BTC/10k', 'retirable', 'net', 'tenue j', 'PF', 'repli'))
        for n in NOMS:
            v = M[f].get(n)
            if not v:
                print('  %-11s   (manque)' % LIB[n]); continue
            tot = (v['j'] or 0) >= LONG.get(f, 1e9) * 0.98
            print('  %-11s %6.2f %+9.1f%% %+8.1f%% %9.1f %7s %6.1f%%%s'
                  % (LIB[n], EXPO[n], v['retp'] or 0, v['netp'] or 0, v['j'] or 0,
                     '%.2f' % v['pf'] if v['pf'] else '?', v['dd'] or 0,
                     '  FENETRE ENTIERE' if tot else ''))
        print()

    if len(F) < 2:
        return 0

    print('  === (A) ou (B) ? LE NET EN %% DU DEPOT, DE x1 A x16 ===')
    amel = 0
    for f in F:
        v = [M[f].get(n, {}).get('netp') for n in NOMS]
        if any(x is None for x in v):
            continue
        r = v[-1] / v[0] if v[0] else 0
        mieux = v[-1] > v[0]
        amel += mieux
        print('    %s : %s   x16/x1 = %.2f %s'
              % (f, ' '.join('%+7.1f%%' % x for x in v), r, 'MIEUX' if mieux else ''))
    print('    fenetres ou x16 fait mieux que x1 : %d sur %d' % (amel, len(F)))
    med = sorted(M[f][NOMS[0]]['netp'] for f in F)[len(F) // 2]
    med16 = sorted(M[f][NOMS[-1]]['netp'] for f in F)[len(F) // 2]
    var = abs(med16 - med) / abs(med) if med else 0
    print('    net median : x1 %+.1f %%  ->  x16 %+.1f %%   variation relative %.0f %%'
          % (med, med16, 100 * var))
    print('    -> %s' % ('(A) l avantage est negatif, l echelle ne le sauve pas'
                         if var < 0.30 else
                         '(B) une part est un effet de RUINE : le dimensionnement compte'))
    print()

    print('  === LA TENUE MONTE-T-ELLE AVEC LE DEPOT ? ===')
    mono = 0
    for f in F:
        v = [M[f].get(n, {}).get('j') or 0 for n in NOMS]
        cr = all(v[i] <= v[i + 1] * 1.02 for i in range(len(v) - 1))
        mono += cr
        print('    %s : %s   %s' % (f, ' '.join('%6.1f' % x for x in v),
                                    'croissante' if cr else ''))
    print('    fenetres croissantes : %d sur %d' % (mono, len(F)))
    print()

    print('  === UN NIVEAU FINIT-IL EN PROFIT ? ===')
    pos = [(f, n) for f in F for n in NOMS if (M[f].get(n, {}).get('netp') or -1) > 0]
    print('    passes au net positif : %d sur %d' % (len(pos), len(F) * len(NOMS)))
    for f, n in pos:
        print('      %s  %s  net %+.1f %%  PF %.2f  tenue %.1f j'
              % (f, LIB[n], M[f][n]['netp'], M[f][n]['pf'], M[f][n]['j']))
    print()
    print('  === FENETRES TENUES EN ENTIER, PAR NIVEAU ===')
    for n in NOMS:
        c = sum(1 for f in F if (M[f].get(n, {}).get('j') or 0) >= LONG.get(f, 1e9) * 0.98)
        print('    %-11s %d / %d' % (LIB[n], c, len(F)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
