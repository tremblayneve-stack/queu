#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A QUELLE FREQUENCE LA DIVERGENCE SE DECLENCHE-T-ELLE AU CONTACT DU CANAL ?

Lecon du 18 decembre : j ai raisonne sur le mecanisme du stop de panier vert
sans mesurer d abord COMBIEN de fois il se declenche, et il s est revele
quasi inerte apres 24 passes de banc. Ici je compte d abord.

Porte en Python la MEME logique que celle posee dans la V2G :
  WaveTrend : ap=(h+b+c)/3, esa=EMA(ap,n1), d=EMA(|ap-esa|,n1),
              ci=(ap-esa)/(0.015*d), wt1=EMA(ci,n2)
  pivots par fractale de f bougies de chaque cote
  divergence reguliere / cachee, haussiere / baissiere
Canal : regression lineaire sur InpCanalPeriode bougies, +/- 2 ecarts-types,
        comme le fait l EA.
"""
import gzip, math, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
SRC = r'C:\MT5_work\queu\docs\donnees\BTCUSD_M1.csv.gz'


def bougies():
    O = []
    with gzip.open(SRC, 'rt', encoding='utf-8', errors='replace') as fh:
        next(fh)
        for l in fh:
            p = l.rstrip('\n').split(';')
            if len(p) < 7:
                continue
            try:
                O.append((p[0], float(p[2]), float(p[3]), float(p[4]), float(p[6])))
            except ValueError:
                continue
    return O


def wavetrend(C, n1=9, n2=12):
    k1, k2 = 2.0 / (n1 + 1), 2.0 / (n2 + 1)
    esa = de = tci = 0.0
    W = []
    for i, (_, h, b, c, _s) in enumerate(C):
        ap = (h + b + c) / 3.0
        if i == 0:
            esa, de, tci = ap, 0.0, 0.0
        else:
            esa = k1 * ap + (1 - k1) * esa
            de = k1 * abs(ap - esa) + (1 - k1) * de
            ci = (ap - esa) / (0.015 * de) if de > 0 else 0.0
            tci = k2 * ci + (1 - k2) * tci
        W.append(tci)
    return W


def rsi(C, per=14):
    g = p = 0.0
    R = [50.0]
    for i in range(1, len(C)):
        d = C[i][3] - C[i - 1][3]
        gi, pi = max(d, 0.0), max(-d, 0.0)
        if i == 1:
            g, p = gi, pi
        else:
            g = (g * (per - 1) + gi) / per
            p = (p * (per - 1) + pi) / per
        R.append(100.0 - 100.0 / (1 + g / p) if p > 0 else 100.0)
    return R


def canal(C, i, per=80, dev=2.0):
    """Regression lineaire sur les `per` bougies finissant en i."""
    if i < per:
        return None
    n = per
    sx = n * (n - 1) / 2.0
    sxx = (n - 1) * n * (2 * n - 1) / 6.0
    sy = sxy = 0.0
    for k in range(n):
        y = C[i - n + 1 + k][3]
        sy += y
        sxy += k * y
    den = n * sxx - sx * sx
    if den == 0:
        return None
    a = (n * sxy - sx * sy) / den
    b = (sy - a * sx) / n
    ss = 0.0
    for k in range(n):
        ss += (C[i - n + 1 + k][3] - (a * k + b)) ** 2
    sd = math.sqrt(ss / n)
    mid = a * (n - 1) + b
    return mid - dev * sd, mid, mid + dev * sd


def divergence(O, i, look=60, f=2, cachee=True, reguli=True):
    """Meme logique que DivergenceCalcul() : +1, -1 ou 0."""
    bas1 = bas2 = hau1 = hau2 = -1
    for j in range(f + 1, look):
        k = i - j
        if k - f < 0:
            break
        creux = all(O[k] <= O[k - d] and O[k] <= O[k + d] for d in range(1, f + 1))
        somm = all(O[k] >= O[k - d] and O[k] >= O[k + d] for d in range(1, f + 1))
        if creux:
            if bas1 < 0:
                bas1 = k
            elif bas2 < 0:
                bas2 = k
        if somm:
            if hau1 < 0:
                hau1 = k
            elif hau2 < 0:
                hau2 = k
        if bas2 >= 0 and hau2 >= 0:
            break
    return bas1, bas2, hau1, hau2


def main():
    C = bougies()
    print('  %d bougies M1, du %s au %s' % (len(C), C[0][0][:10], C[-1][0][:10]))
    print()
    W = wavetrend(C)
    R = rsi(C)

    for nom, O in (('WaveTrend (Cypher B)', W), ('RSI 14', R)):
        print('  === %s ===' % nom)
        # le canal coute cher : un echantillon regulier d une bougie sur 20
        touche_bas = touche_haut = 0
        div_bas_reg = div_bas_cac = div_haut_reg = div_haut_cac = 0
        co_bas_reg = co_bas_cac = co_haut_reg = co_haut_cac = 0
        n = 0
        for i in range(200, len(C) - 3, 20):
            cn = canal(C, i)
            if cn is None:
                continue
            bas, _mid, haut = cn
            n += 1
            tb = C[i][3] <= bas
            th = C[i][3] >= haut
            touche_bas += tb
            touche_haut += th
            b1, b2, h1, h2 = divergence(O, i)
            if b1 >= 0 and b2 >= 0:
                pr = C[b1][2] < C[b2][2]
                if pr and O[b1] > O[b2]:
                    div_bas_reg += 1; co_bas_reg += tb
                elif (not pr) and O[b1] < O[b2]:
                    div_bas_cac += 1; co_bas_cac += tb
            if h1 >= 0 and h2 >= 0:
                pr = C[h1][1] > C[h2][1]
                if pr and O[h1] < O[h2]:
                    div_haut_reg += 1; co_haut_reg += th
                elif (not pr) and O[h1] > O[h2]:
                    div_haut_cac += 1; co_haut_cac += th
        print('    %d instants examines (1 bougie sur 20)' % n)
        print('    prix sur/sous la bordure  : bas %5d (%4.1f %%)  haut %5d (%4.1f %%)'
              % (touche_bas, 100.0*touche_bas/n, touche_haut, 100.0*touche_haut/n))
        print('    divergence HAUSSIERE      : reguliere %5d (%4.1f %%)  cachee %5d (%4.1f %%)'
              % (div_bas_reg, 100.0*div_bas_reg/n, div_bas_cac, 100.0*div_bas_cac/n))
        print('    divergence BAISSIERE      : reguliere %5d (%4.1f %%)  cachee %5d (%4.1f %%)'
              % (div_haut_reg, 100.0*div_haut_reg/n, div_haut_cac, 100.0*div_haut_cac/n))
        print('    LES DEUX ENSEMBLE (ce qui declencherait une entree) :')
        print('      long  : reguliere %4d (%4.2f %%)  cachee %4d (%4.2f %%)  total %4d'
              % (co_bas_reg, 100.0*co_bas_reg/n, co_bas_cac, 100.0*co_bas_cac/n,
                 co_bas_reg + co_bas_cac))
        print('      short : reguliere %4d (%4.2f %%)  cachee %4d (%4.2f %%)  total %4d'
              % (co_haut_reg, 100.0*co_haut_reg/n, co_haut_cac, 100.0*co_haut_cac/n,
                 co_haut_reg + co_haut_cac))
        tot = co_bas_reg + co_bas_cac + co_haut_reg + co_haut_cac
        tt = touche_bas + touche_haut
        print('      -> la divergence garderait %.1f %% des touches (%d sur %d)'
              % (100.0*tot/max(tt, 1), tot, tt))
        print()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
