#!/usr/bin/env python3
"""
Telecharge l'historique du funding d'un contrat perpetuel Binance (USDT-M) et
l'ecrit au format lu par FundingExtremeBTC.mq5 et tools/funding_sim.py :

    fundingTime,fundingRate
    1704067200000,0.00010000
    ...

(heure du reglement en millisecondes UTC, taux decimal ; 0.0001 = 0,01 % par 8 h)

    python tools/funding_download.py --symbol BTCUSDT --from 2019-09-01 --out funding_BTCUSDT.csv
    python tools/funding_download.py --common        # ecrit directement dans Terminal\\Common\\Files (Windows)

Sources (publiques, sans cle) :
  --source binance (defaut) : https://fapi.binance.com/fapi/v1/fundingRate
  --source bybit            : https://api.bybit.com/v5/market/funding/history
                              (si Binance n'est pas accessible depuis le pays de l'utilisateur)
Les deux reglent le funding du BTCUSDT perpetuel toutes les 8 h (00/08/16 UTC).
Bibliotheque standard uniquement.
"""

import argparse
import calendar
import json
import os
import sys
import time
import urllib.request

API = "https://fapi.binance.com/fapi/v1/fundingRate"
BYBIT = "https://api.bybit.com/v5/market/funding/history"


def parse_page(raw):
    """Liste [(ms, taux)] depuis la reponse JSON de Binance."""
    out = []
    for item in json.loads(raw):
        try:
            out.append((int(item["fundingTime"]), float(item["fundingRate"])))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def parse_bybit(raw):
    """Liste [(ms, taux)] depuis la reponse JSON de Bybit (v5)."""
    out = []
    for item in json.loads(raw).get("result", {}).get("list", []):
        try:
            out.append((int(item["fundingRateTimestamp"]), float(item["fundingRate"])))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def fetch_bybit(symbol, start_ms, end_ms, pause=0.25):
    """Bybit renvoie au plus 200 reglements, du plus recent au plus ancien : on recule par endTime."""
    rows, cur_end = [], end_ms
    while cur_end > start_ms:
        url = "%s?category=linear&symbol=%s&startTime=%d&endTime=%d&limit=200" % (BYBIT, symbol, start_ms, cur_end)
        with urllib.request.urlopen(url, timeout=30) as resp:
            page = parse_bybit(resp.read().decode("utf-8"))
        if not page:
            break
        rows += page
        first = min(ms for ms, _ in page)
        if first >= cur_end:
            break
        cur_end = first - 1
        time.sleep(pause)
    return merge([r for r in rows if start_ms <= r[0] <= end_ms])


def merge(rows):
    """Trie, supprime les doublons d'heure (garde le premier)."""
    seen, out = set(), []
    for ms, r in sorted(rows):
        if ms in seen:
            continue
        seen.add(ms)
        out.append((ms, r))
    return out


def fetch(symbol, start_ms, end_ms, pause=0.25):
    rows, cur = [], start_ms
    while cur < end_ms:
        url = "%s?symbol=%s&startTime=%d&endTime=%d&limit=1000" % (API, symbol, cur, end_ms)
        with urllib.request.urlopen(url, timeout=30) as resp:
            page = parse_page(resp.read().decode("utf-8"))
        if not page:
            break
        rows += page
        last = max(ms for ms, _ in page)
        if last < cur:
            break
        cur = last + 1
        time.sleep(pause)
    return merge(rows)


def write_csv(rows, path):
    with open(path, "w", newline="") as f:
        f.write("fundingTime,fundingRate\n")
        for ms, r in rows:
            f.write("%d,%.8f\n" % (ms, r))


def common_files_dir():
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    d = os.path.join(appdata, "MetaQuotes", "Terminal", "Common", "Files")
    return d if os.path.isdir(d) else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--symbol", default="BTCUSDT")
    ap.add_argument("--source", choices=("binance", "bybit"), default="binance")
    ap.add_argument("--from", dest="date_from", default="2019-09-01", help="AAAA-MM-JJ UTC")
    ap.add_argument("--to", dest="date_to", help="AAAA-MM-JJ UTC (defaut : maintenant)")
    ap.add_argument("--out", help="fichier de sortie (defaut : funding_<SYMBOLE>.csv)")
    ap.add_argument("--common", action="store_true", help="ecrire aussi dans Terminal\\Common\\Files de MT5")
    a = ap.parse_args(argv)
    start = calendar.timegm(time.strptime(a.date_from, "%Y-%m-%d")) * 1000
    end = (calendar.timegm(time.strptime(a.date_to, "%Y-%m-%d")) if a.date_to else int(time.time())) * 1000
    try:
        rows = fetch(a.symbol, start, end) if a.source == "binance" else fetch_bybit(a.symbol, start, end)
    except OSError as e:
        print("Acces reseau impossible (%s) : %s. Essayer --source %s." % (a.source, e,
              "bybit" if a.source == "binance" else "binance"))
        return 1
    if not rows:
        print("Aucun reglement recu : symbole, dates ou acces reseau (%s) ?" % a.source)
        return 1
    out = a.out or "funding_%s.csv" % a.symbol
    write_csv(rows, out)
    print("%d reglements (%s -> %s UTC) ecrits dans %s" % (
        len(rows), time.strftime("%Y-%m-%d %H:%M", time.gmtime(rows[0][0] / 1000)),
        time.strftime("%Y-%m-%d %H:%M", time.gmtime(rows[-1][0] / 1000)), out))
    if a.common:
        d = common_files_dir()
        if d:
            write_csv(rows, os.path.join(d, os.path.basename(out)))
            print("copie dans", d)
        else:
            print("Dossier Common\\Files de MT5 introuvable (Windows uniquement) : copier le fichier a la main.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
