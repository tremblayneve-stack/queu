#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REGLAGES DES GARDE-FOUS DE CANAL_SCALP_GRID_V2G, FIGES AVANT TOUT BACKTEST.

Entree : le .set des reglages REELS de l utilisateur, fabrique depuis son
graphique par `tools/set_depuis_graphique.py --source .../CANAL_SCALP_GRID_V2.mq5`.

Sortie : trente-huit .set pour la V2G, identiques a la config de l utilisateur sauf
les garde-fous :
  *_0_sans.set      aucun garde-fou   (doit reproduire la V2 a l identique)
  *_1_mult.set      1. multiplicateur adaptatif selon l ATR
  *_2_renforts.set  2. nombre de renforts limite selon la volatilite
  *_3_ichi.set      3. filtre Ichimoku M5
  *_4_expo.set      4. plafond d exposition totale
  *_5_urgence.set   5. arret d urgence sur drawdown
  *_6_tous.set      les cinq ensemble
  *_7_verrou.set    6. verrou de bascule seul : apres un changement de sens du
                    canal, 1 h d entrees dans le nouveau sens seulement
  *_8_B_moderee.set   VERSION B : x2, 4 positions par sens, sortie 80/20,
                      filtre ATR adaptatif (garde-fous 1 et 2)
  *_9_C_optimisee.set VERSION C : x2 au plus, baisse avec le drawdown (x1 a
                      10 %), renforts seulement si l Ichimoku M5 ne s y oppose
                      pas, plafond = 4 crans de C, sortie 80/20
  *_10_D_lots_fixes.set VERSION D : l original avec des lots fixes par cran
                      0,01 / 0,05 / 0,1 / 0,3 / 0,6 / 1 (6 positions par sens)
  *_11 a _14        9. detecteur de mouvement fort (aucune entree 30 min) :
                    impulsion seule, volume seul, compression seule, les trois
  *_15 a _18        10. canal de la TF superieure : sortie M5, bordure M5,
                    les deux en M3, les deux en M5
  *_19 / _20 / _21  11. journee trop grande, 12. spread, 13. ADX M5 >= 30
  *_22_quatre       10 (M5) + 11 + 12 + 13 ensemble
  *_23 a _31        grille ecart entre renforts (1, 2, 3 ATR) x lots
                    (x2, x1,5, lots fixes de la version D)
  *_32 / _33        14. canal gardien : meme TF, periode = 1,5 x et 2 x celle
                    de l utilisateur ; prix dehors = aucune entree ni renfort
  *_34              l exemple de l utilisateur : canal 80, gardien 120
  *_35              gardien 200 (le canal P200 de sa capture du 12 decembre)
  *_36              15. SL panier proportionnel aux lots ouverts
  *_37              gardien 200 + SL panier proportionnel

Les valeurs sont ECRITES ICI, avant de voir le moindre resultat, et ne se
reglent pas ensuite : regler un garde-fou sur la periode qu on mesure revient
a lui faire apprendre le passe.
  - volatilite de reference : 500 bougies de la TF du canal
  - multiplicateur plancher 1,0 ; renforts minimum 2
  - Ichimoku 9/26/52 en M5, ne bloque que les renforts (pas la 1re position)
  - plafond d exposition = somme des 4 premiers crans d UN sens
  - arret d urgence a 10 % de drawdown d equity
  - verrou de bascule : 1 h, sans zone morte (la regle telle que demandee)
  - mouvement fort : 3 ATR M1 en 5 min, volume x3, Bollinger M5 dans les 5 %
    les plus etroits de 100 bougies ; reference 60 M1 ; pause 30 min
  - canal TF sup : M5 (et M3), meme periode et largeur que le canal du robot ;
    « colle » = au-dessus de 90 % de la largeur, retour au milieu (50 %)
  - journee : 1,5 x l ecart moyen de 20 jours ; spread x3 ; ADX(14) M5 >= 30
"""
import argparse
import io
import math
import os
import sys

GARDE = {
    'InpMultAdaptAtr': 'false', 'InpVolRefBars': '500', 'InpMultMin': '1.0',
    'InpRenfortsVol': 'false', 'InpRenfortsMin': '2',
    'InpIchiFiltre': 'false', 'InpIchiFiltreTF': '5', 'InpIchiFiltre1re': 'false',
    'InpExpoMaxLots': '0.0', 'InpDDUrgencePct': '0.0', 'InpDDReprise': 'false',
    'InpVerrouBascule': 'false', 'InpVerrouHeures': '1.0', 'InpVerrouSeuilDeg': '0.0',
    'InpMultDD': 'false', 'InpMultDDPct': '10.0',
    'InpLotsFixes': '',
    'InpFortImpuls': 'false', 'InpFortImpulsBars': '5', 'InpFortImpulsAtr': '3.0',
    'InpFortVolume': 'false', 'InpFortVolumeX': '3.0',
    'InpFortCompression': 'false', 'InpFortCompBars': '100', 'InpFortCompPct': '5.0',
    'InpFortRefBars': '60', 'InpFortMinutes': '30',
    'InpSupSortie': 'false', 'InpSupBord': 'false', 'InpSupTF': '5',
    'InpSupBordPct': '90.0', 'InpSupRetourPct': '50.0',
    'InpJourneeMax': 'false', 'InpJourneeX': '1.5', 'InpJourneeJours': '20',
    'InpSpreadPause': 'false', 'InpSpreadX': '3.0',
    'InpAdxPause': 'false', 'InpAdxTF': '5', 'InpAdxLen': '14', 'InpAdxSeuil': '30.0',
    'InpCanal2Per': '0', 'InpCanal2Dev': '2.0', 'InpCanal2Pct': '100.0', 'InpStopProp': 'false',
    'InpRsiH4Filtre': 'false', 'InpRsiH4Haut': '70.0', 'InpRsiH4Bas': '30.0',
}
# Sortie 80/20 : 80 % du cote ferme au retour a la mediane, 20 % de runner au
# break-even (mode 0 de la V2). Les sorties qui la remplaceraient sont coupees.
SORTIE_80_20 = {'InpModeSortie': '0', 'InpPartMediane': '80.0', 'InpBEapresPartiel': 'true',
                'InpSortieSimple': 'false', 'InpIchiSortie': '0'}
# Versions B et C (demande du 11 decembre). C garde la base de B (x2, 4
# positions) pour que l ecart B / C ne vienne QUE des filtres.
VERSION_B = dict(SORTIE_80_20, InpLotMult='2.0', InpMaxParSens='4',
                 InpMultAdaptAtr='true', InpRenfortsVol='true')
VERSION_C = dict(SORTIE_80_20, InpLotMult='2.0', InpMaxParSens='4',
                 InpMultDD='true', InpIchiFiltre='true')
# Version D (demande du 11 decembre) : l original, mais des lots FIXES par cran.
LOTS_D = '0.01,0.05,0.1,0.3,0.6,1'
VERSION_D = dict(InpLotsFixes=LOTS_D, InpMaxParSens=str(len(LOTS_D.split(','))))
# Grille ecart x lots (demande du 12 decembre) : un plus grand ecart entre les
# renforts (le seul levier deja PROUVE, registre 24.3) avec des lots qui
# grossissent moins. Le reste = l original de l utilisateur.
ECARTS = ('1.0', '2.0', '3.0')
LOTS_GRILLE = (('x2', {'InpLotMult': '2.0'}),
               ('x1p5', {'InpLotMult': '1.5'}),
               ('fixes', VERSION_D))
DD_URGENCE = 10.0
CRANS_EXPO = 4


def lire_set(p):
    raw = open(p, 'rb').read()
    if raw[:2] in (b'\xff\xfe', b'\xfe\xff'):
        txt = raw.decode('utf-16')
    else:
        txt = raw.decode('utf-8-sig', errors='replace')
    out = []
    for ligne in txt.splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith(';') or '=' not in ligne:
            continue
        k, v = ligne.split('=', 1)
        out.append((k.strip(), v.split('||')[0].strip()))
    return out


def lot_cran(cfg, k):
    """Meme formule que LotCran() a volatilite habituelle (pas de 0,01 lot)."""
    base = float(cfg.get('InpLotBase', '0.01'))
    inc = float(cfg.get('InpLotIncrement', '0.01'))
    mult = float(cfg.get('InpLotMult', '1.0'))
    lot = (base + inc * k) * mult ** k
    return max(0.01, math.floor(lot / 0.01 + 1e-9) * 0.01)


def plafond_expo(cfg):
    n = min(CRANS_EXPO, int(float(cfg.get('InpMaxParSens', '20'))))
    return round(sum(lot_cran(cfg, k) for k in range(n)), 2)


def variantes(cfg):
    expo = plafond_expo(cfg)
    un = {
        '0_sans': {},
        '1_mult': {'InpMultAdaptAtr': 'true'},
        '2_renforts': {'InpRenfortsVol': 'true'},
        '3_ichi': {'InpIchiFiltre': 'true'},
        '4_expo': {'InpExpoMaxLots': '%.2f' % expo},
        '5_urgence': {'InpDDUrgencePct': '%.1f' % DD_URGENCE},
    }
    tous = {}
    for d in un.values():
        tous.update(d)
    un['6_tous'] = tous
    # demande du 11 decembre : apres une bascule du canal, une heure dans le nouveau sens seulement
    un['7_verrou'] = {'InpVerrouBascule': 'true'}
    un['8_B_moderee'] = dict(VERSION_B)
    c = dict(VERSION_C)
    c['InpExpoMaxLots'] = '%.2f' % plafond_expo(dict(cfg, **VERSION_C))
    un['9_C_optimisee'] = c
    un['10_D_lots_fixes'] = dict(VERSION_D)
    # demande du 12 decembre : mouvement fort -> aucune entree pendant 30 min
    un['11_fort_impulsion'] = {'InpFortImpuls': 'true'}
    un['12_fort_volume'] = {'InpFortVolume': 'true'}
    un['13_fort_compression'] = {'InpFortCompression': 'true'}
    un['14_fort_tous'] = {'InpFortImpuls': 'true', 'InpFortVolume': 'true', 'InpFortCompression': 'true'}
    # demande du 12 decembre (suite) : canal de la TF superieure, journee, spread, ADX
    un['15_sup_sortie_m5'] = {'InpSupSortie': 'true'}
    un['16_sup_bord_m5'] = {'InpSupBord': 'true'}
    un['17_sup_tous_m3'] = {'InpSupSortie': 'true', 'InpSupBord': 'true', 'InpSupTF': '3'}
    un['18_sup_tous_m5'] = {'InpSupSortie': 'true', 'InpSupBord': 'true'}
    un['19_journee'] = {'InpJourneeMax': 'true'}
    un['20_spread'] = {'InpSpreadPause': 'true'}
    un['21_adx'] = {'InpAdxPause': 'true'}
    un['22_quatre'] = {'InpSupSortie': 'true', 'InpSupBord': 'true', 'InpJourneeMax': 'true',
                       'InpSpreadPause': 'true', 'InpAdxPause': 'true'}
    n = 23
    for nom_lot, d_lot in LOTS_GRILLE:
        for e in ECARTS:
            un['%d_e%s_%s' % (n, e.replace('.', 'p'), nom_lot)] = dict(d_lot, InpEcartMinAtr=e)
            n += 1
    # 14. canal gardien (demande du 12 decembre) : meme TF, periode plus longue.
    # Valeurs relatives a la periode de l utilisateur, plus l exemple qu il a donne.
    per = int(float(cfg.get('InpCanalPeriode', '120')))
    un['32_gardien_x1p5'] = {'InpCanal2Per': str(int(round(per * 1.5)))}
    un['33_gardien_x2'] = {'InpCanal2Per': str(per * 2)}
    un['34_canal80_gardien120'] = {'InpCanalPeriode': '80', 'InpCanal2Per': '120'}
    # capture de l utilisateur (12 decembre) : SL panier quand le prix est sorti du canal
    # P200 de son graphique BTCUSD M1 (canal P100 dedans) : gardien 200, son canal tel quel
    un['35_gardien200'] = {'InpCanal2Per': '200'}
    # 12 decembre : le proprietaire refuse de choisir 160 parmi trois periodes et
    # demande les deux crans manquants, pour voir si la reponse est une COURBE ou
    # un optimum de bord -- la premiere des trois signatures de la section 27.
    un['38_gardien140'] = {'InpCanal2Per': '140'}
    un['39_gardien180'] = {'InpCanal2Per': '180'}
    # 15. SL panier proportionnel aux lots ouverts, seul puis avec le gardien 200
    un['36_stop_prop'] = {'InpStopProp': 'true'}
    un['37_gardien200_stop_prop'] = {'InpCanal2Per': '200', 'InpStopProp': 'true'}
    # 16. filtre RSI H4 (signal de la section 23), seul puis avec le gardien 200
    un['38_rsi_h4'] = {'InpRsiH4Filtre': 'true'}
    un['39_rsi_h4_gardien200'] = {'InpRsiH4Filtre': 'true', 'InpCanal2Per': '200'}
    # simulateur (registre, section 31, NON calibre) : periode 200 / 300 du canal, meilleure
    # sur 2025 ET 2026 avec les deux bases calmes. A verifier ici, en ticks reels.
    x15 = {'InpLotMult': '1.5', 'InpMaxParSens': '4'}
    un['40_x15_4pos'] = dict(x15)
    un['41_x15_4pos_p200'] = dict(x15, InpCanalPeriode='200')
    un['42_x15_4pos_p300'] = dict(x15, InpCanalPeriode='300')
    un['43_D_p200'] = dict(VERSION_D, InpCanalPeriode='200')
    un['44_D_p300'] = dict(VERSION_D, InpCanalPeriode='300')
    return un


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--set', required=True, help='.set des reglages reels (V2)')
    ap.add_argument('--sortie', required=True, help='prefixe des .set a ecrire')
    ap.add_argument('--base', default='', help='variante qui sert de NOUVELLE base a toutes les autres (ex. 25_e3p0_x2)')
    ap.add_argument('--seulement', default='', help='numeros des variantes a ecrire, ex. 0,3,35 (vide = toutes)')
    a = ap.parse_args(argv)
    paires = lire_set(a.set)
    cfg = dict(paires)
    if 'InpMaxParSens' not in cfg or 'InpLotMult' not in cfg:
        print('REFUSE : ce .set ne vient pas de CANAL_SCALP_GRID_V2 (InpMaxParSens / InpLotMult absents).')
        return 1
    for k in GARDE:
        if k in cfg:
            print('REFUSE : %s est deja dans le .set : il faut partir des reglages de la V2.' % k)
            return 1
    garde_base = dict(GARDE)
    if a.base:
        # « 25_e3p0_x2+35_gardien200 » : les variantes sont empilees dans l ordre
        print('NOUVELLE BASE : %s (appliquee a toutes les variantes)' % a.base)
        for nom in a.base.split('+'):
            tout = variantes(cfg)
            if nom not in tout:
                print('REFUSE : variante de base inconnue : %s' % nom)
                return 1
            for k, v in tout[nom].items():
                if k in GARDE:
                    garde_base[k] = v
                else:
                    print('    %s : %s  ->  %s' % (k, cfg.get(k), v))
                    cfg[k] = v
            print('    + %s : %s' % (nom, ', '.join('%s=%s' % kv for kv in tout[nom].items()) or '-'))
        paires = [(k, cfg[k]) for k, _ in paires]
    garder = set(x.strip() for x in a.seulement.split(',') if x.strip())
    n = int(float(cfg['InpMaxParSens']))
    print('Reglages de l utilisateur : mult %s, %d positions max par sens, ecart %s ATR'
          % (cfg['InpLotMult'], n, cfg.get('InpEcartMinAtr', '?')))
    print('  lots par cran : ' + ' '.join('%d:%.2f' % (k + 1, lot_cran(cfg, k)) for k in range(min(n, 12))))
    print('  plafond d exposition fige = %d premiers crans = %.2f lots' % (min(CRANS_EXPO, n), plafond_expo(cfg)))
    for nom, d in variantes(cfg).items():
        if garder and nom.split('_')[0] not in garder:
            continue
        g = dict(garde_base)
        g.update((k, v) for k, v in d.items() if k in GARDE)
        base = dict((k, v) for k, v in d.items() if k not in GARDE)
        inconnus = [k for k in base if k not in cfg]
        if inconnus:
            print('REFUSE : %s absent(s) des reglages de la V2.' % ', '.join(inconnus))
            return 1
        lignes = ['%s=%s' % (k, base.get(k, v)) for k, v in paires] + ['%s=%s' % (k, g[k]) for k in GARDE]
        for k in sorted(base):
            if base[k] != cfg[k]:
                print('    %s : %s  ->  %s' % (k, cfg[k], base[k]))
        p = '%s_%s.set' % (a.sortie, nom)
        io.open(p, 'w', encoding='ascii', errors='replace', newline='\r\n').write('\n'.join(lignes) + '\n')
        print('  ECRIT %s  %s' % (os.path.basename(p), ', '.join('%s=%s' % kv for kv in d.items()) or '(aucun garde-fou)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
