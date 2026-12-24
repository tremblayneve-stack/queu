#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recalibrage Jeremy : 1 000 $ demo, lot min 0,01, prop NAS, recolte BTC 500 $.

    python3 tools/calibrate_jeremy.py
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "tools"))

from research.quant.data import fichiers_2024_attendus, load_btc_m5, load_nas_m5, year_bounds
from research.quant.engine import CostModel, RiskModel, run_backtest
from research.quant.regime import daily_regime, regime_on_bars
from research.quant import strategies as S

OUT = os.path.join(RACINE, "docs", "resultats", "calib_jeremy_20261224.json")

BTC_COST = CostModel(slip=2.0, swap_long=-34.9718, swap_short=0.0, value_per_price=1.0)
NAS_COST = CostModel(slip=0.30, swap_long=-5.7591, swap_short=1.1322, value_per_price=1.0)


def replay(bars, sigs, cost, risk_pct):
    # risque large : le redimensionnement au lot se fait ensuite, trade par trade
    risk = RiskModel(equity0=10000, risk_pct=risk_pct, max_daily_loss_pct=0, max_dd_pct=0,
                     dd_throttle_start=99, dd_throttle_full=100)
    trades = run_backtest(bars, sigs, cost, risk, None)
    # rattacher la distance de stop via le signal le plus proche
    by_t = {int(s["t_close"]): s for s in sigs}
    out = []
    for tr in trades:
        sig = by_t.get(int(tr["t_in"]))
        if sig is None:
            # entree a l'ouverture = t_close du signal
            sig = by_t.get(int(tr["t_in"]))
        stop = abs(float(tr["entry"]) - float(sig["sl"])) if sig else abs(tr["entry"] - tr["exit"])
        if stop <= 0:
            continue
        price_pnl_per_lot = tr["pnl"] / tr["lots"] if tr["lots"] else 0.0
        out.append({
            "t_in": tr["t_in"], "t_out": tr["t_out"], "side": tr["side"],
            "stop": stop, "pnl_per_lot": price_pnl_per_lot, "r": tr["r"],
            "month": tr["month"], "year": tr["year"],
        })
    return out


def lots_for(equity, risk_pct, stop, value=1.0, step=0.01, vmin=0.01):
    budget = equity * risk_pct / 100.0
    loss_per_lot = stop * value
    if loss_per_lot <= 0:
        return 0.0, 0.0
    raw = budget / loss_per_lot
    lots = math.floor(raw / step + 1e-12) * step
    if lots < vmin:
        return 0.0, vmin * loss_per_lot  # refuse ; le second chiffre est le risque force si on prenait vmin
    return lots, lots * loss_per_lot


def simulate(trades, start, risk_pct, daily_lim=None, total_lim=None, target=None, ruin_frac=None):
    eq = start
    peak = start
    day = None
    day_start = start
    max_dd = 0.0
    worst_day = 0.0
    taken = skipped = 0
    forced_risk = []
    curve_month = {}
    for tr in trades:
        d = tr["t_in"] // 86400
        if d != day:
            if day is not None:
                worst_day = min(worst_day, (eq - day_start) / day_start)
            day = d
            day_start = eq
        if daily_lim is not None and (day_start - eq) / day_start >= daily_lim:
            continue
        if total_lim is not None and (peak - eq) / peak >= total_lim:
            break
        lots, risk_usd = lots_for(eq, risk_pct, tr["stop"])
        min_risk = 0.01 * tr["stop"]
        forced_risk.append(100.0 * min_risk / eq)
        if lots <= 0:
            skipped += 1
            continue
        pnl = lots * tr["pnl_per_lot"]
        eq += pnl
        taken += 1
        peak = max(peak, eq)
        max_dd = max(max_dd, (peak - eq) / peak if peak else 0)
        curve_month[tr["month"]] = curve_month.get(tr["month"], 0.0) + pnl
        if target is not None and eq >= start * target:
            break
        if ruin_frac is not None and eq <= start * ruin_frac:
            break
    months = list(curve_month.values())
    return {
        "end": eq,
        "ret_pct": 100.0 * (eq / start - 1.0),
        "max_dd_pct": 100.0 * max_dd,
        "worst_day_pct": 100.0 * worst_day,
        "trades": taken,
        "skipped_minlot": skipped,
        "minlot_risk_pct_p50": float(np.median(forced_risk)) if forced_risk else 0.0,
        "minlot_risk_pct_p90": float(np.quantile(forced_risk, 0.9)) if forced_risk else 0.0,
        "months_pos": int(sum(v > 0 for v in months)),
        "months": len(months),
    }


def harvest_mc(trades, start, risk_pct, target=1.5, ruin_frac=0.5, n=5000, seed=11, max_trades=400):
    if len(trades) < 20:
        return {"n": 0}
    rng = random.Random(seed)
    hits = ruins = 0
    profits = []
    days = []
    ntr = []
    for _ in range(n):
        eq = start
        hit = ruin = False
        t0 = trades[rng.randrange(len(trades))]["t_in"]
        used = 0
        last_t = t0
        for _k in range(max_trades):
            tr = trades[rng.randrange(len(trades))]
            lots, _ = lots_for(eq, risk_pct, tr["stop"])
            if lots <= 0:
                # lot minimum refuse : on saute, le cycle continue
                continue
            eq += lots * tr["pnl_per_lot"]
            used += 1
            last_t = tr["t_out"]
            if eq >= start * target:
                hit = True
                break
            if eq <= start * ruin_frac:
                ruin = True
                break
        hits += int(hit)
        ruins += int(ruin)
        profits.append((eq - start) if hit else ((eq - start) if ruin else 0.0))
        if hit:
            days.append(max(0.0, (last_t - t0) / 86400.0))
            ntr.append(used)
    return {
        "n": n,
        "risk_pct": risk_pct,
        "ruin_frac": ruin_frac,
        "p_hit": hits / n,
        "p_ruin": ruins / n,
        "p_neither": 1.0 - hits / n - ruins / n,
        "ev_per_cycle": float(np.mean(profits)),
        "median_days_if_hit": float(np.median(days)) if days else None,
        "median_trades_if_hit": float(np.median(ntr)) if ntr else None,
    }


def challenge_mc(trades, start, risk_pct, target, daily=0.05, total=0.10, n=3000, seed=3, horizon=250):
    rng = random.Random(seed)
    ok = fail = 0
    for _ in range(n):
        # fenetre glissante aleatoire de trades consecutifs
        if len(trades) <= horizon:
            window = trades
        else:
            i = rng.randrange(0, len(trades) - horizon)
            window = trades[i:i + horizon]
        sim = simulate(window, start, risk_pct, daily_lim=daily, total_lim=total, target=target, ruin_frac=1.0 - total)
        if sim["end"] >= start * target and sim["max_dd_pct"] < 100 * total:
            ok += 1
        elif sim["max_dd_pct"] >= 100 * total or sim["worst_day_pct"] <= -100 * daily:
            fail += 1
    return {"n": n, "p_pass": ok / n, "p_fail_dd": fail / n, "target": target, "risk_pct": risk_pct}


def vmc_trades():
    import banc_vmc as bv
    m1 = bv._donnees()
    cfg = {"nom": "5/15/30 lrc200", "tfs": (5, 15, 30), "lrc": 200}
    cell = {"entree": "direct", "sens": "suivre", "sortie": "X1"}
    T = bv.simule(m1, cfg, cell)
    out = []
    for x in T:
        # gain est en prix pour 1 lot BTC ; dsl = distance de stop
        out.append({
            "t_in": x["t"], "t_out": x["t"], "side": x["sens"],
            "stop": float(x["dsl"]), "pnl_per_lot": float(x["gain"]),
            "r": float(x["r"]), "month": "", "year": 2025 if x["t"] < 1767225600 else 2026,
        })
    return out


def filter_regime(trades, bars, reg, want=None, vol_min=None, atr_series=None):
    # regime a l'entree
    idx = {int(t): i for i, t in enumerate(bars.t)}
    out = []
    for tr in trades:
        i = idx.get(int(tr["t_in"]))
        if i is None:
            # chercher la barre
            i = int(np.searchsorted(bars.t, tr["t_in"]))
            if i >= len(bars):
                continue
        if want is not None and int(reg[i]) != want:
            continue
        out.append(tr)
    return out


def main():
    print("2024 files", fichiers_2024_attendus(), flush=True)
    btc = load_btc_m5()
    nas = load_nas_m5()
    d1, reg_d = daily_regime(btc)
    reg = regime_on_bars(btc, d1, reg_d)

    print("replay elan/replis...", flush=True)
    elan_btc = replay(btc, S.baseline_elan_btc(btc), BTC_COST, 0.5)
    elan_nas = replay(nas, S.baseline_elan_nas(nas), NAS_COST, 0.5)
    replis = replay(nas, S.baseline_replis_nas(nas), NAS_COST, 0.5)
    print("replay vmc M1...", flush=True)
    try:
        vmc = vmc_trades()
    except Exception as e:
        print("vmc failed", e)
        vmc = []
    print("n", len(elan_btc), len(elan_nas), len(replis), len(vmc), flush=True)

    report = {"lot_note": "BTC et NAS : 0,01 lot minimum, pas 0,01. BTC 1 lot = 1 BTC suppose. NAS 1 lot = 1 $/point.",
              "books": {}, "harvest": {}, "prop": {}, "filters": {}}

    for name, trades, start in (
        ("ElanBTC", elan_btc, 1000.0),
        ("ElanNAS", elan_nas, 1000.0),
        ("ReplisNAS", replis, 1000.0),
        ("VmcCassure", vmc, 1000.0),
    ):
        report["books"][name] = {}
        for rk in (0.25, 0.50, 0.75, 1.00):
            report["books"][name][str(rk)] = simulate(trades, start, rk)
            print(name, rk, report["books"][name][str(rk)], flush=True)

    # filtres Elan BTC pour la recolte
    variants = {
        "elan_all": elan_btc,
        "elan_sans_haussier": filter_regime(elan_btc, btc, reg, want=None),
    }
    # sans haussier : rebuild
    idx = {int(t): i for i, t in enumerate(btc.t)}
    sans_bull, range_only, bear_only = [], [], []
    for tr in elan_btc:
        i = int(np.searchsorted(btc.t, tr["t_in"]))
        i = min(i, len(reg) - 1)
        if int(reg[i]) != 1:
            sans_bull.append(tr)
        if int(reg[i]) == 0:
            range_only.append(tr)
        if int(reg[i]) == -1:
            bear_only.append(tr)
    variants = {"elan_all": elan_btc, "elan_sans_haussier": sans_bull, "elan_range": range_only, "elan_baissier": bear_only, "vmc": vmc}

    for vname, trades in variants.items():
        report["harvest"][vname] = {"n_trades": len(trades), "grid": []}
        for rk in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0):
            for ruin in (0.5, 0.0):
                row = harvest_mc(trades, 500.0, rk, target=1.5, ruin_frac=ruin, n=5000)
                report["harvest"][vname]["grid"].append(row)
                if ruin == 0.5:
                    print("harvest", vname, rk, "ruin50", row.get("p_hit"), row.get("ev_per_cycle"), flush=True)

    # prop NAS
    for name, trades in (("ElanNAS", elan_nas), ("ReplisNAS", replis)):
        report["prop"][name] = {}
        for rk in (0.25, 0.40, 0.50):
            path = simulate(trades, 1000.0, rk, daily_lim=0.04, total_lim=0.08)
            ch8 = challenge_mc(trades, 1000.0, rk, 1.08)
            ch10 = challenge_mc(trades, 1000.0, rk, 1.10)
            report["prop"][name][str(rk)] = {"path": path, "challenge_8": ch8, "challenge_10": ch10}
            print("prop", name, rk, path, ch8, ch10, flush=True)

    with open(OUT, "w") as f:
        json.dump(report, f, indent=2)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
