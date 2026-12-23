# -*- coding: utf-8 -*-
"""Tests des modeles demo Elan.mq5 et ReplisNAS.mq5 : memes reglages et memes signaux que le banc
(tools/banc_methodes.py pour le BTC, tools/banc_nas.py pour le NAS)."""
import glob
import os
import random
import re
import sys
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
sys.path.insert(0, os.path.join(RACINE, 'tools'))

import banc_methodes as bm  # noqa: E402
import banc_nas as bn  # noqa: E402

QUEU = os.path.join(RACINE, 'MQL5', 'Experts', 'Queu')
ELAN = os.path.join(QUEU, 'Elan.mq5')
REPLIS = os.path.join(QUEU, 'ReplisNAS.mq5')

# les cellules mesurees (docs/MODELES_DEMO.md)
CELL_BTC = {'fam': 'F_grosse', 'tf': 15, 'p': {'x': 3.0}, 'mode': 'suivre', 'sortie': 'E3'}
CELL_NAS = {'fam': 'E_exces', 'tf': 60, 'p': {'k': 3, 'z': 2.5}, 'mode': 'suivre', 'sortie': 'E1'}
CELL_REPLIS = {'fam': 'N_rsi2', 'tf': 60, 'p': {'bas': 5}, 'mode': 'suivre', 'sortie': 'E3'}   # achats seulement


def lire(p):
    with open(p, encoding='utf-8-sig') as f:
        return f.read()


def inputs(p):
    return dict(re.findall(r'^input\s+\w+\s+(Inp\w+)\s*=\s*([^;]+);', lire(p), re.M))


def preset(nom):
    p = os.path.join(RACINE, 'MQL5', 'Presets', nom)
    return dict(l.split('=', 1) for l in lire(p).splitlines() if '=' in l and not l.startswith(';'))


def barres(n, graine):
    """Bougies synthetiques (t, o, h, l, c) avec des chocs, pour comparer les signaux."""
    g = random.Random(graine)
    out, c = [], 1000.0
    for i in range(n):
        o = c
        c = o + g.gauss(0, 3) + (g.choice((-1, 1)) * g.uniform(10, 25) if g.random() < 0.03 else 0)
        h = max(o, c) + abs(g.gauss(0, 1.5)); l = min(o, c) - abs(g.gauss(0, 1.5))
        out.append([i * 900, o, h, l, c, i])
    return out


# ---- portage ligne a ligne du Signal() des EA (fenetre de bougies fermees, la plus recente en dernier)
def atr_ea(r, i, n=14):
    if i - n < 0:
        return 0.0
    s = 0.0
    for j in range(i - n + 1, i + 1):
        s += max(r[j][2] - r[j][3], abs(r[j][2] - r[j - 1][4]), abs(r[j][3] - r[j - 1][4]))
    return s / n


def signal_elan(r, mode, x=3.0, ext=0.8, k=3, z=2.5):
    i = len(r) - 1
    atr = atr_ea(r, i)
    if atr <= 0:
        return 0
    if mode == 1:
        a0 = atr_ea(r, i - 1); et = r[i][2] - r[i][3]
        if a0 <= 0 or et <= 0 or et <= x * a0:
            return 0
        if (r[i][4] - r[i][3]) / et >= ext:
            return 1
        if (r[i][2] - r[i][4]) / et >= ext:
            return -1
        return 0
    mv = r[i][4] - r[i - k][4]
    return 1 if mv > z * atr else (-1 if mv < -z * atr else 0)


def signal_replis(r, bas=5.0, n_rsi=2, n_ema=200):
    c = [b[4] for b in r]
    e = bm.ema(c, n_ema)[-1]
    rs = bn.rsi(c, n_rsi)[-1]
    if rs < bas and c[-1] > e:
        return 1
    if rs > 100 - bas and c[-1] < e:
        return -1
    return 0


class TestSecurite(unittest.TestCase):
    def test_fichiers(self):
        for p in (ELAN, REPLIS):
            s = lire(p)
            self.assertEqual(inputs(p)['InpTradeEnabled'], 'false', p)
            self.assertIn('MQL_TESTER) ? InpPrefixeTest', s)
            self.assertTrue(all(ord(ch) < 128 for ch in s), p)
            with open(p, 'rb') as f:
                self.assertEqual(f.read(3), b'\xef\xbb\xbf')
            self.assertNotIn('Martingale', s)

    def test_magiques_uniques(self):
        vus = {}
        for p in glob.glob(os.path.join(RACINE, 'MQL5', 'Experts', '**', '*.mq5'), recursive=True):
            m = re.search(r'input\s+\w+\s+InpMagic\s*=\s*(\d+)', lire(p))
            if m:
                vus.setdefault(m.group(1), []).append(os.path.basename(p))
        self.assertEqual(vus['20261260'], ['Elan.mq5'])
        self.assertEqual(vus['20261280'], ['ReplisNAS.mq5'])
        self.assertNotIn('20261270', vus)                 # reserve au preset NAS d'Elan
        self.assertEqual(preset('Elan_NAS100_H1.set')['InpMagic'], '20261270')

    def test_presets_complets_et_eteints(self):
        for nom, ea in (('Elan_BTCUSD_M15.set', ELAN), ('Elan_NAS100_H1.set', ELAN), ('ReplisNAS_NAS100_H1.set', REPLIS)):
            p = preset(nom)
            self.assertEqual(set(p), set(inputs(ea)), nom)
            self.assertEqual(p['InpTradeEnabled'], 'false', nom)
            self.assertEqual(float(p['InpRisquePct']), 0.5, nom)
            self.assertEqual(float(p['InpObjectifPct']), 0.0, nom)


class TestReglagesDuBanc(unittest.TestCase):
    def verifie(self, p, cell):
        so = bm.SORTIES[cell['sortie']]
        self.assertEqual(int(p['InpTF']), cell['tf'])
        self.assertEqual(float(p['InpSlAtr']), so['sl'])
        self.assertEqual(float(p['InpTpAtr']), so['tp'] or 0.0)
        self.assertEqual(int(p['InpBougiesMax']), so['h'])
        self.assertIsNone(so['suivi'])
        self.assertEqual(int(p['InpAtrLen']), 14)

    def test_btc(self):
        p = preset('Elan_BTCUSD_M15.set')
        self.verifie(p, CELL_BTC)
        self.assertEqual(int(p['InpSignal']), 1)
        self.assertEqual(float(p['InpGrosseAtr']), CELL_BTC['p']['x'])
        self.assertEqual(float(p['InpGrosseExtreme']), 0.8)

    def test_nas_elan(self):
        p = preset('Elan_NAS100_H1.set')
        self.verifie(p, CELL_NAS)
        self.assertEqual(int(p['InpSignal']), 2)
        self.assertEqual(int(p['InpExcesBougies']), CELL_NAS['p']['k'])
        self.assertEqual(float(p['InpExcesAtr']), CELL_NAS['p']['z'])

    def test_nas_replis(self):
        p = preset('ReplisNAS_NAS100_H1.set')
        self.verifie(p, CELL_REPLIS)
        self.assertEqual(float(p['InpRsiBas']), CELL_REPLIS['p']['bas'])
        self.assertEqual((int(p['InpRsiLen']), int(p['InpEmaLen'])), (2, 200))
        self.assertEqual((p['InpAchats'], p['InpVentes']), ('true', 'false'))

    def test_cellules_dans_les_bancs(self):
        self.assertIn(CELL_BTC['p'], bm.FAMILLES['F_grosse'][1])
        self.assertIn(CELL_NAS['p'], bn.FAMILLES['E_exces'][1])
        self.assertIn(CELL_REPLIS['p'], bn.FAMILLES['N_rsi2'][1])


class TestMemesSignaux(unittest.TestCase):
    """Le portage du Signal() des EA, applique bougie par bougie, rend les memes signaux que le banc."""

    def compare(self, B, ref, fn, fen):
        A = bm.atr_sma(B)
        attendu = dict(ref(B, A))
        n = 0
        for i in range(fen, len(B)):
            s = fn(B[max(0, i - fen + 1):i + 1])
            self.assertEqual(s, attendu.get(i, 0), 'bougie %d' % i)
            n += s != 0
        self.assertGreater(n, 5)

    def test_grosse_bougie(self):
        B = barres(3000, 1)
        self.compare(B, lambda B, A: bm.sig_grosse(B, A, {'x': 3.0}), lambda r: signal_elan(r, 1), 14 + 3 + 4)

    def test_exces(self):
        B = barres(3000, 2)
        self.compare(B, lambda B, A: bm.sig_exces(B, A, {'k': 3, 'z': 2.5}), lambda r: signal_elan(r, 2), 14 + 3 + 4)

    def test_replis(self):
        B = barres(4000, 3)
        # le banc calcule RSI / EMA depuis le debut ; l'EA sur 1500 bougies : apres 1500 bougies ils coincident
        ref = dict(bn.sig_rsi2(B, None, {'bas': 5}))
        n = 0
        for i in range(1500, len(B)):
            s = signal_replis(B[i - 1499:i + 1])
            self.assertEqual(s, ref.get(i, 0), 'bougie %d' % i)
            n += s != 0
        self.assertGreater(n, 5)

    def test_regles_dans_le_code(self):
        e, r = lire(ELAN), lire(REPLIS)
        for motif in ('CopyRates(_Symbol, Tf(InpTF), 1, besoin, r)', 'et <= InpGrosseAtr * a0',
                      '(r[i].close - r[i].low) / et >= InpGrosseExtreme', 'r[i].close - r[i - InpExcesBougies].close',
                      'TimeCurrent() >= limite', 'if(barre <= g_barreSortie) return;', 'if(barre == g_derBarre) return;'):
            self.assertIn(motif, e)
        for motif in ('rsi < InpRsiBas && r[i].close > e', 'CopyRates(_Symbol, Tf(InpTF), 1, InpHisto, r)',
                      'g = (g * (InpRsiLen - 1) + MathMax(d, 0)) / InpRsiLen'):
            self.assertIn(motif, r)


if __name__ == '__main__':
    unittest.main()
