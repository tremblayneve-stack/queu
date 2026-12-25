#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lance la suite complete : audit implicite, IS 2025, OOS 2026, stress, regimes, harvest.

    python3 tools/run_quant_suite.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

from research.quant.data import load_btc_m5, load_nas_m5, year_bounds
from research.quant.engine import CostModel, RiskModel, run_backtest
from research.quant.harvest import bootstrap_cycles, choose_withdrawal, rolling_cycles
from research.quant.metrics import split_trades, trade_metrics
from research.quant.regime import BEAR, BULL, RANGE, NOMS, daily_regime, regime_on_bars
from research.quant import strategies as S

OUT = os.path.join(RACINE, "docs", "resultats", "quant_overhaul_20261224.json")

BTC_COST = CostModel(slip=2.0, swap_long=-34.9718, swap_short=0.0, value_per_price=1.0)
BTC_STRESS = CostModel(slip=5.0, spread_x=1.5, swap_long=-34.9718, swap_short=0.0, value_per_price=1.0)
NAS_COST = CostModel(slip=0.30, swap_long=-5.7591, swap_short=1.1322, value_per_price=1.0)
NAS_STRESS = CostModel(slip=1.0, spread_x=1.5, swap_long=-5.7591, swap_short=1.1322, value_per_price=1.0)


def _slice_signals(sigs, t0, t1):
    return [s for s in sigs if t0 <= s["t_close"] < t1]


def eval_one(name, bars, sigs, costs, risk, regime_exec, t0, t1):
    sub = bars.slice_time(t0, t1)
    # regime aligne sur la tranche : on recalcule l'index
    if regime_exec is None:
        reg = None
    else:
        m = (bars.t >= t0) & (bars.t < t1)
        reg = regime_exec[m]
    trades = run_backtest(sub, _slice_signals(sigs, t0, t1), costs, risk, reg)
    met = trade_metrics(trades, risk.equity0)
    by_year = split_trades(trades, "year")
    by_reg = {}
    if regime_exec is not None:
        named = []
        for tr in trades:
            tr = dict(tr)
            tr["regime_nom"] = NOMS.get(int(tr["regime"]), "?")
            named.append(tr)
        by_reg = split_trades(named, "regime_nom")
    return {"name": name, "metrics": met, "by_year": by_year, "by_regime": by_reg,
            "n_signals": len(_slice_signals(sigs, t0, t1)),
            "r_list": [t["r"] for t in trades]}


def pack(res):
    out = dict(res)
    out.pop("r_list", None)
    return out


def main():
    t_start = time.time()
    print("chargement...", flush=True)
    btc = load_btc_m5()
    nas = load_nas_m5()
    d1, reg_d = daily_regime(btc)
    reg_btc = regime_on_bars(btc, d1, reg_d)

    # couverture des regimes
    cover = {}
    for year in (2025, 2026):
        t0, t1 = year_bounds(year)
        m = (btc.t >= t0) & (btc.t < t1)
        vals, cnts = np.unique(reg_btc[m], return_counts=True)
        cover[str(year)] = {NOMS[int(v)]: int(c) for v, c in zip(vals, cnts)}
    print("regime bars", cover, flush=True)

    y2025 = year_bounds(2025)
    y2026 = year_bounds(2026)
    full0 = year_bounds(2025)[0]
    full1 = year_bounds(2026)[1]

    specs = []

    # NAS
    print("signaux NAS...", flush=True)
    nas_sigs = {
        "NasOrbRegime": S.nas_orb_regime(nas),
        "NasTrendPullback": S.nas_trend_pullback(nas),
        "NasEnsemble": S.nas_ensemble(nas),
        "NasOvernightTrend": S.nas_overnight_trend(nas),
        "BASE_ElanNAS": S.baseline_elan_nas(nas),
        "BASE_ReplisNAS": S.baseline_replis_nas(nas),
    }
    nas_risk = {
        "NasOrbRegime": RiskModel(risk_pct=0.40, max_daily_loss_pct=1.5, max_dd_pct=12),
        "NasTrendPullback": RiskModel(risk_pct=0.40, max_daily_loss_pct=1.5, max_dd_pct=12),
        "NasEnsemble": RiskModel(risk_pct=0.35, max_daily_loss_pct=1.2, max_dd_pct=10),
        "NasOvernightTrend": RiskModel(risk_pct=0.40, max_daily_loss_pct=1.5, max_dd_pct=12),
        "BASE_ElanNAS": RiskModel(risk_pct=0.50, max_daily_loss_pct=3.0, max_dd_pct=20),
        "BASE_ReplisNAS": RiskModel(risk_pct=0.50, max_daily_loss_pct=3.0, max_dd_pct=20),
    }

    print("signaux BTC...", flush=True)
    btc_sigs = {
        "BtcBullSustainable": S.btc_bull_sustainable(btc),
        "BtcBullHarvest": S.btc_bull_harvest(btc),
        "BtcBear": S.btc_bear(btc),
        "BtcRange": S.btc_range(btc),
        "BtcRegimeRouter": S.btc_router(btc),
        "BtcAllWeather": S.btc_router(btc),
        "BtcHarvestCycle": S.btc_router(btc),
        "BASE_ElanBTC": S.baseline_elan_btc(btc),
        "BASE_CanalCassure": S.baseline_canal_cassure(btc),
    }
    btc_risk = {
        "BtcBullSustainable": RiskModel(risk_pct=0.40, max_daily_loss_pct=1.5, max_dd_pct=12),
        "BtcBullHarvest": RiskModel(risk_pct=2.50, max_daily_loss_pct=8.0, max_dd_pct=45,
                                    dd_throttle_start=25, dd_throttle_full=40),
        "BtcBear": RiskModel(risk_pct=0.40, max_daily_loss_pct=1.5, max_dd_pct=12),
        "BtcRange": RiskModel(risk_pct=0.35, max_daily_loss_pct=1.2, max_dd_pct=10),
        "BtcRegimeRouter": RiskModel(risk_pct=0.40, max_daily_loss_pct=1.5, max_dd_pct=12),
        "BtcAllWeather": RiskModel(risk_pct=0.35, max_daily_loss_pct=1.2, max_dd_pct=10),
        "BtcHarvestCycle": RiskModel(risk_pct=3.00, max_daily_loss_pct=10.0, max_dd_pct=50,
                                     dd_throttle_start=30, dd_throttle_full=45),
        "BASE_ElanBTC": RiskModel(risk_pct=0.50, max_daily_loss_pct=3.0, max_dd_pct=20),
        "BASE_CanalCassure": RiskModel(risk_pct=1.00, max_daily_loss_pct=5.0, max_dd_pct=30),
    }

    results = {"regime_coverage_bars": cover, "nas": {}, "btc": {}, "harvest": {}, "sensitivity": {}}

    for name, sigs in nas_sigs.items():
        print("NAS", name, "sigs", len(sigs), flush=True)
        is_ = eval_one(name, nas, sigs, NAS_COST, nas_risk[name], None, *y2025)
        oos = eval_one(name, nas, sigs, NAS_COST, nas_risk[name], None, *y2026)
        stress = eval_one(name, nas, sigs, NAS_STRESS, nas_risk[name], None, *y2026)
        results["nas"][name] = {"is_2025": pack(is_), "oos_2026": pack(oos), "stress_2026": pack(stress)}
        print("  2025", is_["metrics"], flush=True)
        print("  2026", oos["metrics"], flush=True)

    harvest_r = {}
    for name, sigs in btc_sigs.items():
        print("BTC", name, "sigs", len(sigs), flush=True)
        is_ = eval_one(name, btc, sigs, BTC_COST, btc_risk[name], reg_btc, *y2025)
        oos = eval_one(name, btc, sigs, BTC_COST, btc_risk[name], reg_btc, *y2026)
        stress = eval_one(name, btc, sigs, BTC_STRESS, btc_risk[name], reg_btc, *y2026)
        full = eval_one(name, btc, sigs, BTC_COST, btc_risk[name], reg_btc, full0, full1)
        results["btc"][name] = {
            "is_2025": pack(is_), "oos_2026": pack(oos), "stress_2026": pack(stress),
            "full_by_regime": full["by_regime"], "full_by_year": full["by_year"],
        }
        harvest_r[name] = full["r_list"]
        print("  2025", is_["metrics"], flush=True)
        print("  2026", oos["metrics"], "reg", oos["by_regime"], flush=True)

    # sensibilite legere, 2025 seulement, parametre principal
    print("sensibilite 2025...", flush=True)
    sens = {}
    for or_min in (15, 30, 45):
        sigs = S.nas_orb_regime(nas, or_minutes=or_min)
        sens[f"orb_{or_min}"] = pack(eval_one("orb", nas, sigs, NAS_COST, nas_risk["NasOrbRegime"], None, *y2025))["metrics"]
    for trail in (2.4, 3.0, 3.6):
        sigs = S.btc_bull_sustainable(btc, trail=trail)
        sens[f"bull_trail_{trail}"] = pack(eval_one("bull", btc, sigs, BTC_COST, btc_risk["BtcBullSustainable"], reg_btc, *y2025))["metrics"]
    results["sensitivity"] = sens

    # harvest / monte carlo sur les R 2026 (confirmation) et full
    for name in ("BtcBullHarvest", "BtcHarvestCycle", "BtcBullSustainable", "BASE_CanalCassure"):
        rs = harvest_r.get(name) or []
        # R de la piste agressive : on rejoue le risque dans harvest, donc on utilise les R unitaires
        results["harvest"][name] = {
            "n_r": len(rs),
            "avg_r": float(np.mean(rs)) if rs else 0.0,
            "grid": choose_withdrawal(rs)[:8] if rs else [],
            "roll_2x_r2": rolling_cycles(rs, 2.0, 2.0) if rs else {},
            "boot_2x_r2": bootstrap_cycles(rs, 2.0, 2.0) if rs else {},
            "boot_3x_r3": bootstrap_cycles(rs, 3.0, 3.0) if rs else {},
            "boot_5x_r5": bootstrap_cycles(rs, 5.0, 5.0) if rs else {},
        }
        print("harvest", name, results["harvest"][name]["boot_2x_r2"], flush=True)

    # calendrier detecteur : part de jours
    days = {"haussier": 0, "baissier": 0, "range": 0}
    by_year_days = {"2025": dict(days), "2026": dict(days)}
    for i in range(len(d1)):
        y = 1970 + int(d1.t[i] // 86400 // 365)  # fallback remplace juste apres
        import datetime as dt
        y = dt.datetime.utcfromtimestamp(int(d1.t[i])).year
        nom = NOMS[int(reg_d[i])]
        if str(y) in by_year_days:
            by_year_days[str(y)][nom] += 1
    results["regime_days"] = by_year_days

    results["elapsed_sec"] = time.time() - t_start
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(results, f, indent=2, default=float)
    print("ecrit", OUT, "en", round(results["elapsed_sec"], 1), "s", flush=True)


if __name__ == "__main__":
    main()
