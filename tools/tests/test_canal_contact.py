# -*- coding: utf-8 -*-
"""Tests de CanalContact : simulateur (tools/canal_contact_sim.py) et EA (CanalContact.mq5)."""
import os
import random
import re
import sys
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, os.path.join(RACINE, 'tools'))

import canal_contact_sim as cc  # noqa: E402
import canal_excursions as ce  # noqa: E402

EA = os.path.join(RACINE, 'MQL5', 'Experts', 'Queu', 'CanalContact.mq5')


def lire(p):
    with open(p, encoding='utf-8-sig') as f:
        return f.read()


def m1_synthetique(n=40000, graine=3):
    """Marche aleatoire M1 avec des phases de tendance (heure serveur a partir du 1er janv. 2025)."""
    g = random.Random(graine)
    t0, p, tend, out = 1735689600, 90000.0, 0.0, []
    for j in range(n):
        if j % 1500 == 0:
            tend = g.choice((-1, 0, 0, 1)) * 3.0
        o = p
        c = o + tend + g.gauss(0, 35)
        out.append((t0 + 60 * j, o, max(o, c) + abs(g.gauss(0, 12)), min(o, c) - abs(g.gauss(0, 12)), c))
        p = c
    return out


class TestSimulateur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m1 = m1_synthetique()
        cls.T = cc.simule(cls.m1, 15, 1.0)

    def test_des_trades(self):
        self.assertGreater(len(self.T), 30)

    def test_une_position_a_la_fois(self):
        m15 = ce.agrege(self.m1, 15)
        fin = ce._Fin(self.m1)
        # chaque entree se fait dans une bougie M15 posterieure a la sortie precedente
        for a, b in zip(self.T, self.T[1:]):
            self.assertGreater(b['t'], a['t'])
            self.assertGreater(b['i'], a['i'])
        self.assertTrue(all(len(m15) > x['i'] for x in self.T))
        self.assertEqual(len(fin), len(self.m1))

    def test_tp_mediane_sl_atr(self):
        for x in self.T:
            self.assertGreater(x['tp_d'], ce.SPREAD)                # mediane au-dela de l'ecart
            self.assertIn(x['motif'], ('TP', 'SL', 'TEMPS'))
            if x['motif'] == 'SL':
                self.assertLessEqual(x['r'], -0.999)                 # perte pleine (ou glissement)
            if x['motif'] == 'TP':
                self.assertGreater(x['r'], 0)

    def test_moteur_identique(self):
        m15 = ce.agrege(self.m1, 15)
        T2 = ce.strategie(m15, 120, 'toucher', 1.0, 0, 1.0, True, fin=ce._Fin(self.m1), tf=15)
        self.assertEqual([(x['t'], x['sens'], round(x['r'], 9)) for x in self.T],
                         [(x['t'], x['sens'], round(x['r'], 9)) for x in T2])

    def test_pas_de_regard_vers_le_futur(self):
        coupe = self.m1[:30000]
        Tc = cc.simule(coupe, 15, 1.0)
        fin_coupe = coupe[-1][0] - 2 * 86400            # trades finis bien avant la coupure
        a = [(x['t'], x['sens'], round(x['r'], 9)) for x in self.T if x['t'] < fin_coupe - 86400]
        b = [(x['t'], x['sens'], round(x['r'], 9)) for x in Tc if x['t'] < fin_coupe - 86400]
        self.assertEqual(a, b)

    def test_filtre_rsi_h4(self):
        Tf = cc.simule(self.m1, 15, 1.0, rsi_h4=True)
        m15 = ce.agrege(self.m1, 15)
        f = cc.filtre_rsi_h4(m15)
        for x in Tf:
            self.assertTrue(f(x['i'], x['t'], x['sens'], 0, 0, 0, 0, 1))
        self.assertLessEqual(len(Tf), len(self.T) + 5)


class TestTailleRsi(unittest.TestCase):
    def test_paliers(self):
        f = cc.poids_rsi
        self.assertEqual([f(1, e) for e in (40, 55, 64.9, 65, 74.9, 75, 90)], [1, 1, 1, 2, 2, 3, 3])
        self.assertEqual([f(2, e) for e in (40, 55, 65, 75)], [3, 2, 1, 1])
        self.assertEqual([f(3, e) for e in (40, 74.9, 75)], [1, 1, 0])
        self.assertEqual(f(0, 90), 1)
        self.assertEqual(f(1, None), 1)

    def test_rsi_bougies_fermees(self):
        m1 = m1_synthetique(3000)
        a = cc.rsi_fermees(m1)
        b = cc.rsi_fermees(m1[:2000])
        self.assertEqual(a[:2000], b)                       # aucune bougie future
        self.assertIsNone(a[14])
        self.assertIsNotNone(a[15])

    def test_mode3_retire_les_ventes_a_rsi_fort(self):
        m1 = m1_synthetique()
        T = cc.simule(m1, 15, 1.0, rsi_mode=3)
        self.assertTrue(all(x['rsi'] is None or x['rsi'] < 75 for x in T))
        T1 = cc.simule(m1, 15, 1.0, rsi_mode=1)
        T0 = cc.simule(m1, 15, 1.0)
        self.assertEqual([x['t'] for x in T1], [x['t'] for x in T0])   # meme trades, tailles differentes
        r0, r1 = cc.resume(T0), cc.resume(T1)
        self.assertAlmostEqual(r1['total_r'], sum(x['r'] * cc.poids_rsi(1, x['rsi']) for x in T0), 6)
        self.assertNotEqual(r0['total_r'], r1['total_r'])


class TestEA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = lire(EA)
        cls.inp = dict(re.findall(r'^input\s+\w+\s+(Inp\w+)\s*=\s*([^;]+);', cls.s, re.M))

    def test_securite(self):
        self.assertEqual(self.inp['InpTradeEnabled'], 'false')
        self.assertEqual(self.inp['InpRsiH4Filtre'], 'false')
        self.assertEqual(self.inp['InpRsiTfMode'], '0')
        self.assertIn('MQL_TESTER) ? InpPrefixeTest', self.s)
        self.assertTrue(all(ord(ch) < 128 for ch in self.s))
        with open(EA, 'rb') as f:
            self.assertEqual(f.read(3), b'\xef\xbb\xbf')

    def test_reglages_du_simulateur(self):
        self.assertEqual(int(self.inp['InpCanalPeriode']), cc.PERIODE)
        self.assertEqual(float(self.inp['InpCanalDev']), 2.0)
        self.assertEqual(int(self.inp['InpAtrLen']), 14)
        self.assertEqual(float(self.inp['InpSlAtr']), 1.0)
        self.assertEqual(int(self.inp['InpCanalTF']), 15)

    def test_regle(self):
        s = self.s
        self.assertIn('if(bid >= g_haut && InpVentes) sens = -1;', s)
        self.assertIn('else if(bid <= g_bas && InpAchats) sens = 1;', s)
        self.assertIn('double tp = NormalizeDouble(g_med, _Digits);', s)
        self.assertIn('double sl = NormalizeDouble(entree - sens * InpSlAtr * g_atr, _Digits);', s)
        self.assertIn('if(tpDist <= ecart) return;', s)
        self.assertIn('if(barre == 0 || barre <= g_barreSortie) return;', s)
        self.assertIn('if(ouverte) return;', s)                        # une position a la fois
        self.assertIn('double sd = MathSqrt(s2 / n);', s)              # meme canal que la V2
        self.assertIn('CopyClose(_Symbol, tf, 0, n, c)', s)            # bougie en cours incluse
        self.assertIn('if(bid <= g_vSl) FinVirtuelle("SL", bid); else if(bid >= g_vTp)', s)   # SL avant TP

    def test_rsi_tf(self):
        s = self.s
        self.assertEqual([float(self.inp['InpRsiTfSeuil%d' % k]) for k in (1, 2, 3)], list(cc.SEUILS))
        self.assertIn('CopyRates(_Symbol, Tf(InpCanalTF), 1, 1000, r)', s)       # bougies fermees
        self.assertIn('double e = (sens < 0) ? g_rsiTf : 100.0 - g_rsiTf;', s)
        self.assertIn('int t1[4] = {1, 1, 2, 3};', s)
        self.assertIn('int t2[4] = {3, 2, 1, 1};', s)
        self.assertIn('InpRisquePct * poids / 100.0', s)

    def test_numero_magique_unique(self):
        mag = self.inp['InpMagic']
        autres = []
        for d, _, fs in os.walk(os.path.join(RACINE, 'MQL5', 'Experts')):
            for f in fs:
                if f.endswith('.mq5') and f != 'CanalContact.mq5':
                    if re.search(r'InpMagic\w*\s*=\s*%s\s*;' % mag, lire(os.path.join(d, f))):
                        autres.append(f)
        self.assertEqual(autres, [])

    def test_presets(self):
        for nom, tf in (('M15', '15'), ('H1', '60')):
            p = os.path.join(RACINE, 'MQL5', 'Presets', 'CanalContact_BTCUSD_%s.set' % nom)
            v = dict(l.split('=', 1) for l in lire(p).splitlines() if '=' in l and not l.startswith(';'))
            self.assertEqual(set(v), set(self.inp))
            self.assertEqual(v['InpCanalTF'], tf)
            self.assertEqual(v['InpTradeEnabled'], 'false')


if __name__ == '__main__':
    unittest.main()
