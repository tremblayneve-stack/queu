# -*- coding: utf-8 -*-
import os
import sys
import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RACINE)

from research.quant.csg_v2_sim import _close_volume, _lot_for, linreg_pop


def test_linreg_canal_ferme():
    c = np.linspace(100, 120, 40)
    mid, up, dn = linreg_pop(c, 10, 2.0)
    assert np.isnan(mid[5])
    assert up[-1] > mid[-1] > dn[-1]


def test_partiel_80_sur_un_centieme():
    # 80 % de 0,01 : l'EA ferme la position entiere (lot <= reste + demi-pas)
    closed, remain = _close_volume([(100.0, 0.01)], 0.008)
    assert closed == [(100.0, 0.01)]
    assert remain == []


def test_lots_x3():
    cfg = {"lots": "x3"}
    assert [_lot_for(cfg, k) for k in range(6)] == [0.01, 0.03, 0.09, 0.27, 0.81, 2.43]


def test_partiel_80_sur_trois_lots():
    entries = [(100.0, 0.01), (99.0, 0.02), (98.0, 0.03)]
    closed, remain = _close_volume(entries, 0.048)
    closed_vol = sum(l for _, l in closed)
    assert abs(closed_vol - 0.05) < 1e-9 or abs(closed_vol - 0.04) < 1e-9
    assert abs(sum(l for _, l in remain) + closed_vol - 0.06) < 1e-9
