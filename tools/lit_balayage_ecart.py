#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LIRE LE BALAYAGE DE L ECART MINIMUM AVANT RENFORT.

Le palier atteint est compte EXACTEMENT, pas estime : `CANAL_SCALP_GRID_V2`
ecrit le palier dans le commentaire de chaque transaction -- « CSG A<n> » a
l achat, « CSG V<n> » a la vente. On n a donc pas a reconstituer les positions
simultanees, il suffit de compter.

Un grid qui moyenne dans l adverse se juge sur le DRAWDOWN EN EQUITY, pas sur
le net : son net est lisse pendant des mois puis se retourne d un coup. La
colonne qui compte ici est donc « palier 6 », puis le drawdown, et seulement
ensuite le net.
"""
import collections
import csv
import glob
import io
import os
import re
import sys


def texte(p):
    b = io.open(p, 'rb').read()
    if b[:3] == b'\xef\xbb\xbf':
        return b[3:].decode('utf-8', 'replace')
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return b.decode('utf-16', 'replace')
    try:
        return b.decode('utf-8')
    except UnicodeDecodeError:
        return b.decode('latin-1', 'replace')


def lis(dossier, ea):
    p = os.path.join(dossier, ea + '.htm')
    if not os.path.exists(p):
        return None
    s = texte(p)
    t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s))

    def f(k):
        m = re.search(re.escape(k) + r'\s*:?\s*([-\d\u00a0 .,]+)', t)
        if not m:
            return float('nan')
        try:
            return float(re.sub(r'[^\d.-]', '', m.group(1).replace(' ', '')))
        except ValueError:
            return float('nan')

    dd = re.search(r'Equity Drawdown Maximal\s*:?\s*[-\d\u00a0 .,]+\(([\d.]+)%', t)
    # Paliers, comptes dans les commentaires des transactions.
    paliers = collections.Counter()
    for L in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S):
        c = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', L, re.S)]
        if len(c) >= 13 and re.match(r'^\d{4}\.\d\d\.\d\d', c[0]) and c[4] == 'in':
            m = re.match(r'^CSG\s*([AV])(\d+)$', c[12])
            if m:
                paliers[int(m.group(2))] += 1
    return dict(net=f('Total Net Profit'), pf=f('Profit Factor'),
                trades=f('Total Trades'), sharpe=f('Sharpe Ratio'),
                dd=float(dd.group(1)) if dd else float('nan'),
                pire=f('Largest loss trade'), paliers=paliers,
                pmax=max(paliers) if paliers else 0,
                p6=paliers.get(6, 0), p5=paliers.get(5, 0),
                entrees=sum(paliers.values()))


def main():
    dos = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\resultats\v2_ecart'
    ea = sys.argv[2] if len(sys.argv) > 2 else 'CANAL_SCALP_GRID_V2'
    lignes = []
    for d in sorted(glob.glob(os.path.join(dos, 'ecart*'))):
        m = re.search(r'ecart(\d+)p(\d+)$', os.path.basename(d))
        if not m:
            continue
        v = float('%s.%s' % (m.group(1), m.group(2)))
        r = lis(d, ea)
        if r:
            r['v'] = v
            lignes.append(r)
    if not lignes:
        print('aucun resultat lisible dans %s' % dos)
        return 1
    lignes.sort(key=lambda x: x['v'])

    print('BALAYAGE DE InpEcartMinAtr -- %s' % ea)
    print('=' * 112)
    print('  Un grid se juge sur le DRAWDOWN, pas sur le net. Et le but demande est')
    print('  d atteindre le palier 6 le moins souvent possible.')
    print()
    print('  %-8s %8s %9s %7s %9s %9s %8s %8s %s'
          % ('ecart', 'entrees', 'net $', 'PF', 'DD eq. %', 'pire $', 'pal. 5', 'PAL. 6', 'palier max'))
    for x in lignes:
        marque = '   <= tes reglages' if abs(x['v'] - 0.5) < 1e-9 else ''
        print('  %-8.2f %8d %+9.0f %7.2f %9.2f %+9.0f %8d %8d %10d%s'
              % (x['v'], x['entrees'], x['net'], x['pf'], x['dd'], x['pire'],
                 x['p5'], x['p6'], x['pmax'], marque))

    print()
    print('  REPARTITION DES ENTREES PAR PALIER')
    tous = sorted(set(k for x in lignes for k in x['paliers']))
    print('  %-8s %s' % ('ecart', ' '.join('%7s' % ('pal.%d' % k) for k in tous)))
    for x in lignes:
        print('  %-8.2f %s' % (x['v'], ' '.join('%7d' % x['paliers'].get(k, 0) for k in tous)))

    print()
    print('  COMMENT LIRE CE TABLEAU')
    print('    Si « palier 6 » tombe a zero mais que le net s effondre, l ecart a')
    print('    simplement empeche l EA de trader : ce n est pas une amelioration.')
    print('    Si le drawdown baisse ET que le net tient, l effet est reel.')
    print('    Et si la reponse ZIGZAGUE d une valeur a l autre au lieu de varier')
    print('    regulierement, c est du bruit -- regle de la maison, section 21.3.')
    with io.open(os.path.join(dos, 'balayage.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['ecart_min_atr', 'entrees', 'net', 'pf', 'dd_equity_pct',
                    'pire_trade', 'palier5', 'palier6', 'palier_max'])
        for x in lignes:
            w.writerow(['%.2f' % x['v'], x['entrees'], '%.2f' % x['net'], '%.3f' % x['pf'],
                        '%.2f' % x['dd'], '%.2f' % x['pire'], x['p5'], x['p6'], x['pmax']])
    print()
    print('  tableau ecrit dans %s' % os.path.join(dos, 'balayage.csv'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
