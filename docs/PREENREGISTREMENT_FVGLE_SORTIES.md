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

---

# Pre-enregistrement : le petit compte et les sept garde-fous du CSG

Ecrit le 2026-12-11, AVANT d avoir vu un seul resultat de ces deux batteries.

## Ce qui a change dans la question

Le proprietaire l a dite lui-meme le 11 decembre : il ne cherche pas un robot
rentable pendant quatre mois. Il depose 500 $, veut retirer du profit pendant
quelques jours, et accepte de tout perdre ensuite. Et il sait que ses lots
actuels ne tiennent pas dans 500 $.

Mesurer un net sur quatre mois ne repond donc pas a sa question, et c est ce
que faisaient les 22 passes du 11 decembre au matin : toutes les onze
variantes finissaient entre 90 et 102 % de drawdown, compte liquide, avec des
passes de 9 a 65 s parce que le robot mourait avant la fin de la fenetre.

On mesure donc une DISTRIBUTION sur des fenetres courtes, pas une moyenne.
Sur une martingale la moyenne est tiree par la queue et ne dit rien d utile.

## Batterie 1 : les echelles de lots (en cours)

Six echelles, de 0,06 a 0,40 BTC d exposition totale, contre 20,05 BTC pour
la grille x3 actuelle qui demanderait 19 fois le depot en marge. Tout le reste
de ses reglages est conserve : canal M1/80, sortie simple, partiel a 80 %, SL
a mi-chemin suiveur. 23 fenetres de 14 jours, 2026.01.01 -> 2026.12.01,
depot 500 $, ticks reels. 138 passes.

Ce qu on en tire : le pourcentage de quinzaines gagnantes, le gain median des
seules gagnantes (ce qui est retirable), et le pourcentage de quinzaines ou
le drawdown depasse 50 % (le compte n est plus exploitable).

## Batterie 2 : les sept garde-fous, sur l echelle retenue

Le 8e garde-fou de la V2G, les lots fixes, n est pas teste : il EST la base.
Les sept autres sont des filtres ou des plafonds qui se posent par-dessus.
Sept cellules, plus une cellule "tous" et une cellule de base : 9 x 23 = 207.

Le garde-fou 6, le verrou de bascule, est exactement ce que le proprietaire a
propose le 11 decembre : apres une bascule du canal, une heure dans le nouveau
sens seulement. Il est deja code (InpVerrouBascule, InpVerrouHeures=1,0), et
sa mesure du matin ne vaut rien pour la raison ci-dessus.

Le plafond d exposition est fixe a 60 % du total de l echelle, pour qu il
morde sans dependre d un chiffre choisi apres coup.

## La regle de decision, figee

COMPARAISONS MULTIPLES : sept tests sur les memes donnees. En retenant
simplement "celui qui gagne", on retient du bruit environ une fois sur trois.

Un garde-fou n est RETENU que s il bat la base -- mediane superieure ET pas
davantage de fenetres ruinees -- sur les DEUX moities disjointes de la
periode, chacune jugee a part. Un garde-fou qui ne passe que sur une moitie
est ecrit "une seule" et compte comme du bruit, pas comme un demi-succes.

C est la cinquieme inversion de signe de cette session qui justifie cette
severite : sur le FVGLE comme sur le CSG, quatre axes sur quatre ont change
de signe d une fenetre a l autre. Un effet "net" sur une seule fenetre est le
comportement attendu du bruit, pas un indice.

## Ce que ces deux batteries ne peuvent PAS etablir

Elles ne diront pas si le robot est rentable : la question n est plus la.
Elles ne diront pas combien de jours il survit en direct -- le testeur n est
pas le direct, et le registre compte deja neuf facons dont ils divergent.
Elles ne diront rien du spread ni du swap reels de son courtier sur BTCUSD.
Et un pourcentage de quinzaines gagnantes mesure sur 2026 ne se transporte
pas a 2027 : c est une description du passe, pas une prevision.

---

# Pre-enregistrement : trois grilles x deux sorties (11 decembre 2026)

Ecrit AVANT d avoir lu un seul resultat de cette batterie.

## Pourquoi elle existe

Le proprietaire a demande deux choses le 11 decembre : relancer avec la V2G
corrigee -- celle du commit 57f277b, qui declare enfin ses six reglages -- et
mettre a l epreuve une idee de son cru : garder le panier JUSQU A LA BORDURE
OPPOSEE vaut-il mieux que son 80 / 20 a la mediane ?

Les 22 passes du matin ne pouvaient pas y repondre. Le binaire d alors ne
declarait pas InpSortiePartMed, et MT5 ignore en silence une cle qu un EA ne
connait pas. Les onze variantes tournaient donc TOUTES avec la meme sortie,
100 % a la bordure opposee, y compris celles censees porter son 80 / 20.

## Le plan, fige

  grilles (exposition totale)       sorties
    g1x3   x3 sur 6 crans  20.05      e1med   80 % mediane, reste bordure,
    g2x2   x2 sur 4 crans   0.49              SL a mi-chemin suiveur
    g3fix  lots fixes       2.06      e2bord  100 % bordure, pas de partiel,
                                              donc pas de runner

Six cellules croisees, plus refB et refC telles que publiees. Canal identique
partout : TF1, periode 80, dev 2.0, coupe-circuit 3000 $. Depot 10 000 $,
ticks reels, deux fenetres de quatre mois.

L ecart e1 - e2 a grille identique est attribuable a la SORTIE SEULE. C est
la seule quantite que cette batterie etablit proprement.

## Regle de decision, figee d avance

Une sortie n est retenue que si elle bat l autre sur les DEUX fenetres, sur le
net ET sans aggraver le drawdown. Celle qui ne gagne que sur une fenetre est
marquee du bruit, pas un demi-succes.

## Ce que cette batterie ne peut PAS etablir

1. Une confirmation hors echantillon complete. 2026.08-12 est BRULEE : c est
   la fenetre des sections 24 et 25, ou vivent le -5964 $ et l optimum c010.
   Une cellule positive sur les deux n aura ete confirmee qu UNE fois.
2. Une rentabilite. Les 95 cellules precedentes donnent 0 positive sur deux
   fenetres aveugles. Rien ici ne change cette base.
3. L effet de refB et refC. Elles changent trois couches a la fois -- lots,
   sortie, filtres -- donc elles ne sont comparables qu entre elles.
4. Un transfert a 2027. Deux fenetres de 2026 ne disent rien d une autre annee.
