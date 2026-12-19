#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CE QUI DISTINGUE UN PANIER QUI FINIT EN SL PANIER DES AUTRES.

Le proprietaire a demande le 11 decembre : "avec des SL panier qui ce sont
produit dans tes test, analyse les et trouve une ressemblance."

Les 185 paniers d avril 2026 viennent du journal trace de la section 50 :
14 finissent en SL panier (-3 018 $ en moyenne), 171 finissent autrement et
rapportent +33 046 $ ensemble. Les bougies M1 de verse_m1.csv couvrent cette
periode, donc on peut enfin regarder le PRIX autour de chaque panier.

Pour chaque panier on mesure, A SA PREMIERE POSITION et donc sans rien savoir
de son avenir, la valeur de chaque detecteur. Puis on compare la distribution
des 14 a celle des 171.

Le chiffre qui compte est le MULTIPLE : la part des paniers en SL panier parmi
ceux ou le detecteur etait eleve, divisee par la part de base (14/185 = 7.6 %).

Garde : avec 14 evenements seulement, un multiple de 2 peut tenir a deux ou
trois paniers. On rapporte donc aussi le nombre brut, et un p par permutation
(on melange les etiquettes 20 000 fois et on regarde combien de fois le
hasard fait aussi bien).
"""

import csv
import datetime
import json
import os
import sys

import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CSV = r'C:\Users\pc\AppData\Roaming\MetaQuotes\Terminal\Common\Files\verse_m1.csv'
PAN = (r'C:\Users\pc\AppData\Local\Temp\claude\7fd359f8dfd04b2d'
       r'\58d31573-e636-489e-8456-71fa501d6865\scratchpad\paniers.json')


def moy_glissante(v, n):
    c = np.cumsum(np.insert(v, 0, 0.0))
    out = np.full(len(v), np.nan)
    out[n:] = (c[n:-1] - c[:-n - 1]) / n
    return out


def main():
    for p in (CSV, PAN):
        if not os.path.exists(p):
            print('  ABANDON : %s absent' % p)
            return 2
    with open(CSV, newline='', encoding='ascii', errors='replace') as fh:
        r = csv.reader(fh, delimiter=';')
        next(r)
        d = np.array([[float(x) for x in ln[:6]] for ln in r if len(ln) >= 6])
    t, o, hi, lo, cl, vol = (d[:, i] for i in range(6))

    etendue = hi - lo
    m50 = moy_glissante(etendue, 50)
    m200 = moy_glissante(etendue, 200)
    rend = np.diff(cl, prepend=cl[0])
    ec10 = np.sqrt(moy_glissante(rend ** 2, 10))
    ec100 = np.sqrt(moy_glissante(rend ** 2, 100))
    s5 = np.convolve(etendue, np.ones(5), 'full')[:len(etendue)]
    DET = {
        'etendue / moy200': etendue / m200,
        'ecart-type 10 / 100': ec10 / ec100,
        'volume / moy50': vol / moy_glissante(vol, 50),
        'somme 5 / 5 x moy50': s5 / (5.0 * m50),
        'etendue / moy50': etendue / m50,
        'deplacement net 5 / moy50': np.abs(cl - np.roll(cl, 5)) / m50,
    }

    pan = json.load(open(PAN, encoding='utf-8'))

    def unix(s):
        dt = datetime.datetime.strptime(s.strip(), '%Y.%m.%d %H:%M:%S')
        return dt.replace(tzinfo=datetime.timezone.utc).timestamp()

    idx = []
    lab = []
    for p in pan:
        et, sens, deb, fin, crans, v, pnl = p
        u = unix(deb)
        i = int(np.searchsorted(t, u))
        if i <= 200 or i >= len(t) - 1:
            continue
        idx.append(i)
        lab.append(1 if et == 'STOP' else 0)
    idx = np.array(idx)
    lab = np.array(lab)
    print('  %d paniers apparies a une bougie M1 | %d en SL panier (%.1f %%)'
          % (len(idx), lab.sum(), 100.0 * lab.mean()))
    print('  les valeurs sont lues A LA PREMIERE POSITION du panier : aucun futur.')
    print()

    base = lab.mean()
    rng = np.random.default_rng(20261211)
    print('  %-26s %9s %9s %7s %7s %8s' % (
        'detecteur', 'mediane', 'mediane', 'multiple', 'SL/n', 'p perm.'))
    print('  %-26s %9s %9s' % ('', 'les 14', 'les 171'))
    print('  ' + '-' * 74)
    res = []
    for nom, v in DET.items():
        x = v[idx]
        ok = np.isfinite(x)
        if ok.sum() < 50:
            continue
        xo, lo_ = x[ok], lab[ok]
        ma, mb = np.median(xo[lo_ == 1]), np.median(xo[lo_ == 0])
        # alerte = le tiers haut du detecteur, parmi ces paniers
        s = np.quantile(xo, 2.0 / 3.0)
        al = xo >= s
        if al.sum() < 5:
            continue
        prec = lo_[al].mean()
        mult = prec / base if base else 0.0
        # permutation : on melange les etiquettes
        obs = lo_[al].sum()
        cnt = 0
        for _ in range(20000):
            pm = rng.permutation(lo_)
            if pm[al].sum() >= obs:
                cnt += 1
        pval = (cnt + 1) / 20001.0
        res.append((nom, ma, mb, mult, int(obs), int(al.sum()), pval))
    res.sort(key=lambda r: -r[3])
    for nom, ma, mb, mult, obs, nal, pval in res:
        print('  %-26s %9.2f %9.2f %7.2f %4d/%-3d %8.4f' % (
            nom, ma, mb, mult, obs, nal, pval))
    print()
    print('  multiple = part de SL panier dans le tiers haut / part de base (%.1f %%)'
          % (100 * base))
    print('  p perm.  = probabilite qu un melange des etiquettes fasse aussi bien')
    print('  seuil de Bonferroni pour %d tests : %.4f' % (len(res), 0.05 / max(1, len(res))))
    print()
    ret = [r for r in res if r[6] < 0.05 / max(1, len(res))]
    print('  detecteur(s) qui passent Bonferroni : %d' % len(ret))
    if ret:
        for r in ret:
            print('    %-26s multiple %.2f, p = %.4f' % (r[0], r[3], r[6]))
    else:
        print('    AUCUN. Avec %d evenements, la ressemblance cherchee n est pas'
              % lab.sum())
        print('    distinguable du hasard a la premiere position du panier.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
