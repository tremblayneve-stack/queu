# Pre-enregistrement : la navette de zone en zone

Ecrit le 2026-12-15 a 21h01, AVANT de lancer les 14 passes.

## Ce qui est mesure

Sept cellules, deux fenetres de quatre mois (2026.04-08 et 2026.08-12),
NAS100.s en M5, depot 10 000 $, ticks reels, binaire Demo3 182 208 octets
compile a 21:01:23.

| cellule | ce qu elle change |
|---|---|
| n0_temoin | rien : ce qui tourne sur le 399 aujourd hui |
| n1_fvg | cible = le FVG suivant |
| n2_poche | cible = la poche de liquidite suivante |
| n3_deux | cible = la zone suivante, FVG ou poche |
| n4_poche2 | cible = la DEUXIEME poche |
| n5_deux_retour | n3 + fermer et inverser sur zone opposee |
| n6_retour_seul | retournement seul, cible en R comme avant |

## La regle, posee d avance

Une cellule n est retenue que si elle remplit **les quatre** conditions :

1. mieux que `n0_temoin` sur **chacune** des deux fenetres separement,
   jamais en moyenne ;
2. mieux que ses **voisines** de la grille, sur chacune des fenetres ;
3. le **meme classement** des sept cellules sur les deux fenetres ;
4. le gagnant ne doit pas etre au **bord** de la grille.

## Ma prediction

Le FVGLE a deja ete refute (section de registre consacree, 10e idee
tombee). Je m attends donc a ce que **aucune cellule ne passe la regle**.

Sur les deux mecanismes separement :

- **la navette** : la cible est une zone, donc une distance variable. Elle
  remplace un TP a 1 R et 2 R par un TP qui peut etre a 0,5 R ou a 5 R
  selon ou tombe la zone. Je m attends a plus de petits gains et a un
  profit factor en hausse avec un net en baisse, parce que le stop, lui,
  ne bouge pas : le rapport gain/perte se degrade.
- **le retournement** : il fait payer deux peages au lieu d un, contre
  l espoir de ne pas tenir une position a contresens. Vu que le spread du
  NAS mange deja une part connue du bord (sections sur le peage), je m
  attends a ce qu il soit **negatif**, et d autant plus que la marge de
  10 points est basse.

Si une cellule interieure sort franchement gagnante sur les deux fenetres,
ma comprehension est fausse et je le dirai.

## Ce qui ne sera pas mesure

Le nombre de retournements n apparait pas dans le rapport HTML. Pour savoir
combien de fois le mecanisme s est declenche, il faudra lire le journal du
testeur, pas le rapport.
