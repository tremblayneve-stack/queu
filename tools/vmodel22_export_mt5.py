#!/usr/bin/env python3
"""
Exporte les bougies M1 d'un symbole depuis le terminal MetaTrader 5 ouvert,
au format lu par tools/vmodel22_sim.py (meme format que l'export du Centre
d'historique de MT5 : <DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> <TICKVOL> <VOL> <SPREAD>).

WINDOWS UNIQUEMENT : utilise le paquet officiel MetaTrader5 (pip install MetaTrader5),
qui se connecte au terminal MT5 installe et connecte au compte.

    python tools/vmodel22_export_mt5.py --symbol NAS100.s --from 2025-01-01 --to 2026-01-01 --out NAS100_M1.csv

Les heures sont celles du SERVEUR (comme dans l'EA et le testeur). Le spread est
en _Point du symbole : le script affiche la valeur de _Point a passer a
vmodel22_sim.py --point.

Si l'export s'arrete trop tot : dans MT5, Outils -> Options -> Graphiques ->
"Barres max. dans le graphique" = Illimite, puis relancer le terminal. L'historique
M1 disponible depend aussi du broker.
"""

import argparse
import sys
from datetime import datetime, timedelta, timezone


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--symbol", default="NAS100.s")
    ap.add_argument("--from", dest="date_from", required=True, help="AAAA-MM-JJ (heure serveur)")
    ap.add_argument("--to", dest="date_to", required=True, help="AAAA-MM-JJ (exclu)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--terminal", help="chemin de terminal64.exe si plusieurs terminaux sont installes")
    a = ap.parse_args()

    try:
        import MetaTrader5 as mt5
    except ImportError:
        print("Paquet absent : pip install MetaTrader5   (Windows, Python 64 bits)")
        return 1

    ok = mt5.initialize(path=a.terminal) if a.terminal else mt5.initialize()
    if not ok:
        print("Connexion au terminal impossible :", mt5.last_error())
        return 1
    try:
        if not mt5.symbol_select(a.symbol, True):
            print("Symbole introuvable :", a.symbol, mt5.last_error())
            return 1
        info = mt5.symbol_info(a.symbol)
        # copy_rates_range interprete les dates comme UTC et renvoie des heures serveur en secondes :
        # on passe donc les bornes "serveur" telles quelles, avec tzinfo=UTC.
        start = datetime.strptime(a.date_from, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        end = datetime.strptime(a.date_to, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        n = 0
        last = None
        with open(a.out, "w", newline="") as f:
            f.write("<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n")
            cur = start
            while cur < end:
                nxt = min(cur + timedelta(days=30), end)
                rates = mt5.copy_rates_range(a.symbol, mt5.TIMEFRAME_M1, cur, nxt)
                if rates is None:
                    print("Erreur de lecture %s -> %s : %s" % (cur.date(), nxt.date(), mt5.last_error()))
                else:
                    for r in rates:
                        t = int(r["time"])
                        if last is not None and t <= last:
                            continue          # chevauchement entre tranches
                        last = t
                        d = datetime.fromtimestamp(t, tz=timezone.utc)
                        f.write("%s\t%s\t%.*f\t%.*f\t%.*f\t%.*f\t%d\t%d\t%d\n" % (
                            d.strftime("%Y.%m.%d"), d.strftime("%H:%M:%S"),
                            info.digits, r["open"], info.digits, r["high"], info.digits, r["low"],
                            info.digits, r["close"], int(r["tick_volume"]), int(r["real_volume"]), int(r["spread"])))
                        n += 1
                cur = nxt
        print("%d bougies M1 ecrites dans %s" % (n, a.out))
        if n:
            print("_Point du symbole = %s  ->  a passer a vmodel22_sim.py : --point %s" % (info.point, info.point))
        else:
            print("Aucune bougie : verifier le symbole, la periode et 'Barres max. dans le graphique'.")
            return 1
    finally:
        mt5.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
