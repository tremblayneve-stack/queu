# -*- coding: utf-8 -*-
"""Cycles de retrait avant ruine, sur la suite reelle des R puis en bootstrap."""
from __future__ import annotations

import math
import random

import numpy as np


def cycle_from_r(rs: list[float], risk_pct: float, target_mult: float,
                 ruin_frac: float = 0.50, start: float = 1000.0) -> dict:
    eq = start
    peak = start
    withdrawn = 0.0
    cycles_ok = 0
    cycles_ruin = 0
    path_peak_mult = 1.0
    hit = {2.0: False, 3.0: False, 5.0: False}
    for r in rs:
        eq *= (1.0 + risk_pct / 100.0 * r)
        peak = max(peak, eq)
        path_peak_mult = max(path_peak_mult, eq / start)
        for m in hit:
            if eq >= start * m:
                hit[m] = True
        if eq <= start * ruin_frac:
            cycles_ruin += 1
            eq = start
            peak = start
            continue
        if eq >= start * target_mult:
            withdrawn += eq - start
            cycles_ok += 1
            eq = start
            peak = start
    return {
        "withdrawn": withdrawn,
        "cycles_ok": cycles_ok,
        "cycles_ruin": cycles_ruin,
        "end_equity": eq,
        "peak_mult": path_peak_mult,
        "hit_2x": hit[2.0],
        "hit_3x": hit[3.0],
        "hit_5x": hit[5.0],
    }


def rolling_cycles(rs: list[float], risk_pct: float, target_mult: float,
                   horizon: int = 80, step: int = 5, start: float = 1000.0,
                   ruin_frac: float = 0.50) -> dict:
    if len(rs) < 10:
        return {"n": 0}
    hits = {2: 0, 3: 0, 5: 0}
    ruins = 0
    profits = []
    n = 0
    for i in range(0, max(1, len(rs) - 10), step):
        window = rs[i : i + horizon]
        if len(window) < 10:
            break
        eq = start
        ruined = False
        reached = {2: False, 3: False, 5: False}
        profit = 0.0
        for r in window:
            eq *= (1.0 + risk_pct / 100.0 * r)
            for m in reached:
                if eq >= start * m:
                    reached[m] = True
            if eq <= start * ruin_frac:
                ruined = True
                break
            if eq >= start * target_mult:
                profit = eq - start
                break
        n += 1
        ruins += int(ruined)
        profits.append(profit if not ruined else -(start - max(eq, 0.0)))
        for m in hits:
            hits[m] += int(reached[m] and not ruined)
    return {
        "n": n,
        "p_ruin": ruins / n if n else 0.0,
        "p_2x_before_ruin": hits[2] / n if n else 0.0,
        "p_3x_before_ruin": hits[3] / n if n else 0.0,
        "p_5x_before_ruin": hits[5] / n if n else 0.0,
        "mean_profit_per_cycle": float(np.mean(profits)) if profits else 0.0,
        "median_profit_per_cycle": float(np.median(profits)) if profits else 0.0,
    }


def bootstrap_cycles(rs: list[float], risk_pct: float, target_mult: float,
                     n_boot: int = 400, horizon: int = 80, seed: int = 7,
                     start: float = 1000.0, ruin_frac: float = 0.50) -> dict:
    if len(rs) < 8:
        return {"n": 0}
    rng = random.Random(seed)
    ruins = 0
    hits = {2: 0, 3: 0, 5: 0}
    profits = []
    for _ in range(n_boot):
        eq = start
        ruined = False
        reached = {2: False, 3: False, 5: False}
        profit = 0.0
        for _k in range(horizon):
            r = rs[rng.randrange(len(rs))]
            eq *= (1.0 + risk_pct / 100.0 * r)
            for m in reached:
                if eq >= start * m:
                    reached[m] = True
            if eq <= start * ruin_frac:
                ruined = True
                break
            if eq >= start * target_mult:
                profit = eq - start
                break
        ruins += int(ruined)
        profits.append(profit if not ruined else -(start - max(eq, 0.0)))
        for m in hits:
            hits[m] += int(reached[m] and not ruined)
    arr = np.asarray(profits, dtype=np.float64)
    return {
        "n": n_boot,
        "p_ruin": ruins / n_boot,
        "p_2x_before_ruin": hits[2] / n_boot,
        "p_3x_before_ruin": hits[3] / n_boot,
        "p_5x_before_ruin": hits[5] / n_boot,
        "mean_profit_per_cycle": float(arr.mean()),
        "p05_profit": float(np.quantile(arr, 0.05)),
        "median_profit": float(np.median(arr)),
    }


def choose_withdrawal(rs: list[float], risks=(1.0, 2.0, 3.0, 5.0),
                      targets=(1.5, 2.0, 3.0, 5.0)) -> list[dict]:
    rows = []
    for rk in risks:
        for tg in targets:
            b = bootstrap_cycles(rs, rk, tg, n_boot=300)
            rows.append({"risk_pct": rk, "target": tg, **b})
    rows.sort(key=lambda x: x.get("mean_profit_per_cycle", -1e18), reverse=True)
    return rows
