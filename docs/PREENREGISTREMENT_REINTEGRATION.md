# La re-integration du canal : sortir, revenir, prendre position

Ecrit le 18 decembre, avant la premiere passe.

## Sa demande, mot pour mot

« si rien nes concluent je veux que tu test une version qui attend une sortie du
canal, re integration pour prendre position en closant 80% a la mediane SL
milieu de l'entree et la mediane et le 20% restant a l'opposer »

## Ce qui change, et ce qui ne change PAS

Sa gestion de sortie est **deja** celle de l EA en service : `InpSortiePartMed`
a 80 %, `InpSLmiChemin` qui pose le stop a mi-chemin entre l entree moyenne et
la mediane, puis les 20 % restants a la bordure opposee. Je n ai rien eu a coder
de ce cote -- je l ai verifie plutot que de le reecrire.

Seule l ENTREE change : le prix doit sortir de la bordure d au moins
`InpReintegrPct` % de la largeur, puis REVENIR dans le canal. Sorti par le haut
puis revenu -> vente. Sorti par le bas puis revenu -> achat. La cassure ratee.

## La frequence, mesuree AVANT de monter la batterie

Sur les 1 008 397 bougies M1 reelles, canal M1 x80 dev 2 :

    sortie de la largeur   re-integrations/jour   delais perimes
    10 %                          29,4             0 sur 20 608
    25 %                          12,1            11 sur 8 472
    50 %                           2,9            23 sur 2 020

**Deux choses que cette mesure m apprend avant de depenser une seule passe :**

1. **Le delai d attente est quasi inerte.** Le prix revient dans le canal en
   moins de 15 bougies dans 99,9 % des cas. J allais en faire un facteur de
   test (15 / 30 / 60 bougies) : il n aurait rien mesure du tout. Fige a 30.
2. **C est le pourcentage de sortie qui commande.** De 10 a 50 %, le nombre
   d entrees est divise par dix. A 10 % on trade autant qu aujourd hui
   (~25 trades/jour en service), a 50 % neuf fois moins.

## Les cellules

Base : sa configuration en service -- 0,05 + 0,10 par cran, 6 crans, 0,5 ATR,
sortie 80 % a la mediane, SL a mi-chemin, SL panier 300 $, canal M1 x80,
depot 10 000 $.

    r0     temoin, entree au CONTACT (ce qui tourne aujourd hui)
    r10    re-integration apres une sortie de 10 % de la largeur
    r25    re-integration apres 25 %
    r50    re-integration apres 50 %

Trois fenetres de criblage, les memes que partout : 2025-01, 2025-09, 2026-05.
Les trois autres restent aveugles.

## Mes predictions, chiffrees

1. Le nombre de trades de r50 tombe d un facteur 5 a 15 par rapport au temoin.
   **80 %** -- arithmetique, 2,9 contre ~25 par jour.
2. Au moins une cellule bat le temoin au gain retirable sur 2 fenetres sur 3.
   **65 %** -- avec 3 cellules, l attente par hasard pur est de 0,4 cellule.
3. AUCUNE ne bat le temoin sur les 3 fenetres. **60 %**.
4. r50 tient plus longtemps que le temoin sur les 3 fenetres. **85 %** -- et je
   le dis d avance pour qu on ne me le compte pas comme une decouverte : moins
   de trades fait toujours tenir plus longtemps, c est le piege rencontre six
   fois. Ca ne vaut rien sans le sommet.
5. Le facteur de profit de r50 depasse celui du temoin. **55 %**.
6. Le classement des trois se deplace, au moins 2 ordres distincts sur 3.
   **70 %**.

## La regle, posee maintenant

Retenue seulement si une cellule bat le temoin au gain retirable sur les
3 fenetres de criblage ET sur les 3 fenetres aveugles. 2 sur 3 = confirmation
quand meme. 1 ou 0 = tombee.

La tenue et le sommet se jugent ENSEMBLE, jamais la tenue seule.
