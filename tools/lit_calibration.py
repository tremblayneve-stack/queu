#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LIRE UNE GRILLE DE CALIBRATION : le classement, et surtout la dispersion.

Un classement seul ne dit rien. Ce qui dit quelque chose, c est de savoir si le
meilleur sort du lot : si les 108 cellules rendent toutes a peu pres la meme
chose, le maximum est du bruit ; si la distribution est large, le maximum est
surtout le maximum d un echantillon.

Ce fichier rend donc, pour chaque critere, le meilleur ET la distribution
complete. Et il repete la seule phrase qui compte : **ce tableau n est pas un
resultat**. Il sert a choisir une configuration, qui devra ensuite etre jouee
sur une fenetre qu il n a pas vue, en ticks reels, contre un temoin apparie en
direction.

Le critere de choix est le **facteur de recuperation** (net / plus fort
drawdown) et non le solde final : la section 13.2 du registre a prouve que le
solde final est un mauvais critere -- il classait 4e et 5e deux EA a 18,3 % et
22,7 % de drawdown.

Comptage PAR POSITION, pas par « trade » du rapport : les fermetures
partielles y sont comptees comme des trades (section 19.35).
"""
import collections
import csv
import io
import os
import re
import sys

import numpy as np


def texte(p):
    s = io.open(p, encoding='utf-16-le', errors='replace').read()
    if s.count(chr(0)) > len(s) / 4:
        s = io.open(p, encoding='utf-8', errors='replace').read()
    return s


def nombre(t, cle, large=30):
    m = re.search(re.escape(cle) + r'\s*:?\s*([-\d\u00a0 .,]+)', t)
    if not m:
        return float('nan')
    try:
        return float(re.sub(r'[^\d.-]', '', m.group(1).replace(' ', '')))
    except ValueError:
        return float('nan')


def lis_cellule(dossier, ea):
    h = os.path.join(dossier, ea + '.htm')
    j = os.path.join(dossier, ea + '.log.txt')
    if not os.path.exists(h):
        return None
    t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', texte(h)))
    m = re.search(r'Profit Trades\s*\(% of total\):\s*([\d\u00a0 ]+)\s*\(', t)
    gagn = int(re.sub(r'\D', '', m.group(1))) if m else 0
    dd = re.search(r'Equity Drawdown Maximal\s*:?\s*[-\d\u00a0 .,]+\(([\d.]+)%', t)
    pos = part = 0
    longs = float('nan')
    if os.path.exists(j):
        s = texte(j)
        pos = len(re.findall(r'>>> SIGNAL', s))
        part = len(re.findall(r'Sortie partielle', s))
        d = re.findall(r'>>> SIGNAL \w+ \| dir=(\w+)', s)
        if d:
            longs = 100.0 * d.count('LONG') / len(d)
    net = nombre(t, 'Total Net Profit')
    ddp = float(dd.group(1)) if dd else float('nan')
    return {
        'pos': pos, 'part': part, 'longs': longs, 'net': net,
        'pf': nombre(t, 'Profit Factor'), 'ddpct': ddp,
        'recup': (net / (ddp / 100.0 * 10000.0)) if (ddp and ddp > 0) else float('nan'),
        'taux': (100.0 * (gagn - part) / pos) if pos else float('nan'),
        'esp': (net / pos) if pos else float('nan'),
    }


def main():
    dos = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\resultats\calib'
    ea = sys.argv[2] if len(sys.argv) > 2 else 'ConfluenceEA_NAS100'
    carte = os.path.join(dos, 'cellules.csv')
    if not os.path.exists(carte):
        print('carte des cellules absente : %s' % carte)
        return 1
    lignes = []
    with io.open(carte, encoding='utf-8', errors='replace') as f:
        for r in csv.DictReader(f, delimiter=';'):
            d = lis_cellule(os.path.join(dos, r['cellule']), ea)
            if d is None:
                continue
            d.update({k: v for k, v in r.items()})
            lignes.append(d)
    if not lignes:
        print('aucune cellule lisible dans %s' % dos)
        return 1

    print('GRILLE DE CALIBRATION : %d cellules lues dans %s' % (len(lignes), dos))
    print('=' * 122)
    print('  CE TABLEAU N EST PAS UN RESULTAT. Il sert a CHOISIR une configuration,')
    print('  qui devra ensuite etre jouee sur une fenetre qu il n a pas vue, en ticks')
    print('  reels, contre un temoin apparie en direction.')
    print()

    bons = [x for x in lignes if x['pos'] >= 30 and np.isfinite(x['recup'])]
    bons.sort(key=lambda x: -x['recup'])
    print('  LES DIX MEILLEURES PAR FACTEUR DE RECUPERATION (net / drawdown)')
    print('    %-8s %-5s %-5s %-5s %-5s %6s %8s %10s %6s %7s %8s'
          % ('cellule', 'ADX', 'conf', 'SL', 'TP', 'pos.', '% longs', 'net $', 'PF', 'DD %', 'recup'))
    for x in bons[:10]:
        print('    %-8s %-5s %-5s %-5s %-5s %6d %7.1f %% %+10.0f %6.2f %7.2f %8.2f'
              % (x['cellule'], x['InpAdxThreshold'], x['InpMinConfluence'],
                 x['InpSL_ATR'], x['InpTP_ATR'], x['pos'], x['longs'],
                 x['net'], x['pf'], x['ddpct'], x['recup']))

    print()
    print('  LA DISTRIBUTION, qui dit si le meilleur sort du lot')
    for nom, cle in (('net $', 'net'), ('PF', 'pf'), ('facteur de recup.', 'recup'),
                     ('positions', 'pos'), ('% longs', 'longs')):
        v = np.array([x[cle] for x in bons], float)
        v = v[np.isfinite(v)]
        if not v.size:
            continue
        print('    %-20s min %+9.2f  25e %+9.2f  median %+9.2f  75e %+9.2f  max %+9.2f'
              % (nom, v.min(), np.percentile(v, 25), np.median(v),
                 np.percentile(v, 75), v.max()))
    v = np.array([x['net'] for x in bons], float)
    print()
    print('    cellules a net positif : %d sur %d (%.0f %%)'
          % ((v > 0).sum(), v.size, 100.0 * (v > 0).mean()))
    print('    le maximum est a %.2f ecarts-types de la moyenne de la grille'
          % ((v.max() - v.mean()) / v.std(ddof=1)))
    print()
    print('    Si la part de cellules positives est proche de 100 %%, le resultat tient')
    print('    au signal et non au reglage. Si elle est proche de 50 %%, le maximum est')
    print('    surtout le maximum d un echantillon.')

    print()
    print('  EFFET DE CHAQUE PARAMETRE, pris seul (mediane du net par valeur)')
    for k in ('InpAdxThreshold', 'InpMinConfluence', 'InpSL_ATR', 'InpTP_ATR'):
        par = collections.defaultdict(list)
        for x in bons:
            par[x[k]].append(x['net'])
        bout = '  '.join('%s : %+.0f' % (v, np.median(par[v])) for v in sorted(par))
        print('    %-18s %s' % (k, bout))
    print()
    print('    Un parametre dont la mediane varie peu ne sert a rien ; un parametre')
    print('    dont elle varie beaucoup est aussi celui par lequel on se surajuste.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
