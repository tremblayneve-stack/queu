#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""La question principale, posee au NAS100 et decoupee par annee.

    python tools/coeur_nas.py <fichier_shadow.csv> [etiquette]

L'etiquette nomme la population de la strategie ("retours dans le canal" en
mode retour au canal, "touches de FVG en tendance" en mode continuation). Elle
ne change AUCUN calcul : elle evite seulement de lire un tableau qui annonce
des retours au canal alors qu'il contient autre chose.

Meme methode que tools/coeur.py -- dont ce script reprend la logique en la
vectorisant, parce que le bootstrap en Python pur sur 26 000 lignes prend des
minutes pour un resultat identique a la 3e decimale.

LA METHODE, ET POURQUOI ELLE EST LA SEULE HONNETE

Le fichier des trades fictifs suit DEUX populations avec la MEME regle fixe
(+2,2 R / -1 R / 24 bougies) et le MEME calcul de stop :
  - les RETOURS du prix dans le canal, qu'ils aient ete pris ou refuses ;
  - des entrees au HASARD, une bougie sur six, direction tiree d'un hachage.

Comparer la strategie a ZERO ne prouve rien : sur un marche qui monte, acheter
au hasard gagne. La seule reference qui vaille est le hasard suivi par la meme
regle. L'ecart est apparie PAR HEURE DE NEW YORK : les deux populations ne se
repartissent pas pareil dans la journee, et le NAS100 ne bouge pas de la meme
facon a 10:00 et a 15:00.

DEUX LECTURES, ET ELLES NE DISENT PAS LA MEME CHOSE
  - BRUT : la question de structure. Le retour au canal arrive-t-il dans des
    endroits ou le prix va plus loin dans un sens que dans l'autre ?
  - NET (spread retire) : la question pratique. Reste-t-il quelque chose une
    fois le cout paye ?
Un changement de largeur de canal change le stop, donc la valeur de 1 R en
points, donc le poids relatif du spread. Les questions de STRUCTURE se jugent
sur le brut.
"""
import csv
import sys
import collections
import numpy as np

ALEA = np.random.default_rng(20261201)
N_BOOT = 20000


def charge(chemin):
    pops = collections.defaultdict(list)
    for x in csv.DictReader(open(chemin, encoding='utf-8-sig'), delimiter=';'):
        try:
            rp = float(x['r_pts'])
            if rp <= 0:
                continue
            o = (int(x['touch_ny'][11:13]),                              # heure NY
                 float(x['r_final']),                                    # brut
                 float(x['r_final']) - float(x['spread_pts']) / rp,      # net
                 x['touch_ny'][:4])                                      # annee
        except (ValueError, KeyError):
            continue
        pops['HASARD' if x['code'] == 'HASARD' else 'CANAL'].append(o)
    return pops


def ic(v):
    if len(v) < 3:
        return (float('nan'), float('nan'))
    a = np.asarray(v, float)
    m = a[ALEA.integers(0, a.size, size=(N_BOOT, a.size))].mean(axis=1)
    return (float(np.quantile(m, .025)), float(np.quantile(m, .975)))


def ecart_apparie(a, b, col):
    """Ecart de moyenne, la repartition horaire de b ramenee a celle de a."""
    ga, gb = collections.defaultdict(list), collections.defaultdict(list)
    for x in a:
        ga[x[0]].append(x[col])
    for x in b:
        gb[x[0]].append(x[col])
    com = [h for h in ga if h in gb and len(ga[h]) >= 2 and len(gb[h]) >= 2]
    if not com:
        return float('nan'), 0
    na = sum(len(ga[h]) for h in com)
    return sum(len(ga[h]) / na * (np.mean(ga[h]) - np.mean(gb[h])) for h in com), na


def ic_ecart(a, b, col):
    """IC de l'ecart apparie : on retire les deux populations par heure, pour
    que l'incertitude des deux cotes compte."""
    ga, gb = collections.defaultdict(list), collections.defaultdict(list)
    for x in a:
        ga[x[0]].append(x[col])
    for x in b:
        gb[x[0]].append(x[col])
    com = [h for h in ga if h in gb and len(ga[h]) >= 2 and len(gb[h]) >= 2]
    if not com:
        return (float('nan'), float('nan'))
    na = sum(len(ga[h]) for h in com)
    poids = {h: len(ga[h]) / na for h in com}
    arr = {h: (np.asarray(ga[h], float), np.asarray(gb[h], float)) for h in com}
    out = np.zeros(N_BOOT)
    for h in com:
        A, B = arr[h]
        ma = A[ALEA.integers(0, A.size, size=(N_BOOT, A.size))].mean(axis=1)
        mb = B[ALEA.integers(0, B.size, size=(N_BOOT, B.size))].mean(axis=1)
        out += poids[h] * (ma - mb)
    return (float(np.quantile(out, .025)), float(np.quantile(out, .975)))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    pops = charge(sys.argv[1])
    canal, hasard = pops['CANAL'], pops['HASARD']
    etiq = sys.argv[2] if len(sys.argv) > 2 else 'retours dans le canal'

    print('=' * 110)
    print('LA QUESTION PRINCIPALE : %s -- bat-elle le hasard ?' % etiq)
    print('=' * 110)
    print('  %s : %d | entrees au hasard : %d' % (etiq, len(canal), len(hasard)))
    if not canal or not hasard:
        print('  population manquante : rien a comparer.')
        return 1

    for nom, col in (('BRUT (question de structure)', 1), ('NET, spread retire (question pratique)', 2)):
        print()
        print('  --- %s ---' % nom)
        for nom2, pop in ((etiq[:24], canal), ('entrees au hasard', hasard)):
            v = [x[col] for x in pop]
            lo, hi = ic(v)
            print('    %-24s %6d  moyenne %+7.4f R  IC [%+.4f ; %+.4f]'
                  % (nom2, len(v), float(np.mean(v)), lo, hi))
        e, n = ecart_apparie(canal, hasard, col)
        lo, hi = ic_ecart(canal, hasard, col)
        verdict = ('AVANTAGE' if lo > 0 else ('DESAVANTAGE' if hi < 0 else 'AUCUN AVANTAGE MESURABLE'))
        print('    %-24s         ecart   %+7.4f R  IC [%+.4f ; %+.4f]  -> %s'
              % ('APPARIE PAR HEURE NY', e, lo, hi, verdict))

    print()
    print('=' * 110)
    print('ANNEE PAR ANNEE -- le marche change, et il faut le voir')
    print('=' * 110)
    annees = sorted({x[3] for x in canal} | {x[3] for x in hasard})
    print('  %-6s %8s %8s  %-30s  %-30s' % ('annee', 'strategie', 'hasard', 'ecart BRUT', 'ecart NET'))
    for an in annees:
        c = [x for x in canal if x[3] == an]
        h = [x for x in hasard if x[3] == an]
        if len(c) < 30 or len(h) < 30:
            print('  %-6s %8d %8d  (effectifs trop faibles)' % (an, len(c), len(h)))
            continue
        eb, _ = ecart_apparie(c, h, 1)
        lb, hb = ic_ecart(c, h, 1)
        en, _ = ecart_apparie(c, h, 2)
        ln, hn = ic_ecart(c, h, 2)
        print('  %-6s %8d %8d  %+7.4f [%+.4f ; %+.4f]  %+7.4f [%+.4f ; %+.4f]'
              % (an, len(c), len(h), eb, lb, hb, en, ln, hn))
    print()
    print('  Un intervalle qui contient zero veut dire : indistinguable du hasard.')
    print('  Avec ces effectifs, une annee ne peut montrer qu un ecart grossier ;')
    print('  ne pas prendre le signe d une seule annee pour une tendance.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
