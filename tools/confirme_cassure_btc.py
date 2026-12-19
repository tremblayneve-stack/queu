#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Confirmation du signal sur l'historique ANTERIEUR a sa decouverte.

    python tools/confirme_cassure_btc.py

LE PRINCIPE, ET IL N Y A QU UN SEUL PRINCIPE

Le signal a ete choisi parmi 33 cellules sur juillet-decembre 2026. Tout ce qui
precede le 1er juillet 2026 n a joue AUCUN role dans ce choix. On rejoue donc le
signal a l identique sur 2023-2026 : meme regle, meme stop, meme objectif, meme
duree, meme reference au hasard, meme appariement horaire. RIEN n est retouche.

Si l avantage tient sur 3,5 ans qui n ont servi a rien choisir, il est reel.
S il disparait, il etait une propriete de ces cinq mois-la.

On decoupe aussi par semestre : un avantage reel n a pas besoin d etre stable,
mais s il ne vient que d un seul semestre sur sept, ce n est pas un avantage,
c est un evenement.
"""
import collections
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as B   # noqa: E402

ALEA = np.random.default_rng(20261202)
N_PERM = 5000
POINT = 0.01
CIBLE = 'cassure 20 inversee'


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


def ic(v):
    a = np.asarray(v, float)
    m = a[ALEA.integers(0, a.size, (20000, a.size))].mean(axis=1)
    return float(np.quantile(m, .025)), float(np.quantile(m, .975))


def main():
    chemin = r'C:\MT5_work\bougies_avant\BTCUSD_M5.csv'
    if not os.path.exists(chemin):
        print('bougies introuvables :', chemin)
        return 1
    d = B.charge(chemin)
    atr = B.atr_wilder(d['h'], d['l'], d['c'], 14)
    S = B.signaux(d, atr)
    # On s arrete AVANT la fenetre de decouverte, bord inclusif cote gauche.
    fin = datetime(2026, 7, 1, tzinfo=timezone.utc)
    jeu = [x for x in B.joue(d, atr, POINT, S[CIBLE]) if x['ts'] < fin]
    haz = [x for x in B.joue(d, atr, POINT, B.hasard(d, atr)) if x['ts'] < fin]

    print('=' * 112)
    print('CONFIRMATION HORS ECHANTILLON -- BTC, %s' % CIBLE)
    print('=' * 112)
    print('  periode : %s -> %s (le signal a ete choisi sur juillet-decembre 2026, exclu ici)'
          % (d['t'][0].strftime('%Y.%m.%d'), fin.strftime('%Y.%m.%d')))
    print('  %d bougies M5 | %d entrees du signal | %d entrees au hasard'
          % (len(d['c']), len(jeu), len(haz)))
    if len(jeu) < 200:
        print('  trop peu d entrees pour conclure')
        return 1

    print()
    print('  --- RAPPEL : ce que la fenetre de decouverte avait donne ---')
    print('    brut +0,1048 R, IC [+0,053 ; +0,159], p = 0,0002, 4 865 entrees')
    print('    2e moitie de cette fenetre : +0,1461, p = 0,0002')

    print()
    print('  --- LE MEME SIGNAL, SUR 3,5 ANS QUI N ONT RIEN CHOISI ---')
    for etiq, cle in (('BRUT (structure)', 'R'), ('NET, spread retire', 'Rn')):
        e, p = perm_p(jeu, haz, cle)
        lo, hi = B.ic_ecart(jeu, haz, cle)
        v = 'AVANTAGE CONFIRME' if lo > 0 else ('DESAVANTAGE' if hi < 0 else 'AUCUN AVANTAGE')
        print('    %-20s ecart %+7.4f  IC [%+.4f ; %+.4f]  p = %.5f  -> %s'
              % (etiq, e, lo, hi, p, v))
    nb = float(np.mean([x['R'] for x in jeu]))
    nn = float(np.mean([x['Rn'] for x in jeu]))
    lon, hin = ic([x['Rn'] for x in jeu])
    print('    niveau net ABSOLU du signal : %+.4f R  IC [%+.4f ; %+.4f]  -> %s'
          % (nn, lon, hin, 'GAGNE' if lon > 0 else ('PERD' if hin < 0 else 'indistinguable de zero')))
    print('    (brut %+.4f, le spread prend %.3f R soit %.1f %%)' % (nb, nb - nn, 100 * (nb - nn)))

    print()
    print('  --- PAR SEMESTRE : un avantage qui ne vient que d un semestre est un evenement ---')
    print('    %-12s %8s %12s %26s %10s' % ('semestre', 'n', 'ecart brut', 'IC 95 %', 'p'))
    sem = collections.defaultdict(list)
    for x in jeu:
        sem['%d-S%d' % (x['ts'].year, 1 if x['ts'].month <= 6 else 2)].append(x)
    semh = collections.defaultdict(list)
    for x in haz:
        semh['%d-S%d' % (x['ts'].year, 1 if x['ts'].month <= 6 else 2)].append(x)
    positifs = 0
    total = 0
    for k in sorted(sem):
        a, b = sem[k], semh.get(k, [])
        if len(a) < 100 or len(b) < 100:
            print('    %-12s %8d   (effectif trop faible)' % (k, len(a)))
            continue
        e, p = perm_p(a, b)
        lo, hi = B.ic_ecart(a, b)
        total += 1
        if e > 0:
            positifs += 1
        print('    %-12s %8d %+12.4f   [%+.4f ; %+.4f] %10.4f' % (k, len(a), e, lo, hi, p))
    print()
    print('    %d des %d semestres evaluables ont un ecart positif.' % (positifs, total))
    print('    Le hasard en donnerait environ la moitie, soit %d.' % (total // 2))

    print()
    print('  --- LE COUT A-T-IL CHANGE AVEC LE TEMPS ? ---')
    print('    (le spread du courtier n est pas une constante de la nature)')
    for k in sorted(sem):
        a = sem[k]
        if len(a) < 100:
            continue
        c = [x['R'] - x['Rn'] for x in a]
        print('    %-12s spread = %.1f %% de 1 R en mediane, %.1f %% en moyenne'
              % (k, 100 * float(np.median(c)), 100 * float(np.mean(c))))
    return 0


if __name__ == '__main__':
    sys.exit(main())
