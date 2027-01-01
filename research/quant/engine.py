# -*- coding: utf-8 -*-
"""Moteur d'execution barre par barre, sans lookahead.

Regles :
- le signal est lu a la cloture d'une bougie de decision ;
- l'entree se fait a l'ouverture de la bougie d'execution suivante ;
- OHLC = bid ; achat au ask = bid + spread ;
- si stop et objectif tombent dans la meme bougie, le stop gagne ;
- une seule position a la fois.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .data import Bars, server_parts


@dataclass
class CostModel:
    slip: float
    spread_x: float = 1.0
    swap_long: float = 0.0    # $ / nuit / lot, negatif = on paie
    swap_short: float = 0.0
    value_per_price: float = 1.0  # $ par unite de prix et par lot
    commission_per_lot: float = 0.0


@dataclass
class RiskModel:
    equity0: float = 10000.0
    risk_pct: float = 0.40
    max_daily_loss_pct: float = 2.0
    max_dd_pct: float = 15.0
    dd_throttle_start: float = 8.0
    dd_throttle_full: float = 14.0


def _nights(t_in: int, t_out: int) -> int:
    """Nombre de rollovers serveur (minuit) traverses, vendredi compte triple plus tard."""
    d0 = t_in // 86400
    d1 = t_out // 86400
    return max(0, d1 - d0)


def _swap_nights(t_in: int, t_out: int) -> int:
    n = 0
    d0 = t_in // 86400
    d1 = t_out // 86400
    for d in range(d0, d1):
        # weekday: 1970-01-01 jeudi ; lundi=0
        wd = (d + 3) % 7
        n += 3 if wd == 4 else 1  # vendredi triple
    return n


def run_backtest(
    exec_bars: Bars,
    signals: list[dict],
    costs: CostModel,
    risk: RiskModel,
    regime_exec: np.ndarray | None = None,
) -> list[dict]:
    """signals: dicts avec cles
    t_close, side, sl, tp (nan si aucun), trail_atr (0 si aucun), atr, max_hold_sec,
    flatten_hour (None), tag, regime_req (None ou int)
    sl/tp sont des PRIX absolus calcules sur la bougie de signal (bid).
    """
    trades = []
    if not signals:
        return trades
    equity = risk.equity0
    peak = equity
    day_id = None
    day_pnl = 0.0
    halted_day = False
    halted_all = False
    sig_i = 0
    n = len(exec_bars)
    # index des signaux par temps de cloture
    # on avance dans les barres
    open_pos = None
    hour, minute, weekday, _ = server_parts(exec_bars.t)

    def close_pos(i, px, reason):
        nonlocal equity, peak, day_pnl, open_pos, halted_day, halted_all
        side = open_pos["side"]
        lots = open_pos["lots"]
        raw = side * (px - open_pos["entry"]) * lots * costs.value_per_price
        nights = _swap_nights(open_pos["t"], int(exec_bars.t[i]))
        swap = nights * (costs.swap_long if side > 0 else costs.swap_short) * lots
        comm = costs.commission_per_lot * lots
        pnl = raw + swap - comm
        risk_usd = open_pos["risk_usd"]
        r = 0.0 if risk_usd <= 0 else pnl / risk_usd
        equity += pnl
        peak = max(peak, equity)
        day_pnl += pnl
        month = _month(int(exec_bars.t[i]))
        year = _year(int(open_pos["t_sig"]))
        reg = int(regime_exec[open_pos["i_in"]]) if regime_exec is not None else 0
        trades.append({
            "t_in": open_pos["t"],
            "t_out": int(exec_bars.t[i]),
            "side": side,
            "entry": open_pos["entry"],
            "exit": px,
            "lots": lots,
            "pnl": pnl,
            "r": r,
            "reason": reason,
            "tag": open_pos["tag"],
            "month": month,
            "year": year,
            "regime": reg,
            "equity": equity,
        })
        if risk.max_daily_loss_pct > 0 and day_pnl <= -risk.equity0 * risk.max_daily_loss_pct / 100.0:
            # coupe sur le capital de depart de journee approxime par equity - day_pnl
            halted_day = True
        dd = 0.0 if peak <= 0 else 100.0 * (peak - equity) / peak
        if risk.max_dd_pct > 0 and dd >= risk.max_dd_pct:
            halted_all = True
        open_pos = None

    i = 0
    while i < n:
        t = int(exec_bars.t[i])
        d = t // 86400
        if day_id != d:
            day_id = d
            day_pnl = 0.0
            halted_day = False

        # gestion position
        if open_pos is not None:
            side = open_pos["side"]
            sp = float(exec_bars.spread[i]) * costs.spread_x
            hi = float(exec_bars.h[i])
            lo = float(exec_bars.l[i])
            op = float(exec_bars.o[i])
            # prix de sortie mark-to-market conservateur
            sl = open_pos["sl"]
            tp = open_pos["tp"]
            hit_sl = hit_tp = False
            if side > 0:
                if lo <= sl:
                    hit_sl = True
                if np.isfinite(tp) and hi >= tp:
                    hit_tp = True
            else:
                # short : stop/objectif juges sur l'ask
                if hi + sp >= sl:
                    hit_sl = True
                if np.isfinite(tp) and lo + sp <= tp:
                    hit_tp = True
            if hit_sl:
                if side > 0:
                    px = min(sl, op) - costs.slip
                else:
                    px = max(sl, op + sp) + costs.slip
                close_pos(i, px, "sl")
            elif hit_tp:
                if side > 0:
                    px = tp - costs.slip
                else:
                    px = tp + costs.slip
                close_pos(i, px, "tp")
            else:
                # trail sur cloture de bougie d'execution, applique a partir de la suivante
                if open_pos["trail_atr"] > 0 and open_pos["atr"] > 0:
                    if side > 0:
                        open_pos["best"] = max(open_pos["best"], hi)
                        new_sl = open_pos["best"] - open_pos["trail_atr"] * open_pos["atr"]
                        open_pos["sl"] = max(open_pos["sl"], new_sl)
                    else:
                        open_pos["best"] = min(open_pos["best"], lo + sp)
                        new_sl = open_pos["best"] + open_pos["trail_atr"] * open_pos["atr"]
                        open_pos["sl"] = min(open_pos["sl"], new_sl)
                # sortie temps / flatten
                flatten = open_pos["flatten_hour"]
                timed = open_pos["max_hold_sec"] > 0 and (t - open_pos["t"]) >= open_pos["max_hold_sec"]
                flat_now = flatten is not None and int(hour[i]) >= flatten and int(hour[i]) < flatten + 2
                if timed or flat_now:
                    if side > 0:
                        px = op - costs.slip
                    else:
                        px = op + sp + costs.slip
                    close_pos(i, px, "time" if timed else "flatten")

        # nouvelles entrees : signaux dont la cloture est <= ouverture de cette barre
        # et strictement avant, pour ne pas entrer sur la bougie du signal
        while sig_i < len(signals) and signals[sig_i]["t_close"] <= t:
            sig = signals[sig_i]
            sig_i += 1
            if open_pos is not None or halted_day or halted_all:
                continue
            if sig["t_close"] > t:
                continue
            # le signal doit etre strictement anterieur a cette ouverture
            if sig["t_close"] == t and exec_bars.minutes > 0:
                # cloture TF et ouverture suivante peuvent partager le timestamp
                # on autorise l'entree sur la barre qui COMMENCE a t_close
                pass
            if regime_exec is not None and sig.get("regime_req") is not None:
                if int(regime_exec[i]) != int(sig["regime_req"]):
                    continue
            side = int(sig["side"])
            if side == 0:
                continue
            sp = float(exec_bars.spread[i]) * costs.spread_x
            op = float(exec_bars.o[i])
            entry = op + sp + costs.slip if side > 0 else op - costs.slip
            sl = float(sig["sl"])
            # recaler le stop pour qu'il reste du bon cote apres le cout d'entree
            if side > 0 and sl >= entry:
                continue
            if side < 0 and sl <= entry:
                continue
            dist = abs(entry - sl)
            if dist <= 0:
                continue
            dd = 0.0 if peak <= 0 else 100.0 * (peak - equity) / peak
            risk_pct = risk.risk_pct
            if dd >= risk.dd_throttle_full:
                continue
            if dd > risk.dd_throttle_start:
                frac = (risk.dd_throttle_full - dd) / max(1e-9, risk.dd_throttle_full - risk.dd_throttle_start)
                risk_pct *= max(0.15, frac)
            risk_usd = equity * risk_pct / 100.0
            lots = risk_usd / (dist * costs.value_per_price)
            if lots <= 0:
                continue
            tp = float(sig["tp"]) if sig.get("tp") is not None else np.nan
            open_pos = {
                "side": side,
                "entry": entry,
                "sl": sl,
                "tp": tp,
                "lots": lots,
                "risk_usd": risk_usd,
                "t": t,
                "t_sig": int(sig["t_close"]),
                "i_in": i,
                "trail_atr": float(sig.get("trail_atr") or 0.0),
                "atr": float(sig.get("atr") or 0.0),
                "best": entry,
                "max_hold_sec": int(sig.get("max_hold_sec") or 0),
                "flatten_hour": sig.get("flatten_hour"),
                "tag": sig.get("tag", ""),
            }
            # la bougie d'entree peut deja toucher le stop ou l'objectif
            hi = float(exec_bars.h[i]); lo = float(exec_bars.l[i]); op = float(exec_bars.o[i])
            sp2 = float(exec_bars.spread[i]) * costs.spread_x
            hit_sl = (lo <= sl) if side > 0 else (hi + sp2 >= sl)
            hit_tp = False
            if np.isfinite(tp):
                hit_tp = (hi >= tp) if side > 0 else (lo + sp2 <= tp)
            if hit_sl:
                px = (min(sl, op) - costs.slip) if side > 0 else (max(sl, op + sp2) + costs.slip)
                close_pos(i, px, "sl")
            elif hit_tp:
                px = (tp - costs.slip) if side > 0 else (tp + costs.slip)
                close_pos(i, px, "tp")
        i += 1

    if open_pos is not None:
        i = n - 1
        sp = float(exec_bars.spread[i]) * costs.spread_x
        px = float(exec_bars.c[i]) - costs.slip if open_pos["side"] > 0 else float(exec_bars.c[i]) + sp + costs.slip
        close_pos(i, px, "eod")
    return trades


def _month(t: int) -> str:
    # timestamp stocke comme heure serveur naive
    import datetime as dt
    d = dt.datetime.utcfromtimestamp(t)
    return f"{d.year:04d}-{d.month:02d}"


def _year(t: int) -> int:
    import datetime as dt
    return dt.datetime.utcfromtimestamp(t).year
