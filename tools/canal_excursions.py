#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SORTIES DU CANAL : jusqu'ou le prix sort, combien de temps, revient-il ? Et une
version SIMPLE (une seule position, un TP, un SL, sans martingale) jugee contre le hasard.

Canal : le meme que CANAL_SCALP_GRID_V2 (regression lineaire sur la TF du canal, bougie
en cours incluse, 2 ecarts-types), ATR = moyenne simple de 14 vrais ranges.
Prix : bougies M1 (format temps_serveur;open;high;low;close), parcourues en 4 prix
(ouverture, bas/haut dans l'ordre probable, cloture), comme `tools/csg_sim.py`.

1. MESURE. Une SORTIE commence quand le prix passe au-dessus de la ligne haute (ou sous
   la ligne basse) et finit quand il revient dedans. Pour chacune : distance maximale
   au-dela de la ligne (en ATR et en demi-largeurs du canal), duree, et si le prix est
   revenu dans le canal en moins de 1 h, 4 h, 24 h.

2. VERSION SIMPLE, deux entrees possibles, une position a la fois, aucun renfort :
   'toucher' : vente quand le prix touche la ligne haute (achat sur la ligne basse) ;
   'retour'  : vente quand le prix REVIENT dans le canal apres une sortie d'au moins
               --force ATR (le mouvement fort s'essouffle), achat symetrique.
   TP = mediane du canal au moment de l'entree ; SL = --sl ATR au-dela de l'entree
   ('toucher') ou au-dela du point extreme de la sortie ('retour').
   Si TP et SL tombent dans la meme bougie M1 : le SL est compte en premier (prudent).
   Ecart d'achat-vente : 17 $ (PU Prime BTCUSD).

3. LE TEMOIN. Pour chaque trade, des entrees AU HASARD a la meme heure de la journee,
   dans le meme sens, avec les memes distances de TP et de SL en dollars. Seul l'ECART
   entre la strategie et ce temoin dit si l'idee vaut quelque chose : sur un marche
   qui monte, n'importe quel achat gagne.

Bibliotheque standard seulement.
"""
import argparse
import bisect
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import csg_sim as cs  # noqa: E402

SPREAD = 17.0


def chemin(o, h, l, c):
    return (o, l, h, c) if c >= o else (o, h, l, c)


def parcours(m1, periode, dev=2.0, atr_len=14):
    """Genere (index_bougie, t, prix, bas, med, haut, atr) a chacun des 4 prix de chaque bougie."""
    canal = cs.Canal(periode, dev)
    tr = []
    prec = None
    for i, (t, o, h, l, c) in enumerate(m1):
        bh = bl = o
        for p in chemin(o, h, l, c):
            bh, bl = max(bh, p), min(bl, p)
            if canal.pret() and len(tr) >= atr_len - 1 and prec is not None:
                bas, med, haut, sd = canal.lignes(p)
                if sd > 0:
                    trc = max(bh - bl, abs(bh - prec), abs(bl - prec))
                    atr = (sum(tr[-(atr_len - 1):]) + trc) / atr_len
                    yield i, t, p, bas, med, haut, atr
        if prec is not None:
            tr.append(max(h - l, abs(h - prec), abs(l - prec)))
            if len(tr) > 64:
                del tr[:32]
        prec = c
        canal.ferme(c)


def mesure_sorties(m1, periode):
    """Liste des sorties : dict(t, sens, dist_atr, dist_larg, minutes, revenu)."""
    out = []
    cour = None
    for i, t, p, bas, med, haut, atr in parcours(m1, periode):
        demi = haut - med
        if cour is None:
            if p > haut:
                cour = {'t': t, 'sens': 1, 'max_atr': (p - haut) / atr, 'max_larg': (p - haut) / demi}
            elif p < bas:
                cour = {'t': t, 'sens': -1, 'max_atr': (bas - p) / atr, 'max_larg': (bas - p) / demi}
            continue
        dehors = (p > haut) if cour['sens'] > 0 else (p < bas)
        if dehors:
            d = (p - haut) if cour['sens'] > 0 else (bas - p)
            cour['max_atr'] = max(cour['max_atr'], d / atr)
            cour['max_larg'] = max(cour['max_larg'], d / demi)
        else:
            cour['minutes'] = (t - cour['t']) / 60.0
            out.append(cour)
            cour = None
    return out


def resume_sorties(S, jours):
    n = len(S)
    if n == 0:
        return 'aucune sortie'
    q = lambda L, f: sorted(L)[min(len(L) - 1, int(f * len(L)))]
    atrs = [x['max_atr'] for x in S]
    larg = [x['max_larg'] for x in S]
    mins = [x['minutes'] for x in S]
    lignes = ['  %d sorties (%.1f par jour) ; revenues dans le canal : %.1f %% en 1 h, %.1f %% en 4 h, %.1f %% en 24 h'
              % (n, n / jours, 100.0 * sum(m <= 60 for m in mins) / n, 100.0 * sum(m <= 240 for m in mins) / n,
                 100.0 * sum(m <= 1440 for m in mins) / n),
              '  distance max au-dela de la ligne, en ATR : mediane %.2f | 75 %% %.2f | 90 %% %.2f | 99 %% %.2f | max %.1f'
              % (q(atrs, .5), q(atrs, .75), q(atrs, .9), q(atrs, .99), max(atrs)),
              '  meme distance en LARGEURS du canal (ligne->mediane = 1) : mediane %.2f | 90 %% %.2f | 99 %% %.2f'
              % (q(larg, .5), q(larg, .9), q(larg, .99)),
              '  duree dehors, minutes : mediane %.0f | 90 %% %.0f | 99 %% %.0f'
              % (q(mins, .5), q(mins, .9), q(mins, .99))]
    for seuil in (1.0, 2.0, 3.0):
        L = [x for x in S if x['max_atr'] >= seuil]
        if L:
            lignes.append('  sorties de %g ATR ou plus : %d (%.2f par jour), revenues en 4 h : %.1f %%'
                          % (seuil, len(L), len(L) / jours, 100.0 * sum(x['minutes'] <= 240 for x in L) / len(L)))
    return '\n'.join(lignes)


def denoue(m1, i0, sens, entree, tp, sl, max_bougies=1440, suivi=None):
    """Resultat en dollars par unite (1 BTC) d'une position ouverte pendant la bougie i0,
    jugee a partir de la bougie suivante. SL compte avant TP dans une meme bougie.
    suivi = (declenche, distance) en DOLLARS : des que le meilleur prix atteint depuis l'entree
    depasse l'entree de `declenche`, le stop suit ce meilleur prix a `distance` (il ne recule
    jamais) ; le nouveau stop vaut a partir de la bougie suivante (prudent)."""
    meil, bouge = entree, False
    for j in range(i0 + 1, min(len(m1), i0 + 1 + max_bougies)):
        _, o, h, l, c = m1[j]
        if sens > 0:
            if l <= sl:
                return min(o, sl) - entree, ('SUIVI' if bouge else 'SL'), j
            if h >= tp:
                return max(o, tp) - entree, 'TP', j
            if suivi:
                meil = max(meil, h)
                if meil - entree >= suivi[0] and meil - suivi[1] > sl:
                    sl, bouge = meil - suivi[1], True
        else:
            if h + SPREAD >= sl:
                return entree - max(o + SPREAD, sl), ('SUIVI' if bouge else 'SL'), j
            if l + SPREAD <= tp:
                return entree - min(o + SPREAD, tp), 'TP', j
            if suivi:
                meil = min(meil, l + SPREAD)
                if entree - meil >= suivi[0] and meil + suivi[1] < sl:
                    sl, bouge = meil + suivi[1], True
    j = min(len(m1) - 1, i0 + max_bougies)
    c = m1[j][4]
    return ((c - entree) if sens > 0 else (entree - c - SPREAD)), 'TEMPS', j


def denoue2(m1, i0, sens, entree, tp1, tp2, sl, f1, be, max_bougies=1440, suivi=None):
    """Sortie en DEUX morceaux, gain en dollars par unite (1 BTC) :
    f1 (0..1) ferme a tp1 (mediane), le reste (1 - f1) a tp2 (ligne opposee).
    be=True : une fois tp1 touche, le SL du reste remonte au prix d'entree.
    Prudent : SL compte avant TP dans une bougie ; apres tp1, rien d'autre dans la meme bougie.
    Avec f1 = 0, tp1 ne ferme rien mais sert quand meme de declencheur du SL a l'entree."""
    if f1 >= 1.0:
        g, m, j = denoue(m1, i0, sens, entree, tp1, sl, max_bougies, suivi)
        return g, m, j
    acquis, reste, stop, tp1_fait = 0.0, 1.0, sl, False
    fin = min(len(m1), i0 + 1 + max_bougies)
    for j in range(i0 + 1, fin):
        _, o, h, l, c = m1[j]
        if sens > 0:
            if l <= stop:
                g = min(o, stop) - entree
                return acquis + reste * g, ('BE' if tp1_fait and be else ('TP1+SL' if tp1_fait else 'SL')), j
            if tp1_fait and h >= tp2:
                return acquis + reste * (max(o, tp2) - entree), 'TP2', j
            if not tp1_fait and h >= tp1:
                acquis += f1 * (max(o, tp1) - entree)
                reste -= f1
                tp1_fait = True
                if be:
                    stop = entree
                if reste <= 1e-9:
                    return acquis, 'TP1', j
        else:
            if h + SPREAD >= stop:
                g = entree - max(o + SPREAD, stop)
                return acquis + reste * g, ('BE' if tp1_fait and be else ('TP1+SL' if tp1_fait else 'SL')), j
            if tp1_fait and l + SPREAD <= tp2:
                return acquis + reste * (entree - min(o + SPREAD, tp2)), 'TP2', j
            if not tp1_fait and l + SPREAD <= tp1:
                acquis += f1 * (entree - min(o + SPREAD, tp1))
                reste -= f1
                tp1_fait = True
                if be:
                    stop = entree
                if reste <= 1e-9:
                    return acquis, 'TP1', j
    j = min(len(m1) - 1, i0 + max_bougies)
    c = m1[j][4]
    return acquis + reste * ((c - entree) if sens > 0 else (entree - c - SPREAD)), 'TEMPS', j


def _bornes(fin, t0, t1):
    """Indices [a, b) des bougies M1 de fin dont le temps est dans [t0, t1)."""
    ts = [x[0] for x in fin] if not hasattr(fin, '_ts') else fin._ts
    return bisect.bisect_left(ts, t0), bisect.bisect_left(ts, t1)


class _Fin(list):
    """Bougies M1 + index des temps (pour denouer les trades a la minute pres)."""
    def __init__(self, m1):
        super().__init__(m1)
        self._ts = [x[0] for x in m1]


def strategie(m1, periode, mode, sl_atr, force=1.0, f1=1.0, be=True, fin=None, tf=1, filtre=None, suivi_atr=None):
    """fin = bougies M1 (_Fin) si m1 est une TF superieure : signal sur la TF du canal,
    TP / SL / remontee du SL juges minute par minute (moins de cas 'SL et TP dans la meme bougie')."""
    """Trades de la version simple : dict(i, t, sens, entree, tp_dist, sl_dist, gain, motif)."""
    trades = []
    libre_apres = -1                # une position a la fois : index de bougie ou elle est denouee
    cour = None                     # sortie en cours (pour le mode 'retour')
    for i, t, p, bas, med, haut, atr in parcours(m1, periode):
        sig = 0
        if mode == 'toucher':
            if p >= haut:
                sig = -1
            elif p <= bas:
                sig = 1
            if sig and i > libre_apres and (filtre is None or filtre(i, t, sig, p, bas, med, haut, atr)):
                entree = p if sig < 0 else p + SPREAD
                tp = med
                sl = entree + sl_atr * atr if sig < 0 else entree - sl_atr * atr
            else:
                sig = 0
        else:
            if cour is None:
                if p > haut:
                    cour = {'sens': 1, 'ext': p, 'atr': (p - haut) / atr}
                elif p < bas:
                    cour = {'sens': -1, 'ext': p, 'atr': (bas - p) / atr}
            else:
                dehors = (p > haut) if cour['sens'] > 0 else (p < bas)
                if dehors:
                    cour['ext'] = max(cour['ext'], p) if cour['sens'] > 0 else min(cour['ext'], p)
                    cour['atr'] = max(cour['atr'], ((p - haut) if cour['sens'] > 0 else (bas - p)) / atr)
                else:
                    if cour['atr'] >= force and i > libre_apres:
                        sig = -cour['sens']
                        entree = p if sig < 0 else p + SPREAD
                        tp = med
                        sl = (cour['ext'] + SPREAD + sl_atr * atr) if sig < 0 else (cour['ext'] - sl_atr * atr)
                    cour = None
        if not sig:
            continue
        tp_d, sl_d = abs(tp - entree), abs(entree - sl)
        if tp_d <= SPREAD or sl_d <= 0:
            continue
        tp2 = 2 * tp - (entree - SPREAD if sig > 0 else entree)   # ligne opposee au moment de l'entree
        sv = None if not suivi_atr else (suivi_atr[0] * atr, suivi_atr[1] * atr)
        if fin is None:
            gain, motif, j = denoue2(m1, i, sig, entree, tp, tp2, sl, f1, be, suivi=sv)
        else:
            a, b = _bornes(fin, t, t + 60 * tf)
            k = a
            while k < b - 1 and not ((fin[k][2] >= p) if sig < 0 else (fin[k][3] <= p)):
                k += 1
            gain, motif, jf = denoue2(fin, k, sig, entree, tp, tp2, sl, f1, be, max_bougies=1440 * tf, suivi=sv)
            tj = fin[jf][0]
            j = i
            while j + 1 < len(m1) and m1[j + 1][0] <= tj:
                j += 1
        libre_apres = j                 # une position a la fois
        trades.append({'i': i, 't': t, 'sens': sig, 'entree': entree, 'tp_d': tp_d, 'sl_d': sl_d,
                       'tp2_d': abs(tp2 - entree), 'gain': gain, 'r': gain / sl_d, 'motif': motif, 'f1': f1, 'be': be})
    return trades


def temoin(m1, trades, par_trade=20, graine=7, fin=None, tf=1):
    """Entrees au hasard, meme heure de la journee, meme sens, memes distances TP/SL ($)."""
    g = random.Random(graine)
    par_heure = {}
    for i, x in enumerate(m1):
        par_heure.setdefault((x[0] // 3600) % 24, []).append(i)
    rs = []
    for tr in trades:
        L = par_heure[(tr['t'] // 3600) % 24]
        for _ in range(par_trade):
            i = L[g.randrange(len(L))]
            if i + 2 >= len(m1):
                continue
            e = m1[i][4] if tr['sens'] < 0 else m1[i][4] + SPREAD
            tp = e - tr['tp_d'] if tr['sens'] < 0 else e + tr['tp_d']
            tp2 = e - tr.get('tp2_d', 2 * tr['tp_d']) if tr['sens'] < 0 else e + tr.get('tp2_d', 2 * tr['tp_d'])
            sl = e + tr['sl_d'] if tr['sens'] < 0 else e - tr['sl_d']
            if fin is None:
                gain, _, _ = denoue2(m1, i, tr['sens'], e, tp, tp2, sl, tr.get('f1', 1.0), tr.get('be', True))
            else:
                a, b = _bornes(fin, m1[i][0], m1[i][0] + 60 * tf)
                gain, _, _ = denoue2(fin, b - 1, tr['sens'], e, tp, tp2, sl, tr.get('f1', 1.0),
                                     tr.get('be', True), max_bougies=1440 * tf)
            rs.append(gain / tr['sl_d'])
    return rs


def agrege(m1, tf):
    """Bougies de tf minutes a partir des M1 (heure serveur)."""
    if tf == 1:
        return m1
    out = []
    for t, o, h, l, c in m1:
        cle = t - t % (60 * tf)
        if out and out[-1][0] == cle:
            _, o0, h0, l0, _ = out[-1]
            out[-1] = (cle, o0, max(h0, h), min(l0, l), c)
        else:
            out.append((cle, o, h, l, c))
    return out


def stats_r(rs):
    n = len(rs)
    if n < 2:
        return float('nan'), float('nan')
    m = sum(rs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1))
    return m, sd / math.sqrt(n)


def main():
    ap = argparse.ArgumentParser(description='Sorties du canal et version simple')
    ap.add_argument('--m1', required=True)
    ap.add_argument('--du', required=True); ap.add_argument('--au', required=True)
    ap.add_argument('--periodes', default='120,200')
    ap.add_argument('--tf', type=int, default=1, help='unite de temps du canal en minutes (1, 5, 15, 60)')
    a = ap.parse_args()
    m1 = agrege(cs.charge_m1(a.m1, cs.jour(a.du), cs.jour(a.au)), a.tf)
    jours = (m1[-1][0] - m1[0][0]) / 86400.0
    print('Fenetre %s -> %s : %d bougies de %d min, %.0f jours' % (a.du, a.au, len(m1), a.tf, jours))
    for per in [int(x) for x in a.periodes.split(',')]:
        print('\n== CANAL %d (M%d) : LES SORTIES' % (per, a.tf))
        print(resume_sorties(mesure_sorties(m1, per), jours))
        print('\n== CANAL %d (M%d) : VERSION SIMPLE (1 position, TP = mediane, sans martingale), contre le hasard' % (per, a.tf))
        print('  %-34s %6s %8s %8s %18s %18s %8s' % ('reglage', 'trades', '% TP', 'gain $', 'R moyen', 'temoin R', 'ECART'))
        for mode, sl, force in (('toucher', 1.0, 0), ('toucher', 2.0, 0), ('toucher', 3.0, 0),
                                ('retour', 0.5, 1.0), ('retour', 1.0, 1.0), ('retour', 0.5, 2.0),
                                ('retour', 1.0, 2.0), ('retour', 0.5, 3.0)):
            T = strategie(m1, per, mode, sl, force)
            if len(T) < 30:
                print('  %-34s trop peu de trades (%d)' % ('%s SL %g ATR force %g' % (mode, sl, force), len(T)))
                continue
            m, se = stats_r([x['r'] for x in T])
            mt, set_ = stats_r(temoin(m1, T))
            nom = '%s, SL %g ATR' % (mode, sl) + (', sortie >= %g ATR' % force if mode == 'retour' else '')
            print('  %-34s %6d %7.1f%% %8.0f %+8.3f +/- %.3f %+8.3f +/- %.3f %+8.3f'
                  % (nom, len(T), 100.0 * sum(x['motif'] == 'TP' for x in T) / len(T), sum(x['gain'] for x in T),
                     m, se, mt, set_, m - mt))
    print('\n  gain $ = pour 1 lot (1 BTC) par trade, ecart de 17 $ deduit. ECART = R moyen - temoin R :')
    print('  seul ce chiffre dit si l idee bat des entrees au hasard (meme heure, meme sens, memes TP/SL).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
