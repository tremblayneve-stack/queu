# -*- coding: utf-8 -*-
"""Indicateurs causaux : la valeur a l'indice i n'utilise que les bougies <= i."""
from __future__ import annotations

import numpy as np


def ema(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=np.float64)
    if len(x) == 0:
        return out
    k = 2.0 / (n + 1.0)
    e = float(x[0])
    out[0] = e
    for i in range(1, len(x)):
        e = e + k * (float(x[i]) - e)
        out[i] = e
    # les n premieres valeurs restent biaisees par le depart ; on les invalide
    out[: max(0, n - 1)] = np.nan
    return out


def sma(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=np.float64)
    if len(x) < n:
        return out
    c = np.cumsum(np.insert(x.astype(np.float64), 0, 0.0))
    out[n - 1 :] = (c[n:] - c[:-n]) / n
    return out


def true_range(h, l, c) -> np.ndarray:
    prev = np.r_[c[0], c[:-1]]
    return np.maximum(h - l, np.maximum(np.abs(h - prev), np.abs(l - prev)))


def atr(h, l, c, n: int = 14) -> np.ndarray:
    return sma(true_range(h, l, c), n)


def rsi(c: np.ndarray, n: int = 14) -> np.ndarray:
    out = np.full_like(c, np.nan, dtype=np.float64)
    if len(c) <= n:
        return out
    d = np.diff(c, prepend=c[0])
    gain = np.maximum(d, 0.0)
    loss = np.maximum(-d, 0.0)
    ag = gain[1 : n + 1].mean()
    al = loss[1 : n + 1].mean()
    out[n] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    for i in range(n + 1, len(c)):
        ag = (ag * (n - 1) + gain[i]) / n
        al = (al * (n - 1) + loss[i]) / n
        out[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out


def donchian_prev(h, l, n: int):
    """Plus haut / plus bas des n bougies PRECEDENTES, bougie courante exclue."""
    hh = np.full(len(h), np.nan)
    ll = np.full(len(l), np.nan)
    for i in range(n, len(h)):
        hh[i] = h[i - n : i].max()
        ll[i] = l[i - n : i].min()
    return hh, ll


def efficiency_ratio(c: np.ndarray, n: int = 20) -> np.ndarray:
    out = np.full(len(c), np.nan)
    for i in range(n, len(c)):
        net = abs(c[i] - c[i - n])
        path = np.abs(np.diff(c[i - n : i + 1])).sum()
        out[i] = 0.0 if path <= 0 else net / path
    return out


def adx(h, l, c, n: int = 14) -> np.ndarray:
    """ADX de Wilder, causal."""
    N = len(c)
    out = np.full(N, np.nan)
    if N < 2 * n + 2:
        return out
    up = h[1:] - h[:-1]
    dn = l[:-1] - l[1:]
    plus_dm = np.where((up > dn) & (up > 0), up, 0.0)
    minus_dm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = true_range(h, l, c)[1:]
    atr_w = tr[:n].sum()
    pdm = plus_dm[:n].sum()
    mdm = minus_dm[:n].sum()
    dxs = []
    for i in range(n, len(tr)):
        atr_w = atr_w - atr_w / n + tr[i]
        pdm = pdm - pdm / n + plus_dm[i]
        mdm = mdm - mdm / n + minus_dm[i]
        pdi = 0.0 if atr_w == 0 else 100.0 * pdm / atr_w
        mdi = 0.0 if atr_w == 0 else 100.0 * mdm / atr_w
        s = pdi + mdi
        dx = 0.0 if s == 0 else 100.0 * abs(pdi - mdi) / s
        dxs.append(dx)
        # i dans tr correspond a la bougie i+1
        bar = i + 1
        if len(dxs) == n:
            out[bar] = float(np.mean(dxs))
        elif len(dxs) > n:
            out[bar] = (out[bar - 1] * (n - 1) + dx) / n
    return out


def rolling_max(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        out[i] = x[i - n + 1 : i + 1].max()
    return out


def rolling_min(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        out[i] = x[i - n + 1 : i + 1].min()
    return out


def bollinger(c: np.ndarray, n: int = 20, k: float = 2.0):
    mid = sma(c, n)
    sd = np.full(len(c), np.nan)
    for i in range(n - 1, len(c)):
        sd[i] = c[i - n + 1 : i + 1].std()
    return mid, mid + k * sd, mid - k * sd
