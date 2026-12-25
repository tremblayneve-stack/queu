#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Trois grilles x deux sorties, plus B et C telles que publiees.

Le proprietaire a demande deux choses le 11 decembre : relancer avec la V2G
corrigee (celle qui declare enfin ses six reglages), et savoir si garder le
panier JUSQU A LA BORDURE OPPOSEE vaut mieux que son 80/20 a la mediane.

On croise donc, au lieu de tout changer a la fois :

  grilles                                      exposition totale
    G1  x3 sur 6 crans   (la sienne)                20.05 BTC
    G2  x2 sur 4 crans   (base de B et C)            0.49 BTC
    G3  lots fixes 0.01..1.00 (version D)            2.06 BTC

  sorties
    E1  80 % a la mediane, reste a la bordure, SL a mi-chemin suiveur
    E2  100 % a la bordure opposee, pas de partiel, donc pas de runner

Six cellules croisees : l ecart entre E1 et E2 est attribuable a la SORTIE
seule, a grille identique, ce que les 22 passes du matin ne permettaient pas.

Et deux cellules de reference, B et C exactement comme publiees, qui changent
plusieurs couches a la fois et ne sont donc comparables qu entre elles.
"""
import argparse
import os
import re

G = {
    'g1x3':  {'InpLotMult': '3.0', 'InpMaxParSens': '6', 'InpLotsFixes': ''},
    'g2x2':  {'InpLotMult': '2.0', 'InpMaxParSens': '4', 'InpLotsFixes': ''},
    'g3fix': {'InpLotsFixes': '0.01,0.05,0.1,0.3,0.6,1', 'InpMaxParSens': '6'},
}
E = {
    'e1med':  {'InpSortieSimple': 'true', 'InpSortiePartMed': '80.0',
               'InpSLmiChemin': 'true', 'InpSLsuiviCanal': 'true', 'InpSortieAucune': 'false'},
    'e2bord': {'InpSortieSimple': 'true', 'InpSortiePartMed': '0.0',
               'InpSLmiChemin': 'false', 'InpSLsuiviCanal': 'false', 'InpSortieAucune': 'false'},
}
# B et C telles que publiees : plusieurs couches changent a la fois
SORTIE_80_20 = {'InpModeSortie': '0', 'InpPartMediane': '80.0', 'InpBEapresPartiel': 'true',
                'InpSortieSimple': 'false', 'InpIchiSortie': '0'}
REF = {
    'refB': dict(SORTIE_80_20, InpLotMult='2.0', InpMaxParSens='4', InpLotsFixes='',
                 InpMultAdaptAtr='true', InpRenfortsVol='true'),
    'refC': dict(SORTIE_80_20, InpLotMult='2.0', InpMaxParSens='4', InpLotsFixes='',
                 InpMultDD='true', InpIchiFiltre='true'),
}


# Les trois seuils sont en DOLLARS ABSOLUS. Sur une grille dix ou quarante
# fois moins exposee, 3000 $ demande une course dix ou quarante fois plus
# grande, donc le coupe-circuit ne se declenche JAMAIS. Le proprietaire l a
# releve le 11 decembre. On les met donc a l echelle de l exposition, pour
# que chaque grille saute apres la MEME course en points.
SEUILS = ('InpStopPanierUSD', 'InpVerrouDeclUSD', 'InpVerrouPlancherUSD')


def lire(p):
    raw = open(p, 'rb').read()
    t = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8', 'replace')
    return [(m.group(1), m.group(2)) for m in
            (re.match(r'^(Inp\w+)=(.*)$', l) for l in t.replace('\r', '').split('\n')) if m]


def total(d, cfg):
    lf = d.get('InpLotsFixes', cfg.get('InpLotsFixes', ''))
    if lf:
        return sum(float(x) for x in lf.split(','))
    base = float(cfg.get('InpLotBase', '0.01'))
    inc = float(cfg.get('InpLotIncrement', '0'))
    mu = float(d.get('InpLotMult', cfg.get('InpLotMult', '1')))
    n = int(float(d.get('InpMaxParSens', cfg.get('InpMaxParSens', '6'))))
    pas = float(cfg.get('InpLotPas', '0.01')) or 0.01
    return sum(max(pas, round((base + inc * k) * mu ** k / pas) * pas) for k in range(n))


def reference(cfg):
    """L exposition de la grille EN SERVICE, a laquelle les seuils sont cales."""
    return total({}, cfg)


def ecrire(p, paires, d):
    with open(p, 'w', encoding='utf-8', newline='\r\n') as f:
        vus = set()
        for k, v in paires:
            f.write('%s=%s\n' % (k, d.get(k, v)))
            vus.add(k)
        for k, v in d.items():
            if k not in vus:
                f.write('%s=%s\n' % (k, v))


def echelle(d, cfg):
    """Cale les trois seuils en dollars sur l exposition de la cellule."""
    r = total(d, cfg) / reference(cfg)
    for k in SEUILS:
        v = d.get(k, cfg.get(k))
        if v is None:
            continue
        try:
            f = float(v)
        except ValueError:
            continue
        if f > 0:
            d[k] = '%.2f' % (f * r)
    return d


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--set', required=True)
    ap.add_argument('--sortie', required=True)
    a = ap.parse_args(argv)
    paires = lire(a.set)
    cfg = dict(paires)
    print('Canal conserve partout : TF%s periode %s dev %s | coupe-circuit %s $'
          % (cfg.get('InpCanalTF'), cfg.get('InpCanalPeriode'), cfg.get('InpCanalDev'),
             cfg.get('InpStopPanierUSD')))
    print()
    for gn, gd in G.items():
        for en, ed in E.items():
            d = dict(gd); d.update(ed)
            echelle(d, cfg)
            p = '%s_%s_%s.set' % (a.sortie, gn, en)
            ecrire(p, paires, d)
            print('  ECRIT %-28s %6.2f BTC | %s' % (os.path.basename(p), total(d, cfg),
                  '80 %% mediane + runner' if en == 'e1med' else '100 %% bordure opposee'))
    for rn, rd in REF.items():
        echelle(rd, cfg)
        p = '%s_%s.set' % (a.sortie, rn)
        ecrire(p, paires, rd)
        print('  ECRIT %-28s %6.2f BTC | version publiee (plusieurs couches)'
              % (os.path.basename(p), total(rd, cfg)))
    print()
    print('%d cellules. E1 contre E2 a grille egale = l ecart de la SORTIE seule.' % (len(G)*len(E)+len(REF)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
