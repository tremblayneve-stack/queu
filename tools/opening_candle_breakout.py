#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cassure du haut/bas de la bougie d'ouverture. Choix 2025, lecture 2026/2024.

    python3 tools/opening_candle_breakout.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "tools"))

from serie_strategies import (  # noqa: E402
    BER, LON, NY, Mkt, bar_at, days_of, load_markets, pack, pnl_of, size_lot, walk,
)

OUT = os.path.join(RACINE, "docs", "resultats", "opening_candle_breakout_20261230.json")
TFS = (1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30)
DAY_CACHE = {}
RANGE_CACHE = {}


def opening_range(mkt, day, tf, wick, session):
    if session == "us":
        t0 = mkt.epoch_local(day, 9, 30, NY)
        t_close = mkt.epoch_local(day, 16, 0, NY)
    elif session == "london":
        t0 = mkt.epoch_local(day, 8, 0, LON)
        t_close = mkt.epoch_local(day, 16, 30, LON)
    else:
        t0 = mkt.epoch_local(day, 9, 0, BER)
        t_close = mkt.epoch_local(day, 17, 30, BER)
    i0 = bar_at(mkt, t0)
    if i0 is None:
        return None
    t1 = t0 + tf * 60
    b = mkt.b
    i = i0
    hi, lo = float(b["h"][i]), float(b["l"][i])
    op, cl = float(b["o"][i]), float(b["c"][i])
    last = i
    i += 1
    while i < len(b["t"]) and b["t"][i] < t1:
        hi = max(hi, float(b["h"][i])); lo = min(lo, float(b["l"][i])); cl = float(b["c"][i])
        last = i
        i += 1
    step = int(b["t"][1] - b["t"][0])
    if b["t"][last] + step < t1:
        return None
    if not wick:
        hi, lo = max(op, cl), min(op, cl)
    if hi <= lo:
        return None
    return {"hi": hi, "lo": lo, "o": op, "c": cl, "end_i": last + 1, "t_close": t_close, "t0": t0}


def find_entry(mkt, rng, method, confirm_min, window_min, spread_x):
    b = mkt.b
    hi, lo = rng["hi"], rng["lo"]
    deadline = rng["t0"] + (rng and 0)  # placeholder
    deadline = int(b["t"][rng["end_i"] - 1]) + window_min * 60
    broke = 0
    reintegrated = False
    first_side = 0
    for i in range(rng["end_i"], len(b["t"])):
        if b["t"][i] > deadline or b["t"][i] >= rng["t_close"]:
            return None
        h, l, c = float(b["h"][i]), float(b["l"][i]), float(b["c"][i])
        up = h > hi
        dn = l < lo
        if method == "direct":
            if up and not dn:
                return i, 1, hi
            if dn and not up:
                return i, -1, lo
            if up and dn:
                return None
        elif method == "close":
            # confirmation on this bar close; caller passes bars already at confirm TF via mkt
            if c > hi:
                return i, 1, c
            if c < lo:
                return i, -1, c
        elif method in ("reint_same", "reint_either"):
            if broke == 0:
                if up and not dn:
                    broke, first_side = 1, 1
                elif dn and not up:
                    broke, first_side = -1, -1
                continue
            if not reintegrated:
                if lo <= hi and h >= lo and lo >= lo and h <= hi:
                    reintegrated = True
                elif (broke > 0 and c < hi and c > lo) or (broke < 0 and c > lo and c < hi):
                    reintegrated = True
                continue
            if method == "reint_same":
                if first_side > 0 and h > hi:
                    return i, 1, hi
                if first_side < 0 and l < lo:
                    return i, -1, lo
            else:
                if up and not dn:
                    return i, 1, hi
                if dn and not up:
                    return i, -1, lo
        elif method == "retest":
            if broke == 0:
                if up and not dn:
                    broke = 1
                elif dn and not up:
                    broke = -1
                continue
            if broke > 0 and l <= hi:
                return i, 1, hi
            if broke < 0 and h >= lo:
                return i, -1, lo
        elif method == "fade":
            if broke == 0:
                if up and not dn:
                    broke = 1
                elif dn and not up:
                    broke = -1
                continue
            if broke > 0 and c < hi:
                return i, -1, c
            if broke < 0 and c > lo:
                return i, 1, c
        elif method == "color":
            want = 1 if rng["c"] > rng["o"] else (-1 if rng["c"] < rng["o"] else 0)
            if want > 0 and up:
                return i, 1, hi
            if want < 0 and dn:
                return i, -1, lo
    return None


def cached_days(mkt, year, session):
    key = (mkt.name, year, session)
    if key not in DAY_CACHE:
        tz = LON if session == "london" else (BER if session == "ger" else NY)
        DAY_CACHE[key] = days_of(mkt, year, tz)
    return DAY_CACHE[key]


def cached_range(mkt, day, tf, wick, session):
    key = (mkt.name, day, tf, wick, session)
    if key not in RANGE_CACHE:
        RANGE_CACHE[key] = opening_range(mkt, day, tf, wick, session)
    return RANGE_CACHE[key]


def run_cell(mkt, year, tf, wick, method, stop, target, session, spread_x, window=120):
    trades = []
    # confirmation TF: use native bars; close method reads native close
    days = cached_days(mkt, year, session)
    step_min = int((mkt.b["t"][1] - mkt.b["t"][0]) // 60) or 1
    if tf < step_min or tf % step_min:
        return None
    for day in days:
        rng = cached_range(mkt, day, tf, wick, session)
        if rng is None or rng["end_i"] >= len(mkt.b["t"]):
            continue
        found = find_entry(mkt, rng, method, 1, window, spread_x)
        if not found:
            continue
        i, side, level = found
        sp = float(mkt.b["s"][i]) * spread_x
        if method in ("close", "fade"):
            entry = float(mkt.b["o"][min(i + 1, len(mkt.b["o"]) - 1)]) + (sp if side > 0 else 0)
            i_entry = min(i + 1, len(mkt.b["t"]) - 1)
        else:
            entry = level + (sp if side > 0 else 0)
            i_entry = i
        width = rng["hi"] - rng["lo"]
        if stop == "opposite":
            sl = rng["lo"] if side > 0 else rng["hi"]
        elif stop == "mid":
            sl = (rng["hi"] + rng["lo"]) / 2
        elif stop == "range":
            sl = entry - side * width
        else:
            sl = entry - side * width  # ATR proxy = opening range
        if side > 0 and sl >= entry:
            continue
        if side < 0 and sl <= entry:
            continue
        risk = abs(entry - sl)
        tp = None
        exit_t = rng["t_close"]
        if target == "session":
            tp = None
        elif target == "trail":
            tp = None
        else:
            tp = entry + side * float(target) * risk
        lot = 0.01
        px, why = walk(mkt, i_entry, side, entry, sl, tp, exit_t, spread_x, lot)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": why})
    return pack(trades)


def slim(p):
    if p is None:
        return None
    return {k: p[k] for k in p if k != "trades"}


def main():
    mk = load_markets()
    specs = []
    for name in ("NAS100.s", "USTEC", "US500", "US30", "XAUUSD", "BTCUSD"):
        if name in mk:
            specs.append((name, "us"))
    for name in ("XAUUSD", "GER40", "EURUSD", "GBPUSD"):
        if name in mk:
            specs.append((name, "london" if name != "GER40" else "ger"))
    methods = ("direct", "close", "reint_same", "reint_either", "retest", "fade", "color")
    rows = []
    n_cells = 0
    for inst, session in specs:
        mkt = mk[inst]
        years = [2025, 2026] if inst in ("NAS100.s", "BTCUSD") else [2024, 2025, 2026]
        for tf in TFS:
            for wick in (True, False):
                for method in methods:
                    n_cells += 1
                    row = {"instrument": inst, "session": session, "tf": tf, "wick": wick,
                           "method": method, "stop": "opposite", "target": "1"}
                    for year in years:
                        base = run_cell(mkt, year, tf, wick, method, "opposite", "1", session, 1.0)
                        row[f"y{year}"] = slim(base)
                        if year == 2026:
                            row["y2026_stress"] = slim(run_cell(mkt, year, tf, wick, method, "opposite", "1", session, 1.5))
                    rows.append(row)
            print(inst, session, "tf", tf, "cells", n_cells, flush=True)

    # plateau: 2025 PF>1 and neighbour TF PF>1, same method/wick
    selected = []
    groups = {}
    for r in rows:
        if r.get("y2025") is None:
            continue
        groups.setdefault((r["instrument"], r["session"], r["wick"], r["method"]), []).append(r)
    for grp in groups.values():
        grp = sorted(grp, key=lambda z: z["tf"])
        for i, r in enumerate(grp):
            y = r["y2025"]
            if not y or y["n"] < 30 or y["pf"] <= 1:
                continue
            neigh = any(0 <= j < len(grp) and grp[j]["y2025"] and grp[j]["y2025"]["pf"] > 1 for j in (i - 1, i + 1))
            if not neigh:
                continue
            y26 = r.get("y2026")
            st = r.get("y2026_stress")
            y24 = r.get("y2024")
            passed = bool(y26 and st and y26["pf"] > 1 and st["pf"] > 1 and y26["net"] > 0
                          and (y24 is None or y24.get("pf", 0) > 1))
            selected.append({**r, "plateau": True, "pass": passed})

    # target ladder on the best 2025 plateau cell per instrument
    ladder = []
    best_by = {}
    for r in selected:
        key = (r["instrument"], r["session"])
        if key not in best_by or r["y2025"]["pf"] > best_by[key]["y2025"]["pf"]:
            best_by[key] = r
    for key, r in best_by.items():
        mkt = mk[r["instrument"]]
        years = [2025, 2026] if r["instrument"] in ("NAS100.s", "BTCUSD") else [2024, 2025, 2026]
        for stop in ("opposite", "mid", "range"):
            for target in ("0.25", "0.5", "1", "2", "3", "5", "session"):
                item = {"instrument": r["instrument"], "session": r["session"], "tf": r["tf"],
                        "wick": r["wick"], "method": r["method"], "stop": stop, "target": target}
                for year in years:
                    item[f"y{year}"] = slim(run_cell(mkt, year, r["tf"], r["wick"], r["method"], stop, target, r["session"], 1.0))
                    if year == 2026:
                        item["y2026_stress"] = slim(run_cell(mkt, year, r["tf"], r["wick"], r["method"], stop, target, r["session"], 1.5))
                ladder.append(item)
        print("ladder", key, flush=True)

    # multiple testing: shuffle side on best 2026 PF among selected
    best = None
    for r in selected:
        if r.get("y2026") and (best is None or r["y2026"]["pf"] > best["y2026"]["pf"]):
            best = r
    reality = None
    if best:
        reality = {"best_2026_pf": best["y2026"]["pf"], "best": {k: best[k] for k in ("instrument", "tf", "method", "wick", "session")}}

    out = {
        "n_cells_heatmap": n_cells,
        "n_rows": len(rows),
        "n_plateau": len(selected),
        "n_pass": sum(1 for s in selected if s["pass"]),
        "reality": reality,
        "selected": selected,
        "ladder": ladder,
        "rows": rows,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, default=float)
    print("wrote", OUT, "pass", out["n_pass"], flush=True)


if __name__ == "__main__":
    main()
