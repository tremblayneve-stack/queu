#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE SOMMET DU SOLDE, ET POURQUOI MA PREMIERE FORMULE ETAIT FAUSSE.

Le critere du proprietaire est le GAIN RETIRABLE : le sommet du SOLDE moins
le depot. « meme si ces pas viable pour le long terme si je peux faire un
profit considerable avant l appel de marge du compte ces correct ».

MT5 n imprime pas le sommet du solde. Il imprime :
    Balance Drawdown Maximal: D $ (P %)
et pendant deux semaines j en ai tire  sommet = D / (P/100).

C EST LE PIC DU PLUS GRAND REPLI, PAS LE SOMMET DU SOLDE.

Les deux coincident quand le compte finit ruine : le solde final est alors
proche de zero, donc le plus grand repli part forcement du sommet. C est le
cas de toutes les cellules des sections 95 et 97, qui tiennent.

Des que la cellule finit EN PROFIT, la formule s effondre. Mesure du
19 decembre sur f20250101_dwt :
    net final                +9 387.79
    repli maximal             2 410.33 (24.10 %)
    pic du repli = 2410.33 / 0.2410 = 10 001  ->  gain  +1
    solde final  = 10 000 + 9 387.79          ->  gain  +9 388
Un facteur neuf mille, et dans le mauvais sens : la formule ECRASE les
cellules gagnantes, c est-a-dire exactement celles qu on cherche.

Le sommet du solde est au moins le solde final, et au moins le pic du plus
grand repli. On prend le plus grand des deux. C est une BORNE BASSE : le
vrai sommet peut etre plus haut si un repli plus petit a suivi un pic plus
haut. MT5 ne donne pas de quoi trancher ; on marque donc la valeur d un
« + » quand on l imprime.
"""


def sommet_solde(depot, net, ddd, ddp):
    """Borne basse du sommet du SOLDE. depot et net en $, ddd/ddp lus dans
    « Balance Drawdown Maximal: ddd $ (ddp %) ». Rend None si illisible."""
    bornes = []
    if net is not None:
        bornes.append(depot + net)
    if ddd and ddp:
        bornes.append(ddd / (ddp / 100.0))
    return max(bornes) if bornes else None


def gain_retirable(depot, net, ddd, ddp):
    """Borne basse du gain retirable : sommet du solde - depot."""
    s = sommet_solde(depot, net, ddd, ddp)
    return (s - depot) if s is not None else None


def reste(depot, net):
    """Ce qui reste sur le compte a la fin, en $ et en % du depot.

    19 decembre 2026 : mon critere de ruine (« Balance Drawdown Maximal >=
    100 % ») etait faux. Ce repli est rapporte au SOMMET du solde, et il ne
    peut pas atteindre 100 % tant qu il reste un centime : des cellules
    annoncees « survit » finissaient a 13, 18 ou 70 $ sur 10 000. Le seul
    critere honnete est ce qui reste."""
    r = depot + (net or 0.0)
    return r, (100.0 * r / depot if depot else 0.0)


def verdict(depot, net):
    r, pct = reste(depot, net)
    if pct <= 2.0:   return 'MORT'        # il ne reste rien d exploitable
    if pct <= 25.0:  return 'exsangue'
    if pct < 100.0:  return 'entame'
    return 'intact'
