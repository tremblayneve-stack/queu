#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rejoue chaque preset QRE avec la logique de QueuReplayEdge.mq5.

Entree stop : si la barre ouvre deja au-dela du niveau, le fill est l'open
(plus le spread a l'achat). Sinon le fill est le niveau, comme le backtest.
Sorties : meme walk que l'etude, stop avant objectif, puis fin de seance.

    python3 tools/verif_qre_presets.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "tools"))

from serie_strategies import (  # noqa: E402
    HOLIDAYS, LON, NY, load_markets, pnl_of, resample, walk,
)
from opening_candle_breakout import find_entry, opening_range  # noqa: E402

OUT = os.path.join(RACINE, "docs", "resultats", "verif_qre_presets_20261230.json")


def stats(trades, lot_scale):
    eq = 1000.0
    peak = 1000.0
    dd = 0.0
    wins = losses = 0
    gp = gl = 0.0
    for tr in trades:
        pnl = tr["pnl"] * lot_scale
        eq += pnl
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
        if pnl > 0:
            wins += 1
            gp += pnl
        else:
            losses += 1
            gl += -pnl
    n = wins + losses
    return {
        "trades": n,
        "wins": wins,
        "losses": losses,
        "pf": (gp / gl) if gl > 0 else (99.0 if gp > 0 else 0.0),
        "net": eq - 1000.0,
        "worst_dd_usd": dd,
        "min_equity": min(1000.0, eq) if n == 0 else None,
    }


def finish_min(trades, lot_scale, packed):
    eq = 1000.0
    mn = 1000.0
    for tr in trades:
        eq += tr["pnl"] * lot_scale
        mn = min(mn, eq)
    packed["min_equity"] = mn
    return packed


def stop_fill(mkt, i, side, level, spread_x):
    sp = float(mkt.b["s"][i]) * spread_x
    op = float(mkt.b["o"][i])
    if side > 0:
        # Buy stop : gap au-dessus du niveau, fill a l'open + spread.
        if op > level:
            return op + sp
        return level + sp
    # Sell stop : gap sous le niveau, fill a l'open. Sinon au niveau, bid.
    if op < level:
        return op
    return level


def london_trades(mkt, year, exit_mode, lot):
    b = mkt.b
    trades = []
    seen = set()
    for ts in b["t"]:
        day = mkt.local(int(ts), LON).strftime("%Y-%m-%d")
        if day in seen or not day.startswith(str(year)):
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
        side = 0
        entry_i = None
        for i in range(i8, len(b["t"])):
            if b["t"][i] >= t_end:
                break
            if b["h"][i] > hi:
                side, entry_i = 1, i
                break
            if b["l"][i] < lo:
                side, entry_i = -1, i
                break
        if side == 0:
            continue
        level = hi if side > 0 else lo
        entry = stop_fill(mkt, entry_i, side, level, 1.0)
        sl = lo if side > 0 else hi
        if side > 0 and sl >= entry:
            continue
        if side < 0 and sl <= entry:
            continue
        risk = abs(entry - sl)
        tp = None
        if exit_mode == "2r":
            tp = entry + side * 2.0 * risk
        px, why = walk(mkt, entry_i, side, entry, sl, tp, t_end, 1.0, lot)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": why})
    return trades


PROTECT_ATR = 2.0


def hold_exit(mkt, t_open, t_close, side, entry, sl):
    b = mkt.b
    last = None
    for i in range(len(b["t"])):
        ts = int(b["t"][i])
        if ts < t_open:
            continue
        if ts >= t_close:
            break
        last = i
        hi, lo = float(b["h"][i]), float(b["l"][i])
        sp = float(b["s"][i])
        hit = lo <= sl if side > 0 else hi + sp >= sl
        if hit:
            return sl, "sl"
    if last is None:
        return entry, "none"
    return float(b["c"][last]) if side > 0 else float(b["c"][last]) + float(b["s"][last]), "time"


def daily_trades(mkt, year, n, lot):
    d = resample(mkt.b, 1440)
    trades = []
    for i in range(max(n + 2, 15), len(d["c"]) - 1):
        day = datetime.fromtimestamp(int(d["t"][i]), timezone.utc).strftime("%Y-%m-%d")
        if not day.startswith(str(year)):
            continue
        side = 0
        if d["c"][i] > d["h"][i - n:i].max():
            side = 1
        elif d["c"][i] < d["l"][i - n:i].min():
            side = -1
        if side == 0:
            continue
        atr = float(np.mean(d["h"][i - 13:i + 1] - d["l"][i - 13:i + 1]))
        if atr <= 0:
            continue
        sp = float(d["s"][i + 1])
        entry = float(d["o"][i + 1]) + (sp if side > 0 else 0.0)
        sl = entry - side * PROTECT_ATR * atr
        t_open = int(d["t"][i + 1])
        px, why = hold_exit(mkt, t_open, t_open + 86400, side, entry, sl)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": why})
    return trades


def squeeze_trades(mkt, year, tf, lot):
    b = resample(mkt.b, tf)
    trades = []
    n = 20
    step = tf * 60
    for i in range(n + 2, len(b["c"]) - 1):
        day = datetime.fromtimestamp(int(b["t"][i]), timezone.utc).strftime("%Y-%m-%d")
        if not day.startswith(str(year)):
            continue
        window = b["c"][i - n:i]
        mid = float(window.mean())
        sd = float(window.std())
        atr = float(np.mean(b["h"][i - n:i] - b["l"][i - n:i]))
        if sd <= 0 or atr <= 0 or not (2 * sd < 1.5 * atr):
            continue
        side = 0
        if b["c"][i] > mid + 2 * sd:
            side = 1
        elif b["c"][i] < mid - 2 * sd:
            side = -1
        if side == 0:
            continue
        prot = float(np.mean(b["h"][i - 13:i + 1] - b["l"][i - 13:i + 1]))
        if prot <= 0:
            continue
        sp = float(b["s"][i + 1])
        entry = float(b["o"][i + 1]) + (sp if side > 0 else 0.0)
        sl = entry - side * PROTECT_ATR * prot
        t_open = int(b["t"][i + 1])
        px, why = hold_exit(mkt, t_open, t_open + step, side, entry, sl)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": why})
    return trades


def open_trades(mkt, year, lot):
    trades = []
    days = []
    seen = set()
    for ts in mkt.b["t"]:
        day = mkt.local(int(ts), NY).strftime("%Y-%m-%d")
        if day in seen or not day.startswith(str(year)):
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
        found = find_entry(mkt, rng, "reint_either", 1, 120, 1.0)
        if not found:
            continue
        i, side, level = found
        entry = stop_fill(mkt, i, side, level, 1.0)
        sl = rng["lo"] if side > 0 else rng["hi"]
        if side > 0 and sl >= entry:
            continue
        if side < 0 and sl <= entry:
            continue
        px, why = walk(mkt, i, side, entry, sl, None, rng["t_close"], 1.0, lot)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": why})
    return trades


def drop_gold_fillers(mkt):
    """Retire les bougies plates Dukascopy des heures ou l'or est ferme.

    Le fichier brut n'est pas modifie. MT5 ne cree pas de bougie sans tick.
    Une minute plate pendant la seance ouverte est conservee : sans volume,
    elle peut etre un vrai tick au meme prix.
    """
    b = mkt.b
    t, o, h, l, c = b["t"], b["o"], b["h"], b["l"], b["c"]
    flat = (o == h) & (h == l) & (l == c)
    keep = np.ones(len(t), dtype=bool)
    for i in range(len(t)):
        if not flat[i]:
            continue
        dt = datetime.fromtimestamp(int(t[i]), timezone.utc)
        closed = False
        if dt.weekday() == 5:
            closed = True
        elif dt.weekday() == 6 and dt.hour < 22:
            closed = True
        elif dt.weekday() <= 3 and dt.hour == 21:
            closed = True
        elif (dt.month, dt.day) in ((1, 1), (12, 25)):
            closed = True
        if closed:
            keep[i] = False
    n_drop = int((~keep).sum())
    mkt.b = {k: v[keep] for k, v in b.items()}
    mkt.idx = {int(ts): i for i, ts in enumerate(mkt.b["t"])}
    print("gold fillers dropped", n_drop, "kept", int(keep.sum()), flush=True)
    return n_drop


def btc_as_utc(mkt):
    """Les timestamps PU Prime sont l'heure serveur. Serveur = New York + 7 h."""
    conv = mkt.b.copy()
    out_t = []
    for ts in mkt.b["t"]:
        ny = datetime.fromtimestamp(int(ts) - 7 * 3600, timezone.utc).replace(tzinfo=NY)
        out_t.append(int(ny.timestamp()))
    conv["t"] = np.asarray(out_t, dtype=mkt.b["t"].dtype)
    mkt.b = conv
    mkt.clock = "utc"
    mkt.idx = {int(ts): i for i, ts in enumerate(conv["t"])}
    return mkt


def main():
    mk = load_markets()
    if "XAUUSD" in mk:
        drop_gold_fillers(mk["XAUUSD"])
    if "BTCUSD" in mk:
        btc_as_utc(mk["BTCUSD"])
    presets = [
        ("QRE_XAUUSD_london_ny", "XAUUSD", 0.01, lambda m, y: london_trades(m, y, "ny", 0.01)),
        ("QRE_XAUUSD_london_2r", "XAUUSD", 0.01, lambda m, y: london_trades(m, y, "2r", 0.01)),
        ("QRE_GER40_london_ny", "GER40", 0.37, lambda m, y: london_trades(m, y, "ny", 0.37)),
        ("QRE_BTCUSD_london_ny", "BTCUSD", 0.03, lambda m, y: london_trades(m, y, "ny", 0.03)),
        ("QRE_XAUUSD_don20", "XAUUSD", 0.01, lambda m, y: daily_trades(m, y, 20, 0.01)),
        ("QRE_XAUUSD_squeeze_h4", "XAUUSD", 0.03, lambda m, y: squeeze_trades(m, y, 240, 0.03)),
        ("QRE_XAUUSD_open_reint", "XAUUSD", 0.05, lambda m, y: open_trades(m, y, 0.05)),
    ]
    out = {"note": "Logique EA : stop au niveau, gap rempli a l'open. Lot du preset. Compte de reference 1000 $.", "presets": []}
    for name, inst, lot, fn in presets:
        row = {"preset": name, "instrument": inst, "lot": lot, "years": {}}
        years = (2025, 2026) if inst == "BTCUSD" else (2024, 2025, 2026)
        for year in years:
            trades = fn(mk[inst], year)
            packed = finish_min(trades, 1.0, stats(trades, 1.0))
            row["years"][str(year)] = packed
            print(name, year, packed, flush=True)
        out["presets"].append(row)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2, default=float)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
