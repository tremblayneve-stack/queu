#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L ECART ENTRE LE PRIX BINANCE ET LE REGLEMENT OFFICIEL.

Priorite 3 de la mission. Le backtest decide de l issue d une fenetre en
comparant deux prix Binance : celui du debut et celui de la fin. Or le marche
ne se regle PAS sur Binance. Verifie le 2026-12-03 sur un vrai marche, le champ
`resolutionSource` vaut :

    https://data.chain.link/streams/btc-usd-twap-60s-streams

c est-a-dire une **moyenne ponderee par le temps sur 60 secondes**, publiee par
Chainlink -- ni Binance, ni meme un prix instantane.

Chaque approximation fausse quelques fenetres, et une fenetre fausse compte
double : elle change le resultat ET elle fausse la calibration, donc la mesure
meme de l avantage. Il faut donc savoir COMBIEN de fenetres sont fausses, et
lesquelles.

Ce fichier ne suppose rien : il confronte plusieurs approximations a l issue
OFFICIELLE, lue dans `outcomePrices` du marche resolu (["1","0"] = Up,
["0","1"] = Down) et enregistree par `download-polymarket` dans le fichier
`*_issues.csv`.

Les approximations mises a l epreuve :

  dernier prix      cloture Binance a la seconde du debut et de la fin ;
  moyenne 60 s      moyenne des 60 dernieres secondes, aux deux bouts : c est
                    la forme que Chainlink annonce ;
  moyenne 30 s      la meme sur 30 s, pour voir si la duree compte ;
  egalite stricte   l enonce dit « au-dessus OU A EGALITE » : on verifie que
                    traiter l egalite comme Up plutot que Down change bien
                    quelque chose, ou non.

Et le resultat est donne SEPAREMENT pour les fenetres a faible amplitude, parce
que c est la que les approximations se trompent : si le prix bouge de 200 $ en
cinq minutes, toutes les methodes sont d accord ; s il bouge de 2 $, aucune ne
l est.
"""
import csv
import io
import os
import sys
from bisect import bisect_right


def charge_btc(p):
    t, x = [], []
    with io.open(p, encoding='utf-8') as f:
        rd = csv.reader(f)
        next(rd, None)
        for r in rd:
            if r:
                t.append(int(r[0]))
                x.append(float(r[1]))
    return t, x


def charge_issues(p):
    out = {}
    with io.open(p, encoding='utf-8') as f:
        rd = csv.reader(f)
        next(rd, None)
        for r in rd:
            if r and len(r) >= 2:
                out[int(r[0])] = int(r[1])
    return out


class Serie(object):
    def __init__(self, t, x):
        self.t, self.x = t, x
        self.cum = [0.0]
        for v in x:
            self.cum.append(self.cum[-1] + v)

    def i_de(self, s):
        return bisect_right(self.t, s) - 1

    def dernier(self, s, tol=120):
        i = self.i_de(s)
        if i < 0 or s - self.t[i] > tol:
            return None
        return self.x[i]

    def moyenne(self, s, duree):
        """Moyenne des prix sur [s - duree, s]. None si la couverture est trop faible."""
        a, b = self.i_de(s - duree), self.i_de(s)
        if a < 0 or b < 0 or b <= a:
            return None
        if (b - a) < duree * 0.6:          # il manque plus de 40 % des secondes
            return None
        return (self.cum[b + 1] - self.cum[a + 1]) / float(b - a)


def main():
    btc = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\queu\resultats\btc_1j.csv'
    iss = sys.argv[2] if len(sys.argv) > 2 else r'C:\MT5_work\queu\resultats\pm_1j_issues.csv'
    for p in (btc, iss):
        if not os.path.exists(p):
            print('ABANDON : fichier absent : %s' % p)
            return 1
    t, x = charge_btc(btc)
    s = Serie(t, x)
    off = charge_issues(iss)
    print('ECART ENTRE LE PRIX BINANCE ET LE REGLEMENT OFFICIEL')
    print('=' * 104)
    print('  prix : %s  (%d secondes, %s -> %s)' % (os.path.basename(btc), len(t), t[0], t[-1]))
    print('  issues officielles : %s  (%d fenetres)' % (os.path.basename(iss), len(off)))
    print('  source de reglement annoncee : Chainlink BTC/USD, moyenne ponderee sur 60 s')
    print()

    methodes = [
        ('dernier prix, egalite = Up', lambda d, f: None if (d is None or f is None) else (f >= d)),
        ('dernier prix, egalite = Down', lambda d, f: None if (d is None or f is None) else (f > d)),
        ('moyenne 60 s, egalite = Up', None),
        ('moyenne 30 s, egalite = Up', None),
    ]
    res = dict((m[0], [0, 0, []]) for m in methodes)      # [compares, desaccords, amplitudes fausses]
    ampl = []

    for deb in sorted(off):
        vrai = off[deb] == 1
        d_last, f_last = s.dernier(deb), s.dernier(deb + 300)
        d60, f60 = s.moyenne(deb, 60), s.moyenne(deb + 300, 60)
        d30, f30 = s.moyenne(deb, 30), s.moyenne(deb + 300, 30)
        if d_last is not None and f_last is not None:
            ampl.append(abs(f_last - d_last))
        paires = [('dernier prix, egalite = Up', d_last, f_last, lambda a, b: b >= a),
                  ('dernier prix, egalite = Down', d_last, f_last, lambda a, b: b > a),
                  ('moyenne 60 s, egalite = Up', d60, f60, lambda a, b: b >= a),
                  ('moyenne 30 s, egalite = Up', d30, f30, lambda a, b: b >= a)]
        for nom, a, b, f in paires:
            if a is None or b is None:
                continue
            res[nom][0] += 1
            if f(a, b) != vrai:
                res[nom][1] += 1
                if d_last is not None and f_last is not None:
                    res[nom][2].append(abs(f_last - d_last))

    print('  %-32s %9s %11s %9s %s' % ('approximation', 'comparees', 'desaccords', 'taux', 'amplitude mediane des fautes'))
    for nom, _ in [(m[0], None) for m in methodes]:
        c, d, amps = res[nom]
        if not c:
            print('  %-32s %9s' % (nom, 'aucune'))
            continue
        med = sorted(amps)[len(amps) // 2] if amps else None
        print('  %-32s %9d %11d %8.2f %% %s'
              % (nom, c, d, 100.0 * d / c, ('$%.2f' % med) if med is not None else '—'))

    if ampl:
        a = sorted(ampl)
        print()
        print('  Amplitude du mouvement sur 5 minutes : median $%.2f, 10e centile $%.2f, 90e centile $%.2f'
              % (a[len(a) // 2], a[len(a) // 10], a[9 * len(a) // 10]))

    # Le detail qui compte : les desaccords se concentrent-ils sur les petits
    # mouvements ? Si oui, l approximation est utilisable sauf pres de l egalite.
    print()
    print('  OU SE TROMPE L APPROXIMATION  (dernier prix, egalite = Up)')
    c, d, amps = res['dernier prix, egalite = Up']
    if c and ampl:
        seuils = [2.0, 5.0, 10.0, 25.0, 1e18]
        bas = 0.0
        for h in seuils:
            dans = [v for v in ampl if bas <= v < h]
            faux = [v for v in amps if bas <= v < h]
            if dans:
                etiq = ('moins de $%.0f' % h) if h < 1e17 else 'plus de $25'
                if bas:
                    etiq = ('de $%.0f a $%.0f' % (bas, h)) if h < 1e17 else 'plus de $25'
                print('    %-18s %5d fenetres, %4d desaccords -> %6.2f %%'
                      % (etiq, len(dans), len(faux), 100.0 * len(faux) / len(dans)))
            bas = h
    print()
    print('  A LIRE AINSI. Un desaccord fausse la fenetre deux fois : son resultat et')
    print('  la calibration, donc la mesure de l avantage lui-meme. Si le taux global')
    print('  depasse quelques pourcents, le backtest doit se regler sur l issue')
    print('  OFFICIELLE (fichier *_issues.csv) et non sur le prix Binance.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
