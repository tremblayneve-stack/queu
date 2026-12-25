# LA LARGEUR DU CANAL : `InpCanalDev`

Pre-enregistre le 2026-12-08, AVANT la premiere passe. Aucune ligne ne sera
modifiee apres avoir vu un resultat ; les corrections seront ajoutees a la fin,
datees.

## D ou vient la question

Observation de l utilisateur sur le BTC du compte 399 : le prix touche « la
ligne base » sur TradingView, et l EA ne ferme pas le reste du panier short ni
ne rouvre de long. **Verifie, et il a raison sur le canal** : en recalculant
exactement ce que l EA calcule (regression lineaire sur 200 bougies M1,
+/- 2 sigma des residus, reglages lus dans le graphique en service) :

| | prix |
|---|---|
| bordure haute | 47 597 |
| mediane | 47 432 |
| bordure basse | 47 267 (+ tolerance 4,92) |
| plus bas des 70 minutes precedentes | **47 333** |

Il a manque **62 $**. Le prix n a jamais atteint la bordure basse de l EA, donc
ni la sortie du reliquat ni l entree long ne pouvaient se declencher. Avec
`InpCanalDev = 2,0` et sigma = 83 $, la demi-largeur vaut 165 $ et la largeur
totale 330 $. Une bordure a deux ecarts-types n est, par construction, presque
jamais touchee.

Ce qui est etabli, c est la GEOMETRIE. Que la resserrer soit MEILLEUR n est pas
etabli du tout, et c est l objet de cette mesure.

## La raison de se mefier, ecrite avant de mesurer

`InpCanalDev` n est pas un parametre de sortie. Il deplace **les deux** lignes
a la fois : la bordure qui fait SORTIR et la bordure qui fait ENTRER. Un canal
plus serre veut donc dire plus de touches, donc plus d entrees, donc une
echelle de lots qui monte plus vite. A `InpLotMult = 3,0` c est exactement le
mecanisme de ruine des 82 cellules precedentes. Resserrer le canal pourrait
empirer les choses, et il serait malhonnete de presenter l observation de
l utilisateur comme une raison suffisante de le faire.

## Le plan

`InpCanalDev` = **1,0 / 1,5 / 2,0 / 2,5**, croise avec `InpCanalPeriode` =
**120 / 200 / 300**, soit 12 cellules par fenetre et 36 en tout. Le croisement
applique la regle de la section 35.3 : `InpCanalPeriode` est l autre moitie de
la geometrie du canal, donc le parametre le plus proche.

`InpLotMult = 1,0` partout, pour la raison de la section 29.6 : a 3,0 la
martingale domine tout ce qu on voudrait mesurer. Le reste est cale sur ce qui
tourne sur le 399 : `InpCanalTF = 1`, `InpTolAtr = 0,15`,
`InpEcartMinAtr = 0,5`, `InpMaxParSens = 6`, `InpEntreesParBougie = 2`, sortie
en deux etages, plancher a 1 000 $, et verrou a **0** (un verrou qui solde le
panier est lui-meme une sortie).

Fenetres : calibrage 2026.06.01-09.01, confirmation 09.01-12.01, t3
2026.01.01-06.01. Le calibrage ne decide rien.

## LA REGLE DE DECISION

Une valeur de `InpCanalDev` est **RETENUE** si et seulement si, **sur chacune
des deux fenetres de controle prises separement** :

1. zero cellule ruinee (recul maximal < 90 %) sur ses trois valeurs de
   `InpCanalPeriode` ;
2. net cumule positif ;
3. et elle est en tete du classement des quatre valeurs **sur les trois
   fenetres**.

Si une seule condition manque, aucune valeur n est retenue et le registre dira
laquelle.

**Si la valeur retenue est 1,0 ou 2,5**, c est-a-dire une BORNE de la grille,
ce sera dit comme la premiere des trois signatures de surajustement de la
section 27, et le balayage sera etendu d un cran avant toute conclusion.

## Ce qui ne sera PAS conclu

- **Le nombre de transactions de chaque cellule sera rapporte.** Si la valeur
  gagnante est simplement celle qui echange le moins, ce sera dit tel quel :
  « moins exposee », pas « meilleure ».
- **Aucun gain ne sera attribue a la sortie ni a l entree separement.** Un
  `InpCanalDev` qui gagne deplace les deux lignes ; cette mesure ne peut pas
  les departager, et elle ne pretendra pas le faire.
- **Rien ici ne decrit le 399.** Il tourne a `InpLotMult = 3,0`. Si une valeur
  passe les trois conditions, elle sera rejouee **a 3,0** sur les deux fenetres
  de controle, en une etape separee declaree ici d avance, AVANT toute
  proposition de changer quoi que ce soit sur le compte en service. Un succes
  a 1,0 ne sera jamais presente comme une raison de toucher au 399.
