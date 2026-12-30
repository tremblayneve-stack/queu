#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Iteration de la batterie : familles simples, plateau, 2024 / 2025 / 2026.

Choix sur 2025 seulement. 2026, stress spread x1,5, et 2024 si les donnees
existent. Une cellule n'est interessante que si un voisin de grille tient aussi.

    python3 tools/batterie_iteration.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "tools"))

from batterie_multi import INSTR, load_instrument, run_fixed, slice_year, _sig
from research.quant.data import resample, year_bounds
from research.quant.indicators import atr, ema, rsi

OUT = os.path.join(RACINE, "docs", "resultats", "batterie_iteration_20261230.json")

# instruments ajoutes pour cette iteration
EXTRA = {
    "XAGUSD": {"src": "externe", "file": "XAGUSD_M5_DUKASCOPY.csv.gz", "point": 0.001, "value": 5000.0,
               "swap_l": -3.0, "swap_s": 0.5, "kind": "metal"},
    "US500": {"src": "externe", "file": "USA500IDXUSD_M5_DUKASCOPY.csv.gz", "point": 0.01, "value": 1.0,
              "swap_l": -3.0, "swap_s": 0.3, "kind": "index"},
    "AUDUSD": {"src": "externe", "file": "AUDUSD_M5_DUKASCOPY.csv.gz", "point": 0.00001, "value": 100000.0,
               "swap_l": -2.0, "swap_s": -1.0, "kind": "fx"},
    "USDCAD": {"src": "externe", "file": "USDCAD_M5_DUKASCOPY.csv.gz", "point": 0.00001, "value": 75000.0,
               "swap_l": -1.0, "swap_s": -2.0, "kind": "fx"},
    "NZDUSD": {"src": "externe", "file": "NZDUSD_M5_DUKASCOPY.csv.gz", "point": 0.00001, "value": 100000.0,
               "swap_l": -2.0, "swap_s": -1.0, "kind": "fx"},
    "EURJPY": {"src": "externe", "file": "EURJPY_M5_DUKASCOPY.csv.gz", "point": 0.001, "value": 1000.0,
               "swap_l": 1.0, "swap_s": -6.0, "kind": "fx"},
    "BNBUSDT": {"src": "externe", "file": "BNBUSDT_M5_BINANCE.csv.gz", "point": 0.01, "value": 1.0,
                "swap_l": 0.0, "swap_s": 0.0, "kind": "crypto"},
    "XRPUSDT": {"src": "externe", "file": "XRPUSDT_M5_BINANCE.csv.gz", "point": 0.0001, "value": 1.0,
                "swap_l": 0.0, "swap_s": 0.0, "kind": "crypto"},
}


def load_any(name):
    if name in INSTR:
        return load_instrument(name)
    meta = EXTRA[name]
    path = os.path.join(RACINE, "docs", "donnees", "externes", meta["file"])
    if not os.path.exists(path):
        return None
    from batterie_multi import load_external
    return load_external(path, meta["point"])


def meta_of(name):
    return INSTR[name] if name in INSTR else EXTRA[name]


def slice_y(bars, year):
    t0, t1 = year_bounds(year)
    return bars.slice_time(t0, t1)


def sig_orb(m5, or_min, tp_r):
    """Cassure du range d'ouverture. Indices : 16:30 serveur. Or : 10:00 serveur ~ 08:00 UTC hiver."""
    from research.quant.data import server_parts
    hour, minute, _, _ = server_parts(m5.t)
    a = atr(m5.h, m5.l, m5.c, 14)
    out = []
    day = None
    or_h = or_l = None
    traded = False
    start = 16 * 60 + 30
    for i in range(20, len(m5)):
        d = int(m5.t[i] // 86400)
        if d != day:
            day = d
            or_h = or_l = None
            traded = False
        tod = int(hour[i]) * 60 + int(minute[i])
        if start <= tod < start + or_min:
            or_h = m5.h[i] if or_h is None else max(or_h, float(m5.h[i]))
            or_l = m5.l[i] if or_l is None else min(or_l, float(m5.l[i]))
            continue
        if traded or or_h is None or tod >= start + or_min + 180:
            continue
        if not np.isfinite(a[i]) or a[i] <= 0:
            continue
        side = 0
        if m5.c[i] > or_h:
            side = 1
        elif m5.c[i] < or_l:
            side = -1
        if side == 0:
            continue
        sl = or_l if side > 0 else or_h
        risk = abs(float(m5.c[i]) - sl)
        if risk <= 0:
            continue
        tp = float(m5.c[i]) + side * tp_r * risk
        out.append(_sig(m5.t[i] + 300, side, sl, tp, a[i], 0, "orb", flatten=22))
        traded = True
    return out


def sig_gold_orb(m5, or_min, tp_r):
    from research.quant.data import server_parts
    hour, minute, _, _ = server_parts(m5.t)
    a = atr(m5.h, m5.l, m5.c, 14)
    out = []
    day = None
    or_h = or_l = None
    traded = False
    start = 10 * 60  # 10:00 serveur
    for i in range(20, len(m5)):
        d = int(m5.t[i] // 86400)
        if d != day:
            day = d
            or_h = or_l = None
            traded = False
        tod = int(hour[i]) * 60 + int(minute[i])
        if start <= tod < start + or_min:
            or_h = m5.h[i] if or_h is None else max(or_h, float(m5.h[i]))
            or_l = m5.l[i] if or_l is None else min(or_l, float(m5.l[i]))
            continue
        if traded or or_h is None or tod >= start + or_min + 180:
            continue
        if not np.isfinite(a[i]):
            continue
        side = 1 if m5.c[i] > or_h else (-1 if m5.c[i] < or_l else 0)
        if side == 0:
            continue
        sl = or_l if side > 0 else or_h
        risk = abs(float(m5.c[i]) - sl)
        if risk <= 0:
            continue
        tp = float(m5.c[i]) + side * tp_r * risk
        out.append(_sig(m5.t[i] + 300, side, sl, tp, a[i], 0, "gold_orb", flatten=20))
        traded = True
    return out


def sig_overnight(m5, ema_n):
    """Achat a 22:55 serveur si la cloture precedente est au-dessus de l'EMA. Sortie 16:30."""
    from research.quant.data import server_parts
    d1 = resample(m5, 1440)
    e = ema(d1.c, ema_n)
    state = {int(d1.t[i] // 86400): (float(d1.c[i]), float(e[i])) for i in range(len(d1))}
    a = atr(d1.h, d1.l, d1.c, 14)
    atr_day = {int(d1.t[i] // 86400): float(a[i]) for i in range(len(d1))}
    hour, minute, _, _ = server_parts(m5.t)
    out = []
    for i in range(len(m5)):
        tod = int(hour[i]) * 60 + int(minute[i])
        if tod != 22 * 60 + 55:
            continue
        day = int(m5.t[i] // 86400)
        st = None
        aa = np.nan
        for k in range(1, 6):
            if day - k in state:
                st = state[day - k]
                aa = atr_day.get(day - k, np.nan)
                break
        if st is None or not np.isfinite(st[1]) or st[0] < st[1]:
            continue
        dist = 2.2 * aa if np.isfinite(aa) and aa > 0 else abs(float(m5.c[i])) * 0.01
        out.append(_sig(m5.t[i] + 300, 1, float(m5.c[i]) - dist, None, dist, 17 * 3600 + 1800, "overnight"))
    return out


def sig_fx_mr(m5, dist_atr, tf=60):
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
        sl = float(b.c[i] - side * 1.5 * a[i])
        tp = float(e[i])
        out.append(_sig(b.t[i] + tf * 60, side, sl, tp, a[i], 12 * tf * 60, "fx_mr"))
    return out


def sig_trend(m5, fast, slow, tf=240):
    b = resample(m5, tf)
    f = ema(b.c, fast)
    s = ema(b.c, slow)
    a = atr(b.h, b.l, b.c, 14)
    out = []
    for i in range(slow + 2, len(b)):
        if not all(np.isfinite(x) for x in (f[i], s[i], f[i - 1], s[i - 1], a[i])):
            continue
        side = 0
        if f[i - 1] <= s[i - 1] and f[i] > s[i]:
            side = 1
        elif f[i - 1] >= s[i - 1] and f[i] < s[i]:
            side = -1
        if side == 0:
            continue
        sl = float(b.c[i] - side * 2.5 * a[i])
        out.append(_sig(b.t[i] + tf * 60, side, sl, None, a[i], 0, "trend", trail=2.5))
    return out


FAMILIES = [
    {"name": "orb_indices", "instruments": ["NAS100.s", "US30", "US500", "GER40", "USTEC"],
     "grid": [("or15_tp1.5", lambda m: sig_orb(m, 15, 1.5)),
              ("or30_tp1.5", lambda m: sig_orb(m, 30, 1.5)),
              ("or30_tp2.0", lambda m: sig_orb(m, 30, 2.0)),
              ("or60_tp1.5", lambda m: sig_orb(m, 60, 1.5))]},
    {"name": "orb_or", "instruments": ["XAUUSD", "XAGUSD"],
     "grid": [("or15_tp1.5", lambda m: sig_gold_orb(m, 15, 1.5)),
              ("or30_tp1.5", lambda m: sig_gold_orb(m, 30, 1.5)),
              ("or30_tp2.0", lambda m: sig_gold_orb(m, 30, 2.0))]},
    {"name": "overnight", "instruments": ["NAS100.s", "US30", "US500", "GER40", "USTEC", "XAUUSD"],
     "grid": [("ema20", lambda m: sig_overnight(m, 20)),
              ("ema50", lambda m: sig_overnight(m, 50)),
              ("ema100", lambda m: sig_overnight(m, 100))]},
    {"name": "fx_mr", "instruments": ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "NZDUSD", "EURJPY"],
     "grid": [("d1.5", lambda m: sig_fx_mr(m, 1.5)),
              ("d2.0", lambda m: sig_fx_mr(m, 2.0)),
              ("d2.5", lambda m: sig_fx_mr(m, 2.5))]},
    {"name": "trend_h4", "instruments": ["BTCUSD", "BTCUSDT", "ETHUSD", "XAUUSD", "NAS100.s", "US30", "EURUSD", "USDJPY"],
     "grid": [("e10_30", lambda m: sig_trend(m, 10, 30)),
              ("e20_50", lambda m: sig_trend(m, 20, 50)),
              ("e20_100", lambda m: sig_trend(m, 20, 100))]},
]


def score(bars, meta, fn, year, spread_x):
    y = slice_y(bars, year)
    if len(y) < 500:
        return None
    return run_fixed(y, fn(y), meta, spread_x)


def slim(res):
    if res is None:
        return None
    return {k: res[k] for k in res if k != "trades"}


def neighbor_ok(rows, idx):
    # voisin = cellule adjacente dans la grille, PF 2025 > 1
    for j in (idx - 1, idx + 1):
        if 0 <= j < len(rows) and rows[j] and rows[j]["pf"] > 1.0 and rows[j]["n"] >= 15:
            return True
    return False


def main():
    names = sorted(set(n for f in FAMILIES for n in f["instruments"]))
    loaded = {}
    missing = []
    for n in names:
        b = load_any(n)
        if b is None:
            missing.append(n)
            print("MISSING", n, flush=True)
        else:
            loaded[n] = b
            print("LOAD", n, len(b), flush=True)

    results = []
    for fam in FAMILIES:
        for inst in fam["instruments"]:
            if inst not in loaded:
                results.append({"family": fam["name"], "instrument": inst, "status": "donnees_absentes", "interesting": False})
                continue
            bars = loaded[inst]
            meta = meta_of(inst)
            y25 = []
            for vname, fn in fam["grid"]:
                r = score(bars, meta, fn, 2025, 1.0)
                y25.append(None if r is None else {"variant": vname, **slim(r)})
                print(" 2025", fam["name"], inst, vname, None if r is None else (r["n"], round(r["pf"], 2)), flush=True)
            # plateau : parmi les cellules 2025 PF>1 avec un voisin PF>1, garder la PF mediane, pas le max
            cand = []
            for i, row in enumerate(y25):
                if row and row["pf"] > 1.0 and row["n"] >= 20 and neighbor_ok(y25, i):
                    cand.append((i, row))
            if not cand:
                results.append({
                    "family": fam["name"], "instrument": inst, "status": "pas_de_plateau_2025",
                    "grid_2025": y25, "interesting": False,
                    "data": "PU Prime" if meta["src"] == "puprime" else "donnees externes, indicatif",
                })
                continue
            cand.sort(key=lambda x: x[1]["pf"])
            idx, chosen = cand[len(cand) // 2]
            fn = fam["grid"][idx][1]
            r26 = slim(score(bars, meta, fn, 2026, 1.0))
            r26s = slim(score(bars, meta, fn, 2026, 1.5))
            r24 = slim(score(bars, meta, fn, 2024, 1.0))
            has_2024 = r24 is not None and r24["n"] >= 10
            interesting = (
                r26 and r26s
                and r26["pf"] > 1.0 and r26s["pf"] > 1.0
                and r26["n"] >= 15 and r26["net"] > 0
                and r26["max_dd_pct"] <= 20.0 and (not r26["ruin"]) and (not r26s["ruin"])
                and chosen["max_dd_pct"] <= 20.0 and (not chosen["ruin"])
                and ((not has_2024) or (r24["pf"] > 1.0 and r24["net"] > 0 and not r24["ruin"]))
            )
            # PU Prime n'a pas 2024 : le controle 2024 est exige seulement si les barres existent
            if meta["src"] == "puprime":
                interesting = interesting and not has_2024
                # pas de 2024 PU Prime : on ne declare pas 'interessant' sans troisieme regime
                interesting = False
                note = "PU Prime sans 2024 : plateau 2025/2026 note, pas classe interessant faute de troisieme regime"
            else:
                note = "donnees externes, indicatif"
            row = {
                "family": fam["name"], "instrument": inst, "variant": chosen["variant"],
                "data": "PU Prime" if meta["src"] == "puprime" else "donnees externes, indicatif",
                "y2024": r24, "y2025": chosen, "y2026": r26, "y2026_stress": r26s,
                "plateau": True, "interesting": bool(interesting), "note": note,
                "grid_2025": y25,
            }
            results.append(row)
            print(("INTEREST" if interesting else "hold"), fam["name"], inst, chosen["variant"],
                  "26", None if not r26 else round(r26["pf"], 2), flush=True)

    out = {
        "note": (
            "Choix du plateau sur 2025. 2026, stress x1,5, et 2024 si disponible. "
            "PU Prime commence en 2025 : aucune cellule PU Prime n'est classee interessante "
            "sans troisieme regime. Les donnees externes restent indicatives."
        ),
        "missing": missing,
        "n": len(results),
        "n_interesting": sum(1 for r in results if r.get("interesting")),
        "results": results,
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2, default=float)
    print("wrote", OUT, "interesting", out["n_interesting"], flush=True)


if __name__ == "__main__":
    main()
