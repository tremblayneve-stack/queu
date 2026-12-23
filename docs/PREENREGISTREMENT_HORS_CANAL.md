# Pre-enregistrement : attendre la sortie du canal avant d entrer

Ecrit le 22 decembre 2026, AVANT la premiere passe aveugle.

## Son idee, dans ses mots

> « esseye encore de rejouer sur la meme semaine mais a la place de rentrer au
> contact d'un ligne externe du canal on attend une sortie pis X d'écart avec
> le canal avant de commencer a poser des ordres »

C est le reglage `InpEntreeHorsPct` : le prix doit s etre eloigne de X % de la
largeur du canal AU-DELA de la bordure avant qu un ordre parte.

## Ce que la grille de 486 a rendu

162 reglages x 3 fenetres de criblage, cinq axes croises, SL panier fige a
300 $ partout. Effet moyen de chaque axe, chacun moyenne sur 54 cellules :

| distance hors du canal | tenue moyenne | net moyen |
|------------------------|---------------|-----------|
| 0 % (entrer au contact) | **14 %**     | **-9 994 $** |
| 25 %                    | 87 %         | -6 802 $  |
| 50 %                    | **100 %**    | **-2 839 $** |

Les quatre autres axes sont plats ou ambigus : le SL panier vert ne change
rien (tenue 67 / 67 / 67), la part fermee a la mediane non plus (69 / 66 / 67),
l ecart entre renforts ameliore le net mais effondre le sommet (472 -> 188),
et 3 contre 6 renforts est un simple arbitrage.

**Le controle de monotonie, celui qui m a deja pris en defaut :** pour chacune
des 54 combinaisons des quatre autres axes, le net croit-il strictement avec
la distance ?

**54 sur 54. Zero contre-exemple. Zero cellule plate.**

C est la difference avec le piege du SL panier, ou la somme etait monotone
sans qu une seule ligne le soit. Ici l effet se voit dans chaque combinaison
prise separement : ce n est ni un artefact de moyenne, ni le meilleur de 162.

## Ce que ca ne dit PAS

Aucune des 162 cellules ne finit positive sur les trois fenetres. **Zero.**
L effet est reel et il va dans son sens, mais il fait passer de « ruine
presque certaine » a « perte de 2 839 $ ». Il perd moins, il ne gagne pas.

Et la grille s arrete a 50 %. On ne sait pas si l effet continue.

## Le test

Batterie `phors2`. Cinq cellules, **seule la distance bouge** ; les quatre
autres axes sont figes sur SES valeurs en service (ecart 0,5 / 6 renforts /
80 % a la mediane / pas de SL vert) et le SL panier est a 1 000 $ pour les
cinq.

- `x0` : 0 % -- **le temoin, ce qui tourne chez lui** (la cle est absente de son
  chart01, donc elle prend le defaut compile, qui est zero)
- `x25`, `x50`, `x75`, `x100`

Trois fenetres **aveugles** : 2025.05-09, 2026.01-05, 2026.09-12. L effet a ete
criblé sur 2025.01-05, 2025.09-2026.01 et 2026.05-09 -- aucune n est reprise.

## Les conditions, fixees maintenant

1. La monotonie tenue/net se reproduit de `x0` a `x50` sur les trois fenetres
   aveugles.
2. `x50` tient les trois fenetres la ou `x0` en ruine au moins une.
3. Le net de `x50` depasse celui de `x0` sur les trois.

Les trois doivent passer. **Aucune prediction** : trois fois de suite
(SL 3 000 $, gel du canal, TF/periode) un resultat de criblage n a rien
predit du tout.

## Et si ca passe

Ca ne rend pas le robot profitable pour autant -- rien dans les 486 ne gagne.
Ca identifierait seulement le premier reglage dont l effet est etabli, et
`x75` / `x100` diraient ou l effet s arrete.
