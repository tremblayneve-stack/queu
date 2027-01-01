#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Feries, fermetures anticipees et bougies plates de l'or Dukascopy.

Le fichier brut n'est pas modifie.
    python3 tools/verif_qre_holidays.py
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timezone

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "tools"))
from serie_strategies import load_markets, resample  # noqa: E402
from verif_qre_presets import drop_gold_fillers  # noqa: E402


def good_friday(year):
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    easter = datetime(year, month, day, tzinfo=timezone.utc)
    return easter.timestamp() - 2 * 86400


def expected(ts, minutes):
    dt = datetime.fromtimestamp(int(ts), timezone.utc)
    if dt.weekday() == 5:
        return True
    if dt.weekday() == 6 and dt.hour < 22:
        return True
    if (dt.month, dt.day) in ((1, 1), (12, 25)):
        return True
    gf = datetime.fromtimestamp(good_friday(dt.year), timezone.utc)
    if dt.month == gf.month and dt.day == gf.day:
        return True
    if dt.hour >= 20 and minutes < 1440:
        if (dt.month, dt.day) in ((12, 24), (12, 31), (6, 19), (7, 3), (7, 4)):
            return True
        if dt.month == 11 and dt.weekday() == 4:
            # vendredi apres Thanksgiving : weekday Friday=4
            return True
    return False


def gaps(bars, minutes):
    step = minutes * 60
    bucket = (bars["t"] // step) * step
    present = set(int(x) for x in np.unique(bucket))
    cur = int(bucket[0])
    end = int(bucket[-1])
    missing = []
    unexpected = []
    while cur <= end:
        if cur not in present:
            missing.append(cur)
            if not expected(cur, minutes):
                unexpected.append(datetime.fromtimestamp(cur, timezone.utc).isoformat())
        cur += step
    return missing, unexpected


def main():
    mk = load_markets()
    gold = mk["XAUUSD"]
    raw_daily_missing, raw_daily_unexp = gaps(gold.b, 1440)
    raw_h4_missing, raw_h4_unexp = gaps(gold.b, 240)
    print("raw missing daily", len(raw_daily_missing), "unexpected", raw_daily_unexp)
    print("raw missing h4", len(raw_h4_missing), "unexpected", len(raw_h4_unexp))
    drop_gold_fillers(gold)
    d_miss, d_un = gaps(gold.b, 1440)
    h_miss, h_un = gaps(gold.b, 240)
    print("filtered missing daily", len(d_miss), "unexpected", d_un)
    print("filtered missing h4", len(h_miss), "unexpected", h_un)
    assert not d_un, d_un
    assert not h_un, h_un
    # fenetre courante : les 21 dernieres bougies disponibles existent
    daily = resample(gold.b, 1440)
    h4 = resample(gold.b, 240)
    assert len(daily["c"]) >= 21 and len(h4["c"]) >= 21
    print("last daily", datetime.fromtimestamp(int(daily["t"][-1]), timezone.utc).date())
    print("last h4", datetime.fromtimestamp(int(h4["t"][-1]), timezone.utc))
    print("holiday regression ok")


if __name__ == "__main__":
    main()
