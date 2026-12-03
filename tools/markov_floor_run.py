#!/usr/bin/env python3
"""
Quant Markov Floor : marches binaires BTC Up / Down a court terme (Polymarket).

Commandes :
  synthetic            backtest sur un monde synthetique (controle) -> rapport + tableau de bord
  download-btc         historique du prix BTC (Binance 1 s, ou Coinbase 1 min)
  download-polymarket  historique minute des marches "BTC Up or Down 5 min"
  real                 backtest sur les vraies donnees (BTC + Polymarket)
  paper                mode papier en direct : vrais prix, ordres SIMULES, tableau de bord local

Exemples :
  python tools/markov_floor_run.py synthetic --days 30 --lag 0 --out resultats/mf_efficace
  python tools/markov_floor_run.py synthetic --days 30 --lag 10 --noise 0.15 --out resultats/mf_retard
  python tools/markov_floor_run.py download-btc --from 2026-10-01 --to 2026-12-01 --out resultats/btc_1s.csv
  python tools/markov_floor_run.py download-polymarket --from 2026-10-01 --to 2026-12-01 --out resultats/pm_5m.csv
  python tools/markov_floor_run.py real --btc resultats/btc_1s.csv --polymarket resultats/pm_5m.csv --out resultats/mf_reel
  python tools/markov_floor_run.py paper --minutes 60 --train resultats/btc_1s.csv --out resultats/mf_papier

AUCUNE commande n'envoie d'ordre reel. Bibliotheque standard uniquement.
"""

import argparse
import calendar
import csv
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from markov_floor import backtest as bt          # noqa: E402
from markov_floor import live, report            # noqa: E402
from markov_floor.strategy import Params         # noqa: E402


def ts(s):
    return calendar.timegm(time.strptime(s, "%Y-%m-%d"))


def add_params(ap):
    ap.add_argument("--min-edge", type=float, default=0.03, help="avantage minimum par jeton, frais deduits")
    ap.add_argument("--fee-k", type=float, default=0.07, help="frais par jeton = k x p x (1 - p) (A VERIFIER)")
    ap.add_argument("--kelly", type=float, default=0.25, help="fraction de Kelly")
    ap.add_argument("--max-window", type=float, default=0.02, help="cout max par fenetre (fraction de la bankroll)")
    ap.add_argument("--step", type=int, default=15, help="pas de decision (s)")
    ap.add_argument("--gauss", action="store_true", help="modele gaussien au lieu de Markov")
    ap.add_argument("--bankroll", type=float, default=1000.0)


def params_from(a, **kw):
    return Params(min_edge=a.min_edge, fee_k=a.fee_k, kelly_frac=a.kelly, max_window_frac=a.max_window,
                  step_sec=a.step, use_markov=not a.gauss, **kw)


def run_and_report(windows, a, title, scenario):
    on = bt.run(windows, params_from(a, floor_on=True), bankroll=a.bankroll, warmup_windows=a.warmup)
    off = bt.run(windows, params_from(a, floor_on=False), bankroll=a.bankroll, warmup_windows=a.warmup)
    data = report.build(on, off, title, scenario)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "report.json"), "w") as f:
        json.dump(data, f)
    html = report.write_html(data, os.path.join(a.out, "dashboard.html"))
    s, so = data["summary"], data["summary_off"]
    cal = s["calibration"]
    print("Fenetres %d, tradees %d, entrees %d, couvertures %d" % (s["windows"], s["traded"], s["entries"], s["hedges"]))
    def num(v, d=2, signe=True):
        """L IC par bootstrap PAR JOUR est indefini avec une seule journee, et
        l ecart-type avec moins de trois fenetres. On l affiche alors, au lieu
        de planter : un chiffre manquant est une information."""
        if v is None or v != v or v in (float("inf"), float("-inf")):
            return "indefini"
        return ("%+." + str(d) + "f") % v if signe else ("%." + str(d) + "f") % v

    for name, x in (("AVEC plancher", s), ("SANS plancher", so)):
        ci = x.get("ci") or (None, None)
        print("  %s : total %s $, moyenne %s $ / fenetre, IC 95 %% [%s ; %s], pire fenetre %s $, "
              "ecart-type %s $" % (name, num(x["pnl_total"]), num(x["pnl_mean"], 3),
                                   num(ci[0], 3), num(ci[1], 3), num(x["worst_window"]),
                                   num(x.get("sd"), 2, False)))
    if (x.get("ci") or (None, None))[0] is None:
        print("  ATTENTION : l intervalle de confiance est groupe PAR JOUR. Avec une seule")
        print("  journee de donnees il n existe pas, et aucun resultat ci-dessus n est")
        print("  interpretable. Il faut plusieurs jours.")
    print("  log-loss : Markov %s, gaussien %s, marche %s (plus petit = meilleure prevision)" % (
        num(cal["markov"]["logloss"], 4, False), num(cal["gauss"]["logloss"], 4, False),
        num(cal["marche"]["logloss"], 4, False)))
    print("Tableau de bord :", html)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("synthetic")
    s.add_argument("--days", type=int, default=30)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--lag", type=int, default=0, help="retard du marche sur le spot (s) ; 0 = marche efficace")
    s.add_argument("--noise", type=float, default=0.0, help="bruit des cotations (logit)")
    s.add_argument("--half-spread", type=float, default=0.01)
    s.add_argument("--warmup", type=int, default=864, help="fenetres d'apprentissage sans trader")
    s.add_argument("--out", required=True)
    add_params(s)

    d1 = sub.add_parser("download-btc")
    d1.add_argument("--from", dest="d_from", required=True)
    d1.add_argument("--to", dest="d_to", required=True)
    d1.add_argument("--source", choices=("binance", "coinbase"), default="binance")
    d1.add_argument("--out", required=True)

    d2 = sub.add_parser("download-polymarket")
    d2.add_argument("--from", dest="d_from", required=True)
    d2.add_argument("--to", dest="d_to", required=True)
    d2.add_argument("--slug", default=live.SLUG, help="modele du slug, {ts} = debut de fenetre")
    d2.add_argument("--out", required=True)

    r = sub.add_parser("real")
    r.add_argument("--btc", required=True)
    r.add_argument("--polymarket", required=True)
    r.add_argument("--half-spread", type=float, default=0.01, help="demi-ecart suppose (pas de carnet historique)")
    r.add_argument("--warmup", type=int, default=288 * 3)
    r.add_argument("--out", required=True)
    add_params(r)

    p = sub.add_parser("paper")
    p.add_argument("--minutes", type=int, default=60)
    p.add_argument("--train", help="CSV BTC (download-btc) pour entrainer la matrice avant de commencer")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--slug", default=live.SLUG)
    p.add_argument("--out", required=True)
    add_params(p)

    a = ap.parse_args(argv)
    if a.cmd == "synthetic":
        w = bt.synthetic_windows(days=a.days, seed=a.seed, lag_sec=a.lag, noise=a.noise, half_spread=a.half_spread,
                                 step_sec=a.step)
        run_and_report(w, a, "Backtest synthetique", "marche en retard de %d s, bruit %.2f" % (a.lag, a.noise)
                       if a.lag or a.noise else "marche efficace")
    elif a.cmd == "download-btc":
        n = live.download_btc(ts(a.d_from), ts(a.d_to), a.out, a.source)
        print("%d prix ecrits dans %s" % (n, a.out))
    elif a.cmd == "download-polymarket":
        n = live.download_polymarket(ts(a.d_from), ts(a.d_to), a.out, slug=a.slug)
        print("%d points ecrits dans %s" % (n, a.out))
    elif a.cmd == "real":
        a.step = 60          # historique Polymarket a la minute
        # Les issues OFFICIELLES, si download-polymarket les a ecrites a cote :
        # se regler sur le dernier prix Binance se trompe sur 12 % des fenetres.
        iss, chemin = None, a.polymarket.rsplit('.', 1)[0] + '_issues.csv'
        if os.path.exists(chemin):
            iss = live.charge_issues(chemin) if hasattr(live, 'charge_issues') else None
            if iss is None:
                iss = {}
                with open(chemin) as fh:
                    rd = csv.reader(fh)
                    next(rd, None)
                    for r in rd:
                        if r and len(r) >= 2:
                            iss[int(r[0])] = int(r[1])
            print("%d issues officielles lues dans %s" % (len(iss), os.path.basename(chemin)))
        else:
            print("ATTENTION : aucun fichier d issues officielles a cote de %s."
                  % os.path.basename(a.polymarket))
            print("Le reglement retombera sur la moyenne 60 s (1,05 %% d erreur mesuree)"
                  " ou, a defaut, sur le dernier prix (12,15 %%).")
        w = live.real_windows(live.load_btc(a.btc), live.load_polymarket(a.polymarket), step_sec=60,
                              half_spread=a.half_spread, issues=iss)
        print("%d fenetres reconstituees" % len(w))
        par_src = {}
        for x in w:
            par_src[x.get("reglement", "?")] = par_src.get(x.get("reglement", "?"), 0) + 1
        print("  reglement : %s" % ", ".join("%s %d" % kv for kv in sorted(par_src.items())))
        run_and_report(w, a, "Backtest donnees reelles", "Polymarket, pas de 60 s, demi-ecart suppose %.2f" % a.half_spread)
    elif a.cmd == "paper":
        live.paper(a.out, a.minutes, params_from(a), a.train, a.port, a.bankroll, a.slug)
    return 0


if __name__ == "__main__":
    sys.exit(main())
