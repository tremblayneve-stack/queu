#!/usr/bin/env python3
"""
Analyse des journaux de FundingExtremeBTC (EA ou simulateur).

Questions, dans l'ordre :
  1. Un funding EXTREME annonce-t-il un retournement ?  trades fictifs pris au
     reglement (EXTREME) contre entrees au HASARD aux memes heures, et contre
     les reglements NORMAUX.
  2. Plus le funding est extreme, mieux c'est ?        resultat par tranche de |z|.
  3. La confirmation par le prix aide-t-elle ?          OK (apres confirmation)
     contre EXTREME (des le reglement).
  4. Achats et ventes, symetriques ?
  5. Les vrais trades.

Tous les intervalles de confiance reechantillonnent des JOURS entiers.

    python3 tools/funding_analyze.py --shadow FUNDBTC_shadow.csv --trades FUNDBTC_trades.csv --out rapport.md
"""

import argparse
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vmodel22_analyze as va  # noqa: E402


def load(path):
    xs = va.prep_shadow(va.read_rows(path))
    for x in xs:
        x["z"] = va.fl(x["row"], "funding_z", float("nan"))
        x["az"] = abs(x["z"]) if not math.isnan(x["z"]) else float("nan")
    return xs


def line(name, xs, n_boot):
    if not xs:
        return [name, 0, "n/d", "n/d", "n/d", "n/d", "n/d"]
    tp = sum(1 for x in xs if x["res"] == "TP") / len(xs)
    sl = sum(1 for x in xs if x["res"] == "SL") / len(xs)
    lo, hi = va.cluster_ci(xs, lambda x: x["net"], n_boot)
    return [name, len(xs), va.fpct(tp), va.fpct(sl), va.fnum(va.mean([x["gross"] for x in xs])),
            va.fnum(va.mean([x["net"] for x in xs])), "[%s ; %s]" % (va.fnum(lo), va.fnum(hi))]


def diff(a, b, n_boot, stratified=True):
    if len(a) < 5 or len(b) < 5:
        return "trop peu de donnees", None
    if stratified:
        d, lo, hi, _ = va.stratified_diff(a, b, lambda x: x["hour"], lambda x: x["gross"], n_boot, by_day=True)
    else:
        d = va.mean([x["gross"] for x in a]) - va.mean([x["gross"] for x in b])
        lo, hi = va.cluster_diff_ci(a, b, lambda x: x["gross"], n_boot)
    if math.isnan(lo):
        return "n/d", None
    verdict = "OUI (IC > 0)" if lo > 0 else ("NON, PIRE (IC < 0)" if hi < 0 else "pas demontre")
    return "%s  IC 95 %% [%s ; %s]  -> %s" % (va.fnum(d, 3), va.fnum(lo, 3), va.fnum(hi, 3), verdict), lo


def analyze(shadow_path, trades_path, n_boot):
    rep = va.Report()
    rep.h("Rapport Funding extreme BTC", 1)
    xs = load(shadow_path)
    ext = [x for x in xs if x["code"] == "EXTREME"]
    nor = [x for x in xs if x["code"] == "NORMAL"]
    ok = [x for x in xs if x["code"] == "OK"]
    rnd = [x for x in xs if x["code"] == "HASARD"]
    days = sorted({x["day"] for x in xs})
    years = max(1e-9, len(days) / 365.25)

    rep.h("1. Vue d'ensemble des trades fictifs")
    rep.p("Regle identique pour tous : stop = %s, objectif fixe en R (meme regle que l'EA), sinon valorisation a "
          "l'horizon. EXTREME / NORMAL = entree a la cloture qui suit le reglement, dans le sens CONTRAIRE au "
          "desequilibre ; OK = entree apres confirmation par le prix ; HASARD = sens et heure tires au hasard."
          % "InpSlAtr x ATR")
    rep.table(["groupe", "n", "TP", "SL", "E brut (R)", "E net (R)", "IC 95 % net"],
              [line("EXTREME (reglement extreme)", ext, n_boot), line("OK (apres confirmation)", ok, n_boot),
               line("NORMAL (reglement ordinaire)", nor, n_boot), line("HASARD", rnd, n_boot)])
    rep.p("Periode : %d jours ; %.0f reglements extremes par an, %.0f confirmations par an."
          % (len(days), len(ext) / years, len(ok) / years))

    rep.h("2. Le funding extreme annonce-t-il un retournement ?")
    s1, _ = diff(ext, rnd, n_boot)
    s2, _ = diff(ext, nor, n_boot)
    s3, _ = diff(ok, rnd, n_boot)
    s4, _ = diff(ok, ext, n_boot, stratified=False)
    rep.table(["comparaison (esperance brute)", "resultat"], [
        ["**EXTREME - HASARD** (apparie par heure)", s1],
        ["EXTREME - NORMAL (apparie par heure)", s2],
        ["**OK - HASARD** (apparie par heure)", s3],
        ["OK - EXTREME : la confirmation aide-t-elle ?", s4]])
    rep.p("La ligne EXTREME - HASARD repond a la question de fond. La ligne OK - HASARD dit si la strategie "
          "telle qu'elle est tradee bat le hasard. Avec 4 comparaisons, environ 1 sur 5 peut sortir "
          "'significative' par hasard au seuil de 5 %% : ne retenir que ce qui se confirme sur une autre periode.")

    rep.h("3. Plus le funding est extreme, mieux c'est ?")
    sett = [x for x in ext + nor if not math.isnan(x["az"])]
    rows = []
    for lo_, hi_ in ((0, 1), (1, 1.5), (1.5, 2), (2, 2.5), (2.5, 3), (3, 99)):
        g = [x for x in sett if lo_ <= x["az"] < hi_]
        rows.append(line("|z| %s a %s" % (lo_, "plus" if hi_ == 99 else hi_), g, n_boot))
    rep.table(["tranche", "n", "TP", "SL", "E brut", "E net", "IC 95 % net"], rows)
    if len(sett) >= 20:
        rho, pv = va.spearman_perm([x["az"] for x in sett], [x["gross"] for x in sett], 1000)
        rep.p("Correlation de rang entre |z| et le resultat : rho %+.3f, p (permutation) %.3f. Un vrai effet "
              "montre une esperance qui MONTE avec |z| et une p < 0,05." % (rho, pv))

    rep.h("4. Achats et ventes")
    rep.table(["groupe", "n", "TP", "SL", "E brut", "E net", "IC 95 % net"],
              [line("EXTREME achats (foule trop courte)", [x for x in ext if x["d"] > 0], n_boot),
               line("EXTREME ventes (foule trop longue)", [x for x in ext if x["d"] < 0], n_boot),
               line("OK achats", [x for x in ok if x["d"] > 0], n_boot),
               line("OK ventes", [x for x in ok if x["d"] < 0], n_boot)])

    rep.h("5. Combien de donnees faut-il ?")
    for name, g in (("EXTREME", ext), ("OK", ok)):
        nets = [x["net"] for x in g]
        if len(nets) > 2:
            nreq = va.n_required(nets)
            rep.p("%s : esperance nette %s R, ecart-type %.2f R -> environ %s cas pour conclure, soit %s an(s) au "
                  "rythme observe." % (name, va.fnum(va.mean(nets), 3), statistics.stdev(nets),
                                       "infini" if math.isinf(nreq) else "%.0f" % nreq,
                                       "infini" if math.isinf(nreq) or not g else "%.1f" % (nreq / (len(g) / years))))

    if trades_path and os.path.exists(trades_path):
        rep.h("6. Vrais trades")
        tr = va.read_rows(trades_path)
        rs = [va.fl(r, "profit_r") for r in tr if not math.isnan(va.fl(r, "profit_r"))]
        if not rs:
            rep.p("Aucun trade ferme (mode signaux ?).")
        else:
            lo, hi = va.boot_ci(rs, n_boot)
            wins, losses = [r for r in rs if r > 0], [r for r in rs if r < 0]
            rep.table(["mesure", "valeur"], [
                ["trades", len(rs)], ["par an", "%.1f" % (len(rs) / years)],
                ["taux de gain", va.fpct(len(wins) / len(rs))],
                ["esperance (R)", va.fnum(va.mean(rs), 3)], ["IC 95 %", "[%s ; %s]" % (va.fnum(lo, 3), va.fnum(hi, 3))],
                ["somme (R)", va.fnum(sum(rs))],
                ["profit factor", "%.2f" % (sum(wins) / -sum(losses)) if losses else "inf"],
                ["drawdown max (R)", va.fnum(va.max_drawdown(rs))]])
            by = {}
            for r in tr:
                by.setdefault(r.get("sortie", "?").split(" ")[0], []).append(va.fl(r, "profit_r"))
            rep.table(["sortie", "n", "E (R)"], [[k, len(v), va.fnum(va.mean(v))] for k, v in sorted(by.items())])
    return rep.text()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shadow", required=True)
    ap.add_argument("--trades")
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    txt = analyze(a.shadow, a.trades, a.boot)
    if a.out:
        with open(a.out, "w") as f:
            f.write(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
