#!/usr/bin/env python3
"""
Analyse des journaux de V MODEL v2.2 Hardened (EA ou simulateur).

Repond, chiffres et intervalles de confiance a l'appui, a quatre questions :

  1. Y a-t-il un edge ?            esperance en R apres spread, IC 95 % par
                                   bootstrap, comparaison au hasard.
  2. Chaque filtre sert-il ?       les touches REFUSES par un filtre auraient-ils
                                   fait mieux ou moins bien que les touches ARMES ?
  3. Quelles variables comptent ?  esperance par quintile de chaque score,
                                   correlation de rang avec test de permutation,
                                   correction pour tests multiples.
  4. Combien de donnees faut-il ?  nombre de trades necessaires pour conclure.

Entrees (une ou plusieurs) :
    --shadow    VMODEL22_shadow.csv     trades fictifs (le plus informatif)
    --trades    VMODEL22_trades.csv     trades reels / simules
    --decisions VMODEL22_decisions.csv  entonnoir de decisions

    python3 tools/vmodel22_analyze.py --shadow VMODEL22_shadow.csv \\
        --trades VMODEL22_trades.csv --decisions VMODEL22_decisions.csv --out rapport.md

Bibliotheque standard uniquement.
"""

import argparse
import csv
import datetime as _dt
import math
import random
import statistics
import sys
from collections import Counter, defaultdict

TP1_RR_DEFAULT = 2.2


# ==========================================================================
# Statistiques
# ==========================================================================
def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def boot_ci(xs, n_boot=2000, seed=7, alpha=0.05, stat=mean):
    """IC percentile par bootstrap de la statistique (moyenne par defaut)."""
    if len(xs) < 2:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    n = len(xs)
    vals = sorted(stat([xs[rng.randrange(n)] for _ in range(n)]) for _ in range(n_boot))
    lo = vals[int(alpha / 2 * n_boot)]
    hi = vals[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    return lo, hi


def boot_diff_ci(a, b, n_boot=2000, seed=11, alpha=0.05):
    """IC de mean(a) - mean(b) par bootstrap independant des deux groupes."""
    if len(a) < 2 or len(b) < 2:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    na, nb = len(a), len(b)
    vals = sorted(mean([a[rng.randrange(na)] for _ in range(na)]) -
                  mean([b[rng.randrange(nb)] for _ in range(nb)]) for _ in range(n_boot))
    return vals[int(alpha / 2 * n_boot)], vals[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]


def two_prop_pvalue(k1, n1, k2, n2):
    """p-value bilaterale de l'egalite de deux proportions."""
    if n1 == 0 or n2 == 0:
        return float("nan")
    pp = (k1 + k2) / (n1 + n2)
    sd = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    return 2 * (1 - norm_cdf(abs(k1 / n1 - k2 / n2) / sd)) if sd > 0 else float("nan")


# --------------------------------------------------------------------------
# Bootstrap PAR JOUR (grappes)
#
# Les trades fictifs d'une meme journee partagent le meme chemin de prix : ils
# ne sont pas independants. Un bootstrap trade par trade sous-estime alors
# l'incertitude (mesure sur 12 annees de marche aleatoire : 3 IC sur 12
# excluaient 0 au lieu d'environ 1 sur 20). On reechantillonne donc des JOURS
# entiers, ce qui conserve la dependance a l'interieur de chaque journee.
# --------------------------------------------------------------------------
def _by_day(items, val):
    g = defaultdict(list)
    for x in items:
        g[x["day"]].append(val(x))
    return g


def cluster_ci(items, val, n_boot=2000, seed=7, alpha=0.05):
    g = _by_day(items, val)
    days = list(g)
    if len(days) < 2:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        tot = cnt = 0.0
        for _ in days:
            v = g[days[rng.randrange(len(days))]]
            tot += sum(v)
            cnt += len(v)
        vals.append(tot / cnt)
    vals.sort()
    return vals[int(alpha / 2 * n_boot)], vals[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]


def cluster_diff_ci(a, b, val, n_boot=2000, seed=11, alpha=0.05):
    """IC de mean(a) - mean(b), jours reechantillonnes en commun (appariement par jour)."""
    ga, gb = _by_day(a, val), _by_day(b, val)
    days = sorted(set(ga) | set(gb))
    if len(ga) < 2 or len(gb) < 2:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        ta = na = tb = nb = 0.0
        for _ in days:
            dd = days[rng.randrange(len(days))]
            if dd in ga:
                ta += sum(ga[dd])
                na += len(ga[dd])
            if dd in gb:
                tb += sum(gb[dd])
                nb += len(gb[dd])
        if na and nb:
            vals.append(ta / na - tb / nb)
    if len(vals) < n_boot // 2:
        return (float("nan"), float("nan"))
    vals.sort()
    m = len(vals)
    return vals[int(alpha / 2 * m)], vals[min(m - 1, int((1 - alpha / 2) * m))]


def stratified_diff(a, b, key, val, n_boot=2000, seed=13, by_day=False):
    """
    Difference moyenne(a) - moyenne(b) appariee par strate (ex. heure NY) :
    dans chaque strate presente des deux cotes, difference des moyennes,
    ponderee par le poids de la strate dans a. Elimine l'effet de composition
    (ex. touches concentres dans les heures volatiles, HASARD reparti sur 24 h).
    Retourne (difference, IC bas, IC haut, part de a couverte).
    """
    ga, gb = defaultdict(list), defaultdict(list)
    for x in a:
        ga[key(x)].append(val(x))
    for x in b:
        gb[key(x)].append(val(x))
    strata = [k for k in ga if k in gb and len(gb[k]) >= 2]
    if not strata:
        return float("nan"), float("nan"), float("nan"), 0.0
    na = sum(len(ga[k]) for k in strata)

    def est(sa, sb):
        return sum(len(sa[k]) / na * (mean(sa[k]) - mean(sb[k])) for k in strata)

    point = est(ga, gb)
    rng = random.Random(seed)
    vals = []
    if by_day:
        # jours reechantillonnes en commun pour a et b ; strates recalculees a chaque tirage
        da, db = defaultdict(list), defaultdict(list)
        for x in a:
            da[x["day"]].append(x)
        for x in b:
            db[x["day"]].append(x)
        days = sorted(set(da) | set(db))
        for _ in range(n_boot):
            ra, rb = defaultdict(list), defaultdict(list)
            for _ in days:
                dd = days[rng.randrange(len(days))]
                for x in da.get(dd, ()):
                    ra[key(x)].append(val(x))
                for x in db.get(dd, ()):
                    rb[key(x)].append(val(x))
            ks = [k for k in ra if k in rb and len(rb[k]) >= 2]
            n_ = sum(len(ra[k]) for k in ks)
            if n_:
                vals.append(sum(len(ra[k]) / n_ * (mean(ra[k]) - mean(rb[k])) for k in ks))
    else:
        for _ in range(n_boot):
            ra = {k: [ga[k][rng.randrange(len(ga[k]))] for _ in ga[k]] for k in strata}
            rb = {k: [gb[k][rng.randrange(len(gb[k]))] for _ in gb[k]] for k in strata}
            vals.append(est(ra, rb))
    vals.sort()
    m = len(vals)
    return point, vals[int(0.025 * m)], vals[min(m - 1, int(0.975 * m))], na / len(a)


def t_pvalue(xs, mu0=0.0):
    """p-value bilaterale (approximation normale) de H0 : moyenne = mu0."""
    n = len(xs)
    if n < 3:
        return float("nan")
    sd = statistics.stdev(xs)
    if sd == 0:
        return 0.0 if mean(xs) != mu0 else 1.0
    z = (mean(xs) - mu0) / (sd / math.sqrt(n))
    return 2 * (1 - norm_cdf(abs(z)))


def binom_pvalue(k, n, p0):
    """p-value bilaterale (approximation normale) d'un taux k/n contre p0."""
    if n == 0:
        return float("nan")
    sd = math.sqrt(p0 * (1 - p0) / n)
    return 2 * (1 - norm_cdf(abs(k / n - p0) / sd)) if sd > 0 else float("nan")


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2.0
        i = j + 1
    return r


def pearson(a, b):
    ma, mb = mean(a), mean(b)
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va == 0 or vb == 0:
        return 0.0
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def spearman_perm(x, y, n_perm=1000, seed=3):
    """Correlation de Spearman et p-value par permutation (bilaterale)."""
    if len(x) < 8:
        return float("nan"), float("nan")
    rx, ry = ranks(x), ranks(y)
    rho = pearson(rx, ry)
    rng = random.Random(seed)
    ry2 = ry[:]
    cnt = 0
    for _ in range(n_perm):
        rng.shuffle(ry2)
        if abs(pearson(rx, ry2)) >= abs(rho) - 1e-12:
            cnt += 1
    return rho, (cnt + 1) / (n_perm + 1)


def n_required(xs, power_z=0.84, alpha_z=1.96):
    """Trades necessaires pour qu'une esperance egale a la moyenne observee soit
    significative a 5 % avec 80 % de puissance."""
    if len(xs) < 3:
        return float("nan")
    m, sd = mean(xs), statistics.stdev(xs)
    if m == 0:
        return float("inf")
    return ((alpha_z + power_z) * sd / m) ** 2


def max_drawdown(rs):
    peak = cum = dd = 0.0
    for r in rs:
        cum += r
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    return dd


def fnum(v, d=2):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return "n/d"
    return ("%+." + str(d) + "f") % v


def fpct(v):
    return "n/d" if v is None or (isinstance(v, float) and math.isnan(v)) else "%.1f %%" % (100 * v)


# ==========================================================================
# Lecture
# ==========================================================================
def read_rows(path):
    with open(path, newline="", encoding="latin-1") as f:
        return [r for r in csv.DictReader(f, delimiter=";") if r]


def fl(r, k, default=float("nan")):
    try:
        return float(r[k])
    except (KeyError, ValueError, TypeError):
        return default


class Report:
    def __init__(self):
        self.lines = []

    def h(self, t, lvl=2):
        self.lines += ["", "#" * lvl + " " + t, ""]

    def p(self, t=""):
        self.lines.append(t)

    def table(self, header, rows):
        self.lines.append("| " + " | ".join(header) + " |")
        self.lines.append("|" + "|".join("---" for _ in header) + "|")
        for r in rows:
            self.lines.append("| " + " | ".join(str(x) for x in r) + " |")
        self.lines.append("")

    def text(self):
        return "\n".join(self.lines).strip() + "\n"


# ==========================================================================
# Trades fictifs
# ==========================================================================
def prep_shadow(rows, commission_r=0.0):
    out = []
    for r in rows:
        rp = fl(r, "r_pts")
        if not rp or math.isnan(rp) or r.get("resultat", "") == "":
            continue
        d = 1 if r.get("sens") == "ACHAT" else -1
        gross = fl(r, "r_final")
        cost = fl(r, "spread_pts", 0.0) / rp + commission_r
        hour = r.get("touch_ny", "")[11:13]
        try:
            wd = "%d-%s" % (_dt.datetime.strptime(r.get("touch_ny", "")[:10], "%Y.%m.%d").weekday() + 1,
                            ("lun", "mar", "mer", "jeu", "ven", "sam", "dim")[
                                _dt.datetime.strptime(r.get("touch_ny", "")[:10], "%Y.%m.%d").weekday()])
        except ValueError:
            wd = "?"
        atr = fl(r, "atr_m5_pts")
        out.append(dict(
            row=r, day=r.get("touch_ny", "")[:10], weekday=wd, d=d, gross=gross, net=gross - cost, cost=cost, code=r.get("code", "?"),
            tf=r.get("fvg_tf", "?"), hour=hour, res=r.get("resultat"),
            local_dir=d * fl(r, "local"), global_dir=d * fl(r, "global"), sup_dir=d * fl(r, "superieur"),
            m5_dir=d * fl(r, "M5"), m15_dir=d * fl(r, "M15"), h1_dir=d * fl(r, "H1"), h4_dir=d * fl(r, "H4"),
            age=fl(r, "fvg_age"), size_atr=(fl(r, "fvg_taille_pts") / atr) if atr and atr > 0 else float("nan"),
            raw_r=fl(r, "r_brut_pts"), mfe=fl(r, "mfe_r"), mae=fl(r, "mae_r"),
            reg_out=fl(r, "reg_hors_pct"), reg_ctr=fl(r, "reg_contre_pct"), reg_with=fl(r, "reg_sens_pct")))
    return out


def group_line(name, xs, ref=None, n_boot=2000):
    nets = [x["net"] for x in xs]
    tp = sum(1 for x in xs if x["res"] == "TP1")
    sl = sum(1 for x in xs if x["res"] == "SL")
    lo, hi = cluster_ci(xs, lambda x: x["net"], n_boot)
    line = [name, len(xs), fpct(tp / len(xs)) if xs else "n/d", fpct(sl / len(xs)) if xs else "n/d",
            fnum(mean([x["gross"] for x in xs])), fnum(mean(nets)), "[%s ; %s]" % (fnum(lo), fnum(hi))]
    if ref is not None:
        dlo, dhi = cluster_diff_ci(ref, xs, lambda x: x["net"], n_boot)
        if math.isnan(dlo):
            verdict = "trop peu de donnees"
        elif dlo > 0:
            verdict = "UTILE (refuses nettement moins bons)"
        elif dhi < 0:
            verdict = "NUISIBLE (refuses nettement meilleurs)"
        else:
            verdict = "indetermine"
        line += ["[%s ; %s]" % (fnum(dlo), fnum(dhi)), verdict]
    return line


def analyze_shadow(rep, rows, tp1_rr, n_boot, commission_r):
    allx = prep_shadow(rows, commission_r)
    rnd = [x for x in allx if x["code"] == "HASARD"]
    xs = [x for x in allx if x["code"] != "HASARD"]
    rep.h("1. Trades fictifs : chaque touch de FVG neuf, arme ou refuse")
    if not xs:
        rep.p("Aucun trade fictif resolu.")
        return
    rep.p("Regle fixe et identique pour tous : entree a la cloture de la bougie de touch, "
          "1 R = extreme de la bougie + buffer (borne 20..42 pts), sortie a +%.1f R ou -1 R, "
          "sinon valorisation apres l'horizon. Net = brut - spread/R." % tp1_rr)
    nets = [x["net"] for x in xs]
    gross = [x["gross"] for x in xs]
    resolved = [x for x in xs if x["res"] in ("TP1", "SL")]
    k_tp = sum(1 for x in resolved if x["res"] == "TP1")
    p0 = 1.0 / (1.0 + tp1_rr)
    lo, hi = cluster_ci(xs, lambda x: x["net"], n_boot)
    rres = [x for x in rnd if x["res"] in ("TP1", "SL")]
    k_r = sum(1 for x in rres if x["res"] == "TP1")
    if rnd:
        dpt, dlo, dhi, cov = stratified_diff(xs, rnd, lambda x: x["hour"], lambda x: x["gross"], n_boot, by_day=True)
        tpt, tlo, thi, _ = stratified_diff([x for x in xs if x["res"] in ("TP1", "SL")], rres, lambda x: x["hour"],
                                           lambda x: 1.0 if x["res"] == "TP1" else 0.0, n_boot, by_day=True)
        rnd_rows = [
            ["reference HASARD : n", len(rnd)],
            ["reference HASARD : esperance brute (R)", fnum(mean([x["gross"] for x in rnd]), 3)],
            ["reference HASARD : taux TP1 avant SL", "%s sur %d" % (fpct(k_r / len(rres)) if rres else "n/d", len(rres))],
            ["**touches - HASARD, apparie par heure : esperance brute (R)**",
             "**%s  IC 95 %% [%s ; %s]**" % (fnum(dpt, 3), fnum(dlo, 3), fnum(dhi, 3))],
            ["touches - HASARD, apparie par heure : taux TP1",
             "%s points  IC 95 %% [%s ; %s]" % (fnum(100 * tpt, 1), fnum(100 * tlo, 1), fnum(100 * thi, 1))],
            ["part des touches couverte par l'appariement", fpct(cov)],
        ]
    else:
        rnd_rows = [["reference HASARD", "absente (InpShadowRandomEvery = 0)"]]
    rep.table(["mesure", "valeur"], rnd_rows + [
        ["touches suivis", len(xs)],
        ["esperance brute (R)", fnum(mean(gross), 3)],
        ["cout moyen du spread (R)", fnum(-mean([x["cost"] for x in xs]), 3)],
        ["esperance nette (R)", fnum(mean(nets), 3)],
        ["IC 95 % nette (bootstrap)", "[%s ; %s]" % (fnum(lo, 3), fnum(hi, 3))],
        ["p-value brute vs 0 (hasard)", "%.3f" % t_pvalue(gross)],
        ["taux TP1 avant SL (resolus)", "%s sur %d" % (fpct(k_tp / len(resolved)) if resolved else "n/d", len(resolved))],
        ["taux theorique sans memoire 1/(1+%.1f)" % tp1_rr, fpct(p0)],
    ])
    rep.p("Lecture : la comparaison qui compte est touches contre HASARD (memes bougies, meme regle de "
          "sortie, entrees tirees au hasard). Le taux theorique de %.1f %% est seulement indicatif : la "
          "regle prudente (TP et SL dans la meme bougie = perte) et le controle bougie par bougie le "
          "biaisent vers le bas, meme sans aucun edge. Un edge reel = esperance brute des touches "
          "nettement superieure a celle du HASARD (IC de la difference > 0)." % (100 * p0))

    # ---- le score Local peut-il etre eleve au moment d'un touch ?
    if rnd:
        rep.h("1 bis. Le score Local au moment du touch", 3)
        th = 48
        rw = [x for x in rnd if x["hour"] and "10" <= x["hour"] < "15"]
        tw = [x for x in xs if x["hour"] and "10" <= x["hour"] < "15"]
        rep.table(["population (10h-15h NY)", "n", "Local moyen (sens)", "part Local >= %d" % th], [
            ["touches de FVG", len(tw), fnum(mean([x["local_dir"] for x in tw]), 1),
             fpct(mean([1.0 if x["local_dir"] >= th else 0.0 for x in tw])) if tw else "n/d"],
            ["bougies au hasard", len(rw), fnum(mean([x["local_dir"] for x in rw]), 1),
             fpct(mean([1.0 if x["local_dir"] >= th else 0.0 for x in rw])) if rw else "n/d"],
        ])
        rep.p("Un touch de FVG haussier se produit quand le prix vient de BAISSER : les scores rapides "
              "(M1, M5) sont alors au plus bas. Si la part des touches avec Local >= %d est nettement "
              "inferieure a celle des bougies au hasard, la condition d'armement contredit le setup "
              "qu'elle est censee filtrer." % th)

    # ---- valeur de chaque filtre
    rep.h("2. Valeur de chaque filtre", 3)
    armed = [x for x in xs if x["code"] == "OK"]
    ref = armed
    codes = Counter(x["code"] for x in xs)
    rows_t = [group_line("OK (arme)", armed, n_boot=n_boot) + ["", "reference"]]
    if rnd:
        rows_t.append(group_line("HASARD (toutes heures)", rnd, n_boot=n_boot) + ["", "etalon"])
        rw = [x for x in rnd if x["hour"] and "10" <= x["hour"] < "15"]
        if rw:
            rows_t.append(group_line("HASARD (10h-15h NY)", rw, n_boot=n_boot) + ["", "etalon fenetre"])
    for code, _ in codes.most_common():
        if code == "OK":
            continue
        rows_t.append(group_line(code, [x for x in xs if x["code"] == code], ref if len(ref) >= 2 else None, n_boot)
                      if len(ref) >= 2 else group_line(code, [x for x in xs if x["code"] == code], n_boot=n_boot) + ["", "pas assez d'armes"])
    rep.table(["groupe", "n", "TP1", "SL", "E brut", "E net", "IC 95 % net", "IC arme - refuse", "verdict"], rows_t)
    rep.p("Tous les IC de ce rapport (sauf section 7) sont obtenus en reechantillonnant des JOURS entiers : "
          "les touches d'une meme journee partagent le meme chemin de prix et ne sont pas independants.")
    rep.p("Un filtre est UTILE si les touches qu'il refuse font nettement moins bien que ceux qu'on arme "
          "(IC de la difference entierement > 0). FENETRE, AGE, CONCURRENT et SETUP_ARME ne sont pas des "
          "filtres de qualite mais leur resultat dit si l'on rate quelque chose. Attention : avec %d groupes, "
          "un IC a 95 %% qui exclut 0 par pur hasard est attendu environ %.1f fois ; ne retenir que ce qui se "
          "repete sur une autre periode." % (len(rows_t), 0.05 * len(rows_t)))

    # ---- variables
    rep.h("3. Quelles variables predisent le resultat ?", 3)
    feats = [("local_dir", "score Local dans le sens du trade"), ("global_dir", "score Global (sens)"),
             ("sup_dir", "score Superieur (sens)"), ("m5_dir", "score M5 (sens)"), ("m15_dir", "score M15 (sens)"),
             ("h1_dir", "score H1 (sens)"), ("h4_dir", "score H4 (sens)"), ("age", "age du FVG (bougies)"),
             ("size_atr", "taille du FVG / ATR M5"), ("raw_r", "distance de stop brute (pts)"),
             ("reg_out", "part du FVG hors canal de regression (%)"),
             ("reg_ctr", "part hors canal, cote oppose au trade (%)"),
             ("reg_with", "part hors canal, cote du trade (%)")]
    rows_f = []
    for k, label in feats:
        pairs = [(x[k], x["gross"]) for x in xs if not math.isnan(x[k])]
        if len(pairs) < 20:
            continue
        rho, pv = spearman_perm([a for a, _ in pairs], [b for _, b in pairs])
        # tri sur la variable SEULE : trier les paires departagerait les ex aequo par le
        # resultat et mettrait toutes les pertes dans Q1 (biais majeur pour les variables
        # a nombreux ex aequo, ex. 0 % hors canal). Ordre stable = ordre chronologique.
        srt = sorted(pairs, key=lambda t: t[0])
        qn = len(srt) // 5
        q = [mean([b for _, b in srt[i * qn:(i + 1) * qn if i < 4 else len(srt)]]) for i in range(5)]
        rows_f.append([label, len(pairs), "%+.3f" % rho, "%.3f" % pv, "%.3f" % min(1.0, pv * len(feats))]
                      + [fnum(v) for v in q])
    rep.table(["variable", "n", "rho Spearman", "p perm.", "p Bonferroni", "Q1 (bas)", "Q2", "Q3", "Q4", "Q5 (haut)"], rows_f)
    rep.p("Q1..Q5 : esperance brute (R) par quintile de la variable. Une variable utile montre une progression "
          "reguliere ET une p Bonferroni < 0,05. Avec %d variables testees, une p brute de 0,05 arrive par "
          "hasard environ une fois sur %d." % (len(feats), max(1, round(1 / (0.05 * len(feats)) * len(feats)))))

    # ---- filtre canal de regression
    regx = [x for x in xs if not math.isnan(x["reg_out"])]
    if regx:
        rep.h("3 bis. Filtre canal de la chaine de regressions : FVG hors du canal", 3)
        rep.p("Chaque touch porte la part de son FVG situee hors du canal de regression a la creation du FVG, "
              "que le filtre soit actif ou non. On compare les touches qui passeraient le filtre a ceux qui "
              "ne le passeraient pas, et au HASARD aux memes heures.")
        rows_r = []
        for key, label in (("reg_out", "un cote ou l'autre"), ("reg_ctr", "cote oppose au trade (repli profond)"),
                           ("reg_with", "cote du trade (extension)")):
            for th in (25, 50, 75, 100):
                ok = [x for x in regx if x[key] >= th - 0.05]       # 100 % = entierement hors canal
                ko = [x for x in regx if x[key] < th - 0.05]
                if len(ok) < 5 or len(ko) < 5:
                    rows_r.append([label, ">= %d %%" % th, len(ok), len(ko), "n/d", "n/d", "n/d", "n/d"])
                    continue
                dlo, dhi = cluster_diff_ci(ok, ko, lambda x: x["gross"], n_boot)
                if rnd:
                    hp, hlo, hhi, _ = stratified_diff(ok, rnd, lambda x: x["hour"], lambda x: x["gross"],
                                                      n_boot, by_day=True)
                    vs_h = "%s [%s ; %s]" % (fnum(hp, 3), fnum(hlo, 3), fnum(hhi, 3))
                else:
                    vs_h = "n/d"
                verdict = ("AIDE" if dlo > 0 else ("NUIT" if dhi < 0 else "indetermine")) if not math.isnan(dlo) else "n/d"
                rows_r.append([label, ">= %d %%" % th, len(ok), len(ko), fnum(mean([x["net"] for x in ok]), 3),
                               "[%s ; %s]" % (fnum(dlo, 3), fnum(dhi, 3)), vs_h, verdict])
        rep.table(["cote", "seuil", "n passent", "n refuses", "E net passent", "IC passent - refuses (brut)",
                   "passent - HASARD (brut, apparie)", "verdict"], rows_r)
        rep.p("Mode RETOUR AU CANAL : lire la ligne << cote oppose au trade >> (un FVG SOUS le canal pour un "
              "ACHAT). Le seuil 100 % = FVG entierement hors du canal. Seuls les retours dans le canal precedes "
              "d'une condition FVG ont une valeur ; les retours SANS_FVG sont exclus de ce tableau.")
        rep.p("Le filtre AIDE si les touches qui le passent font nettement mieux que ceux qu'il refuse "
              "(IC entierement > 0). Il ne suffit pas qu'il reduise le nombre de trades. Avec 9 lignes "
              "testees, une ligne favorable sur 9 peut etre due au hasard : la confirmer sur une autre periode.")

    # ---- mode retour : chemin A (FVG >= X % hors canal) contre chemin B (prix hors canal qui travaille le FVG)
    pa = [x for x in xs if "chemin A" in x["row"].get("raison", "")]
    pb = [x for x in xs if "chemin B" in x["row"].get("raison", "")]
    if pa or pb:
        rep.h("3 ter. Mode retour : chemin A contre chemin B", 3)
        rep.table(["chemin", "n", "TP1", "SL", "E brut", "E net", "IC 95 % net"],
                  [group_line("A : FVG hors canal (>= seuil)", pa, n_boot=n_boot) if pa else ["A", 0] + ["n/d"] * 5,
                   group_line("B : prix hors canal dans le FVG", pb, n_boot=n_boot) if pb else ["B", 0] + ["n/d"] * 5])
        if len(pa) >= 5 and len(pb) >= 5:
            dlo, dhi = cluster_diff_ci(pa, pb, lambda x: x["net"], n_boot)
            rep.p("Difference A - B (R net) : IC 95 %% [%s ; %s]." % (fnum(dlo, 3), fnum(dhi, 3)))

    # ---- seuil du score Local
    rep.h("4. Balayage du seuil Local (tous touches, toutes autres conditions ignorees)", 3)
    rows_s = []
    for th in range(-40, 90, 10):
        selx = [x for x in xs if x["local_dir"] >= th]
        sel = [x["net"] for x in selx]
        if len(sel) < 5:
            continue
        lo, hi = cluster_ci(selx, lambda x: x["net"], n_boot)
        rows_s.append([">= %d" % th, len(sel), fnum(mean(sel), 3), "[%s ; %s]" % (fnum(lo, 3), fnum(hi, 3))])
    rep.table(["seuil Local", "n", "E net", "IC 95 %"], rows_s)
    rep.p("Si l'esperance ne monte pas avec le seuil, le score Local ne trie pas les setups : le seuil "
          "ne fait que reduire le nombre de trades.")

    # ---- decoupages
    rep.h("5. Decoupages", 3)
    for key, title in (("tf", "timeframe du FVG"), ("hour", "heure NY du touch"), ("weekday", "jour de la semaine (NY)"),
                       ("d", "sens")):
        groups = defaultdict(list)
        for x in xs:
            groups[x[key]].append(x)
        rep.p("**Par %s**" % title)
        rep.table(["groupe", "n", "TP1", "SL", "E brut", "E net", "IC 95 % net"],
                  [group_line(("ACHAT" if g == 1 else "VENTE") if key == "d" else str(g), groups[g], n_boot=n_boot)
                   for g in sorted(groups)])

    # ---- taille d'echantillon
    rep.h("6. Combien de donnees faut-il ?", 3)
    nreq = n_required(nets)
    rep.p("Esperance nette observee %s R, ecart-type %.2f R : il faudrait environ **%s** trades pour qu'une "
          "esperance de cette taille soit significative (5 %%, puissance 80 %%)."
          % (fnum(mean(nets), 3), statistics.stdev(nets) if len(nets) > 2 else float("nan"),
             "infini" if math.isinf(nreq) else ("%.0f" % nreq if not math.isnan(nreq) else "n/d")))


# ==========================================================================
# Trades
# ==========================================================================
def analyze_trades(rep, rows, n_boot, risk_pct, daily_loss_pct, max_trades):
    rep.h("7. Trades")
    rs = [fl(r, "profit_r") for r in rows if not math.isnan(fl(r, "profit_r"))]
    if not rs:
        rep.p("Aucun trade ferme.")
        return
    wins = [r for r in rs if r > 0]
    losses = [r for r in rs if r < 0]
    lo, hi = boot_ci(rs, n_boot)
    pf = sum(wins) / -sum(losses) if losses else float("inf")
    days = sorted({r.get("ouverture_ny", "")[:10] for r in rows})
    rep.table(["mesure", "valeur"], [
        ["trades", len(rs)],
        ["jours avec trade", len(days)],
        ["taux de gain", fpct(len(wins) / len(rs))],
        ["esperance (R)", fnum(mean(rs), 3)],
        ["IC 95 % (bootstrap)", "[%s ; %s]" % (fnum(lo, 3), fnum(hi, 3))],
        ["p-value vs 0", "%.3f" % t_pvalue(rs)],
        ["somme (R)", fnum(sum(rs))],
        ["profit factor", "%.2f" % pf if not math.isinf(pf) else "inf"],
        ["drawdown max (R)", fnum(max_drawdown(rs))],
        ["trades necessaires pour conclure", "%.0f" % n_required(rs) if not math.isnan(n_required(rs)) and not math.isinf(n_required(rs)) else "n/d"],
    ])
    by = defaultdict(list)
    for r in rows:
        by[r.get("sortie", "?")].append(fl(r, "profit_r"))
    rep.p("**Par raison de sortie**")
    rep.table(["sortie", "n", "part", "E (R)"],
              [[k, len(v), fpct(len(v) / len(rs)), fnum(mean(v))] for k, v in sorted(by.items(), key=lambda kv: -len(kv[1]))])
    mfe = [(fl(r, "mfe_r"), fl(r, "profit_r")) for r in rows]
    lost_after_1r = sum(1 for m, p in mfe if p < 0 and m >= 1.0)
    rep.p("Trades perdants passes d'abord par +1 R : %d sur %d. Rendement capture / MFE moyen : %s."
          % (lost_after_1r, len(losses), fpct(mean(rs) / mean([m for m, _ in mfe])) if mean([m for m, _ in mfe]) > 0 else "n/d"))
    # coherence des protections
    lim_r = daily_loss_pct / risk_pct if risk_pct > 0 else float("inf")
    rep.p("Limite de perte journaliere %.1f %% = %.1f R au risque de %.2f %% ; pire journee possible avec %d trades "
          "a -1 R = %d R. %s" % (daily_loss_pct, lim_r, risk_pct, max_trades, max_trades,
                                "La limite journaliere ne peut PAS etre atteinte hors gaps/glissement : elle ne protege rien "
                                "dans les conditions normales." if max_trades < lim_r else "La limite peut etre atteinte."))


# ==========================================================================
# Decisions
# ==========================================================================
def analyze_decisions(rep, rows):
    rep.h("8. Entonnoir de decisions")
    ev = Counter(r.get("evenement", "") for r in rows)
    codes = Counter()
    for r in rows:
        if r.get("evenement") == "REFUS_ARM":
            reason = r.get("raison", "")
            codes[reason[1:reason.index("]")] if reason.startswith("[") and "]" in reason else "?"] += 1
    touches = ev["ARM"] + ev["REFUS_ARM"]
    entries = ev["SIGNAL"] + ev["ENTREE"]
    rep.table(["etape", "nombre", "part des touches"], [
        ["touches de FVG neuf", touches, "100 %"],
        ["armes", ev["ARM"], fpct(ev["ARM"] / touches) if touches else "n/d"],
        ["confirmations", ev["CONFIRM"], ""],
        ["annules / expires", ev["ANNUL"] + ev["EXPIRE"], ""],
        ["refus a l'entree", ev["REFUS_ENTREE"], ""],
        ["signaux / entrees", entries, fpct(entries / touches) if touches else "n/d"],
    ])
    if codes:
        rep.p("**Raisons des refus d'armement**")
        tot = sum(codes.values())
        rep.table(["code", "nombre", "part"], [[c, n, fpct(n / tot)] for c, n in codes.most_common()])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shadow")
    ap.add_argument("--trades")
    ap.add_argument("--decisions")
    ap.add_argument("--tp1-rr", type=float, default=TP1_RR_DEFAULT)
    ap.add_argument("--commission-r", type=float, default=0.0, help="cout supplementaire par trade, en R")
    ap.add_argument("--risk-pct", type=float, default=0.16)
    ap.add_argument("--daily-loss-pct", type=float, default=2.8)
    ap.add_argument("--max-trades", type=int, default=7)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--out", help="ecrire le rapport Markdown dans ce fichier")
    a = ap.parse_args(argv)
    if not (a.shadow or a.trades or a.decisions):
        ap.error("donner au moins --shadow, --trades ou --decisions")
    rep = Report()
    rep.h("Rapport V MODEL v2.2", 1)
    if a.shadow:
        analyze_shadow(rep, read_rows(a.shadow), a.tp1_rr, a.boot, a.commission_r)
    if a.trades:
        analyze_trades(rep, read_rows(a.trades), a.boot, a.risk_pct, a.daily_loss_pct, a.max_trades)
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
