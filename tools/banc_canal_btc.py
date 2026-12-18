#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BANC CANAL BTC : batterie de tests pour un robot BTC base sur le canal de regression.

POURQUOI UN NOUVEAU MOTEUR
  L'ancien moteur (canal_excursions.strategie) decidait l'entree sur les 4 prix de la bougie
  de la TF du canal : quand une bougie M15 touchait la ligne haute, il vendait AU PLUS HAUT de
  cette bougie. C'est le meilleur prix des 15 minutes, que le robot reel ne peut pas connaitre :
  un biais optimiste. Sur les memes prix PU Prime, il donnait CanalContact M15 a PF 1,18 / 1,28
  quand le testeur MT5 (ticks reels, section 68) donnait PF 0,86 / 0,89.

  Ce moteur-ci suit le prix MINUTE PAR MINUTE, comme le robot :
  - chaque bougie M1 est parcourue en 4 segments (ouverture, puis plus bas/plus haut dans l'ordre
    le plus probable, puis cloture) ; le canal est recalcule avec le prix courant comme cloture de
    la bougie en cours (comme la V2 et CanalContact) ;
  - l'entree se fait au PREMIER prix ou le bid touche la ligne : on resout x = ligne(x) sur le
    segment ; si le prix ouvre deja au-dela (saut), on entre a l'ouverture ;
  - achat au ask (bid + spread REEL de la minute, colonne spread des bougies PU Prime), vente au bid ;
  - SL et TP juges sur le bon cote (achat : bid ; vente : ask), SL avant TP, sortie au niveau ou
    au prix du saut s'il est pire ;
  - stop suiveur / stop au prix d'entree mis a jour a la fermeture de chaque minute (comme l'EA) ;
  - apres une sortie, pas d'entree avant la bougie suivante de la TF du canal.

  Il doit d'abord REPRODUIRE le testeur MT5 (etape 0, `--calibre`) avant que quoi que ce soit
  d'autre compte.

LA BATTERIE (protocole fige AVANT de voir les resultats, voir docs/BANC_CANAL_BTC.md)
  etape 0  calibrage : les cellules MT5 de la section 68 (M15 / H1, avec et sans suiveur)
  etape 1  grille de base sur 2025 (choisir) : TF x periode x SL
  etape 2  sorties et filtres sur les 3 meilleures bases de 2025
  etape 3  confirmation sur 2026 (jamais vu) des cellules retenues, SANS rien changer
  etape 4  robustesse : glissement, spread x1,5, voisins de la cellule, mois par mois,
           achats / ventes, temoin au hasard (meme heure, meme sens, memes distances)
  Une cellule n'est retenue que si elle passe TOUT (criteres dans `verdict`).

Usage :
  python tools/banc_canal_btc.py --m1 docs/donnees/BTCUSD_M1.csv.gz --calibre
  python tools/banc_canal_btc.py --m1 ... --etape 1 --sortie resultats.json
  python tools/banc_canal_btc.py --m1 ... --une '{"tf":60,"periode":120,"sl":1.0}' --du 2025-01-01 --au 2026-01-01
Bibliotheque standard seulement.
"""
import argparse
import gzip
import json
import math
import os
import random
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import csg_sim as cs  # noqa: E402  (classe Canal : regression avec la bougie en cours)

POINT = 0.01            # BTCUSD PU Prime : 2 decimales, spread en points


# ---------------------------------------------------------------- donnees
def charge(chemin, du=None, au=None):
    """Bougies M1 PU Prime : (t, o, h, l, c, spread_$). t = heure serveur en secondes."""
    out = []
    ouvrir = gzip.open if chemin.endswith('.gz') else open
    with ouvrir(chemin, 'rt', encoding='utf-8') as f:
        next(f)
        for ligne in f:
            x = ligne.rstrip('\n').split(';')
            t = int(datetime.strptime(x[0], '%Y.%m.%d %H:%M').replace(tzinfo=timezone.utc).timestamp())
            if (du is not None and t < du) or (au is not None and t >= au):
                continue
            sp = float(x[6]) * POINT if len(x) > 6 and x[6] else 17.0
            out.append((t, float(x[1]), float(x[2]), float(x[3]), float(x[4]), sp))
    return out


def jour(s):
    return int(datetime.strptime(s, '%Y-%m-%d').replace(tzinfo=timezone.utc).timestamp())


def chemin(o, h, l, c):
    """Ordre le plus probable des prix dans la minute."""
    return (o, l, h, c) if c >= o else (o, h, l, c)


# ---------------------------------------------------------------- reglages
DEFAUT = {
    'tf': 15,            # TF du canal (minutes)
    'periode': 120,      # bougies du canal, bougie en cours incluse
    'dev': 2.0,          # largeur (ecarts-types)
    'atr': 14,           # periode de l'ATR (TF du canal, bougie en cours incluse)
    'sl': 1.0,           # SL en ATR depuis l'entree
    'tp': 1.0,           # TP = fraction du chemin entree -> mediane (1 = mediane)
    'suivi': None,       # [declenche, distance] en ATR : stop suiveur
    'be': None,          # declenche en ATR : stop au prix d'entree
    'marge': 0.0,        # entrer seulement quand le prix depasse la ligne de marge x ATR
    'rsi_bloc': None,    # pas de trade si le RSI 14 de la TF (bougies fermees), dans le sens du trade, >= ce seuil
    'sens': 0,           # 0 les deux, 1 achats seulement, -1 ventes seulement
    'mode': 'retour',    # 'retour' : contre la ligne, TP vers la mediane ; 'cassure' : AVEC la sortie du canal
    'tp_r': None,        # mode cassure : TP a X fois la distance du SL (None = pas de TP, sortie par stop/suiveur/duree)
    'pente_max': None,   # pas de trade contre une pente plus forte que X ATR par bougie
    'jumeau': None,      # periode d'un 2e canal sur la meme TF : on ne trade que s'ils sont presque superposes
    'accord': 0.2,       # ... ecart max des lignes haute ET basse, en fraction de la largeur du canal principal
    'duree_max': None,   # sortie au marche apres N bougies de la TF
    'heures': None,      # [debut, fin] heures serveur ou l'on PEUT entrer
    # couts
    'gliss': 0.0,        # glissement adverse en $ a l'entree et aux sorties au marche / stop
    'spread_x': 1.0,     # multiplicateur du spread reel
}


def cfg_de(d):
    c = dict(DEFAUT)
    c.update(d or {})
    return c


# ---------------------------------------------------------------- position
class Position:
    """Une position ouverte. Les prix recus sont des BID ; ask = bid + spread."""
    __slots__ = ('sens', 'entree', 'tp', 'sl', 'sl0', 'atr', 'meil', 'bouge', 't', 'k', 'barre', 'gliss')

    def __init__(self, sens, entree, tp, sl, atr, t, k, barre, gliss):
        self.sens, self.entree, self.tp, self.sl, self.sl0 = sens, entree, tp, sl, sl
        self.atr, self.meil, self.bouge, self.t, self.k, self.barre = atr, entree, False, t, k, barre
        self.gliss = gliss

    def segment(self, q, p, sp):
        """Le bid va de q a p (monotone). Rend (prix_sortie, motif) ou None."""
        s = self.sens
        if s > 0:                                   # achat : on sort sur le bid
            if min(q, p) <= self.sl:
                px = min(q, self.sl) if q <= self.sl else self.sl
                return px - self.gliss, ('SUIVI' if self.bouge else 'SL')
            if max(q, p) >= self.tp:
                return (max(q, self.tp) if q >= self.tp else self.tp), 'TP'
        else:                                       # vente : on sort sur le ask
            aq, ap = q + sp, p + sp
            if max(aq, ap) >= self.sl:
                px = max(aq, self.sl) if aq >= self.sl else self.sl
                return px + self.gliss, ('SUIVI' if self.bouge else 'SL')
            if min(aq, ap) <= self.tp:
                return (min(aq, self.tp) if aq <= self.tp else self.tp), 'TP'
        return None

    def fin_minute(self, h, l, sp, cfg):
        """Stop suiveur / stop a l'entree, a la fermeture de la minute (l'EA lit la bougie M1 fermee)."""
        s = self.sens
        self.meil = max(self.meil, h) if s > 0 else min(self.meil, l + sp)
        fav = (self.meil - self.entree) if s > 0 else (self.entree - self.meil)
        nv = self.sl
        if cfg['be'] is not None and fav >= cfg['be'] * self.atr:
            nv = max(nv, self.entree) if s > 0 else min(nv, self.entree)
        if cfg['suivi'] and fav >= cfg['suivi'][0] * self.atr:
            c = self.meil - s * cfg['suivi'][1] * self.atr
            nv = max(nv, c) if s > 0 else min(nv, c)
        if nv != self.sl:
            self.sl, self.bouge = nv, True

    def r(self, sortie):
        g = (sortie - self.entree) if self.sens > 0 else (self.entree - sortie)
        return g / abs(self.entree - self.sl0)


# ---------------------------------------------------------------- RSI de Wilder (bougies fermees)
class Rsi:
    def __init__(self, n=14):
        self.n, self.k, self.prec, self.g, self.mg, self.mp, self.val = n, 0, None, [], 0.0, 0.0, None

    def ferme(self, c):
        if self.prec is not None:
            d = c - self.prec
            gg, pp = max(d, 0.0), max(-d, 0.0)
            self.k += 1
            n = self.n
            if self.k <= n:
                self.g.append((gg, pp))
                if self.k == n:
                    self.mg = sum(x[0] for x in self.g) / n
                    self.mp = sum(x[1] for x in self.g) / n
            else:
                self.mg = (self.mg * (n - 1) + gg) / n
                self.mp = (self.mp * (n - 1) + pp) / n
            if self.k >= n:
                self.val = 100.0 if self.mp == 0 else 100.0 - 100.0 / (1.0 + self.mg / self.mp)
        self.prec = c


# ---------------------------------------------------------------- moteur
def simule(m1, cfg):
    """Rend la liste des trades : dict(t, sens, entree, sortie, r, motif, duree_min, mois)."""
    cfg = cfg_de(cfg)
    tf, per = cfg['tf'], cfg['periode']
    canal = cs.Canal(per, cfg['dev'])
    canal2 = cs.Canal(cfg['jumeau'], cfg['dev']) if cfg['jumeau'] else None
    rsi = Rsi()
    trs = []                                  # vrais ranges des bougies TF fermees
    cle = None
    bo = bh = bl = bc = None
    prec_c = None                             # cloture de la bougie TF precedente
    pos = None
    barre_sortie = None
    trades = []
    q = None                                  # dernier prix vu (bid)
    gl = cfg['gliss']
    na = cfg['atr']
    pente = None                              # pente du canal (par bougie), mise a jour avec les lignes
    hmin, hmax = (cfg['heures'] or (None, None))

    def lignes(x):
        return canal.lignes(x)

    def atr_a(x):
        if len(trs) < na - 1 or prec_c is None:
            return None
        hh, ll = max(bh, x), min(bl, x)
        trc = max(hh - ll, abs(hh - prec_c), abs(ll - prec_c))
        return (sum(trs[-(na - 1):]) + trc) / na

    def fermer(px, motif, t, k):
        nonlocal pos, barre_sortie
        trades.append({'t': pos.t, 'sens': pos.sens, 'entree': pos.entree, 'sortie': px, 'r': pos.r(px),
                       'motif': motif, 'duree_min': (t - pos.t) // 60, 'sl_d': abs(pos.entree - pos.sl0),
                       'tp_d': abs(pos.tp - pos.entree)})
        pos = None
        barre_sortie = cle

    for k, (t, o, h, l, c, sp0) in enumerate(m1):
        sp = sp0 * cfg['spread_x']
        kc = t - t % (60 * tf)
        if kc != cle:
            if cle is not None:               # la bougie TF precedente ferme
                if prec_c is not None:
                    trs.append(max(bh - bl, abs(bh - prec_c), abs(bl - prec_c)))
                    if len(trs) > 4 * na:
                        del trs[:2 * na]
                prec_c = bc
                canal.ferme(bc)
                if canal2 is not None:
                    canal2.ferme(bc)
                rsi.ferme(bc)
                if pos is not None and cfg['duree_max'] is not None:
                    pos_barres = (kc - (pos.barre or kc)) // (60 * tf)
                    if pos_barres >= cfg['duree_max']:
                        px = o - gl if pos.sens > 0 else o + sp + gl
                        fermer(px, 'DUREE', t, k)
            cle = kc
            bo = bh = bl = o
        if q is None:
            q = o
        for p in chemin(o, h, l, c):
            # 1. position ouverte : sorties sur le segment q -> p
            if pos is not None:
                res = pos.segment(q, p, sp)
                if res is not None:
                    fermer(res[0], res[1], t, k)
            bh, bl, bc = max(bh, p), min(bl, p), p
            # 2. entree
            if pos is None and canal.pret() and cle != barre_sortie:
                bas, med, haut, sd = lignes(p)
                sig = 0
                if sd > 0:
                    a_p = atr_a(p)
                    if a_p:
                        mg = cfg['marge'] * a_p
                        if p >= haut + mg:
                            sig = -1
                        elif p <= bas - mg:
                            sig = 1
                cote = sig                         # -1 ligne haute touchee, +1 ligne basse
                if cfg['mode'] == 'cassure':
                    sig = -sig                     # on suit la sortie : achat en haut, vente en bas
                if sig and cfg['sens'] and sig != cfg['sens']:
                    sig = 0
                if sig:
                    # premier prix du segment ou la ligne est touchee : x = ligne(x)
                    def f(x):
                        b_, m_, h_, s_ = lignes(x)
                        a_ = atr_a(x) or 0.0
                        return (x - h_ - cfg['marge'] * a_) if cote < 0 else (b_ - cfg['marge'] * a_ - x)
                    if f(q) >= 0:
                        x = q
                    else:
                        lo, hi = q, p
                        for _ in range(40):
                            mid = (lo + hi) / 2
                            if f(mid) >= 0:
                                hi = mid
                            else:
                                lo = mid
                        x = hi
                    bas, med, haut, sd = lignes(x)
                    atr = atr_a(x)
                    ok = atr is not None and atr > 0
                    if ok and hmin is not None:
                        hr = (t // 3600) % 24
                        ok = (hmin <= hr < hmax) if hmin < hmax else (hr >= hmin or hr < hmax)
                    if ok and cfg['rsi_bloc'] is not None and rsi.val is not None:
                        e = rsi.val if sig < 0 else 100.0 - rsi.val
                        ok = e < cfg['rsi_bloc']
                    if ok and canal2 is not None:
                        ok = canal2.pret()
                        if ok:
                            b2, m2_, h2, s2 = canal2.lignes(x)
                            larg = haut - bas
                            ok = s2 > 0 and abs(h2 - haut) <= cfg['accord'] * larg and \
                                abs(b2 - bas) <= cfg['accord'] * larg
                    if ok and cfg['pente_max'] is not None:
                        _, m2, _, _ = lignes(x)
                        # pente = (mediane courante - mediane d'une bougie plus tot) : approx. par la regression
                        n = per
                        y = canal.sy + (x - canal.k)
                        sxy = canal.sxy + (n - 1) * (x - canal.k)
                        a_ = (n * sxy - canal.sx * y) / canal.den
                        ok = not (sig < 0 and a_ > cfg['pente_max'] * atr) and \
                            not (sig > 0 and a_ < -cfg['pente_max'] * atr)
                    if ok and cfg['mode'] == 'cassure':
                        entree = (x - gl) if sig < 0 else (x + sp + gl)
                        sl = entree - sig * cfg['sl'] * atr
                        tp = entree + sig * (cfg['tp_r'] * cfg['sl'] * atr if cfg['tp_r'] else 1e9)
                        pos = Position(sig, entree, tp, sl, atr, t, k, cle, gl)
                        res = pos.segment(x, p, sp)
                        if res is not None:
                            fermer(res[0], res[1], t, k)
                    elif ok:
                        entree = (x - gl) if sig < 0 else (x + sp + gl)
                        tp_plein = med
                        tpd = (entree - tp_plein) if sig < 0 else (tp_plein - entree)
                        if tpd > sp:                       # comme l'EA : mediane plus loin que le spread
                            tp = entree + sig * cfg['tp'] * tpd
                            sl = entree - sig * cfg['sl'] * atr
                            pos = Position(sig, entree, tp, sl, atr, t, k, cle, gl)
                            res = pos.segment(x, p, sp)    # reste du segment apres l'entree
                            if res is not None:
                                fermer(res[0], res[1], t, k)
            q = p
        if pos is not None and k > pos.k:                  # minute d'entree : rien (comme l'EA)
            pos.fin_minute(h, l, sp, cfg)
    return trades


# ---------------------------------------------------------------- famille 5 : bascule de pente
def simule_bascule(m1, cfg):
    """Idee du proprietaire (18 decembre 2026) : quand le canal BAISSIER devient HAUSSIER alors que le
    prix a touche (ou depasse) la ligne HAUTE, on ferme les ventes et on achete ; l'inverse en bas.
    - pente = pente de la regression sur les bougies FERMEES de la TF, lue a chaque fermeture ;
      etat haussier / baissier avec une zone morte `seuil` x ATR par bougie (0 = le simple signe) ;
    - `cond` : 0 = la bascule seule suffit ; N >= 1 = le prix doit avoir touche la ligne du cote de la
      bascule (haut ou bas de la bougie au-dela de la ligne a sa fermeture) dans les N dernieres bougies ;
    - entree a l'ouverture de la minute suivante (ask pour un achat, bid pour une vente) ;
    - sortie : la bascule inverse (on retourne la position si sa condition tient, sinon on ferme
      seulement), ou un SL de `sl` ATR si `sl` n'est pas None.
    """
    cfg = cfg_de(cfg)
    tf, per, na = cfg['tf'], cfg['periode'], cfg['atr']
    canal = cs.Canal(per + 1, cfg['dev'])          # n-1 = per fermees + la derniere fermee comme "courante"
    trs, touches_h, touches_b = [], [], []
    cle = None
    bh = bl = bc = None
    prec_c = None
    etat = 0
    pos = None
    a_faire = 0                                    # ordre a executer a la minute suivante : +1 / -1
    fermer_seul = False
    trades = []
    q = None
    gl = cfg['gliss']
    cond = cfg.get('cond', 0)
    seuil = cfg.get('seuil', 0.0)

    def fermer(px, motif, t):
        nonlocal pos
        trades.append({'t': pos.t, 'sens': pos.sens, 'entree': pos.entree, 'sortie': px, 'r': pos.r(px),
                       'motif': motif, 'duree_min': (t - pos.t) // 60, 'sl_d': abs(pos.entree - pos.sl0),
                       'tp_d': 1e9})
        pos = None

    for k, (t, o, h, l, c, sp0) in enumerate(m1):
        sp = sp0 * cfg['spread_x']
        kc = t - t % (60 * tf)
        if kc != cle:
            if cle is not None:                    # la bougie TF precedente ferme a bc
                if prec_c is not None:
                    trs.append(max(bh - bl, abs(bh - prec_c), abs(bl - prec_c)))
                    if len(trs) > 4 * na:
                        del trs[:2 * na]
                prec_c = bc
                if canal.pret() and len(trs) >= na:
                    bas, med, haut, sd = canal.lignes(bc)
                    n = canal.n
                    y = canal.sy + (bc - canal.k)
                    sxy = canal.sxy + (n - 1) * (bc - canal.k)
                    pente = (n * sxy - canal.sx * y) / canal.den
                    atr = sum(trs[-na:]) / na
                    touches_h.append(bh >= haut)
                    touches_b.append(bl <= bas)
                    del touches_h[:-10], touches_b[:-10]
                    nouv = etat
                    if pente > seuil * atr:
                        nouv = 1
                    elif pente < -seuil * atr:
                        nouv = -1
                    if etat != 0 and nouv != etat:
                        ok = cond == 0 or any((touches_h if nouv > 0 else touches_b)[-cond:])
                        if cfg['sens'] and nouv != cfg['sens']:
                            ok = False
                        if pos is not None or ok:
                            a_faire, fermer_seul, atr_o = (nouv, not ok, atr)
                    etat = nouv
                canal.ferme(bc)
            cle = kc
            bh = bl = o
        if a_faire:                                # execution a l'ouverture de cette minute
            if pos is not None and pos.sens != a_faire:
                fermer((o - gl) if pos.sens > 0 else (o + sp + gl), 'BASCULE', t)
            if not fermer_seul and pos is None:
                e = (o + sp + gl) if a_faire > 0 else (o - gl)
                sl = e - a_faire * cfg['sl'] * atr_o if cfg['sl'] else e - a_faire * 1e9
                pos = Position(a_faire, e, e + a_faire * 1e9, sl, atr_o, t, k, cle, gl)
                if not cfg['sl']:
                    pos.sl0 = e - a_faire * atr_o          # R mesure en ATR quand il n'y a pas de SL
            a_faire = 0
        if q is None:
            q = o
        for p in chemin(o, h, l, c):
            if pos is not None and cfg['sl']:
                res = pos.segment(q, p, sp)
                if res is not None:
                    fermer(res[0], res[1], t)
            bh, bl, bc = max(bh, p), min(bl, p), p
            q = p
    if pos is not None:
        t, o, h, l, c, sp = m1[-1]
        fermer((c - gl) if pos.sens > 0 else (c + sp + gl), 'FIN', t)
    return trades


def temoin_duree(m1, trades, cfg, par_trade=10, graine=11):
    """Temoin de la bascule : entree au hasard (meme heure, meme sens), sortie au marche apres la MEME
    duree que le vrai trade (ou au SL s'il y en a un). R mesure comme le vrai trade."""
    cfg = cfg_de(cfg)
    g = random.Random(graine)
    par_h = {}
    for i, x in enumerate(m1):
        par_h.setdefault((x[0] // 3600) % 24, []).append(i)
    out = []
    for tr in trades:
        L = par_h[(tr['t'] // 3600) % 24]
        for _ in range(par_trade):
            k = L[g.randrange(len(L))]
            j = k + max(1, tr['duree_min'])
            if j >= len(m1):
                continue
            s = tr['sens']
            sp = m1[k][5] * cfg['spread_x']
            e = (m1[k][1] + sp + cfg['gliss']) if s > 0 else (m1[k][1] - cfg['gliss'])
            sl_e = e - s * tr['sl_d']
            px = None
            if cfg['sl']:
                for jj in range(k, j):
                    tt, oo, hh, ll, cc, ss = m1[jj]
                    if s > 0 and ll <= sl_e:
                        px = min(oo, sl_e) - cfg['gliss']
                        break
                    if s < 0 and hh + ss * cfg['spread_x'] >= sl_e:
                        px = max(oo + ss * cfg['spread_x'], sl_e) + cfg['gliss']
                        break
            if px is None:
                o2, sp2 = m1[j][1], m1[j][5] * cfg['spread_x']
                px = (o2 - cfg['gliss']) if s > 0 else (o2 + sp2 + cfg['gliss'])
            out.append(((px - e) if s > 0 else (e - px)) / tr['sl_d'])
    return out


# ---------------------------------------------------------------- temoin au hasard
def temoin(m1, trades, cfg, par_trade=10, graine=11):
    """Memes trades, entrees AU HASARD : meme heure de la journee, meme sens, memes distances TP / SL,
    meme gestion (suiveur, stop a l'entree), meme spread. Rend la liste des R."""
    cfg = cfg_de(cfg)
    g = random.Random(graine)
    par_h = {}
    for i, x in enumerate(m1):
        par_h.setdefault((x[0] // 3600) % 24, []).append(i)
    out = []
    for tr in trades:
        L = par_h[(tr['t'] // 3600) % 24]
        tpd = abs(tr['sortie'] - tr['entree']) if tr['motif'] == 'TP' else None
        for _ in range(par_trade):
            k = L[g.randrange(len(L))]
            t, o, h, l, c, sp0 = m1[k]
            sp = sp0 * cfg['spread_x']
            s = tr['sens']
            e = (o - cfg['gliss']) if s < 0 else (o + sp + cfg['gliss'])
            sl_d = tr['sl_d']
            atr = sl_d / cfg['sl']
            tp_d = tr.get('tp_d') or tpd or sl_d
            pos = Position(s, e, e - s * tp_d, e - s * sl_d, atr, t, k, None, cfg['gliss'])
            q, res, j = o, None, k
            while res is None and j < len(m1) and j < k + 60 * 24 * 7:
                tt, oo, hh, ll, cc, ss0 = m1[j]
                ss = ss0 * cfg['spread_x']
                for p in chemin(oo, hh, ll, cc):
                    res = pos.segment(q, p, ss)
                    q = p
                    if res is not None:
                        break
                if res is None and j > k:
                    pos.fin_minute(hh, ll, ss, cfg)
                j += 1
            if res is not None:
                out.append(pos.r(res[0]))
    return out


# ---------------------------------------------------------------- mesures
def mesures(trades, temoin_r=None):
    rs = [x['r'] for x in trades]
    n = len(rs)
    if n == 0:
        return {'trades': 0}
    m = sum(rs) / n
    v = sum((r - m) ** 2 for r in rs) / max(1, n - 1)
    se = math.sqrt(v / n)
    gp, gl = sum(r for r in rs if r > 0), -sum(r for r in rs if r < 0)
    cum = pic = dd = 0.0
    serie = pire_serie = 0
    for r in rs:
        cum += r
        pic = max(pic, cum)
        dd = max(dd, pic - cum)
        serie = serie + 1 if r < 0 else 0
        pire_serie = max(pire_serie, serie)
    mois = {}
    for x in trades:
        cle = datetime.fromtimestamp(x['t'], timezone.utc).strftime('%Y-%m')
        mois[cle] = mois.get(cle, 0.0) + x['r']
    out = {'trades': n, 'r_moyen': m, 'r_erreur': se, 'total_r': sum(rs),
           'pf': (gp / gl) if gl > 0 else 99.0, 'pire_baisse_r': dd, 'pire_serie': pire_serie,
           'tp_pct': 100.0 * sum(x['motif'] == 'TP' for x in trades) / n,
           'mois_pos': sum(v > 0 for v in mois.values()), 'mois': len(mois),
           'achats_r': sum(x['r'] for x in trades if x['sens'] > 0),
           'ventes_r': sum(x['r'] for x in trades if x['sens'] < 0),
           'duree_med_min': sorted(x['duree_min'] for x in trades)[n // 2]}
    if temoin_r:
        mt = sum(temoin_r) / len(temoin_r)
        vt = sum((r - mt) ** 2 for r in temoin_r) / max(1, len(temoin_r) - 1)
        out['temoin_r'] = mt
        out['ecart'] = m - mt
        out['ecart_t'] = (m - mt) / math.sqrt(v / n + vt / len(temoin_r)) if n > 1 else 0.0
    return out


def compose(trades, depot=1000.0, risque_pct=0.25):
    """Solde final en composant : chaque trade risque risque_pct % du solde du moment."""
    s = pic = depot
    dd = 0.0
    for x in trades:
        s += s * risque_pct / 100.0 * x['r']
        pic = max(pic, s)
        dd = max(dd, (pic - s) / pic)
    return s, 100.0 * dd


# ---------------------------------------------------------------- etape 0 : calibrage contre MT5
# Section 68 du registre : CanalContact, ticks reels PU Prime, risque 0,25 %, fenetres de 4 mois.
MT5_SECTION_68 = [
    # (nom, cfg, du, au, trades MT5, PF MT5)
    ('M15 base', {'tf': 15}, '2025-04-01', '2025-08-01', 700, 0.86),
    ('M15 base', {'tf': 15}, '2026-04-01', '2026-08-01', 699, 0.89),
    ('H1 base', {'tf': 60}, '2025-04-01', '2025-08-01', 156, 0.98),
    ('H1 base', {'tf': 60}, '2026-04-01', '2026-08-01', 170, 1.02),
    ('M15 suiveur', {'tf': 15, 'suivi': [0.65, 0.5]}, '2025-04-01', '2025-08-01', 1242, 0.84),
    ('M15 suiveur', {'tf': 15, 'suivi': [0.65, 0.5]}, '2026-04-01', '2026-08-01', 1224, 0.83),
    ('H1 suiveur', {'tf': 60, 'suivi': [0.65, 0.5]}, '2025-04-01', '2025-08-01', 309, 0.95),
    ('H1 suiveur', {'tf': 60, 'suivi': [0.65, 0.5]}, '2026-04-01', '2026-08-01', 343, 0.86),
]


def calibre(chemin_m1):
    print('ETAPE 0 : le moteur doit reproduire le testeur MT5 (section 68) avant tout le reste')
    print('%-12s %-10s %8s %8s %7s %7s' % ('cellule', 'fenetre', 'tr. MT5', 'tr. sim', 'PF MT5', 'PF sim'))
    ok = 0
    cache = {}
    for nom, cfg, du, au, n5, pf5 in MT5_SECTION_68:
        if (du, au) not in cache:
            cache[(du, au)] = charge(chemin_m1, jour(du), jour(au))
        T = simule(cache[(du, au)], cfg)
        m = mesures(T)
        bon = abs(m['trades'] - n5) <= 0.15 * n5 and abs(m['pf'] - pf5) <= 0.10
        ok += bon
        print('%-12s %-10s %8d %8d %7.2f %7.2f  %s' % (nom, du[:7], n5, m['trades'], pf5, m['pf'],
                                                         'OK' if bon else 'ECART'))
    print('%d / %d cellules dans la tolerance (trades +/- 15 %%, PF +/- 0,10)' % (ok, len(MT5_SECTION_68)))
    return ok


# ---------------------------------------------------------------- la batterie
ANNEE_CHOIX = ('2025-01-01', '2026-01-01')
ANNEE_CONF = ('2026-01-01', '2026-12-16')

GRILLE_1 = [{'tf': tf, 'periode': per, 'sl': sl}
            for tf in (15, 30, 60, 240) for per in (60, 120, 200) for sl in (0.75, 1.0, 1.5, 2.0)]

VARIANTES_2 = [
    ('tp 50 %', {'tp': 0.5}), ('tp 75 %', {'tp': 0.75}),
    ('stop a l entree 0,6', {'be': 0.6}), ('suiveur 0,65/0,5', {'suivi': [0.65, 0.5]}),
    ('suiveur 1,0/1,0', {'suivi': [1.0, 1.0]}),
    ('marge 0,25 ATR', {'marge': 0.25}), ('marge 0,5 ATR', {'marge': 0.5}),
    ('RSI bloque >= 75', {'rsi_bloc': 75}), ('RSI bloque >= 70', {'rsi_bloc': 70}),
    ('pente max 0,1 ATR', {'pente_max': 0.1}), ('pente max 0,05 ATR', {'pente_max': 0.05}),
    ('duree max 12 barres', {'duree_max': 12}), ('duree max 48 barres', {'duree_max': 48}),
    ('achats seulement', {'sens': 1}), ('ventes seulement', {'sens': -1}),
    ('largeur 2,5', {'dev': 2.5}), ('largeur 3', {'dev': 3.0}),
]


# famille 2 : on SUIT la sortie du canal (pre-enregistre le 18 decembre 2026, avant tout lancement)
SORTIES_CASSURE = [
    {'sl': 1.0, 'tp_r': 2.0},                            # A : TP 2 R
    {'sl': 1.5, 'tp_r': 3.0},                            # B : TP 3 R
    {'sl': 1.5, 'suivi': [1.0, 1.5]},                    # C : pas de TP, stop suiveur
    {'sl': 1.5, 'duree_max': 12},                        # D : pas de TP, sortie apres 12 bougies
]
GRILLE_CASSURE = [dict({'mode': 'cassure', 'tf': tf, 'periode': per}, **so)
                  for tf in (15, 30, 60, 240) for per in (60, 120, 200) for so in SORTIES_CASSURE]
VARIANTES_CASSURE = [
    ('marge 0,25 ATR', {'marge': 0.25}), ('marge 0,5 ATR', {'marge': 0.5}), ('marge 1 ATR', {'marge': 1.0}),
    ('pente max 0,1 ATR', {'pente_max': 0.1}), ('pente max 0,05 ATR', {'pente_max': 0.05}),
    ('duree max 48', {'duree_max': 48}), ('stop a l entree 1 ATR', {'be': 1.0}),
    ('achats seulement', {'sens': 1}), ('ventes seulement', {'sens': -1}),
    ('largeur 2,5', {'dev': 2.5}), ('largeur 3', {'dev': 3.0}),
    ('heures 16-23 serveur (NY)', {'heures': [16, 23]}), ('heures 9-16 serveur (Europe)', {'heures': [9, 16]}),
]


# petites TF, M1 a M5 (pre-enregistre le 18 decembre 2026, avant lancement)
PETITES_TF = (1, 2, 3, 5)
GRILLE_PETITES_RETOUR = [{'tf': tf, 'periode': per, 'sl': sl}
                         for tf in PETITES_TF for per in (60, 120, 200) for sl in (1.0, 1.5, 2.0, 3.0)]
GRILLE_PETITES_CASSURE = [dict({'mode': 'cassure', 'tf': tf, 'periode': per}, **so)
                          for tf in PETITES_TF for per in (60, 120, 200) for so in SORTIES_CASSURE]


# famille 5 : bascule de pente (idee du proprietaire, pre-enregistree le 18 decembre 2026, avant lancement)
GRILLE_BASCULE = [{'mode': 'bascule', 'tf': tf, 'periode': per, 'cond': cond, 'sl': sl}
                  for tf in (5, 15, 30, 60, 240) for per in (30, 60, 120, 200)
                  for cond in (0, 1, 3) for sl in (None, 2.0)]
VARIANTES_BASCULE = [
    ('zone morte 0,02 ATR', {'seuil': 0.02}), ('zone morte 0,05 ATR', {'seuil': 0.05}),
    ('achats seulement', {'sens': 1}), ('ventes seulement', {'sens': -1}),
    ('SL 3 ATR', {'sl': 3.0}), ('largeur 2,5', {'dev': 2.5}),
]


# famille 6 : deux canaux superposes (idee du proprietaire, pre-enregistree le 18 decembre 2026, avant lancement)
GRILLE_JUMEAUX = [{'tf': tf, 'periode': p1, 'jumeau': p2, 'accord': acc, 'sl': sl}
                  for tf in (1, 5, 15, 60) for (p1, p2) in ((80, 200), (60, 120), (120, 240))
                  for acc in (None, 0.1, 0.2, 0.3) for sl in (1.0, 2.0)]
for _c in GRILLE_JUMEAUX:
    if _c['accord'] is None:                       # la meme cellule SANS le filtre, pour comparer
        _c['jumeau'] = None
        _c['accord'] = 0.2
VARIANTES_JUMEAUX = [
    ('suiveur 1,0/1,0', {'suivi': [1.0, 1.0]}), ('stop a l entree 0,6', {'be': 0.6}),
    ('achats seulement', {'sens': 1}), ('ventes seulement', {'sens': -1}),
    ('RSI bloque >= 70', {'rsi_bloc': 70}),
]


def note(m):
    """Critere de classement sur l'annee de choix : R moyen au-dessus du temoin, en ecarts-types."""
    return m.get('ecart_t', -99.0) if m.get('trades', 0) >= 30 else -99.0


def verdict(m_choix, m_conf, m_stress, voisins_ok):
    """Criteres FIGES (docs/BANC_CANAL_BTC.md). Tous doivent tenir."""
    c = {
        'PF > 1 en 2025': m_choix.get('pf', 0) > 1.0,
        'PF > 1 en 2026': m_conf.get('pf', 0) > 1.0,
        'bat le hasard en 2025 (t > 2)': m_choix.get('ecart_t', 0) > 2.0,
        'bat le hasard en 2026 (t > 2)': m_conf.get('ecart_t', 0) > 2.0,
        'PF > 1 avec glissement 5 $ et spread x1,5 (2026)': m_stress.get('pf', 0) > 1.0,
        'au moins 60 % de mois positifs en 2026': m_conf.get('mois', 0) > 0 and
        m_conf['mois_pos'] >= 0.6 * m_conf['mois'],
        'voisins de la cellule aussi PF > 1 (2025)': voisins_ok,
    }
    return all(c.values()), c


def _une(args):
    chemin_m1, du, au, cfg, tem = args
    m1 = _M1.get((du, au))
    if m1 is None:
        m1 = charge(chemin_m1, jour(du), jour(au))
        _M1[(du, au)] = m1
    if cfg.get('mode') == 'bascule':
        T = simule_bascule(m1, cfg)
        tr = temoin_duree(m1, T, cfg) if tem and T else None
    else:
        T = simule(m1, cfg)
        tr = temoin(m1, T, cfg) if tem and T else None
    return cfg, mesures(T, tr), compose(T)


_M1 = {}


def lance(chemin_m1, taches, proc=4):
    from multiprocessing import Pool
    with Pool(proc) as pool:
        return pool.map(_une, [(chemin_m1, du, au, cfg, tem) for (du, au, cfg, tem) in taches])


def voisins(cfg):
    out = []
    if cfg.get('mode') == 'bascule' and not cfg.get('sl'):
        for f in (0.75, 1.33):
            v = dict(cfg)
            v['periode'] = int(round(cfg['periode'] * f))
            out.append(v)
        for sv in (0.01, 0.03):
            out.append(dict(cfg, seuil=cfg.get('seuil', 0.0) + sv))
        return out
    for cle, pas in (('periode', (0.75, 1.33)), ('sl', (0.75, 1.33))):
        for f in pas:
            v = dict(cfg)
            v[cle] = int(round(cfg[cle] * f)) if cle == 'periode' else round(cfg[cle] * f, 3)
            out.append(v)
    return out


def batterie(chemin_m1, sortie, proc=4, grille=None, variantes=None):
    grille = grille or GRILLE_1
    variantes = variantes or VARIANTES_2
    rapport = {'etape1': [], 'etape2': [], 'etape3': [], 'etape4': []}
    # etape 1 : grille de base, 2025
    R = lance(chemin_m1, [(*ANNEE_CHOIX, c, True) for c in grille], proc)
    for cfg, m, (solde, dd) in R:
        rapport['etape1'].append({'cfg': cfg, 'm': m})
    R.sort(key=lambda x: note(x[1]), reverse=True)
    bases = [x[0] for x in R[:3]]
    print('etape 1 : 3 meilleures bases 2025 :', bases)
    # etape 2 : variantes sur les 3 bases, 2025
    taches = [(*ANNEE_CHOIX, dict(b, **v), True) for b in bases for _, v in variantes]
    R2 = lance(chemin_m1, taches, proc)
    for (cfg, m, _) in R2:
        rapport['etape2'].append({'cfg': cfg, 'm': m})
    candidats = sorted(R[:3] + R2, key=lambda x: note(x[1]), reverse=True)[:5]
    # etape 3 : confirmation 2026 des 5 candidats, SANS rien changer
    R3 = lance(chemin_m1, [(*ANNEE_CONF, c[0], True) for c in candidats], proc)
    # etape 4 : robustesse
    stress = lance(chemin_m1, [(*ANNEE_CONF, dict(c[0], gliss=5.0, spread_x=1.5), False) for c in candidats], proc)
    vois = lance(chemin_m1, [(*ANNEE_CHOIX, v, False) for c in candidats for v in voisins(c[0])], proc)
    for i, c in enumerate(candidats):
        vs = vois[4 * i: 4 * i + 4]
        v_ok = all(x[1].get('pf', 0) > 1.0 for x in vs)
        ok, crit = verdict(c[1], R3[i][1], stress[i][1], v_ok)
        rapport['etape3'].append({'cfg': c[0], 'choix': c[1], 'conf': R3[i][1], 'stress': stress[i][1],
                                  'voisins': [x[1] for x in vs], 'retenu': ok, 'criteres': crit})
    with open(sortie, 'w', encoding='utf-8') as f:
        json.dump(rapport, f, indent=1, default=str)
    return rapport


# ---------------------------------------------------------------- fenetres de 2 mois (petites TF)
def fenetre_de(t, mois=2):
    d = datetime.fromtimestamp(t, timezone.utc)
    m0 = ((d.month - 1) // mois) * mois + 1
    return '%04d-%02d' % (d.year, m0)


GRILLE_FENETRES = (
    [{'tf': tf, 'periode': per, 'sl': sl} for tf in (1, 2, 3, 5) for per in (60, 120, 200) for sl in (1.0, 2.0, 3.0)] +
    [dict({'mode': 'cassure', 'tf': tf, 'periode': per}, **so)
     for tf in (1, 2, 3, 5) for per in (60, 120, 200) for so in SORTIES_CASSURE] +
    [{'tf': tf, 'periode': 80, 'jumeau': 200, 'accord': acc, 'sl': sl}
     for tf in (1, 2, 3, 5) for acc in (0.1, 0.2) for sl in (1.0, 2.0)])


def _fen(args):
    chemin_m1, cfg = args
    m1 = _M1.get('tout')
    if m1 is None:
        m1 = charge(chemin_m1, jour('2025-01-01'), jour('2026-12-16'))
        _M1['tout'] = m1
    T = simule(m1, cfg)
    par = {}
    for x in T:
        par.setdefault(fenetre_de(x['t']), []).append(x)
    return cfg, {f: mesures(v) for f, v in sorted(par.items())}


def fenetres(chemin_m1, sortie, proc=4):
    """Chaque cellule sur 2025-2026, decoupee en fenetres de 2 mois. Puis la regle honnete :
    a chaque fenetre, on prend la cellule qui a eu le meilleur PF sur la fenetre PRECEDENTE (au moins 30 trades)
    et on la joue sur la fenetre en cours, sans regarder la fenetre en cours."""
    from multiprocessing import Pool
    with Pool(proc) as pool:
        R = pool.map(_fen, [(chemin_m1, c) for c in GRILLE_FENETRES])
    fens = sorted({f for _, d in R for f in d})
    rapport = {'cellules': [{'cfg': c, 'fenetres': d} for c, d in R], 'suivi_du_gagnant': []}
    for i in range(1, len(fens)):
        prec, cour = fens[i - 1], fens[i]
        cands = [(d[prec]['pf'], c, d) for c, d in R if prec in d and d[prec].get('trades', 0) >= 30]
        if not cands:
            continue
        pf_prec, c, d = max(cands, key=lambda x: x[0])
        m = d.get(cour, {'trades': 0})
        rapport['suivi_du_gagnant'].append({'choisie_sur': prec, 'jouee_sur': cour, 'cfg': c,
                                           'pf_choix': pf_prec, 'resultat': m})
    with open(sortie, 'w', encoding='utf-8') as f:
        json.dump(rapport, f, indent=1, default=str)
    return rapport


def main():
    ap = argparse.ArgumentParser(description='Banc canal BTC (prix PU Prime, minute par minute)')
    ap.add_argument('--m1', required=True)
    ap.add_argument('--calibre', action='store_true', help='etape 0 : reproduire le testeur MT5')
    ap.add_argument('--batterie', action='store_true', help='etapes 1 a 4')
    ap.add_argument('--famille', default='retour', choices=['retour', 'cassure', 'retour_petit', 'cassure_petit', 'bascule', 'jumeaux'])
    ap.add_argument('--fenetres', action='store_true', help='petites TF en fenetres de 2 mois + suivi du gagnant')
    ap.add_argument('--une', help='une cellule (JSON)')
    ap.add_argument('--du', default=ANNEE_CHOIX[0])
    ap.add_argument('--au', default=ANNEE_CHOIX[1])
    ap.add_argument('--temoin', action='store_true')
    ap.add_argument('--sortie', default='banc_canal_btc.json')
    ap.add_argument('--proc', type=int, default=4)
    a = ap.parse_args()
    if a.calibre:
        calibre(a.m1)
    if a.une:
        m1 = charge(a.m1, jour(a.du), jour(a.au))
        cfg = json.loads(a.une)
        if cfg.get('mode') == 'bascule':
            T = simule_bascule(m1, cfg)
            tr = temoin_duree(m1, T, cfg) if a.temoin else None
        else:
            T = simule(m1, cfg)
            tr = temoin(m1, T, cfg) if a.temoin else None
        m = mesures(T, tr)
        print(json.dumps(m, indent=1))
        print('compte 1 000 $ a 0,25 %% : solde %.0f $, pire baisse %.1f %%' % compose(T))
    if a.fenetres:
        fenetres(a.m1, a.sortie, a.proc)
    if a.batterie:
        if a.famille == 'jumeaux':
            batterie(a.m1, a.sortie, a.proc, GRILLE_JUMEAUX, VARIANTES_JUMEAUX)
        elif a.famille == 'bascule':
            batterie(a.m1, a.sortie, a.proc, GRILLE_BASCULE, VARIANTES_BASCULE)
        elif a.famille == 'retour_petit':
            batterie(a.m1, a.sortie, a.proc, GRILLE_PETITES_RETOUR, VARIANTES_2)
        elif a.famille == 'cassure_petit':
            batterie(a.m1, a.sortie, a.proc, GRILLE_PETITES_CASSURE, VARIANTES_CASSURE)
        elif a.famille == 'cassure':
            batterie(a.m1, a.sortie, a.proc, GRILLE_CASSURE, VARIANTES_CASSURE)
        else:
            batterie(a.m1, a.sortie, a.proc)
    return 0


if __name__ == '__main__':
    sys.exit(main())
