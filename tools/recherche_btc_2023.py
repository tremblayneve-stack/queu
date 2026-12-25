#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CHERCHER SUR LES DEUX ANS DE BTC QUI N ONT JAMAIS ETE FOUILLES.

Pourquoi cette recherche plutot qu une autre. Neuf idees sont tombees dans ce
depot, et toutes ont ete CHERCHEES sur la meme fenetre de cinq mois
(2026-07 a 2026-12). Les deux annees 2023-2025 n ont servi qu a un seul test
pre-enregistre : elles sont vierges, et elles portent **quatre fois plus de
donnees** (202 819 bougies M5 contre 52 694).

Ce que ca change concretement : l erreur type d un ecart tombe d environ
0,019 R a 0,009 R en M5. Le plancher de bruit du banc, mesure a +/- 0,04 a
0,06 R sur 3,5 ans (section 15.4), devient donc franchissable par un avantage
reel de 0,03 R -- ce qui etait invisible avant.

CE QUI EST FAIT DIFFEREMMENT DES NEUF FOIS PRECEDENTES

1. **Moins de cellules, pas plus.** 12 signaux x 5 unites de temps x 2 sorties
   = 120 cellules, au lieu des 1 328 de la section 14.4. Le maximum d une
   grille est contamine par la taille de la grille : avec quatre fois plus de
   donnees, la bonne depense est la PRECISION, pas le nombre d essais.

2. **Le swap est facture**, avec le sens du trade. Le banc ne l a jamais fait
   (section 18.3) et l asymetrie est totale sur BTC : un long paye 34,97 $ par
   nuit et par lot, un court ne paye **rien**.

3. **Appariement par (heure, sens)** d emblee, pas en rattrapage. C est ce
   controle qui a refute la neuvieme idee.

4. **La distribution du MAXIMUM sous permutation**, sur les 120 cellules
   ensemble. Comparer le meilleur a sa propre distribution individuelle est
   l erreur qui fabrique les faux positifs.

5. **Deux temoins dans la meme grille** : le bruit pur, et l achat a 10:00 NY
   sans aucune condition. S ils sortent en tete, le banc est casse et aucun
   autre chiffre ne vaut rien.

6. **La fenetre de confirmation 2025-2026 n est pas ouverte ici.** Ce fichier
   ne lit QUE 2023-2025. La confirmation est un autre fichier, lance apres.

PARITE. Ce fichier a son propre resolveur de denouement, parce qu il lui faut
l instant de SORTIE pour compter les nuits de swap, ce que `bt.joue` ne rend
pas. Il est donc verifie contre `bt.joue` avant toute mesure : les resultats en
R doivent coincider exactement, sinon le script s arrete.
"""
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs
import banc_tf_sorties as bt
import verdict_motif_suivi as vm
import nuits_swap as ns

SERIE = r'C:\MT5_work\bougies\BTCUSD_M5_complet.csv'
D0 = datetime(2023, 1, 2, tzinfo=timezone.utc)
D1 = datetime(2025, 1, 1, tzinfo=timezone.utc)      # la confirmation commence ici

SORTIES = ['TP 2,2R / 24b', 'sans TP / 24b']
TEMOINS = ('TEMOIN bruit pur', 'achat a 10:00 NY, sans condition')

# Swap BTCUSD lu sur le serveur (DIAG_SWAP.mq5, section 18.1) :
# interet annuel -20 % sur les longs, ZERO sur les courts. 1 lot = 1 BTC, donc
# 1 unite de prix = 1 $ et R en dollars vaut la distance du stop.
SWAP_LONG_PAR_NUIT = -34.9718
SWAP_COURT_PAR_NUIT = 0.0
JOUR_TRIPLE = 4                                      # vendredi

N_PERM = 400
N_MIN = 200                                          # on a de la donnee : on exige du monde


def rollovers(t0, t1):
    """Delegue a la regle MESUREE (tools/nuits_swap.py).

    L ancienne version comptait une charge par minuit en triplant le vendredi,
    soit 9 charges par semaine. La mesure du testeur en donne 7 : samedi porte
    le triple, dimanche et lundi sont gratuits. L erreur surestimait le coût du
    swap de 21 a 33 % selon l unite de temps.
    """
    return ns.nuits(t0, t1)


def joue_avec_sortie(agg, m5, atr, indices_sens, hz, k, srt):
    """Comme bt.joue pour UNE sortie, mais rend aussi l instant de sortie.

    Rend une liste de (t_entree, heure, sens, r, coût_spread, coût_swap)."""
    out = []
    for i, sens in indices_sens:
        a = atr[i]
        if not np.isfinite(a) or a <= 0:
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
        sl = entree - sens * dist
        tp = None if srt['tp'] is None else entree + sens * srt['tp'] * dist
        fin, r = None, None
        for j in range(deb5, borne + 1):
            adverse = m5['l'][j] if sens > 0 else m5['h'][j]
            favorable = m5['h'][j] if sens > 0 else m5['l'][j]
            if sens * (adverse - sl) <= 0:
                fin, r = j, -1.0
                break
            if tp is not None and sens * (favorable - tp) >= 0:
                fin, r = j, srt['tp']
                break
        if fin is None:
            fin = borne
            r = (m5['c'][fin] - entree) * sens / dist
        nuits = rollovers(m5['t'][deb5], m5['t'][fin])
        par_nuit = SWAP_LONG_PAR_NUIT if sens > 0 else SWAP_COURT_PAR_NUIT
        out.append((agg['t'][i], bs.heure_ny(agg['t'][i]), int(sens), float(r),
                    (agg['sp'][i] * bt.POINT) / dist,
                    -nuits * par_nuit / dist))       # positif = coût paye
    return out


def parite(agg, m5, atr, idx, hz):
    """Le resolveur local doit coincider avec bt.joue, deja valide."""
    pires = []
    for k, nom in enumerate(bt.SORTIES):
        if nom['nom'] not in SORTIES:
            continue
        ref = bt.joue(agg, m5, atr, idx, hz)[k]
        mien = joue_avec_sortie(agg, m5, atr, idx, hz, k, nom)
        if len(ref) != len(mien):
            return None, 'effectifs differents : %d contre %d' % (len(ref), len(mien))
        e = max(abs(a[2] - b[3]) for a, b in zip(ref, mien)) if ref else 0.0
        pires.append((nom['nom'], len(ref), e))
    return pires, None


def main():
    if not os.path.exists(SERIE):
        print('ABANDON : serie absente. Lancer d abord tools/btc_serie_complete.py')
        return 1
    m5 = bs.charge(SERIE)
    # On TRONQUE a la fenetre de recherche : la confirmation ne doit pas etre
    # visible, meme par un indicateur ou un chemin de denouement.
    n = sum(1 for x in m5['t'] if x < D1)
    m5 = {k: (v[:n] if k != 't' else v[:n]) for k, v in m5.items()}
    assert m5['t'][-1] < D1, 'la troncature a laisse passer une bougie'
    m5n = len(m5['c'])
    print('RECHERCHE SUR BTC 2023-2025 -- fenetre jamais fouillee')
    print('=' * 124)
    print('  %d bougies M5, de %s a %s' % (m5n, m5['t'][0], m5['t'][-1]))
    print('  La fenetre de confirmation (2025-01 a 2026-12) est TRONQUEE : invisible ici.')
    print('  Swap facture : long %.2f $/nuit/lot, court %.2f. Triple le vendredi.'
          % (SWAP_LONG_PAR_NUIT, SWAP_COURT_PAR_NUIT))

    # --- PARITE, avant toute mesure ---------------------------------------
    agg = bt.agrege(m5, 6)
    atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
    hz = bt.horizons(agg, m5n)
    S = bs.signaux(agg, atr)
    pires, err = parite(agg, m5, atr, S['cassure 20 bougies'], hz)
    print()
    print('  PARITE du resolveur local contre bt.joue (deja valide, section 14.2)')
    if err:
        print('    REFUSE : %s' % err)
        return 1
    for nom, nn, e in pires:
        print('    %-18s %6d trades, ecart maximal %.3e' % (nom, nn, e))
    if max(e for _, _, e in pires) > 1e-9:
        print('    REFUSE : le resolveur local ne reproduit pas bt.joue.')
        return 1
    print('    => le resolveur local est exact. On peut mesurer.')

    # --- LA GRILLE ---------------------------------------------------------
    cellules = []
    for nom_ut, mult in bt.UT:
        agg = bt.agrege(m5, mult)
        atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
        hz = bt.horizons(agg, m5n)
        S = bs.signaux(agg, atr)
        S['TEMOIN bruit pur'] = bt.temoin_bruit(agg)
        ref_idx = bt.reference(agg, mult)
        if len(ref_idx) > 12000:
            ref_idx = ref_idx[::int(np.ceil(len(ref_idx) / 12000.0))]
        for k, srt in enumerate(bt.SORTIES):
            if srt['nom'] not in SORTIES:
                continue
            rf = joue_avec_sortie(agg, m5, atr, ref_idx, hz, k, srt)
            if len(rf) < N_MIN:
                continue
            B = np.array([x[3] for x in rf])
            dB = [(x[1], x[2]) for x in rf]
            for nom_sig, idx in sorted(S.items()):
                sg = joue_avec_sortie(agg, m5, atr, idx, hz, k, srt)
                if len(sg) < N_MIN:
                    continue
                A = np.array([x[3] for x in sg])
                dA = [(x[1], x[2]) for x in sg]
                st = vm.strates(A, dA, B, dB)
                if st is None:
                    continue
                cout_sp = float(np.mean([x[4] for x in sg]))
                cout_sw = float(np.mean([x[5] for x in sg]))
                cellules.append({
                    'sig': nom_sig, 'ut': nom_ut, 'sortie': srt['nom'],
                    'n': len(sg), 'longs': 100.0 * sum(1 for x in sg if x[2] > 0) / len(sg),
                    'st': st, 'ecart': vm.ecart(st),
                    'se': float(vm.boot(st).std(ddof=1)),
                    'brut': float(A.mean()), 'sp': cout_sp, 'sw': cout_sw,
                    'net': float(A.mean()) - cout_sp - cout_sw,
                })
        print('    %-4s : %d cellules' % (nom_ut, len([c for c in cellules if c['ut'] == nom_ut])))

    if not cellules:
        print('  aucune cellule : effectifs insuffisants.')
        return 1

    # --- LA DISTRIBUTION DU MAXIMUM ---------------------------------------
    print()
    print('  %d cellules. Permutation du MAXIMUM sur les %d ensemble (%d tirages)...'
          % (len(cellules), len(cellules), N_PERM))
    nuls = np.zeros((len(cellules), N_PERM))
    for i, c in enumerate(cellules):
        nuls[i] = vm.perm(c['st'], N_PERM)
    max_nul = nuls.max(axis=0)
    reels = np.array([c['ecart'] for c in cellules])
    vrais = [c for c in cellules if c['sig'] not in TEMOINS]
    max_reel = max(c['ecart'] for c in vrais)
    p_max = (float((max_nul >= max_reel).sum()) + 1.0) / (N_PERM + 1.0)

    cellules.sort(key=lambda c: -c['ecart'])
    print()
    print('  LES QUINZE MEILLEURES CELLULES (ecart apparie par heure ET sens)')
    print('    %-30s %-4s %-15s %7s %7s %20s %8s %8s %9s'
          % ('signal', 'UT', 'sortie', 'n', '% longs', 'ecart apparie',
             'spread', 'swap', 'NET'))
    for c in cellules[:15]:
        marque = '  <= TEMOIN' if c['sig'] in TEMOINS else ''
        print('    %-30s %-4s %-15s %7d %6.1f %% %+9.4f +/- %.4f %8.4f %8.4f %+9.4f%s'
              % (c['sig'][:30], c['ut'], c['sortie'][:15], c['n'], c['longs'],
                 c['ecart'], c['se'], c['sp'], c['sw'], c['net'], marque))

    print()
    print('  OU SE CLASSENT LES TEMOINS  (s ils sont en tete, le banc est casse)')
    for i, c in enumerate(cellules, 1):
        if c['sig'] in TEMOINS:
            print('    rang %4d / %d : %-34s %-4s %-15s ecart %+.4f'
                  % (i, len(cellules), c['sig'][:34], c['ut'], c['sortie'][:15], c['ecart']))

    print()
    print('  LE TEST DU MAXIMUM, sur les %d cellules non temoins' % len(vrais))
    print('    meilleur ecart reel        : %+.4f' % max_reel)
    print('    sous permutation, maximum  : median %+.4f | 95e centile %+.4f | max %+.4f'
          % (np.percentile(max_nul, 50), np.percentile(max_nul, 95), max_nul.max()))
    print('    p du maximum               : %.4f' % p_max)
    if p_max >= 0.05:
        print()
        print('    => LE MAXIMUM NE SORT PAS DU BRUIT. Rien a confirmer.')
    else:
        print()
        print('    => le maximum sort du bruit. A confirmer sur 2025-2026, et seulement')
        print('       les cellules a NET positif.')
        for x in cellules[:8]:
            if x['sig'] in TEMOINS:
                continue
            print('       CANDIDAT : %-28s %-4s %-14s ecart %+.4f +/- %.4f'
                  % (x['sig'][:28], x['ut'], x['sortie'][:14], x['ecart'], x['se']))

    print()
    print('  AVERTISSEMENT SUR LA COLONNE NET. Elle vaut brut - spread - swap, et le')
    print('  brut contient la DERIVE du marche : sur 2023-2024 BTC a quintuple, donc')
    print('  une reference prise au hasard rend deja +0,21 R par trade en H4 « sans')
    print('  TP ». Le temoin de bruit pur y affiche un net positif. Seul l ECART')
    print('  APPARIE soustrait cette derive : c est la seule colonne a lire.')
    print()
    print('  Rappel du plancher de bruit du banc : +/- 0,04 a 0,06 R (section 15.4).')
    print('  Un ecart plus petit que ca n est pas interpretable, quel que soit n.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
