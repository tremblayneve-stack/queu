#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LA MATRICE : sorties x echelles de lots x protections, sur les 7 quinzaines.

Le proprietaire a demande le 11 decembre trois choses d un coup :
  1. le meme tableau mais en fermant 100 %% a la bordure opposee et 100 %% a la
     mediane, au lieu de son 80/20 actuel ;
  2. le meme tableau avec les quatre echelles de lots ;
  3. croiser ensuite avec les protections ajoutees sur GitHub, PAS seulement
     la bougie a 3 fois la moyenne.

Trois etages, parce que croiser tout d un coup donne des centaines de passes
dont aucune ne serait attribuable a une seule cause :

  A. les SORTIES      grille et protections FIGEES sur ce qui tourne
  B. les LOTS         sortie et protections FIGEES
  C. les PROTECTIONS  grille et sortie FIGEES sur ce qui tourne

La cellule A_e8020 est la configuration EN SERVICE. Elle sert de temoin aux
trois etages a la fois, puisque B_x3_6 et chaque C_* n en different que par
UNE dimension. C est ce qui rend chaque ecart attribuable.

REGLE DE DECISION, ecrite avant d avoir vu un seul resultat
-----------------------------------------------------------
L objectif du proprietaire n est PAS de survivre : il l a dit deux fois
("je sait deja que ces pas faite pour survivre longtemps"). Son objectif est
de monter assez haut, assez longtemps, pour retirer. Le critere de cette
matrice est donc le SOMMET et la TENUE, pas le net final :

  une cellule BAT le temoin si son sommet median sur les 7 quinzaines est
  plus haut ET sa tenue mediane n est pas plus courte.

Une cellule qui monte plus haut en mourant plus vite ne compte pas : elle
deplace le risque, elle ne l ameliore pas.

CE QUE CETTE MATRICE NE PEUT PAS ETABLIR
----------------------------------------
Les 7 quinzaines sont TOUTES dans le premier trimestre 2026, et le sommet de
chacune a deja ete regarde (section 56). Elles sont donc BRULEES : une cellule
qui gagne ici a gagne sur des donnees deja vues. Aucune conclusion de cette
matrice ne vaut avant d avoir ete rejouee sur un trimestre jamais regarde.
C est une EXPLORATION, pas une confirmation.
"""

import os
import re
import sys

BASE = r'C:\MT5_Demo3\MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2G.set'
SORTIE = r'C:\MT5_work\resultats\csg_matrice'

# --- la configuration EN SERVICE sur le 399, le socle commun ---------------
SOCLE = {
    'InpCanalTF': '1', 'InpCanalPeriode': '80', 'InpCanalDev': '2.0',
    'InpLotBase': '0.01', 'InpLotIncrement': '0.01', 'InpLotMult': '3.0',
    'InpMaxParSens': '6', 'InpModeRenfort': '0', 'InpLotsFixes': '',
    'InpModeSortie': '0', 'InpPartMediane': '80.0', 'InpSortieSimple': 'false',
    'InpBEapresPartiel': 'true', 'InpIchiSortie': '0',
    'InpSLmiChemin': 'true', 'InpSLsuiviCanal': 'true',
    'InpStopPanierUSD': '3000.0',
    'InpVerrouDeclUSD': '800.0', 'InpVerrouPlancherUSD': '100.0',
    'InpVerrouPente': '0.75',
    # toutes les protections eteintes
    'InpMultAdaptAtr': 'false', 'InpRenfortsVol': 'false',
    'InpIchiFiltre': 'false', 'InpIchiFiltre1re': 'false',
    'InpExpoMaxLots': '0.0', 'InpDDUrgencePct': '0.0',
    'InpVerrouBascule': 'false', 'InpPicAtrMult': '0.0',
    'InpCooldownH': '0.0', 'InpSLavantPause': '100',
    'InpJournal': 'false', 'InpTracePaquets': 'false',
}


def total_btc(d):
    """L exposition totale de la grille, en BTC (1 lot = 1 BTC)."""
    fixes = d.get('InpLotsFixes', '')
    if fixes:
        return sum(float(x) for x in fixes.split(','))
    base = float(d['InpLotBase'])
    inc = float(d['InpLotIncrement'])
    mult = float(d['InpLotMult'])
    n = int(d['InpMaxParSens'])
    return sum(max(0.01, round((base + inc * k) * mult ** k, 2)) for k in range(n))


# --- ETAGE A : les trois sorties ------------------------------------------
A = {
    'A_e8020': {},                                    # TEMOIN : ce qui tourne
    'A_ebord': {'InpSortieSimple': 'true'},           # 100 % bordure opposee
    'A_emed': {'InpPartMediane': '100.0'},            # 100 % a la mediane
}

# --- ETAGE B : les quatre echelles de lots --------------------------------
# le SL panier est CALE sur 150 points de course adverse, la valeur que
# 3000 $ representent sur la grille en service (section 49). Sans ca, un SL
# en dollars absolus ne mord plus du tout sur une grille dix fois plus legere.
B = {
    'B_x3_6': {},                                     # = A_e8020, 20.05 BTC
    'B_x2_4': {'InpLotMult': '2.0', 'InpMaxParSens': '4'},
    'B_fixD': {'InpLotsFixes': '0.01,0.05,0.1,0.3,0.6,1'},
    'B_tienne': {'InpLotsFixes': '0.01,0.05,0.07,0.1,0.3,0.6'},
}

# --- ETAGE C : les huit protections, une par une --------------------------
# grille et sortie figees sur ce qui tourne, donc A_e8020 est leur temoin.
# Le plafond d exposition est mis a 25 % du total de la grille pour qu il
# MORDE : la batterie du 11 decembre au matin l avait laisse a une valeur qui
# ne mordait pas, et il affichait 100.44 %% de drawdown -- un bon mecanisme
# mal regle ressemble a un mauvais mecanisme.
C = {
    'C_mult': {'InpMultAdaptAtr': 'true'},
    'C_renvol': {'InpRenfortsVol': 'true'},
    'C_ichi': {'InpIchiFiltre': 'true', 'InpIchiFiltre1re': 'true'},
    'C_expo': {'InpExpoMaxLots': '%.2f' % (total_btc(SOCLE) * 0.25)},
    'C_ddurg': {'InpDDUrgencePct': '20.0'},
    'C_bascule': {'InpVerrouBascule': 'true'},
    'C_pic': {'InpPicAtrMult': '3.0', 'InpPicPauseMin': '30'},
    'C_cool': {'InpCooldownH': '0.5', 'InpSLavantPause': '1'},
}


def ecris(base, nom, surcharge, cale_sl):
    d = dict(SOCLE)
    d.update(surcharge)
    if cale_sl:
        # 150 points sur la grille en service -> le meme risque relatif ici
        pts = 3000.0 / total_btc(SOCLE)
        d['InpStopPanierUSD'] = '%.2f' % (pts * total_btc(d))
    lignes = []
    vus = set()
    for ln in base:
        m = re.match(r'^([A-Za-z_]\w*)=', ln)
        if m and m.group(1) in d:
            if m.group(1) in vus:
                continue           # MT5 garde la PREMIERE : jamais de doublon
            vus.add(m.group(1))
            lignes.append('%s=%s' % (m.group(1), d[m.group(1)]))
        else:
            lignes.append(ln)
    # Une cle que le .set de base ne porte pas serait simplement ABSENTE du
    # fichier, donc l EA prendrait sa valeur compilee et la cellule tournerait
    # en silence avec le mauvais reglage -- le piege de la section 44, qui a
    # deja gache trois batteries. On les AJOUTE donc a la fin, puisque le
    # binaire V2G les declare bel et bien (lignes 280 a 316 de la source).
    manque = sorted(k for k in d if k not in vus)
    for k in manque:
        lignes.append('%s=%s' % (k, d[k]))
    p = os.path.join(SORTIE, 'mx_%s.set' % nom)
    open(p, 'w', encoding='ascii', errors='replace').write('\n'.join(lignes) + '\n')
    return total_btc(d), d['InpStopPanierUSD'], manque


def main():
    if not os.path.exists(BASE):
        print('  ABANDON : %s absent' % BASE)
        return 2
    # le .set de base est tantot en UTF-16 (ecrit par MT5) tantot en ASCII
    # (ecrit par mes propres generateurs) : on renifle la marque d ordre.
    brut = open(BASE, 'rb').read()
    enc = 'utf-16' if brut[:2] in (b'\xff\xfe', b'\xfe\xff') else 'ascii'
    base = [x.rstrip('\n').rstrip('\r') for x in
            brut.decode(enc, errors='replace').split('\n')]
    print('  .set de base : %s, %d ligne(s), %s' % (enc, len(base), BASE))
    os.makedirs(SORTIE, exist_ok=True)
    for f in os.listdir(SORTIE):
        if f.startswith('mx_') and f.endswith('.set'):
            os.remove(os.path.join(SORTIE, f))

    print('  %-12s %9s %12s  %s' % ('cellule', 'BTC', 'SL panier', 'ce qui change'))
    print('  ' + '-' * 72)
    manquantes = set()
    for etage, cells, cale in (('A', A, False), ('B', B, True), ('C', C, False)):
        for nom in sorted(cells):
            btc, sl, manque = ecris(base, nom, cells[nom], cale)
            manquantes |= set(manque)
            quoi = ', '.join('%s=%s' % kv for kv in sorted(cells[nom].items())) or 'TEMOIN (en service)'
            print('  %-12s %9.2f %12s  %s' % (nom, btc, sl, quoi[:40]))
        print()
    if manquantes:
        print('  %d cle(s) absente(s) du .set de base, AJOUTEE(S) a chaque cellule :' % len(manquantes))
        print('    ' + ', '.join(sorted(manquantes)))
    else:
        print('  les %d cles du socle etaient toutes deja presentes' % len(SOCLE))
    print()
    print('  %d cellules x 7 quinzaines = %d passes' % (len(A) + len(B) + len(C),
                                                        (len(A) + len(B) + len(C)) * 7))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
