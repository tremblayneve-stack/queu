# L exposition par dollar de depot : le facteur que la section 88 designe

Ecrit le 18 decembre 2026 AVANT de lancer.

## Pourquoi cette batterie

La section 88 a montre que le SL panier est inerte, et elle a designe le vrai
sujet sans le mesurer : **1,80 BTC par sens sur 10 000 $**. Les 42 passes
nettaient toutes entre -9 816 et -10 086 $ en 8 a 26 jours, quel que soit le
stop. Ce n est pas un probleme de garde-fou, c est un probleme d echelle.

## Ce qui est mesure

Les lots ne bougent PAS -- le pas de lot est 0,01 sur BTCUSD, les diviser
taperait dans le plancher et fausserait l echelle. C est le DEPOT qui monte :

    k=1    10 000 $   ->  1,80 BTC par 10 000 $   (ce qui tourne sur le 399)
    k=2    20 000 $   ->  0,90
    k=4    40 000 $   ->  0,45
    k=8    80 000 $   ->  0,23
    k=16  160 000 $   ->  0,11

Les deux garde-fous libelles en DOLLARS -- `InpStopPanierUSD` (300) et
`InpVerrouDeclUSD` (800) -- sont mis a l echelle avec le depot. Sans ca, ils
changeraient de role en meme temps que le levier et on mesurerait deux choses a
la fois. Verifie : entre deux cellules, **seules ces deux lignes different**.

Memes six fenetres mecaniques que la section 88 (janvier 2025 - decembre 2026,
tranches de 4 mois, partition complete des ticks). 5 x 6 = 30 passes.

## La lecture : en POURCENTAGE du depot

Comparer +1 428 $ sur 10 000 avec +1 428 $ sur 160 000 n aurait aucun sens. Tout
est rapporte au depot : gain retirable en %, net en %, et la tenue en jours.

## L hypothese de fond, et ce qui la departagerait

Deux explications possibles a ce que la section 88 a vu :

**(A) L avantage par trade est negatif.** Alors baisser le levier ne cree rien :
le net en % du depot reste a peu pres constant, le compte met juste plus
longtemps a mourir. Le robot n est pas sauvable par l echelle.

**(B) C est un effet de RUINE, pas d avantage.** Le compte touche le plancher
avant d avoir pu revenir. Alors baisser le levier ameliore nettement le net en %
du depot, parce que les paniers ont le temps de revenir au lieu d etre soldes.

Ces deux lectures predisent des choses differentes, et c est pour ca que la
batterie vaut la peine d etre lancee.

## Mes predictions, chiffrees

1. **La tenue monte avec k sur au moins 5 fenetres sur 6** (80 %). Mecanique :
   moins de levier, mort plus lente.

2. **Le net en % du depot s ameliore de k=1 a k=16 sur au moins 4 fenetres sur
   6** (60 %). Je penche pour (B) plutot que (A), parce que les 42 passes de la
   88 perdaient TOUT -- elles touchaient le plancher, donc l effet de ruine est
   certainement present. Mais je ne sais pas de combien.

3. **Le net reste NEGATIF a k=16 sur au moins 4 fenetres sur 6** (70 %). Autrement
   dit (A) est au moins partiellement vrai : l echelle ne retourne pas le signe.

4. **Le gain retirable en % du depot BAISSE quand k monte, sur au moins 4
   fenetres sur 6** (65 %). Moins de levier, moins de sommet relatif.

5. **A k=16, au moins une fenetre est tenue en entier** (55 %) -- le compte ne
   meurt plus dans la fenetre.

6. **Le classement par gain retirable % se deplace entre fenetres** (85 %). Il
   s est deplace a chaque mesure sauf une.

## La regle de decision, posee d avance

Si le net en % du depot reste a peu pres plat de k=1 a k=16 (moins de 30 % de
variation relative), je conclus **(A)** : l avantage est negatif et aucune
echelle ne le sauve. Je le dirai en ces termes, et j arreterai de chercher du
cote des reglages de protection.

Si le net en % s ameliore d un facteur 2 ou plus en allant vers k=16, je conclus
**(B)** : le probleme est la ruine, pas l avantage, et le dimensionnement devient
le premier levier a regler.

Si le net devient POSITIF a un k, sur au moins 5 fenetres sur 6, avec ses voisins
dans le meme sens, c est le premier resultat exploitable de ce depot -- et je le
verifierai sur une fenetre que je n aurai pas encore regardee avant de le dire.

Je juge le gain retirable ET la tenue ensemble : le piege de la tenue sans
sommet s est presente cinq fois.
