# -*- coding: utf-8 -*-
"""Banc de l'indicateur « MTF LRC + VMC » de l'utilisateur (TradingView), prix PU Prime BTCUSD M1, AUCUN ordre.

Traduction fidele du Pine Script (canal de regression ta.linreg + ta.stdev, WaveTrend VMC 9/12/3,
points jaune / bleu / vert-rouge sur trois unites de temps), SANS repeinture : a chaque fermeture
d'une bougie de la TF de decision, on n'utilise que les bougies DEJA FERMEES de chaque TF.

Entree a l'ouverture de la minute suivante (achat au ask = bid + spread reel, vente au bid),
sorties jugees minute par minute (stop avant objectif dans la meme minute), une position a la fois.
Protocole pre-enregistre : docs/BANC_VMC.md (2025 pour choisir, 2026 pour confirmer).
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
import banc_methodes as bm  # noqa: E402

DONNEES = os.path.join(os.path.dirname(ICI), 'docs', 'donnees', 'BTCUSD_M1.csv.gz')
OS_, OB_, WARM_OS, WARM_OB = -60, 60, -45, 45
LOTS = {'utilisateur': {'bleu': 0.1, 'jaune': 0.2, 'vert': 0.3},
        'egaux': {'bleu': 0.2, 'jaune': 0.2, 'vert': 0.2},
        'inverse': {'bleu': 0.3, 'jaune': 0.2, 'vert': 0.1}}


# ---------------------------------------------------------------- indicateurs (memes formules que Pine)
def lrc(c, n, mult=2.0):
    """ta.linreg(close, n, 0) +/- mult x ta.stdev(close, n) (ecart-type de population).
    Rend (milieu, bas, haut) par bougie (None avant n). Sommes glissantes recalculees tous les 2000 pas."""
    N = len(c)
    mid, dn, up = [None] * N, [None] * N, [None] * N
    sx = n * (n - 1) / 2.0
    sxx = (n - 1) * n * (2 * n - 1) / 6.0
    den = n * sxx - sx * sx
    sy = sxy = syy = 0.0
    for i in range(N):
        if i >= n - 1:
            if i == n - 1 or (i - n + 1) % 2000 == 0:
                w = c[i - n + 1:i + 1]
                sy = sum(w); syy = sum(v * v for v in w); sxy = sum(k * v for k, v in enumerate(w))
            else:
                y0, yn = c[i - n], c[i]
                sxy = sxy - (sy - y0) + (n - 1) * yn
                sy = sy - y0 + yn
                syy = syy - y0 * y0 + yn * yn
            a = (n * sxy - sx * sy) / den
            b = (sy - a * sx) / n
            m = a * (n - 1) + b
            var = max(syy / n - (sy / n) ** 2, 0.0)
            sd = math.sqrt(var)
            mid[i], dn[i], up[i] = m, m - mult * sd, m + mult * sd
    return mid, dn, up


def wavetrend(B, ch=9, avg=12, ma=3):
    """VMC : src = hlc3 ; esa = ema(src, ch) ; de = ema(|src - esa|, ch) ; ci = (src - esa) / (0,015 de) ;
    wt1 = ema(ci, avg) ; wt2 = sma(wt1, ma). Points : croisement wt1 / wt2 sous -60 (vert) ou au-dessus de 60 (rouge)."""
    src = [(b[2] + b[3] + b[4]) / 3.0 for b in B]
    esa = bm.ema(src, ch)
    de = bm.ema([abs(s - e) for s, e in zip(src, esa)], ch)
    ci = [(s - e) / (0.015 * d) if d > 0 else 0.0 for s, e, d in zip(src, esa, de)]
    wt1 = bm.ema(ci, avg)
    wt2 = [None] * len(B)
    for i in range(ma - 1, len(B)):
        wt2[i] = sum(wt1[i - ma + 1:i + 1]) / ma
    vert, rouge = [False] * len(B), [False] * len(B)
    for i in range(ma, len(B)):
        a, b, a1, b1 = wt1[i], wt2[i], wt1[i - 1], wt2[i - 1]
        croise = (a > b and a1 < b1) or (a < b and a1 > b1)          # ta.cross
        vert[i] = croise and b - a <= 0 and b <= OS_
        rouge[i] = croise and b - a >= 0 and b >= OB_
    return wt2, vert, rouge


def atr_wilder(B, n=14):
    """ta.atr : moyenne de Wilder (RMA) des vrais ecarts."""
    out, a = [None] * len(B), None
    for i in range(len(B)):
        tr = B[i][2] - B[i][3] if i == 0 else max(B[i][2] - B[i][3], abs(B[i][2] - B[i - 1][4]), abs(B[i][3] - B[i - 1][4]))
        if i < n:
            a = tr if a is None else a + tr
            if i == n - 1:
                a /= n; out[i] = a
        else:
            a = (a * (n - 1) + tr) / n; out[i] = a
    return out


# ---------------------------------------------------------------- signaux (non repeints)
def dernier_ferme(B, tf, D, tfd):
    """Pour chaque bougie de decision j (fin T), indice de la derniere bougie de B (tf) fermee a T, ou -1."""
    out, i = [], -1
    for d in D:
        T = d[0] + tfd * 60
        while i + 1 < len(B) and B[i + 1][0] + tf * 60 <= T:
            i += 1
        out.append(i)
    return out


def signaux(m1, cfg):
    """Rend (D, liste des signaux) ; signal = (j, sens_indicateur, couleur) a la fermeture de la bougie j.
    sens_indicateur : +1 = achat au bas du canal (comme l'indicateur), -1 = vente au haut."""
    tfs, n, f200 = cfg['tfs'], cfg['lrc'], cfg.get('f200')
    tfd = max(tfs)
    D = bm.agrege(m1, tfd)
    par = []
    for tf in tfs:
        B = D if tf == tfd else bm.agrege(m1, tf)
        c = [b[4] for b in B]
        _, dn, up = lrc(c, n)
        wt2, vert, rouge = wavetrend(B)
        par.append((B, c, dn, up, wt2, vert, rouge, dernier_ferme(B, tf, D, tfd)))
    filtre = None
    if f200:
        B2 = D if f200 == tfd else bm.agrege(m1, f200)
        _, dn2, up2 = lrc([b[4] for b in B2], 200)
        filtre = (dn2, up2, dernier_ferme(B2, f200, D, tfd))
    out = []
    for j in range(len(D)):
        bot = top = osn = obn = wb = ws = 0
        g = r = False
        ok = True
        for (B, c, dn, up, wt2, vert, rouge, idx) in par:
            i = idx[j]
            if i < 0 or dn[i] is None or wt2[i] is None:
                ok = False; break
            bot += c[i] <= dn[i]; top += c[i] >= up[i]
            w = wt2[i]
            osn += w <= OS_; obn += w >= OB_
            wb += WARM_OS >= w > OS_; ws += WARM_OB <= w < OB_
            g = g or vert[i]; r = r or rouge[i]
        if not ok:
            continue
        coul_b = 'vert' if (bot == 3 and osn == 3 and g) else 'bleu' if (bot == 3 and osn >= 2 and not g) else \
                 'jaune' if (bot == 2 and wb >= 2 and osn == 0) else None
        coul_s = 'vert' if (top == 3 and obn == 3 and r) else 'bleu' if (top == 3 and obn >= 2 and not r) else \
                 'jaune' if (top == 2 and ws >= 2 and obn == 0) else None
        if filtre:
            dn2, up2, i2 = filtre[0], filtre[1], filtre[2][j]
            if i2 < 0 or dn2[i2] is None:
                coul_b = coul_s = None
            else:
                if coul_b and not D[j][4] <= dn2[i2]:
                    coul_b = None
                if coul_s and not D[j][4] >= up2[i2]:
                    coul_s = None
        if coul_b and coul_s:          # les deux a la fois (rare) : Pine traite la vente en dernier
            coul_b = None
        if coul_b:
            out.append((j, 1, coul_b))
        elif coul_s:
            out.append((j, -1, coul_s))
    return D, out


# ---------------------------------------------------------------- entrees
def entrees(D, sigs, mode):
    """mode 'direct' : entree apres la bougie du point. mode 'indicateur' : la machine a etats du script
    (bougie de confirmation : corps dans le sens, ou fermeture au-dela de la meche du point).
    Rend (j_entree, sens_indicateur, couleur, ref_haut, ref_bas)."""
    out = []
    if mode == 'direct':
        for j, s, col in sigs:
            out.append((j, s, col, D[j][2], D[j][3]))
        return out
    parj = {j: (s, col) for j, s, col in sigs}
    phase, rh, rl, casb, col = 0, None, None, False, None
    for j in range(len(D)):
        o, c = D[j][1], D[j][4]
        if j in parj:
            s, col = parj[j]
            phase = 1 if s > 0 else 3
            rh, rl, casb = D[j][2], D[j][3], False
            continue
        if phase == 1:
            phase = 2
            if c > o:
                out.append((j, 1, col, rh, rl)); phase = 0
            else:
                casb = True
        if phase == 2 and casb and c > o and c > rh:
            out.append((j, 1, col, rh, rl)); casb = False; phase = 0
        if phase == 3:
            phase = 4
            if c < o:
                out.append((j, -1, col, rh, rl)); phase = 0
            else:
                casb = True
        if phase == 4 and casb and c < o and c < rl:
            out.append((j, -1, col, rh, rl)); casb = False; phase = 0
    return out


# ---------------------------------------------------------------- un trade, niveaux absolus
def joue(m1, k, sens, dist_sl, dist_tp, fin_t, gliss=0.0, spread_x=1.0):
    """Entree a l'ouverture de la minute k. dist_sl / dist_tp en prix (dist_tp None = sans objectif).
    Rend (gain_prix, k_sortie) ou None."""
    t0, o0, _, _, _, sp0 = m1[k]
    entree = o0 + sp0 * spread_x + gliss if sens > 0 else o0 - gliss
    sl = entree - sens * dist_sl
    tp = entree + sens * dist_tp if dist_tp else None
    for j in range(k, len(m1)):
        t, o, h, l, c, sp = m1[j]
        sp *= spread_x
        if t >= fin_t:
            px = (o - gliss) if sens > 0 else (o + sp + gliss)
            return sens * (px - entree), j
        if sens > 0:
            if l <= sl:
                return min(sl, o) - gliss - entree, j
            if tp is not None and h >= tp:
                return tp - entree, j
        else:
            if h + sp >= sl:
                return entree - (max(sl, o + sp) + gliss), j
            if tp is not None and l + sp <= tp:
                return entree - tp, j
    return None


SORTIES = {
    'X1': 'SL meche du point, TP 200 $ (le script)',
    'X2': 'SL meche du point, TP 2 R',
    'X3': 'SL 1 ATR, TP 2 ATR',
    'X4': 'sortie au temps 12 bougies, SL 2 ATR',
}


def niveaux(sortie, sens, entree_approx, rh, rl, atr):
    """Distances (sl, tp, nb bougies max). sens = sens du trade."""
    if sortie in ('X1', 'X2'):
        ext = rl if sens > 0 else rh
        d = sens * (entree_approx - ext)
        if d <= 0.1 * atr:
            return None
        return d, (200.0 if sortie == 'X1' else 2 * d), 96
    if sortie == 'X3':
        return atr, 2 * atr, 96
    return 2 * atr, None, 12


def simule(m1, cfg, cell, cache=None, gliss=0.0, spread_x=1.0):
    D, sigs = cache if cache else signaux(m1, cfg)
    tfd = max(cfg['tfs'])
    A = atr_wilder(D)
    E = entrees(D, sigs, cell['entree'])
    T, libre = [], 0
    for j, s, col, rh, rl in E:
        if j + 1 >= len(D) or A[j] is None:
            continue
        k = D[j + 1][5]
        if k < libre:
            continue
        sens = s if cell['sens'] == 'contrer' else -s
        nv = niveaux(cell['sortie'], sens, D[j][4], rh, rl, A[j])
        if nv is None:
            continue
        dsl, dtp, h = nv
        res = joue(m1, k, sens, dsl, dtp, m1[k][0] + h * tfd * 60, gliss, spread_x)
        if res is None:
            break
        g, kf = res
        T.append({'t': m1[k][0], 'k': k, 'sens': sens, 'r': g / dsl, 'gain': g, 'dsl': dsl, 'dtp': dtp,
                  'h': h, 'couleur': col, 'kf': kf})
        libre = kf + 1
    return T


def temoin(m1, T, tfd, par=5, graine=7):
    g = random.Random(graine)
    parh = {}
    for k in range(len(m1) - 1):
        parh.setdefault((m1[k][0] // 3600) % 24, []).append(k)
    out = []
    for x in T:
        rs = []
        for _ in range(par):
            k = g.choice(parh[(x['t'] // 3600) % 24])
            res = joue(m1, k, x['sens'], x['dsl'], x['dtp'], m1[k][0] + x['h'] * tfd * 60)
            if res is not None:
                rs.append(res[0] / x['dsl'])
        out.append(sum(rs) / len(rs) if rs else 0.0)
    return out


def mesure(T, tem=None):
    m = bm.mesure(T, tem)
    m['couleurs'] = {}
    for col in ('bleu', 'jaune', 'vert'):
        rs = [x['r'] for x in T if x['couleur'] == col]
        m['couleurs'][col] = {'trades': len(rs), 'r_moyen': sum(rs) / len(rs) if rs else 0.0}
    m['dollars'] = {nom: sum(L[x['couleur']] * x['gain'] for x in T) for nom, L in LOTS.items()}
    return m


# ---------------------------------------------------------------- grille pre-enregistree
SIGNAUX = ([{'nom': 'script 1/3/5 lrc100', 'tfs': (1, 3, 5), 'lrc': 100}] +
           [{'nom': 'script + canal 200 en M%d' % x, 'tfs': (1, 3, 5), 'lrc': 100, 'f200': x} for x in (1, 3, 5, 15, 30, 60)] +
           [{'nom': '1/3/5 lrc200', 'tfs': (1, 3, 5), 'lrc': 200}] +
           [{'nom': '%d/%d/%d lrc%d' % (a + (n,)), 'tfs': a, 'lrc': n}
            for a in ((5, 15, 30), (15, 30, 60), (30, 60, 240)) for n in (100, 200)])


def grille():
    return [{'sig': i, 'entree': e, 'sens': s, 'sortie': x}
            for i in range(len(SIGNAUX)) for e in ('indicateur', 'direct') for s in ('contrer', 'suivre') for x in SORTIES]


_M, _S = {}, {}


def _donnees():
    if 'm1' not in _M:
        _M['m1'] = bc.charge(DONNEES, bc.jour('2025-01-01'), bc.jour('2026-12-17'))
    return _M['m1']


def _cache(i):
    if i not in _S:
        _S[i] = signaux(_donnees(), SIGNAUX[i])
    return _S[i]


def _an(T, an):
    lim = bc.jour('2026-01-01')
    return [x for x in T if (x['t'] < lim) == (an == 2025)]


def _par_signal(i):
    """Toutes les cellules d'un jeu de signaux (le calcul des signaux est partage)."""
    m1 = _donnees()
    out = []
    for cell in [c for c in grille() if c['sig'] == i]:
        T = simule(m1, SIGNAUX[i], cell, _cache(i))
        out.append((cell, mesure(_an(T, 2025)), T))
    return out


def _confirme(arg):
    cell, T = arg
    m1 = _donnees()
    tfd = max(SIGNAUX[cell['sig']]['tfs'])
    r = {}
    for an in (2025, 2026):
        Ta = _an(T, an)
        r[an] = mesure(Ta, temoin(m1, Ta, tfd))
    Ts = simule(m1, SIGNAUX[cell['sig']], cell, _cache(cell['sig']), gliss=5.0, spread_x=1.5)
    r['stress'] = mesure(_an(Ts, 2026))
    return cell, r


def criteres(r):
    a, b, s = r[2025], r[2026], r['stress']
    return {
        'PF > 1 en 2025': a['pf'] > 1, 'PF > 1 en 2026': b['pf'] > 1,
        'bat le hasard en 2025 (t > 2)': a.get('ecart_t', 0) > 2, 'bat le hasard en 2026 (t > 2)': b.get('ecart_t', 0) > 2,
        'PF > 1 en 2026 avec glissement 5 $ et spread x1,5': s['pf'] > 1,
        'au moins 60 % de mois positifs en 2026': b['mois'] > 0 and b['mois_pos'] >= 0.6 * b['mois'],
    }


def batterie(sortie, proc=4, top=12):
    print('etape 1 : %d reglages (%d jeux de signaux) sur 2025' % (len(grille()), len(SIGNAUX)), flush=True)
    with Pool(proc) as p:
        res = [x for lot in p.map(_par_signal, range(len(SIGNAUX))) for x in lot]
    ok = [(c, m, T) for c, m, T in res if m['trades'] >= 50 and m['pf'] > 1]
    ok.sort(key=lambda x: -x[1]['total_r'])
    print('etape 1 : %d reglages a PF > 1 (>= 50 trades) ; %d confirmes' % (len(ok), min(top, len(ok))), flush=True)
    with Pool(proc) as p:
        E2 = p.map(_confirme, [(c, T) for c, _, T in ok[:top]])
    script = [(c, m) for c, m, _ in res if c['sig'] == 0 and c['entree'] == 'indicateur' and c['sens'] == 'contrer']
    rapport = {'signaux': SIGNAUX, 'sorties': SORTIES,
               'etape1': [{'cfg': c, 'm': m} for c, m, _ in res],
               'etape2': [{'cfg': c, '2025': r[2025], '2026': r[2026], 'stress': r['stress'],
                           'criteres': criteres(r), 'retenu': all(criteres(r).values())} for c, r in E2]}
    json.dump(rapport, open(sortie, 'w'), indent=1)
    print('\nle script tel quel (1/3/5, lrc 100, machine a etats, sens de l indicateur), 2025 :')
    for c, m in script:
        print('  %s : %d trades PF %.2f total %+.1f R | couleurs %s | $ lots utilisateur %+.0f egaux %+.0f inverse %+.0f' % (
            c['sortie'], m['trades'], m['pf'], m['total_r'],
            ' '.join('%s %d %+.2f' % (k, v['trades'], v['r_moyen']) for k, v in m['couleurs'].items()),
            m['dollars']['utilisateur'], m['dollars']['egaux'], m['dollars']['inverse']), flush=True)
    print('\nconfirmation :')
    for x in rapport['etape2']:
        c = x['cfg']
        print('%-28s %-10s %-7s %s | 2025 %4d PF %.2f t %+.1f | 2026 %4d PF %.2f t %+.1f mois %d/%d | stress %.2f | %s' % (
            SIGNAUX[c['sig']]['nom'], c['entree'], c['sens'], c['sortie'],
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
