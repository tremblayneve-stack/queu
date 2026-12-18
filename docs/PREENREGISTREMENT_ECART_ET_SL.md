# Ecarter les renforts et elargir le SL panier, sur tes lots fixes

Ecrit le 18 decembre 2026 AVANT de lancer, pour que la regle ne soit pas
choisie apres coup.

## Ce qui est mesure

Les reglages du 399, lus dans `chart01.chr`, inchanges sauf les deux facteurs :

    InpLotBase 0.05 + InpLotIncrement 0.10, InpLotMult 1.0, InpMaxParSens 6
    -> 0,05 / 0,15 / 0,25 / 0,35 / 0,45 / 0,55  =  1,80 BTC par sens
    InpVerrouDeclUSD 800, InpSortiePartMed 80, InpSLmiChemin true
    canal M1 x80, dev 2.0, gardien eteint

Les deux facteurs croises :

    ecart entre renforts   InpEcartMinAtr     0,5 (actuel) / 0,8 / 1,2 / 1,8 ATR
    SL panier              InpStopPanierUSD   300 (actuel) / 600 / 1000 $

Soit 12 cellules. Le temoin est `e05_s0300` : exactement ce qui tourne.

En points de course adverse sur l entree moyenne, les trois SL valent 167, 333
et 556 points. A 0,5 ATR d ecart, les six crans tiennent dans 2,5 ATR -- donc
le SL de 300 $ est atteignable sans que la grille soit meme pleine.

## Les fenetres

    ta semaine      2026.12.11 -> 2026.12.18
    semaine temoin  2026.11.11 -> 2026.11.18

La deuxieme est choisie par une REGLE MECANIQUE -- un mois avant, memes jours
du mois -- ecrite ici avant de regarder quoi que ce soit. Elle n a jamais ete
testee dans ce depot. C est elle qui porte la preuve : une semaine seule ne peut
rien trancher, neuf fois sur dix dans ce depot le classement s est deplace d une
fenetre a l autre.

24 passes, depot 10 000 $, ticks reels (Model 4), couverture verifiee avant.

## Mes predictions, chiffrees

1. **Elargir le SL ameliore le gain retirable sur ta semaine** (70 %). C est le
   mecanisme que tu decris depuis une semaine, et a 167 points le SL actuel est
   serre au point de couper des paniers qui seraient revenus.

2. **Mais l effet s inverse sur au moins une des deux semaines** (60 %), parce
   que c est ce qui arrive a chaque facteur mesure ici depuis le 11 decembre.

3. **Ecarter les renforts reduit le nombre de trades d au moins 30 %** a 1,8 ATR
   contre 0,5 (85 %). Mecanique : il faut six fois plus de course pour remplir
   la grille.

4. **Aucune cellule ne passe la condition 1 sur les deux semaines ET n est
   confirmee par ses voisines** (65 %). Treize idees sont tombees sur ce critere.

5. **Le temoin ne ruine sur aucune des deux semaines** (80 %) : une semaine est
   courte et la grille a tenu 13 a 19 jours sur 10 000 $ aux mesures de
   decembre.

6. **Le meilleur couple n est pas (1,8 ; 1000)** (70 %) -- ecarter ET elargir en
   meme temps devrait finir par coster plus que ca ne rapporte, parce qu un
   panier plus large met plus longtemps a revenir.

## La regle de decision, posee d avance

Un couple n est retenu que s il bat le temoin sur **les deux** semaines, que ses
**voisins immediats** (un cran d ecart, un cran de SL) vont dans le meme sens,
et que le **classement est le meme** sur les deux semaines.

Si le classement se deplace entre les deux semaines, je le dis et je ne retiens
rien : une semaine de BTC ne separe pas douze reglages, et je ne presenterai pas
le pic d une semaine comme un resultat.

Le critere est le **gain retirable** -- le sommet du SOLDE moins le depot, lu par
division (`Balance Drawdown Maximal` en $ / son pourcentage), jamais le solde
final, jamais l addition qui m a fait surestimer de 1366 $ le 17 decembre.

Je rapporte aussi la TENUE (`Bars` x 5 min), parce que les deux criteres ont
diverge trois fois et qu un reglage qui fait durer sans monter n est pas un gain.
