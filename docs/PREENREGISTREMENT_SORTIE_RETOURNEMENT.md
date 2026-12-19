# Pre-enregistrement : la sortie sur retournement du canal

Ecrit le 2026-12-14 a 14h05, AVANT de lancer les passes et AVANT de regarder
le moindre resultat.

## Ce que le proprietaire a demande, dans ses mots

« quand le canal est baissier, que le prix touche le haut (donc on entre short
peux importe combien de possition sont ouverte) si le canal change haussier
avant que 80% sois fermer je veux un rapide exit qui ferme tout les possition
diretement quand le total du panier est en profit et que un sl panier plus
serrer ce posent en cas quon ne voit pas les possition passer en profit. et
inversement identique quand le canal est haussier »

Puis, dans le meme echange :

« peux etre meme une version qui attend le quick exit ou sl rapprocher pour
ouvrir des possition inverse pour suivre la tendance forte impulsive »

Et le cadre : « je veux une version encore avec les nouveau lots non
martingale que jai mis hier ».

## Les cinq cellules

Toutes portent SON echelle de lots : 0.05, 0.15, 0.25, 0.35, 0.45, 0.55, soit
1,80 BTC grille pleine -- onze fois moins que les 20,05 BTC de la martingale.

    t0_temoin    sortie sur retournement ETEINTE          <- la reference
    r1_profit0   allumee, ferme des que le net >= 0
    r2_stop150   + SL de retournement a 150 $ (83 $ de course)
    r3_stop300   + SL de retournement a 300 $ (167 $ de course)
    r4_suivre    r2 + ouvre dans le NOUVEAU sens apres la sortie

Deux fenetres de quatre mois : 2026.04.01 et 2026.08.01. Depot 10 000 $,
100 % ticks reels. Un seul banc, un seul binaire (Demo3, 131 008 o, compile
le 14 decembre a 14:03:31, 0 erreur 0 avertissement).

## La regle, ecrite AVANT de regarder

Une cellule ne sera retenue que si elle fait **mieux que t0_temoin sur la tenue
ET sur le sommet, sur CHACUNE des deux fenetres separement** -- jamais en
moyenne. Et le **classement entre cellules doit etre le meme** sur les deux
fenetres et sur les deux criteres.

### Le cas particulier qu il faut prevoir maintenant

A 1,80 BTC sur un depot de 10 000 $, la grille pourrait traverser les quatre
mois en entier. Si **toutes** les cellules atteignent 100 % de leur fenetre,
la tenue ne discrimine plus rien (elle est bornee par le bas, piege de la
section 83) : le verdict se jouera alors sur le **net** et le **sommet** seuls,
et je le dirai explicitement au lieu de faire passer une tenue censuree pour
une victoire.

## Ce que ce test ne pourra PAS etablir, quoi qu il sorte

- Le seuil de profit est fige a 0 $ et la zone morte a 0 degre. Si l un des
  deux changeait, le classement pourrait changer aussi : non teste.
- Deux valeurs de stop de retournement seulement (150 et 300 $). Si l une des
  deux gagne, ce sera un optimum de BORD, donc non concluant (section 27).
- L entree de suivi de `r4` ne passe par AUCUN garde d entree : ni touche de
  bordure, ni ecartement minimal, ni plafond de renforts. Elle refuse seulement
  de s ouvrir par-dessus un panier existant du nouveau sens. Si `r4` gagne, il
  faudra mesurer ce risque separement avant d en faire quoi que ce soit.
- Memes fenetres que les sections 71 a 86 : partiellement brulees, dans 2026,
  pas hors echantillon.
- Quatre valeurs de reglage sur cinq cellules : avec si peu de points, une
  cellule gagnante peut gagner par hasard.

## Ce que j attends, pour que la prediction soit verifiable

Je m attends a ce que la sortie sur retournement **reduise la tenue** (elle
ferme des paniers que le retour a la moyenne aurait soldes plus tard) et
**augmente le net**, parce qu elle sort en profit au lieu d attendre. Si c est
l inverse qui sort, ma comprehension du mecanisme est fausse et je le dirai.
