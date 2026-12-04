#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc d'essai de signaux d'une AUTRE NATURE que le canal + FVG.

    python tools/banc_signaux.py --du 2026-07-01 --au 2026-12-02

CE QUE CE BANC FAIT, ET CE QU'IL NE PEUT PAS FAIRE

Il mesure, pour chaque signal et chaque instrument, l'esperance en R sous une
regle de sortie FIXE -- la meme que les trades fictifs de l'EA, deja validee :
  entree a la cloture de la bougie du signal ;
  stop sous le plus bas de la bougie (buffer compris), borne entre 1,0 et 2,5
    fois l'ATR M5 -- bornes exprimees en ATR, donc valables sur les trois
    instruments malgre leurs echelles differentes ;
  objectif a +2,2 R ; sortie au marche apres 24 bougies ;
  si le stop et l'objectif sont touches dans la MEME bougie, c'est une perte
    (hypothese conservatrice, celle de l'EA).

La reference n'est JAMAIS zero. Sur un marche qui monte, acheter au hasard
gagne. La reference est une population d'entrees AU HASARD suivies par la meme
regle, appariee par heure de New York.

LE PROBLEME QUE CE BANC NE PEUT PAS FAIRE DISPARAITRE

On teste N signaux x 3 instruments sur 5 mois. Le meilleur de N ressort
flatteur meme si aucun n'a d'avantage : c'est ce qui a produit un faux +0,103 R
dans la grille 28 cellules (p approche 0,94) et un faux +0,105 R sur une courbe
de seuils (p approche 0,174). Le banc donne donc TOUJOURS trois choses a cote
du classement :
  1. la distribution du MEILLEUR ecart sous permutation, qui est le vrai point
     de comparaison ;
  2. la coupure en deux moities : un signal selectionne sur la 1re doit tenir
     sur la 2e, qui n'a pas servi a le choisir ;
  3. l'effectif et l'intervalle de confiance de chaque cellule, parce qu'un
     chiffre sans eux n'est pas un resultat.

Les parametres de chaque signal sont CONVENTIONNELS et fixes d'avance (RSI 14 a
30/70, cassure a 20 bougies, EMA 12/26...). Aucun n'est balaye : balayer
multiplierait le nombre de candidats et donc le mirage.
"""
import argparse
import csv
import collections
import math
import os
import sys
from datetime import datetime, timedelta, timezone

import numpy as np

ALEA = np.random.default_rng(20261201)
N_BOOT = 20000
N_PERM = 300
N_MIN = 60            # une cellule sous ce nombre d'entrees n'est pas evaluable

# Regle de sortie, en multiples de l'ATR M5 -- valeurs de l'EA BTC, qui est la
# version du meme code deja exprimee en ATR et donc portable d'un actif a l'autre.
SL_BUFFER = 0.15
SL_MIN = 1.0
SL_MAX = 2.5
TP_RR = 2.2
BARRES_MAX = 24
DECALAGE_NY = -7      # heure serveur = heure NY + 7 (PU Prime, mesure)


# ---------------------------------------------------------------------------
# Donnees
# ---------------------------------------------------------------------------
def charge(chemin):
    t, o, h, l, c, sp = [], [], [], [], [], []
    with open(chemin, encoding='utf-8') as f:
        for x in csv.DictReader(f, delimiter=';'):
            t.append(datetime.strptime(x['temps_serveur'], '%Y.%m.%d %H:%M').replace(tzinfo=timezone.utc))
            o.append(float(x['open'])); h.append(float(x['high']))
            l.append(float(x['low'])); c.append(float(x['close']))
            sp.append(float(x['spread']))
    return {'t': t, 'o': np.array(o), 'h': np.array(h), 'l': np.array(l),
            'c': np.array(c), 'sp': np.array(sp)}


def atr_wilder(h, l, c, n=14):
    tr = np.empty(len(c))
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum(h[1:] - l[1:],
                        np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
    a = np.full(len(c), np.nan)
    if len(c) <= n:
        return a
    a[n] = tr[1:n + 1].mean()
    for i in range(n + 1, len(c)):
        a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return a


def rsi_wilder(c, n=14):
    d = np.diff(c, prepend=c[0])
    g = np.where(d > 0, d, 0.0)
    p = np.where(d < 0, -d, 0.0)
    r = np.full(len(c), np.nan)
    if len(c) <= n:
        return r
    mg, mp = g[1:n + 1].mean(), p[1:n + 1].mean()
    for i in range(n, len(c)):
        if i > n:
            mg = (mg * (n - 1) + g[i]) / n
            mp = (mp * (n - 1) + p[i]) / n
        r[i] = 100.0 if mp == 0 else 100.0 - 100.0 / (1.0 + mg / mp)
    return r


def ema(c, n):
    k = 2.0 / (n + 1)
    e = np.full(len(c), np.nan)
    if len(c) < n:
        return e
    e[n - 1] = c[:n].mean()
    for i in range(n, len(c)):
        e[i] = c[i] * k + e[i - 1] * (1 - k)
    return e


def plus_haut(h, n):
    out = np.full(len(h), np.nan)
    for i in range(n, len(h)):
        out[i] = h[i - n:i].max()
    return out


def plus_bas(l, n):
    out = np.full(len(l), np.nan)
    for i in range(n, len(l)):
        out[i] = l[i - n:i].min()
    return out


# ---------------------------------------------------------------------------
# Regle de sortie fixe : identique pour TOUS les signaux et pour le hasard
# ---------------------------------------------------------------------------
def denouement(d, i, sens, atr, point):
    """Resultat en R d'une entree a la cloture de la bougie i, dans le sens
    donne. Rend None si l'entree n'est pas realisable."""
    a = atr[i]
    if not np.isfinite(a) or a <= 0:
        return None
    entree = d['c'][i]
    brut = (entree - (d['l'][i] - SL_BUFFER * a)) if sens > 0 else ((d['h'][i] + SL_BUFFER * a) - entree)
    dist = min(max(brut, SL_MIN * a), SL_MAX * a)
    if dist <= 0:
        return None
    sl = entree - dist if sens > 0 else entree + dist
    tp = entree + TP_RR * dist if sens > 0 else entree - TP_RR * dist
    fin = min(i + 1 + BARRES_MAX, len(d['c']))
    for j in range(i + 1, fin):
        touche_sl = (d['l'][j] <= sl) if sens > 0 else (d['h'][j] >= sl)
        touche_tp = (d['h'][j] >= tp) if sens > 0 else (d['l'][j] <= tp)
        if touche_sl and touche_tp:
            return (-1.0, dist, j - i)          # meme bougie : perte, par prudence
        if touche_sl:
            return (-1.0, dist, j - i)
        if touche_tp:
            return (TP_RR, dist, j - i)
    if fin - 1 <= i:
        return None
    sortie = d['c'][fin - 1]
    r = (sortie - entree) / dist if sens > 0 else (entree - sortie) / dist
    return (float(r), dist, fin - 1 - i)


def heure_ny(ts):
    return (ts + timedelta(hours=DECALAGE_NY)).hour


def joue(d, atr, point, indices_sens):
    """indices_sens : liste de (i, sens). Rend la liste des entrees jouees."""
    out = []
    for i, sens in indices_sens:
        res = denouement(d, i, sens, atr, point)
        if res is None:
            continue
        r, dist, bars = res
        cout = (d['sp'][i] * point) / dist
        out.append({'i': i, 'h': heure_ny(d['t'][i]), 'ts': d['t'][i],
                    'R': r, 'Rn': r - cout, 'bars': bars, 'sens': sens})
    return out


# ---------------------------------------------------------------------------
# Les signaux. Parametres conventionnels, fixes d'avance, jamais balayes.
# ---------------------------------------------------------------------------
def signaux(d, atr):
    c, h, l, o = d['c'], d['h'], d['l'], d['o']
    n = len(c)
    rsi = rsi_wilder(c, 14)
    e12, e26 = ema(c, 12), ema(c, 26)
    hh20, bb20 = plus_haut(h, 20), plus_bas(l, 20)
    hh7, bb7 = plus_haut(h, 7), plus_bas(l, 7)
    rng = h - l
    S = {}

    def ajoute(nom, f):
        S[nom] = [(i, s) for i in range(30, n - BARRES_MAX - 1)
                  for s in (f(i),) if s]

    # 1. CASSURE : cloture au-dela du plus haut des 20 dernieres bougies -> suivi
    ajoute('cassure 20 bougies', lambda i:
           1 if (np.isfinite(hh20[i]) and c[i] > hh20[i]) else
           (-1 if (np.isfinite(bb20[i]) and c[i] < bb20[i]) else 0))

    # 2. L'INVERSE de la cassure : la fausse cassure se retourne
    ajoute('cassure 20 inversee', lambda i:
           -1 if (np.isfinite(hh20[i]) and c[i] > hh20[i]) else
           (1 if (np.isfinite(bb20[i]) and c[i] < bb20[i]) else 0))

    # 3. RSI en exces -> retour a la moyenne (parametres du manuel : 14, 30/70)
    ajoute('RSI 14 sous 30 / sur 70', lambda i:
           1 if (np.isfinite(rsi[i]) and rsi[i] < 30) else
           (-1 if (np.isfinite(rsi[i]) and rsi[i] > 70) else 0))

    # 4. RSI en exces -> suivi (l'hypothese inverse)
    ajoute('RSI 14 en suivi', lambda i:
           -1 if (np.isfinite(rsi[i]) and rsi[i] < 30) else
           (1 if (np.isfinite(rsi[i]) and rsi[i] > 70) else 0))

    # 5. EXPANSION DE VOLATILITE : bougie de plus de 2 ATR, dans son sens
    ajoute('bougie > 2 ATR, son sens', lambda i:
           0 if not np.isfinite(atr[i]) or rng[i] < 2 * atr[i] else (1 if c[i] > o[i] else -1))

    # 6. La meme, a contre-sens
    ajoute('bougie > 2 ATR, contresens', lambda i:
           0 if not np.isfinite(atr[i]) or rng[i] < 2 * atr[i] else (-1 if c[i] > o[i] else 1))

    # 7. COMPRESSION puis cassure : plus petite amplitude des 7, puis sortie
    def nr7(i):
        if i < 8 or not np.isfinite(hh7[i]):
            return 0
        if rng[i - 1] != min(rng[i - 7:i]):
            return 0
        return 1 if c[i] > h[i - 1] else (-1 if c[i] < l[i - 1] else 0)
    ajoute('compression NR7 puis cassure', nr7)

    # 8. SERIE : trois clotures dans le meme sens -> suivi
    ajoute('3 clotures de suite, suivi', lambda i:
           1 if (c[i] > c[i-1] > c[i-2] > c[i-3]) else
           (-1 if (c[i] < c[i-1] < c[i-2] < c[i-3]) else 0))

    # 9. SERIE : trois clotures dans le meme sens -> epuisement
    ajoute('3 clotures de suite, contre', lambda i:
           -1 if (c[i] > c[i-1] > c[i-2] > c[i-3]) else
           (1 if (c[i] < c[i-1] < c[i-2] < c[i-3]) else 0))

    # 10. CROISEMENT DE MOYENNES (12/26), classique
    ajoute('croisement EMA 12/26', lambda i:
           0 if not (np.isfinite(e12[i]) and np.isfinite(e26[i]) and np.isfinite(e12[i-1])) else
           (1 if (e12[i] > e26[i] and e12[i-1] <= e26[i-1]) else
            (-1 if (e12[i] < e26[i] and e12[i-1] >= e26[i-1]) else 0)))

    # 11. ECART D'OUVERTURE : trou de plus de 1 ATR par rapport a la cloture
    #     precedente -> on joue le comblement
    ajoute('trou > 1 ATR, comblement', lambda i:
           0 if not np.isfinite(atr[i]) or abs(o[i] - c[i-1]) < atr[i] else
           (-1 if o[i] > c[i-1] else 1))

    # 12. EFFET D'HEURE PUR : achat a la premiere bougie de 10:00 NY, sans
    #     aucune condition de prix. Controle : si CA ressort, c'est que la
    #     reference au hasard est mal construite.
    ajoute('achat a 10:00 NY, sans condition', lambda i:
           1 if (heure_ny(d['t'][i]) == 10 and d['t'][i].minute == 0) else 0)

    return S


def hasard(d, atr):
    """Reference : une bougie sur six, sens tire d'un hachage deterministe de
    l'heure -- meme principe que l'EA, pour que la population soit
    reproductible et independante des signaux testes."""
    out = []
    for i in range(30, len(d['c']) - BARRES_MAX - 1, 6):
        v = int(d['t'][i].timestamp())
        v = (v * 2654435761) & 0xFFFFFFFF
        out.append((i, 1 if ((v >> 8) & 1) else -1))
    return out


# ---------------------------------------------------------------------------
# Comparaison
# ---------------------------------------------------------------------------
def ecart_h(a, b, cle='R'):
    ga, gb = collections.defaultdict(list), collections.defaultdict(list)
    for x in a:
        ga[x['h']].append(x[cle])
    for x in b:
        gb[x['h']].append(x[cle])
    com = [k for k in ga if k in gb and len(ga[k]) >= 2 and len(gb[k]) >= 2]
    if not com:
        return float('nan')
    na = sum(len(ga[k]) for k in com)
    return sum(len(ga[k]) / na * (np.mean(ga[k]) - np.mean(gb[k])) for k in com)


def ic_ecart(a, b, cle='R'):
    ga, gb = collections.defaultdict(list), collections.defaultdict(list)
    for x in a:
        ga[x['h']].append(x[cle])
    for x in b:
        gb[x['h']].append(x[cle])
    com = [k for k in ga if k in gb and len(ga[k]) >= 2 and len(gb[k]) >= 2]
    if not com:
        return (float('nan'), float('nan'))
    na = sum(len(ga[k]) for k in com)
    out = np.zeros(N_BOOT)
    for k in com:
        A, B = np.asarray(ga[k], float), np.asarray(gb[k], float)
        out += (len(ga[k]) / na) * (A[ALEA.integers(0, A.size, (N_BOOT, A.size))].mean(axis=1)
                                    - B[ALEA.integers(0, B.size, (N_BOOT, B.size))].mean(axis=1))
    return (float(np.quantile(out, .025)), float(np.quantile(out, .975)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--du', default='2026-07-01')
    ap.add_argument('--au', default='2026-12-02')
    ap.add_argument('--bougies', default=r'C:\MT5_work\bougies')
    a = ap.parse_args()
    d0 = datetime.strptime(a.du, '%Y-%m-%d').replace(tzinfo=timezone.utc)
    d1 = datetime.strptime(a.au, '%Y-%m-%d').replace(tzinfo=timezone.utc)
    milieu = d0 + (d1 - d0) / 2

    fichiers = [('NAS100', 'NAS100_s_M5.csv'), ('BTC', 'BTCUSD_M5.csv'), ('GOLD', 'XAUUSD_s_M5.csv')]
    cellules = []
    print('=' * 120)
    print('BANC D ESSAI -- %s au %s, bougies M5, regle de sortie fixe (+%.1f R / -1 R / %d bougies)'
          % (a.du, a.au, TP_RR, BARRES_MAX))
    print('=' * 120)

    for nom_act, fich in fichiers:
        chemin = os.path.join(a.bougies, fich)
        if not os.path.exists(chemin):
            print('  %s : %s introuvable' % (nom_act, chemin))
            continue
        d = charge(chemin)
        atr = atr_wilder(d['h'], d['l'], d['c'], 14)
        point = 0.01
        S = signaux(d, atr)
        haz_tous = joue(d, atr, point, hasard(d, atr))
        haz = [x for x in haz_tous if d0 <= x['ts'] < d1]
        print()
        print('  %s : %d bougies | reference au hasard : %d entrees, moyenne brute %+.4f R'
              % (nom_act, len(d['c']), len(haz), np.mean([x['R'] for x in haz]) if haz else float('nan')))
        print('    %-32s %7s %10s %26s %10s' % ('signal', 'n', 'moy brute', 'ecart / hasard', 'moy nette'))
        for nom_sig, idx in sorted(S.items()):
            joues = [x for x in joue(d, atr, point, idx) if d0 <= x['ts'] < d1]
            if len(joues) < N_MIN:
                print('    %-32s %7d   (moins de %d entrees : non evaluable)' % (nom_sig, len(joues), N_MIN))
                continue
            e = ecart_h(joues, haz)
            lo, hi = ic_ecart(joues, haz)
            print('    %-32s %7d %+10.4f   [%+.4f ; %+.4f] %+10.4f'
                  % (nom_sig, len(joues), np.mean([x['R'] for x in joues]), lo, hi,
                     np.mean([x['Rn'] for x in joues])))
            cellules.append({'actif': nom_act, 'signal': nom_sig, 'n': len(joues),
                             'ecart': e, 'lo': lo, 'hi': hi,
                             'joues': joues, 'haz': haz, 'milieu': milieu})

    if not cellules:
        print('aucune cellule evaluable')
        return 1

    print()
    print('=' * 120)
    print('CLASSEMENT des %d cellules (signal x instrument)' % len(cellules))
    print('=' * 120)
    for k, cc in enumerate(sorted(cellules, key=lambda x: -x['ecart']), 1):
        etoile = ' *' if cc['lo'] > 0 else ('  ' if cc['hi'] > 0 else ' -')
        print('  %2d.%s %-8s %-32s %6d entrees  ecart %+7.4f  IC [%+.4f ; %+.4f]'
              % (k, etoile, cc['actif'], cc['signal'], cc['n'], cc['ecart'], cc['lo'], cc['hi']))
    print('   * = intervalle entierement au-dessus de zero')

    # ------------------------------------------------------------------
    meilleure = max(cellules, key=lambda x: x['ecart'])
    print()
    print('=' * 120)
    print('CONTROLE 1 : %d permutations, distribution du MEILLEUR ecart des %d cellules sous le hasard'
          % (N_PERM, len(cellules)))
    print('=' * 120)
    print('  Dans chaque permutation, les resultats sont melanges a l interieur de')
    print('  chaque cellule : effectifs et repartition horaire preserves, lien avec')
    print('  le resultat detruit. On releve le meilleur ecart des %d cellules.' % len(cellules))
    maxima = []
    for _ in range(N_PERM):
        best = -9.0
        for cc in cellules:
            tous = np.array([x['R'] for x in cc['joues']] + [x['R'] for x in cc['haz']])
            tous = tous[ALEA.permutation(tous.size)]
            nj = len(cc['joues'])
            A = [{'h': x['h'], 'R': r} for x, r in zip(cc['joues'], tous[:nj])]
            B = [{'h': x['h'], 'R': r} for x, r in zip(cc['haz'], tous[nj:])]
            e = ecart_h(A, B)
            if e == e and e > best:
                best = e
        maxima.append(best)
    maxima.sort()
    battus = sum(1 for m in maxima if m >= meilleure['ecart'])
    p = (battus + 1) / (len(maxima) + 1)
    print()
    print('  meilleure cellule reelle : %s / %s, ecart %+.4f sur %d entrees'
          % (meilleure['actif'], meilleure['signal'], meilleure['ecart'], meilleure['n']))
    print('  meilleur ecart sous le hasard : median %+.4f | 95e centile %+.4f | max %+.4f'
          % (maxima[len(maxima) // 2], maxima[int(.95 * (len(maxima) - 1))], maxima[-1]))
    print('  %d des %d permutations font aussi bien ou mieux  ->  p approche = %.3f' % (battus, len(maxima), p))
    print()
    if p <= 0.05:
        print('  La meilleure cellule SORT de la distribution du bruit.')
    else:
        print('  La meilleure cellule NE SORT PAS du bruit : chercher le maximum de %d' % len(cellules))
        print('  cellules produit cet ecart tout seul.')

    # ------------------------------------------------------------------
    print()
    print('=' * 120)
    print('CONTROLE 2 : coupure en deux moities -- choisir sur la 1re, verifier sur la 2e')
    print('=' * 120)
    print('  La 2e moitie n a pas servi a selectionner. C est le seul test qui compte')
    print('  pour un candidat sorti d un classement.')
    print('  %-8s %-32s %22s %22s' % ('actif', 'signal', '1re moitie', '2e moitie (jamais vue)'))
    choix = []
    for cc in cellules:
        m = cc['milieu']
        j1 = [x for x in cc['joues'] if x['ts'] < m]
        j2 = [x for x in cc['joues'] if x['ts'] >= m]
        h1 = [x for x in cc['haz'] if x['ts'] < m]
        h2 = [x for x in cc['haz'] if x['ts'] >= m]
        if min(len(j1), len(j2)) < N_MIN // 2:
            continue
        e1, e2 = ecart_h(j1, h1), ecart_h(j2, h2)
        choix.append((e1, e2, cc, len(j1), len(j2)))
    choix.sort(key=lambda x: -x[0])
    for e1, e2, cc, n1, n2 in choix[:8]:
        print('  %-8s %-32s %+8.4f (n=%4d)  %+8.4f (n=%4d)' % (cc['actif'], cc['signal'], e1, n1, e2, n2))
    if choix:
        g1 = choix[0]
        print()
        print('  Le meilleur de la 1re moitie (%s / %s, %+.4f) rend %+.4f sur la 2e.'
              % (g1[2]['actif'], g1[2]['signal'], g1[0], g1[1]))
        acc = sum(1 for e1, e2, _, _, _ in choix if (e1 > 0) == (e2 > 0))
        print('  %d des %d cellules gardent le meme signe entre les deux moities' % (acc, len(choix)))
        print('  (le hasard en donnerait environ la moitie, soit %d).' % (len(choix) // 2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
