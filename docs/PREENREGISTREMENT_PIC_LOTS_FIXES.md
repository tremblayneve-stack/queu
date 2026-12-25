# Le frein de la bougie, sur les lots fixes du proprietaire

Ecrit le 17 decembre AVANT de lancer les 15 passes. Reference : section 81.

## Ce qui est deja mesure

Le frein du pic (`InpPicAtrMult=3.0`, pause 30 min) a ete teste dans 29 cellules.
Les 29 sont sur la MARTINGALE x3 (`InpLotMult=3.0`, base 0.01). Aucune sur les
lots fixes du proprietaire (`InpLotMult=1.0`, base 0.05, increment 0.1), qui est
pourtant la configuration qui tourne sur son 399.

Sur la martingale, les quatre reglages battent le temoin sur les DEUX fenetres
testees, par des facteurs de 2 a 8 sur le gain retirable :

    2026.04   temoin +1638 | r05 +13071 | r50 +7920 | r10 +5940 | r20 +3987
    2026.08   temoin +2338 | r50  +8729 | r05 +4523 | r20 +3273 | r10 +2890

MAIS le temoin de la martingale meurt en 0,5 et 2,7 jours. Un robot qui meurt en
douze heures n a pas le temps de monter. Une partie de l ecart n est donc pas
« le frein fait gagner » mais « le frein empeche de mourir tout de suite ».

## La question

Le frein garde-t-il un avantage quand le temoin ne meurt PAS en douze heures ?
Sur les lots fixes, le temoin tient 50,0 / 29,2 / 27,8 jours.

## Ma prediction, ecrite d avance

1. **L avantage se reduit fortement.** Je predis un facteur median de 1,0 a 1,5
   sur les lots fixes, contre 2 a 8 sur la martingale. Raison : la martingale
   triple l exposition a chaque renfort, donc une bougie violente la tue ; les
   lots fixes ajoutent 0,1 lot, donc la meme bougie coute proportionnellement
   bien moins cher. Le frein protege contre un danger qui est en grande partie
   celui de la martingale elle-meme.
2. **Le frein passe quand meme la condition 1** (mieux que le temoin sur chacune
   des trois fenetres), mais de peu. Je donne 2 chances sur 3 a ce qu au moins un
   des quatre reglages la passe 3/3.
3. **La condition 2 echoue encore.** Le classement des quatre reglages ne sera
   pas le meme sur les trois fenetres. Dixieme fois.
4. **La tenue augmente partout**, meme la ou le gain retirable baisse. Le frein
   fait durer ; faire durer n est pas gagner (section 77).
5. **Aucune cellule ne finit en profit.** Facteur de profit entre 0,70 et 0,95.

## La regle de lecture, posee d avance

Le critere est le GAIN RETIRABLE : le sommet du SOLDE moins le depot, lu
exactement par `BalanceDrawdownMaximal / (pourcentage/100)`. Pas le solde final,
pas la tenue, pas le sommet de l equity.

Si un reglage passe la condition 1 sur les trois fenetres avec un facteur median
superieur a 1,5, il devient le premier candidat serieux a porter sur le 399.
Si le facteur median est sous 1,2, je conclus que le frein est un remede a la
martingale et non une amelioration des lots fixes, et je le dis.
