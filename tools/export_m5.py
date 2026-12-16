#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exporte les bougies M5 de plusieurs symboles, pour le banc d'essai de signaux.

    python tools/export_m5.py --du 2026-06-01 --au 2026-12-02 --sortie C:\\MT5_work\\bougies

Pourquoi M5 et pas M1 : l'historique M1 servi par le courtier s'arrete au
21 septembre 2026 pour BTCUSD -- limite mesuree le 2026.11.29, pas supposee.
Le M5 remonte plus loin. Les signaux testes ici decident a la cloture d'une
bougie M5, donc le M1 n'apporterait rien.

On exporte AVEC MARGE avant la fenetre de test : les indicateurs ont besoin
d'historique pour se former, et un signal calcule sur des bougies incompletes
donnerait des entrees qui n'existent pas.

Le terminal utilise est C:\\MT5_Demo3 -- JAMAIS C:\\MT5_Demo2, ou le robot
travaille en direct.
"""
import argparse
import csv
import gzip
import os
import sys
from datetime import datetime, timedelta, timezone

INSTALL = r'C:\MT5_Demo3\terminal64.exe'
SYMBOLES = ['NAS100.s', 'BTCUSD', 'XAUUSD.s']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--du', required=True)
    ap.add_argument('--au', required=True)
    ap.add_argument('--sortie', default=r'C:\MT5_work\bougies')
    ap.add_argument('--symboles', nargs='*', default=SYMBOLES)
    ap.add_argument('--tf', choices=('M1', 'M5'), default='M5', help='unite des bougies (M1 ou M5)')
    ap.add_argument('--gzip', action='store_true', help='ecrire un .csv.gz (pour GitHub : fichier 4 a 5 fois plus petit)')
    a = ap.parse_args()

    try:
        import MetaTrader5 as mt5
    except ImportError:
        print("Le paquet MetaTrader5 n'est pas installe (pip install MetaTrader5).")
        return 2

    if not mt5.initialize(path=INSTALL, portable=True):
        print('initialize a echoue :', mt5.last_error())
        return 1
    info = mt5.terminal_info()
    acc = mt5.account_info()
    print('terminal : %s | connecte : %s | compte : %s | demo : %s'
          % (info.path if info else '?', info.connected if info else '?',
             acc.login if acc else '?', acc.trade_mode == 0 if acc else '?'))

    os.makedirs(a.sortie, exist_ok=True)
    d0 = datetime.strptime(a.du, '%Y-%m-%d').replace(tzinfo=timezone.utc)
    d1 = datetime.strptime(a.au, '%Y-%m-%d').replace(tzinfo=timezone.utc)

    code = 0
    for sym in a.symboles:
        if not mt5.symbol_select(sym, True):
            print('%-10s : symbole introuvable ou non selectionnable' % sym)
            code = 1
            continue
        # Par tranches d'un mois : une demande trop large revient tronquee en
        # silence, defaut mesure le 2026.11.29 (100 492 puis 58 633 bougies pour
        # la MEME demande). On recoupe donc, et on verifie la couverture.
        lignes = {}
        t = d0
        while t < d1:
            fin = min(t + timedelta(days=32), d1)
            for essai in range(3):
                r = mt5.copy_rates_range(sym, mt5.TIMEFRAME_M1 if a.tf == 'M1' else mt5.TIMEFRAME_M5, t, fin)
                if r is not None and len(r):
                    for x in r:
                        lignes[int(x['time'])] = x
                    break
            t = fin

        if not lignes:
            print('%-10s : AUCUNE bougie' % sym)
            code = 1
            continue

        cles = sorted(lignes)
        chemin = os.path.join(a.sortie, '%s_%s.csv' % (sym.replace('.', '_'), a.tf)) + ('.gz' if a.gzip else '')
        ouvrir = (lambda c: gzip.open(c, 'wt', newline='', encoding='utf-8')) if a.gzip else \
                 (lambda c: open(c, 'w', newline='', encoding='utf-8'))
        with ouvrir(chemin) as f:
            w = csv.writer(f, delimiter=';')
            w.writerow(['temps_serveur', 'open', 'high', 'low', 'close', 'volume', 'spread'])
            for k in cles:
                x = lignes[k]
                w.writerow([datetime.fromtimestamp(k, timezone.utc).strftime('%Y.%m.%d %H:%M'),
                            x['open'], x['high'], x['low'], x['close'],
                            int(x['tick_volume']), int(x['spread'])])

        si = mt5.symbol_info(sym)
        pr = datetime.fromtimestamp(cles[0], timezone.utc)
        de = datetime.fromtimestamp(cles[-1], timezone.utc)
        # Trous : une bougie toutes les 1 ou 5 minutes, hors fermeture du marche.
        attendu = (cles[-1] - cles[0]) // (60 if a.tf == 'M1' else 300) + 1
        print('%-10s : %6d bougies  %s -> %s  point=%g  couverture %.1f %% des creneaux'
              % (sym, len(cles), pr.strftime('%Y.%m.%d %H:%M'), de.strftime('%Y.%m.%d %H:%M'),
                 si.point if si else 0, 100.0 * len(cles) / max(attendu, 1)))
        if pr > d0 + timedelta(days=3):
            print('           ATTENTION : l historique commence %s, soit APRES la date demandee (%s).'
                  % (pr.strftime('%Y.%m.%d'), a.du))
            print('           La fenetre de test devra etre raccourcie en consequence.')

    mt5.shutdown()
    return code


if __name__ == '__main__':
    sys.exit(main())
