# -*- coding: utf-8 -*-
"""Tests de causalite et de cout de la suite quantitative."""
import os
import sys

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RACINE)

from research.quant.data import Bars, resample
from research.quant.engine import CostModel, RiskModel, run_backtest
from research.quant.indicators import ema
from research.quant.regime import daily_regime, regime_on_bars
from research.quant.strategies import nas_orb_regime


def _toy(n=300, minutes=5, start=1_700_000_100):
    t = start + np.arange(n) * minutes * 60
    c = 100 + np.cumsum(np.sin(np.arange(n) / 9.0))
    o = c.copy()
    h = c + 0.4
    l = c - 0.4
    sp = np.full(n, 0.2)
    vol = np.full(n, 10.0)
    return Bars(t.astype(np.int64), o, h, l, c, sp, vol, minutes)


def test_ema_ne_voit_pas_le_futur():
    x = np.arange(50, dtype=float)
    e1 = ema(x, 10)
    x2 = x.copy()
    x2[-1] = 999
    e2 = ema(x2, 10)
    assert np.allclose(e1[:-1], e2[:-1], equal_nan=True)


def test_resample_close_is_last():
    b = _toy(12, 5)
    r = resample(b, 15)
    assert len(r) == 4
    assert r.c[0] == b.c[2]
    assert r.h[0] == b.h[:3].max()


def test_stop_avant_objectif_meme_bougie():
    # une barre ou low touche le stop et high touche le tp : le stop doit gagner
    t = np.array([1000, 1300, 1600], dtype=np.int64)
    o = np.array([100.0, 100.0, 100.0])
    h = np.array([100.0, 110.0, 100.0])
    l = np.array([100.0, 90.0, 100.0])
    c = np.array([100.0, 100.0, 100.0])
    sp = np.zeros(3)
    vol = np.ones(3)
    bars = Bars(t, o, h, l, c, sp, vol, 5)
    sigs = [{
        "t_close": 1300, "side": 1, "sl": 95.0, "tp": 105.0, "trail_atr": 0.0,
        "atr": 1.0, "max_hold_sec": 0, "flatten_hour": None, "tag": "t", "regime_req": None,
    }]
    # signal a t_close=1300 entre sur la barre qui commence a 1300
    trades = run_backtest(bars, sigs, CostModel(slip=0.0), RiskModel(risk_pct=1.0, max_daily_loss_pct=0, max_dd_pct=0), None)
    assert len(trades) == 1
    assert trades[0]["reason"] == "sl"
    assert trades[0]["pnl"] < 0


def test_spread_augmente_le_prix_d_achat():
    t = np.array([1000, 1300, 1600, 1900], dtype=np.int64)
    px = np.array([100.0, 100.0, 101.0, 101.0])
    bars = Bars(t, px, px + 0.1, px - 0.1, px, np.full(4, 0.5), np.ones(4), 5)
    sigs = [{
        "t_close": 1300, "side": 1, "sl": 90.0, "tp": 100.8, "trail_atr": 0.0,
        "atr": 1.0, "max_hold_sec": 600, "flatten_hour": None, "tag": "t", "regime_req": None,
    }]
    trades = run_backtest(bars, sigs, CostModel(slip=0.0), RiskModel(risk_pct=1.0, max_daily_loss_pct=0, max_dd_pct=0), None)
    assert trades
    assert trades[0]["entry"] == 100.5


def test_regime_n_utilise_que_le_jour_clos():
    # 3 jours de M5 synthetiques
    b = _toy(3 * 288, 5, start=1_704_067_200)  # 2024-01-01
    # tendance haussiere forte
    b.c[:] = np.linspace(100, 200, len(b))
    b.o[:] = b.c
    b.h[:] = b.c + 0.2
    b.l[:] = b.c - 0.2
    d1, reg = daily_regime(b)
    on = regime_on_bars(b, d1, reg)
    # le premier jour ne peut pas encore connaitre un regime de jour clos anterieur utile
    assert on[0] == 0
    # le regime d'une barre du jour J ne depend pas de la cloture du jour J
    # on modifie la fin du dernier jour : le regime des barres de ce jour ne doit pas bouger
    on_before = on.copy()
    b.c[-10:] = 10
    d1b, regb = daily_regime(b)
    onb = regime_on_bars(b, d1b, regb)
    last_day = b.t[-1] // 86400
    mask = (b.t // 86400) == last_day
    assert np.array_equal(on_before[mask], onb[mask])


def test_orb_un_signal_par_jour_au_plus():
    b = _toy(288 * 3, 5, start=1_735_689_600)  # autour d'une date serveur
    # force une seance
    sigs = nas_orb_regime(b)
    days = [s["t_close"] // 86400 for s in sigs]
    assert len(days) == len(set(days))
