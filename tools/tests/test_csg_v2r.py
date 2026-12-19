# -*- coding: utf-8 -*-
"""CANAL_SCALP_GRID_V2R : copie exacte de la V2 + l option InpRetourLigne (eteinte par defaut)."""
import os
import re
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
CRIB = os.path.join(RACINE, 'MQL5', 'Experts', 'Crib')
V2 = os.path.join(CRIB, 'CANAL_SCALP_GRID_V2.mq5')
V2R = os.path.join(CRIB, 'CANAL_SCALP_GRID_V2R.mq5')


def lignes(p):
    with open(p, encoding='utf-8-sig') as f:
        return [l.rstrip('\r\n') for l in f.read().splitlines()]


def inputs(p):
    return dict(re.findall(r'^input\s+\w+\s+(Inp\w+)\s*=\s*([^;]+);', '\n'.join(lignes(p)), re.M))


def preset(nom):
    with open(os.path.join(RACINE, 'MQL5', 'Presets', nom), encoding='utf-8') as f:
        return dict(l.strip().split('=', 1) for l in f if '=' in l and not l.startswith(';'))


class TestV2R(unittest.TestCase):
    def test_seules_differences(self):
        a, b = lignes(V2), lignes(V2R)
        retirees = [l for l in a if l not in b]
        # seules lignes de la V2 changees : le magic et les 6 ordres (marque "H" ajoutee)
        self.assertEqual(len(retirees), 7, retirees)
        self.assertTrue(all('InpMagic' in l or 'trade.' in l for l in retirees))
        ajout = '\n'.join(l for l in b if l not in a)
        self.assertEqual(ajout.count('Hors('), 9)   # 6 ordres + Hors() + MajoriteHors() definie et appelee
        self.assertIn('if(InpRetourLigne && MajoriteHors(ach2))', ajout)

    def test_option_eteinte_par_defaut(self):
        i = inputs(V2R)
        self.assertEqual(i['InpRetourLigne'].strip(), 'false')
        self.assertEqual(set(i) - set(inputs(V2)), {'InpRetourLigne'})
        s = '\n'.join(lignes(V2R))
        self.assertIn('if(!InpRetourLigne) return("");', s)     # eteinte : commentaires identiques a la V2

    def test_regle(self):
        s = '\n'.join(lignes(V2R))
        self.assertIn('return((achat ? ask < g_bas : bid > g_haut) ? "H" : "");', s)
        self.assertIn('return(n > 0 && 2 * h > n);', s)          # majorite stricte
        self.assertIn('bool ligne2 = ach2 ? (bid >= g_xb) : (ask <= g_xh);', s)
        self.assertIn('FermerFraction(ach2, 100.0);\n               PaquetFin("RETOUR_LIGNE", ach2);', s)

    def test_magic_unique(self):
        mag = inputs(V2R)['InpMagic'].strip()
        self.assertEqual(mag, '970630')
        for d, _, fs in os.walk(os.path.join(RACINE, 'MQL5', 'Experts')):
            for f in fs:
                if f.endswith('.mq5') and f != 'CANAL_SCALP_GRID_V2R.mq5':
                    self.assertIsNone(re.search(r'InpMagic\w*\s*=\s*%s\s*;' % mag,
                                                '\n'.join(lignes(os.path.join(d, f)))), f)

    def test_presets_reglages_demo(self):
        demo = preset(os.path.join('..', '..', 'docs', 'donnees', 'csg_v2_demo.set'))
        for nom, rl in (('CSG_V2R_demo_retour_ligne.set', 'true'), ('CSG_V2R_demo_temoin.set', 'false')):
            v = preset(nom)
            self.assertEqual(set(v), set(inputs(V2R)))
            self.assertEqual((v['InpRetourLigne'], v['InpMagic']), (rl, '970630'))
            for k in demo:
                if k != 'InpMagic':
                    self.assertEqual(v[k], demo[k], k)


if __name__ == '__main__':
    unittest.main()
