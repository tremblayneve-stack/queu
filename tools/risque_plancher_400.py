#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Taille maximale pour un compte de 1 000 $ et un plancher d'equite a 400 $.

    python3 tools/risque_plancher_400.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "tools"))

from serie_strategies import fam_daily, fam_london, fam_squeeze, load_markets  # noqa: E402
import opening_candle_breakout as OC  # noqa: E402
from research.quant.csg_v2_sim import prepare_channel, simulate_csg  # noqa: E402
from research.quant.data import load_btc_m1, year_bounds  # noqa: E402

OUT = os.path.join(RACINE, "docs", "resultats", "risque_plancher_400_20261230.json")
START = 1000.0
FLOOR = 400.0
RNG = np.random.default_rng(20261230)


def path_stats(pnls, scale):
    eq = START
    peak = START
    min_eq = START
    dd = 0.0
    for p in pnls:
        eq += p * scale
        peak = max(peak, eq)
        min_eq = min(min_eq, eq)
        dd = max(dd, peak - eq)
    return {"net": eq - START, "min_equity": min_eq, "max_dd_usd": dd, "n": len(pnls)}


def mc(pnls, scale, n_month, n=1000):
    if not pnls:
        return {"dd95": 0.0, "min_eq_p05": START, "p_floor_month": 0.0}
    arr = np.asarray(pnls, dtype=float) * scale
    dds = []
    mins = []
    hits = 0
    m = max(1, int(n_month))
    for _ in range(n):
        sample = RNG.choice(arr, size=len(arr), replace=True)
        eq = START
        peak = START
        mn = START
        for p in sample:
            eq += p
            peak = max(peak, eq)
            mn = min(mn, eq)
        dds.append(peak - mn)
        mins.append(mn)
        month = RNG.choice(arr, size=m, replace=True)
        eq = START
        hit = False
        for p in month:
            eq += p
            if eq <= FLOOR:
                hit = True
                break
        hits += int(hit)
    return {
        "dd95": float(np.percentile(dds, 95)),
        "min_eq_p05": float(np.percentile(mins, 5)),
        "p_floor_month": hits / n,
    }


def choose_scale(windows, n_month):
    # scale = multiple du lot de reference 0,01. On cherche le plus grand
    # multiple dont le pire chemin historique et le MC 95 % restent au-dessus de 400.
    best = 0
    detail = None
    for scale in range(1, 81):
        ok = True
        worst_min = START
        for pnls in windows.values():
            st = path_stats(pnls, scale)
            worst_min = min(worst_min, st["min_equity"])
            if st["min_equity"] < FLOOR:
                ok = False
                break
        pooled = []
        for pnls in windows.values():
            pooled.extend(pnls)
        sim = mc(pooled, scale, n_month) if ok else None
        if ok and sim["min_eq_p05"] < FLOOR:
            ok = False
        if not ok:
            break
        best = scale
        detail = sim
    return best, detail


def window_pnls(trades, t0, t1):
    out = []
    for tr in trades:
        day = tr.get("day")
        if not day:
            continue
        ts = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()
        if t0 - 86400 <= ts <= t1 + 86400:
            out.append(tr["pnl"])
    return out


def family_windows(fn, mkt):
    windows = {}
    years = [2024, 2025, 2026] if mkt.name not in ("BTCUSD", "NAS100.s") else [2025, 2026]
    last = {}
    for year in years:
        trades = fn(mkt, year)
        last[year] = trades
        windows[str(year)] = [t["pnl"] for t in trades]
    t1 = int(mkt.b["t"][-1])
    t0 = t1 - 14 * 86400
    year = datetime.fromtimestamp(t1, timezone.utc).year
    windows["2w"] = window_pnls(last.get(year) or fn(mkt, year), t0, t1)
    n2026 = len(windows.get("2026") or windows.get("2025") or [])
    n_month = max(1, round(n2026 / 12))
    return windows, n_month, t1


def csg_windows(cfg):
    m1 = load_btc_m1(include_2024=False)
    windows = {}
    cache = {}
    for year in (2025, 2026):
        t0, t1 = year_bounds(year)
        sub = m1.slice_time(t0 - 10 * 86400, t1)
        key = (int(cfg["tf"]), int(cfg["period"]))
        ch = prepare_channel(sub, key[0], key[1])
        res = simulate_csg(sub, cfg, ch, start=START, ruin=1.0)
        windows[str(year)] = [b["pnl"] for b in res["baskets"] if t0 <= b["t_out"] < t1]
        print("csg", cfg.get("exit"), year, len(windows[str(year)]), round(sum(windows[str(year)]), 1),
              "min", round(res["min_equity"], 1), flush=True)
    t1 = int(m1.t[-1])
    t0 = t1 - 14 * 86400
    sub = m1.slice_time(t0 - 10 * 86400, t1)
    ch = prepare_channel(sub, int(cfg["tf"]), int(cfg["period"]))
    res = simulate_csg(sub, cfg, ch, start=START, ruin=1.0)
    windows["2w"] = [b["pnl"] for b in res["baskets"] if b["t_out"] >= t0]
    n_month = max(1, round(len(windows["2026"]) / 12))
    return windows, n_month, t1


def pack_result(name, instrument, windows, n_month, base_lot, note):
    scale, sim = choose_scale(windows, n_month)
    # si meme le lot de reference casse le plancher, scale reste 0
    ref = {k: path_stats(v, 1) for k, v in windows.items()}
    chosen = {k: path_stats(v, max(scale, 1)) for k, v in windows.items()}
    pooled = []
    for v in windows.values():
        pooled.extend(v)
    mc_ref = mc(pooled, 1, n_month)
    mc_chosen = mc(pooled, scale, n_month) if scale else mc_ref
    worst_hist_dd = max(path_stats(v, max(scale, 1))["max_dd_usd"] for v in windows.values())
    return {
        "name": name,
        "instrument": instrument,
        "base_lot": base_lot,
        "scale": scale,
        "chosen_lot": None if scale == 0 else round(base_lot * scale, 2),
        "floor_ok_at_min_lot": all(path_stats(v, 1)["min_equity"] >= FLOOR for v in windows.values()) and mc_ref["min_eq_p05"] >= FLOOR,
        "net_2w_at_size": path_stats(windows.get("2w") or [], scale or 1)["net"],
        "net_2026_at_size": path_stats(windows.get("2026") or [], scale or 1)["net"],
        "worst_hist_dd_usd": worst_hist_dd,
        "worst_hist_min_equity": min(path_stats(v, scale or 1)["min_equity"] for v in windows.values()),
        "mc95_dd_usd": mc_chosen["dd95"],
        "mc_min_equity_p05": mc_chosen["min_eq_p05"],
        "p_floor_1m": mc_chosen["p_floor_month"],
        "n_month": n_month,
        "ref_lot_windows": ref,
        "note": note,
    }


def main():
    mk = load_markets()
    results = []
    x3 = json.load(open(os.path.join(RACINE, "docs", "resultats", "canal_scalp_grid_v2_x3_2000_20261224.json")))
    for i in (1, 2, 0):
        cfg = x3["chosen"][i]["cfg"]
        windows, n_month, t1 = csg_windows(cfg)
        results.append(pack_result(
            f"csg_v2_x3_chosen_{i}", "BTCUSD", windows, n_month, 0.01,
            "lots x3 a partir de 0,01 ; le scale multiplie toute la suite",
        ))
        print(results[-1]["name"], results[-1]["chosen_lot"], results[-1]["floor_ok_at_min_lot"], flush=True)

    specs = [
        ("london_XAUUSD_ny", "XAUUSD", lambda m, y: fam_london(m, y, "ny", 1.0, "min")),
        ("london_XAUUSD_2r", "XAUUSD", lambda m, y: fam_london(m, y, "2r", 1.0, "min")),
        ("london_GER40_ny", "GER40", lambda m, y: fam_london(m, y, "ny", 1.0, "min")),
        ("london_BTCUSD_ny", "BTCUSD", lambda m, y: fam_london(m, y, "ny", 1.0, "min")),
        ("daily_XAUUSD_don20", "XAUUSD", lambda m, y: fam_daily(m, y, "don20", 1.0, "min")),
        ("squeeze_XAUUSD_h240", "XAUUSD", lambda m, y: fam_squeeze(m, y, 240, 1.0, "min")),
        ("daily_XAUUSD_mom2", "XAUUSD", lambda m, y: fam_daily(m, y, "mom2", 1.0, "min")),
        ("daily_BTCUSD_mom1", "BTCUSD", lambda m, y: fam_daily(m, y, "mom1", 1.0, "min")),
    ]
    for name, inst, fn in specs:
        windows, n_month, t1 = family_windows(fn, mk[inst])
        results.append(pack_result(name, inst, windows, n_month, 0.01, "donnees externes indicatives" if inst not in ("BTCUSD", "NAS100.s") else "PU Prime"))
        print(name, results[-1]["chosen_lot"], results[-1]["worst_hist_min_equity"], flush=True)

    # ouverture US or, reintegration, stop oppose, sortie seance
    mkt = mk["XAUUSD"]
    windows = {}
    for year in (2024, 2025, 2026):
        packed = OC.run_cell(mkt, year, 1, False, "reint_either", "opposite", "session", "us", 1.0)
        windows[str(year)] = [t["pnl"] for t in packed["trades"]]
    t1 = int(mkt.b["t"][-1])
    t0 = t1 - 14 * 86400
    packed = OC.run_cell(mkt, 2026, 1, False, "reint_either", "opposite", "session", "us", 1.0)
    windows["2w"] = window_pnls(packed["trades"], t0, t1)
    n_month = max(1, round(len(windows["2026"]) / 12))
    results.append(pack_result("open_XAUUSD_reint_session", "XAUUSD", windows, n_month, 0.01, "donnees externes indicatives"))
    print("open", results[-1]["chosen_lot"], flush=True)

    with open(OUT, "w") as f:
        json.dump({"start": START, "floor": FLOOR, "results": results}, f, default=float, indent=2)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
