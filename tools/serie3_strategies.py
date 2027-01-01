#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Troisieme serie de familles. Choix 2025, lecture 2026, stress, 2024.

Donnees : PU Prime BTCUSD et NAS100.s ; Dukascopy/Binance externes, minutes
plates des heures fermees retirees. Lot 0,01. Compte 1 000 $.

    python3 tools/serie3_strategies.py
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

from serie_strategies import load_markets, pnl_of, resample  # noqa: E402
from verif_qre_presets import btc_as_utc, drop_gold_fillers  # noqa: E402

OUT = os.path.join(RACINE, "docs", "resultats", "serie3_strategies_20261231.json")
NY = ZoneInfo("America/New_York")
LON = ZoneInfo("Europe/London")
START = 1000.0
RNG = np.random.default_rng(20261231)

CPI = [
    "2024-01-11", "2024-02-13", "2024-03-12", "2024-04-10", "2024-05-15", "2024-06-12",
    "2024-07-11", "2024-08-14", "2024-09-11", "2024-10-10", "2024-11-13", "2024-12-11",
    "2025-01-15", "2025-02-12", "2025-03-12", "2025-04-10", "2025-05-13", "2025-06-11",
    "2025-07-15", "2025-08-12", "2025-09-11", "2025-10-24", "2025-12-18",
    "2026-01-13", "2026-02-13", "2026-03-11", "2026-04-10", "2026-05-12", "2026-06-10",
    "2026-07-14", "2026-08-12", "2026-09-11", "2026-10-14", "2026-11-10", "2026-12-10",
]
NFP = [
    "2024-01-05", "2024-02-02", "2024-03-08", "2024-04-05", "2024-05-03", "2024-06-07",
    "2024-07-05", "2024-08-02", "2024-09-06", "2024-10-04", "2024-11-01", "2024-12-06",
    "2025-01-10", "2025-02-07", "2025-03-07", "2025-04-04", "2025-05-02", "2025-06-06",
    "2025-07-03", "2025-08-01", "2025-09-05", "2025-11-20", "2025-12-16",
    "2026-01-09", "2026-02-11", "2026-03-06", "2026-04-03", "2026-05-08", "2026-06-05",
    "2026-07-02", "2026-08-07", "2026-09-04", "2026-10-02", "2026-11-06", "2026-12-04",
]
FOMC = [
    "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18",
    "2024-11-07", "2024-12-18",
    "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17",
    "2025-10-29", "2025-12-10",
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16",
    "2026-10-28", "2026-12-09",
]


def drop_closed_fillers(mkt):
    if mkt.name == "XAUUSD":
        return drop_gold_fillers(mkt)
    if mkt.clock != "utc":
        return 0
    b = mkt.b
    flat = (b["o"] == b["h"]) & (b["h"] == b["l"]) & (b["l"] == b["c"])
    keep = np.ones(len(b["t"]), dtype=bool)
    run = 0
    for i in range(len(b["t"])):
        if flat[i]:
            run += 1
        else:
            if run >= 20:
                keep[i - run:i] = False
            run = 0
        dt = datetime.fromtimestamp(int(b["t"][i]), timezone.utc)
        if flat[i] and dt.weekday() >= 5:
            keep[i] = False
    if run >= 20:
        keep[len(b["t"]) - run:] = False
    n = int((~keep).sum())
    mkt.b = {k: v[keep] for k, v in b.items()}
    mkt.idx = {int(ts): i for i, ts in enumerate(mkt.b["t"])}
    print("fillers", mkt.name, n, flush=True)
    return n


def stats(trades):
    eq = peak = START
    dd = 0.0
    wins = 0
    gp = gl = 0.0
    for tr in trades:
        eq += tr["pnl"]
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
        if tr["pnl"] > 0:
            wins += 1
            gp += tr["pnl"]
        else:
            gl += -tr["pnl"]
    n = len(trades)
    return {
        "trades": n, "wins": wins, "losses": n - wins,
        "winrate": 100.0 * wins / n if n else 0.0,
        "pf": gp / gl if gl > 0 else (99.0 if gp > 0 else 0.0),
        "net": eq - START, "max_dd": dd, "peak": peak,
    }


def rsi2(close):
    out = np.full(len(close), np.nan)
    gain = loss = 0.0
    for i in range(1, len(close)):
        ch = close[i] - close[i - 1]
        g, l = max(ch, 0.0), max(-ch, 0.0)
        if i <= 2:
            gain += g
            loss += l
            if i == 2:
                gain /= 2
                loss /= 2
                out[i] = 100.0 if loss == 0 else 100.0 - 100.0 / (1.0 + gain / loss)
            continue
        gain = (gain + g) / 2
        loss = (loss + l) / 2
        out[i] = 100.0 if loss == 0 else 100.0 - 100.0 / (1.0 + gain / loss)
    return out


def year_of(ts):
    return datetime.fromtimestamp(int(ts), timezone.utc).year


def trade_bar(mkt, side, entry, exit_px, lot, year, spread_x):
    # spread already applied by caller
    return {"pnl": pnl_of(mkt, side, entry, exit_px, lot), "year": year}


def fam_rsi(mkt, minutes, lo, hi, spread_x):
    d = resample(mkt.b, minutes)
    c = d["c"]
    r = rsi2(c)
    sma = np.full(len(c), np.nan)
    for i in range(199, len(c)):
        sma[i] = c[i - 199:i + 1].mean()
    trades = []
    i = 200
    while i < len(c) - 2:
        side = 0
        if c[i] > sma[i] and r[i] < lo:
            side = 1
        elif c[i] < sma[i] and r[i] > hi:
            side = -1
        if side == 0:
            i += 1
            continue
        sp = float(d["s"][i + 1]) * spread_x
        entry = float(d["o"][i + 1]) + (sp if side > 0 else 0.0)
        # exit when RSI crosses 50, max 5 bars, at close
        j = i + 1
        while j < len(c) - 1 and j < i + 5:
            if (side > 0 and r[j] > 50) or (side < 0 and r[j] < 50):
                break
            j += 1
        px = float(d["c"][j]) if side > 0 else float(d["c"][j]) + float(d["s"][j]) * spread_x
        trades.append(trade_bar(mkt, side, entry, px, 0.01, year_of(d["t"][i + 1]), spread_x))
        i = j + 1
    return trades


def day_slices(mkt):
    b = mkt.b
    bucket = (b["t"] // 86400) * 86400
    cuts = np.flatnonzero(np.r_[True, bucket[1:] != bucket[:-1]])
    ends = np.r_[cuts[1:], len(b["t"])]
    return list(zip(cuts, ends))


def fam_prev(mkt, mode, week, spread_x):
    """First touch of the prior day or week range. A gap through the level fills at the open."""
    b = mkt.b
    slices = day_slices(mkt)
    look = 5 if week else 1
    trades = []
    for k in range(look, len(slices)):
        a0, z0 = slices[k - look]
        # range of the previous `look` available days
        hi = float(b["h"][slices[k - look][0]:slices[k - 1][1]].max())
        lo = float(b["l"][slices[k - look][0]:slices[k - 1][1]].min())
        a, z = slices[k]
        side = 0
        entry_i = None
        level = None
        for i in range(a, z):
            up = b["h"][i] > hi
            dn = b["l"][i] < lo
            if not up and not dn:
                continue
            broke_up = up and (not dn or b["o"][i] >= (hi + lo) / 2)
            if mode == "break":
                side = 1 if broke_up else -1
            else:
                side = -1 if broke_up else 1
            level = hi if broke_up else lo
            entry_i = i
            break
        if not side:
            continue
        sp = float(b["s"][entry_i]) * spread_x
        opn = float(b["o"][entry_i])
        if side > 0:
            raw = max(level, opn) if mode == "break" else (min(level, opn) if opn < level else opn)
            if mode == "fade":
                raw = opn if opn < level else level
            entry = raw + sp
        else:
            if mode == "break":
                entry = opn if opn < level else level
            else:
                entry = opn if opn > level else level
        i_out = z - 1
        px = float(b["c"][i_out]) if side > 0 else float(b["c"][i_out]) + float(b["s"][i_out]) * spread_x
        trades.append(trade_bar(mkt, side, entry, px, 0.01, year_of(b["t"][a]), spread_x))
    return trades


def fam_nr(mkt, minutes, kind, spread_x):
    d = resample(mkt.b, minutes)
    trades = []
    n = 4 if kind == "nr4" else (7 if kind == "nr7" else 1)
    for i in range(max(n, 2), len(d["c"]) - 2):
        rng = d["h"][i] - d["l"][i]
        if kind == "inside":
            ok = d["h"][i] < d["h"][i - 1] and d["l"][i] > d["l"][i - 1]
        else:
            prev = d["h"][i - n:i] - d["l"][i - n:i]
            ok = rng <= prev.min()
        if not ok:
            continue
        # next bar breakout
        side = 0
        if d["h"][i + 1] > d["h"][i]:
            side = 1
        elif d["l"][i + 1] < d["l"][i]:
            side = -1
        if side == 0:
            continue
        sp = float(d["s"][i + 1]) * spread_x
        level = float(d["h"][i] if side > 0 else d["l"][i])
        opn = float(d["o"][i + 1])
        if side > 0:
            entry = max(level, opn) + sp
        else:
            entry = min(level, opn)
        px = float(d["c"][i + 1]) if side > 0 else float(d["c"][i + 1]) + sp
        trades.append(trade_bar(mkt, side, entry, px, 0.01, year_of(d["t"][i + 1]), spread_x))
    return trades


def window_trade(mkt, year_filter, start_h, end_h, mode, spread_x):
    """Momentum or reversal of a NY hour window, exit at 16:00 NY. Uses M1."""
    b = mkt.b
    trades = []
    # group by NY date
    days = {}
    for i, ts in enumerate(b["t"]):
        dt = datetime.fromtimestamp(int(ts), timezone.utc).astimezone(NY)
        days.setdefault(dt.strftime("%Y-%m-%d"), []).append(i)
    for day, idxs in days.items():
        if year_filter and not day.startswith(str(year_filter)):
            pass
        wd = datetime.strptime(day, "%Y-%m-%d").weekday()
        if wd >= 5:
            continue
        win = []
        exit_i = None
        for i in idxs:
            dt = datetime.fromtimestamp(int(b["t"][i]), timezone.utc).astimezone(NY)
            if start_h <= dt.hour < end_h:
                win.append(i)
            if dt.hour == 16 and dt.minute == 0 and exit_i is None:
                exit_i = i
        if len(win) < 10 or exit_i is None or exit_i <= win[-1]:
            continue
        move = float(b["c"][win[-1]] - b["o"][win[0]])
        if abs(move) < 1e-12:
            continue
        side = 1 if move > 0 else -1
        if mode == "rev":
            side = -side
        i_in = win[-1] + 1
        if i_in >= len(b["t"]):
            continue
        sp = float(b["s"][i_in]) * spread_x
        entry = float(b["o"][i_in]) + (sp if side > 0 else 0.0)
        px = float(b["c"][exit_i]) if side > 0 else float(b["c"][exit_i]) + float(b["s"][exit_i]) * spread_x
        trades.append(trade_bar(mkt, side, entry, px, 0.01, int(day[:4]), spread_x))
    return trades


def fam_gold_asia(mkt, z, spread_x):
    """Fade a deviation from the running session mean. No future bar is used."""
    from datetime import timedelta
    b = mkt.b
    trades = []
    sess = {}
    for i, ts in enumerate(b["t"]):
        dt = datetime.fromtimestamp(int(ts), timezone.utc).astimezone(NY)
        if dt.hour >= 20:
            sid = dt.strftime("%Y-%m-%d")
        elif dt.hour < 2:
            sid = (dt - timedelta(days=1)).strftime("%Y-%m-%d")
        else:
            continue
        sess.setdefault(sid, []).append(i)
    for sid, idxs in sess.items():
        if len(idxs) < 40:
            continue
        run = 0.0
        pos = 0
        entry = 0.0
        for k, i in enumerate(idxs):
            run += float(b["c"][i])
            mean = run / (k + 1)
            if k < 30:
                continue
            if pos == 0 and k + 1 < len(idxs):
                dist = float(b["c"][i]) - mean
                if abs(dist) >= z:
                    pos = -1 if dist > 0 else 1
                    i_in = idxs[k + 1]
                    sp = float(b["s"][i_in]) * spread_x
                    entry = float(b["o"][i_in]) + (sp if pos > 0 else 0.0)
                continue
            if pos != 0:
                crossed = (pos < 0 and float(b["c"][i]) <= mean) or (pos > 0 and float(b["c"][i]) >= mean)
                if crossed or i == idxs[-1]:
                    sp = float(b["s"][i]) * spread_x
                    px = float(b["c"][i]) if pos > 0 else float(b["c"][i]) + sp
                    trades.append(trade_bar(mkt, pos, entry, px, 0.01, int(sid[:4]), spread_x))
                    pos = 0
    return trades


def fam_pair(a, b, z_in, spread_x):
    da = resample(a.b, 1440)
    db = resample(b.b, 1440)
    # align by day timestamp
    mb = {int(t): i for i, t in enumerate(db["t"])}
    trades = []
    ratios = []
    idx = []
    for i, t in enumerate(da["t"]):
        j = mb.get(int(t))
        if j is None or db["c"][j] == 0:
            continue
        ratios.append(float(da["c"][i] / db["c"][j]))
        idx.append((i, j))
    ratios = np.asarray(ratios)
    pos = 0
    entry_i = None
    for k in range(60, len(ratios) - 1):
        window = ratios[k - 60:k]
        mu, sd = window.mean(), window.std()
        if sd <= 0:
            continue
        z = (ratios[k] - mu) / sd
        if pos == 0:
            if z > z_in:
                pos = -1  # ratio rich: short a, long b
                entry_i = k
            elif z < -z_in:
                pos = 1
                entry_i = k
            continue
        if abs(z) < 0.5 or k == entry_i + 10:
            ia, ja = idx[entry_i + 1]
            ib, jb = idx[k]
            # enter next day open, exit this day close
            spa = float(da["s"][ia]) * spread_x
            spb = float(db["s"][ja]) * spread_x
            ea = float(da["o"][ia]) + (spa if pos > 0 else 0.0)
            eb = float(db["o"][ja]) + (spb if pos < 0 else 0.0)
            xa = float(da["c"][ib]) if pos > 0 else float(da["c"][ib]) + float(da["s"][ib]) * spread_x
            xb = float(db["c"][jb]) if pos < 0 else float(db["c"][jb]) + float(db["s"][jb]) * spread_x
            pnl = pnl_of(a, pos, ea, xa, 0.01) + pnl_of(b, -pos, eb, xb, 0.01)
            trades.append({"pnl": pnl, "year": year_of(da["t"][ia])})
            pos = 0
    return trades


def fam_gap(mkt, mode, spread_x):
    d = resample(mkt.b, 1440)
    trades = []
    for i in range(1, len(d["c"]) - 1):
        # Sunday/Monday reopen vs previous close
        dt = datetime.fromtimestamp(int(d["t"][i]), timezone.utc)
        prev = datetime.fromtimestamp(int(d["t"][i - 1]), timezone.utc)
        if dt.weekday() not in (0, 6):
            continue
        if (dt - prev).days < 2:
            continue
        gap = float(d["o"][i] - d["c"][i - 1])
        if abs(gap) < 1e-12:
            continue
        side = 1 if gap > 0 else -1
        if mode == "fade":
            side = -side
        sp = float(d["s"][i]) * spread_x
        entry = float(d["o"][i]) + (sp if side > 0 else 0.0)
        px = float(d["c"][i]) if side > 0 else float(d["c"][i]) + sp
        trades.append(trade_bar(mkt, side, entry, px, 0.01, dt.year, spread_x))
    return trades


def fam_dow(mkt, weekday, side, spread_x):
    d = resample(mkt.b, 1440)
    trades = []
    for i in range(len(d["c"])):
        dt = datetime.fromtimestamp(int(d["t"][i]), timezone.utc)
        if dt.weekday() != weekday:
            continue
        sp = float(d["s"][i]) * spread_x
        entry = float(d["o"][i]) + (sp if side > 0 else 0.0)
        px = float(d["c"][i]) if side > 0 else float(d["c"][i]) + sp
        trades.append(trade_bar(mkt, side, entry, px, 0.01, dt.year, spread_x))
    return trades


def fam_macro(mkt, dates, hour, minute, mode, spread_x):
    b = mkt.b
    trades = []
    for day in dates:
        # release time NY -> epoch
        y, m, dd = map(int, day.split("-"))
        rel = datetime(y, m, dd, hour, minute, tzinfo=NY).astimezone(timezone.utc)
        t0 = int(rel.timestamp())
        i0 = int(np.searchsorted(b["t"], t0, side="left"))
        if i0 + 20 >= len(b["t"]):
            continue
        # first 15 minutes range after release
        i1 = i0
        while i1 < len(b["t"]) and b["t"][i1] < t0 + 15 * 60:
            i1 += 1
        if i1 <= i0 + 2:
            continue
        hi = float(b["h"][i0:i1].max())
        lo = float(b["l"][i0:i1].min())
        side = 0
        entry_i = None
        for i in range(i1, min(i1 + 120, len(b["t"]))):
            if b["h"][i] > hi:
                side, entry_i = 1, i
                break
            if b["l"][i] < lo:
                side, entry_i = -1, i
                break
        if not side:
            continue
        if mode == "fade":
            side = -side
        sp = float(b["s"][entry_i]) * spread_x
        level = hi if (side > 0) != (mode == "fade") else lo
        # side was flipped for fade; recover the broken level from the bar
        broke_up = b["h"][entry_i] > hi
        level = hi if broke_up else lo
        opn = float(b["o"][entry_i])
        if side > 0:
            entry = (max(level, opn) if mode == "break" else (opn if opn < level else level)) + sp
        else:
            entry = (opn if opn < level else level) if mode == "break" else (opn if opn > level else level)
        # exit 60 min later
        i_out = entry_i
        while i_out + 1 < len(b["t"]) and b["t"][i_out] < b["t"][entry_i] + 60 * 60:
            i_out += 1
        px = float(b["c"][i_out]) if side > 0 else float(b["c"][i_out]) + float(b["s"][i_out]) * spread_x
        trades.append(trade_bar(mkt, side, entry, px, 0.01, y, spread_x))
    return trades


def fam_last_hour(mkt, mode, spread_x):
    b = mkt.b
    trades = []
    days = {}
    for i, ts in enumerate(b["t"]):
        dt = datetime.fromtimestamp(int(ts), timezone.utc).astimezone(NY)
        days.setdefault(dt.strftime("%Y-%m-%d"), []).append(i)
    for day, idxs in days.items():
        if datetime.strptime(day, "%Y-%m-%d").weekday() >= 5:
            continue
        i_open = i_15 = i_16 = None
        for i in idxs:
            dt = datetime.fromtimestamp(int(b["t"][i]), timezone.utc).astimezone(NY)
            if dt.hour == 9 and dt.minute >= 30 and i_open is None:
                i_open = i
            if dt.hour == 15 and dt.minute == 0 and i_15 is None:
                i_15 = i
            if dt.hour == 16 and dt.minute == 0 and i_16 is None:
                i_16 = i
        if None in (i_open, i_15, i_16) or i_16 <= i_15:
            continue
        ret = float(b["c"][i_15] - b["o"][i_open])
        if abs(ret) < 1e-12:
            continue
        side = 1 if ret > 0 else -1
        if mode == "rev":
            side = -side
        sp = float(b["s"][i_15]) * spread_x
        entry = float(b["o"][i_15]) + (sp if side > 0 else 0.0)
        px = float(b["c"][i_16]) if side > 0 else float(b["c"][i_16]) + float(b["s"][i_16]) * spread_x
        trades.append(trade_bar(mkt, side, entry, px, 0.01, int(day[:4]), spread_x))
    return trades


def fam_london_us(mkt, spread_x):
    """London-open range 03:00-04:00 NY, breakout until 16:00 NY."""
    return window_break(mkt, 3, 4, spread_x)


def window_break(mkt, h0, h1, spread_x):
    b = mkt.b
    trades = []
    days = {}
    for i, ts in enumerate(b["t"]):
        dt = datetime.fromtimestamp(int(ts), timezone.utc).astimezone(NY)
        days.setdefault(dt.strftime("%Y-%m-%d"), []).append(i)
    for day, idxs in days.items():
        if datetime.strptime(day, "%Y-%m-%d").weekday() >= 5:
            continue
        win = []
        later = []
        for i in idxs:
            dt = datetime.fromtimestamp(int(b["t"][i]), timezone.utc).astimezone(NY)
            if h0 <= dt.hour < h1:
                win.append(i)
            elif h1 <= dt.hour < 16:
                later.append(i)
        if len(win) < 10 or not later:
            continue
        hi = float(b["h"][win].max())
        lo = float(b["l"][win].min())
        side = 0
        entry_i = None
        for i in later:
            if b["h"][i] > hi:
                side, entry_i = 1, i
                break
            if b["l"][i] < lo:
                side, entry_i = -1, i
                break
        if not side:
            continue
        sp = float(b["s"][entry_i]) * spread_x
        level = hi if side > 0 else lo
        opn = float(b["o"][entry_i])
        if side > 0:
            entry = max(level, opn) + sp
        else:
            entry = min(level, opn)
        i_out = later[-1]
        px = float(b["c"][i_out]) if side > 0 else float(b["c"][i_out]) + float(b["s"][i_out]) * spread_x
        trades.append(trade_bar(mkt, side, entry, px, 0.01, int(day[:4]), spread_x))
    return trades


def fam_btc_hour(mkt, hour, side, spread_x):
    b = mkt.b
    trades = []
    for i in range(len(b["t"]) - 60):
        dt = datetime.fromtimestamp(int(b["t"][i]), timezone.utc)
        if dt.hour != hour or dt.minute != 0:
            continue
        sp = float(b["s"][i]) * spread_x
        entry = float(b["o"][i]) + (sp if side > 0 else 0.0)
        j = min(i + 60, len(b["t"]) - 1)
        px = float(b["c"][j]) if side > 0 else float(b["c"][j]) + float(b["s"][j]) * spread_x
        trades.append(trade_bar(mkt, side, entry, px, 0.01, dt.year, spread_x))
    return trades


def split_years(trades):
    out = {}
    for y in (2024, 2025, 2026):
        out[str(y)] = stats([t for t in trades if t["year"] == y])
    return out


def shuffle_p(trades, year=2026, n=200):
    sub = [t["pnl"] for t in trades if t["year"] == year]
    if len(sub) < 10:
        return None
    obs = stats([{"pnl": p} for p in sub])["pf"]
    beat = 0
    arr = np.asarray(sub)
    for _ in range(n):
        signed = arr * RNG.choice([-1.0, 1.0], size=len(arr))
        pf = stats([{"pnl": float(p)} for p in signed])["pf"]
        if pf >= obs:
            beat += 1
    return beat / n


def rerun(mk, family, inst, variant, spread_x):
    if family == "pair":
        a, b = inst.split("/")
        z = float(variant[1:])
        return fam_pair(mk[a], mk[b], z, spread_x)
    m = mk.get(inst)
    if m is None:
        return None
    if family == "rsi2":
        tag, lo, hi = variant.split("_")
        minutes = 1440 if tag == "d1" else 240
        return fam_rsi(m, minutes, int(lo), int(hi), spread_x)
    if family == "prev_hl":
        mode, span = variant.split("_")
        return fam_prev(m, mode, span == "week", spread_x)
    if family == "nr_inside":
        tag, kind = variant.split("_")
        return fam_nr(m, 1440 if tag == "d1" else 240, kind, spread_x)
    if family == "window":
        win, mode = variant.split("_")
        h = 10 if win == "ny10" else 3
        return window_trade(m, None, h, h + 1, mode, spread_x)
    if family == "gold_asia":
        return fam_gold_asia(m, float(variant.split("_")[1]), spread_x)
    if family == "week_gap":
        return fam_gap(m, variant, spread_x)
    if family == "dow":
        wd, sn = variant.split("_")
        return fam_dow(m, int(wd), 1 if sn == "long" else -1, spread_x)
    if family == "macro":
        label, mode = variant.split("_")
        dates, hh, mm = {"cpi": (CPI, 8, 30), "nfp": (NFP, 8, 30), "fomc": (FOMC, 14, 0)}[label]
        return fam_macro(m, dates, hh, mm, mode, spread_x)
    if family == "last_hour":
        return fam_last_hour(m, variant, spread_x)
    if family == "london_us":
        return fam_london_us(m, spread_x)
    if family == "btc_hour":
        hour = int(variant.split("_")[0][1:])
        side = 1 if variant.endswith("long") else -1
        return fam_btc_hour(m, hour, side, spread_x)
    return None


def main():
    mk = load_markets()
    btc_as_utc(mk["BTCUSD"])
    if "NAS100.s" in mk:
        btc_as_utc(mk["NAS100.s"])
    for name in list(mk):
        if mk[name].clock == "utc":
            drop_closed_fillers(mk[name])
    rows = []

    def add(family, inst, variant, trades, neighbor_key=None):
        years = split_years(trades)
        rows.append({
            "family": family, "instrument": inst, "variant": variant,
            "years": years, "shuffle_p_2026": shuffle_p(trades),
            "neighbor": neighbor_key,
        })
        y = years["2026"]
        print(family, inst, variant, y["trades"], round(y["pf"], 2), round(y["net"], 1), flush=True)

    idx = [n for n in ("NAS100.s", "USTEC", "US500", "US30", "GER40", "XAUUSD", "BTCUSD") if n in mk]
    for inst in idx:
        for minutes, tag in ((1440, "d1"), (240, "h4")):
            for lo, hi in ((5, 95), (10, 90)):
                add("rsi2", inst, f"{tag}_{lo}_{hi}", fam_rsi(mk[inst], minutes, lo, hi, 1.0), f"{tag}")
                # stress stored later only for selected; compute stress years now for all is expensive but ok
    # store stress by recomputing selected only after selection to save time

    all_inst = [n for n in ("NAS100.s", "USTEC", "US500", "US30", "GER40", "XAUUSD", "XAGUSD", "BTCUSD", "EURUSD") if n in mk]
    for inst in all_inst:
        for mode in ("break", "fade"):
            for week in (False, True):
                add("prev_hl", inst, f"{mode}_{'week' if week else 'day'}", fam_prev(mk[inst], mode, week, 1.0), mode)

    for inst in idx:
        for minutes, tag in ((1440, "d1"), (240, "h4")):
            for kind in ("inside", "nr4", "nr7"):
                add("nr_inside", inst, f"{tag}_{kind}", fam_nr(mk[inst], minutes, kind, 1.0), tag)

    for inst in [n for n in ("NAS100.s", "USTEC", "US500", "XAUUSD", "BTCUSD") if n in mk]:
        for mode in ("mom", "rev"):
            add("window", inst, f"ny10_{mode}", window_trade(mk[inst], None, 10, 11, mode, 1.0), "ny10")
            add("window", inst, f"ny03_{mode}", window_trade(mk[inst], None, 3, 4, mode, 1.0), "ny03")

    if "XAUUSD" in mk:
        for z in (2.0, 4.0, 8.0):
            add("gold_asia", "XAUUSD", f"fade_{z}", fam_gold_asia(mk["XAUUSD"], z, 1.0), "fade")

    pairs = [("XAUUSD", "XAGUSD"), ("US500", "USTEC"), ("GER40", "US500")]
    for a, b in pairs:
        if a in mk and b in mk:
            for z in (1.5, 2.0, 2.5):
                add("pair", f"{a}/{b}", f"z{z}", fam_pair(mk[a], mk[b], z, 1.0), "z")

    for inst in [n for n in ("XAUUSD", "USTEC", "US500", "GER40", "BTCUSD", "NAS100.s") if n in mk]:
        for mode in ("cont", "fade"):
            add("week_gap", inst, mode, fam_gap(mk[inst], mode, 1.0), mode)
        for wd in range(5):
            for side, sn in ((1, "long"), (-1, "short")):
                add("dow", inst, f"{wd}_{sn}", fam_dow(mk[inst], wd, side, 1.0), sn)

    for inst in [n for n in ("NAS100.s", "USTEC", "XAUUSD", "BTCUSD") if n in mk]:
        for label, dates, hh, mm in (("cpi", CPI, 8, 30), ("nfp", NFP, 8, 30), ("fomc", FOMC, 14, 0)):
            for mode in ("break", "fade"):
                add("macro", inst, f"{label}_{mode}", fam_macro(mk[inst], dates, hh, mm, mode, 1.0), label)

    for inst in [n for n in ("NAS100.s", "USTEC", "US500", "XAUUSD") if n in mk]:
        for mode in ("mom", "rev"):
            add("last_hour", inst, mode, fam_last_hour(mk[inst], mode, 1.0), mode)
        add("london_us", inst, "break", fam_london_us(mk[inst], 1.0), "break")

    if "BTCUSD" in mk:
        for hour in range(24):
            for side, sn in ((1, "long"), (-1, "short")):
                add("btc_hour", "BTCUSD", f"h{hour}_{sn}", fam_btc_hour(mk["BTCUSD"], hour, side, 1.0), sn)

    # BTC 2024 : PU Prime commence en 2025. Binance 2024, donnees externes.
    if "BTCUSDT2024" in mk:
        btc_rows = [r for r in rows if r["instrument"] == "BTCUSD"]
        for r in btc_rows:
            trades24 = rerun(mk, r["family"], "BTCUSDT2024", r["variant"], 1.0)
            if trades24 is None:
                continue
            r["years"]["2024"] = stats([t for t in trades24 if t["year"] == 2024])
            r["btc_2024_source"] = "BTCUSDT Binance, donnees externes, indicatif"

    # selection
    selected = []
    groups = {}
    for r in rows:
        groups.setdefault((r["family"], r["instrument"], r["neighbor"]), []).append(r)
    for grp in groups.values():
        for i, r in enumerate(grp):
            y25 = r["years"]["2025"]
            if y25["trades"] < 15 or y25["pf"] <= 1 or y25["net"] <= 0:
                continue
            neigh = any(
                0 <= j < len(grp) and grp[j]["years"]["2025"]["pf"] > 1
                for j in (i - 1, i + 1)
            )
            if not neigh and len(grp) > 1:
                continue
            y26 = r["years"]["2026"]
            y24 = r["years"]["2024"]
            passed = (
                y26["pf"] > 1 and y26["net"] > 0 and y26["trades"] >= 10
                and (y24["trades"] < 8 or (y24["pf"] > 1 and y24["net"] > 0))
                and r["shuffle_p_2026"] is not None and r["shuffle_p_2026"] <= 0.05
            )
            stress = None
            passed_stress = False
            if passed:
                inst = r["instrument"]
                st = rerun(mk, r["family"], inst, r["variant"], 1.5)
                if st is not None:
                    stress = split_years(st)
                    s26 = stress["2026"]
                    passed_stress = s26["pf"] > 1 and s26["net"] > 0
            selected.append({**r, "plateau": True, "stress": stress, "pass": bool(passed and passed_stress)})

    out = {
        "note": "Lot 0,01. Choix 2025 avec voisin. 2026, stress x1,5, 2024, shuffle des signes. BTC 2024 = Binance.",
        "n_rows": len(rows),
        "n_selected": len(selected),
        "n_pass": sum(1 for s in selected if s["pass"]),
        "calendars": {"cpi": CPI, "nfp": NFP, "fomc": FOMC},
        "selected": selected,
        "rows": rows,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, default=float)
    print("wrote", OUT, "rows", len(rows), "selected", len(selected), "pass", out["n_pass"], flush=True)


if __name__ == "__main__":
    main()
