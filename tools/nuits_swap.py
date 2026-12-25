#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE COMPTE DES NUITS DE SWAP, MESURE ET NON SUPPOSE.

Source unique de verite pour tous les outils du depot. A ete ecrit apres avoir
trouve que ma premiere convention surcomptait de 28,6 %.

CE QUI A ETE MESURE. `MQL5/Experts/Crib/DIAG_SWAP_JOURS.mq5` ouvre UNE position
longue sur BTCUSD et la garde quinze jours, en imprimant le swap cumule a
chaque changement de jour. La difference d un jour au suivant EST la charge de
ce jour. Resultat, deux semaines de suite, sans ambiguite :

    mardi      -0,37      1 charge
    mercredi   -0,35      1 charge
    jeudi      -0,37      1 charge
    vendredi   -0,37      1 charge
    samedi     -1,14      3 charges   <- le rollover du vendredi, porte a 02:00
    dimanche    0,00      AUCUNE
    lundi       0,00      AUCUNE
                          -------
                          7 charges par semaine

Donc : le triple ne tombe pas « le vendredi a minuit » mais au debut du samedi,
et il couvre le week-end -- dimanche et lundi sont gratuits. Sept jours de
portage par semaine, ce qui est la pratique du marche.

`SYMBOL_SWAP_ROLLOVER3DAYS` rend 5 (vendredi), ce qui designe le rollover DU
vendredi, porte au samedi 02:00. Lire cet enum comme « le jour ou la charge
apparait » est l erreur qui menait a 9 charges.

LE MONTANT est aussi confirme : -0,37 $ pour 0,01 lot, soit 37,0 $ par lot et
par nuit, quand BTC valait environ 66 600 $. Or 66 600 x 20 % / 360 = 37,0.
La formule « notionnel x taux annuel / 360 » est donc la bonne.

CE QUE L ERREUR A COUTE. Mon ancienne convention chargeait aussi samedi et
dimanche en plus du triple, soit 9 charges par semaine. Le coût du swap en R
etait donc surestime de 21 a 33 % selon l unite de temps -- une erreur
PESSIMISTE, qui noircissait les nets au lieu de les flatter, mais une erreur.
"""
# Charges par jour de la semaine, mesurees. 0 = lundi (convention Python).
CHARGES = {
    0: 0.0,   # lundi    : couvert par le triple du samedi
    1: 1.0,   # mardi
    2: 1.0,   # mercredi
    3: 1.0,   # jeudi
    4: 1.0,   # vendredi
    5: 3.0,   # samedi   : le rollover du vendredi, qui couvre le week-end
    6: 0.0,   # dimanche : couvert par le triple du samedi
}

SEMAINE = sum(CHARGES.values())          # 7,0 : sept jours de portage


def nuits(t0, t1):
    """Charges de swap entre deux instants, selon la regle MESUREE.

    Une charge est portee au debut du jour J ; on compte donc les jours J tels
    que t0 < debut(J) <= t1, pondérés par CHARGES[jour de la semaine de J].
    """
    d0, d1 = t0.date(), t1.date()
    if d1 <= d0:
        return 0.0
    n, j = 0.0, d0
    while True:
        j = j.fromordinal(j.toordinal() + 1)
        if j > d1:
            break
        n += CHARGES[j.weekday()]
    return n


def _controle():
    from datetime import datetime, timezone
    def d(a, m, jj, h=0):
        return datetime(a, m, jj, h, tzinfo=timezone.utc)
    cas = [
        ('une semaine civile, lundi a lundi', d(2026, 1, 5), d(2026, 1, 12), 7.0),
        ('mardi midi -> vendredi midi', d(2026, 1, 6, 12), d(2026, 1, 9, 12), 3.0),
        ('vendredi midi -> lundi midi (week-end)', d(2026, 1, 9, 12), d(2026, 1, 12, 12), 3.0),
        ('dans la meme journee', d(2026, 1, 6, 1), d(2026, 1, 6, 23), 0.0),
        ('dimanche -> lundi', d(2026, 1, 11), d(2026, 1, 12), 0.0),
        ('quatre semaines', d(2026, 1, 5), d(2026, 2, 2), 28.0),
    ]
    mauvais = 0
    print('CONTROLE DU COMPTE DES NUITS (regle mesuree, 7 charges par semaine)')
    for nom, a, b, att in cas:
        got = nuits(a, b)
        ok = abs(got - att) < 1e-9
        if not ok:
            mauvais += 1
        print('  [%s] %-40s %g charges (attendu %g)'
              % ('OK ' if ok else 'FAUX', nom, got, att))
    print('  => %s' % ('tous les cas passent' if not mauvais else '%d cas faux' % mauvais))
    return 1 if mauvais else 0


if __name__ == '__main__':
    import sys
    sys.exit(_controle())
