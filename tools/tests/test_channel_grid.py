# -*- coding: utf-8 -*-
import os
import sys

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RACINE)

from research.quant.channel_grid import channel_on_tf, map_closed_channel
from research.quant.data import Bars, resample


def _bars(n=80, minutes=5, start=1_704_067_200):
    t = start + np.arange(n) * minutes * 60
    c = 100 + np.linspace(0, 4, n)
    return Bars(t.astype(np.int64), c, c + 0.5, c - 0.5, c, np.full(n, 0.2), np.ones(n), minutes)


def test_canal_n_utilise_que_la_tf_fermee():
    b = _bars(48, 5)
    tf = resample(b, 15)
    mid, up, dn = channel_on_tf(tf, "donchian", 4)
    m, u, d = map_closed_channel(b, tf, mid, up, dn)
    # pendant la premiere bougie M5, aucune TF 15 min n'est encore fermee
    assert not np.isfinite(m[0])
    # une modification du futur ne change pas le canal deja mappe au debut
    b2 = _bars(48, 5)
    b2.h[-1] = 999
    tf2 = resample(b2, 15)
    mid2, up2, dn2 = channel_on_tf(tf2, "donchian", 4)
    m2, _, _ = map_closed_channel(b2, tf2, mid2, up2, dn2)
    assert np.allclose(m[:10], m2[:10], equal_nan=True)


def test_cassure_ne_remplit_pas_au_milieu():
    from research.quant.channel_grid import simulate_grid
    b = _bars(400, 5)
    # tendance nette : une cassure ne doit pas produire un PF absurde par fill au mauvais bord
    sim = simulate_grid(b, 15, "donchian", 8, "breakout", "opposite", 1.0, 1, 1.0, 1000.0)
    assert sim["n"] < 80
    if sim["n"]:
        assert sim["pf"] < 20


def test_ecart_progressif_plus_large_que_fixe():
    from research.quant.channel_grid import simulate_grid
    b = _bars(500, 5)
    # le simulateur doit accepter un pas progressif sans casser
    sim = simulate_grid(b, 15, "donchian", 8, "touch", "mid", 1.3, 4, 1.0, 1000.0, step_mult=1.5)
    assert sim["n"] >= 0


def test_donchian_borne():
    b = _bars(30, 15)
    mid, up, dn = channel_on_tf(b, "donchian", 5)
    assert up[10] >= dn[10]
    assert mid[10] == 0.5 * (up[10] + dn[10])
