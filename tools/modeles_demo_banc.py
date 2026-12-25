# -*- coding: utf-8 -*-
"""Reperes du banc pour les modeles demo (docs/MODELES_DEMO.md) : trades et PF d'un modele sur une periode.

    python tools/modeles_demo_banc.py --modele elan_btc --du 2026-01-01 --au 2026-12-16
modeles : elan_btc, elan_nas, replis_nas. Sert au controle de parite avec le testeur MT5.
"""
import argparse
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import banc_canal_btc as bc  # noqa: E402
import banc_methodes as bm  # noqa: E402
import banc_nas as bn  # noqa: E402


def _replis_achats(B, A, p):
    return [(i, s) for i, s in bn.sig_rsi2(B, A, p) if s > 0]


MODELES = {
    'elan_btc': ('btc', {'fam': 'F_grosse', 'tf': 15, 'p': {'x': 3.0}, 'mode': 'suivre', 'sortie': 'E3'}),
    'elan_nas': ('nas', {'fam': 'E_exces', 'tf': 60, 'p': {'k': 3, 'z': 2.5}, 'mode': 'suivre', 'sortie': 'E1'}),
    'replis_nas': ('nas', {'fam': 'N_rsi2_achats', 'tf': 60, 'p': {'bas': 5}, 'mode': 'suivre', 'sortie': 'E3'}),
}


def trades(modele, du, au):
    marche, cell = MODELES[modele]
    if marche == 'nas':
        bn.installe()
    bm.FAMILLES['N_rsi2_achats'] = (_replis_achats, [])
    m = bc.charge(bm.DONNEES if marche == 'btc' else bn.DONNEES_NAS, bc.jour(du), bc.jour(au))
    return bm.simule(m, cell)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--modele', required=True, choices=sorted(MODELES))
    ap.add_argument('--du', required=True)
    ap.add_argument('--au', required=True)
    a = ap.parse_args()
    T = trades(a.modele, a.du, a.au)
    m = bm.mesure(T)
    print('%s %s -> %s : %d trades, PF %.2f, total %+.1f R, achats %d %%' % (
        a.modele, a.du, a.au, m['trades'], m['pf'], m['total_r'],
        100 * sum(x['sens'] > 0 for x in T) / max(1, len(T))))
