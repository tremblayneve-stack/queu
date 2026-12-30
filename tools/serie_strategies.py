#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Neuf familles simples. Choix 2025, lecture 2026, stress, 2024 si disponible.

Compte 1 000 $. Deux tailles : lot 0,01 et risque 0,5 % avec plancher 0,01.
Horloge PU Prime : open US a 16:30 serveur. Donnees externes : fuseaux IANA.

    python3 tools/serie_strategies.py
"""
from __future__ import annotations

import csv
import gzip
import json
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RACINE, "docs", "resultats", "serie_strategies_20261230.json")
NY = ZoneInfo("America/New_York")
LON = ZoneInfo("Europe/London")
BER = ZoneInfo("Europe/Berlin")
START = 1000.0

HOLIDAYS = {
    "2024-01-01", "2024-01-15", "2024-02-19", "2024-03-29", "2024-05-27", "2024-06-19",
    "2024-07-04", "2024-09-02", "2024-11-28", "2024-12-25",
    "2025-01-01", "2025-01-09", "2025-01-20", "2025-02-17", "2025-04-18", "2025-05-26",
    "2025-06-19", "2025-07-04", "2025-09-01", "2025-11-27", "2025-12-25",
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19",
    "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
}


def load_any(path, point, spread_price=None):
    t, o, h, l, c, v, sp = [], [], [], [], [], [], []
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as f:
        first = f.readline()
        delim = ";" if ";" in first else ","
        puprime = "spread" in first and delim == ";"
        if not (first[:1].isdigit() or first.lower().startswith("timestamp")):
            pass
        else:
            f.seek(0)
        for line in f:
            p = line.strip().split(delim)
            if len(p) < 5 or not p[0][:1].isdigit():
                continue
            if p[0].isdigit() and len(p[0]) > 11:
                ts = int(p[0]) // 1000
            else:
                ts = int(datetime.strptime(p[0], "%Y.%m.%d %H:%M").replace(tzinfo=timezone.utc).timestamp())
            t.append(ts); o.append(float(p[1])); h.append(float(p[2])); l.append(float(p[3])); c.append(float(p[4]))
            if puprime and len(p) >= 7:
                v.append(float(p[5])); sp.append(float(p[6]) * point)
            else:
                v.append(float(p[5]) if len(p) > 5 and delim == ";" else 1.0)
                sp.append(spread_price if spread_price is not None else 0.0)
    return {k: np.asarray(x) for k, x in zip("tohlcvs", (t, o, h, l, c, v, sp))}


def resample(b, minutes):
    step = minutes * 60
    bucket = (b["t"] // step) * step
    cuts = np.flatnonzero(np.r_[True, bucket[1:] != bucket[:-1]])
    ends = np.r_[cuts[1:], len(b["t"])]
    out = {k: [] for k in "tohlcvs"}
    for a, z in zip(cuts, ends):
        out["t"].append(int(bucket[a])); out["o"].append(b["o"][a])
        out["h"].append(b["h"][a:z].max()); out["l"].append(b["l"][a:z].min())
        out["c"].append(b["c"][z - 1]); out["v"].append(b["v"][a:z].sum()); out["s"].append(b["s"][z - 1])
    return {k: np.asarray(v) for k, v in out.items()}


class Mkt:
    def __init__(self, name, bars, clock, value, spread_hint):
        self.name = name
        self.b = bars
        self.clock = clock  # server7 or utc
        self.value = value
        self.spread_hint = spread_hint
        self.idx = {int(ts): i for i, ts in enumerate(bars["t"])}

    def local(self, ts, tz):
        if self.clock == "server7" and tz is NY:
            # server = NY + 7h, verified on NAS volume
            return datetime.fromtimestamp(int(ts) - 7 * 3600, timezone.utc).replace(tzinfo=NY)
        return datetime.fromtimestamp(int(ts), timezone.utc).astimezone(tz)

    def epoch_local(self, day, hh, mm, tz):
        y, m, d = map(int, day.split("-"))
        if self.clock == "server7" and tz is NY:
            # 09:30 NY -> 16:30 server
            server_h = hh + 7
            return int(datetime(y, m, d, server_h, mm, tzinfo=timezone.utc).timestamp())
        local = datetime(y, m, d, hh, mm, tzinfo=tz)
        return int(local.timestamp())


def days_of(mkt, year, tz=NY):
    seen = []
    prev = None
    for ts in mkt.b["t"]:
        day = mkt.local(ts, tz).strftime("%Y-%m-%d")
        if day == prev or not day.startswith(str(year)):
            continue
        prev = day
        wd = datetime.strptime(day, "%Y-%m-%d").weekday()
        if wd >= 5 or day in HOLIDAYS:
            continue
        seen.append(day)
    return seen


def bar_at(mkt, epoch):
    i = mkt.idx.get(int(epoch))
    return i


def walk(mkt, i_entry, side, entry, sl, tp, exit_epoch, spread_x, lot):
    b = mkt.b
    for i in range(i_entry, len(b["t"])):
        if b["t"][i] > exit_epoch:
            px = float(b["o"][i]) if side > 0 else float(b["o"][i]) + float(b["s"][i]) * spread_x
            return px, "time"
        hi, lo = float(b["h"][i]), float(b["l"][i])
        sp = float(b["s"][i]) * spread_x
        hit_sl = lo <= sl if side > 0 else hi + sp >= sl
        if hit_sl:
            return sl, "sl"
        if tp is not None:
            hit_tp = hi >= tp if side > 0 else lo + sp <= tp
            if hit_tp:
                return tp, "tp"
    px = float(b["c"][-1])
    return px, "eod"


def pack(trades):
    eq = START
    peak = START
    dd = 0.0
    for tr in trades:
        eq += tr["pnl"]
        peak = max(peak, eq)
        dd = max(dd, 0 if peak <= 0 else (peak - eq) / peak)
        tr["equity"] = eq
    n = len(trades)
    wins = sum(1 for t in trades if t["pnl"] > 0)
    gp = sum(t["pnl"] for t in trades if t["pnl"] > 0)
    gl = -sum(t["pnl"] for t in trades if t["pnl"] <= 0)
    return {
        "n": n, "wins": wins, "losses": n - wins,
        "winrate": 100.0 * wins / n if n else 0.0,
        "pf": gp / gl if gl > 0 else (99.0 if gp > 0 else 0.0),
        "net": eq - START, "max_dd_pct": 100.0 * dd, "peak_equity": peak, "final_equity": eq,
        "trades": trades,
    }


def size_lot(mkt, risk_price, mode):
    if mode == "min":
        return 0.01
    # 0.5% of 1000 = $5, floor at 0.01
    if risk_price <= 0:
        return 0.01
    raw = 5.0 / (risk_price * mkt.value)
    lot = np.floor(raw / 0.01) * 0.01
    return float(max(0.01, lot))


def pnl_of(mkt, side, entry, exit_px, lot):
    return side * (exit_px - entry) * lot * mkt.value


# ---------- families: each returns list of trade dicts for one year ----------

def fam_intraday(mkt, year, mode, spread_x, size):
    trades = []
    b = mkt.b
    for day in days_of(mkt, year):
        t_open = mkt.epoch_local(day, 9, 30, NY)
        t_30 = t_open + 30 * 60
        t_1530 = mkt.epoch_local(day, 15, 30, NY)
        t_close = mkt.epoch_local(day, 16, 0, NY)
        i0, i30, i15, ic = bar_at(mkt, t_open), bar_at(mkt, t_30), bar_at(mkt, t_1530), bar_at(mkt, t_close)
        if None in (i0, i30, i15, ic) or i30 <= i0:
            continue
        r_first = float(b["c"][i30 - 1] - b["o"][i0])
        # overnight: previous close proxy = bar before open
        r_on = float(b["o"][i0] - b["c"][i0 - 1]) if i0 > 0 else 0.0
        side = 0
        if mode == "first30":
            side = 1 if r_first > 0 else (-1 if r_first < 0 else 0)
        elif mode == "overnight":
            side = 1 if r_on > 0 else (-1 if r_on < 0 else 0)
        else:
            if r_first > 0 and r_on > 0:
                side = 1
            elif r_first < 0 and r_on < 0:
                side = -1
        if side == 0:
            continue
        sp = float(b["s"][i15]) * spread_x
        entry = float(b["o"][i15]) + (sp if side > 0 else 0.0)
        risk = abs(float(b["h"][i0:i30].max() - b["l"][i0:i30].min())) or sp
        lot = size_lot(mkt, risk, size)
        px, why = walk(mkt, i15, side, entry, entry - side * risk, None, t_close, spread_x, lot)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": why})
    return trades


def fam_london(mkt, year, exit_mode, spread_x, size):
    trades = []
    b = mkt.b
    for day in days_of(mkt, year, LON):
        t0 = mkt.epoch_local(day, 0, 0, LON)
        t7 = mkt.epoch_local(day, 7, 0, LON)
        t8 = mkt.epoch_local(day, 8, 0, LON)
        t_end = mkt.epoch_local(day, 16, 0, LON) if exit_mode != "ny" else mkt.epoch_local(day, 16, 0, NY)
        i0, i7, i8 = bar_at(mkt, t0), bar_at(mkt, t7), bar_at(mkt, t8)
        if None in (i0, i7, i8) or i7 <= i0:
            continue
        hi = float(b["h"][i0:i7].max()); lo = float(b["l"][i0:i7].min())
        rng = hi - lo
        if rng <= 0:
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
        sp = float(b["s"][entry_i]) * spread_x
        entry = (hi + sp) if side > 0 else lo
        sl = lo if side > 0 else hi
        risk = abs(entry - sl)
        tp = None
        if exit_mode == "1r":
            tp = entry + side * risk
        elif exit_mode == "2r":
            tp = entry + side * 2 * risk
        lot = size_lot(mkt, risk, size)
        px, why = walk(mkt, entry_i, side, entry, sl, tp, t_end, spread_x, lot)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": why})
    return trades


def fam_orb(mkt, year, minutes, vol_filter, spread_x, size):
    trades = []
    b = mkt.b
    # ATR proxy: median range of prior day bars is expensive; use previous day range
    prev_range = None
    for day in days_of(mkt, year):
        t_open = mkt.epoch_local(day, 9, 30, NY)
        t_endr = t_open + minutes * 60
        t_close = mkt.epoch_local(day, 16, 0, NY)
        i0, i1 = bar_at(mkt, t_open), bar_at(mkt, t_endr)
        if None in (i0, i1) or i1 <= i0:
            continue
        hi = float(b["h"][i0:i1].max()); lo = float(b["l"][i0:i1].min())
        rng = hi - lo
        day_hi = float(b["h"][i0:min(i0 + 400, len(b["t"]))].max())
        day_lo = float(b["l"][i0:min(i0 + 400, len(b["t"]))].min())
        if vol_filter and prev_range:
            if rng < 0.3 * prev_range or rng > 1.8 * prev_range:
                prev_range = day_hi - day_lo
                continue
        prev_range = max(day_hi - day_lo, 1e-9)
        side = 0
        entry_i = None
        for i in range(i1, len(b["t"])):
            if b["t"][i] >= t_close:
                break
            if b["h"][i] > hi:
                side, entry_i = 1, i
                break
            if b["l"][i] < lo:
                side, entry_i = -1, i
                break
        if not side:
            continue
        sp = float(b["s"][entry_i]) * spread_x
        entry = hi + sp if side > 0 else lo
        sl = lo if side > 0 else hi
        risk = abs(entry - sl)
        lot = size_lot(mkt, risk, size)
        px, why = walk(mkt, entry_i, side, entry, sl, entry + side * risk, t_close, spread_x, lot)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": why})
    return trades


def fam_vwap(mkt, year, mode, spread_x, size):
    trades = []
    b = mkt.b
    for day in days_of(mkt, year):
        t_open = mkt.epoch_local(day, 9, 30, NY)
        t_10 = mkt.epoch_local(day, 10, 0, NY)
        t_close = mkt.epoch_local(day, 16, 0, NY)
        i0, i10 = bar_at(mkt, t_open), bar_at(mkt, t_10)
        if None in (i0, i10):
            continue
        # session VWAP up to 10:00, volume or 1
        slc = slice(i0, i10)
        tp = (b["h"][slc] + b["l"][slc] + b["c"][slc]) / 3.0
        vol = b["v"][slc]
        vwap = float(np.sum(tp * vol) / max(np.sum(vol), 1e-9))
        px10 = float(b["c"][i10 - 1])
        side = 0
        if mode == "trend":
            side = 1 if px10 > vwap else -1
        else:
            # reversion if extended > 0.15% from vwap
            if px10 > vwap * 1.0015:
                side = -1
            elif px10 < vwap * 0.9985:
                side = 1
        if side == 0:
            continue
        sp = float(b["s"][i10]) * spread_x
        entry = float(b["o"][i10]) + (sp if side > 0 else 0)
        risk = abs(px10 - vwap) or sp
        lot = size_lot(mkt, risk, size)
        px, why = walk(mkt, i10, side, entry, entry - side * max(risk, sp), None, t_close, spread_x, lot)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": why})
    return trades


def fam_gap(mkt, year, mode, bucket, spread_x, size):
    trades = []
    b = mkt.b
    prev_close = None
    for day in days_of(mkt, year):
        t_open = mkt.epoch_local(day, 9, 30, NY)
        t_close = mkt.epoch_local(day, 16, 0, NY)
        i0, ic = bar_at(mkt, t_open), bar_at(mkt, t_close)
        if None in (i0, ic):
            continue
        op = float(b["o"][i0])
        if prev_close is None:
            prev_close = float(b["c"][ic])
            continue
        gap = op - prev_close
        prev_close = float(b["c"][ic])
        if abs(gap) < bucket:
            continue
        side = 1 if gap > 0 else -1
        if mode == "fade":
            side = -side
        sp = float(b["s"][i0]) * spread_x
        entry = op + (sp if side > 0 else 0)
        risk = abs(gap)
        lot = size_lot(mkt, risk, size)
        px, why = walk(mkt, i0, side, entry, entry - side * risk, None, t_close, spread_x, lot)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": why})
    return trades


def fam_btc_time(mkt, year, mode, spread_x, size):
    trades = []
    b = mkt.b
    if mode == "weekend":
        # buy Friday close, sell Monday open: use server clock day
        for i in range(1, len(b["t"]) - 1):
            dt = datetime.fromtimestamp(int(b["t"][i]), timezone.utc)
            if not str(dt.year) == str(year):
                continue
            if dt.weekday() == 4 and dt.hour == 21 and dt.minute == 0:
                entry = float(b["c"][i])
                # exit Monday 00:00
                j = i + 1
                while j < len(b["t"]) and datetime.fromtimestamp(int(b["t"][j]), timezone.utc).weekday() != 0:
                    j += 1
                if j >= len(b["t"]):
                    break
                px = float(b["o"][j])
                lot = 0.01
                trades.append({"pnl": pnl_of(mkt, 1, entry, px, lot), "day": dt.strftime("%Y-%m-%d"), "why": "weekend"})
        return trades
    # session returns: Asia 00-08 UTC, US 13:30-20:00 UTC, funding hours
    for day in days_of(mkt, year):
        if mode == "us":
            t0 = mkt.epoch_local(day, 9, 30, NY)
            t1 = mkt.epoch_local(day, 16, 0, NY)
        elif mode == "asia":
            y, m, d = map(int, day.split("-"))
            t0 = int(datetime(y, m, d, 0, 0, tzinfo=timezone.utc).timestamp())
            t1 = int(datetime(y, m, d, 8, 0, tzinfo=timezone.utc).timestamp())
        else:
            # funding window: 15 min after 00/08/16 UTC, direction = prior hour sign
            y, m, d = map(int, day.split("-"))
            for hh in (0, 8, 16):
                t0 = int(datetime(y, m, d, hh, 0, tzinfo=timezone.utc).timestamp())
                i0 = bar_at(mkt, t0)
                if i0 is None or i0 < 12:
                    continue
                side = 1 if b["c"][i0 - 1] > b["c"][i0 - 12] else -1
                sp = float(b["s"][i0]) * spread_x
                entry = float(b["o"][i0]) + (sp if side > 0 else 0)
                px = float(b["c"][min(i0 + 15, len(b["c"]) - 1)])
                trades.append({"pnl": pnl_of(mkt, side, entry, px, 0.01), "day": day, "why": "fund"})
            continue
        i0, i1 = bar_at(mkt, t0), bar_at(mkt, t1)
        if None in (i0, i1):
            continue
        sp = float(b["s"][i0]) * spread_x
        entry = float(b["o"][i0]) + sp
        px = float(b["c"][i1])
        trades.append({"pnl": pnl_of(mkt, 1, entry, px, 0.01), "day": day, "why": mode})
    return trades


def fam_daily(mkt, year, mode, spread_x, size):
    d = resample(mkt.b, 1440)
    trades = []
    c, h, l = d["c"], d["h"], d["l"]
    for i in range(130, len(c)):
        day = datetime.fromtimestamp(int(d["t"][i]), timezone.utc).strftime("%Y-%m-%d")
        if not day.startswith(str(year)):
            continue
        side = 0
        if mode.startswith("don"):
            n = 20 if mode == "don20" else 55
            if c[i] > h[i - n:i].max():
                side = 1
            elif c[i] < l[i - n:i].min():
                side = -1
        elif mode == "ema":
            # causal EMA cross
            def ema(x, n):
                a = 2 / (n + 1)
                e = x[0]
                out = []
                for v in x:
                    e = a * v + (1 - a) * e
                    out.append(e)
                return out
            # compute only up to i via slices is slow; use simple means as proxy? Use EMA properly once.
            pass
        else:
            lb = {"mom1": 21, "mom2": 63, "mom3": 126}[mode]
            side = 1 if c[i] > c[i - lb] else -1
        if mode == "ema":
            # one-pass later; placeholder replaced below
            continue
        if side == 0 or i + 1 >= len(c):
            continue
        sp = float(d["s"][i + 1]) * spread_x
        entry = float(d["o"][i + 1]) + (sp if side > 0 else 0)
        px = float(d["c"][i + 1])
        risk = float(np.mean(h[i - 14:i] - l[i - 14:i]))
        lot = size_lot(mkt, risk, size)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": mode})
    if mode == "ema":
        ef = es = None
        af, ass = 2 / 21, 2 / 51
        for i in range(len(c)):
            ef = c[i] if ef is None else af * c[i] + (1 - af) * ef
            es = c[i] if es is None else ass * c[i] + (1 - ass) * es
            day = datetime.fromtimestamp(int(d["t"][i]), timezone.utc).strftime("%Y-%m-%d")
            if i < 60 or not day.startswith(str(year)) or i + 1 >= len(c):
                prev = (ef, es)
                continue
            # cross using previous stored
        # simpler second pass
        ef = np.copy(c); es = np.copy(c)
        for i in range(1, len(c)):
            ef[i] = af * c[i] + (1 - af) * ef[i - 1]
            es[i] = ass * c[i] + (1 - ass) * es[i - 1]
        trades = []
        for i in range(60, len(c) - 1):
            day = datetime.fromtimestamp(int(d["t"][i]), timezone.utc).strftime("%Y-%m-%d")
            if not day.startswith(str(year)):
                continue
            side = 0
            if ef[i - 1] <= es[i - 1] and ef[i] > es[i]:
                side = 1
            elif ef[i - 1] >= es[i - 1] and ef[i] < es[i]:
                side = -1
            if side == 0:
                continue
            sp = float(d["s"][i + 1]) * spread_x
            entry = float(d["o"][i + 1]) + (sp if side > 0 else 0)
            px = float(d["c"][i + 1])
            risk = float(np.mean(h[i - 14:i] - l[i - 14:i]))
            lot = size_lot(mkt, max(risk, 1e-9), size)
            trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": mode})
    return trades


def fam_tom(mkt, year, mode, spread_x, size):
    d = resample(mkt.b, 1440)
    trades = []
    dates = [datetime.fromtimestamp(int(ts), timezone.utc) for ts in d["t"]]
    for i in range(1, len(d["c"]) - 1):
        day = dates[i].strftime("%Y-%m-%d")
        if not day.startswith(str(year)):
            continue
        take = False
        if mode == "tom":
            # last calendar day of month or first 3
            nxt = dates[i + 1]
            take = dates[i].month != nxt.month or dates[i].day <= 3
        else:
            take = day in HOLIDAYS or (i + 1 < len(dates) and dates[i + 1].strftime("%Y-%m-%d") in HOLIDAYS)
        if not take:
            continue
        sp = float(d["s"][i]) * spread_x
        entry = float(d["o"][i]) + sp
        px = float(d["c"][i])
        trades.append({"pnl": pnl_of(mkt, 1, entry, px, 0.01), "day": day, "why": mode})
    return trades


def fam_squeeze(mkt, year, tf, spread_x, size):
    b = resample(mkt.b, tf)
    c, h, l = b["c"], b["h"], b["l"]
    trades = []
    n = 20
    for i in range(n + 2, len(c) - 1):
        day = datetime.fromtimestamp(int(b["t"][i]), timezone.utc).strftime("%Y-%m-%d")
        if not day.startswith(str(year)):
            continue
        window = c[i - n:i]
        mid = window.mean()
        sd = window.std()
        atr = np.mean(h[i - n:i] - l[i - n:i])
        if sd <= 0 or atr <= 0:
            continue
        bb_w = 2 * sd
        kc_w = 1.5 * atr
        prev_squeeze = bb_w < kc_w
        if not prev_squeeze:
            continue
        side = 0
        if c[i] > mid + 2 * sd:
            side = 1
        elif c[i] < mid - 2 * sd:
            side = -1
        if side == 0:
            continue
        sp = float(b["s"][i + 1]) * spread_x
        entry = float(b["o"][i + 1]) + (sp if side > 0 else 0)
        px = float(b["c"][i + 1])
        lot = size_lot(mkt, atr, size)
        trades.append({"pnl": pnl_of(mkt, side, entry, px, lot), "day": day, "why": "sq"})
    return trades


def load_markets():
    mk = {}
    nas = load_any(os.path.join(RACINE, "docs/donnees/NAS100_s_M5.csv.gz"), 0.01)
    mk["NAS100.s"] = Mkt("NAS100.s", nas, "server7", 1.0, 2.3)
    btc = load_any(os.path.join(RACINE, "docs/donnees/BTCUSD_M1.csv.gz"), 0.01)
    mk["BTCUSD"] = Mkt("BTCUSD", btc, "server7", 1.0, 17.0)
    ext = os.path.join(RACINE, "docs/donnees/externes")
    specs = [
        ("USTEC", "USTEC_M1_DUKASCOPY.csv.gz", "USTEC_M5", 2.3, 1.0),
        ("US500", "US500_M1_DUKASCOPY.csv.gz", None, 0.6, 1.0),
        ("US30", "US30_M1_DUKASCOPY.csv.gz", None, 2.5, 1.0),
        ("GER40", "GER40_M1_DUKASCOPY.csv.gz", None, 1.8, 1.0),
        ("XAUUSD", "XAUUSD_M1_DUKASCOPY.csv.gz", None, 0.30, 100.0),
        ("XAGUSD", "XAGUSD_M1_DUKASCOPY.csv.gz", "XAGUSD_M5_DUKASCOPY.csv.gz", 0.03, 5000.0),
        ("ETHUSD", "ETHUSD_M1_DUKASCOPY.csv.gz", "ETHUSD_M5_DUKASCOPY.csv.gz", 1.5, 1.0),
        ("EURUSD", "EURUSD_M1_DUKASCOPY.csv.gz", "EURUSD_M5_DUKASCOPY.csv.gz", 0.00013, 100000.0),
        ("GBPUSD", "GBPUSD_M1_DUKASCOPY.csv.gz", "GBPUSD_M5_DUKASCOPY.csv.gz", 0.00015, 100000.0),
        ("USDJPY", "USDJPY_M1_DUKASCOPY.csv.gz", "USDJPY_M5_DUKASCOPY.csv.gz", 0.014, 1000.0),
        ("BTCUSDT2024", "BTCUSDT_M1_2024_BINANCE.csv.gz", None, 17.0, 1.0),
    ]
    for name, m1, m5, spr, val in specs:
        p1 = os.path.join(ext, m1)
        p5 = os.path.join(ext, m5) if m5 else None
        path = p1 if os.path.exists(p1) else p5
        if not path or not os.path.exists(path):
            print("MISSING", name, flush=True)
            continue
        point = {"XAGUSD": 0.001, "EURUSD": 0.00001, "GBPUSD": 0.00001, "USDJPY": 0.001}.get(name, 0.01)
        bars = load_any(path, point, spr)
        mk[name] = Mkt(name, bars, "utc", val, spr)
        print("LOAD", name, len(bars["t"]), os.path.basename(path), flush=True)
    return mk


def score_variant(fn, mkt, years, size="min"):
    out = {}
    for year in years:
        for tag, sx in (("base", 1.0), ("stress", 1.5)):
            if tag == "stress" and year != 2026 and not (year == 2024 and mkt.name.endswith("2024")):
                continue
            trades = fn(mkt, year, sx, size)
            packed = pack(trades)
            packed.pop("trades")
            out[f"y{year}_{tag}"] = packed
    return out


def main():
    mk = load_markets()
    rows = []

    def add(family, inst, variant, fn):
        if inst not in mk:
            return
        years = [2024, 2025, 2026]
        if inst in ("NAS100.s", "BTCUSD"):
            years = [2025, 2026]
        if inst == "BTCUSDT2024":
            years = [2024]
        res = score_variant(fn, mk[inst], years, "min")
        rows.append({"family": family, "instrument": inst, "variant": variant, "size": "min", **res})
        print(family, inst, variant, {k: (v["n"], round(v["pf"], 2), round(v["net"], 1)) for k, v in res.items()}, flush=True)

    idx = [n for n in ("NAS100.s", "USTEC", "US500", "US30", "GER40") if n in mk]
    mom_inst = idx + [n for n in ("BTCUSD", "XAUUSD", "BTCUSDT2024") if n in mk]
    for inst in mom_inst:
        for mode in ("first30", "overnight", "agree"):
            add("intraday_momentum", inst, mode, lambda m, y, sx, sz, mode=mode: fam_intraday(m, y, mode, sx, sz))
    for inst in [n for n in ("XAUUSD", "GER40", "EURUSD", "GBPUSD", "BTCUSD", "BTCUSDT2024") if n in mk]:
        for ex in ("opposite", "1r", "2r", "london", "ny"):
            add("london_breakout", inst, ex, lambda m, y, sx, sz, ex=ex: fam_london(m, y, ex, sx, sz))
    for inst in idx + [n for n in ("BTCUSD", "XAUUSD") if n in mk]:
        for minutes in (5, 15, 30, 60):
            for vf in (False, True):
                add("orb", inst, f"m{minutes}_{'vf' if vf else 'raw'}",
                    lambda m, y, sx, sz, minutes=minutes, vf=vf: fam_orb(m, y, minutes, vf, sx, sz))
    for inst in idx + [n for n in ("XAUUSD",) if n in mk]:
        for mode in ("trend", "revert"):
            add("vwap", inst, mode, lambda m, y, sx, sz, mode=mode: fam_vwap(m, y, mode, sx, sz))
    for inst in idx:
        bucket = {"NAS100.s": 20, "USTEC": 20, "US500": 5, "US30": 40, "GER40": 20}[inst]
        for mode in ("fade", "continue"):
            for mult in (1.0, 2.0):
                add("gap", inst, f"{mode}_x{mult}",
                    lambda m, y, sx, sz, mode=mode, bucket=bucket, mult=mult: fam_gap(m, y, mode, bucket * mult, sx, sz))
    for inst in [n for n in ("BTCUSD", "BTCUSDT2024") if n in mk]:
        for mode in ("weekend", "us", "asia", "funding"):
            add("btc_time", inst, mode, lambda m, y, sx, sz, mode=mode: fam_btc_time(m, y, mode, sx, sz))
    daily_inst = [n for n in mk if n != "BTCUSDT2024"]
    for inst in daily_inst:
        for mode in ("don20", "don55", "ema", "mom1", "mom2", "mom3"):
            add("daily_trend", inst, mode, lambda m, y, sx, sz, mode=mode: fam_daily(m, y, mode, sx, sz))
    for inst in idx:
        for mode in ("tom", "preh"):
            add("calendar", inst, mode, lambda m, y, sx, sz, mode=mode: fam_tom(m, y, mode, sx, sz))
    for inst in daily_inst:
        for tf in (60, 240):
            add("squeeze", inst, f"h{tf}", lambda m, y, sx, sz, tf=tf: fam_squeeze(m, y, tf, sx, sz))

    # selection: 2025 PF>1, neighbor variant PF>1, then 2026 and stress and 2024
    selected = []
    groups = {}
    for r in rows:
        groups.setdefault((r["family"], r["instrument"]), []).append(r)
    for key, grp in groups.items():
        for i, r in enumerate(grp):
            y25 = r.get("y2025_base")
            if not y25 or y25["n"] < 20 or y25["pf"] <= 1:
                continue
            neigh = any(
                0 <= j < len(grp) and grp[j].get("y2025_base") and grp[j]["y2025_base"]["pf"] > 1
                for j in (i - 1, i + 1)
            )
            if not neigh:
                continue
            y26 = r.get("y2026_base")
            st = r.get("y2026_stress")
            y24 = r.get("y2024_base")
            passed = bool(
                y26 and st and y26["pf"] > 1 and st["pf"] > 1 and y26["net"] > 0 and y26["max_dd_pct"] <= 25
                and (y24 is None or (y24["pf"] > 1 and y24["net"] > 0))
            )
            # PU Prime has no 2024: require the external proxy year only when present
            selected.append({**{k: r[k] for k in r if not k.startswith("y") or True}, "plateau": True, "pass": passed})

    out = {
        "note": "Lot 0,01. Choix 2025 avec voisin de grille. 2026, stress x1,5, 2024 si disponible. PU Prime sans 2024.",
        "n_rows": len(rows),
        "selected": selected,
        "n_pass": sum(1 for s in selected if s["pass"]),
        "rows": rows,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, default=float)
    print("wrote", OUT, "pass", out["n_pass"], flush=True)


if __name__ == "__main__":
    main()
