#!/usr/bin/env python3
"""
Simulateur hors MetaTrader de V MODEL v2.2 Hardened (VModel22Hardened.mq5).

Pourquoi ce fichier existe
--------------------------
1. PREUVE DE LOGIQUE. C'est une seconde implementation, independante, des
   regles de l'EA : structure BOS/CHoCH, scores multi-timeframe, FVG,
   armement, confirmations, stop, take profit, gestion. Faire tourner les deux
   sur les memes bougies et comparer leurs decisions (commande `compare`)
   detecte les bugs d'index et les repaints qu'aucune relecture ne voit.

2. BANC D'ESSAI. Sur des donnees synthetiques dont on CONNAIT la verite
   (marche aleatoire pur = aucun edge possible ; marche avec persistance =
   edge de continuation), on verifie que la chaine EA -> journaux -> analyse
   ne fabrique pas d'edge la ou il n'y en a pas, et en trouve un quand il
   existe.

Il produit les memes fichiers que l'EA (memes colonnes) :
    VMODEL22_decisions.csv, VMODEL22_shadow.csv, VMODEL22_trades.csv
et ils se lisent avec tools/vmodel22_analyze.py.

Ecarts connus avec l'EA (documentes, volontaires) :
  - Structure calculee de facon incrementale sur tout l'historique ; l'EA
    reparcourt les 400 dernieres bougies. Differences seulement si le dernier
    swing date de plus de 400 bougies.
  - Seuls les FVG M5/M15/M30/H1 sont suivis (M1 et H4 n'arment jamais).
  - La gestion tick par tick est approchee sur bougies M1 : ouverture ->
    extreme defavorable -> extreme favorable -> cloture (hypothese prudente).
  - Lots continus (pas d'arrondi au pas de volume).

Usage
-----
    # donnees synthetiques, marche aleatoire (aucun edge)
    python3 tools/vmodel22_sim.py run --synthetic --days 120 --seed 1 --out sim_out

    # donnees synthetiques avec persistance des mouvements (edge de continuation)
    python3 tools/vmodel22_sim.py run --synthetic --days 120 --phi 0.15 --out sim_out_phi

    # vraies bougies M1 exportees de MT5 (Centre d'historique -> Exporter)
    python3 tools/vmodel22_sim.py run --m1 NAS100_M1.csv --point 0.01 --out sim_nas

    # parite avec l'EA : decisions EA vs decisions simulateur sur les memes bougies
    python3 tools/vmodel22_sim.py compare ea/VMODEL22_decisions.csv sim_nas/VMODEL22_decisions.csv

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
from dataclasses import dataclass, field

VERSION = "2.31"

M1, M5, M15, M30, H1, H4 = range(6)
NTF = 6
TF_SEC = (60, 300, 900, 1800, 3600, 14400)
TF_NAME = ("M1", "M5", "M15", "M30", "H1", "H4")
PIV_LEN = (2, 2, 2, 2, 3, 3)
ARM_TFS = (M5, M15, M30, H1)
BARS_HIST = 400

BRK_NONE, BRK_BOS, BRK_CHOCH = 0, 1, 2
FVG_NEW, FVG_TOUCHED, FVG_MIT50, FVG_INVALID = 0, 1, 2, 3

T, O, H, L, C = 0, 1, 2, 3, 4


# ==========================================================================
# Parametres (memes noms et valeurs par defaut que les inputs de l'EA)
# ==========================================================================
@dataclass
class Params:
    mode: str = "revert"                # revert (retour au canal) | cont (continuation v2.2)
    trade_enabled: bool = False
    time_mode: str = "aligned"          # aligned | manual
    aligned_shift_h: int = 7
    manual_gmt_offset: int = 2
    manual_us_dst: bool = True
    entry_start: int = 10 * 60
    entry_end: int = 15 * 60
    force_close: int = 16 * 60 + 25
    day_start_h: int = 17
    risk_pct: float = 0.16
    max_trades_day: int = 7
    max_consec_loss: int = 4
    daily_loss_pct: float = 2.8
    max_spread: float = 4.5
    max_spread_sl_pct: float = 12.0
    cont_min_local: float = 48.0
    cont_min_global: float = 28.0
    local_strong: float = 58.0
    htf_strong: float = 58.0
    htf_oppose: float = 52.0
    local_override: float = 62.0
    m5_oppose: float = 50.0
    atr_period: int = 14
    slope_bars: int = 5
    slope_full_atr: float = 1.0
    mom_bars: int = 8
    mom_full_atr: float = 3.0
    consol_bars: int = 12
    consol_atr: float = 2.8
    fvg_min: tuple = (4.0, 8.0, 14.0, 20.0, 28.0, 40.0)
    fvg_max_age: int = 120
    fvg_min_age: int = 4
    arm_minutes: int = 60
    conf_needed: int = 2
    bos_pivot_len: int = 3
    bos_max_age: int = 25
    ifvg_max_age: int = 20
    ifvg_min_size: float = 4.0
    pattern_min_atr: float = 0.7
    use_pin: bool = True
    use_engulf: bool = True
    use_double: bool = True
    sl_buffer: float = 3.0
    sl_min: float = 20.0
    sl_max: float = 42.0
    tp1_rr: float = 2.2
    tp2_rr: float = 3.5
    tp1_pct: float = 30.0
    tp2_pct: float = 30.0
    tp3_min_rr: float = 4.0
    tp3_default_rr: float = 4.5
    tp3_offset: float = 1.5
    be_offset: float = 0.5
    trail_buffer: float = 3.0
    news_filter: bool = True
    news_before: int = 15
    news_after: int = 30
    news_min_impact: int = 3
    shadow_bars: int = 24
    shadow_random_every: int = 6
    young_touch_consumes: bool = True
    reg_tf_sec: int = 300               # timeframe du canal unique, en secondes (300 = M5)
    mr_allow_price_outside: bool = True # chemin B
    mr_arm_minutes: int = 120
    mr_conf_needed: int = 0
    mr_min_reward_r: float = 1.0
    mr_shadow_lookback: int = 12
    reg_filter: bool = True             # mode continuation : n'armer que si assez du FVG est hors du canal
    reg_min_out_pct: float = 50.0
    reg_side: str = "any"               # any | counter | with
    reg_base_period: int = 20
    reg_rung: int = 3
    reg_dev: str = "stderr"             # stderr | pop | pine
    reg_mult: float = 2.0
    index_point: float = 1.0
    balance: float = 100000.0
    commission_r: float = 0.0           # commission aller-retour exprimee en R
    # --- version BTC (VModelBTC.mq5) ---
    units: str = "pts"                  # pts (points d'indice) | atr (multiples de l'ATR M5 courant)
    atr_now: float = 0.0                # ATR M5 de la derniere bougie fermee (mis a jour par le simulateur)
    use_entry_window: bool = True       # False = toutes les heures
    trade_weekend: bool = False         # True = samedi et dimanche aussi
    force_close_on: bool = True         # False = pas de fermeture forcee a 16:25 NY


def IP(p, pts):
    """Distance de parametre -> prix : points d'indice (NAS100) ou multiples d'ATR M5 (BTC)."""
    if p.units == "atr":
        return pts * p.atr_now
    return pts * p.index_point


def btc_params(**kw):
    """Valeurs par defaut de VModelBTC.mq5 (memes noms que les inputs, distances en ATR M5)."""
    base = dict(units="atr", sl_buffer=0.15, sl_min=1.0, sl_max=2.5, be_offset=0.025, trail_buffer=0.15,
                max_spread=0.5, fvg_min=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0), use_entry_window=False,
                trade_weekend=True, force_close_on=False, reg_tf_sec=300, mode="revert",
                ifvg_min_size=0.2, tp3_offset=0.075)
    base.update(kw)
    return Params(**base)


# ==========================================================================
# Heure New York (identique a la section 2 de l'EA)
# ==========================================================================
def mql_dow(t):
    """Jour de semaine facon MQL5 : dimanche = 0."""
    return (time.gmtime(t).tm_wday + 1) % 7


def nth_sunday(year, month, n):
    t = calendar.timegm((year, month, 1, 0, 0, 0))
    first = 1 + (7 - mql_dow(t)) % 7
    return t + (first - 1 + 7 * (n - 1)) * 86400


def is_us_dst(utc):
    y = time.gmtime(utc).tm_year
    return nth_sunday(y, 3, 2) + 7 * 3600 <= utc < nth_sunday(y, 11, 1) + 6 * 3600


def utc_to_ny(utc):
    return utc - (4 if is_us_dst(utc) else 5) * 3600


def server_to_ny(srv, p):
    if p.time_mode == "aligned":
        return srv - p.aligned_shift_h * 3600
    utc = srv - p.manual_gmt_offset * 3600
    if p.manual_us_dst and is_us_dst(utc):
        utc -= 3600
    return utc_to_ny(utc)


def ny_minutes(ny):
    return (ny % 86400) // 60


def gold_params(**kw):
    """Valeurs par defaut de VModelGold.mq5 : comme le BTC, mais 5 j / 7 et fermeture forcee a 16:25 NY."""
    base = dict(trade_weekend=False, force_close_on=True)
    base.update(kw)
    return btc_params(**base)


def in_entry_window(ny, p):
    if mql_dow(ny) in (0, 6) and not p.trade_weekend:
        return False
    if not p.use_entry_window:
        return True
    m = ny_minutes(ny)
    return p.entry_start <= m < p.entry_end


def in_force_close(ny, p):
    if not p.force_close_on:
        return False
    m = ny_minutes(ny)
    return p.force_close <= m < p.day_start_h * 60


def trading_day_key(ny, p):
    g = time.gmtime(ny + (24 - p.day_start_h) * 3600)
    return g.tm_year * 10000 + g.tm_mon * 100 + g.tm_mday


def fmt_time(t, seconds=True):
    return time.strftime("%Y.%m.%d %H:%M:%S" if seconds else "%Y.%m.%d %H:%M", time.gmtime(t))


def parse_time(s):
    s = s.strip()
    for f in ("%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
              "%Y.%m.%d", "%Y-%m-%d"):
        try:
            return calendar.timegm(time.strptime(s, f))
        except ValueError:
            pass
    raise ValueError("date illisible : %r" % s)


# ==========================================================================
# Vue en serie (r(0) = derniere bougie fermee), fenetre de 400 bougies
# ==========================================================================
class Ser:
    __slots__ = ("b", "n", "off")

    def __init__(self, bars, limit=BARS_HIST):
        self.b = bars
        self.n = min(len(bars), limit)
        self.off = len(bars) - 1

    def __call__(self, i):
        return self.b[self.off - i]


def is_piv_high(r, p, Lp):
    if p - Lp < 0 or p + Lp > r.n - 1:
        return False
    h = r(p)[H]
    for j in range(1, Lp + 1):
        if r(p - j)[H] >= h or r(p + j)[H] > h:
            return False
    return True


def is_piv_low(r, p, Lp):
    if p - Lp < 0 or p + Lp > r.n - 1:
        return False
    lo = r(p)[L]
    for j in range(1, Lp + 1):
        if r(p - j)[L] <= lo or r(p + j)[L] < lo:
            return False
    return True


def find_last_pivot(r, Lp, d, ref):
    """Dernier pivot confirme : bas sous ref (d>0) ou haut au-dessus (d<0)."""
    p = Lp
    while p <= r.n - 1 - Lp and p < 300:
        if d > 0 and is_piv_low(r, p, Lp) and r(p)[L] < ref:
            return r(p)[L]
        if d < 0 and is_piv_high(r, p, Lp) and r(p)[H] > ref:
            return r(p)[H]
        p += 1
    return None


def fmix32(h):
    """Melangeur de MurmurHash3 (identique a l'EA, arithmetique 32 bits non signee)."""
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h


def reg_period(p):
    n = max(3, p.reg_base_period)
    for _ in range(max(0, min(3, p.reg_rung))):
        n *= 2
    return n


def reg_fit(closes, p):
    """OLS des clotures (plus ancienne -> plus recente) : (droite a la plus recente, pente, dispersion)."""
    n = len(closes)
    dn = float(n)
    mx = (dn - 1.0) / 2.0
    sxx = dn * (dn * dn - 1.0) / 12.0
    my = sum(closes) / dn
    sxy = syy = 0.0
    for j, y in enumerate(closes):
        dy = y - my
        sxy += (j - mx) * dy
        syy += dy * dy
    slope = sxy / sxx
    value = (my - slope * mx) + slope * (dn - 1.0)
    ssres = max(0.0, syy - slope * sxy)
    if p.reg_dev == "pop":
        dev = math.sqrt(ssres / dn)
    elif p.reg_dev == "pine":
        dev = math.sqrt(ssres / dn + slope * slope)
    else:
        dev = math.sqrt(ssres / (dn - 2.0))
    return value, slope, dev


def reg_channel(closes, p):
    """Canal OLS a la bougie la plus recente : (bande basse, bande haute)."""
    value, _, dev = reg_fit(closes, p)
    return value - p.reg_mult * dev, value + p.reg_mult * dev


def outside_parts(bot, top, lo, hi):
    """Parts de la zone [bot, top] sous lo et au-dessus de hi."""
    if top <= bot:
        return -1.0, -1.0
    below = max(0.0, min(top, lo) - bot) / (top - bot)
    above = max(0.0, top - max(bot, hi)) / (top - bot)
    return below, above


def reg_outside_for_side(z, p):
    """z = liste FVG ; z[7] = part sous le canal, z[8] = part au-dessus. -1 si inconnu."""
    below, above = z[7], z[8]
    if below < 0 or above < 0:
        return -1.0
    counter = below if z[1] > 0 else above
    with_ = above if z[1] > 0 else below
    if p.reg_side == "counter":
        return counter
    if p.reg_side == "with":
        return with_
    return counter + with_


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def sign(v):
    return 1 if v > 0 else (-1 if v < 0 else 0)


# ==========================================================================
# Moteur d'une unite de temps : EMA, ATR (facon MT5), structure, score
# ==========================================================================
class RegBars:
    """Bougies fermees du timeframe du canal (independant des 6 timeframes des scores)."""

    def __init__(self):
        self.bars, self.opens = [], []

    def on_close(self, bar):
        self.bars.append(bar)
        self.opens.append(bar[T])


class TFEngine:
    def __init__(self, i, p):
        self.i, self.p = i, p
        self.sec, self.Lp = TF_SEC[i], PIV_LEN[i]
        self.bars, self.opens = [], []
        self.ema = {20: [], 50: [], 100: [], 200: []}
        self.tr, self.atr = [], []
        self.trend, self.last_break, self.break_idx = 0, BRK_NONE, -1
        self.sh = self.sl = 0.0
        self.shb = self.slb = True
        self.sh1 = self.sh2 = self.sl1 = self.sl2 = 0.0
        self._cache_n = -1
        self.score, self.state, self.consol = 0.0, "n/d", False
        self.ema_align, self.slope, self.mom, self.hhhl = 0, 0.0, 0.0, 0

    def on_close(self, bar):
        b = self.bars
        b.append(bar)
        self.opens.append(bar[T])
        n = len(b)
        c = bar[C]
        for per, lst in self.ema.items():
            if lst:
                k = 2.0 / (per + 1.0)
                lst.append(c * k + lst[-1] * (1.0 - k))
            else:
                lst.append(c)
        if n == 1:
            tr = bar[H] - bar[L]
        else:
            pc = b[-2][C]
            tr = max(bar[H], pc) - min(bar[L], pc)
        self.tr.append(tr)
        P = self.p.atr_period
        if n < P:
            a = 0.0
        elif n == P:
            a = sum(self.tr[-P:]) / P
        else:
            a = self.atr[-1] + (tr - self.tr[-1 - P]) / P
        self.atr.append(a)

        # Structure : pivot confirme par cette cloture, puis cassure eventuelle
        Lp = self.Lp
        k = n - 1
        pp = k - Lp
        if pp - Lp >= 0:
            ph, pl = b[pp][H], b[pp][L]
            is_h = is_l = True
            for j in range(1, Lp + 1):
                if b[pp + j][H] >= ph or b[pp - j][H] > ph:
                    is_h = False
                if b[pp + j][L] <= pl or b[pp - j][L] < pl:
                    is_l = False
            if is_h:
                self.sh2, self.sh1, self.sh, self.shb = self.sh1, ph, ph, False
            if is_l:
                self.sl2, self.sl1, self.sl, self.slb = self.sl1, pl, pl, False
        if not self.shb and self.sh > 0 and c > self.sh:
            self.last_break = BRK_CHOCH if self.trend == -1 else BRK_BOS
            self.trend, self.shb, self.break_idx = 1, True, k
        if not self.slb and self.sl > 0 and c < self.sl:
            self.last_break = BRK_CHOCH if self.trend == 1 else BRK_BOS
            self.trend, self.slb, self.break_idx = -1, True, k

    def valid(self):
        return len(self.bars) >= 60 and self.atr[-1] > 0

    def cur_atr(self):
        return self.atr[-1] if self.atr else 0.0

    def compute(self):
        n = len(self.bars)
        if n == self._cache_n:
            return
        self._cache_n = n
        if not self.valid():
            self.score, self.state = 0.0, "n/d"
            return
        p = self.p
        a = self.atr[-1]
        e = self.ema
        al = 0
        if e[20][-1] > e[50][-1] > e[100][-1] > e[200][-1]:
            al = 1
        elif e[20][-1] < e[50][-1] < e[100][-1] < e[200][-1]:
            al = -1
        sb = min(max(1, p.slope_bars), n - 1)
        self.slope = (e[20][-1] - e[20][-1 - sb]) / a
        mb = min(p.mom_bars, n - 1)
        self.mom = (self.bars[-1][C] - self.bars[-1 - mb][C]) / a
        hh = 0
        if self.sh2 > 0 and self.sl2 > 0:
            if self.sh1 > self.sh2 and self.sl1 > self.sl2:
                hh = 1
            elif self.sh1 < self.sh2 and self.sl1 < self.sl2:
                hh = -1
        self.hhhl, self.ema_align = hh, al
        cb = min(p.consol_bars, n)
        hi = max(x[H] for x in self.bars[-cb:])
        lo = min(x[L] for x in self.bars[-cb:])
        ba = self.break_ago()
        self.consol = (hi - lo) < p.consol_atr * a and ba >= p.consol_bars
        s = (40.0 * self.trend + 20.0 * hh + 15.0 * al
             + 15.0 * clamp(self.slope / max(1e-9, p.slope_full_atr), -1, 1)
             + 10.0 * clamp(self.mom / max(1e-9, p.mom_full_atr), -1, 1))
        if self.consol:
            s *= 0.5
        self.score = s
        strong = p.htf_strong if self.i >= M30 else p.local_strong
        st = "Transition"
        if self.consol:
            st = "Consolidation"
        elif self.last_break == BRK_CHOCH and ba < p.consol_bars:
            st = "Retournement"
        elif self.trend != 0 and abs(s) >= strong and sign(self.mom) == self.trend:
            st = "Tendance"
        elif self.trend != 0 and self.last_break == BRK_BOS and sign(s) == self.trend:
            st = "Continuation"
        self.state = st

    def break_ago(self):
        return (len(self.bars) - 1 - self.break_idx) if self.break_idx >= 0 else 9999

    def age_bars(self, created, at):
        """Meme semantique que iBarShift(created) - iBarShift(at) dans l'EA."""
        opens = self.opens
        if not opens:
            return int((at - created) // self.sec)
        forming = (at // self.sec) * self.sec
        extra = 1 if forming > opens[-1] else 0
        total = len(opens) + extra
        if extra and forming <= created:
            sc = total - 1
        else:
            sc = bisect.bisect_right(opens, created) - 1
        if sc < 0:
            return int((at - created) // self.sec)
        return max(0, (total - 1) - sc)


# ==========================================================================
# Simulateur
# ==========================================================================
DEC_HEADER = ("heure_serveur;heure_ny;evenement;sens;fvg_tf;fvg_bas;fvg_haut;fvg_age;"
              "local;superieur;global;M1;M5;M15;M30;H1;H4;etat_M5;etat_M15;spread;confirmations;raison")
SHADOW_HEADER = ("touch_ny;sens;fvg_tf;fvg_bas;fvg_haut;fvg_taille_pts;fvg_age;local;superieur;global;"
                 "M1;M5;M15;M30;H1;H4;etat_M5;etat_M15;atr_m5_pts;spread_pts;code;raison;"
                 "entree;r_pts;r_brut_pts;resultat;bougies_resultat;r_final;mfe_r;mae_r;"
                 "mfe6_r;mae6_r;mfe12_r;mae12_r;bougies_suivies;reg_hors_pct;reg_contre_pct;reg_sens_pct")
TRADE_HEADER = ("ouverture_ny;fermeture_ny;sens;zone_fvg;confirmations;local;superieur;global;M1;M5;M15;M30;H1;H4;"
                "entree;sl;sl_dist_pts;tp1;tp2;tp3;source_tp3;lot;risque;spread;paliers;mfe_r;mae_r;"
                "profit;profit_r;sortie;ticket")


def dir_str(d):
    return "ACHAT" if d > 0 else ("VENTE" if d < 0 else "-")


def f1(v):
    return "%.1f" % v


def f2(v):
    return "%.2f" % v


class Sim:
    def __init__(self, p, out_dir=None, news=None, param_tag="sim"):
        self.p = p
        self.eng = [TFEngine(i, p) for i in range(NTF)]
        self.fvg = []                     # [tf, dir, top, bot, created, state, consumed]
        self.setup = None
        self.pos = None
        self.news = sorted(news or [])    # [(ny, impact, label)]
        self.day = None
        self.balance = p.balance
        self.local = self.sup = self.glob = 0.0
        self.scores_valid = False
        self.now = 0
        self.bid = self.ask = 0.0
        self.shadows = []
        self.rows_dec, self.rows_shadow, self.rows_trade = [], [], []
        self.ticket = 0
        self.out_dir = out_dir
        self.param_tag = param_tag
        self.cur = [None] * NTF           # barre en formation par TF : [bucket, o, h, l, c]
        self.trace_scores = []            # (ny, local, sup, glob) a chaque M5, pour les tests
        self.mr_prev = None               # (cloture, bas, haut) de la bougie M5 precedente
        self.reg = RegBars()              # bougies fermees du timeframe du canal
        self.reg_cur = None               # bougie du canal en formation
        self.mr_qual = [None, None]       # derniere condition FVG remplie, [achat, vente]
        self.last_entry_code = ""

    # ------------------------------------------------------------------ util
    def ny(self, t=None):
        return server_to_ny(self.now if t is None else t, self.p)

    def spread_pts(self):
        return (self.ask - self.bid) / self.p.index_point

    def tfs_scores(self):
        return [e.score for e in self.eng]

    def log(self, ev, d, tf, bot, top, age, conf, reason):
        row = [fmt_time(self.now), fmt_time(self.ny()), ev, dir_str(d),
               TF_NAME[tf] if tf is not None else "",
               ("%.2f" % bot) if tf is not None else "", ("%.2f" % top) if tf is not None else "",
               str(age) if age is not None and age >= 0 else "",
               f1(self.local), f1(self.sup), f1(self.glob)]
        row += [f1(s) for s in self.tfs_scores()]
        row += [self.eng[M5].state, self.eng[M15].state, f2(self.spread_pts()),
                conf.replace(";", ","), reason.replace(";", ",")]
        row += [VERSION, self.param_tag]
        self.rows_dec.append(row)

    # ------------------------------------------------------------------ jour
    def check_day(self):
        ny = self.ny()
        key = trading_day_key(ny, self.p)
        if self.day and self.day["key"] == key:
            return
        self.day = dict(key=key, start_bal=self.balance, trades=0, wins=0, losses=0, consec=0,
                        sum_r=0.0, pnl=0.0, stopped=False, stop_reason="")
        if self.setup:
            self.disarm("EXPIRE", "nouvelle journee de trading")

    # ------------------------------------------------------------------ annonces
    def news_blocked(self, ny):
        if not self.p.news_filter:
            return None
        for t, imp, lab in self.news:
            if imp < self.p.news_min_impact:
                continue
            d = t - ny
            if -self.p.news_after * 60 <= d <= self.p.news_before * 60:
                return "%s %s NY" % (lab, fmt_time(t, False))
        return None

    # ------------------------------------------------------------------ portes
    def risk_gate(self):
        d = self.day
        if d["stopped"]:
            return "JOUR_BLOQUE", "journee bloquee : " + d["stop_reason"]
        if d["trades"] >= self.p.max_trades_day:
            return "MAX_TRADES", "max trades du jour atteint (%d/%d)" % (d["trades"], self.p.max_trades_day)
        if d["consec"] >= self.p.max_consec_loss:
            return "PERTES_CONSEC", "max pertes consecutives atteint (%d/%d)" % (d["consec"], self.p.max_consec_loss)
        if self.pos is not None:
            return "POSITION", "position deja ouverte (max 1)"
        return None

    def score_gate(self, d):
        p = self.p
        if not self.scores_valid:
            return "DONNEES", "scores indisponibles"
        Lv, G, S, m5 = self.local * d, self.glob * d, self.sup * d, self.eng[M5].score * d
        if Lv < p.cont_min_local:
            return "LOCAL", "score Local %+.1f insuffisant (min %.0f en %s)" % (self.local, p.cont_min_local, dir_str(d))
        if G < p.cont_min_global:
            return "GLOBAL", "score Global %+.1f insuffisant (min %.0f en %s)" % (self.glob, p.cont_min_global, dir_str(d))
        if S <= -p.htf_oppose and Lv < p.local_override:
            return "SUP_CONTRAIRE", "Superieur %+.1f fortement contraire" % self.sup
        if m5 <= -p.m5_oppose:
            return "M5_CONTRAIRE", "structure M5 fortement contraire (M5 %+.1f)" % self.eng[M5].score
        return None

    # ------------------------------------------------------------------ canal
    def channel_at(self, t):
        """Canal unique (timeframe p.reg_tf) a l'instant t : (bas, droite, haut) ou None.
        Ajuste sur les bougies FERMEES a t, droite prolongee jusqu'a t (comme RegChannelAt de l'EA)."""
        e = self.reg
        sec = self.p.reg_tf_sec
        idx = bisect.bisect_right(e.opens, t - sec) - 1      # derniere bougie dont la cloture <= t
        per = reg_period(self.p)
        if idx < 0 or idx + 1 < per or len(e.bars) - 1 - idx > BARS_HIST - per:
            return None
        value, slope, dev = reg_fit([x[C] for x in e.bars[idx + 1 - per:idx + 1]], self.p)
        line = value + slope * (t - (e.opens[idx] + sec)) / sec
        return line - self.p.reg_mult * dev, line, line + self.p.reg_mult * dev

    # ------------------------------------------------------------------ FVG
    def detect_fvg(self, i):
        if i not in ARM_TFS:
            return
        b = self.eng[i].bars
        if len(b) < 3:
            return
        c1, c3 = b[-3], b[-1]
        mn = IP(self.p, self.p.fvg_min[i])
        created = c3[T] + TF_SEC[i]
        if c3[L] - c1[H] >= mn and c3[L] > c1[H]:
            z = [i, 1, c3[L], c1[H], created, FVG_NEW, False, -1.0, -1.0]
        elif c1[L] - c3[H] >= mn and c1[L] > c3[H]:
            z = [i, -1, c1[L], c3[H], created, FVG_NEW, False, -1.0, -1.0]
        else:
            return
        ch = self.channel_at(created)
        if ch is not None:
            z[7], z[8] = outside_parts(z[3], z[2], ch[0], ch[2])
        self.fvg.append(z)

    @staticmethod
    def apply_bar(z, bar):
        was_new = z[5] == FVG_NEW
        d, top, bot = z[1], z[2], z[3]
        touched = bar[L] <= top if d > 0 else bar[H] >= bot
        invalid = bar[C] < bot if d > 0 else bar[C] > top
        mid = 0.5 * (top + bot)
        mit = bar[L] <= mid if d > 0 else bar[H] >= mid
        if invalid:
            z[5] = FVG_INVALID
            return False
        if mit and z[5] < FVG_MIT50:
            z[5] = FVG_MIT50
        elif touched and z[5] < FVG_TOUCHED:
            z[5] = FVG_TOUCHED
        return was_new and touched

    def fvg_age(self, z, at):
        return self.eng[z[0]].age_bars(z[4], at)

    # ------------------------------------------------------------------ trades fictifs
    def add_shadow(self, z, b, age, code, reason, raw_override=-1.0):
        p = self.p
        raw = (b[C] - (b[L] - IP(p, p.sl_buffer))) if z[1] > 0 else ((b[H] + IP(p, p.sl_buffer)) - b[C])
        if raw_override > 0:
            raw = raw_override
        self.shadows.append(dict(
            touch=b[T], d=z[1], tf=z[0], bot=z[3], top=z[2], age=age,
            loc=self.local, sup=self.sup, glob=self.glob, tfs=self.tfs_scores(),
            st5=self.eng[M5].state, st15=self.eng[M15].state, atr=self.eng[M5].cur_atr(),
            spread=self.spread_pts(), code=code, reason=reason, entry=b[C], raw=raw,
            R=clamp(raw, IP(p, p.sl_min), IP(p, p.sl_max)), bars=0, mfe=0.0, mae=0.0,
            reg_below=z[7] if len(z) > 7 else -1.0, reg_above=z[8] if len(z) > 8 else -1.0,
            mfe6=0.0, mae6=0.0, mfe12=0.0, mae12=0.0, res="", btr=0, rf=0.0))

    def update_shadows(self, b):
        keep = []
        for s in self.shadows:
            if b[T] > s["touch"] and not s["res"]:
                R, d = s["R"], s["d"]
                fav = (b[H] - s["entry"]) / R if d > 0 else (s["entry"] - b[L]) / R
                adv = (b[L] - s["entry"]) / R if d > 0 else (s["entry"] - b[H]) / R
                s["bars"] += 1
                s["mfe"] = max(s["mfe"], fav)
                s["mae"] = min(s["mae"], adv)
                if s["bars"] == 6:
                    s["mfe6"], s["mae6"] = s["mfe"], s["mae"]
                if s["bars"] == 12:
                    s["mfe12"], s["mae12"] = s["mfe"], s["mae"]
                if adv <= -1.0:
                    s["res"], s["rf"] = "SL", -1.0
                elif fav >= self.p.tp1_rr:
                    s["res"], s["rf"] = "TP1", self.p.tp1_rr
                elif s["bars"] >= self.p.shadow_bars:
                    s["res"], s["rf"] = "TIMEOUT", d * (b[C] - s["entry"]) / R
                if s["res"]:
                    s["btr"] = s["bars"]
                    if s["bars"] < 6:
                        s["mfe6"], s["mae6"] = s["mfe"], s["mae"]
                    if s["bars"] < 12:
                        s["mfe12"], s["mae12"] = s["mfe"], s["mae"]
                    self.write_shadow(s)
                    continue
            keep.append(s)
        self.shadows = keep

    def write_shadow(self, s):
        ip = self.p.index_point
        row = [fmt_time(self.ny(s["touch"]), False), dir_str(s["d"]), TF_NAME[s["tf"]] if s["tf"] >= 0 else "-",
               "%.2f" % s["bot"], "%.2f" % s["top"], f2((s["top"] - s["bot"]) / ip), str(s["age"]),
               f1(s["loc"]), f1(s["sup"]), f1(s["glob"])]
        row += [f1(x) for x in s["tfs"]]
        row += [s["st5"], s["st15"], f2(s["atr"] / ip), f2(s["spread"]), s["code"], s["reason"].replace(";", ","),
                "%.2f" % s["entry"], f2(s["R"] / ip), f2(s["raw"] / ip), s["res"], str(s["btr"]),
                "%.3f" % s["rf"], "%.3f" % s["mfe"], "%.3f" % s["mae"], "%.3f" % s["mfe6"], "%.3f" % s["mae6"],
                "%.3f" % s["mfe12"], "%.3f" % s["mae12"], str(s["bars"])]
        if s["reg_below"] < 0:
            row += ["", "", ""]
        else:
            ctr = s["reg_below"] if s["d"] > 0 else s["reg_above"]
            wth = s["reg_above"] if s["d"] > 0 else s["reg_below"]
            row += [f1(100.0 * (ctr + wth)), f1(100.0 * ctr), f1(100.0 * wth)]
        row += [VERSION, self.param_tag]
        self.rows_shadow.append(row)

    # ------------------------------------------------------------------ armement
    def evaluate_arm(self, z, b):
        p = self.p
        bar_close = b[T] + 300
        age = self.fvg_age(z, bar_close)
        code, why = "OK", "arme"
        nl = None
        if z[6]:
            code, why = "CONSOMME", "FVG deja consomme"
        elif age < p.fvg_min_age:
            code, why = "AGE", "FVG trop recent (%d bougies %s < %d)" % (age, TF_NAME[z[0]], p.fvg_min_age)
        elif not in_entry_window(self.ny(b[T]), p):
            code, why = "FENETRE", "hors fenetre d'entree NY"
        else:
            nl = self.news_blocked(self.ny(bar_close))
            ro = reg_outside_for_side(z, p)
            if nl:
                code, why = "ANNONCE", "annonce economique : " + nl
            elif p.reg_filter and ro < 0:
                code, why = "CANAL", "canal de regression indisponible (historique insuffisant)"
            elif p.reg_filter and 100.0 * ro < p.reg_min_out_pct:
                code, why = "CANAL", "seulement %.0f%% du FVG hors du canal de regression (min %.0f%%)" % (
                    100.0 * ro, p.reg_min_out_pct)
            elif self.setup is not None:
                code, why = "SETUP_ARME", "un setup est deja arme"
            else:
                g = self.risk_gate() or self.score_gate(z[1])
                if g:
                    code, why = g
        self.add_shadow(z, b, age, code, why)
        if code != "OK":
            self.log("REFUS_ARM", z[1], z[0], z[3], z[2], age, "", "[%s] %s" % (code, why))
            return
        z[6] = True
        self.setup = dict(d=z[1], tf=z[0], top=z[2], bot=z[3], created=z[4], arm_bar=b[T],
                          expire=bar_close + p.arm_minutes * 60, conf=0, tags="", ext_lo=b[L], ext_hi=b[H])
        self.log("ARM", z[1], z[0], z[3], z[2], age, "", "touch FVG neuf, %d bougies" % age)

    def disarm(self, ev, why):
        s = self.setup
        if s is None:
            return
        self.log(ev, s["d"], s["tf"], s["bot"], s["top"], -1, s["tags"], why)
        self.setup = None

    def process_fvgs(self, b):
        bar_close = b[T] + 300
        cand = []
        for z in self.fvg:
            if z[5] == FVG_INVALID or b[T] < z[4]:
                continue
            if self.fvg_age(z, bar_close) > self.p.fvg_max_age:
                z[5] = FVG_INVALID
                continue
            if self.p.mode == "revert":
                continue              # retour au canal : seul l'age compte (pas d'invalidation)
            prev_state = z[5]
            first = self.apply_bar(z, b)
            if first and not self.p.young_touch_consumes and self.fvg_age(z, bar_close) < self.p.fvg_min_age:
                z[5] = prev_state
                continue
            if first and self.p.mode == "cont":
                cand.append(z)
        if cand:
            best = cand[0]
            for z in cand[1:]:
                if z[0] > best[0] or (z[0] == best[0] and (z[2] - z[3]) > (best[2] - best[3])):
                    best = z
            for z in cand:
                if z is best:
                    continue
                cw = "FVG concurrent prioritaire touche sur la meme bougie (%s)" % TF_NAME[best[0]]
                ca = self.fvg_age(z, bar_close)
                self.add_shadow(z, b, ca, "CONCURRENT", cw)
                self.log("REFUS_ARM", z[1], z[0], z[3], z[2], ca, "", "[CONCURRENT] " + cw)
            self.evaluate_arm(best, b)
        self.fvg = [z for z in self.fvg if z[5] != FVG_INVALID]

    # ------------------------------------------------------------------ confirmations
    def confirmations(self, d):
        r = Ser(self.eng[M5].bars)
        atr = self.eng[M5].cur_atr()
        p = self.p
        tags = []
        if self.conf_bos(r, d):
            tags.append("BOS")
        if self.conf_ifvg(r, d):
            tags.append("IFVG")
        if p.use_pin and self.conf_pin(r, d, atr):
            tags.append("PIN")
        if p.use_engulf and self.conf_engulf(r, d, atr):
            tags.append("ENGULF")
        if p.use_double and self.conf_double(r, d, atr):
            tags.append("DBL_BOTTOM" if d > 0 else "DBL_TOP")
        return "+".join(tags)

    def conf_bos(self, r, d):
        Lp = self.p.bos_pivot_len
        c0 = r(0)[C]
        p = Lp + 1
        while p <= self.p.bos_max_age and p <= r.n - 1 - Lp:
            if d > 0 and is_piv_high(r, p, Lp):
                lvl = r(p)[H]
                return all(r(k)[C] <= lvl for k in range(1, p)) and c0 > lvl
            if d < 0 and is_piv_low(r, p, Lp):
                lvl = r(p)[L]
                return all(r(k)[C] >= lvl for k in range(1, p)) and c0 < lvl
            p += 1
        return False

    def conf_ifvg(self, r, d):
        c0 = r(0)[C]
        mn = IP(self.p, self.p.ifvg_min_size)
        j = 1
        while j <= self.p.ifvg_max_age and j + 2 <= r.n - 1:
            c1, c3 = r(j + 2), r(j)
            if d > 0 and c1[L] - c3[H] >= mn:
                top = c1[L]
                if all(r(k)[C] <= top for k in range(1, j)) and c0 > top:
                    return True
            if d < 0 and c3[L] - c1[H] >= mn:
                bot = c1[H]
                if all(r(k)[C] >= bot for k in range(1, j)) and c0 < bot:
                    return True
            j += 1
        return False

    @staticmethod
    def prior_contrary(r, d):
        if r.n < 8:
            return False
        moved = r(1)[C] - r(4)[C]
        return moved < 0 if d > 0 else moved > 0

    def conf_pin(self, r, d, atr):
        b = r(0)
        rng = b[H] - b[L]
        if rng <= 0 or rng < self.p.pattern_min_atr * atr:
            return False
        body = abs(b[C] - b[O])
        low_w = min(b[O], b[C]) - b[L]
        up_w = b[H] - max(b[O], b[C])
        if body > 0.33 * rng:
            return False
        if d > 0:
            ext = min(r(k)[L] for k in range(1, 6))
            ctx = self.prior_contrary(r, d) or b[L] <= ext
        else:
            ext = max(r(k)[H] for k in range(1, 6))
            ctx = self.prior_contrary(r, d) or b[H] >= ext
        if not ctx:
            return False
        if d > 0:
            return low_w >= 0.6 * rng and b[C] >= b[L] + 0.5 * rng
        return up_w >= 0.6 * rng and b[C] <= b[H] - 0.5 * rng

    def conf_engulf(self, r, d, atr):
        b0, b1 = r(0), r(1)
        if (b0[H] - b0[L]) < self.p.pattern_min_atr * atr:
            return False
        body0, body1 = abs(b0[C] - b0[O]), abs(b1[C] - b1[O])
        if body0 <= body1 or not self.prior_contrary(r, d):
            return False
        if d > 0:
            return b0[C] > b0[O] and b1[C] < b1[O] and b0[C] >= b1[O] and b0[O] <= b1[C]
        return b0[C] < b0[O] and b1[C] > b1[O] and b0[C] <= b1[O] and b0[O] >= b1[C]

    def conf_double(self, r, d, atr):
        b0 = r(0)
        rng0 = b0[H] - b0[L]
        if rng0 <= 0:
            return False
        if d > 0 and not (b0[C] > b0[O] and b0[C] >= b0[L] + 0.5 * rng0):
            return False
        if d < 0 and not (b0[C] < b0[O] and b0[C] <= b0[H] - 0.5 * rng0):
            return False
        if d > 0:
            bi = 0 if r(0)[L] <= r(1)[L] else 1
            second = r(bi)[L]
        else:
            bi = 0 if r(0)[H] >= r(1)[H] else 1
            second = r(bi)[H]
        tol = max(0.15 * atr, IP(self.p, 2.0))
        p = bi + 3
        while p <= 30 and p <= r.n - 3:
            piv = is_piv_low(r, p, 2) if d > 0 else is_piv_high(r, p, 2)
            if piv:
                first = r(p)[L] if d > 0 else r(p)[H]
                if abs(first - second) <= tol:
                    bound = min(first, second) if d > 0 else max(first, second)
                    clean = True
                    neck = -1e300 if d > 0 else 1e300
                    for k in range(bi + 1, p):
                        if d > 0:
                            if r(k)[L] < bound:
                                clean = False
                                break
                            neck = max(neck, r(k)[H])
                        else:
                            if r(k)[H] > bound:
                                clean = False
                                break
                            neck = min(neck, r(k)[L])
                    if clean:
                        height = (neck - bound) if d > 0 else (bound - neck)
                        if height >= self.p.pattern_min_atr * atr:
                            return True
            p += 1
        return False

    def process_setup(self, b):
        s = self.setup
        if s is None or b[T] <= s["arm_bar"]:
            return
        bar_close = b[T] + 300
        s["ext_lo"] = min(s["ext_lo"], b[L])
        s["ext_hi"] = max(s["ext_hi"], b[H])
        if (s["d"] > 0 and b[C] < s["bot"]) or (s["d"] < 0 and b[C] > s["top"]):
            self.disarm("ANNUL", "cloture M5 au-dela du bord oppose du FVG")
            return
        if bar_close > s["expire"]:
            self.disarm("EXPIRE", "aucune entree apres %d minutes (%d/%d confirmations)"
                        % (self.p.arm_minutes, s["conf"], self.p.conf_needed))
            return
        tags = self.confirmations(s["d"])
        if tags:
            s["conf"] += 1
            s["tags"] += (" | " if s["tags"] else "") + tags
            self.log("CONFIRM", s["d"], s["tf"], s["bot"], s["top"], -1, s["tags"],
                     "confirmation %d/%d : %s" % (s["conf"], self.p.conf_needed, tags))
        if s["conf"] >= self.p.conf_needed:
            self.try_entry()

    # ------------------------------------------------------------------ entree
    def compute_sl(self, d, entry):
        p = self.p
        spread = self.ask - self.bid
        buf = IP(p, p.sl_buffer)
        s = self.setup
        cands = [("M5 extreme depuis armement", s["ext_lo"] - buf if d > 0 else s["ext_hi"] + buf + spread)]
        ref = self.bid if d > 0 else self.ask
        for tf, nm in ((M5, "M5 pivot L3"), (M15, "M15 pivot L3")):
            lv = find_last_pivot(Ser(self.eng[tf].bars), 3, d, ref) if self.eng[tf].valid() else None
            cands.append((nm, (lv - buf if d > 0 else lv + buf + spread) if lv is not None else None))
        tried = []
        for nm, c in cands:
            if c is None or c <= 0:
                continue
            dist = entry - c if d > 0 else c - entry
            if dist <= 0:
                continue
            tried.append("%s %.1f" % (nm, dist / p.index_point))
            if dist > IP(p, p.sl_max):
                continue
            if dist < IP(p, p.sl_min):
                c = entry - IP(p, p.sl_min) if d > 0 else entry + IP(p, p.sl_min)
                nm += " (porte au minimum)"
            return c, abs(entry - c), nm, None
        return None, None, None, "SL trop large (> %.1f pts) : %s" % (p.sl_max, ", ".join(tried) or "aucun niveau")

    def find_liquidity(self, d, entry, dist):
        p = self.p
        best, src = None, ""
        for i in (M5, M15, M30, H1, H4):
            e = self.eng[i]
            if not e.valid():
                continue
            Lp = 3 if i == M5 else PIV_LEN[i]
            r = Ser(e.bars)
            cur = self.cur[i]
            ext = (cur[2] if cur else -1e300) if d > 0 else (cur[3] if cur else 1e300)
            for pp in range(0, r.n - Lp):
                if pp >= Lp:
                    piv = is_piv_high(r, pp, Lp) if d > 0 else is_piv_low(r, pp, Lp)
                    if piv:
                        lv = r(pp)[H] if d > 0 else r(pp)[L]
                        unswept = (lv > ext and lv > self.bid) if d > 0 else (lv < ext and lv < self.bid)
                        if unswept:
                            tgt = lv - IP(p, p.tp3_offset) if d > 0 else lv + IP(p, p.tp3_offset)
                            rr = (tgt - entry) / dist if d > 0 else (entry - tgt) / dist
                            if rr >= p.tp3_min_rr and (best is None or (lv < best if d > 0 else lv > best)):
                                best, src = lv, "pivot %s %.2f" % (TF_NAME[i], lv)
                ext = max(ext, r(pp)[H]) if d > 0 else min(ext, r(pp)[L])
        return best, src

    def try_entry(self):
        p = self.p
        s = self.setup
        d = s["d"]

        def refuse(why, code="REFUS"):
            self.last_entry_code = code
            self.log("REFUS_ENTREE", d, s["tf"], s["bot"], s["top"], -1, s["tags"], why)
            self.setup = None

        nyn = self.ny()
        if not in_entry_window(nyn, p):
            return refuse("hors fenetre d'entree NY au moment de l'entree", "FENETRE")
        nl = self.news_blocked(nyn)
        if nl:
            return refuse("annonce economique : " + nl, "ANNONCE")
        g = self.risk_gate()
        if g:
            return refuse(g[1], g[0])
        if p.mode == "cont":
            g = self.score_gate(d)
            if g:
                return refuse("contexte deteriore : " + g[1], "CONTEXTE")
        spread = self.ask - self.bid
        if spread > IP(p, p.max_spread):
            return refuse("spread %.2f > max %.2f" % (spread / p.index_point, p.max_spread), "SPREAD")
        entry = self.ask if d > 0 else self.bid
        sl, dist, src, why = self.compute_sl(d, entry)
        if sl is None:
            return refuse(why, "SL_LARGE")
        if spread > dist * p.max_spread_sl_pct / 100.0:
            return refuse("spread = %.1f%% du SL" % (100.0 * spread / dist), "SPREAD_SL")
        if p.mode == "revert":
            ch = self.channel_at(self.now)
            if ch is None:
                return refuse("canal de regression indisponible", "CANAL")
            lo_, line, hi_ = ch
            tp1 = line if d > 0 else line + spread
            tp2 = hi_ if d > 0 else lo_ + spread
            to_line = tp1 - entry if d > 0 else entry - tp1
            to_band = tp2 - entry if d > 0 else entry - tp2
            if to_line <= 0:
                return refuse("prix deja au-dela de la droite de regression", "CIBLE")
            if to_band < p.mr_min_reward_r * dist:
                return refuse("bande opposee a %.2f R seulement" % (to_band / dist), "CIBLE")
            tp3, tp3src = 0.0, "aucun : trailing apres la bande opposee"
        else:
            tp1 = entry + p.tp1_rr * dist if d > 0 else entry - p.tp1_rr * dist
            tp2 = entry + p.tp2_rr * dist if d > 0 else entry - p.tp2_rr * dist
            liq, tp3src = self.find_liquidity(d, entry, dist)
            if liq is not None:
                tp3 = liq - IP(p, p.tp3_offset) if d > 0 else liq + IP(p, p.tp3_offset) + spread
            else:
                tp3 = entry + p.tp3_default_rr * dist if d > 0 else entry - p.tp3_default_rr * dist + spread
                tp3src = "defaut %.1fR" % p.tp3_default_rr
        risk_money = self.balance * p.risk_pct / 100.0
        plan = "%s @ %.2f SL %.2f (%.1f pts, %s) TP1 %.2f TP2 %.2f TP3 %.2f (%s)" % (
            dir_str(d), entry, sl, dist / p.index_point, src, tp1, tp2, tp3, tp3src)
        self.day["trades"] += 1
        self.last_entry_code = "OK"
        if not p.trade_enabled:
            self.log("SIGNAL", d, s["tf"], s["bot"], s["top"], -1, s["tags"], "MODE SIGNAUX : " + plan)
            self.setup = None
            return
        self.ticket += 1
        fvg = "%s %s [%.2f - %.2f]" % (TF_NAME[s["tf"]], "haussier" if d > 0 else "baissier", s["bot"], s["top"])
        self.pos = dict(d=d, entry=entry, sl=sl, sl0=sl, dist=dist, tp1=tp1, tp2=tp2, tp3=tp3, tp3src=tp3src,
                        stage=0, frac=1.0, realized=0.0, mfe=0.0, mae=0.0, risk=risk_money,
                        open=self.now, fvg=fvg, confs=s["tags"], scores=(self.local, self.sup, self.glob),
                        tfs=self.tfs_scores(), spread=spread / p.index_point, ticket=self.ticket, reason="")
        self.log("ENTREE", d, s["tf"], s["bot"], s["top"], -1, s["tags"], plan)
        self.setup = None

    # ------------------------------------------------------------------ gestion
    def pos_r(self, bid):
        ps = self.pos
        ask = bid + (self.ask - self.bid)
        return (bid - ps["entry"]) / ps["dist"] if ps["d"] > 0 else (ps["entry"] - ask) / ps["dist"]

    def exit_part(self, frac, r_at):
        ps = self.pos
        ps["realized"] += frac * r_at
        ps["frac"] -= frac

    def close_all(self, r_at, reason):
        ps = self.pos
        self.exit_part(ps["frac"], r_at)
        ps["reason"] = reason
        self.finalize()

    def finalize(self):
        ps, p, day = self.pos, self.p, self.day
        r = ps["realized"] - p.commission_r
        profit = r * ps["risk"]
        self.balance += profit
        day["pnl"] += profit
        day["sum_r"] += r
        if profit > 0:
            day["wins"] += 1
            day["consec"] = 0
        elif profit < 0:
            day["losses"] += 1
            day["consec"] += 1
            if day["consec"] >= p.max_consec_loss and not day["stopped"]:
                day["stopped"], day["stop_reason"] = True, "%d pertes consecutives" % day["consec"]
        paliers = ["aucun", "TP1", "TP1+TP2"][min(ps["stage"], 2)]
        if ps["reason"] == "TP3":
            paliers += "+TP3"
        row = [fmt_time(self.ny(ps["open"])), fmt_time(self.ny()), dir_str(ps["d"]), ps["fvg"], ps["confs"],
               f1(ps["scores"][0]), f1(ps["scores"][1]), f1(ps["scores"][2])]
        row += [f1(x) for x in ps["tfs"]]
        row += ["%.2f" % ps["entry"], "%.2f" % ps["sl0"], f2(ps["dist"] / p.index_point), "%.2f" % ps["tp1"],
                "%.2f" % ps["tp2"], "%.2f" % ps["tp3"], ps["tp3src"], "", f2(ps["risk"]), f2(ps["spread"]),
                paliers, f2(ps["mfe"]), f2(ps["mae"]), f2(profit), f2(r), ps["reason"], str(ps["ticket"]),
                VERSION, self.param_tag]
        self.rows_trade.append(row)
        self.log("SORTIE", ps["d"], None, 0, 0, -1, ps["confs"], "%s : %.2f R" % (ps["reason"], r))
        self.pos = None

    def level_reached(self, level, bid, ask):
        """Achat : Bid >= niveau ; vente : Ask <= niveau (comme LevelReached de l'EA)."""
        if level <= 0:
            return False
        return bid >= level if self.pos["d"] > 0 else ask <= level

    def r_at_level(self, level):
        """R realise par une sortie exactement au niveau (Bid pour un achat, Ask pour une vente)."""
        ps = self.pos
        return (level - ps["entry"]) / ps["dist"] if ps["d"] > 0 else (ps["entry"] - level) / ps["dist"]

    def manage_price(self, bid, t):
        """Un point du chemin de prix (Bid) a l'instant t."""
        ps, p = self.pos, self.p
        if ps is None:
            return
        spread = self.ask - self.bid
        ask = bid + spread
        d = ps["d"]
        # Stop / TP3 broker
        if (d > 0 and bid <= ps["sl"]) or (d < 0 and ask >= ps["sl"]):
            r_at = (ps["sl"] - ps["entry"]) / ps["dist"] if d > 0 else (ps["entry"] - ps["sl"]) / ps["dist"]
            reason = "SL" if ps["stage"] == 0 else ("BE" if ps["stage"] == 1 else "TRAIL_SL")
            return self.close_all(r_at, reason)
        if ps["tp3"] > 0 and ((d > 0 and bid >= ps["tp3"]) or (d < 0 and ask <= ps["tp3"])):
            r_at = (ps["tp3"] - ps["entry"]) / ps["dist"] if d > 0 else (ps["entry"] - ps["tp3"]) / ps["dist"]
            return self.close_all(r_at, "TP3")
        r = self.pos_r(bid)
        ps["mfe"] = max(ps["mfe"], r)
        ps["mae"] = min(ps["mae"], r)
        if in_force_close(server_to_ny(t, p), p):
            return self.close_all(r, "FERMETURE_1625")
        if ps["stage"] == 0 and self.level_reached(ps["tp1"], bid, ask):
            self.exit_part(p.tp1_pct / 100.0, self.r_at_level(ps["tp1"]))
            ps["stage"] = 1
            be = ps["entry"] + IP(p, p.be_offset) if d > 0 else ps["entry"] - IP(p, p.be_offset)
            if (d > 0 and be > ps["sl"]) or (d < 0 and be < ps["sl"]):
                ps["sl"] = be
        if ps["stage"] == 1 and self.level_reached(ps["tp2"], bid, ask):
            self.exit_part(p.tp2_pct / 100.0, self.r_at_level(ps["tp2"]))
            ps["stage"] = 2
        if ps["stage"] >= 2 and self.eng[M5].valid():
            lv = find_last_pivot(Ser(self.eng[M5].bars), 3, d, bid if d > 0 else ask)
            if lv is not None:
                ns = lv - IP(p, p.trail_buffer) if d > 0 else lv + IP(p, p.trail_buffer) + spread
                if (d > 0 and ns > ps["sl"] and ns < bid) or (d < 0 and ns < ps["sl"] and ns > ask):
                    ps["sl"] = ns

    def check_daily_loss(self, worst_bid):
        if self.pos is None and self.day["stopped"]:
            return
        flt = self.pos_r(worst_bid) * self.pos["frac"] * self.pos["risk"] if self.pos else 0.0
        realized_open = self.pos["realized"] * self.pos["risk"] if self.pos else 0.0
        pnl = self.day["pnl"] + realized_open + flt
        if pnl <= -self.day["start_bal"] * self.p.daily_loss_pct / 100.0:
            if not self.day["stopped"]:
                self.day["stopped"], self.day["stop_reason"] = True, "perte journaliere"
                self.log("STOP_JOUR", 0, None, 0, 0, -1, "", "perte journaliere %.2f" % pnl)
                if self.setup:
                    self.disarm("ANNUL", "limite de perte journaliere")
            if self.pos:
                self.close_all(self.pos_r(worst_bid), "PERTE_JOUR")

    # ------------------------------------------------------------------ boucle
    def on_new_m5(self):
        e5 = self.eng[M5]
        if not e5.valid():
            return
        for e in self.eng:
            e.compute()
        self.scores_valid = all(e.valid() for e in self.eng)
        sc = [e.score for e in self.eng]
        self.local = 0.25 * sc[M1] + 0.40 * sc[M5] + 0.35 * sc[M15]
        self.sup = 0.30 * sc[M30] + 0.35 * sc[H1] + 0.35 * sc[H4]
        self.glob = 0.65 * self.local + 0.35 * self.sup
        self.trace_scores.append((self.ny(), self.local, self.sup, self.glob))
        b = e5.bars[-1]
        self.update_shadows(b)
        if self.p.mode == "cont":
            self.process_setup(b)
            self.process_fvgs(b)
        else:
            self.process_fvgs(b)          # etats des FVG seulement
            self.process_revert(b)
        self.add_random_shadow(b)

    # ------------------------------------------------------------------ retour au canal
    def find_revert_fvg(self, side, b):
        """Meilleur FVG remplissant la condition du cote side (0 achat, 1 vente) : (fvg, chemin) ou (None, '')."""
        best, best_a = None, False
        for z in self.fvg:
            if z[5] == FVG_INVALID or z[6] or z[0] not in ARM_TFS or b[T] < z[4]:
                continue
            part = z[7] if side == 0 else z[8]
            a = part >= 0 and 100.0 * part >= self.p.reg_min_out_pct
            bb = self.p.mr_allow_price_outside and b[L] <= z[2] and b[H] >= z[3]
            if not a and not bb:
                continue
            if best is None:
                better = True
            elif a != best_a:
                better = a
            elif z[0] != best[0]:
                better = z[0] > best[0]
            else:
                better = (z[2] - z[3]) > (best[2] - best[3])
            if better:
                best, best_a = z, a
        return best, ("" if best is None else ("A" if best_a else "B"))

    def revert_shadow_raw(self, d, b):
        bars = self.eng[M5].bars
        n = min(max(1, self.p.mr_shadow_lookback), len(bars))
        if d > 0:
            ext = min(x[L] for x in bars[-n:])
            return b[C] - (ext - IP(self.p, self.p.sl_buffer))
        ext = max(x[H] for x in bars[-n:])
        return (ext + IP(self.p, self.p.sl_buffer)) - b[C]

    def process_revert(self, b):
        p = self.p
        bar_close = b[T] + 300
        ch = self.channel_at(bar_close)
        if ch is None:
            self.mr_prev = None
            return
        lo, line, hi = ch
        pv = self.mr_prev
        cross_up = pv is not None and pv[0] < pv[1] and b[C] >= lo
        cross_dn = pv is not None and pv[0] > pv[2] and b[C] <= hi
        lookback = p.mr_arm_minutes * 60

        # 1. setup arme : expiration, confirmations, entree au retour dans le canal
        armed = [False, False]
        s = self.setup
        if s is not None and b[T] > s["arm_bar"]:
            s["ext_lo"] = min(s["ext_lo"], b[L])
            s["ext_hi"] = max(s["ext_hi"], b[H])
            if bar_close > s["expire"]:
                self.disarm("EXPIRE", "pas de retour dans le canal en %d minutes" % p.mr_arm_minutes)
            else:
                if p.mr_conf_needed > 0 and s["conf"] < p.mr_conf_needed:
                    tags = self.confirmations(s["d"])
                    if tags:
                        s["conf"] += 1
                        s["tags"] += (" | " if s["tags"] else "") + tags
                        self.log("CONFIRM", s["d"], s["tf"], s["bot"], s["top"], -1, s["tags"],
                                 "confirmation %d/%d : %s" % (s["conf"], p.mr_conf_needed, tags))
                cross = cross_up if s["d"] > 0 else cross_dn
                if cross:
                    armed[0 if s["d"] > 0 else 1] = True
                    if s["conf"] >= p.mr_conf_needed:
                        self.log("RETOUR_CANAL", s["d"], s["tf"], s["bot"], s["top"], -1, s["tags"],
                                 "cloture %.2f de retour dans le canal [%.2f ; %.2f]" % (b[C], lo, hi))
                        self.try_entry()
                    else:
                        self.last_entry_code = "CONFIRMATION"
                        self.disarm("ANNUL", "retour dans le canal avec %d/%d confirmations"
                                    % (s["conf"], p.mr_conf_needed))

        # 2. trades fictifs : chaque retour dans le canal, avec ou sans condition FVG
        for side in (0, 1):
            if not (cross_up if side == 0 else cross_dn):
                continue
            q = self.mr_qual[side]
            qual = q is not None and bar_close - q["time"] <= lookback
            if armed[side]:
                code = self.last_entry_code or "OK"
                why = "retour dans le canal apres FVG (chemin %s)" % q["path"]
            elif not qual:
                code, why = "SANS_FVG", "retour dans le canal sans condition FVG"
            elif self.setup is not None:
                code, why = "SETUP_ARME", "un autre setup etait arme"
            else:
                code, why = "NON_ARME", "condition FVG remplie mais setup non arme (protections a l'armement)"
            d = 1 if side == 0 else -1
            z = [q["tf"] if q else -1, d, q["top"] if q else 0.0, q["bot"] if q else 0.0, b[T], FVG_NEW, False,
                 q["below"] if q else -1.0, q["above"] if q else -1.0]
            self.add_shadow(z, b, -1, code, why, self.revert_shadow_raw(d, b))

        # 3. condition FVG et armement
        for side in (0, 1):
            outside = b[C] < lo if side == 0 else b[C] > hi
            if not outside:
                continue
            z, path = self.find_revert_fvg(side, b)
            if z is None:
                continue
            q = self.mr_qual[side]
            new_episode = q is None or q["time"] != bar_close - 300
            self.mr_qual[side] = dict(time=bar_close, tf=z[0], top=z[2], bot=z[3], path=path, below=z[7], above=z[8])
            d = 1 if side == 0 else -1
            if self.setup is not None:
                if new_episode and self.setup["d"] != d:
                    self.log("REFUS_ARM", d, z[0], z[3], z[2], -1, "",
                             "[SETUP_ARME] un setup %s est deja arme" % dir_str(self.setup["d"]))
                continue
            g = self.risk_gate()
            if g:
                if new_episode:
                    self.log("REFUS_ARM", d, z[0], z[3], z[2], -1, "", "[%s] %s" % g)
                continue
            z[6] = True
            self.setup = dict(d=d, tf=z[0], top=z[2], bot=z[3], created=z[4], arm_bar=b[T],
                              expire=bar_close + lookback, conf=0, tags="", ext_lo=b[L], ext_hi=b[H])
            self.last_entry_code = ""
            self.log("ARM", d, z[0], z[3], z[2], -1, "", "prix hors canal, FVG chemin %s" % path)

        self.mr_prev = (b[C], lo, hi)

    def add_random_shadow(self, b):
        """Reference HASARD : meme hachage deterministe que l'EA."""
        n = self.p.shadow_random_every
        if n <= 0:
            return
        h = fmix32((b[T] // 300) & 0xFFFFFFFF)
        if h % n != 0:
            return
        d = 1 if (h >> 8) & 1 else -1
        # meme construction du stop que les evenements compares (voir AddRandomShadow de l'EA)
        raw = self.revert_shadow_raw(d, b) if self.p.mode == "revert" else -1.0
        self.add_shadow([M5, d, b[C], b[C], b[T], FVG_NEW, False, -1.0, -1.0], b, 0, "HASARD", "reference aleatoire", raw)

    def feed(self, bar):
        """Une bougie M1 (t, o, h, l, c, spread_prix) en heure serveur."""
        t, o, h, lo, c, spr = bar
        # 1. cloture des bougies de chaque TF dont le seau change
        # (toutes les clotures d'abord, puis la detection des FVG : le canal est a jour,
        #  comme dans l'EA qui met a jour le timeframe du canal avant les autres)
        new_m5 = False
        closed = []
        for i in range(NTF):
            bk = (t // TF_SEC[i]) * TF_SEC[i]
            cur = self.cur[i]
            if cur is not None and cur[0] != bk:
                self.eng[i].on_close((cur[0], cur[1], cur[2], cur[3], cur[4]))
                closed.append(i)
                if i == M5:
                    new_m5 = True
                self.cur[i] = None
        rs = self.p.reg_tf_sec
        rbk = (t // rs) * rs
        if self.reg_cur is not None and self.reg_cur[0] != rbk:
            self.reg.on_close(tuple(self.reg_cur))
            self.reg_cur = None
        if M5 in closed:
            self.p.atr_now = self.eng[M5].cur_atr()      # unites ATR : meme instant que l'EA (UpdateTF M5)
        for i in closed:
            self.detect_fvg(i)
        # 2. premier tick de la bougie : prix = ouverture
        self.now = t
        self.bid, self.ask = o, o + spr
        self.check_day()
        if self.pos:
            self.manage_price(o, t)
        if self.pos or self.day["stopped"]:
            self.check_daily_loss(o)
        if new_m5:
            self.on_new_m5()
        # 3. chemin intra-bougie prudent : ouverture -> defavorable -> favorable -> cloture
        if self.pos:
            path = (lo, h, c) if self.pos["d"] > 0 else (h, lo, c)
            for k, px in enumerate(path):
                if self.pos is None:
                    break
                self.manage_price(px, t + 15 * (k + 1))
                if self.pos is not None and k == 0:
                    self.check_daily_loss(px)
        # 4. agregation dans les bougies en formation
        if self.reg_cur is None:
            self.reg_cur = [rbk, o, h, lo, c]
        else:
            self.reg_cur[2] = max(self.reg_cur[2], h)
            self.reg_cur[3] = min(self.reg_cur[3], lo)
            self.reg_cur[4] = c
        for i in range(NTF):
            bk = (t // TF_SEC[i]) * TF_SEC[i]
            cur = self.cur[i]
            if cur is None:
                self.cur[i] = [bk, o, h, lo, c]
            else:
                cur[2] = max(cur[2], h)
                cur[3] = min(cur[3], lo)
                cur[4] = c

    def run(self, bars):
        for bar in bars:
            self.feed(bar)
        return self

    # ------------------------------------------------------------------ sortie
    def write(self, out_dir):
        os.makedirs(out_dir, exist_ok=True)
        for name, header, rows in (("VMODEL22_decisions.csv", DEC_HEADER, self.rows_dec),
                                   ("VMODEL22_shadow.csv", SHADOW_HEADER, self.rows_shadow),
                                   ("VMODEL22_trades.csv", TRADE_HEADER, self.rows_trade)):
            with open(os.path.join(out_dir, name), "w", newline="") as f:
                f.write(header + ";version;params\n")
                for r in rows:
                    f.write(";".join(str(x) for x in r) + "\n")


# ==========================================================================
# Donnees
# ==========================================================================
def ny_market_open(ny):
    """CFD NAS100 : dimanche 18:00 -> vendredi 17:00 NY, pause quotidienne 17:00-18:00."""
    dow = mql_dow(ny)
    m = ny_minutes(ny)
    if dow == 6:
        return False
    if dow == 0:
        return m >= 18 * 60
    if dow == 5:
        return m < 17 * 60
    return not (17 * 60 <= m < 18 * 60)


def ny_sigma(m):
    """Ecart-type par minute (points d'indice) selon l'heure NY : profil intraday typique."""
    if 570 <= m < 690:
        return 8.0
    if 690 <= m < 960:
        return 5.5
    if 180 <= m < 570:
        return 3.5
    return 2.2


def btc_sigma(ny):
    """Ecart-type par minute (dollars) du BTC synthetique : 24/7, plus agite aux heures US."""
    m = ny_minutes(ny)
    s = 60.0 if 570 <= m < 960 else (45.0 if 180 <= m < 570 else 35.0)
    return s * (0.6 if mql_dow(ny) in (0, 6) else 1.0)


def gold_sigma(ny):
    """Ecart-type par minute (dollars) de l'or synthetique (~4 000 $) : Londres et New York plus agites."""
    m = ny_minutes(ny)
    if 570 <= m < 690:
        return 0.70
    if 690 <= m < 960:
        return 0.50
    if 180 <= m < 570:
        return 0.45
    return 0.25


def synthetic_m1(days=120, seed=1, phi=0.0, start="2026-01-05", base=21000.0, spread=1.5,
                 vol_scale=1.0, p=None, trend=0.0, ou=0.0, asset="nas"):
    """
    Bougies M1 synthetiques en heure serveur (mode aligne : serveur = NY + 7 h).
    phi = 0  : marche aleatoire pure (martingale) -> AUCUN edge n'est possible.
    phi > 0  : rendements minute auto-correles (persistance) -> la continuation a un edge.
    trend    : regimes de tendance (derive de +/- trend points par heure, 1 a 5 jours chacun).
               Un suiveur de tendance qui identifie le regime a un edge ; une entree au hasard non.
    ou       : force de rappel par minute vers une moyenne lente (EMA ~ 1 jour). Le prix qui
               s'ecarte tend a revenir : le mode RETOUR AU CANAL a un edge ; une entree au hasard non.
    asset    : "nas" (NAS100, horaires CFD) ou "btc" (BTC ~90 000 $, 24/7, vol en dollars ;
               trend est alors multiplie par 7 pour garder la meme force relative).
    """
    if asset == "btc":
        base = 90000.0 if base == 21000.0 else base
        trend *= 7.0
    elif asset == "gold":
        base = 4000.0 if base == 21000.0 else base
        trend *= 0.075
    p = p or Params()
    rng = random.Random(seed)
    ny0 = parse_time(start)
    price = base
    prev_ret = 0.0
    sub = 6
    drift, regime_left = 0.0, 0
    anchor = base
    for k in range(days * 1440):
        ny = ny0 + k * 60
        if asset != "btc" and not ny_market_open(ny):
            continue
        srv = ny + p.aligned_shift_h * 3600
        sig = (btc_sigma(ny) if asset == "btc" else
               gold_sigma(ny) if asset == "gold" else ny_sigma(ny_minutes(ny))) * vol_scale
        if trend > 0:
            if regime_left <= 0:
                drift = rng.choice((-1.0, 1.0)) * trend / 60.0 * rng.uniform(0.5, 1.5)
                regime_left = rng.randint(1, 5) * 1380
            regime_left -= 1
        innov = rng.gauss(0.0, sig)
        ret = phi * prev_ret + innov * math.sqrt(max(0.0, 1.0 - phi * phi)) + drift
        if ou > 0:
            ret -= ou * (price - anchor)
            anchor += (price - anchor) / 1440.0
        prev_ret = ret
        o = price
        hi = lo = o
        x = o
        step_sd = 1.0 / math.sqrt(sub)
        # pont brownien grossier : sous-pas aleatoires recentres pour finir a o + ret
        steps = [rng.gauss(0.0, abs(sig) * step_sd) for _ in range(sub)]
        adj = (ret - sum(steps)) / sub
        for s in steps:
            x += s + adj
            hi = max(hi, x)
            lo = min(lo, x)
        c = o + ret
        hi, lo = max(hi, c), min(lo, c)
        price = c
        yield (srv, round(o, 2), round(hi, 2), round(lo, 2), round(c, 2), spread)


def load_m1(path, point=0.01, default_spread=1.5):
    """Export MT5 (<DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> ... <SPREAD>) ou CSV simple."""
    out = []
    with open(path, newline="") as f:
        first = f.readline()
        f.seek(0)
        if "<DATE>" in first:
            rd = csv.reader(f, delimiter="\t")
            hdr = [h.strip("<>").upper() for h in next(rd)]
            ix = {h: i for i, h in enumerate(hdr)}
            for row in rd:
                if not row:
                    continue
                t = parse_time(row[ix["DATE"]] + " " + row[ix.get("TIME", 1)])
                spr = float(row[ix["SPREAD"]]) * point if "SPREAD" in ix else default_spread
                out.append((t, float(row[ix["OPEN"]]), float(row[ix["HIGH"]]), float(row[ix["LOW"]]),
                            float(row[ix["CLOSE"]]), spr if spr > 0 else default_spread))
        else:
            delim = ";" if first.count(";") > first.count(",") else ","
            rd = csv.reader(f, delimiter=delim)
            for row in rd:
                if not row or not row[0][:1].isdigit():
                    continue
                spr = float(row[5]) if len(row) > 5 and row[5] else default_spread
                out.append((parse_time(row[0]), float(row[1]), float(row[2]), float(row[3]), float(row[4]), spr))
    out.sort()
    return out


def load_news(path):
    ev = []
    if not path or not os.path.exists(path):
        return ev
    with open(path) as f:
        for ln in f:
            ln = ln.strip()
            if not ln or ln.startswith("#"):
                continue
            parts = ln.split(";")
            if len(parts) < 2:
                continue
            try:
                ev.append((parse_time(parts[0]), int(parts[1]), parts[2] if len(parts) > 2 else ""))
            except ValueError:
                continue
    return ev


# ==========================================================================
# Parite EA <-> simulateur
# ==========================================================================
def read_csv_dicts(path):
    with open(path, newline="", encoding="latin-1") as f:
        return list(csv.DictReader(f, delimiter=";"))


def compare(ea_path, sim_path, events=("ARM", "SIGNAL", "ENTREE", "CONFIRM")):
    def key(r):
        return (r["heure_ny"][:16], r["evenement"], r["sens"], r.get("fvg_tf", ""))
    ea = [r for r in read_csv_dicts(ea_path) if r["evenement"] in events]
    sm = [r for r in read_csv_dicts(sim_path) if r["evenement"] in events]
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
    jacc = len(both) / max(1, len(ke | ks))
    print("Concordance (Jaccard) : %.1f %%" % (100 * jacc))
    return jacc


# ==========================================================================
# CLI
# ==========================================================================
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="simuler et ecrire les journaux")
    src = r.add_mutually_exclusive_group(required=True)
    src.add_argument("--synthetic", action="store_true", help="bougies M1 synthetiques")
    src.add_argument("--m1", help="fichier de bougies M1 (export MT5 ou CSV)")
    r.add_argument("--asset", choices=("nas", "btc", "gold"), default="nas",
                   help="nas = VModel22Hardened (points d'indice) ; btc = VModelBTC (ATR, 24/7) ; "
                        "gold = VModelGold (ATR, 5 j / 7, fermeture 16:25 NY)")
    r.add_argument("--days", type=int, default=120)
    r.add_argument("--seed", type=int, default=1)
    r.add_argument("--phi", type=float, default=0.0, help="persistance des rendements minute (0 = hasard pur)")
    r.add_argument("--trend", type=float, default=0.0, help="regimes de tendance : derive en points/heure")
    r.add_argument("--ou", type=float, default=0.0, help="rappel vers la moyenne (par minute) : marche qui revient")
    r.add_argument("--young-free", action="store_true", help="un touch trop jeune ne consomme pas le FVG")
    r.add_argument("--no-reg", action="store_true", help="desactiver le filtre canal de regression")
    r.add_argument("--reg-side", choices=("any", "counter", "with"), default="any")
    r.add_argument("--reg-min", type=float, default=50.0, help="part minimale du FVG hors canal (%%)")
    r.add_argument("--reg-tf", type=int, default=5, help="timeframe du canal en minutes (5, 10, 15...)")
    r.add_argument("--spread", type=float, default=None,
                   help="spread en prix (synthetique ; defaut 1.5 pour nas, 20 pour btc)")
    r.add_argument("--point", type=float, default=0.01, help="_Point du symbole (export MT5)")
    r.add_argument("--mode", choices=("signals", "trade"), default="trade")
    r.add_argument("--strategy", choices=("revert", "cont"), default="revert",
                   help="revert = retour au canal (defaut), cont = continuation v2.2")
    r.add_argument("--news", help="fichier d'annonces (heure NY;impact;libelle)")
    r.add_argument("--out", required=True)
    c = sub.add_parser("compare", help="parite decisions EA vs simulateur")
    c.add_argument("ea")
    c.add_argument("sim")
    a = ap.parse_args(argv)

    if a.cmd == "compare":
        compare(a.ea, a.sim)
        return 0
    common = dict(trade_enabled=(a.mode == "trade"), reg_min_out_pct=a.reg_min, reg_tf_sec=60 * a.reg_tf)
    if a.asset == "btc":
        p = btc_params(**common)
    elif a.asset == "gold":
        p = gold_params(**common)
    else:
        p = Params(mode=a.strategy, young_touch_consumes=not a.young_free, reg_filter=not a.no_reg,
                   reg_side=a.reg_side, **common)
    spread = a.spread if a.spread is not None else {"btc": 20.0, "gold": 0.2}.get(a.asset, 1.5)
    bars = (synthetic_m1(a.days, a.seed, a.phi, spread=spread, p=p, trend=a.trend, ou=a.ou, asset=a.asset)
            if a.synthetic
            else load_m1(a.m1, a.point))
    t0 = time.time()
    tag = "sim-%s-%s-%s-%s%s" % (a.asset, a.strategy if a.asset == "nas" else "revert", a.mode, ("phi%.2f-tr%.0f-ou%.3f-s%d" % (a.phi, a.trend, a.ou, a.seed)) if a.synthetic
                           else os.path.basename(a.m1), ("-young" if a.young_free else "") +
                          ("-noreg" if a.no_reg else "-reg%s%.0f" % (a.reg_side, a.reg_min)))
    sim = Sim(p, news=load_news(a.news), param_tag=tag).run(bars)
    sim.write(a.out)
    print("%d decisions, %d trades fictifs, %d trades -> %s (%.1fs)" % (
        len(sim.rows_dec), len(sim.rows_shadow), len(sim.rows_trade), a.out, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
