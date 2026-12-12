# -*- coding: utf-8 -*-
"""CANAL_SCALP_GRID_V2G : la V2 + cinq garde-fous, tous eteints par defaut."""
import os
import re
import subprocess
import sys
import tempfile
import unittest

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RACINE, 'tools'))
import csg_garde_set as cg  # noqa: E402

V2 = os.path.join(RACINE, 'MQL5', 'Experts', 'Crib', 'CANAL_SCALP_GRID_V2.mq5')
V2G = os.path.join(RACINE, 'MQL5', 'Experts', 'Crib', 'CANAL_SCALP_GRID_V2G.mq5')


def lire(p):
    return open(p, encoding='utf-8-sig').read()


def entrees(s):
    return dict((m.group(1), m.group(2).strip()) for m in
                re.finditer(r'^\s*input\s+(?!group)\w+\s+(\w+)\s*=\s*([^;]+);', s, re.M))


def corps(s, nom):
    i = s.index(nom)
    j = s.index('{', i)
    prof = 0
    for k in range(j, len(s)):
        prof += {'{': 1, '}': -1}.get(s[k], 0)
        if prof == 0:
            return s[j:k + 1]
    raise AssertionError(nom)


class TestV2G(unittest.TestCase):
    def setUp(self):
        self.v2, self.g = lire(V2), lire(V2G)

    def test_v2_inchangee_et_reglages_identiques(self):
        a, b = entrees(self.v2), entrees(self.g)
        for k, v in a.items():
            self.assertIn(k, b)
            if k != 'InpMagic':
                self.assertEqual(v, b[k], k)
        self.assertEqual(a['InpMagic'], '970600')
        self.assertEqual(b['InpMagic'], '970610')

    def test_garde_fous_eteints_par_defaut(self):
        b = entrees(self.g)
        nouveaux = set(b) - set(entrees(self.v2))
        self.assertEqual(nouveaux, set(cg.GARDE))
        for k, v in cg.GARDE.items():
            self.assertEqual(b[k].strip('"'), v, k)
        for k in ('InpMultAdaptAtr', 'InpRenfortsVol', 'InpIchiFiltre', 'InpDDReprise', 'InpVerrouBascule', 'InpMultDD',
                  'InpFortImpuls', 'InpFortVolume', 'InpFortCompression'):
            self.assertEqual(b[k], 'false')
        self.assertEqual(float(b['InpExpoMaxLots']), 0.0)
        self.assertEqual(float(b['InpDDUrgencePct']), 0.0)

    def test_eteints_rendent_la_valeur_v2(self):
        self.assertIn('return(InpLotMult)', corps(self.g, 'double MultEffectif()'))
        me = corps(self.g, 'double MultEffectif()')
        self.assertIn('if((!InpMultAdaptAtr && !InpMultDD) || InpLotMult <= 1.0) return(InpLotMult);', me)
        self.assertIn('1.0 - DDequite() / InpMultDDPct', me)
        mr = corps(self.g, 'int MaxRenforts()')
        self.assertIn('!InpRenfortsVol', mr)
        self.assertIn('return(InpMaxParSens)', mr)
        self.assertIn('MathMin(InpMaxParSens', mr)          # jamais plus que le reglage
        self.assertIn('MathMin(InpLotMult', corps(self.g, 'double MultEffectif()'))
        self.assertIn('if(InpDDUrgencePct <= 0.0) return(false);', corps(self.g, 'bool ControleUrgence()'))

    def test_toutes_les_entrees_passent_par_les_garde_fous(self):
        # chaque ordre d ouverture (Buy/Sell avec un commentaire CSG) est precede de PeutRenforcer
        ordres = [o for o in re.findall(r"^.*trade\.(?:Buy|Sell)\(.*\"CSG [AV]\".*$", self.g, re.M) if "okp" not in o and o.strip()[0] != ":"]
        self.assertEqual(len(ordres), 4)                   # chemins touche (0) et cloture M1 (1)
        for o in ordres:
            self.assertIn('PeutRenforcer(', o)
        e3 = self.g[self.g.index('for(int k = nc; k < MaxRenforts(); k++)'):][:400]
        self.assertIn('if(!PeutRenforcer(ach, k, lp)) break;', e3)   # chemin pyramide (2)
        self.assertEqual(self.g.count('PeutRenforcer(') - 1, 5)  # 4 en ligne + 1 dans la boucle E3
        self.assertNotIn('MathPow(InpLotMult', self.g.split('double LotCran')[1].split('void OnTick')[1])
        # aucune reference restante a InpMaxParSens dans OnTick : tout passe par MaxRenforts()
        self.assertNotIn('InpMaxParSens', self.g[self.g.index('void OnTick()'):])
        self.assertEqual(self.v2.count('InpMaxParSens') - 1, self.g.count('MaxRenforts()') - 1)

    def test_lots_fixes(self):
        lc = corps(self.g, 'double LotCran(int k)')
        self.assertIn('if(nf > 0) return(LotNorme(g_lotsFixes[MathMin(k, nf - 1)]));', lc)
        self.assertIn('StringSplit(lf', corps(self.g, 'bool InitGardeFous()'))

    def test_mouvement_fort(self):
        mf = corps(self.g, 'void MajFort()')
        self.assertIn('if(!FortActif()) return;', mf)
        self.assertIn('if(b == g_fortBar) return;', mf)                    # une fois par bougie M1
        self.assertIn('CopyRates(_Symbol, PERIOD_M1, 1,', mf)               # bougies fermees
        self.assertIn('for(int i = n; i < n + ref; i++)', mf)               # ATR de reference AVANT la fenetre
        self.assertIn('for(int i = 1; i <= ref; i++) v +=', mf)             # volume de reference sans la bougie jugee
        self.assertIn('CopyClose(_Symbol, PERIOD_M5, 1,', mf)
        pr = corps(self.g, 'bool PeutRenforcer(')
        self.assertIn('if(FortActif() && TimeCurrent() < g_fortFin)', pr)   # bloque 1re ET renforts
        self.assertLess(pr.index('g_fortFin'), pr.index('InpIchiFiltre'))
        v = cg.variantes({'InpMaxParSens': '6'})
        self.assertEqual(v['14_fort_tous'], {'InpFortImpuls': 'true', 'InpFortVolume': 'true', 'InpFortCompression': 'true'})

    def test_verrou_de_bascule(self):
        mv = corps(self.g, 'void MajVerrou()')
        self.assertIn('if(!InpVerrouBascule) return;', mv)
        self.assertIn('if(b == g_canalBar) return;', mv)                 # une fois par bougie
        self.assertIn('g_canalSens != 0 && sens != g_canalSens', mv)     # pas de verrou au demarrage
        pr = corps(self.g, 'bool PeutRenforcer(')
        self.assertIn('TimeCurrent() < g_verrouFin', pr)
        self.assertIn('achat && g_verrouSens < 0', pr)
        self.assertIn('!achat && g_verrouSens > 0', pr)
        ot = corps(self.g, 'void OnTick()')
        self.assertLess(ot.index('MajCanal()'), ot.index('MajVerrou()'))
        self.assertEqual(cg.variantes({'InpMaxParSens': '6'})['7_verrou'], {'InpVerrouBascule': 'true'})

    def test_urgence_avant_tout_et_ichimoku_sur_bougies_fermees(self):
        ot = corps(self.g, 'void OnTick()')
        self.assertLess(ot.index('ControleUrgence()'), ot.index('MajCanal()'))
        ich = corps(self.g, 'void MajIchiFiltre()')
        self.assertIn('CopyRates(_Symbol, tf, 1, 80, r)', ich)   # bougie 1 = derniere fermee
        self.assertIn('MiHL(r, 26, 52)', ich)                    # nuage calcule 26 bougies plus tot
        vol = corps(self.g, 'void MajVolatilite()')
        self.assertIn('CopyRates(_Symbol, Tf(InpCanalTF), 1,', vol)

    def test_ajouts_en_ascii(self):
        ajout = [c for c in self.g if ord(c) > 127]
        self.assertEqual(len(ajout), sum(1 for c in self.v2 if ord(c) > 127))

    def test_magic_unique(self):
        vus = {}
        for d, _, fs in os.walk(os.path.join(RACINE, 'MQL5', 'Experts')):
            for f in fs:
                if f.endswith('.mq5'):
                    m = re.search(r'input\s+(?:long|int|ulong)\s+InpMagic\w*\s*=\s*(\d+)', lire(os.path.join(d, f)))
                    if m:
                        vus.setdefault(m.group(1), []).append(f)
        self.assertEqual(vus['970610'], ['CANAL_SCALP_GRID_V2G.mq5'])

    def test_fabrique_des_set(self):
        cfg = {'InpLotBase': '0.01', 'InpLotIncrement': '0.01', 'InpLotMult': '3.0', 'InpMaxParSens': '6'}
        self.assertEqual([cg.lot_cran(cfg, k) for k in range(4)], [0.01, 0.06, 0.27, 1.08])
        self.assertEqual(cg.plafond_expo(cfg), 1.42)
        with tempfile.TemporaryDirectory() as t:
            src = os.path.join(t, 'reel.set')
            ks = list(entrees(self.v2))
            open(src, 'w').write('\n'.join('%s=%s' % (k, cfg.get(k, '1')) for k in ks) + '\n')
            self.assertEqual(cg.main(['--set', src, '--sortie', os.path.join(t, 'g')]), 0)
            tous = dict(cg.lire_set(os.path.join(t, 'g_6_tous.set')))
            sans = dict(cg.lire_set(os.path.join(t, 'g_0_sans.set')))
            self.assertEqual(set(tous), set(entrees(self.g)))
            self.assertEqual(tous['InpExpoMaxLots'], '1.42')
            self.assertEqual(tous['InpDDUrgencePct'], '10.0')
            self.assertEqual(sans['InpIchiFiltre'], 'false')
            self.assertEqual(sans['InpLotMult'], '3.0')
            # versions B et C
            b = dict(cg.lire_set(os.path.join(t, 'g_8_B_moderee.set')))
            c = dict(cg.lire_set(os.path.join(t, 'g_9_C_optimisee.set')))
            for v in (b, c):
                self.assertEqual((v['InpLotMult'], v['InpMaxParSens']), ('2.0', '4'))
                self.assertEqual((v['InpModeSortie'], v['InpPartMediane'], v['InpSortieSimple']), ('0', '80.0', 'false'))
                self.assertEqual(set(v), set(entrees(self.g)))
            self.assertEqual((b['InpMultAdaptAtr'], b['InpRenfortsVol'], b['InpMultDD'], b['InpIchiFiltre']),
                             ('true', 'true', 'false', 'false'))
            self.assertEqual((c['InpMultAdaptAtr'], c['InpRenfortsVol'], c['InpMultDD'], c['InpIchiFiltre']),
                             ('false', 'false', 'true', 'true'))
            self.assertEqual(c['InpExpoMaxLots'], '0.49')   # 0.01 + 0.04 + 0.12 + 0.32
            self.assertEqual(b['InpExpoMaxLots'], '0.0')
            # les autres reglages de l utilisateur ne bougent pas
            self.assertEqual(b['InpEcartMinAtr'], sans['InpEcartMinAtr'])
            # version D : lots fixes par cran, le reste = l original
            d = dict(cg.lire_set(os.path.join(t, 'g_10_D_lots_fixes.set')))
            self.assertEqual(d['InpLotsFixes'], '0.01,0.05,0.1,0.3,0.6,1')
            self.assertEqual(d['InpMaxParSens'], '6')
            self.assertEqual(d['InpLotMult'], '3.0')
            self.assertEqual(d['InpMultAdaptAtr'], 'false')
            self.assertEqual(sans['InpLotsFixes'], '')
            # refuse de repartir d un .set qui contient deja des garde-fous
            self.assertEqual(cg.main(['--set', os.path.join(t, 'g_6_tous.set'), '--sortie', os.path.join(t, 'h')]), 1)


if __name__ == '__main__':
    unittest.main()
