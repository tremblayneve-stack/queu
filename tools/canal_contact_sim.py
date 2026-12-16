#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CANAL CONTACT : simulateur de reference de MQL5/Experts/Queu/CanalContact.mq5.

Regle (version simple mesuree aux sections 33-35 du registre) :
  - canal de regression de 120 bougies sur la TF du canal (bougie en cours incluse, 2 ecarts-types),
    ATR = moyenne simple de 14 vrais ranges (bougie en cours incluse) : le meme canal que la V2 ;
  - VENTE quand le prix (bid) touche la ligne haute, ACHAT quand il touche la ligne basse ;
  - TP = 100 % a la mediane du canal au moment de l'entree ; SL = InpSlAtr x ATR depuis l'entree ;
  - une seule position a la fois, aucun renfort ; apres une sortie, pas de nouvelle entree
    avant la bougie suivante de la TF du canal ;
  - option RSI de la TF du canal (14, Wilder, bougies FERMEES), "dans le sens du trade"
    (RSI pour une vente, 100 - RSI pour un achat) ; mode 0 = rien, 1 = taille 1/1/2/3 quand il monte
    (<55 / 55-65 / 65-75 / >=75 : l'idee de l'utilisateur), 2 = taille 3/2/1/1 (l'inverse),
    3 = pas de trade si >= 75 (section 36) ;
  - option (eteinte par defaut) : filtre RSI H4 = pas de vente si le RSI 14 H4 (bougies fermees,
    Wilder) est au-dessus de 70, pas d'achat s'il est sous 30.
Le moteur est `canal_excursions.strategie(mode='toucher', f1=1.0)` ; TP et SL juges a la minute.

Usage :
  python tools/canal_contact_sim.py --m1 BTCUSD_M1.csv --du 2025-01-01 --au 2026-01-01 \
      --tf 15 --sl 1 [--rsi-h4] [--csv trades.csv]
Bibliotheque standard seulement.
"""
import argparse
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canal_excursions as ce  # noqa: E402
import csg_sim as cs  # noqa: E402

PERIODE = 120


def filtre_rsi_h4(m1):
    """Filtre RSI H4 : sens interdit a chaque bougie de la TF du canal (RSI des H4 fermees)."""
    etat = []
    r = cs.RsiH4()
    for (t, o, h, l, c) in m1:
        r.prix(t, o)                 # une H4 qui vient de fermer est prise en compte
        etat.append(r.sens())
        r.prix(t, c)

    def f(i, t, sig, p, bas, med, haut, atr):
        return not (sig < 0 and etat[i] > 0) and not (sig > 0 and etat[i] < 0)
    return f


SEUILS = (55.0, 65.0, 75.0)


def rsi_fermees(m1, n=14):
    """RSI de Wilder des bougies FERMEES avant chaque bougie i (None au debut)."""
    out, mg, mp, g, k, prec, val = [], 0.0, 0.0, [], 0, None, None
    for (t, o, h, l, c) in m1:
        out.append(val)
        if prec is not None:
            d = c - prec
            gg, pp = max(d, 0.0), max(-d, 0.0)
            k += 1
            if k <= n:
                g.append((gg, pp))
                if k == n:
                    mg, mp = sum(x[0] for x in g) / n, sum(x[1] for x in g) / n
            else:
                mg, mp = (mg * (n - 1) + gg) / n, (mp * (n - 1) + pp) / n
            if k >= n:
                val = 100.0 if mp == 0 else 100.0 - 100.0 / (1.0 + mg / mp)
        prec = c
    return out


def poids_rsi(mode, e):
    """Taille (en unites de risque) selon le RSI dans le sens du trade e ; 0 = pas de trade."""
    if mode == 0 or e is None:
        return 1
    palier = sum(e >= s for s in SEUILS)          # 0: <55, 1: 55-65, 2: 65-75, 3: >=75
    if mode == 1:
        return (1, 1, 2, 3)[palier]
    if mode == 2:
        return (3, 2, 1, 1)[palier]
    return 0 if palier == 3 else 1                # mode 3


def simule(brut, tf, sl_atr, rsi_h4=False, periode=PERIODE, rsi_mode=0):
    """brut = bougies M1 (t, o, h, l, c). Rend la liste des trades (dict, avec 'poids')."""
    m1 = ce.agrege(brut, tf)
    fin = ce._Fin(brut) if tf > 1 else None
    f4 = filtre_rsi_h4(m1) if rsi_h4 else None
    rsi = rsi_fermees(m1)

    def sens_rsi(i, sig):
        v = rsi[i]
        return None if v is None else (v if sig < 0 else 100.0 - v)

    def f(i, t, sig, p, bas, med, haut, atr):
        if f4 is not None and not f4(i, t, sig, p, bas, med, haut, atr):
            return False
        return poids_rsi(rsi_mode, sens_rsi(i, sig)) > 0
    T = ce.strategie(m1, periode, 'toucher', sl_atr, 0, 1.0, True, fin=fin, tf=tf,
                     filtre=f if (rsi_h4 or rsi_mode == 3) else None)
    for x in T:
        x['rsi'] = sens_rsi(x['i'], x['sens'])
        x['poids'] = poids_rsi(rsi_mode, x['rsi'])
    return T


def resume(T):
    rs = [x['r'] * x.get('poids', 1) for x in T]
    m, se = ce.stats_r(rs)
    cum = pic = dd = 0.0
    for x in rs:
        cum += x; pic = max(pic, cum); dd = max(dd, pic - cum)
    return {'trades': len(T), 'tp_pct': 100.0 * sum(x['motif'] == 'TP' for x in T) / max(1, len(T)),
            'r_moyen': m, 'r_erreur': se, 'total_r': sum(rs), 'pire_baisse_r': dd}


def main():
    ap = argparse.ArgumentParser(description='Simulateur de CanalContact.mq5')
    ap.add_argument('--m1', required=True)
    ap.add_argument('--du', required=True); ap.add_argument('--au', required=True)
    ap.add_argument('--tf', type=int, default=15, help='TF du canal en minutes (15 ou 60)')
    ap.add_argument('--sl', type=float, default=1.0, help='SL en ATR')
    ap.add_argument('--rsi-h4', action='store_true', help='filtre RSI H4')
    ap.add_argument('--rsi-mode', type=int, default=0,
                    help='RSI de la TF : 0 rien, 1 taille 1/1/2/3, 2 taille 3/2/1/1, 3 pas de trade si >= 75')
    ap.add_argument('--csv', help='ecrire la liste des trades (pour comparer au journal de l EA)')
    a = ap.parse_args()
    brut = cs.charge_m1(a.m1, cs.jour(a.du), cs.jour(a.au))
    T = simule(brut, a.tf, a.sl, a.rsi_h4, rsi_mode=a.rsi_mode)
    r = resume(T)
    print('CanalContact M%d canal %d SL %g ATR%s, RSI mode %d : %d trades, TP %.1f %%, R moyen %+.3f +/- %.3f, '
          'total %+.1f R, pire baisse %.1f R'
          % (a.tf, PERIODE, a.sl, ' + RSI H4' if a.rsi_h4 else '', a.rsi_mode, r['trades'], r['tp_pct'],
             r['r_moyen'], r['r_erreur'], r['total_r'], r['pire_baisse_r']))
    if a.csv:
        with open(a.csv, 'w', encoding='utf-8') as f:
            f.write('temps_serveur;sens;entree;tp;sl;resultat;r;rsi;poids\n')
            for x in T:
                s = x['sens']
                f.write('%s;%s;%.2f;%.2f;%.2f;%s;%.4f;%s;%d\n' % (
                    datetime.fromtimestamp(x['t'], timezone.utc).strftime('%Y.%m.%d %H:%M'), 'ACHAT' if s > 0 else 'VENTE',
                    x['entree'], x['entree'] + s * x['tp_d'], x['entree'] - s * x['sl_d'], x['motif'], x['r'],
                    '' if x['rsi'] is None else '%.1f' % x['rsi'], x['poids']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
