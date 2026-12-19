#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Grille UNITE DE TEMPS x METHODE DE SORTIE, sur la fenetre du banc de signaux.

    python tools/banc_tf_sorties.py --du 2026-07-01 --au 2026-12-02

POURQUOI CE TEST

Tout ce qui a ete mesure jusqu ici tenait DEUX choses fixes : les bougies M5 et
une regle de sortie unique (+2,2 R / -1 R / 24 bougies). Le signal le plus
solide trouve -- cassure 20 inversee sur BTC -- bat le hasard de facon etablie
mais finit net NEGATIF, a environ 7 % de la rentabilite.

Le coût en R n est pas une constante : c est  spread / distance du stop.  Le
spread BTC du flux est FIXE a 16,94 $ (mesure : median = moyenne = 5e = 95e
centile = 1694 points sur 52 694 bougies). La distance du stop, elle, est
proportionnelle a l ATR de l unite de temps. Passer de M5 a M30 multiplie l ATR
par environ racine(6), donc DIVISE le coût en R par autant. C est la seule
facon connue de recuperer la marge manquante sans changer de courtier.

La methode de sortie, elle, change le rapport gain/perte et le temps
d exposition. Les deux leviers sont donc testes ensemble, sur les MEMES entrees.

LE PIEGE, ET COMMENT IL EST TRAITE

13 signaux x 3 instruments x 5 unites de temps x 8 sorties = 1 560 cellules.
Le maximum de 1 560 cellules est spectaculaire meme si rien n a d avantage :
c est exactement ce qui a produit un faux +0,103 R dans une grille de 28
cellules. Trois garde-fous, tous obligatoires :

  1. la distribution du MEILLEUR ecart de TOUTE la grille sous permutation ;
  2. deux TEMOINS qui ne doivent pas gagner -- l achat a 10:00 NY sans
     condition, et une population de bruit pur ;
  3. la coupure en deux moities pour tout candidat sorti du classement.

CE QUI EST AMELIORE PAR RAPPORT AU BANC M5

Le denouement est resolu sur les bougies M5 SOUS-JACENTES, pas sur la bougie
agregee. Sur une bougie H1, demander "le stop ou l objectif a-t-il ete touche
d abord" en ne voyant que le haut et le bas de l heure est indecidable, et
l hypothese prudente (perte) devient si pessimiste qu elle fabrique un faux
resultat negatif. En descendant au M5 l ambiguite devient rare.

Les parametres des signaux sont ceux du banc M5, importes du meme fichier :
aucune variante, aucun balayage. Seules les sorties et les unites de temps
changent.
"""
import argparse
import collections
import math
import os
import sys
from datetime import datetime, timedelta, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs           # memes signaux, memes bornes de stop

ALEA = np.random.default_rng(20261202)
N_PERM = 200
N_BOOT = 8000
N_MIN = 60
REF_MAX = 4000                 # plafond de la reference au hasard, par cellule
POINT = 0.01                   # memes unites que le banc M5

# Unites de temps, en multiples de M5.
UT = [('M5', 1), ('M15', 3), ('M30', 6), ('H1', 12), ('H4', 48)]

# Les huit methodes de sortie. 'bars' est un nombre de bougies DE L UNITE DE
# TEMPS testee : l horizon en temps reel grandit donc avec elle, ce qui fait
# partie de ce qu on veut mesurer.
SORTIES = [
    {'nom': 'TP 2,2R / 24b',        'tp': 2.2,  'be': None, 'trail': None, 'bars': 24},
    {'nom': 'TP 1,0R / 24b',        'tp': 1.0,  'be': None, 'trail': None, 'bars': 24},
    {'nom': 'TP 4,0R / 24b',        'tp': 4.0,  'be': None, 'trail': None, 'bars': 24},
    {'nom': 'sans TP / 24b',        'tp': None, 'be': None, 'trail': None, 'bars': 24},
    {'nom': 'seuil mort +1R, TP 2,2R', 'tp': 2.2, 'be': 1.0, 'trail': None, 'bars': 24},
    {'nom': 'suiveur 1,5 ATR',      'tp': None, 'be': None, 'trail': 1.5,  'bars': 24},
    {'nom': 'suiveur 0,75 ATR',     'tp': None, 'be': None, 'trail': 0.75, 'bars': 24},
    {'nom': 'sans TP / 6b',         'tp': None, 'be': None, 'trail': None, 'bars': 6},
]


# ---------------------------------------------------------------------------
# Agregation M5 -> unite de temps superieure
# ---------------------------------------------------------------------------
def agrege(m5, mult):
    """Rend la serie agregee et, pour chaque bougie agregee, l index de la
    DERNIERE bougie M5 qu elle contient : c est de la que part le chemin."""
    if mult == 1:
        return {'t': m5['t'], 'o': m5['o'], 'h': m5['h'], 'l': m5['l'],
                'c': m5['c'], 'sp': m5['sp'],
                'fin5': np.arange(len(m5['c']))}
    pas = 300 * mult
    cle = np.array([int(x.timestamp()) // pas for x in m5['t']])
    coupe = np.flatnonzero(np.diff(cle)) + 1
    deb = np.concatenate(([0], coupe))
    fin = np.concatenate((coupe, [len(cle)])) - 1       # inclusif
    t, o, h, l, c, sp = [], [], [], [], [], []
    for a, b in zip(deb, fin):
        t.append(datetime.fromtimestamp(int(cle[a]) * pas, tz=timezone.utc))
        o.append(m5['o'][a]); h.append(m5['h'][a:b + 1].max())
        l.append(m5['l'][a:b + 1].min()); c.append(m5['c'][b])
        sp.append(m5['sp'][b])
    return {'t': t, 'o': np.array(o), 'h': np.array(h), 'l': np.array(l),
            'c': np.array(c), 'sp': np.array(sp), 'fin5': fin}


# ---------------------------------------------------------------------------
# Denouement : UN seul parcours des bougies M5, les huit sorties ensemble
# ---------------------------------------------------------------------------
def denoue(m5h, m5l, m5c, deb5, fins5, entree, dist, sens, atr_tf):
    """fins5[k] = derniere bougie M5 de l horizon de la sortie k.
    Rend la liste des resultats en R, un par sortie (None si non realisable)."""
    nmax = max(fins5)
    if deb5 > nmax:
        return None
    sl0 = entree - sens * dist
    res = [None] * len(SORTIES)
    sl = [sl0] * len(SORTIES)
    tp = [None if s['tp'] is None else entree + sens * s['tp'] * dist for s in SORTIES]
    exc = 0.0                                   # meilleure excursion favorable, en prix
    vivants = len(SORTIES)
    for j in range(deb5, nmax + 1):
        hi, lo = m5h[j], m5l[j]
        adverse = lo if sens > 0 else hi
        favorable = hi if sens > 0 else lo
        exc_courant = max(exc, sens * (favorable - entree))
        for k, s in enumerate(SORTIES):
            if res[k] is not None:
                continue
            if sens * (adverse - sl[k]) <= 0:           # stop touche
                res[k] = (sl[k] - entree) * sens / dist
                vivants -= 1
                continue
            if tp[k] is not None and sens * (favorable - tp[k]) >= 0:
                res[k] = s['tp']
                vivants -= 1
                continue
            if j >= fins5[k]:                            # fin d horizon
                res[k] = (m5c[j] - entree) * sens / dist
                vivants -= 1
                continue
            # deplacements de stop, APRES les tests : jamais de stop qui
            # arrive en retard pour sauver une bougie deja perdante.
            if s['be'] is not None and sens * (favorable - entree) >= s['be'] * dist:
                if sens * (entree - sl[k]) > 0:
                    sl[k] = entree
            if s['trail'] is not None:
                nouveau = entree + sens * (exc_courant - s['trail'] * atr_tf)
                if sens * (nouveau - sl[k]) > 0:
                    sl[k] = nouveau
        exc = exc_courant
        if vivants == 0:
            break
    return res


def joue(agg, m5, atr, indices_sens, horizons5):
    """horizons5[i][k] = derniere bougie M5 de l horizon de la sortie k pour
    une entree a la bougie agregee i."""
    n = len(agg['c'])
    sorties = [[] for _ in SORTIES]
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
        fins5 = horizons5[i]
        res = denoue(m5['h'], m5['l'], m5['c'], deb5, fins5, entree, dist, sens, a)
        if res is None:
            continue
        cout = (agg['sp'][i] * POINT) / dist
        heure = bs.heure_ny(agg['t'][i])
        for k, r in enumerate(res):
            if r is None:
                continue
            sorties[k].append((agg['t'][i], heure, float(r), float(r) - cout,
                               cout, int(sens)))
    return sorties


def horizons(agg, m5n):
    """Pre-calcul, pour chaque bougie agregee, de la fin d horizon en index M5
    de chacune des huit sorties."""
    n = len(agg['c'])
    fin5 = agg['fin5']
    out = []
    for i in range(n):
        ligne = []
        for s in SORTIES:
            j = min(i + s['bars'], n - 1)
            ligne.append(int(min(fin5[j], m5n - 1)))
        out.append(ligne)
    return out


# ---------------------------------------------------------------------------
# Temoin de bruit pur : deuxieme population au hasard, hachage different.
# Son ecart contre la reference doit etre nul. S il sort du lot, le banc est
# casse, et aucun autre chiffre du tableau ne vaut rien.
# ---------------------------------------------------------------------------
def temoin_bruit(agg):
    out = []
    n = len(agg['c'])
    for i in range(30, n - 25, 5):
        v = (int(agg['t'][i].timestamp()) * 40503) & 0xFFFFFFFF
        out.append((i, 1 if ((v >> 11) & 1) else -1))
    return out


def reference(agg, mult):
    """Reference au hasard, assez dense pour chaque unite de temps."""
    pas = max(1, 6 // mult)
    out = []
    n = len(agg['c'])
    for i in range(30, n - 25, pas):
        v = (int(agg['t'][i].timestamp()) * 2654435761) & 0xFFFFFFFF
        out.append((i, 1 if ((v >> 8) & 1) else -1))
    return out


# ---------------------------------------------------------------------------
# Comparaison appariee par heure de New York
# ---------------------------------------------------------------------------
def strates(A, hA, B, hB):
    hs = [k for k in set(hA.tolist()) & set(hB.tolist())
          if (hA == k).sum() >= 2 and (hB == k).sum() >= 2]
    if not hs:
        return None
    na = sum(int((hA == k).sum()) for k in hs)
    return [(float((hA == k).sum()) / na, A[hA == k], B[hB == k]) for k in hs]


def ecart(st):
    return float(sum(w * (a.mean() - b.mean()) for w, a, b in st))


def ic_ecart(st, nboot=N_BOOT):
    out = np.zeros(nboot)
    for w, a, b in st:
        out += w * (a[ALEA.integers(0, a.size, (nboot, a.size))].mean(axis=1)
                    - b[ALEA.integers(0, b.size, (nboot, b.size))].mean(axis=1))
    return float(np.quantile(out, .025)), float(np.quantile(out, .975))


def ic_moyenne(x, nboot=N_BOOT):
    x = np.asarray(x, float)
    m = x[ALEA.integers(0, x.size, (nboot, x.size))].mean(axis=1)
    return float(np.quantile(m, .025)), float(np.quantile(m, .975))


def perm_ecarts(st, nperm=N_PERM):
    out = np.zeros(nperm)
    for w, a, b in st:
        na = a.size
        pool = np.concatenate([a, b])
        idx = np.argsort(ALEA.random((nperm, pool.size)), axis=1)
        sh = pool[idx]
        out += w * (sh[:, :na].mean(axis=1) - sh[:, na:].mean(axis=1))
    return out


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--du', default='2026-07-01')
    ap.add_argument('--au', default='2026-12-02')
    ap.add_argument('--bougies', default=r'C:\MT5_work\bougies')
    a = ap.parse_args()
    d0 = datetime.strptime(a.du, '%Y-%m-%d').replace(tzinfo=timezone.utc)
    d1 = datetime.strptime(a.au, '%Y-%m-%d').replace(tzinfo=timezone.utc)
    milieu = d0 + (d1 - d0) / 2

    print('=' * 124)
    print('GRILLE UNITE DE TEMPS x METHODE DE SORTIE -- %s au %s' % (a.du, a.au))
    print('=' * 124)
    print('Entrees : les 13 signaux du banc M5, parametres inchanges, dont 2 TEMOINS.')
    print('Sorties : %d methodes. Unites de temps : %s.'
          % (len(SORTIES), ', '.join(n for n, _ in UT)))
    print('Denouement resolu sur les bougies M5 sous-jacentes.')
    print('Spread : celui du flux, bougie par bougie (BTC : 16,94 $ constant).')
    print()

    cellules = []
    for nom_act, fich in [('NAS100', 'NAS100_s_M5.csv'), ('BTC', 'BTCUSD_M5.csv'),
                          ('GOLD', 'XAUUSD_s_M5.csv')]:
        chemin = os.path.join(a.bougies, fich)
        if not os.path.exists(chemin):
            print('  %s introuvable' % chemin)
            continue
        m5 = bs.charge(chemin)
        m5n = len(m5['c'])
        for nom_ut, mult in UT:
            agg = agrege(m5, mult)
            atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
            hz = horizons(agg, m5n)
            atr_med = float(np.nanmedian(atr))
            S = bs.signaux(agg, atr)
            S['TEMOIN bruit pur'] = temoin_bruit(agg)
            ref_tous = joue(agg, m5, atr, reference(agg, mult), hz)
            jeux = {nom: joue(agg, m5, atr, idx, hz) for nom, idx in S.items()}
            print('  %-7s %-4s %6d bougies  ATR median %10.2f  reference %5d entrees'
                  % (nom_act, nom_ut, len(agg['c']), atr_med,
                     sum(1 for x in ref_tous[0] if d0 <= x[0] < d1)))
            for k, srt in enumerate(SORTIES):
                ref = [x for x in ref_tous[k] if d0 <= x[0] < d1]
                if len(ref) < N_MIN:
                    continue
                if len(ref) > REF_MAX:
                    sel = ALEA.choice(len(ref), REF_MAX, replace=False)
                    ref = [ref[i] for i in sorted(sel)]
                hB = np.array([x[1] for x in ref])
                B = np.array([x[2] for x in ref])
                for nom_sig in sorted(jeux):
                    sig = [x for x in jeux[nom_sig][k] if d0 <= x[0] < d1]
                    if len(sig) < N_MIN:
                        continue
                    hA = np.array([x[1] for x in sig])
                    A = np.array([x[2] for x in sig])
                    An = np.array([x[3] for x in sig])
                    st = strates(A, hA, B, hB)
                    if st is None:
                        continue
                    cellules.append({
                        'actif': nom_act, 'ut': nom_ut, 'sortie': srt['nom'],
                        'signal': nom_sig, 'n': len(sig),
                        'brut': float(A.mean()), 'net': float(An.mean()),
                        'cout': float(np.mean([x[4] for x in sig])),
                        'ecart': ecart(st), 'st': st,
                        'ts': np.array([x[0] for x in sig]),
                        'A': A, 'An': An, 'hA': hA, 'B': B, 'hB': hB,
                    })
    if not cellules:
        print('aucune cellule evaluable')
        return 1

    print()
    print('%d cellules evaluables (au moins %d entrees de chaque cote).'
          % (len(cellules), N_MIN))

    # ---------------------------------------------------------------- temoins
    print()
    print('=' * 124)
    print('CONTROLE 1 : les deux TEMOINS doivent rester dans le lot')
    print('=' * 124)
    rang = sorted(cellules, key=lambda x: -x['ecart'])
    for t in ('TEMOIN bruit pur', 'achat a 10:00 NY, sans condition'):
        tt = [c for c in cellules if c['signal'] == t]
        if not tt:
            print('  %-34s aucune cellule evaluable' % t)
            continue
        places = [i for i, c in enumerate(rang, 1) if c['signal'] == t]
        best = max(tt, key=lambda x: x['ecart'])
        print('  %-34s %4d cellules | meilleur ecart %+.4f (%s %s, %s) | meilleure place %d / %d'
              % (t, len(tt), best['ecart'], best['actif'], best['ut'],
                 best['sortie'], min(places), len(rang)))
    print('  Un temoin dans les premieres places condamnerait tout le tableau.')

    # ------------------------------------------------------- effet du coût
    print()
    print('=' * 124)
    print('CE QUE L UNITE DE TEMPS FAIT AU COUT -- la raison du test')
    print('=' * 124)
    print('  %-8s %-5s %12s %12s' % ('actif', 'UT', 'coût moyen R', 'rapport / M5'))
    for act in ('NAS100', 'BTC', 'GOLD'):
        base = None
        for nom_ut, _ in UT:
            cc = [c for c in cellules if c['actif'] == act and c['ut'] == nom_ut]
            if not cc:
                continue
            m = float(np.mean([c['cout'] for c in cc]))
            if base is None:
                base = m
            print('  %-8s %-5s %12.4f %12s' % (act, nom_ut, m,
                  ('%.2f x' % (m / base)) if base else '-'))

    # -------------------------------------------------------- le classement
    print()
    print('=' * 124)
    print('CLASSEMENT par ecart contre le hasard -- les 25 premieres des %d cellules'
          % len(cellules))
    print('=' * 124)
    print('  %-7s %-4s %-26s %-32s %6s %8s %8s %9s %22s'
          % ('actif', 'UT', 'sortie', 'signal', 'n', 'brut', 'coût', 'NET', 'IC de l ecart'))
    for c in rang[:25]:
        lo, hi = ic_ecart(c['st'])
        c['lo'], c['hi'] = lo, hi
        print('  %-7s %-4s %-26s %-32s %6d %+8.4f %8.4f %+9.4f  [%+.4f ; %+.4f]%s'
              % (c['actif'], c['ut'], c['sortie'], c['signal'], c['n'],
                 c['brut'], c['cout'], c['net'], lo, hi, ' *' if lo > 0 else ''))
    print('   * = intervalle de l ecart entierement au-dessus de zero')

    # ------------------------------------------- ce qui gagne VRAIMENT net
    print()
    print('=' * 124)
    print('LA SEULE QUESTION QUI COMPTE : quelles cellules sont NETTES POSITIVES ?')
    print('=' * 124)
    print('  Un ecart dit "mieux que le hasard". Le net absolu dit "gagne de l argent".')
    nets = sorted([c for c in cellules if c['net'] > 0], key=lambda x: -x['net'])
    if not nets:
        print('  AUCUNE des %d cellules n a une esperance nette positive.' % len(cellules))
    else:
        print('  %d cellules sur %d ont un net positif. Les 20 meilleures, avec'
              % (len(nets), len(cellules)))
        print('  l intervalle de confiance du net lui-meme :')
        print('  %-7s %-4s %-26s %-32s %6s %9s %24s'
              % ('actif', 'UT', 'sortie', 'signal', 'n', 'NET', 'IC du net'))
        for c in nets[:20]:
            nlo, nhi = ic_moyenne(c['An'])
            c['nlo'], c['nhi'] = nlo, nhi
            print('  %-7s %-4s %-26s %-32s %6d %+9.4f  [%+.4f ; %+.4f]%s'
                  % (c['actif'], c['ut'], c['sortie'], c['signal'], c['n'],
                     c['net'], nlo, nhi, ' *' if nlo > 0 else ''))
        surs = [c for c in nets[:20] if c.get('nlo', -1) > 0]
        print()
        print('  %d de ces 20 ont un intervalle du net entierement au-dessus de zero.'
              % len(surs))

    # --------------------------------------------------- permutation du max
    print()
    print('=' * 124)
    print('CONTROLE 2 : distribution du MEILLEUR ecart de TOUTE la grille (%d permutations)'
          % N_PERM)
    print('=' * 124)
    print('  Dans chaque permutation, les resultats sont melanges a l interieur de')
    print('  chaque strate horaire de chaque cellule : effectifs et repartition')
    print('  preserves, lien avec le resultat detruit. On releve le meilleur des')
    print('  %d ecarts. C est le seul point de comparaison valable pour un maximum.'
          % len(cellules))
    maxima = np.full(N_PERM, -9.0)
    for c in cellules:
        maxima = np.maximum(maxima, perm_ecarts(c['st']))
    maxima.sort()
    meilleure = rang[0]
    battus = int((maxima >= meilleure['ecart']).sum())
    p = (battus + 1.0) / (N_PERM + 1.0)
    print()
    print('  meilleure cellule reelle : %s %s, %s, %s'
          % (meilleure['actif'], meilleure['ut'], meilleure['sortie'], meilleure['signal']))
    print('    ecart %+.4f sur %d entrees' % (meilleure['ecart'], meilleure['n']))
    print('  sous le hasard : median %+.4f | 95e centile %+.4f | max %+.4f'
          % (maxima[N_PERM // 2], maxima[int(.95 * (N_PERM - 1))], maxima[-1]))
    print('  %d des %d permutations font aussi bien ou mieux  ->  p approche = %.3f'
          % (battus, N_PERM, p))
    print()
    if p <= 0.05:
        print('  La meilleure cellule SORT de la distribution du bruit.')
    else:
        print('  La meilleure cellule NE SORT PAS du bruit : chercher le maximum de')
        print('  %d cellules produit cet ecart tout seul. Il n y a rien a garder.'
              % len(cellules))

    # ------------------------------------------------------ coupure en deux
    print()
    print('=' * 124)
    print('CONTROLE 3 : coupure en deux moities -- choisir sur la 1re, verifier sur la 2e')
    print('=' * 124)
    choix = []
    for c in cellules:
        m1 = c['ts'] < milieu
        m2 = ~m1
        if m1.sum() < N_MIN // 2 or m2.sum() < N_MIN // 2:
            continue
        st1 = strates(c['A'][m1], c['hA'][m1], c['B'], c['hB'])
        st2 = strates(c['A'][m2], c['hA'][m2], c['B'], c['hB'])
        if st1 is None or st2 is None:
            continue
        choix.append((ecart(st1), ecart(st2), c, int(m1.sum()), int(m2.sum()),
                      float(c['An'][m1].mean()), float(c['An'][m2].mean())))
    choix.sort(key=lambda x: -x[0])
    print('  %-7s %-4s %-26s %-30s %18s %18s'
          % ('actif', 'UT', 'sortie', 'signal', '1re moitie', '2e (jamais vue)'))
    for e1, e2, c, n1, n2, net1, net2 in choix[:10]:
        print('  %-7s %-4s %-26s %-30s %+8.4f (%4d) %+8.4f (%4d)'
              % (c['actif'], c['ut'], c['sortie'], c['signal'], e1, n1, e2, n2))
    if choix:
        g = choix[0]
        print()
        print('  Le meilleur de la 1re moitie rend %+.4f sur la 2e (net %+.4f).'
              % (g[1], g[6]))
        acc = sum(1 for e1, e2, *_ in choix if (e1 > 0) == (e2 > 0))
        print('  %d des %d cellules gardent le meme signe d une moitie a l autre ;'
              % (acc, len(choix)))
        print('  le hasard en donnerait environ %d.' % (len(choix) // 2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
