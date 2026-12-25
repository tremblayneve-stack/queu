#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lit les passes de `tools/csg_garde.ps1` : un tableau par fenetre.

Colonnes : net, drawdown en EQUITY, facteur de profit, entrees, palier max et
nombre d entrees au palier max de l utilisateur. La ligne 0_sans est le
controle : elle doit reproduire la V2 (fenetre 2026.08-12 : -5 964 $).
"""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lit_balayage_ecart import lis  # noqa: E402

EA = 'CANAL_SCALP_GRID_V2G'
NOMS = {'0_sans': 'aucun (controle)', '1_mult': '1. mult. ATR', '2_renforts': '2. renforts / vol.',
        '3_ichi': '3. Ichimoku M5', '4_expo': '4. plafond expo', '5_urgence': '5. arret urgence',
        '6_tous': 'les cinq', '7_verrou': '6. verrou bascule',
        '8_B_moderee': 'VERSION B moderee', '9_C_optimisee': 'VERSION C optimisee',
        '10_D_lots_fixes': 'VERSION D lots fixes',
        '11_fort_impulsion': '9a. fort impulsion', '12_fort_volume': '9b. fort volume',
        '13_fort_compression': '9c. fort compression', '14_fort_tous': '9. fort les trois',
        '15_sup_sortie_m5': '10a. sortie canal M5', '16_sup_bord_m5': '10b. bordure canal M5',
        '17_sup_tous_m3': '10. canal M3 (a+b)', '18_sup_tous_m5': '10. canal M5 (a+b)',
        '19_journee': '11. journee trop grande', '20_spread': '12. spread', '21_adx': '13. ADX M5',
        '22_quatre': '10+11+12+13', '32_gardien_x1p5': '14. gardien 1,5 x',
        '33_gardien_x2': '14. gardien 2 x', '34_canal80_gardien120': '14. canal 80 / gardien 120',
        '35_gardien200': '14. gardien 200', '36_stop_prop': '15. SL proportionnel',
        '37_gardien200_stop_prop': '14+15 gardien 200 + SL prop.',
        '38_rsi_h4': '16. filtre RSI H4', '39_rsi_h4_gardien200': '16+14 RSI H4 + gardien 200',
        '40_x15_4pos': 'x1,5 / 4 pos.', '41_x15_4pos_p200': 'x1,5 / 4 pos. / canal 200',
        '42_x15_4pos_p300': 'x1,5 / 4 pos. / canal 300', '43_D_p200': 'lots fixes / canal 200', '44_D_p300': 'lots fixes / canal 300'}
CONTROLE_V2 = {'20260801': -5964.0}


def main():
    dos = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\resultats\v2g_garde'
    par = collections.OrderedDict()
    for d in sorted(glob.glob(os.path.join(dos, 'f*_*_*'))):
        m = re.match(r'^f(\d{8})_(\d+_\w+)$', os.path.basename(d))
        if m:
            par.setdefault(m.group(1), []).append((m.group(2), lis(d, EA)))
    if not par:
        print('Aucune passe trouvee dans %s' % dos)
        return 1
    ok_controle = True
    fb = os.path.join(dos, 'base.txt')
    base = open(fb).read().strip() if os.path.exists(fb) else ''
    if base:
        print('BASE : %s  -> la ligne « aucun » est cette base, pas la V2 : pas de controle -5 964 $ ;' % base)
        print('       chaque garde-fou se compare a la ligne « aucun » de CE dossier.')
    for f, rows in par.items():
        print()
        print('FENETRE depuis %s.%s.%s' % (f[:4], f[4:6], f[6:]))
        print('  %-20s %10s %9s %6s %8s %8s %9s' % ('garde-fou', 'net $', 'DD eq. %', 'PF', 'entrees', 'pal.max', 'au max'))
        rows.sort(key=lambda x: int(x[0].split('_')[0]))
        for var, r in rows:
            if r is None:
                print('  %-20s  AUCUN RAPPORT' % NOMS.get(var, var))
                continue
            print('  %-20s %10.0f %9.2f %6.2f %8d %8d %9d'
                  % (NOMS.get(var, var), r['net'], r['dd'], r['pf'], r['entrees'], r['pmax'],
                     r['paliers'].get(r['pmax'], 0)))
            if var == '0_sans' and not base and f in CONTROLE_V2 and abs(r['net'] - CONTROLE_V2[f]) > 1.0:
                ok_controle = False
                print('    !! CONTROLE RATE : la V2 rendait %.0f $ sur cette fenetre.' % CONTROLE_V2[f])
        # grille ecart x lots : un tableau croise par fenetre
        g = {}
        for var, r in rows:
            m = re.match(r'^\d+_e(\d)p(\d)_(\w+)$', var)
            if m and r is not None:
                g[(m.group(3), m.group(1) + ',' + m.group(2))] = r
        if g:
            ecarts = sorted(set(e for _, e in g))
            print()
            print('  GRILLE ecart entre renforts x lots   (net $ / drawdown equity %)')
            print('  %-14s' % 'lots \\ ecart' + ''.join('%22s' % (e + ' ATR') for e in ecarts))
            for lot in ('x2', 'x1p5', 'fixes'):
                cases = []
                for e in ecarts:
                    r = g.get((lot, e))
                    cases.append('%22s' % ('-' if r is None else '%.0f / %.1f %%' % (r['net'], r['dd'])))
                print('  %-14s' % {'x2': 'x2', 'x1p5': 'x1,5', 'fixes': 'lots fixes'}[lot] + ''.join(cases))
    print()
    if not ok_controle:
        print('VERDICT : NE RIEN CONCLURE. La V2G sans garde-fou ne reproduit pas la V2.')
        return 2
    print('Grille : une case n est bonne que si elle l est sur LES DEUX fenetres ; et une reponse')
    print('reguliere (le drawdown baisse quand l ecart grandit) est plus credible qu une case isolee.')
    print('Lecture : un garde-fou est UTILE s il baisse le drawdown sur LES DEUX fenetres')
    print('sans retourner le net. Aucun garde-fou ne rend la grille rentable s il reste')
    print('negatif : il limite les degats, il ne cree pas d avantage.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
