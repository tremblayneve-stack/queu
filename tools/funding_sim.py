#!/usr/bin/env python3
"""
Simulateur hors MetaTrader de FundingExtremeBTC.mq5.

Meme logique, bougie par bougie : reglements du funding (UTC -> heure serveur
avec l'heure d'ete US), z-score, biais contrarian, confirmation EMA, entree,
stop / objectif en ATR, break-even, sorties temps et normalisation, trades
fictifs (EXTREME, NORMAL, OK) et reference HASARD. Il ecrit les memes fichiers
que l'EA (FUNDBTC_decisions.csv, FUNDBTC_shadow.csv, FUNDBTC_trades.csv),
lus par tools/funding_analyze.py.

Donnees :
  - reelles : bougies M1 exportees de MT5 (tools/vmodel22_export_mt5.py) et
    CSV du funding (tools/funding_download.py) ;
  - synthetiques : prix BTC 24/7 et funding qui suit l'euphorie recente de la
    foule. --effect 0 = le funding extreme ne predit RIEN (controle negatif) ;
    --effect > 0 = apres un funding extreme le prix repart a contre-sens
    (controle positif).

    python3 tools/funding_sim.py run --synthetic --days 730 --effect 0 --out sim_f0
    python3 tools/funding_sim.py run --m1 BTC_M1.csv --point 0.01 --funding funding_BTCUSDT.csv --out sim_reel
    python3 tools/funding_sim.py compare ea/FUNDBTC_decisions.csv sim_reel/FUNDBTC_decisions.csv

Ecarts connus avec l'EA : gestion intra-bougie sur M1 (ouverture -> extreme
defavorable -> extreme favorable -> cloture), lots continus.

Bibliotheque standard uniquement.
"""

import argparse
import bisect
import calendar
import csv
import math
import os
import random
import sys
import time
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vmodel22_sim import (fmix32, fmt_time, is_us_dst, load_m1, parse_time,  # noqa: E402
                          utc_to_ny)

VERSION = "FUND-1.00"
T, O, H, L, C = 0, 1, 2, 3, 4

DEC_HEADER = "heure_serveur;heure_ny;evenement;sens;reglement_utc;taux;z;cloture;ema;atr;spread;raison"
SH_HEADER = ("touch_ny;sens;code;raison;entree;r_pts;r_brut_pts;spread_pts;atr_pts;resultat;bougies_resultat;r_final;"
             "mfe_r;mae_r;funding_rate;funding_z;reglement_utc")
TR_HEADER = ("ouverture_ny;fermeture_ny;sens;reglement_utc;funding_rate;funding_z;entree;sl;tp;sl_dist;lot;risque;"
             "mfe_r;mae_r;profit;profit_r;sortie;ticket")


@dataclass
class Params:
    """Memes noms et valeurs par defaut que les inputs de l'EA."""
    trade_enabled: bool = False
    stale_hours: int = 12
    time_mode: str = "aligned"
    aligned_shift_h: int = 7
    manual_gmt_offset: int = 2
    manual_us_dst: bool = True
    signal: str = "zscore"              # zscore | threshold | both
    z_lookback: int = 90
    z_entry: float = 2.0
    z_exit: float = 0.5
    high_rate: float = 0.0005
    low_rate: float = -0.0002
    allow_long: bool = True
    allow_short: bool = True
    tf_sec: int = 3600
    confirm: str = "cross"              # none | close | cross
    ema_period: int = 20
    entry_hours: int = 8
    risk_pct: float = 0.16
    atr_period: int = 14
    sl_atr: float = 2.0
    rr: float = 2.0
    break_even_r: float = 1.0
    max_hold_hours: int = 48
    exit_on_normalize: bool = True
    max_spread_sl_pct: float = 10.0
    shadow_hours: int = 48
    shadow_random_every: int = 4
    balance: float = 10000.0


# ==========================================================================
# Heure
# ==========================================================================
def utc_to_server(utc, p):
    if p.time_mode == "aligned":
        return utc_to_ny(utc) + p.aligned_shift_h * 3600
    s = utc + p.manual_gmt_offset * 3600
    if p.manual_us_dst and is_us_dst(utc):
        s += 3600
    return s


def server_to_ny(srv, p):
    if p.time_mode == "aligned":
        return srv - p.aligned_shift_h * 3600
    utc = srv - p.manual_gmt_offset * 3600
    if p.manual_us_dst and is_us_dst(utc):
        utc -= 3600
    return utc_to_ny(utc)


def dir_str(d):
    return "ACHAT" if d > 0 else ("VENTE" if d < 0 else "-")


# ==========================================================================
# Funding
# ==========================================================================
class Funding:
    """Reglements tries : heures serveur, heures UTC, taux."""

    def __init__(self, rows, p):
        self.utc, self.srv, self.rate = [], [], []
        for ms, r in sorted(rows):
            u = int(ms // 1000)
            if self.utc and u <= self.utc[-1]:
                continue
            self.utc.append(u)
            self.srv.append(utc_to_server(u, p))
            self.rate.append(float(r))

    def __len__(self):
        return len(self.utc)

    def index_at(self, t):
        """Dernier reglement dont l'heure serveur <= t (comme IndexAt de l'EA)."""
        return bisect.bisect_right(self.srv, t) - 1

    def zscore(self, idx, n):
        if idx < n or n < 2:
            return False, 0.0
        w = self.rate[idx - n:idx]
        mean = sum(w) / n
        var = sum(x * x for x in w) / n - mean * mean
        if var <= 0:
            return False, 0.0
        return True, (self.rate[idx] - mean) / math.sqrt(var)


def bias(rate, z, zok, p):
    bz = (-1 if z >= p.z_entry else (1 if z <= -p.z_entry else 0)) if zok else 0
    bt = -1 if rate >= p.high_rate else (1 if rate <= p.low_rate else 0)
    if p.signal == "zscore":
        b = bz
    elif p.signal == "threshold":
        b = bt
    else:
        b = bz if bz == bt else 0
    if b > 0 and not p.allow_long:
        return 0
    if b < 0 and not p.allow_short:
        return 0
    return b


def is_normalized(d, rate, z, zok, p):
    if p.signal == "threshold":
        return rate < p.high_rate * 0.5 if d < 0 else rate > p.low_rate * 0.5
    return zok and abs(z) <= p.z_exit


def load_funding_csv(path):
    rows = []
    with open(path) as f:
        for ln in f:
            parts = ln.strip().split(",")
            if len(parts) < 2:
                continue
            try:
                ms = int(float(parts[0]))
            except ValueError:
                continue
            if ms > 0:
                rows.append((ms, float(parts[1])))
    return rows


# ==========================================================================
# Simulateur
# ==========================================================================
class Sim:
    def __init__(self, p, funding_rows, tag="sim"):
        self.p = p
        self.f = Funding(funding_rows, p)
        self.tag = tag
        self.bars = []                       # bougies InpTF fermees
        self.ema, self.tr, self.atr = [], [], []
        self.cur = None
        self.last_idx = -1
        self.setup = None
        self.pos = None
        self.shadows = []
        self.rows_dec, self.rows_sh, self.rows_tr = [], [], []
        self.now = 0
        self.bid = self.ask = 0.0
        self.ticket = 0

    # -------------------------------------------------------------- indicateurs (facon MT5)
    def _on_close(self, bar):
        self.bars.append(bar)
        c = bar[C]
        k = 2.0 / (self.p.ema_period + 1.0)
        self.ema.append(c if not self.ema else c * k + self.ema[-1] * (1 - k))
        n = len(self.bars)
        tr = bar[H] - bar[L] if n == 1 else max(bar[H], self.bars[-2][C]) - min(bar[L], self.bars[-2][C])
        self.tr.append(tr)
        P = self.p.atr_period
        if n < P:
            a = 0.0
        elif n == P:
            a = sum(self.tr[-P:]) / P
        else:
            a = self.atr[-1] + (tr - self.tr[-1 - P]) / P
        self.atr.append(a)

    # -------------------------------------------------------------- journaux
    def log(self, ev, d, idx, z, reason, close=0.0, ema=0.0, atr=0.0):
        f = self.f
        self.rows_dec.append([fmt_time(self.now), fmt_time(server_to_ny(self.now, self.p)), ev, dir_str(d),
                              fmt_time(f.utc[idx], False) if idx >= 0 else "",
                              "%.6f" % f.rate[idx] if idx >= 0 else "", "%.2f" % z,
                              "%.2f" % close if close > 0 else "", "%.2f" % ema if ema > 0 else "",
                              "%.2f" % atr if atr > 0 else "", "%.2f" % (self.ask - self.bid),
                              reason.replace(";", ","), VERSION, self.tag])

    # -------------------------------------------------------------- trades fictifs
    def add_shadow(self, b, d, code, reason, atr, rate, z, settle_utc):
        if d == 0 or atr <= 0:
            return
        self.shadows.append(dict(t=b[T], d=d, code=code, reason=reason, entry=b[C], R=self.p.sl_atr * atr,
                                 spread=self.ask - self.bid, atr=atr, rate=rate, z=z, settle=settle_utc,
                                 bars=0, mfe=0.0, mae=0.0, res="", btr=0, rf=0.0))

    def update_shadows(self, b):
        horizon = max(1, round(self.p.shadow_hours * 3600.0 / self.p.tf_sec))
        keep = []
        for s in self.shadows:
            if b[T] > s["t"] and not s["res"]:
                R, d = s["R"], s["d"]
                fav = (b[H] - s["entry"]) / R if d > 0 else (s["entry"] - b[L]) / R
                adv = (b[L] - s["entry"]) / R if d > 0 else (s["entry"] - b[H]) / R
                s["bars"] += 1
                s["mfe"] = max(s["mfe"], fav)
                s["mae"] = min(s["mae"], adv)
                if adv <= -1.0:
                    s["res"], s["rf"] = "SL", -1.0
                elif fav >= self.p.rr:
                    s["res"], s["rf"] = "TP", self.p.rr
                elif s["bars"] >= horizon:
                    s["res"], s["rf"] = "TEMPS", d * (b[C] - s["entry"]) / R
                if s["res"]:
                    s["btr"] = s["bars"]
                    self.rows_sh.append([
                        fmt_time(server_to_ny(s["t"], self.p), False), dir_str(d), s["code"],
                        s["reason"].replace(";", ","), "%.2f" % s["entry"], "%.2f" % R, "%.2f" % R,
                        "%.2f" % s["spread"], "%.2f" % s["atr"], s["res"], str(s["btr"]), "%.3f" % s["rf"],
                        "%.3f" % s["mfe"], "%.3f" % s["mae"], "%.6f" % s["rate"], "%.2f" % s["z"],
                        fmt_time(s["settle"], False) if s["settle"] else "", VERSION, self.tag])
                    continue
            keep.append(s)
        self.shadows = keep

    # -------------------------------------------------------------- position
    def pos_r(self, bid):
        ps = self.pos
        ask = bid + (self.ask - self.bid)
        return (bid - ps["entry"]) / ps["dist"] if ps["d"] > 0 else (ps["entry"] - ask) / ps["dist"]

    def close_pos(self, exit_price_bidask, reason, t):
        """Sortie au prix donne (Bid pour un achat, Ask pour une vente)."""
        ps = self.pos
        r = (exit_price_bidask - ps["entry"]) / ps["dist"] if ps["d"] > 0 else (ps["entry"] - exit_price_bidask) / ps["dist"]
        risk = self.p.balance * self.p.risk_pct / 100.0
        self.rows_tr.append([fmt_time(server_to_ny(ps["open"], self.p), False), fmt_time(server_to_ny(t, self.p), False),
                             dir_str(ps["d"]), fmt_time(self.f.utc[ps["idx"]], False), "%.6f" % ps["rate"],
                             "%.2f" % ps["z"], "%.2f" % ps["entry"], "%.2f" % ps["sl0"], "%.2f" % ps["tp"],
                             "%.2f" % ps["dist"], "", "%.2f" % risk, "%.2f" % ps["mfe"], "%.2f" % ps["mae"],
                             "%.2f" % (r * risk), "%.2f" % r, reason, str(ps["ticket"]), VERSION, self.tag])
        self.log("BILAN", ps["d"], ps["idx"], ps["z"], "%s : %.2f R" % (reason, r))
        self.pos = None

    def manage_price(self, bid, t):
        ps = self.pos
        if ps is None:
            return
        ask = bid + (self.ask - self.bid)
        d = ps["d"]
        if (d > 0 and bid <= ps["sl"]) or (d < 0 and ask >= ps["sl"]):
            return self.close_pos(ps["sl"], "BE" if ps["be"] else "SL", t)
        if (d > 0 and bid >= ps["tp"]) or (d < 0 and ask <= ps["tp"]):
            return self.close_pos(ps["tp"], "TP", t)
        r = self.pos_r(bid)
        ps["mfe"] = max(ps["mfe"], r)
        ps["mae"] = min(ps["mae"], r)
        if not ps["be"] and self.p.break_even_r > 0 and r >= self.p.break_even_r:
            be = ps["entry"]
            if (d > 0 and be > ps["sl"] and bid > be) or (d < 0 and be < ps["sl"] and be > ask):
                ps["sl"], ps["be"] = be, True
                self.log("BE", d, ps["idx"], ps["z"], "stop au prix d'entree %.2f" % be)

    def try_entry(self, d, idx, z, rate, atr):
        p = self.p
        if self.pos is not None:
            return self.log("REFUS_ENTREE", d, idx, z, "position deja ouverte")
        spread = self.ask - self.bid
        dist = p.sl_atr * atr
        if dist <= 0:
            return self.log("REFUS_ENTREE", d, idx, z, "ATR indisponible")
        if spread > dist * p.max_spread_sl_pct / 100.0:
            return self.log("REFUS_ENTREE", d, idx, z, "spread %.2f = %.1f%% du stop" % (spread, 100 * spread / dist))
        entry = self.ask if d > 0 else self.bid
        sl = entry - dist if d > 0 else entry + dist + spread
        tp = entry + p.rr * dist if d > 0 else entry - p.rr * dist + spread
        plan = "%s @ %.2f, stop %.2f, objectif %.2f, funding %.4f%% z %.2f" % (dir_str(d), entry, sl, tp, 100 * rate, z)
        if not p.trade_enabled:
            return self.log("SIGNAL", d, idx, z, "MODE SIGNAUX : " + plan)
        self.ticket += 1
        self.pos = dict(d=d, entry=entry, sl=sl, sl0=sl, tp=tp, dist=abs(entry - sl), open=self.now, idx=idx, z=z,
                        rate=rate, mfe=0.0, mae=0.0, be=False, ticket=self.ticket)
        self.log("ENTREE", d, idx, z, plan)

    # -------------------------------------------------------------- bougie fermee
    def on_new_bar(self):
        p, f = self.p, self.f
        if len(self.bars) < 2:
            return
        b, b1 = self.bars[-1], self.bars[-2]
        bar_close = b[T] + p.tf_sec
        ema0, ema1, atr = self.ema[-1], self.ema[-2], self.atr[-1]
        if atr <= 0:
            return
        self.update_shadows(b)

        ps = self.pos
        if ps is not None:
            if p.max_hold_hours > 0 and bar_close - ps["open"] >= p.max_hold_hours * 3600:
                self.close_pos(self.bid if ps["d"] > 0 else self.ask, "TEMPS", self.now)
            elif p.exit_on_normalize:
                ci = f.index_at(bar_close)
                if ci > ps["idx"] and ci >= 0:
                    zok, cz = f.zscore(ci, p.z_lookback)
                    if is_normalized(ps["d"], f.rate[ci], cz, zok, p):
                        self.close_pos(self.bid if ps["d"] > 0 else self.ask, "NORMALISE (z %.2f)" % cz, self.now)

        idx = f.index_at(bar_close)
        if idx >= 0 and idx != self.last_idx:
            self.last_idx = idx
            if bar_close - f.srv[idx] <= p.stale_hours * 3600:
                zok, z = f.zscore(idx, p.z_lookback)
                bs = bias(f.rate[idx], z, zok, p)
                if p.signal != "threshold" and not zok:
                    self.log("DONNEES", 0, idx, 0.0, "historique du funding insuffisant (%d/%d reglements)" % (idx, p.z_lookback))
                else:
                    sdir = bs if bs != 0 else (-1 if (z if zok else f.rate[idx]) > 0 else 1)
                    self.add_shadow(b, sdir, "EXTREME" if bs else "NORMAL", "reglement, z %.2f" % z, atr, f.rate[idx], z,
                                    f.utc[idx])
                    if bs:
                        if self.setup:
                            self.log("REMPLACE", self.setup["d"], self.setup["idx"], self.setup["z"], "nouveau reglement extreme")
                        self.setup = dict(d=bs, idx=idx, expire=f.srv[idx] + p.entry_hours * 3600, z=z, rate=f.rate[idx])
                        self.log("FUNDING_EXTREME", bs, idx, z, "taux %.4f%%, z %.2f" % (100 * f.rate[idx], z))

        s = self.setup
        if s is not None:
            if bar_close > s["expire"]:
                self.log("EXPIRE", s["d"], s["idx"], s["z"], "pas de confirmation dans la fenetre")
                self.setup = None
            else:
                if p.confirm == "none":
                    conf = True
                elif p.confirm == "close":
                    conf = b[C] < ema0 if s["d"] < 0 else b[C] > ema0
                else:
                    conf = (b1[C] >= ema1 and b[C] < ema0) if s["d"] < 0 else (b1[C] <= ema1 and b[C] > ema0)
                if conf:
                    self.add_shadow(b, s["d"], "OK", "confirmation prix", atr, s["rate"], s["z"], f.utc[s["idx"]])
                    self.log("CONFIRMATION", s["d"], s["idx"], s["z"], "prix confirme le contre-pied", b[C], ema0, atr)
                    self.try_entry(s["d"], s["idx"], s["z"], s["rate"], atr)
                    self.setup = None

        if p.shadow_random_every > 0:
            h = fmix32((b[T] // 3600) & 0xFFFFFFFF)
            if h % p.shadow_random_every == 0:
                self.add_shadow(b, 1 if (h >> 8) & 1 else -1, "HASARD", "reference aleatoire", atr, 0.0, 0.0, 0)

    # -------------------------------------------------------------- boucle M1
    def feed(self, bar):
        t, o, h, lo, c, spr = bar
        sec = self.p.tf_sec
        bk = (t // sec) * sec
        new_bar = False
        if self.cur is not None and self.cur[0] != bk:
            self._on_close(tuple(self.cur))
            self.cur = None
            new_bar = True
        self.now = t
        self.bid, self.ask = o, o + spr
        if self.pos:
            self.manage_price(o, t)
        if new_bar:
            self.on_new_bar()
        if self.pos:
            path = (lo, h, c) if self.pos["d"] > 0 else (h, lo, c)
            for px in path:
                if self.pos is None:
                    break
                self.manage_price(px, t)
        if self.cur is None:
            self.cur = [bk, o, h, lo, c]
        else:
            self.cur[2] = max(self.cur[2], h)
            self.cur[3] = min(self.cur[3], lo)
            self.cur[4] = c

    def run(self, bars):
        for b in bars:
            self.feed(b)
        return self

    def write(self, out, prefix="FUNDBTC"):
        os.makedirs(out, exist_ok=True)
        for name, hdr, rows in (("decisions", DEC_HEADER, self.rows_dec), ("shadow", SH_HEADER, self.rows_sh),
                                ("trades", TR_HEADER, self.rows_tr)):
            with open(os.path.join(out, "%s_%s.csv" % (prefix, name)), "w", newline="") as fh:
                fh.write(hdr + ";version;params\n")
                for r in rows:
                    fh.write(";".join(str(x) for x in r) + "\n")


# ==========================================================================
# Donnees synthetiques : BTC 24/7 + funding qui suit l'euphorie de la foule
# ==========================================================================
def synthetic_world(days=365, seed=1, effect=0.0, start="2025-01-01", base=90000.0, spread=20.0, p=None,
                    revert_hours=12):
    """
    Retourne (bougies M1 en heure serveur, reglements [(ms UTC, taux)]).

    Le funding de chaque reglement (00/08/16 UTC) vaut 0,01 % + 0,03 % par 1 % de
    hausse du prix sur les 8 h precedentes + bruit : il mesure l'euphorie passee.
    effect = 0 : le prix est une marche aleatoire, le funding n'annonce RIEN.
    effect > 0 : apres un reglement extreme (|z| >= 2 sur 90 reglements), le prix
    derive a contre-sens pendant revert_hours d'environ effect x 1 000 $ au total.
    """
    p = p or Params()
    rng = random.Random(seed)
    u0 = calendar.timegm(time.strptime(start, "%Y-%m-%d"))
    price = base
    bars, funding, hist = [], [], []
    drift, drift_left = 0.0, 0
    p8 = price
    for k in range(days * 1440):
        utc = u0 + k * 60
        ny = utc_to_ny(utc)
        m = (ny % 86400) // 60
        sig = 60.0 if 570 <= m < 960 else (45.0 if 180 <= m < 570 else 35.0)
        if utc % (8 * 3600) == 0 and k > 0:
            ret = (price - p8) / p8 * 100.0
            rate = 0.0001 + 0.0003 * ret + rng.gauss(0.0, 0.00005)
            funding.append((utc * 1000, rate))
            n = 90
            if len(hist) >= n:
                w = hist[-n:]
                mean = sum(w) / n
                var = sum(x * x for x in w) / n - mean * mean
                z = (rate - mean) / math.sqrt(var) if var > 0 else 0.0
                if effect > 0 and abs(z) >= 2.0:
                    drift = -math.copysign(1.0, z) * effect * 1000.0 / (revert_hours * 60)
                    drift_left = revert_hours * 60
            hist.append(rate)
            p8 = price
        step = rng.gauss(0.0, sig)
        if drift_left > 0:
            step += drift
            drift_left -= 1
        o = price
        sub = [rng.gauss(0.0, sig / 2.5) for _ in range(4)]
        adj = (step - sum(sub)) / 4
        x, hi, lo = o, o, o
        for s_ in sub:
            x += s_ + adj
            hi, lo = max(hi, x), min(lo, x)
        c = o + step
        price = c
        bars.append((utc_to_server(utc, p), round(o, 2), round(max(hi, c), 2), round(min(lo, c), 2), round(c, 2), spread))
    return bars, funding


# ==========================================================================
# Parite EA <-> simulateur
# ==========================================================================
def compare(ea_path, sim_path, events=("FUNDING_EXTREME", "CONFIRMATION", "SIGNAL", "ENTREE")):
    def rows(path):
        with open(path, newline="", encoding="latin-1") as fh:
            return [r for r in csv.DictReader(fh, delimiter=";") if r["evenement"] in events]

    def key(r):
        return (r["heure_ny"][:16], r["evenement"], r["sens"])

    ea, sm = rows(ea_path), rows(sim_path)
    if ea and sm:
        lo = max(min(r["heure_ny"] for r in ea), min(r["heure_ny"] for r in sm))
        hi = min(max(r["heure_ny"] for r in ea), max(r["heure_ny"] for r in sm))
        ea = [r for r in ea if lo <= r["heure_ny"] <= hi]
        sm = [r for r in sm if lo <= r["heure_ny"] <= hi]
    ke, ks = {key(r) for r in ea}, {key(r) for r in sm}
    both = ke & ks
    print("Periode commune : %d evenements EA, %d simulateur, %d identiques" % (len(ke), len(ks), len(both)))
    for name, s in (("seulement EA", sorted(ke - ks)), ("seulement simulateur", sorted(ks - ke))):
        print("  %s : %d" % (name, len(s)))
        for k in s[:15]:
            print("     ", " ".join(k))
    jac = len(both) / max(1, len(ke | ks))
    print("Concordance (Jaccard) : %.1f %%" % (100 * jac))
    return jac


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    src = r.add_mutually_exclusive_group(required=True)
    src.add_argument("--synthetic", action="store_true")
    src.add_argument("--m1", help="bougies M1 (export MT5 ou CSV)")
    r.add_argument("--funding", help="CSV du funding (fundingTime ms UTC,fundingRate) pour --m1")
    r.add_argument("--point", type=float, default=0.01)
    r.add_argument("--days", type=int, default=365)
    r.add_argument("--seed", type=int, default=1)
    r.add_argument("--effect", type=float, default=0.0, help="reversion apres un funding extreme (synthetique)")
    r.add_argument("--mode", choices=("signals", "trade"), default="trade")
    r.add_argument("--confirm", choices=("none", "close", "cross"), default="cross")
    r.add_argument("--signal", choices=("zscore", "threshold", "both"), default="zscore")
    r.add_argument("--z-entry", type=float, default=2.0)
    r.add_argument("--out", required=True)
    c = sub.add_parser("compare")
    c.add_argument("ea")
    c.add_argument("sim")
    a = ap.parse_args(argv)
    if a.cmd == "compare":
        compare(a.ea, a.sim)
        return 0
    p = Params(trade_enabled=(a.mode == "trade"), confirm=a.confirm, signal=a.signal, z_entry=a.z_entry)
    if a.synthetic:
        bars, fund = synthetic_world(a.days, a.seed, a.effect, p=p)
        tag = "sim-synth-e%.2f-s%d" % (a.effect, a.seed)
    else:
        if not a.funding:
            ap.error("--funding est requis avec --m1")
        bars, fund = load_m1(a.m1, a.point, default_spread=20.0), load_funding_csv(a.funding)
        tag = "sim-" + os.path.basename(a.m1)
    t0 = time.time()
    sim = Sim(p, fund, tag + "-" + a.confirm).run(bars)
    sim.write(a.out)
    print("%d decisions, %d trades fictifs, %d trades -> %s (%.1fs)" % (
        len(sim.rows_dec), len(sim.rows_sh), len(sim.rows_tr), a.out, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
