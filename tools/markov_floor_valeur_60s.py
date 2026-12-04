#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""COMBIEN VAUT UNE AVANCE DE 60 SECONDES sur une fenetre de 5 minutes ?

La question posee : pourquoi le backtest ne serait-il pas bon ? Plutot que
d argumenter, on mesure la seule chose qui decide.

Un marche « Up or Down » a 5 minutes se joue sur le signe du mouvement entre le
debut et la fin de la fenetre. Si l on connait deja le mouvement des 60
premieres secondes, on connait une partie de la reponse. Combien ?

Trois mesures, sur les vraies bougies :

  1. L ECART-TYPE du mouvement sur 60 s, rapporte a celui sur 300 s. Pour une
     marche au hasard il vaudrait racine(60/300) = 0,447.
  2. La CORRELATION entre le mouvement des 60 premieres secondes et celui de
     la fenetre entiere -- donc la part de la reponse que 60 s donnent deja.
  3. LE TAUX DE BONNES REPONSES qu on obtient en pariant simplement dans le
     sens des 60 premieres secondes. C est le chiffre parlant : 50 % = aucune
     information, 70 % = l avance de 60 s donne les sept dixiemes du travail.

Ce que ca etablit. Si ce taux est nettement au-dessus de 50 %, alors un
backtest qui compare un prix BTC a la seconde a une cotation vieille de 60 s
donne au modele une partie de la reponse -- et son chiffre ne mesure pas un
avantage de marche. C est le defaut, chiffre.
"""
import os
import sys
from datetime import datetime, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs

SERIE = r'C:\MT5_work\bougies\BTCUSD_M5_complet.csv'
D0 = datetime(2026, 9, 1, tzinfo=timezone.utc)
D1 = datetime(2026, 12, 1, tzinfo=timezone.utc)


def main():
    if not os.path.exists(SERIE):
        print('ABANDON : serie absente : %s' % SERIE)
        return 1
    m5 = bs.charge(SERIE)
    # On travaille sur les bougies M5 : chaque bougie EST une fenetre de 5 min.
    idx = [i for i, t in enumerate(m5['t']) if D0 <= t < D1]
    if len(idx) < 1000:
        print('ABANDON : pas assez de bougies dans la fenetre.')
        return 1
    a, b = idx[0], idx[-1]
    o = m5['o'][a:b + 1]
    c = m5['c'][a:b + 1]
    # Mouvement de la fenetre entiere : cloture - ouverture de la bougie M5.
    plein = c - o
    print('COMBIEN VAUT UNE AVANCE DE 60 SECONDES SUR UNE FENETRE DE 5 MINUTES')
    print('=' * 100)
    print('  %d fenetres de 5 minutes, du %s au %s'
          % (len(plein), m5['t'][a].date(), m5['t'][b].date()))
    print()

    # Pour les 60 premieres secondes il faut la serie a la seconde ; a defaut on
    # utilise la premiere minute reconstituee depuis les bougies M5 voisines.
    # Ici on se sert du fichier a la seconde s il existe.
    sec = r'C:\MT5_work\queu\resultats\btc_1s.csv'
    if not os.path.exists(sec):
        print('  ABANDON : %s absent. Ce fichier est produit par download-btc.' % sec)
        return 1
    import csv
    import io
    ts, px = [], []
    with io.open(sec, encoding='utf-8') as f:
        rd = csv.reader(f)
        next(rd, None)
        for r in rd:
            if r:
                ts.append(int(r[0]))
                px.append(float(r[1]))
    ts = np.array(ts, dtype=np.int64)
    px = np.array(px, dtype=float)
    print('  prix a la seconde : %d points' % len(ts))

    # Pour chaque debut de fenetre aligne sur 5 min, on prend p(0), p(60), p(300).
    base = ts[0] // 300 * 300
    debuts = np.arange(base, ts[-1] - 300, 300, dtype=np.int64)
    pos = np.searchsorted(ts, debuts)
    pos60 = np.searchsorted(ts, debuts + 60)
    pos300 = np.searchsorted(ts, debuts + 300)
    bon = (pos < len(ts)) & (pos60 < len(ts)) & (pos300 < len(ts))
    bon &= (ts[np.clip(pos, 0, len(ts) - 1)] - debuts <= 5)
    bon &= (ts[np.clip(pos60, 0, len(ts) - 1)] - (debuts + 60) <= 5)
    bon &= (ts[np.clip(pos300, 0, len(ts) - 1)] - (debuts + 300) <= 5)
    p0 = px[pos[bon]]
    p60 = px[pos60[bon]]
    p300 = px[pos300[bon]]
    n = len(p0)
    d60 = p60 - p0
    d300 = p300 - p0
    print('  fenetres exploitables : %d' % n)
    print()
    print('  1. AMPLITUDE')
    print('     ecart-type du mouvement sur  60 s : %8.2f $' % d60.std(ddof=1))
    print('     ecart-type du mouvement sur 300 s : %8.2f $' % d300.std(ddof=1))
    print('     rapport mesure                    : %8.3f   (marche au hasard : %.3f)'
          % (d60.std(ddof=1) / d300.std(ddof=1), (60.0 / 300.0) ** 0.5))
    print()
    print('  2. CORRELATION entre les 60 premieres secondes et la fenetre entiere')
    r = float(np.corrcoef(d60, d300)[0, 1])
    print('     correlation : %.4f   -> %.1f %% de la variance de la fenetre est'
          % (r, 100 * r * r))
    print('                              deja contenue dans les 60 premieres secondes')
    print()
    print('  3. TAUX DE BONNES REPONSES en pariant dans le sens des 60 premieres secondes')
    vrai = d300 >= 0
    pari = d60 >= 0
    taux = float((pari == vrai).mean())
    # erreur type binomiale
    se = (taux * (1 - taux) / n) ** 0.5
    print('     %.2f %%  +/- %.2f   (50 %% = aucune information)' % (100 * taux, 100 * 1.96 * se))
    # et en excluant les fenetres ou les 60 s n ont presque pas bouge
    seuil = np.percentile(np.abs(d60), 50)
    m = np.abs(d60) >= seuil
    print('     %.2f %%  sur la moitie des fenetres ou les 60 s ont le plus bouge'
          % (100 * float((pari[m] == vrai[m]).mean())))
    print()
    print('  CE QUE CELA ETABLIT')
    print('     Un backtest qui compare un prix BTC a la seconde a une cotation')
    print('     vieille de 60 s donne au modele %.0f %% de bonnes reponses gratuites.' % (100 * taux))
    print('     Son chiffre ne mesure donc pas un avantage de marche.')
    print('     Mais l inverse est vrai aussi : retarder le prix de 60 s met le')
    print('     modele 60 s DERRIERE le carnet, ce qu un vrai robot ne subit pas.')
    print('     Les deux passes sont donc deux BORNES, pas la reponse.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
