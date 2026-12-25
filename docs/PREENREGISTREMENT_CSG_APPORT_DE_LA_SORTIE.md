# CE QUE LA SORTIE APPORTE, MARTINGALE DESARMEE

Pre-enregistre le 2026-12-08, AVANT la premiere passe. Rien dans ce fichier ne
sera modifie apres avoir vu un resultat. Les corrections eventuelles seront
ajoutees a la fin, datees, sans toucher au texte d origine.

## Pourquoi cette mesure, et pourquoi seulement maintenant

Le registre porte depuis le 5 decembre une question restee intestable
(section 29.6) : **que vaut la sortie ?** Deux obstacles l empechaient.

1. **`InpLotMult = 3,0` dominait tout.** 82 cellules mesurees a cette valeur,
   45 % ruinees. L echelle de lots atteint 14,58 BTC ; a cote, le choix de la
   sortie ne pese rien. Ici `InpLotMult = 1,0` partout.
2. **Il n existait aucun temoin sans sortie.** Le bras C de la section 29
   croyait etre passif : avec `InpModeSortie = 0` le code tombait dans le
   MODE C et executait l ancienne sortie mediane (29.3). L EA a recu ce jour
   un `InpSortieAucune` qui coupe toute sortie. **Son inertie a ete verifiee
   avant cette mesure, pas apres** : passe du 2026.06.01 au 07.01, 10 entrees
   ouvertes, lots 0,01 a 0,05, **zero ligne PAQUET**, et tous les `out`
   estampillés `2026.06.30 23:59:57` -- c est le testeur qui liquide en fin de
   passe, pas l EA. Un premier essai avait donne 0 transaction : le `return`
   coupait aussi les entrees. Corrige, recompile, re-verifie.

## Les quatre bras

Ils ne different QUE par la politique de sortie.

| bras | sortie |
|---|---|
| `P_passif` | **aucune**. Seul le plancher de perte (`InpStopPanierUSD = 1000`) ferme. |
| `Q_bordure` | un etage : 100 % a la bordure opposee du canal. |
| `R_deux_etages` | deux etages : 80 % a la mediane, BE sur le reste, puis la bordure. **Le reglage de l utilisateur.** |
| `S_ancienne` | l ancienne mecanique (`InpSortieSimple = false`, `InpPartMediane = 80`). |

Constant partout : `InpLotMult = 1.0`, `InpMaxParSens = 5`,
`InpEntreesParBougie = 1`, `InpCanalTF = 5`, `InpStopPanierUSD = 1000`, et
**`InpVerrouDeclUSD = 0`**. Le verrou est a zero sur les quatre bras : un
verrou qui solde le panier est lui-meme une sortie, le laisser a 800 $ sur
trois bras et a zero sur le passif aurait remesure le verrou en croyant
mesurer la sortie.

## Trois ecarts, parce que 35.3 l exige

`InpEcartMinAtr` = 0,7 / 0,8 / 0,9. La regle de la section 35.3 : un reglage
n est pas annonce meilleur avant d avoir ete vu a au moins trois valeurs du
parametre le plus proche. Quatre bras x trois ecarts = **12 cellules par
fenetre**, 36 en tout.

## Les trois fenetres

| role | periode |
|---|---|
| calibrage | 2026.06.01 -> 2026.09.01 |
| confirmation | 2026.09.01 -> 2026.12.01 |
| t3 (anterieure) | 2026.01.01 -> 2026.06.01 |

Le calibrage ne decide rien.

## LA REGLE DE DECISION

`R_deux_etages` -- la sortie de l utilisateur -- est **RETENUE** si et
seulement si, **sur chacune des deux fenetres de controle prises
separement** :

1. son net cumule sur les trois ecarts depasse celui de `P_passif`, celui de
   `Q_bordure` **et** celui de `S_ancienne` ;
2. zero cellule ruinee (recul maximal < 90 %) sur ses trois ecarts ;
3. l ecart `R - P` en bootstrap sur **journees calendaires entieres**
   (10 000 tirages) **exclut zero**.

Et, condition supplementaire : le classement des quatre bras place `R` en
tete **sur les trois fenetres**.

**Si une seule de ces conditions manque, R n est pas retenue**, et le registre
dira laquelle. En particulier :

- **Si `P_passif` gagne**, la conclusion ecrite d avance est que la sortie
  n apporte rien et que ce qui fait vivre cet EA, s il vit, est dans les
  ENTREES. Ce resultat ne sera pas requalifie en « le temoin a eu de la
  chance ».
- **Si `Q_bordure` bat `R`**, l etage median est un cout, pas un apport, et le
  reglage de l utilisateur sera dit moins bon que sa propre version a un
  etage.

## Les trois biais declares d avance

1. **La liquidation de fin de passe favorise ou penalise `P` au hasard.** Le
   bras passif termine avec des positions ouvertes que le testeur solde au
   dernier tick de la fenetre. Son net contient donc un prix arbitraire. Les
   trois fenetres finissent a trois dates differentes, ce qui disperse le
   biais sans l annuler. Le nombre de positions ouvertes a la fin sera
   rapporte pour chaque fenetre, et un `P` qui gagne uniquement grace a la
   derniere journee sera dit tel.
2. **Rien de ceci ne decrit ce qui tourne sur le 399.** Le compte en service
   est a `InpLotMult = 3,0` avec verrou 800 $. Les deux reglages sont
   differents ici. Aucun chiffre de cette mesure ne sera presente comme une
   prevision de ce que fait le robot en service.
3. **12 cellules par fenetre, c est encore un balayage.** Le maximum d un
   balayage est contamine par la taille de la grille (registre 14.4 et 21).
   Le chiffre du calibrage ne sera pas annonce comme un resultat.
