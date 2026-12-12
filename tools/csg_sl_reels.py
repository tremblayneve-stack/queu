#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LES SL PANIER QUI SE SONT VRAIMENT PRODUITS : LES GARDE-FOUS LES AURAIENT-ILS EVITES ?

Deux commandes.

1. extraire : lit l historique REEL du compte (CSV ecrit par le script MT5
   `MQL5/Scripts/Queu/ExportDealsCSG.mq5`) et retrouve chaque SL panier :
   des positions de la grille (commentaire « CSG A<n> » ou « CSG V<n> ») fermees
   ensemble (moins de 60 s d ecart) pour une perte totale d au moins --seuil $.
   Ecrit la liste des evenements (debut du panier, heure du stop, perte, palier).

       python tools/csg_sl_reels.py extraire --deals deals_csg.csv --sortie sl_reels.csv

2. lire : lit les backtests rejoues sur chaque evenement (`tools/csg_sl_reels.ps1`,
   un dossier e<NN>_<variante> par evenement et par variante) et dit, pour chaque
   garde-fou, si la perte autour de l evenement aurait ete evitee ou diminuee.

       python tools/csg_sl_reels.py lire --evenements sl_reels.csv --dossier C:\\MT5_work\\resultats\\v2g_sl

LE PIEGE A CONNAITRE. Juger un filtre UNIQUEMENT sur les jours ou on a perdu le
fait toujours paraitre bon : un robot qui ne trade pas ne perd jamais. Ce test
dit si un garde-fou AURAIT PU aider sur ces pertes ; c est la mesure sur les
periodes completes (`tools/csg_garde.ps1`) qui dit ce qu il coute les autres
jours. Un garde-fou n est retenu que s il passe les DEUX.
"""
import argparse
import collections
import csv
import datetime as dt
import glob
import io
import os
import re
import sys

EA = 'CANAL_SCALP_GRID_V2G'
GROUPE_S = 60            # positions fermees a moins de 60 s = un meme panier
AUTOUR_AVANT_H = 1.0     # fenetre « autour de l evenement » : du debut du panier - 1 h ...
AUTOUR_APRES_H = 2.0     # ... a l heure du stop + 2 h
RE_CSG = re.compile(r'^CSG\s*([AV])(\d+)')


def lire_texte(p):
    b = io.open(p, 'rb').read()
    if b[:3] == b'\xef\xbb\xbf':
        return b[3:].decode('utf-8', 'replace')
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return b.decode('utf-16', 'replace')
    try:
        return b.decode('utf-8')
    except UnicodeDecodeError:
        return b.decode('latin-1', 'replace')


def heure(s):
    s = s.strip()
    for f in ('%Y.%m.%d %H:%M:%S', '%Y.%m.%d %H:%M', '%Y-%m-%d %H:%M:%S'):
        try:
            return dt.datetime.strptime(s, f)
        except ValueError:
            pass
    raise ValueError('heure illisible : %r' % s)


def nombre(s):
    s = re.sub(r'[\s\u00a0]', '', s or '')
    return float(s) if s not in ('', '-') else 0.0


def grouper(sorties):
    """sorties = [(heure, ...)] triees : coupe des qu il y a plus de GROUPE_S secondes d ecart."""
    groupes, cur = [], []
    for d in sorties:
        if cur and (d[0] - cur[-1][0]).total_seconds() > GROUPE_S:
            groupes.append(cur)
            cur = []
        cur.append(d)
    if cur:
        groupes.append(cur)
    return groupes


# --------------------------------------------------------------- extraire
def extraire_evenements(lignes, seuil, magic=None):
    entrees, sorties = {}, collections.defaultdict(list)
    for r in lignes:
        if magic is not None and int(r['magic']) != magic:
            continue
        pos = r['position']
        if r['entry'] == 'in':
            m = RE_CSG.match(r['comment'].strip())
            if m:
                entrees[pos] = dict(t=heure(r['time']), sym=r['symbol'], cote=m.group(1),
                                    palier=int(m.group(2)), vol=float(r['volume']),
                                    com=float(r['commission'] or 0))
        else:
            sorties[pos].append(r)
    evs = []
    par_sym = collections.defaultdict(list)
    for pos, rs in sorties.items():
        if pos not in entrees:
            continue
        for r in rs:
            net = float(r['profit']) + float(r['commission'] or 0) + float(r['swap'] or 0)
            par_sym[entrees[pos]['sym']].append((heure(r['time']), pos, net))
    for sym, ss in par_sym.items():
        ss.sort()
        for g in grouper(ss):
            poss = sorted(set(p for _, p, _ in g))
            net = sum(n for _, _, n in g) + sum(entrees[p]['com'] for p in poss)
            if net > -seuil:
                continue
            evs.append(dict(symbole=sym, debut=min(entrees[p]['t'] for p in poss), stop=g[-1][0],
                            positions=len(poss), lots=round(sum(entrees[p]['vol'] for p in poss), 2),
                            palier_max=max(entrees[p]['palier'] for p in poss),
                            cotes=''.join(sorted(set(entrees[p]['cote'] for p in poss))),
                            perte=round(net, 2)))
    evs.sort(key=lambda e: e['stop'])
    return evs


def ecrire_evenements(evs, p):
    with io.open(p, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['num', 'symbole', 'debut', 'stop', 'du', 'au', 'positions', 'lots', 'palier_max', 'cotes', 'perte'])
        for i, e in enumerate(evs, 1):
            du = e['debut'].date()
            au = e['stop'].date() + dt.timedelta(days=1)      # le testeur s arrete au debut du jour « au »
            w.writerow([i, e['symbole'], e['debut'].strftime('%Y.%m.%d %H:%M:%S'),
                        e['stop'].strftime('%Y.%m.%d %H:%M:%S'), du.strftime('%Y.%m.%d'),
                        au.strftime('%Y.%m.%d'), e['positions'], '%.2f' % e['lots'], e['palier_max'],
                        e['cotes'], '%.2f' % e['perte']])


def lire_evenements(p):
    with io.open(p, encoding='utf-8') as f:
        out = []
        for r in csv.DictReader(f, delimiter=';'):
            r['num'] = int(r['num'])
            r['debut'], r['stop'] = heure(r['debut']), heure(r['stop'])
            r['perte'] = float(r['perte'])
            out.append(r)
        return out


# --------------------------------------------------------------- lire les backtests
def transactions_rapport(p):
    """Sorties d un rapport de testeur MT5 : [(heure, net)]."""
    s = lire_texte(p)
    out = []
    for L in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S):
        c = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', L, re.S)]
        if len(c) >= 13 and re.match(r'^\d{4}\.\d\d\.\d\d', c[0]) and c[4] in ('out', 'in/out'):
            out.append((heure(c[0]), nombre(c[8]) + nombre(c[9]) + nombre(c[10])))
    return out


def bilan(trs, ev, seuil):
    a = ev['debut'] - dt.timedelta(hours=AUTOUR_AVANT_H)
    b = ev['stop'] + dt.timedelta(hours=AUTOUR_APRES_H)
    autour = sum(n for t, n in trs if a <= t <= b)
    pire = 0.0
    for g in grouper(sorted(trs)):
        if a <= g[-1][0] <= b:
            pire = min(pire, sum(n for _, n in g))
    return dict(autour=autour, total=sum(n for _, n in trs), pire=pire,
                reproduit=pire <= -seuil / 2.0)


def lire(evs, dossier, seuil):
    variantes = sorted(set(re.sub(r'^e\d+_', '', os.path.basename(d))
                           for d in glob.glob(os.path.join(dossier, 'e*_*'))),
                       key=lambda v: int(v.split('_')[0]))
    if not variantes:
        print('Aucune passe trouvee dans %s' % dossier)
        return 1
    res = {}
    for ev in evs:
        for v in variantes:
            p = os.path.join(dossier, 'e%02d_%s' % (ev['num'], v), EA + '.htm')
            if os.path.exists(p):
                res[(ev['num'], v)] = bilan(transactions_rapport(p), ev, seuil)
    print('SL PANIER REELS REJOUES  (perte « autour » = du debut du panier - %.0f h au stop + %.0f h)'
          % (AUTOUR_AVANT_H, AUTOUR_APRES_H))
    print('=' * 100)
    reproduits = []
    for ev in evs:
        r0 = res.get((ev['num'], '0_sans'))
        etat = 'PAS DE PASSE' if r0 is None else ('reproduit' if r0['reproduit'] else 'NON REPRODUIT')
        print('  #%02d %s  %s -> %s  %d pos. palier %d  perte reelle %8.2f $  | backtest sans garde-fou : %s%s'
              % (ev['num'], ev['symbole'], ev['debut'].strftime('%Y.%m.%d %H:%M'), ev['stop'].strftime('%H:%M'),
                 int(ev['positions']), int(ev['palier_max']), ev['perte'], etat,
                 '' if r0 is None else ' (%.2f $)' % r0['autour']))
        if r0 is not None and r0['reproduit']:
            reproduits.append(ev)
    print()
    if not reproduits:
        print('VERDICT : aucun SL panier n est reproduit par le backtest sans garde-fou. On ne peut')
        print('rien dire des garde-fous sur ces evenements (reglages changes depuis ? positions ouvertes')
        print('avant le debut de la fenetre ?). Rien d autre ne doit etre lu.')
        return 2
    print('Sur les %d evenement(s) REPRODUIT(S) seulement :' % len(reproduits))
    print('  %-24s %12s %12s %8s %8s %8s' % ('garde-fou', 'perte $', 'gain vs 0', 'evites', 'reduits', 'pires'))
    for v in variantes:
        tot = gain = 0.0
        evite = reduit = pire = n = 0
        for ev in reproduits:
            r, r0 = res.get((ev['num'], v)), res[(ev['num'], '0_sans')]
            if r is None:
                continue
            n += 1
            tot += r['autour']
            gain += r['autour'] - r0['autour']
            if r['pire'] > -seuil / 2.0:
                evite += 1
            elif r['autour'] > r0['autour'] * 0.75:
                reduit += 1
            elif r['autour'] < r0['autour'] - 1.0:
                pire += 1
        print('  %-24s %12.2f %12.2f %5d/%-2d %5d/%-2d %5d/%-2d' % (v, tot, gain, evite, n, reduit, n, pire, n))
    print()
    print('« evites » = plus de SL panier autour de l evenement ; « reduits » = perte diminuee d au moins')
    print('25 % ; « pires » = perte plus grande. Rappel : ce test ne regarde QUE les jours de perte. Un')
    print('garde-fou utile ici doit aussi tenir sur les periodes completes (tools/lit_csg_garde.py).')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sp = ap.add_subparsers(dest='cmd', required=True)
    e = sp.add_parser('extraire')
    e.add_argument('--deals', required=True)
    e.add_argument('--sortie', required=True)
    e.add_argument('--seuil', type=float, default=20.0, help='perte minimale d un SL panier, en $')
    e.add_argument('--magic', type=int, default=None)
    e.add_argument('--max', type=int, default=10, help='garder les N plus recents')
    l = sp.add_parser('lire')
    l.add_argument('--evenements', required=True)
    l.add_argument('--dossier', required=True)
    l.add_argument('--seuil', type=float, default=20.0)
    a = ap.parse_args(argv)
    if a.cmd == 'extraire':
        with io.open(a.deals, encoding='utf-8-sig', errors='replace') as f:
            lignes = list(csv.DictReader(f, delimiter=';'))
        evs = extraire_evenements(lignes, a.seuil, a.magic)
        print('%d SL panier trouves (perte >= %.0f $)' % (len(evs), a.seuil))
        if len(evs) > a.max:
            print('  on garde les %d plus recents' % a.max)
            evs = evs[-a.max:]
        for i, ev in enumerate(evs, 1):
            print('  #%02d %s  %s -> %s  %d positions, %.2f lots, palier %d, %s  %.2f $'
                  % (i, ev['symbole'], ev['debut'], ev['stop'].strftime('%H:%M:%S'), ev['positions'],
                     ev['lots'], ev['palier_max'], ev['cotes'], ev['perte']))
        ecrire_evenements(evs, a.sortie)
        print('ECRIT %s' % a.sortie)
        return 0
    return lire(lire_evenements(a.evenements), a.dossier, a.seuil)


if __name__ == '__main__':
    sys.exit(main())
