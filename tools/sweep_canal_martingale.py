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

OUT = os.path.join(RACINE, "docs", "resultats", "canal_martingale_wide_20261224.json")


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
        step_mult=cfg.get("step_mult", 1.0),
        spacing_dollar=cfg.get("spacing_dollar", 0.0),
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

    spacing_grid = []
    for sp in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0):
        spacing_grid.append({"spacing": sp, "step_mult": 1.0, "spacing_dollar": 0.0, "family": "atr"})
    for base_sp in (1.0, 2.0):
        for step in (1.5, 2.0):
            spacing_grid.append({"spacing": base_sp, "step_mult": step, "spacing_dollar": 0.0, "family": "progressif"})
    for dol in (500.0, 1000.0, 1500.0, 2000.0, 3000.0):
        spacing_grid.append({"spacing": 1.0, "step_mult": 1.0, "spacing_dollar": dol, "family": "dollar"})

    stage_b = []
    bases = [c for c, _ in top] or [scored[0][0]]
    for base in bases:
        for mult in (1.0, 1.3, 1.5, 2.0):
            for layers in (3, 4, 6):
                for sg in spacing_grid:
                    for gate in (False, True):
                        cfg = dict(base)
                        cfg.update({"mult": mult, "layers": layers, "regime_gate": gate})
                        cfg.update(sg)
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
    # NAS : une couche d'abord, puis renforts a ecart large ou en points fixes
    nas_rows = []
    for tf in (15, 60):
        for period in (20, 50):
            cfg = {
                "tf": tf, "kind": "linreg", "period": period, "entry": "reclaim", "exit": "opposite",
                "mult": 1.0, "layers": 1, "spacing": 1.0, "step_mult": 1.0, "spacing_dollar": 0.0,
                "swap_long": -5.7591, "swap_short": 1.1322, "regime_gate": False, "family": "une_couche",
            }
            r25 = run_cell(nas, None, 2025, cfg, 1000.0, 0.50)
            nas_rows.append({"cfg": cfg, "y2025": r25})
    nas_rows.sort(key=lambda x: x["y2025"]["net"], reverse=True)
    nas_base = nas_rows[0]["cfg"]
    nas_wide = []
    for sg in (
        {"spacing": 1.0, "step_mult": 1.0, "spacing_dollar": 0.0, "family": "atr_1"},
        {"spacing": 2.0, "step_mult": 1.0, "spacing_dollar": 0.0, "family": "atr_2"},
        {"spacing": 4.0, "step_mult": 1.0, "spacing_dollar": 0.0, "family": "atr_4"},
        {"spacing": 1.0, "step_mult": 1.5, "spacing_dollar": 0.0, "family": "progressif"},
        {"spacing": 1.0, "step_mult": 1.0, "spacing_dollar": 50.0, "family": "pts_50"},
        {"spacing": 1.0, "step_mult": 1.0, "spacing_dollar": 150.0, "family": "pts_150"},
        {"spacing": 1.0, "step_mult": 1.0, "spacing_dollar": 300.0, "family": "pts_300"},
    ):
        cfg = dict(nas_base)
        cfg.update({"mult": 1.3, "layers": 4})
        cfg.update(sg)
        r25 = run_cell(nas, None, 2025, cfg, 500.0, 0.50)
        nas_wide.append({"cfg": cfg, "y2025": r25})
    nas_wide.sort(key=lambda x: x["y2025"]["harvest_50"]["ev"], reverse=True)
    nas_conf = []
    for row in nas_wide[:3]:
        row["y2026"] = run_cell(nas, None, 2026, row["cfg"], 500.0, 0.50)
        nas_conf.append(row)

    # meilleure cellule 2025 de chaque famille d'ecart, puis confirmation 2026
    families = {}
    for cfg, r in b_scored:
        fam = cfg.get("family", "atr")
        if cfg["layers"] < 2:
            continue
        key = fam
        if key not in families or r["harvest_50"]["ev"] > families[key][1]["harvest_50"]["ev"]:
            if not r["ruined"]:
                families[key] = (cfg, r)
    family_oos = []
    for fam, (cfg, r25) in families.items():
        r26 = run_cell(btc, reg, 2026, cfg, 500.0, 0.50)
        family_oos.append({"family": fam, "cfg": cfg, "y2025": r25, "y2026": r26})
        print("family", fam, "2026 ev", r26["harvest_50"]["ev"], "pf", r26["pf"], "ruin", r26["ruined"], flush=True)

    out = {
        "stage_a_n": len(stage_a),
        "stage_a_survivors": len(ok),
        "stage_a_top": [{"cfg": c, "y2025": r} for c, r in top],
        "stage_b_n": len(stage_b),
        "chosen_2025": confirmed,
        "demo_like_2025": run_cell(btc, reg, 2025, demo, 500.0, 0.50),
        "demo_like_2026": run_cell(btc, reg, 2026, demo, 500.0, 0.50),
        "nas": nas_conf,
        "family_oos": family_oos,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2, default=float)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
