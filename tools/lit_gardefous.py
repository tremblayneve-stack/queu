#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lit la batterie des sept garde-fous, avec la garde des comparaisons multiples.

Sept tests sur les memes donnees : si on retient "celui qui gagne", on retient
du bruit une fois sur trois environ. Donc chaque cellule est jugee sur les
DEUX moities disjointes de la periode, a part, et ne passe que si elle bat la
base sur les deux. C est la regle 2 du depot, appliquee a des fenetres courtes.
"""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lit_balayage_ecart import lis  # noqa: E402

EA = 'CANAL_SCALP_GRID_V2G'
RUINE_DD = 50.0
NOMS = {'0_base': 'la base (aucun)', '1_multatr': '1. mult. adaptatif ATR',
        '2_renforts': '2. renforts / volatilite', '3_ichi': '3. filtre Ichimoku M5',
        '4_expo': '4. plafond d exposition', '5_urgence': '5. arret urgence 10 %',
        '6_verrou': '6. verrou de bascule 1 h', '7_multdd': '7. mult. selon drawdown',
        '8_tous': 'les sept ensemble'}


def med(v):
    if not v:
        return 0.0
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def bilan(rows):
    nets = [r['net'] for _, r in rows]
    gagn = [x for x in nets if x > 0]
    ruin = [r for _, r in rows if r['dd'] >= RUINE_DD]
    return dict(n=len(rows), pc=100.0 * len(gagn) / len(rows) if rows else 0.0,
                med=med(nets), medp=med(gagn) if gagn else 0.0,
                ruine=100.0 * len(ruin) / len(rows) if rows else 0.0,
                pire=min(nets) if nets else 0.0, somme=sum(nets))


def main():
    dos = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\resultats\csg_gardefous'
    depot = float(sys.argv[2]) if len(sys.argv) > 2 else 500.0
    par = collections.OrderedDict()
    for d in sorted(glob.glob(os.path.join(dos, 'd*_*'))):
        m = re.match(r'^d(\d{8})_(\d+_\w+)$', os.path.basename(d))
        if not m:
            continue
        r = lis(d, EA)
        if r:
            par.setdefault(m.group(2), []).append((m.group(1), r))
    if not par:
        print('Aucune passe trouvee dans %s' % dos)
        return 1

    # les deux moities, decoupees par la date, a part egale
    dates = sorted({f for rows in par.values() for f, _ in rows})
    coupe = dates[len(dates) // 2]
    print()
    print('DEPOT %.0f $ | %d fenetres | moitie A avant %s, moitie B a partir de %s'
          % (depot, len(dates), coupe, coupe))
    print()
    print('  %-26s %18s %18s %9s' % ('cellule', '--- moitie A ---', '--- moitie B ---', 'verdict'))
    print('  %-26s %8s %9s %8s %9s' % ('', 'gagn.', 'mediane', 'gagn.', 'mediane'))
    print('  ' + '-' * 78)
    base = {}
    for moitie in ('A', 'B'):
        rows = [x for x in par.get('0_base', []) if (x[0] < coupe) == (moitie == 'A')]
        base[moitie] = bilan(rows) if rows else None
    for v, rows in par.items():
        a = [x for x in rows if x[0] < coupe]
        b = [x for x in rows if x[0] >= coupe]
        if not a or not b:
            continue
        ba, bb = bilan(a), bilan(b)
        if v == '0_base':
            verdict = 'reference'
        elif base['A'] and base['B']:
            mieuxA = ba['med'] > base['A']['med'] and ba['ruine'] <= base['A']['ruine']
            mieuxB = bb['med'] > base['B']['med'] and bb['ruine'] <= base['B']['ruine']
            verdict = 'RETENU' if (mieuxA and mieuxB) else ('une seule' if (mieuxA or mieuxB) else 'non')
        else:
            verdict = '?'
        print('  %-26s %7.0f%% %+9.0f %7.0f%% %+9.0f %9s'
              % (NOMS.get(v, v), ba['pc'], ba['med'], bb['pc'], bb['med'], verdict))
    print()
    print('  RETENU = mediane au-dessus de la base ET pas plus de fenetres ruinees,')
    print('           sur les DEUX moities, jugees a part. "une seule" = du bruit.')
    print()
    print('  detail par cellule, sur toute la periode :')
    print('  %-26s %5s %8s %9s %9s %8s %8s' % ('', 'fen.', 'gagn.', 'mediane', 'median+',
                                               'ruinees', 'pire'))
    for v, rows in par.items():
        t = bilan(rows)
        print('  %-26s %5d %7.0f%% %+9.0f %+9.0f %7.0f%% %+8.0f'
              % (NOMS.get(v, v), t['n'], t['pc'], t['med'], t['medp'], t['ruine'], t['pire']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
