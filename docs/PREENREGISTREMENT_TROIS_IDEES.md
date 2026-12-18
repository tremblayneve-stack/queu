# Trois idees du proprietaire, mesurees ensemble

Ecrit le 18 decembre 2026 AVANT de lancer.

## Ce qu il a demande, et ce que j ai trouve dans le code

**1. Entrer apres une SORTIE du canal + X d ecart**, au lieu d entrer au contact.
N existait pas. Code : `InpEntreeHorsPct`, en % de la LARGEUR du canal au-dela de
la bordure. 0 = la mecanique actuelle.

**2. Une seule position avec son TP et son SL**, placee a peu pres la ou le
dernier renfort se poserait. N existait pas. Code : `InpTPpct` et `InpSLpct`, en %
de la largeur du canal. En POURCENTAGE et non en dollars -- un seuil en dollars
absolus ne veut plus rien dire des que la taille change, le piege qu il a lui-meme
trouve le 11 decembre. La position unique vient de `InpMaxParSens = 1`, et
`InpSortieAucune = true` coupe les sorties de canal pour que SEULS le TP et le SL
ferment, comme il l a demande.

**3. Fermer tout le panier des qu il passe en profit.** **Existait deja** :
`InpFermSiPositif`, ligne 2490, ferme 100 % du cote des que son net est positif,
sans attendre la mediane. J avais commence a coder un mode 3 en double, je l ai
retire. Le mode A (`InpModeSortie=1`) ne convient pas : il attend la mediane.

## LA MESURE QUI CORRIGE SA DEMANDE

Il a decrit la distance de la position unique de deux facons :
« a peu pres la meme distance hors du canal que le dernier renfort se serait
pose » et « environ la moitie de la distance du canal ».

**Ces deux descriptions ne coincident pas.** Mesure sur les 7 113 bougies M1 de
sa semaine, canal M1 x80 dev 2.0 :

    largeur mediane du canal     355,5 points  =  8,56 ATR
    demi-largeur                 177,8 points  =  4,28 ATR
    le 6e renfort (2,5 ATR au-dela de la bordure) = 29 % de la largeur
    « la moitie de la distance du canal »         = 50 % de la largeur

Soit un facteur 1,7 entre les deux. Je teste **les deux** -- 25 % et 50 % --
plutot que d en choisir une a sa place.

## Les cellules

    A. la grille intacte, entree retardee     hors = 0 / 10 / 25 / 50 %
    B. UNE position, TP et SL seuls           hors = 0 / 25 / 50 %
                                              TP   = 50 / 100 % de la largeur
                                              SL   = 50 / 100 %
    C. fermer des que le panier est vert      InpFermSiPositif = true

14 cellules. Deux semaines : la sienne (11-18 decembre) et celle du temoin
(11-18 novembre, choisie par regle mecanique ce matin). 28 passes, depot
10 000 $, ticks reels, ses lots fixes 0,05 + 0,10 inchanges.

## Mes predictions, chiffrees

1. **Retarder l entree reduit le nombre de trades d au moins 50 % a hors=50 %**
   (85 %). Mecanique : il faut une demi-largeur de canal en plus pour declencher.

2. **Retarder l entree AMELIORE le gain retirable sur au moins une des deux
   semaines** (70 %), parce que les entrees au contact les plus mauvaises sont
   celles ou le prix ne fait que frôler la bordure avant de repartir.

3. **Mais pas sur les deux** (60 %). C est ce qui est arrive a chaque facteur
   mesure ici depuis une semaine.

4. **La version a UNE position fait moins de trades d un facteur 5 au moins**
   (80 %) et **perd aussi** (75 %) : elle ne change pas le signe de l avantage,
   elle enleve seulement la moyenne a la baisse.

5. **Parmi les versions a une position, TP=50/SL=100 est la pire** (65 %) :
   viser moins que ce qu on risque demande un taux de reussite que ce canal n a
   jamais montre.

6. **Fermer des que le panier est vert fait PLUS de trades que le temoin** (80 %)
   et **ameliore la tenue** (70 %), mais **baisse le gain retirable** (60 %) :
   couper chaque panier a +1 $ empeche les gros paniers de se developper.

## La regle de decision, posee d avance

Une cellule n est retenue que si elle bat le temoin `a_h00` au gain retirable sur
LES DEUX semaines, et que ses voisines immediates vont dans le meme sens.

Sur une semaine la TENUE est aveugle (les 24 passes de ce matin tenaient toutes
7,0 jours) : je ne pourrai juger que sur le sommet, et je le dirai.

Si une idee passe les deux semaines, je ne l annonce pas tout de suite -- je la
verifie d abord sur plusieurs mois, parce que c est exactement ce qui a fait
tomber la section 87 ce matin : une monotonie vraie sur deux semaines et fausse
sur six fenetres de quatre mois.
