# -*- coding: utf-8 -*-
"""Tests du banc des methodes (tools/banc_methodes.py)."""
import os
import sys
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(ICI)))
sys.path.insert(0, ICI)
import banc_methodes as bm  # noqa: E402
from test_banc_canal_btc import marche  # noqa: E402


class TestBanc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m1 = marche(60000, graine=11)

    def test_pas_de_regard_vers_le_futur(self):
        for c in bm.grille()[::7]:
            a = bm.simule(self.m1, c)
            b = bm.simule(self.m1[:45000], c)
            # trades FINIS avant la coupure : identiques (ceux qui la depassent ne peuvent pas finir)
            ka = [(x['t'], x['sens'], round(x['r'], 9)) for x in a if x['kf'] < 44000]
            kb = [(x['t'], x['sens'], round(x['r'], 9)) for x in b if x['kf'] < 44000]
            self.assertEqual(ka, kb, c)

    def test_une_position_a_la_fois(self):
        for c in bm.grille()[::5]:
            T = bm.simule(self.m1, c)
            for x, y in zip(T, T[1:]):
                self.assertGreater(y['k'], x['kf'])

    def test_hasard_ne_gagne_pas(self):
        # marche aleatoire avec spread : le reglage median perd, et battre le temoin est rare
        pf, t = [], []
        for c in bm.grille()[::3]:
            T = bm.simule(self.m1, c)
            m = bm.mesure(T, bm.temoin(self.m1, T, c, par=3))
            if m['trades'] >= 30:
                pf.append(m['pf']); t.append(m['ecart_t'])
        pf.sort()
        self.assertLess(pf[len(pf) // 2], 1.0)
        self.assertLessEqual(sum(x > 2 for x in t), 0.1 * len(t))

    def test_stop_limite_la_perte(self):
        c = {'fam': 'A_donchian', 'tf': 15, 'p': {'n': 20}, 'mode': 'suivre', 'sortie': 'E1'}
        for x in bm.simule(self.m1, c):
            self.assertGreaterEqual(x['r'], -1.6)          # stop 1 ATR (+ spread / ecart de minute)

    def test_contrer_inverse_le_sens(self):
        c = {'fam': 'B_ema', 'tf': 15, 'p': {'f': 20, 's': 50}, 'mode': 'suivre', 'sortie': 'E3'}
        a = bm.simule(self.m1, c)
        b = bm.simule(self.m1, dict(c, mode='contrer'))
        self.assertEqual(a[0]['t'], b[0]['t'])
        self.assertEqual(a[0]['sens'], -b[0]['sens'])

    def test_couts_baissent_le_resultat(self):
        c = {'fam': 'F_grosse', 'tf': 15, 'p': {'x': 2.0}, 'mode': 'suivre', 'sortie': 'E1'}
        a = bm.mesure(bm.simule(self.m1, c))
        b = bm.mesure(bm.simule(self.m1, c, gliss=5.0, spread_x=1.5))
        self.assertLess(b['total_r'], a['total_r'])


if __name__ == '__main__':
    unittest.main()
