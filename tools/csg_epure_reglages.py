#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regle la version epuree de CANAL_SCALP_GRID_V2 EXACTEMENT comme le robot du demo.

Entree : les reglages du robot qui tourne, au choix
  - le fichier de graphique MT5 (chartNN.chr, ou MT5 enregistre les input) ;
  - ou un .set enregistre depuis l'onglet Parametres du robot (bouton Enregistrer).

Ce que fait l'outil :
  1. verifie que CHAQUE option retiree de la version epuree est NEUTRE sur le demo
     (ex. : sortie simple coupee, pas de filtre de pente). Si une seule est active,
     il REFUSE d'ecrire et la nomme : la version epuree ne ferait pas la meme chose ;
  2. verifie que chaque reglage garde existe bien dans les reglages du demo ;
  3. ecrit une copie de CANAL_SCALP_GRID_V2_EPURE.mq5 dont les valeurs par defaut
     sont celles du demo (numero magique compris), et la liste des valeurs changees.

Bibliotheque standard seulement.
"""
import argparse
import io
import os
import re
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
EPURE = os.path.join(os.path.dirname(ICI), 'MQL5', 'Experts', 'Crib', 'CANAL_SCALP_GRID_V2_EPURE.mq5')

# options retirees de la version epuree -> valeur qui les rend sans effet
NEUTRES = {
    'InpPenteMaxDeg': '0', 'InpBasculeDeg': '0', 'InpModeSortie': '0', 'InpCanalFige': 'false',
    'InpSLsatFibo': '0', 'InpSLsuiveur': 'false', 'InpSLposeInit': '0', 'InpRatchetMed': 'false',
    'InpModeRenfort': '0', 'InpCibleParUnite': '0', 'InpTrailPoints': '0', 'InpCloseVert': 'false',
    'InpIchiSortie': '0', 'InpFermSiPositif': 'false', 'InpFermTousVerts': 'false',
    'InpMedSiProfit': 'false', 'InpSLdollar': '0', 'InpTrailDollar': '0', 'InpSortieSimple': 'false',
    'InpDeclSLmaxRenfort': 'false',
}
# pause apres combien de SL panier : 0 ou 1 = apres chaque SL, comme la version epuree
# (la fenetre InpFenetreSLh n'a alors plus d'effet)
PAUSE_SL_MAX = 1
# reglages SANS EFFET quand les options ci-dessus sont neutres (ce sont leurs
# sous-reglages), ou qui ne touchent pas aux ordres (mesure) : ignores
SANS_EFFET = {
    'InpTracePaquets', 'InpFenetreSLh',
    'InpPeriodeRapide', 'InpPeriodeLente', 'InpJaugePeriode', 'InpBasculeSiPlat',   # bascule
    'InpCibleNetPanierUSD', 'InpNetGlobal', 'InpBNbMoyennes', 'InpBPartMoyennes',   # modes A / B
    'InpFiboNiveaux', 'InpReculFibo', 'InpSLinitFibo', 'InpFiboSL', 'InpSLarmeProfit',  # stops fibo
    'InpDeclProfit', 'InpBougiesConfirm', 'InpCloseVertBougies', 'InpPauseVertMin',   # renfort / verts
    'InpIchiTF', 'InpIchiTenkanN', 'InpIchiKijunN', 'InpIchiSenkouN', 'InpIchiPart',
    'InpIchiSiProfit',                                                               # sortie Ichimoku
    'InpVerrouDeclUSD', 'InpVerrouPlancherUSD', 'InpVerrouPente',                    # sortie simple
}


def lire_texte(p):
    brut = io.open(p, 'rb').read()
    if brut[:3] == b'\xef\xbb\xbf':
        return brut[3:].decode('utf-8', 'replace')
    if brut[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return brut.decode('utf-16', 'replace')
    try:
        return brut.decode('utf-8')
    except UnicodeDecodeError:
        return brut.decode('utf-16-le', 'replace')


def reglages(p):
    """{input: valeur} depuis un .chr (bloc <inputs>) ou un .set (k=v||...)."""
    txt = lire_texte(p)
    m = re.search(r'<inputs>(.*?)</inputs>', txt, re.S)
    lignes = (m.group(1) if m else txt).splitlines()
    out = {}
    for ligne in lignes:
        ligne = ligne.strip()
        if not ligne or ligne.startswith(';') or ligne.startswith('<') or '=' not in ligne:
            continue
        k, v = ligne.split('=', 1)
        k = k.strip()
        if re.match(r'^Inp\w+$', k):
            out[k] = v.split('||')[0].strip()
    return out


def norme(v):
    v = str(v).strip().strip('"')
    if v.lower() in ('true', 'false'):
        return v.lower()
    try:
        return '%.10g' % float(v)
    except ValueError:
        return v


def ecrire(texte, demo):
    """Remplace la valeur par defaut de chaque input par celle du demo."""
    changes = []

    def remp(m):
        debut, nom, egal, val = m.group(1), m.group(2), m.group(3), m.group(4).strip()
        nouv = norme(demo[nom]) if debut.split()[1] == 'bool' else demo[nom].strip()
        if norme(nouv) == norme(val):
            return m.group(0)
        changes.append((nom, val, nouv))
        return debut + nom + egal + nouv + ';'

    s = re.sub(r'^(\s*input\s+\w+\s+)(\w+)(\s*=\s*)([^;]+);', remp, texte, flags=re.M)
    return s, changes


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--reglages', required=True, help='chartNN.chr ou .set du robot du demo')
    ap.add_argument('--sortie', required=True, help='.mq5 a ecrire')
    a = ap.parse_args()

    demo = reglages(a.reglages)
    if not demo:
        sys.exit('ERREUR : aucun reglage Inp... trouve dans %s' % a.reglages)
    epure = lire_texte(EPURE)
    gardes = re.findall(r'^\s*input\s+(?!group)\w+\s+(\w+)\s*=', epure, re.M)

    manquants = [k for k in gardes if k not in demo]
    actives = [(k, demo[k]) for k in sorted(NEUTRES) if k in demo and norme(demo[k]) != norme(NEUTRES[k])]
    if 'InpSLavantPause' in demo and float(norme(demo['InpSLavantPause'])) > PAUSE_SL_MAX:
        actives.append(('InpSLavantPause', demo['InpSLavantPause']))
    inconnus = [k for k in demo if k not in gardes and k not in NEUTRES and k not in SANS_EFFET
                and k != 'InpSLavantPause']
    if manquants or actives or inconnus:
        print('REFUS : la version epuree ne ferait PAS la meme chose que le demo.')
        for k in manquants:
            print('  reglage absent du demo          : %s' % k)
        for k, v in actives:
            print('  option retiree mais ACTIVE      : %s = %s (neutre : %s)' % (k, v, NEUTRES.get(k, '1')))
        for k in inconnus:
            print('  reglage du demo inconnu ici     : %s = %s' % (k, demo[k]))
        sys.exit(1)

    s, changes = ecrire(epure, demo)
    with io.open(a.sortie, 'w', encoding='utf-8-sig', newline='\n') as f:
        f.write(s)
    print('OK : %d reglages gardes, toutes les options retirees sont neutres sur le demo.' % len(gardes))
    print('Valeurs reprises du demo (%d) :' % len(changes))
    for nom, av, ap_ in changes:
        print('  %-20s %10s -> %s' % (nom, av, ap_))
    print('Ecrit : %s' % a.sortie)


if __name__ == '__main__':
    main()
