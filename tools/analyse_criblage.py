#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Analyse les journaux du criblage : le solde final ne suffit pas.

    python tools/analyse_criblage.py

POURQUOI LE SOLDE FINAL NE VEUT RIEN DIRE

Deux lignes du criblage le montrent d un coup : CANAL_FIBO_V2 finit a 28 077 $
sur un depot de 10 000, et POVIA_Pro_v5_regime a 0,83 $. Ce sont tres
probablement les deux faces du MEME mecanisme -- une progression de lots sans
plafond -- observee a deux moments differents. L un a eu la serie favorable,
l autre pas.

On reconstruit donc, pour chaque robot, ce que le solde final cache :
  - la COURBE D EQUITE et le drawdown maximal : un +181 % obtenu en risquant
    la ruine ne vaut pas un +12 % obtenu a plat ;
  - la PROGRESSION DES LOTS : si le lot double apres une perte, c est une
    martingale, et son rendement passe est sans valeur predictive -- la ruine
    n est pas un risque, c est une echeance ;
  - le NOMBRE DE TRADES : un robot a 4 trades ne dit rien, quel que soit son
    resultat ;
  - le solde a 10 000,00 exactement = ZERO trade. A ecarter, pas a classer.

CE QUE CE SCRIPT NE FAIT PAS

Il ne classe pas. Il decrit. Le classement ne vient qu apres le controle de
nullite -- ce que le meilleur de 27 vaut quand aucun robot n a d avantage.
"""
import csv
import glob
import io
import os
import re
import sys
from collections import defaultdict

DOSSIER = r'C:\MT5_work\resultats\criblage'
LISTE = r'C:\MT5_work\resultats\criblage_liste.csv'
DEPOT = 10000.0

RE_DEAL = re.compile(r'deal #(\d+) (buy|sell) ([\d.]+) (\S+) at ([\d.]+) done')
RE_SOLDE = re.compile(r'final balance ([\d.]+)')
RE_SORTIE = re.compile(r'(stop loss|take profit) triggered')


def lit(chemin):
    for enc in ('utf-16', 'utf-16-le', 'utf-8'):
        try:
            t = io.open(chemin, encoding=enc, errors='replace').read()
            if t.count('\n') > 2:
                return t
        except (OSError, UnicodeError):
            continue
    return ''


def analyse(chemin):
    t = lit(chemin)
    m = RE_SOLDE.search(t)
    solde = float(m.group(1)) if m else float('nan')

    lots, deals = [], 0
    for mm in RE_DEAL.finditer(t):
        deals += 1
        lots.append(float(mm.group(3)))

    # Courbe d equite : le journal du testeur imprime le solde apres chaque
    # operation de sortie seulement dans certains cas. A defaut, on reconstruit
    # le drawdown a partir des lignes "balance" quand elles existent.
    soldes = [float(x) for x in re.findall(r'balance[: ]+([\d.]+)', t)]
    dd = 0.0
    if len(soldes) > 2:
        sommet = soldes[0]
        for s in soldes:
            sommet = max(sommet, s)
            if sommet > 0:
                dd = max(dd, (sommet - s) / sommet * 100.0)

    # Signature de martingale : le lot grossit-il par paliers multiplicatifs ?
    mult_max = 0.0
    hausses = 0
    for a, b in zip(lots, lots[1:]):
        if a > 0 and b > a * 1.4:
            hausses += 1
            mult_max = max(mult_max, b / a)
    return {'solde': solde, 'deals': deals,
            'lot_min': min(lots) if lots else 0.0,
            'lot_max': max(lots) if lots else 0.0,
            'lot_ratio': (max(lots) / min(lots)) if lots and min(lots) > 0 else 0.0,
            'hausses_lot': hausses, 'mult_max': mult_max,
            'dd': dd, 'octets': os.path.getsize(chemin)}


def main():
    meta = {r['ea']: r for r in csv.DictReader(io.open(LISTE, encoding='utf-8'), delimiter=';')}
    res = []
    for f in sorted(glob.glob(os.path.join(DOSSIER, '*.log.txt'))):
        nom = os.path.basename(f)[:-8]
        a = analyse(f)
        a['ea'] = nom
        a['symbole'] = meta.get(nom, {}).get('symbole', '?')
        a['tf'] = meta.get(nom, {}).get('timeframe', '?')
        a['origine'] = meta.get(nom, {}).get('origine', '?')
        a['rendement'] = 100.0 * (a['solde'] - DEPOT) / DEPOT
        res.append(a)

    muets = [x for x in res if x['deals'] == 0]
    actifs = [x for x in res if x['deals'] > 0]

    print('=' * 132)
    print('CRIBLAGE : CE QUE LE SOLDE FINAL CACHE  (%d EA, 2026.08.01 -> 2026.12.01)' % len(res))
    print('=' * 132)
    print()
    print('%d EA N ONT PRIS AUCUN TRADE -- a ecarter, pas a classer :' % len(muets))
    for x in sorted(muets, key=lambda x: x['ea']):
        print('   %-32s %-12s %-5s  solde %9.2f' % (x['ea'][:32], x['symbole'], x['tf'], x['solde']))
    print()
    print('=' * 132)
    print('LES %d EA QUI ONT TRADE' % len(actifs))
    print('=' * 132)
    print('%-30s %-11s %-5s %7s %9s %8s %7s %7s %6s %s'
          % ('EA', 'symbole', 'tf', 'trades', 'rendement', 'draw.', 'lot min', 'lot max',
             'x lot', 'signature'))
    for x in sorted(actifs, key=lambda x: -x['rendement']):
        sig = []
        if x['lot_ratio'] >= 8:
            sig.append('LOTS x%.0f' % x['lot_ratio'])
        if x['hausses_lot'] >= 10 and x['mult_max'] >= 1.8:
            sig.append('MARTINGALE probable')
        if x['solde'] < 0.05 * DEPOT:
            sig.append('COMPTE RUINE')
        if x['deals'] < 20:
            sig.append('trop peu de trades')
        print('%-30s %-11s %-5s %7d %+8.1f %% %7.1f %% %7.2f %7.2f %6.0f %s'
              % (x['ea'][:30], x['symbole'], x['tf'], x['deals'], x['rendement'],
                 x['dd'], x['lot_min'], x['lot_max'], x['lot_ratio'], ', '.join(sig)))

    print()
    print('=' * 132)
    print('LECTURE')
    print('=' * 132)
    print('  "x lot" est le rapport entre le plus gros et le plus petit lot pris. Un robot')
    print('  qui risque toujours le meme pourcentage a un rapport proche de 1 a 3. Au-dela')
    print('  de 8, la taille de position suit les PERTES et non le capital : le rendement')
    print('  passe ne predit alors rien, et la ruine n est pas un risque mais une echeance.')
    print()
    print('  Le drawdown est reconstruit depuis les lignes de solde du journal. Quand le')
    print('  journal n en imprime pas, il vaut 0 et ne doit PAS etre lu comme "sans risque".')

    out = os.path.join(r'C:\MT5_work\resultats', 'criblage_resume.csv')
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['ea', 'symbole', 'tf', 'origine', 'deals',
                                          'solde', 'rendement', 'dd', 'lot_min', 'lot_max',
                                          'lot_ratio', 'hausses_lot', 'mult_max', 'octets'],
                           delimiter=';', extrasaction='ignore')
        w.writeheader()
        for x in sorted(res, key=lambda x: x['ea']):
            w.writerow(x)
    print()
    print('  resume ecrit dans %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
