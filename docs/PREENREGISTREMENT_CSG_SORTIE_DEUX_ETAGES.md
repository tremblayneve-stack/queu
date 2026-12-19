# Pre-enregistrement : la sortie en deux etages de CANAL_SCALP_GRID_V2

Ecrit le 2026-12-05 a 16h40, **avant la premiere passe**. Rien dans ce fichier
n a ete modifie apres avoir vu un chiffre. Si une ligne devait changer, elle
serait barree et datee, pas reecrite.

## La question

Le 2026-12-05 j ai remplace, sur le BTCUSD M1 du compte demo ...399, la
mecanique de sortie de l EA. L ancienne soldait le panier a la seconde ou
toutes ses positions passaient au vert. La nouvelle solde 80 % a la mediane du
canal de regression, ramene le stop du reste a l entree moyenne, et laisse les
20 % restants viser la bordure opposee.

**Le changement fait ce qui etait demande. Rien ne dit qu il gagne.** C est la
seule question ici.

## Les trois bras

Meme EA, meme symbole, meme periode, meme modele de ticks. Seule la sortie
change.

| bras | ce que c est | reglages |
|---|---|---|
| **A** | l ancienne mecanique, celle qui tournait sur le 399 | `InpSortieSimple=false`, `InpFermTousVerts=true`, `InpTrailDollar=100.0`, `InpCloseVert=true` |
| **B** | la nouvelle sortie en deux etages | `InpSortieSimple=true`, `InpSortiePartMed=80.0`, `InpFermTousVerts=false`, `InpTrailDollar=0.0`, `InpCloseVert=false` |
| **C** | temoin passif : aucune sortie active | `InpSortieSimple=false`, `InpFermTousVerts=false`, `InpTrailDollar=0.0`, `InpCloseVert=false` |

**Pourquoi le bras C existe.** Sans lui, un gain de B sur A ne dirait pas si B
gagne *par sa sortie* ou simplement *parce qu elle a desarme A*. L ancienne
mecanique coupait les gains a 0,0156 $ ; n importe quoi qui la desarme peut
paraitre meilleur. C est le temoin qui separe les deux explications.

## Les deux fenetres

| fenetre | periode | role |
|---|---|---|
| calibrage | 2026.06.01 -> 2026.09.01 | choisir, jamais conclure |
| confirmation | 2026.09.01 -> 2026.12.01 | **vierge**, decide seule |

La fenetre de confirmation n est pas regardee tant que la premiere n est pas
close et ecrite.

## La regle de decision, fixee maintenant

B est **retenue** si et seulement si, sur la fenetre de **confirmation** :

1. le net de B depasse celui de A, **et**
2. le net de B depasse celui de C, **et**
3. B compte au moins 30 transactions sur la fenetre.

Si l une des trois manque, B est **refutee** et le constat est ecrit tel quel.
Un bras qui gagne au calibrage et perd en confirmation est refute : c est ce
qui est arrive aux dix idees precedentes du depot.

Si les trois tiennent, l ecart est encore mesure par bootstrap sur les
journees entieres avant d etre annonce : une difference de net plus petite que
le cout de spread cumule sur l ecart de nombre de transactions ne veut rien
dire.

## Le balayage de sensibilite, declare exploratoire

`InpSortiePartMed = 50 65 80 95`, **fenetre de calibrage uniquement**. Son but
n est pas de choisir une valeur : c est de regarder la **forme** de la reponse.
Une reponse non monotone, ou un optimum au bord de la grille, sont deux des
trois signatures de surajustement du registre (section 27). Si l une apparait,
elle est ecrite, et le 80 % n est pas defendu par ce balayage.

Le maximum de ce balayage n est pas un resultat et ne sera pas annonce comme
tel.

## Ce que cette mesure ne peut pas trancher

Les trois bras ne voient **pas les memes transactions**. La sortie decide quand
les positions ferment, donc l etat de la grille, donc les renforts suivants.
Les bras different par leur population de transactions, pas seulement par leur
sortie. C est inevitable dans un backtest d EA a grille, et cela interdit de
lire l ecart comme l effet propre de la sortie sur un trade donne.

Le backtest ne connait pas non plus le slippage reel ni le swap de nuit, tous
deux payes par un EA qui garde des positions plus longtemps. Le bras B garde
mecaniquement ses 20 % plus longtemps que A. **Le biais joue donc en faveur de
B dans ce banc**, et il faudra le dire quel que soit le resultat.

---

## CORRECTION DU 2026-12-05, apres les passes

Le protocole ci-dessus n est pas modifie : il est ce qui a ete fige avant la
premiere passe, et il reste lisible tel quel.

Mais **le bras C n a pas fait ce que ce fichier annonce**. Les reglages que je
lui ai donnes ne produisent pas « aucune sortie active » : avec
`InpSortieSimple=false` et `InpModeSortie=0`, l EA retombe dans son ancienne
boucle, qui solde `InpPartMediane` (80 %) a la mediane puis le reste a la
bordure opposee. Le bras C executait donc presque la meme politique que le
bras B, par l ancien chemin de code.

Consequence, detaillee en section 29.3 du registre : la comparaison B - C ne
mesure pas l utilite d une sortie, elle compare deux ecritures de la meme
politique. La comparaison B - A, elle, reste valide.

J ai ecrit les reglages du temoin d apres mon souvenir du code, sans relire le
chemin qu ils empruntent. Le pre-enregistrement fige l intention ; il ne
protege pas d une implementation fausse.

---

## PRE-ENREGISTREMENT DU 2026-12-08 : InpCanalTF = 15

Le balayage de `InpCanalTF` sur la fenetre de CALIBRAGE donne, aux trois
ecarts 0,7 / 0,8 / 0,9 :

| InpCanalTF | cellules ruinees | net cumule | recul moyen |
|---|---|---|---|
| 1 | 3/3 | -29 924 $ | 100 % |
| 5 | 2/3 | -14 448 $ | 84 % |
| **15** | **0/3** | **+24 803 $** | **24 %** |
| 30 | 3/3 | -29 816 $ | 99 % |

C est la premiere fois qu une valeur de parametre donne un PLATEAU : les trois
ecarts voisins passent tous, avec des PF de 1,36 a 1,51. Partout ailleurs
depuis trois jours, une cellule gagnante etait entouree de cellules ruinees.

**Le calibrage ne decide rien.** Critere fixe maintenant, avant de lancer les
deux autres fenetres :

`InpCanalTF = 15` est **RETENU** si et seulement si :

1. zero cellule ruinee (recul < 90 %) sur la fenetre de confirmation
   09-12 **et** sur la fenetre t3 01-06, soit **0/6** ;
2. net cumule positif sur chacune des deux fenetres prises separement ;
3. et le classement des quatre valeurs de `InpCanalTF` place 15 en tete sur
   les trois fenetres.

Si une seule des trois conditions manque, le resultat rejoint les autres
motifs de cette semaine : coherent la ou on l a trouve, absent ailleurs.

**Reserve de confusion, ecrite d avance.** `InpCanalPeriode = 200` est exprime
en BOUGIES. Passer de 5 a 15 minutes allonge donc le canal de 1 000 a 3 000
minutes en meme temps que le rythme change. Un succes de 15 ne dira PAS
laquelle des deux choses agit. Separer les deux demanderait un balayage a
duree de canal constante (`InpCanalTF = 15` avec `InpCanalPeriode = 67`), non
fait a ce jour.
