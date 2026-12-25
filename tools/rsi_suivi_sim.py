#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RSI SUIVI H4 -- simulateur, logique IDENTIQUE a MQL5/Experts/Queu/RsiSuiviH4.mq5.

C est la cellule pre-enregistree qui a passe son test (registre, section 23) :

    signal  RSI 14 (Wilder) de la bougie H4 FERMEE  > 70 -> ACHAT ; < 30 -> VENTE
            a CHAQUE bougie qui remplit la condition (les positions se chevauchent)
    entree  cloture de cette bougie
    stop    sous le plus bas de la bougie - 0,15 ATR (au-dessus du plus haut a la vente),
            distance bornee entre 1,0 et 2,5 ATR 14 (Wilder, H4)
    sortie  AUCUN objectif ; stop, ou cloture de la 24e bougie H4 qui suit (96 h)

Les bougies H4 sont faites de blocs de 4 h de l heure SERVEUR (comme les H4 du
courtier et comme `banc_tf_sorties.agrege`). Le chemin du prix est suivi en M5 :
le stop est touche si le plus bas (achat) ou le plus haut (vente) d une M5 l atteint.

Entree : le CSV M5 de `tools/export_m5.py` (colonnes temps_serveur;open;high;low;close;spread).
Bibliotheque standard seulement.
"""
import argparse
import csv
import sys
from datetime import datetime, timezone

RSI_N = 14
ATR_N = 14
HAUT = 70.0
BAS = 30.0
SL_BUFFER = 0.15
SL_MIN = 1.0
SL_MAX = 2.5
BARRES = 24
PAS_H4 = 4 * 3600


def charge(chemin):
    m5 = {'t': [], 'o': [], 'h': [], 'l': [], 'c': [], 'sp': []}
    with open(chemin, encoding='utf-8') as f:
        for x in csv.DictReader(f, delimiter=';'):
            m5['t'].append(int(datetime.strptime(x['temps_serveur'], '%Y.%m.%d %H:%M')
                               .replace(tzinfo=timezone.utc).timestamp()))
            for k, c in (('o', 'open'), ('h', 'high'), ('l', 'low'), ('c', 'close'), ('sp', 'spread')):
                m5[k].append(float(x[c]))
    return m5


def agrege_h4(m5):
    """Bougies H4 et, pour chacune, l index de sa DERNIERE M5."""
    h4 = {'t': [], 'o': [], 'h': [], 'l': [], 'c': [], 'fin5': []}
    cle_prec = None
    for j, t in enumerate(m5['t']):
        cle = t // PAS_H4
        if cle != cle_prec:
            h4['t'].append(cle * PAS_H4)
            h4['o'].append(m5['o'][j]); h4['h'].append(m5['h'][j])
            h4['l'].append(m5['l'][j]); h4['c'].append(m5['c'][j]); h4['fin5'].append(j)
            cle_prec = cle
        else:
            h4['h'][-1] = max(h4['h'][-1], m5['h'][j])
            h4['l'][-1] = min(h4['l'][-1], m5['l'][j])
            h4['c'][-1] = m5['c'][j]
            h4['fin5'][-1] = j
    return h4


def rsi_wilder(c, n=RSI_N):
    r = [None] * len(c)
    if len(c) <= n:
        return r
    g = [0.0] + [max(c[i] - c[i - 1], 0.0) for i in range(1, len(c))]
    p = [0.0] + [max(c[i - 1] - c[i], 0.0) for i in range(1, len(c))]
    mg, mp = sum(g[1:n + 1]) / n, sum(p[1:n + 1]) / n
    for i in range(n, len(c)):
        if i > n:
            mg = (mg * (n - 1) + g[i]) / n
            mp = (mp * (n - 1) + p[i]) / n
        r[i] = 100.0 if mp == 0 else 100.0 - 100.0 / (1.0 + mg / mp)
    return r


def atr_wilder(h, l, c, n=ATR_N):
    a = [None] * len(c)
    if len(c) <= n:
        return a
    tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
                          for i in range(1, len(c))]
    a[n] = sum(tr[1:n + 1]) / n
    for i in range(n + 1, len(c)):
        a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return a


def sens_signal(rsi):
    if rsi is None:
        return 0
    return 1 if rsi > HAUT else (-1 if rsi < BAS else 0)


def distance_stop(h4, i, sens, atr):
    e = h4['c'][i]
    brut = (e - (h4['l'][i] - SL_BUFFER * atr)) if sens > 0 else ((h4['h'][i] + SL_BUFFER * atr) - e)
    return min(max(brut, SL_MIN * atr), SL_MAX * atr)


def simule(m5, debut=None, fin=None):
    """Liste des trades : dict(t, sens, entree, stop, dist, t_sortie, sortie, motif, r)."""
    h4 = agrege_h4(m5)
    rsi = rsi_wilder(h4['c'])
    atr = atr_wilder(h4['h'], h4['l'], h4['c'])
    n, n5 = len(h4['c']), len(m5['c'])
    out = []
    for i in range(n):
        if debut is not None and h4['t'][i] < debut:
            continue
        if fin is not None and h4['t'][i] >= fin:
            continue
        s = sens_signal(rsi[i])
        a = atr[i]
        if s == 0 or a is None or a <= 0:
            continue
        if i + BARRES >= n:                       # horizon pas encore ecoule : trade non jugeable
            continue
        e = h4['c'][i]
        dist = distance_stop(h4, i, s, a)
        if dist <= 0:
            continue
        sl = e - s * dist
        deb5, borne = h4['fin5'][i] + 1, min(h4['fin5'][i + BARRES], n5 - 1)
        j_fin, prix, motif = borne, m5['c'][borne], 'TEMPS'
        for j in range(deb5, borne + 1):
            adverse = m5['l'][j] if s > 0 else m5['h'][j]
            if s * (adverse - sl) <= 0:
                j_fin, prix, motif = j, sl, 'STOP'
                break
        out.append({'t': h4['t'][i] + PAS_H4, 'sens': s, 'entree': e, 'stop': sl, 'dist': dist,
                    't_sortie': m5['t'][j_fin] + 300, 'sortie': prix, 'motif': motif,
                    'r': (prix - e) * s / dist, 'rsi': rsi[i], 'atr': a})
    return out


def resume(trades):
    if not trades:
        return 'aucun trade'
    rs = [x['r'] for x in trades]
    n = len(rs)
    moy = sum(rs) / n
    gag = sum(1 for r in rs if r > 0)
    pos = sum(r for r in rs if r > 0)
    neg = -sum(r for r in rs if r < 0)
    # positions ouvertes en meme temps (moyenne ponderee par le temps)
    ev = sorted([(x['t'], 1) for x in trades] + [(x['t_sortie'], -1) for x in trades])
    ouvert, pic, t0, aire = 0, 0, ev[0][0], 0.0
    for t, d in ev:
        aire += ouvert * (t - t0)
        t0 = t
        ouvert += d
        pic = max(pic, ouvert)
    duree = ev[-1][0] - ev[0][0]
    return ('%d trades (%.1f %% d achats) | moyenne %+.4f R | gagnants %.1f %% | PF %.2f | '
            'stops %d | simultanes moyen %.2f, max %d'
            % (n, 100.0 * sum(1 for x in trades if x['sens'] > 0) / n, moy, 100.0 * gag / n,
               (pos / neg) if neg > 0 else float('inf'), sum(1 for x in trades if x['motif'] == 'STOP'),
               aire / duree if duree > 0 else 0.0, pic))


def main():
    ap = argparse.ArgumentParser(description='RSI suivi H4 : simulateur')
    ap.add_argument('--m5', required=True, help='CSV M5 (tools/export_m5.py)')
    ap.add_argument('--du', help='AAAA-MM-JJ (heure serveur)')
    ap.add_argument('--au', help='AAAA-MM-JJ (exclu)')
    ap.add_argument('--trades', help='CSV des trades a ecrire')
    a = ap.parse_args()
    jour = lambda s: int(datetime.strptime(s, '%Y-%m-%d').replace(tzinfo=timezone.utc).timestamp()) if s else None
    tr = simule(charge(a.m5), jour(a.du), jour(a.au))
    print(resume(tr))
    if a.trades:
        with open(a.trades, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f, delimiter=';')
            w.writerow(['entree_serveur', 'sens', 'prix_entree', 'stop', 'sortie_serveur', 'prix_sortie', 'motif', 'r'])
            fmt = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime('%Y.%m.%d %H:%M')
            for x in tr:
                w.writerow([fmt(x['t']), 'ACHAT' if x['sens'] > 0 else 'VENTE', '%.2f' % x['entree'],
                            '%.2f' % x['stop'], fmt(x['t_sortie']), '%.2f' % x['sortie'], x['motif'], '%.4f' % x['r']])
    return 0


if __name__ == '__main__':
    sys.exit(main())
