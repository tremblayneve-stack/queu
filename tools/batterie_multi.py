#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batterie multi-instruments, sans lookahead. 2025 choisit, 2026 confirme.

Compte 1 000 $, lot fixe 0,01, commission 0.
PU Prime : spread du fichier. Donnees externes : spread PU Prime suppose,
marque 'donnees externes, indicatif'.

    python3 tools/batterie_multi.py
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

from research.quant.data import Bars, load_btc_m5, load_nas_m5, resample, year_bounds
from research.quant.indicators import atr, donchian_prev, ema, rsi
from research.quant import strategies as S

OUT = os.path.join(RACINE, "docs", "resultats", "batterie_multi_instruments_20261230.json")
EXT = os.path.join(RACINE, "docs", "donnees", "externes")

# value = $ par unite de prix pour 1,00 lot. lot teste = 0,01
# swap = $ par nuit et par lot, hypothese prudente, triple le vendredi
INSTR = {
    "BTCUSD": {"src": "puprime", "loader": "btc", "point": 0.01, "value": 1.0,
               "swap_l": -34.97, "swap_s": 0.0, "kind": "crypto"},
    "NAS100.s": {"src": "puprime", "loader": "nas", "point": 0.01, "value": 1.0,
                 "swap_l": -5.76, "swap_s": 1.13, "kind": "index"},
    "XAUUSD": {"src": "externe", "file": "XAUUSD_M5_DUKASCOPY.csv.gz", "point": 0.01, "value": 100.0,
               "swap_l": -8.0, "swap_s": 2.0, "kind": "metal"},
    "EURUSD": {"src": "externe", "file": "EURUSD_M5_DUKASCOPY.csv.gz", "point": 0.00001, "value": 100000.0,
               "swap_l": -6.0, "swap_s": 1.0, "kind": "fx"},
    "GBPUSD": {"src": "externe", "file": "GBPUSD_M5_DUKASCOPY.csv.gz", "point": 0.00001, "value": 100000.0,
               "swap_l": -4.0, "swap_s": -1.0, "kind": "fx"},
    "USDJPY": {"src": "externe", "file": "USDJPY_M5_DUKASCOPY.csv.gz", "point": 0.001, "value": 1000.0,
               "swap_l": 2.0, "swap_s": -8.0, "kind": "fx"},
    "ETHUSD": {"src": "externe", "file": "ETHUSD_M5_DUKASCOPY.csv.gz", "point": 0.01, "value": 1.0,
               "swap_l": -2.0, "swap_s": -0.5, "kind": "crypto"},
    "GER40": {"src": "externe", "file": "DEUIDXEUR_M5_DUKASCOPY.csv.gz", "point": 0.01, "value": 1.0,
              "swap_l": -4.0, "swap_s": 0.5, "kind": "index"},
    "US30": {"src": "externe", "file": "USA30IDXUSD_M5_DUKASCOPY.csv.gz", "point": 0.01, "value": 1.0,
             "swap_l": -5.0, "swap_s": 0.5, "kind": "index"},
    "USTEC": {"src": "externe", "file": "USATECHIDXUSD_M5_DUKASCOPY.csv.gz", "point": 0.01, "value": 1.0,
              "swap_l": -5.0, "swap_s": 0.5, "kind": "index"},
    "BTCUSDT": {"src": "externe", "file": "BTCUSDT_M5_BINANCE.csv.gz", "point": 0.01, "value": 1.0,
                "swap_l": 0.0, "swap_s": 0.0, "kind": "crypto"},
    "ETHUSDT": {"src": "externe", "file": "ETHUSDT_M5_BINANCE.csv.gz", "point": 0.01, "value": 1.0,
                "swap_l": 0.0, "swap_s": 0.0, "kind": "crypto"},
    "SOLUSDT": {"src": "externe", "file": "SOLUSDT_M5_BINANCE.csv.gz", "point": 0.001, "value": 1.0,
                "swap_l": 0.0, "swap_s": 0.0, "kind": "crypto"},
}

LOT = 0.01
START = 1000.0
RUIN = 500.0


def _epoch_utc(s):
    return int(datetime.strptime(s, "%Y.%m.%d %H:%M").replace(tzinfo=timezone.utc).timestamp())


def _us_dst(ts):
    dt = datetime.fromtimestamp(ts, timezone.utc)
    # 2e dimanche de mars -> 1er dimanche de novembre
    def nth_sunday(year, month, nth):
        d = datetime(year, month, 1, tzinfo=timezone.utc)
        # weekday Monday=0 Sunday=6
        first = (6 - d.weekday()) % 7
        return 1 + first + 7 * (nth - 1)
    start = datetime(dt.year, 3, nth_sunday(dt.year, 3, 2), 7, tzinfo=timezone.utc)  # 2:00 US ~= 07 UTC
    end = datetime(dt.year, 11, nth_sunday(dt.year, 11, 1), 6, tzinfo=timezone.utc)
    return start.timestamp() <= ts < end.timestamp()


def load_external(path, point):
    ts, o, h, l, c, sp, vol = [], [], [], [], [], [], []
    with gzip.open(path, "rt") as f:
        f.readline()
        for line in f:
            p = line.strip().split(";")
            if len(p) < 7:
                continue
            t = _epoch_utc(p[0])
            # ramene en heure serveur PU Prime approximee : UTC+2, UTC+3 en heure d'ete US
            t += 3 * 3600 if _us_dst(t) else 2 * 3600
            ts.append(t)
            o.append(float(p[1])); h.append(float(p[2])); l.append(float(p[3])); c.append(float(p[4]))
            vol.append(float(p[5]))
            sp.append(float(p[6]) * point)
    if len(ts) < 1000:
        return None
    return Bars(np.asarray(ts, np.int64), np.asarray(o), np.asarray(h), np.asarray(l),
                np.asarray(c), np.asarray(sp), np.asarray(vol), 5)


def load_instrument(name):
    meta = INSTR[name]
    if meta.get("loader") == "btc":
        return load_btc_m5(include_2024=False)
    if meta.get("loader") == "nas":
        return load_nas_m5(include_2024=False)
    path = os.path.join(EXT, meta["file"])
    if not os.path.exists(path):
        return None
    return load_external(path, meta["point"])


def _adapt(s):
    tp = s.get("tp")
    if tp is None or (isinstance(tp, float) and not np.isfinite(tp)):
        tp = None
    return {
        "t_close": int(s["t_close"]), "side": int(s["side"]), "sl": float(s["sl"]),
        "tp": tp, "trail_atr": float(s.get("trail_atr") or 0.0),
        "atr": float(s.get("atr") or 0.0), "max_hold_sec": int(s.get("max_hold_sec") or 0),
        "flatten_hour": s.get("flatten_hour"), "tag": s.get("tag", ""),
    }


def slice_year(bars, year):
    t0, t1 = year_bounds(year)
    return bars.slice_time(t0, t1)


def _sig(t_close, side, sl, tp, atr_v, hold, tag, trail=0.0, flatten=None):
    return {
        "t_close": int(t_close), "side": int(side), "sl": float(sl),
        "tp": None if tp is None else float(tp), "trail_atr": float(trail),
        "atr": float(atr_v), "max_hold_sec": int(hold), "flatten_hour": flatten, "tag": tag,
    }


def sig_elan(m5, tf, mode):
    b = resample(m5, tf)
    a = atr(b.h, b.l, b.c, 14)
    out = []
    for i in range(20, len(b)):
        if not np.isfinite(a[i - 1]) or a[i - 1] <= 0:
            continue
        side = 0
        if mode == "bougie":
            et = b.h[i] - b.l[i]
            if et > 3.0 * a[i - 1] and et > 0:
                if (b.c[i] - b.l[i]) / et >= 0.8:
                    side = 1
                elif (b.h[i] - b.c[i]) / et >= 0.8:
                    side = -1
        else:
            mv = b.c[i] - b.c[i - 3]
            if mv > 2.5 * a[i]:
                side = 1
            elif mv < -2.5 * a[i]:
                side = -1
        if side == 0:
            continue
        sl = b.c[i] - side * (3.0 if mode == "bougie" else 1.0) * a[i]
        tp = None if mode == "bougie" else b.c[i] + side * 2.0 * a[i]
        out.append(_sig(b.t[i] + tf * 60, side, sl, tp, a[i], 12 * tf * 60, "elan"))
    return out


def sig_rsi2(m5, rsi_lo, sl_atr):
    h1 = resample(m5, 60)
    r = rsi(h1.c, 2)
    e = ema(h1.c, 200)
    a = atr(h1.h, h1.l, h1.c, 14)
    out = []
    for i in range(210, len(h1)):
        if not all(np.isfinite(x) for x in (r[i], e[i], a[i])):
            continue
        if r[i] < rsi_lo and h1.c[i] > e[i]:
            out.append(_sig(h1.t[i] + 3600, 1, h1.c[i] - sl_atr * a[i], None, a[i], 12 * 3600, "rsi2"))
    return out


def sig_rsi_suivi(m5, hi, lo):
    h4 = resample(m5, 240)
    r = rsi(h4.c, 14)
    a = atr(h4.h, h4.l, h4.c, 14)
    out = []
    for i in range(20, len(h4)):
        if not np.isfinite(r[i]) or not np.isfinite(a[i]) or a[i] <= 0:
            continue
        side = 1 if r[i] > hi else (-1 if r[i] < lo else 0)
        if side == 0:
            continue
        if side > 0:
            raw = h4.l[i] - 0.15 * a[i]
            dist = min(2.5 * a[i], max(1.0 * a[i], h4.c[i] - raw))
            sl = h4.c[i] - dist
        else:
            raw = h4.h[i] + 0.15 * a[i]
            dist = min(2.5 * a[i], max(1.0 * a[i], raw - h4.c[i]))
            sl = h4.c[i] + dist
        out.append(_sig(h4.t[i] + 240 * 60, side, sl, None, a[i], 24 * 240 * 60, "rsi_suivi"))
    return out


def sig_fade_break(m5, n, sl_atr, rr):
    a = atr(m5.h, m5.l, m5.c, 14)
    hh, ll = donchian_prev(m5.h, m5.l, n)
    out = []
    for i in range(n + 2, len(m5)):
        if not all(np.isfinite(x) for x in (a[i], hh[i], ll[i])):
            continue
        side = 0
        if m5.c[i] > hh[i]:
            side = -1
        elif m5.c[i] < ll[i]:
            side = 1
        if side == 0:
            continue
        sl = m5.c[i] - side * sl_atr * a[i]
        tp = m5.c[i] + side * rr * sl_atr * a[i]
        out.append(_sig(m5.t[i] + 300, side, sl, tp, a[i], 24 * 300, "fade"))
    return out


def sig_donchian(m5, tf, n, sl_atr):
    b = resample(m5, tf)
    a = atr(b.h, b.l, b.c, 14)
    hh, ll = donchian_prev(b.h, b.l, n)
    e = ema(b.c, 100)
    out = []
    for i in range(max(n, 110), len(b)):
        if not all(np.isfinite(x) for x in (a[i], hh[i], ll[i], e[i])):
            continue
        side = 0
        if b.c[i] > hh[i] and b.c[i] > e[i]:
            side = 1
        elif b.c[i] < ll[i] and b.c[i] < e[i]:
            side = -1
        if side == 0:
            continue
        sl = b.c[i] - side * sl_atr * a[i]
        out.append(_sig(b.t[i] + tf * 60, side, sl, None, a[i], 0, "donch", trail=sl_atr))
    return out


def sig_ma_rev(m5, tf, dist_atr):
    b = resample(m5, tf)
    e = ema(b.c, 20)
    a = atr(b.h, b.l, b.c, 14)
    out = []
    for i in range(30, len(b)):
        if not np.isfinite(e[i]) or not np.isfinite(a[i]) or a[i] <= 0:
            continue
        side = 0
        if b.c[i] < e[i] - dist_atr * a[i]:
            side = 1
        elif b.c[i] > e[i] + dist_atr * a[i]:
            side = -1
        if side == 0:
            continue
        sl = b.c[i] - side * 2.0 * a[i]
        tp = e[i]
        out.append(_sig(b.t[i] + tf * 60, side, sl, tp, a[i], 24 * tf * 60, "ma_rev"))
    return out


def sig_ema_cross(m5, tf):
    b = resample(m5, tf)
    f = ema(b.c, 20)
    s = ema(b.c, 50)
    r = rsi(b.c, 14)
    a = atr(b.h, b.l, b.c, 14)
    out = []
    for i in range(60, len(b)):
        if not all(np.isfinite(x) for x in (f[i], s[i], f[i - 1], s[i - 1], r[i], a[i])):
            continue
        side = 0
        if f[i - 1] <= s[i - 1] and f[i] > s[i] and r[i] > 50:
            side = 1
        elif f[i - 1] >= s[i - 1] and f[i] < s[i] and r[i] < 50:
            side = -1
        if side == 0:
            continue
        sl = b.c[i] - side * 2.0 * a[i]
        tp = b.c[i] + side * 3.0 * a[i]
        out.append(_sig(b.t[i] + tf * 60, side, sl, tp, a[i], 0, "ema_cross"))
    return out


def sig_fvg(m5, tf):
    b = resample(m5, tf)
    a = atr(b.h, b.l, b.c, 14)
    out = []
    for i in range(20, len(b)):
        if not np.isfinite(a[i]) or a[i] <= 0:
            continue
        # FVG haussier : low[i] > high[i-2], entree si le prix revient dans le trou
        side = 0
        if b.l[i] > b.h[i - 2]:
            side = 1
            sl = b.h[i - 2] - 0.2 * a[i]
            tp = b.c[i] + 1.5 * a[i]
        elif b.h[i] < b.l[i - 2]:
            side = -1
            sl = b.l[i - 2] + 0.2 * a[i]
            tp = b.c[i] - 1.5 * a[i]
        else:
            continue
        out.append(_sig(b.t[i] + tf * 60, side, sl, tp, a[i], 16 * tf * 60, "fvg"))
    return out


def sig_channel_touch(m5, tf, period):
    b = resample(m5, tf)
    a = atr(b.h, b.l, b.c, 14)
    out = []
    for i in range(period + 2, len(b)):
        y = b.c[i - period + 1 : i + 1]
        x = np.arange(period, dtype=np.float64)
        slope = np.polyfit(x, y, 1)[0]
        fitted = y.mean() + slope * (x - x.mean())
        sd = float(np.sqrt(np.mean((y - fitted) ** 2)))
        if sd <= 0 or not np.isfinite(a[i]):
            continue
        mid = float(fitted[-1])
        up = mid + 2.0 * sd
        dn = mid - 2.0 * sd
        side = 0
        if b.l[i] <= dn:
            side = 1
        elif b.h[i] >= up:
            side = -1
        if side == 0:
            continue
        sl = b.c[i] - side * 1.5 * a[i]
        tp = mid
        out.append(_sig(b.t[i] + tf * 60, side, sl, tp, a[i], 0, "canal"))
    return out


def run_fixed(bars, signals, meta, spread_x):
    equity = START
    peak = START
    peak_before = START
    max_dd = 0.0
    trades = []
    ruined = False
    ruin_t = None
    sigs = sorted(signals, key=lambda s: s["t_close"])
    si = 0
    pos = None
    n = len(bars)
    for i in range(n):
        if ruined:
            break
        t = int(bars.t[i])
        sp = float(bars.spread[i]) * spread_x
        if pos is not None:
            side = pos["side"]
            hi = float(bars.h[i]); lo = float(bars.l[i]); op = float(bars.o[i])
            hit_sl = (lo <= pos["sl"]) if side > 0 else (hi + sp >= pos["sl"])
            hit_tp = False
            if pos["tp"] is not None:
                hit_tp = (hi >= pos["tp"]) if side > 0 else (lo + sp <= pos["tp"])
            px = None
            reason = None
            if hit_sl:
                px = min(pos["sl"], op) if side > 0 else max(pos["sl"], op + sp)
                reason = "sl"
            elif hit_tp:
                px = pos["tp"]
                reason = "tp"
            else:
                if pos["trail"] > 0 and pos["atr"] > 0:
                    if side > 0:
                        pos["best"] = max(pos["best"], hi)
                        pos["sl"] = max(pos["sl"], pos["best"] - pos["trail"] * pos["atr"])
                    else:
                        pos["best"] = min(pos["best"], lo + sp)
                        pos["sl"] = min(pos["sl"], pos["best"] + pos["trail"] * pos["atr"])
                held = t - pos["t"]
                hour = datetime.fromtimestamp(t, timezone.utc).hour
                flat = pos["flatten"] is not None and hour >= pos["flatten"]
                if (pos["hold"] > 0 and held >= pos["hold"]) or flat:
                    px = op if side > 0 else op + sp
                    reason = "time"
            if px is not None:
                raw = side * (px - pos["entry"]) * LOT * meta["value"]
                nights = max(0, t // 86400 - pos["t"] // 86400)
                swap_rate = meta["swap_l"] if side > 0 else meta["swap_s"]
                pnl = raw + nights * swap_rate * LOT
                equity += pnl
                trades.append({"pnl": pnl, "t_out": t, "equity": equity})
                peak = max(peak, equity)
                dd = 0.0 if peak <= 0 else (peak - equity) / peak
                max_dd = max(max_dd, dd)
                if equity > peak_before and not ruined:
                    peak_before = equity
                pos = None
                if equity <= RUIN:
                    ruined = True
                    ruin_t = t
                    break
        if pos is None and not ruined:
            while si < len(sigs) and sigs[si]["t_close"] <= t:
                sg = sigs[si]
                si += 1
                if sg["t_close"] > t:
                    continue
                side = sg["side"]
                op = float(bars.o[i])
                entry = op + sp if side > 0 else op
                sl = sg["sl"]
                if side > 0 and sl >= entry:
                    continue
                if side < 0 and sl <= entry:
                    continue
                pos = {
                    "side": side, "entry": entry, "sl": sl, "tp": sg["tp"],
                    "t": t, "trail": sg["trail_atr"], "atr": sg["atr"],
                    "hold": sg["max_hold_sec"], "best": entry,
                    "flatten": sg.get("flatten_hour"),
                }
                break
    wins = sum(1 for x in trades if x["pnl"] > 0)
    losses = sum(1 for x in trades if x["pnl"] <= 0)
    gp = sum(x["pnl"] for x in trades if x["pnl"] > 0)
    gl = -sum(x["pnl"] for x in trades if x["pnl"] <= 0)
    return {
        "n": len(trades),
        "wins": wins,
        "losses": losses,
        "winrate": (100.0 * wins / len(trades)) if trades else 0.0,
        "pf": (gp / gl) if gl > 0 else (99.0 if gp > 0 else 0.0),
        "net": equity - START,
        "max_dd_pct": 100.0 * max_dd,
        "peak_equity": peak,
        "final_equity": equity,
        "ruin": ruined,
        "ruin_date": datetime.fromtimestamp(ruin_t, timezone.utc).strftime("%Y-%m-%d") if ruin_t else None,
        "trades": trades,
    }


# EA -> variantes. parity: rules = regles publiees recodees; indicatif = approximation
CATALOG = []


def add(ea, instruments, variants, parity, style, magic_base):
    CATALOG.append({
        "ea": ea, "instruments": instruments, "variants": variants,
        "parity": parity, "style": style, "magic_base": magic_base,
    })


ALL = list(INSTR)
CRYPTO = ["BTCUSD", "BTCUSDT", "ETHUSD", "ETHUSDT", "SOLUSDT"]
IDX = ["NAS100.s", "US30", "GER40", "USTEC"]
FX = ["EURUSD", "GBPUSD", "USDJPY"]

add("Elan.mq5", CRYPTO + IDX + FX + ["XAUUSD"],
    [("elan_bougie_m15", lambda m: sig_elan(m, 15, "bougie")),
     ("elan_exces_h1", lambda m: sig_elan(m, 60, "exces"))],
    "rules", "longterme", 20261400)
add("ReplisNAS.mq5", IDX, 
    [("rsi2_5", lambda m: sig_rsi2(m, 5, 3.0)), ("rsi2_10", lambda m: sig_rsi2(m, 10, 3.0))],
    "rules", "longterme", 20261410)
add("RsiSuiviH4.mq5", CRYPTO + IDX + FX + ["XAUUSD"],
    [("rsi_70_30", lambda m: sig_rsi_suivi(m, 70, 30)), ("rsi_65_35", lambda m: sig_rsi_suivi(m, 65, 35))],
    "rules", "longterme", 20261420)
add("BtcRetourMoyenne.mq5", CRYPTO,
    [("fade20", lambda m: sig_fade_break(m, 20, 4.0, 2.2)), ("fade30", lambda m: sig_fade_break(m, 30, 4.0, 2.2))],
    "rules", "longterme", 20261430)
add("BtcMaReversion.mq5", CRYPTO + FX + ["XAUUSD"],
    [("ma_2atr", lambda m: sig_ma_rev(m, 15, 2.0)), ("ma_3atr", lambda m: sig_ma_rev(m, 15, 3.0))],
    "indicatif", "longterme", 20261440)
add("BtcMeanReversionLR.mq5", CRYPTO,
    [("lr_2atr", lambda m: sig_ma_rev(m, 5, 2.0)), ("lr_2_5", lambda m: sig_ma_rev(m, 5, 2.5))],
    "indicatif", "longterme", 20261450)
add("QueuBreakoutEA.mq5", ALL,
    [("donch_h1_20", lambda m: sig_donchian(m, 60, 20, 2.0)), ("donch_h4_20", lambda m: sig_donchian(m, 240, 20, 2.5))],
    "indicatif", "longterme", 20261460)
add("APEX_Donchian_v1.mq5", ALL,
    [("apex_h4_20", lambda m: sig_donchian(m, 240, 20, 2.0)), ("apex_h4_55", lambda m: sig_donchian(m, 240, 55, 2.5))],
    "indicatif", "longterme", 20261470)
add("GoldEmaCrossRsi.mq5", ["XAUUSD"],
    [("ema_h1", lambda m: sig_ema_cross(m, 60))],
    "rules", "longterme", 20261480)
add("CanalContact.mq5", ALL,
    [("contact_m15_80", lambda m: sig_channel_touch(m, 15, 80)), ("contact_h1_50", lambda m: sig_channel_touch(m, 60, 50))],
    "indicatif", "longterme", 20261490)
add("CanalCassure.mq5", ALL,
    [("cassure_m30_50", lambda m: sig_donchian(m, 30, 50, 1.5)), ("cassure_m30_200", lambda m: sig_donchian(m, 30, 200, 1.5))],
    "indicatif", "longterme", 20261500)
add("VmcCassure.mq5", CRYPTO + IDX,
    [("vmc_proxy_m30", lambda m: sig_donchian(m, 30, 40, 1.5))],
    "indicatif", "longterme", 20261510)
add("FVG_ENTREE_DIRECTE.mq5", ALL,
    [("fvg_m15", lambda m: sig_fvg(m, 15)), ("fvg_h1", lambda m: sig_fvg(m, 60))],
    "indicatif", "longterme", 20261520)
add("FvgLiquidityEngine.mq5", IDX,
    [("fvgle_proxy_m15", lambda m: sig_fvg(m, 15))],
    "indicatif", "longterme", 20261530)
add("ConfluenceEA_BTC.mq5", CRYPTO,
    [("conf_proxy", lambda m: sig_ema_cross(m, 60))],
    "indicatif", "longterme", 20261540)
add("ConfluenceEA_NAS100.mq5", IDX,
    [("conf_nas_proxy", lambda m: sig_ema_cross(m, 60))],
    "indicatif", "longterme", 20261550)
add("NasOrbRegime.mq5", IDX,
    [("orb", lambda m: [_adapt(s) for s in S.nas_orb_regime(m)])],
    "rules", "longterme", 20261560)
add("NasOvernightTrend.mq5", IDX,
    [("overnight", lambda m: [_adapt(s) for s in S.nas_overnight_trend(m)])],
    "rules", "longterme", 20261570)
add("NasTrendPullback.mq5", IDX,
    [("pullback", lambda m: [_adapt(s) for s in S.nas_trend_pullback(m)])],
    "rules", "longterme", 20261580)
add("NasEnsemble.mq5", IDX,
    [("ensemble", lambda m: [_adapt(s) for s in S.nas_ensemble(m)])],
    "rules", "longterme", 20261590)
add("BtcRegimeEA.mq5", ["BTCUSD", "BTCUSDT"],
    [("router", lambda m: [_adapt(s) for s in S.btc_router(m)])],
    "rules", "longterme", 20261600)
add("VModelBTC.mq5", ["BTCUSD", "BTCUSDT"],
    [("vmodel_proxy", lambda m: sig_fvg(m, 5))],
    "indicatif", "longterme", 20261610)
add("VModelBTC_Trail.mq5", ["BTCUSD"],
    [("vmodel_trail_proxy", lambda m: sig_fvg(m, 5))],
    "indicatif", "longterme", 20261620)
add("VModelBTC_Cont.mq5", ["BTCUSD"],
    [("vmodel_cont_proxy", lambda m: sig_donchian(m, 15, 20, 2.0))],
    "indicatif", "longterme", 20261630)
add("VModel22Hardened.mq5", IDX,
    [("v22_proxy", lambda m: sig_fvg(m, 5))],
    "indicatif", "longterme", 20261640)
add("VModel22Trail.mq5", IDX,
    [("v22_trail_proxy", lambda m: sig_fvg(m, 5))],
    "indicatif", "longterme", 20261650)
add("VModel22_TPfixe.mq5", IDX,
    [("v22_tp_proxy", lambda m: sig_fvg(m, 5))],
    "indicatif", "longterme", 20261660)
add("VModelGold.mq5", ["XAUUSD"],
    [("vgold_proxy", lambda m: sig_fvg(m, 5))],
    "indicatif", "longterme", 20261670)
add("FundingExtremeBTC.mq5", ["BTCUSD"],
    [],
    "non_teste", "longterme", 20261680)
add("CANAL_SCALP_GRID_V2.mq5", ["BTCUSD", "NAS100.s"],
    [("csg_proxy", lambda m: sig_channel_touch(m, 15, 120))],
    "indicatif", "agressif", 20261690)
add("CANAL_SCALP_GRID_V2G.mq5", ["BTCUSD"],
    [("csg_g_proxy", lambda m: sig_channel_touch(m, 15, 120))],
    "indicatif", "agressif", 20261700)
add("CANAL_SCALP_GRID_V2R.mq5", ["BTCUSD"],
    [("csg_r_proxy", lambda m: sig_channel_touch(m, 15, 120))],
    "indicatif", "agressif", 20261710)
add("CANAL_SCALP_GRID_V2_EPURE.mq5", ["BTCUSD"],
    [("csg_e_proxy", lambda m: sig_channel_touch(m, 15, 120))],
    "indicatif", "agressif", 20261720)
add("CanalMartingaleCalib.mq5", ["BTCUSD", "NAS100.s"],
    [("mart_proxy", lambda m: sig_channel_touch(m, 30, 100))],
    "indicatif", "agressif", 20261730)


def slim(res):
    return {k: res[k] for k in res if k != "trades"}


def pick_2025(bars, meta, variants):
    best = None
    scored = []
    y = slice_year(bars, 2025)
    for name, fn in variants:
        try:
            sigs = fn(y)
        except Exception as e:
            scored.append({"variant": name, "error": str(e)})
            continue
        res = run_fixed(y, sigs, meta, 1.0)
        row = {"variant": name, **slim(res)}
        scored.append(row)
        key = (res["n"] >= 15, res["pf"], res["net"])
        if best is None or key > best[0]:
            best = (key, name, fn, row)
    return best, scored


def main():
    loaded = {}
    missing = []
    for name in INSTR:
        bars = load_instrument(name)
        if bars is None:
            missing.append(name)
            print("MISSING", name, flush=True)
        else:
            loaded[name] = bars
            print("LOAD", name, len(bars), flush=True)

    results = []
    for spec in CATALOG:
        if not spec["variants"]:
            results.append({
                "ea": spec["ea"], "instrument": "BTCUSD", "status": "non_teste",
                "why": "pas de CSV de funding dans le depot ni telecharge pour ce passage",
                "pass": False, "parity": spec["parity"],
            })
            continue
        for inst in spec["instruments"]:
            if inst not in loaded:
                results.append({
                    "ea": spec["ea"], "instrument": inst, "status": "donnees_absentes",
                    "pass": False, "parity": spec["parity"],
                })
                continue
            meta = INSTR[inst]
            bars = loaded[inst]
            best, scored = pick_2025(bars, meta, spec["variants"])
            if best is None:
                results.append({"ea": spec["ea"], "instrument": inst, "status": "erreur", "pass": False})
                continue
            _, vname, fn, y25 = best
            y26b = slice_year(bars, 2026)
            r26 = slim(run_fixed(y26b, fn(y26b), meta, 1.0))
            r26s = slim(run_fixed(y26b, fn(y26b), meta, 1.5))
            dd_lim = 50.0 if spec["style"] == "agressif" else 20.0
            passed = (
                y25["pf"] > 1.0 and r26["pf"] > 1.0 and r26s["pf"] > 1.0
                and y25["n"] >= 15 and r26["n"] >= 10
                and y25["max_dd_pct"] <= dd_lim and r26["max_dd_pct"] <= dd_lim
                and (not y25["ruin"]) and (not r26["ruin"]) and (not r26s["ruin"])
            )
            label = "PU Prime" if meta["src"] == "puprime" else "donnees externes, indicatif"
            row = {
                "ea": spec["ea"], "instrument": inst, "variant": vname,
                "parity": spec["parity"], "style": spec["style"], "data": label,
                "y2025": y25, "y2026": r26, "y2026_stress": r26s,
                "dd_limit": dd_lim, "pass": passed, "grid_2025": scored,
            }
            results.append(row)
            print(("PASS" if passed else "fail"), spec["ea"], inst, vname,
                  "pf", round(y25["pf"], 2), round(r26["pf"], 2), "dd", round(r26["max_dd_pct"], 1), flush=True)

    passed = [r for r in results if r.get("pass")]
    # portefeuille : trades 2026 des PASS, un compte 1000, 0,01 lot deja dans le pnl
    port = {"n_pass": len(passed), "combined_net": 0.0, "combined_dd_pct": 0.0, "viable": False}
    if passed:
        events = []
        for r in passed:
            bars = loaded[r["instrument"]]
            y26b = slice_year(bars, 2026)
            fn = dict(next(s for s in CATALOG if s["ea"] == r["ea"])["variants"])[r["variant"]]
            full = run_fixed(y26b, fn(y26b), INSTR[r["instrument"]], 1.0)
            for tr in full["trades"]:
                events.append((tr["t_out"], tr["pnl"], r["ea"], r["instrument"]))
        events.sort()
        eq = START
        peak = START
        dd = 0.0
        for _, pnl, _, _ in events:
            eq += pnl
            peak = max(peak, eq)
            dd = max(dd, 0.0 if peak <= 0 else (peak - eq) / peak)
        port = {
            "n_pass": len(passed),
            "combined_net": eq - START,
            "combined_final": eq,
            "combined_dd_pct": 100.0 * dd,
            "viable": eq > START and dd <= 0.20 and eq > RUIN,
        }

    out = {
        "note": (
            "Lot 0,01, compte 1000, ruine a 500. Choix 2025, lecture 2026, stress spread x1,5. "
            "Les EA sans simulateur de parite MT5 sont indicatifs. "
            "Donnees externes : Dukascopy ou Binance, spread PU Prime suppose."
        ),
        "missing_instruments": missing,
        "n_rows": len(results),
        "n_pass": len(passed),
        "portfolio": port,
        "results": results,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2, default=float)
    print("wrote", OUT, "pass", len(passed), "portfolio", port, flush=True)


if __name__ == "__main__":
    main()
