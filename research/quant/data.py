# -*- coding: utf-8 -*-
"""Chargement des bougies PU Prime et agregations sans regard vers le futur."""
from __future__ import annotations

import gzip
import os
from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DONNEES = os.path.join(RACINE, "docs", "donnees")
POINT = 0.01  # BTCUSD et NAS100.s : spread du fichier en points, 1 point = 0,01 de prix


@dataclass
class Bars:
    t: np.ndarray       # epoch secondes, heure serveur
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    spread: np.ndarray  # en unites de prix
    volume: np.ndarray
    minutes: int

    def __len__(self) -> int:
        return int(self.t.shape[0])

    def slice_time(self, t0: int | None, t1: int | None) -> "Bars":
        m = np.ones(len(self), dtype=bool)
        if t0 is not None:
            m &= self.t >= t0
        if t1 is not None:
            m &= self.t < t1
        return Bars(self.t[m], self.o[m], self.h[m], self.l[m], self.c[m],
                    self.spread[m], self.volume[m], self.minutes)


def _epoch(s: str) -> int:
    dt = datetime.strptime(s, "%Y.%m.%d %H:%M").replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def load_gz(path: str, minutes: int) -> Bars:
    ts, o, h, l, c, sp, vol = [], [], [], [], [], [], []
    with gzip.open(path, "rt") as f:
        header = f.readline()
        if "spread" not in header:
            raise ValueError(f"colonne spread absente: {path}")
        for line in f:
            p = line.strip().split(";")
            if len(p) < 7:
                continue
            ts.append(_epoch(p[0]))
            o.append(float(p[1])); h.append(float(p[2])); l.append(float(p[3])); c.append(float(p[4]))
            vol.append(float(p[5]))
            sp.append(float(p[6]) * POINT)
    return Bars(
        np.asarray(ts, dtype=np.int64),
        np.asarray(o, dtype=np.float64),
        np.asarray(h, dtype=np.float64),
        np.asarray(l, dtype=np.float64),
        np.asarray(c, dtype=np.float64),
        np.asarray(sp, dtype=np.float64),
        np.asarray(vol, dtype=np.float64),
        minutes,
    )


def _optional(path: str, minutes: int) -> Bars | None:
    if not os.path.exists(path):
        return None
    return load_gz(path, minutes)


def concat_bars(parts: list) -> Bars:
    parts = [p for p in parts if p is not None and len(p)]
    if not parts:
        raise FileNotFoundError("aucune bougie a concatener")
    parts = sorted(parts, key=lambda b: int(b.t[0]))
    minutes = parts[0].minutes
    arrays = {
        "t": np.concatenate([p.t for p in parts]),
        "o": np.concatenate([p.o for p in parts]),
        "h": np.concatenate([p.h for p in parts]),
        "l": np.concatenate([p.l for p in parts]),
        "c": np.concatenate([p.c for p in parts]),
        "spread": np.concatenate([p.spread for p in parts]),
        "volume": np.concatenate([p.volume for p in parts]),
    }
    _, idx = np.unique(arrays["t"], return_index=True)
    idx = np.sort(idx)
    return Bars(arrays["t"][idx], arrays["o"][idx], arrays["h"][idx], arrays["l"][idx],
                arrays["c"][idx], arrays["spread"][idx], arrays["volume"][idx], minutes)


def load_btc_m5(include_2024: bool = True) -> Bars:
    """Charge 2025-2026. Si BTCUSD_M5_2024.csv.gz est present, il est ajoute devant."""
    cur = load_gz(os.path.join(DONNEES, "BTCUSD_M5.csv.gz"), 5)
    if not include_2024:
        return cur
    old = _optional(os.path.join(DONNEES, "BTCUSD_M5_2024.csv.gz"), 5)
    return concat_bars([old, cur]) if old is not None else cur


def load_btc_m1(include_2024: bool = True) -> Bars:
    cur = load_gz(os.path.join(DONNEES, "BTCUSD_M1.csv.gz"), 1)
    if not include_2024:
        return cur
    old = _optional(os.path.join(DONNEES, "BTCUSD_M1_2024.csv.gz"), 1)
    return concat_bars([old, cur]) if old is not None else cur


def load_nas_m5(include_2024: bool = True) -> Bars:
    cur = load_gz(os.path.join(DONNEES, "NAS100_s_M5.csv.gz"), 5)
    if not include_2024:
        return cur
    old = _optional(os.path.join(DONNEES, "NAS100_s_M5_2024.csv.gz"), 5)
    return concat_bars([old, cur]) if old is not None else cur


def fichiers_2024_attendus() -> dict:
    noms = ("BTCUSD_M1_2024.csv.gz", "BTCUSD_M5_2024.csv.gz", "NAS100_s_M5_2024.csv.gz")
    return {n: os.path.exists(os.path.join(DONNEES, n)) for n in noms}


def resample(bars: Bars, minutes: int) -> Bars:
    """Agregat aligne sur l'horloge serveur. La bougie n'est connue qu'a sa cloture."""
    if minutes == bars.minutes:
        return bars
    if minutes % bars.minutes != 0:
        raise ValueError("la TF cible doit etre un multiple de la TF source")
    bucket = (bars.t // (minutes * 60)) * (minutes * 60)
    # frontieres
    cuts = np.flatnonzero(np.r_[True, bucket[1:] != bucket[:-1]])
    n = len(cuts)
    t = bucket[cuts]
    o = bars.o[cuts]
    h = np.empty(n); l = np.empty(n); c = np.empty(n); sp = np.empty(n); vol = np.empty(n)
    ends = np.r_[cuts[1:], len(bars)]
    for i, (a, b) in enumerate(zip(cuts, ends)):
        h[i] = bars.h[a:b].max()
        l[i] = bars.l[a:b].min()
        c[i] = bars.c[b - 1]
        sp[i] = bars.spread[b - 1]
        vol[i] = bars.volume[a:b].sum()
    return Bars(t, o, h, l, c, sp, vol, minutes)


def year_bounds(year: int) -> tuple[int, int]:
    t0 = int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp())
    t1 = int(datetime(year + 1, 1, 1, tzinfo=timezone.utc).timestamp())
    return t0, t1


def server_parts(t: np.ndarray):
    """Heure serveur decomposee. Les fichiers sont deja en heure serveur."""
    # epoch construit comme UTC naif : l'heure civile du timestamp EST l'heure serveur
    dt = t.astype("datetime64[s]")
    # numpy datetime64 n'a pas de fuseau ; on a stocke l'heure serveur comme si UTC
    days = t // 86400
    tod = t % 86400
    hour = tod // 3600
    minute = (tod % 3600) // 60
    # 1970-01-01 = jeudi. weekday lundi=0
    weekday = (days + 3) % 7
    return hour.astype(np.int16), minute.astype(np.int16), weekday.astype(np.int8), dt
