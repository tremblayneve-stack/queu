#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ajout des candidats serie 3 au set demo QRE, equite flottante M1.

Set de reference : xau_ny, ger 0.10, btc, don, sq, open.
    python3 tools/serie3_ajout_float.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "tools"))

from serie_strategies import load_markets, pnl_of, resample  # noqa: E402
from serie3_strategies import CPI, FOMC, NFP, day_slices, drop_closed_fillers  # noqa: E402
from verif_qre_float import add_trade, build, mark  # noqa: E402
from verif_qre_presets import btc_as_utc, drop_gold_fillers, london_trades  # noqa: E402

OUT = os.path.join(RACINE, "docs", "resultats", "serie3_ajout_float_20261231.json")
BASE = ["xau_ny", "ger", "btc", "don", "sq", "open"]


def m1_index(mkt, ts, side="left"):
    i = int(np.searchsorted(mkt.b["t"], ts, side=side))
    if i >= len(mkt.b["t"]):
        return len(mkt.b["t"]) - 1
    return i


def week_trades(mkt, lot, spread_x, year):
    b = mkt.b
    slices = day_slices(mkt)
    out = []
    for k in range(5, len(slices)):
        hi = float(b["h"][slices[k - 5][0]:slices[k - 1][1]].max())
        lo = float(b["l"][slices[k - 5][0]:slices[k - 1][1]].min())
        a, z = slices[k]
        y = datetime.fromtimestamp(int(b["t"][a]), timezone.utc).year
        if year and y != year:
            continue
        side = 0
        entry_i = None
        level = None
        for i in range(a, z):
            up = b["h"][i] > hi
            dn = b["l"][i] < lo
            if not up and not dn:
                continue
            broke_up = up and (not dn or b["o"][i] >= (hi + lo) / 2)
            side = 1 if broke_up else -1
            level = hi if broke_up else lo
            entry_i = i
            break
        if not side:
            continue
        sp = float(b["s"][entry_i]) * spread_x
        opn = float(b["o"][entry_i])
        if side > 0:
            entry = max(level, opn) + sp
        else:
            entry = min(level, opn)
        i_out = z - 1
        px = float(b["c"][i_out]) if side > 0 else float(b["c"][i_out]) + float(b["s"][i_out]) * spread_x
        add_trade(out, mkt, "week", side, entry, px, lot, entry_i, i_out)
    return out


def nr_trades(mkt, minutes, kind, lot, spread_x, year):
    d = resample(mkt.b, minutes)
    b = mkt.b
    n = 4 if kind == "nr4" else 7
    out = []
    step = minutes * 60
    for i in range(max(n, 2), len(d["c"]) - 2):
        rng = d["h"][i] - d["l"][i]
        prev = d["h"][i - n:i] - d["l"][i - n:i]
        if rng > prev.min():
            continue
        side = 0
        if d["h"][i + 1] > d["h"][i]:
            side = 1
        elif d["l"][i + 1] < d["l"][i]:
            side = -1
        if not side:
            continue
        t0 = int(d["t"][i + 1])
        y = datetime.fromtimestamp(t0, timezone.utc).year
        if year and y != year:
            continue
        i_in = m1_index(mkt, t0)
        i_out = m1_index(mkt, t0 + step, side="left") - 1
        if i_out <= i_in:
            i_out = min(i_in + 1, len(b["t"]) - 1)
        sp = float(d["s"][i + 1]) * spread_x
        level = float(d["h"][i] if side > 0 else d["l"][i])
        opn = float(d["o"][i + 1])
        entry = max(level, opn) + sp if side > 0 else min(level, opn)
        px = float(d["c"][i + 1]) if side > 0 else float(d["c"][i + 1]) + sp
        add_trade(out, mkt, kind, side, entry, px, lot, i_in, i_out)
    return out


def event_days():
    return set(CPI) | set(NFP) | set(FOMC)


def main():
    mk = load_markets()
    drop_gold_fillers(mk["XAUUSD"])
    btc_as_utc(mk["BTCUSD"])
    drop_closed_fillers(mk["BTCUSD"])
    markets = {"XAUUSD": mk["XAUUSD"], "GER40": mk["GER40"], "BTCUSD": mk["BTCUSD"]}
    report = {"note": "Ajout au set demo. Flottant adverse M1. GER40 0,10.", "runs": [], "avoid": []}

    for spread_x, tag in ((1.0, "base"), (1.5, "stress")):
        for year in (2024, 2025, 2026, None):
            book = build(mk, year, spread_x, 0.10)
            base = []
            for n in BASE:
                base.extend(book[n])
            label = "continu" if year is None else str(year)
            adds = {
                "base6": [],
                "plus_gold_week": week_trades(mk["XAUUSD"], 0.01, spread_x, year),
                "plus_gold_nr7": nr_trades(mk["XAUUSD"], 240, "nr7", 0.01, spread_x, year),
                "plus_btc_nr4": nr_trades(mk["BTCUSD"], 1440, "nr4", 0.01, spread_x, year) if year != 2024 else [],
            }
            if year is None:
                adds["plus_btc_nr4"] = nr_trades(mk["BTCUSD"], 1440, "nr4", 0.01, spread_x, None)
            for name, extra in adds.items():
                stats = mark(base + extra, markets, spread_x)
                row = {"combo": name, "period": label, "spread_x": spread_x, **stats}
                report["runs"].append(row)
                print(tag, label, name, {k: round(stats[k], 1) if isinstance(stats[k], float) else stats[k] for k in stats}, flush=True)

    # Filtre d'evitement macro sur le Londres or, sortie 16:00 NY.
    days = event_days()
    gold = mk["XAUUSD"]
    for year in (2024, 2025, 2026):
        trades = london_trades(gold, year, "ny", 0.01)
        kept = []
        skipped = []
        for tr in trades:
            # london_trades returns dicts; inspect keys once
            day = tr.get("day")
            if day is None:
                ts = tr.get("t_in") or tr.get("entry_time")
                day = datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y-%m-%d") if ts else ""
            (skipped if day in days else kept).append(tr)
        def net(ts):
            return float(sum(t["pnl"] for t in ts))
        row = {"year": year, "all": len(trades), "kept": len(kept), "skipped": len(skipped),
               "net_all": net(trades), "net_kept": net(kept), "net_skipped": net(skipped)}
        report["avoid"].append(row)
        print("avoid", row, flush=True)

    with open(OUT, "w") as f:
        json.dump(report, f, indent=2, default=float)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
