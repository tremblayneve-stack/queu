#!/usr/bin/env python3
"""
Banc de mesure FVG : MESURER D'ABORD, construire le robot ensuite.

    python tools/fvg_banc.py --csv C:\\MT5_work\\bougies\\NAS100_s_M5.csv ^
        --csv C:\\MT5_work\\bougies\\US500_s_M5.csv --out docs/resultats/fvg_banc.md

Entree : bougies M5 exportees par tools/export_m5.py
(colonnes temps_serveur;open;high;low;close;volume;spread, heure serveur).
Les bougies M15 et H1 sont reconstruites a partir des M5.

CE QUE LE BANC FAIT
-------------------
Il suit les FVG M15 bougie M5 par bougie M5, SANS regard vers le futur (une
bougie M15 n'existe qu'a sa cloture, un pivot qu'apres ses bougies de droite),
et, a chaque contact, enregistre une entree fictive avec ses caracteristiques
(sweep a la naissance, liquidite proche, tendance H1, premium/discount,
session, chasse recente, cascade H1, confirmation M5).

Une LISTE FIGEE d'hypotheses (A a M, plus un controle a contresens) est
mesuree. Les parametres sont fixes d'avance : rien n'est balaye.

Regle de sortie identique pour tous, y compris le HASARD : entree a la
cloture M5, stop = dernier swing M5 + 0,2 ATR borne entre 1 et 2,5 ATR M5,
objectif +2 R, -1 R, sortie apres 48 bougies ; stop et objectif dans la
meme bougie = perte.

Pour chaque hypothese et chaque instrument :
  - ecart d'esperance BRUTE au hasard APPARIE PAR HEURE NY ET PAR SENS,
    IC 95 % par bootstrap de JOURS entiers ;
  - le meme ecart sur chaque MOITIE de la periode ;
  - l'esperance nette (spread de la bougie d'entree deduit).
Et pour l'ensemble des hypotheses : la p-value du MEILLEUR ecart sous
permutation (le meilleur de 14 a toujours l'air bon, meme sans avantage).

Regle de decision (ecrite AVANT de voir les donnees) : une hypothese est
RETENUE si, sur au moins 2 instruments, son ecart au hasard a un IC 95 %
entierement > 0, est positif sur les DEUX moities, et que la p-value du
meilleur sous permutation de cet instrument est < 0,05.

Bibliotheque standard uniquement.
"""

import argparse
import calendar
import csv
import math
import os
import random
import sys
import time
from collections import defaultdict

M5 = 300
PARAMS = dict(
    shift_h=7,              # serveur = NY + 7 h (PU Prime)
    atr_n=14,
    fvg_min_atr=0.25, fvg_max_atr=3.0, fvg_max_age=96,   # en bougies M15
    fvg_max_fill=0.75,
    piv_m5=2, piv_m15=2, piv_h1=3,
    liq_atr=0.75, eq_tol_atr=0.10, eq_lookback=64,
    sweep_lookback=12,      # bougies M15
    confirm_bars=3, pin_wick=0.55,
    sl_buffer=0.2, sl_min=1.0, sl_max=2.5, rr=2.0, horizon=48,
    random_every=6,
)


# ==========================================================================
# Donnees
# ==========================================================================
def parse_time(s):
    return calendar.timegm(time.strptime(s.strip(), "%Y.%m.%d %H:%M"))


def load_csv(path):
    """-> (bars, point). bars = liste de (t, o, h, l, c, v, spread_points), t = debut de bougie, heure serveur."""
    bars, dec = [], 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.reader(f, delimiter=";")
        head = next(rd)
        idx = {k.strip().lower(): i for i, k in enumerate(head)}
        for r in rd:
            if not r:
                continue
            c = r[idx["close"]]
            if "." in c and len(bars) < 2000:
                dec = max(dec, len(c.split(".")[1].rstrip("0")))
            bars.append((parse_time(r[idx["temps_serveur"]]), float(r[idx["open"]]), float(r[idx["high"]]),
                         float(r[idx["low"]]), float(r[idx["close"]]), float(r[idx.get("volume", 5)] or 0),
                         float(r[idx["spread"]]) if "spread" in idx else 0.0))
    bars.sort()
    return bars, 10.0 ** -dec


def fmix32(h):
    h &= 0xFFFFFFFF
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h


# ==========================================================================
# Moteur : bougie M5 par bougie M5, sans regard vers le futur
# ==========================================================================
class Agg:
    """Bougies d'une unite superieure reconstruites a partir des M5."""

    def __init__(self, sec):
        self.sec = sec
        self.bars = []          # bougies FERMEES : [t, o, h, l, c]
        self.cur = None

    def push(self, b):
        """Ajoute la M5 b ; retourne la liste des bougies fermees par cette M5 (0 ou 1, rarement 2)."""
        out = []
        start = b[0] - b[0] % self.sec
        if self.cur is not None and self.cur[0] != start:          # trou : la bougie precedente est close
            self.bars.append(self.cur)
            out.append(self.cur)
            self.cur = None
        if self.cur is None:
            self.cur = [start, b[1], b[2], b[3], b[4]]
        else:
            self.cur[2] = max(self.cur[2], b[2])
            self.cur[3] = min(self.cur[3], b[3])
            self.cur[4] = b[4]
        if b[0] + M5 >= start + self.sec:                           # derniere M5 du creneau
            self.bars.append(self.cur)
            out.append(self.cur)
            self.cur = None
        return out


class Atr:
    def __init__(self, n):
        self.n, self.v, self.prev, self.trs = n, 0.0, None, []

    def push(self, h, l, c):
        tr = h - l if self.prev is None else max(h - l, abs(h - self.prev), abs(l - self.prev))
        self.prev = c
        if len(self.trs) < self.n:
            self.trs.append(tr)
            self.v = sum(self.trs) / len(self.trs)
        else:
            self.v = (self.v * (self.n - 1) + tr) / self.n
        return self.v

    def ready(self):
        return len(self.trs) >= self.n


def pivot_at(bars, k, L, hi):
    """La bougie k est-elle un pivot, confirme par les L bougies suivantes ? (regle de l'EA)"""
    if k - L < 0 or k + L >= len(bars):
        return False
    x = bars[k][2] if hi else bars[k][3]
    for j in range(1, L + 1):
        if hi:
            if bars[k + j][2] >= x or bars[k - j][2] > x:
                return False
        else:
            if bars[k + j][3] <= x or bars[k - j][3] < x:
                return False
    return True


class Engine:
    def __init__(self, bars, point, p=None):
        self.p = dict(PARAMS, **(p or {}))
        self.bars, self.point = bars, point
        self.shift = self.p["shift_h"] * 3600
        self.m15, self.h1 = Agg(900), Agg(3600)
        self.atr5, self.atr15, self.atrh1 = Atr(self.p["atr_n"]), Atr(self.p["atr_n"]), Atr(self.p["atr_n"])
        self.piv5_lo, self.piv5_hi = [], []           # (indice M5, prix) confirmes
        self.piv15 = []                               # (t_confirmation, prix, +1 haut / -1 bas)
        self.trend, self.sh, self.sl, self.shb, self.slb = 0, 0.0, 0.0, True, True
        self.range_hi = self.range_lo = 0.0
        self.pools = []                               # dict(level, side, formed, swept, kind)
        self.sweeps = []                              # (t, side, kind)
        self.fvg15, self.fvgh1 = [], []
        self.pending = []                             # confirmations en attente
        self.day = None
        self.day_hi = self.day_lo = None
        self.asia = [None, None]
        self.lon = [None, None]
        self.events, self.randoms = [], []

    # ---------------------------------------------------------------- heure
    def ny(self, t):
        return t - self.shift

    def nymin(self, t):
        return (self.ny(t) % 86400) // 60

    def tday(self, t):
        """Jour de trading (17:00 -> 17:00 NY) = date de ny + 7 h."""
        return time.strftime("%Y.%m.%d", time.gmtime(self.ny(t) + 7 * 3600))

    # ---------------------------------------------------------------- liquidite
    def add_pool(self, level, side, formed, kind):
        if level is not None:
            self.pools.append(dict(level=level, side=side, formed=formed, swept=False, kind=kind))

    def session_update(self, b):
        """Plus haut / bas de la veille, de l'Asie et de Londres, a partir des M5 FERMEES."""
        close_t = b[0] + M5
        day = self.tday(b[0])
        if day != self.day:
            if self.day is not None:
                self.pools = [x for x in self.pools if x["kind"] not in ("PDH", "PDL", "ASIE", "LONDRES")]
                self.add_pool(self.day_hi, 1, b[0], "PDH")
                self.add_pool(self.day_lo, -1, b[0], "PDL")
            self.day, self.day_hi, self.day_lo = day, b[2], b[3]
            self.asia, self.lon = [None, None], [None, None]
        else:
            self.day_hi, self.day_lo = max(self.day_hi, b[2]), min(self.day_lo, b[3])
        m = (self.ny(b[0]) + 7 * 3600) % 86400 // 60                 # minutes depuis 17:00 NY
        for rng, a, z in ((self.asia, 60, 540), (self.lon, 540, 900)):
            if a <= m < z:
                rng[0] = b[2] if rng[0] is None else max(rng[0], b[2])
                rng[1] = b[3] if rng[1] is None else min(rng[1], b[3])
        mc = (self.ny(close_t) + 7 * 3600) % 86400 // 60
        if mc == 540 and self.asia[0] is not None:
            self.add_pool(self.asia[0], 1, close_t, "ASIE")
            self.add_pool(self.asia[1], -1, close_t, "ASIE")
        if mc == 900 and self.lon[0] is not None:
            self.add_pool(self.lon[0], 1, close_t, "LONDRES")
            self.add_pool(self.lon[1], -1, close_t, "LONDRES")

    def on_m15(self, k):
        bars, p = self.m15.bars, self.p
        b = bars[k]
        close_t = b[0] + 900
        a15 = self.atr15.push(b[2], b[3], b[4])
        # sweeps : meche au-dela d'un niveau non balaye, cloture revenue en deca
        for x in self.pools:
            if x["swept"] or x["formed"] > b[0]:
                continue
            if (x["side"] > 0 and b[2] > x["level"]) or (x["side"] < 0 and b[3] < x["level"]):
                x["swept"] = True
                if (x["side"] > 0 and b[4] < x["level"]) or (x["side"] < 0 and b[4] > x["level"]):
                    self.sweeps.append((close_t, x["side"], x["kind"]))
        # pivots M15 -> swings et equal highs / lows
        L = p["piv_m15"]
        q = k - L
        for hi in (True, False):
            if pivot_at(bars, q, L, hi):
                lvl = bars[q][2] if hi else bars[q][3]
                side = 1 if hi else -1
                for (tc, lv, sd) in self.piv15:
                    if sd == side and close_t - tc <= p["eq_lookback"] * 900 and abs(lv - lvl) <= p["eq_tol_atr"] * a15:
                        self.add_pool(max(lv, lvl) if hi else min(lv, lvl), side, close_t, "EQH" if hi else "EQL")
                        break
                self.piv15.append((close_t, lvl, side))
                self.add_pool(lvl, side, close_t, "SWING")
        self.piv15 = [x for x in self.piv15 if close_t - x[0] <= p["eq_lookback"] * 900]
        self.pools = [x for x in self.pools if x["kind"] in ("PDH", "PDL", "ASIE", "LONDRES")
                      or close_t - x["formed"] <= p["eq_lookback"] * 900]
        self.sweeps = [s for s in self.sweeps if close_t - s[0] <= 4 * p["sweep_lookback"] * 900]
        # FVG M15 (bougie 1 = la plus ancienne)
        if k >= 2 and self.atr15.ready():
            self.new_fvg(self.fvg15, bars[k - 2], bars[k - 1], bars[k], a15, 900, True)

    def on_h1(self, k):
        bars, L = self.h1.bars, self.p["piv_h1"]
        b = bars[k]
        ah = self.atrh1.push(b[2], b[3], b[4])
        q = k - L
        if pivot_at(bars, q, L, True):
            self.sh, self.shb, self.range_hi = bars[q][2], False, bars[q][2]
        if pivot_at(bars, q, L, False):
            self.sl, self.slb, self.range_lo = bars[q][3], False, bars[q][3]
        if not self.shb and self.sh > 0 and b[4] > self.sh:
            self.trend, self.shb = 1, True
        if not self.slb and self.sl > 0 and b[4] < self.sl:
            self.trend, self.slb = -1, True
        if k >= 2 and self.atrh1.ready():
            self.new_fvg(self.fvgh1, bars[k - 2], bars[k - 1], b, ah, 3600, False)

    def new_fvg(self, lst, c1, c2, c3, atr, sec, full):
        p = self.p
        if c3[3] > c1[2]:
            d, bot, top = 1, c1[2], c3[3]
        elif c3[2] < c1[3]:
            d, bot, top = -1, c3[2], c1[3]
        else:
            return
        if not (p["fvg_min_atr"] * atr <= top - bot <= p["fvg_max_atr"] * atr):
            return
        created = c3[0] + sec
        f = dict(d=d, top=top, bot=bot, created=created, sec=sec, state=0, fill=0.0, touches=0,
                 size_atr=(top - bot) / atr)
        if full:
            span = p["sweep_lookback"] * 900
            # deplacement (bougie 2) ne d'une chasse des stops OPPOSES dans les 3 h precedentes
            f["sweep"] = any(s[1] == -d and s[0] <= c2[0] + sec and c2[0] + sec - s[0] <= span for s in self.sweeps)
        lst.append(f)

    # ---------------------------------------------------------------- FVG et M5
    @staticmethod
    def apply(f, b, max_age):
        """Etats de l'EA : 0 frais, 1 touche, 2 reaction, 3 mort. Retourne True sur un nouveau contact."""
        if f["state"] == 3 or b[0] < f["created"]:
            return False
        h = f["top"] - f["bot"]
        if (b[0] - f["created"]) // f["sec"] > max_age:
            f["state"] = 3
            return False
        d = f["d"]
        inz = b[3] <= f["top"] if d > 0 else b[2] >= f["bot"]
        dead = b[4] < f["bot"] if d > 0 else b[4] > f["top"]
        if inz:
            fill = (f["top"] - b[3]) / h if d > 0 else (b[2] - f["bot"]) / h
            f["fill"] = max(f["fill"], min(1.0, max(0.0, fill)))
        if dead or f["fill"] > PARAMS["fvg_max_fill"]:
            f["state"] = 3
            return False
        if f["state"] == 1:
            if (b[3] > f["top"]) if d > 0 else (b[2] < f["bot"]):
                f["state"], f["touches"] = 2, f["touches"] + 1
            return False
        if inz and f["state"] in (0, 2):
            f["state"] = 1
            return True
        return False

    def confirm(self, i, f):
        """Rejet (meche >= 55 % dans le FVG, cloture dans la bonne moitie) ou engulfing."""
        b, pb = self.bars[i], self.bars[i - 1]
        rng = b[2] - b[3]
        if rng <= 0:
            return False
        d = f["d"]
        inz = b[3] <= f["top"] if d > 0 else b[2] >= f["bot"]
        wick = (min(b[1], b[4]) - b[3]) if d > 0 else (b[2] - max(b[1], b[4]))
        good = b[4] >= b[3] + 0.5 * rng if d > 0 else b[4] <= b[2] - 0.5 * rng
        if inz and wick >= self.p["pin_wick"] * rng and good:
            return True
        if d > 0:
            eng = b[4] > b[1] and pb[4] < pb[1] and b[4] >= pb[1] and b[1] <= pb[4]
        else:
            eng = b[4] < b[1] and pb[4] > pb[1] and b[4] <= pb[1] and b[1] >= pb[4]
        return eng and abs(b[4] - b[1]) > abs(pb[4] - pb[1])

    def stop_dist(self, i, d, entry):
        p, a = self.p, self.atr5.v
        dist = p["sl_min"] * a
        piv = self.piv5_lo if d > 0 else self.piv5_hi
        for k in range(len(piv) - 1, -1, -1):
            idx, lv = piv[k]
            if i - idx > 200:
                break
            if (d > 0 and lv < entry) or (d < 0 and lv > entry):
                dist = abs(entry - lv) + p["sl_buffer"] * a
                break
        return min(max(dist, p["sl_min"] * a), p["sl_max"] * a)

    def outcome(self, i, d, entry, R):
        """Seule partie qui lit le futur : le RESULTAT d'une entree deja decidee."""
        p = self.p
        for j in range(i + 1, min(len(self.bars), i + 1 + p["horizon"])):
            b = self.bars[j]
            fav = (b[2] - entry) / R if d > 0 else (entry - b[3]) / R
            adv = (b[3] - entry) / R if d > 0 else (entry - b[2]) / R
            if adv <= -1.0:
                return -1.0
            if fav >= p["rr"]:
                return p["rr"]
        j = min(len(self.bars) - 1, i + p["horizon"])
        if j <= i:
            return None
        return d * (self.bars[j][4] - entry) / R

    def record(self, lst, i, d, **feat):
        b = self.bars[i]
        R = self.stop_dist(i, d, b[4])
        r = self.outcome(i, d, b[4], R)
        if r is None or R <= 0:
            return
        rr = self.outcome(i, -d, b[4], self.stop_dist(i, -d, b[4])) if feat.pop("with_rev", False) else None
        ny = self.ny(b[0] + M5)
        e = dict(i=i, day=self.tday(b[0]), hour=time.gmtime(ny).tm_hour, d=d, r=r,
                 cost=b[6] * self.point / R, rev=rr)
        e.update(feat)
        lst.append(e)

    def features(self, f, i):
        b, p = self.bars[i], self.p
        close_t = b[0] + M5
        a15 = self.atr15.v
        dist = min([0.0 if f["bot"] <= x["level"] <= f["top"] else min(abs(x["level"] - f["top"]), abs(x["level"] - f["bot"]))
                    for x in self.pools if not x["swept"] and x["formed"] <= close_t] or [math.inf])
        mid = (f["top"] + f["bot"]) / 2
        if self.range_hi > self.range_lo > 0:
            eq = (self.range_hi + self.range_lo) / 2
            pd = mid <= eq if f["d"] > 0 else mid >= eq
        else:
            pd = False
        m = self.nymin(close_t)
        span = p["sweep_lookback"] * 900
        return dict(
            fresh=f["touches"] == 0,
            sweep=f["sweep"],
            liq=dist <= p["liq_atr"] * a15,
            trend=self.trend == f["d"],
            pd=pd,
            ny2h=570 <= m < 690,
            vol=(570 <= m < 690) or (480 <= m < 660) or (120 <= m < 300),
            recent=any(s[1] == -f["d"] and 0 <= close_t - s[0] <= span for s in self.sweeps),
            cascade=any(g["state"] != 3 and g["d"] == f["d"] and g["bot"] <= f["top"] and g["top"] >= f["bot"]
                        for g in self.fvgh1),
            size_atr=f["size_atr"],
        )

    def run(self):
        p, bars = self.p, self.bars
        L5 = p["piv_m5"]
        for i, b in enumerate(bars):
            self.atr5.push(b[2], b[3], b[4])
            q = i - L5
            if pivot_at(bars, q, L5, False):
                self.piv5_lo.append((q, bars[q][3]))
            if pivot_at(bars, q, L5, True):
                self.piv5_hi.append((q, bars[q][2]))
            self.session_update(b)
            for _ in self.m15.push(b):
                self.on_m15(len(self.m15.bars) - 1)
            for _ in self.h1.push(b):
                self.on_h1(len(self.h1.bars) - 1)
            if not (self.atr5.ready() and self.atr15.ready() and i > 0):
                continue
            close_t = b[0] + M5
            # 1) confirmations en attente
            keep = []
            for pd in self.pending:
                f = pd["f"]
                if f["state"] == 3:
                    continue
                if self.confirm(i, f):
                    self.record(self.events, i, f["d"], kind="conf", **pd["feat"])
                    continue
                pd["left"] -= 1
                if pd["left"] > 0:
                    keep.append(pd)
            self.pending = keep
            # 2) la bougie M5 fermee met a jour les FVG
            for f in self.fvgh1:
                self.apply(f, b, p["fvg_max_age"])
            for f in self.fvg15:
                if self.apply(f, b, p["fvg_max_age"]):
                    feat = self.features(f, i)
                    self.record(self.events, i, f["d"], kind="touch", with_rev=True, **feat)
                    if self.confirm(i, f):
                        self.record(self.events, i, f["d"], kind="conf", **feat)
                    elif p["confirm_bars"] > 1:
                        self.pending.append(dict(f=f, feat=feat, left=p["confirm_bars"] - 1))
            self.fvg15 = [f for f in self.fvg15 if f["state"] != 3]
            self.fvgh1 = [f for f in self.fvgh1 if f["state"] != 3]
            # 3) reference HASARD : 1 bougie sur N, du lundi au vendredi NY, sens tire d'un hachage
            k = b[0] // M5
            if p["random_every"] and k % p["random_every"] == 0 and time.gmtime(self.ny(close_t)).tm_wday < 5:
                self.record(self.randoms, i, 1 if fmix32(k ^ 0x9E3779B9) & 1 else -1)
        return self


# ==========================================================================
# Hypotheses figees
# ==========================================================================
def n_conf(e):
    return int(e["trend"]) + int(e["liq"] or e["sweep"]) + int(e["vol"]) + int(e["recent"])


HYPOTHESES = [
    ("A", "FVG M15 frais, premier contact", "touch", lambda e: e["fresh"]),
    ("B", "FVG M15, tout contact (frais + reaction)", "touch", lambda e: True),
    ("C", "A + ne d'une chasse de stops opposee", "touch", lambda e: e["fresh"] and e["sweep"]),
    ("D", "A + liquidite non balayee a < 0,75 ATR", "touch", lambda e: e["fresh"] and e["liq"]),
    ("E", "A + tendance H1 dans le sens", "touch", lambda e: e["fresh"] and e["trend"]),
    ("F", "A + zone discount / premium H1", "touch", lambda e: e["fresh"] and e["pd"]),
    ("G", "A + 09:30-11:30 NY", "touch", lambda e: e["fresh"] and e["ny2h"]),
    ("H", "A + chasse opposee dans les 3 h", "touch", lambda e: e["fresh"] and e["recent"]),
    ("I", "A + cascade avec un FVG H1", "touch", lambda e: e["fresh"] and e["cascade"]),
    ("J", "A + confirmation M5 (entree a la confirmation)", "conf", lambda e: e["fresh"]),
    ("K", "C + J : chasse, FVG, confirmation", "conf", lambda e: e["fresh"] and e["sweep"]),
    ("L", "4 confluences sur 5 (profil conservateur)", "conf", lambda e: e["fresh"] and n_conf(e) >= 3),
    ("M", "3 confluences sur 5 (profil agressif)", "conf", lambda e: e["fresh"] and n_conf(e) >= 2),
    ("Z", "controle : A a CONTRESENS", "rev", lambda e: e["fresh"]),
]


def select(events, kind, pred):
    out = []
    for e in events:
        if kind == "rev":
            if e["kind"] == "touch" and e["rev"] is not None and pred(e):
                x = dict(e)
                x["d"], x["r"] = -e["d"], e["rev"]
                out.append(x)
        elif e["kind"] == kind and pred(e):
            out.append(e)
    return out


# ==========================================================================
# Statistiques (apparie heure + sens, bootstrap de jours)
# ==========================================================================
def strata(xs):
    g = defaultdict(lambda: [0.0, 0])
    for x in xs:
        s = g[(x["hour"], x["d"])]
        s[0] += x["r"]
        s[1] += 1
    return g


def matched_point(a, gb):
    ga = strata(a)
    ks = [k for k in ga if k in gb and gb[k][1] >= 2]
    n = sum(ga[k][1] for k in ks)
    if not n:
        return float("nan"), 0.0
    return sum(ga[k][1] / n * (ga[k][0] / ga[k][1] - gb[k][0] / gb[k][1]) for k in ks), n / max(len(a), 1)


def matched_boot(a, b, n_boot, seed):
    """IC 95 % de l'ecart apparie, jours reechantillonnes EN COMMUN pour a et b."""
    da, db = defaultdict(lambda: defaultdict(lambda: [0.0, 0])), defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    for src, dst in ((a, da), (b, db)):
        for x in src:
            s = dst[x["day"]][(x["hour"], x["d"])]
            s[0] += x["r"]
            s[1] += 1
    days = sorted(set(da) | set(db))
    if len(days) < 5 or not a:
        return float("nan"), float("nan")
    rng = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        ga, gb = defaultdict(lambda: [0.0, 0]), defaultdict(lambda: [0.0, 0])
        for _ in days:
            dd = days[rng.randrange(len(days))]
            for k, v in da.get(dd, {}).items():
                ga[k][0] += v[0]
                ga[k][1] += v[1]
            for k, v in db.get(dd, {}).items():
                gb[k][0] += v[0]
                gb[k][1] += v[1]
        ks = [k for k in ga if k in gb and gb[k][1] >= 2]
        n = sum(ga[k][1] for k in ks)
        if n:
            vals.append(sum(ga[k][1] / n * (ga[k][0] / ga[k][1] - gb[k][0] / gb[k][1]) for k in ks))
    if len(vals) < n_boot // 2:
        return float("nan"), float("nan")
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[min(len(vals) - 1, int(0.975 * len(vals)))]


def perm_best(sets, rnd, n_perm, seed):
    """Distribution du MEILLEUR ecart quand chaque entree recoit le resultat d'une entree HASARD
    de meme heure et meme sens (aucun avantage par construction). Une entree partagee par
    plusieurs hypotheses recoit le MEME tirage : la structure d'imbrication est conservee."""
    pool = defaultdict(list)
    for x in rnd:
        pool[(x["hour"], x["d"])].append(x["r"])
    gb = strata(rnd)
    rng = random.Random(seed)
    best = []
    for _ in range(n_perm):
        draw = {}
        m = -math.inf
        for xs in sets:
            ys = []
            for x in xs:
                k = (x["hour"], x["d"])
                if len(pool.get(k, ())) < 2:
                    continue
                key = (x["i"], x["d"])
                if key not in draw:
                    draw[key] = pool[k][rng.randrange(len(pool[k]))]
                ys.append(dict(hour=x["hour"], d=x["d"], r=draw[key]))
            v, _ = matched_point(ys, gb)
            if not math.isnan(v):
                m = max(m, v)
        best.append(m)
    return best


def fnum(v, d=3):
    return "n/d" if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))) else ("%+." + str(d) + "f") % v


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


# ==========================================================================
# Rapport
# ==========================================================================
def evaluate(name, eng, n_boot, n_perm, min_n):
    ev, rnd = eng.events, eng.randoms
    days = sorted({x["day"] for x in rnd} | {x["day"] for x in ev})
    cut = days[len(days) // 2] if days else ""
    gb = strata(rnd)
    res = []
    sets = []
    for code, label, kind, pred in HYPOTHESES:
        xs = select(ev, kind, pred)
        sets.append(xs)
        pt, cov = matched_point(xs, gb)
        lo, hi = matched_boot(xs, rnd, n_boot, 17) if len(xs) >= min_n else (float("nan"), float("nan"))
        h1 = [x for x in xs if x["day"] < cut]
        h2 = [x for x in xs if x["day"] >= cut]
        p1, _ = matched_point(h1, strata([x for x in rnd if x["day"] < cut]))
        p2, _ = matched_point(h2, strata([x for x in rnd if x["day"] >= cut]))
        res.append(dict(code=code, label=label, n=len(xs), gross=mean([x["r"] for x in xs]),
                        net=mean([x["r"] - x["cost"] for x in xs]), diff=pt, lo=lo, hi=hi, cov=cov, h1=p1, h2=p2,
                        ok=len(xs) >= min_n))
    best_obs = max((r["diff"] for r in res if r["ok"] and not math.isnan(r["diff"])), default=float("nan"))
    null = perm_best([s for s, r in zip(sets, res) if r["ok"]], rnd, n_perm, 23) if n_perm else []
    pbest = (sum(1 for v in null if v >= best_obs) + 1) / (len(null) + 1) if null and not math.isnan(best_obs) else float("nan")
    null.sort()
    return dict(name=name, res=res, rnd=rnd, cut=cut, days=days, pbest=pbest, best=best_obs,
                null95=null[int(0.95 * len(null))] if null else float("nan"), n_events=len(ev))


def passes(r, pbest):
    return r["ok"] and r["lo"] > 0 and r["h1"] > 0 and r["h2"] > 0 and pbest < 0.05


def report(results):
    L = ["# Banc de mesure FVG", "",
         "Regle de sortie identique pour toutes les entrees, HASARD compris : cloture M5, stop au dernier swing "
         "M5 + 0,2 ATR (borne 1 a 2,5 ATR), +%.1f R / -1 R, %d bougies au plus. **Ecart** = esperance brute de "
         "l'hypothese moins celle du HASARD **a la meme heure NY et dans le meme sens**, IC 95 %% par bootstrap "
         "de jours. Moities = meme ecart sur la 1re et la 2e moitie de la periode." % (PARAMS["rr"], PARAMS["horizon"]), ""]
    for R in results:
        rnd = R["rnd"]
        L += ["## %s" % R["name"], "",
              "%d jours (%s -> %s), coupure des moities au %s. HASARD : %d entrees, esperance brute %s R. "
              "Contacts et confirmations enregistres : %d." % (len(R["days"]), R["days"][0] if R["days"] else "?",
                                                              R["days"][-1] if R["days"] else "?", R["cut"], len(rnd),
                                                              fnum(mean([x["r"] for x in rnd])), R["n_events"]), "",
              "| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for r in R["res"]:
            if not r["ok"]:
                v = "trop peu (n < seuil)"
            elif math.isnan(r["lo"]):
                v = "n/d"
            elif r["lo"] > 0:
                v = "MEILLEUR" + (" et stable" if r["h1"] > 0 and r["h2"] > 0 else ", instable")
            elif r["hi"] < 0:
                v = "PIRE"
            else:
                v = "= hasard"
            L.append("| %s | %s | %d | %s | %s | **%s** | [%s ; %s] | %s | %s | %s |" % (
                r["code"], r["label"], r["n"], fnum(r["gross"]), fnum(r["net"]), fnum(r["diff"]), fnum(r["lo"]),
                fnum(r["hi"]), fnum(r["h1"]), fnum(r["h2"]), v))
        L += ["", "Meilleur ecart observe : **%s R**. Sous le hasard (permutation), le meilleur des hypotheses "
              "atteint %s R une fois sur 20. **p-value du meilleur = %s** : %s" % (
                  fnum(R["best"]), fnum(R["null95"]), fnum(R["pbest"], 3).lstrip("+"),
                  "le meilleur ecart depasse ce que le hasard produit seul." if R["pbest"] < 0.05 else
                  "le meilleur ecart est a la portee du hasard seul (%d essais) ; rien ici n'est une decouverte."
                  % len(HYPOTHESES)), ""]
    # verdict global
    L += ["## Verdict (regle ecrite avant les donnees)", "",
          "Une hypothese est RETENUE si, sur au moins 2 instruments : IC 95 % de l'ecart > 0, ecart positif sur "
          "les deux moities, et p-value du meilleur < 0,05 sur cet instrument.", "",
          "| hypothese | " + " | ".join(R["name"] for R in results) + " | retenue ? |",
          "|---|" + "---|" * len(results) + "---|"]
    kept = []
    for j, (code, label, _, _) in enumerate(HYPOTHESES):
        cells, wins = [], 0
        for R in results:
            r = R["res"][j]
            ok = passes(r, R["pbest"])
            wins += ok
            cells.append(("**OUI** " if ok else "non ") + fnum(r["diff"]))
        keep = wins >= 2 and code != "Z"
        if keep:
            kept.append(code)
        L.append("| %s %s | %s | %s |" % (code, label, " | ".join(cells), "**RETENUE**" if keep else "non"))
    L += ["", ("Hypotheses retenues : **%s**. Seules elles iront dans le robot." % ", ".join(kept)) if kept else
          "**Aucune hypothese retenue.** Construire un robot FVG sur ces bases serait construire sur du hasard.", ""]
    if len(results) < 2:
        L += ["ATTENTION : un seul instrument fourni ; la regle en exige deux. Aucun verdict possible.", ""]
    return "\n".join(L) + "\n", kept


# ==========================================================================
# Monde synthetique (controle) : marche aleatoire, volatilite selon l'heure
# ==========================================================================
def synthetic_bars(days=120, seed=1, start="2025.01.06 00:00", price=20000.0, drift=0.0, shift_h=7):
    rng = random.Random(seed)
    t0 = parse_time(start)
    bars, p = [], price
    for k in range(days * 288):
        t = t0 + k * M5
        ny = t - shift_h * 3600
        wd = time.gmtime(ny + 7 * 3600).tm_wday
        if wd >= 5:
            continue
        m = (ny % 86400) // 60
        vol = 0.0006 if 570 <= m < 960 else 0.0003
        o = p
        path = [o]
        for _ in range(4):
            path.append(path[-1] * (1 + drift + rng.gauss(0, vol / 2)))
        c = path[-1]
        h, l = max(path) * (1 + abs(rng.gauss(0, vol / 4))), min(path) * (1 - abs(rng.gauss(0, vol / 4)))
        bars.append((t, round(o, 2), round(h, 2), round(l, 2), round(c, 2), 100.0, 150.0))
        p = c
    return bars, 0.01


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", action="append", default=[], help="bougies M5 (export_m5.py), une fois par instrument")
    ap.add_argument("--du", help="AAAA.MM.JJ : ignorer les bougies avant (garder ~1 semaine de marge)")
    ap.add_argument("--au", help="AAAA.MM.JJ : ignorer les bougies apres")
    ap.add_argument("--synthetique", type=int, default=0, help="N mondes aleatoires (controle), sans CSV")
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--perm", type=int, default=300)
    ap.add_argument("--min-n", type=int, default=60, help="effectif minimum pour juger une hypothese")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if not a.csv and not a.synthetique:
        ap.error("donner --csv (un par instrument) ou --synthetique N")
    results = []
    for path in a.csv:
        bars, point = load_csv(path)
        if a.du:
            bars = [b for b in bars if b[0] >= parse_time(a.du + " 00:00")]
        if a.au:
            bars = [b for b in bars if b[0] < parse_time(a.au + " 00:00")]
        name = os.path.basename(path).rsplit(".", 1)[0]
        print("%s : %d bougies M5, point %g ..." % (name, len(bars), point), flush=True)
        results.append(evaluate(name, Engine(bars, point).run(), a.boot, a.perm, a.min_n))
    for s in range(a.synthetique):
        bars, point = synthetic_bars(seed=s + 1)
        results.append(evaluate("synthetique_%d" % (s + 1), Engine(bars, point).run(), a.boot, a.perm, a.min_n))
    txt, _ = report(results)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
