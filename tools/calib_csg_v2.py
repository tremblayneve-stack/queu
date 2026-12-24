#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Calibrage fidele de CANAL_SCALP_GRID_V2. 2025 choisit, 2026 confirme.

Grille complete : TF x periode x ecart ATR ou % x declencheur x sortie x lots.
    python3 tools/calib_csg_v2.py
"""
from __future__ import annotations

import json
import os
import sys
import time

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

from research.quant.csg_v2_sim import harvest, prepare_channel, simulate_csg
from research.quant.data import load_btc_m1, year_bounds
from research.quant.regime import daily_regime, regime_on_bars

OUT = os.path.join(RACINE, "docs", "resultats", "canal_scalp_grid_v2_calib_20261224.json")

BASE = {
    "tf": 1, "period": 120, "spacing_mode": "atr", "spacing": 0.5,
    "trigger": "touch", "exit": "median_80_be", "lots": "arith",
    "regime_gate": False, "basket_sl_usd": 0.0,
}


def slim(sim):
    out = {k: sim[k] for k in sim if k != "baskets"}
    out["harvest"] = harvest(sim["baskets"])
    return out


class Book:
    def __init__(self):
        print("load M1", flush=True)
        self.m1 = load_btc_m1()
        d1, regd = daily_regime(self.m1)
        self.reg = regime_on_bars(self.m1, d1, regd)
        self.cache = {}
        self.years = {}

    def year(self, year):
        if year not in self.years:
            t0, t1 = year_bounds(year)
            sub = self.m1.slice_time(t0, t1)
            mask = (self.m1.t >= t0) & (self.m1.t < t1)
            self.years[year] = (sub, self.reg[mask])
        return self.years[year]

    def channel(self, year, tf, period):
        key = (year, int(tf), int(period))
        if key not in self.cache:
            sub, _ = self.year(year)
            t0 = time.time()
            self.cache[key] = prepare_channel(sub, int(tf), int(period))
            print(f"  canal {year} tf{tf} p{period} {time.time()-t0:.1f}s", flush=True)
        return self.cache[key]

    def run(self, year, cfg):
        sub, reg = self.year(year)
        ch = self.channel(year, cfg["tf"], cfg["period"])
        return slim(simulate_csg(sub, cfg, ch, regime=reg))


def rank_key(row):
    r = row["y2025"]
    ruin_ord = r["ruin_date"] or "9999"
    return (not r["ruined"], r["harvest"]["ev"], r["net"], r["pf"], ruin_ord)


def cfg_key(cfg):
    return tuple(sorted((k, str(v)) for k, v in cfg.items()))


def main():
    book = Book()
    print("baseline", flush=True)
    base_2025 = book.run(2025, BASE)
    base_2026 = book.run(2026, BASE)
    print(" baseline 2025", base_2025["n"], round(base_2025["final_equity"], 1), base_2025["ruin_date"], flush=True)
    print(" baseline 2026", base_2026["n"], round(base_2026["final_equity"], 1), base_2026["ruin_date"], flush=True)

    spacings = [("atr", s) for s in (0.5, 1.0, 1.5, 2.0, 3.0)] + [("pct", s) for s in (0.5, 1.0, 1.5, 2.0, 3.0)]
    rows = []
    done = 0
    survivors = 0
    for tf in (1, 5, 15, 30, 60):
        for period in (30, 60, 120, 200):
            for mode, sp in spacings:
                for trigger in ("touch", "close", "direct"):
                    for exit_mode in ("median_80_be", "median_100", "cible_1", "cible_2", "opposite"):
                        for lots in ("arith", "flat"):
                            cfg = {
                                "tf": tf, "period": period, "spacing_mode": mode, "spacing": sp,
                                "trigger": trigger, "exit": exit_mode, "lots": lots,
                                "regime_gate": False, "basket_sl_usd": 0.0,
                            }
                            r = book.run(2025, cfg)
                            rows.append({"cfg": cfg, "y2025": r})
                            done += 1
                            if not r["ruined"]:
                                survivors += 1
                            if done % 200 == 0:
                                print(" grid", done, "survivors", survivors, "last", round(r["net"], 1), r["ruin_date"], flush=True)
            print(" tf", tf, "period", period, "done", done, "survivors", survivors, flush=True)

    rows_sorted = sorted(rows, key=rank_key, reverse=True)

    def top(mode, k=3):
        out = []
        seen = set()
        for row in rows_sorted:
            if row["cfg"]["spacing_mode"] != mode:
                continue
            key = cfg_key(row["cfg"])
            if key in seen:
                continue
            seen.add(key)
            out.append(row)
            if len(out) >= k:
                break
        return out

    chosen = []
    for row in top("atr") + top("pct"):
        r26 = book.run(2026, row["cfg"])
        chosen.append({"cfg": row["cfg"], "y2025": row["y2025"], "y2026": r26})
        print(" OOS", row["cfg"]["spacing_mode"], row["cfg"]["tf"], row["cfg"]["period"],
              row["cfg"]["spacing"], row["cfg"]["trigger"], row["cfg"]["exit"], row["cfg"]["lots"],
              "2025 ruin", row["y2025"]["ruin_date"], "2026", round(r26["final_equity"], 1),
              r26["ruin_date"], r26["harvest"], flush=True)

    # aussi : meilleure config 2025 qui n'a pas ruine, si elle existe et n'est pas deja choisie
    alive = [x for x in rows_sorted if not x["y2025"]["ruined"]]
    filt_src = chosen[0]["cfg"]
    filters = []
    for gate in (False, True):
        for sl in (0.0, 20.0, 100.0):
            cfg = dict(filt_src)
            cfg["regime_gate"] = gate
            cfg["basket_sl_usd"] = sl
            filters.append({"cfg": cfg, "y2025": book.run(2025, cfg), "y2026": book.run(2026, cfg)})
            print(" FILT", gate, sl, "25", filters[-1]["y2025"]["ruin_date"], "26", filters[-1]["y2026"]["ruin_date"], flush=True)

    # stage TF x periode, mecanique baseline, pour le tableau avant/apres
    stage_tf = []
    for tf in (1, 5, 15, 30, 60):
        for period in (30, 60, 120, 200):
            cfg = dict(BASE)
            cfg["tf"] = tf
            cfg["period"] = period
            # deja dans la grille
            match = next(x for x in rows if cfg_key(x["cfg"]) == cfg_key(cfg))
            stage_tf.append(match)

    out = {
        "note": (
            "Canal linreg dev 2.0 sur bougies fermees. Execution M1, spread PU Prime, "
            "swap BTC, commission 0. Lots arithmetiques 0.01+0.01 ou plats 0.01, max 6. "
            "Compte 500, ruine 250, cible 750. Choix sur 2025, lecture 2026 separee. "
            "Baseline demandee : M1 p120, 0.5 ATR, touch, median_80_be, sans filtre."
        ),
        "grid_n": len(rows),
        "survivors_2025": survivors,
        "baseline": {"cfg": BASE, "y2025": base_2025, "y2026": base_2026},
        "stage_tf_period": stage_tf,
        "top_atr_2025": [x for x in rows_sorted if x["cfg"]["spacing_mode"] == "atr"][:15],
        "top_pct_2025": [x for x in rows_sorted if x["cfg"]["spacing_mode"] == "pct"][:15],
        "chosen": chosen,
        "alive_2025_best": alive[:10],
        "filters": filters,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2, default=float)
    print("wrote", OUT, "survivors", survivors, flush=True)


if __name__ == "__main__":
    main()
