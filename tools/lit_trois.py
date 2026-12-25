#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TROIS IDEES DU 18 DECEMBRE : entree hors canal, une position TP/SL, vert.

Le gain retirable se lit par une DIVISION : MT5 imprime
  Balance Drawdown Maximal: D $ (P %)
donc sommet = D / (P/100). L addition surestimait.
"""
import glob, html, os, re, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CEL = ['a_h00', 'a_h10', 'a_h25', 'a_h50',
       'b_h00_t050_s050', 'b_h25_t050_s050', 'b_h25_t050_s100',
       'b_h25_t100_s050', 'b_h25_t100_s100', 'b_h50_t050_s050',
       'b_h50_t050_s100', 'b_h50_t100_s050', 'b_h50_t100_s100', 'c_vert']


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
    m = re.search(r'\(([\d.]+)%\)', s or '')
    return float(m.group(1)) if m else None


def lis(p):
    c = champs(p)
    dep = nb(c.get('Initial Deposit')) or 10000.0
    net = nb(c.get('Total Net Profit'))
    dd = nb(c.get('Balance Drawdown Maximal'))
    ddp = pct(c.get('Balance Drawdown Maximal'))
    creux = dep - dd if dd is not None else None
    sommet = (dd / (ddp / 100.0)) if (dd and ddp) else dep
    return dict(dep=dep, net=net, pf=nb(c.get('Profit Factor')),
                tr=nb(c.get('Total Trades')), ddp=ddp,
                ret=sommet - dep, bars=nb(c.get('Bars')),
                j=(nb(c.get('Bars')) or 0) * 5.0 / 1440.0)


M = {}
for d in sorted(glob.glob(r'C:\MT5_work\resultats\ptrois\f202*')):
    r = os.path.join(d, 'CANAL_SCALP_GRID_V2G.htm')
    if os.path.exists(r):
        n = os.path.basename(d).lstrip('f')
        M.setdefault(n[:8], {})[n[13:]] = lis(r)

F = sorted(M, reverse=True)      # decembre (la sienne) d abord
print('  %d fenetre(s), %d passe(s)' % (len(F), sum(len(v) for v in M.values())))
print()

LIBF = {'20261211': 'TA semaine 11-18 dec.', '20261111': 'temoin 11-18 nov.'}
for f in F:
    print('  === %s ===' % LIBF.get(f, f))
    print('  %-20s %9s %9s %7s %7s %6s' % ('cellule', 'retirable', 'net $', 'trades', 'PF', 'tenue'))
    for n in CEL:
        v = M[f].get(n)
        if not v:
            print('  %-20s   MANQUANT' % n); continue
        print('  %-20s %+9.0f %+9.0f %7.0f %7.2f %6.1f'
              % (n, v['ret'], v['net'] or 0, v['tr'] or 0, v['pf'] or 0, v['j']))
    print()

# --- IDEE 1 : retarder l entree
print('  === IDEE 1 : ENTRER APRES UNE SORTIE DU CANAL ===')
print('  %-10s %s' % ('hors %', '  '.join('%22s' % LIBF.get(f, f) for f in F)))
print('  %-10s %s' % ('', '  '.join('%10s %10s' % ('retirable', 'trades') for f in F)))
for h in ('a_h00', 'a_h10', 'a_h25', 'a_h50'):
    print('  %-10s %s' % (h[2:],
          '  '.join('%+10.0f %10.0f' % (M[f][h]['ret'], M[f][h]['tr'] or 0) for f in F)))
print()
t = {f: M[f]['a_h00'] for f in F}
for f in F:
    for h in ('a_h10', 'a_h25', 'a_h50'):
        v, b = M[f][h], t[f]
        fac = (v['ret'] / b['ret']) if b['ret'] else 0
        print('    %-22s %-6s  retirable x%.2f   trades %.0f %%  du temoin'
              % (LIBF.get(f, f), h[2:], fac, 100.0 * (v['tr'] or 0) / (b['tr'] or 1)))
print()
gagne = [h for h in ('a_h10', 'a_h25', 'a_h50')
         if all(M[f][h]['ret'] > M[f]['a_h00']['ret'] for f in F)]
print('    passent la condition 1 sur LES DEUX semaines : %s'
      % (', '.join(x[2:] for x in gagne) if gagne else 'AUCUN'))
print()

# --- IDEE 2 : une position TP/SL
print('  === IDEE 2 : UNE SEULE POSITION, TP ET SL ===')
B = [c for c in CEL if c.startswith('b_')]
print('  %-20s %s' % ('cellule', '  '.join('%22s' % LIBF.get(f, f) for f in F)))
print('  %-20s %s' % ('', '  '.join('%10s %10s' % ('retirable', 'trades') for f in F)))
for n in B:
    print('  %-20s %s' % (n[2:],
          '  '.join('%+10.0f %10.0f' % (M[f][n]['ret'], M[f][n]['tr'] or 0) for f in F)))
print()
for f in F:
    g = M[f]['a_h00']
    mb = max(B, key=lambda n: M[f][n]['ret'])
    print('    %-22s grille %+6.0f   meilleure 1-position %+6.0f (%s)'
          % (LIBF.get(f, f), g['ret'], M[f][mb]['ret'], mb[2:]))
    print('      trades : grille %.0f, une position %.0f (facteur %.1f)'
          % (g['tr'] or 0, M[f][mb]['tr'] or 0,
             (g['tr'] or 1) / max(M[f][mb]['tr'] or 1, 1)))
    pos = [n for n in B if (M[f][n]['net'] or 0) > 0]
    print('      cellules au NET positif : %s' % (', '.join(x[2:] for x in pos) if pos else 'aucune'))
print()
# TP/SL : le rapport compte-t-il ?
print('    le rapport TP/SL, a hors fixe :')
for f in F:
    for h in (25, 50):
        l = [(tp, sl, M[f]['b_h%02d_t%03d_s%03d' % (h, tp, sl)]['ret'])
             for tp in (50, 100) for sl in (50, 100)]
        l.sort(key=lambda x: -x[2])
        print('      %-22s hors %d %% : %s' % (LIBF.get(f, f), h,
              ' > '.join('TP%d/SL%d %+.0f' % x for x in l)))
print()

# --- IDEE 3 : fermer au vert
print('  === IDEE 3 : FERMER DES QUE LE PANIER EST VERT ===')
print('  %-22s %10s %10s %8s %8s %7s' % ('', 'retirable', 'net $', 'trades', 'PF', 'tenue'))
for f in F:
    for n, lib in (('a_h00', 'temoin 80/20'), ('c_vert', 'ferme au vert')):
        v = M[f][n]
        print('  %-22s %+10.0f %+10.0f %8.0f %8.2f %7.1f'
              % ('%s %s' % (LIBF.get(f, f)[:12], lib), v['ret'], v['net'] or 0,
                 v['tr'] or 0, v['pf'] or 0, v['j']))
print()
for f in F:
    a, c = M[f]['a_h00'], M[f]['c_vert']
    print('    %-22s retirable x%.2f   trades x%.2f   PF %.2f -> %.2f'
          % (LIBF.get(f, f), (c['ret'] / a['ret']) if a['ret'] else 0,
             (c['tr'] or 0) / (a['tr'] or 1), a['pf'] or 0, c['pf'] or 0))
print()

# --- le verdict
print('  === LA REGLE ECRITE AVANT DE LANCER ===')
ret = []
for n in CEL:
    if n == 'a_h00':
        continue
    if all(M[f][n]['ret'] > M[f]['a_h00']['ret'] for f in F):
        ret.append(n)
print('    battent le temoin sur LES DEUX semaines : %s'
      % (', '.join(ret) if ret else 'AUCUNE'))
if ret:
    print('    -> a verifier sur plusieurs mois AVANT d annoncer quoi que ce soit')
print()
print('    tenues : %s' % ', '.join('%.1f j' % M[F[0]][n]['j'] for n in CEL[:4]))
print('    (toutes a 7,0 j = le critere de la tenue est AVEUGLE sur une semaine)')
