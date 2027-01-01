# -*- coding: utf-8 -*-
"""Signaux des nouvelles familles et des temoins. Tout est causal."""
from __future__ import annotations

import numpy as np

from .data import Bars, resample, server_parts
from .indicators import adx, atr, bollinger, donchian_prev, ema, efficiency_ratio, rsi, rolling_max, rolling_min
from .regime import BEAR, BULL, RANGE


def _close_time(bars: Bars, i: int) -> int:
    return int(bars.t[i] + bars.minutes * 60)


def nas_orb_regime(m5: Bars, or_minutes: int = 30, tp_r: float = 1.8,
                   min_or_atr: float = 0.25, max_or_atr: float = 1.15) -> list[dict]:
    """Cassure du range d'ouverture NY, une fois par jour, flatten avant 16:00 NY."""
    h1_atr_src = resample(m5, 60)
    a = atr(h1_atr_src.h, h1_atr_src.l, h1_atr_src.c, 14)
    # ATR H1 connu a chaque M5 : dernier H1 clos
    atr_m5 = np.full(len(m5), np.nan)
    j = 0
    last = np.nan
    for i in range(len(m5)):
        while j < len(h1_atr_src) and h1_atr_src.t[j] + 3600 <= m5.t[i]:
            last = a[j]
            j += 1
        atr_m5[i] = last

    hour, minute, weekday, _ = server_parts(m5.t)
    sigs = []
    day = None
    or_h = or_l = None
    traded = False
    or_done = False
    for i in range(len(m5)):
        d = int(m5.t[i] // 86400)
        if d != day:
            day = d
            or_h = or_l = None
            traded = False
            or_done = False
        tod = int(hour[i]) * 60 + int(minute[i])
        # 16:30 serveur = 9:30 NY (verifie dans le depot)
        if 16 * 60 + 30 <= tod < 16 * 60 + 30 + or_minutes:
            or_h = m5.h[i] if or_h is None else max(or_h, m5.h[i])
            or_l = m5.l[i] if or_l is None else min(or_l, m5.l[i])
            continue
        if tod >= 16 * 60 + 30 + or_minutes:
            or_done = or_h is not None
        if not or_done or traded:
            continue
        # fenetre de cassure : jusqu'a 21:30 serveur (15:00 NY)
        if tod >= 21 * 60 + 30:
            continue
        width = or_h - or_l
        aa = atr_m5[i]
        if not np.isfinite(aa) or aa <= 0:
            continue
        if width < min_or_atr * aa or width > max_or_atr * aa:
            continue
        # spread trop large vs largeur
        if m5.spread[i] > 0.25 * width:
            continue
        side = 0
        if m5.c[i] > or_h:
            side = 1
        elif m5.c[i] < or_l:
            side = -1
        if side == 0:
            continue
        # stop = cote oppose du range, objectif en R, flatten 22h serveur ~16h NY
        sl = or_l if side > 0 else or_h
        # le prix d'entree n'est pas encore connu ; on pose tp depuis la cloture de signal
        entry_proxy = m5.c[i]
        risk = abs(entry_proxy - sl)
        if risk <= 0:
            continue
        tp = entry_proxy + side * tp_r * risk
        sigs.append({
            "t_close": _close_time(m5, i),
            "side": side,
            "sl": sl,
            "tp": tp,
            "trail_atr": 0.0,
            "atr": float(aa),
            "max_hold_sec": 0,
            "flatten_hour": 23,
            "tag": "nas_orb",
            "regime_req": None,
        })
        traded = True
    return sigs


def nas_overnight_trend(m5: Bars) -> list[dict]:
    """Achat a 23:00 serveur (16:00 NY) si la cloture journaliere precedente
    est au-dessus de l'EMA50. Sortie a 16:30 serveur le jour suivant.
    Regle figee sur 2025 : filtre de tendance, week-end conserve.
    """
    d1 = resample(m5, 1440)
    e50 = ema(d1.c, 50)
    state = {}
    for i in range(len(d1)):
        state[int(d1.t[i] // 86400)] = (float(d1.c[i]), float(e50[i]) if np.isfinite(e50[i]) else np.nan)
    hour, minute, _, _ = server_parts(m5.t)
    a = atr(d1.h, d1.l, d1.c, 14)
    atr_day = {}
    for i in range(len(d1)):
        atr_day[int(d1.t[i] // 86400)] = float(a[i]) if np.isfinite(a[i]) else np.nan
    sigs = []
    for i in range(len(m5)):
        tod = int(hour[i]) * 60 + int(minute[i])
        if tod != 22 * 60 + 55:
            continue
        day = int(m5.t[i] // 86400)
        st = None
        aa = np.nan
        for k in range(0, 6):
            if day - k in state:
                st = state[day - k]
                aa = atr_day.get(day - k, np.nan)
                break
        if st is None or not np.isfinite(st[1]) or st[0] < st[1]:
            continue
        stop_dist = 2.2 * aa if np.isfinite(aa) and aa > 0 else 180.0
        sigs.append({
            "t_close": _close_time(m5, i),
            "side": 1,
            "sl": float(m5.c[i] - stop_dist),
            "tp": None,
            "trail_atr": 0.0,
            "atr": float(stop_dist),
            "max_hold_sec": 17 * 3600 + 30 * 60,  # 23:00 -> 16:30 le lendemain
            "flatten_hour": None,
            "tag": "nas_overnight",
            "regime_req": None,
        })
    return sigs


def nas_trend_pullback(m5: Bars, swing: int = 5, rr: float = 2.2) -> list[dict]:
    h1 = resample(m5, 60)
    e20 = ema(h1.c, 20)
    e50 = ema(h1.c, 50)
    e200 = ema(h1.c, 200)
    r = rsi(h1.c, 14)
    a = atr(h1.h, h1.l, h1.c, 14)
    sigs = []
    for i in range(220, len(h1)):
        if not all(np.isfinite(x) for x in (e20[i], e50[i], e200[i], r[i], a[i])):
            continue
        side = 0
        if e50[i] > e200[i] and h1.c[i] > e200[i]:
            # repli : la bougie a touche l'EMA20 par le bas et cloture au-dessus, RSI revenu de zone 40-55
            if h1.l[i] <= e20[i] <= h1.c[i] and 38 <= r[i] <= 58 and h1.c[i] > h1.o[i]:
                side = 1
        elif e50[i] < e200[i] and h1.c[i] < e200[i]:
            if h1.h[i] >= e20[i] >= h1.c[i] and 42 <= r[i] <= 62 and h1.c[i] < h1.o[i]:
                side = -1
        if side == 0:
            continue
        if side > 0:
            sl = float(h1.l[i - swing + 1 : i + 1].min()) - 0.15 * a[i]
            risk = h1.c[i] - sl
            tp = h1.c[i] + rr * risk
        else:
            sl = float(h1.h[i - swing + 1 : i + 1].max()) + 0.15 * a[i]
            risk = sl - h1.c[i]
            tp = h1.c[i] - rr * risk
        if risk <= 0:
            continue
        sigs.append({
            "t_close": _close_time(h1, i),
            "side": side,
            "sl": sl,
            "tp": float(tp),
            "trail_atr": 0.0,
            "atr": float(a[i]),
            "max_hold_sec": 36 * 3600,
            "flatten_hour": None,
            "tag": "nas_pullback",
            "regime_req": None,
        })
    return sigs


def nas_ensemble(m5: Bars) -> list[dict]:
    """Tendance -> pullback ; range -> fade des extremes H1 pendant la session cash."""
    h1 = resample(m5, 60)
    e50 = ema(h1.c, 50)
    e200 = ema(h1.c, 200)
    a = atr(h1.h, h1.l, h1.c, 14)
    ad = adx(h1.h, h1.l, h1.c, 14)
    er = efficiency_ratio(h1.c, 20)
    mid, bb_h, bb_l = bollinger(h1.c, 20, 2.0)
    hour, minute, _, _ = server_parts(h1.t)
    pull = {(s["t_close"], s["side"]): s for s in nas_trend_pullback(m5)}
    sigs = []
    for i in range(220, len(h1)):
        if not all(np.isfinite(x) for x in (e50[i], e200[i], a[i], ad[i], er[i], mid[i])):
            continue
        tod = int(hour[i]) * 60 + int(minute[i])
        trend = ad[i] >= 22 and er[i] >= 0.22
        tclose = _close_time(h1, i)
        if trend:
            for side in (1, -1):
                s = pull.get((tclose, side))
                if s:
                    s = dict(s)
                    s["tag"] = "nas_ensemble_trend"
                    sigs.append(s)
        else:
            # fade seulement en session cash 16:30-23:00 serveur (9:30-16:00 NY)
            if not (16 * 60 + 30 <= tod < 23 * 60):
                continue
            side = 0
            if h1.c[i] < bb_l[i] and h1.c[i] > h1.o[i]:
                side = 1
            elif h1.c[i] > bb_h[i] and h1.c[i] < h1.o[i]:
                side = -1
            if side == 0:
                continue
            sl = h1.l[i] - 0.4 * a[i] if side > 0 else h1.h[i] + 0.4 * a[i]
            sigs.append({
                "t_close": tclose,
                "side": side,
                "sl": float(sl),
                "tp": float(mid[i]),
                "trail_atr": 0.0,
                "atr": float(a[i]),
                "max_hold_sec": 8 * 3600,
                "flatten_hour": 23,
                "tag": "nas_ensemble_range",
                "regime_req": None,
            })
    sigs.sort(key=lambda s: s["t_close"])
    return sigs


def _btc_h4_features(m5: Bars):
    h4 = resample(m5, 240)
    e21 = ema(h4.c, 21)
    e55 = ema(h4.c, 55)
    a = atr(h4.h, h4.l, h4.c, 14)
    hh, ll = donchian_prev(h4.h, h4.l, 20)
    return h4, e21, e55, a, hh, ll


def btc_bull_sustainable(m5: Bars, trail: float = 3.0) -> list[dict]:
    h4, e21, e55, a, hh, ll = _btc_h4_features(m5)
    sigs = []
    for i in range(60, len(h4)):
        if not all(np.isfinite(x) for x in (e21[i], e55[i], a[i], hh[i])):
            continue
        if not (e21[i] > e55[i]):
            continue
        breakout = h4.c[i] > hh[i] and h4.c[i - 1] <= hh[i]
        pull = h4.l[i] <= e21[i] <= h4.c[i] and h4.c[i] > h4.o[i]
        if not (breakout or pull):
            continue
        sl = float(min(h4.l[i], e55[i]) - 0.2 * a[i])
        if h4.c[i] - sl < 0.6 * a[i]:
            sl = float(h4.c[i] - 1.6 * a[i])
        sigs.append({
            "t_close": _close_time(h4, i),
            "side": 1,
            "sl": sl,
            "tp": None,
            "trail_atr": trail,
            "atr": float(a[i]),
            "max_hold_sec": 20 * 86400,
            "flatten_hour": None,
            "tag": "btc_bull",
            "regime_req": BULL,
        })
    return sigs


def btc_bear(m5: Bars, trail: float = 3.0) -> list[dict]:
    h4, e21, e55, a, hh, ll = _btc_h4_features(m5)
    sigs = []
    for i in range(60, len(h4)):
        if not all(np.isfinite(x) for x in (e21[i], e55[i], a[i], ll[i])):
            continue
        if not (e21[i] < e55[i]):
            continue
        breakdown = h4.c[i] < ll[i] and h4.c[i - 1] >= ll[i]
        rally_fail = h4.h[i] >= e21[i] >= h4.c[i] and h4.c[i] < h4.o[i]
        if not (breakdown or rally_fail):
            continue
        sl = float(max(h4.h[i], e55[i]) + 0.2 * a[i])
        if sl - h4.c[i] < 0.6 * a[i]:
            sl = float(h4.c[i] + 1.6 * a[i])
        sigs.append({
            "t_close": _close_time(h4, i),
            "side": -1,
            "sl": sl,
            "tp": None,
            "trail_atr": trail,
            "atr": float(a[i]),
            "max_hold_sec": 20 * 86400,
            "flatten_hour": None,
            "tag": "btc_bear",
            "regime_req": BEAR,
        })
    return sigs


def btc_range(m5: Bars) -> list[dict]:
    h1 = resample(m5, 60)
    a = atr(h1.h, h1.l, h1.c, 14)
    ad = adx(h1.h, h1.l, h1.c, 14)
    mid, bb_h, bb_l = bollinger(h1.c, 20, 2.0)
    sigs = []
    for i in range(40, len(h1)):
        if not all(np.isfinite(x) for x in (a[i], ad[i], mid[i], bb_h[i], bb_l[i])):
            continue
        if ad[i] > 18:
            continue
        side = 0
        if h1.c[i] < bb_l[i] and h1.c[i] > h1.o[i]:
            side = 1
        elif h1.c[i] > bb_h[i] and h1.c[i] < h1.o[i]:
            side = -1
        if side == 0:
            continue
        sl = float(h1.l[i] - 0.5 * a[i]) if side > 0 else float(h1.h[i] + 0.5 * a[i])
        sigs.append({
            "t_close": _close_time(h1, i),
            "side": side,
            "sl": sl,
            "tp": float(mid[i]),
            "trail_atr": 0.0,
            "atr": float(a[i]),
            "max_hold_sec": 18 * 3600,
            "flatten_hour": None,
            "tag": "btc_range",
            "regime_req": RANGE,
        })
    return sigs


def btc_router(m5: Bars) -> list[dict]:
    sigs = btc_bull_sustainable(m5) + btc_bear(m5) + btc_range(m5)
    sigs.sort(key=lambda s: s["t_close"])
    return sigs


def btc_bull_harvest(m5: Bars) -> list[dict]:
    """Meme entrees que le bull durable ; le risque et le retrait sont dans le moteur / harvest."""
    sigs = btc_bull_sustainable(m5, trail=2.4)
    for s in sigs:
        s["tag"] = "btc_bull_harvest"
    return sigs


# ----- temoins, logique simplifiee fidele aux presets -----

def baseline_elan_btc(m5: Bars) -> list[dict]:
    m15 = resample(m5, 15)
    a = atr(m15.h, m15.l, m15.c, 14)
    sigs = []
    for i in range(16, len(m15)):
        if not np.isfinite(a[i - 1]) or a[i - 1] <= 0:
            continue
        et = m15.h[i] - m15.l[i]
        if et <= 3.0 * a[i - 1] or et <= 0:
            continue
        side = 0
        if (m15.c[i] - m15.l[i]) / et >= 0.8:
            side = 1
        elif (m15.h[i] - m15.c[i]) / et >= 0.8:
            side = -1
        if side == 0:
            continue
        sl = float(m15.c[i] - side * 3.0 * a[i])
        sigs.append({
            "t_close": _close_time(m15, i), "side": side, "sl": sl, "tp": None,
            "trail_atr": 0.0, "atr": float(a[i]), "max_hold_sec": 12 * 15 * 60,
            "flatten_hour": None, "tag": "elan_btc", "regime_req": None,
        })
    return sigs


def baseline_elan_nas(m5: Bars) -> list[dict]:
    h1 = resample(m5, 60)
    a = atr(h1.h, h1.l, h1.c, 14)
    sigs = []
    for i in range(20, len(h1)):
        if not np.isfinite(a[i]) or a[i] <= 0:
            continue
        mv = h1.c[i] - h1.c[i - 3]
        side = 1 if mv > 2.5 * a[i] else (-1 if mv < -2.5 * a[i] else 0)
        if side == 0:
            continue
        sl = float(h1.c[i] - side * 1.0 * a[i])
        tp = float(h1.c[i] + side * 2.0 * a[i])
        sigs.append({
            "t_close": _close_time(h1, i), "side": side, "sl": sl, "tp": tp,
            "trail_atr": 0.0, "atr": float(a[i]), "max_hold_sec": 48 * 3600,
            "flatten_hour": None, "tag": "elan_nas", "regime_req": None,
        })
    return sigs


def baseline_replis_nas(m5: Bars) -> list[dict]:
    h1 = resample(m5, 60)
    r = rsi(h1.c, 2)
    e = ema(h1.c, 200)
    a = atr(h1.h, h1.l, h1.c, 14)
    sigs = []
    for i in range(210, len(h1)):
        if not all(np.isfinite(x) for x in (r[i], e[i], a[i])):
            continue
        if r[i] < 5 and h1.c[i] > e[i]:
            sl = float(h1.c[i] - 3.0 * a[i])
            sigs.append({
                "t_close": _close_time(h1, i), "side": 1, "sl": sl, "tp": None,
                "trail_atr": 0.0, "atr": float(a[i]), "max_hold_sec": 12 * 3600,
                "flatten_hour": None, "tag": "replis_nas", "regime_req": None,
            })
    return sigs


def baseline_canal_cassure(m5: Bars) -> list[dict]:
    """Approximation M30 : cassure Donchian 200, suivi, pente non codee a l'identique
    du canal de regression. Sert de temoin de famille, pas de parite MT5."""
    m30 = resample(m5, 30)
    a = atr(m30.h, m30.l, m30.c, 14)
    hh, ll = donchian_prev(m30.h, m30.l, 200)
    sigs = []
    for i in range(210, len(m30)):
        if not all(np.isfinite(x) for x in (a[i], hh[i], ll[i])):
            continue
        side = 0
        if m30.c[i] > hh[i]:
            side = 1
        elif m30.c[i] < ll[i]:
            side = -1
        if side == 0:
            continue
        sl = float(m30.c[i] - side * 1.5 * a[i])
        sigs.append({
            "t_close": _close_time(m30, i), "side": side, "sl": sl, "tp": None,
            "trail_atr": 1.5, "atr": float(a[i]), "max_hold_sec": 0,
            "flatten_hour": None, "tag": "canal_cassure", "regime_req": None,
        })
    return sigs
