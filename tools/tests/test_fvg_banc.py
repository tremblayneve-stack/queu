#!/usr/bin/env python3
"""
Tests du banc de mesure FVG (tools/fvg_banc.py).

    python3 -m pytest tools/tests/test_fvg_banc.py -q

Garantit :
  - detection d'un FVG M15 construit a la main, contact enregistre dans le bon sens,
    jamais avant la cloture de la 3e bougie ;
  - AUCUN regard vers le futur : ajouter des bougies ne change ni les decisions
    passees ni leurs caracteristiques ;
  - controle negatif : marche aleatoire -> aucune hypothese retenue ;
  - controle "le marche montait" : une forte derive ne cree pas de faux avantage,
    grace a l'appariement par sens ;
  - controle positif : un avantage injecte dans une hypothese est retrouve et RETENU.
"""

import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import fvg_banc as fb    # noqa: E402

T0 = fb.parse_time("2025.03.04 13:00")     # mardi, 06:00 NY


def m5_from_m15(rows):
    """rows = [(o, h, l, c)] en M15 -> 3 bougies M5 chacune (o->extremes->c)."""
    bars, t = [], T0
    for o, h, l, c in rows:
        up = c >= o
        a = (o, max(o, (l if up else h)), min(o, (l if up else h)), (l if up else h))
        b = ((l if up else h), h, l, (h if up else l))
        cc = ((h if up else l), max(h if up else l, c), min(h if up else l, c), c)
        for x in (a, b, cc):
            bars.append((t, x[0], x[1], x[2], x[3], 100.0, 1.0))
            t += fb.M5
    return bars


def handmade():
    rows = []
    p = 100.0
    for k in range(40):                      # rodage : M15 de 1 point d'amplitude
        o = p
        c = p + (0.2 if k % 2 else -0.2)
        rows.append((o, max(o, c) + 0.4, min(o, c) - 0.4, c))
        p = c
    base = p
    rows.append((base, base + 0.5, base - 0.5, base + 0.3))          # c1 : haut = base + 0.5
    rows.append((base + 0.3, base + 3.2, base + 0.2, base + 3.0))    # c2 : deplacement
    rows.append((base + 3.0, base + 3.6, base + 1.6, base + 3.4))    # c3 : bas = base + 1.6 > haut c1
    rows.append((base + 3.4, base + 3.8, base + 2.9, base + 3.5))
    rows.append((base + 3.5, base + 3.6, base + 1.2, base + 2.6))    # retour dans le FVG [base+0.5 ; base+1.6]
    for k in range(60):
        rows.append((base + 2.6 + 0.1 * k, base + 2.9 + 0.1 * k, base + 2.4 + 0.1 * k, base + 2.7 + 0.1 * k))
    return m5_from_m15(rows), base


class TestDetection(unittest.TestCase):
    def test_bullish_fvg_touch(self):
        bars, base = handmade()
        eng = fb.Engine(bars, 0.01).run()
        touches = [e for e in eng.events if e["kind"] == "touch"]
        self.assertTrue(touches, "aucun contact enregistre")
        first = touches[0]
        self.assertEqual(first["d"], 1)
        fvg_close = T0 + 43 * 900                # cloture de c3 (41e, 42e, 43e M15)
        self.assertGreaterEqual(bars[first["i"]][0], fvg_close)
        self.assertLessEqual(bars[first["i"]][3], base + 1.6)   # la bougie de contact entre bien dans la zone
        self.assertTrue(first["fresh"])

    def test_no_lookahead(self):
        bars, _ = fb.synthetic_bars(days=40, seed=5)
        n = len(bars) * 2 // 3
        full = fb.Engine(bars, 0.01).run()
        part = fb.Engine(bars[:n], 0.01).run()
        lim = n - fb.PARAMS["horizon"] - 2
        key = lambda e: (e["i"], e["kind"], e["d"])  # noqa: E731
        fe = {key(e): e for e in full.events if e["i"] < lim}
        pe = {key(e): e for e in part.events if e["i"] < lim}
        self.assertEqual(set(fe), set(pe))
        for k in fe:
            for f in ("r", "fresh", "sweep", "liq", "trend", "pd", "recent", "cascade", "hour", "day"):
                self.assertEqual(fe[k][f], pe[k][f], (k, f))
        self.assertGreater(len(fe), 100)

    def test_random_direction_balanced(self):
        bars, _ = fb.synthetic_bars(days=60, seed=2)
        eng = fb.Engine(bars, 0.01).run()
        buys = sum(1 for x in eng.randoms if x["d"] > 0)
        self.assertLess(abs(buys / len(eng.randoms) - 0.5), 0.05)


def evaluate_world(seed, drift=0.0, days=120):
    bars, pt = fb.synthetic_bars(days=days, seed=seed, drift=drift)
    return fb.evaluate("w%d" % seed, fb.Engine(bars, pt).run(), 300, 100, 60)


class TestControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.worlds = [evaluate_world(s) for s in (11, 12, 13)]

    def test_negative_control(self):
        _, kept = fb.report(self.worlds)
        self.assertEqual(kept, [])

    def test_drift_is_not_an_edge(self):
        w = [evaluate_world(s, drift=0.00004) for s in (21, 22)]
        for R in w:
            a = [r for r in R["res"] if r["code"] == "A"][0]
            # derive forte : les achats gagnent, mais l'ecart APPARIE PAR SENS reste nul
            self.assertLess(abs(a["diff"]), 0.12, a)
        _, kept = fb.report(w)
        self.assertEqual(kept, [])

    def test_positive_control(self):
        """Avantage injecte : 30 % des entrees 'C' perdantes deviennent gagnantes."""
        out = []
        for s in (31, 32):
            bars, pt = fb.synthetic_bars(days=160, seed=s)
            eng = fb.Engine(bars, pt).run()
            rng = random.Random(s)
            for e in eng.events:
                if e["kind"] == "touch" and e["fresh"] and e["sweep"] and e["r"] < 0 and rng.random() < 0.3:
                    e["r"] = fb.PARAMS["rr"]
            out.append(fb.evaluate("p%d" % s, eng, 300, 100, 60))
        _, kept = fb.report(out)
        self.assertIn("C", kept)


if __name__ == "__main__":
    unittest.main()
