# -*- coding: utf-8 -*-
"""Tests de CanalCassure.mq5 : memes reglages et meme regle que le banc (tools/banc_canal_btc.py, mode cassure)."""
import os
import re
import sys
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, os.path.join(RACINE, 'tools'))

import banc_canal_btc as bc  # noqa: E402

EA = os.path.join(RACINE, 'MQL5', 'Experts', 'Queu', 'CanalCassure.mq5')
# la cellule mesuree par le banc (famille 2, docs/BANC_CANAL_BTC.md)
CELLULE = {'mode': 'cassure', 'tf': 30, 'periode': 200, 'sl': 1.5, 'suivi': [1.0, 1.5], 'pente_max': 0.1}


def lire(p):
    with open(p, encoding='utf-8-sig') as f:
        return f.read()


def preset(nom):
    p = os.path.join(RACINE, 'MQL5', 'Presets', nom)
    return dict(l.split('=', 1) for l in lire(p).splitlines() if '=' in l and not l.startswith(';'))


class TestEA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = lire(EA)
        cls.inp = dict(re.findall(r'^input\s+\w+\s+(Inp\w+)\s*=\s*([^;]+);', cls.s, re.M))

    def test_securite(self):
        self.assertEqual(self.inp['InpTradeEnabled'], 'false')
        self.assertIn('MQL_TESTER) ? InpPrefixeTest', self.s)
        self.assertTrue(all(ord(ch) < 128 for ch in self.s))
        with open(EA, 'rb') as f:
            self.assertEqual(f.read(3), b'\xef\xbb\xbf')

    def test_reglages_du_banc(self):
        cfg = dict(bc.DEFAUT, **CELLULE)
        self.assertEqual(int(self.inp['InpCanalTF']), cfg['tf'])
        self.assertEqual(int(self.inp['InpCanalPeriode']), cfg['periode'])
        self.assertEqual(float(self.inp['InpCanalDev']), cfg['dev'])
        self.assertEqual(int(self.inp['InpAtrLen']), cfg['atr'])
        self.assertEqual(float(self.inp['InpSlAtr']), cfg['sl'])
        self.assertEqual([float(self.inp['InpSuiviDeclAtr']), float(self.inp['InpSuiviDistAtr'])], cfg['suivi'])
        self.assertEqual(float(self.inp['InpPenteMaxAtr']), cfg['pente_max'])
        self.assertIsNone(cfg['tp_r'])                     # pas de TP, comme l'EA
        self.assertEqual(cfg['marge'], 0.0)                # entree au contact de la ligne

    def test_cellule_dans_la_batterie(self):
        bases = [c for c in bc.GRILLE_CASSURE if c['tf'] == 30 and c['periode'] == 200
                 and c.get('suivi') == [1.0, 1.5] and c['sl'] == 1.5]
        self.assertEqual(len(bases), 1)
        self.assertIn(('pente max 0,1 ATR', {'pente_max': 0.1}), bc.VARIANTES_CASSURE)

    def test_regle(self):
        s = self.s
        self.assertIn('if(bid >= g_haut && InpAchats) sens = 1;', s)           # on SUIT la sortie
        self.assertIn('else if(bid <= g_bas && InpVentes) sens = -1;', s)
        self.assertIn('double sl = NormalizeDouble(entree - sens * InpSlAtr * g_atr, _Digits);', s)
        self.assertIn('g_trade.Buy(lot, _Symbol, 0.0, sl, 0.0, InpComment)', s)  # pas de TP
        self.assertIn('if(barre == 0 || barre <= g_barreSortie) return;', s)
        self.assertIn('if(t != 0) { SuiviReel(t, ask - bid); return; }', s)    # une position a la fois
        self.assertIn('double sd = MathSqrt(s2 / n);', s)                      # meme canal que la V2
        self.assertIn('CopyClose(_Symbol, tf, 0, n, c)', s)                    # bougie en cours incluse
        self.assertIn('g_pente = a;', s)
        self.assertIn('((sens > 0 && g_pente < -InpPenteMaxAtr * g_atr) || (sens < 0 && g_pente > InpPenteMaxAtr * g_atr))', s)

    def test_suivi_comme_le_banc(self):
        s = self.s
        self.assertIn('datetime m1 = iTime(_Symbol, PERIOD_M1, 1);', s)        # bougies M1 fermees
        self.assertIn('if(m1 == 0 || m1 <= g_sEntreeM1 || m1 == g_sDerM1) return(stop);', s)
        self.assertIn('else         g_sMeil = MathMin(g_sMeil, iLow(_Symbol, PERIOD_M1, 1) + ecart);', s)
        self.assertIn('if(sens > 0 ? nv > stop : nv < stop) return(nv);', s)   # ne recule jamais

    def test_objectif(self):
        s = self.s
        self.assertIn('if(eq < g_ref * (1.0 + InpObjectifPct / 100.0)) return(false);', s)
        self.assertIn('if(!InpTradeEnabled || InpObjectifPct <= 0.0', s)
        self.assertIn('if(g_arrete) return;', s)

    def test_numero_magique_unique(self):
        mag = self.inp['InpMagic']
        autres = []
        for d, _, fs in os.walk(os.path.join(RACINE, 'MQL5', 'Experts')):
            for f in fs:
                if f.endswith('.mq5') and f != 'CanalCassure.mq5':
                    if re.search(r'InpMagic\w*\s*=\s*%s\s*;' % mag, lire(os.path.join(d, f))):
                        autres.append(f)
        self.assertEqual(autres, [])

    def test_presets(self):
        m = preset('CanalCassure_BTCUSD_M30.set')
        r = preset('CanalCassure_BTCUSD_M30_retrait.set')
        for v in (m, r):
            self.assertEqual(set(v), set(self.inp))
            self.assertEqual(v['InpTradeEnabled'], 'false')
            self.assertEqual((v['InpCanalTF'], v['InpCanalPeriode'], v['InpPenteMaxAtr']), ('30', '200', '0.1'))
        self.assertEqual((m['InpRisquePct'], m['InpObjectifPct']), ('1.0', '0.0'))
        self.assertEqual((r['InpRisquePct'], r['InpObjectifPct']), ('5.0', '50.0'))


class TestBancCassure(unittest.TestCase):
    """Sur des prix synthetiques : le banc avec la cellule tourne, une position a la fois, achats en haut."""

    def test_banc(self):
        sys.path.insert(0, ICI)
        from test_banc_canal_btc import marche     # memes prix synthetiques que les tests du banc
        m1 = marche(15000)
        cfg = dict(bc.DEFAUT, **dict(CELLULE, tf=15, periode=60))
        T = bc.simule(m1, cfg)
        self.assertGreater(len(T), 5)
        for a, b in zip(T, T[1:]):
            self.assertGreaterEqual(b['t'], a['t'] + a['duree_min'] * 60)
        self.assertTrue(all(x['motif'] in ('SL', 'SUIVI') for x in T), set(x['motif'] for x in T))


if __name__ == '__main__':
    unittest.main()
