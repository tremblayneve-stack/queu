#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE POINT MORT, avec l ecart et les frais MESURES.

Tout converge vers une seule comparaison :

  - le carnet Polymarket suit le spot BTC avec un retard de ~2 secondes
    (mesure : correlation 0,2447 a 2 s contre 0,1031 a 0 s, 521 releves,
    soit 3,2 ecarts-types) ;
  - une avance de 2 secondes donne **52,50 % +/- 0,31** de bonnes reponses sur
    26 207 fenetres reelles ;
  - l ecart median du carnet vaut **0,0100 $** et les frais officiels
    **0,05 x p x (1-p)**.

Reste a calculer le taux de reussite qui met l operation a zero. Au-dessus,
l avance paie ; en dessous, non. Rien d autre ne compte.
"""
import sys

TAUX_FRAIS = 0.05          # feeSchedule.rate, lu sur un vrai marche
ECARTS = (0.00, 0.01, 0.02, 0.03)     # ecart TOTAL du carnet
MESURES = {1: (51.57, 0.31), 2: (52.50, 0.31), 3: (52.85, 0.31),
           5: (54.37, 0.31), 10: (56.19, 0.31)}


def point_mort(ecart_total, taux_frais=TAUX_FRAIS):
    """Taux de reussite qui annule l esperance, pour un jeton autour de 0,50 $.

    Un taker qui achete paie la meilleure vente. Si l ecart total du carnet
    vaut e, la meilleure vente d un cote est a 0,50 + e/2. Il paie en plus
    taux x p x (1-p) par jeton. Il recoit 1 $ s il a raison.
    """
    p = 0.50 + ecart_total / 2.0
    frais = taux_frais * p * (1.0 - p)
    return p + frais


def main():
    print('LE POINT MORT, avec l ecart et les frais MESURES')
    print('=' * 92)
    print('  Un taker achete a 0,50 + ecart/2 et paie %.2f x p x (1-p) de frais.' % TAUX_FRAIS)
    print('  Il recoit 1 $ s il a raison. Le point mort est donc prix + frais.')
    print()
    print('  %14s %12s %10s %14s' % ('ecart du carnet', 'prix paye', 'frais', 'POINT MORT'))
    for e in ECARTS:
        p = 0.50 + e / 2.0
        f = TAUX_FRAIS * p * (1 - p)
        print('  %13.2f c %11.4f %10.4f %13.2f %%' % (100 * e, p, f, 100 * (p + f)))
    pm = point_mort(0.01)
    print()
    print('  A l ecart MEDIAN mesure (1 cent), le point mort vaut %.2f %%.' % (100 * pm))
    print()
    print('  %8s %14s %14s %12s %s'
          % ('avance', 'bonnes rep.', 'marge', 'ecarts-types', 'verdict'))
    for a in sorted(MESURES):
        taux, se = MESURES[a]
        marge = taux - 100 * pm
        et = marge / se
        if et > 2.0:
            v = 'paie, mais de justesse' if et < 5 else 'paie nettement'
        elif et > 0:
            v = 'DANS LE BRUIT'
        else:
            v = 'ne paie pas'
        print('  %7ds %12.2f %% %+13.2f pt %12.1f  %s' % (a, taux, marge, et, v))

    print()
    print('  CE QUE CELA ETABLIT')
    taux2 = MESURES[2][0]
    print('     Le retard REEL du carnet est de 2 secondes. Une avance de 2 secondes')
    print('     donne %.2f %% de bonnes reponses, pour un point mort a %.2f %%.' % (taux2, 100 * pm))
    print('     La marge est de %+.2f point, soit %.1f ecarts-types.'
          % (taux2 - 100 * pm, (taux2 - 100 * pm) / MESURES[2][1]))
    print()
    print('     Et c est une BORNE SUPERIEURE : parier dans le sens du mouvement')
    print('     deja connu est le maximum qu une avance puisse rapporter. Il faut')
    print('     encore que le carnet ait de la profondeur au bon moment -- mediane')
    print('     98 jetons, mais 8 seulement une fois sur dix -- et que le marche')
    print('     n ait pas deja intégré le mouvement, ce qui est le cas le plus')
    print('     souvent puisque sa propre log-loss vaut 0,5505.')
    print()
    print('     A l ecart du 75e centile (2 cents), le point mort monte a %.2f %% :' % (100 * point_mort(0.02)))
    print('     l avance de 2 secondes ne paie alors plus du tout.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
