# La grande grille : 324 cellules, criblage en deux temps

Ecrit le 18 decembre 2026 AVANT de lancer, a sa demande (« monte une plus grosse
batterie de test, teste des centaines de possibilites differentes »).

## Les six facteurs, et pourquoi chacun

    InpEntreeHorsPct   0 / 25 / 50 %     section 92 : 50 % rend le sommet
                                         previsible et multiplie la survie par 7
    InpSLvertPct       0 / 50 / 75 %     sa demande du 18 decembre, armable
                                         seulement depuis le correctif d aujourd hui
    InpEcartMinAtr     0,5 / 1,2 / 1,8   section 87 : l ecart entre renforts
                                         s inverse d une semaine a l autre
    InpMaxParSens      3 / 6 crans       jamais teste : 6 = 1,80 BTC par sens,
                                         3 = 0,45 BTC -- la section 89 dit que
                                         l exposition est un cadran de vitesse
    InpSortiePartMed   50 / 80 / 100 %   jamais teste seul ; 80 % est sa valeur
                                         en service
    InpStopPanierUSD   300 / 1000 $      section 88 : presque inerte, mais deux
                                         niveaux coutent peu et verifient la 88

3 x 3 x 3 x 2 x 3 x 2 = **324 cellules**, toutes distinctes (controle fait :
324 signatures pour 324 fichiers, aucun doublon).

Le reste est fige a ce qui tourne sur le 399 : lots 0,05 + 0,10, canal M1 x80
dev 2.0, SL au quart de canal, verrou a 800 $, depot 10 000 $, ticks reels.

## LE CRIBLAGE EN DEUX TEMPS, ET POURQUOI IL EST HONNETE

La section 92 a montre ce matin que deux semaines ne predisent pas six fenetres
de quatre mois. Cribler sur quelques fenetres puis confirmer sur les memes
serait donc refaire exactement l erreur.

Je coupe les six fenetres mecaniques en deux moities, par une regle ecrite ici
et appliquee telle quelle -- une fenetre sur deux :

    CRIBLAGE (3 fenetres)        CONFIRMATION (3 fenetres, JAMAIS REGARDEES)
    2025.01 - 2025.05            2025.05 - 2025.09
    2025.09 - 2026.01            2026.01 - 2026.05
    2026.05 - 2026.09            2026.09 - 2026.12

324 cellules x 3 fenetres de criblage = **972 passes**. A ~16 s la passe et sur
deux bancs, environ deux heures et demie.

Les trois fenetres de confirmation ne sont pas mesurees tant que le criblage
n est pas lu. **Aucune cellule ne sera annoncee sur le criblage seul** -- le
criblage ne sert qu a choisir QUI va en confirmation, jamais a conclure.

Combien passent en confirmation : les **12 meilleures au gain retirable median**
des trois fenetres de criblage, plus le temoin (hors=0, vert=0, ecart=0,5,
6 crans, med=80, SLpanier=300, qui est sa configuration en service). 13 cellules
x 3 fenetres = 39 passes de plus.

Douze est choisi maintenant, pas apres avoir vu les resultats.

## Le piege des comparaisons multiples, chiffre

Avec 324 cellules, **une cellule au hasard a de bonnes chances de battre le
temoin sur les 3 fenetres de criblage par pur hasard** : si chaque fenetre etait
un tirage a pile ou face, on attend 324 / 8 = **40 cellules** qui gagnent 3 sur 3
sans aucun avantage reel.

C est precisement pourquoi la confirmation est aveugle. Une cellule qui gagne
3 sur 3 au criblage PUIS 3 sur 3 en confirmation a une chance sur 64 d y arriver
par hasard ; avec 12 candidates, on attend 0,19 fausse positive. C est le seul
protocole de ce depot qui tienne ce calcul d avance.

## Mes predictions, chiffrees

1. **Entre 20 et 60 cellules gagnent 3 sur 3 au criblage** (75 %). L attente par
   hasard pur est 40 ; s il y a un vrai effet quelque part, ce sera plus.

2. **Aucune cellule ne finit au net positif sur une fenetre de 4 mois** (85 %).
   Zero sur les 30 passes de la 89, zero sur les 24 de la 92, zero sur les 24 de
   la 88.

3. **Le facteur qui pese le plus sur la TENUE est InpEntreeHorsPct** (70 %) --
   la 92 l a montre seul ; ici il est melange a cinq autres.

4. **Le facteur qui pese le plus sur le SOMMET est InpMaxParSens** (55 %), parce
   que la 89 a montre que l exposition fixe le sommet en dollars.

5. **3 crans bat 6 crans au gain retirable sur au moins 2 des 3 fenetres de
   criblage** (60 %) : moins d exposition, donc moins de ruine prematuree.

6. **Au plus 3 des 12 candidates survivent a la confirmation** (70 %). Aucun
   facteur de ce depot n a jamais garde son rang sur six fenetres.

7. **Le SL de panier vert (v50, v75) n ameliore rien** : au plus 4 des 12
   candidates le portent (65 %).

## La regle de decision, posee d avance

Une cellule est **retenue** seulement si elle bat le temoin au gain retirable sur
les 3 fenetres de criblage ET sur les 3 fenetres de confirmation, 6 sur 6.

Si une ou plusieurs y arrivent, je verifie encore que leurs voisines immediates
(un seul facteur change d un cran) vont dans le meme sens avant d en parler.

Si aucune n y arrive, je le dis, et la grande grille rejoint les quinze idees
tombees -- sans chercher de sous-groupe a posteriori. **Je n irai pas chercher
« la meilleure sur telle periode » : c est exactement ce que 324 cellules
fabriquent toutes seules.**

---

## AMENDEMENT du 18 decembre, 10h20 : la grille passe de 324 a 162 cellules

Ecrit AVANT de relire quoi que ce soit des 38 passes deja faites.

**Mesure du cout.** Demo3 fait une passe en 23,3 s (mesure sur les cinq dernieres
minutes, 0 passe ratee). 972 passes = **6,0 heures**. J ai essaye de doubler la
cadence avec un second banc : les 24 mois de ticks copies sur Demo4 (995 Mo,
verifies mois par mois), le binaire compile, toutes les gardes passees -- mais
Demo4 met **165 s par passe** contre 23 s, meme apres reconstruction complete de
son cache de bougies (2026.hcc refait a 10:05), et **il ralentit Demo3 de 65 %**
(26,6 s au lieu de 16 s a deux). Un essai chronometre a depasse 500 s sans finir.
Demo4 coute plus qu il ne rapporte : abandonne.

**La reduction, et pourquoi ce facteur-la.** Je retire `InpStopPanierUSD` et je
garde 300 $, sa valeur en service. Raison : la section 88 l a mesure seul sur
42 passes et six fenetres -- 22 cellules sur 36 a moins de 5 % de « aucun stop »,
zero fenetre monotone, et le garde-fou de solde refute. Garder deux niveaux d un
facteur deja refute doublait le cout de toute la grille pour la question la moins
ouverte du lot.

    avant   3 x 3 x 3 x 2 x 3 x 2 = 324 cellules, 972 passes, 6,0 h
    apres   3 x 3 x 3 x 2 x 3     = 162 cellules, 486 passes, 3,1 h

**Ce que ca change aux chiffres annonces d avance.** L attente par hasard pur
passe de 324/8 = 40 cellules a **162/8 = 20 cellules** qui gagnent 3 sur 3 au
criblage sans aucun avantage reel. Ma prediction 1 devient donc : **entre 10 et
30 cellules gagnent 3 sur 3** (meme probabilite, 75 %). Les six autres
predictions et la regle de decision ne changent pas.

25 des 38 passes deja faites portent s300 et restent valables ; les 13 autres
sont jetees. Le lanceur est reprenable, donc rien n est refait.

**Aucun resultat n a ete lu avant d ecrire cet amendement.** La reduction porte
sur le COUT et sur un facteur refute il y a deux heures, pas sur ce que les
38 passes montrent.
