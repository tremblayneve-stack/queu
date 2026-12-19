#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LA CONFIRMATION : un seul test, decide avant de voir les donnees.

Ce que la recherche a donne (section 22.6), sur BTC 2023-2024, fenetre jamais
fouillee auparavant : le maximum d une grille de 116 cellules sort du bruit avec
p approche 0,0025, et la cellule de tete est

    signal   RSI 14 en suivi        (RSI > 70 -> achat, RSI < 30 -> vente)
    unite    H4
    sortie   sans TP / 24 bougies   (uniquement le stop, horizon 96 h)
    ecart apparie  +0,6715 +/- 0,1704, soit +/- 0,227 apres chevauchement
    577 entrees, 76,1 % de longs

LE TEST PRE-ENREGISTRE, et il n y en a QU UN : l ecart apparie par
(heure NY, sens) de cette cellule exacte, sur **2025-01-01 au 2026-12-01**,
fenetre que la recherche n a jamais pu voir (elle etait tronquee, verifie par
l audit, section 22.1). Rien n est choisi apres coup : ni le signal, ni l unite
de temps, ni la sortie, ni la fenetre.

CE QUI EST DECLARE D AVANCE, parce que ca deplace le resultat :

  - **Le plafond de la reference au hasard vaut 12 000**, comme dans la
    recherche. La section 22.5 a montre que ce choix deplace l estimation de
    0,05 R : il doit donc etre fixe, pas laisse implicite.
  - **L erreur type est corrigee du chevauchement** : elle est multipliee par
    la racine du nombre de trades simultanes, mesure sur la fenetre de
    confirmation elle-meme. La permutation detruit la dependance temporelle au
    lieu de la preserver (section 22.4).
  - **Le swap suit la regle mesuree** (`tools/nuits_swap.py`, 7 charges par
    semaine), et il est compte par sens : un long BTC paye, un court non.
  - **Le net est affiche AVEC la moyenne de la reference au hasard a cote**,
    parce que sur un marche qui monte le net contient la derive (section 22.3).
    Le seul chiffre interpretable est l ecart.

CE QUI SERAIT UN ECHEC : p >= 0,05 sur ce test, ou un ecart qui tombe sous le
plancher de bruit du banc (+/- 0,04 a 0,06 R), ou un signe qui s inverse.

Les autres cellules de tete de la recherche sont jouees aussi, mais marquees
« non pre-enregistree » : elles servent a voir si la structure tient, pas a
fournir un p. Les deux temoins sont la pour donner le plancher de bruit de
cette fenetre-ci.
"""
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs
import banc_tf_sorties as bt
import nuits_swap as ns
import recherche_btc_2023 as rb
import verdict_motif_suivi as vm

SERIE = r'C:\MT5_work\bougies\BTCUSD_M5_complet.csv'
D0 = datetime(2025, 1, 1, tzinfo=timezone.utc)
D1 = datetime(2026, 12, 1, tzinfo=timezone.utc)

PLAFOND_REF = 12000                 # declare : voir section 22.5
N_PERM = 2000                       # un seul test : on paie
TEMOINS = ('TEMOIN bruit pur', 'achat a 10:00 NY, sans condition')

# LE test, fixe avant de regarder.
PRE_ENREGISTRE = ('RSI 14 en suivi', 'H4', 48, 'sans TP / 24b')

# Les autres cellules de tete de la recherche : structure, pas preuve.
AUSSI = [
    ('RSI 14 en suivi', 'H1', 12, 'sans TP / 24b'),
    ('RSI 14 en suivi', 'M30', 6, 'sans TP / 24b'),
    ('RSI 14 en suivi', 'H4', 48, 'TP 2,2R / 24b'),
    ('RSI 14 en suivi', 'H1', 12, 'TP 2,2R / 24b'),
    ('cassure 20 bougies', 'H4', 48, 'sans TP / 24b'),
    ('compression NR7 puis cassure', 'H4', 48, 'sans TP / 24b'),
    ('TEMOIN bruit pur', 'H4', 48, 'sans TP / 24b'),
    ('TEMOIN bruit pur', 'H1', 12, 'sans TP / 24b'),
    ('achat a 10:00 NY, sans condition', 'H1', 12, 'sans TP / 24b'),
]


def fenetre(m5):
    i0 = sum(1 for x in m5['t'] if x < D0)
    i1 = sum(1 for x in m5['t'] if x < D1)
    return {k: v[i0:i1] for k, v in m5.items()}


def chevauchement(agg, m5, atr, idx, hz, k, srt):
    """Trades simultanement ouverts, mesure sur CETTE fenetre."""
    deb, dur = [], []
    for i, sens in idx:
        a = atr[i]
        if not np.isfinite(a) or a <= 0:
            continue
        e = agg['c'][i]
        brut = (e - (agg['l'][i] - bs.SL_BUFFER * a)) if sens > 0 \
            else ((agg['h'][i] + bs.SL_BUFFER * a) - e)
        dist = min(max(brut, bs.SL_MIN * a), bs.SL_MAX * a)
        if dist <= 0:
            continue
        d5 = int(agg['fin5'][i]) + 1
        bo = hz[i][k]
        if d5 > bo:
            continue
        sl = e - sens * dist
        tp = None if srt['tp'] is None else e + sens * srt['tp'] * dist
        fin = None
        for j in range(d5, bo + 1):
            adv = m5['l'][j] if sens > 0 else m5['h'][j]
            fav = m5['h'][j] if sens > 0 else m5['l'][j]
            if sens * (adv - sl) <= 0 or (tp is not None and sens * (fav - tp) >= 0):
                fin = j
                break
        if fin is None:
            fin = bo
        deb.append(d5)
        dur.append(fin - d5 + 1)
    if not deb:
        return float('nan')
    etendue = max(d + u for d, u in zip(deb, dur)) - min(deb)
    return (float(sum(dur)) / etendue) if etendue > 0 else float('nan')


def cellule(m5, nom_sig, mult, nom_sortie, nperm):
    m5n = len(m5['c'])
    agg = bt.agrege(m5, mult)
    atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
    hz = bt.horizons(agg, m5n)
    S = bs.signaux(agg, atr)
    S['TEMOIN bruit pur'] = bt.temoin_bruit(agg)
    if nom_sig not in S:
        return None
    k = [i for i, x in enumerate(bt.SORTIES) if x['nom'] == nom_sortie][0]
    srt = bt.SORTIES[k]
    ref = bt.reference(agg, mult)
    if len(ref) > PLAFOND_REF:
        ref = ref[::int(np.ceil(len(ref) / float(PLAFOND_REF)))]
    rf = rb.joue_avec_sortie(agg, m5, atr, ref, hz, k, srt)
    sg = rb.joue_avec_sortie(agg, m5, atr, S[nom_sig], hz, k, srt)
    if len(sg) < 60 or len(rf) < 60:
        return None
    A = np.array([x[3] for x in sg]); dA = [(x[1], x[2]) for x in sg]
    B = np.array([x[3] for x in rf]); dB = [(x[1], x[2]) for x in rf]
    st = vm.strates(A, dA, B, dB)
    if st is None:
        return None
    e = vm.ecart(st)
    se = float(vm.boot(st).std(ddof=1))
    sim = chevauchement(agg, m5, atr, S[nom_sig], hz, k, srt)
    fact = np.sqrt(sim) if (np.isfinite(sim) and sim > 1.0) else 1.0
    d = {'n': len(sg), 'nref': len(rf),
         'longs': 100.0 * sum(1 for x in sg if x[2] > 0) / len(sg),
         'ecart': e, 'se': se, 'sim': sim, 'se_cor': se * fact,
         'brut': float(A.mean()), 'ref': float(B.mean()),
         'sp': float(np.mean([x[4] for x in sg])),
         'sw': float(np.mean([x[5] for x in sg]))}
    d['net'] = d['brut'] - d['sp'] - d['sw']
    if nperm:
        nul = vm.perm(st, nperm)
        # La permutation suppose l independance : on elargit sa dispersion du
        # facteur mesure, autour de sa propre mediane.
        med = float(np.median(nul))
        nul_cor = med + (nul - med) * fact
        d['p'] = (float((nul >= e).sum()) + 1.0) / (nperm + 1.0)
        d['p_cor'] = (float((nul_cor >= e).sum()) + 1.0) / (nperm + 1.0)
        d['nul95'] = float(np.percentile(nul, 95))
        d['nul95_cor'] = float(np.percentile(nul_cor, 95))
    return d


def main():
    m5 = bs.charge(SERIE)
    f = fenetre(m5)
    assert f['t'][0] >= D0 and f['t'][-1] < D1, 'fenetre de confirmation mal bornee'
    print('=' * 126)
    print('CONFIRMATION -- un seul test, decide avant de voir les donnees')
    print('=' * 126)
    print('  fenetre : %s a %s, %d bougies M5' % (f['t'][0], f['t'][-1], len(f['c'])))
    print('  jamais vue par la recherche (tronquee, verifie en 22.1).')
    print('  plafond de la reference au hasard : %d (declare, cf. 22.5)' % PLAFOND_REF)
    print('  swap : regle mesuree, %g charges par semaine, compte par sens' % ns.SEMAINE)
    print()

    nom_sig, nom_ut, mult, nom_sortie = PRE_ENREGISTRE
    print('  LE TEST PRE-ENREGISTRE : %s | %s | %s' % (nom_sig, nom_ut, nom_sortie))
    print('  (recherche 2023-2024 : ecart +0,6715 +/- 0,1704)')
    d = cellule(f, nom_sig, mult, nom_sortie, N_PERM)
    if d is None:
        print('    effectif insuffisant : le test ne peut pas etre conduit.')
        return 1
    print('    entrees                      : %d  (%.1f %% de longs)' % (d['n'], d['longs']))
    print('    ecart apparie (heure, sens)  : %+.4f +/- %.4f' % (d['ecart'], d['se']))
    print('    trades simultanes mesures    : %.2f  -> erreur type corrigee +/- %.4f'
          % (d['sim'], d['se_cor']))
    print('    sous permutation (%d)       : 95e centile %+.4f, elargi %+.4f'
          % (N_PERM, d['nul95'], d['nul95_cor']))
    print('    p                            : %.4f   (corrige du chevauchement : %.4f)'
          % (d['p'], d['p_cor']))
    print('    brut %+.4f | reference au hasard %+.4f | spread %.4f | swap %.4f | net %+.4f'
          % (d['brut'], d['ref'], d['sp'], d['sw'], d['net']))
    print()
    verdict = (d['p_cor'] < 0.05 and d['ecart'] - 1.96 * d['se_cor'] > 0.06)
    if verdict:
        print('    => LE CANDIDAT PASSE. p corrige %.4f, et la borne basse de son')
        print('       intervalle (%.4f) depasse le plancher de bruit du banc.'
              % (d['ecart'] - 1.96 * d['se_cor']))
    else:
        raisons = []
        if d['p_cor'] >= 0.05:
            raisons.append('p corrige %.4f >= 0,05' % d['p_cor'])
        if d['ecart'] - 1.96 * d['se_cor'] <= 0.06:
            raisons.append('borne basse %.4f sous le plancher de bruit (0,06)'
                           % (d['ecart'] - 1.96 * d['se_cor']))
        print('    => LE CANDIDAT NE PASSE PAS : %s.' % ' ; '.join(raisons))

    print()
    print('  LES AUTRES CELLULES -- non pre-enregistrees : structure, pas preuve')
    print('    %-30s %-4s %-14s %7s %8s %21s %9s %9s %9s'
          % ('signal', 'UT', 'sortie', 'n', '% longs', 'ecart apparie',
             'simult.', 'ref moy', 'NET'))
    for s2, u2, m2, x2 in AUSSI:
        e = cellule(f, s2, m2, x2, 0)
        if e is None:
            print('    %-30s %-4s %-14s effectif insuffisant' % (s2[:30], u2, x2[:14]))
            continue
        marque = '  <= TEMOIN' if s2 in TEMOINS else ''
        print('    %-30s %-4s %-14s %7d %7.1f %% %+9.4f +/- %.4f %9.2f %+9.4f %+9.4f%s'
              % (s2[:30], u2, x2[:14], e['n'], e['longs'], e['ecart'], e['se_cor'],
                 e['sim'], e['ref'], e['net'], marque))
    print()
    print('    « ref moy » est la moyenne des entrees AU HASARD : c est la derive du')
    print('    marche. Un net positif qui ne depasse pas « ref moy » ne vaut rien.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
