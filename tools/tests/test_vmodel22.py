#!/usr/bin/env python3
"""
Tests de V MODEL v2.2 : EA (source MQL5), simulateur et analyseur.

    python3 -m pytest tools/tests/test_vmodel22.py -q
    # ou, sans pytest :
    python3 tools/tests/test_vmodel22.py

Ce que ces tests garantissent :
  - heure NY / heure d'ete US exactes aux bascules ;
  - pivots, BOS/CHoCH, FVG, trades fictifs et gestion de position conformes
    a la specification sur des bougies construites a la main ;
  - AUCUN regard vers le futur : tronquer les donnees ne change aucune
    decision deja prise ;
  - l'EA et le simulateur ont les memes valeurs par defaut, les memes
    colonnes de journaux et le meme tirage HASARD ;
  - l'analyse ne trouve PAS d'edge sur un marche aleatoire, et en trouve un
    quand il en existe un (controle negatif et controle positif).
"""

import calendar
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

import vmodel22_sim as vs          # noqa: E402
import vmodel22_analyze as va      # noqa: E402
import check_mql5_syntax as chk    # noqa: E402

EA = os.path.join(ROOT, "MQL5", "Experts", "Queu", "VModel22Hardened.mq5")


def ts(s):
    return vs.parse_time(s)


def mkbar(t, o, h, l, c):
    return (t, float(o), float(h), float(l), float(c))


# ==========================================================================
# Heure New York
# ==========================================================================
class TestTime(unittest.TestCase):
    def test_nth_sunday(self):
        self.assertEqual(vs.nth_sunday(2026, 3, 2), ts("2026.03.08"))
        self.assertEqual(vs.nth_sunday(2026, 11, 1), ts("2026.11.01"))
        self.assertEqual(vs.nth_sunday(2027, 3, 2), ts("2027.03.14"))
        self.assertEqual(vs.nth_sunday(2027, 11, 1), ts("2027.11.07"))

    def test_dst_boundaries(self):
        self.assertFalse(vs.is_us_dst(ts("2026.03.08 06:59:59")))
        self.assertTrue(vs.is_us_dst(ts("2026.03.08 07:00:00")))
        self.assertTrue(vs.is_us_dst(ts("2026.11.01 05:59:59")))
        self.assertFalse(vs.is_us_dst(ts("2026.11.01 06:00:00")))

    def test_utc_to_ny(self):
        self.assertEqual(vs.utc_to_ny(ts("2026.01.15 15:00")), ts("2026.01.15 10:00"))
        self.assertEqual(vs.utc_to_ny(ts("2026.07.15 14:00")), ts("2026.07.15 10:00"))

    def test_manual_mode_matches_aligned_for_pu_prime(self):
        # Serveur GMT+2 qui suit l'heure d'ete US == serveur = NY + 7 h toute l'annee
        al = vs.Params(time_mode="aligned")
        mn = vs.Params(time_mode="manual", manual_gmt_offset=2, manual_us_dst=True)
        for s in ("2026.01.15 17:00", "2026.07.15 17:00", "2026.03.20 12:00", "2026.11.20 23:00"):
            self.assertEqual(vs.server_to_ny(ts(s), al), vs.server_to_ny(ts(s), mn), s)

    def test_trading_day_starts_at_17h_ny(self):
        p = vs.Params()
        self.assertNotEqual(vs.trading_day_key(ts("2026.01.15 16:59"), p),
                            vs.trading_day_key(ts("2026.01.15 17:00"), p))
        self.assertEqual(vs.trading_day_key(ts("2026.01.15 17:00"), p),
                         vs.trading_day_key(ts("2026.01.16 16:59"), p))

    def test_entry_window(self):
        p = vs.Params()
        self.assertTrue(vs.in_entry_window(ts("2026.01.12 10:00"), p))      # lundi
        self.assertFalse(vs.in_entry_window(ts("2026.01.12 09:59"), p))
        self.assertTrue(vs.in_entry_window(ts("2026.01.12 14:59"), p))
        self.assertFalse(vs.in_entry_window(ts("2026.01.12 15:00"), p))
        self.assertFalse(vs.in_entry_window(ts("2026.01.10 11:00"), p))     # samedi
        self.assertTrue(vs.in_force_close(ts("2026.01.12 16:25"), p))
        self.assertFalse(vs.in_force_close(ts("2026.01.12 16:24"), p))


# ==========================================================================
# Structure et FVG
# ==========================================================================
class TestStructure(unittest.TestCase):
    def test_pivots(self):
        highs = [10, 11, 15, 12, 11, 13, 9]
        bars = [mkbar(i * 60, h - 1, h, h - 2, h - 1) for i, h in enumerate(highs)]
        r = vs.Ser(bars)
        # r(4) = highs[2] = 15 : pivot haut de longueur 2
        self.assertTrue(vs.is_piv_high(r, 4, 2))
        self.assertFalse(vs.is_piv_high(r, 3, 2))
        # pas de pivot sans 2 bougies fermees a droite
        self.assertFalse(vs.is_piv_high(r, 1, 2))

    def test_bos_then_choch(self):
        e = vs.TFEngine(vs.M5, vs.Params())
        closes = [100, 102, 104, 103, 101, 102, 103, 106, 108,      # sommet 104 puis cassure : BOS haussier
                  107, 105, 104, 106, 105, 103, 100, 98]            # creux 104 casse : CHoCH baissier
        t = 0
        for c in closes:
            e.on_close(mkbar(t, c, c + 0.5, c - 0.5, c))
            t += 300
        self.assertEqual(e.trend, -1)
        self.assertEqual(e.last_break, vs.BRK_CHOCH)

    def test_fvg_states(self):
        z = [vs.M15, 1, 110.0, 100.0, 0, vs.FVG_NEW, False]          # FVG haussier [100, 110]
        self.assertFalse(vs.Sim.apply_bar(z, mkbar(0, 115, 116, 111, 114)))
        self.assertEqual(z[5], vs.FVG_NEW)
        self.assertTrue(vs.Sim.apply_bar(z, mkbar(0, 114, 114, 108, 112)))   # premier touch
        self.assertEqual(z[5], vs.FVG_TOUCHED)
        self.assertFalse(vs.Sim.apply_bar(z, mkbar(0, 112, 112, 104, 108)))  # deja touche
        self.assertEqual(z[5], vs.FVG_MIT50)
        vs.Sim.apply_bar(z, mkbar(0, 108, 108, 95, 99))                      # cloture sous le bas
        self.assertEqual(z[5], vs.FVG_INVALID)

    def test_fvg_detection(self):
        sim = vs.Sim(vs.Params())
        e = sim.eng[vs.M15]
        e.on_close(mkbar(0, 100, 101, 99, 100.5))
        e.on_close(mkbar(900, 100.5, 120, 100, 119))
        e.on_close(mkbar(1800, 119, 125, 116, 124))                  # bas 116 - haut 101 = 15 >= 14
        sim.detect_fvg(vs.M15)
        self.assertEqual(len(sim.fvg), 1)
        z = sim.fvg[0]
        self.assertEqual((z[1], z[2], z[3], z[4]), (1, 116, 101, 2700))


class TestRegressionChannel(unittest.TestCase):
    def test_perfect_line_has_zero_width(self):
        p = vs.Params(reg_dev="stderr", reg_mult=2.0)
        lo, hi = vs.reg_channel([100.0 + 2.0 * k for k in range(160)], p)
        self.assertAlmostEqual(lo, 100.0 + 2.0 * 159, places=6)
        self.assertAlmostEqual(hi, lo, places=6)

    def test_pine_width_keeps_slope(self):
        p = vs.Params(reg_dev="pine", reg_mult=1.0)
        lo, hi = vs.reg_channel([100.0 + 2.0 * k for k in range(40)], p)
        self.assertAlmostEqual(hi - lo, 2 * 2.0, places=6)          # dev = |pente| sur une droite parfaite

    def test_known_dispersion(self):
        # residus +1 / -1 alternes autour d'une droite plate : SSres = n
        ys = [100.0 + (1 if k % 2 else -1) for k in range(80)]
        p = vs.Params(reg_dev="pop", reg_mult=2.0)
        lo, hi = vs.reg_channel(ys, p)
        self.assertAlmostEqual(hi - lo, 4.0, places=2)

    def test_outside_parts(self):
        self.assertEqual(vs.outside_parts(90, 110, 100, 200), (0.5, 0.0))     # moitie sous la bande basse
        self.assertEqual(vs.outside_parts(190, 210, 0, 200), (0.0, 0.5))
        self.assertEqual(vs.outside_parts(120, 130, 100, 200), (0.0, 0.0))
        self.assertEqual(vs.outside_parts(80, 90, 100, 200), (1.0, 0.0))
        self.assertEqual(vs.outside_parts(50, 250, 100, 200), (0.25, 0.25))

    def test_side_selection(self):
        z = [vs.M15, 1, 110.0, 90.0, 0, vs.FVG_NEW, False, 0.6, 0.1]           # haussier, 60 % sous
        self.assertAlmostEqual(vs.reg_outside_for_side(z, vs.Params(reg_side="any")), 0.7)
        self.assertAlmostEqual(vs.reg_outside_for_side(z, vs.Params(reg_side="counter")), 0.6)
        self.assertAlmostEqual(vs.reg_outside_for_side(z, vs.Params(reg_side="with")), 0.1)
        zb = [vs.M15, -1, 110.0, 90.0, 0, vs.FVG_NEW, False, 0.6, 0.1]         # baissier : sous = sens du trade
        self.assertAlmostEqual(vs.reg_outside_for_side(zb, vs.Params(reg_side="with")), 0.6)

    def test_filter_refuses_inside_fvg(self):
        p = vs.Params(mode="cont")
        sim = vs.Sim(p)
        sim.day = dict(key=0, start_bal=1e5, trades=0, wins=0, losses=0, consec=0, sum_r=0.0, pnl=0.0,
                       stopped=False, stop_reason="")
        sim.scores_valid = True
        sim.local, sim.glob, sim.sup = 70.0, 50.0, 30.0
        sim.now = ts("2026.01.12 18:00")
        z = [vs.M15, 1, 110.0, 100.0, ts("2026.01.12 16:00"), vs.FVG_NEW, False, 0.2, 0.1]
        sim.eng[vs.M15].opens = [ts("2026.01.12 16:00") + 900 * k for k in range(8)]
        sim.evaluate_arm(z, mkbar(ts("2026.01.12 18:00"), 112, 112, 108, 111))
        self.assertIsNone(sim.setup)
        self.assertIn("[CANAL]", sim.rows_dec[-1][-3])


class TestRevertMode(unittest.TestCase):
    T0 = None

    def _sim(self, lo=990.0, line=1000.0, hi=1030.0, allow_b=True):
        p = vs.Params(mode="revert", mr_allow_price_outside=allow_b)
        sim = vs.Sim(p)
        sim.channel_at = lambda t: (lo, line, hi)          # canal fixe pour isoler la logique
        self.T0 = ts("2026.01.12 18:00")                    # lundi 11:00 NY
        sim.now = self.T0
        sim.bid = sim.ask = 990.0
        sim.check_day()
        return sim

    def _bar(self, sim, k, o, h, l, c):
        b = mkbar(self.T0 + 300 * k, o, h, l, c)
        sim.eng[vs.M5].bars.append(b)
        sim.now = self.T0 + 300 * (k + 1)
        sim.bid = sim.ask = c
        sim.process_fvgs(b)
        sim.process_revert(b)
        return b

    def _events(self, sim):
        return [r[2] for r in sim.rows_dec]

    def test_channel_tf_independent_of_score_tfs(self):
        # canal M10 (absent des 6 timeframes des scores) construit a partir des bougies M1
        p = vs.Params(reg_tf_sec=600)
        sim = vs.Sim(p)
        t0 = ts("2026.01.12 15:00")
        for k in range(35):
            sim.feed((t0 + 60 * k, 100.0 + k, 100.5 + k, 99.5 + k, 100.0 + k, 1.0))
        self.assertEqual([b[vs.T] for b in sim.reg.bars], [t0, t0 + 600, t0 + 1200])
        self.assertEqual(sim.reg.bars[0][vs.H], 109.5)                  # plus haut des 10 M1
        self.assertEqual(sim.reg.bars[0][vs.C], 109.0)

    def test_channel_at_extrapolates_line(self):
        p = vs.Params(reg_tf_sec=900, reg_base_period=20, reg_rung=0, reg_dev="stderr")
        sim = vs.Sim(p)
        e = sim.reg
        for k in range(30):
            e.on_close((900 * k, 0, 0, 0, 100.0 + k))          # droite parfaite : +1 par bougie
        lo, line, hi = sim.channel_at(900 * 30)              # cloture de la derniere bougie
        self.assertAlmostEqual(line, 129.0, places=6)
        lo, line, hi = sim.channel_at(900 * 30 + 450)        # une demi-bougie plus tard
        self.assertAlmostEqual(line, 129.5, places=6)
        self.assertIsNone(sim.channel_at(900 * 10))          # pas assez d'historique a cet instant

    def test_path_a_arms_then_enters_on_return(self):
        sim = self._sim()
        sim.fvg.append([vs.M15, -1, 989.0, 980.0, self.T0 - 3600, vs.FVG_NEW, False, 0.8, 0.0])  # 80 % sous
        self._bar(sim, 0, 992, 992, 985, 986)                # cloture 986 < bas 990 : armement ACHAT
        self.assertEqual(self._events(sim)[-1], "ARM")
        self.assertEqual(sim.setup["d"], 1)
        self._bar(sim, 1, 986, 995, 986, 993)                # cloture 993 >= 990 : retour dans le canal
        ev = self._events(sim)
        self.assertIn("RETOUR_CANAL", ev)
        self.assertEqual(ev[-1], "SIGNAL")
        self.assertIsNone(sim.setup)
        shadow = sim.shadows[-1]
        self.assertEqual((shadow["code"], shadow["d"]), ("OK", 1))

    def test_path_b_requires_price_working_fvg(self):
        for allow in (True, False):
            sim = self._sim(allow_b=allow)
            sim.fvg.append([vs.M5, 1, 989.0, 984.0, self.T0 - 3600, vs.FVG_NEW, False, 0.1, 0.0])  # 10 % sous
            self._bar(sim, 0, 992, 992, 985, 986)            # prix sous le canal, bougie dans le FVG
            self.assertEqual(sim.setup is not None, allow)

    def test_return_without_fvg_is_logged_as_sans_fvg(self):
        sim = self._sim()
        self._bar(sim, 0, 992, 992, 985, 986)
        self.assertIsNone(sim.setup)
        self._bar(sim, 1, 986, 995, 986, 993)
        self.assertEqual(sim.shadows[-1]["code"], "SANS_FVG")
        self.assertNotIn("SIGNAL", self._events(sim))

    def test_sell_side(self):
        sim = self._sim(lo=970.0, line=1000.0, hi=1010.0)
        sim.fvg.append([vs.M30, 1, 1030.0, 1015.0, self.T0 - 7200, vs.FVG_NEW, False, 0.0, 1.0])  # au-dessus
        self._bar(sim, 0, 1008, 1016, 1008, 1014)            # cloture 1014 > haut 1010
        self.assertEqual(sim.setup["d"], -1)
        self._bar(sim, 1, 1014, 1014, 1004, 1005)            # retour sous le haut
        self.assertEqual(self._events(sim)[-1], "SIGNAL")

    def test_refused_when_opposite_band_too_close(self):
        sim = self._sim(hi=1005.0)                           # bande haute a 12 pts pour un stop de 20
        sim.fvg.append([vs.M15, -1, 989.0, 980.0, self.T0 - 3600, vs.FVG_NEW, False, 0.8, 0.0])
        self._bar(sim, 0, 992, 992, 985, 986)
        self._bar(sim, 1, 986, 995, 986, 993)
        self.assertEqual(self._events(sim)[-1], "REFUS_ENTREE")
        self.assertEqual(sim.shadows[-1]["code"], "CIBLE")

    def test_expiry(self):
        sim = self._sim()
        sim.fvg.append([vs.M15, -1, 989.0, 980.0, self.T0 - 3600, vs.FVG_NEW, False, 0.8, 0.0])
        self._bar(sim, 0, 992, 992, 985, 986)
        for k in range(1, 26):                               # 2 h sous le canal
            self._bar(sim, k, 986, 987, 984, 985)
        self.assertIsNone(sim.setup)
        self.assertIn("EXPIRE", self._events(sim))

    def test_levels_drive_partials(self):
        p = vs.Params(mode="revert", trade_enabled=True)
        sim = vs.Sim(p)
        sim.now = ts("2026.01.12 18:00")
        sim.bid = sim.ask = 990.0
        sim.check_day()
        sim.pos = dict(d=1, entry=990.0, sl=970.0, sl0=970.0, dist=20.0, tp1=1000.0, tp2=1030.0, tp3=0.0,
                       tp3src="x", stage=0, frac=1.0, realized=0.0, mfe=0.0, mae=0.0, risk=160.0,
                       open=sim.now, fvg="x", confs="", scores=(0, 0, 0), tfs=[0] * 6, spread=0.0,
                       ticket=1, reason="")
        sim.manage_price(1001.0, sim.now)                    # droite atteinte : 30 % a +0,5 R, BE
        self.assertEqual(sim.pos["stage"], 1)
        self.assertAlmostEqual(sim.pos["realized"], 0.3 * 0.5)
        sim.manage_price(1031.0, sim.now)                    # bande opposee : 30 % a +2 R
        self.assertEqual(sim.pos["stage"], 2)
        self.assertAlmostEqual(sim.pos["realized"], 0.3 * 0.5 + 0.3 * 2.0)


# ==========================================================================
# Trades fictifs et gestion
# ==========================================================================
class TestShadowAndManagement(unittest.TestCase):
    def _sim_with_shadow(self, d=1):
        sim = vs.Sim(vs.Params())
        sim.bid, sim.ask = 1000.0, 1001.0
        z = [vs.M5, d, 1000.0, 990.0, 0, vs.FVG_NEW, False]
        sim.add_shadow(z, mkbar(0, 1005, 1006, 998, 1000), 5, "OK", "test")   # R = 1000-(998-3) = 5 -> 20
        return sim

    def test_shadow_tp_first(self):
        sim = self._sim_with_shadow()
        self.assertAlmostEqual(sim.shadows[0]["R"], 20.0)
        sim.update_shadows(mkbar(300, 1000, 1030, 995, 1020))
        sim.update_shadows(mkbar(600, 1020, 1045, 1015, 1040))       # +45 >= 2.2 x 20
        self.assertEqual(sim.rows_shadow[0][vs.SHADOW_HEADER.split(";").index("resultat")], "TP1")

    def test_shadow_both_same_bar_is_loss(self):
        sim = self._sim_with_shadow()
        sim.update_shadows(mkbar(300, 1000, 1050, 975, 1000))        # TP et SL dans la meme bougie
        self.assertEqual(sim.rows_shadow[0][vs.SHADOW_HEADER.split(";").index("resultat")], "SL")

    def test_shadow_timeout(self):
        sim = self._sim_with_shadow()
        for k in range(24):
            sim.update_shadows(mkbar(300 * (k + 1), 1000, 1010, 995, 1005))
        cols = vs.SHADOW_HEADER.split(";")
        row = sim.rows_shadow[0]
        self.assertEqual(row[cols.index("resultat")], "TIMEOUT")
        self.assertAlmostEqual(float(row[cols.index("r_final")]), 0.25)

    def test_partial_breakeven_path(self):
        p = vs.Params(trade_enabled=True)
        sim = vs.Sim(p)
        sim.now = ts("2026.01.12 18:00")                             # 11:00 NY
        sim.bid, sim.ask = 1000.0, 1000.0                            # spread nul pour un calcul exact
        sim.check_day()
        sim.pos = dict(d=1, entry=1000.0, sl=980.0, sl0=980.0, dist=20.0, tp1=1044.0, tp2=1070.0, tp3=1100.0,
                       tp3src="x", stage=0, frac=1.0, realized=0.0, mfe=0.0, mae=0.0, risk=160.0,
                       open=sim.now, fvg="x", confs="x", scores=(0, 0, 0), tfs=[0] * 6, spread=0.0,
                       ticket=1, reason="")
        sim.manage_price(1045.0, sim.now)                            # 2.25 R : TP1 + BE
        self.assertEqual(sim.pos["stage"], 1)
        self.assertAlmostEqual(sim.pos["sl"], 1000.5)
        sim.manage_price(1000.4, sim.now)                            # retour : sortie au BE
        self.assertIsNone(sim.pos)
        cols = vs.TRADE_HEADER.split(";")
        row = sim.rows_trade[0]
        self.assertEqual(row[cols.index("sortie")], "BE")
        self.assertAlmostEqual(float(row[cols.index("profit_r")]), 0.3 * 2.2 + 0.7 * 0.5 / 20.0, places=2)

    def test_sl_never_loosens_on_trailing(self):
        p = vs.Params(trade_enabled=True)
        sim = vs.Sim(p)
        sim.now = ts("2026.01.12 18:00")
        sim.bid, sim.ask = 1000.0, 1000.0
        sim.check_day()
        sim.pos = dict(d=1, entry=1000.0, sl=1060.0, sl0=980.0, dist=20.0, tp1=1044.0, tp2=1070.0, tp3=1500.0,
                       tp3src="x", stage=2, frac=0.4, realized=1.71, mfe=3.6, mae=0.0, risk=160.0,
                       open=sim.now, fvg="x", confs="x", scores=(0, 0, 0), tfs=[0] * 6, spread=0.0,
                       ticket=1, reason="")
        sim.manage_price(1075.0, sim.now)                            # aucune donnee M5 : SL inchange
        self.assertEqual(sim.pos["sl"], 1060.0)


# ==========================================================================
# Pas de regard vers le futur
# ==========================================================================
class TestNoLookahead(unittest.TestCase):
    def test_truncation_does_not_change_past_decisions(self):
        for mode in ("cont", "revert"):
            with self.subTest(mode=mode):
                self._check(mode)

    def _check(self, mode):
        bars = list(vs.synthetic_m1(days=45, seed=5, trend=15.0))
        cut = len(bars) * 2 // 3
        full = vs.Sim(vs.Params(mode=mode, trade_enabled=True)).run(bars)
        part = vs.Sim(vs.Params(mode=mode, trade_enabled=True)).run(bars[:cut])
        self.assertGreater(len(part.rows_dec), 20, "trop peu de decisions pour que le test ait du sens")
        last = part.rows_dec[-1][0]
        prefix = [r for r in full.rows_dec if r[0] <= last]
        self.assertEqual(prefix, part.rows_dec)
        # trades fictifs resolus dans la version tronquee : identiques dans la version complete
        full_sh = {tuple(r) for r in full.rows_shadow}
        for r in part.rows_shadow:
            self.assertIn(tuple(r), full_sh)


# ==========================================================================
# Coherence EA <-> simulateur
# ==========================================================================
def ea_source():
    with open(EA, encoding="latin-1") as f:
        return f.read()


def ea_inputs(src):
    out = {}
    for m in re.finditer(r"^input\s+\w+\s+(Inp\w+)\s*=\s*([^;]+);", src, re.M):
        out[m.group(1)] = m.group(2).strip()
    return out


def ea_string_function(src, name):
    m = re.search(r"string\s+%s\(\)\s*\{(.*?)\n  \}" % name, src, re.S)
    return "".join(re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1)))


class TestParity(unittest.TestCase):
    def test_mql5_structure(self):
        lines, errs = chk.check(EA)
        self.assertEqual(errs, [], errs)

    def test_defaults_match(self):
        inp = ea_inputs(ea_source())
        p = vs.Params()
        mapping = {
            "InpRiskPct": p.risk_pct, "InpMaxTradesDay": p.max_trades_day, "InpMaxConsecLoss": p.max_consec_loss,
            "InpDailyLossPct": p.daily_loss_pct, "InpMaxSpread": p.max_spread, "InpMaxSpreadSLPct": p.max_spread_sl_pct,
            "InpContMinLocal": p.cont_min_local, "InpContMinGlobal": p.cont_min_global,
            "InpLocalStrong": p.local_strong, "InpHTFStrong": p.htf_strong, "InpHTFOpposeLimit": p.htf_oppose,
            "InpLocalOverride": p.local_override, "InpM5OpposeLimit": p.m5_oppose, "InpATRPeriod": p.atr_period,
            "InpSlopeBars": p.slope_bars, "InpSlopeFullATR": p.slope_full_atr, "InpMomBars": p.mom_bars,
            "InpMomFullATR": p.mom_full_atr, "InpConsolBars": p.consol_bars, "InpConsolATR": p.consol_atr,
            "InpFvgMinM1": p.fvg_min[0], "InpFvgMinM5": p.fvg_min[1], "InpFvgMinM15": p.fvg_min[2],
            "InpFvgMinM30": p.fvg_min[3], "InpFvgMinH1": p.fvg_min[4], "InpFvgMinH4": p.fvg_min[5],
            "InpFvgMaxAge": p.fvg_max_age, "InpFvgMinAge": p.fvg_min_age, "InpArmMinutes": p.arm_minutes,
            "InpConfNeeded": p.conf_needed, "InpBosPivotLen": p.bos_pivot_len, "InpBosMaxAge": p.bos_max_age,
            "InpIfvgMaxAge": p.ifvg_max_age, "InpIfvgMinSize": p.ifvg_min_size, "InpPatternMinATR": p.pattern_min_atr,
            "InpSLBuffer": p.sl_buffer, "InpSLMin": p.sl_min, "InpSLMaxAbs": p.sl_max, "InpTP1_RR": p.tp1_rr,
            "InpTP2_RR": p.tp2_rr, "InpTP1_Pct": p.tp1_pct, "InpTP2_Pct": p.tp2_pct, "InpTP3_MinRR": p.tp3_min_rr,
            "InpTP3_DefaultRR": p.tp3_default_rr, "InpTP3_Offset": p.tp3_offset, "InpBE_Offset": p.be_offset,
            "InpTrailBuffer": p.trail_buffer, "InpNewsBeforeMin": p.news_before, "InpNewsAfterMin": p.news_after,
            "InpNewsMinImpact": p.news_min_impact, "InpShadowBars": p.shadow_bars,
            "InpShadowRandomEvery": p.shadow_random_every, "InpAlignedShiftH": p.aligned_shift_h,
            "InpDayStartH": p.day_start_h, "InpRegMinOutPct": p.reg_min_out_pct,
            "InpRegBasePeriod": p.reg_base_period, "InpRegRung": p.reg_rung, "InpRegChannelMult": p.reg_mult,
            "InpMRArmMinutes": p.mr_arm_minutes, "InpMRConfNeeded": p.mr_conf_needed,
            "InpMRMinRewardR": p.mr_min_reward_r, "InpMRShadowLookback": p.mr_shadow_lookback,
        }
        for k, v in mapping.items():
            self.assertIn(k, inp, k)
            self.assertAlmostEqual(float(inp[k]), float(v), msg=k)
        bools = {"InpTradeEnabled": p.trade_enabled, "InpUsePinBar": p.use_pin, "InpUseEngulfing": p.use_engulf,
                 "InpUseDouble": p.use_double, "InpNewsFilter": p.news_filter,
                 "InpYoungTouchConsumes": p.young_touch_consumes, "InpRevOn": False,
                 "InpRegFilterOn": p.reg_filter, "InpMRAllowPriceOutside": p.mr_allow_price_outside}
        for k, v in bools.items():
            self.assertEqual(inp[k] == "true", v, k)
        self.assertEqual(int(inp["InpEntryStartH"]) * 60 + int(inp["InpEntryStartM"]), p.entry_start)
        self.assertEqual(int(inp["InpEntryEndH"]) * 60 + int(inp["InpEntryEndM"]), p.entry_end)
        self.assertEqual(int(inp["InpForceCloseH"]) * 60 + int(inp["InpForceCloseM"]), p.force_close)
        self.assertEqual(inp["InpMagic"], "20261150")
        self.assertEqual(inp["InpRegSide"], "VM_REG_ANY")
        self.assertEqual(p.reg_side, "any")
        self.assertEqual(inp["InpRegDevMode"], "VM_DEV_STDERR")
        self.assertEqual(inp["InpMode"], "VM_MODE_REVERT")
        self.assertEqual(p.mode, "revert")
        self.assertEqual(inp["InpRegTF"], "PERIOD_M%d" % (p.reg_tf_sec // 60))
        self.assertEqual(p.reg_dev, "stderr")

    def test_csv_headers_match(self):
        src = ea_source()
        self.assertEqual(ea_string_function(src, "ShadowHeader"), vs.SHADOW_HEADER)
        self.assertEqual(ea_string_function(src, "DecisionHeader"), vs.DEC_HEADER)
        self.assertEqual(ea_string_function(src, "TradeHeader"), vs.TRADE_HEADER)

    def test_random_hash(self):
        # valeurs de reference de fmix32 (MurmurHash3)
        self.assertEqual(vs.fmix32(0), 0)
        self.assertEqual(vs.fmix32(1), 0x514E28B7)
        src = ea_source()
        for const in ("0x85EBCA6B", "0xC2B2AE35", "h >> 16", "h >> 13"):
            self.assertIn(const, src)

    def test_preset_matches_inputs(self):
        inp = ea_inputs(ea_source())
        with open(os.path.join(ROOT, "MQL5", "Presets", "VModel22_NAS100_M5.set")) as f:
            for ln in f:
                ln = ln.strip()
                if not ln or ln.startswith(";"):
                    continue
                k, v = ln.split("=", 1)
                self.assertIn(k, inp, "parametre du preset absent de l'EA : " + k)


# ==========================================================================
# Analyseur
# ==========================================================================
class TestAnalyzer(unittest.TestCase):
    def test_bootstrap_covers_mean(self):
        import random
        rng = random.Random(1)
        xs = [rng.gauss(0.5, 1.0) for _ in range(400)]
        lo, hi = va.boot_ci(xs, 1000)
        self.assertLess(lo, 0.5)
        self.assertGreater(hi, 0.5)
        self.assertGreater(lo, 0.3)

    def test_stratified_removes_composition_effect(self):
        # Meme resultat a heure egale, mais les "touches" sont concentres dans l'heure qui paie
        a = [dict(h="10", v=1.0)] * 90 + [dict(h="03", v=0.0)] * 10
        b = [dict(h="10", v=1.0)] * 10 + [dict(h="03", v=0.0)] * 90
        naive = va.mean([x["v"] for x in a]) - va.mean([x["v"] for x in b])
        st, lo, hi, cov = va.stratified_diff(a, b, lambda x: x["h"], lambda x: x["v"], 200)
        self.assertGreater(naive, 0.7)
        self.assertAlmostEqual(st, 0.0)
        self.assertEqual(cov, 1.0)

    def test_cluster_ci_wider_than_iid_for_correlated_data(self):
        # 40 jours, 20 trades par jour qui partagent le meme resultat journalier
        import random
        rng = random.Random(4)
        items = []
        for d in range(40):
            v = rng.gauss(0, 1)
            items += [dict(day="d%d" % d, v=v + rng.gauss(0, 0.1)) for _ in range(20)]
        lo_i, hi_i = va.boot_ci([x["v"] for x in items], 800)
        lo_c, hi_c = va.cluster_ci(items, lambda x: x["v"], 800)
        self.assertGreater(hi_c - lo_c, 2.5 * (hi_i - lo_i))

    def test_n_required(self):
        xs = [1.0, -1.0] * 50 + [0.2]
        self.assertGreater(va.n_required(xs), 1000)


# ==========================================================================
# Bout en bout : controle negatif et controle positif
# ==========================================================================
def run_world(days, seed, mode="cont", **kw):
    sim = vs.Sim(vs.Params(mode=mode, trade_enabled=True)).run(vs.synthetic_m1(days=days, seed=seed, **kw))
    d = tempfile.mkdtemp(prefix="vm22_")
    sim.write(d)
    rows = va.read_rows(os.path.join(d, "VMODEL22_shadow.csv"))
    allx = va.prep_shadow(rows)
    for x in allx:                      # jours distincts d'un monde a l'autre quand on les regroupe
        x["day"] = "s%d-%s" % (seed, x["day"])
    rnd = [x for x in allx if x["code"] == "HASARD"]
    xs = [x for x in allx if x["code"] != "HASARD"]
    return sim, xs, rnd


class TestEndToEnd(unittest.TestCase):
    def test_no_edge_on_random_walk(self):
        # Quatre annees aleatoires independantes, regroupees. Un seul monde ne suffit pas :
        # par construction, 1 IC a 95 % sur 20 exclut 0 par pur hasard (calibration
        # mesuree sur 20 mondes : 2/20, moyenne des differences +0.002 R).
        xs, rnd = [], []
        for seed in (21, 22, 23, 24):
            _, a, b = run_world(100, seed)
            xs += a
            rnd += b
        self.assertGreater(len(xs), 2500)
        self.assertGreater(len(rnd), 8000)
        st, lo, hi, _ = va.stratified_diff(xs, rnd, lambda x: x["hour"], lambda x: x["gross"], 400, by_day=True)
        self.assertLess(lo, 0.0, "edge detecte sur un marche aleatoire : faux positif")
        self.assertGreater(hi, 0.0, "marche aleatoire juge PIRE que le hasard : biais de methode")
        # apres spread, l'esperance nette doit etre negative ou nulle
        self.assertLess(va.mean([x["net"] for x in xs]), 0.02)
        # le HASARD tire autant d'achats que de ventes
        buys = sum(1 for x in rnd if x["d"] > 0)
        self.assertLess(abs(buys / len(rnd) - 0.5), 0.03)

    def test_revert_no_edge_on_random_walk(self):
        xs, rnd = [], []
        for seed in (31, 32, 33):
            _, a, b = run_world(100, seed, mode="revert")
            xs += a
            rnd += b
        self.assertGreater(len(xs), 300)
        st, lo, hi, _ = va.stratified_diff(xs, rnd, lambda x: x["hour"], lambda x: x["gross"], 400, by_day=True)
        self.assertLess(lo, 0.0, "retour au canal : edge detecte sur un marche aleatoire")
        self.assertGreater(hi, 0.0)

    def test_revert_edge_detected_when_price_reverts(self):
        sim, xs, rnd = run_world(150, seed=34, mode="revert", ou=0.005)
        st, lo, hi, _ = va.stratified_diff(xs, rnd, lambda x: x["hour"], lambda x: x["gross"], 400, by_day=True)
        self.assertGreater(lo, 0.0, "retour au canal : edge reel non detecte")
        self.assertGreater(len(sim.rows_trade), 50, "le mode retour devrait trader regulierement")

    def test_edge_detected_when_trends_exist(self):
        sim, xs, rnd = run_world(150, seed=22, trend=40.0)
        st, lo, hi, _ = va.stratified_diff(xs, rnd, lambda x: x["hour"], lambda x: x["gross"], 400, by_day=True)
        self.assertGreater(lo, 0.0, "edge reel non detecte : manque de puissance ou bug")
        loc = [(x["local_dir"], x["gross"]) for x in xs]
        rho, pv = va.spearman_perm([a for a, _ in loc], [b for _, b in loc], 300)
        self.assertGreater(rho, 0.2)
        self.assertLess(pv, 0.01)


# ==========================================================================
# Version BTC (VModelBTC.mq5 <-> simulateur --asset btc)
# ==========================================================================
EA_BTC = os.path.join(ROOT, "MQL5", "Experts", "Queu", "VModelBTC.mq5")


def btc_source():
    with open(EA_BTC, encoding="latin-1") as f:
        return f.read()


def run_btc(days, seed, **kw):
    p = vs.btc_params(trade_enabled=True)
    sim = vs.Sim(p).run(vs.synthetic_m1(days=days, seed=seed, asset="btc", spread=20.0, p=p, **kw))
    d = tempfile.mkdtemp(prefix="vmbtc_")
    sim.write(d)
    allx = va.prep_shadow(va.read_rows(os.path.join(d, "VMODEL22_shadow.csv")))
    for x in allx:
        x["day"] = "b%d-%s" % (seed, x["day"])
    return sim, [x for x in allx if x["code"] != "HASARD"], [x for x in allx if x["code"] == "HASARD"]


class TestBTC(unittest.TestCase):
    def test_structure(self):
        lines, errs = chk.check(EA_BTC)
        self.assertEqual(errs, [], errs)

    def test_defaults_match_simulator(self):
        inp = ea_inputs(btc_source())
        p = vs.btc_params()
        nums = {"InpSLBuffer": p.sl_buffer, "InpSLMin": p.sl_min, "InpSLMaxAbs": p.sl_max, "InpBE_Offset": p.be_offset,
                "InpTrailBuffer": p.trail_buffer, "InpMaxSpread": p.max_spread, "InpFvgMinM1": p.fvg_min[0],
                "InpFvgMinM5": p.fvg_min[1], "InpFvgMinM15": p.fvg_min[2], "InpFvgMinM30": p.fvg_min[3],
                "InpFvgMinH1": p.fvg_min[4], "InpFvgMinH4": p.fvg_min[5], "InpRegMinOutPct": p.reg_min_out_pct,
                "InpRegBasePeriod": p.reg_base_period, "InpRegRung": p.reg_rung, "InpRegChannelMult": p.reg_mult,
                "InpMRArmMinutes": p.mr_arm_minutes, "InpMRConfNeeded": p.mr_conf_needed,
                "InpMRMinRewardR": p.mr_min_reward_r, "InpMRShadowLookback": p.mr_shadow_lookback,
                "InpRiskPct": p.risk_pct, "InpMaxTradesDay": p.max_trades_day, "InpMaxConsecLoss": p.max_consec_loss,
                "InpDailyLossPct": p.daily_loss_pct, "InpMaxSpreadSLPct": p.max_spread_sl_pct,
                "InpTP1_RR": p.tp1_rr, "InpTP1_Pct": p.tp1_pct, "InpTP2_Pct": p.tp2_pct,
                "InpShadowBars": p.shadow_bars, "InpShadowRandomEvery": p.shadow_random_every,
                "InpIfvgMinSize": p.ifvg_min_size, "InpFvgMaxAge": p.fvg_max_age}
        for k, v in nums.items():
            self.assertIn(k, inp, k)
            self.assertAlmostEqual(float(inp[k]), float(v), msg=k)
        bools = {"InpUseEntryWindow": p.use_entry_window, "InpTradeWeekend": p.trade_weekend,
                 "InpForceCloseOn": p.force_close_on, "InpTradeEnabled": False, "InpMRAllowPriceOutside": True,
                 "InpNewsFilter": True}
        for k, v in bools.items():
            self.assertEqual(inp[k] == "true", v, k)
        self.assertEqual(inp["InpRegTF"], "PERIOD_M%d" % (p.reg_tf_sec // 60))
        self.assertNotIn("InpMode", inp)                                    # mode fige : retour au canal
        self.assertIn("const ENUM_VM_MODE InpMode        = VM_MODE_REVERT;", btc_source())

    def test_isolated_from_nas_version(self):
        a, b = ea_inputs(btc_source()), ea_inputs(ea_source())
        self.assertNotEqual(a["InpMagic"], b["InpMagic"])
        self.assertNotEqual(a["InpFilePrefix"], b["InpFilePrefix"])
        self.assertIn('return "VMBTC_" + IntegerToString((long)InpMagic)', btc_source())
        self.assertIn("return atrMult * g_tf[TF_M5].atr;", btc_source())

    def test_same_csv_columns(self):
        for fn in ("ShadowHeader", "DecisionHeader", "TradeHeader"):
            self.assertEqual(ea_string_function(btc_source(), fn), ea_string_function(ea_source(), fn))

    def test_preset_matches_inputs(self):
        inp = ea_inputs(btc_source())
        with open(os.path.join(ROOT, "MQL5", "Presets", "VModelBTC_M5.set")) as f:
            keys = [ln.split("=", 1)[0] for ln in f if ln.strip() and not ln.startswith(";")]
        self.assertEqual(sorted(keys), sorted(inp))

    def test_atr_units_and_247(self):
        p = vs.btc_params()
        p.atr_now = 200.0
        self.assertAlmostEqual(vs.IP(p, p.sl_min), 200.0)
        self.assertAlmostEqual(vs.IP(p, p.sl_max), 500.0)
        self.assertTrue(vs.in_entry_window(ts("2026.01.10 03:00"), p))      # samedi 03:00 NY
        self.assertFalse(vs.in_force_close(ts("2026.01.12 16:30"), p))
        nas = vs.Params()
        self.assertFalse(vs.in_entry_window(ts("2026.01.10 03:00"), nas))

    def test_zero_size_gap_is_not_a_fvg(self):
        p = vs.btc_params()
        sim = vs.Sim(p)
        e = sim.eng[vs.M15]
        e.on_close(mkbar(0, 100, 101, 99, 100.5))
        e.on_close(mkbar(900, 100.5, 104, 100.5, 103))
        e.on_close(mkbar(1800, 103, 106, 101, 105))                          # bas 101 == haut 101 : pas de trou
        sim.detect_fvg(vs.M15)
        self.assertEqual(sim.fvg, [])
        e.on_close(mkbar(2700, 105, 108, 104.5, 107))                        # bas 104.5 > haut 104 : petit FVG
        sim.detect_fvg(vs.M15)
        self.assertEqual(len(sim.fvg), 1)

    def test_no_edge_on_random_btc(self):
        xs, rnd = [], []
        for seed in (41, 42):
            _, a, b = run_btc(60, seed)
            xs += a
            rnd += b
        self.assertGreater(len(xs), 300)
        st, lo, hi, _ = va.stratified_diff(xs, rnd, lambda x: x["hour"], lambda x: x["gross"], 300, by_day=True)
        self.assertLess(lo, 0.0, "BTC : edge detecte sur un marche aleatoire")
        self.assertGreater(hi, 0.0)

    def test_edge_detected_on_reverting_btc(self):
        sim, xs, rnd = run_btc(90, 43, ou=0.005)
        st, lo, hi, _ = va.stratified_diff(xs, rnd, lambda x: x["hour"], lambda x: x["gross"], 300, by_day=True)
        self.assertGreater(lo, 0.0, "BTC : edge reel non detecte")
        # distances en ATR : le stop median des trades doit etre entre 1 et 2,5 ATR (en dollars, des centaines)
        dists = sorted(float(r[vs.TRADE_HEADER.split(";").index("sl_dist_pts")]) for r in sim.rows_trade)
        self.assertGreater(dists[len(dists) // 2], 50.0)


# ==========================================================================
# Version or (VModelGold.mq5 <-> simulateur --asset gold)
# ==========================================================================
EA_GOLD = os.path.join(ROOT, "MQL5", "Experts", "Queu", "VModelGold.mq5")


def gold_source():
    with open(EA_GOLD, encoding="latin-1") as f:
        return f.read()


def run_gold(days, seed, **kw):
    p = vs.gold_params(trade_enabled=True)
    sim = vs.Sim(p).run(vs.synthetic_m1(days=days, seed=seed, asset="gold", spread=0.2, p=p, **kw))
    d = tempfile.mkdtemp(prefix="vmgold_")
    sim.write(d)
    allx = va.prep_shadow(va.read_rows(os.path.join(d, "VMODEL22_shadow.csv")))
    for x in allx:
        x["day"] = "g%d-%s" % (seed, x["day"])
    return sim, [x for x in allx if x["code"] != "HASARD"], [x for x in allx if x["code"] == "HASARD"]


class TestGold(unittest.TestCase):
    def test_structure(self):
        lines, errs = chk.check(EA_GOLD)
        self.assertEqual(errs, [], errs)

    def test_same_logic_as_btc_except_asset_settings(self):
        # Le code de l'or est celui du BTC : seules les lignes propres a l'actif different
        def body(src):
            return src[src.index("#property copyright"):].splitlines()     # sans le commentaire d'en-tete
        g, b = body(gold_source()), body(btc_source())
        self.assertEqual(len(g), len(b))
        diff = [(x, y) for x, y in zip(g, b) if x != y]
        allowed = ("//", "#define VM_VERSION", "#property description", "input ulong  InpMagic",
                   "input string InpComment", "input bool   InpTradeWeekend", "input bool   InpForceCloseOn",
                   "input string InpFilePrefix", "string GVN(", "   if(StringFind(_Symbol", "      PrintFormat(\"[VMGOLD] ATTENTION",
                   "   k += StringFormat(\"|gold|", "const double InpIndexPoint", "const ENUM_VM_MODE")
        for x, y in diff:
            ok = x.lstrip().startswith("//") or any(x.startswith(a) for a in allowed) or "[VMGOLD]" in x
            self.assertTrue(ok, "difference inattendue avec le BTC : %r" % x)

    def test_defaults_match_simulator(self):
        inp = ea_inputs(gold_source())
        p = vs.gold_params()
        for k, v in {"InpSLMin": p.sl_min, "InpSLMaxAbs": p.sl_max, "InpSLBuffer": p.sl_buffer,
                     "InpFvgMinM5": p.fvg_min[1], "InpMaxSpread": p.max_spread, "InpRegMinOutPct": p.reg_min_out_pct,
                     "InpForceCloseH": p.force_close // 60, "InpForceCloseM": p.force_close % 60}.items():
            self.assertAlmostEqual(float(inp[k]), float(v), msg=k)
        for k, v in {"InpUseEntryWindow": p.use_entry_window, "InpTradeWeekend": p.trade_weekend,
                     "InpForceCloseOn": p.force_close_on, "InpTradeEnabled": False}.items():
            self.assertEqual(inp[k] == "true", v, k)
        self.assertEqual(inp["InpRegTF"], "PERIOD_M%d" % (p.reg_tf_sec // 60))

    def test_isolated_from_other_versions(self):
        g, b, n = ea_inputs(gold_source()), ea_inputs(btc_source()), ea_inputs(ea_source())
        self.assertEqual(len({g["InpMagic"], b["InpMagic"], n["InpMagic"]}), 3)
        self.assertEqual(len({g["InpFilePrefix"], b["InpFilePrefix"], n["InpFilePrefix"]}), 3)
        self.assertIn('return "VMGOLD_" + IntegerToString((long)InpMagic)', gold_source())

    def test_preset_matches_inputs(self):
        inp = ea_inputs(gold_source())
        with open(os.path.join(ROOT, "MQL5", "Presets", "VModelGold_M5.set")) as f:
            keys = [ln.split("=", 1)[0] for ln in f if ln.strip() and not ln.startswith(";")]
        self.assertEqual(sorted(keys), sorted(inp))

    def test_sessions(self):
        p = vs.gold_params()
        self.assertFalse(vs.in_entry_window(ts("2026.01.10 11:00"), p))      # samedi
        self.assertTrue(vs.in_entry_window(ts("2026.01.12 03:00"), p))       # lundi 03:00 NY (Londres)
        self.assertTrue(vs.in_force_close(ts("2026.01.12 16:30"), p))

    def test_no_edge_on_random_gold(self):
        xs, rnd = [], []
        for seed in (51, 52):
            _, a, b = run_gold(90, seed)
            xs += a
            rnd += b
        self.assertGreater(len(xs), 300)
        st, lo, hi, _ = va.stratified_diff(xs, rnd, lambda x: x["hour"], lambda x: x["gross"], 300, by_day=True)
        self.assertLess(lo, 0.0, "or : edge detecte sur un marche aleatoire")
        self.assertGreater(hi, 0.0)

    def test_edge_detected_on_reverting_gold(self):
        sim, xs, rnd = run_gold(120, 53, ou=0.005)
        st, lo, hi, _ = va.stratified_diff(xs, rnd, lambda x: x["hour"], lambda x: x["gross"], 300, by_day=True)
        self.assertGreater(lo, 0.0, "or : edge reel non detecte")
        self.assertTrue(all(r[vs.TRADE_HEADER.split(";").index("sortie")] != "" for r in sim.rows_trade))


# ==========================================================================
# Egalite logique des trois EA V MODEL
#
# CLAUDE.md exige que les EA NAS100, BTC et or restent "identiques en logique".
# Jusqu'ici RIEN ne le verifiait : le report d'une modification d'un fichier
# vers les deux autres reposait sur la memoire de celui qui editait. Un oubli
# n'aurait ete vu qu'en comparant des resultats de backtest, c'est-a-dire
# trop tard. Le seul controle existant comparait l'or au BTC ligne par ligne
# (TestGold.test_same_logic_as_btc_except_asset_settings) ; la paire NAS100 /
# BTC n'etait pas couverte, et c'est la paire qui diverge le plus.
#
# COMMENT CE TEST S'Y PREND
#
# Comparer les fichiers entiers ne marche pas : le NAS100 declare en "input"
# ce que le BTC fige en "const", les valeurs par defaut different par actif,
# et les en-tetes decrivent des strategies formulees differemment. Ces
# differences sont voulues et deja couvertes ailleurs (test_defaults_match*).
#
# On compare donc ce qui porte la LOGIQUE : le corps de chaque fonction, et
# les declarations de structures et d'enumerations. Seule normalisation :
# l'etiquette des journaux ([VM22] / [VMBTC] / [VMGOLD]), qui n'est qu'un
# prefixe d'affichage. Les commentaires, eux, comptent : les trois fichiers
# sont maintenus comme des copies, et un commentaire qui ne suit pas est le
# premier signe qu'une modification n'a ete reportee qu'a moitie.
#
# Les fonctions autorisees a differer sont listees nommement dans
# DEROGATIONS, avec la raison. La liste est verifiee DANS LES DEUX SENS :
#   - aucune fonction hors liste ne peut differer ;
#   - toute fonction de la liste doit reellement differer quelque part.
# Le second point empeche la liste de pourrir : on ne peut pas y laisser une
# entree devenue inutile, ni l'elargir "au cas ou".
# ==========================================================================

EA_TRAIL = os.path.join(ROOT, "MQL5", "Experts", "Queu", "VModelBTC_Trail.mq5")

# Signature de fonction en colonne 0. On exclut les declarations de variables
# (input / const / extern / static) et les directives.
RE_SIGNATURE = re.compile(r"^(?:[A-Za-z_]\w*\s+)+[&*]?\s*(\w+)\s*\(")
# Les etiquettes legitimes, et elles seules : un actif, suivi au besoin du nom
# de la variante. Un motif attrape-tout normaliserait aussi une etiquette
# inventee, ce qui serait une vraie divergence passee sous silence.
RE_ETIQUETTE = re.compile(r"\[VM(?:22|BTC|GOLD)(?:TRAIL|CONT|TPF)?\]")
RE_BLOC_TYPE = re.compile(r"^(?:struct|enum)\s+(\w+)", re.M)


def ea_fonctions(src):
    """Corps de chaque fonction de niveau 0, etiquette de journal neutralisee.

    Le projet ecrit ses fonctions en style Allman avec deux espaces
    d'indentation : signature en colonne 0, puis '  {' ... '  }'. Les
    fonctions courtes tiennent sur la ligne de signature."""
    lignes = src.splitlines()
    out, i = {}, 0
    while i < len(lignes):
        L = lignes[i]
        m = RE_SIGNATURE.match(L)
        if m and not L.startswith(("input", "const", "extern", "static", "#", "//")):
            nom = m.group(1)
            if "{" in L and L.rstrip().endswith("}"):
                out[nom] = [RE_ETIQUETTE.sub("[TAG]", L)]
                i += 1
                continue
            j = i + 1
            while j < len(lignes) and j <= i + 4 and lignes[j].strip() == "":
                j += 1
            if j < len(lignes) and lignes[j].rstrip() == "  {":
                k = j + 1
                while k < len(lignes) and lignes[k].rstrip() != "  }":
                    k += 1
                if k < len(lignes):
                    out[nom] = [RE_ETIQUETTE.sub("[TAG]", x) for x in lignes[i:k + 1]]
                    i = k + 1
                    continue
        i += 1
    return out


def ea_types(src):
    """Corps de chaque struct et enum de niveau 0."""
    lignes = src.splitlines()
    out, i = {}, 0
    while i < len(lignes):
        m = RE_BLOC_TYPE.match(lignes[i])
        if m:
            j = i
            while j < len(lignes) and not lignes[j].rstrip().endswith("};"):
                j += 1
            out[m.group(1)] = lignes[i:j + 1]
            i = j + 1
        else:
            i += 1
    return out


# Les seules fonctions qui ont le DROIT de differer d'un EA a l'autre, et
# pourquoi. Toute autre divergence est une modification non reportee.
DEROGATIONS = {
    "IP": "unite des distances : points d'indice sur NAS100, multiples de l'ATR M5 sur BTC et or",
    "GVN": "prefixe des variables globales, pour que les trois EA ne se melangent pas en memoire",
    "ParamHash": "l'empreinte des parametres inclut les reglages propres a l'actif",
    "OnInit": "controle du symbole attendu et message de demarrage",
    "InEntryWindow": "fenetre horaire et week-end : BTC 24 h / 7 j, or sessions Londres et New York, NAS100 cash",
    "InForceCloseZone": "fermeture forcee quotidienne : active sur NAS100 et or, jamais sur BTC",
    "ComputeSL": "libelle du refus seulement : 'pts' sur NAS100, 'ATR = x $' sur BTC et or",
    "UpdateDashboard": "affichage seulement : unites et mode fige sur BTC et or",
}

# Fonctions dont l'identite est le coeur de la garantie : si l'une d'elles
# divergeait, les trois EA ne prendraient plus les memes decisions. On les
# nomme explicitement plutot que de se reposer sur "tout le reste", pour que
# la garantie se lise sans avoir a deduire ce qui n'est pas dans DEROGATIONS.
FONCTIONS_COEUR = (
    # decision d'entree et d'armement
    "TryEntry", "EvaluateArm", "ProcessRevertOnM5", "ProcessSetupOnM5", "FindRevertFVG",
    "CheckConfirmations", "RefuseEntry",
    # canal de regression
    "RegFit", "RegChannelAt", "RegChannelOutside", "RegOutsideForSide", "RegPeriod",
    # FVG et structure
    "DetectFVG", "ApplyBarToFVG", "ProcessFVGsOnM5", "ComputeStructure", "IsArmTF",
    # taille de position, risque, gestion et trades fictifs
    "ComputeLot", "CheckRiskGate", "CheckDailyLoss", "ManagePosition", "LevelReached",
    "AddRevertShadow", "RevertShadowRaw", "UpdateShadows", "OnTick", "OnNewM5Bar",
)


class TestEgaliteDesTroisEA(unittest.TestCase):
    EA_FRERES = (("NAS100", EA), ("BTC", EA_BTC), ("GOLD", EA_GOLD))

    @classmethod
    def setUpClass(cls):
        cls.src = {}
        for nom, chemin in cls.EA_FRERES:
            with open(chemin, encoding="latin-1") as f:
                cls.src[nom] = f.read()
        cls.fn = {n: ea_fonctions(s) for n, s in cls.src.items()}
        cls.ty = {n: ea_types(s) for n, s in cls.src.items()}

    def paires(self):
        noms = [n for n, _ in self.EA_FRERES]
        return [(a, b) for i, a in enumerate(noms) for b in noms[i + 1:]]

    def test_extracteur_voit_bien_le_fichier(self):
        # Garde-fou indispensable : un extracteur qui ne trouve rien rendrait
        # tous les tests suivants verts sans rien comparer.
        for nom, _ in self.EA_FRERES:
            self.assertGreater(len(self.fn[nom]), 120, nom)
            self.assertGreater(len(self.ty[nom]), 10, nom)
            dedans = sum(len(c) for c in self.fn[nom].values())
            total = len(self.src[nom].splitlines())
            self.assertGreater(dedans / total, 0.70,
                               "%s : seulement %d lignes sur %d dans une fonction" % (nom, dedans, total))
            for cle in FONCTIONS_COEUR:
                self.assertIn(cle, self.fn[nom], "%s : fonction %s introuvable" % (nom, cle))

    def test_memes_fonctions(self):
        for a, b in self.paires():
            self.assertEqual(sorted(self.fn[a]), sorted(self.fn[b]),
                             "fonctions presentes dans un seul des deux EA (%s / %s)" % (a, b))

    def test_memes_structures_et_enumerations(self):
        # Aucune derogation ici : les structures portent l'etat de la strategie.
        for a, b in self.paires():
            self.assertEqual(sorted(self.ty[a]), sorted(self.ty[b]), "%s / %s" % (a, b))
            for k in self.ty[a]:
                self.assertEqual(self.ty[a][k], self.ty[b][k],
                                 "structure %s differente entre %s et %s" % (k, a, b))

    def test_aucune_divergence_hors_derogations(self):
        for a, b in self.paires():
            fautifs = sorted(k for k in self.fn[a]
                             if k not in DEROGATIONS and self.fn[a][k] != self.fn[b][k])
            self.assertEqual(fautifs, [], "%s / %s : modification non reportee dans %s" % (a, b, fautifs))

    def test_fonctions_coeur_identiques(self):
        for cle in FONCTIONS_COEUR:
            self.assertNotIn(cle, DEROGATIONS, "%s ne peut pas etre une derogation" % cle)
            for a, b in self.paires():
                self.assertEqual(self.fn[a][cle], self.fn[b][cle],
                                 "%s differe entre %s et %s" % (cle, a, b))

    def test_derogations_minimales(self):
        # Chaque derogation doit servir : sinon elle masque une regle plus
        # stricte que le code respecte deja.
        utiles = set()
        for a, b in self.paires():
            utiles |= {k for k in self.fn[a] if self.fn[a][k] != self.fn[b][k]}
        self.assertEqual(sorted(utiles), sorted(DEROGATIONS),
                         "derogations inutiles : %s" % sorted(set(DEROGATIONS) - utiles))

    def test_detecte_une_vraie_divergence(self):
        # Controle positif : le test precedent doit ECHOUER si on modifie la
        # logique d'un seul EA. Sans ce controle, un extracteur casse ou une
        # comparaison trop permissive passerait inapercue.
        for cible in ("TryEntry", "ManagePosition", "ComputeLot", "RegFit", "AddRevertShadow"):
            modifie = dict(self.fn["BTC"])
            corps = list(modifie[cible])
            pose = next(i for i, l in enumerate(corps) if l.rstrip() == "  {")
            corps.insert(pose + 1, "   if(SpreadPrice() > 0) return(false);   // divergence injectee")
            modifie[cible] = corps
            fautifs = [k for k in self.fn["NAS100"]
                       if k not in DEROGATIONS and self.fn["NAS100"][k] != modifie[k]]
            self.assertIn(cible, fautifs, "une divergence dans %s n'est pas detectee" % cible)

    def test_variante_continuation_btc_ne_change_que_le_mode(self):
        # Sur le BTC, InpMode est une constante du code : la continuation passe
        # donc par un fichier a part. Ce test prouve que la bascule ne touche
        # QUE cette declaration -- sinon la passe comparerait deux choses.
        def charge(nom):
            with open(os.path.join(ROOT, "MQL5", "Experts", "Queu", nom), encoding="latin-1") as f:
                return f.read()
        src = charge("VModelBTC_Cont.mq5")
        btc, cont = self.fn["BTC"], ea_fonctions(src)
        self.assertEqual(sorted(set(cont) - set(btc)), [])
        self.assertEqual(sorted(set(btc) - set(cont)), [])
        # GVN seule : le prefixe memoire, pour ne pas ecrire dans celui du BTC.
        self.assertEqual(sorted(k for k in btc if btc[k] != cont[k]), ["GVN"])
        self.assertIn("const ENUM_VM_MODE InpMode        = VM_MODE_CONT;", src)
        self.assertNotIn("InpMode", ea_inputs(src))        # toujours pas reglable par .set
        # Et les journaux comme la memoire restent separes de ceux du BTC.
        a, b = ea_inputs(src), ea_inputs(charge("VModelBTC.mq5"))
        self.assertNotEqual(a["InpMagic"], b["InpMagic"])
        self.assertNotEqual(a["InpFilePrefix"], b["InpFilePrefix"])


    def test_variante_trail_nas100_est_le_meme_patch(self):
        # Le trailing a d abord ete mesure sur le BTC. Pour que la comparaison
        # NAS100 / BTC de la SORTIE ait un sens, il faut que ce soit le meme
        # code de sortie des deux cotes -- pas une reecriture qui se ressemble.
        def charge(nom):
            with open(os.path.join(ROOT, "MQL5", "Experts", "Queu", nom), encoding="latin-1") as f:
                return ea_fonctions(f.read())
        nas, nast = self.fn["NAS100"], charge("VModel22Trail.mq5")
        btct = charge("VModelBTC_Trail.mq5")
        self.assertEqual(sorted(set(nast) - set(nas)), ["TrailParCloture"])
        self.assertEqual(sorted(set(nas) - set(nast)), [])
        # GVN change pour que la variante n ecrive pas dans la memoire de la
        # version de production ; ManagePosition porte la greffe.
        self.assertEqual(sorted(k for k in nas if nas[k] != nast[k]),
                         ["GVN", "ManagePosition"])
        # Le coeur de la demonstration : la sortie est le MEME code sur les deux actifs.
        self.assertEqual(nast["TrailParCloture"], btct["TrailParCloture"])
        self.assertEqual(nast["ManagePosition"], btct["ManagePosition"])
        self.assertEqual(nas["TryEntry"], nast["TryEntry"])


    def test_variante_trail_ne_change_que_la_sortie(self):
        # VModelBTC_Trail est une variante assumee, pas un quatrieme frere :
        # elle remplace les objectifs par un stop suiveur. Ce test prouve que
        # la difference se limite a la sortie -- donc que la comparaison des
        # resultats avec VModelBTC mesure bien l'effet de la sortie seule.
        with open(EA_TRAIL, encoding="latin-1") as f:
            trail = ea_fonctions(f.read())
        btc = self.fn["BTC"]
        self.assertEqual(sorted(set(trail) - set(btc)), ["TrailParCloture"])
        self.assertEqual(sorted(set(btc) - set(trail)), [])
        differents = sorted(k for k in btc if btc[k] != trail[k])
        self.assertEqual(differents, ["ManagePosition"],
                         "la variante trailing touche autre chose que la sortie : %s" % differents)
        self.assertEqual(btc["TryEntry"], trail["TryEntry"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
