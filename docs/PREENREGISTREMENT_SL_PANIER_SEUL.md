# Le SL panier seul, sur tout l historique disponible

Ecrit le 18 decembre 2026 AVANT de lancer.

## Pourquoi remesurer ce que la section 75 a deja mesure

La section 75 (16 decembre) a teste 7 niveaux de SL panier sur la meme echelle
de lots fixes, sur deux fenetres, et a conclu : **aucun niveau ne passe**. Je ne
refais pas ce travail par doute, mais pour trois raisons precises.

1. **Elle precede le correctif des stops du 18 decembre.** La section 86 a montre
   que les CLASSEMENTS d avant le correctif se deplacent : 4 fenetres sur 5. Le
   verdict de la 75 repose sur un classement, donc il est suspect. C est moi qui
   ai affirme le contraire le 17 au soir, et qui me suis corrige ce matin.
2. **Deux fenetres ne suffisent pas**, et l une des deux ne donne que 19 jours de
   vie reelle.
3. **La section 87 d aujourd hui dit l inverse** : le SL panier y est monotone sur
   deux semaines. Soit la 75 avait raison, soit la 87. Cette batterie tranche.

## Ce qui est mesure

Les reglages du 399, l ecart FIGE a 0,5 ATR (le sien), un seul facteur varie :

    InpStopPanierUSD : 0 (aucun) / 200 / 300 (actuel) / 450 / 600 / 800 / 1000 $

Les niveaux sont resserres SOUS 1000 $ parce que la section 75 a etabli
qu au-dessus de 1200 $ le stop ne se declenche jamais -- il rend les memes
nombres que sans stop du tout. Mesurer 2400 ou 3000 serait mesurer le vide.

A plein panier (1,80 BTC), ces niveaux valent 111, 167, 250, 333, 444 et 556
points de course adverse sur l entree moyenne.

## Les fenetres : TOUT l historique, decoupe mecaniquement

Demo3 a 24 mois de ticks, de janvier 2025 a decembre 2026. Je les decoupe en
fenetres consecutives de 4 mois, sans en choisir aucune :

    2025.01.01 -> 2025.05.01
    2025.05.01 -> 2025.09.01
    2025.09.01 -> 2026.01.01
    2026.01.01 -> 2026.05.01
    2026.05.01 -> 2026.09.01
    2026.09.01 -> 2026.12.01   (3 mois, la fin de l historique)

**Il n y a aucune selection possible** : c est la partition complete de ce qui
existe. Quatre de ces six n ont jamais servi a mesurer le SL panier.

7 niveaux x 6 fenetres = 42 passes, depot 10 000 $, ticks reels (Model 4),
couverture verifiee avant, correctif des stops verifie dans la source.

## Mes predictions, chiffrees

1. **Au-dessus de 800 $, les nombres sont a moins de 5 % de ceux « sans stop »
   sur au moins 4 fenetres sur 6** (60 %). Mecanique : le stop ne se declenche
   presque jamais a ces niveaux.

2. **« Sans stop » finit en solde NEGATIF (repli > 100 %) sur au moins 2 fenetres
   sur 6** (70 %). C est le seul acquis de la section 75.

3. **200 $ est dernier ou avant-dernier au gain retirable sur au moins 4 fenetres
   sur 6** (75 %). La 75 avait son 150 $ constamment dernier.

4. **Aucun niveau ne passe la condition 1 sur les six fenetres** (85 %).

5. **Le classement se deplace entre fenetres** (90 %). Il s est deplace a chaque
   mesure de ce depot sauf une.

6. **La monotonie de la section 87 NE SE REPRODUIT PAS ici** (65 %). Elle portait
   sur la SOMME des quatre ecarts ; a ecart fige, la section 75 n en voyait
   aucune. Si elle se reproduit quand meme sur 5 fenetres sur 6, c est le premier
   resultat solide de ce depot et je le dirai en ces termes.

## La regle de decision, posee d avance

Un niveau n est retenu que s il bat le temoin (300 $, l actuel) au gain retirable
**ET** a la tenue sur au moins 5 fenetres sur 6, et que ses voisins immediats
vont dans le meme sens.

**Je juge les deux criteres ENSEMBLE**, parce que le piege de la tenue sans
sommet s est presente quatre fois : un niveau qui fait durer le compte sans le
faire monter n est pas un gain. La section 75 en a l exemple exact -- sl0600
tient 121,7 jours avec un sommet IDENTIQUE au temoin.

Si le classement se deplace, je ne retiens rien et je le dis.

Le gain retirable se lit par DIVISION : `Balance Drawdown Maximal` en $ divise
par son pourcentage, moins le depot. Jamais l addition.

## Ce que cette batterie ne pourra pas dire

A 10 000 $ de depot avec 1,80 BTC par sens, le compte meurt en 13 a 19 jours. Une
fenetre de 4 mois ne donne donc PAS 4 mois de donnees : elle donne 19 jours puis
la ruine. La tenue redevient un critere (13,7 a 121,7 jours a la section 75),
mais « plusieurs mois » reste un titre, pas une realite -- sauf si un niveau fait
survivre le compte, et c est precisement ce qu on cherche.
