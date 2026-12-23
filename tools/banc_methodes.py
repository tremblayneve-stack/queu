# -*- coding: utf-8 -*-
"""Banc des methodes NON encore testees sur le BTC (prix PU Prime M1, AUCUN ordre).

Huit familles de signaux, chacune dans les deux sens (suivre / contrer), trois sorties.
Signal calcule a la FERMETURE d'une bougie de la TF (bougies fermees seulement),
entree a l'ouverture de la minute suivante : achat au ask (bid + spread reel), vente au bid.
Sorties jugees minute par minute (stop avant objectif si les deux dans la meme minute).
Une position a la fois par reglage. Resultat en R (multiple de la distance du stop initial).

Protocole pre-enregistre : docs/BANC_METHODES_BTC.md (2025 pour choisir, 2026 pour confirmer).
"""
import argparse
import json
import math
import os
import random
import sys
from multiprocessing import Pool

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import banc_canal_btc as bc  # noqa: E402

DONNEES = os.path.join(os.path.dirname(ICI), 'docs', 'donnees', 'BTCUSD_M1.csv.gz')

# stress de confirmation 2026 : (glissement en prix, multiplicateur du spread)
STRESS = (5.0, 1.5)

# sorties : sl / tp en ATR de la TF, suivi = stop suiveur (distance ATR) des l'entree, h = bougies max
SORTIES = {
    'E1': {'sl': 1.0, 'tp': 2.0, 'suivi': None, 'h': 48},     # objectif fixe 2 R
    'E2': {'sl': 2.0, 'tp': None, 'suivi': 2.0, 'h': 96},     # tendance : stop suiveur 2 ATR
    'E3': {'sl': 3.0, 'tp': None, 'suivi': None, 'h': 12},    # sortie au temps (12 bougies), stop de secours
}


# ---------------------------------------------------------------- bougies de la TF
def agrege(m1, tf):
    """Bougies de tf minutes : (t, o, h, l, c, k0) ; k0 = indice M1 de la premiere minute."""
    out, cle = [], None
    for k, (t, o, h, l, c, sp) in enumerate(m1):
        kc = t - t % (60 * tf)
        if kc != cle:
            out.append([kc, o, h, l, c, k])
            cle = kc
        else:
            b = out[-1]
            b[2] = max(b[2], h); b[3] = min(b[3], l); b[4] = c
    return out


def atr_sma(B, n=14):
    """ATR simple des bougies FERMEES : a[i] = moyenne des n TR jusqu'a i inclus (None avant)."""
    a = [None] * len(B)
    tr = []
    for i in range(len(B)):
        if i == 0:
            tr.append(B[0][2] - B[0][3])
        else:
            pc = B[i - 1][4]
            tr.append(max(B[i][2] - B[i][3], abs(B[i][2] - pc), abs(B[i][3] - pc)))
        if i >= n:
            a[i] = sum(tr[i - n + 1:i + 1]) / n
    return a


def ema(x, n):
    k, e, out = 2.0 / (n + 1), None, []
    for v in x:
        e = v if e is None else e + k * (v - e)
        out.append(e)
    return out


# ---------------------------------------------------------------- les signaux
# chaque fonction rend une liste de (i, sens) : signal a la fermeture de la bougie i, sens +1 achat / -1 vente
# (sens « suivre » ; le mode « contrer » inverse le sens)

def sig_donchian(B, A, p):
    n, out = p['n'], []
    for i in range(n, len(B)):
        hh = max(b[2] for b in B[i - n:i]); ll = min(b[3] for b in B[i - n:i])
        if B[i][4] > hh and B[i - 1][4] <= hh:
            out.append((i, 1))
        elif B[i][4] < ll and B[i - 1][4] >= ll:
            out.append((i, -1))
    return out


def sig_ema(B, A, p):
    c = [b[4] for b in B]
    f, s = ema(c, p['f']), ema(c, p['s'])
    out = []
    for i in range(p['s'], len(B)):
        if f[i] > s[i] and f[i - 1] <= s[i - 1]:
            out.append((i, 1))
        elif f[i] < s[i] and f[i - 1] >= s[i - 1]:
            out.append((i, -1))
    return out


def sig_squeeze(B, A, p):
    n, look, out = 20, p['look'], []
    larg, hb, bb = [None] * len(B), [None] * len(B), [None] * len(B)
    for i in range(n - 1, len(B)):
        w = [b[4] for b in B[i - n + 1:i + 1]]
        m = sum(w) / n
        sd = math.sqrt(sum((v - m) ** 2 for v in w) / n)
        larg[i], hb[i], bb[i] = 4 * sd / m, m + 2 * sd, m - 2 * sd
    for i in range(n + look, len(B)):
        fen = [x for x in larg[i - look:i] if x is not None]
        if len(fen) < look // 2:
            continue
        seuil = sorted(fen)[int(len(fen) * p['pct'])]
        if larg[i - 1] is None or larg[i - 1] > seuil:      # compression sur la bougie precedente
            continue
        if B[i][4] > hb[i]:
            out.append((i, 1))
        elif B[i][4] < bb[i]:
            out.append((i, -1))
    return out


def sig_session(B, A, p):
    """Range des heures serveur [d, f) ; premiere cassure entre f et f + duree (un signal par jour)."""
    d, f, du = p['d'], p['f'], p['duree']
    out, jour, hh, ll, fait = [], None, None, None, False
    for i, b in enumerate(B):
        j = b[0] // 86400
        hr = (b[0] // 3600) % 24
        if j != jour:
            jour, hh, ll, fait = j, None, None, False
        if d <= hr < f:
            hh = b[2] if hh is None else max(hh, b[2])
            ll = b[3] if ll is None else min(ll, b[3])
        elif f <= hr < f + du and hh is not None and not fait:
            if b[4] > hh:
                out.append((i, 1)); fait = True
            elif b[4] < ll:
                out.append((i, -1)); fait = True
    return out


def sig_exces(B, A, p):
    """Mouvement de K bougies > z ATR : sens = celui du mouvement (« suivre »)."""
    k, z, out = p['k'], p['z'], []
    for i in range(k, len(B)):
        if A[i] is None:
            continue
        mv = B[i][4] - B[i - k][4]
        if mv > z * A[i]:
            out.append((i, 1))
        elif mv < -z * A[i]:
            out.append((i, -1))
    return out


def sig_grosse(B, A, p):
    out = []
    for i in range(1, len(B)):
        if A[i - 1] is None:
            continue
        o, h, l, c = B[i][1:5]
        r = h - l
        if r > p['x'] * A[i - 1] and r > 0:
            if (c - l) / r >= 0.8:
                out.append((i, 1))
            elif (h - c) / r >= 0.8:
                out.append((i, -1))
    return out


def sig_veille(B, A, p):
    """Cassure du plus haut / plus bas de la veille (jour serveur), premiere par jour."""
    out, jour, ph, pl, h, l, fh, fl = [], None, None, None, None, None, False, False
    for i, b in enumerate(B):
        j = b[0] // 86400
        if j != jour:
            if jour is not None:
                ph, pl = h, l
            jour, h, l, fh, fl = j, b[2], b[3], False, False
        else:
            h, l = max(h, b[2]), min(l, b[3])
        if ph is None:
            continue
        if not fh and b[4] > ph:
            out.append((i, 1)); fh = True
        elif not fl and b[4] < pl:
            out.append((i, -1)); fl = True
    return out


def sig_rond(B, A, p):
    """La bougie ferme au-dela d'un multiple de pas $ franchi depuis la bougie precedente."""
    pas, out = p['pas'], []
    for i in range(1, len(B)):
        a, c = B[i - 1][4], B[i][4]
        if math.floor(c / pas) > math.floor(a / pas):
            out.append((i, 1))
        elif math.floor(c / pas) < math.floor(a / pas):
            out.append((i, -1))
    return out


FAMILLES = {
    'A_donchian': (sig_donchian, [{'n': n} for n in (20, 55, 100)]),
    'B_ema': (sig_ema, [{'f': 20, 's': 50}, {'f': 50, 's': 200}]),
    'C_squeeze': (sig_squeeze, [{'look': 200, 'pct': 0.1}, {'look': 200, 'pct': 0.05}]),
    'D_session': (sig_session, [{'d': 2, 'f': 10, 'duree': 8}, {'d': 10, 'f': 15, 'duree': 6}]),
    'E_exces': (sig_exces, [{'k': 3, 'z': 2.5}, {'k': 6, 'z': 3.5}]),
    'F_grosse': (sig_grosse, [{'x': 2.0}, {'x': 3.0}]),
    'G_veille': (sig_veille, [{}]),
    'H_rond': (sig_rond, [{'pas': 1000}, {'pas': 500}]),
}
TFS = {'A_donchian': (15, 60, 240), 'B_ema': (15, 60, 240), 'C_squeeze': (15, 60), 'D_session': (15,),
       'E_exces': (15, 60), 'F_grosse': (15, 60), 'G_veille': (15, 60), 'H_rond': (5, 15)}


def grille():
    out = []
    for fam, (_, params) in FAMILLES.items():
        for tf in TFS[fam]:
            for p in params:
                for mode in ('suivre', 'contrer'):
                    for e in SORTIES:
                        out.append({'fam': fam, 'tf': tf, 'p': p, 'mode': mode, 'sortie': e})
    return out


# ---------------------------------------------------------------- execution d'un trade
def joue(m1, k, sens, atr, so, tf, gliss=0.0, spread_x=1.0):
    """Entre a l'ouverture de la minute k. Rend (r, k_sortie) ou None si les donnees finissent."""
    t0, o0, _, _, _, sp0 = m1[k]
    entree = o0 + sp0 * spread_x + gliss if sens > 0 else o0 - gliss
    d = so['sl'] * atr
    sl = entree - sens * d
    tp = entree + sens * so['tp'] * atr if so['tp'] else None
    fin_t = t0 + so['h'] * tf * 60
    meil = entree
    for j in range(k, len(m1)):
        t, o, h, l, c, sp = m1[j]
        sp *= spread_x
        if t >= fin_t:                                    # sortie au temps, a l'ouverture
            px = (o - gliss) if sens > 0 else (o + sp + gliss)
            return sens * (px - entree) / d, j
        if sens > 0:
            if l <= sl:
                return (min(sl, o) - gliss - entree) / d, j
            if tp is not None and h >= tp:
                return (tp - entree) / d, j
            if so['suivi']:
                meil = max(meil, h)
                sl = max(sl, meil - so['suivi'] * atr)
        else:
            if h + sp >= sl:
                return (entree - (max(sl, o + sp) + gliss)) / d, j
            if tp is not None and l + sp <= tp:
                return (entree - tp) / d, j
            if so['suivi']:
                meil = min(meil, l + sp)
                sl = min(sl, meil + so['suivi'] * atr)
    return None


def simule(m1, cell, gliss=0.0, spread_x=1.0):
    tf = cell['tf']
    B = agrege(m1, tf)
    A = atr_sma(B)
    fn = FAMILLES[cell['fam']][0]
    so = SORTIES[cell['sortie']]
    sigs = fn(B, A, cell['p'])
    trades, libre = [], 0
    for i, s in sigs:
        if i + 1 >= len(B) or A[i] is None or A[i] <= 0:
            continue
        k = B[i + 1][5]
        if k < libre:
            continue
        sens = s if cell['mode'] == 'suivre' else -s
        res = joue(m1, k, sens, A[i], so, tf, gliss, spread_x)
        if res is None:
            break
        r, kf = res
        trades.append({'t': m1[k][0], 'k': k, 'sens': sens, 'r': r, 'atr': A[i], 'kf': kf})
        libre = kf + 1
    return trades


def temoin(m1, trades, cell, par=5, graine=7):
    """Entrees au hasard : meme heure (serveur), meme sens, meme ATR, memes sorties."""
    g = random.Random(graine)
    tf = cell['tf']
    so = SORTIES[cell['sortie']]
    parh = {}
    for k in range(0, len(m1) - 1):
        parh.setdefault((m1[k][0] // 3600) % 24, []).append(k)
    out = []
    for x in trades:
        hr = (x['t'] // 3600) % 24
        rs = []
        for _ in range(par):
            k = g.choice(parh[hr])
            res = joue(m1, k, x['sens'], x['atr'], so, tf)
            if res is not None:
                rs.append(res[0])
        out.append(sum(rs) / len(rs) if rs else 0.0)
    return out


def mesure(trades, tem=None):
    rs = [x['r'] for x in trades]
    n = len(rs)
    if n == 0:
        return {'trades': 0, 'pf': 0.0, 'r_moyen': 0.0, 'total_r': 0.0}
    g = sum(r for r in rs if r > 0); p = -sum(r for r in rs if r < 0)
    m = sum(rs) / n
    out = {'trades': n, 'pf': g / p if p > 0 else 99.0, 'r_moyen': m, 'total_r': sum(rs)}
    mois = {}
    for x in trades:
        cle = x['t'] // (86400 * 30.44)
        mois[cle] = mois.get(cle, 0.0) + x['r']
    out['mois_pos'] = sum(v > 0 for v in mois.values()); out['mois'] = len(mois)
    if tem is not None and n > 2:
        dif = [a - b for a, b in zip(rs, tem)]
        md = sum(dif) / n
        sd = math.sqrt(sum((v - md) ** 2 for v in dif) / (n - 1))
        out['temoin_r'] = sum(tem) / n
        out['ecart_t'] = md / (sd / math.sqrt(n)) if sd > 0 else 0.0
    return out


# ---------------------------------------------------------------- batterie
_M = {}


def _donnees(an):
    if an not in _M:
        du, au = ('2025-01-01', '2026-01-01') if an == 2025 else ('2026-01-01', '2026-12-17')
        _M[an] = bc.charge(DONNEES, bc.jour(du), bc.jour(au))
    return _M[an]


def _etape1(cell):
    return cell, mesure(simule(_donnees(2025), cell))


def _etape2(cell):
    r = {}
    for an in (2025, 2026):
        m1 = _donnees(an)
        T = simule(m1, cell)
        r[an] = mesure(T, temoin(m1, T, cell))
    m1 = _donnees(2026)
    r['stress'] = mesure(simule(m1, cell, gliss=STRESS[0], spread_x=STRESS[1]))
    return cell, r


def criteres(r):
    a, b, s = r[2025], r[2026], r['stress']
    return {
        'PF > 1 en 2025': a['pf'] > 1,
        'PF > 1 en 2026': b['pf'] > 1,
        'bat le hasard en 2025 (t > 2)': a.get('ecart_t', 0) > 2,
        'bat le hasard en 2026 (t > 2)': b.get('ecart_t', 0) > 2,
        'PF > 1 en 2026 avec glissement 5 $ et spread x1,5': s['pf'] > 1,
        'au moins 60 % de mois positifs en 2026': b['mois'] > 0 and b['mois_pos'] >= 0.6 * b['mois'],
    }


def batterie(sortie, proc=4, top=12):
    G = grille()
    print('etape 1 : %d reglages sur 2025' % len(G), flush=True)
    with Pool(proc) as p:
        E1 = p.map(_etape1, G, chunksize=4)
    ok = [(c, m) for c, m in E1 if m['trades'] >= 50 and m['pf'] > 1]
    ok.sort(key=lambda x: -x[1]['total_r'])
    choix = [c for c, _ in ok[:top]]
    print('etape 1 : %d reglages a PF > 1 (>= 50 trades) ; %d retenus pour la confirmation' % (len(ok), len(choix)), flush=True)
    with Pool(proc) as p:
        E2 = p.map(_etape2, choix)
    rapport = {'etape1': [{'cfg': c, 'm': m} for c, m in E1],
               'etape2': [{'cfg': c, '2025': r[2025], '2026': r[2026], 'stress': r['stress'],
                           'criteres': criteres(r), 'retenu': all(criteres(r).values())} for c, r in E2]}
    json.dump(rapport, open(sortie, 'w'), indent=1)
    for x in rapport['etape2']:
        c = x['cfg']
        print('%-11s M%-3d %-22s %-7s %s | 2025 %4d PF %.2f t %+.1f | 2026 %4d PF %.2f t %+.1f mois %d/%d | stress %.2f | %s' % (
            c['fam'], c['tf'], json.dumps(c['p']), c['mode'], c['sortie'],
            x['2025']['trades'], x['2025']['pf'], x['2025'].get('ecart_t', 0),
            x['2026']['trades'], x['2026']['pf'], x['2026'].get('ecart_t', 0), x['2026']['mois_pos'], x['2026']['mois'],
            x['stress']['pf'], 'RETENU' if x['retenu'] else ''), flush=True)
    return rapport


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sortie', required=True)
    ap.add_argument('--proc', type=int, default=4)
    a = ap.parse_args()
    batterie(a.sortie, a.proc)
