#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Le garde-fou de pic contre la pause apres coupe-circuit, croises.

Le proprietaire demande, le 11 decembre : la regle de la section 53 -- une
bougie dont l etendue depasse trois fois la moyenne des cinquante -- amelirait-
elle le rendu si elle bloquait toute entree 30 minutes, et de meme apres un
coupe-circuit, sur plusieurs jeux de parametres ?

Trois choses a savoir avant de lire les resultats.

1. La pause apres coupe-circuit n existe PAS sur son 399 : InpCooldownH vaut
   0.0 et InpSLavantPause vaut 100. Les deux branches de son idee sont donc
   neuves, pas des ajustements.

2. La section 53 etablit que la SUITE est plus grande apres un pic -- plus
   volatile, et plus loin que la volatilite passee ne le laissait croire. Elle
   n etablit PAS que le panier aurait perdu. Or la grille gagne precisement en
   encaissant des courses : 123 paniers a +148 $. Il est donc parfaitement
   possible que ce garde-fou coupe des gains, et c est ce qu on mesure.

3. Deux dimensions croisees valent mieux que deux idees melangees : on saura
   lequel des deux freins agit, et s ils s additionnent.

  pic        : aucun | x3.0 pendant 30 min
  cooldown   : aucun | 0.5 h apres un coupe-circuit
  grilles    : la sienne (x3, 6 crans) | lots fixes (version D)

8 cellules. Le temoin est la cellule sans aucun des deux freins, qui doit
reproduire le chiffre deja connu de la grille correspondante.
"""
import argparse
import os
import re

PIC = (('pic0', {'InpPicAtrMult': '0.0'}),
       ('pic3', {'InpPicAtrMult': '3.0', 'InpPicPauseMin': '30', 'InpPicRefBars': '50'}))
COOL = (('cool0', {'InpCooldownH': '0.0', 'InpSLavantPause': '100'}),
        ('cool30', {'InpCooldownH': '0.5', 'InpSLavantPause': '1', 'InpFenetreSLh': '4.0'}))
GRILLES = (('g1x3', {'InpLotMult': '3.0', 'InpMaxParSens': '6', 'InpLotsFixes': ''}),
           ('g3fix', {'InpLotsFixes': '0.01,0.05,0.1,0.3,0.6,1', 'InpMaxParSens': '6'}))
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
    base = float(cfg.get('InpLotBase', '0.01')); inc = float(cfg.get('InpLotIncrement', '0'))
    mu = float(d.get('InpLotMult', cfg.get('InpLotMult', '1')))
    n = int(float(d.get('InpMaxParSens', cfg.get('InpMaxParSens', '6'))))
    pas = float(cfg.get('InpLotPas', '0.01')) or 0.01
    return sum(max(pas, round((base + inc * k) * mu ** k / pas) * pas) for k in range(n))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--set', required=True)
    ap.add_argument('--sortie', required=True)
    a = ap.parse_args(argv)
    paires = lire(a.set)
    cfg = dict(paires)
    ref = total({}, cfg)
    print('  reference : %.2f BTC | seuils cales dessus (section 49)' % ref)
    print()
    n = 0
    for gn, gd in GRILLES:
        for pn, pd in PIC:
            for cn, cd in COOL:
                d = dict(gd); d.update(pd); d.update(cd)
                r = total(d, cfg) / ref
                for k in SEUILS:
                    v = d.get(k, cfg.get(k))
                    if v is None: continue
                    try: f = float(v)
                    except ValueError: continue
                    if f > 0: d[k] = '%.2f' % (f * r)
                p = '%s_%s_%s_%s.set' % (a.sortie, gn, pn, cn)
                with open(p, 'w', encoding='utf-8', newline='\r\n') as f:
                    vus = set()
                    for k, v in paires:
                        f.write('%s=%s\n' % (k, d.get(k, v))); vus.add(k)
                    for k, v in d.items():
                        if k not in vus: f.write('%s=%s\n' % (k, v))
                n += 1
                print('  ECRIT %-36s %6.2f BTC | stop %9s $' % (os.path.basename(p), total(d, cfg), d.get('InpStopPanierUSD')))
    print()
    print('  %d cellules. Le temoin est g*_pic0_cool0 : il doit reproduire le' % n)
    print('  chiffre deja connu de sa grille. Sinon la batterie est cassee.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
