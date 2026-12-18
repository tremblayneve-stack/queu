#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A QUELLE FREQUENCE LE PRIX SORT-IL DU CANAL PUIS Y REVIENT-IL ?

Meme discipline que pour la divergence : compter AVANT de lancer des passes.
Porte la logique exacte posee dans la V2G :
  armement    bid >= haut + pct * largeur   (ou bid <= bas - pct * largeur)
  peremption  plus de InpReintegrMax bougies sans retour
  declenchement  le prix repasse DANS le canal
Canal M1 x80 dev 2, regression lineaire, comme l EA.
"""
import gzip, math, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
SRC = r'C:\MT5_work\queu\docs\donnees\BTCUSD_M1.csv.gz'
PER, DEV = 80, 2.0


def main():
    C = []
    with gzip.open(SRC, 'rt', encoding='utf-8', errors='replace') as fh:
        next(fh)
        for l in fh:
            p = l.rstrip('\n').split(';')
            if len(p) < 7:
                continue
            try:
                C.append((float(p[2]), float(p[3]), float(p[4])))
            except ValueError:
                continue
    n = len(C)
    print('  %d bougies M1' % n)

    # canal glissant : sommes incrementales pour tenir en memoire
    ferm = [c[2] for c in C]
    sx = PER * (PER - 1) / 2.0
    sxx = (PER - 1) * PER * (2 * PER - 1) / 6.0
    den = PER * sxx - sx * sx

    bas = [0.0] * n
    haut = [0.0] * n
    for i in range(PER - 1, n):
        sy = sxy = 0.0
        for k in range(PER):
            y = ferm[i - PER + 1 + k]
            sy += y
            sxy += k * y
        a = (PER * sxy - sx * sy) / den
        b = (sy - a * sx) / PER
        ss = 0.0
        for k in range(PER):
            ss += (ferm[i - PER + 1 + k] - (a * k + b)) ** 2
        sd = math.sqrt(ss / PER)
        mid = a * (PER - 1) + b
        bas[i] = mid - DEV * sd
        haut[i] = mid + DEV * sd

    print()
    for pct in (10.0, 25.0, 50.0):
        for mx in (15, 30, 60):
            arme = [False, False]
            quand = [0, 0]
            dec = [0, 0]
            perime = [0, 0]
            armes = [0, 0]
            for i in range(PER - 1, n):
                if haut[i] <= 0:
                    continue
                larg = haut[i] - bas[i]
                marge = larg * pct / 100.0
                p = ferm[i]
                if p >= haut[i] + marge:
                    if not arme[1]:
                        armes[1] += 1
                    arme[1] = True; quand[1] = i
                if p <= bas[i] - marge:
                    if not arme[0]:
                        armes[0] += 1
                    arme[0] = True; quand[0] = i
                for s in (0, 1):
                    if arme[s] and i - quand[s] > mx:
                        arme[s] = False; perime[s] += 1
                if arme[1] and p < haut[i]:
                    arme[1] = False; dec[1] += 1
                if arme[0] and p > bas[i]:
                    arme[0] = False; dec[0] += 1
            tot = dec[0] + dec[1]
            jours = n / 1440.0
            print('  sortie %4.0f %% de la largeur, retour en %2d bougies max :' % (pct, mx))
            print('      armements %5d bas / %5d haut   perimes %4d / %4d'
                  % (armes[0], armes[1], perime[0], perime[1]))
            print('      RE-INTEGRATIONS %4d achats + %4d ventes = %4d  soit %.1f par jour'
                  % (dec[0], dec[1], tot, tot / jours))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
