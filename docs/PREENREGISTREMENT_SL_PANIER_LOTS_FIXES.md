# Le SL panier sur TES lots fixes : pre-enregistrement de la confirmation

Ecrit le 2026-12-21, AVANT de lancer la moindre passe de confirmation.

## Ce que le criblage a rendu

Batterie `rpress`, depot 10 000 $, ton echelle non martingale
(0.05 / 0.15 / 0.25 / 0.35 / 0.45 / 0.55), 100 % ticks reels,
trois fenetres de criblage.

Entre `r0_large` et `r1_fixe300` **une seule cle differe** (diff verifie) :

    InpStopPanierUSD = 3000.0   contre   300.0

Rien d autre. Meme grille, meme sortie, meme SL au quart de canal.

    cellule      fenetre     bougies   net $    retirable
    r1_fixe300   f20250101    11 266   -9 935      +1 873
    r1_fixe300   f20250901     8 282   -9 918        +531
    r1_fixe300   f20260501    35 211   -6 700        +643
    r0_large     f20250101    33 823     -307      +2 914
    r0_large     f20250901    33 571   +6 400      +6 400
    r0_large     f20260501    35 211   +2 632      +6 658

Une fenetre de 4 mois en M5 fait environ 33 500 a 35 200 bougies.
`r1_fixe300` s arrete a 11 266 et 8 282 : le compte meurt au tiers
et au quart du chemin. `r0_large` va au bout des TROIS.

**Le reglage en service sur le 399 est InpStopPanierUSD = 300.0**,
c est a dire la cellule qui ruine deux fois sur trois au criblage.

## L hypothese

Un coupe-panier serre ne protege pas : il coupe le panier AVANT que la
grille ait eu le temps de revenir a la moyenne, et chaque coupe force
une re-entree. D ou 2 469 trades contre 553 : quatre fois plus de
passages de spread pour le meme marche.

## Ce qui serait une confirmation

Sur les trois fenetres **aveugles** (2025.05-09, 2026.01-05, 2026.09-12),
que je n ai jamais regardees pour ce reglage :

1. `sp3000` tient les trois fenetres entieres (bougies >= 30 000).
2. Son gain retirable depasse celui de `sp300` sur les trois.
3. La reponse est **monotone** en passant par 1 000 et 2 000 :
   le gain retirable ne doit pas sauter. Un pic isole a 3 000 $
   serait la signature d un surajustement, pas d un effet.

## Ce qui serait un refus

- Une seule fenetre aveugle ou `sp3000` ruine avant 30 000 bougies.
- Ou un gain retirable qui s effondre sous celui de `sp300`.
- Ou une reponse non monotone : 1 000 ou 2 000 pires que 300 ET que 3 000.

Je consigne le verdict quel qu il soit, y compris s il contredit
ce que le criblage vient de montrer.
