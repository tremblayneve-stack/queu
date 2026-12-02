#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE SWAP, MESURE ET CONVERTI EN R : le poste de coût jamais regarde.

Le registre a mesure le spread (section 14.1) et montre que son coût en R
s ecroule quand l unite de temps monte (14.3). Mais il notait aussi, a chaque
fois, que le **swap** n etait pas mesure et qu il compte beaucoup plus en H1 et
H4, ou les positions passent la nuit. Ce fichier comble ce trou.

Les parametres ne sont pas estimes : ils sont lus sur le serveur PU Prime par
`MQL5/Experts/Crib/DIAG_SWAP.mq5`, dont la sortie est dans
`resultats/swap/DIAG_SWAP.log.txt`. Les trois instruments utilisent trois modes
de calcul DIFFERENTS, ce qui interdit toute regle de pouce commune :

  BTCUSD    interet annuel sur le prix courant : -20 % par an sur les LONGS,
            **0 sur les courts**. 1 lot = 1 BTC, notionnel 62 949 $, donc
            62 949 x 20 % / 360 = 34,97 $ par nuit et par lot.
  NAS100.s  en devise du symbole : -5,7591 $ par nuit sur les longs,
            **+1,1322 recu** sur les courts. 1 lot = 1 point = 1 $.
  XAUUSD.s  en points : -66,43 points sur les longs, **+29,61 recus** sur les
            courts. 1 lot = 100 onces, donc 1 point = 1 $.

Triple swap : vendredi pour BTCUSD et NAS100.s, mercredi pour XAUUSD.s.

CONVERSION EN R. Un coût n a de sens que rapporte au risque du trade. R vaut la
distance du stop, convertie en devise du depot. Le swap en R vaut donc
`swap_par_nuit / R`, multiplie par le nombre de rollovers traverses.

POPULATION UTILISEE. Des entrees au hasard, equilibrees entre achats et ventes
(la meme reference que le banc). C est volontaire : on mesure ici une propriete
de la **regle de sortie et de l unite de temps**, pas d un signal. Le resultat
s applique donc a tout signal qui garde ses positions aussi longtemps.

DEUX COLONNES, PAS UNE. « horizon plein » suppose que le trade va au bout de
ses 24 bougies ; « sortie reelle » resout le stop et l objectif sur les bougies
M5 sous-jacentes, comme le banc. La verite est la seconde ; la premiere dit de
combien on se tromperait en l ignorant.

CONVENTION DU TRIPLE. Le rollover de 00:00 du jour J est compte comme celui du
jour J, et triple si J est le jour annonce par le serveur. L autre convention
decale quels trades payent le triple, mais pas la moyenne : dans les deux cas
une semaine complete coûte sept charges.
"""
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs
import banc_tf_sorties as bt

SORTIE = 'TP 2,2R / 24b'

# Lu sur le serveur par DIAG_SWAP.mq5, le 2026-12-02.
#   'nuit_long' / 'nuit_court' : coût en devise du depot, par nuit et par lot
#       (negatif = paye par nous, positif = recu)
#   'r_par_prix' : combien vaut 1 unite de PRIX pour 1 lot, en devise du depot
#   'triple' : jour de la semaine du swap triple (0 = lundi, comme Python)
COURTIER = {
    'BTC': {'fichier': 'BTCUSD_M5.csv',
            'nuit_long': -34.9718, 'nuit_court': 0.0,
            'r_par_prix': 1.0, 'triple': 4},        # vendredi
    'NAS100': {'fichier': 'NAS100_s_M5.csv',
               'nuit_long': -5.7591, 'nuit_court': +1.1322,
               'r_par_prix': 1.0, 'triple': 4},     # vendredi
    'GOLD': {'fichier': 'XAUUSD_s_M5.csv',
             'nuit_long': -66.43 * 1.0, 'nuit_court': +29.61 * 1.0,
             'r_par_prix': 100.0, 'triple': 2},     # mercredi, 1 lot = 100 onces
}


def rollovers(t0, t1, jour_triple):
    """Nombre de charges de swap entre deux instants, le triple compte 3.

    Le rollover a lieu a 00:00 heure serveur : il y a donc une charge par
    changement de date. Les horodatages des donnees SONT en heure serveur.
    """
    d0, d1 = t0.date(), t1.date()
    if d1 <= d0:
        return 0.0
    n = 0.0
    j = d0
    while True:
        j = j.fromordinal(j.toordinal() + 1)
        if j > d1:
            break
        n += 3.0 if j.weekday() == jour_triple else 1.0
    return n


def main():
    d0 = datetime(2026, 7, 1, tzinfo=timezone.utc)
    d1 = datetime(2026, 12, 2, tzinfo=timezone.utc)
    k = [i for i, s in enumerate(bt.SORTIES) if s['nom'] == SORTIE][0]
    srt = bt.SORTIES[k]

    print('LE SWAP EN R -- parametres lus sur le serveur, pas estimes')
    print('Sortie %s. Entrees au hasard, equilibrees achat/vente.' % SORTIE)
    print('=' * 122)

    for nom_act, cfg in COURTIER.items():
        chemin = os.path.join(r'C:\MT5_work\bougies', cfg['fichier'])
        if not os.path.exists(chemin):
            print('  %s : donnees absentes' % nom_act)
            continue
        m5 = bs.charge(chemin)
        m5n = len(m5['c'])
        print()
        print('  %s   long %+.4f $/nuit/lot, court %+.4f $/nuit/lot, triple le %s'
              % (nom_act, cfg['nuit_long'], cfg['nuit_court'],
                 ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi',
                  'dimanche'][cfg['triple']]))
        print('    %-5s %7s %9s %9s %12s %12s %12s %12s'
              % ('UT', 'n', 'duree h', 'nuits', 'swap R long', 'swap R court',
                 'swap R moyen', 'spread R'))
        for nom_ut, mult in bt.UT:
            agg = bt.agrege(m5, mult)
            atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
            hz = bt.horizons(agg, m5n)
            idx = bt.reference(agg, mult)
            if len(idx) > bt.REF_MAX:
                idx = idx[::int(np.ceil(len(idx) / bt.REF_MAX))]

            sw_l, sw_c, nuits, heures, spreads, sens_l = [], [], [], [], [], []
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
                borne = hz[i][k]
                if deb5 > borne:
                    continue
                # Sortie reelle : stop ou objectif sur les bougies M5
                sl = entree - sens * dist
                tp = entree + sens * srt['tp'] * dist
                fin = None
                for j in range(deb5, borne + 1):
                    adverse = m5['l'][j] if sens > 0 else m5['h'][j]
                    favorable = m5['h'][j] if sens > 0 else m5['l'][j]
                    if sens * (adverse - sl) <= 0 or sens * (favorable - tp) >= 0:
                        fin = j
                        break
                if fin is None:
                    fin = borne
                t0, t1 = m5['t'][deb5], m5['t'][fin]
                n = rollovers(t0, t1, cfg['triple'])
                # R en devise du depot
                r_dev = dist * cfg['r_par_prix']
                nuits.append(n)
                heures.append((t1 - t0).total_seconds() / 3600.0)
                sw_l.append(n * cfg['nuit_long'] / r_dev)
                sw_c.append(n * cfg['nuit_court'] / r_dev)
                spreads.append(agg['sp'][i] * bt.POINT / dist)
                sens_l.append(sens)

            if len(nuits) < bt.N_MIN:
                print('    %-5s %s' % (nom_ut, '-- effectif insuffisant'))
                continue
            sw_l = np.array(sw_l); sw_c = np.array(sw_c)
            s = np.array(sens_l)
            moyen = np.where(s > 0, sw_l, sw_c).mean()
            print('    %-5s %7d %9.1f %9.2f %+12.4f %+12.4f %+12.4f %12.4f'
                  % (nom_ut, len(nuits), np.mean(heures), np.mean(nuits),
                     sw_l.mean(), sw_c.mean(), moyen, np.mean(spreads)))

    print()
    print('  Signe : negatif = paye. « swap R moyen » suppose moitie achats,')
    print('  moitie ventes, ce qui est le cas de la reference au hasard.')
    print('  « spread R » est rappele pour comparaison : c est le coût deja connu.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
