#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE SEUL TEST QUI TRANCHE : la meme echelle sur une fenetre qui n a pas servi
a choisir le signal.

Le probleme a resoudre. `RSI 14 en suivi` a ete retenu PARCE QU IL REVENAIT
dans une grille de 1 328 cellules calculee sur la fenetre 2026-07 a 2026-12.
Tout ce qui a ete mesure sur cette fenetre depuis -- l echelle des unites de
temps, les intervalles de confiance, les coupures en deux moities -- decrit un
objet qui a ete selectionne sur ces memes donnees. C est exactement le mecanisme
qui a produit les sept faux positifs precedents du depot.

Ce que ce fichier fait. Il rejoue la cellule DECIDEE D AVANCE, sans en changer
un parametre, sur l historique BTC anterieur (2023-01 a 2026-06) :

  signal   `RSI 14 en suivi`          (fixe)
  sortie   `TP 2,2R / 24 bougies`     (fixe, celle de l EA)
  appariement par (heure NY, sens)    (fixe)
  les cinq unites de temps            (fixes)

Rien n est choisi apres avoir vu les resultats. Le test pre-enregistre est
l ecart apparie en **M30** -- la cellule la plus fournie en echantillon
(1 881 entrees) -- contre sa propre distribution sous permutation. Les quatre
autres unites de temps sont la pour montrer si la PROGRESSION se reproduit,
pas pour qu on y pioche le meilleur chiffre.

ETANCHEITE. Le fichier anterieur va jusqu au 2026-07-02, donc il chevauche la
fenetre de selection. La serie M5 est tronquee AVANT tout calcul au
2026-07-01 00:00, de sorte qu aucun indicateur, aucune agregation et aucun
chemin de denouement ne puisse voir une seule bougie de la fenetre qui a servi
a choisir le signal. La troncature est verifiee et affichee.

DECOUPAGE PAR ANNEE. Un seul chiffre sur 3,5 ans peut venir d un seul regime.
Chaque annee civile est donc rejouee separement, a partir des memes trades :
si l avantage est reel il doit se retrouver plus d une fois.

LIMITE A GARDER EN TETE. L historique anterieur n existe que pour BTC. Le
groupage des trois instruments n est donc pas reproductible hors echantillon,
et la comparaison honnete est BTC seul contre BTC seul : la colonne « en
echantillon » du tableau 2 est recalculee sur BTC seul, pas reprise du groupage.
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

MOTIF = 'RSI 14 en suivi'
SORTIE = 'TP 2,2R / 24b'
TEMOIN = 'TEMOIN bruit pur'
UT_PRE_ENREGISTREE = 'M30'

FICH_AVANT = r'C:\MT5_work\bougies_avant\BTCUSD_M5.csv'
FICH_FENETRE = r'C:\MT5_work\bougies\BTCUSD_M5.csv'

MUR = datetime(2026, 7, 1, tzinfo=timezone.utc)      # rien au-dela, jamais
D0_FENETRE = datetime(2026, 7, 1, tzinfo=timezone.utc)
D1_FENETRE = datetime(2026, 12, 2, tzinfo=timezone.utc)

N_PERM_PRE = 2000                                    # un seul test : on paie


def tronque(m5, mur):
    """Coupe la serie M5 strictement avant `mur`. Tout part de la : les
    indicateurs, l agregation et les chemins de denouement ne peuvent donc
    pas voir une bougie de la fenetre de selection."""
    n = 0
    for x in m5['t']:
        if x >= mur:
            break
        n += 1
    return {'t': m5['t'][:n], 'o': m5['o'][:n], 'h': m5['h'][:n],
            'l': m5['l'][:n], 'c': m5['c'][:n], 'sp': m5['sp'][:n]}, n


def joue_tout(m5, pops):
    """Rend, pour chaque population demandee, la liste des trades de la sortie
    fixee, unite de temps par unite de temps."""
    m5n = len(m5['c'])
    out = {}
    k = [i for i, s in enumerate(bt.SORTIES) if s['nom'] == SORTIE][0]
    for nom_ut, mult in bt.UT:
        agg = bt.agrege(m5, mult)
        atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
        hz = bt.horizons(agg, m5n)
        S = bs.signaux(agg, atr)
        S[TEMOIN] = bt.temoin_bruit(agg)
        ref = bt.reference(agg, mult)
        if len(ref) > bt.REF_MAX:                    # allege, sans biaiser
            pas = int(np.ceil(len(ref) / bt.REF_MAX))
            ref = ref[::pas]
        S['__REF__'] = ref
        for nom in pops:
            if nom not in S:
                continue
            out[(nom, nom_ut)] = bt.joue(agg, m5, atr, S[nom], hz)[k]
    return out


def fenetre(trades, d0, d1):
    return [x for x in trades if (d0 is None or d0 <= x[0]) and (d1 is None or x[0] < d1)]


def mesure(sg, rf, nperm=None):
    """Ecart apparie par (heure, sens), son ecart-type par reechantillonnage,
    le coût moyen en R, le net, et si demande le p de permutation."""
    if len(sg) < bt.N_MIN or len(rf) < bt.N_MIN:
        return None
    A = np.array([x[2] for x in sg]); dA = [(x[1], x[5]) for x in sg]
    B = np.array([x[2] for x in rf]); dB = [(x[1], x[5]) for x in rf]
    st = vm.strates(A, dA, B, dB)
    if st is None:
        return None
    e = vm.ecart(st)
    se = float(vm.boot(st).std(ddof=1))
    net = float(np.mean([x[3] for x in sg]))
    cout = float(np.mean([x[4] for x in sg]))
    longs = 100.0 * sum(1 for x in sg if x[5] > 0) / len(sg)
    d = {'n': len(sg), 'e': e, 'se': se, 'net': net, 'cout': cout, 'longs': longs}
    if nperm:
        nul = vm.perm(st, nperm)
        d['p'] = float((nul >= e).sum() + 1) / (nperm + 1)
        d['nul95'] = float(np.percentile(nul, 95))
        d['nulmed'] = float(np.percentile(nul, 50))
    return d


def ligne(nom_ut, d):
    if d is None:
        return '    %-5s %s' % (nom_ut, '-- effectif insuffisant')
    etoile = ' *' if (d['e'] - 1.96 * d['se']) > 0 else ''
    return ('    %-5s %7d %7.1f %% %+9.4f +/- %.4f %10.4f %+11.4f%s'
            % (nom_ut, d['n'], d['longs'], d['e'], d['se'], d['cout'],
               d['net'], etoile))


def entete():
    return ('    %-5s %7s %9s %22s %10s %11s'
            % ('UT', 'n', '% longs', 'ecart apparie', 'coût R', 'NET'))


def main():
    print('=' * 126)
    print('HORS ECHANTILLON -- cellule decidee d avance, fenetre qui n a pas servi a la choisir')
    print('=' * 126)
    print('  signal %s | sortie %s | appariement (heure NY, sens)' % (MOTIF, SORTIE))
    print('  test pre-enregistre : ecart apparie en %s contre %d permutations.'
          % (UT_PRE_ENREGISTREE, N_PERM_PRE))
    print()

    # ---- ETANCHEITE -------------------------------------------------------
    brut = bs.charge(FICH_AVANT)
    av, n = tronque(brut, MUR)
    print('  ETANCHEITE DE LA TRONCATURE')
    print('    fichier anterieur       : %d bougies, %s -> %s'
          % (len(brut['c']), brut['t'][0], brut['t'][-1]))
    print('    apres troncature        : %d bougies, %s -> %s'
          % (n, av['t'][0], av['t'][-1]))
    assert av['t'][-1] < MUR, 'la troncature a laisse passer une bougie'
    assert len(brut['c']) > n, 'rien n a ete tronque : le fichier est-il le bon ?'
    print('    derniere bougie gardee  : %s   (mur : %s)' % (av['t'][-1], MUR))
    print('    bougies ecartees        : %d' % (len(brut['c']) - n))
    print('    => aucun indicateur, aucune agregation, aucun chemin de denouement')
    print('       ne peut voir une bougie de la fenetre de selection.')
    print()

    pops = [MOTIF, TEMOIN, '__REF__']
    T = joue_tout(av, pops)

    # ---- TABLEAU 1 : l echelle hors echantillon ---------------------------
    print('=' * 126)
    print('TABLEAU 1 : l echelle sur %s -> %s  (BTC, hors echantillon)'
          % (av['t'][0].date(), av['t'][-1].date()))
    print('=' * 126)
    res_hors = {}
    for nom, marque in ((MOTIF, ''), (TEMOIN, '   (TEMOIN -- doit rester plat)')):
        print()
        print('  %s%s' % (nom, marque))
        print(entete())
        for nom_ut, _ in bt.UT:
            sg = T.get((nom, nom_ut)); rf = T.get(('__REF__', nom_ut))
            d = None if sg is None or rf is None else mesure(
                sg, rf, N_PERM_PRE if (nom == MOTIF and nom_ut == UT_PRE_ENREGISTREE) else None)
            if nom == MOTIF:
                res_hors[nom_ut] = d
            print(ligne(nom_ut, d))

    # ---- LE TEST PRE-ENREGISTRE ------------------------------------------
    print()
    print('=' * 126)
    print('LE TEST PRE-ENREGISTRE : %s, %s, hors echantillon' % (MOTIF, UT_PRE_ENREGISTREE))
    print('=' * 126)
    d = res_hors.get(UT_PRE_ENREGISTREE)
    if d is None or 'p' not in d:
        print('  effectif insuffisant : le test ne peut pas etre conduit.')
    else:
        print('  ecart apparie reel        : %+.4f +/- %.4f  sur %d entrees'
              % (d['e'], d['se'], d['n']))
        print('  sous permutation          : median %+.4f | 95e centile %+.4f'
              % (d['nulmed'], d['nul95']))
        print('  p (unilateral, %d perm.)  : %.4f' % (N_PERM_PRE, d['p']))
        print('  NET (apres spread reel)   : %+.4f   (coût %.4f R)' % (d['net'], d['cout']))
        print()
        print('  Un seul test, decide avant de voir les donnees : ce p n a pas besoin')
        print('  d etre corrige pour un nombre de cellules examinees.')

    # ---- TABLEAU 2 : hors echantillon contre en echantillon, BTC seul ----
    print()
    print('=' * 126)
    print('TABLEAU 2 : BTC SEUL de part et d autre  (le groupage a 3 instruments')
    print('            n est pas reproductible : l historique anterieur est BTC seul)')
    print('=' * 126)
    m5f = bs.charge(FICH_FENETRE)
    Tf = joue_tout(m5f, [MOTIF, '__REF__'])
    print('    %-5s %28s %28s' % ('UT', 'en echantillon (2026-07..12)', 'hors echantillon (2023..2026-06)'))
    for nom_ut, _ in bt.UT:
        sgf = fenetre(Tf.get((MOTIF, nom_ut), []), D0_FENETRE, D1_FENETRE)
        rff = fenetre(Tf.get(('__REF__', nom_ut), []), D0_FENETRE, D1_FENETRE)
        df = mesure(sgf, rff)
        dh = res_hors.get(nom_ut)
        def txt(x):
            if x is None:
                return '%28s' % 'effectif insuffisant'
            return '%28s' % ('%+.4f +/- %.4f (n %d)' % (x['e'], x['se'], x['n']))
        print('    %-5s %s %s' % (nom_ut, txt(df), txt(dh)))
    print()
    print('    Les chiffres « en echantillon » du rapport precedent groupaient trois')
    print('    instruments ; ceux-ci sont BTC seul, donc plus bruyants. La comparaison')
    print('    qui compte est colonne contre colonne, pas contre le groupage.')

    # ---- TABLEAU 3 : annee par annee -------------------------------------
    print()
    print('=' * 126)
    print('TABLEAU 3 : annee par annee, hors echantillon')
    print('            (un avantage reel doit se retrouver plus d une fois)')
    print('=' * 126)
    annees = sorted({x[0].year for x in T.get((MOTIF, 'M15'), [])})
    for nom_ut in ('M15', 'M30', 'H1'):
        sg_all = T.get((MOTIF, nom_ut), []); rf_all = T.get(('__REF__', nom_ut), [])
        if not sg_all:
            continue
        print()
        print('  %s' % nom_ut)
        print('    %-6s %7s %22s %11s' % ('annee', 'n', 'ecart apparie', 'NET'))
        for an in annees:
            a0 = datetime(an, 1, 1, tzinfo=timezone.utc)
            a1 = datetime(an + 1, 1, 1, tzinfo=timezone.utc)
            d = mesure(fenetre(sg_all, a0, a1), fenetre(rf_all, a0, a1))
            if d is None:
                print('    %-6d %s' % (an, '-- effectif insuffisant'))
                continue
            etoile = ' *' if (d['e'] - 1.96 * d['se']) > 0 else ''
            print('    %-6d %7d %+9.4f +/- %.4f %+11.4f%s'
                  % (an, d['n'], d['e'], d['se'], d['net'], etoile))

    print()
    print('  * = ecart apparie a plus de 2 ecarts-types de zero. Sur les sous-periodes')
    print('    ce n est qu une indication : elles sont nombreuses et non corrigees.')
    print('  Seul le test pre-enregistre en %s porte un p utilisable.' % UT_PRE_ENREGISTREE)
    return 0


if __name__ == '__main__':
    sys.exit(main())
