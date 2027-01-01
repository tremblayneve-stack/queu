#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Premiere bougie de l'open US, 09:30 America/New_York.

NAS100.s et BTCUSD PU Prime : l'horloge serveur reste 7 h devant New York
toute l'annee (pic de volume a 16:30 serveur, y compris les semaines ou
les DST US et EU different). Dukascopy et Binance sont en UTC et passent
par America/New_York.

    python3 tools/us_open_first_candle.py
"""
from __future__ import annotations

import csv
import gzip
import json
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RACINE, "docs", "resultats", "us_open_premiere_bougie_20261230.json")
NY = ZoneInfo("America/New_York")
BERLIN = ZoneInfo("Europe/Berlin")

# holidays and early closes, NYSE
HOLIDAYS = {
    "2024-01-01", "2024-01-15", "2024-02-19", "2024-03-29", "2024-05-27", "2024-06-19",
    "2024-07-04", "2024-09-02", "2024-11-28", "2024-12-25",
    "2025-01-01", "2025-01-09", "2025-01-20", "2025-02-17", "2025-04-18", "2025-05-26",
    "2025-06-19", "2025-07-04", "2025-09-01", "2025-11-27", "2025-12-25",
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19",
    "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
}
EARLY = {"2024-07-03", "2024-11-29", "2024-12-24", "2025-07-03", "2025-11-28", "2025-12-24",
         "2026-11-27", "2026-12-24"}

START = 1000.0
LOT = 0.01


def load_puprime_m1(path):
    t, o, h, l, c, sp = [], [], [], [], [], []
    with gzip.open(path, "rt") as f:
        f.readline()
        for line in f:
            p = line.strip().split(";")
            if len(p) < 7:
                continue
            # server clock stored as naive timestamp; treat as UTC epoch of that clock
            dt = datetime.strptime(p[0], "%Y.%m.%d %H:%M").replace(tzinfo=timezone.utc)
            t.append(int(dt.timestamp()))
            o.append(float(p[1])); h.append(float(p[2])); l.append(float(p[3])); c.append(float(p[4]))
            sp.append(float(p[6]) * 0.01)
    return map(np.asarray, (t, o, h, l, c, sp))


def load_puprime_m5(path):
    return load_puprime_m1(path)


def load_utc_csv(path, spread_price):
    t, o, h, l, c = [], [], [], [], []
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as f:
        sample = f.readline()
        delim = "," if "," in sample else ";"
        # header may be timestamp,open,... or temps_utc;...
        if sample.lower().startswith("timestamp") or sample.lower().startswith("temps"):
            pass
        else:
            f.seek(0)
        reader = csv.reader(f, delimiter=delim)
        for p in reader:
            if not p or not p[0][:1].isdigit():
                continue
            if p[0].isdigit() and len(p[0]) >= 12:
                ts = int(p[0]) // 1000
            else:
                ts = int(datetime.strptime(p[0], "%Y.%m.%d %H:%M").replace(tzinfo=timezone.utc).timestamp())
            t.append(ts)
            o.append(float(p[1])); h.append(float(p[2])); l.append(float(p[3])); c.append(float(p[4]))
    sp = np.full(len(t), spread_price)
    return np.asarray(t), np.asarray(o), np.asarray(h), np.asarray(l), np.asarray(c), sp


def resample(t, o, h, l, c, sp, minutes):
    if minutes == 1:
        return t, o, h, l, c, sp
    bucket = (t // (minutes * 60)) * (minutes * 60)
    cuts = np.flatnonzero(np.r_[True, bucket[1:] != bucket[:-1]])
    ends = np.r_[cuts[1:], len(t)]
    T, O, H, L, C, S = [], [], [], [], [], []
    for a, b in zip(cuts, ends):
        T.append(int(bucket[a])); O.append(o[a]); H.append(h[a:b].max()); L.append(l[a:b].min())
        C.append(c[b - 1]); S.append(sp[b - 1])
    return map(np.asarray, (T, O, H, L, C, S))


def atr_series(h, l, c, n=14):
    prev = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - prev), np.abs(l - prev)))
    out = np.full(len(c), np.nan)
    if len(c) < n:
        return out
    out[n - 1] = tr[:n].mean()
    for i in range(n, len(c)):
        out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def day_key_ny(ts_utc):
    return datetime.fromtimestamp(int(ts_utc), timezone.utc).astimezone(NY).strftime("%Y-%m-%d")


def open_utc_for_day(day, hour, minute, tz):
    y, m, d = map(int, day.split("-"))
    local = datetime(y, m, d, hour, minute, tzinfo=tz)
    return int(local.astimezone(timezone.utc).timestamp())


def server_open_epoch(day, hh, mm):
    y, m, d = map(int, day.split("-"))
    return int(datetime(y, m, d, hh, mm, tzinfo=timezone.utc).timestamp())


class Book:
    def __init__(self, name, t, o, h, l, c, sp, clock, value, open_hm, session_close_hm, tz):
        self.name = name
        self.t, self.o, self.h, self.l, self.c, self.sp = t, o, h, l, c, sp
        self.clock = clock  # 'server7' or 'utc'
        self.value = value  # $ per price unit per 1.00 lot
        self.open_hm = open_hm
        self.close_hm = session_close_hm
        self.tz = tz
        self.index = {int(ts): i for i, ts in enumerate(t)}

    def open_epoch(self, day):
        if self.clock == "server7":
            # 09:30 NY = 16:30 on the PU Prime server clock, every week in this sample
            return server_open_epoch(day, 16, 30)
        return open_utc_for_day(day, self.open_hm[0], self.open_hm[1], self.tz)

    def close_epoch(self, day):
        if self.clock == "server7":
            return server_open_epoch(day, 23, 0)  # 16:00 NY
        return open_utc_for_day(day, self.close_hm[0], self.close_hm[1], self.tz)

    def control_epoch(self, day):
        if self.clock == "server7":
            return server_open_epoch(day, 10, 0)  # 03:00 NY
        return open_utc_for_day(day, 3, 0, self.tz)


def first_candle(book, day, x_min, anchor):
    t0 = anchor
    t1 = anchor + x_min * 60
    i0 = book.index.get(t0)
    if i0 is None:
        return None
    # gather bars in [t0, t1)
    i = i0
    if int(book.t[i]) != t0:
        return None
    hi = book.h[i]; lo = book.l[i]; op = book.o[i]; cl = book.c[i]
    last = i
    i += 1
    while i < len(book.t) and book.t[i] < t1:
        hi = max(hi, book.h[i]); lo = min(lo, book.l[i]); cl = book.c[i]
        last = i
        i += 1
    step = int(book.t[1] - book.t[0]) if len(book.t) > 1 else 60
    if book.t[last] + step < t1:
        return None
    entry_i = last + 1
    if entry_i >= len(book.t):
        return None
    return {"o": float(op), "h": float(hi), "l": float(lo), "c": float(cl), "entry_i": entry_i, "i0": i0}


def simulate(book, days, x_min, cfg, spread_x, fade=False, control=False):
    trades = []
    equity = START
    peak = START
    max_dd = 0.0
    slip = cfg["slip"] * spread_x
    for day in days:
        anchor = book.control_epoch(day) if control else book.open_epoch(day)
        fc = first_candle(book, day, x_min, anchor)
        if fc is None:
            continue
        body = fc["c"] - fc["o"]
        rng = fc["h"] - fc["l"]
        if rng <= 0 or abs(body) < max(cfg["tick"], 0.05 * rng):
            continue
        side = 1 if body > 0 else -1
        if fade:
            side = -side
        # filters
        if cfg.get("atr_filter"):
            # ATR of prior 14 first-candles is expensive; use range vs recent M1 ATR at entry
            pass
        entry_i = fc["entry_i"]
        sp = float(book.sp[entry_i]) * spread_x
        raw_open = float(book.o[entry_i])
        if side > 0:
            entry = raw_open + sp + slip
        else:
            entry = raw_open - slip
        # stop
        if cfg["sl"] == "opposite":
            sl = fc["l"] if side > 0 else fc["h"]
        elif cfg["sl"] == "range":
            sl = entry - side * rng
        else:
            a0 = max(0, fc["i0"] - 14)
            atr = float(np.mean(book.h[a0:fc["i0"]] - book.l[a0:fc["i0"]])) if fc["i0"] > a0 else rng
            sl = entry - side * cfg["atr_mult"] * atr
        risk = abs(entry - sl)
        if risk <= cfg["tick"]:
            continue
        # filter range vs risk proxy
        if cfg.get("min_range") and rng < cfg["min_range"]:
            continue
        if cfg.get("max_range") and rng > cfg["max_range"]:
            continue

        close_t = book.close_epoch(day)
        exit_t = None
        if cfg["exit"] == "time":
            exit_t = int(book.t[entry_i]) + cfg["minutes"] * 60
        elif cfg["exit"] == "session":
            exit_t = close_t
        elif cfg["exit"] == "first_window":
            exit_t = anchor + cfg["minutes"] * 60

        tp = None
        if cfg["exit"] == "r":
            tp = entry + side * cfg["r"] * risk
        elif cfg["exit"] == "points":
            tp = entry + side * cfg["points"]

        # walk
        exit_px = None
        reason = None
        be = False
        partial_done = False
        partial_pnl = 0.0
        remain = 1.0
        trail = cfg["exit"] == "trail"
        best = entry
        i = entry_i
        while i < len(book.t) and book.t[i] <= close_t:
            hi = float(book.h[i]); lo = float(book.l[i]); op = float(book.o[i])
            spb = float(book.sp[i]) * spread_x
            # adverse first
            hit_sl = (lo <= sl) if side > 0 else (hi + spb >= sl)
            if hit_sl:
                exit_px = sl if side > 0 else sl
                reason = "sl"
                break
            # partial
            if cfg["exit"] == "split" and not partial_done:
                pt = entry + side * cfg["partial_r"] * risk
                hit_p = (hi >= pt) if side > 0 else (lo + spb <= pt)
                if hit_p:
                    px = pt
                    partial_pnl = side * (px - entry) * 0.5
                    remain = 0.5
                    partial_done = True
                    sl = entry  # break-even
                    be = True
            target = None
            if cfg["exit"] == "split" and partial_done:
                if cfg["runner"] == "session":
                    target = None
                else:
                    target = entry + side * cfg["runner_r"] * risk
            elif tp is not None:
                target = tp
            if target is not None:
                hit_tp = (hi >= target) if side > 0 else (lo + spb <= target)
                if hit_tp:
                    exit_px = target
                    reason = "tp"
                    break
            if trail:
                if side > 0:
                    best = max(best, hi)
                    sl = max(sl, best - risk)
                else:
                    best = min(best, lo)
                    sl = min(sl, best + risk)
            if exit_t is not None and book.t[i] >= exit_t:
                exit_px = op if side > 0 else op + spb
                reason = "time"
                break
            i += 1
        if exit_px is None:
            # session close
            j = min(i, len(book.t) - 1)
            exit_px = float(book.c[j]) if side > 0 else float(book.c[j]) + float(book.sp[j]) * spread_x
            reason = "session"
        pnl_price = partial_pnl + side * (exit_px - entry) * remain
        pnl = pnl_price * LOT * book.value
        r_mult = pnl_price / risk
        equity += pnl
        peak = max(peak, equity)
        dd = 0.0 if peak <= 0 else (peak - equity) / peak
        max_dd = max(max_dd, dd)
        trades.append({"day": day, "pnl": pnl, "r": r_mult, "side": side, "reason": reason, "equity": equity})
    return pack(trades, equity, peak, max_dd)


def pack(trades, equity, peak, max_dd):
    n = len(trades)
    wins = sum(1 for t in trades if t["pnl"] > 0)
    losses = n - wins
    gp = sum(t["pnl"] for t in trades if t["pnl"] > 0)
    gl = -sum(t["pnl"] for t in trades if t["pnl"] <= 0)
    rs = [t["r"] for t in trades]
    return {
        "n": n, "wins": wins, "losses": losses,
        "winrate": (100.0 * wins / n) if n else 0.0,
        "pf": (gp / gl) if gl > 0 else (99.0 if gp > 0 else 0.0),
        "net": equity - START,
        "max_dd_pct": 100.0 * max_dd,
        "peak_equity": peak,
        "final_equity": equity,
        "avg_r": float(np.mean(rs)) if rs else 0.0,
        "median_r": float(np.median(rs)) if rs else 0.0,
        "trades": trades,
    }


def trading_days(book, year):
    days = []
    # iterate unique NY dates present
    seen = set()
    for ts in book.t:
        if book.clock == "server7":
            # server clock epoch: NY date is server date, open is afternoon
            day = datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y-%m-%d")
        else:
            day = day_key_ny(ts)
        if day in seen or not day.startswith(str(year)):
            continue
        seen.add(day)
        wd = datetime.strptime(day, "%Y-%m-%d").weekday()
        if wd >= 5 or day in HOLIDAYS or day in EARLY:
            continue
        days.append(day)
    return days


def year_slice_days(book, year):
    return trading_days(book, year)


def build_books():
    books = {}
    nas = os.path.join(RACINE, "docs", "donnees", "NAS100_s_M5.csv.gz")
    btc = os.path.join(RACINE, "docs", "donnees", "BTCUSD_M1.csv.gz")
    t, o, h, l, c, sp = load_puprime_m5(nas)
    books["NAS100.s"] = Book("NAS100.s", t, o, h, l, c, sp, "server7", 1.0, (9, 30), (16, 0), NY)
    t, o, h, l, c, sp = load_puprime_m1(btc)
    books["BTCUSD"] = Book("BTCUSD", t, o, h, l, c, sp, "server7", 1.0, (9, 30), (16, 0), NY)

    ext = os.path.join(RACINE, "docs", "donnees", "externes")
    specs = [
        ("USTEC", "USTEC_M1_DUKASCOPY.csv.gz", 2.3, 1.0),
        ("US500", "US500_M1_DUKASCOPY.csv.gz", 0.6, 1.0),
        ("US30", "US30_M1_DUKASCOPY.csv.gz", 2.5, 1.0),
        ("XAUUSD", "XAUUSD_M1_DUKASCOPY.csv.gz", 0.30, 100.0),
        ("GER40", "GER40_M1_DUKASCOPY.csv.gz", 1.8, 1.0),
        ("BTCUSDT2024", "BTCUSDT_M1_2024_BINANCE.csv.gz", 17.0, 1.0),
    ]
    for name, fn, spr, val in specs:
        path = os.path.join(ext, fn)
        if not os.path.exists(path):
            print("MISSING", path, flush=True)
            continue
        t, o, h, l, c, sp = load_utc_csv(path, spr)
        if name == "GER40":
            books[name] = Book(name, t, o, h, l, c, sp, "utc", val, (9, 0), (17, 30), BERLIN)
        else:
            books[name] = Book(name, t, o, h, l, c, sp, "utc", val, (9, 30), (16, 0), NY)
        print("LOAD", name, len(t), flush=True)
    return books


def configs_for(inst):
    # primary SL = opposite end of first candle; ladder of exits
    base_slip = {"NAS100.s": 1.0, "USTEC": 1.0, "US500": 0.2, "US30": 1.0, "GER40": 0.8,
                 "XAUUSD": 0.10, "BTCUSD": 5.0, "BTCUSDT2024": 5.0}[inst]
    tick = {"NAS100.s": 0.1, "USTEC": 0.1, "US500": 0.05, "US30": 0.1, "GER40": 0.1,
            "XAUUSD": 0.01, "BTCUSD": 1.0, "BTCUSDT2024": 1.0}[inst]
    pts = {"NAS100.s": (10, 20, 30), "USTEC": (10, 20, 30), "US500": (2, 4, 6),
           "US30": (15, 30, 50), "GER40": (10, 20, 30), "XAUUSD": (2, 4, 6),
           "BTCUSD": (50, 100, 150), "BTCUSDT2024": (50, 100, 150)}[inst]
    cfgs = []
    for sl in ("opposite", "range", "atr"):
        for r in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0):
            cfgs.append({"name": f"sl_{sl}_tp_{r}R", "sl": sl, "exit": "r", "r": r,
                         "slip": base_slip, "tick": tick, "atr_mult": 1.0})
        for p in pts:
            cfgs.append({"name": f"sl_{sl}_pts_{p}", "sl": sl, "exit": "points", "points": p,
                         "slip": base_slip, "tick": tick, "atr_mult": 1.0})
        cfgs.append({"name": f"sl_{sl}_session", "sl": sl, "exit": "session",
                     "slip": base_slip, "tick": tick, "atr_mult": 1.0})
        for m in (15, 30, 60, 120):
            cfgs.append({"name": f"sl_{sl}_time_{m}", "sl": sl, "exit": "time", "minutes": m,
                         "slip": base_slip, "tick": tick, "atr_mult": 1.0})
        cfgs.append({"name": f"sl_{sl}_trail", "sl": sl, "exit": "trail",
                     "slip": base_slip, "tick": tick, "atr_mult": 1.0})
        for pr, runner in ((0.5, 3.0), (1.0, 3.0), (0.5, "session"), (1.0, "session")):
            cfgs.append({"name": f"sl_{sl}_split_{pr}_{runner}", "sl": sl, "exit": "split",
                         "partial_r": pr, "runner": runner if runner == "session" else "r",
                         "runner_r": 0 if runner == "session" else runner,
                         "slip": base_slip, "tick": tick, "atr_mult": 1.0})
    return cfgs


def main():
    books = build_books()
    results = []
    # sanity: first NAS days
    sanity = []
    if "NAS100.s" in books:
        b = books["NAS100.s"]
        for day in ("2025-01-15", "2025-03-10", "2025-03-17", "2025-10-27", "2025-11-03", "2026-03-09"):
            anc = b.open_epoch(day)
            fc = first_candle(b, day, 5, anc)
            sanity.append({"day": day, "server_open": "16:30", "candle": None if fc is None else
                           {"o": fc["o"], "h": fc["h"], "l": fc["l"], "c": fc["c"]}})

    xs_m1 = (1, 2, 3, 5, 10, 15)
    day_cache = {}
    for inst, book in books.items():
        for year in (2024, 2025, 2026):
            day_cache[(book.name, year)] = trading_days(book, year)

        xs = (5, 10, 15) if inst == "NAS100.s" else xs_m1
        years = (2024, 2025, 2026) if inst != "BTCUSD" and inst != "NAS100.s" else (2025, 2026)
        if inst == "BTCUSDT2024":
            years = (2024,)
        cfgs = configs_for(inst)
        # reduce: full ladder on opposite SL only; other SL only for 1R, session, split 1R/3R
        slim_cfgs = [c for c in cfgs if c["sl"] == "opposite" or c["name"].endswith(("tp_1.0R", "session", "split_1.0_3.0"))]
        for x in xs:
            for cfg in slim_cfgs:
                row = {"instrument": inst, "x": x, "cfg": cfg["name"], "fade": False}
                for year in years:
                    days = day_cache[(book.name, year)]
                    row[f"y{year}"] = simulate(book, days, x, cfg, 1.0)
                    if year == 2026 or (inst == "BTCUSDT2024" and year == 2024):
                        row[f"y{year}_stress"] = simulate(book, days, x, cfg, 1.5)
                results.append(row)
            print(inst, "x", x, "done", flush=True)
        # fade and 03:00 control on X=5, opposite, session and 1R
        for fade, control, tag in ((True, False, "fade"), (False, True, "control_0300")):
            if control and inst not in ("XAUUSD", "BTCUSD", "BTCUSDT2024"):
                continue
            cfg = {"name": "sl_opposite_tp_1.0R", "sl": "opposite", "exit": "r", "r": 1.0,
                   "slip": configs_for(inst)[0]["slip"], "tick": configs_for(inst)[0]["tick"], "atr_mult": 1.0}
            row = {"instrument": inst, "x": 5 if inst != "NAS100.s" else 5, "cfg": cfg["name"], "tag": tag}
            for year in years:
                days = day_cache[(book.name, year)]
                row[f"y{year}"] = simulate(book, days, row["x"], cfg, 1.0, fade=fade, control=control)
            results.append(row)
        print(inst, "controls done", flush=True)

    # select on 2025: plateau across X for same cfg, PF>1 and neighbor X PF>1
    selected = []
    by = {}
    for r in results:
        if r.get("tag"):
            continue
        by.setdefault((r["instrument"], r["cfg"]), []).append(r)
    for (inst, cfg), rows in by.items():
        rows = sorted(rows, key=lambda z: z["x"])
        for i, r in enumerate(rows):
            y = r.get("y2025")
            if not y or y["n"] < 40 or y["pf"] <= 1.0:
                continue
            neigh = False
            for j in (i - 1, i + 1):
                if 0 <= j < len(rows) and rows[j].get("y2025") and rows[j]["y2025"]["pf"] > 1.0:
                    neigh = True
            if not neigh:
                continue
            y26 = r.get("y2026")
            y24 = r.get("y2024")
            stress = r.get("y2026_stress")
            passed = bool(
                y26 and stress and y26["pf"] > 1.0 and stress["pf"] > 1.0 and y26["net"] > 0
                and y26["max_dd_pct"] <= 20
                and (y24 is None or (y24["pf"] > 1.0 and y24["net"] > 0))
            )
            selected.append({**r, "plateau": True, "pass": passed})

    out = {
        "clock": {
            "puprime": "16:30 serveur = 09:30 New York toute l'annee dans ces fichiers, y compris les semaines de DST decalees. Verifie par le volume NAS100.s M5.",
            "externe": "bougies UTC converties avec America/New_York, ou Europe/Berlin pour GER40 09:00.",
            "holidays_skipped": sorted(HOLIDAYS),
            "early_closes_skipped": sorted(EARLY),
        },
        "sanity_nas": sanity,
        "n_rows": len(results),
        "selected_plateau": selected,
        "n_pass": sum(1 for s in selected if s["pass"]),
        "results": results,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, default=float)
    print("wrote", OUT, "plateau", len(selected), "pass", out["n_pass"], flush=True)


if __name__ == "__main__":
    main()
