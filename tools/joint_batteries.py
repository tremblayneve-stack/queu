#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLASSER SUR LE PIRE DES DEUX FENETRES, et non sur la meilleure.

Pourquoi ce fichier existe. L etage 1 de la batterie a montre un defaut de
methode plus grave que le choix des parametres : sur la fenetre de calibration
2026-04 a 2026-08, le drawdown de TOUTES les cellules reste entre 0,3 et 1,5 %
-- alors que les MEMES reglages donnent **61 %** sur 2026-08 a 2026-12. Cette
fenetre ne met donc pas la grille sous contrainte, et calibrer dessus ne peut
pas trouver un reglage robuste : tout y parait bon.

Et la section 24.2 a mesure que les deux fenetres sont presque indiscernables
du point de vue du marche (net -7,5 % contre -6,2 %, excursions de 270 et 322
ATR). Donc on ne peut pas savoir a l avance dans quel regime on se trouve : la
seule chose utile a optimiser est la **stabilite**.

Ce script joint les deux batteries par cellule et classe sur le **PIRE** des
deux resultats. Une configuration retenue ainsi est celle qui survit aux deux
periodes, pas celle qui brille sur l une.
"""
import csv
import io
import os
import sys


def charge(dos):
    p = os.path.join(dos, 'batterie.csv')
    if not os.path.exists(p):
        return None, None
    with io.open(p, encoding='utf-8', errors='replace') as f:
        rows = list(csv.DictReader(f, delimiter=';'))
    if not rows:
        return None, None
    cles = [k for k in rows[0]
            if k not in ('cellule', 'entrees', 'net', 'pf', 'dd_equity_pct',
                         'pire_trade', 'palier_max', 'fois_au_max', 'recup')]
    return dict((r['cellule'], r) for r in rows), cles


def main():
    a = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\resultats\batt2_calib'
    b = sys.argv[2] if len(sys.argv) > 2 else r'C:\MT5_work\resultats\batt2_conf'
    A, cles = charge(a)
    B, _ = charge(b)
    if not A or not B:
        print('ABANDON : lancer d abord lit_batterie.py sur chacun des deux dossiers.')
        return 1

    communes = sorted(set(A) & set(B))
    if not communes:
        print('ABANDON : aucune cellule commune aux deux batteries.')
        return 1

    print('JOINTURE DES DEUX FENETRES -- classement sur le PIRE des deux')
    print('=' * 126)
    print('  fenetre A : %s' % a)
    print('  fenetre B : %s' % b)
    print('  %d cellules communes' % len(communes))
    print()
    print('  Une configuration qui brille sur une fenetre et s effondre sur l autre')
    print('  n est pas un reglage : c est un tirage. On classe donc sur le pire.')
    print()

    L = []
    for k in communes:
        x, y = A[k], B[k]
        try:
            na, nb = float(x['net']), float(y['net'])
            da, db = float(x['dd_equity_pct']), float(y['dd_equity_pct'])
            ea, eb = int(x['entrees']), int(y['entrees'])
            pa, pb = int(x['palier_max']), int(y['palier_max'])
        except (TypeError, ValueError):
            continue
        L.append(dict(cellule=k, params=[x[c] for c in cles],
                      netA=na, netB=nb, ddA=da, ddB=db, entA=ea, entB=eb,
                      palA=pa, palB=pb, pire_net=min(na, nb), pire_dd=max(da, db),
                      somme=na + nb))
    if not L:
        print('aucune cellule exploitable.')
        return 1

    L.sort(key=lambda z: (-z['pire_net'], z['pire_dd']))
    print('    %-6s %s %8s %8s %9s %9s %8s %8s %11s %9s'
          % ('cell', ' '.join('%-15s' % c for c in cles), 'entr. A', 'entr. B',
             'net A $', 'net B $', 'DD A %', 'DD B %', 'PIRE net $', 'PIRE DD %'))
    for z in L:
        print('    %-6s %s %8d %8d %+9.0f %+9.0f %8.2f %8.2f %+11.0f %9.2f'
              % (z['cellule'], ' '.join('%-15s' % p for p in z['params']),
                 z['entA'], z['entB'], z['netA'], z['netB'], z['ddA'], z['ddB'],
                 z['pire_net'], z['pire_dd']))

    bons = [z for z in L if z['pire_net'] > 0]
    print()
    if bons:
        z = bons[0]
        print('  %d cellule(s) positive(s) sur LES DEUX fenetres.' % len(bons))
        print('  La meilleure : %s  ->  %s' % (z['cellule'],
              ', '.join('%s = %s' % (c, p) for c, p in zip(cles, z['params']))))
        print('    net %+.0f $ et %+.0f $, drawdown %.2f %% et %.2f %%, palier max %d et %d'
              % (z['netA'], z['netB'], z['ddA'], z['ddB'], z['palA'], z['palB']))
        print()
        print('  ATTENTION : deux fenetres de quatre mois ne font pas une preuve. Cette')
        print('  configuration a survecu a deux periodes, dont une qui mettait la grille')
        print('  a 61 %% de drawdown aux reglages d origine. C est une amelioration')
        print('  mesuree, pas un avantage demontre.')
    else:
        print('  AUCUNE cellule n est positive sur les deux fenetres.')
        print('  Le meilleur compromis perd %+.0f $ sur sa pire fenetre.' % L[0]['pire_net'])
        print('  Conclusion a dire tel quel : la batterie n a pas trouve de reglage')
        print('  qui tienne. Le parametre reduit le risque ; il ne cree pas d avantage.')

    with io.open(os.path.join(b, 'jointure.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['cellule'] + cles + ['entrees_A', 'entrees_B', 'net_A', 'net_B',
                                         'dd_A', 'dd_B', 'palier_max_A', 'palier_max_B',
                                         'pire_net', 'pire_dd'])
        for z in L:
            w.writerow([z['cellule']] + z['params'] +
                       [z['entA'], z['entB'], '%.2f' % z['netA'], '%.2f' % z['netB'],
                        '%.2f' % z['ddA'], '%.2f' % z['ddB'], z['palA'], z['palB'],
                        '%.2f' % z['pire_net'], '%.2f' % z['pire_dd']])
    print()
    print('  tableau ecrit dans %s' % os.path.join(b, 'jointure.csv'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
