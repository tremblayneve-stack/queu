# -*- coding: utf-8 -*-
"""Simulateur de CANAL_SCALP_GRID_V2, sans lookahead.

Canal linreg, dev 2,0, ecart-type de population, ATR 14, sur bougies de TF
DEJA FERMEES. L'EA live inclut la bougie en cours : ici elle est exclue.

Touches lues sur le bid, comme l'EA (InpTolEcart=false, InpTolAtr=0,15) :
vente si bid >= haut - tol, achat si bid <= bas + tol. Achat execute au ask.
Un seul sens a la fois. Au plus un ajout par bougie de la TF du canal.
Lots arithmetiques 0,01 puis +0,01, plafond 6 positions.
Partiel : FermerFraction, pas 0,01, positions les plus recentes d'abord.
Runner : SL a un quart de la largeur du canal, cote favorable de l'entree
moyenne (InpSLmiChemin). Dans une meme bougie, l'adverse passe avant la cible.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone

import numpy as np

from .channel_grid import map_closed_channel
from .data import Bars, resample
from .indicators import atr

SWAP_LONG = -34.9718
SWAP_SHORT = 0.0


def linreg_pop(close, period, dev):
    n = len(close)
    mid = np.full(n, np.nan)
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    x = np.arange(period, dtype=np.float64)
    sx = float(x.sum())
    sxx = float((x * x).sum())
    den = period * sxx - sx * sx
    for i in range(period - 1, n):
        y = close[i - period + 1 : i + 1]
        sy = float(y.sum())
        sxy = float((x * y).sum())
        slope = (period * sxy - sx * sy) / den
        intercept = (sy - slope * sx) / period
        fitted = intercept + slope * (period - 1)
        resid = y - (intercept + slope * x)
        sd = float(np.sqrt(np.mean(resid * resid)))
        mid[i] = fitted
        up[i] = fitted + dev * sd
        dn[i] = fitted - dev * sd
    return mid, up, dn


def prepare_channel(exec_bars: Bars, tf_min: int, period: int):
    tf = exec_bars if tf_min == exec_bars.minutes else resample(exec_bars, tf_min)
    mid_tf, up_tf, dn_tf = linreg_pop(tf.c, period, 2.0)
    atr_tf = atr(tf.h, tf.l, tf.c, 14)
    mid, up, dn = map_closed_channel(exec_bars, tf, mid_tf, up_tf, dn_tf)
    atr_e = np.full(len(exec_bars), np.nan)
    j = 0
    last_a = np.nan
    close_t = tf.t + tf.minutes * 60
    for i, t in enumerate(exec_bars.t):
        while j < len(tf) and close_t[j] <= t:
            last_a = atr_tf[j]
            j += 1
        atr_e[i] = last_a
    return mid, up, dn, atr_e


def _fmt(ts):
    return datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y-%m-%d %H:%M")


def _nights_swap(t0, t1, side, lots):
    if t1 <= t0 or lots <= 0:
        return 0.0
    rate = SWAP_LONG if side > 0 else SWAP_SHORT
    if rate == 0.0:
        return 0.0
    d0 = int(t0 // 86400)
    d1 = int(t1 // 86400)
    charge = 0.0
    for d in range(d0, d1):
        # nuit du jour d vers d+1 ; vendredi serveur = triple
        wd = datetime.fromtimestamp(d * 86400, timezone.utc).weekday()
        mult = 3.0 if wd == 4 else 1.0
        charge += rate * lots * mult
    return charge


def _close_volume(entries, target_vol):
    """Ferme target_vol, positions recentes d'abord, pas 0,01. Rend (closes, reste)."""
    step = 0.01
    remain = [list(e) for e in entries]
    closed = []
    faits = 0.0
    for idx in range(len(remain) - 1, -1, -1):
        if faits >= target_vol - step / 2.0:
            break
        px, lot = remain[idx]
        reste = target_vol - faits
        if lot <= reste + step / 2.0:
            closed.append((px, lot))
            faits += lot
            remain[idx] = None
        else:
            part = math.floor(reste / step + 1e-9) * step
            if part >= 0.01 and part < lot - 1e-12:
                closed.append((px, part))
                remain[idx][1] = round(lot - part, 2)
                faits += part
    remain = [(e[0], e[1]) for e in remain if e is not None]
    return closed, remain


def _lot_for(cfg, k):
    mode = cfg.get("lots", "arith")
    if mode == "flat":
        return 0.01
    if mode == "x3":
        return round(0.01 * (3 ** k), 2)
    return round(0.01 * (k + 1), 2)


def simulate_csg(exec_bars: Bars, cfg: dict, channel, start=500.0, ruin=250.0, regime=None, half_level=None):
    mid, up, dn, atr_e = channel
    tf_min = int(cfg["tf"])
    equity = float(start)
    peak_c = equity
    peak_c_t = int(exec_bars.t[0])
    peak_m = equity
    peak_m_t = int(exec_bars.t[0])
    min_eq = equity
    baskets = []
    side = 0
    entries = []
    last_ref = 0.0
    partial = False
    runner_sl = None
    t_open = 0
    last_bucket = None
    ruined = False
    ruin_t = None
    basket_pnl = 0.0
    prev_close = None
    half = None
    leverage = float(cfg.get("leverage") or 0.0)
    stopout = float(cfg.get("stopout") or 0.0)
    max_layers = int(cfg.get("max_layers") or 6)

    def margin_used(price):
        if leverage <= 0.0:
            return 0.0
        return vol() * float(price) / leverage

    def snapshot_half(i):
        nonlocal half
        if half_level is None or half is not None:
            return
        half = {
            "n_baskets": len(baskets),
            "peak_equity_closed": peak_c,
            "peak_closed_date": _fmt(peak_c_t),
            "peak_equity_mtm": peak_m,
            "peak_mtm_date": _fmt(peak_m_t),
            "min_equity": min_eq,
            "equity": equity,
            "date": _fmt(int(exec_bars.t[i])),
        }

    def vol():
        return sum(l for _, l in entries)

    def avg():
        v = vol()
        return 0.0 if v <= 0 else sum(px * l for px, l in entries) / v

    def net_at(bid, sp):
        p = 0.0
        for px, lot in entries:
            p += ((bid - px) if side > 0 else (px - (bid + sp))) * lot
        return p

    def mark_mtm(i, bid, sp):
        nonlocal peak_m, peak_m_t, min_eq
        mtm = equity + (net_at(bid, sp) if entries else 0.0)
        if mtm > peak_m:
            peak_m = mtm
            peak_m_t = int(exec_bars.t[i])
        if mtm < min_eq:
            min_eq = mtm
        if half_level is not None and mtm <= half_level:
            snapshot_half(i)

    def realize(i, bid, sp, fraction, reason):
        nonlocal equity, peak_c, peak_c_t, min_eq, side, entries
        nonlocal partial, runner_sl, ruined, ruin_t, basket_pnl, last_ref
        if not entries:
            return
        target = vol() if fraction >= 0.999 else vol() * fraction
        closed, remain = _close_volume(entries, target)
        if not closed:
            return
        pnl = 0.0
        lots_c = 0.0
        for px, lot in closed:
            pnl += ((bid - px) if side > 0 else (px - (bid + sp))) * lot
            lots_c += lot
        pnl += _nights_swap(t_open, int(exec_bars.t[i]), side, lots_c)
        equity += pnl
        basket_pnl += pnl
        entries = remain
        if equity > peak_c:
            peak_c = equity
            peak_c_t = int(exec_bars.t[i])
        if equity < min_eq:
            min_eq = equity
        if not entries:
            baskets.append({
                "t_in": t_open,
                "t_out": int(exec_bars.t[i]),
                "pnl": basket_pnl,
                "equity": equity,
                "reason": reason,
                "side": side,
            })
            basket_pnl = 0.0
            side = 0
            partial = False
            runner_sl = None
            last_ref = 0.0
        if half_level is not None and equity <= half_level:
            snapshot_half(i)
        if equity <= ruin:
            ruined = True
            ruin_t = int(exec_bars.t[i])

    n = len(exec_bars)
    for i in range(n):
        if ruined:
            break
        if not np.isfinite(mid[i]) or not np.isfinite(atr_e[i]) or atr_e[i] <= 0:
            prev_close = float(exec_bars.c[i])
            continue
        bid_o = float(exec_bars.o[i])
        bid_h = float(exec_bars.h[i])
        bid_l = float(exec_bars.l[i])
        bid_c = float(exec_bars.c[i])
        sp = float(exec_bars.spread[i])
        tol = 0.15 * float(atr_e[i])
        if cfg["spacing_mode"] == "atr":
            gap = float(cfg["spacing"]) * float(atr_e[i])
        else:
            gap = float(cfg["spacing"]) / 100.0 * bid_o
        bucket = int(exec_bars.t[i] // (tf_min * 60))
        width = float(up[i] - dn[i])

        if side != 0:
            # 1. adverse : ajout, puis stop runner, puis ruine
            if len(entries) < max_layers and bucket != last_bucket:
                add_fill = None
                add_ref = None
                trig = cfg["trigger"]
                if side > 0:
                    if trig == "direct":
                        level_ask = last_ref - gap
                        if bid_l + sp <= level_ask:
                            add_fill = bid_o + sp if bid_o + sp <= level_ask else level_ask
                            add_ref = add_fill
                    elif trig == "touch":
                        level = float(dn[i]) + tol
                        spaced = (last_ref - (bid_l + sp)) >= gap
                        if spaced and bid_l <= level:
                            raw = bid_o if bid_o <= level else level
                            add_fill = raw + sp
                            add_ref = add_fill
                    elif trig == "close" and prev_close is not None:
                        if prev_close <= last_ref - gap:
                            add_fill = bid_o + sp
                            add_ref = add_fill
                else:
                    if trig == "direct":
                        level_bid = last_ref + gap
                        if bid_h >= level_bid:
                            add_fill = bid_o if bid_o >= level_bid else level_bid
                            add_ref = add_fill
                    elif trig == "touch":
                        level = float(up[i]) - tol
                        spaced = (bid_h - last_ref) >= gap
                        if spaced and bid_h >= level:
                            add_fill = bid_o if bid_o >= level else level
                            add_ref = add_fill
                    elif trig == "close" and prev_close is not None:
                        if prev_close >= last_ref + gap:
                            add_fill = bid_o
                            add_ref = add_fill
                if add_fill is not None:
                    k = len(entries)
                    lot = _lot_for(cfg, k)
                    trial_margin = (vol() + lot) * ((bid_l + sp) if side > 0 else bid_h) / leverage if leverage > 0 else 0.0
                    if leverage > 0 and trial_margin > equity:
                        lot = 0.0
                    if lot > 0:
                        entries.append((add_fill, lot))
                        last_ref = add_ref
                        last_bucket = bucket
                        partial = False
                        runner_sl = None
            if partial and runner_sl is not None:
                if side > 0 and bid_l <= runner_sl:
                    px = bid_o if bid_o <= runner_sl else runner_sl
                    realize(i, px, sp, 1.0, "runner_sl")
                elif side < 0 and bid_h + sp >= runner_sl:
                    # rachat au ask ; le niveau SL est un prix de sortie ask
                    px_bid = (bid_o if bid_o + sp >= runner_sl else runner_sl - sp)
                    realize(i, px_bid, sp, 1.0, "runner_sl")

            if side != 0:
                worst_bid = bid_l if side > 0 else bid_h
                mark_mtm(i, bid_h if side > 0 else bid_l, sp)
                mtm_worst = equity + net_at(worst_bid, sp)
                if half_level is not None and mtm_worst <= half_level:
                    snapshot_half(i)
                marg = margin_used((worst_bid + sp) if side > 0 else worst_bid)
                if stopout > 0 and marg > 0 and mtm_worst / marg <= stopout:
                    realize(i, worst_bid, sp, 1.0, "stopout")
                    prev_close = bid_c
                    continue
                if mtm_worst <= ruin:
                    realize(i, worst_bid, sp, 1.0, "ruin")
                    prev_close = bid_c
                    continue
                sl_usd = float(cfg.get("basket_sl_usd") or 0.0)
                if sl_usd > 0 and net_at(worst_bid, sp) <= -sl_usd:
                    realize(i, worst_bid, sp, 1.0, "basket_sl")
                    prev_close = bid_c
                    continue

            # 2. favorable
            if side != 0:
                exit_mode = cfg["exit"]
                if side > 0:
                    med_hit = bid_h >= mid[i]
                    opp_hit = bid_h >= up[i] - tol
                    med_px = bid_o if bid_o >= mid[i] else float(mid[i])
                    opp_px = bid_o if bid_o >= up[i] - tol else float(up[i] - tol)
                else:
                    med_hit = bid_l <= mid[i]
                    opp_hit = bid_l <= dn[i] + tol
                    med_px = bid_o if bid_o <= mid[i] else float(mid[i])
                    opp_px = bid_o if bid_o <= dn[i] + tol else float(dn[i] + tol)

                if exit_mode == "median_100" and med_hit:
                    realize(i, med_px, sp, 1.0, "median")
                elif exit_mode == "opposite" and opp_hit:
                    realize(i, opp_px, sp, 1.0, "opposite")
                elif exit_mode.startswith("cible_"):
                    cible = float(exit_mode.split("_")[1]) * (vol() / 0.01)
                    # prix bid qui atteint la cible
                    v = vol()
                    if v > 0:
                        if side > 0:
                            need = avg() + cible / v
                            hit = bid_h >= need
                            px = bid_o if bid_o >= need else need
                        else:
                            need = avg() - cible / v - sp
                            hit = bid_l <= need
                            px = bid_o if bid_o <= need else need
                        if hit:
                            realize(i, px, sp, 1.0, "cible")
                elif exit_mode == "median_80_be":
                    if (not partial) and med_hit:
                        realize(i, med_px, sp, 0.80, "median80")
                        if side != 0:
                            partial = True
                            moy = avg()
                            runner_sl = moy + width / 4.0 if side > 0 else moy - width / 4.0
                    elif partial and opp_hit and side != 0:
                        realize(i, opp_px, sp, 1.0, "runner")
        else:
            if bucket == last_bucket:
                prev_close = bid_c
                continue
            buy_level = float(dn[i]) + tol
            sell_level = float(up[i]) - tol
            buy = bid_l <= buy_level
            sell = bid_h >= sell_level
            if buy and sell:
                prev_close = bid_c
                continue
            side_new = 1 if buy else (-1 if sell else 0)
            if side_new == 0:
                prev_close = bid_c
                continue
            if cfg.get("regime_gate") and regime is not None:
                rg = int(regime[i])
                if side_new > 0 and rg < 0:
                    prev_close = bid_c
                    continue
                if side_new < 0 and rg > 0:
                    prev_close = bid_c
                    continue
            side = side_new
            if leverage > 0:
                px_m = (bid_l + sp) if side > 0 else bid_h
                if (0.01 * px_m / leverage) > equity:
                    side = 0
                    prev_close = bid_c
                    continue
            if side > 0:
                raw = bid_o if bid_o <= buy_level else buy_level
                fill = raw + sp
                last_ref = fill
            else:
                raw = bid_o if bid_o >= sell_level else sell_level
                fill = raw
                last_ref = raw
            entries = [(fill, 0.01)]
            t_open = int(exec_bars.t[i])
            last_bucket = bucket
            partial = False
            runner_sl = None
            mark_mtm(i, bid_h if side > 0 else bid_l, sp)
            worst_bid = bid_l if side > 0 else bid_h
            if equity + net_at(worst_bid, sp) <= ruin:
                realize(i, worst_bid, sp, 1.0, "ruin")
            elif side != 0:
                # la sortie peut arriver plus tard dans la meme bougie
                exit_mode = cfg["exit"]
                if side > 0:
                    med_hit = bid_h >= mid[i]
                    opp_hit = bid_h >= up[i] - tol
                    med_px = bid_o if bid_o >= mid[i] else float(mid[i])
                    opp_px = bid_o if bid_o >= up[i] - tol else float(up[i] - tol)
                else:
                    med_hit = bid_l <= mid[i]
                    opp_hit = bid_l <= dn[i] + tol
                    med_px = bid_o if bid_o <= mid[i] else float(mid[i])
                    opp_px = bid_o if bid_o <= dn[i] + tol else float(dn[i] + tol)
                if exit_mode == "median_100" and med_hit:
                    realize(i, med_px, sp, 1.0, "median")
                elif exit_mode == "opposite" and opp_hit:
                    realize(i, opp_px, sp, 1.0, "opposite")
                elif exit_mode.startswith("cible_"):
                    cible = float(exit_mode.split("_")[1]) * (vol() / 0.01)
                    v = vol()
                    if v > 0:
                        if side > 0:
                            need = avg() + cible / v
                            hit = bid_h >= need
                            px = bid_o if bid_o >= need else need
                        else:
                            need = avg() - cible / v - sp
                            hit = bid_l <= need
                            px = bid_o if bid_o <= need else need
                        if hit:
                            realize(i, px, sp, 1.0, "cible")
                elif exit_mode == "median_80_be" and med_hit:
                    realize(i, med_px, sp, 0.80, "median80")
                    if side != 0:
                        partial = True
                        moy = avg()
                        runner_sl = moy + width / 4.0 if side > 0 else moy - width / 4.0
                        if opp_hit:
                            realize(i, opp_px, sp, 1.0, "runner")

        prev_close = bid_c

    if side != 0 and not ruined:
        realize(n - 1, float(exec_bars.c[-1]), float(exec_bars.spread[-1]), 1.0, "eod")

    wins = sum(1 for b in baskets if b["pnl"] > 0)
    losses = sum(1 for b in baskets if b["pnl"] <= 0)
    gp = sum(b["pnl"] for b in baskets if b["pnl"] > 0)
    gl = -sum(b["pnl"] for b in baskets if b["pnl"] <= 0)
    return {
        "n": len(baskets),
        "wins": wins,
        "losses": losses,
        "winrate_pct": (100.0 * wins / len(baskets)) if baskets else 0.0,
        "peak_equity_closed": peak_c,
        "peak_closed_date": _fmt(peak_c_t),
        "peak_equity_mtm": peak_m,
        "peak_mtm_date": _fmt(peak_m_t),
        "min_equity": min_eq,
        "final_equity": equity,
        "pf": (gp / gl) if gl > 0 else (99.0 if gp > 0 else 0.0),
        "net": equity - start,
        "ruined": ruined,
        "ruin_date": _fmt(ruin_t) if ruin_t else None,
        "half": half,
        "baskets": baskets,
    }


def harvest(baskets, start=500.0, target=750.0, ruin=250.0):
    eq = start
    wins = ruins = 0
    profits = []
    for b in baskets:
        eq += b["pnl"]
        if eq >= target:
            wins += 1
            profits.append(eq - start)
            eq = start
        elif eq <= ruin:
            ruins += 1
            profits.append(eq - start)
            eq = start
    decided = wins + ruins
    return {
        "cycles": decided,
        "p_win": (wins / decided) if decided else 0.0,
        "p_ruin": (ruins / decided) if decided else 0.0,
        "ev": float(np.mean(profits)) if profits else 0.0,
        "wins": wins,
        "ruins": ruins,
        "open_equity": eq,
    }
