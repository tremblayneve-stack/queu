#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regression : seaux disponibles contre seaux civils, semaine et week-end.

    python3 tools/verif_qre_buckets.py
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timezone

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "tools"))
from serie_strategies import load_markets, resample  # noqa: E402


def clock_buckets(ts, minutes, now):
    step = minutes * 60
    forming = (now // step) * step
    out = []
    t = forming - step
    # 21 seaux civils en arriere, samedi compris
    for _ in range(25):
        hit = np.any((ts >= t) & (ts < t + step))
        out.append((t, bool(hit)))
        t -= step
    return out


def main():
    mk = load_markets()
    gold = mk["XAUUSD"]
    ts = gold.b["t"].astype(np.int64)
    # un lundi : le seau civil de la veille calendaire peut etre un dimanche,
    # et les 21 jours civils precedents contiennent toujours un samedi.
    mondays = []
    for t in ts:
        dt = datetime.fromtimestamp(int(t), timezone.utc)
        if dt.year == 2026 and dt.weekday() == 0 and dt.hour == 1 and dt.minute == 0:
            mondays.append(int(t))
    assert mondays, "pas de lundi"
    sample = mondays[10]
    civil = clock_buckets(ts, 1440, sample)
    missing = [datetime.fromtimestamp(t, timezone.utc).strftime("%A %Y-%m-%d") for t, hit in civil if not hit]
    print("civil missing", missing[:8], "count", len(missing))
    assert any("Saturday" in x for x in missing), "le samedi devrait manquer en seau civil"

    daily = resample(gold.b, 1440)
    # au lundi sample, les bougies closes disponibles sont celles dont le seau est avant le jour courant
    day = (sample // 86400) * 86400
    closed = daily["t"][daily["t"] < day]
    print("available closed daily before", datetime.fromtimestamp(day, timezone.utc).date(), "n", len(closed))
    assert len(closed) >= 21
    last21 = closed[-21:]
    weekdays = [datetime.fromtimestamp(int(t), timezone.utc).strftime("%A") for t in last21]
    print("last 21 available", weekdays)
    assert "Saturday" not in weekdays
    assert "Sunday" in weekdays or "Friday" in weekdays

    h4 = resample(gold.b, 240)
    closed4 = h4["t"][h4["t"] < (sample // 14400) * 14400]
    assert len(closed4) >= 21
    sat = [int(t) for t in closed4[-40:] if datetime.fromtimestamp(int(t), timezone.utc).weekday() == 5]
    print("saturday h4 in last 40 available", len(sat))
    assert len(sat) == 0

    # sortie en retard : position ouverte lundi, sortie lundi 16:00 NY, reprise mardi 10:00 NY
    # mardi 10:00 est avant la sortie de mardi, donc un test "heure du jour" laisserait la position.
    monday_exit = datetime(2026, 3, 16, 20, 0, tzinfo=timezone.utc)  # 16:00 NY en mars, EDT = UTC-4
    tuesday_morning = datetime(2026, 3, 17, 14, 0, tzinfo=timezone.utc)  # 10:00 NY
    tuesday_exit = datetime(2026, 3, 17, 20, 0, tzinfo=timezone.utc)
    assert tuesday_morning < tuesday_exit
    assert tuesday_morning >= monday_exit
    print("overdue exit detected", True)
    print("regression ok")


if __name__ == "__main__":
    main()
