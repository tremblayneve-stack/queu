#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Attaquer le COUT, qui est le seul obstacle restant au signal confirme.

    python tools/attaque_cout.py

L ETAT DE LA QUESTION

Le signal est confirme sur 3,5 ans hors echantillon : BTC, cassure des 20
bougies jouee a l envers, ecart brut +0,0431 R, p = 0,00020, 6 semestres sur 7
positifs. Mais son net absolu vaut -0,1798 R : le spread prend 0,246 R alors que
l avantage n en vaut que 0,043. L avantage est 5,7 fois trop petit.

Le cout est une FRACTION : spread / 1 R. Le spread en dollars ne depend pas de
nous. 1 R, si. D ou deux leviers, et un seul d entre eux a deja ete essaye -- sur
cinq mois seulement, avec 314 a 620 entrees, donc sans puissance.

LEVIER A -- ELARGIR LE STOP, A SIGNAL IDENTIQUE
  Le stop est colle au plancher de 1,0 x ATR pour 91 % des entrees : la
  structure en reclame 0,33 ATR de mediane, le plancher impose 1,0. Relever ce
  plancher augmente 1 R mecaniquement, donc divise la fraction du spread. La
  population d entrees ne change PAS -- memes bougies, memes signaux, meme
  nombre. C est le levier le mieux controle.
  Ce qu on ne sait pas : l objectif reste a 2,2 R, donc il s eloigne d autant en
  prix. Sur un marche qui revient a la moyenne, un objectif plus lointain est
  moins souvent atteint. L avantage en R survit-il a cette mise a l echelle ?
  Question empirique, pas de reponse par le raisonnement.

LEVIER B -- MONTER EN TIMEFRAME
  Deja essaye sur les cinq mois de decouverte : negatif des M30 (-0,0946,
  p = 0,774) sur 620 entrees. C est peu. Sur 3,5 ans il y a environ sept fois
  plus de donnees, donc une vraie puissance. On refait le test comme il faut.

LA DISCIPLINE, PARCE QUE C EST UN BALAYAGE

Faire varier un parametre et garder le meilleur, c est ce qui a fabrique le faux
+0,103 R de la grille. Donc :
  - la SELECTION se fait sur la premiere moitie (2023 - mi-2024) ;
  - la CONFIRMATION sur la seconde (mi-2024 - juillet 2026), qui n a servi a
    rien choisir ;
  - la fenetre de decouverte du signal (juillet-decembre 2026) reste un
    troisieme echantillon, independant des deux autres ;
  - la courbe COMPLETE est affichee, jamais le seul meilleur point ;
  - et la question finale n est pas l ecart mais le NET ABSOLU avec son IC :
    "bat le hasard" et "gagne de l argent" sont deux choses differentes.
"""
import collections
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as B      # noqa: E402
import cassure_btc_cout as C  # noqa: E402

ALEA = np.random.default_rng(20261202)
N_BOOT = 20000
N_PERM = 3000
POINT = 0.01
CIBLE = 'cassure 20 inversee'
N_MIN = 150

# DECOUPAGE CORRIGE, et il faut dire pourquoi.
#
# Premier essai : selection 2023-01 a 2024-07, confirmation 2024-07 a 2026-07.
# Defaut redhibitoire, vu des la premiere ligne de resultats : le cout n est pas
# stable dans le temps. Le spread valait 45,6 % de 1 R au 1er semestre 2023 et
# 30,0 % au second, contre 10 a 15 % ensuite. Selectionner sur la moitie la plus
# CHERE et confirmer sur la moins chere, c est confondre l effet du parametre
# avec un changement de regime de cout : n importe quelle configuration qui
# reduit le cout paraitrait meilleure sur la confirmation pour une raison
# etrangere au signal.
#
# On travaille donc dans le regime de cout ACTUEL -- juillet 2024 a juillet
# 2026, ou le spread reste entre 10 et 15 % de 1 R -- et on le coupe en deux
# moities comparables. 2023 est rapporte a part, comme l ancien regime, et ne
# sert a rien choisir.
ANCIEN_DEB = datetime(2023, 1, 2, tzinfo=timezone.utc)
DEB = datetime(2024, 7, 1, tzinfo=timezone.utc)
MID = datetime(2025, 7, 1, tzinfo=timezone.utc)
FIN = datetime(2026, 7, 1, tzinfo=timezone.utc)


def ic(v):
    """IC de la moyenne par bootstrap, calcule PAR TRANCHES.

    Une seule matrice 20 000 x 38 684 en float64 reclame 5,76 Gio et fait
    tomber le script. On tire par paquets de 1 000 relances : meme resultat,
    memoire bornee."""
    a = np.asarray(v, float)
    moy = []
    reste = N_BOOT
    while reste > 0:
        k = min(1000, reste)
        moy.append(a[ALEA.integers(0, a.size, (k, a.size))].mean(axis=1))
        reste -= k
    m = np.concatenate(moy)
    return float(np.quantile(m, .025)), float(np.quantile(m, .975))


def perm_p(j, h, cle='R'):
    reel = B.ecart_h(j, h, cle)
    par = collections.defaultdict(lambda: ([], []))
    for x in j:
        par[x['h']][0].append(x[cle])
    for x in h:
        par[x['h']][1].append(x[cle])
    com = [k for k in par if len(par[k][0]) >= 2 and len(par[k][1]) >= 2]
    if not com:
        return float('nan'), float('nan')
    na = sum(len(par[k][0]) for k in com)
    poids = {k: len(par[k][0]) / na for k in com}
    paq = {k: np.array(par[k][0] + par[k][1], float) for k in com}
    nk = {k: len(par[k][0]) for k in com}
    plus = 0
    for _ in range(N_PERM):
        e = 0.0
        for k in com:
            v = paq[k][ALEA.permutation(paq[k].size)]
            e += poids[k] * (v[:nk[k]].mean() - v[nk[k]:].mean())
        if e >= reel:
            plus += 1
    return reel, (plus + 1) / (N_PERM + 1)


def joue_avec(d, atr, idx, sl_min, sl_max):
    """Rejoue la regle de sortie avec un plancher et un plafond de stop donnes.
    On passe par les constantes du banc, pour ne pas reecrire la regle -- une
    reecriture introduirait une difference qu on attribuerait ensuite au
    parametre."""
    vmin, vmax = B.SL_MIN, B.SL_MAX
    B.SL_MIN, B.SL_MAX = sl_min, sl_max
    try:
        return B.joue(d, atr, POINT, idx)
    finally:
        B.SL_MIN, B.SL_MAX = vmin, vmax


def mesure(nom, jeu, haz, bornes):
    """Rend un dict de resultats sur une tranche de temps."""
    out = {'nom': nom}
    for etiq, (a, b) in bornes.items():
        j = [x for x in jeu if a <= x['ts'] < b]
        h = [x for x in haz if a <= x['ts'] < b]
        if len(j) < N_MIN or len(h) < N_MIN:
            out[etiq] = None
            continue
        e, p = perm_p(j, h)
        lo, hi = B.ic_ecart(j, h)
        nn = float(np.mean([x['Rn'] for x in j]))
        nlo, nhi = ic([x['Rn'] for x in j])
        cout = float(np.mean([x['R'] - x['Rn'] for x in j]))
        out[etiq] = {'n': len(j), 'brut': float(np.mean([x['R'] for x in j])),
                     'ecart': e, 'lo': lo, 'hi': hi, 'p': p,
                     'net': nn, 'nlo': nlo, 'nhi': nhi, 'cout': cout}
    return out


def ligne(r, etiq):
    v = r[etiq]
    if v is None:
        return '%-22s %s' % (r['nom'], '(moins de %d entrees)' % N_MIN)
    verdict = 'GAGNE' if v['nlo'] > 0 else ('perd' if v['nhi'] < 0 else 'net ~ zero')
    return ('%-22s %6d  ecart %+7.4f [%+.4f ; %+.4f] p %.4f | cout %.3f R'
            ' | NET %+7.4f [%+.4f ; %+.4f]  %s'
            % (r['nom'], v['n'], v['ecart'], v['lo'], v['hi'], v['p'], v['cout'],
               v['net'], v['nlo'], v['nhi'], verdict))


def main():
    chemin = r'C:\MT5_work\bougies_avant\BTCUSD_M5.csv'
    if not os.path.exists(chemin):
        print('bougies introuvables :', chemin)
        return 1
    base = B.charge(chemin)
    bornes = {'sel': (DEB, MID), 'conf': (MID, FIN), 'tout': (DEB, FIN),
              'ancien': (ANCIEN_DEB, DEB)}

    print('=' * 150)
    print('ATTAQUER LE COUT -- BTC, %s, janvier 2023 a juillet 2026' % CIBLE)
    print('=' * 150)
    print('  Reference a battre : net absolu -0,1798 R, avantage brut +0,0431 R, cout 0,246 R.')
    print('  Regime de cout ACTUEL : selection %s - %s, CONFIRMATION %s - %s.'
          % (DEB.date(), MID.date(), MID.date(), FIN.date()))
    print('  L ancien regime (%s - %s, spread a 30-46 %% de 1 R) est rapporte a part.'
          % (ANCIEN_DEB.date(), DEB.date()))

    resultats = []

    print()
    print('LEVIER A -- elargir le stop, population d entrees INCHANGEE')
    print('-' * 150)
    atr = B.atr_wilder(base['h'], base['l'], base['c'], 14)
    S = B.signaux(base, atr)
    idx = S[CIBLE]
    haz_idx = B.hasard(base, atr)
    for smin in (1.0, 1.5, 2.0, 3.0, 4.0, 6.0):
        smax = max(2.5, smin * 2.5)
        jeu = joue_avec(base, atr, idx, smin, smax)
        haz = joue_avec(base, atr, haz_idx, smin, smax)
        r = mesure('M5, stop >= %.1f ATR' % smin, jeu, haz, bornes)
        r['levier'] = 'A'
        resultats.append(r)
        print('  ' + ligne(r, 'sel'))

    print()
    print('LEVIER B -- monter en timeframe (bougies agregees depuis les memes M5)')
    print('-' * 150)
    for n, nom in ((3, 'M15'), (6, 'M30'), (12, 'H1'), (24, 'H2'), (48, 'H4')):
        d = C.agrege(base, n)
        a2 = B.atr_wilder(d['h'], d['l'], d['c'], 14)
        S2 = B.signaux(d, a2)
        jeu = B.joue(d, a2, POINT, S2[CIBLE])
        haz = B.joue(d, a2, POINT, B.hasard(d, a2))
        r = mesure('%s, stop >= 1,0 ATR' % nom, jeu, haz, bornes)
        r['levier'] = 'B'
        resultats.append(r)
        print('  ' + ligne(r, 'sel'))

    # ------------------------------------------------------------------
    evaluables = [r for r in resultats if r['sel'] and r['conf']]
    if not evaluables:
        print('\naucune configuration evaluable sur les deux moities')
        return 1

    print()
    print('=' * 150)
    print('LA CONFIRMATION : la seconde moitie, qui n a servi a rien choisir')
    print('=' * 150)
    print('  %-22s %22s %22s %24s' % ('', 'selection', 'CONFIRMATION', 'net sur la confirmation'))
    for r in evaluables:
        s, c = r['sel'], r['conf']
        print('  %-22s %+8.4f (n=%5d)  %+8.4f (n=%5d) p %.4f  %+8.4f [%+.4f ; %+.4f]'
              % (r['nom'], s['ecart'], s['n'], c['ecart'], c['n'], c['p'],
                 c['net'], c['nlo'], c['nhi']))

    meilleur_sel = max(evaluables, key=lambda r: r['sel']['ecart'])
    print()
    print('  Le meilleur de la selection est %s (%+.4f). Sur la confirmation il rend %+.4f (p %.4f).'
          % (meilleur_sel['nom'], meilleur_sel['sel']['ecart'],
             meilleur_sel['conf']['ecart'], meilleur_sel['conf']['p']))
    memes = sum(1 for r in evaluables if (r['sel']['ecart'] > 0) == (r['conf']['ecart'] > 0))
    print('  %d des %d configurations gardent le meme signe entre les deux moities'
          % (memes, len(evaluables)))
    print('  (le hasard en donnerait environ %d).' % (len(evaluables) // 2))

    print()
    print('=' * 150)
    print('LA SEULE QUESTION QUI PAYE : une configuration a-t-elle un NET positif')
    print('sur la moitie de CONFIRMATION, intervalle exclu de zero ?')
    print('=' * 150)
    gagnantes = [r for r in evaluables if r['conf']['nlo'] > 0]
    if gagnantes:
        for r in gagnantes:
            c = r['conf']
            print('  %-22s NET %+8.4f R  IC [%+.4f ; %+.4f]  sur %d entrees'
                  % (r['nom'], c['net'], c['nlo'], c['nhi'], c['n']))
        print()
        print('  A verifier avant d y croire : %d configurations ont ete essayees.' % len(resultats))
    else:
        proches = sorted(evaluables, key=lambda r: -r['conf']['net'])[:3]
        print('  AUCUNE. Les trois moins mauvaises sur la confirmation :')
        for r in proches:
            c = r['conf']
            print('    %-22s net %+8.4f  IC [%+.4f ; %+.4f]  (cout %.3f R, brut %+.4f)'
                  % (r['nom'], c['net'], c['nlo'], c['nhi'], c['cout'], c['brut']))
        print()
        print('  Le cout reste au-dessus de l avantage dans toutes les configurations')
        print('  essayees. Elargir 1 R baisse bien la fraction du spread, mais')
        print('  l avantage en R baisse avec elle -- regarder la colonne "cout" et la')
        print('  colonne "brut" cote a cote le montre.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
