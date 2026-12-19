#!/usr/bin/env python3
"""
Tests de FVG Liquidity Engine : source MQL5, preset et analyseur.

    python3 -m pytest tools/tests/test_fvgle.py -q

Garantit :
  - structure MQL5 correcte, ASCII seulement, trading reel desactive par defaut ;
  - magic unique parmi tous les EA du depot ;
  - preset = valeurs par defaut de l'EA, cle par cle ;
  - les colonnes ecrites par l'EA sont celles que l'analyseur lit ;
  - l'analyseur ne voit PAS d'avantage quand il n'y en a pas (controle negatif),
    en voit un quand il existe (controle positif), et repere un critere utile.
"""

import os
import random
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

import check_mql5_syntax as chk    # noqa: E402
import fvgle_analyze as fa         # noqa: E402

EA = os.path.join(ROOT, "MQL5", "Experts", "Queu", "FvgLiquidityEngine.mq5")
PRESET = os.path.join(ROOT, "MQL5", "Presets", "FvgLiquidityEngine_NAS100_M5.set")
ENUMS = {"PERIOD_H1": "16385", "PERIOD_M15": "15", "PERIOD_M5": "5", "LE_CONSERVATIVE": "0",
         "LE_ENTRY_MARKET": "0", "LE_STOP_WIDEST": "2", "LE_TIME_NY_ALIGNED": "0"}


def src():
    with open(EA, encoding="latin-1") as f:
        return f.read()


def inputs(s):
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"^input\s+\w+\s+(Inp\w+)\s*=\s*([^;]+);", s, re.M)}


def header(s, name):
    m = re.search(r"string\s+%s\(\)\s*\{(.*?)\n  \}" % name, s, re.S)
    return "".join(re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))).split(";")


class TestSource(unittest.TestCase):
    def test_structure(self):
        _, errs = chk.check(EA)
        self.assertEqual(errs, [], errs)

    def test_ascii_only(self):
        with open(EA, "rb") as f:
            data = f.read()
        self.assertTrue(all(b < 128 for b in data), "caractere non ASCII (accents interdits)")

    def test_signals_only_by_default(self):
        self.assertEqual(inputs(src())["InpTradeEnabled"], "false")

    def test_no_placeholder_left(self):
        self.assertNotIn("@@PART", src())

    def test_handlers_present(self):
        s = src()
        for fn in ("int OnInit()", "void OnTick()", "void OnDeinit(const int reason)"):
            self.assertIn(fn, s)

    def test_magic_unique(self):
        mine = inputs(src())["InpMagic"]
        d = os.path.join(ROOT, "MQL5", "Experts")
        for base, _, files in os.walk(d):
            for fn in files:
                if fn.endswith(".mq5") and fn != os.path.basename(EA):
                    with open(os.path.join(base, fn), encoding="latin-1") as f:
                        other = inputs(f.read()).get("InpMagic")
                    self.assertNotEqual(other, mine, "magic deja utilise par " + fn)

    def test_preset_matches_defaults(self):
        inp = inputs(src())
        seen = set()
        with open(PRESET) as f:
            for ln in f:
                ln = ln.strip()
                if not ln or ln.startswith(";"):
                    continue
                k, v = ln.split("=", 1)
                self.assertIn(k, inp, "parametre du preset absent de l'EA : " + k)
                exp = ENUMS.get(inp[k], inp[k].strip('"'))
                self.assertEqual(v, exp, k)
                seen.add(k)
        self.assertEqual(seen, set(inp), "preset incomplet")
        self.assertIn("InpTradeEnabled=false", open(PRESET).read())

    def test_shadow_columns_read_by_analyzer(self):
        cols = header(src(), "ShHeader")
        for c in ("touch_ny", "sens", "code", "raison", "r_pts", "spread_pts", "score", "confluences", "criteres",
                  "resultat", "r_final"):
            self.assertIn(c, cols)
        tr = header(src(), "TrHeader")
        for c in ("ouverture_ny", "profit_r", "sortie", "mfe_r"):
            self.assertIn(c, tr)

    def test_same_stop_rule_for_all_shadows(self):
        s = src()
        self.assertEqual(len(re.findall(r'AddShadow\([^;]*ShadowR\(', s)), 3)   # TOUCH, OK, HASARD

    def test_standard_fvg_definition(self):
        s = src()
        self.assertIn("if(c3.low > c1.high)", s)
        self.assertIn("else if(c3.high < c1.low)", s)


# ==========================================================================
# Analyseur : mondes synthetiques
# ==========================================================================
HEAD = ("touch_ny;sens;code;raison;entree;r_pts;r_brut_pts;spread_pts;score;confluences;criteres;resultat;"
        "bougies_resultat;r_final;mfe_r;mae_r;version;params")


def outcome(rng, p_win, rr=2.0):
    return ("TP", rr) if rng.random() < p_win else ("SL", -1.0)


def world(seed, days=160, edge=0.0, c2_edge=0.0):
    """HASARD et TOUCH tires de la meme loi ; 'edge' ajoute de la probabilite de gain aux TOUCH,
    'c2_edge' seulement aux TOUCH qui ont le critere C2."""
    rng = random.Random(seed)
    rows = []
    base = 1 / 3.0
    for d in range(days):
        day = "2025.%02d.%02d" % (1 + d // 28 % 12, 1 + d % 28)
        for h in ("03", "09", "10", "11", "14"):
            hb = 0.05 if h == "10" else 0.0                    # heure favorable pour tout le monde
            for _ in range(2):
                for code in ("HASARD", "TOUCH"):
                    sens = rng.choice(("ACHAT", "VENTE"))
                    flags = "".join(c for c in ("C1", "C2", "C3", "C4", "C5") if rng.random() < 0.5)
                    p = base + hb
                    if code == "TOUCH":
                        p += edge + (c2_edge if "C2" in flags else 0.0)
                    res, r = outcome(rng, p)
                    conf = len(flags) // 2
                    score = 30 + 10 * conf + rng.random() * 10
                    if code == "HASARD":
                        flags, conf, score = "", -1, -1
                    rows.append(";".join(str(x) for x in (
                        "%s %s:15" % (day, h), sens, code, "FVG frais" if code == "TOUCH" else "reference", "100", "10",
                        "10", "0.5", "%.0f" % score, conf, flags, res, 5, r, 1, -0.5, "FVGLE-1.00", "x")))
    return rows


def run(rows, *extra):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "sh.csv")
        with open(p, "w") as f:
            f.write(HEAD + "\n" + "\n".join(rows) + "\n")
        out = os.path.join(d, "r.md")
        import io
        import contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            fa.main(["--shadow", p, "--boot", "400", "--out", out] + list(extra))
        return open(out).read()


def touch_verdict(txt):
    for ln in txt.splitlines():
        if ln.startswith("| TOUCH : tout contact"):
            return ln.split("|")[-2].strip()
    return None


class TestAnalyzer(unittest.TestCase):
    def test_no_edge_on_random(self):
        bad = sum(1 for s in range(4) if touch_verdict(run(world(s))) == "MEILLEUR que le hasard")
        self.assertLessEqual(bad, 1)

    def test_edge_detected(self):
        self.assertEqual(touch_verdict(run(world(1, edge=0.12))), "MEILLEUR que le hasard")

    def test_useful_criterion_found(self):
        txt = run(world(2, days=220, c2_edge=0.2))
        c2 = [ln for ln in txt.splitlines() if ln.startswith("| C2 ")][0]
        self.assertTrue(c2.rstrip(" |").endswith("UTILE"), c2)
        c3 = [ln for ln in txt.splitlines() if ln.startswith("| C3 ")][0]
        self.assertNotIn("UTILE", c3)

    def test_split_section(self):
        txt = run(world(3, days=60), "--split-date", "2025.02.01")
        self.assertIn("TOUCH, confirmation", txt)
        self.assertIn("TOUCH, selection", txt)


if __name__ == "__main__":
    unittest.main()
