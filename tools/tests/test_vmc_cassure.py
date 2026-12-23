# -*- coding: utf-8 -*-
"""Tests du robot VmcCassure.mq5 (l'indicateur MTF LRC + VMC de l'utilisateur, sens inverse).
La logique du robot doit rester identique au banc tools/banc_vmc.py (jeu « 5/15/30 lrc200 », X1)."""
import math
import os
import random
import re
import sys
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, os.path.dirname(ICI))
import banc_vmc as bv  # noqa: E402

EA = os.path.join(RACINE, 'MQL5', 'Experts', 'Queu', 'VmcCassure.mq5')
SET = os.path.join(RACINE, 'MQL5', 'Presets', 'VmcCassure_BTCUSD_M30.set')


def entrees():
    s = open(EA, encoding='utf-8-sig').read()
    return {m.group(1): m.group(2).strip().strip('"') for m in re.finditer(r'^input\s+\w+\s+(Inp\w+)\s*=\s*([^;]+);', s, re.M)}


def etat_mql(r, L=200, mult=2.0, ch=9, avg=12, ma=3, os_=-60.0, warm=-45.0):
    """Portage ligne a ligne de Etat() du robot : r = bougies FERMEES (o, h, l, c), la plus recente en dernier."""
    n, i = len(r), len(r) - 1
    sx = sy = sxx = sxy = 0.0
    for k in range(L):
        y = r[i - L + 1 + k][3]; sx += k; sy += y; sxx += k * k; sxy += k * y
    den = L * sxx - sx * sx
    a = (L * sxy - sx * sy) / den; b = (sy - a * sx) / L; mid = a * (L - 1) + b; moy = sy / L
    sd = math.sqrt(sum((r[i - L + 1 + k][3] - moy) ** 2 for k in range(L)) / L)
    esa = de = wt1 = 0.0; w1 = []
    for k in range(n):
        src = (r[k][1] + r[k][2] + r[k][3]) / 3.0
        f = lambda p, v, m: v if k == 0 else p + 2.0 / (m + 1) * (v - p)
        esa = f(esa, src, ch); de = f(de, abs(src - esa), ch)
        ci = (src - esa) / (0.015 * de) if de > 0 else 0.0
        wt1 = f(wt1, ci, avg); w1.append(wt1)
    wt2 = sum(w1[i - k] for k in range(ma)) / ma
    return {'bot': r[i][3] <= mid - mult * sd, 'top': r[i][3] >= mid + mult * sd, 'wt2': wt2, 'dn': mid - mult * sd}


class TestVmcCassure(unittest.TestCase):
    def test_securite_et_format(self):
        brut = open(EA, 'rb').read()
        self.assertTrue(brut.startswith(b'\xef\xbb\xbf'))
        brut[3:].decode('ascii')
        e = entrees()
        self.assertEqual(e['InpTradeEnabled'], 'false')
        self.assertEqual(e['InpMagic'], '20261290')
        self.assertEqual(e['InpSens'], '-1')

    def test_magic_unique(self):
        n = 0
        for d, _, fs in os.walk(os.path.join(RACINE, 'MQL5', 'Experts')):
            for f in fs:
                if f.endswith('.mq5'):
                    n += len(re.findall(r'InpMagic\s*=\s*20261290\b', open(os.path.join(d, f), encoding='utf-8-sig', errors='ignore').read()))
        self.assertEqual(n, 1)

    def test_reglages_du_banc(self):
        e = entrees()
        cfg = [c for c in bv.SIGNAUX if c['nom'] == '5/15/30 lrc200'][0]
        self.assertEqual((int(e['InpTf1']), int(e['InpTf2']), int(e['InpTf3'])), cfg['tfs'])
        self.assertEqual(int(e['InpLrcLen']), cfg['lrc'])
        self.assertEqual(float(e['InpTpDollars']), 200.0)          # sortie X1 : TP 200 $
        self.assertEqual(float(e['InpOs']), bv.OS_)
        self.assertEqual(float(e['InpWarmOs']), bv.WARM_OS)

    def test_preset_complet(self):
        e = entrees()
        p = dict(l.split('=', 1) for l in open(SET).read().splitlines() if '=' in l and not l.startswith(';'))
        self.assertEqual(set(p), set(e))
        self.assertEqual(p['InpTradeEnabled'], 'false')

    def test_calcul_identique_au_banc(self):
        """Canal et WaveTrend du robot (fenetre de 600 bougies) = ceux du banc (serie complete)."""
        rnd = random.Random(3)
        B, px = [], 50000.0
        for t in range(1500):
            o = px; px += rnd.gauss(0, 60); h = max(o, px) + abs(rnd.gauss(0, 30)); l = min(o, px) - abs(rnd.gauss(0, 30))
            B.append((t * 60, o, h, l, px, 0.0))
        c = [b[4] for b in B]
        _, dn, up = bv.lrc(c, 200)
        wt2, _, _ = bv.wavetrend(B)
        for i in (900, 1100, 1499):
            fen = [(b[1], b[2], b[3], b[4]) for b in B[i - 599:i + 1]]
            e = etat_mql(fen)
            self.assertAlmostEqual(e['dn'], dn[i], places=4)
            self.assertEqual(e['bot'], c[i] <= dn[i])
            self.assertEqual(e['top'], c[i] >= up[i])
            self.assertLess(abs(e['wt2'] - wt2[i]), 0.01)

    def test_motifs(self):
        s = open(EA, encoding='utf-8-sig').read()
        for m in ('CopyRates(_Symbol, Tf(tfm), 1,', 'int sens = s * InpSens;', 'double ext = (sens > 0) ? basP : hautP;',
                  'tp = NormalizeDouble(entree + sens * InpTpDollars', 'if(cb != "" && cs != "") cb = "";', 'ObjectifAtteint()'):
            self.assertIn(m, s)


if __name__ == '__main__':
    unittest.main()
