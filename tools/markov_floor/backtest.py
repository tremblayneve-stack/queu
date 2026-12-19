"""
Backtest walk-forward du Quant Markov Floor, et monde synthetique de controle.

Walk-forward strict : la matrice de transition et la volatilite ne connaissent que
les fenetres TERMINEES avant celle qui est tradee. Aucun regard vers le futur.

Monde synthetique (prix BTC seconde par seconde + carnet du marche binaire) :
  - prix : marche aleatoire a volatilite par regimes (calme / normal / agite) ;
  - marche : un teneur de marche cote Up a la probabilite qu'il croit juste,
    calculee sur un prix vieux de `lag_sec` secondes, + bruit, + demi-ecart,
    avec trois niveaux de profondeur ; Down de meme (probabilites complementaires).
  lag_sec = 0, noise = 0 : marche EFFICACE -> aucun avantage possible apres frais
                            (controle negatif).
  lag_sec > 0             : marche EN RETARD sur le spot -> avantage reel
                            (controle positif, c'est le "latency edge" des bots).

Chaque scenario tourne AVEC et SANS plancher, sur exactement le meme monde : on
mesure ce que la couverture coute en esperance et ce qu'elle retire en risque.
"""

import math
import random

from .model import (Buckets, EwmaVol, GaussianModel, MarkovModel, brier, log_loss, phi,
                    reliability)
from .strategy import Params, Trader


# ======================================================================== monde synthetique
def _logit(p):
    p = min(1 - 1e-6, max(1e-6, p))
    return math.log(p / (1 - p))


def _sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))


def book_levels(q, half_spread, depth, tick=0.01):
    """Niveaux d'achat [(prix, taille)] pour un jeton cote a la probabilite q."""
    a = math.ceil((q + half_spread) / tick - 1e-9) * tick
    out = []
    for i, size in enumerate(depth):
        pr = round(min(0.99, max(0.01, a + i * tick)), 2)
        out.append((pr, size))
    return out


def synthetic_windows(days=30, seed=1, lag_sec=0, noise=0.0, half_spread=0.01, depth=(150, 300, 600),
                      window_sec=300, step_sec=15, base=90000.0, sig_sec=8.5e-5, regimes=(0.6, 1.0, 1.8),
                      switch_per_sec=1 / 7200.0):
    """Liste de fenetres : dict(start, ref, prices[pas], asks[pas], p_mkt[pas], p_true[pas], up)."""
    rng = random.Random(seed)
    n_steps = window_sec // step_sec
    n_win = days * 86400 // window_sec
    price = base
    reg = 1
    hist = [price] * (lag_sec + 1)                      # prix des dernieres secondes (pour le retard)
    out = []
    for w in range(n_win):
        ref = price
        secs = [price]
        for s in range(window_sec):
            if rng.random() < switch_per_sec:
                reg = rng.randrange(len(regimes))
            price *= math.exp(rng.gauss(0.0, sig_sec * regimes[reg]))
            secs.append(price)
        sig_step = sig_sec * regimes[reg] * math.sqrt(step_sec)
        prices, asks, pm, pt = [], [], [], []
        for k in range(n_steps + 1):
            t = k * step_sec
            prices.append(secs[t])
            if k == n_steps:
                break
            n_left = n_steps - k
            full = hist[:-1] + secs[:t + 1] if t < lag_sec else secs
            lagged = full[len(full) - 1 - lag_sec] if t < lag_sec else secs[t - lag_sec]
            d_true = math.log(secs[t] / ref) / sig_step
            d_mkt = math.log(lagged / ref) / sig_step
            q_true = phi(d_true / math.sqrt(n_left))
            q = phi(d_mkt / math.sqrt(n_left))
            if noise > 0:
                q = _sigmoid(_logit(q) + rng.gauss(0.0, noise))
            pt.append(q_true)
            pm.append(q)
            asks.append({"up": book_levels(q, half_spread, depth), "down": book_levels(1 - q, half_spread, depth)})
        hist = secs[-(lag_sec + 1):] if lag_sec > 0 else [price]
        out.append(dict(start=w * window_sec, ref=ref, prices=prices, asks=asks, p_mkt=pm, p_true=pt,
                        up=prices[-1] >= ref))
    return out


# ======================================================================== backtest
def run(windows, params=None, bankroll=1000.0, warmup_windows=864, keep_examples=12, calib_every=1):
    """Backtest walk-forward. Retourne un dict de resultats (fenetres, calibration, exemples, matrice)."""
    p = params or Params()
    model = MarkovModel(Buckets(), alpha=p.alpha, decay=p.decay)
    gauss = GaussianModel()
    vol = EwmaVol(p.vol_halflife_steps)
    trader = Trader(p, bankroll)
    recs, calib, examples = [], [], []
    for wi, win in enumerate(windows):
        prices, ref = win["prices"], win["ref"]
        n_steps = len(prices) - 1
        sig = vol.sigma()
        trading = wi >= warmup_windows and sig > 0
        ds = [math.log(px / ref) / sig for px in prices] if sig > 0 else None
        if trading:
            trader.new_window()
            series = []
            for k in range(n_steps):
                n_left = n_steps - k
                pm = model.p_up(ds[k], n_left)
                pg = gauss.p_up(ds[k], n_left)
                p_use = pm if p.use_markov else pg
                acts = trader.step(win["start"] + k * p.step_sec, n_left, p_use, win["asks"][k])
                if k % calib_every == 0:
                    calib.append((pm, pg, win["p_mkt"][k], 1.0 if win["up"] else 0.0, n_left))
                series.append(dict(k=k, price=prices[k], d=ds[k], p=p_use, pg=pg, pmkt=win["p_mkt"][k],
                                   ask_up=win["asks"][k]["up"][0][0], ask_dn=win["asks"][k]["down"][0][0],
                                   worst=trader.w.book.worst_loss(),
                                   lmax=None if math.isinf(trader.w.l_max) else trader.w.l_max, acts=acts))
            book = trader.w.book
            entries = [a for a in trader.w.log if a["type"] == "ENTREE"]
            hedges = [a for a in trader.w.log if a["type"] == "COUVERTURE"]
            worst = book.worst_loss()
            pnl = trader.settle(win["up"])
            recs.append(dict(i=wi, day=win["start"] // 86400, pnl=pnl, cost=book.cost, entries=len(entries),
                             hedges=len(hedges), worst=worst, up=win["up"], bankroll=trader.bankroll,
                             traded=book.cost > 0))
            if hedges and len(examples) < keep_examples // 2 or entries and len(examples) < keep_examples:
                examples.append(dict(i=wi, ref=ref, up=win["up"], pnl=pnl, final=prices[-1], series=series,
                                     book=dict(up_qty=book.up_qty, up_cost=book.up_cost, down_qty=book.down_qty,
                                               down_cost=book.down_cost)))
        # apprentissage APRES la fenetre (walk-forward)
        if ds is not None:
            model.observe_path(ds)
            model.end_window()
        for a, b in zip(prices, prices[1:]):
            vol.update(math.log(b / a))
    return dict(params=p.__dict__, windows=recs, calib=calib, examples=examples, model=model,
                bankroll_end=trader.bankroll, bankroll_start=bankroll)


# ======================================================================== statistiques
def _mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def boot_day_ci(recs, key="pnl", n_boot=1000, seed=7):
    """IC 95 % de la moyenne par fenetre, en reechantillonnant des JOURS entiers."""
    by = {}
    for r in recs:
        by.setdefault(r["day"], []).append(r[key])
    days = list(by)
    if len(days) < 2:
        return float("nan"), float("nan")
    rng = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        tot = n = 0
        for _ in days:
            v = by[days[rng.randrange(len(days))]]
            tot += sum(v)
            n += len(v)
        vals.append(tot / n)
    vals.sort()
    return vals[int(0.025 * n_boot)], vals[int(0.975 * n_boot)]


def summarize(res, n_boot=1000):
    recs = res["windows"]
    traded = [r for r in recs if r["traded"]]
    pnls = [r["pnl"] for r in recs]
    eq, peak, dd = 0.0, 0.0, 0.0
    curve = []
    for x in pnls:
        eq += x
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
        curve.append(round(eq, 2))
    lo, hi = boot_day_ci(recs, n_boot=n_boot)
    sd = (sum((x - _mean(pnls)) ** 2 for x in pnls) / (len(pnls) - 1)) ** 0.5 if len(pnls) > 2 else float("nan")
    cal = res["calib"]
    ys = [c[3] for c in cal]
    cal_tab = {}
    for name, idx in (("markov", 0), ("gauss", 1), ("marche", 2)):
        ps = [c[idx] for c in cal]
        cal_tab[name] = dict(brier=brier(ps, ys), logloss=log_loss(ps, ys), rel=reliability(ps, ys))
    m = _mean(pnls)
    n_req = ((2.8 * sd / m) ** 2) if m and sd == sd and m != 0 else float("inf")
    return dict(
        windows=len(recs), traded=len(traded), entries=sum(r["entries"] for r in recs),
        hedges=sum(r["hedges"] for r in recs), pnl_total=round(sum(pnls), 2), pnl_mean=m, ci=(lo, hi),
        hit=_mean([1.0 if r["pnl"] > 0 else 0.0 for r in traded]) if traded else float("nan"),
        cost_total=sum(r["cost"] for r in recs), roi=sum(pnls) / max(1e-9, sum(r["cost"] for r in recs)),
        max_dd=dd, sd=sd, worst_window=min(pnls) if pnls else 0.0, n_required=n_req, curve=curve,
        pnl_hist=[r["pnl"] for r in traded], calibration=cal_tab,
        bankroll_start=res["bankroll_start"], bankroll_end=res["bankroll_end"])
