# Pre-enregistrement : quel SL panier pour la grille a lots fixes

Ecrit le 2026-12-15 a 17h52, AVANT de lancer les passes et AVANT de regarder
le moindre resultat.

## Pourquoi cette batterie

Le 399 tourne depuis 16h30 avec l echelle du proprietaire : 0.05 / 0.15 / 0.25 /
0.35 / 0.45 / 0.55, soit **1,80 BTC** grille pleine. Son SL panier est reste a
**3 000 $**, herite de la martingale -- ou il valait 150 $ de course adverse. Sur
1,80 BTC il en vaut **1 667 $**, donc il ne se declenchera pratiquement plus.

Ce n est ni bon ni mauvais : c est **non calibre**. Aucun seuil n a jamais passe
la regle sur une grille a lots fixes (la section 85 ne portait que sur la
martingale nue).

## Les sept cellules

    sl0000       0 $  -- le SL panier n existe pas
    sl0150     150 $  --    83 $ de course adverse
    sl0300     300 $  --   167 $
    sl0600     600 $  --   333 $
    sl1200   1 200 $  --   667 $
    sl2400   2 400 $  -- 1 333 $
    sl3000   3 000 $  -- 1 667 $   <- ce qui est en service sur le 399

Sept points, donc **un optimum interieur est possible** : si le gagnant est 0 ou
3 000, ce sera un optimum de BORD et donc non concluant (section 27).

Deux fenetres de quatre mois : 2026.04.01 et 2026.08.01. Depot 10 000 $, 100 %
ticks reels, un seul banc un seul binaire.

## La regle, ecrite AVANT de regarder

Un seuil ne sera retenu que s il remplit **les quatre** conditions :

1. mieux que `sl0000` sur la tenue ET le sommet, sur **chacune** des deux fenetres
   separement, jamais en moyenne ;
2. mieux que ses deux **voisins** de la grille, sur chacune des deux fenetres ;
3. le **meme classement** des sept cellules sur les deux fenetres ;
4. l optimum **ne doit pas etre au bord** (ni 0, ni 3 000).

Si toutes les cellules traversent les quatre mois, la tenue est bornee et non
mesuree (section 83) : je le dirai, et le verdict se jouera sur le sommet seul.

## Ce que ce test ne pourra PAS etablir

- Un seul jeu de lots. Si l echelle change, le seuil en dollars change avec elle --
  c est exactement le piege de la section 49 (un seuil en dollars absolus n est pas
  un reglage).
- `InpMaxParSens` fige a 6, la sortie a 80 % a la mediane, aucun garde-fou actif.
- Memes fenetres partiellement brulees que les sections 71 a 89, dans 2026, pas
  hors echantillon.
- Sept points sur deux fenetres : un gagnant peut gagner par hasard.

## Ma prediction, pour qu elle soit verifiable

Je m attends a ce que **les seuils hauts (1 200, 2 400, 3 000) donnent presque le
meme resultat**, parce qu a 1,80 BTC il faut 667 a 1 667 $ de course adverse pour
les atteindre, ce qui est rare ; et a ce que **les seuils bas (150, 300) coupent
des paniers que le retour a la moyenne aurait soldes**, donc fassent pire que
`sl0000`.

Autrement dit : je m attends a une reponse **plate en haut et mauvaise en bas**,
donc a ce qu **aucun seuil ne passe la regle**. Si un optimum interieur franc
sort, ma comprehension est fausse et je le dirai.
