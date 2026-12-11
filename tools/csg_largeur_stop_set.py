#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""La largeur du coupe-circuit, exprimee en POINTS de course adverse.

Le proprietaire a pose le compromis le 11 decembre, et il est exact :

  "plus le SL est large moins de chance qu il se declenche mais on perd gros
   quand il declenche. Si le SL est serre oui il se declenche plus souvent
   mais on perd moins a chaque fois et il peut ouvrir plus vite d autres
   positions qui peuvent faire du profit."

Les deux premiers effets sont de l arithmetique : ils sont vrais par
construction et ne meritent pas d etre mesures. Le TROISIEME ne l est pas.
Qu un panier solde tot libere la grille pour un panier suivant qui gagne,
c est une hypothese sur le prix, et elle peut etre fausse : le panier suivant
peut tout aussi bien perdre, et un stop serre peut sortir juste avant le
retour a la moyenne qui aurait sauve le panier.

Le produit des trois -- frequence x perte moyenne x ce que la grille fait du
temps libere -- est la seule quantite qui compte, et elle se mesure.

Le seuil est exprime en POINTS, pas en dollars, pour la raison de la section
49 : un seuil en argent absolu cesse de vouloir dire la meme chose des que la
taille change. 150 points est le reglage EN SERVICE (3000 $ sur 20.05 BTC).
"""
import argparse
import re

POINTS = (40, 80, 150, 300, 600, 0)   # 0 = aucun coupe-circuit, le temoin


def lire(p):
    raw = open(p, 'rb').read()
    t = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8', 'replace')
    return [(m.group(1), m.group(2)) for m in
            (re.match(r'^(Inp\w+)=(.*)$', l) for l in t.replace('\r', '').split('\n')) if m]


def total(cfg):
    base = float(cfg.get('InpLotBase', '0.01'))
    inc = float(cfg.get('InpLotIncrement', '0'))
    mu = float(cfg.get('InpLotMult', '1'))
    n = int(float(cfg.get('InpMaxParSens', '6')))
    pas = float(cfg.get('InpLotPas', '0.01')) or 0.01
    return sum(max(pas, round((base + inc * k) * mu ** k / pas) * pas) for k in range(n))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--set', required=True)
    ap.add_argument('--sortie', required=True)
    a = ap.parse_args(argv)
    paires = lire(a.set)
    cfg = dict(paires)
    btc = total(cfg)
    print('Grille en service : %.2f BTC | coupe-circuit actuel %s $ = %.0f points'
          % (btc, cfg.get('InpStopPanierUSD'), float(cfg.get('InpStopPanierUSD', 0)) / btc))
    print()
    for pts in POINTS:
        usd = 0.0 if pts == 0 else pts * btc
        nom = 'aucun' if pts == 0 else '%04d' % pts
        p = '%s_%s.set' % (a.sortie, nom)
        with open(p, 'w', encoding='utf-8', newline='\r\n') as f:
            for k, v in paires:
                f.write('%s=%s\n' % (k, ('%.2f' % usd) if k == 'InpStopPanierUSD' else v))
        marque = '  <- EN SERVICE' if pts == 150 else ('  <- temoin, aucun frein' if pts == 0 else '')
        print('  ECRIT %-34s %5s points = %9.2f $%s'
              % (p.split('\\')[-1].split('/')[-1], nom, usd, marque))
    print()
    print('%d cellules. Le temoin "aucun" doit PERDRE : la section 52 dit que' % len(POINTS))
    print('retirer le frein du CSG ruine le compte en 22 jours. S il ne perd pas,')
    print('la batterie est cassee et aucune cellule ne compte.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
