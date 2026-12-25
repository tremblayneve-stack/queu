#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Un .set par combinaison InpCanalTF x InpCanalPeriode, depuis ses reglages reels.

Prolonge la section 36, qui avait balaye InpCanalTF seul (1/5/15/30 croise avec
trois ecarts) et conclu qu aucune valeur n est positive sur les trois fenetres,
et la section 39, qui avait balaye InpCanalPeriode et trouve des inversions de
9 544 $ pour un meme reglage. Ici les deux axes sont croises, sur les MEMES
trois fenetres que la section 36, pour que les chiffres soient comparables.

Tout le reste de ses reglages est conserve : lots, sortie simple, partiel a
80 %, SL a mi-chemin suiveur, seuils en dollars. Seuls le TF et la periode
changent.
"""
import argparse
import os
import re

TFS = [1, 2, 3, 5, 10, 15]
PERIODES = [50, 80, 100, 150, 200]


def lire_set(p):
    raw = open(p, 'rb').read()
    txt = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8', 'replace')
    return [(m.group(1), m.group(2)) for m in
            (re.match(r'^(Inp\w+)=(.*)$', l) for l in txt.replace('\r', '').split('\n')) if m]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--set', required=True)
    ap.add_argument('--sortie', required=True)
    a = ap.parse_args(argv)
    paires = lire_set(a.set)
    cfg = dict(paires)
    if 'InpCanalTF' not in cfg or 'InpCanalPeriode' not in cfg:
        print('REFUSE : ce .set ne vient pas de CANAL_SCALP_GRID_V2.')
        return 1
    print('Reglages conserves : lots x%s sur %s crans, sortie simple=%s, SL mi-chemin=%s'
          % (cfg.get('InpLotMult', '?'), cfg.get('InpMaxParSens', '?'),
             cfg.get('InpSortieSimple', '?'), cfg.get('InpSLmiChemin', '?')))
    print('En service : TF %s periode %s' % (cfg['InpCanalTF'], cfg['InpCanalPeriode']))
    n = 0
    for tf in TFS:
        for per in PERIODES:
            d = {'InpCanalTF': str(tf), 'InpCanalPeriode': str(per)}
            p = '%s_tf%02d_p%03d.set' % (a.sortie, tf, per)
            with open(p, 'w', encoding='utf-8', newline='\r\n') as f:
                for k, v in paires:
                    f.write('%s=%s\n' % (k, d.get(k, v)))
            n += 1
    print('%d combinaisons ecrites : TF %s x periode %s'
          % (n, '/'.join(map(str, TFS)), '/'.join(map(str, PERIODES))))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
