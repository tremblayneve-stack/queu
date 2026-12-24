# -*- coding: utf-8 -*-
"""Metriques de performance, sans annualisation fantaisiste."""
from __future__ import annotations

import math
from collections import defaultdict

import numpy as np


def trade_metrics(trades: list[dict], equity0: float = 10000.0) -> dict:
    if not trades:
        return {
            "trades": 0, "pf": 0.0, "winrate": 0.0, "net": 0.0, "ret_pct": 0.0,
            "max_dd_pct": 0.0, "sharpe": 0.0, "sortino": 0.0, "calmar": 0.0,
            "avg_r": 0.0, "expectancy": 0.0, "months_pos": 0, "months": 0,
        }
    pnls = np.array([t["pnl"] for t in trades], dtype=np.float64)
    rs = np.array([t["r"] for t in trades], dtype=np.float64)
    gains = pnls[pnls > 0].sum()
    losses = -pnls[pnls < 0].sum()
    eq = equity0
    peak = equity0
    max_dd = 0.0
    curve = [equity0]
    for p in pnls:
        eq += p
        peak = max(peak, eq)
        dd = 0.0 if peak <= 0 else (peak - eq) / peak
        max_dd = max(max_dd, dd)
        curve.append(eq)
    rets = pnls / equity0
    mu = float(rets.mean())
    sd = float(rets.std(ddof=1)) if len(rets) > 1 else 0.0
    downside = rets[rets < 0]
    dsd = float(downside.std(ddof=1)) if len(downside) > 1 else 0.0
    # Sharpe par trade, pas annualise : comparable entre strategies de frequences differentes
    sharpe = 0.0 if sd == 0 else mu / sd * math.sqrt(len(rets))
    sortino = 0.0 if dsd == 0 else mu / dsd * math.sqrt(len(rets))
    net = float(pnls.sum())
    ret_pct = 100.0 * net / equity0
    calmar = 0.0 if max_dd == 0 else (net / equity0) / max_dd
    months = defaultdict(float)
    for t in trades:
        months[t["month"]] += t["pnl"]
    return {
        "trades": int(len(trades)),
        "pf": float(gains / losses) if losses > 0 else (99.0 if gains > 0 else 0.0),
        "winrate": float((pnls > 0).mean()),
        "net": net,
        "ret_pct": ret_pct,
        "max_dd_pct": 100.0 * max_dd,
        "sharpe": sharpe,
        "sortino": sortino,
        "calmar": calmar,
        "avg_r": float(rs.mean()),
        "expectancy": float(pnls.mean()),
        "months_pos": int(sum(v > 0 for v in months.values())),
        "months": int(len(months)),
        "equity_end": float(curve[-1]),
    }


def split_trades(trades: list[dict], key: str) -> dict:
    buckets = defaultdict(list)
    for t in trades:
        buckets[t.get(key, "?")].append(t)
    return {k: trade_metrics(v) for k, v in buckets.items()}
