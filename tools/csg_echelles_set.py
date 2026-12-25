#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fabrique un .set par ECHELLE DE LOTS, a partir des reglages reels de la V2.

Tout le reste des reglages de l utilisateur est conserve tel quel -- sa sortie
simple, son partiel a 80 %, son SL a mi-chemin suiveur, son canal. Seuls les
lots changent, via InpLotsFixes, qui debranche la formule du multiplicateur.
C est la seule facon d attribuer un ecart aux lots et a rien d autre.

Valeurs FIGEES avant toute mesure. Les six echelles sont choisies pour tenir
dans un compte de 500 $ : exposition totale de 0,06 a 0,40 BTC, contre 20,05
pour la grille x3 actuelle, qui demanderait 19 fois le depot en marge.

LES TROIS SEUILS EN DOLLARS SONT MIS A L ECHELLE, et il faut le faire.
InpStopPanierUSD, InpVerrouDeclUSD et InpVerrouPlancherUSD sont en dollars
absolus. Regles pour une grille de 20,05 BTC, ils valent 3 000 $, 800 $ et
100 $, soit un coupe-circuit a 150 points et un verrou de gain qui s arme a
40 points : tous deux atteignables. Recopies tels quels sur une echelle de
0,12 BTC, le coupe-circuit demanderait 25 000 points et le verrou 6 667 :
aucun des deux ne se declencherait jamais. On mesurerait alors un robot sans
coupe-circuit NI verrou de gain -- et la section 52 du registre a montre que
retirer son frein ruine le compte en 22 jours. On multiplie donc les trois
par (total de l echelle / total en direct), ce qui conserve exactement la
meme geometrie de protection, en POINTS, sur toutes les echelles.
"""
import argparse
import os
import re

ECHELLES = [
    ('plat_6',     '0.01,0.01,0.01,0.01,0.01,0.01'),
    ('douce_6',    '0.01,0.01,0.02,0.02,0.03,0.03'),
    ('lineaire_6', '0.01,0.02,0.03,0.04,0.05,0.06'),
    ('fibo_6',     '0.01,0.02,0.03,0.05,0.08,0.13'),
    ('x2_5',       '0.01,0.02,0.04,0.08,0.16'),
    ('x3_4',       '0.01,0.03,0.09,0.27'),
]


def lire_set(p):
    raw = open(p, 'rb').read()
    txt = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8', 'replace')
    out = []
    for l in txt.replace('\r', '').split('\n'):
        m = re.match(r'^(Inp\w+)=(.*)$', l)
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def total_direct(cfg):
    """Exposition totale de la grille de l utilisateur, depuis ses propres reglages."""
    base = float(cfg.get('InpLotBase', '0.01'))
    inc = float(cfg.get('InpLotIncrement', '0.0'))
    mult = float(cfg.get('InpLotMult', '1.0'))
    n = int(float(cfg.get('InpMaxParSens', '6')))
    pas = float(cfg.get('InpLotPas', '0.01')) or 0.01
    t = 0.0
    for k in range(n):
        l = (base + inc * k) * (mult ** k)
        l = max(pas, round(l / pas) * pas)
        t += l
    return t


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--set', required=True, help='.set des reglages reels (V2)')
    ap.add_argument('--sortie', required=True, help='prefixe des .set a ecrire')
    a = ap.parse_args(argv)
    paires = lire_set(a.set)
    cfg = dict(paires)
    if 'InpLotMult' not in cfg or 'InpMaxParSens' not in cfg:
        print('REFUSE : ce .set ne vient pas de CANAL_SCALP_GRID_V2.')
        return 1
    print('Reglages conserves : canal TF%s/%s, sortie simple=%s, part mediane=%s, SL mi-chemin=%s'
          % (cfg.get('InpCanalTF', '?'), cfg.get('InpCanalPeriode', '?'),
             cfg.get('InpSortieSimple', '?'), cfg.get('InpSortiePartMed', '?'),
             cfg.get('InpSLmiChemin', '?')))
    direct = total_direct(cfg)
    SEUILS = ('InpStopPanierUSD', 'InpVerrouDeclUSD', 'InpVerrouPlancherUSD')
    print('Exposition de sa grille en direct : %.2f BTC' % direct)
    print('Seuils en dollars, mis a l echelle pour garder la meme geometrie en points :')
    for k in SEUILS:
        v = float(cfg.get(k, '0'))
        print('  %-22s %8.2f $ en direct  ->  %.0f points' % (k, v, (v / direct) if direct else 0))
    for nom, lots in ECHELLES:
        n = len(lots.split(','))
        tot = sum(float(x) for x in lots.split(','))
        d = dict(InpLotsFixes=lots, InpMaxParSens=str(n))
        if direct > 0:
            r = tot / direct
            for k in SEUILS:
                v = float(cfg.get(k, '0'))
                if v > 0:
                    d[k] = '%.2f' % (v * r)
        p = '%s_%s.set' % (a.sortie, nom)
        with open(p, 'w', encoding='utf-8', newline='\r\n') as f:
            vus = set()
            for k, v in paires:
                f.write('%s=%s\n' % (k, d.get(k, v)))
                vus.add(k)
            for k, v in d.items():
                if k not in vus:
                    f.write('%s=%s\n' % (k, v))
        print('  ECRIT %-24s %-32s total %.2f BTC | stop %s $ verrou %s $'
              % (os.path.basename(p), lots, tot,
                 d.get('InpStopPanierUSD', '-'), d.get('InpVerrouDeclUSD', '-')))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
