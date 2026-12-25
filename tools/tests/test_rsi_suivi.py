# -*- coding: utf-8 -*-
"""Tests de RSI suivi H4 : simulateur = code du test pre-enregistre, EA = simulateur."""
import os
import random
import re
import sys
import unittest
from datetime import datetime, timezone

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, os.path.join(RACINE, 'tools'))

import rsi_suivi_sim as rs  # noqa: E402

EA = os.path.join(RACINE, 'MQL5', 'Experts', 'Queu', 'RsiSuiviH4.mq5')
V2G = os.path.join(RACINE, 'MQL5', 'Experts', 'Crib', 'CANAL_SCALP_GRID_V2G.mq5')


def lire(p):
    with open(p, encoding='utf-8-sig') as f:
        return f.read()


def m5_synthetique(n=60000, graine=1, derive=0.0):
    """Marche aleatoire M5 avec des phases de tendance (pour avoir des RSI extremes)."""
    g = random.Random(graine)
    t0 = int(datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp())
    m5 = {'t': [], 'o': [], 'h': [], 'l': [], 'c': [], 'sp': []}
    p, tend = 50000.0, 0.0
    for j in range(n):
        if j % 600 == 0:
            tend = g.choice((-1, 0, 0, 1)) * 8.0
        o = p
        c = o + tend + derive + g.gauss(0, 40)
        m5['t'].append(t0 + 300 * j)
        m5['o'].append(o); m5['c'].append(c)
        m5['h'].append(max(o, c) + abs(g.gauss(0, 15)))
        m5['l'].append(min(o, c) - abs(g.gauss(0, 15)))
        m5['sp'].append(1500.0)
        p = c
    return m5


class TestParite(unittest.TestCase):
    """Le simulateur rend EXACTEMENT les trades du code qui a passe le test (section 23)."""

    def test_meme_trades_que_la_recherche(self):
        try:
            import numpy as np
            import banc_signaux as bs
            import banc_tf_sorties as bt
            import recherche_btc_2023 as rb
        except ImportError as e:  # pragma: no cover
            self.skipTest('code de recherche indisponible : %s' % e)
        m5 = m5_synthetique()
        m5n = {'t': [datetime.fromtimestamp(t, timezone.utc) for t in m5['t']],
               **{k: np.array(m5[k]) for k in ('o', 'h', 'l', 'c', 'sp')}}
        agg = bt.agrege(m5n, 48)
        atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
        hz = bt.horizons(agg, len(m5n['c']))
        k = [i for i, x in enumerate(bt.SORTIES) if x['nom'] == 'sans TP / 24b'][0]
        sig = bs.signaux(agg, atr)['RSI 14 en suivi']
        ref = rb.joue_avec_sortie(agg, m5n, atr, sig, hz, k, bt.SORTIES[k])

        mine = rs.simule(m5)
        debut_ref = int(agg['t'][30].timestamp()) + rs.PAS_H4      # la recherche commence a i = 30
        # la recherche s arrete une bougie plus tot (i < n - 25) : meme plage
        fin_ref = int(ref[-1][0].timestamp()) + rs.PAS_H4
        mine = [x for x in mine if debut_ref <= x['t'] <= fin_ref]
        self.assertGreater(len(ref), 100)
        self.assertEqual(len(mine), len(ref))
        for a, b in zip(mine, ref):
            self.assertEqual(a['t'] - rs.PAS_H4, int(b[0].timestamp()))
            self.assertEqual(a['sens'], b[2])
            self.assertAlmostEqual(a['r'], b[3], places=9)


class TestRegle(unittest.TestCase):
    def test_pas_de_regard_vers_le_futur(self):
        m5 = m5_synthetique(n=40000, graine=3)
        court = {k: v[:30000] for k, v in m5.items()}
        a = rs.simule(court)                     # le simulateur attend la fin de l horizon
        b = [x for x in rs.simule(m5) if x['t'] <= a[-1]['t']]
        cle = lambda L: [(x['t'], x['sens'], round(x['r'], 9), x['motif']) for x in L]
        self.assertEqual(cle(a), cle(b))         # des bougies futures ne changent aucun trade passe

    def test_stop_borne_et_sens(self):
        for x in rs.simule(m5_synthetique(graine=5)):
            self.assertGreaterEqual(x['dist'], rs.SL_MIN * x['atr'] - 1e-9)
            self.assertLessEqual(x['dist'], rs.SL_MAX * x['atr'] + 1e-9)
            self.assertEqual(x['sens'], 1 if x['rsi'] > 70 else -1)
            self.assertGreaterEqual(x['r'], -1.0 - 1e-9)       # un stop ne perd jamais plus de 1 R
            self.assertLessEqual(x['t_sortie'] - x['t'], (rs.BARRES * 4 + 1) * 3600)

    def test_rsi_connu(self):
        c = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08, 45.89, 46.03,
             45.61, 46.28, 46.28]
        self.assertAlmostEqual(rs.rsi_wilder(c)[14], 70.46, places=1)   # exemple classique de Wilder


class TestEA(unittest.TestCase):
    def setUp(self):
        self.s = lire(EA)
        self.inp = dict(re.findall(r'^\s*input\s+(?!group)\w+\s+(\w+)\s*=\s*([^;]+?)\s*;', self.s, re.M))

    def test_memes_valeurs_que_le_simulateur(self):
        i = self.inp
        self.assertEqual(int(i['InpRsiLen']), rs.RSI_N)
        self.assertEqual(int(i['InpAtrLen']), rs.ATR_N)
        self.assertEqual(float(i['InpRsiHaut']), rs.HAUT)
        self.assertEqual(float(i['InpRsiBas']), rs.BAS)
        self.assertEqual(float(i['InpSlBufferAtr']), rs.SL_BUFFER)
        self.assertEqual(float(i['InpSlMinAtr']), rs.SL_MIN)
        self.assertEqual(float(i['InpSlMaxAtr']), rs.SL_MAX)
        self.assertEqual(int(i['InpBarresMax']), rs.BARRES)
        self.assertEqual(i['InpMaxPositions'], '0')          # chevauchement libre, comme le test

    def test_securites(self):
        self.assertEqual(self.inp['InpTradeEnabled'], 'false')
        self.assertIn('#define TF_TRAVAIL PERIOD_H4', self.s)
        self.assertIn('MQL_TESTER) ? InpPrefixeTest', self.s)
        self.assertIn('ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, entree, stop', self.s)
        self.assertNotIn('iATR(', self.s)                    # ATR de Wilder calcule a la main
        self.assertNotIn('iRSI(', self.s)
        self.assertTrue(all(ord(ch) < 128 for ch in self.s))
        with open(EA, 'rb') as f:
            self.assertEqual(f.read(3), b'\xef\xbb\xbf')

    def test_sortie_apres_24_bougies(self):
        self.assertIn('iBarShift(_Symbol, TF_TRAVAIL, ouv, false)', self.s)
        self.assertIn('if(age < InpBarresMax) continue;', self.s)
        self.assertIn('CopyRates(_Symbol, TF_TRAVAIL, 1, InpHistBarres, r)', self.s)   # bougies fermees

    def test_numero_magique_unique(self):
        mag = self.inp['InpMagic']
        autres = []
        for d, _, fs in os.walk(os.path.join(RACINE, 'MQL5', 'Experts')):
            for f in fs:
                if f.endswith('.mq5') and f != 'RsiSuiviH4.mq5':
                    if re.search(r'InpMagic\w*\s*=\s*%s\s*;' % mag, lire(os.path.join(d, f))):
                        autres.append(f)
        self.assertEqual(autres, [])


class TestFiltreV2G(unittest.TestCase):
    def test_filtre_rsi_h4(self):
        s = lire(V2G)
        self.assertIn('input bool   InpRsiH4Filtre    = false;', s)
        self.assertIn('MajRsiH4();', s)
        self.assertIn('if(InpRsiH4Filtre && ((!achat && g_rsiH4Sens > 0) || (achat && g_rsiH4Sens < 0)))', s)
        # meme lissage de Wilder que l EA
        self.assertIn('mg = (mg * 13.0 + (d > 0 ? d : 0.0)) / 14.0;', s)
        self.assertIn('CopyClose(_Symbol, PERIOD_H4, 1, 1000, c)', s)


if __name__ == '__main__':
    unittest.main()


class TestBinance(unittest.TestCase):
    def test_heure_serveur(self):
        import binance_m5 as b
        u = lambda *a: datetime(*a, tzinfo=timezone.utc)
        self.assertEqual(b.decalage_serveur(u(2026, 1, 15)), 2)                 # hiver : UTC+2
        self.assertEqual(b.decalage_serveur(u(2026, 7, 15)), 3)                 # ete US : UTC+3
        self.assertEqual(b.decalage_serveur(u(2026, 3, 8, 6, 59)), 2)           # bascule du 8 mars 2026
        self.assertEqual(b.decalage_serveur(u(2026, 3, 8, 7, 0)), 3)
        self.assertEqual(b.decalage_serveur(u(2026, 11, 1, 5, 59)), 3)          # retour du 1er novembre 2026
        self.assertEqual(b.decalage_serveur(u(2026, 11, 1, 6, 0)), 2)


class TestCanalSim(unittest.TestCase):
    """Le canal incremental du simulateur de grille = le calcul direct de l EA."""

    def test_canal_incremental(self):
        import math
        import csg_sim as cs
        g = random.Random(1)
        ys = [60000 + g.gauss(0, 50) * i ** 0.5 for i in range(12000)]
        c = cs.Canal(120, 2.0)
        for i, y in enumerate(ys[:-1]):
            c.ferme(y)
            if c.pret() and i > 200 and i % 97 == 0:
                p, n = ys[i + 1], 120
                w = ys[i - 118:i + 1] + [p]
                sx, sy = sum(range(n)), sum(w)
                sxx, sxy = sum(k * k for k in range(n)), sum(k * v for k, v in enumerate(w))
                a = (n * sxy - sx * sy) / (n * sxx - sx * sx)
                b = (sy - a * sx) / n
                sd = math.sqrt(sum((v - (a * k + b)) ** 2 for k, v in enumerate(w)) / n)
                bas, med, haut, s = c.lignes(p)
                self.assertAlmostEqual(med, a * (n - 1) + b, places=5)
                self.assertAlmostEqual(s, sd, places=5)

    def test_lots(self):
        import csg_sim as cs
        cfg = dict(cs.DEFAUT)
        self.assertEqual([cs.lot_cran(cfg, k) for k in range(6)], [0.01, 0.06, 0.27, 1.08, 4.05, 14.58])


class TestCanalExcursions(unittest.TestCase):
    """Sortie en 2 TP de tools/canal_excursions.py (version simple 1 position)."""

    def setUp(self):
        import canal_excursions as ce
        self.ce = ce
        # achat a 1017 (bid 1000 + spread 17), TP1 1100, TP2 1200, SL 950
        self.m1 = [(0, 1000, 1000, 1000, 1000), (60, 1000, 1110, 1000, 1100),
                   (120, 1100, 1100, 1010, 1010), (180, 1010, 1010, 940, 950)]

    def test_spread_une_seule_fois(self):
        g, m, _ = self.ce.denoue(self.m1, 0, 1, 1017, 1100, 950)
        self.assertEqual((g, m), (83, 'TP'))

    def test_100_pct_identique(self):
        a = self.ce.denoue(self.m1, 0, 1, 1017, 1100, 950)
        b = self.ce.denoue2(self.m1, 0, 1, 1017, 1100, 1200, 950, 1.0, True)
        self.assertEqual(a, b)

    def test_sl_remonte_a_l_entree(self):
        g, m, j = self.ce.denoue2(self.m1, 0, 1, 1017, 1100, 1200, 950, 0.5, True)
        self.assertEqual((round(g, 6), m, j), (41.5, 'BE', 2))     # 50 % x 83 + 50 % x 0

    def test_sl_fixe(self):
        g, m, j = self.ce.denoue2(self.m1, 0, 1, 1017, 1100, 1200, 950, 0.5, False)
        self.assertEqual((round(g, 6), m, j), (8.0, 'TP1+SL', 3))  # 50 % x 83 + 50 % x (-67)

    def test_vente_tp2(self):
        m1 = [(0, 1000, 1000, 1000, 1000), (60, 1000, 1000, 880, 890), (120, 890, 890, 780, 790)]
        # vente au bid 1000 : sortie quand le ask (bas + 17) atteint le TP
        g, m, _ = self.ce.denoue2(m1, 0, -1, 1000, 900, 800, 1050, 0.3, True)
        self.assertEqual((round(g, 6), m), (round(0.3 * 100 + 0.7 * 200, 6), 'TP2'))
