# -*- coding: utf-8 -*-
"""Idee de l'utilisateur : divergence RSI + prix hors du canal -> retour au MILIEU du canal.

Achat : creux de prix confirme (k bougies de chaque cote) plus bas que le creux precedent (moins de 60
bougies), RSI 14 plus haut, et ce creux est SOUS la ligne basse du canal de regression (per, 2 ecarts-types).
Vente : l'inverse au haut. Entree a la minute qui suit la confirmation du creux.
TP = milieu du canal a la confirmation. SL = au-dela du creux de 0,25 ATR (« pivot ») ou 1 ATR.
Sortie au temps apres 96 bougies. BTCUSD PU Prime M1, AUCUN ordre. Protocole : docs/BANC_VMC.md.
"""
import argparse
import json
import os
import sys
from multiprocessing import Pool

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import banc_canal_btc as bc  # noqa: E402
import banc_methodes as bm  # noqa: E402
import banc_nas as bn  # noqa: E402
import banc_vmc as bv  # noqa: E402
import banc_vmc2 as b2  # noqa: E402

GRILLE = [{'tf': tf, 'per': per, 'k': k, 'sl': sl}
          for tf in (5, 15, 30, 60, 240) for per in (100, 200) for k in (3, 5) for sl in ('pivot', 'atr1')]


def simule(m1, cell, gliss=0.0, spread_x=1.0):
    tf = cell['tf']
    B = bm.agrege(m1, tf)
    A = bm.atr_sma(B)
    mid, dn, up = bv.lrc([b[4] for b in B], cell['per'])
    piv = b2._pivots(B, cell['k'])
    sigs = b2._div_pivots(B, bn.rsi([b[4] for b in B], 14), {'k': cell['k'], 'look': 60}, (dn, up))
    T, libre = [], 0
    for i, s in sigs:
        if i + 1 >= len(B) or A[i] is None or mid[i] is None:
            continue
        k = B[i + 1][5]
        if k < libre:
            continue
        j = [jj for jj, typ in piv[i] if typ == ('bas' if s > 0 else 'haut')][-1]   # le creux / sommet
        entree = m1[k][1] + (m1[k][5] if s > 0 else 0.0)
        dtp = s * (mid[i] - entree)
        if dtp <= 0:
            continue                                   # deja revenu au milieu
        if cell['sl'] == 'pivot':
            dsl = s * (entree - (B[j][3] if s > 0 else B[j][2])) + 0.25 * A[i]
        else:
            dsl = A[i]
        if dsl <= 0.1 * A[i]:
            continue
        res = bv.joue(m1, k, s, dsl, dtp, m1[k][0] + 96 * tf * 60, gliss, spread_x)
        if res is None:
            break
        g, kf = res
        T.append({'t': m1[k][0], 'k': k, 'sens': s, 'r': g / dsl, 'gain': g, 'dsl': dsl, 'dtp': dtp, 'h': 96,
                  'couleur': 'bleu', 'kf': kf})
        libre = kf + 1
    return T


_M = {}


def _m1(an):
    if an not in _M:
        du, au = ('2025-01-01', '2026-01-01') if an == 2025 else ('2026-01-01', '2026-12-17')
        _M[an] = bc.charge(bv.DONNEES, bc.jour(du), bc.jour(au))
    return _M[an]


def run(cell):
    r = {}
    for an in (2025, 2026):
        m1 = _m1(an)
        T = simule(m1, cell)
        r[an] = bm.mesure(T, bv.temoin(m1, T, cell['tf']))
        r[an]['tp_touche'] = sum(1 for x in T if abs(x['gain'] - x['dtp']) < 1e-9) / max(1, len(T))
    r['stress'] = bm.mesure(simule(_m1(2026), cell, 5.0, 1.5))
    return cell, r


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sortie', required=True)
    ap.add_argument('--proc', type=int, default=2)
    a = ap.parse_args()
    with Pool(a.proc) as p:
        R = p.map(run, GRILLE)
    json.dump([{'cfg': c, '2025': r[2025], '2026': r[2026], 'stress': r['stress']} for c, r in R], open(a.sortie, 'w'), indent=1)
    for c, r in R:
        x, y = r[2025], r[2026]
        print('M%-3d canal %d k%d SL %-5s | 2025 %3d PF %.2f t %+.1f TP %2.0f%% | 2026 %3d PF %.2f t %+.1f TP %2.0f%% mois %d/%d | stress %.2f' % (
            c['tf'], c['per'], c['k'], c['sl'], x['trades'], x['pf'], x.get('ecart_t', 0), 100 * x['tp_touche'],
            y['trades'], y['pf'], y.get('ecart_t', 0), 100 * y['tp_touche'], y.get('mois_pos', 0), y.get('mois', 0), r['stress']['pf']), flush=True)
