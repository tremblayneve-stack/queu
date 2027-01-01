# -*- coding: utf-8 -*-
"""Detecteur de regime BTC, uniquement sur bougies journalieres FERMEES."""
from __future__ import annotations

import numpy as np

from .data import Bars, resample
from .indicators import ema, efficiency_ratio, adx

BULL, BEAR, RANGE = 1, -1, 0
NOMS = {BULL: "haussier", BEAR: "baissier", RANGE: "range"}


def _warmup_closes() -> np.ndarray:
    """Clotures Binance 2024, uniquement pour amorcer EMA200. Aucun P&L."""
    import csv
    import os
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                        "docs", "donnees", "BTCUSDT_BINANCE_D1_2024_2025_contexte.csv")
    closes = []
    if not os.path.exists(path):
        return np.asarray(closes, dtype=np.float64)
    with open(path) as f:
        r = csv.DictReader(f)
        for row in r:
            if row["date_utc"].startswith("2024"):
                closes.append(float(row["close"]))
    return np.asarray(closes, dtype=np.float64)


def daily_regime(m5: Bars) -> tuple[Bars, np.ndarray]:
    """Rend les bougies D1 PU Prime et un regime par jour, connu a la cloture.

    L'EMA200 est amorcee avec les clotures Binance 2024, sinon les 200 premiers
    jours PU Prime (tout le premier semestre 2025) resteraient inclassables.
    Le P&L n'utilise jamais ces clotures Binance.
    """
    d1 = resample(m5, 1440)
    warm = _warmup_closes()
    closes = np.r_[warm, d1.c] if len(warm) else d1.c
    e50_all = ema(closes, 50)
    e200_all = ema(closes, 200)
    off = len(warm)
    e50 = e50_all[off:]
    e200 = e200_all[off:]
    ret60 = np.full(len(d1), np.nan)
    # rendement 60 j : si l'historique PU Prime est trop court, complete avec le warmup
    full = closes
    for i in range(len(d1)):
        j = off + i
        if j >= 60:
            ret60[i] = full[j] / full[j - 60] - 1.0
    reg = np.full(len(d1), RANGE, dtype=np.int8)
    for i in range(len(d1)):
        if not (np.isfinite(e50[i]) and np.isfinite(e200[i]) and np.isfinite(ret60[i])):
            continue
        if d1.c[i] > e200[i] and e50[i] > e200[i] and ret60[i] > 0.08:
            reg[i] = BULL
        elif d1.c[i] < e200[i] and e50[i] < e200[i] and ret60[i] < -0.08:
            reg[i] = BEAR
        else:
            reg[i] = RANGE
    return d1, reg


def regime_on_bars(exec_bars: Bars, d1: Bars, reg: np.ndarray) -> np.ndarray:
    """Regime utilisable a l'ouverture de chaque bougie d'execution :
    uniquement le dernier jour DEJA clos (pas le jour en cours)."""
    out = np.full(len(exec_bars), RANGE, dtype=np.int8)
    # cloture du jour j connue a partir du premier timestamp >= t_j + 86400
    close_t = d1.t + 86400
    j = 0
    last = RANGE
    for i, t in enumerate(exec_bars.t):
        while j < len(close_t) and close_t[j] <= t:
            last = int(reg[j])
            j += 1
        out[i] = last
    return out


def regime_table(d1: Bars, reg: np.ndarray) -> list[dict]:
    rows = []
    for i in range(len(d1)):
        rows.append({
            "t": int(d1.t[i]),
            "close": float(d1.c[i]),
            "regime": NOMS[int(reg[i])],
        })
    return rows
