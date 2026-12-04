#!/usr/bin/env python3
"""
Tests de FundingExtremeBTC : EA (source MQL5), simulateur, telechargement, analyse.

    python3 -m pytest tools/tests/test_funding.py -q
"""

import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

import funding_sim as fs           # noqa: E402
import funding_analyze as fa       # noqa: E402
import funding_download as fd      # noqa: E402
import vmodel22_analyze as va      # noqa: E402
import check_mql5_syntax as chk    # noqa: E402

EA = os.path.join(ROOT, "MQL5", "Experts", "Queu", "FundingExtremeBTC.mq5")


def ts(s):
    return fs.parse_time(s)


def src():
    with open(EA, encoding="latin-1") as f:
        return f.read()


def ea_inputs(s):
    return {m.group(1): m.group(2).strip()
            for m in re.finditer(r"^input\s+\w+\s+(Inp\w+)\s*=\s*([^;]+);", s, re.M)}


def ea_string_function(s, name):
    m = re.search(r"string\s+%s\(\)\s*\{(.*?)\n  \}" % name, s, re.S)
    return "".join(re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1)))


class TestEASource(unittest.TestCase):
    def test_structure(self):
        lines, errs = chk.check(EA)
        self.assertEqual(errs, [], errs)

    def test_defaults_match_simulator(self):
        inp, p = ea_inputs(src()), fs.Params()
        nums = {"InpZLookback": p.z_lookback, "InpZEntry": p.z_entry, "InpZExit": p.z_exit,
                "InpHighRate": p.high_rate, "InpLowRate": p.low_rate, "InpEmaPeriod": p.ema_period,
                "InpEntryHours": p.entry_hours, "InpRiskPct": p.risk_pct, "InpAtrPeriod": p.atr_period,
                "InpSlAtr": p.sl_atr, "InpRR": p.rr, "InpBreakEvenR": p.break_even_r,
                "InpMaxHoldHours": p.max_hold_hours, "InpMaxSpreadSlPct": p.max_spread_sl_pct,
                "InpShadowHours": p.shadow_hours, "InpShadowRandomEvery": p.shadow_random_every,
                "InpStaleHours": p.stale_hours, "InpAlignedShiftH": p.aligned_shift_h}
        for k, v in nums.items():
            self.assertAlmostEqual(float(inp[k]), float(v), msg=k)
        for k, v in {"InpTradeEnabled": p.trade_enabled, "InpAllowLong": p.allow_long, "InpAllowShort": p.allow_short,
                     "InpExitOnNormalize": p.exit_on_normalize}.items():
            self.assertEqual(inp[k] == "true", v, k)
        self.assertEqual(inp["InpSignal"], "FX_SIG_ZSCORE")
        self.assertEqual(p.signal, "zscore")
        self.assertEqual(inp["InpConfirm"], "FX_CONF_CROSS_EMA")
        self.assertEqual(p.confirm, "cross")
        self.assertEqual(inp["InpTF"], "PERIOD_H1")
        self.assertEqual(p.tf_sec, 3600)
        self.assertEqual(inp["InpTimeMode"], "FX_TIME_NY_ALIGNED")

    def test_csv_headers_match(self):
        s = src()
        self.assertEqual(ea_string_function(s, "DecHeader"), fs.DEC_HEADER)
        self.assertEqual(ea_string_function(s, "ShHeader"), fs.SH_HEADER)
        self.assertEqual(ea_string_function(s, "TrHeader"), fs.TR_HEADER)

    def test_isolated_from_other_robots(self):
        inp = ea_inputs(src())
        self.assertEqual(inp["InpMagic"], "20261220")
        self.assertEqual(inp["InpFilePrefix"], '"FUNDBTC"')
        # TOUS les EA du depot, pas une liste fixe : 20261180 etait deja pris par
        # VModelBTC_Cont (ajoute ailleurs) et une liste fixe ne l'a pas vu.
        for base, _, files in os.walk(os.path.join(ROOT, "MQL5", "Experts")):
            for fn in files:
                if fn.endswith(".mq5") and fn != "FundingExtremeBTC.mq5":
                    with open(os.path.join(base, fn), encoding="latin-1") as f:
                        other = re.search(r"^input\s+\w+\s+InpMagic\w*\s*=\s*(\d+)", f.read(), re.M)
                    self.assertFalse(other and other.group(1) == inp["InpMagic"], "magic deja pris par " + fn)

    def test_preset_matches_inputs(self):
        inp = ea_inputs(src())
        with open(os.path.join(ROOT, "MQL5", "Presets", "FundingExtremeBTC_H1.set")) as f:
            keys = [ln.split("=", 1)[0] for ln in f if ln.strip() and not ln.startswith(";")]
        self.assertEqual(sorted(keys), sorted(inp))

    def test_random_hash_constants(self):
        s = src()
        for c in ("0x85EBCA6B", "0xC2B2AE35", "b.time / 3600"):
            self.assertIn(c, s)


class TestTimeAndSignal(unittest.TestCase):
    def test_utc_to_server_follows_us_dst(self):
        p = fs.Params()
        # PU Prime : GMT+2 l'hiver, GMT+3 l'ete (dates US)
        self.assertEqual(fs.utc_to_server(ts("2026.01.15 08:00"), p), ts("2026.01.15 10:00"))
        self.assertEqual(fs.utc_to_server(ts("2026.07.15 08:00"), p), ts("2026.07.15 11:00"))
        self.assertEqual(fs.utc_to_server(ts("2026.03.10 00:00"), p), ts("2026.03.10 03:00"))   # apres le 8 mars
        manual = fs.Params(time_mode="manual", manual_gmt_offset=2, manual_us_dst=True)
        for s in ("2026.01.15 08:00", "2026.07.15 16:00", "2026.11.20 00:00"):
            self.assertEqual(fs.utc_to_server(ts(s), p), fs.utc_to_server(ts(s), manual), s)

    def test_zscore(self):
        rows = [(ms * 1000, 0.0001 if k % 2 else 0.0003) for k, ms in enumerate(range(0, 92 * 28800, 28800))]
        rows[-1] = (rows[-1][0], 0.0005)
        f = fs.Funding(rows, fs.Params())
        ok, z = f.zscore(91, 90)
        self.assertTrue(ok)
        self.assertAlmostEqual(z, (0.0005 - 0.0002) / 0.0001, places=6)
        self.assertEqual(f.zscore(50, 90), (False, 0.0))

    def test_bias(self):
        p = fs.Params()
        self.assertEqual(fs.bias(0.001, 2.5, True, p), -1)      # foule trop longue -> vente
        self.assertEqual(fs.bias(-0.001, -2.5, True, p), 1)     # foule trop courte -> achat
        self.assertEqual(fs.bias(0.001, 1.5, True, p), 0)
        self.assertEqual(fs.bias(0.001, 2.5, True, fs.Params(allow_short=False)), 0)
        self.assertEqual(fs.bias(0.0006, 0.0, False, fs.Params(signal="threshold")), -1)
        self.assertEqual(fs.bias(0.0006, 1.0, True, fs.Params(signal="both")), 0)

    def test_settlement_not_used_before_its_time(self):
        p = fs.Params()
        f = fs.Funding([(ts("2026.01.15 08:00") * 1000, 0.001)], p)
        srv = fs.utc_to_server(ts("2026.01.15 08:00"), p)
        self.assertEqual(f.index_at(srv - 1), -1)
        self.assertEqual(f.index_at(srv), 0)


class TestSimulator(unittest.TestCase):
    def test_no_lookahead_truncation(self):
        p = fs.Params(trade_enabled=True)
        bars, fund = fs.synthetic_world(240, 3, 1.0, p=p)
        cut = len(bars) * 2 // 3
        full = fs.Sim(p, fund).run(bars)
        part = fs.Sim(fs.Params(trade_enabled=True), fund).run(bars[:cut])
        self.assertGreater(len(part.rows_dec), 20)
        last = part.rows_dec[-1][0]
        self.assertEqual([r for r in full.rows_dec if r[0] <= last], part.rows_dec)
        fsh = {tuple(r) for r in full.rows_sh}
        for r in part.rows_sh:
            self.assertIn(tuple(r), fsh)

    def test_future_funding_does_not_change_past(self):
        # Ajouter des reglements FUTURS au fichier ne doit rien changer au passe
        p = fs.Params()
        bars, fund = fs.synthetic_world(200, 4, 0.0, p=p)
        cut_ms = fund[len(fund) // 2][0]
        a = fs.Sim(p, [r for r in fund if r[0] <= cut_ms]).run([b for b in bars if b[0] < fs.utc_to_server(cut_ms // 1000, p)])
        b = fs.Sim(p, fund).run([b for b in bars if b[0] < fs.utc_to_server(cut_ms // 1000, p)])
        self.assertEqual(a.rows_dec, b.rows_dec)

    def test_management_tp_and_be(self):
        p = fs.Params(trade_enabled=True)
        sim = fs.Sim(p, [(0, 0.0)])
        sim.now, sim.bid, sim.ask = 0, 100.0, 100.0
        sim.pos = dict(d=1, entry=100.0, sl=90.0, sl0=90.0, tp=120.0, dist=10.0, open=0, idx=0, z=-2.5, rate=-0.001,
                       mfe=0.0, mae=0.0, be=False, ticket=1)
        sim.manage_price(111.0, 0)                         # +1,1 R : break-even
        self.assertTrue(sim.pos["be"])
        self.assertEqual(sim.pos["sl"], 100.0)
        sim.manage_price(99.0, 0)                          # retour : sortie au break-even
        self.assertIsNone(sim.pos)
        cols = fs.TR_HEADER.split(";")
        self.assertEqual(sim.rows_tr[-1][cols.index("sortie")], "BE")
        self.assertAlmostEqual(float(sim.rows_tr[-1][cols.index("profit_r")]), 0.0)

    def test_shadow_both_in_same_bar_is_loss(self):
        sim = fs.Sim(fs.Params(), [(0, 0.0)])
        sim.add_shadow((0, 100, 100, 100, 100), 1, "EXTREME", "t", 5.0, 0.0, 2.5, 0)   # R = 10
        sim.update_shadows((3600, 100, 125, 89, 110))
        self.assertEqual(sim.rows_sh[0][fs.SH_HEADER.split(";").index("resultat")], "SL")


class TestDownloader(unittest.TestCase):
    def test_parse_and_merge(self):
        raw = json.dumps([{"symbol": "BTCUSDT", "fundingTime": 1704067200000, "fundingRate": "0.00010000", "markPrice": "1"},
                          {"symbol": "BTCUSDT", "fundingTime": 1704096000000, "fundingRate": "-0.00020000"}])
        rows = fd.parse_page(raw)
        self.assertEqual(rows, [(1704067200000, 0.0001), (1704096000000, -0.0002)])
        self.assertEqual(fd.merge(rows + rows[:1]), rows)
        d = tempfile.mkdtemp()
        path = os.path.join(d, "f.csv")
        fd.write_csv(rows, path)
        self.assertEqual(fs.load_funding_csv(path), rows)

    def test_parse_bybit(self):
        raw = json.dumps({"retCode": 0, "result": {"category": "linear", "list": [
            {"symbol": "BTCUSDT", "fundingRate": "-0.0002", "fundingRateTimestamp": "1704096000000"},
            {"symbol": "BTCUSDT", "fundingRate": "0.0001", "fundingRateTimestamp": "1704067200000"}]}})
        self.assertEqual(fd.merge(fd.parse_bybit(raw)), [(1704067200000, 0.0001), (1704096000000, -0.0002)])


def world(days, seed, effect):
    p = fs.Params(trade_enabled=True)
    bars, fund = fs.synthetic_world(days, seed, effect, p=p)
    d = tempfile.mkdtemp(prefix="fund_")
    fs.Sim(p, fund).run(bars).write(d)
    xs = fa.load(os.path.join(d, "FUNDBTC_shadow.csv"))
    for x in xs:
        x["day"] = "s%d-%s" % (seed, x["day"])
    return xs, os.path.join(d, "FUNDBTC_shadow.csv"), os.path.join(d, "FUNDBTC_trades.csv")


class TestAnalyzer(unittest.TestCase):
    def test_swap_charged_by_direction(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "s.csv")
        with open(path, "w") as f:
            f.write(fs.SH_HEADER + ";version;params\n")
            # achat et vente identiques : 48 h tenues, prix 60 000, 1 R = 1 200
            for sens in ("ACHAT", "VENTE"):
                f.write("2026.01.05 10:00;%s;EXTREME;t;60000;1200;1200;0;600;TEMPS;48;0.000;0;0;0.001;2.5;"
                        "2026.01.05 13:00;v;p\n" % sens)
        xs = fa.load(path, swap_long_pct=20.0, swap_short_pct=0.0)
        buy, sell = [x for x in xs if x["d"] > 0][0], [x for x in xs if x["d"] < 0][0]
        self.assertAlmostEqual(buy["swap"], 2 * 60000 * 0.20 / 360 / 1200)     # 2 nuits
        self.assertEqual(sell["swap"], 0.0)
        self.assertAlmostEqual(buy["net"], -buy["swap"])

    def test_direction_matching_removes_trend_bias(self):
        # Marche haussier : tout achat gagne, toute vente perd. Les extremes sont surtout des achats.
        # Apparie par heure seulement -> faux avantage ; apparie aussi par sens -> aucun.
        def mk(d, code, k):
            return dict(code=code, d=d, gross=1.0 if d > 0 else -1.0, hour="10", day="j%d" % (k % 30))
        ext = [mk(1, "EXTREME", k) for k in range(80)] + [mk(-1, "EXTREME", k) for k in range(20)]
        rnd = [mk(1, "HASARD", k) for k in range(500)] + [mk(-1, "HASARD", k) for k in range(500)]
        txt_h, lo_h = fa.diff(ext, rnd, 200, by_dir=False)
        txt_d, lo_d = fa.diff(ext, rnd, 200, by_dir=True)
        self.assertGreater(lo_h, 0.0)
        self.assertIsNotNone(lo_d)
        self.assertLessEqual(lo_d, 0.0, "l'appariement par sens doit faire disparaitre le faux avantage")


class TestEndToEnd(unittest.TestCase):
    def test_no_edge_when_funding_predicts_nothing(self):
        xs = []
        for seed in (61, 62):
            xs += world(730, seed, 0.0)[0]
        ext = [x for x in xs if x["code"] == "EXTREME"]
        rnd = [x for x in xs if x["code"] == "HASARD"]
        self.assertGreater(len(ext), 150)
        d, lo, hi, _ = va.stratified_diff(ext, rnd, lambda x: x["hour"], lambda x: x["gross"], 300, by_day=True)
        self.assertLess(lo, 0.0, "faux positif : edge detecte alors que le funding ne predit rien")
        self.assertGreater(hi, 0.0)

    def test_edge_detected_when_extremes_revert(self):
        xs, sh, tr = world(730, 63, 1.0)
        ext = [x for x in xs if x["code"] == "EXTREME"]
        rnd = [x for x in xs if x["code"] == "HASARD"]
        d, lo, hi, _ = va.stratified_diff(ext, rnd, lambda x: x["hour"], lambda x: x["gross"], 300, by_day=True)
        self.assertGreater(lo, 0.0, "edge reel non detecte")
        txt = fa.analyze(sh, tr, 200)                     # le rapport complet se genere sans erreur
        self.assertIn("EXTREME - HASARD", txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
