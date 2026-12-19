#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Le signal survivant face a son seul obstacle : le cout.

    python tools/cassure_btc_cout.py

L ETAT DE LA QUESTION

BTC, cassure des 20 bougies jouee a l envers, M5, juillet a decembre 2026 :
  brut   +0,1048 R, permutation p = 0,0002, survit a Holm sur 21 tests ;
  2e moitie jamais vue : +0,1461, IC [+0,071 ; +0,222], p = 0,0002 ;
  NET    -0,1348 R  ->  en le jouant tel quel, on perd.
L avantage est reel. Ce qui le tue est un COUT : le spread prend 24 % de 1 R en
moyenne (18 % en mediane -- l ecart entre les deux dit que la moyenne est
dominee par les entrees au stop le plus serre).

DEUX LEVIERS, TOUS DEUX PRE-SPECIFIES, AUCUN BALAYAGE

1. LE FILTRE DE SPREAD DEJA PROUVE. L EA refuse une entree quand le spread
   depasse InpMaxSpreadSLPct = 12 % du stop. Ce filtre a ete mesure UTILE
   independamment le 2026.11.29 (sans lui : 1 350 trades a -0,0945 R et 19,8 %
   de drawdown ; avec : 1 055 a -0,0717 R et 11,6 %). On applique la MEME
   valeur, pas une valeur choisie ici.

2. LA TIMEFRAME. Le spread est fixe en dollars ; 1 R grandit avec la
   timeframe. Les bougies M15, M30 et H1 sont AGREGEES depuis les memes
   bougies M5 -- aucune donnee nouvelle, aucune refenetrage : la fenetre, le
   signal et la regle de sortie sont identiques.

HONNETETE SUR LA MULTIPLICITE

Cela ajoute 1 + 3 = 4 tests. Ils portent tous sur LE MEME signal et sont
motives par une mesure de cout, pas par la recherche d un meilleur chiffre.
Chaque resultat est donne avec sa 2e moitie, qui n a servi a rien choisir.
"""
import collections
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as B   # noqa: E402

ALEA = np.random.default_rng(20261202)
N_PERM = 4000
MAX_SPREAD_SL_PCT = 12.0          # valeur de l EA, prouvee utile ailleurs
D0 = datetime(2026, 7, 1, tzinfo=timezone.utc)
D1 = datetime(2026, 12, 2, tzinfo=timezone.utc)
MILIEU = D0 + (D1 - D0) / 2
POINT = 0.01


def agrege(d, n):
    """Agrege n bougies M5 en une. Les bougies sont regroupees sur l horloge
    (une bougie M30 commence a une minute multiple de 30), sinon le decoupage
    depend du debut du fichier et le signal ne serait pas reproductible."""
    pas = 5 * n
    paquets = collections.OrderedDict()
    for i, ts in enumerate(d['t']):
        cle = (int(ts.timestamp()) // (pas * 60)) * (pas * 60)
        paquets.setdefault(cle, []).append(i)
    t, o, h, l, c, sp = [], [], [], [], [], []
    for cle, idx in paquets.items():
        if len(idx) < n:                 # bougie incomplete (ouverture, fermeture)
            continue
        t.append(datetime.fromtimestamp(cle, timezone.utc))
        o.append(d['o'][idx[0]]); h.append(d['h'][idx].max())
        l.append(d['l'][idx].min()); c.append(d['c'][idx[-1]])
        sp.append(d['sp'][idx[-1]])      # spread a la cloture, celui qu on paierait
    return {'t': t, 'o': np.array(o), 'h': np.array(h), 'l': np.array(l),
            'c': np.array(c), 'sp': np.array(sp)}


def ecart(a, b, cle='R'):
    return B.ecart_h(a, b, cle)


def perm_p(j, h, cle='R'):
    reel = ecart(j, h, cle)
    par_h = collections.defaultdict(lambda: ([], []))
    for x in j:
        par_h[x['h']][0].append(x[cle])
    for x in h:
        par_h[x['h']][1].append(x[cle])
    com = [k for k in par_h if len(par_h[k][0]) >= 2 and len(par_h[k][1]) >= 2]
    if not com:
        return float('nan'), float('nan')
    na = sum(len(par_h[k][0]) for k in com)
    poids = {k: len(par_h[k][0]) / na for k in com}
    paq = {k: np.array(par_h[k][0] + par_h[k][1], float) for k in com}
    nk = {k: len(par_h[k][0]) for k in com}
    plus = 0
    for _ in range(N_PERM):
        e = 0.0
        for k in com:
            v = paq[k][ALEA.permutation(paq[k].size)]
            e += poids[k] * (v[:nk[k]].mean() - v[nk[k]:].mean())
        if e >= reel:
            plus += 1
    return reel, (plus + 1) / (N_PERM + 1)


def cellule(d, filtre_spread):
    atr = B.atr_wilder(d['h'], d['l'], d['c'], 14)
    S = B.signaux(d, atr)
    jeu = [x for x in B.joue(d, atr, POINT, S['cassure 20 inversee']) if D0 <= x['ts'] < D1]
    haz = [x for x in B.joue(d, atr, POINT, B.hasard(d, atr)) if D0 <= x['ts'] < D1]
    if filtre_spread:
        # Le filtre doit s appliquer aux DEUX populations, sinon on comparerait
        # un signal filtre a un hasard non filtre.
        seuil = MAX_SPREAD_SL_PCT / 100.0
        jeu = [x for x in jeu if (x['R'] - x['Rn']) <= seuil]
        haz = [x for x in haz if (x['R'] - x['Rn']) <= seuil]
    return jeu, haz


def resume(nom, jeu, haz):
    if len(jeu) < 60 or len(haz) < 60:
        print('  %-26s %5d entrees : trop peu pour evaluer' % (nom, len(jeu)))
        return None
    eb, pb = perm_p(jeu, haz)
    lob, hib = B.ic_ecart(jeu, haz)
    nb = float(np.mean([x['R'] for x in jeu]))
    nn = float(np.mean([x['Rn'] for x in jeu]))
    hn = float(np.mean([x['Rn'] for x in haz]))
    cout = nb - nn
    j2 = [x for x in jeu if x['ts'] >= MILIEU]
    h2 = [x for x in haz if x['ts'] >= MILIEU]
    e2, p2 = perm_p(j2, h2) if min(len(j2), len(h2)) >= 40 else (float('nan'), float('nan'))
    print('  %-26s %5d  brut %+7.4f  IC [%+.4f ; %+.4f]  p %.4f | NET %+7.4f (cout %.3f R, %.1f %%)'
          ' | hasard net %+7.4f | 2e moitie %+7.4f p %.4f'
          % (nom, len(jeu), nb, lob, hib, pb, nn, cout, 100 * cout, hn, e2, p2))
    return {'nom': nom, 'n': len(jeu), 'brut': nb, 'net': nn, 'cout': cout,
            'p': pb, 'net_hasard': hn, 'e2': e2, 'p2': p2}


def main():
    chemin = r'C:\MT5_work\bougies\BTCUSD_M5.csv'
    if not os.path.exists(chemin):
        print('bougies introuvables :', chemin)
        return 1
    base = B.charge(chemin)

    print('=' * 150)
    print('BTC, CASSURE 20 BOUGIES INVERSEE -- le signal survivant face au cout')
    print('=' * 150)
    print()
    print('LEVIER 1 : le filtre de spread de l EA (spread <= %.0f %% du stop), applique aux DEUX populations'
          % MAX_SPREAD_SL_PCT)
    lignes = []
    for etiq, f in (('M5, sans filtre', False), ('M5, avec le filtre', True)):
        j, h = cellule(base, f)
        r = resume(etiq, j, h)
        if r:
            lignes.append(r)

    print()
    print('LEVIER 2 : la meme chose en montant en timeframe (bougies agregees depuis les memes M5)')
    for n, nom in ((3, 'M15'), (6, 'M30'), (12, 'H1')):
        d = agrege(base, n)
        for suff, f in ((', sans filtre', False), (', avec le filtre', True)):
            j, h = cellule(d, f)
            r = resume(nom + suff, j, h)
            if r:
                lignes.append(r)

    print()
    print('=' * 150)
    print('LECTURE')
    print('=' * 150)
    gagnants = [x for x in lignes if x['net'] > 0]
    if gagnants:
        g = max(gagnants, key=lambda x: x['net'])
        print('  Configurations dont le NET absolu est positif : %s'
              % ', '.join('%s (%+.4f R)' % (x['nom'], x['net']) for x in gagnants))
        print('  Meilleure : %s, net %+.4f R sur %d entrees, 2e moitie %+.4f (p %.4f).'
              % (g['nom'], g['net'], g['n'], g['e2'], g['p2']))
        print()
        print('  A VERIFIER AVANT D Y CROIRE : ces %d configurations sont %d tests de plus.'
              % (len(lignes), len(lignes)))
        print('  Un net positif sur la 2e moitie, avec un p qui tient, est le seul')
        print('  argument qui compte ici -- le reste a servi a choisir.')
    else:
        print('  AUCUNE configuration ne rend un NET absolu positif.')
        print('  Le cout depasse l avantage partout, meme en montant en timeframe')
        print('  et meme avec le filtre de spread. L avantage est reel et')
        print('  inexploitable chez ce courtier a ces conditions.')
    print()
    print('  Rappel de la difference entre deux questions qu on confond vite :')
    print('   - "le signal bat-il le hasard ?" se juge sur l ECART (le hasard paie le meme spread) ;')
    print('   - "gagne-t-on de l argent ?" se juge sur le NET ABSOLU. C est celui-la qui paye.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
