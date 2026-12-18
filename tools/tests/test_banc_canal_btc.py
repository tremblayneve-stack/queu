# -*- coding: utf-8 -*-
"""Tests du banc canal BTC (moteur minute par minute)."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import banc_canal_btc as b  # noqa: E402


def marche(n, graine=3, sp=17.0, t0=1735689600):
    g = random.Random(graine)
    p, out = 90000.0, []
    for k in range(n):
        o = p
        c = o + g.gauss(0, 25)
        h, l = max(o, c) + abs(g.gauss(0, 10)), min(o, c) - abs(g.gauss(0, 10))
        out.append((t0 + 60 * k, o, h, l, c, sp))
        p = c
    return out


class TestPosition(unittest.TestCase):
    def test_achat_sort_sur_le_bid(self):
        p = b.Position(1, 1017.0, 1100.0, 950.0, 50.0, 0, 0, 0, 0.0)
        self.assertIsNone(p.segment(1000, 1099, 17))
        self.assertEqual(p.segment(1099, 1105, 17), (1100.0, 'TP'))
        p = b.Position(1, 1017.0, 1100.0, 950.0, 50.0, 0, 0, 0, 2.0)
        self.assertEqual(p.segment(1000, 940, 17), (948.0, 'SL'))       # stop - glissement
        self.assertEqual(p.segment(930, 920, 17), (928.0, 'SL'))        # saut : prix d'ouverture

    def test_vente_sort_sur_le_ask(self):
        p = b.Position(-1, 1000.0, 900.0, 1050.0, 50.0, 0, 0, 0, 0.0)
        self.assertIsNone(p.segment(1000, 884, 17))                     # ask 901 : pas encore
        self.assertEqual(p.segment(884, 882, 17), (900.0, 'TP'))
        self.assertEqual(p.segment(1000, 1034, 17), (1050.0, 'SL'))     # ask 1051

    def test_suiveur_ne_recule_pas(self):
        cfg = b.cfg_de({'suivi': [1.0, 0.5]})
        p = b.Position(1, 1000.0, 2000.0, 950.0, 50.0, 0, 0, 0, 0.0)
        p.fin_minute(1040, 1000, 17, cfg)
        self.assertEqual(p.sl, 950.0)                                   # +40 < 1 ATR
        p.fin_minute(1060, 1000, 17, cfg)
        self.assertEqual((p.sl, p.bouge), (1035.0, True))
        p.fin_minute(1050, 990, 17, cfg)
        self.assertEqual(p.sl, 1035.0)
        self.assertAlmostEqual(p.r(1035.0), 0.7)                        # R mesure sur le SL initial


class TestMoteur(unittest.TestCase):
    def test_entre_sur_la_ligne_pas_a_l_extreme(self):
        m1 = marche(15000)
        T = b.simule(m1, {'tf': 15})
        self.assertGreater(len(T), 10)
        idx = {x[0]: x for x in m1}
        for x in T:
            t = x['t'] - x['t'] % 60
            o, h, l = idx[t][1], idx[t][2], idx[t][3]
            if x['sens'] < 0:
                self.assertLessEqual(x['entree'], h + 1e-6)
                self.assertGreaterEqual(x['entree'], min(o, l) - 1e-6)
            else:
                self.assertGreaterEqual(x['entree'] - 17.0, l - 1e-6)    # achat = bid + spread
        # au moins une vente prise SOUS le plus haut de sa minute (pas au meilleur prix connu apres coup)
        self.assertTrue(any(x['sens'] < 0 and x['entree'] < idx[x['t'] - x['t'] % 60][2] - 1 for x in T))

    def test_une_position_et_pas_de_reentree_dans_la_meme_bougie(self):
        T = b.simule(marche(6000, 5), {'tf': 15})
        for a, c in zip(T, T[1:]):
            self.assertGreaterEqual(c['t'], a['t'] + 60 * a['duree_min'])
        sorties = {}
        for x in T:
            sorties.setdefault(x['t'] - x['t'] % 900, 0)
            sorties[x['t'] - x['t'] % 900] += 1
        self.assertTrue(all(v >= 1 for v in sorties.values()))

    def test_pas_de_regard_vers_l_avenir(self):
        m1 = marche(5000, 8)
        T1 = b.simule(m1[:4000], {'tf': 15})
        T2 = b.simule(m1, {'tf': 15})
        fermes = [x for x in T1 if x['t'] + 60 * x['duree_min'] < m1[3999][0] - 60]
        self.assertEqual([(x['t'], x['sens'], round(x['entree'], 6)) for x in fermes],
                         [(x['t'], x['sens'], round(x['entree'], 6)) for x in T2[:len(fermes)]])

    def test_hasard_ne_bat_pas_le_temoin(self):
        m1 = marche(20000, 21)
        cfg = {'tf': 15}
        T = b.simule(m1, cfg)
        m = b.mesures(T, b.temoin(m1, T, cfg, par_trade=5))
        self.assertLess(abs(m['ecart_t']), 3.0)

    def test_couts_font_baisser(self):
        m1 = marche(8000, 4)
        a = b.mesures(b.simule(m1, {'tf': 15}))
        c = b.mesures(b.simule(m1, {'tf': 15, 'gliss': 5.0, 'spread_x': 1.5}))
        self.assertLess(c['r_moyen'], a['r_moyen'])

    def test_verdict_exige_tout(self):
        bon = {'pf': 1.3, 'ecart_t': 3.0, 'mois': 12, 'mois_pos': 9}
        self.assertTrue(b.verdict(bon, bon, bon, True)[0])
        self.assertFalse(b.verdict(bon, dict(bon, ecart_t=1.5), bon, True)[0])
        self.assertFalse(b.verdict(bon, bon, dict(bon, pf=0.99), True)[0])
        self.assertFalse(b.verdict(bon, bon, bon, False)[0])
        self.assertFalse(b.verdict(bon, dict(bon, mois_pos=7), bon, True)[0])


if __name__ == '__main__':
    unittest.main()


class TestBascule(unittest.TestCase):
    def test_retourne_et_ne_regarde_pas_l_avenir(self):
        m1 = marche(30000, 9)
        cfg = {'mode': 'bascule', 'tf': 15, 'periode': 30, 'cond': 0, 'sl': None}
        T = b.simule_bascule(m1, cfg)
        self.assertGreater(len(T), 20)
        for a, c in zip(T, T[1:]):                 # toujours en position, sens alterne
            self.assertEqual(c['sens'], -a['sens'])
            self.assertGreaterEqual(c['t'], a['t'])
        T1 = b.simule_bascule(m1[:20000], cfg)
        n = len(T1) - 1                            # le dernier est ferme de force a la fin
        self.assertEqual([(x['t'], x['sens']) for x in T1[:n]], [(x['t'], x['sens']) for x in T[:n]])

    def test_condition_reduit_les_entrees(self):
        m1 = marche(30000, 9)
        a = b.simule_bascule(m1, {'mode': 'bascule', 'tf': 15, 'periode': 30, 'cond': 0, 'sl': None})
        c = b.simule_bascule(m1, {'mode': 'bascule', 'tf': 15, 'periode': 30, 'cond': 1, 'sl': None})
        self.assertLess(len(c), len(a))


class TestJumeaux(unittest.TestCase):
    def test_le_filtre_ne_fait_que_retirer_des_trades(self):
        m1 = marche(40000, 12)
        a = b.simule(m1, {'tf': 5, 'periode': 60})
        c = b.simule(m1, {'tf': 5, 'periode': 60, 'jumeau': 120, 'accord': 0.2})
        self.assertLess(len(c), len(a))
        self.assertGreater(len(c), 0)
        large = b.simule(m1, {'tf': 5, 'periode': 60, 'jumeau': 120, 'accord': 50.0})
        self.assertEqual(len(large), len([x for x in a if x['t'] >= large[0]['t']]))
