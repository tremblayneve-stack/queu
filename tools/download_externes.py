#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Telecharge des historiques externes 2024-2026 et ecrit des M5 gzip.

Sources :
- Dukascopy datafeed, bougies M1 BID, horodatage UTC.
- Binance data.binance.vision, klines M5, horodatage UTC.

Le spread ecrit dans le CSV n'est PAS le spread Dukascopy. C'est un spread
PU Prime Standard suppose, en points du fichier (voir README).

    python3 tools/download_externes.py
"""
from __future__ import annotations

import csv
import gzip
import io
import lzma
import os
import struct
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RACINE, "docs", "donnees", "externes")
UA = "Mozilla/5.0"

# point du CSV = plus petite unite ecrite dans la colonne spread
# spread_pts * point = spread en prix
DUKA = {
    "XAUUSD": {"div": 1000.0, "point": 0.01, "spread_pts": 30},
    "EURUSD": {"div": 100000.0, "point": 0.00001, "spread_pts": 13},
    "GBPUSD": {"div": 100000.0, "point": 0.00001, "spread_pts": 15},
    "USDJPY": {"div": 1000.0, "point": 0.001, "spread_pts": 14},
    "ETHUSD": {"div": 1000.0, "point": 0.01, "spread_pts": 150},
    "DEUIDXEUR": {"div": 1000.0, "point": 0.01, "spread_pts": 180},
    "USA30IDXUSD": {"div": 1000.0, "point": 0.01, "spread_pts": 250},
    "USATECHIDXUSD": {"div": 1000.0, "point": 0.01, "spread_pts": 230},
}

BINANCE = {
    "BTCUSDT": {"spread_price": 17.0, "point": 0.01},
    "ETHUSDT": {"spread_price": 1.50, "point": 0.01},
    "SOLUSDT": {"spread_price": 0.05, "point": 0.001},
}


def fetch(url: str, tries: int = 6) -> bytes | None:
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(0.8 * (k + 1))
    print(" FAIL", url, last, flush=True)
    return None


def dukascopy_day(symbol: str, day: datetime, div: float):
    url = (
        f"https://datafeed.dukascopy.com/datafeed/{symbol}/"
        f"{day.year}/{day.month - 1:02d}/{day.day:02d}/BID_candles_min_1.bi5"
    )
    blob = fetch(url)
    if not blob:
        return []
    try:
        raw = lzma.decompress(blob)
    except lzma.LZMAError:
        return []
    rows = []
    base = int(day.replace(tzinfo=timezone.utc).timestamp())
    for i in range(0, len(raw) - 23, 24):
        t, o, c, l, h = struct.unpack(">5i", raw[i : i + 20])
        vol = struct.unpack(">f", raw[i + 20 : i + 24])[0]
        if o == 0 and h == 0:
            continue
        rows.append((base + t, o / div, h / div, l / div, c / div, vol))
    return rows


def to_m5(rows):
    buckets = {}
    for t, o, h, l, c, v in rows:
        b = t - (t % 300)
        if b not in buckets:
            buckets[b] = [o, h, l, c, v]
        else:
            rec = buckets[b]
            rec[1] = max(rec[1], h)
            rec[2] = min(rec[2], l)
            rec[3] = c
            rec[4] += v
    return [(t, *buckets[t]) for t in sorted(buckets)]


def write_gz(path, rows, spread_pts):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path, "wt") as f:
        f.write("temps_utc;open;high;low;close;volume;spread\n")
        for t, o, h, l, c, v in rows:
            ts = datetime.fromtimestamp(t, timezone.utc).strftime("%Y.%m.%d %H:%M")
            f.write(f"{ts};{o:.5f};{h:.5f};{l:.5f};{c:.5f};{v:.4f};{spread_pts}\n")


def download_duka(symbol: str):
    meta = DUKA[symbol]
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    end = datetime(2026, 12, 30, tzinfo=timezone.utc)
    days = []
    d = start
    while d < end:
        days.append(d)
        d += timedelta(days=1)
    rows = []
    ok = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(dukascopy_day, symbol, day, meta["div"]): day for day in days}
        for fut in as_completed(futs):
            part = fut.result()
            if part:
                ok += 1
                rows.extend(part)
    rows.sort()
    m5 = to_m5(rows)
    path = os.path.join(OUT, f"{symbol}_M5_DUKASCOPY.csv.gz")
    write_gz(path, m5, meta["spread_pts"])
    print(symbol, "days", ok, "m5", len(m5), "->", path, flush=True)
    return ok, len(m5)


def download_binance(symbol: str):
    meta = BINANCE[symbol]
    rows = []
    months = []
    for y in (2024, 2025, 2026):
        for m in range(1, 13):
            if y == 2026 and m == 12:
                continue
            months.append((y, m))
    for y, m in months:
        url = (
            "https://data.binance.vision/data/spot/monthly/klines/"
            f"{symbol}/5m/{symbol}-5m-{y}-{m:02d}.zip"
        )
        blob = fetch(url)
        if not blob:
            continue
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            name = z.namelist()[0]
            text = z.read(name).decode()
        for line in text.splitlines():
            p = line.split(",")
            if not p or not p[0].isdigit():
                continue
            raw_t = int(p[0])
            t = raw_t // 1000000 if raw_t > 10**14 else raw_t // 1000
            rows.append((t, float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5])))
    # decembre 2026 : fichiers journaliers
    day = datetime(2026, 12, 1, tzinfo=timezone.utc)
    end = datetime(2026, 12, 30, tzinfo=timezone.utc)
    while day < end:
        url = (
            "https://data.binance.vision/data/spot/daily/klines/"
            f"{symbol}/5m/{symbol}-5m-{day.strftime('%Y-%m-%d')}.zip"
        )
        blob = fetch(url, tries=3)
        if blob:
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                text = z.read(z.namelist()[0]).decode()
            for line in text.splitlines():
                p = line.split(",")
                if p and p[0].isdigit():
                    raw_t = int(p[0])
                    t = raw_t // 1000000 if raw_t > 10**14 else raw_t // 1000
                    rows.append((t, float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5])))
        day += timedelta(days=1)
    rows.sort()
    # dedupe
    dedup = []
    seen = set()
    for r in rows:
        if r[0] in seen:
            continue
        seen.add(r[0])
        dedup.append(r)
    spread_pts = int(round(meta["spread_price"] / meta["point"]))
    path = os.path.join(OUT, f"{symbol}_M5_BINANCE.csv.gz")
    write_gz(path, dedup, spread_pts)
    print(symbol, "m5", len(dedup), "->", path, flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    for sym in DUKA:
        download_duka(sym)
    for sym in BINANCE:
        download_binance(sym)


if __name__ == "__main__":
    main()
