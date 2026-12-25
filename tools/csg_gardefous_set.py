#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Les sept garde-fous testes UN PAR UN sur une echelle de lots donnee.

Le 8e garde-fou de la V2G -- les lots fixes -- n est pas teste ici : il EST
la base. Les sept autres sont des filtres ou des plafonds qui se posent
par-dessus, donc on peut leur attribuer un ecart en appariant : memes lots,
memes fenetres, un seul garde-fou de difference a la fois.

Pourquoi recommencer. Les 22 passes du 11 decembre les ont deja mesures,
mais sur la grille x3 a six crans avec 10 000 $ : les onze variantes
finissaient entre 90 et 102 % de drawdown, compte liquide. On ne voit pas
l effet d un filtre d entree sur un robot qui meurt de marge de toute
facon. Sur une echelle qui survit, ils deviennent jugeables.

ATTENTION, COMPARAISONS MULTIPLES. Sept tests sur les memes donnees : si on
retient simplement "celui qui gagne", on retient du bruit environ une fois
sur trois. Un garde-fou n est retenu que s il tient sur les DEUX moities
disjointes de la periode, chacune jugee a part. C est ecrit avant d avoir vu
un seul resultat.
"""
import argparse
import os
import re

# un dict par garde-fou : ce qu il change, et rien d autre
GARDES = [
    ('0_base',     {}),
    ('1_multatr',  {'InpMultAdaptAtr': 'true', 'InpMultMin': '1.0'}),
    ('2_renforts', {'InpRenfortsVol': 'true', 'InpRenfortsMin': '2'}),
    ('3_ichi',     {'InpIchiFiltre': 'true', 'InpIchiFiltreTF': '5', 'InpIchiFiltre1re': 'false'}),
    ('4_expo',     {'InpExpoMaxLots': 'AUTO'}),          # AUTO = 60 % du total de l echelle
    ('5_urgence',  {'InpDDUrgencePct': '10.0', 'InpDDReprise': 'false'}),
    ('6_verrou',   {'InpVerrouBascule': 'true', 'InpVerrouHeures': '1.0', 'InpVerrouSeuilDeg': '0.0'}),
    ('7_multdd',   {'InpMultDD': 'true', 'InpMultDDPct': '10.0'}),
    ('8_tous',     {'InpMultAdaptAtr': 'true', 'InpMultMin': '1.0',
                    'InpRenfortsVol': 'true', 'InpRenfortsMin': '2',
                    'InpIchiFiltre': 'true', 'InpIchiFiltreTF': '5',
                    'InpExpoMaxLots': 'AUTO',
                    'InpDDUrgencePct': '10.0',
                    'InpVerrouBascule': 'true', 'InpVerrouHeures': '1.0',
                    'InpMultDD': 'true', 'InpMultDDPct': '10.0'}),
]


def lire_set(p):
    raw = open(p, 'rb').read()
    txt = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8', 'replace')
    return [(m.group(1), m.group(2)) for m in
            (re.match(r'^(Inp\w+)=(.*)$', l) for l in txt.replace('\r', '').split('\n')) if m]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--set', required=True, help='.set de l echelle retenue (deja InpLotsFixes)')
    ap.add_argument('--sortie', required=True, help='prefixe des .set a ecrire')
    a = ap.parse_args(argv)
    paires = lire_set(a.set)
    cfg = dict(paires)
    lots = cfg.get('InpLotsFixes', '')
    if not lots:
        print('REFUSE : ce .set n a pas d echelle de lots (InpLotsFixes vide).')
        return 1
    total = sum(float(x) for x in lots.split(','))
    auto = '%.2f' % (total * 0.6)
    print('Echelle de base : %s  (total %.2f BTC)' % (lots, total))
    print('Plafond d exposition AUTO = 60 %% du total = %s BTC' % auto)
    for nom, chg in GARDES:
        d = {k: (auto if v == 'AUTO' else v) for k, v in chg.items()}
        p = '%s_%s.set' % (a.sortie, nom)
        with open(p, 'w', encoding='utf-8', newline='\r\n') as f:
            vus = set()
            for k, v in paires:
                f.write('%s=%s\n' % (k, d.get(k, v)))
                vus.add(k)
            for k, v in d.items():
                if k not in vus:
                    f.write('%s=%s\n' % (k, v))
        print('  ECRIT %-26s %s' % (os.path.basename(p),
                                    ', '.join('%s=%s' % kv for kv in sorted(d.items())) or '(rien : la base)'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
