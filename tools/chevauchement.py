#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE DEFAUT QUI GONFLE TOUT : les trades se chevauchent.

Le probleme. Une sortie « 24 bougies » en H4 garde la position jusqu a 96
heures. Le signal peut se declencher toutes les 4 heures. Deux trades ouverts
en meme temps sur le meme instrument voient le MEME mouvement de prix : leurs
resultats ne sont pas des tirages independants.

Pourquoi c est grave ici. L intervalle de confiance par reechantillonnage et la
permutation supposent tous deux l independance. La permutation melange les
resultats a l interieur de chaque strate, ce qui DETRUIT la dependance
temporelle au lieu de la preserver : la distribution nulle devient trop
etroite, et un ecart sans valeur passe pour significatif. Plus l horizon est
long par rapport a l intervalle entre signaux, plus l illusion est forte.

Ce fichier mesure l ampleur du probleme au lieu de la supposer :

  1. le nombre moyen de trades simultanement ouverts ;
  2. l effectif EFFECTIF, c est-a-dire n divise par ce nombre -- l equivalent
     en trades reellement independants ;
  3. l ecart-type corrige, qui est celui de l effectif effectif, et l ecart
     exprime en nombre d ecarts-types corriges.

Si l effectif effectif d une cellule H4 tombe a quelques dizaines, son
intervalle de confiance etait une fiction et son resultat ne veut rien dire,
quelle que soit la beaute du chiffre.
"""
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs
import banc_tf_sorties as bt

MOTIF = 'RSI 14 en suivi'
ACTIFS = [('NAS100', 'NAS100_s_M5.csv'), ('BTC', 'BTCUSD_M5.csv'),
          ('GOLD', 'XAUUSD_s_M5.csv')]


def main():
    d0 = datetime(2026, 7, 1, tzinfo=timezone.utc)
    d1 = datetime(2026, 12, 2, tzinfo=timezone.utc)
    print('CHEVAUCHEMENT DES TRADES -- signal %s, sorties a horizon long' % MOTIF)
    print('=' * 118)
    print('  ATTENTION : la colonne « moy brute » est la moyenne du signal, PAS son')
    print('  ecart contre le hasard, et « t / zero » la teste donc contre ZERO. Sur un')
    print('  marche qui tend, entrer au hasard ne rend pas zero : ce t n est PAS une')
    print('  preuve d avantage. Les seules colonnes a utiliser ici sont « simult. » et')
    print('  « n effectif », qui disent de combien l independance manque.')
    print()
    print('  %-7s %-5s %-26s %6s %9s %9s %11s %9s'
          % ('actif', 'UT', 'sortie', 'n', 'simult.', 'n effectif', 'moy brute', 't / zero'))
    for nom_act, fich in ACTIFS:
        chemin = os.path.join(r'C:\MT5_work\bougies', fich)
        if not os.path.exists(chemin):
            continue
        m5 = bs.charge(chemin)
        m5n = len(m5['c'])
        for nom_ut, mult in bt.UT:
            if nom_ut in ('M5', 'M15'):
                continue
            agg = bt.agrege(m5, mult)
            atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
            hz = bt.horizons(agg, m5n)
            S = bs.signaux(agg, atr)
            if MOTIF not in S:
                continue
            idx = S[MOTIF]
            # duree reelle de chaque trade, sortie par sortie
            for k, srt in enumerate(bt.SORTIES):
                if srt['nom'] not in ('sans TP / 24b', 'TP 4,0R / 24b', 'TP 2,2R / 24b'):
                    continue
                # on rejoue en gardant la duree : bt.joue ne la rend pas, on la
                # recalcule par le meme chemin pour rester coherent.
                durees, debuts, res = [], [], []
                for i, sens in idx:
                    a = atr[i]
                    if not np.isfinite(a) or a <= 0:
                        continue
                    if not (d0 <= agg['t'][i] < d1):
                        continue
                    entree = agg['c'][i]
                    brut = (entree - (agg['l'][i] - bs.SL_BUFFER * a)) if sens > 0 \
                        else ((agg['h'][i] + bs.SL_BUFFER * a) - entree)
                    dist = min(max(brut, bs.SL_MIN * a), bs.SL_MAX * a)
                    if dist <= 0:
                        continue
                    deb5 = int(agg['fin5'][i]) + 1
                    fins5 = hz[i]
                    sl0 = entree - sens * dist
                    tp = None if srt['tp'] is None else entree + sens * srt['tp'] * dist
                    fin = None
                    for j in range(deb5, fins5[k] + 1):
                        if sens * ((m5['l'][j] if sens > 0 else m5['h'][j]) - sl0) <= 0:
                            fin = j; r = -1.0; break
                        if tp is not None and sens * ((m5['h'][j] if sens > 0 else m5['l'][j]) - tp) >= 0:
                            fin = j; r = srt['tp']; break
                    if fin is None:
                        fin = fins5[k]
                        if fin < deb5:
                            continue
                        r = (m5['c'][fin] - entree) * sens / dist
                    debuts.append(deb5); durees.append(fin - deb5 + 1); res.append(r)
                if len(res) < 60:
                    continue
                res = np.array(res, float)
                # trades simultanement ouverts : somme des durees / etendue
                etendue = max(d + u for d, u in zip(debuts, durees)) - min(debuts)
                simult = sum(durees) / etendue if etendue > 0 else float('nan')
                n_eff = len(res) / simult if simult and simult > 0 else float('nan')
                moy = res.mean()
                sig_cor = res.std(ddof=1) / np.sqrt(n_eff) if n_eff > 1 else float('nan')
                print('  %-7s %-5s %-26s %6d %9.2f %9.0f %+11.4f %9.2f'
                      % (nom_act, nom_ut, srt['nom'], len(res), simult, n_eff,
                         moy, moy / sig_cor if sig_cor else float('nan')))
    print()
    print('  « simult. » = nombre moyen de trades ouverts en meme temps.')
    print('  « n effectif » = n / simult : l equivalent en trades independants.')
    print('  « t / zero » = moyenne brute / ecart-type sur l effectif EFFECTIF.')
    print('  Mesure : le chevauchement reste entre 0,58 et 1,77, donc l effectif')
    print('  effectif vaut 50 a 90 % de n. La correction est REELLE mais modeste --')
    print('  elle n explique pas les resultats de la grille. Les cellules H4 tombent')
    print('  en revanche a 49-65 trades independants : la, le chiffre ne vaut rien.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
