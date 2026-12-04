#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE MOTIF QUI REVIENT : est-ce un avantage, ou un biais de direction ?

CE QUE LA GRILLE A MONTRE

Dans la grille 1 328 cellules (unite de temps x sortie x signal x instrument),
le maximum ne sort pas du bruit (p approche 0,065) et la coupure en deux
moities donne exactement le hasard : 655 cellules sur 1 312 gardent leur signe,
contre 656 attendues. Les deux TEMOINS -- l achat a 10:00 NY sans aucune
condition et une population de bruit pur -- se classent dans les 3 % de tete.
Le haut du classement est donc inexploitable TEL QUEL.

Mais UN motif revient : `RSI 14 en suivi` occupe 14 des 25 premieres places,
sur BTC H1 et H4, NAS100 M30 et H1, GOLD M15. Un maximum isole est du bruit ;
un motif present sur trois instruments et quatre unites de temps est une autre
affaire, et merite son propre test.

L HYPOTHESE A ABATTRE

`RSI 14 en suivi` achete quand le RSI depasse 70 et vend quand il tombe sous
30 : il est donc LONG dans les hausses et COURT dans les baisses. Sur la
fenetre, BTC fait +3,4 %, NAS100 -9,6 %, GOLD -10,2 %, avec des amplitudes
enormes (BTC monte a 87 000 puis redescend a 60 000). Un signal a biais
directionnel sur un marche qui tend ramasse cette tendance sans contenir
aucune information.

La reference au hasard est equilibree 50/50 par construction, et l appariement
par heure de New York ne corrige QUE l heure. Il ne corrige pas la direction.
Un avantage mesure contre une reference equilibree peut donc n etre que du
biais directionnel.

LE TEST

On apparie sur (heure, sens) au lieu de (heure) : les longs du signal sont
compares aux longs du hasard, ses courts a ses courts. Ce qui survit a cet
appariement est de l information ; ce qui disparait etait de la direction.

On met aussi les deux temoins et `cassure 20 bougies` dans le meme tableau :
sans eux, un chiffre n a pas d echelle.

Enfin, le motif est teste comme motif, pas comme maximum : pour chaque couple
(unite de temps, sortie), les trois instruments sont groupes par ponderation
inverse de la variance, avec le Q de Cochran pour dire si les trois racontent
la meme histoire. Et le maximum des 40 couples est confronte a sa propre
distribution sous permutation.
"""
import argparse
import collections
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs
import banc_tf_sorties as bt

ALEA = np.random.default_rng(20261203)
N_BOOT = 6000
N_PERM = 400
N_MIN = 60

MOTIFS = ['RSI 14 en suivi', 'cassure 20 bougies',
          'TEMOIN bruit pur', 'achat a 10:00 NY, sans condition']
ACTIFS = [('NAS100', 'NAS100_s_M5.csv'), ('BTC', 'BTCUSD_M5.csv'),
          ('GOLD', 'XAUUSD_s_M5.csv')]


def strates(A, kA, B, kB):
    """Strates sur une cle quelconque : (heure,) ou (heure, sens)."""
    ca, cb = collections.Counter(kA), collections.Counter(kB)
    ks = [k for k in ca if ca[k] >= 2 and cb.get(k, 0) >= 2]
    if not ks:
        return None
    na = sum(ca[k] for k in ks)
    out = []
    for k in ks:
        ma = np.array([x == k for x in kA])
        mb = np.array([x == k for x in kB])
        out.append((ca[k] / na, A[ma], B[mb]))
    return out


def ecart(st):
    return float(sum(w * (a.mean() - b.mean()) for w, a, b in st))


def boot(st, nboot=N_BOOT):
    out = np.zeros(nboot)
    for w, a, b in st:
        out += w * (a[ALEA.integers(0, a.size, (nboot, a.size))].mean(axis=1)
                    - b[ALEA.integers(0, b.size, (nboot, b.size))].mean(axis=1))
    return out


def perm(st, nperm=N_PERM):
    out = np.zeros(nperm)
    for w, a, b in st:
        na = a.size
        pool = np.concatenate([a, b])
        sh = pool[np.argsort(ALEA.random((nperm, pool.size)), axis=1)]
        out += w * (sh[:, :na].mean(axis=1) - sh[:, na:].mean(axis=1))
    return out


def groupe(vals, ses):
    """Ponderation inverse de la variance + Q de Cochran."""
    v = np.asarray(vals, float); s = np.asarray(ses, float)
    ok = np.isfinite(v) & np.isfinite(s) & (s > 0)
    v, s = v[ok], s[ok]
    if v.size == 0:
        return (float('nan'),) * 4 + (0,)
    w = 1.0 / s ** 2
    m = float((w * v).sum() / w.sum())
    se = float(np.sqrt(1.0 / w.sum()))
    q = float((w * (v - m) ** 2).sum())
    return m, se, q, v.size - 1, v.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--du', default='2026-07-01')
    ap.add_argument('--au', default='2026-12-02')
    ap.add_argument('--bougies', default=r'C:\MT5_work\bougies')
    a = ap.parse_args()
    d0 = datetime.strptime(a.du, '%Y-%m-%d').replace(tzinfo=timezone.utc)
    d1 = datetime.strptime(a.au, '%Y-%m-%d').replace(tzinfo=timezone.utc)
    milieu = d0 + (d1 - d0) / 2

    print('=' * 126)
    print('LE MOTIF QUI REVIENT : avantage, ou biais de direction ?  (%s au %s)'
          % (a.du, a.au))
    print('=' * 126)

    # cellules[(motif, ut, sortie, actif)] = dict
    C = {}
    for nom_act, fich in ACTIFS:
        chemin = os.path.join(a.bougies, fich)
        if not os.path.exists(chemin):
            print('%s introuvable' % chemin); return 2
        m5 = bs.charge(chemin)
        m5n = len(m5['c'])
        for nom_ut, mult in bt.UT:
            agg = bt.agrege(m5, mult)
            atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
            hz = bt.horizons(agg, m5n)
            S = bs.signaux(agg, atr)
            S['TEMOIN bruit pur'] = bt.temoin_bruit(agg)
            ref = bt.joue(agg, m5, atr, bt.reference(agg, mult), hz)
            for mot in MOTIFS:
                if mot not in S:
                    continue
                jx = bt.joue(agg, m5, atr, S[mot], hz)
                for k, srt in enumerate(bt.SORTIES):
                    sg = [x for x in jx[k] if d0 <= x[0] < d1]
                    rf = [x for x in ref[k] if d0 <= x[0] < d1]
                    if len(sg) < N_MIN or len(rf) < N_MIN:
                        continue
                    A = np.array([x[2] for x in sg]); An = np.array([x[3] for x in sg])
                    B = np.array([x[2] for x in rf])
                    hA = [x[1] for x in sg]; hB = [x[1] for x in rf]
                    dA = [(x[1], x[5]) for x in sg]; dB = [(x[1], x[5]) for x in rf]
                    sA = [x[5] for x in sg]; sB = [x[5] for x in rf]
                    st_h = strates(A, hA, B, hB)
                    st_hd = strates(A, dA, B, dB)
                    st_d = strates(A, sA, B, sB)
                    if st_h is None or st_hd is None:
                        continue
                    ts = np.array([x[0] for x in sg])
                    C[(mot, nom_ut, srt['nom'], nom_act)] = {
                        'n': len(sg), 'pct_long': 100.0 * sum(1 for s in sA if s > 0) / len(sA),
                        'net': float(An.mean()),
                        'e_h': ecart(st_h), 'e_hd': ecart(st_hd),
                        'e_d': ecart(st_d) if st_d else float('nan'),
                        'st_hd': st_hd, 'An': An, 'ts': ts, 'A': A,
                        'dA': dA, 'B': B, 'dB': dB, 'milieu': milieu,
                    }

    print()
    print('ETAPE 1 : de quel cote le signal est-il, et le hasard ?')
    print('-' * 126)
    print('  La reference est equilibree par construction. Un motif qui ne l est')
    print('  pas ramasse la tendance de la fenetre sans contenir d information.')
    print('  %-34s %-5s %7s %9s' % ('motif', 'UT', 'n', '% longs'))
    for mot in MOTIFS:
        for nom_ut, _ in bt.UT:
            cc = [v for (m, u, s, ac), v in C.items()
                  if m == mot and u == nom_ut and s == 'sans TP / 24b']
            if not cc:
                continue
            n = sum(v['n'] for v in cc)
            pl = sum(v['pct_long'] * v['n'] for v in cc) / n
            print('  %-34s %-5s %7d %8.1f %%' % (mot, nom_ut, n, pl))
        print()

    print('=' * 126)
    print('ETAPE 2 : LE TEST. Le meme ecart, apparie par heure SEULE puis par (heure, sens)')
    print('=' * 126)
    print('  Groupage des 3 instruments par ponderation inverse de la variance.')
    print('  Q de Cochran : au-dessus d environ 6 pour 2 degres de liberte, les trois')
    print('  instruments ne racontent pas la meme histoire et le groupage ne veut rien dire.')
    print()
    print('  %-34s %-5s %-26s %7s %22s %22s %7s'
          % ('motif', 'UT', 'sortie', 'n', 'ecart par heure', 'apparie (heure,sens)', 'Q'))
    familles = []
    for mot in MOTIFS:
        for nom_ut, _ in bt.UT:
            for srt in bt.SORTIES:
                cl = [(ac, C[(mot, nom_ut, srt['nom'], ac)]) for ac, _ in ACTIFS
                      if (mot, nom_ut, srt['nom'], ac) in C]
                if len(cl) < 2:
                    continue
                e_h, e_hd, se_hd, nets, ns = [], [], [], [], []
                for ac, v in cl:
                    b = boot(v['st_hd'])
                    e_h.append(v['e_h']); e_hd.append(v['e_hd'])
                    se_hd.append(float(b.std(ddof=1)))
                    nets.append(v['net']); ns.append(v['n'])
                mh, _, _, _, _ = groupe(e_h, se_hd)
                m, se, q, ddl, k = groupe(e_hd, se_hd)
                net = float(np.average(nets, weights=ns))
                familles.append({'motif': mot, 'ut': nom_ut, 'sortie': srt['nom'],
                                 'n': sum(ns), 'e_h': mh, 'e_hd': m, 'se': se,
                                 'q': q, 'k': k, 'net': net, 'cl': cl})
    for f in sorted(familles, key=lambda x: -x['e_hd'])[:28]:
        print('  %-34s %-5s %-26s %7d %+9.4f              %+9.4f +/- %.4f %6.1f'
              % (f['motif'], f['ut'], f['sortie'], f['n'], f['e_h'],
                 f['e_hd'], f['se'], f['q']))

    print()
    print('=' * 126)
    print('ETAPE 3 : ce que l appariement par direction a enleve')
    print('=' * 126)
    for mot in MOTIFS:
        ff = [f for f in familles if f['motif'] == mot]
        if not ff:
            continue
        gh = float(np.mean([f['e_h'] for f in ff]))
        gd = float(np.mean([f['e_hd'] for f in ff]))
        best = max(ff, key=lambda x: x['e_hd'])
        print('  %-34s %3d couples | moyenne par heure %+.4f -> appariee %+.4f (%+.1f %%)'
              % (mot, len(ff), gh, gd, 100.0 * (gd - gh) / abs(gh) if gh else 0.0))
        print('  %-34s meilleur couple apparie : %s %s, %+.4f +/- %.4f, Q %.1f, net %+.4f'
              % ('', best['ut'], best['sortie'], best['e_hd'], best['se'],
                 best['q'], best['net']))

    # ------------------------------------------------------------------
    vrais = [f for f in familles if not f['motif'].startswith(('TEMOIN', 'achat'))]
    if not vrais:
        print('aucune famille reelle'); return 1
    meilleur = max(vrais, key=lambda x: x['e_hd'])
    print()
    print('=' * 126)
    print('ETAPE 4 : le meilleur des %d couples contre sa propre distribution sous permutation'
          % len(familles))
    print('=' * 126)
    print('  Les %d couples sont groupes de la meme facon dans chaque permutation,' % len(familles))
    print('  et on releve le meilleur. C est le point de comparaison du maximum.')
    maxima = np.full(N_PERM, -9.0)
    for f in familles:
        pv, ps = [], []
        for ac, v in f['cl']:
            p = perm(v['st_hd'])
            pv.append(p); ps.append(float(boot(v['st_hd']).std(ddof=1)))
        pv = np.array(pv); w = 1.0 / np.array(ps) ** 2
        grp = (pv * w[:, None]).sum(axis=0) / w.sum()
        maxima = np.maximum(maxima, grp)
    maxima.sort()
    battus = int((maxima >= meilleur['e_hd']).sum())
    p = (battus + 1.0) / (N_PERM + 1.0)
    print()
    print('  meilleur couple reel : %s / %s / %s'
          % (meilleur['motif'], meilleur['ut'], meilleur['sortie']))
    print('    ecart apparie %+.4f +/- %.4f sur %d entrees, Q %.1f, NET %+.4f'
          % (meilleur['e_hd'], meilleur['se'], meilleur['n'], meilleur['q'], meilleur['net']))
    print('  sous le hasard : median %+.4f | 95e centile %+.4f | max %+.4f'
          % (maxima[N_PERM // 2], maxima[int(.95 * (N_PERM - 1))], maxima[-1]))
    print('  %d des %d permutations font aussi bien ou mieux  ->  p approche = %.3f'
          % (battus, N_PERM, p))

    # ------------------------------------------------------------------
    print()
    print('=' * 126)
    print('ETAPE 5 : le meilleur couple, coupe en deux moities, apparie par direction')
    print('=' * 126)
    print('  %-8s %7s %22s %7s %22s' % ('actif', 'n 1re', '1re moitie', 'n 2e', '2e (jamais vue)'))
    for ac, v in meilleur['cl']:
        m1 = v['ts'] < v['milieu']; m2 = ~m1
        if m1.sum() < 25 or m2.sum() < 25:
            print('  %-8s effectifs trop faibles pour couper' % ac); continue
        d1_ = [k for k, mm in zip(v['dA'], m1) if mm]
        d2_ = [k for k, mm in zip(v['dA'], m2) if mm]
        s1 = strates(v['A'][m1], d1_, v['B'], v['dB'])
        s2 = strates(v['A'][m2], d2_, v['B'], v['dB'])
        print('  %-8s %7d %+21.4f %7d %+21.4f'
              % (ac, int(m1.sum()), ecart(s1) if s1 else float('nan'),
                 int(m2.sum()), ecart(s2) if s2 else float('nan')))
    print()
    if p <= 0.05:
        print('  Le motif SURVIT a l appariement par direction et sort du bruit.')
    else:
        print('  Le motif NE SORT PAS du bruit une fois la direction appariee.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
