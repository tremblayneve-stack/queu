#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AVANT / APRES LE CORRECTIF DES STOPS.

Section 85 a montre que toutes les passes de banc anterieures au 17 decembre ont
tourne SANS AUCUN STOP sur les runners. Ce lecteur met les deux series cote a
cote, cellule par cellule et fenetre par fenetre, sur le GAIN RETIRABLE.

Il ne tranche rien tout seul : il imprime les quatre conditions, et c est la
regle pre-enregistree du jour qui decide.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rejuge import passes            # noqa: E402

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = r'C:\MT5_work\resultats'


def cle(nom):
    """f20260401_v2g_35_gardien200  ->  ('20260401', '35_gardien200')

    Le prefixe v2g_ n est pas dans les noms d avant : l ancien lanceur le
    retirait. On le retire des deux cotes, sinon aucune passe ne se croise.
    """
    n = nom.lstrip('f')
    c = n[9:]
    if c.startswith('v2g_'):
        c = c[4:]
    return n[:8], c


def charge(batterie):
    d = {}
    for nom, m in passes(os.path.join(BASE, batterie)):
        f, c = cle(nom)
        d[(f, c)] = m
    return d


def table(avant, apres, titre, temoin):
    A, B = charge(avant), charge(apres)
    communs = sorted(set(A) & set(B))
    if not communs:
        print('  %s : aucune passe commune (%d avant, %d apres)' % (titre, len(A), len(B)))
        return
    fenetres = sorted({f for f, _ in communs})
    cells = sorted({c for _, c in communs})

    print('=== %s : LE GAIN RETIRABLE, avant et apres le correctif ===' % titre)
    print()
    for f in fenetres:
        print('  --- fenetre %s.%s ---' % (f[:4], f[4:6]))
        print('  %-26s %10s %10s %9s   %s'
              % ('cellule', 'AVANT', 'APRES', 'ecart', 'tenue j'))
        for c in cells:
            a, b = A.get((f, c)), B.get((f, c))
            if not a or not b:
                continue
            ga, gb = a.get('gain'), b.get('gain')
            ja = (a.get('bars') or 0) * 5 / 1440.0
            jb = (b.get('bars') or 0) * 5 / 1440.0
            print('  %-26s %10s %10s %9s   %5.1f -> %5.1f%s'
                  % (c,
                     ('%+.0f' % ga) if ga is not None else '?',
                     ('%+.0f' % gb) if gb is not None else '?',
                     ('%+.0f' % (gb - ga)) if (ga is not None and gb is not None) else '?',
                     ja, jb,
                     '  RUINE' if (b.get('ddpct') or 0) >= 100 else ''))
        print()

    # condition 1 : chaque cellule contre le temoin, sur chaque fenetre
    print('  --- condition 1 : battre le temoin sur CHAQUE fenetre ---')
    for c in cells:
        if c == temoin:
            continue
        n = ok = 0
        det = []
        for f in fenetres:
            a, b = B.get((f, temoin)), B.get((f, c))
            if not a or not b or a.get('gain') is None or b.get('gain') is None:
                continue
            n += 1
            r = b['gain'] / a['gain'] if a['gain'] else float('nan')
            det.append('%.2fx' % r)
            if b['gain'] > a['gain']:
                ok += 1
        print('  %-26s %d / %d      %s' % (c, ok, n, '  '.join(det)))
    print()

    # condition 3 : le classement tient-il d une fenetre a l autre ?
    print('  --- condition 3 : le classement tient-il ? ---')
    ordres = {}
    for f in fenetres:
        d = [(c, B[(f, c)]['gain']) for c in cells
             if (f, c) in B and B[(f, c)].get('gain') is not None]
        ordres[f] = [c for c, _ in sorted(d, key=lambda x: -x[1])]
        print('  %s.%s : %s' % (f[:4], f[4:6], ' > '.join(ordres[f])))
    vals = list(ordres.values())
    print('  classements identiques ? %s'
          % ('OUI' if all(v == vals[0] for v in vals) else 'NON -- l ordre change'))
    print()

    # et le meme classement AVANT, pour voir si le correctif l a deplace
    print('  --- le classement AVANT le correctif, pour comparer ---')
    for f in fenetres:
        d = [(c, A[(f, c)]['gain']) for c in cells
             if (f, c) in A and A[(f, c)].get('gain') is not None]
        o = [c for c, _ in sorted(d, key=lambda x: -x[1])]
        chg = '' if o == ordres.get(f) else '   <- DEPLACE par le correctif'
        print('  %s.%s : %s%s' % (f[:4], f[4:6], ' > '.join(o), chg))
    print()


def main():
    table('praff', 'praff2', 'LE SEUIL DU BIAIS DU GARDIEN', 'r00_temoin')
    print()
    table('p2gard', 'p2gard2', 'LES PERIODES DU GARDIEN', '0_sans')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
