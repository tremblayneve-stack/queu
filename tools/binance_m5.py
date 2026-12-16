#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Convertit les bougies 5 min de Binance (data.binance.vision) au format de `tools/export_m5.py`.

Telechargement (un zip par mois) :
  https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/5m/BTCUSDT-5m-AAAA-MM.zip

Les heures de Binance sont en UTC. Elles sont converties en HEURE SERVEUR PU Prime
(serveur = New York + 7 h, donc UTC+2 l'hiver et UTC+3 pendant l'heure d'ete US),
pour que les bougies H4 aient les memes bornes que celles du courtier.

ATTENTION : ce sont les prix de Binance (BTCUSDT), pas ceux de PU Prime. L'ecart
d'achat-vente n'existe pas dans ces donnees : la colonne `spread` vaut --spread
(en points de 0,01 $), une HYPOTHESE a annoncer avec tout resultat.

Bibliotheque standard seulement.
"""
import argparse
import csv
import glob
import io
import os
import sys
import zipfile
from datetime import datetime, timedelta, timezone


def dimanche(annee, mois, rang):
    d = datetime(annee, mois, 1, tzinfo=timezone.utc)
    d += timedelta(days=(6 - d.weekday()) % 7)
    return d + timedelta(days=7 * (rang - 1))


def decalage_serveur(utc):
    """Heures a ajouter a l'UTC pour l'heure serveur (NY + 7)."""
    a = utc.year
    debut = dimanche(a, 3, 2) + timedelta(hours=7)       # 2 h a NY (UTC-5) = 7 h UTC
    fin = dimanche(a, 11, 1) + timedelta(hours=6)        # 2 h a NY (UTC-4) = 6 h UTC
    return 3 if debut <= utc < fin else 2


def lignes(zips):
    vues = set()
    for z in sorted(zips):
        with zipfile.ZipFile(z) as f:
            for nom in f.namelist():
                for r in csv.reader(io.TextIOWrapper(f.open(nom), encoding='utf-8')):
                    if not r or not r[0].isdigit():
                        continue                       # entete eventuel
                    ts = int(r[0])
                    ts = ts // 1000000 if ts > 10 ** 14 else ts // 1000   # micro (2025+) ou milli
                    if ts in vues:
                        continue
                    vues.add(ts)
                    yield ts, r[1], r[2], r[3], r[4]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--dossier', required=True, help='dossier des zips BTCUSDT-5m-AAAA-MM.zip')
    ap.add_argument('--sortie', required=True, help='CSV a ecrire (format export_m5)')
    ap.add_argument('--spread', type=float, default=1500.0, help='ecart suppose, en points de 0,01 $')
    a = ap.parse_args()
    zips = glob.glob(os.path.join(a.dossier, '*.zip'))
    if not zips:
        sys.exit('aucun zip dans %s' % a.dossier)
    n = 0
    with open(a.sortie, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['temps_serveur', 'open', 'high', 'low', 'close', 'spread'])
        for ts, o, h, l, c in sorted(lignes(zips)):
            utc = datetime.fromtimestamp(ts, timezone.utc)
            srv = utc + timedelta(hours=decalage_serveur(utc))
            w.writerow([srv.strftime('%Y.%m.%d %H:%M'), o, h, l, c, '%g' % a.spread])
            n += 1
    print('%d bougies M5 ecrites dans %s (%d mois)' % (n, a.sortie, len(zips)))


if __name__ == '__main__':
    main()
