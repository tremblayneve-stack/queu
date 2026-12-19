#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Les deux derniers leviers : positions simultanees, et objectif supprime.

    python tools/deux_leviers.py

POURQUOI UNE SIMULATION DE PORTEFEUILLE, ET PAS UNE MOYENNE DE PLUS

Tout ce qui precede mesurait une **esperance par trade**. Pour le levier des
positions simultanees, cette mesure ne dit rien : la population d entrees est la
meme, donc l esperance par trade ne bouge PAS. Ce qui change, c est le NOMBRE de
trades pris -- l EA n en prend que 20,4 % parce qu il n en tient qu une a la
fois.

Autoriser plusieurs positions ne rend donc pas chaque trade meilleur : cela en
prend davantage. Le resultat se juge alors sur le **rendement total** et sur le
**drawdown**, pas sur l esperance par trade. Et le drawdown est le vrai prix a
payer : les positions simultanees sont sur le MEME instrument, souvent dans le
MEME sens, donc fortement correlees. Deux pertes qui tombent ensemble ne se
compensent pas, elles s additionnent.

D ou une simulation chronologique : on parcourt les signaux dans l ordre, on
plafonne les positions simultanees, on risque 0,16 % de l equite COURANTE par
trade, et on suit la courbe d equite.

CE QUE LA SIMULATION COMPTE, ET CE QU ELLE NE COMPTE PAS

Comptes : le spread paye a l entree, l esperance en R de chaque trade sous la
regle fixe, le risque en pourcentage de l equite courante (donc la composition).

Pas comptes, et il faut le dire : le glissement reel (inconnu, c est l objet de
la demo), le swap sur les positions tenues plus de 2 h (il n y en a pas, la
duree max est de 2 h), et la marge requise -- avec jusqu a 10 positions de
0,16 % le risque cumule atteint 1,6 % de l equite, ce qui reste tres en dessous
de toute contrainte de marge.

LA DISCIPLINE

Deux leviers de plus sur un signal deja selectionne. Donc :
  - selection sur 2024-07 a 2025-07, CONFIRMATION sur 2025-07 a 2026-07 ;
  - les deux moities sont dans le MEME regime de cout (spread a 10-15 % de 1 R),
    contrairement a 2023 qui est ecarte ;
  - la courbe complete est affichee, jamais le seul meilleur point.
"""
import collections
import os
import sys
from datetime import datetime, timedelta, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as B   # noqa: E402

POINT = 0.01
RISQUE_PCT = 0.16
EQUITE_DEPART = 10000.0
SL_MIN, SL_MAX = 4.0, 10.0
DEB = datetime(2024, 7, 1, tzinfo=timezone.utc)
MID = datetime(2025, 7, 1, tzinfo=timezone.utc)
FIN = datetime(2026, 7, 1, tzinfo=timezone.utc)
PLAFONDS = (1, 2, 3, 5, 10, 999)


def trades_bruts(d, atr, idx, avec_objectif):
    """Un trade par signal, evalue independamment : entree, sortie, R, cout."""
    v1, v2, v3 = B.SL_MIN, B.SL_MAX, B.TP_RR
    B.SL_MIN, B.SL_MAX = SL_MIN, SL_MAX
    if not avec_objectif:
        B.TP_RR = 1e9        # objectif hors d atteinte : sortie au stop ou a la duree
    try:
        out = []
        for i, sens in idx:
            r = B.denouement(d, i, sens, atr, POINT)
            if r is None:
                continue
            R, dist, bars = r
            out.append({'t': d['t'][i], 'fin': d['t'][i] + timedelta(minutes=5 * bars),
                        'R': R, 'cout': (d['sp'][i] * POINT) / dist, 'bars': bars})
    finally:
        B.SL_MIN, B.SL_MAX, B.TP_RR = v1, v2, v3
    return sorted(out, key=lambda x: x['t'])


def simule(trades, plafond, d0, d1):
    """Parcours chronologique avec plafond de positions simultanees.
    Rend la courbe d equite et les statistiques."""
    ouvertes = []            # dates de fin des positions en cours
    eq = EQUITE_DEPART
    sommet = eq
    dd = 0.0
    courbe = [eq]
    pris = refuses = 0
    rs = []
    # Les trades se terminent dans un ordre different de celui des entrees :
    # on applique le resultat au moment de la SORTIE, pas de l entree, sinon
    # l equite anticipe des gains qui ne sont pas encore realises.
    attente = []
    for tr in trades:
        if not (d0 <= tr['t'] < d1):
            continue
        # D abord, encaisser tout ce qui s est termine avant ce signal.
        attente.sort(key=lambda x: x['fin'])
        while attente and attente[0]['fin'] <= tr['t']:
            f = attente.pop(0)
            eq += f['risque'] * (f['R'] - f['cout'])
            sommet = max(sommet, eq)
            dd = max(dd, (sommet - eq) / sommet * 100.0)
            courbe.append(eq)
        ouvertes = [x for x in ouvertes if x > tr['t']]
        if len(ouvertes) >= plafond:
            refuses += 1
            continue
        risque = eq * RISQUE_PCT / 100.0
        attente.append({'fin': tr['fin'], 'R': tr['R'], 'cout': tr['cout'], 'risque': risque})
        ouvertes.append(tr['fin'])
        rs.append(tr['R'] - tr['cout'])
        pris += 1
    for f in sorted(attente, key=lambda x: x['fin']):
        eq += f['risque'] * (f['R'] - f['cout'])
        sommet = max(sommet, eq)
        dd = max(dd, (sommet - eq) / sommet * 100.0)
        courbe.append(eq)
    return {'pris': pris, 'refuses': refuses, 'equite': eq, 'dd': dd,
            'rendement': 100.0 * (eq - EQUITE_DEPART) / EQUITE_DEPART,
            'esperance': float(np.mean(rs)) if rs else float('nan'),
            'courbe': courbe}


def ligne(etiq, s):
    if s['pris'] == 0:
        return '%-30s aucun trade' % etiq
    part = 100.0 * s['pris'] / (s['pris'] + s['refuses'])
    # Rendement rapporte au drawdown : un rendement obtenu au prix d un
    # drawdown enorme ne vaut pas celui obtenu a plat.
    ratio = s['rendement'] / s['dd'] if s['dd'] > 0.01 else float('nan')
    return ('%-30s %6d trades (%5.1f %% du signal)  esperance %+7.4f R  '
            'rendement %+7.2f %%  drawdown %5.2f %%  rendement/DD %6.2f'
            % (etiq, s['pris'], part, s['esperance'], s['rendement'], s['dd'], ratio))


def main():
    chemin = r'C:\MT5_work\bougies_avant\BTCUSD_M5.csv'
    if not os.path.exists(chemin):
        print('bougies introuvables :', chemin)
        return 1
    d = B.charge(chemin)
    atr = B.atr_wilder(d['h'], d['l'], d['c'], 14)
    idx = B.signaux(d, atr)['cassure 20 inversee']

    print('=' * 142)
    print('LES DEUX DERNIERS LEVIERS -- BTC, cassure 20 inversee, stop %.1f ATR' % SL_MIN)
    print('=' * 142)
    print('  Risque %.2f %% de l equite courante par trade, depot %.0f $.' % (RISQUE_PCT, EQUITE_DEPART))
    print('  Point de depart : 1 position a la fois, avec objectif = ce que fait l EA aujourd hui.')

    jeux = {True: trades_bruts(d, atr, idx, True),
            False: trades_bruts(d, atr, idx, False)}

    for etiq_periode, (a, b) in (('SELECTION   (2024-07 a 2025-07)', (DEB, MID)),
                                 ('CONFIRMATION (2025-07 a 2026-07)', (MID, FIN))):
        print()
        print('-' * 142)
        print(etiq_periode + ' -- cette seconde moitie n a servi a rien choisir')
        print('-' * 142)
        for avec in (True, False):
            nom_obj = 'avec objectif 2,2 R' if avec else 'SANS objectif'
            for pl in PLAFONDS:
                s = simule(jeux[avec], pl, a, b)
                pls = 'illimite' if pl > 100 else str(pl)
                print('  ' + ligne('%s, %s position(s)' % (nom_obj, pls), s))
            print()

    print('=' * 142)
    print('LECTURE')
    print('=' * 142)
    print('  Deux colonnes a regarder ensemble, jamais separement :')
    print('   - le RENDEMENT monte avec le plafond, simplement parce qu on prend plus de trades ;')
    print('   - le DRAWDOWN monte aussi, et plus vite, parce que les positions simultanees sont')
    print('     sur le meme instrument et souvent dans le meme sens : leurs pertes s additionnent.')
    print('  La colonne rendement/DD est le seul arbitrage honnete entre les deux.')
    print()
    print('  Et l esperance par trade ne doit PAS bouger avec le plafond : la population')
    print('  d entrees est la meme. Si elle bouge beaucoup, c est que la selection par ordre')
    print('  d arrivee n etait pas neutre -- ce qui est en soi un resultat.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
