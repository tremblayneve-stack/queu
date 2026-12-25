# -*- coding: utf-8 -*-
"""Banc VMC, famille 2 : les briques de l'indicateur de l'utilisateur (WaveTrend VMC + canal de regression)
avec d'AUTRES logiques et d'autres TF (M5 a H4). BTCUSD PU Prime M1, AUCUN ordre.

Meme moteur que tools/banc_methodes.py (signal a la fermeture d'une bougie, entree minute suivante,
une position, temoin au hasard). Protocole pre-enregistre : docs/BANC_VMC.md, famille 2.
Sens « suivre » = le sens naturel decrit pour chaque famille ; « contrer » = l'inverse.
"""
import argparse
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import banc_methodes as bm  # noqa: E402
import banc_vmc as bv  # noqa: E402


def _wt(B):
    src = [(b[2] + b[3] + b[4]) / 3.0 for b in B]
    esa = bm.ema(src, 9)
    de = bm.ema([abs(s - e) for s, e in zip(src, esa)], 9)
    ci = [(s - e) / (0.015 * d) if d > 0 else 0.0 for s, e, d in zip(src, esa, de)]
    wt1 = bm.ema(ci, 12)
    wt2 = [None] * len(B)
    for i in range(2, len(B)):
        wt2[i] = (wt1[i] + wt1[i - 1] + wt1[i - 2]) / 3
    return wt1, wt2


def _croise(wt1, wt2, i):
    """+1 croisement vers le haut, -1 vers le bas, 0 sinon (ta.crossover / ta.crossunder)."""
    if i < 3 or wt2[i - 1] is None:
        return 0
    if wt1[i] > wt2[i] and wt1[i - 1] < wt2[i - 1]:
        return 1
    if wt1[i] < wt2[i] and wt1[i - 1] > wt2[i - 1]:
        return -1
    return 0


def sig_point(B, A, p):
    """Point VMC seul, une TF : croisement vers le haut avec wt2 <= -niv -> +1 (retour), l'inverse -> -1."""
    wt1, wt2 = _wt(B)
    out = []
    for i in range(3, len(B)):
        x = _croise(wt1, wt2, i)
        if x > 0 and wt2[i] <= -p['niv']:
            out.append((i, 1))
        elif x < 0 and wt2[i] >= p['niv']:
            out.append((i, -1))
    return out


def sig_div(B, A, p):
    """VRAIE divergence : point vert dont la fermeture est plus basse que celle du point vert precedent
    (moins de look bougies avant) alors que wt2 est plus haut -> +1 ; l'inverse au haut -> -1."""
    wt1, wt2 = _wt(B)
    out, dv, dr = [], None, None
    for i in range(3, len(B)):
        x = _croise(wt1, wt2, i)
        if x > 0 and wt2[i] <= -60:
            if dv is not None and i - dv <= p['look'] and B[i][4] < B[dv][4] and wt2[i] > wt2[dv]:
                out.append((i, 1))
            dv = i
        elif x < 0 and wt2[i] >= 60:
            if dr is not None and i - dr <= p['look'] and B[i][4] > B[dr][4] and wt2[i] < wt2[dr]:
                out.append((i, -1))
            dr = i
    return out


def sig_tendance(B, A, p):
    """Repli dans la tendance : canal (per) qui monte et prix au-dessus de son milieu, croisement WT vers
    le haut sous 0 -> +1 ; canal qui descend, prix sous le milieu, croisement vers le bas au-dessus de 0 -> -1."""
    mid, _, _ = bv.lrc([b[4] for b in B], p['per'])
    wt1, wt2 = _wt(B)
    out = []
    for i in range(p['per'] + 1, len(B)):
        if mid[i - 1] is None:
            continue
        x = _croise(wt1, wt2, i)
        pente = mid[i] - mid[i - 1]
        if x > 0 and wt2[i] < 0 and pente > 0 and B[i][4] > mid[i]:
            out.append((i, 1))
        elif x < 0 and wt2[i] > 0 and pente < 0 and B[i][4] < mid[i]:
            out.append((i, -1))
    return out


def sig_htf(B, A, p):
    """Tendance de la TF superieure (H4, canal per : pente de la derniere bougie H4 FERMEE) + point VMC
    dans le meme sens sur cette TF (croisement vers le haut sous -niv en tendance haussiere -> +1)."""
    H = bm.agrege(B, 240)
    mid, _, _ = bv.lrc([h[4] for h in H], p['per'])
    wt1, wt2 = _wt(B)
    out, ih = [], -1
    for i in range(3, len(B)):
        while ih + 1 < len(H) and H[ih + 1][0] + 240 * 60 <= B[i][0] + (B[1][0] - B[0][0]):
            ih += 1                                      # derniere H4 fermee a la fin de la bougie i
        if ih < 1 or mid[ih] is None or mid[ih - 1] is None:
            continue
        pente = mid[ih] - mid[ih - 1]
        x = _croise(wt1, wt2, i)
        if x > 0 and wt2[i] <= -p['niv'] and pente > 0:
            out.append((i, 1))
        elif x < 0 and wt2[i] >= p['niv'] and pente < 0:
            out.append((i, -1))
    return out


def sig_lrc_wt(B, A, p):
    """Sortie du canal (per) avec l'elan WT dans le meme sens : fermeture au-dessus de la ligne haute
    alors que la precedente etait dedans, et wt1 > wt2 -> +1 ; l'inverse -> -1."""
    c = [b[4] for b in B]
    _, dn, up = bv.lrc(c, p['per'])
    wt1, wt2 = _wt(B)
    out = []
    for i in range(p['per'] + 1, len(B)):
        if up[i - 1] is None or wt2[i] is None:
            continue
        if c[i] > up[i] and c[i - 1] <= up[i - 1] and wt1[i] > wt2[i]:
            out.append((i, 1))
        elif c[i] < dn[i] and c[i - 1] >= dn[i - 1] and wt1[i] < wt2[i]:
            out.append((i, -1))
    return out


def _pivots(B, k):
    """Creux et sommets confirmes : bougie j plus basse (haute) que les k de chaque cote.
    Connus seulement a la fermeture de j + k (pas de futur). Rend {i_confirmation: (j, 'bas'|'haut')}."""
    out = {}
    for j in range(k, len(B) - k):
        lo, hi = B[j][3], B[j][2]
        if all(B[j + d][3] > lo and B[j - d][3] > lo for d in range(1, k + 1)):
            out.setdefault(j + k, []).append((j, 'bas'))
        if all(B[j + d][2] < hi and B[j - d][2] < hi for d in range(1, k + 1)):
            out.setdefault(j + k, []).append((j, 'haut'))
    return out


def _div_pivots(B, osc, p, canal=None):
    """Divergence classique sur creux / sommets confirmes : nouveau creux de prix plus bas que le creux
    precedent (moins de look bougies) mais oscillateur plus haut -> +1 (haussiere) ; l'inverse -> -1.
    canal : (bas, haut) ; si donne, le creux (sommet) doit etre sous (au-dessus de) la ligne du canal."""
    piv = _pivots(B, p['k'])
    out, pb, ph = [], None, None
    for i in range(len(B)):
        for j, typ in piv.get(i, []):
            if osc[j] is None:
                continue
            if typ == 'bas':
                if pb is not None and j - pb <= p['look'] and B[j][3] < B[pb][3] and osc[j] > osc[pb] and \
                        (canal is None or (canal[0][j] is not None and B[j][3] <= canal[0][j])):
                    out.append((i, 1))
                pb = j
            else:
                if ph is not None and j - ph <= p['look'] and B[j][2] > B[ph][2] and osc[j] < osc[ph] and \
                        (canal is None or (canal[1][j] is not None and B[j][2] >= canal[1][j])):
                    out.append((i, -1))
                ph = j
    out.sort()
    return out


def sig_div_rsi(B, A, p):
    """Divergence RSI 14 (Wilder) sur creux / sommets confirmes."""
    import banc_nas as bn
    return _div_pivots(B, bn.rsi([b[4] for b in B], 14), p)


def sig_div_wt(B, A, p):
    """Divergence WaveTrend (wt2) sur creux / sommets confirmes."""
    return _div_pivots(B, _wt(B)[1], p)


def sig_div_canal(B, A, p):
    """Divergence WaveTrend ET le creux (sommet) est sorti du canal de regression 100 : l'idee de l'utilisateur
    (prix hors du canal + point) avec une vraie divergence."""
    _, dn, up = bv.lrc([b[4] for b in B], 100)
    return _div_pivots(B, _wt(B)[1], p, (dn, up))


FAMILLES = {
    'V_point': (sig_point, [{'niv': 60}, {'niv': 45}]),
    'V_div': (sig_div, [{'look': 50}, {'look': 100}]),
    'V_tendance': (sig_tendance, [{'per': 100}, {'per': 200}]),
    'V_htf': (sig_htf, [{'per': 100, 'niv': 0}, {'per': 100, 'niv': 45}]),
    'V_lrc_wt': (sig_lrc_wt, [{'per': 100}, {'per': 200}]),
    'V_div_rsi': (sig_div_rsi, [{'k': 3, 'look': 60}, {'k': 5, 'look': 60}]),
    'V_div_wt': (sig_div_wt, [{'k': 3, 'look': 60}, {'k': 5, 'look': 60}]),
    'V_div_canal': (sig_div_canal, [{'k': 3, 'look': 60}, {'k': 5, 'look': 60}]),
}
TFS = {'V_point': (5, 15, 30, 60, 240), 'V_div': (5, 15, 30, 60, 240), 'V_tendance': (5, 15, 30, 60, 240),
       'V_htf': (5, 15, 30, 60), 'V_lrc_wt': (5, 15, 30, 60, 240),
       'V_div_rsi': (5, 15, 30, 60, 240), 'V_div_wt': (5, 15, 30, 60, 240), 'V_div_canal': (5, 15, 30, 60, 240)}


def installe():
    bm.FAMILLES, bm.TFS = FAMILLES, TFS
    bm._M.clear()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sortie', required=True)
    ap.add_argument('--proc', type=int, default=4)
    a = ap.parse_args()
    installe()
    bm.batterie(a.sortie, a.proc)
