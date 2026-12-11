# L ordre dans lequel tester, et pourquoi cet ordre

Ecrit le 2026-12-11 a la demande du proprietaire. Ce document ne contient
aucun resultat : c est une methode, pas un verdict.

Le depot compte **95 cellules de banc, 0 positive** sur le FVGLE et quatorze
idees tombees sur les deux robots. Cet echec n est pas du a la malchance : il
est du a l ORDRE dans lequel les choses ont ete testees. On a passe des mois
a regler des parametres avant d avoir etabli qu il y avait quelque chose a
regler.

---

## Le principe : les couches n ont pas le meme niveau de bruit

Un robot de grille se decompose en six couches. Chacune se mesure, mais avec
une precision tres differente :

| couche | ce qu on mesure | echantillons | taille de l effet |
|---|---|---|---|
| 1. le signal | une propriete du PRIX | des milliers | moyenne |
| 2. les couts | spread, swap, commission | exact, deterministe | **enorme** |
| 3. la taille | ruine ou survie | des dizaines | **enorme** |
| 4. les sorties | quand solder | des dizaines | grande |
| 5. les filtres | quand s abstenir | des centaines | petite |
| 6. les reglages | TF, periode, ecart | des centaines | **minuscule** |

**La regle qui decoule de ce tableau : tester dans cet ordre, jamais
l inverse.** Un effet minuscule (couche 6) ne se voit que si tout ce qui est
au-dessus est deja fixe ; sinon son signal est noye. Pire, l optimiser
fabrique une illusion : on choisit le reglage qui compense le mieux un defaut
des couches 2 ou 3, et cette compensation ne transfere pas.

C est exactement ce qui est arrive ici. Les sections 24, 25, 36 et 39 ont
balaye la couche 6 -- ecart, multiplicateur, largeur, unite de temps, periode
-- alors que la couche 3 ruinait le compte dans 43 a 47 % des cellules. On
reglait le carburateur d un moteur qui n avait pas d huile.

---

## Phase 0 : dire AVANT ce que "ca marche" veut dire

Pas "le net est positif". Un critere falsifiable, avec sa taille
d echantillon et son seuil :

- **l objectif**, dans les mots du proprietaire, pas dans les miens ;
- **la fenetre de decision** et les fenetres aveugles, nommees d avance ;
- **le seuil**, au-dessus du plancher de bruit du banc (0,05 R mesure) ;
- **ce qui ferait abandonner** l idee.

Sans la derniere ligne, ce n est pas un test, c est une recherche de
confirmation. Et l objectif compte : mesurer un net sur quatre mois quand le
proprietaire joue sur deux semaines repond a une question qu il ne pose pas.

## Phase 1 : y a-t-il un avantage BRUT, sans trader ?

La propriete du prix sur laquelle le robot parie, mesuree directement, sans
ordre, sans parametre de gestion, sans P&L.

Pour une grille de canal : **de combien le prix revient-il vers la mediane
apres avoir touche un bord ?** C est tout. Des milliers de touches, aucune
surface a surajuster, et une question qui a une reponse.

Pourquoi en premier : c est la mesure la moins chere, la plus abondante en
echantillons, et la seule ou le surajustement est structurellement
impossible. Si la reponse est zero, les cinq phases suivantes sont sans objet
et on a economise des mois.

## Phase 2 : cet avantage survit-il aux COUTS ?

Spread, swap, commission. Deterministe : pas de statistique, de
l arithmetique.

Cette phase doit venir avant tout reglage, car elle fixe la BARRE. Un
avantage brut de 2 spreads par touche et un swap de 3 spreads par nuit : on
arrete, et aucun reglage de TF n y changera rien. Le depot a deja paye cette
lecon deux fois -- le retour a la moyenne du BTC en M5 etait un avantage brut
reel, entierement mange par le spread ; et le swap reprend la moitie du gain
d unite de temps.

Exprimer l avantage en MULTIPLES DE SPREAD, jamais en dollars : les dollars
dependent de la taille, les spreads non.

## Phase 3 : la TAILLE -- ruine ou survie

Avec un avantage net etabli, quelle taille le convertit en esperance positive
sans ruiner le compte ?

C est ici que vit la martingale, et c est la couche la plus brutale :
l exposition de ce robot va de 0,06 a 20,05 BTC selon le reglage, soit un
facteur 334. Aucun filtre, aucune sortie, aucune periode ne compense un
facteur 334.

Ce qui se mesure ici n est PAS le net moyen : c est la **distribution**. Part
de fenetres ruinees, probabilite de ruine par unite de temps, et gain median
des fenetres gagnantes. Sur une martingale, la moyenne est tiree par la queue
et ne decrit aucune experience vecue.

Et un piege paye le 11 decembre : **les seuils exprimes en dollars absolus
doivent etre remis a l echelle quand la taille change.** Un coupe-circuit a
3 000 $ regle pour 20 BTC devient 25 000 points sur 0,12 BTC : il ne se
declenche jamais. On croyait mesurer le robot avec son frein ; on mesurait un
robot sans frein.

## Phase 4 : les SORTIES

Quand solder, et par quoi. Elles interagissent fortement avec la phase 3 :
retirer la sortie moche du CSG ruinait le compte en 22 jours, alors que la
meme sortie sur une grille plus petite ne change presque rien.

Donc apres la taille, jamais avant. Et appariees : meme taille, memes
fenetres, une sortie de difference a la fois.

## Phase 5 : les FILTRES

Les sept garde-fous, l alignement de tendance, les heures. Effets petits,
donc beaucoup d echantillons et une correction stricte.

Deux regles, toutes deux payees dans ce depot :

1. **Un filtre teste sur un robot ruineux n apprend rien.** Les sept
   garde-fous ont ete mesures le 11 decembre sur une grille qui liquidait le
   compte dans les onze variantes. Le resultat ne dit rien d eux.
2. **Compter ses comparaisons.** Sept filtres testes, et "le meilleur" est du
   bruit environ une fois sur trois. Un filtre n est retenu que s il tient
   sur deux moities disjointes, jugees a part.

## Phase 6 : les REGLAGES FINS

TF, periode, largeur, ecart, seuils. En dernier, et avec l attente explicite
que la plupart ne soient que du bruit.

Ce n est pas du pessimisme, c est mesure : sur ces deux robots, QUATRE axes
sur quatre ont change de signe d une fenetre a l autre ; la geometrie du
canal croisee TF x periode donne un Spearman de -0,07 entre fenetres, c est a
dire aucun rapport ; et la section 39 a produit 100 % de cellules positives
sur la fenetre de choix contre 0 % sur la fenetre neuve.

**Un reglage ne se "choisit" pas sur une fenetre. Il se montre insensible, ou
il n existe pas.** Un bon reglage est un plateau, pas un pic.

---

## Les regles qui traversent toutes les phases

**Pre-enregistrer.** Les valeurs, les fenetres et la regle de decision, par
ecrit, avant de lancer. Sinon le choix de la metrique devient un parametre de
plus, et le plus surajustable de tous.

**Trois fenetres au minimum.** Une pour explorer, qu on considere brulee pour
toujours, et deux aveugles jugees SEPAREMENT -- pas additionnees. Une cellule
positive sur la somme mais negative sur une des deux ne passe pas.

**Un controle dans chaque batterie.** Une cellule dont on connait deja le
resultat. S il ne sort pas, on ne conclut rien du reste. C est ce controle
qui a sauve la mesure du 11 decembre : la V2G sans garde-fou rendait
-9 771 $ la ou la V2 rendait -5 964 $, donc la V2G ne reproduisait pas la V2,
donc les onze variantes etaient illisibles.

**Verifier l identite de ce qui tourne, avant de lire un chiffre.** Dans ce
depot : lire `liste.csv`, et lire la banniere que l EA imprime a son
demarrage. Douze cellules ont ete perdues le 11 decembre parce que la grille
BTC tournait sur NAS100 en M5. La banniere est la seule preuve qui ne mente
pas : elle vient du robot lui-meme, pas d un fichier qu on croit a jour.

**Preferer une mesure sans P&L quand la question le permet.** Des milliers
d echantillons, aucun parametre, aucune surface a surajuster. La geometrie du
canal a ete mesuree en 23 secondes sur 30 combinaisons et 3 fenetres, la ou
le balayage en profit equivalent demande 90 passes et une heure.

**La direction de l effet compte plus que sa taille.** Un reglage qui rend
+30 000 $ sur une fenetre et -29 000 $ sur la suivante n est pas "a affiner" :
c est du bruit a forte variance, et c est le profil normal d un parametre
sans effet sur une martingale.

**Separer le journal du verdict.** Ce qui est mesure va au registre avec sa
date, sa fenetre et son nombre de cellules. Ce qui est devine reste dans la
conversation. Quatorze idees sont tombees ; aucune n est tombee deux fois,
parce qu elles sont ecrites.

---

## Ce que cet ordre dit de la suite, pour ces deux robots

La phase 1 vient d etre faite sur le CSG et elle est positive, faiblement :
le prix revient vers la mediane apres une touche de bord, et en M1 comme en
M2 ce retour garde le meme signe sur trois fenetres.

La phase 2 n a **jamais** ete faite sur BTCUSD : le swap et la commission de
son courtier sur ce symbole ne sont pas mesures. C est le prochain test, et
il est deterministe -- donc rapide, et sans aucun risque de surajustement.

La phase 3 n a jamais ete faite proprement non plus : les 22 passes du
11 decembre mesuraient un net sur quatre mois, pas une probabilite de ruine.

Le balayage TF x periode en profit appartient a la phase 6. Il est pret, mais
il est le MOINS prioritaire des tests disponibles, et les deux mesures
independantes dont on dispose -- la geometrie et les sections 36 et 39 --
disent deja que son resultat sera du bruit.
