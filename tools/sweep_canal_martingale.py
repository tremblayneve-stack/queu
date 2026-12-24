#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Balayage canal / martingale. 2025 pour choisir, 2026 pour confirmer.

    python3 tools/sweep_canal_martingale.py
"""
from __future__ import annotations

import json
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

from research.quant.channel_grid import harvest_cycles, simulate_grid
from research.quant.data import load_btc_m5, load_nas_m5, year_bounds
from research.quant.regime import daily_regime, regime_on_bars

OUT = os.path.join(RACINE, "docs", "resultats", "canal_martingale_20261224.json")


def run_cell(bars, regime, year, cfg, start, stop_frac):
    t0, t1 = year_bounds(year)
    sub = bars.slice_time(t0, t1)
    m = (bars.t >= t0) & (bars.t < t1)
    reg = regime[m] if regime is not None else None
    sim = simulate_grid(
        sub,
        cfg["tf"],
        cfg["kind"],
        cfg["period"],
        cfg["entry"],
        cfg["exit"],
        cfg["mult"],
        cfg["layers"],
        cfg["spacing"],
        start,
        base_lot=cfg.get("base_lot", 0.01),
        basket_stop_frac=stop_frac,
        swap_long=cfg.get("swap_long", 0.0),
        swap_short=cfg.get("swap_short", 0.0),
        regime=reg,
        regime_gate=cfg.get("regime_gate", False),
    )
    h50 = harvest_cycles(sim["baskets"], start, 1.5, 0.50)
    h100 = harvest_cycles(sim["baskets"], start, 2.0, 0.50)
    h50_wipe = harvest_cycles(sim["baskets"], start, 1.5, 1.00)
    return {
        "n": sim["n"],
        "pf": sim["pf"],
        "net": sim["net"],
        "max_dd_pct": sim["max_dd_pct"],
        "ruined": sim["ruined"],
        "min_equity": sim["min_equity"],
        "harvest_50": h50,
        "harvest_100": h100,
        "harvest_50_wipe": h50_wipe,
    }


def main():
    btc = load_btc_m5()
    nas = load_nas_m5()
    d1, regd = daily_regime(btc)
    reg = regime_on_bars(btc, d1, regd)

    stage_a = []
    for tf in (15, 30, 60, 240):
        for kind in ("linreg", "donchian", "keltner"):
            for period in (20, 34, 50, 100):
                for entry in ("touch", "reclaim", "breakout"):
                    for exit_mode in ("mid", "opposite"):
                        stage_a.append({
                            "tf": tf, "kind": kind, "period": period,
                            "entry": entry, "exit": exit_mode,
                            "mult": 1.0, "layers": 1, "spacing": 1.0,
                            "regime_gate": False,
                            "swap_long": -34.9718, "swap_short": 0.0,
                        })
    print("stage A", len(stage_a), flush=True)
    scored = []
    for i, cfg in enumerate(stage_a):
        r = run_cell(btc, reg, 2025, cfg, 1000.0, 0.50)
        scored.append((cfg, r))
        if i % 40 == 0:
            print(" A", i, "pf", round(r["pf"], 2), "n", r["n"], flush=True)
    # garder PF 2025 > 1, au moins 20 paniers, pas ruine, puis top 8 par net
    ok = [(c, r) for c, r in scored if r["pf"] > 1.0 and r["n"] >= 20 and not r["ruined"]]
    ok.sort(key=lambda x: x[1]["net"], reverse=True)
    top = ok[:8]
    print("stage A survivors", len(ok), "top", len(top), flush=True)

    stage_b = []
    bases = [c for c, _ in top] or [scored[0][0]]
    for base in bases:
        for mult in (1.0, 1.3, 1.5, 2.0):
            for layers in (1, 3, 4, 6):
                for spacing in (0.5, 1.0):
                    for gate in (False, True):
                        cfg = dict(base)
                        cfg.update({"mult": mult, "layers": layers, "spacing": spacing, "regime_gate": gate})
                        stage_b.append(cfg)
    print("stage B", len(stage_b), flush=True)
    b_scored = []
    for i, cfg in enumerate(stage_b):
        r = run_cell(btc, reg, 2025, cfg, 500.0, 0.50)
        b_scored.append((cfg, r))
        if i % 50 == 0:
            print(" B", i, "ev", round(r["harvest_50"]["ev"], 1), "ruin", r["ruined"], flush=True)

    # choix 2025 : meilleure esperance de cycle +50% sur 500 $, sans ruine du chemin complet
    viable = [(c, r) for c, r in b_scored if not r["ruined"] and r["n"] >= 15]
    viable.sort(key=lambda x: (x[1]["harvest_50"]["ev"], x[1]["net"]), reverse=True)
    chosen = viable[:5]
    confirmed = []
    for cfg, r25 in chosen:
        r26 = run_cell(btc, reg, 2026, cfg, 500.0, 0.50)
        r26_1000 = run_cell(btc, reg, 2026, cfg, 1000.0, 0.50)
        confirmed.append({"cfg": cfg, "y2025_500": r25, "y2026_500": r26, "y2026_1000": r26_1000})
        print("OOS", cfg, "2026 ev", r26["harvest_50"]["ev"], "pf", r26["pf"], flush=True)

    # temoin : config demo de Jeremy, approx M5 periode 80, lots 0.05, mult via increment non identique
    demo = {
        "tf": 5, "kind": "linreg", "period": 80, "entry": "touch", "exit": "mid",
        "mult": 1.0, "layers": 6, "spacing": 0.5, "base_lot": 0.05,
        "regime_gate": False, "swap_long": -34.9718, "swap_short": 0.0,
    }
    # NAS : petite grille sur les meilleurs axes, 2025 puis 2026
    nas_rows = []
    for tf in (15, 60):
        for period in (20, 50):
            for entry in ("touch", "breakout"):
                cfg = {
                    "tf": tf, "kind": "linreg", "period": period, "entry": entry, "exit": "mid",
                    "mult": 1.0, "layers": 1, "spacing": 1.0,
                    "swap_long": -5.7591, "swap_short": 1.1322, "regime_gate": False,
                }
                r25 = run_cell(nas, None, 2025, cfg, 1000.0, 0.50)
                nas_rows.append({"cfg": cfg, "y2025": r25})
    nas_rows.sort(key=lambda x: x["y2025"]["net"], reverse=True)
    nas_conf = []
    for row in nas_rows[:3]:
        row["y2026"] = run_cell(nas, None, 2026, row["cfg"], 1000.0, 0.50)
        nas_conf.append(row)

    out = {
        "stage_a_n": len(stage_a),
        "stage_a_survivors": len(ok),
        "stage_a_top": [{"cfg": c, "y2025": r} for c, r in top],
        "stage_b_n": len(stage_b),
        "chosen_2025": confirmed,
        "demo_like_2025": run_cell(btc, reg, 2025, demo, 500.0, 0.50),
        "demo_like_2026": run_cell(btc, reg, 2026, demo, 500.0, 0.50),
        "nas": nas_conf,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2, default=float)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
