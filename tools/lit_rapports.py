#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LES CHIFFRES DU RAPPORT MT5, pour n importe quel EA.

Pourquoi ce fichier existe. `tools/lit_batterie.py` compte les entrees en
lisant le commentaire des transactions (`CSG A<n>` / `CSG V<n>`), convention
propre a CANAL_SCALP_GRID. Pour tout autre EA il annonce donc **0 entree** et
met la cellule hors du tableau, alors qu elle a tres bien trade. Mesure du
2026-12-04 : FvgLiquidityEngine faisait 9 a 14 trades et le lecteur affichait 0.

Ici on ne reconstruit rien : on lit le rapport HTML que MT5 ecrit lui-meme.
Ses chiffres (facteur de profit, recul, Sharpe) sont ceux du testeur.

    python tools/lit_rapports.py C:\\MT5_work\\resultats\\fvgle_bal FvgLiquidityEngine

Bibliotheque standard uniquement.
"""
import csv
import glob
import io
import os
import re
import sys

CLES = ('Total Net Profit', 'Profit Factor', 'Total Trades', 'Balance Drawdown Maximal',
        'Sharpe Ratio', 'Expected Payoff', 'Short Trades (won %)', 'Long Trades (won %)')


def texte(p):
    """Un rapport MT5 peut etre en UTF-16, en UTF-8 ou dans la page ANSI."""
    b = io.open(p, 'rb').read()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return b.decode('utf-16', 'replace')
    if b[:3] == b'\xef\xbb\xbf':
        return b[3:].decode('utf-8', 'replace')
    for enc in ('utf-8', 'cp1252'):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode('cp1252', 'replace')


def cellules(p):
    t = re.sub(r'<[^>]+>', '\t', texte(p))
    t = re.sub(r'[ \xa0]+', ' ', t)
    return [x.strip() for x in t.split('\t') if x.strip()]


def valeur(cell, cle):
    for i, x in enumerate(cell):
        if x.rstrip(':').lower() == cle.lower():
            return cell[i + 1] if i + 1 < len(cell) else ''
    return ''


def nombre(s):
    """'108.50', '49.37 (0.49%)', '7 (85.71%)' -> float du premier nombre."""
    m = re.search(r'-?[\d]+(?:\.\d+)?', (s or '').replace(' ', ''))
    return float(m.group(0)) if m else float('nan')


def pourcent(s):
    m = re.search(r'\(([\d.]+)%\)', s or '')
    return float(m.group(1)) if m else float('nan')


def reglages(dossier):
    """cellules.csv : cellule;param1;param2... -> {cellule: {param: valeur}}"""
    p = os.path.join(dossier, 'cellules.csv')
    if not os.path.exists(p):
        return {}, []
    with io.open(p, encoding='utf-8-sig', newline='') as f:
        rd = list(csv.reader(f, delimiter=';'))
    if not rd:
        return {}, []
    tete = [x.strip() for x in rd[0]][1:]
    out = {}
    for r in rd[1:]:
        if r:
            out[r[0].strip()] = dict(zip(tete, [x.strip() for x in r[1:]]))
    return out, tete


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    dossier = sys.argv[1]
    ea = sys.argv[2] if len(sys.argv) > 2 else None
    regl, tete = reglages(dossier)

    lignes = []
    for d in sorted(glob.glob(os.path.join(dossier, 'c[0-9]*'))):
        nom = os.path.basename(d)
        rap = glob.glob(os.path.join(d, (ea + '.htm') if ea else '*.htm'))
        if not rap:
            lignes.append((nom, None))
            continue
        c = cellules(rap[0])
        v = {k: valeur(c, k) for k in CLES}
        lignes.append((nom, v))

    print('RAPPORTS MT5 : %s' % dossier)
    print('=' * 124)
    if not lignes:
        print('  aucune cellule.')
        return 1
    entete = '  %-6s' % 'cell'
    for k in tete:
        entete += ' %-18s' % k
    entete += ' %8s %9s %7s %8s %8s %9s' % ('trades', 'net $', 'PF', 'recul %', 'Sharpe', 'gain moy')
    print(entete)

    bons = []
    for nom, v in lignes:
        l = '  %-6s' % nom
        for k in tete:
            l += ' %-18s' % regl.get(nom, {}).get(k, '?')
        if v is None:
            print(l + '   rapport absent (la passe a echoue)')
            continue
        n = int(nombre(v['Total Trades'])) if v['Total Trades'] else 0
        net = nombre(v['Total Net Profit'])
        pf = nombre(v['Profit Factor'])
        dd = pourcent(v['Balance Drawdown Maximal'])
        sh = nombre(v['Sharpe Ratio'])
        ga = nombre(v['Expected Payoff'])
        print(l + ' %8d %+9.2f %7.2f %8.2f %8.2f %+9.2f' % (n, net, pf, dd, sh, ga))
        bons.append((nom, n, net, pf))

    if bons:
        print()
        pos = [x for x in bons if x[2] > 0]
        print('  %d cellule(s) sur %d a net positif.' % (len(pos), len(bons)))
        nmin = min(x[1] for x in bons)
        nmax = max(x[1] for x in bons)
        print('  Nombre de trades : de %d a %d.' % (nmin, nmax))
        if nmax < 30:
            print()
            print('  AVERTISSEMENT : moins de 30 trades dans chaque cellule. A ce')
            print('  compte-la, le facteur de profit et le net sont dominees par le')
            print('  hasard de quelques trades. Ce tableau ne peut servir qu a CHOISIR,')
            print('  et seulement si le choix tient sur une autre fenetre.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
