# Pre-enregistrement : les sorties du FVGLE

Ecrit le 2026-12-09 a 15h55, **avant** le premier passage de la batterie.
Aucun chiffre de sortie n a encore ete regarde : les batteries d aujourd hui
n ont fait varier que l ENTREE, la sortie restant figee a 40 % / 30 % / 30 %
avec TP1 a 1 R et TP2 a 2 R.

## 1. Aveu prealable

Les deux batteries precedentes d aujourd hui (niveaux de confluence, puis la
batterie combinee) ont ete lancees **sans pre-enregistrement**, a la demande
du proprietaire du compte et dans l urgence du direct. Leurs resultats sont
donc des resultats d exploration, pas des tests. La presente section remet la
discipline en place pour la troisieme.

## 2. La question

Pour l entree desormais en service (4 confluences, re-sortie active, armement
30 min), existe-t-il un decoupage de sortie meilleur que 1 R / 2 R ?

## 3. La grille, figee

| parametre | valeurs | note |
|---|---|---|
| `InpTP1_R` | 0,5 / 1,0 / **1,5** | la valeur en service est au MILIEU, pas au bord |
| `InpTP2_R` | 2,0 / 3,0 | |
| `InpTrailAfterTP1` | false / true | suivi des le TP1, ou seulement apres TP2 |

Figes volontairement : `InpTP1_Pct = 40`, `InpTP2_Pct = 30`, tout le bloc du
stop, `InpMaxHoldBars = 72`, `InpFlatBeforeClose`. Faire varier les cibles ET
les tailles ensemble rendrait une cellule gagnante illisible.

Fenetre de CHOIX : 2026.06.01 -> 2026.12.01, ticks reels.
Fenetre de CONFIRMATION, gardee vierge : 2026.01.01 -> 2026.06.01.

## 4. La regle de decision, ecrite d avance

Une cellule ne remplace 1 R / 2 R que si **les quatre** conditions tiennent :

1. elle bat la cellule en service (TP1 = 1,0 ; TP2 = 2,0 ; trail = false) sur
   la fenetre de choix, en esperance NETTE par trade ;
2. elle la bat aussi sur la fenetre de confirmation, **separement** ;
3. le classement des 12 cellules transfere entre les deux fenetres
   (Spearman > 0) ;
4. l ecart depasse le plancher de bruit du banc, soit **0,05 R**.

Si l optimum tombe sur `InpTP1_R = 0,5` ou sur `InpTP2_R = 3,0`, il est au
BORD de la grille : la grille sera rouverte d un cran et le test refait avant
toute conclusion (section 27, premiere signature).

Si la reponse n est pas monotone en `InpTP1_R`, je l ecris et je ne retiens
rien (section 27, deuxieme signature).

## 5. Ce que ce test ne dira pas

Rien sur le placement du stop, rien sur la sortie a 72 bougies, rien sur l
aplatissement a 16:00 NY, rien sur les pourcentages 40/30. Ces reglages
restent figes et tout resultat ci-dessous ne vaut que POUR EUX.
