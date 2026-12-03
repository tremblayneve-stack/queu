#!/usr/bin/env python3
"""
Tests du Quant Markov Floor.

    python3 -m pytest tools/tests/test_markov_floor.py -q
"""

import json
import math
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)

from markov_floor import backtest as bt                      # noqa: E402
from markov_floor import live, report                         # noqa: E402
from markov_floor.floor import Book, hedge_from_book, hedge_qty  # noqa: E402
from markov_floor.model import (Buckets, GaussianModel, MarkovModel, brier, gaussian_prior,  # noqa: E402
                                log_loss, phi)
from markov_floor.strategy import Params, Trader, fee, fill_limit  # noqa: E402


class TestModel(unittest.TestCase):
    def test_buckets(self):
        b = Buckets()
        self.assertEqual(b.index(0.0), b.first_up)                 # prix = reference -> Up
        self.assertEqual(b.index(-1e-9), b.first_up - 1)
        self.assertEqual(sum(b.up), b.k - b.first_up)
        with self.assertRaises(ValueError):
            Buckets((-1.0, 1.0))                                    # 0 absent

    def test_rows_are_probabilities(self):
        m = MarkovModel()
        for row in gaussian_prior(m.b) + m.matrix():
            self.assertAlmostEqual(sum(row), 1.0, places=9)

    def test_terminal_step_and_symmetry(self):
        m = MarkovModel()
        self.assertEqual(m.p_up(0.0, 0), 1.0)
        self.assertEqual(m.p_up(-0.1, 0), 0.0)
        for d in (0.7, 1.7, 3.2):
            self.assertAlmostEqual(m.p_up(d, 6) + m.p_up(-d, 6), 1.0, places=6)

    def test_end_distribution_matches_p_up(self):
        m = MarkovModel()
        dist = m.end_distribution(1.2, 5)
        self.assertAlmostEqual(sum(dist), 1.0, places=9)
        self.assertAlmostEqual(sum(dist[m.b.first_up:]), m.p_up_bucket(m.b.index(1.2), 5), places=9)

    def test_learns_random_walk(self):
        rng = random.Random(1)
        m = MarkovModel(alpha=5.0)
        for _ in range(4000):
            d, path = 0.0, [0.0]
            for _ in range(20):
                d += rng.gauss(0, 1)
                path.append(d)
            m.observe_path(path)
        for d, n in ((0.5, 4), (-1.2, 10), (2.0, 15)):
            self.assertAlmostEqual(m.p_up(d, n), GaussianModel.p_up(d, n), delta=0.04)

    def test_learns_mean_reversion(self):
        # Le prix revient vers la reference : au-dessus, la chance de finir au-dessus est PLUS FAIBLE que la theorie
        rng = random.Random(2)
        m = MarkovModel(alpha=5.0)
        for _ in range(4000):
            d, path = 0.0, [0.0]
            for _ in range(20):
                d = 0.5 * d + rng.gauss(0, 1)
                path.append(d)
            m.observe_path(path)
        self.assertLess(m.p_up(2.0, 5), GaussianModel.p_up(2.0, 5) - 0.1)

    def test_scores(self):
        self.assertAlmostEqual(brier([1.0, 0.0], [1, 0]), 0.0)
        self.assertGreater(log_loss([0.5], [1]), log_loss([0.9], [1]))
        self.assertAlmostEqual(phi(0.0), 0.5)


class TestFloor(unittest.TestCase):
    def test_example_from_strategy(self):
        # 100 Up pour 64 $ ; Down a 0,50 $ frais compris ; plafond 44 $ -> 40 Down
        self.assertEqual(hedge_qty(64.0, 44.0, 0.50), 40)
        b = Book()
        b.add("up", 100, 64.0)
        q, c, after = hedge_from_book(b, 44.0, [(0.50, 1000)], lambda p: 0.0)
        self.assertEqual((q, round(c, 2), round(after, 2)), (40, 20.0, 44.0))
        b.add("down", q, c)
        self.assertAlmostEqual(b.pnl_if(True), 16.0)               # 60 Up restent non couverts
        self.assertAlmostEqual(b.pnl_if(False), -44.0)

    def test_formula_edge_cases(self):
        self.assertEqual(hedge_qty(40.0, 44.0, 0.5), 0)
        self.assertIsNone(hedge_qty(64.0, 44.0, 1.0))

    def test_walks_the_book(self):
        b = Book()
        b.add("up", 100, 64.0)
        q, c, after = hedge_from_book(b, 44.0, [(0.50, 10), (0.60, 1000)], lambda p: 0.0)
        # 10 a 0,50 (gain 5 $), puis il manque 15 $ a 0,40 $ de gain par jeton -> 38 jetons
        self.assertEqual(q, 48)
        self.assertLessEqual(after, 44.0 + 1e-9)
        self.assertGreater(q, hedge_qty(64.0, 44.0, 0.50))

    def test_stops_when_hedge_is_useless(self):
        b = Book()
        b.add("up", 100, 64.0)
        q, c, after = hedge_from_book(b, 0.0, [(0.99, 1000)], lambda p: 0.0, min_margin=0.02)
        self.assertEqual(q, 0)

    def test_fill_limit_never_pays_more(self):
        q, c = fill_limit([(0.40, 10), (0.42, 10), (0.50, 100)], 0.45, 1000, 0.0)
        self.assertEqual((q, round(c, 2)), (20, 8.2))


class TestTrader(unittest.TestCase):
    def test_entry_only_with_edge(self):
        t = Trader(Params(fee_k=0.0), 1000)
        t.new_window()
        self.assertEqual(t.step(0, 10, 0.50, {"up": [(0.50, 500)], "down": [(0.51, 500)]}), [])
        acts = t.step(15, 9, 0.70, {"up": [(0.55, 500)], "down": [(0.46, 500)]})
        self.assertEqual(acts[0]["type"], "ENTREE")
        self.assertEqual(acts[0]["side"], "up")
        self.assertLessEqual(t.w.book.cost, 1000 * Params().max_window_frac + 1e-9)

    def test_floor_tightens_and_hedges(self):
        t = Trader(Params(fee_k=0.0), 1000)
        t.new_window()
        t.step(0, 10, 0.70, {"up": [(0.55, 500)], "down": [(0.46, 500)]})
        l0 = t.w.l_max
        acts = t.step(15, 9, 0.56, {"up": [(0.60, 500)], "down": [(0.42, 500)]})   # l'avantage fond
        self.assertLess(t.w.l_max, l0)
        self.assertTrue(any(a["type"] == "COUVERTURE" and a["side"] == "down" for a in acts))
        self.assertLessEqual(t.w.book.worst_loss(), t.w.l_max + 1e-6)
        before = t.w.l_max
        t.step(30, 8, 0.80, {"up": [(0.75, 500)], "down": [(0.22, 500)]})            # l'avantage remonte
        self.assertLessEqual(t.w.l_max, before)                                    # le plafond ne remonte jamais

    def test_no_floor_no_hedge(self):
        t = Trader(Params(fee_k=0.0, floor_on=False), 1000)
        t.new_window()
        t.step(0, 10, 0.70, {"up": [(0.55, 500)], "down": [(0.46, 500)]})
        acts = t.step(15, 9, 0.40, {"up": [(0.60, 500)], "down": [(0.42, 500)]})
        self.assertFalse(any(a["type"] == "COUVERTURE" for a in acts))


class TestBacktest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eff = bt.synthetic_windows(days=12, seed=5, lag_sec=0)
        cls.lag = bt.synthetic_windows(days=12, seed=5, lag_sec=10, noise=0.15)

    def test_no_lookahead(self):
        w = self.lag
        full = bt.run(w, Params(), warmup_windows=288)
        part = bt.run(w[:len(w) // 2], Params(), warmup_windows=288)
        n = len(part["windows"])
        self.assertGreater(n, 100)
        self.assertEqual(full["windows"][:n], part["windows"])

    def test_efficient_market_no_profit(self):
        s = bt.summarize(bt.run(self.eff, Params(), warmup_windows=288), 300)
        self.assertLess(s["ci"][0], 0.0, "profit significatif dans un marche efficace : faux positif")
        cal = s["calibration"]
        self.assertLess(cal["marche"]["logloss"], cal["markov"]["logloss"])   # le marche predit mieux

    def test_lagging_market_edge_detected(self):
        s = bt.summarize(bt.run(self.lag, Params(), warmup_windows=288), 300)
        self.assertGreater(s["ci"][0], 0.0, "avantage reel non detecte")
        cal = s["calibration"]
        self.assertLess(cal["markov"]["logloss"], cal["marche"]["logloss"])

    def test_floor_cuts_risk(self):
        on = bt.summarize(bt.run(self.lag, Params(floor_on=True), warmup_windows=288), 200)
        off = bt.summarize(bt.run(self.lag, Params(floor_on=False), warmup_windows=288), 200)
        self.assertLess(on["sd"], off["sd"])
        self.assertGreater(on["hedges"], 0)
        self.assertEqual(off["hedges"], 0)

    def test_report_and_dashboard(self):
        on = bt.run(self.lag[:1500], Params(), warmup_windows=288)
        off = bt.run(self.lag[:1500], Params(floor_on=False), warmup_windows=288)
        data = report.build(on, off, "test", "retard")
        txt = json.dumps(data, allow_nan=False)                     # JSON strict : aucun NaN
        self.assertIn("examples", txt)
        d = tempfile.mkdtemp()
        path = report.write_html(data, os.path.join(d, "dash.html"))
        with open(path) as f:
            html = f.read()
        self.assertNotIn("/*__DATA__*/null", html)
        self.assertIn('"mode":"BACKTEST"', html)


class TestLiveParsing(unittest.TestCase):
    def test_market(self):
        m = [{"question": "Bitcoin Up or Down", "outcomes": '["Up", "Down"]', "clobTokenIds": '["111", "222"]'}]
        t = live.parse_market(m)
        # parse_market rend desormais aussi le bareme des frais et les
        # contraintes du carnet : on verifie les champs, pas l egalite exacte.
        self.assertEqual(t["up"], "111")
        self.assertEqual(t["down"], "222")
        self.assertEqual(t["question"], "Bitcoin Up or Down")
        self.assertNotIn("fee_rate", t)        # ce marche de test n a pas de bareme
        self.assertAlmostEqual(t["fee_exponent"], 1.0)
        self.assertIsNone(live.parse_market([]))
        self.assertIsNone(live.parse_market({"outcomes": '["A","B"]', "clobTokenIds": '["1","2"]'}))

    def test_book_and_history(self):
        js = {"asks": [{"price": "0.55", "size": "10"}, {"price": "0.52", "size": "40"}], "bids": []}
        self.assertEqual(live.parse_book(js), [(0.52, 40.0), (0.55, 10.0)])
        self.assertEqual(live.parse_history({"history": [{"t": 2, "p": 0.6}, {"t": 1, "p": 0.5}]}), [(1, 0.5), (2, 0.6)])

    def test_price_sources(self):
        self.assertEqual(live.parse_binance_klines([[1700000000000, "1", "2", "0.5", "90000.5", "3"]]), [(1700000000, 90000.5)])
        self.assertEqual(live.parse_coinbase_candles([[120, 1, 2, 1, 5.0, 9], [60, 1, 2, 1, 4.0, 9]]), [(60, 4.0), (120, 5.0)])

    def test_real_windows(self):
        start = 1_800_000_000 - 1_800_000_000 % 300
        btc = [(start + s, 90000.0 + s) for s in range(-600, 900)]
        pm = {start: [(start + 60 * k, 0.5 + 0.05 * k) for k in range(5)]}
        w = live.real_windows(btc, pm)
        self.assertEqual(len(w), 1)
        self.assertEqual(len(w[0]["prices"]), 6)
        self.assertTrue(w[0]["up"])
        self.assertEqual(w[0]["asks"][0]["up"][0][0], 0.51)


if __name__ == "__main__":
    unittest.main(verbosity=2)


# ---------------------------------------------------------------------------
# Reponses REELLES, capturees le 2026-12-03. Jusqu ici tout ce qui touchait
# aux vraies donnees avait ete ecrit d apres la documentation, sans avoir pu
# etre appele une seule fois (le travail precedent tournait sans reseau).
# ---------------------------------------------------------------------------
REPONSE_BINANCE = [
    [1796335323000, "53959.13000000", "53963.30000000", "53955.20000000",
     "53955.21000000", "0.16647000", 1796335323999, "8982.40476190", 135,
     "0.14611000", "7883.79751520", "0"],
    [1796335324000, "53955.20000000", "53955.20000000", "53949.71000000",
     "53954.20000000", "0.29739000", 1796335324999, "16045.04266340", 153,
     "0.28404000", "15324.77080270", "0"],
]

# Coinbase rend [temps, BAS, HAUT, OUVERTURE, CLOTURE, volume], du plus recent
# au plus ancien : l ordre des colonnes est un piege, et le tri aussi.
REPONSE_COINBASE = [
    [1796335080, 53626.81, 53664.12, 53664.11, 53639.45, 6.15767429],
    [1796335020, 53630.76, 53755.15, 53663.63, 53664.12, 22.92424171],
]

MARCHE_REEL = {
    "id": "7546441",
    "slug": "btc-updown-5m-1796335200",
    "question": "Bitcoin Up or Down - December 3, 5:00PM-5:05PM ET",
    "resolutionSource": "https://data.chain.link/streams/btc-usd-twap-60s-streams",
    "outcomes": '["Up", "Down"]',
    "clobTokenIds": '["653249743593863483553864978792091974574263192667401046987187881299819888640",'
                    ' "653249743593863483553864978792091974574263192667401046987187881299819888641"]',
    "orderPriceMinTickSize": 0.01,
    "orderMinSize": 5,
    "feeSchedule": {"exponent": 1, "rate": 0.05, "takerOnly": True, "rebateRate": 0.2},
    "feeType": "crypto_btc_5m_15m_fees",
    "feesEnabled": True,
    "bestBid": 0.51,
    "bestAsk": 0.52,
}


class TestReponsesReelles(unittest.TestCase):
    def test_binance(self):
        r = live.parse_binance_klines(REPONSE_BINANCE)
        self.assertEqual(r, [(1796335323, 53955.21), (1796335324, 53954.20)])

    def test_coinbase_ordre_des_colonnes(self):
        r = live.parse_coinbase_candles(REPONSE_COINBASE)
        # trie du plus ancien au plus recent, et la CLOTURE est la 5e colonne
        self.assertEqual(r, [(1796335020, 53664.12), (1796335080, 53639.45)])

    def test_marche_jetons_et_bareme(self):
        t = live.parse_market([MARCHE_REEL])
        self.assertTrue(t["up"].endswith("888640"))
        self.assertTrue(t["down"].endswith("888641"))
        # le bareme est LU dans le marche, pas code en dur
        self.assertAlmostEqual(t["fee_rate"], 0.05)
        self.assertAlmostEqual(t["fee_exponent"], 1.0)
        self.assertTrue(t["fee_taker_only"])
        self.assertAlmostEqual(t["tick"], 0.01)
        self.assertAlmostEqual(t["min_size"], 5.0)
        # le reglement n est pas un prix spot : moyenne ponderee 60 s de Chainlink
        self.assertIn("chain.link", t["resolution_source"])
        self.assertIn("twap-60s", t["resolution_source"])

    def test_frais_desactives(self):
        m = dict(MARCHE_REEL); m["feesEnabled"] = False
        self.assertAlmostEqual(live.parse_market([m])["fee_rate"], 0.0)

    def test_formule_des_frais(self):
        # forme officielle : rate * (p * (1 - p)) ** exponent
        self.assertAlmostEqual(fee(0.50, 0.05), 0.05 * 0.25)
        self.assertAlmostEqual(fee(0.80, 0.05), 0.05 * 0.16)
        self.assertAlmostEqual(fee(0.50, 0.05, 2.0), 0.05 * 0.25 ** 2)
        # l ancien taux de 0,07 facturait 40 % de trop
        self.assertAlmostEqual(fee(0.50, 0.07) / fee(0.50, 0.05), 1.4)
