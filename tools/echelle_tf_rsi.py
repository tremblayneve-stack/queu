#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L ECHELLE : le meme signal, la meme sortie, les cinq unites de temps.

Pourquoi cette figure plutot qu un classement. Un classement repond a « quelle
est la meilleure cellule », question dont la reponse est contaminee par le
nombre de cellules. Celle-ci repond a « le resultat varie-t-il avec l unite de
temps de facon ordonnee », ce qu un maximum de bruit ne produit pas : le bruit
donne un pic isole, pas une progression.

Tout est fixe d avance et rien n est choisi apres coup : un seul signal
(`RSI 14 en suivi`, celui qui revient dans la grille), une seule sortie
(`TP 2,2R / 24b`, celle de l EA, deja validee et la plus conservatrice des
huit), les trois instruments, les cinq unites de temps. Appariement par
(heure, sens), donc debarrasse du biais directionnel.

Les deux temoins sont dans le meme tableau. Sans eux, une progression n a pas
d echelle : il faut voir ce que la meme figure donne quand il n y a RIEN.

La colonne NET est la seule qui dise « gagne de l argent » : brut moins le
spread du flux, qui vaut 16,94 $ sur BTC et tombe de 0,209 R a 0,019 R quand on
passe de M5 a H4. C est exactement le levier qu on cherchait.
"""
import collections
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs
import banc_tf_sorties as bt
import verdict_motif_suivi as vm

SORTIE = 'TP 2,2R / 24b'
MOTIFS = ['RSI 14 en suivi', 'cassure 20 bougies',
          'TEMOIN bruit pur', 'achat a 10:00 NY, sans condition']
ACTIFS = [('NAS100', 'NAS100_s_M5.csv'), ('BTC', 'BTCUSD_M5.csv'),
          ('GOLD', 'XAUUSD_s_M5.csv')]


def main():
    d0 = datetime(2026, 7, 1, tzinfo=timezone.utc)
    d1 = datetime(2026, 12, 2, tzinfo=timezone.utc)
    k = [i for i, s in enumerate(bt.SORTIES) if s['nom'] == SORTIE][0]

    donnees = collections.defaultdict(dict)
    for nom_act, fich in ACTIFS:
        chemin = os.path.join(r'C:\MT5_work\bougies', fich)
        m5 = bs.charge(chemin)
        m5n = len(m5['c'])
        for nom_ut, mult in bt.UT:
            agg = bt.agrege(m5, mult)
            atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
            hz = bt.horizons(agg, m5n)
            S = bs.signaux(agg, atr)
            S['TEMOIN bruit pur'] = bt.temoin_bruit(agg)
            rf = [x for x in bt.joue(agg, m5, atr, bt.reference(agg, mult), hz)[k]
                  if d0 <= x[0] < d1]
            if len(rf) < 60:
                continue
            B = np.array([x[2] for x in rf]); dB = [(x[1], x[5]) for x in rf]
            for mot in MOTIFS:
                if mot not in S:
                    continue
                sg = [x for x in bt.joue(agg, m5, atr, S[mot], hz)[k]
                      if d0 <= x[0] < d1]
                if len(sg) < 60:
                    continue
                A = np.array([x[2] for x in sg]); An = np.array([x[3] for x in sg])
                dA = [(x[1], x[5]) for x in sg]
                st = vm.strates(A, dA, B, dB)
                if st is None:
                    continue
                b = vm.boot(st)
                donnees[(mot, nom_ut)][nom_act] = {
                    'n': len(sg), 'e': vm.ecart(st), 'se': float(b.std(ddof=1)),
                    'net': float(An.mean()), 'cout': float(np.mean([x[4] for x in sg])),
                }

    print('L ECHELLE DES UNITES DE TEMPS -- signal fixe, sortie fixe (%s)' % SORTIE)
    print('Appariement par (heure, sens). 3 instruments groupes par variance inverse.')
    print('=' * 112)
    for mot in MOTIFS:
        lignes = []
        for nom_ut, _ in bt.UT:
            d = donnees.get((mot, nom_ut))
            if not d:
                continue
            vals = [v['e'] for v in d.values()]; ses = [v['se'] for v in d.values()]
            m, se, q, ddl, kk = vm.groupe(vals, ses)
            n = sum(v['n'] for v in d.values())
            net = float(np.average([v['net'] for v in d.values()],
                                   weights=[v['n'] for v in d.values()]))
            cout = float(np.average([v['cout'] for v in d.values()],
                                    weights=[v['n'] for v in d.values()]))
            lignes.append((nom_ut, n, m, se, q, kk, net, cout))
        if not lignes:
            continue
        marque = '  (TEMOIN)' if mot.startswith(('TEMOIN', 'achat')) else ''
        print()
        print('  %s%s' % (mot, marque))
        print('    %-5s %7s %22s %7s %6s %11s %11s'
              % ('UT', 'n', 'ecart apparie', 'Q', 'k', 'coût R', 'NET'))
        for nom_ut, n, m, se, q, kk, net, cout in lignes:
            etoile = ' *' if (m - 1.96 * se) > 0 else ''
            print('    %-5s %7d %+9.4f +/- %.4f %7.1f %6d %11.4f %+11.4f%s'
                  % (nom_ut, n, m, se, q, kk, cout, net, etoile))
    print()
    print('  * = ecart apparie a plus de 2 ecarts-types de zero (sans correction')
    print('      pour le nombre de cellules examinees : ce n est PAS une preuve).')
    print('  Q = heterogeneite de Cochran ; au-dela d environ 6 pour 2 degres de')
    print('      liberte, les instruments ne disent pas la meme chose et le')
    print('      groupage perd son sens.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
