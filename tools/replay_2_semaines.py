#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rejoue les configs deja testees sur les 14 derniers jours de chaque fichier.

Lot 0,01 sauf grilles canal, qui gardent leur progression de lots.
Fenetre PU Prime : fichiers du depot, fin 15-16 decembre 2026.
Fenetre externe : fichiers Dukascopy/Binance, fin 29 decembre 2026.
Le classement melange ces fenetres : ce n'est pas la meme quinzaine.

    python3 tools/replay_2_semaines.py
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

from serie_strategies import (  # noqa: E402
    fam_btc_time, fam_daily, fam_gap, fam_intraday, fam_london, fam_orb,
    fam_squeeze, fam_tom, fam_vwap, load_markets,
)
import batterie_multi as BM  # noqa: E402
import us_open_first_candle as UO  # noqa: E402
from research.quant.csg_v2_sim import prepare_channel, simulate_csg  # noqa: E402
from research.quant.channel_grid import simulate_grid  # noqa: E402
from research.quant.data import load_btc_m1, load_btc_m5, load_nas_m5  # noqa: E402

OUT = os.path.join(RACINE, "docs", "resultats", "replay_2_semaines_20261230.json")
WINDOW = 14 * 86400
PUPRIME = {"BTCUSD", "NAS100.s"}
TRADABLE = {"BTCUSD", "NAS100.s", "XAUUSD", "US30", "GER40", "US500", "USTEC"}


def metrics(trades):
    eq = 1000.0
    peak = 1000.0
    dd = 0.0
    min_eq = 1000.0
    for tr in trades:
        eq += tr["pnl"]
        peak = max(peak, eq)
        min_eq = min(min_eq, eq)
        dd = max(dd, 0.0 if peak <= 0 else (peak - eq) / peak)
    n = len(trades)
    gp = sum(t["pnl"] for t in trades if t["pnl"] > 0)
    gl = -sum(t["pnl"] for t in trades if t["pnl"] <= 0)
    return {
        "n": n,
        "pf": (gp / gl) if gl > 0 else (99.0 if gp > 0 else 0.0),
        "net": eq - 1000.0,
        "max_dd_pct": 100.0 * dd,
        "min_equity": min_eq,
        "final_equity": eq,
    }


def day_in(day, t0, t1):
    ts = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()
    return t0 - 86400 <= ts <= t1 + 86400


def window_of(ts_last):
    return int(ts_last) - WINDOW, int(ts_last)


def add_row(rows, **kw):
    rows.append(kw)


def replay_families(mk, rows):
    jobs = []
    idx = [n for n in ("NAS100.s", "USTEC", "US500", "US30", "GER40") if n in mk]
    mom = idx + [n for n in ("BTCUSD", "XAUUSD", "BTCUSDT2024") if n in mk]
    for inst in mom:
        for mode in ("first30", "overnight", "agree"):
            jobs.append(("intraday_momentum", inst, mode,
                         lambda m, y, mode=mode: fam_intraday(m, y, mode, 1.0, "min")))
    for inst in [n for n in ("XAUUSD", "GER40", "EURUSD", "GBPUSD", "BTCUSD", "BTCUSDT2024") if n in mk]:
        for ex in ("opposite", "1r", "2r", "london", "ny"):
            jobs.append(("london_breakout", inst, ex,
                         lambda m, y, ex=ex: fam_london(m, y, ex, 1.0, "min")))
    for inst in idx + [n for n in ("BTCUSD", "XAUUSD") if n in mk]:
        for minutes in (5, 15, 30, 60):
            for vf in (False, True):
                jobs.append(("orb", inst, f"m{minutes}_{'vf' if vf else 'raw'}",
                             lambda m, y, minutes=minutes, vf=vf: fam_orb(m, y, minutes, vf, 1.0, "min")))
    for inst in idx + [n for n in ("XAUUSD",) if n in mk]:
        for mode in ("trend", "revert"):
            jobs.append(("vwap", inst, mode, lambda m, y, mode=mode: fam_vwap(m, y, mode, 1.0, "min")))
    for inst in idx:
        bucket = {"NAS100.s": 20, "USTEC": 20, "US500": 5, "US30": 40, "GER40": 20}[inst]
        for mode in ("fade", "continue"):
            for mult in (1.0, 2.0):
                jobs.append(("gap", inst, f"{mode}_x{mult}",
                             lambda m, y, mode=mode, bucket=bucket, mult=mult: fam_gap(m, y, mode, bucket * mult, 1.0, "min")))
    for inst in [n for n in ("BTCUSD", "BTCUSDT2024") if n in mk]:
        for mode in ("weekend", "us", "asia", "funding"):
            jobs.append(("btc_time", inst, mode, lambda m, y, mode=mode: fam_btc_time(m, y, mode, 1.0, "min")))
    for inst in mk:
        if inst == "BTCUSDT2024":
            continue
        for mode in ("don20", "don55", "ema", "mom1", "mom2", "mom3"):
            jobs.append(("daily_trend", inst, mode, lambda m, y, mode=mode: fam_daily(m, y, mode, 1.0, "min")))
    for inst in idx:
        for mode in ("tom", "preh"):
            jobs.append(("calendar", inst, mode, lambda m, y, mode=mode: fam_tom(m, y, mode, 1.0, "min")))
    for inst in mk:
        if inst == "BTCUSDT2024":
            continue
        for tf in (60, 240):
            jobs.append(("squeeze", inst, f"h{tf}", lambda m, y, tf=tf: fam_squeeze(m, y, tf, 1.0, "min")))

    for family, inst, variant, fn in jobs:
        mkt = mk[inst]
        t0, t1 = window_of(mkt.b["t"][-1])
        year = datetime.fromtimestamp(t1, timezone.utc).year
        try:
            trades = [tr for tr in fn(mkt, year, ) if day_in(tr["day"], t0, t1)]
        except Exception as exc:
            add_row(rows, source="serie", family=family, instrument=inst, variant=variant,
                    error=str(exc), net=0.0, n=0)
            continue
        m = metrics(trades)
        add_row(rows, source="serie", family=family, instrument=inst, variant=variant,
                data="puprime" if inst in PUPRIME else "externe",
                window_end=datetime.fromtimestamp(t1, timezone.utc).strftime("%Y-%m-%d"),
                lot="0.01", **m)
    print("families", len(jobs), flush=True)


def replay_battery(rows):
    loaded = {}
    for name in BM.INSTR:
        bars = BM.load_instrument(name)
        if bars is None:
            continue
        loaded[name] = bars
        print("BAT", name, len(bars), flush=True)
    for spec in BM.CATALOG:
        for inst in spec["instruments"]:
            if inst not in loaded or not spec["variants"]:
                continue
            bars = loaded[inst]
            meta = BM.INSTR[inst]
            t0, t1 = window_of(bars.t[-1])
            for vname, fn in spec["variants"]:
                try:
                    sigs = fn(bars)
                    res = BM.run_fixed(bars, sigs, meta, 1.0)
                except Exception as exc:
                    add_row(rows, source="batterie", family=spec["ea"], instrument=inst,
                            variant=vname, error=str(exc), net=0.0, n=0)
                    continue
                trades = [tr for tr in res["trades"] if t0 <= tr["t_out"] <= t1]
                m = metrics(trades)
                add_row(rows, source="batterie", family=spec["ea"], instrument=inst, variant=vname,
                        parity=spec["parity"],
                        data="puprime" if meta["src"] == "puprime" else "externe",
                        window_end=datetime.fromtimestamp(int(t1), timezone.utc).strftime("%Y-%m-%d"),
                        lot="0.01", **m)
        print("batterie", spec["ea"], flush=True)


def cfg_from_name(inst, name):
    for cfg in UO.configs_for(inst):
        if cfg["name"] == name:
            return cfg
    return None


def replay_us_open(rows):
    books = UO.build_books()
    path = os.path.join(RACINE, "docs", "resultats", "us_open_premiere_bougie_20261230.json")
    saved = json.load(open(path))
    day_cache = {}
    for inst, book in books.items():
        t0, t1 = window_of(book.t[-1])
        days = []
        seen = set()
        years = sorted({datetime.fromtimestamp(int(ts), timezone.utc).year for ts in book.t[-20000:]})
        for year in years:
            for day in UO.trading_days(book, year):
                ts = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()
                if t0 - 86400 <= ts <= t1 + 86400 and day not in seen:
                    seen.add(day)
                    days.append(day)
        day_cache[inst] = (days, t1)
        print("us days", inst, days[:1], days[-1:], flush=True)
    for r in saved["results"]:
        inst = r["instrument"]
        if inst not in books:
            continue
        book = books[inst]
        days, t1 = day_cache[inst]
        cfg = cfg_from_name(inst, r["cfg"])
        if cfg is None:
            continue
        fade = r.get("tag") == "fade"
        control = r.get("tag") == "control_0300"
        sim = UO.simulate(book, days, r["x"], cfg, 1.0, fade=fade, control=control)
        trades = sim.get("trades") or []
        m = metrics(trades)
        add_row(rows, source="us_open", family="us_open_first_candle", instrument=inst,
                variant=f"x{r['x']}_{r['cfg']}" + (f"_{r['tag']}" if r.get("tag") else ""),
                data="puprime" if inst in PUPRIME else "externe",
                window_end=datetime.fromtimestamp(int(t1), timezone.utc).strftime("%Y-%m-%d"),
                lot="0.01", **m)
    print("us_open", len(saved["results"]), flush=True)


def slice_bars(bars, t0, t1):
    return bars.slice_time(t0, t1)


def replay_csg(rows):
    m1 = load_btc_m1(include_2024=False)
    t1 = int(m1.t[-1])
    t0 = t1 - WINDOW
    warm = t0 - 10 * 86400
    sub = m1.slice_time(warm, t1)
    specs = []
    calib = json.load(open(os.path.join(RACINE, "docs", "resultats", "canal_scalp_grid_v2_calib_20261224.json")))
    specs.append(("csg_v2_baseline", calib["baseline"]["cfg"], 500.0, 250.0))
    for i, item in enumerate(calib.get("chosen") or []):
        specs.append((f"csg_v2_chosen_{i}", item["cfg"], 500.0, 250.0))
    for i, item in enumerate((calib.get("top_atr_2025") or [])[:3]):
        specs.append((f"csg_v2_atr_{i}", item["cfg"], 500.0, 250.0))
    for i, item in enumerate((calib.get("top_pct_2025") or [])[:3]):
        specs.append((f"csg_v2_pct_{i}", item["cfg"], 500.0, 250.0))
    x3 = json.load(open(os.path.join(RACINE, "docs", "resultats", "canal_scalp_grid_v2_x3_2000_20261224.json")))
    specs.append(("csg_v2_x3_baseline", x3["baseline"]["cfg"], 2000.0, 0.0))
    for i, item in enumerate(x3.get("chosen") or []):
        specs.append((f"csg_v2_x3_chosen_{i}", item["cfg"], 2000.0, 0.0))
    cache = {}
    for name, cfg, start, ruin in specs:
        key = (int(cfg["tf"]), int(cfg["period"]))
        if key not in cache:
            cache[key] = prepare_channel(sub, key[0], key[1])
        try:
            res = simulate_csg(sub, cfg, cache[key], start=start, ruin=ruin if ruin else 1.0)
        except Exception as exc:
            add_row(rows, source="csg", family="CANAL_SCALP_GRID_V2", instrument="BTCUSD",
                    variant=name, error=str(exc), net=0.0, n=0)
            continue
        # baskets closed inside the 14-day window
        baskets = [b for b in res.get("baskets", []) if t0 <= b.get("t_out", 0) <= t1]
        trades = [{"pnl": b["pnl"]} for b in baskets]
        m = metrics(trades)
        add_row(rows, source="csg", family="CANAL_SCALP_GRID_V2", instrument="BTCUSD", variant=name,
                data="puprime", lot=cfg.get("lots", "arith"), start=start,
                window_end=datetime.fromtimestamp(t1, timezone.utc).strftime("%Y-%m-%d"),
                note="lots de la grille, pas 0,01 fixe", **m)
        print("csg", name, m["n"], round(m["net"], 1), flush=True)


def replay_wide(rows):
    wide = json.load(open(os.path.join(RACINE, "docs", "resultats", "canal_martingale_wide_20261224.json")))
    chosen = wide.get("chosen_2025") or []
    books = {
        "BTCUSD": (load_btc_m5(include_2024=False), 1.0, -34.9718, 0.0),
        "NAS100.s": (load_nas_m5(include_2024=False), 1.0, -5.7591, 1.1322),
    }
    for inst, (bars, value, sw_l, sw_s) in books.items():
        t1 = int(bars.t[-1])
        t0 = t1 - WINDOW
        sub = bars.slice_time(t0 - 15 * 86400, t1)
        for i, item in enumerate(chosen[:4]):
            cfg = item["cfg"]
            try:
                res = simulate_grid(
                    sub, int(cfg["tf"]), cfg["kind"], int(cfg["period"]), cfg["entry"], cfg["exit"],
                    float(cfg["mult"]), int(cfg["layers"]), float(cfg["spacing"]),
                    500.0, value_per_price=value, swap_long=sw_l, swap_short=sw_s,
                    regime_gate=bool(cfg.get("regime_gate")),
                    step_mult=float(cfg.get("step_mult", 1.0)),
                    spacing_dollar=float(cfg.get("spacing_dollar", 0.0)),
                )
            except Exception as exc:
                add_row(rows, source="wide", family="CanalMartingaleCalib", instrument=inst,
                        variant=f"wide_{i}", error=str(exc), net=0.0, n=0)
                continue
            baskets = res.get("baskets") or res.get("trades") or []
            trades = []
            for b in baskets:
                t_out = b.get("t_out") or b.get("t")
                if t_out is None or t0 <= int(t_out) <= t1:
                    trades.append({"pnl": float(b["pnl"])})
            m = metrics(trades)
            add_row(rows, source="wide", family="CanalMartingaleCalib", instrument=inst,
                    variant=f"wide_{i}", data="puprime", lot="martingale",
                    window_end=datetime.fromtimestamp(t1, timezone.utc).strftime("%Y-%m-%d"),
                    note="lots martingale, compte de depart 500 dans le simulateur", **m)
            print("wide", inst, i, m["n"], round(m["net"], 1), flush=True)


def replay_opening(rows):
    path = os.path.join(RACINE, "docs", "resultats", "opening_candle_breakout_20261230.json")
    if not os.path.exists(path):
        print("opening json absent", flush=True)
        return
    import opening_candle_breakout as OC
    mk = load_markets()
    saved = json.load(open(path))
    # heatmap rows only, stop opposite target 1R, plus the ladder
    cells = list(saved.get("rows") or []) + list(saved.get("ladder") or [])
    for r in cells:
        inst = r["instrument"]
        if inst not in mk:
            continue
        mkt = mk[inst]
        t1 = int(mkt.b["t"][-1])
        t0 = t1 - WINDOW
        year = datetime.fromtimestamp(t1, timezone.utc).year
        packed = OC.run_cell(mkt, year, r["tf"], r["wick"], r["method"], r.get("stop", "opposite"),
                             r.get("target", "1"), r["session"], 1.0)
        trades = []
        if packed:
            trades = [tr for tr in packed["trades"] if day_in(tr["day"], t0, t1)]
        m = metrics(trades)
        add_row(rows, source="opening_candle", family="opening_candle_breakout", instrument=inst,
                variant=f"tf{r['tf']}_{'wick' if r['wick'] else 'body'}_{r['method']}_{r.get('stop','opposite')}_{r.get('target','1')}_{r['session']}",
                data="puprime" if inst in PUPRIME else "externe",
                window_end=datetime.fromtimestamp(t1, timezone.utc).strftime("%Y-%m-%d"),
                lot="0.01", **m)
    print("opening", len(cells), flush=True)


def main():
    rows = []
    mk = load_markets()
    replay_families(mk, rows)
    replay_battery(rows)
    replay_us_open(rows)
    replay_csg(rows)
    replay_wide(rows)
    replay_opening(rows)
    ranked = sorted([r for r in rows if not r.get("error")], key=lambda r: r.get("net", 0.0), reverse=True)
    tradable = [r for r in ranked if r.get("instrument") in TRADABLE and r.get("instrument") != "USTEC"]
    out = {
        "note": "Quatorze derniers jours de chaque fichier. Lot 0,01 sauf grilles. Fenetres PU Prime et externes differentes.",
        "n": len(rows),
        "top15": ranked[:15],
        "top_tradable": tradable[:15],
        "rows": rows,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, default=float)
    print("wrote", OUT, "rows", len(rows), flush=True)
    for r in ranked[:15]:
        print(round(r["net"], 2), r["n"], r["source"], r["instrument"], r["family"], r["variant"], flush=True)


if __name__ == "__main__":
    main()
