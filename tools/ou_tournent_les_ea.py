#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sur quel instrument et quelle timeframe chaque EA a-t-il reellement tourne ?

    python tools/ou_tournent_les_ea.py [--csv sortie.csv]

POURQUOI CETTE ETAPE EST INDISPENSABLE

Backtester un robot sur le mauvais instrument ne mesure rien. Or la plupart des
sources ne nomment aucun symbole : sur 126 EA, une poignee seulement contiennent
une chaine du type "BTC" ou "XAU". Deviner d apres le nom de fichier marcherait
parfois (APFG_BTC) et echouerait souvent (ORB_Fakeout_Quant, GRID, POVIA).

La meilleure preuve disponible n est pas dans le code : c est dans les PROFILS
DE GRAPHIQUES. Un .chr enregistre, pour chaque graphique ouvert, le symbole, la
periode et le chemin de l EA attache. Autrement dit : ce sur quoi l utilisateur
a reellement fait tourner chaque robot.

FORMAT DU .chr, verifie et non suppose
  texte en UTF-16 little endian ;
  symbol=XAUUSD.s
  period_type=0 et period_size=5   -> 0 = minutes, 1 = heures, 2 = jours...
  path=Experts\\CANAL_FIBO.ex5     -> l EA attache a CE graphique

Un meme EA peut apparaitre sur plusieurs symboles : on les rapporte tous, avec
le nombre de graphiques, et c est a l operateur de choisir -- pas au script de
trancher en silence.
"""
import argparse
import csv
import glob
import os
import re
import sys
from collections import defaultdict

RACINES = [r'C:\MT5_Demo', r'C:\MT5_Demo2', r'C:\MT5_Demo3', r'C:\MT5_Demo4',
           r'C:\MT5_Demo5', r'C:\MT5_Demo6', r'C:\MT5_Demo7', r'C:\MT5_Demo8',
           r'C:\MT5_Demo9', r'C:\MT5_Demo10', r'C:\MT5_Demo11', r'C:\MT5_Demo12',
           r'C:\MT5_Demo13', r'C:\MT5_Demo14', r'C:\MT5_Demo15', r'C:\MT5_Demo16',
           r'C:\MT5_Demo102', r'C:\MT5_Demo112', r'C:\MT5_Demo122', r'C:\MT5_Demo132',
           r'C:\MT5_MambaFX']

UNITE = {0: 'M', 1: 'H', 2: 'D', 3: 'W', 4: 'MN'}
TEMOIN = ('CANAL_FIBO', r'C:\MT5_Demo4')   # cas positif connu, pour se valider


def lit_graphiques(chemin_chr):
    """Rend la liste des (symbole, timeframe, ea) du fichier."""
    try:
        t = open(chemin_chr, 'rb').read().decode('utf-16-le', errors='ignore')
    except OSError:
        return []
    out = []
    sym = tf_type = tf_size = None
    for ligne in t.splitlines():
        ligne = ligne.strip()
        if ligne.startswith('symbol='):
            # Un nouveau graphique commence : on repart a zero.
            sym = ligne[7:].strip()
            tf_type = tf_size = None
        elif ligne.startswith('period_type='):
            tf_type = int(ligne[12:].strip() or 0)
        elif ligne.startswith('period_size='):
            tf_size = int(ligne[12:].strip() or 0)
        elif ligne.startswith('path=') and '.ex5' in ligne.lower():
            ea = os.path.basename(ligne[5:].strip())
            if ea.lower().endswith('.ex5'):
                ea = ea[:-4]
            tf = ''
            if tf_type is not None and tf_size:
                tf = '%s%d' % (UNITE.get(tf_type, '?'), tf_size)
            out.append((sym or '?', tf or '?', ea))
    return out


def recense():
    vus = defaultdict(lambda: defaultdict(int))     # ea -> (sym, tf) -> nb
    fichiers = 0
    for racine in RACINES:
        motif = os.path.join(racine, 'MQL5', 'Profiles', 'Charts', '*', 'chart*.chr')
        for f in glob.glob(motif):
            fichiers += 1
            for sym, tf, ea in lit_graphiques(f):
                vus[ea][(sym, tf)] += 1
    return vus, fichiers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', default=r'C:\MT5_work\resultats\ou_tournent_les_ea.csv')
    a = ap.parse_args()

    vus, fichiers = recense()

    # VALIDATION : le script doit retrouver un cas qu on sait vrai.
    ok = any(ea == TEMOIN[0] for ea in vus)
    print('VALIDATION : %s attendu dans les profils -> %s'
          % (TEMOIN[0], 'TROUVE' if ok else '*** NON TROUVE ***'))
    if not ok:
        print('Le script ne retrouve pas un cas positif connu : resultats sans valeur.')
        return 1

    print()
    print('=' * 104)
    print('OU CHAQUE EA A REELLEMENT TOURNE  (%d fichiers de graphiques lus, %d EA distincts)'
          % (fichiers, len(vus)))
    print('=' * 104)
    print('  %-34s %-14s %-7s %6s  %s' % ('EA', 'symbole', 'tf', 'graph.', 'autres emplacements'))
    rangs = []
    for ea in sorted(vus):
        combos = sorted(vus[ea].items(), key=lambda kv: -kv[1])
        (sym, tf), n = combos[0]
        autres = ', '.join('%s %s' % (s, t) for (s, t), _ in combos[1:4])
        print('  %-34s %-14s %-7s %6d  %s' % (ea[:34], sym, tf, n, autres[:44]))
        rangs.append({'ea': ea, 'symbole': sym, 'timeframe': tf, 'graphiques': n,
                      'autres': autres, 'n_combos': len(combos)})

    os.makedirs(os.path.dirname(a.csv), exist_ok=True)
    with open(a.csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['ea', 'symbole', 'timeframe', 'graphiques',
                                          'n_combos', 'autres'], delimiter=';')
        w.writeheader()
        for r in rangs:
            w.writerow(r)
    print()
    print('  ecrit dans %s' % a.csv)
    print()
    print('  Un EA absent de cette liste n a jamais ete attache a un graphique :')
    print('  aucune preuve de son instrument, il faudra le decider a la main ou')
    print('  l ecarter du criblage.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
