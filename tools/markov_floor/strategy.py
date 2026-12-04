"""
Moteur de decision Quant Markov Floor, commun au backtest et au mode papier.

A chaque pas d'une fenetre (ex. toutes les 15 s d'un marche "BTC Up/Down 5 min") :

1. ENTREE : juste valeur Up = p_Up (modele de Markov), Down = 1 - p_Up.
   Avantage d'un cote = juste valeur - prix d'achat - frais.
   Si l'avantage depasse min_edge : ordre LIMITE au prix p - min_edge - frais
   (on ne paie jamais plus cher), execute contre les niveaux du carnet a ce prix
   ou moins. Taille : fraction de Kelly, plafonnee par fenetre et par la profondeur.

2. PLANCHER : pour les positions ouvertes, avantage du cote detenu =
   p(cote) - cout moyen. Quand il diminue, le plafond de perte se resserre :
       L_max = L_ref * clamp(avantage_actuel / avantage_de_reference, 0, 1)
   (L_ref, avantage_de_reference : pris a la derniere entree). Le plafond ne
   remonte jamais. Si la perte dans le pire des cas depasse L_max, achat du cote
   oppose : H = ceil((L_now - L_max) / (1 - c_opp)), carnet remonte niveau par niveau.

3. REGLEMENT : jeton gagnant paye 1 $.

Les frais sont un parametre : frais par jeton = fee_k * p * (1 - p) (forme usuelle des
marches binaires, maximale a p = 0,5). VERIFIER la grille reelle de Polymarket.
"""

import math
from dataclasses import dataclass, field

from .floor import Book, hedge_from_book


@dataclass
class Params:
    window_sec: int = 300
    step_sec: int = 15
    min_edge: float = 0.03            # avantage minimum par jeton, frais deduits
    fee_k: float = 0.05               # taux officiel, LU dans feeSchedule.rate du marche
    fee_exponent: float = 1.0         # feeSchedule.exponent ; valait 1 sur tous les marches vus
    kelly_frac: float = 0.25          # fraction de Kelly
    max_window_frac: float = 0.02     # cout maximum engage par fenetre (fraction de la bankroll)
    min_steps_left: int = 2           # pas d'entree a moins de N pas de la fin
    price_min: float = 0.05           # jamais acheter sous / au-dessus de ces prix
    price_max: float = 0.95
    floor_on: bool = True             # plancher de reglement actif
    floor_min_margin: float = 0.03    # ne couvre pas si 1 - cout unitaire < X
    vol_halflife_steps: int = 240     # volatilite : demi-vie (pas)
    alpha: float = 20.0               # poids de l'a priori gaussien (transitions fictives)
    decay: float = 0.9995             # oubli des transitions, par fenetre
    use_markov: bool = True           # False = modele gaussien de reference
    compound: bool = False            # False = taille calculee sur la bankroll de DEPART (evaluation honnete)


def fee(p, k, exponent=1.0):
    """Frais taker par jeton : rate * (p * (1 - p)) ** exponent.

    VERIFIE le 2026-12-03 sur un vrai marche (slug btc-updown-5m-1796335200) :
    le champ `feeSchedule` rend {'exponent': 1, 'rate': 0.05, 'takerOnly': True,
    'rebateRate': 0.2} et `feeType` vaut `crypto_btc_5m_15m_fees`. La FORME que
    ce code utilisait etait donc juste ; seul le TAUX etait faux (0,07 au lieu
    de 0,05), soit 40 % de frais en trop -- une erreur pessimiste.

    La documentation officielle demande de LIRE le bareme dans le marche plutot
    que de le coder en dur : `live.parse_market` rend desormais `fee_rate` et
    `fee_exponent`, et `markov_floor_run.py` s en sert quand ils sont presents.

    `takerOnly` vaut True : un ordre limite qui REPOSE dans le carnet ne paye
    rien. On facture quand meme le tarif taker, parce qu un ordre qui repose
    n est pas garanti d etre execute : c est l hypothese prudente.
    """
    v = p * (1.0 - p)
    return k * (v if exponent == 1.0 else v ** exponent)


@dataclass
class WindowState:
    book: Book = field(default_factory=Book)
    l_ref: float = 0.0
    adv_ref: float = 0.0
    l_max: float = math.inf
    log: list = field(default_factory=list)


def fill_limit(levels, limit, max_qty, k):
    """Execute contre les niveaux [(prix, taille)] jusqu'au prix limite. -> (qte, cout frais compris)."""
    qty, cost = 0, 0.0
    for price, size in sorted(levels):
        if price > limit + 1e-12 or qty >= max_qty:
            break
        h = int(min(size, max_qty - qty))
        if h <= 0:
            break
        qty += h
        cost += h * (price + fee(price, k))
    return qty, cost


class Trader:
    def __init__(self, params, bankroll=1000.0):
        self.p = params
        self.bankroll = bankroll
        self.base = bankroll
        self.w = WindowState()

    def new_window(self):
        self.w = WindowState()

    def _side_view(self, side, p_up):
        b = self.w.book
        qty = b.up_qty if side == "up" else b.down_qty
        cost = b.up_cost if side == "up" else b.down_cost
        p_side = p_up if side == "up" else 1.0 - p_up
        return qty, cost, p_side

    def held_advantage(self, p_up):
        """Avantage par jeton du cote principal detenu (le plus gros), frais deja payes."""
        b = self.w.book
        if b.up_qty == 0 and b.down_qty == 0:
            return None, 0.0
        side = "up" if b.up_qty >= b.down_qty else "down"
        qty, cost, p_side = self._side_view(side, p_up)
        return side, p_side - cost / qty

    def step(self, t, n_left, p_up, asks):
        """
        t : instant (pour le journal) ; n_left : pas restants ; p_up : probabilite du modele ;
        asks : {"up": [(prix, taille)...], "down": [...]} niveaux a l'achat.
        Retourne la liste des actions de ce pas.
        """
        p, w = self.p, self.w
        actions = []
        # ------------------------------------------------------------ 1. entree
        if n_left >= p.min_steps_left:
            size_base = self.bankroll if p.compound else self.base
            budget = size_base * p.max_window_frac - w.book.cost
            best = None
            for side in ("up", "down"):
                levels = asks.get(side) or []
                if not levels:
                    continue
                a = min(pr for pr, _ in levels)
                q = p_up if side == "up" else 1.0 - p_up
                edge = q - a - fee(a, p.fee_k, p.fee_exponent)
                if p.price_min <= a <= p.price_max and edge >= p.min_edge and (best is None or edge > best[1]):
                    best = (side, edge, a, q)
            if best and budget > 1.0:
                side, edge, a, q = best
                a_eff = a + fee(a, p.fee_k, p.fee_exponent)
                kelly = max(0.0, (q - a_eff) / (1.0 - a_eff))
                stake = min(budget, size_base * p.kelly_frac * kelly)
                limit = q - p.min_edge - fee(q - p.min_edge, p.fee_k, p.fee_exponent)
                qty, cost = fill_limit(asks[side], limit, int(stake / a_eff), p.fee_k)
                if qty > 0:
                    w.book.add(side, qty, cost, "entree")
                    _, adv = self.held_advantage(p_up)
                    w.l_ref = w.book.worst_loss()
                    w.adv_ref = max(adv, 1e-9)
                    w.l_max = w.l_ref
                    actions.append(dict(t=t, type="ENTREE", side=side, qty=qty, cost=cost, edge=edge, p=q))
        # ------------------------------------------------------------ 2. plancher
        if p.floor_on and (w.book.up_qty or w.book.down_qty):
            side, adv = self.held_advantage(p_up)
            ratio = max(0.0, min(1.0, adv / w.adv_ref)) if w.adv_ref > 0 else 0.0
            new_max = w.l_ref * ratio
            if new_max < w.l_max:
                w.l_max = new_max
            l_now = w.book.worst_loss()
            if l_now > w.l_max + 1e-9:
                hside = w.book.worst_side()
                levels = asks.get(hside) or []
                qty, cost, after = hedge_from_book(w.book, w.l_max, levels, lambda x: fee(x, p.fee_k, p.fee_exponent),
                                                   p.floor_min_margin)
                if qty > 0:
                    w.book.add(hside, qty, cost, "couverture")
                    actions.append(dict(t=t, type="COUVERTURE", side=hside, qty=qty, cost=cost, l_before=l_now,
                                        l_after=after, l_max=w.l_max, adv=adv))
        w.log += actions
        return actions

    def settle(self, up_wins):
        pnl = self.w.book.pnl_if(up_wins)
        self.bankroll += pnl
        return pnl
