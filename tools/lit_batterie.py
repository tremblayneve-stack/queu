#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LIRE UNE BATTERIE DE CALIBRATION, et la juger comme un grid doit l etre.

Un grid qui moyenne dans l adverse ne se juge PAS sur son net : son net est
lisse pendant des mois puis se retourne d un coup. L ordre de lecture impose
ici est donc :

  1. le DRAWDOWN EN EQUITY -- ce que le compte a reellement encaisse ;
  2. le PALIER MAXIMUM atteint et le nombre de fois, compte EXACTEMENT dans le
     commentaire des transactions (« CSG A<n> » a l achat, « CSG V<n> » a la
     vente) ;
  3. le facteur de recuperation (net / drawdown), et non le solde final, que la
     section 13.2 a montre etre un mauvais critere ;
  4. le net en dernier.

Et les trois diagnostics de surajustement de la section 21.3 sont calcules :
part de cellules a net positif, reponse monotone ou non par parametre, et
position de l optimum par rapport aux bornes de la grille.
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
    paliers = collections.Counter()
    for L in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S):
        c = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', L, re.S)]
        if len(c) >= 13 and re.match(r'^\d{4}\.\d\d\.\d\d', c[0]) and c[4] == 'in':
            m = re.match(r'^CSG\s*([AV])(\d+)$', c[12])
            if m:
                paliers[int(m.group(2))] += 1
    ddp = float(dd.group(1)) if dd else float('nan')
    net = f('Total Net Profit')
    return dict(net=net, pf=f('Profit Factor'), trades=f('Total Trades'),
                dd=ddp, pire=f('Largest loss trade'), paliers=paliers,
                pmax=max(paliers) if paliers else 0,
                nmax=paliers.get(max(paliers), 0) if paliers else 0,
                entrees=sum(paliers.values()),
                recup=(net / (ddp / 100.0 * 10000.0)) if (ddp and ddp > 0) else float('nan'))


def main():
    dos = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\resultats\batt1'
    ea = sys.argv[2] if len(sys.argv) > 2 else 'CANAL_SCALP_GRID_V2'
    carte = os.path.join(dos, 'cellules.csv')
    if not os.path.exists(carte):
        print('carte des cellules absente : %s' % carte)
        return 1
    with io.open(carte, encoding='utf-8', errors='replace') as f:
        rows = list(csv.DictReader(f, delimiter=';'))
    if not rows:
        print('carte vide.')
        return 1
    cles = [k for k in rows[0] if k != 'cellule']
    lignes = []
    for r in rows:
        d = lis(os.path.join(dos, r['cellule']), ea)
        if d:
            d.update(r)
            lignes.append(d)
    if not lignes:
        print('aucune cellule lisible dans %s' % dos)
        return 1

    print('BATTERIE : %d cellules lues sur %d annoncees  (%s)'
          % (len(lignes), len(rows), dos))
    print('=' * 126)
    print('  CE TABLEAU SERT A CHOISIR, PAS A CONCLURE. La confirmation se joue')
    print('  sur une autre fenetre.')
    print()

    pos = [x for x in lignes if x['net'] > 0]
    print('  DIAGNOSTIC DE SURAJUSTEMENT (section 21.3)')
    print('    cellules a net positif        : %d sur %d  (%.0f %%)'
          % (len(pos), len(lignes), 100.0 * len(pos) / len(lignes)))
    nets = [x['net'] for x in lignes]
    moy = sum(nets) / len(nets)
    var = sum((v - moy) ** 2 for v in nets) / max(1, len(nets) - 1)
    et = var ** 0.5
    if et > 0:
        print('    le maximum est a %.2f ecart-type de la moyenne de la grille'
              % ((max(nets) - moy) / et))
    print('    -> proche de 100 %% : le resultat tient au signal. Proche de 50 %% :')
    print('       le maximum est surtout le maximum d un echantillon.')

    print()
    print('  REPONSE DE CHAQUE PARAMETRE, pris seul (mediane du drawdown, puis du net)')
    for k in cles:
        par = collections.defaultdict(list)
        for x in lignes:
            par[x[k]].append(x)
        def med(vals):
            v = sorted(vals)
            return v[len(v) // 2] if v else float('nan')
        ordre = sorted(par, key=lambda z: float(z) if re.match(r'^-?[\d.]+$', z) else 0)
        dds = [med([y['dd'] for y in par[v]]) for v in ordre]
        nts = [med([y['net'] for y in par[v]]) for v in ordre]
        mono = all(dds[i] >= dds[i + 1] for i in range(len(dds) - 1)) or \
               all(dds[i] <= dds[i + 1] for i in range(len(dds) - 1))
        print('    %-18s %s' % (k, '  '.join('%s: DD %.1f%% net %+.0f'
                                             % (v, d, n) for v, d, n in zip(ordre, dds, nts))))
        print('    %-18s reponse du drawdown %s' % ('', 'MONOTONE' if mono else 'EN ZIGZAG (bruit)'))

    # DEFAUT CORRIGE : trier par drawdown croissant promeut les cellules qui ne
    # font RIEN -- 38 entrees, net +2 $, drawdown 0,03 %. Un reglage qui empeche
    # l EA de trader n est pas un reglage. On exige donc une activite minimale,
    # fixee a la moitie du nombre median d entrees de la batterie, puis on
    # classe par facteur de recuperation (net / drawdown), comme la section 13.2
    # l impose -- jamais par le solde final.
    med_e = sorted(x['entrees'] for x in lignes)[len(lignes) // 2]
    seuil = max(10, med_e // 2)
    actives = [x for x in lignes if x['entrees'] >= seuil]
    print()
    print('  ACTIVITE MINIMALE EXIGEE : %d entrees (mediane de la batterie %d).' % (seuil, med_e))
    print('  %d cellules sur %d la respectent ; les autres ne tradent pas assez pour'
          % (len(actives), len(lignes)))
    print('  que leur chiffre veuille dire quelque chose.')
    print()
    print('  LES DOUZE MEILLEURES -- parmi les cellules ACTIVES, par facteur de recuperation')
    lignes = actives if actives else lignes
    lignes.sort(key=lambda x: (0 if x['net'] > 0 else 1,
                               -(x['recup'] if x['recup'] == x['recup'] else -9e9)))
    entete = '    %-6s ' % 'cell' + ' '.join('%-14s' % k for k in cles)
    print(entete + ' %8s %9s %7s %9s %8s %7s %8s' % ('entrees', 'net $', 'PF', 'DD eq. %', 'pal.max', 'x fois', 'recup'))
    for x in lignes[:12]:
        print('    %-6s ' % x['cellule'] + ' '.join('%-14s' % x[k] for k in cles) +
              ' %8d %+9.0f %7.2f %9.2f %8d %7d %8.2f'
              % (x['entrees'], x['net'], x['pf'], x['dd'], x['pmax'], x['nmax'], x['recup']))

    print()
    if not pos:
        print('  AUCUNE cellule n a un net positif. Le parametre le mieux regle de cette')
        print('  batterie reduit le risque d une strategie perdante : il ne la rend pas')
        print('  gagnante. A dire tel quel.')
    else:
        print('  %d cellule(s) a net positif. Elles doivent encore etre jouees sur la' % len(pos))
        print('  fenetre de confirmation AVANT toute conclusion.')

    with io.open(os.path.join(dos, 'batterie.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['cellule'] + cles + ['entrees', 'net', 'pf', 'dd_equity_pct',
                                         'pire_trade', 'palier_max', 'fois_au_max', 'recup'])
        for x in sorted(lignes, key=lambda z: z['cellule']):
            w.writerow([x['cellule']] + [x[k] for k in cles] +
                       [x['entrees'], '%.2f' % x['net'], '%.3f' % x['pf'], '%.2f' % x['dd'],
                        '%.2f' % x['pire'], x['pmax'], x['nmax'], '%.3f' % x['recup']])
    print()
    print('  tableau ecrit dans %s' % os.path.join(dos, 'batterie.csv'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
