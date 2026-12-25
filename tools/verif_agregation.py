#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verifie l agregation M5 -> M15 / M30 / H1 / H4.

La parite contre le banc M5 ne teste PAS ce code : a M5 le multiple vaut 1 et
l agregation est court-circuitee. Tout ce qui est mesure sur M15 et au-dessus
repose donc sur un code jamais confronte a rien. Ce fichier le confronte.

Sept proprietes, chacune verifiee sur TOUTES les bougies des trois instruments :

  1. le haut agrege est le maximum des hauts M5 du paquet ;
  2. le bas agrege est le minimum des bas M5 ;
  3. l ouverture agregee est l ouverture de la PREMIERE bougie M5 ;
  4. la cloture agregee est la cloture de la DERNIERE bougie M5 ;
  5. fin5 pointe bien la derniere bougie M5 du paquet -- c est de la que part
     le chemin, une erreur d un seul cran ferait lire une bougie DEJA VUE par
     le signal, donc du futur dans le passe ;
  6. chaque horodatage agrege est aligne sur la grille de l unite de temps ;
  7. aucune bougie M5 n est perdue ni comptee deux fois.

La propriete 5 est la seule qui puisse fabriquer un faux resultat positif.
Elle est donc verifiee dans les deux sens : fin5 est dans le paquet, et la
bougie suivante n y est pas.
"""
import os
import sys
from datetime import timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs
import banc_tf_sorties as bt


def verifie(m5, mult, nom):
    agg = bt.agrege(m5, mult)
    pas = 300 * mult
    cle5 = np.array([int(x.timestamp()) // pas for x in m5['t']])
    n = len(agg['c'])
    fautes = []
    couvert = np.zeros(len(m5['c']), dtype=int)
    deb = 0
    for i in range(n):
        f = int(agg['fin5'][i])
        # le paquet est l intervalle [deb, f]
        if f < deb:
            fautes.append('%d: fin5 %d avant le debut %d' % (i, f, deb)); break
        tr = slice(deb, f + 1)
        if abs(agg['h'][i] - m5['h'][tr].max()) > 1e-9:
            fautes.append('%d: haut' % i)
        if abs(agg['l'][i] - m5['l'][tr].min()) > 1e-9:
            fautes.append('%d: bas' % i)
        if abs(agg['o'][i] - m5['o'][deb]) > 1e-9:
            fautes.append('%d: ouverture' % i)
        if abs(agg['c'][i] - m5['c'][f]) > 1e-9:
            fautes.append('%d: cloture' % i)
        if abs(agg['sp'][i] - m5['sp'][f]) > 1e-9:
            fautes.append('%d: spread' % i)
        # propriete 5, dans les deux sens
        if cle5[f] != cle5[deb]:
            fautes.append('%d: fin5 hors du paquet' % i)
        if f + 1 < len(cle5) and cle5[f + 1] == cle5[deb]:
            fautes.append('%d: fin5 trop tot, une bougie M5 du paquet reste devant' % i)
        if int(agg['t'][i].timestamp()) % pas != 0:
            fautes.append('%d: horodatage non aligne' % i)
        if int(agg['t'][i].timestamp()) // pas != cle5[deb]:
            fautes.append('%d: horodatage != paquet' % i)
        couvert[tr] += 1
        deb = f + 1
        if len(fautes) > 6:
            break
    if deb != len(m5['c']):
        fautes.append('bougies M5 non couvertes a la fin : %d' % (len(m5['c']) - deb))
    if not (couvert == 1).all():
        fautes.append('couverture : %d bougies M5 vues 0 fois, %d vues plusieurs fois'
                      % (int((couvert == 0).sum()), int((couvert > 1).sum())))
    tt = [int(x.timestamp()) for x in agg['t']]
    if any(b <= a for a, b in zip(tt, tt[1:])):
        fautes.append('horodatages non strictement croissants')
    bars = len(m5['c']) / n if n else 0
    print('  %-8s %-4s %7d bougies agregees  %5.2f bougies M5 chacune (theorie %d)  %s'
          % (nom, {1: 'M5', 3: 'M15', 6: 'M30', 12: 'H1', 48: 'H4'}[mult], n, bars, mult,
             'OK' if not fautes else 'FAUTES : ' + ' | '.join(fautes[:4])))
    return len(fautes)


def main():
    total = 0
    print('Verification de l agregation, 7 proprietes sur toutes les bougies.')
    print()
    for nom, fich in [('NAS100', 'NAS100_s_M5.csv'), ('BTC', 'BTCUSD_M5.csv'),
                      ('GOLD', 'XAUUSD_s_M5.csv')]:
        chemin = os.path.join(r'C:\MT5_work\bougies', fich)
        if not os.path.exists(chemin):
            print('%s introuvable' % chemin); return 2
        m5 = bs.charge(chemin)
        for _, mult in bt.UT:
            total += verifie(m5, mult, nom)
        print()
    if total == 0:
        print('AGREGATION CORRECTE : 15 series, 7 proprietes, aucune faute.')
        print('Le nombre moyen de bougies M5 par paquet est inferieur au multiple')
        print('theorique la ou le marche ferme (NAS100, GOLD) : c est attendu, et')
        print('les paquets incomplets ne sont pas une erreur -- une seance qui')
        print('ouvre a 09:30 NY donne une premiere bougie H1 partielle, comme sur')
        print('un graphique reel.')
        return 0
    print('%d fautes : ne pas se servir des chiffres au-dessus de M5.' % total)
    return 1


if __name__ == '__main__':
    sys.exit(main())
