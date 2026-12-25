#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""COMPARER LES BRAS DE SORTIE DE CANAL_SCALP_GRID_V2.

Protocole : docs/PREENREGISTREMENT_CSG_SORTIE_DEUX_ETAGES.md.

Ce que ce fichier fait, et pourquoi chaque morceau existe.

1. Il lit le net et le nombre de transactions dans le rapport HTML du
   testeur, donc les chiffres de MT5, pas une reconstruction.

2. Il extrait la table des transactions et agrege le net PAR JOURNEE
   CALENDAIRE. Un EA a grille ouvre plusieurs positions sur le meme chemin de
   prix : elles ne sont pas independantes. Bootstrapper sur les transactions
   donnerait un intervalle trop etroit. On retire donc des JOURNEES entieres,
   avec remise, ce qui preserve la correlation intra-journaliere.

3. Il apparie les bras SUR LA DATE. Les bras ne voient pas les memes
   transactions (la sortie change l etat de la grille, donc les renforts),
   mais ils voient les memes journees. Une journee absente d un bras compte
   zero pour lui : c est un vrai zero, l EA n a rien gagne ce jour-la.

4. Il n annonce AUCUN gagnant. Il imprime les chiffres et rappelle la regle
   de decision. Le verdict s ecrit a la main, dans le registre.

    python tools/compare_sorties_csg.py C:\\MT5_work\\resultats\\csg_sortie calibrage

Bibliotheque standard uniquement.
"""
import glob
import io
import os
import random
import re
import sys
from collections import defaultdict

EA = 'CANAL_SCALP_GRID_V2'
TIRAGES = 10000


def texte(p):
    b = io.open(p, 'rb').read()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return b.decode('utf-16', 'replace')
    if b[:3] == b'\xef\xbb\xbf':
        return b[3:].decode('utf-8', 'replace')
    try:
        return b.decode('utf-8')
    except UnicodeDecodeError:
        return b.decode('cp1252', 'replace')


def sommaire(t):
    """Les chiffres que MT5 ecrit lui-meme, pas une reconstruction."""
    plat = re.sub(r'<[^>]+>', '\t', t)
    plat = re.sub(r'[ \xa0]+', ' ', plat)
    cel = [x.strip() for x in plat.split('\t') if x.strip()]
    out = {}
    for cle in ('Total Net Profit', 'Profit Factor', 'Total Trades',
                'Balance Drawdown Maximal', 'Expected Payoff'):
        for i, x in enumerate(cel):
            if x.rstrip(':').lower() == cle.lower():
                out[cle] = cel[i + 1] if i + 1 < len(cel) else ''
                break
    return out


def nombre(s):
    m = re.search(r'-?[\d]+(?:\.\d+)?', (s or '').replace(' ', ''))
    return float(m.group(0)) if m else float('nan')


def pourcent(s):
    """MT5 ecrit le recul '10 413.00 (99.20%)' : le pourcentage est ce qui
    compte, et c est lui qui dit si le compte a survecu. La premiere version
    de ce fichier imprimait le montant en dollars sous une colonne intitulee
    'recul %', ce qui rendait 1128.15 illisible."""
    m = re.search(r'\(([\d.]+)%\)', s or '')
    return float(m.group(1)) if m else float('nan')


def par_journee(t):
    """{date: net} sur les transactions de SORTIE, swap et commission inclus.

    Seules les lignes `out` et `out by` portent le resultat realise ; les
    lignes `in` ouvrent et valent zero. La ligne `balance` du depart est
    ignoree : ce n est pas une transaction.
    """
    i = t.find('>Deals<')
    if i < 0:
        return {}
    bloc = t[i:]
    jours = defaultdict(float)
    n = 0
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', bloc, re.S):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
        if len(tds) < 12:
            continue
        tds = [re.sub(r'<[^>]+>', '', x).replace('\xa0', ' ').strip() for x in tds]
        date = tds[0][:10]
        if not re.match(r'^\d{4}\.\d{2}\.\d{2}$', date):
            continue
        if tds[3].lower() == 'balance' or 'out' not in tds[4].lower():
            continue
        net = sum(nombre(tds[k]) if tds[k] else 0.0 for k in (8, 9, 10))
        jours[date] += net
        n += 1
    return dict(jours), n


def bootstrap(jx, jy, dates, tirages=TIRAGES):
    """IC 95 % de la difference de net TOTAL, en retirant des journees.

    On retire des journees, pas des transactions : dans une journee, les
    positions d une grille partagent le meme chemin de prix.
    """
    if not dates:
        return (float('nan'), float('nan'))
    n = len(dates)
    ecarts = []
    al = random.Random(20261205)
    for _ in range(tirages):
        s = 0.0
        for _ in range(n):
            d = dates[al.randrange(n)]
            s += jx.get(d, 0.0) - jy.get(d, 0.0)
        ecarts.append(s)
    ecarts.sort()
    return (ecarts[int(0.025 * tirages)], ecarts[int(0.975 * tirages)])


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    racine, fenetre = sys.argv[1], sys.argv[2]

    bras = {}
    for d in sorted(glob.glob(os.path.join(racine, fenetre + '_*'))):
        nom = os.path.basename(d)[len(fenetre) + 1:]
        rap = sorted(glob.glob(os.path.join(d, 'c*', EA + '.htm')))
        if not rap:
            bras[nom] = None
            continue
        cells = []
        for r in rap:
            t = texte(r)
            j, nd = par_journee(t)
            cells.append((os.path.basename(os.path.dirname(r)), sommaire(t), j, nd))
        bras[nom] = cells

    print('SORTIES DE %s : fenetre %s' % (EA, fenetre))
    print('=' * 100)
    if not bras:
        print('  aucun bras. La passe a-t-elle tourne ?')
        return 1

    print('  %-18s %-6s %8s %10s %7s %9s %8s' %
          ('bras', 'cell', 'trades', 'net $', 'PF', 'recul %', 'journees'))
    plat = {}
    for nom, cells in bras.items():
        if cells is None:
            print('  %-18s   rapport absent (la passe a echoue)' % nom)
            continue
        for cell, s, j, nd in cells:
            cle = nom if len(cells) == 1 else '%s/%s' % (nom, cell)
            plat[cle] = j
            print('  %-18s %-6s %8d %+10.2f %7.2f %9.2f %8d' % (
                nom, cell, int(nombre(s.get('Total Trades', '0'))),
                nombre(s.get('Total Net Profit', 'nan')),
                nombre(s.get('Profit Factor', 'nan')),
                pourcent(s.get('Balance Drawdown Maximal', 'nan')),
                len(j)))

    # --- les deux comparaisons pre-enregistrees ---------------------------
    a = next((v for k, v in plat.items() if k.startswith('A_')), None)
    b = next((v for k, v in plat.items() if k.startswith('B_')), None)
    c = next((v for k, v in plat.items() if k.startswith('C_') or k.startswith('D_')), None)

    if b is not None and (a is not None or c is not None):
        print()
        print('  ECARTS, bootstrap sur %d tirages de JOURNEES entieres' % TIRAGES)
        print('  (des journees, pas des transactions : dans une journee, les')
        print('   positions d une grille partagent le meme chemin de prix)')
        print()
        for nom, autre in (('B - A (contre l ancienne)', a),
                           ('B - D (apport de l etage median)', c)):
            if autre is None:
                continue
            dates = sorted(set(b) | set(autre))
            obs = sum(b.get(d, 0.0) for d in dates) - sum(autre.get(d, 0.0) for d in dates)
            lo, hi = bootstrap(b, autre, dates)
            zero = 'inclut zero' if lo <= 0 <= hi else 'EXCLUT zero'
            print('  %-34s %+9.2f $   IC95 [%+9.2f ; %+9.2f]  %s'
                  % (nom, obs, lo, hi, zero))

    print()
    print('  La regle, fixee avant la premiere passe : B n est retenue que si,')
    print('  sur la fenetre de CONFIRMATION, son net depasse celui de A ET celui')
    print('  de C, avec au moins 30 transactions. Le calibrage ne conclut rien.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
