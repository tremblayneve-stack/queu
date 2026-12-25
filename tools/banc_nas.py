# -*- coding: utf-8 -*-
"""Banc des methodes sur le NAS100 (prix PU Prime M5, NAS100.s, AUCUN ordre).

Meme moteur que tools/banc_methodes.py (signal a la fermeture d'une bougie de la TF,
entree a l'ouverture de la bougie M5 suivante au ask / bid avec le spread reel,
sorties jugees bougie M5 par bougie M5, stop avant objectif, une position a la fois,
temoin au hasard meme heure / meme sens / memes sorties).

Familles reprises du BTC + deux familles propres aux indices :
  N_orb  : cassure du range d'ouverture de New York (16:30 serveur = 9:30 NY)
  N_rsi2 : repli court dans la tendance (RSI 2 extreme, prix du bon cote de l'EMA 200)

Protocole pre-enregistre : docs/BANC_NAS.md (2025 pour choisir, 2026 pour confirmer).
"""
import argparse
import json
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import banc_methodes as bm  # noqa: E402

DONNEES_NAS = os.path.join(os.path.dirname(ICI), 'docs', 'donnees', 'NAS100_s_M5.csv.gz')


def rsi(c, n):
    """RSI de Wilder des fermetures (None avant n bougies)."""
    out = [None] * len(c)
    if len(c) <= n:
        return out
    g = p = 0.0
    for i in range(1, n + 1):
        d = c[i] - c[i - 1]
        g += max(d, 0); p += max(-d, 0)
    g /= n; p /= n
    out[n] = 100.0 if p == 0 else 100 - 100 / (1 + g / p)
    for i in range(n + 1, len(c)):
        d = c[i] - c[i - 1]
        g = (g * (n - 1) + max(d, 0)) / n
        p = (p * (n - 1) + max(-d, 0)) / n
        out[i] = 100.0 if p == 0 else 100 - 100 / (1 + g / p)
    return out


def sig_orb(B, A, p):
    """Range des bougies qui commencent entre 16:30 et 16:30 + len minutes (heure serveur) ;
    premiere fermeture au-dela du range dans les fen heures qui suivent (un signal par jour)."""
    d0, ln, fen = 16 * 60 + 30, p['len'], p['fen'] * 60
    out, jour, hh, ll, fait = [], None, None, None, False
    for i, b in enumerate(B):
        j = b[0] // 86400
        mn = (b[0] // 60) % 1440
        if j != jour:
            jour, hh, ll, fait = j, None, None, False
        if d0 <= mn < d0 + ln:
            hh = b[2] if hh is None else max(hh, b[2])
            ll = b[3] if ll is None else min(ll, b[3])
        elif d0 + ln <= mn < d0 + ln + fen and hh is not None and not fait:
            if b[4] > hh:
                out.append((i, 1)); fait = True
            elif b[4] < ll:
                out.append((i, -1)); fait = True
    return out


def sig_rsi2(B, A, p):
    """Achat si RSI(2) < bas et fermeture > EMA 200 ; vente si RSI(2) > 100 - bas et fermeture < EMA 200."""
    c = [b[4] for b in B]
    r, e = rsi(c, 2), bm.ema(c, 200)
    out = []
    for i in range(200, len(B)):
        if r[i] is None:
            continue
        if r[i] < p['bas'] and c[i] > e[i]:
            out.append((i, 1))
        elif r[i] > 100 - p['bas'] and c[i] < e[i]:
            out.append((i, -1))
    return out


FAMILLES = {
    'A_donchian': (bm.sig_donchian, [{'n': n} for n in (20, 55, 100)]),
    'B_ema': (bm.sig_ema, [{'f': 20, 's': 50}, {'f': 50, 's': 200}, {'f': 1, 's': 200}]),
    'C_squeeze': (bm.sig_squeeze, [{'look': 200, 'pct': 0.1}, {'look': 200, 'pct': 0.05}]),
    'E_exces': (bm.sig_exces, [{'k': 3, 'z': 2.5}, {'k': 6, 'z': 3.5}]),
    'F_grosse': (bm.sig_grosse, [{'x': 2.0}, {'x': 3.0}]),
    'G_veille': (bm.sig_veille, [{}]),
    'N_orb': (sig_orb, [{'len': 30, 'fen': 4}, {'len': 60, 'fen': 4}]),
    'N_rsi2': (sig_rsi2, [{'bas': 10}, {'bas': 5}]),
}
TFS = {'A_donchian': (15, 60, 240), 'B_ema': (60, 240), 'C_squeeze': (15, 60), 'E_exces': (15, 60),
       'F_grosse': (15, 60), 'G_veille': (15, 60), 'N_orb': (15,), 'N_rsi2': (60, 240)}


def installe():
    """Branche le moteur de banc_methodes sur le NAS (avant de creer les processus)."""
    bm.FAMILLES, bm.TFS, bm.DONNEES = FAMILLES, TFS, DONNEES_NAS
    bm.STRESS = (1.0, 1.5)     # 1 point de glissement (le spread moyen fait 2 points) et spread x1,5
    bm._M.clear()


def achat_conserve(an):
    """Reference : acheter au debut de l'annee et garder (en points et en %)."""
    m = bm._donnees(an)
    return {'debut': m[0][1], 'fin': m[-1][4], 'pct': 100 * (m[-1][4] / m[0][1] - 1)}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sortie', required=True)
    ap.add_argument('--proc', type=int, default=4)
    a = ap.parse_args()
    installe()
    print('reference achat-conserve :', {an: achat_conserve(an) for an in (2025, 2026)}, flush=True)
    bm.batterie(a.sortie, a.proc)
