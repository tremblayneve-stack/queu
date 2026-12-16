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
                  'InpFortImpuls', 'InpFortVolume', 'InpFortCompression',
                  'InpSupSortie', 'InpSupBord', 'InpJourneeMax', 'InpSpreadPause', 'InpAdxPause'):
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
        self.assertIn('if(!InpFortImpuls && !InpFortVolume && !InpFortCompression) return;', mf)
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

    def test_quatre_detecteurs(self):
        cs = corps(self.g, 'void MajCanalSup()')
        self.assertIn('CopyClose(_Symbol, tf, 1, n, c)', cs)                 # TF sup, bougies fermees
        self.assertIn('DeclencherPause(3', cs)
        self.assertIn('if(pos >= InpSupBordPct) g_supSansVente = true;', cs)
        self.assertIn('else if(pos <= InpSupRetourPct) g_supSansVente = false;', cs)   # attend le milieu
        mm = corps(self.g, 'void MajMarche()')
        self.assertIn('CopyRates(_Symbol, PERIOD_D1, 1, nj, j)', mm)           # jours passes seulement
        self.assertIn('CopyBuffer(h_adx, 0, 1, 1, adx)', mm)                   # ADX bougie fermee
        self.assertIn('sp >= InpSpreadX * g_spreadRef', mm)
        pr = corps(self.g, 'bool PeutRenforcer(')
        self.assertIn('(!achat && g_supSansVente) || (achat && g_supSansAchat)', pr)
        self.assertIn('InpJourneeMax && g_jourBloque', pr)
        v = cg.variantes({'InpMaxParSens': '6'})
        self.assertEqual(v['17_sup_tous_m3']['InpSupTF'], '3')
        self.assertEqual(len(v), 45)
        self.assertEqual(v['37_gardien200_stop_prop'], {'InpCanal2Per': '200', 'InpStopProp': 'true'})
        ot = self.g[self.g.index('void OnTick()'):]
        self.assertIn('seuilStop = InpStopPanierUSD * MathMin(1.0, VolumeTotal() / g_volPlein);', ot)  # jamais plus large
        self.assertIn('if(netTotal <= -seuilStop', ot)
        self.assertIn('g_volPlein = cumul;', corps(self.g, 'bool InitGardeFous()'))
        self.assertEqual(v['35_gardien200'], {'InpCanal2Per': '200'})
        v2 = cg.variantes({'InpMaxParSens': '6', 'InpCanalPeriode': '80'})
        self.assertEqual(v2['32_gardien_x1p5'], {'InpCanal2Per': '120'})
        self.assertEqual(v2['33_gardien_x2'], {'InpCanal2Per': '160'})
        self.assertEqual(v2['34_canal80_gardien120'], {'InpCanalPeriode': '80', 'InpCanal2Per': '120'})
        c2 = corps(self.g, 'void MajCanal2()')
        self.assertIn('if(InpCanal2Per <= 0) return;', c2)
        self.assertIn('CopyClose(_Symbol, Tf(InpCanalTF), 0, n, c)', c2)      # meme TF que le canal du robot
        self.assertIn('InpCanal2Per > 0 && g_canal2Dehors', corps(self.g, 'bool PeutRenforcer('))
        # pendant le gel, la grille compte comme pleine pour le coupe-circuit
        self.assertIn('|| (InpCanal2Per > 0 && g_canal2Dehors));', self.g[self.g.index('void OnTick()'):])
        self.assertNotIn('InpCanal2Couper', self.g)
        self.assertEqual(v['23_e1p0_x2'], {'InpLotMult': '2.0', 'InpEcartMinAtr': '1.0'})
        self.assertEqual(v['28_e3p0_x1p5'], {'InpLotMult': '1.5', 'InpEcartMinAtr': '3.0'})
        self.assertEqual(v['31_e3p0_fixes']['InpLotsFixes'], '0.01,0.05,0.1,0.3,0.6,1')
        self.assertEqual(v['31_e3p0_fixes']['InpEcartMinAtr'], '3.0')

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
        # Ce que ce test veut dire : les AJOUTS de la V2G sont en ASCII pur.
        # Comparer les NOMBRES de caracteres accentues des deux fichiers etait
        # faux : la V2G est une derivation, donc les commentaires des deux
        # fichiers divergent (la V2 a un "c cedille" dans un bloc que la V2G
        # ne contient pas), et le test echouait sans qu aucun accent ait ete
        # ajoute. On verifie donc l INCLUSION : tout caractere hors ASCII de
        # la V2G doit exister aussi dans la V2, donc venir d elle.
        horsG = set(c for c in self.g if ord(c) > 127)
        hors2 = set(c for c in self.v2 if ord(c) > 127)
        nouveaux = sorted(horsG - hors2)
        self.assertEqual(nouveaux, [], 'caracteres hors ASCII propres a la V2G : %s'
                         % ' '.join('U+%04X' % ord(c) for c in nouveaux))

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
            # nouvelle base empilee + selection
            self.assertEqual(cg.main(['--set', src, '--sortie', os.path.join(t, 'k'),
                                      '--base', '25_e3p0_x2+35_gardien200', '--seulement', '0,36']), 0)
            k0 = dict(cg.lire_set(os.path.join(t, 'k_0_sans.set')))
            k36 = dict(cg.lire_set(os.path.join(t, 'k_36_stop_prop.set')))
            self.assertEqual((k0['InpLotMult'], k0['InpEcartMinAtr'], k0['InpCanal2Per']), ('2.0', '3.0', '200'))
            self.assertEqual((k36['InpCanal2Per'], k36['InpStopProp']), ('200', 'true'))
            self.assertFalse(os.path.exists(os.path.join(t, 'k_3_ichi.set')))
            self.assertEqual(cg.main(['--set', src, '--sortie', os.path.join(t, 'z'), '--base', 'inconnue']), 1)
            # refuse de repartir d un .set qui contient deja des garde-fous
            self.assertEqual(cg.main(['--set', os.path.join(t, 'g_6_tous.set'), '--sortie', os.path.join(t, 'h')]), 1)


if __name__ == '__main__':
    unittest.main()


import csg_sl_reels as sl  # noqa: E402


def deal(t, pos, entry, comment='', profit=0.0, vol=0.01, sym='BTCUSD', magic=970600):
    return dict(time=t, ticket='1', position=str(pos), magic=str(magic), symbol=sym, type='buy',
                entry=entry, volume=str(vol), price='1', profit=str(profit), commission='-0.1',
                swap='0', comment=comment)


def rapport(lignes):
    """Faux rapport de testeur : 13 colonnes comme MT5."""
    rows = ''.join('<tr>' + ''.join('<td>%s</td>' % x for x in (
        t, '2', 'BTCUSD', 'sell', d, '0.01', '1', '3', '0.00', '0.00', p, '0', c)) + '</tr>'
        for t, d, p, c in lignes)
    return '<html><table>%s</table></html>' % rows


class TestSLReels(unittest.TestCase):
    def test_extraire_un_sl_panier(self):
        L = [deal('2026.10.01 10:00:00', 1, 'in', 'CSG A1'),
             deal('2026.10.01 10:20:00', 2, 'in', 'CSG A2', vol=0.06),
             deal('2026.10.01 10:40:00', 3, 'in', 'CSG A3', vol=0.27),
             deal('2026.10.01 11:05:00', 1, 'out', profit=-10),
             deal('2026.10.01 11:05:01', 2, 'out', profit=-40),
             deal('2026.10.01 11:05:02', 3, 'out', profit=-90),
             # un panier gagnant, puis une perte trop petite : ignores
             deal('2026.10.02 09:00:00', 4, 'in', 'CSG V1'),
             deal('2026.10.02 09:30:00', 4, 'out', profit=15),
             deal('2026.10.03 09:00:00', 5, 'in', 'CSG V1'),
             deal('2026.10.03 09:30:00', 5, 'out', profit=-5),
             # une position d un autre robot : ignoree
             deal('2026.10.01 10:10:00', 9, 'in', 'autre'),
             deal('2026.10.01 11:05:00', 9, 'out', profit=-500)]
        evs = sl.extraire_evenements(L, 20.0)
        self.assertEqual(len(evs), 1)
        e = evs[0]
        self.assertEqual((e['positions'], e['palier_max'], e['cotes'], e['lots']), (3, 3, 'A', 0.34))
        self.assertAlmostEqual(e['perte'], -140 - 0.6, places=2)       # 3 sorties + 3 entrees a -0.1
        self.assertEqual(e['debut'].strftime('%H:%M'), '10:00')
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, 'ev.csv')
            sl.ecrire_evenements(evs, p)
            r = sl.lire_evenements(p)[0]
            self.assertEqual((r['du'], r['au']), ('2026.10.01', '2026.10.02'))

    def test_lire_compare_au_controle(self):
        with tempfile.TemporaryDirectory() as t:
            ev = os.path.join(t, 'ev.csv')
            open(ev, 'w').write('num;symbole;debut;stop;du;au;positions;lots;palier_max;cotes;perte\n'
                                '1;BTCUSD;2026.10.01 10:00:00;2026.10.01 11:05:00;2026.10.01;2026.10.02;3;0.34;3;A;-140.6\n')
            cas = {'0_sans': [('2026.10.01 11:05:00', 'out', '-70.00', ''), ('2026.10.01 11:05:01', 'out', '-60.00', ''),
                              ('2026.10.01 20:00:00', 'out', '30.00', '')],
                   '15_sup_sortie_m5': [('2026.10.01 10:30:00', 'out', '-5.00', '')],
                   '21_adx': [('2026.10.01 11:05:00', 'out', '-200.00', '')]}
            for v, lignes in cas.items():
                d = os.path.join(t, 'e01_' + v)
                os.makedirs(d)
                open(os.path.join(d, sl.EA + '.htm'), 'w').write(rapport(lignes))
            trs = sl.transactions_rapport(os.path.join(t, 'e01_0_sans', sl.EA + '.htm'))
            self.assertEqual(len(trs), 3)
            b = sl.bilan(trs, sl.lire_evenements(ev)[0], 20.0)
            self.assertEqual((b['autour'], b['pire'], b['reproduit']), (-130.0, -130.0, True))  # 20:00 hors fenetre
            self.assertEqual(sl.main(['lire', '--evenements', ev, '--dossier', t]), 0)

    def test_rien_conclure_si_non_reproduit(self):
        with tempfile.TemporaryDirectory() as t:
            ev = os.path.join(t, 'ev.csv')
            open(ev, 'w').write('num;symbole;debut;stop;du;au;positions;lots;palier_max;cotes;perte\n'
                                '1;BTCUSD;2026.10.01 10:00:00;2026.10.01 11:05:00;2026.10.01;2026.10.02;3;0.34;3;A;-140.6\n')
            d = os.path.join(t, 'e01_0_sans')
            os.makedirs(d)
            open(os.path.join(d, sl.EA + '.htm'), 'w').write(rapport([('2026.10.01 11:05:00', 'out', '5.00', '')]))
            self.assertEqual(sl.main(['lire', '--evenements', ev, '--dossier', t]), 2)


EPURE = os.path.join(RACINE, 'MQL5', 'Experts', 'Crib', 'CANAL_SCALP_GRID_V2_EPURE.mq5')
# reglages de test retires de la version epuree, et la valeur NEUTRE que celle-ci suppose
RETIRES_NEUTRES = {
    'InpPenteMaxDeg': '0.0', 'InpBasculeDeg': '0.0', 'InpModeSortie': '0', 'InpCanalFige': 'false',
    'InpSLsatFibo': '0', 'InpSLsuiveur': 'false', 'InpSLposeInit': '0', 'InpRatchetMed': 'false',
    'InpModeRenfort': '0', 'InpCibleParUnite': '0.0', 'InpTrailPoints': '0.0', 'InpCloseVert': 'false',
    'InpIchiSortie': '0', 'InpFermSiPositif': 'false', 'InpFermTousVerts': 'false',
    'InpMedSiProfit': 'false', 'InpSLdollar': '0.0', 'InpTrailDollar': '0.0', 'InpSortieSimple': 'false',
    'InpDeclSLmaxRenfort': 'false', 'InpSLavantPause': '1',
}


class TestEpure(unittest.TestCase):
    def test_reglages(self):
        v2, e = entrees(lire(V2)), entrees(lire(EPURE))
        self.assertEqual(e['InpMagic'], '970620')
        for k, v in e.items():                       # chaque reglage garde existe dans la V2, meme defaut
            self.assertIn(k, v2)
            if k != 'InpMagic':
                self.assertEqual(v, v2[k], k)
        for k, v in RETIRES_NEUTRES.items():         # chaque option retiree est neutre par defaut dans la V2
            self.assertNotIn(k, e)
            self.assertEqual(v2[k], v, k)
        self.assertEqual(len(e), 19)

    def test_meme_mecanique(self):
        g, e = lire(V2), lire(EPURE)
        for f in ('bool MajCanal()', 'void Cote(', 'double LotNorme(', 'void BreakEven('):
            a = corps(g, f).replace('int n = PeriodeCourante();', 'int n = InpCanalPeriode;')
            a = a.replace('   g_penteBrute = a;\n', '')
            self.assertEqual(re.sub(r'\s+', ' ', a), re.sub(r'\s+', ' ', corps(e, f)), f)
        self.assertIn('LotNorme((InpLotBase + InpLotIncrement * k) * MathPow(InpLotMult, (double)k))', e)
        ot = corps(e, 'void OnTick()')
        self.assertLess(ot.index('SL PANIER'), ot.index('SORTIE 80/20'))
        self.assertLess(ot.index('SORTIE 80/20'), ot.index('ENTREES'))
        self.assertIn('(bid - g_dernierAjout[1]) >= InpEcartMinAtr * g_atr', ot)
        self.assertEqual(sum(1 for c in e if ord(c) > 127), 0)   # commentaires sans accents
        with open(EPURE, 'rb') as f:
            self.assertEqual(f.read(3), b'\xef\xbb\xbf')         # marque BOM pour MetaEditor


class TestEpureReglages(unittest.TestCase):
    """L'outil qui regle la version epuree comme le robot du demo."""

    def _demo(self, d, **chg):
        s = lire(V2)
        v = dict(re.findall(r'^\s*input\s+(?!group)\w+\s+(\w+)\s*=\s*([^;]+?)\s*;', s, re.M))
        v.update(chg)
        p = os.path.join(d, 'demo.set')
        with open(p, 'w', encoding='utf-16') as f:
            f.write(''.join('%s=%s||0||0||0||N\n' % kv for kv in v.items()))
        return p

    def _lance(self, d, p):
        import subprocess
        out = os.path.join(d, 'out.mq5')
        r = subprocess.run([sys.executable, os.path.join(RACINE, 'tools', 'csg_epure_reglages.py'),
                            '--reglages', p, '--sortie', out], capture_output=True, text=True)
        return r, out

    def test_reprend_les_valeurs_du_demo(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            r, out = self._lance(d, self._demo(d, InpLotMult='3.0', InpMaxParSens='6',
                                               InpStopPanierUSD='3000', InpCanalPeriode='100'))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            e = entrees(lire(out))
            self.assertEqual((e['InpLotMult'], e['InpMaxParSens'], e['InpStopPanierUSD'],
                              e['InpCanalPeriode'], e['InpMagic']), ('3.0', '6', '3000', '100', '970600'))
            with open(out, 'rb') as f:
                self.assertEqual(f.read(3), b'\xef\xbb\xbf')

    def test_refuse_si_option_retiree_active(self):
        import tempfile
        for k, v in (('InpSortieSimple', 'true'), ('InpPenteMaxDeg', '20'), ('InpSLavantPause', '2'),
                     ('InpDeclSLmaxRenfort', 'true'), ('InpModeSortie', '1')):
            with tempfile.TemporaryDirectory() as d:
                r, out = self._lance(d, self._demo(d, **{k: v}))
                self.assertEqual(r.returncode, 1, k)
                self.assertIn(k, r.stdout)
                self.assertFalse(os.path.exists(out))

    def test_toutes_les_entrees_v2_classees(self):
        sys.path.insert(0, os.path.join(RACINE, 'tools'))
        import csg_epure_reglages as cer
        v2, e = entrees(lire(V2)), entrees(lire(EPURE))
        for k in v2:
            self.assertTrue(k in e or k in cer.NEUTRES or k in cer.SANS_EFFET or k == 'InpSLavantPause', k)
