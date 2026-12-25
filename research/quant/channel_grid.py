# -*- coding: utf-8 -*-
"""Grille de canal sans lookahead.

Le canal est calcule uniquement sur des bougies de TF DEJA FERMEES.
L'execution se fait bougie M5 par bougie M5.
Dans une meme bougie, le mouvement adverse est traite AVANT la sortie favorable.
OHLC = bid. Achat au ask = bid + spread. Commission = 0.
"""
from __future__ import annotations

import math

import numpy as np

from .data import Bars, resample
from .indicators import atr, ema


def _linreg_channel(close, period, dev):
    n = len(close)
    mid = np.full(n, np.nan)
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    x = np.arange(period, dtype=np.float64)
    sx = x.sum()
    sxx = (x * x).sum()
    den = period * sxx - sx * sx
    for i in range(period - 1, n):
        y = close[i - period + 1 : i + 1]
        sy = y.sum()
        sxy = (x * y).sum()
        slope = (period * sxy - sx * sy) / den
        intercept = (sy - slope * sx) / period
        fitted = intercept + slope * (period - 1)
        resid = y - (intercept + slope * x)
        sd = math.sqrt(float(np.mean(resid * resid)))
        mid[i] = fitted
        up[i] = fitted + dev * sd
        dn[i] = fitted - dev * sd
    return mid, up, dn


def _donchian(high, low, period):
    n = len(high)
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    mid = np.full(n, np.nan)
    for i in range(period - 1, n):
        up[i] = high[i - period + 1 : i + 1].max()
        dn[i] = low[i - period + 1 : i + 1].min()
        mid[i] = 0.5 * (up[i] + dn[i])
    return mid, up, dn


def _keltner(high, low, close, period, dev):
    mid = ema(close, period)
    a = atr(high, low, close, period)
    return mid, mid + dev * a, mid - dev * a


def channel_on_tf(tf_bars: Bars, kind: str, period: int, dev: float = 2.0):
    if kind == "linreg":
        return _linreg_channel(tf_bars.c, period, dev)
    if kind == "donchian":
        return _donchian(tf_bars.h, tf_bars.l, period)
    if kind == "keltner":
        return _keltner(tf_bars.h, tf_bars.l, tf_bars.c, period, dev)
    raise ValueError(kind)


def map_closed_channel(exec_bars: Bars, tf_bars: Bars, mid, up, dn):
    """Pour chaque bougie d'execution, canal de la derniere TF entierement fermee."""
    n = len(exec_bars)
    m = np.full(n, np.nan)
    u = np.full(n, np.nan)
    d = np.full(n, np.nan)
    j = 0
    last = (-1, np.nan, np.nan, np.nan)
    close_t = tf_bars.t + tf_bars.minutes * 60
    for i, t in enumerate(exec_bars.t):
        while j < len(tf_bars) and close_t[j] <= t:
            last = (j, mid[j], up[j], dn[j])
            j += 1
        m[i], u[i], d[i] = last[1], last[2], last[3]
    return m, u, d


def _lot_schedule(base, mult, layers):
    lots = []
    lot = base
    for _ in range(layers):
        stepped = math.floor(lot / 0.01 + 1e-9) * 0.01
        lots.append(max(0.01, stepped))
        lot *= mult
    return lots


def simulate_grid(
    exec_bars: Bars,
    tf_minutes: int,
    kind: str,
    period: int,
    entry: str,
    exit_mode: str,
    mult: float,
    layers: int,
    spacing_atr: float,
    start_equity: float,
    base_lot: float = 0.01,
    basket_stop_frac: float = 0.50,
    value_per_price: float = 1.0,
    swap_long: float = 0.0,
    swap_short: float = 0.0,
    regime: np.ndarray | None = None,
    regime_gate: bool = False,
    step_mult: float = 1.0,
    spacing_dollar: float = 0.0,
):
    tf = resample(exec_bars, tf_minutes)
    mid_tf, up_tf, dn_tf = channel_on_tf(tf, kind, period, 2.0)
    mid, up, dn = map_closed_channel(exec_bars, tf, mid_tf, up_tf, dn_tf)
    a_tf = atr(tf.h, tf.l, tf.c, 14)
    # ATR de la derniere TF fermee
    atr_e = np.full(len(exec_bars), np.nan)
    j = 0
    last_a = np.nan
    close_t = tf.t + tf.minutes * 60
    for i, t in enumerate(exec_bars.t):
        while j < len(tf) and close_t[j] <= t:
            last_a = a_tf[j]
            j += 1
        atr_e[i] = last_a

    lots_sched = _lot_schedule(base_lot, mult, layers)
    equity = start_equity
    peak = start_equity
    max_dd = 0.0
    baskets = []
    side = 0
    entries = []  # (price, lot)
    last_entry = 0.0
    t_open = 0
    ruined = False

    def basket_pnl(bid, spread):
        pnl = 0.0
        for px, lot in entries:
            if side > 0:
                pnl += (bid - px) * lot * value_per_price
            else:
                pnl += (px - (bid + spread)) * lot * value_per_price
        return pnl

    def close_basket(i, bid, spread, reason):
        nonlocal equity, peak, max_dd, side, entries, ruined
        pnl = basket_pnl(bid, spread)
        # swap approx : une nuit si la sortie change de jour
        nights = max(0, int(exec_bars.t[i] // 86400 - t_open // 86400))
        lots = sum(l for _, l in entries)
        pnl += nights * (swap_long if side > 0 else swap_short) * lots
        equity += pnl
        peak = max(peak, equity)
        max_dd = max(max_dd, (peak - equity) / peak if peak > 0 else 0)
        baskets.append({
            "t_in": t_open,
            "t_out": int(exec_bars.t[i]),
            "side": side,
            "layers": len(entries),
            "pnl": pnl,
            "equity": equity,
            "reason": reason,
        })
        side = 0
        entries = []
        if equity <= start_equity * (1.0 - basket_stop_frac) or equity <= 0:
            ruined = True

    n = len(exec_bars)
    for i in range(n):
        if ruined:
            break
        if not np.isfinite(mid[i]) or not np.isfinite(atr_e[i]) or atr_e[i] <= 0:
            continue
        bid_o = float(exec_bars.o[i])
        bid_h = float(exec_bars.h[i])
        bid_l = float(exec_bars.l[i])
        sp = float(exec_bars.spread[i])
        if spacing_dollar > 0:
            base_spacing = spacing_dollar
        else:
            base_spacing = spacing_atr * float(atr_e[i])
        # ecart du prochain renfort : constant si step_mult=1, sinon il grandit a chaque couche
        layer_ix = max(0, len(entries) - 1)
        spacing = max(base_spacing * (step_mult ** layer_ix), 2.0 * sp)

        if side != 0:
            # 1. adverse d'abord
            if len(entries) < layers:
                if side > 0 and bid_l <= last_entry - spacing:
                    fill = (last_entry - spacing) + sp
                    entries.append((fill, lots_sched[len(entries)]))
                    last_entry = last_entry - spacing
                elif side < 0 and bid_h >= last_entry + spacing:
                    fill = last_entry + spacing
                    entries.append((fill, lots_sched[len(entries)]))
                    last_entry = last_entry + spacing
            # stop panier au pire prix de la bougie
            worst = bid_l if side > 0 else bid_h
            if equity + basket_pnl(worst, sp) <= start_equity * (1.0 - basket_stop_frac):
                close_basket(i, worst, sp, "basket_stop")
                continue
            # 2. sortie favorable ensuite
            target = mid[i]
            if exit_mode == "opposite":
                target = up[i] if side > 0 else dn[i]
            elif exit_mode == "atr":
                target = entries[0][0] + side * float(atr_e[i])
            hit = (side > 0 and bid_h >= target) or (side < 0 and bid_l <= target)
            if hit:
                close_basket(i, target, sp, "target")
                continue
            # time stop : 48 bougies de la TF
            if exec_bars.t[i] - t_open >= 48 * tf_minutes * 60:
                close_basket(i, bid_o, sp, "time")
                continue
        else:
            # entree : touche de bande, canal deja ferme
            # touch peut se juger sur la bougie en cours : le prix a traverse la bande.
            # reclaim et cassure attendent la cloture : le signal vient de la bougie i-1,
            # l'entree se fait a l'ouverture de la bougie i.
            side_new = 0
            if entry == "touch":
                long_touch = bid_l <= dn[i]
                short_touch = bid_h >= up[i]
                if long_touch and short_touch:
                    continue
                if long_touch:
                    side_new = 1
                elif short_touch:
                    side_new = -1
            elif i > 0 and np.isfinite(dn[i - 1]) and np.isfinite(up[i - 1]):
                prev_l = float(exec_bars.l[i - 1])
                prev_h = float(exec_bars.h[i - 1])
                prev_c = float(exec_bars.c[i - 1])
                if entry == "reclaim":
                    if prev_l <= dn[i - 1] and prev_c > dn[i - 1] and not (prev_h >= up[i - 1]):
                        side_new = 1
                    elif prev_h >= up[i - 1] and prev_c < up[i - 1] and not (prev_l <= dn[i - 1]):
                        side_new = -1
                elif entry == "breakout":
                    if prev_c > up[i - 1]:
                        side_new = 1
                    elif prev_c < dn[i - 1]:
                        side_new = -1
            if side_new == 0:
                continue
            if regime_gate and regime is not None:
                rg = int(regime[i])
                if side_new > 0 and rg < 0:
                    continue
                if side_new < 0 and rg > 0:
                    continue
            side = side_new
            if entry in ("breakout", "reclaim"):
                # signal connu a la cloture precedente : fill a l'ouverture suivante
                raw = bid_o
                fill = raw + sp if side > 0 else raw
            else:
                # retour : achat sur la bande basse, vente sur la bande haute
                if side > 0:
                    raw = dn[i] if bid_o > dn[i] else bid_o
                    fill = raw + sp
                else:
                    raw = up[i] if bid_o < up[i] else bid_o
                    fill = raw
            entries = [(fill, lots_sched[0])]
            last_entry = raw
            t_open = int(exec_bars.t[i])

    if side != 0 and not ruined:
        close_basket(n - 1, float(exec_bars.c[-1]), float(exec_bars.spread[-1]), "eod")

    wins = sum(b["pnl"] for b in baskets if b["pnl"] > 0)
    loss = -sum(b["pnl"] for b in baskets if b["pnl"] < 0)
    return {
        "baskets": baskets,
        "n": len(baskets),
        "net": equity - start_equity,
        "end": equity,
        "pf": (wins / loss) if loss > 0 else (99.0 if wins > 0 else 0.0),
        "max_dd_pct": 100.0 * max_dd,
        "ruined": ruined or equity <= start_equity * (1.0 - basket_stop_frac),
        "min_equity": min([start_equity] + [b["equity"] for b in baskets]),
    }


def harvest_cycles(baskets, start, target_mult=1.5, ruin_frac=0.50):
    """Cycles sequentiels non chevauchants sur le chemin reel des paniers."""
    if not baskets:
        return {"cycles": 0, "wins": 0, "ruins": 0, "ev": 0.0, "p_win": 0.0, "p_ruin": 0.0}
    eq = start
    wins = ruins = cycles = 0
    profits = []
    cycle_start_t = baskets[0]["t_in"]
    days_win = []
    days_ruin = []
    for b in baskets:
        # rejoue le pnl du panier a l'echelle du lot deja dans le pnl :
        # les paniers ont ete simules sur un compte unique. Pour les cycles,
        # on repart de `start` et on additionne les pnl jusqu'a cible ou ruine.
        eq += b["pnl"]
        if eq >= start * target_mult:
            wins += 1
            cycles += 1
            profits.append(eq - start)
            days_win.append((b["t_out"] - cycle_start_t) / 86400.0)
            eq = start
            cycle_start_t = b["t_out"]
        elif eq <= start * (1.0 - ruin_frac) or eq <= 0:
            ruins += 1
            cycles += 1
            profits.append(eq - start)
            days_ruin.append((b["t_out"] - cycle_start_t) / 86400.0)
            eq = start
            cycle_start_t = b["t_out"]
    # esperance : cycles incomplets ignores dans p, mais comptes a part
    decided = wins + ruins
    p_win = wins / decided if decided else 0.0
    p_ruin = ruins / decided if decided else 0.0
    ev = float(np.mean(profits)) if profits else 0.0
    return {
        "cycles": cycles,
        "wins": wins,
        "ruins": ruins,
        "open_end": 1 if eq != start else 0,
        "p_win": p_win,
        "p_ruin": p_ruin,
        "ev": ev,
        "median_days_win": float(np.median(days_win)) if days_win else None,
        "median_days_ruin": float(np.median(days_ruin)) if days_ruin else None,
    }
