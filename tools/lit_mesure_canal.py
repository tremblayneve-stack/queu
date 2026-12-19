#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lit MESURE_CANAL : la geometrie du canal, 30 combinaisons x 3 fenetres.

Ce qui compte n est pas le classement sur une fenetre -- c est qu il TIENNE
d une fenetre a l autre. Les sections 36 et 39 ont montre que le classement
en profit s inverse. On verifie donc ici, par Spearman sur les trois paires
de fenetres, si le classement geometrique tient mieux.
"""
import collections
import glob
import os
import re
import sys

CLES = ('dedans', 'touches', 'r5', 'r20', 'largeur', 'lspr', 'n')


def lis(dos):
    out = collections.OrderedDict()
    for d in sorted(glob.glob(os.path.join(dos, 'f*'))):
        log = os.path.join(d, 'MESURE_CANAL.log.txt')
        if not os.path.isfile(log):
            continue
        raw = open(log, 'rb').read()
        txt = raw.decode('utf-16-le', errors='replace') if raw[:2] != b'\xef\xbb\xbf' else raw.decode('utf-8-sig')
        vu = {}
        for m in re.finditer(r'MESURE_CANAL : M(\d+)\s+(\d+)\s+([\d.]+)%\s+([\d.]+)%\s+'
                             r'([+-][\d.]+)\s+([+-][\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)', txt):
            tf, per = int(m.group(1)), int(m.group(2))
            vu[(tf, per)] = dict(dedans=float(m.group(3)), touches=float(m.group(4)),
                                 r5=float(m.group(5)), r20=float(m.group(6)),
                                 largeur=float(m.group(7)), lspr=float(m.group(8)),
                                 n=int(m.group(9)))
        if vu:
            out[os.path.basename(d)] = vu
    return out


def spearman(a, b):
    """a et b : listes de valeurs appariees. Rend le rho des rangs."""
    def rangs(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            moy = (i + j) / 2.0 + 1
            for k in range(i, j + 1):
                r[o[k]] = moy
            i = j + 1
        return r
    ra, rb = rangs(a), rangs(b)
    n = len(a)
    if n < 3:
        return 0.0
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((ra[i] - ma) * (rb[i] - mb) for i in range(n))
    da = sum((x - ma) ** 2 for x in ra) ** 0.5
    db = sum((x - mb) ** 2 for x in rb) ** 0.5
    return num / (da * db) if da and db else 0.0


def main():
    dos = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\resultats\mesure_canal'
    par = lis(dos)
    if not par:
        print('Aucune mesure trouvee dans %s' % dos)
        return 1
    fen = list(par)
    communes = set(par[fen[0]])
    for f in fen[1:]:
        communes &= set(par[f])
    communes = sorted(communes)
    print()
    print('%d fenetre(s) : %s | %d combinaison(s) communes' % (len(fen), ', '.join(fen), len(communes)))
    print()
    print('  moyenne des %d fenetres -- "retour" = retour vers la mediane apres une touche,' % len(fen))
    print('  en ecarts-type ; POSITIF = le prix revient, ce sur quoi la grille parie.')
    print()
    print('  %-9s %8s %8s %9s %9s %10s %9s' % ('TF x per', 'dedans', 'touches', 'retour5',
                                               'retour20', 'largeur $', 'larg/spr'))
    print('  ' + '-' * 68)
    moy = {}
    for k in communes:
        v = {c: sum(par[f][k][c] for f in fen) / len(fen) for c in CLES}
        moy[k] = v
    for k in sorted(moy, key=lambda x: -moy[x]['r20']):
        v = moy[k]
        print('  M%-3d %-4d %7.1f%% %7.1f%% %+9.3f %+9.3f %10.1f %9.1f'
              % (k[0], k[1], v['dedans'], v['touches'], v['r5'], v['r20'], v['largeur'], v['lspr']))
    print()
    print('  TIENT-IL D UNE FENETRE A L AUTRE ? (Spearman sur les rangs)')
    for c in ('r20', 'r5', 'dedans', 'touches'):
        rr = []
        for i in range(len(fen)):
            for j in range(i + 1, len(fen)):
                a = [par[fen[i]][k][c] for k in communes]
                b = [par[fen[j]][k][c] for k in communes]
                rr.append(spearman(a, b))
        print('    %-9s %s   (moyenne %+.2f)' % (c, '  '.join('%+.2f' % x for x in rr),
                                                 sum(rr) / len(rr) if rr else 0.0))
    print()
    print('    +1 = classement identique | 0 = aucun rapport | -1 = inverse')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
