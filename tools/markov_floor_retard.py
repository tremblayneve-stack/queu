#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE TEST QUI DECIDE : l avantage mesure vient-il d une cotation PERIMEE ?

Le backtest reel rend +6,66 $ par fenetre et une log-loss de 0,5204 contre
0,5523 pour le prix du marche -- donc le modele prevoit mieux que le marche.
Avant d appeler cela un avantage, il faut eliminer l explication la plus
probable, et le document de mission l annonce lui-meme :

    « Marche en retard de 10 s sur le spot : gain +4,49 $ par fenetre. »
    « C est la seule source d avantage qu ont montree les tests synthetiques. »

Or le montage compare deux choses qui n ont PAS le meme age :

    le prix BTC vient de Binance a la SECONDE ;
    le prix du marche vient de l historique Polymarket a la MINUTE.

Le modele voit donc, a chaque pas, une information jusqu a 60 secondes plus
fraiche que la cotation a laquelle on le compare. Un avantage ainsi mesure
n est pas un avantage : c est l ecart d age entre deux sources.

CE QUE FAIT CE FICHIER. Il fabrique une copie du fichier de prix BTC dont les
horodatages sont DECALES de `retard` secondes vers l avant. `price_at(t)` rend
alors le prix d il y a `retard` secondes, donc le modele ne voit plus rien de
plus frais que la cotation du marche.

COMMENT LIRE LE RESULTAT. Si l avantage survit au retard, il ne venait pas de
la fraicheur. S il s effondre, c etait un artefact d alignement de donnees, et
le +141 127 $ ne vaut rien.
"""
import argparse
import csv
import io
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--btc', required=True, help='CSV t,price produit par download-btc')
    ap.add_argument('--retard', type=int, default=60,
                    help='secondes de retard a imposer au prix BTC (60 = la finesse '
                         'de l historique Polymarket)')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    if not os.path.exists(a.btc):
        print('ABANDON : fichier absent : %s' % a.btc)
        return 1
    n = 0
    with io.open(a.btc, encoding='utf-8') as f, \
            io.open(a.out, 'w', encoding='utf-8', newline='') as g:
        rd = csv.reader(f)
        next(rd, None)
        g.write('t,price\n')
        for r in rd:
            if not r:
                continue
            g.write('%d,%s\n' % (int(r[0]) + a.retard, r[1]))
            n += 1
    print('PRIX BTC RETARDE DE %d SECONDES' % a.retard)
    print('  %d prix ecrits dans %s' % (n, a.out))
    print('  Les horodatages sont decales vers l avant : price_at(t) rend donc')
    print('  desormais le prix d il y a %d s. Le modele ne voit plus rien de plus' % a.retard)
    print('  frais que la cotation Polymarket, qui est a la minute.')
    print()
    print('  Relancer le backtest avec ce fichier et comparer. Si l avantage')
    print('  disparait, il venait de l ecart d age entre les deux sources.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
