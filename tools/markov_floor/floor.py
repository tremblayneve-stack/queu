"""
Plancher de reglement : limiter la perte dans le pire des cas d'un marche binaire.

Un marche "BTC Up / Down" a deux jetons : Up paie 1 $ si le prix final >= reference,
Down paie 1 $ sinon. Pour un livre de positions :
    resultat si Up   = qte_Up   - cout_total
    resultat si Down = qte_Down - cout_total
    L_now = max(0, -min(resultat si Up, resultat si Down))   perte dans le pire des cas

Acheter H jetons du cote perdant au cout c (frais compris) ajoute H de gain et c*H de
cout dans ce scenario : la perte tombe de H * (1 - c). D'ou la formule de la strategie :
    H = max(0, ceil((L_now - L_max) / (1 - c_opp)))

Exemple : 100 Up pour 64 $ ; Down a 0,50 $ frais compris ; plafond 44 $ ->
H = ceil(20 / 0,5) = 40 ; si Up : 100 - 84 = +16 ; si Down : 40 - 84 = -44.

La formule suppose que H jetons s'executent au meme prix. hedge_from_book() remonte
le carnet niveau par niveau (prix qui montent) et recalcule exactement la perte a
chaque niveau : la quantite et le cout sont ceux reellement disponibles.
"""

import math
from dataclasses import dataclass, field


@dataclass
class Book:
    up_qty: float = 0.0
    up_cost: float = 0.0          # frais compris
    down_qty: float = 0.0
    down_cost: float = 0.0
    fills: list = field(default_factory=list)

    @property
    def cost(self):
        return self.up_cost + self.down_cost

    def pnl_if(self, up_wins):
        return (self.up_qty if up_wins else self.down_qty) - self.cost

    def worst_loss(self):
        return max(0.0, -min(self.pnl_if(True), self.pnl_if(False)))

    def worst_side(self):
        """Le cote a acheter pour couvrir : celui dont la victoire fait le pire resultat."""
        return "up" if self.pnl_if(True) < self.pnl_if(False) else "down"

    def add(self, side, qty, cost, tag=""):
        if side == "up":
            self.up_qty += qty
            self.up_cost += cost
        else:
            self.down_qty += qty
            self.down_cost += cost
        self.fills.append((side, qty, cost, tag))


def hedge_qty(l_now, l_max, c_opp):
    """Formule de la strategie. None si la couverture ne peut pas reduire la perte (c_opp >= 1)."""
    if l_now <= l_max:
        return 0
    if c_opp >= 1.0:
        return None
    return int(math.ceil((l_now - l_max) / (1.0 - c_opp) - 1e-9))


def hedge_from_book(book, l_max, levels, fee_fn, min_margin=0.02):
    """
    Quantite a acheter du cote perdant, niveau par niveau.
    levels : [(prix, taille)] du cote a acheter, prix croissants.
    fee_fn(prix) -> frais par jeton.
    Retourne (qte, cout, perte atteinte). S'arrete si un niveau ne rapporte plus assez
    (1 - cout unitaire < min_margin) ou si le carnet est epuise.
    """
    side = book.worst_side()
    l_now = book.worst_loss()
    if l_now <= l_max:
        return 0, 0.0, l_now
    qty, cost = 0, 0.0
    up_q, dn_q, tot = book.up_qty, book.down_qty, book.cost
    other_cap = max(l_max, max(0.0, -((dn_q if side == "up" else up_q) - tot)))
    for price, size in sorted(levels):
        c = price + fee_fn(price)
        if 1.0 - c < min_margin:
            break
        q_bad, q_good = (up_q, dn_q) if side == "up" else (dn_q, up_q)
        # perte dans le scenario couvert apres h jetons : (tot - q_bad) - h * (1 - c)
        need = int(math.ceil(((tot - q_bad) - l_max) / (1.0 - c) - 1e-9))
        # sans faire passer l'AUTRE scenario au-dela de son plafond : (tot + h*c) - q_good <= other_cap
        room = int(math.floor((other_cap - (tot - q_good)) / c + 1e-9)) if c > 0 else need
        h = max(0, min(int(size), need, room))
        if h <= 0:
            break
        qty += h
        cost += h * c
        tot += h * c
        if side == "up":
            up_q += h
        else:
            dn_q += h
        if max(0.0, -min(up_q - tot, dn_q - tot)) <= l_max + 1e-9:
            break
    return qty, cost, max(0.0, -min(up_q - tot, dn_q - tot))
