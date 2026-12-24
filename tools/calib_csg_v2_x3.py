#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CANAL_SCALP_GRID_V2, lots x3, compte 2 000 $. 2025 choisit, 2026 confirme.

Lots demandes : 0.01, 0.03, 0.09, 0.27, 0.81, 2.43.
Ce n'est pas la formule de l'EA avec InpLotIncrement=0.01 et InpLotMult=3,
qui donnerait 0.01, 0.06, 0.27. La suite demandee s'obtient avec
InpLotIncrement=0 et InpLotMult=3.

Marge : les journaux du testeur du depot sont en levier 1:100. Un ajout est
refuse si la marge depasse l'equite. Stop-out suppose a 50 % de niveau de
marge, defaut MT5 : le niveau PU Prime n'est pas dans les fichiers.

    python3 tools/calib_csg_v2_x3.py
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

OUT = os.path.join(RACINE, "docs", "resultats", "canal_scalp_grid_v2_x3_2000_20261224.json")

START = 2000.0
HALF = 1000.0
WIPE = 0.0
TARGET = 3000.0
LEV = 100.0
STOPOUT = 0.50

BASE = {
    "tf": 1, "period": 120, "spacing_mode": "atr", "spacing": 0.5,
    "trigger": "touch", "exit": "median_80_be", "lots": "x3",
    "max_layers": 6, "regime_gate": False, "basket_sl_usd": 0.0,
    "leverage": LEV, "stopout": STOPOUT,
}


def metrics(sim, start):
    out = {k: sim[k] for k in sim if k not in ("baskets", "half")}
    out["net"] = sim["final_equity"] - start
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

    def run_half(self, year, cfg):
        sub, reg = self.year(year)
        ch = self.channel(year, cfg["tf"], cfg["period"])
        half = simulate_csg(sub, cfg, ch, start=START, ruin=HALF, regime=reg)
        return {
            "half": metrics(half, START),
            "harvest_half": harvest(half["baskets"], start=START, target=TARGET, ruin=HALF),
        }

    def run(self, year, cfg):
        sub, reg = self.year(year)
        ch = self.channel(year, cfg["tf"], cfg["period"])
        half = simulate_csg(sub, cfg, ch, start=START, ruin=HALF, regime=reg)
        wipe = simulate_csg(sub, cfg, ch, start=START, ruin=WIPE, regime=reg)
        h_half = harvest(half["baskets"], start=START, target=TARGET, ruin=HALF)
        # stop-out avant 0 $ compte comme ruine du cycle wipe
        wipe_baskets = list(wipe["baskets"])
        h_wipe = harvest(wipe_baskets, start=START, target=TARGET, ruin=WIPE)
        if wipe["ruined"] and wipe_baskets and wipe_baskets[-1].get("reason") == "stopout":
            if h_wipe["cycles"] == 0 or wipe["final_equity"] > WIPE:
                # le dernier cycle s'arrete au stop-out, meme si l'equite reste > 0
                eq = START
                wins = ruins = 0
                profits = []
                for b in wipe_baskets:
                    eq += b["pnl"]
                    if eq >= TARGET:
                        wins += 1
                        profits.append(eq - START)
                        eq = START
                    elif eq <= WIPE or b is wipe_baskets[-1]:
                        ruins += 1
                        profits.append(eq - START)
                        eq = START
                decided = wins + ruins
                h_wipe = {
                    "cycles": decided,
                    "p_win": (wins / decided) if decided else 0.0,
                    "p_ruin": (ruins / decided) if decided else 0.0,
                    "ev": float(sum(profits) / len(profits)) if profits else 0.0,
                    "wins": wins,
                    "ruins": ruins,
                    "open_equity": eq,
                    "stopout": True,
                }
        return {
            "half": metrics(half, START),
            "wipe": metrics(wipe, START),
            "harvest_half": h_half,
            "harvest_wipe": h_wipe,
        }


def rank_key(row):
    block = row["y2025"]
    h = block["half"]
    hv = block["harvest_half"]
    return (not h["ruined"], hv["ev"], h["net"], h["pf"])


def main():
    book = Book()
    print("baseline", flush=True)
    base = {"cfg": BASE, "y2025": book.run(2025, BASE), "y2026": book.run(2026, BASE)}
    print(" baseline 2025 half", base["y2025"]["half"]["ruin_date"], "wipe", base["y2025"]["wipe"]["ruin_date"], flush=True)
    print(" baseline 2026 half", base["y2026"]["half"]["ruin_date"], "wipe", base["y2026"]["wipe"]["ruin_date"], flush=True)

    spacings = [("atr", s) for s in (0.5, 1.0, 1.5, 2.0, 3.0)] + [("pct", s) for s in (0.5, 1.0, 1.5, 2.0, 3.0)]
    rows = []
    done = 0
    alive = 0
    for tf in (1, 5, 15, 30, 60):
        for period in (30, 60, 120, 200):
            for mode, sp in spacings:
                for trigger in ("touch", "close", "direct"):
                    for exit_mode in ("median_80_be", "median_100", "cible_1", "cible_2", "opposite"):
                        for layers in (4, 5, 6):
                            cfg = {
                                "tf": tf, "period": period, "spacing_mode": mode, "spacing": sp,
                                "trigger": trigger, "exit": exit_mode, "lots": "x3",
                                "max_layers": layers, "regime_gate": False, "basket_sl_usd": 0.0,
                                "leverage": LEV, "stopout": STOPOUT,
                            }
                            r = book.run_half(2025, cfg)
                            rows.append({"cfg": cfg, "y2025": r})
                            done += 1
                            if not r["half"]["ruined"]:
                                alive += 1
                            if done % 150 == 0:
                                print(" grid", done, "alive50", alive, "half", r["half"]["ruin_date"], flush=True)
            print(" tf", tf, "p", period, "done", done, "alive50", alive, flush=True)

    rows_sorted = sorted(rows, key=rank_key, reverse=True)

    def top(mode, k=3):
        out = []
        for row in rows_sorted:
            if row["cfg"]["spacing_mode"] != mode:
                continue
            out.append(row)
            if len(out) >= k:
                break
        return out

    chosen = []
    for row in top("atr") + top("pct"):
        r25 = book.run(2025, row["cfg"])
        r26 = book.run(2026, row["cfg"])
        chosen.append({"cfg": row["cfg"], "y2025": r25, "y2026": r26})
        print(" OOS", row["cfg"]["spacing_mode"], row["cfg"]["tf"], row["cfg"]["period"],
              row["cfg"]["spacing"], row["cfg"]["max_layers"], row["cfg"]["exit"],
              "2026 half", r26["half"]["ruin_date"], "pwin", r26["harvest_half"]["p_win"],
              "ev", round(r26["harvest_half"]["ev"], 1), flush=True)

    survivors = [x for x in rows if not x["y2025"]["half"]["ruined"]]
    oos_survivors = []
    for row in survivors:
        r25 = book.run(2025, row["cfg"])
        r26 = book.run(2026, row["cfg"])
        oos_survivors.append({"cfg": row["cfg"], "y2025": r25, "y2026": r26})
    print(" survivors 2025", len(survivors), "rescored", len(oos_survivors), flush=True)

    good = []
    for row in oos_survivors:
        for key in ("harvest_half", "harvest_wipe"):
            h = row["y2026"][key]
            if h["p_win"] >= 0.5 and h["ev"] > 0:
                good.append({"rule": key, "cfg": row["cfg"], "harvest": h})

    out = {
        "note": (
            "Lots x3 demandes : 0.01*3^k. Compte 2000. Ruine -50% a 1000, wipe a 0 ou stop-out. "
            "Recolte a 3000. Levier 1:100 d'apres les journaux du testeur. Stop-out 50% suppose. "
            "Canal sur bougies fermees, execution M1, spread et swap PU Prime, commission 0."
        ),
        "grid_n": len(rows),
        "alive_2025_half": alive,
        "baseline": base,
        "top_atr_2025": [{"cfg": x["cfg"], "y2025": x["y2025"]} for x in rows_sorted if x["cfg"]["spacing_mode"] == "atr"][:15],
        "top_pct_2025": [{"cfg": x["cfg"], "y2025": x["y2025"]} for x in rows_sorted if x["cfg"]["spacing_mode"] == "pct"][:15],
        "chosen": chosen,
        "survivors_oos": oos_survivors,
        "good_oos": good,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2, default=float)
    print("wrote", OUT, "good", len(good), flush=True)


if __name__ == "__main__":
    main()
