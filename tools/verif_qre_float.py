#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Equite flottante minute par minute des presets QRE sur un compte partage.

    python3 tools/verif_qre_float.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "tools"))

from serie_strategies import HOLIDAYS, LON, NY, load_markets, pnl_of, resample  # noqa: E402
from opening_candle_breakout import find_entry, opening_range  # noqa: E402
from verif_qre_presets import btc_as_utc, drop_gold_fillers, stop_fill  # noqa: E402

OUT = os.path.join(RACINE, "docs", "resultats", "verif_qre_float_20261231.json")
START = 1000.0
FLOOR = 400.0


def walk_i(mkt, i_entry, side, entry, sl, tp, exit_epoch, spread_x):
    b = mkt.b
    for i in range(i_entry, len(b["t"])):
        if b["t"][i] > exit_epoch:
            px = float(b["o"][i]) if side > 0 else float(b["o"][i]) + float(b["s"][i]) * spread_x
            return i, px
        hi, lo = float(b["h"][i]), float(b["l"][i])
        sp = float(b["s"][i]) * spread_x
        if (lo <= sl) if side > 0 else (hi + sp >= sl):
            return i, sl
        if tp is not None and ((hi >= tp) if side > 0 else (lo + sp <= tp)):
            return i, tp
    return len(b["t"]) - 1, float(b["c"][-1])


def add_trade(trades, mkt, name, side, entry, exit_px, lot, i_in, i_out):
    trades.append({
        "name": name, "sym": mkt.name, "side": side, "entry": entry, "exit": exit_px,
        "lot": lot, "value": mkt.value, "i_in": i_in, "i_out": i_out,
        "t_in": int(mkt.b["t"][i_in]), "t_out": int(mkt.b["t"][i_out]),
        "pnl": pnl_of(mkt, side, entry, exit_px, lot),
    })


def london(mkt, year, exit_mode, lot, spread_x, name):
    b = mkt.b
    trades = []
    seen = set()
    years = (year,) if year else (2024, 2025, 2026)
    for ts in b["t"]:
        day = mkt.local(int(ts), LON).strftime("%Y-%m-%d")
        if day in seen or not day.startswith(tuple(str(y) for y in years)):
            continue
        seen.add(day)
        wd = datetime.strptime(day, "%Y-%m-%d").weekday()
        if wd >= 5 or day in HOLIDAYS:
            continue
        t0 = mkt.epoch_local(day, 0, 0, LON)
        t7 = mkt.epoch_local(day, 7, 0, LON)
        t8 = mkt.epoch_local(day, 8, 0, LON)
        t_end = mkt.epoch_local(day, 16, 0, NY) if exit_mode == "ny" else mkt.epoch_local(day, 16, 0, LON)
        i0, i7, i8 = mkt.idx.get(t0), mkt.idx.get(t7), mkt.idx.get(t8)
        if None in (i0, i7, i8) or i7 <= i0:
            continue
        hi = float(b["h"][i0:i7].max())
        lo = float(b["l"][i0:i7].min())
        if hi <= lo:
            continue
        side = entry_i = 0
        for i in range(i8, len(b["t"])):
            if b["t"][i] >= t_end:
                break
            if b["h"][i] > hi:
                side, entry_i = 1, i
                break
            if b["l"][i] < lo:
                side, entry_i = -1, i
                break
        if not side:
            continue
        level = hi if side > 0 else lo
        entry = stop_fill(mkt, entry_i, side, level, spread_x)
        sl = lo if side > 0 else hi
        if (side > 0 and sl >= entry) or (side < 0 and sl <= entry):
            continue
        risk = abs(entry - sl)
        tp = entry + side * 2.0 * risk if exit_mode == "2r" else None
        i_out, px = walk_i(mkt, entry_i, side, entry, sl, tp, t_end, spread_x)
        add_trade(trades, mkt, name, side, entry, px, lot, entry_i, i_out)
    return trades


def hold_i(mkt, t_open, t_close, side, sl, spread_x):
    b = mkt.b
    last = None
    for i in range(len(b["t"])):
        ts = int(b["t"][i])
        if ts < t_open:
            continue
        if ts >= t_close:
            break
        last = i
        sp = float(b["s"][i]) * spread_x
        if (b["l"][i] <= sl) if side > 0 else (b["h"][i] + sp >= sl):
            return i, sl
    if last is None:
        return None, None
    px = float(b["c"][last]) if side > 0 else float(b["c"][last]) + float(b["s"][last]) * spread_x
    return last, px


def daily(mkt, year, lot, spread_x, name):
    d = resample(mkt.b, 1440)
    trades = []
    years = (year,) if year else (2024, 2025, 2026)
    n = 20
    for i in range(max(n + 2, 15), len(d["c"]) - 1):
        day = datetime.fromtimestamp(int(d["t"][i]), timezone.utc).strftime("%Y-%m-%d")
        if not any(day.startswith(str(y)) for y in years):
            continue
        side = 1 if d["c"][i] > d["h"][i - n:i].max() else (-1 if d["c"][i] < d["l"][i - n:i].min() else 0)
        if not side:
            continue
        atr = float(np.mean(d["h"][i - 13:i + 1] - d["l"][i - 13:i + 1]))
        if atr <= 0:
            continue
        sp = float(d["s"][i + 1]) * spread_x
        entry = float(d["o"][i + 1]) + (sp if side > 0 else 0.0)
        sl = entry - side * 2.0 * atr
        t_open = int(d["t"][i + 1])
        i_out, px = hold_i(mkt, t_open, t_open + 86400, side, sl, spread_x)
        if i_out is None:
            continue
        i_in = int(np.searchsorted(mkt.b["t"], t_open, side="left"))
        if i_in >= len(mkt.b["t"]):
            continue
        add_trade(trades, mkt, name, side, entry, px, lot, i_in, i_out)
    return trades


def squeeze(mkt, year, lot, spread_x, name):
    b = resample(mkt.b, 240)
    trades = []
    years = (year,) if year else (2024, 2025, 2026)
    n = 20
    for i in range(n + 2, len(b["c"]) - 1):
        day = datetime.fromtimestamp(int(b["t"][i]), timezone.utc).strftime("%Y-%m-%d")
        if not any(day.startswith(str(y)) for y in years):
            continue
        window = b["c"][i - n:i]
        mid = float(window.mean())
        sd = float(window.std())
        atr = float(np.mean(b["h"][i - n:i] - b["l"][i - n:i]))
        if sd <= 0 or atr <= 0 or not (2 * sd < 1.5 * atr):
            continue
        side = 1 if b["c"][i] > mid + 2 * sd else (-1 if b["c"][i] < mid - 2 * sd else 0)
        if not side:
            continue
        prot = float(np.mean(b["h"][i - 13:i + 1] - b["l"][i - 13:i + 1]))
        if prot <= 0:
            continue
        sp = float(b["s"][i + 1]) * spread_x
        entry = float(b["o"][i + 1]) + (sp if side > 0 else 0.0)
        sl = entry - side * 2.0 * prot
        t_open = int(b["t"][i + 1])
        i_out, px = hold_i(mkt, t_open, t_open + 14400, side, sl, spread_x)
        if i_out is None:
            continue
        i_in = int(np.searchsorted(mkt.b["t"], t_open, side="left"))
        if i_in >= len(mkt.b["t"]):
            continue
        add_trade(trades, mkt, name, side, entry, px, lot, i_in, i_out)
    return trades


def opens(mkt, year, lot, spread_x, name):
    trades = []
    years = (year,) if year else (2024, 2025, 2026)
    seen = set()
    days = []
    for ts in mkt.b["t"]:
        day = mkt.local(int(ts), NY).strftime("%Y-%m-%d")
        if day in seen or not any(day.startswith(str(y)) for y in years):
            continue
        seen.add(day)
        wd = datetime.strptime(day, "%Y-%m-%d").weekday()
        if wd >= 5 or day in HOLIDAYS:
            continue
        days.append(day)
    for day in days:
        rng = opening_range(mkt, day, 1, False, "us")
        if rng is None:
            continue
        found = find_entry(mkt, rng, "reint_either", 1, 120, spread_x)
        if not found:
            continue
        i, side, level = found
        entry = stop_fill(mkt, i, side, level, spread_x)
        sl = rng["lo"] if side > 0 else rng["hi"]
        if (side > 0 and sl >= entry) or (side < 0 and sl <= entry):
            continue
        i_out, px = walk_i(mkt, i, side, entry, sl, None, rng["t_close"], spread_x)
        add_trade(trades, mkt, name, side, entry, px, lot, i, i_out)
    return trades


def mark(trades, markets, spread_x):
    """Balayage des barres. Le pire flottant d'une barre utilise le prix adverse."""
    events = []
    for tr in trades:
        events.append((tr["t_in"], 0, tr))
        events.append((tr["t_out"], 1, tr))
    events.sort(key=lambda e: (e[0], e[1]))
    # index prix par symbole
    px = {name: mkt.b for name, mkt in markets.items()}
    eq_closed = START
    peak = START
    min_eq = START
    max_dd = 0.0
    open_tr = []
    ei = 0
    # timeline = union des timestamps des symboles utilises
    stamps = np.unique(np.concatenate([markets[s].b["t"] for s in markets]))
    # pointer par symbole
    ptr = {s: 0 for s in markets}
    for ts in stamps:
        ts = int(ts)
        while ei < len(events) and events[ei][0] <= ts and events[ei][1] == 0:
            open_tr.append(events[ei][2])
            ei += 1
        # Les sorties de cette barre sont marquees apres le pire flottant,
        # puis le P&L cloture est pris sur le prix de sortie.
        closing = []
        while ei < len(events) and events[ei][0] <= ts and events[ei][1] == 1:
            closing.append(events[ei][2])
            ei += 1
        floating = 0.0
        adverse = 0.0
        for tr in open_tr:
            b = px[tr["sym"]]
            j = ptr[tr["sym"]]
            while j + 1 < len(b["t"]) and int(b["t"][j + 1]) <= ts:
                j += 1
            ptr[tr["sym"]] = j
            if int(b["t"][j]) > ts:
                continue
            sp = float(b["s"][j]) * spread_x
            if tr["side"] > 0:
                floating += (float(b["c"][j]) - tr["entry"]) * tr["lot"] * tr["value"]
                adverse += (float(b["l"][j]) - tr["entry"]) * tr["lot"] * tr["value"]
            else:
                floating += (tr["entry"] - (float(b["c"][j]) + sp)) * tr["lot"] * tr["value"]
                adverse += (tr["entry"] - (float(b["h"][j]) + sp)) * tr["lot"] * tr["value"]
        eq = eq_closed + floating
        eq_adv = eq_closed + adverse
        peak = max(peak, eq)
        min_eq = min(min_eq, eq_adv)
        max_dd = max(max_dd, peak - eq_adv)
        for tr in closing:
            if tr in open_tr:
                open_tr.remove(tr)
                eq_closed += tr["pnl"]
    wins = sum(1 for t in trades if t["pnl"] > 0)
    return {
        "trades": len(trades),
        "wins": wins,
        "losses": len(trades) - wins,
        "net": eq_closed - START,
        "min_equity": min_eq,
        "peak_equity": peak,
        "dd_usd": max_dd,
        "dd_pct_peak": 100.0 * max_dd / peak if peak else 0.0,
        "floor_ok": min_eq >= FLOOR,
    }


def build(mk, year, spread_x, ger_lot):
    gold = mk["XAUUSD"]
    out = {
        "xau_ny": london(gold, year, "ny", 0.01, spread_x, "xau_ny"),
        "xau_2r": london(gold, year, "2r", 0.01, spread_x, "xau_2r"),
        "ger": london(mk["GER40"], year, "ny", ger_lot, spread_x, "ger"),
        "btc": london(mk["BTCUSD"], year, "ny", 0.03, spread_x, "btc") if year != 2024 else [],
        "don": daily(gold, year, 0.01, spread_x, "don"),
        "sq": squeeze(gold, year, 0.03, spread_x, "sq"),
        "open": opens(gold, year, 0.05, spread_x, "open"),
    }
    if year is None:
        out["btc"] = london(mk["BTCUSD"], None, "ny", 0.03, spread_x, "btc")
    return out


def combo_trades(book, names):
    trades = []
    for n in names:
        trades.extend(book[n])
    return trades


def main():
    mk = load_markets()
    drop_gold_fillers(mk["XAUUSD"])
    btc_as_utc(mk["BTCUSD"])
    markets = {"XAUUSD": mk["XAUUSD"], "GER40": mk["GER40"], "BTCUSD": mk["BTCUSD"]}
    combos = {
        "all7": ["xau_ny", "xau_2r", "ger", "btc", "don", "sq", "open"],
        "gold_trio": ["xau_ny", "don", "sq"],
        "gold_sans_2r": ["xau_ny", "don", "sq", "open"],
        "gold_plus_ger01": ["xau_ny", "don", "sq", "ger"],
        "gold_plus_btc": ["xau_ny", "don", "sq", "btc"],
        "sans_open_btc": ["xau_ny", "xau_2r", "ger", "don", "sq"],
    }
    report = {"note": "Equite flottante, prix adverse de chaque barre M1. Or filtre. Depart 1000.", "runs": []}
    for spread_x, ger_lot, tag in ((1.0, 0.37, "base_ger037"), (1.0, 0.10, "base_ger010"), (1.5, 0.10, "stress_ger010")):
        for year in (2024, 2025, 2026, None):
            book = build(mk, year, spread_x, ger_lot)
            label = "continu" if year is None else str(year)
            for cname, names in combos.items():
                if cname == "gold_plus_ger01" and ger_lot != 0.10:
                    continue
                if "ger" in names and cname != "gold_plus_ger01" and ger_lot != 0.37 and tag.startswith("base"):
                    # all7 and sans_open use the ger lot of this pass
                    pass
                trades = combo_trades(book, names)
                stats = mark(trades, markets, spread_x)
                row = {"combo": cname, "period": label, "spread_x": spread_x, "ger_lot": ger_lot, **stats}
                report["runs"].append(row)
                print(tag, label, cname, {k: round(stats[k], 1) if isinstance(stats[k], float) else stats[k] for k in stats}, flush=True)
    with open(OUT, "w") as f:
        json.dump(report, f, indent=2)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
