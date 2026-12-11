#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lit les trois grilles x deux sorties, et isole l effet de la SORTIE.

La seule colonne qui repond a la question du proprietaire est ECART : a
grille identique, e1 (80 % a la mediane + runner) moins e2 (100 % a la
bordure opposee). Tout le reste est du contexte.

Rappel inscrit dans la sortie : 2026.08-12 est une fenetre BRULEE, elle a
servi a choisir des reglages dans les sections 24 et 25. Une cellule positive
sur les deux fenetres n a donc ete confirmee qu UNE fois.
"""
import glob
import html
import os
import re
import sys

EA = 'CANAL_SCALP_GRID_V2G'
GRILLES = (('g1x3', 'x3 sur 6 crans (la sienne)', 20.05),
           ('g2x2', 'x2 sur 4 crans (base B/C)', 0.49),
           ('g3fix', 'lots fixes (version D)', 2.06))
SORTIES = (('e1med', '80 % mediane + runner'), ('e2bord', '100 % bordure opposee'),
           ('e3med100', '100 % a la mediane'))
REFS = (('refB', 'version B publiee'), ('refC', 'version C publiee'))


def toks(p):
    t = open(p, encoding='utf-16', errors='replace').read()
    return [x.strip() for x in html.unescape(re.sub(r'<[^>]+>', '\n', t)).split('\n') if x.strip()]


def val(T, cle):
    for i, x in enumerate(T):
        if x.rstrip(':') == cle:
            return T[i + 1] if i + 1 < len(T) else None
    return None


def num(s):
    if s is None:
        return None
    m = re.match(r'^\s*(-?[\d \u00a0\u202f]+(?:\.\d+)?)', s)
    return float(re.sub(r'[ \u00a0\u202f]', '', m.group(1))) if m else None


def lis(base, fen, cell):
    d = os.path.join(base, 'f%s_%s' % (fen, cell))
    p = os.path.join(d, EA + '.htm')
    if not os.path.isfile(p):
        return None
    T = toks(p)
    dd = val(T, 'Equity Drawdown Maximal')
    m = re.search(r'\(([\d.]+)%\)', dd) if dd else None
    tr = val(T, 'Total Trades')
    return {'net': num(val(T, 'Total Net Profit')),
            'dd': float(m.group(1)) if m else None,
            'pf': num(val(T, 'Profit Factor')),
            'tr': int(num(tr)) if num(tr) is not None else 0,
            'gag': val(T, 'Profit Trades (% of total)') or '?'}


def main(argv=None):
    a = (argv or sys.argv[1:])
    base = a[0] if a else r'C:\MT5_work\resultats\csg_grille_sortie'
    liste = os.path.join(base, 'liste.csv')
    print('  CONTROLE liste.csv (piege de la section 47) :')
    print('    ' + (open(liste).read().strip().replace('\n', ' | ') if os.path.isfile(liste) else 'ABSENTE'))
    print()
    fens = sorted({os.path.basename(d)[1:9] for d in glob.glob(os.path.join(base, 'f*_*'))})
    if not fens:
        print('  aucune passe'); return 1
    for fen in fens:
        brulee = fen.startswith('20260801')
        print('  ===== fenetre %s.%s %s =====' % (fen[:4], fen[4:6], '(BRULEE : a servi a choisir)' if brulee else '(aveugle)'))
        print('  %-28s %10s %8s %7s %7s %14s' % ('cellule', 'net $', 'DD %', 'PF', 'trades', 'gagnantes'))
        print('  ' + '-' * 80)
        for gn, gl, btc in GRILLES:
            got = {}
            for en, el in SORTIES:
                r = lis(base, fen, '%s_%s' % (gn, en))
                got[en] = r
                if r:
                    print('  %-28s %+10.0f %8.2f %7.2f %7d %14s'
                          % ('%s / %s' % (gn, en), r['net'], r['dd'] or 0, r['pf'] or 0, r['tr'], r['gag']))
                else:
                    print('  %-28s %s' % ('%s / %s' % (gn, en), 'MANQUANTE'))
            A, B, C = got.get('e1med'), got.get('e2bord'), got.get('e3med100')
            if A and C:
                print('  %-28s %+10.0f %8.2f %7s %7d   <- ECART e1 moins e3 (mediane 100 %%)'
                      % ('  e1 moins e3', A['net'] - C['net'], (A['dd'] or 0) - (C['dd'] or 0),
                         '', A['tr'] - C['tr']))
            if A and B:
                print('  %-28s %+10.0f %8.2f %7s %7d   <- ECART de la SORTIE (%s, %.2f BTC)'
                      % ('  e1 moins e2', A['net'] - B['net'], (A['dd'] or 0) - (B['dd'] or 0),
                         '', A['tr'] - B['tr'], gl, btc))
            print()
        for rn, rl in REFS:
            r = lis(base, fen, rn)
            if r:
                print('  %-28s %+10.0f %8.2f %7.2f %7d %14s   (couches melees)'
                      % (rl, r['net'], r['dd'] or 0, r['pf'] or 0, r['tr'], r['gag']))
        print()
    print('  La colonne ECART est la seule qui reponde a la question posee :')
    print('  a grille identique, garder jusqu a la bordure opposee (e2) vaut-il')
    print('  mieux que le 80/20 a la mediane (e1) ? Un ECART positif = e1 gagne.')
    print()
    print('  Et une cellule qui gagne sur les deux fenetres n est confirmee qu UNE')
    print('  fois : 2026.08-12 a deja servi a choisir des reglages (sections 24, 25).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
