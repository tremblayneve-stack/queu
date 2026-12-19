#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Simulateur de CANAL_SCALP_GRID_V2 (methode de base = CANAL_SCALP_GRID_V2_EPURE.mq5).

Rejoue la grille sur des bougies M1 (format : temps_serveur;open;high;low;close),
par exemple celles de Binance (zips 1m) converties par `tools/binance_m5.py`.

APPROXIMATIONS (a dire avec chaque resultat) :
  - pas de ticks : chaque bougie M1 est parcourue en 4 prix : ouverture, puis le
    plus bas et le plus haut (dans l'ordre le plus probable : bas d'abord si la
    bougie monte), puis la cloture. Le canal, l'ATR, les sorties et les entrees
    sont evalues a chacun de ces 4 prix, comme a 4 ticks ;
  - ecart d'achat-vente FIXE (PU Prime BTCUSD : 17 $ mesure, registre section 1) ;
  - frais de nuit des ACHATS : 34,97 $ par lot et par nuit serveur ; ventes : 0 ;
  - 1 lot = 1 BTC ; pas de marge ni d'arret par le courtier : un compte qui
    tombe a zero est declare VIDE et la simulation s'arrete.

Logique identique a l'EA (meme ordre a chaque prix) :
  1. stops poses par le courtier (break-even des 20 %) ;
  2. canal de regression lineaire (bougie en cours incluse) et ATR (moyenne simple) ;
  3. SL panier : net total <= -stop -> tout fermer, pause ;
  4. sortie de chaque sens : 80/20 (mode 'mediane_80'), 100 % a la bordure
     opposee ('bordure'), ou 100 % a la mediane ('mediane_100') ;
  5. entrees (quota par bougie du canal, ecart mini en ATR depuis le dernier ajout).
  Le prix du dernier ajout n'est remis a zero QUE par un SL panier (comme la V2).

Options en plus de la V2 (eteintes par defaut) : lots fixes, filtre RSI H4
(garde-fou 16 de la V2G), canal gardien (garde-fou 14), SL panier proportionnel (15).

ETAT AU 13 DECEMBRE 2026 : NON CALIBRE. Avec les reglages par defaut + x3 / 6 / 3000 $,
il ne reproduit PAS le backtest PU Prime de reference (registre 24.2 et 24.3 : -5 964 $,
215 entrees ; balayage de l'ecart). Les reglages reels du graphique de l'utilisateur ne
sont pas dans le depot : sans eux, AUCUN classement de reglages tire de ce simulateur
ne doit etre utilise. Calibrer d'abord (meme .set, memes prix PU Prime).

Bibliotheque standard seulement.
"""
import argparse
import csv
import gzip
import json
import math
import sys
from datetime import datetime, timezone

SPREAD = 17.0
SWAP_ACHAT = 34.97


DEFAUT = {
    'periode': 120, 'dev': 2.0, 'tol_atr': 0.15, 'atr_len': 14,
    'lot_base': 0.01, 'lot_inc': 0.01, 'mult': 3.0, 'lots_fixes': None,
    'max_sens': 6, 'ecart_atr': 0.5, 'entrees_bougie': 1,
    'sortie': 'mediane_80', 'part_med': 80.0, 'be_apres': True, 'be_marge_atr': 0.05,
    'stop_usd': 3000.0, 'pause_h': 24.0, 'stop_prop': False,
    'rsi_h4': False, 'gardien': 0, 'gardien_pct': 100.0,
    # idees en plus (13 decembre), eteintes par defaut
    'tf': 1,                 # unite de temps du canal, en minutes (1 = M1 comme la V2)
    'duree_max_h': 0.0,      # ferme un sens ouvert depuis plus de X heures (0 = jamais)
    'heures': None,          # heures serveur ou les entrees sont permises (None = toutes)
    'sans_weekend': False,   # aucune entree samedi et dimanche (heure serveur)
    'sens_permis': 'deux',   # 'deux', 'achat' ou 'vente'
    'depot': 10000.0,
}


def charge_m1(chemin, du=None, au=None):
    """Liste de (t, o, h, l, c), t en secondes (heure serveur traitee comme UTC)."""
    out = []
    ouvrir = gzip.open if chemin.endswith('.gz') else open
    with ouvrir(chemin, 'rt', encoding='utf-8') as f:
        r = csv.reader(f, delimiter=';')
        next(r)
        for x in r:
            t = int(datetime.strptime(x[0], '%Y.%m.%d %H:%M').replace(tzinfo=timezone.utc).timestamp())
            if (du is not None and t < du) or (au is not None and t >= au):
                continue
            out.append((t, float(x[1]), float(x[2]), float(x[3]), float(x[4])))
    return out


class Canal:
    """Regression lineaire sur n bougies : n-1 fermees + la bougie en cours (prix courant)."""

    def __init__(self, n, dev):
        self.n, self.dev = n, dev
        self.ys = []                 # n-1 clotures fermees, la plus ancienne d'abord
        self.k = 0.0                 # ancre (retiree des prix pour la precision)
        self.sy = self.sxy = self.syy = 0.0
        m = n
        self.sx = m * (m - 1) / 2.0
        self.sxx = (m - 1) * m * (2 * m - 1) / 6.0
        self.den = m * self.sxx - self.sx * self.sx
        self.compte = 0

    def _recalcule(self):
        self.k = self.ys[-1]
        self.sy = sum(y - self.k for y in self.ys)
        self.sxy = sum(i * (y - self.k) for i, y in enumerate(self.ys))
        self.syy = sum((y - self.k) ** 2 for y in self.ys)

    def ferme(self, c):
        """Une bougie vient de fermer a c."""
        if len(self.ys) < self.n - 1:
            self.ys.append(c)
            if len(self.ys) == self.n - 1:
                self._recalcule()
            return
        y0 = self.ys.pop(0) - self.k
        self.sy -= y0
        self.syy -= y0 * y0
        self.sxy -= self.sy              # toutes les abscisses reculent de 1
        y = c - self.k
        self.ys.append(c)
        self.sy += y
        self.sxy += (self.n - 2) * y
        self.syy += y * y
        self.compte += 1
        if self.compte % 5000 == 0:
            self._recalcule()

    def pret(self):
        return len(self.ys) == self.n - 1

    def lignes(self, p):
        """(bas, mediane, haut) avec le prix courant p comme cloture de la bougie en cours."""
        n = self.n
        y = p - self.k
        sy = self.sy + y
        sxy = self.sxy + (n - 1) * y
        syy = self.syy + y * y
        a = (n * sxy - self.sx * sy) / self.den
        b = (sy - a * self.sx) / n
        s2 = syy - a * sxy - b * sy
        sd = math.sqrt(s2 / n) if s2 > 0 else 0.0
        med = a * (n - 1) + b + self.k
        return med - self.dev * sd, med, med + self.dev * sd, sd


class RsiH4:
    """RSI 14 de Wilder des bougies H4 FERMEES (heure serveur), comme la V2G."""

    def __init__(self):
        self.bloc = None
        self.clot = None
        self.prec = None
        self.n = 0
        self.mg = self.mp = 0.0
        self.g = []
        self.p = []
        self.valeur = None

    def prix(self, t, c):
        bloc = t // 14400
        if self.bloc is None:
            self.bloc = bloc
        if bloc != self.bloc:                 # la bougie precedente vient de fermer
            self._ferme(self.clot)
            self.bloc = bloc
        self.clot = c

    def _ferme(self, c):
        if self.prec is not None:
            d = c - self.prec
            gg, pp = (d if d > 0 else 0.0), (-d if d < 0 else 0.0)
            self.n += 1
            if self.n <= 14:
                self.g.append(gg); self.p.append(pp)
                if self.n == 14:
                    self.mg, self.mp = sum(self.g) / 14.0, sum(self.p) / 14.0
            else:
                self.mg = (self.mg * 13.0 + gg) / 14.0
                self.mp = (self.mp * 13.0 + pp) / 14.0
            if self.n >= 14:
                self.valeur = 100.0 if self.mp == 0 else 100.0 - 100.0 / (1.0 + self.mg / self.mp)
        self.prec = c

    def sens(self):
        if self.valeur is None:
            return 0
        return 1 if self.valeur > 70.0 else (-1 if self.valeur < 30.0 else 0)


def lot_cran(cfg, k):
    if cfg['lots_fixes']:
        L = cfg['lots_fixes']
        v = L[min(k, len(L) - 1)]
    else:
        v = (cfg['lot_base'] + cfg['lot_inc'] * k) * cfg['mult'] ** k
    v = math.floor(v / 0.01 + 1e-7) * 0.01
    return max(0.01, round(v, 2))


def simule(m1, cfg_in, journal=False):
    cfg = dict(DEFAUT)
    cfg.update(cfg_in or {})
    canal = Canal(cfg['periode'], cfg['dev'])
    gard = Canal(cfg['gardien'], cfg['dev']) if cfg['gardien'] else None
    rsi = RsiH4() if cfg['rsi_h4'] else None
    vol_plein = sum(lot_cran(cfg, k) for k in range(cfg['max_sens']))

    pos = [[], []]                  # 0 = achats, 1 = ventes ; [lot, prix, sl, swap]
    dernier = [0.0, 0.0]
    partiel = [False, False]
    reprise = 0
    solde = cfg['depot']
    pic = solde
    dd_max = 0.0
    tr = []                         # true ranges des bougies fermees
    # mesure du 14 decembre : ce que rapporte chaque cran, et chaque panier
    cran_n = [0] * 64            # positions ouvertes a ce cran
    cran_pnl = [0.0] * 64        # gain/perte realise par ce cran ($)
    pan_pnl = [0.0, 0.0]         # gain/perte du panier en cours, par sens
    pan_max = [0, 0]             # cran le plus haut du panier en cours
    paniers = []                 # (cran max, gain $) de chaque panier termine

    def note(s, cran, pnl):
        cran_pnl[cran] += pnl
        pan_pnl[s] += pnl

    stats = {'entrees': 0, 'stops_panier': 0, 'pertes_panier': 0.0, 'cran_max': 0, 'pleines': 0,
             'paniers': 0, 'refus_rsi': 0, 'refus_gardien': 0, 'vide': False}
    jour_prec = None
    prec_c = None
    seau_cour = None
    der_c = None
    tf_h = tf_l = 0.0
    entrees_bougie = 0
    ouvert_depuis = [0, 0]           # heure de la 1re position de chaque sens

    def net_sens(s, bid, ask):
        if s == 0:
            return sum(p[0] * (bid - p[1]) + p[3] for p in pos[0])
        return sum(p[0] * (p[1] - ask) + p[3] for p in pos[1])

    def fermer(s, idx_list, bid, ask):
        nonlocal solde
        for i in sorted(idx_list, reverse=True):
            p = pos[s].pop(i)
            g = p[0] * ((bid - p[1]) if s == 0 else (p[1] - ask)) + p[3]
            solde += g
            note(s, p[4], g)

    def fermer_fraction(s, pct, bid, ask):
        nonlocal solde
        vol = sum(p[0] for p in pos[s])
        cible = vol * pct / 100.0
        faits = 0.0
        i = len(pos[s]) - 1                       # les plus recentes d'abord, comme l'EA
        while i >= 0 and faits < cible - 0.005:
            p = pos[s][i]
            reste = cible - faits
            if p[0] <= reste + 0.005:
                fermer(s, [i], bid, ask)
                faits += p[0]
            else:
                part = math.floor(reste / 0.01 + 1e-7) * 0.01
                if 0.01 <= part < p[0]:
                    frac = part / p[0]
                    g = part * ((bid - p[1]) if s == 0 else (p[1] - ask)) + p[3] * frac
                    solde += g
                    note(s, p[4], g)
                    p[3] *= (1 - frac)
                    p[0] = round(p[0] - part, 2)
                    faits += part
                break
            i -= 1

    def tout_fermer(bid, ask):
        for s in (0, 1):
            fermer(s, list(range(len(pos[s]))), bid, ask)
        partiel[0] = partiel[1] = False
        dernier[0] = dernier[1] = 0.0

    for (t, o, h, l, c) in m1:
        # frais de nuit : a chaque changement de jour serveur, sur les achats ouverts
        jour = t // 86400
        if jour_prec is not None and jour != jour_prec:
            for p in pos[0]:
                p[3] -= SWAP_ACHAT * p[0]
        jour_prec = jour
        if rsi is not None:
            rsi.prix(t, o)
        # nouvelle bougie du canal (TF cfg['tf']) : la precedente ferme
        seau = t // (60 * cfg['tf'])
        if seau != seau_cour:
            if seau_cour is not None:
                if prec_c is not None:
                    tr.append(max(tf_h - tf_l, abs(tf_h - prec_c), abs(tf_l - prec_c)))
                    if len(tr) > 64:
                        del tr[:32]
                prec_c = der_c
                canal.ferme(der_c)
                if gard is not None:
                    gard.ferme(der_c)
            seau_cour = seau
            tf_h = tf_l = o
            entrees_bougie = 0
        chemin = (o, l, h, c) if c >= o else (o, h, l, c)
        heure_ok = (cfg['heures'] is None or (t // 3600) % 24 in cfg['heures']) and \
                   not (cfg['sans_weekend'] and ((t // 86400) + 3) % 7 >= 5)
        for pi, bid in enumerate(chemin):
            ask = bid + SPREAD
            tf_h, tf_l = max(tf_h, bid), min(tf_l, bid)
            bh, bl = tf_h, tf_l
            for s0 in (0, 1):
                if pan_max[s0] and not pos[s0]:
                    paniers.append((pan_max[s0], pan_pnl[s0]))
                    pan_max[s0] = 0
                    pan_pnl[s0] = 0.0
            # 1. stops du courtier (break-even)
            for s in (0, 1):
                touches = [i for i, p in enumerate(pos[s]) if p[2] is not None and
                           ((s == 0 and bid <= p[2]) or (s == 1 and ask >= p[2]))]
                if touches:
                    for i in sorted(touches, reverse=True):
                        p = pos[s].pop(i)
                        g = p[0] * ((p[2] - p[1]) if s == 0 else (p[1] - p[2])) + p[3]
                        solde += g
                        note(s, p[4], g)
            if not canal.pret() or len(tr) < cfg['atr_len'] - 1:
                continue
            # 2. canal et ATR (bougie en cours incluse)
            bas, med, haut, sd = canal.lignes(bid)
            if sd <= 0:
                continue
            tr_cour = max(bh - bl, abs(bh - prec_c), abs(bl - prec_c))
            atr = (sum(tr[-(cfg['atr_len'] - 1):]) + tr_cour) / cfg['atr_len']
            if atr <= 0:
                continue
            tol = cfg['tol_atr'] * atr
            nA, nV = len(pos[0]), len(pos[1])
            netA, netV = net_sens(0, bid, ask), net_sens(1, bid, ask)
            equite = solde + netA + netV
            if equite > pic:
                pic = equite
            if pic > 0:
                dd_max = max(dd_max, (pic - equite) / pic)
            if equite <= 0:
                stats['vide'] = True
                tout_fermer(bid, ask)
                break
            # 3. SL panier
            if cfg['stop_usd'] > 0 and nA + nV > 0:
                seuil = cfg['stop_usd']
                if cfg['stop_prop'] and vol_plein > 0:
                    v = sum(p[0] for p in pos[0]) + sum(p[0] for p in pos[1])
                    seuil = cfg['stop_usd'] * min(1.0, v / vol_plein)
                if netA + netV <= -seuil:
                    stats['stops_panier'] += 1
                    stats['pertes_panier'] += netA + netV
                    tout_fermer(bid, ask)
                    if cfg['pause_h'] > 0:
                        reprise = t + int(cfg["pause_h"] * 3600)
                    continue
            # 4. sorties
            for s in (0, 1):
                if not pos[s]:
                    continue
                if cfg['duree_max_h'] > 0 and t - ouvert_depuis[s] >= cfg['duree_max_h'] * 3600:
                    fermer_fraction(s, 100.0, bid, ask)
                    stats['sorties_temps'] = stats.get('sorties_temps', 0) + 1
                    continue
                achat = (s == 0)
                mediane = (bid >= med) if achat else (ask <= med)
                oppose = (bid >= haut - tol) if achat else (ask <= bas + tol)
                if cfg['sortie'] == 'bordure':
                    if oppose:
                        fermer_fraction(s, 100.0, bid, ask); stats['paniers'] += 1
                elif cfg['sortie'] == 'mediane_100':
                    if mediane:
                        fermer_fraction(s, 100.0, bid, ask); stats['paniers'] += 1
                else:
                    if not partiel[s] and mediane:
                        fermer_fraction(s, cfg['part_med'], bid, ask)
                        partiel[s] = True
                        stats['paniers'] += 1
                        if cfg['be_apres'] and pos[s]:
                            vol = sum(p[0] for p in pos[s])
                            moy = sum(p[0] * p[1] for p in pos[s]) / vol
                            be = moy + cfg['be_marge_atr'] * atr if achat else moy - cfg['be_marge_atr'] * atr
                            valide = (be < bid) if achat else (be > ask)     # sinon le courtier refuse
                            if valide:
                                for p in pos[s]:
                                    if p[2] is None or (achat and be > p[2]) or (not achat and be < p[2]):
                                        p[2] = be
                    elif partiel[s] and oppose:
                        fermer_fraction(s, 100.0, bid, ask)
            # 5. entrees
            if reprise and t < reprise:
                continue
            if entrees_bougie >= max(1, cfg['entrees_bougie']) or not heure_ok:
                continue
            hors = False
            if gard is not None and gard.pret():
                gb, gm, gh, gsd = gard.lignes(bid)
                lim = (gh - gm) * cfg['gardien_pct'] / 100.0
                hors = gsd > 0 and (bid > gm + lim or ask < gm - lim)
            rs = rsi.sens() if rsi is not None else 0
            nA, nV = len(pos[0]), len(pos[1])
            for s, touche in ((1, bid >= haut - tol), (0, ask <= bas + tol)):
                n = nV if s == 1 else nA
                if not touche or n >= cfg['max_sens']:
                    continue
                if (cfg['sens_permis'] == 'achat' and s == 1) or (cfg['sens_permis'] == 'vente' and s == 0):
                    continue
                px = bid if s == 1 else ask
                ok = dernier[s] == 0.0 or ((px - dernier[s]) if s == 1 else (dernier[s] - px)) >= cfg['ecart_atr'] * atr
                if not ok:
                    continue
                if hors:
                    stats['refus_gardien'] += 1
                    continue
                if (s == 1 and rs > 0) or (s == 0 and rs < 0):
                    stats['refus_rsi'] += 1
                    continue
                if n == 0:
                    ouvert_depuis[s] = t
                pos[s].append([lot_cran(cfg, n), px, None, 0.0, n])
                cran_n[n] += 1
                pan_max[s] = max(pan_max[s], n + 1)
                dernier[s] = px
                partiel[s] = False
                entrees_bougie += 1
                stats['entrees'] += 1
                stats['cran_max'] = max(stats['cran_max'], n + 1)
                if n + 1 == cfg['max_sens']:
                    stats['pleines'] += 1
        if stats['vide']:
            break
        der_c = c
        if rsi is not None:
            rsi.prix(t, c)

    # fin : on solde au dernier prix
    if m1 and not stats['vide']:
        bid = m1[-1][4]
        tout_fermer(bid, bid + SPREAD)
    for s0 in (0, 1):
        if pan_max[s0]:
            paniers.append((pan_max[s0], pan_pnl[s0]))
    stats['crans'] = [(k + 1, cran_n[k], round(cran_pnl[k], 2)) for k in range(64) if cran_n[k]]
    stats['paniers_detail'] = paniers
    stats.update({'net': solde - cfg['depot'], 'dd_pct': 100.0 * dd_max, 'solde': solde})
    return stats


def jour(s):
    return int(datetime.strptime(s, '%Y-%m-%d').replace(tzinfo=timezone.utc).timestamp())


def main():
    ap = argparse.ArgumentParser(description='Simulateur de CANAL_SCALP_GRID_V2')
    ap.add_argument('--m1', required=True)
    ap.add_argument('--du'); ap.add_argument('--au')
    ap.add_argument('--cfg', default='{}', help='reglages en JSON, ex. {"ecart_atr": 1.0}')
    a = ap.parse_args()
    m1 = charge_m1(a.m1, jour(a.du) if a.du else None, jour(a.au) if a.au else None)
    r = simule(m1, json.loads(a.cfg))
    print(json.dumps(r, indent=1))


if __name__ == '__main__':
    sys.exit(main())
