#!/usr/bin/env python3
"""
Analyse des journaux de FVG Liquidity Engine (FvgLiquidityEngine.mq5).

Questions, chiffres et intervalles de confiance a l'appui :

  1. Les contacts de FVG M15 (TOUCH) et les setups valides (OK) font-ils
     mieux que le HASARD, APPARIE PAR HEURE NY ET PAR SENS ?
  2. Chacun des 5 criteres (C1..C5) separe-t-il les bons contacts des mauvais ?
     (correction de Bonferroni : 5 tests -> IC a 99 %)
  3. Le score 0-100 et le nombre de confluences sont-ils croissants avec le resultat ?
  4. Profil Agressif (3/5) contre Conservateur (4/5) : lequel, et contre le hasard ?
  5. Pre-enregistrement : --split-date coupe en periode de SELECTION et de
     CONFIRMATION ; une conclusion ne compte que si elle tient sur la seconde.
  6. Combien de trades faudrait-il pour conclure ?

    python3 tools/fvgle_analyze.py --shadow FVGLE_NAS100_shadow.csv \\
        --trades FVGLE_NAS100_trades.csv --decisions FVGLE_NAS100_decisions.csv \\
        --split-date 2026.01.01 --out rapport_fvgle.md

Tous les IC reechantillonnent des JOURS entiers (les trades d'un meme jour
partagent le meme chemin de prix). Bibliotheque standard uniquement.
"""

import argparse
import math
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vmodel22_analyze import (Report, cluster_ci, cluster_diff_ci, fl, fnum, fpct, max_drawdown,  # noqa: E402
                              mean, n_required, read_rows, spearman_perm, stratified_diff, t_pvalue)

MIN_SCORE_DEFAULT = 55
CRITERIA = (("C1", "structure HTF alignee"), ("C2", "zone de liquidite / order block"),
            ("C3", "session volatile"), ("C4", "confirmation LTF"), ("C5", "chasse de stops opposee recente"))


# ==========================================================================
# Lecture
# ==========================================================================
def prep(rows, commission_r=0.0):
    out = []
    for r in rows:
        rp = fl(r, "r_pts")
        if not rp or math.isnan(rp) or rp <= 0 or r.get("resultat", "") == "":
            continue
        gross = fl(r, "r_final")
        if math.isnan(gross):
            continue
        cost = fl(r, "spread_pts", 0.0) / rp + commission_r
        t = r.get("touch_ny", "")
        out.append(dict(day=t[:10], hour=t[11:13], d=1 if r.get("sens") == "ACHAT" else -1, code=r.get("code", "?"),
                        gross=gross, net=gross - cost, cost=cost, res=r.get("resultat"),
                        score=fl(r, "score"), conf=int(fl(r, "confluences", -1)) if not math.isnan(fl(r, "confluences", -1)) else -1,
                        flags=r.get("criteres", "") or "", reason=r.get("raison", "")))
    return out


def key_hd(x):
    return (x["hour"], x["d"])


def vs_random(xs, rnd, n_boot):
    """(diff, lo, hi, couverture) de l'esperance brute, appariee heure + sens, bootstrap par jour."""
    if not xs or not rnd:
        return float("nan"), float("nan"), float("nan"), 0.0
    return stratified_diff(xs, rnd, key_hd, lambda x: x["gross"], n_boot, by_day=True)


def verdict(lo, hi):
    if math.isnan(lo):
        return "trop peu de donnees"
    if lo > 0:
        return "MEILLEUR que le hasard"
    if hi < 0:
        return "PIRE que le hasard"
    return "indiscernable du hasard"


def line(name, xs, rnd, n_boot):
    if not xs:
        return [name, 0, "n/d", "n/d", "n/d", "", "", "trop peu de donnees"]
    lo, hi = cluster_ci(xs, lambda x: x["net"], n_boot)
    dpt, dlo, dhi, cov = vs_random(xs, rnd, n_boot)
    tp = sum(1 for x in xs if x["res"] == "TP")
    return [name, len(xs), fpct(tp / len(xs)), fnum(mean([x["gross"] for x in xs]), 3), fnum(mean([x["net"] for x in xs]), 3),
            "[%s ; %s]" % (fnum(lo, 3), fnum(hi, 3)),
            "%s [%s ; %s] (%s)" % (fnum(dpt, 3), fnum(dlo, 3), fnum(dhi, 3), fpct(cov)), verdict(dlo, dhi)]


HEAD = ["groupe", "n", "TP", "E brut (R)", "E net (R)", "IC 95 % net", "ecart au HASARD apparie heure+sens (couverture)",
        "verdict"]


def passes(x, need_conf, need_score):
    return x["conf"] >= need_conf and not math.isnan(x["score"]) and x["score"] >= need_score


# ==========================================================================
# Sections
# ==========================================================================
def analyze_shadow(rep, rows, n_boot, commission_r, min_score, rr, split):
    allx = prep(rows, commission_r)
    rnd = [x for x in allx if x["code"] == "HASARD"]
    touch = [x for x in allx if x["code"] == "TOUCH"]
    ok = [x for x in allx if x["code"] == "OK"]
    rep.h("1. Y a-t-il un avantage ? (trades fictifs)")
    if not touch and not ok:
        rep.p("Aucun trade fictif resolu (InpShadowOn = false, ou periode trop courte).")
        return
    rep.p("Regle fixe et identique pour TOUCH, OK et HASARD : entree a la cloture de la bougie M5, stop = dernier "
          "swing M5 + buffer borne en ATR, sortie a +%.1f R ou -1 R (les deux dans la meme bougie = perte), sinon "
          "valorisation a l'horizon. Net = brut - spread / R. Le HASARD est compare a heure NY ET sens egaux "
          "(regle maison depuis la refutation de ConfluenceEA_NAS100)." % rr)
    rows_t = [line("HASARD (etalon)", rnd, None, n_boot)[:6] + ["", "etalon"],
              line("TOUCH : tout contact d'un FVG M15", touch, rnd, n_boot),
              line("OK : setups valides (profil du test)", ok, rnd, n_boot),
              line("TOUCH, FVG frais", [x for x in touch if x["reason"] == "FVG frais"], rnd, n_boot),
              line("TOUCH, FVG de reaction", [x for x in touch if x["reason"] == "FVG de reaction"], rnd, n_boot),
              line("TOUCH, ACHAT", [x for x in touch if x["d"] > 0], rnd, n_boot),
              line("TOUCH, VENTE", [x for x in touch if x["d"] < 0], rnd, n_boot),
              line("TOUCH, 09:30-11:30 NY", [x for x in touch if x["hour"] in ("09", "10", "11")], rnd, n_boot)]
    rep.table(HEAD, rows_t)
    rep.p("Seule la colonne 'ecart au HASARD' compte. Une esperance positive avec un ecart au hasard nul veut dire "
          "que le marche montait (ou que l'heure etait favorable), pas que le FVG apporte quelque chose.")

    # ---- criteres
    rep.h("2. Chaque critere separe-t-il les bons contacts des mauvais ?", 3)
    rows_c = []
    for c, label in CRITERIA:
        a = [x for x in touch if c in x["flags"]]
        b = [x for x in touch if c not in x["flags"]]
        lo, hi = cluster_diff_ci(a, b, lambda x: x["gross"], n_boot, alpha=0.01)
        v = "trop peu de donnees" if math.isnan(lo) else ("UTILE" if lo > 0 else ("NUISIBLE" if hi < 0 else "non prouve"))
        rows_c.append(["%s %s" % (c, label), len(a), fnum(mean([x["gross"] for x in a]), 3) if a else "n/d", len(b),
                       fnum(mean([x["gross"] for x in b]), 3) if b else "n/d", "[%s ; %s]" % (fnum(lo, 3), fnum(hi, 3)), v])
    rep.table(["critere", "n avec", "E avec", "n sans", "E sans", "IC 99 % (avec - sans)", "verdict"], rows_c)
    rep.p("IC a 99 % = correction de Bonferroni pour 5 criteres testes. C4 est mesure sur la bougie du contact "
          "seulement (dans le robot il a jusqu'a InpConfirmBars bougies) : il est donc sous-estime ici.")

    # ---- score et confluences
    rep.h("3. Le score et le nombre de confluences predisent-ils le resultat ?", 3)
    buckets = [(-1, 40, "< 40"), (40, 55, "40-54"), (55, 65, "55-64"), (65, 75, "65-74"), (75, 101, ">= 75")]
    rows_s = [line("score " + lab, [x for x in touch if lo_ <= x["score"] < hi_], rnd, n_boot) for lo_, hi_, lab in buckets]
    rows_s += [line("%d confluence(s)" % k, [x for x in touch if x["conf"] == k], rnd, n_boot) for k in range(6)]
    rep.table(HEAD, rows_s)
    sc = [(x["score"], x["gross"]) for x in touch if not math.isnan(x["score"])]
    if len(sc) >= 8:
        rho, p = spearman_perm([a for a, _ in sc], [b for _, b in sc])
        rho2, p2 = spearman_perm([float(x["conf"]) for x in touch], [x["gross"] for x in touch])
        rep.p("Correlation de rang score -> resultat : %s (p = %s) ; confluences -> resultat : %s (p = %s). "
              "Un score utile donne une correlation positive avec p < 0,05 ET des tranches croissantes."
              % (fnum(rho, 3), fnum(p, 3), fnum(rho2, 3), fnum(p2, 3)))

    # ---- profils
    rep.h("4. Profil Agressif contre Conservateur (recalcule sur les contacts)", 3)
    agg = [x for x in touch if passes(x, 3, min_score)]
    con = [x for x in touch if passes(x, 4, min_score + 10)]
    rep.table(HEAD, [line("Agressif : >= 3/5 et score >= %d" % min_score, agg, rnd, n_boot),
                     line("Conservateur : >= 4/5 et score >= %d" % (min_score + 10), con, rnd, n_boot),
                     line("Sweep + FVG oppose (C5 et score sweep)", [x for x in touch if "C5" in x["flags"] and "C2" in x["flags"]],
                          rnd, n_boot)])
    rep.p("Le profil se choisit sur la periode de SELECTION uniquement, puis se confirme sur l'autre (section 5).")

    # ---- pre-enregistrement
    if split:
        rep.h("5. Selection puis confirmation (coupure au %s)" % split, 3)
        rows_p = []
        for name, grp in (("TOUCH", touch), ("OK", ok), ("Agressif", agg), ("Conservateur", con)):
            for per, f in (("selection", lambda x: x["day"] < split), ("confirmation", lambda x: x["day"] >= split)):
                rows_p.append(line("%s, %s" % (name, per), [x for x in grp if f(x)], [x for x in rnd if f(x)], n_boot))
        rep.table(HEAD, rows_p)
        rep.p("Regle : un groupe n'est retenu que s'il est MEILLEUR que le hasard en selection ET en confirmation, "
              "avec les reglages figes AVANT de regarder la confirmation.")

    # ---- n requis
    rep.h("6. Combien de trades pour conclure ?", 3)
    rows_n = []
    for name, grp in (("TOUCH", touch), ("OK", ok), ("Agressif", agg), ("Conservateur", con)):
        nets = [x["net"] for x in grp]
        nr = n_required(nets)
        rows_n.append([name, len(nets), fnum(mean(nets), 3) if nets else "n/d", "%.3f" % t_pvalue(nets) if len(nets) >= 3 else "n/d",
                       "%.0f" % nr if not (math.isnan(nr) or math.isinf(nr)) else "n/d"])
    rep.table(["groupe", "n", "E net (R)", "p-value vs 0", "trades necessaires (80 % de puissance)"], rows_n)
    rep.p("Si 'trades necessaires' depasse largement n, la periode est trop courte pour conclure, dans un sens "
          "comme dans l'autre.")


def analyze_trades(rep, rows, n_boot):
    rep.h("7. Trades du robot (testeur)")
    xs = [dict(day=r.get("ouverture_ny", "")[:10], r=fl(r, "profit_r"), exit=r.get("sortie", "?"), mfe=fl(r, "mfe_r"))
          for r in rows if not math.isnan(fl(r, "profit_r"))]
    if not xs:
        rep.p("Aucun trade ferme.")
        return
    rs = [x["r"] for x in xs]
    lo, hi = cluster_ci(xs, lambda x: x["r"], n_boot)
    wins, losses = [r for r in rs if r > 0], [r for r in rs if r < 0]
    rep.table(["mesure", "valeur"], [
        ["trades", len(rs)], ["taux de gain", fpct(len(wins) / len(rs))], ["esperance (R)", fnum(mean(rs), 3)],
        ["IC 95 % (par jour)", "[%s ; %s]" % (fnum(lo, 3), fnum(hi, 3))], ["somme (R)", fnum(sum(rs))],
        ["profit factor", "%.2f" % (sum(wins) / -sum(losses)) if losses else "inf"],
        ["drawdown max (R)", fnum(max_drawdown(rs))]])
    by = Counter(x["exit"] for x in xs)
    rep.table(["sortie", "n", "E (R)"], [[k, n, fnum(mean([x["r"] for x in xs if x["exit"] == k]), 3)] for k, n in by.most_common()])


def analyze_decisions(rep, rows):
    rep.h("8. Entonnoir de decisions")
    ev = Counter(r.get("evenement", "") for r in rows)
    rep.table(["evenement", "nombre"], [[k, n] for k, n in ev.most_common()])
    rej = Counter()
    for r in rows:
        if r.get("evenement") == "REJET":
            rej[r.get("raison", "").split("|")[0].strip()[:60]] += 1
    if rej:
        rep.p("**Premieres raisons de rejet**")
        rep.table(["raison", "nombre"], [[k, n] for k, n in rej.most_common(15)])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shadow")
    ap.add_argument("--trades")
    ap.add_argument("--decisions")
    ap.add_argument("--min-score", type=int, default=MIN_SCORE_DEFAULT, help="InpMinScore du test")
    ap.add_argument("--rr", type=float, default=2.0, help="InpShadowRR du test")
    ap.add_argument("--commission-r", type=float, default=0.0, help="cout supplementaire par trade, en R")
    ap.add_argument("--split-date", help="AAAA.MM.JJ : debut de la periode de confirmation")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if not (a.shadow or a.trades or a.decisions):
        ap.error("donner au moins --shadow, --trades ou --decisions")
    rep = Report()
    rep.h("Rapport FVG Liquidity Engine", 1)
    if a.shadow:
        analyze_shadow(rep, read_rows(a.shadow), a.boot, a.commission_r, a.min_score, a.rr, a.split_date)
    if a.trades:
        analyze_trades(rep, read_rows(a.trades), a.boot)
    if a.decisions:
        analyze_decisions(rep, read_rows(a.decisions))
    txt = rep.text()
    if a.out:
        with open(a.out, "w") as f:
            f.write(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
