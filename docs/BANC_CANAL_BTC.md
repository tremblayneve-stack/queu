# Banc canal BTC : protocole FIGE avant de voir les resultats

Ecrit le 18 decembre 2026, AVANT le premier lancement de la batterie.
Outil : `tools/banc_canal_btc.py`. Donnees : `docs/donnees/BTCUSD_M1.csv.gz` (PU Prime,
bougies M1 avec le spread reel de chaque minute, 2025-01-01 -> 2026-12-16).

## Etape 0 : le moteur doit reproduire MT5 (fait)

L'ancien moteur (`canal_excursions.strategie`) vendait au PLUS HAUT de la bougie de la TF du canal
quand elle touchait la ligne : il connaissait l'extreme de la bougie avant qu'il arrive. Sur les memes
prix PU Prime il donnait CanalContact M15 a PF 1,18 / 1,28 ; MT5 (section 68) donnait 0,86 / 0,89.
Tous les resultats « trop beaux » des sections S33 a S39 (stop suiveur, PF 2 a 2,8) en viennent :
**ils sont retires**.

Le nouveau moteur suit le prix minute par minute et entre au premier prix ou la ligne est touchee.
Calibrage contre les 8 cellules MT5 de la section 68 :

| cellule | fenetre | trades MT5 | trades banc | PF MT5 | PF banc |
|---|---|---|---|---|---|
| M15 base | 2025.04 | 700 | 696 | 0,86 | 0,85 |
| M15 base | 2026.04 | 699 | 696 | 0,89 | 0,94 |
| H1 base | 2025.04 | 156 | 147 | 0,98 | 1,09 |
| H1 base | 2026.04 | 170 | 163 | 1,02 | 1,03 |
| M15 suiveur | 2025.04 | 1 242 | 1 236 | 0,84 | 0,86 |
| M15 suiveur | 2026.04 | 1 224 | 1 212 | 0,83 | 0,87 |
| H1 suiveur | 2025.04 | 309 | 290 | 0,95 | 0,96 |
| H1 suiveur | 2026.04 | 343 | 335 | 0,86 | 0,91 |

7 sur 8 dans la tolerance (trades +/- 15 %, PF +/- 0,10). Le banc est **un peu optimiste**
(PF en moyenne +0,04 au-dessus de MT5) : tout PF du banc entre 1,00 et 1,05 compte comme ZERO.

## Etapes 1 a 4 (`--batterie`)

1. **Grille de base sur 2025** (choisir) : TF 15 / 30 / 60 / 240 x periode 60 / 120 / 200
   x SL 0,75 / 1 / 1,5 / 2 ATR = 48 cellules, TP a la mediane, une position, aucun renfort.
   Classement : ecart au temoin au hasard en ecarts-types (`ecart_t`), au moins 30 trades.
2. **Variantes sur les 3 meilleures bases de 2025** (17 chacune) : TP a 50 / 75 % du chemin,
   stop a l'entree a 0,6 ATR, suiveur 0,65/0,5 et 1/1, marge d'entree 0,25 / 0,5 ATR,
   blocage RSI >= 75 / 70, pente max 0,1 / 0,05 ATR par bougie, duree max 12 / 48 bougies,
   achats seuls, ventes seules, largeur 2,5 / 3.
3. **Confirmation 2026** des 5 meilleures cellules de 2025 (etapes 1 + 2), SANS rien changer.
4. **Robustesse** de ces 5 cellules.

## Criteres : une cellule est RETENUE seulement si TOUT tient

- PF > 1 en 2025 **et** en 2026 ;
- bat le temoin au hasard (meme heure, meme sens, memes distances, meme gestion) avec
  t > 2 en 2025 **et** en 2026 ;
- reste a PF > 1 en 2026 avec 5 $ de glissement a chaque entree et chaque stop, ET un spread x1,5 ;
- au moins 60 % de mois positifs en 2026 ;
- ses 4 voisines (periode x0,75 / x1,33, SL x0,75 / x1,33) sont aussi a PF > 1 en 2025.

Aucun reglage n'est ajuste apres avoir vu 2026. Si aucune cellule n'est retenue, la reponse est
« rien ne tient », et elle sera ecrite telle quelle.

## Ce que ce banc ne fait pas

- Il ne voit que 4 prix par minute : MT5 en ticks reels reste le juge final de toute cellule retenue.
- 2025 a ete regarde par les sections S33 a S39 avec l'ancien moteur : il n'est donc pas « vierge ».
  2026 est la seule annee de confirmation honnete, et une seule annee est peu.
- Plus de 100 cellules sont essayees : la meilleure de 2025 profite forcement un peu du hasard.
  C'est pour ca que 2026, les couts doubles et les voisines sont obligatoires.

## RESULTAT du premier lancement (18 decembre 2026) : RIEN NE TIENT

Fichier complet : `docs/resultats/banc_canal_btc_20261218.json`.

**Etape 1, 48 cellules sur 2025** : aucune ne bat le temoin au hasard a t > 2 (la meilleure : t = 1,9).
Sur 48 essais, c'est ce que le hasard seul produit. Les M15 perdent presque toutes (jusqu'a PF 0,82).
Les meilleures sont en H4, canal 200 (PF 1,65 a 1,84, mais 44 a 94 trades seulement).

**Etape 2** : sur les 3 meilleures bases, le blocage RSI >= 70 / 75 et la pente max montent la
meilleure a t = 2,2 sur 2025 (H4, canal 200, SL 0,75, RSI >= 70 : PF 2,35, 58 trades).

**Etape 3, confirmation 2026, sans rien changer** : les 5 candidats PERDENT tous.

| cellule | PF 2025 | PF 2026 | mois positifs 2026 |
|---|---|---|---|
| H4, canal 200, SL 0,75, RSI >= 70 | 2,35 | **0,75** | 3 / 11 |
| H4, canal 200, SL 0,75, RSI >= 75 | 2,00 | **0,62** | 4 / 11 |
| H1, canal 60, SL 1,5, pente max 0,05 | 1,20 | **0,76** | 1 / 12 |
| H4, canal 200, SL 1, RSI >= 75 | 1,99 | **0,66** | 4 / 11 |
| H4, canal 200, SL 0,75, pente max 0,05 | 1,88 | **0,47** | 3 / 11 |

Verdict : **aucune cellule retenue**. Ce que 2025 montrait etait propre a 2025. La famille
« entrer au contact de la ligne du canal, TP a la mediane, une position » ne donne pas d'avantage
stable sur le BTC de PU Prime. C'est coherent avec MT5 (section 68).

## Famille 2 : SUIVRE la sortie du canal (pre-enregistre le 18 decembre 2026, AVANT lancement)

Meme moteur, meme detection du contact, sens inverse : achat quand le prix touche la ligne HAUTE,
vente quand il touche la ligne BASSE (`'mode': 'cassure'`, `--famille cassure`).

1. Grille sur 2025 : TF 15 / 30 / 60 / 240 x periode 60 / 120 / 200 x 4 sorties = 48 cellules.
   Sorties : A = SL 1 ATR, TP 2 R ; B = SL 1,5 ATR, TP 3 R ; C = SL 1,5 ATR, pas de TP, stop suiveur
   (des 1 ATR de gain, a 1,5 ATR du meilleur prix) ; D = SL 1,5 ATR, pas de TP, sortie apres 12 bougies.
2. 13 variantes sur les 3 meilleures : marge de confirmation 0,25 / 0,5 / 1 ATR au-dela de la ligne,
   pente max, duree max 48, stop a l'entree a 1 ATR, achats seuls, ventes seules, largeur 2,5 / 3,
   heures de New York (16-23 h serveur) / d'Europe (9-16 h serveur).
3. et 4. : identiques a la famille 1 (5 candidats rejoues sur 2026 sans rien changer, glissement 5 $ +
   spread x1,5, voisines, mois positifs, temoin au hasard).

Criteres : EXACTEMENT ceux de la famille 1. Le banc etant un peu optimiste (+0,04 de PF en moyenne
contre MT5), un PF entre 1,00 et 1,05 compte comme zero.

Ce que je m'attends a voir, ecrit avant : la famille 1 perd surtout en M15, sans doute a cause du
spread (17 $ par aller-retour) ; si c'est le spread et pas le marche, l'inverse perdra aussi en M15.
Je m'attends donc a ce que la cassure ne tienne pas non plus, sauf peut-etre en H4.

## RESULTAT famille 2 (cassure), 18 decembre 2026 : RIEN NE TIENT, mais c'est mieux que la famille 1

Fichier : `docs/resultats/banc_canal_btc_cassure_20261218.json`.

- 2025 : 5 cellules sur 48 battent le temoin a t > 2 (contre 0 sur 48 pour la famille 1). Les meilleures
  sont en M15 / M30 avec le stop suiveur. Le H4 est le PIRE (contraire de ma prediction).
- 2026, sans rien changer :

| cellule | PF 2025 | PF 2026 | t 2026 | PF 2026 couts doubles |
|---|---|---|---|---|
| M15, canal 60, suiveur, heures 9-16 | 1,34 | 0,95 | +1,4 | 0,73 |
| M15, canal 60, suiveur, pente max 0,1 | 1,12 | 0,99 | +2,5 | 0,81 |
| **M30, canal 200, suiveur, pente max 0,1** | 1,35 | **1,08** | +1,5 | 0,99 |
| M15, canal 60, suiveur | 1,10 | 0,95 | +2,0 | 0,77 |
| M15, canal 60, suiveur, duree max 48 | 1,09 | 0,95 | +2,1 | 0,77 |

Verdict : **aucune cellule retenue**. La meilleure (M30, canal 200) gagne un peu en 2026 (PF 1,08, soit
environ 1,04 une fois l'optimisme du banc retire : zero selon la regle fixee), ne bat pas le hasard
a t > 2 en 2026, et passe sous 1 avec les couts doubles.

Ce qui est NOUVEAU : en M15, la cassure bat le hasard les DEUX annees (t = 2,0 a 2,5 en 2026) tout en
perdant de l'argent. Le signal contient donc un peu d'information sur la direction, mais moins que
ce que coute le spread. Ma prediction « la cassure perdra aussi en M15 a cause du spread » est
juste pour l'argent, fausse pour le signal.

## Familles 3 et 4 : les petites TF, M1 a M5 (pre-enregistre le 18 decembre 2026, AVANT lancement)

Demande du proprietaire : « pis si tu regardes les TF plus petites ? de 1M a 5m ».
Meme moteur, memes etapes, memes criteres que les familles 1 et 2.

- Famille 3 (retour a la mediane) : TF 1 / 2 / 3 / 5 x periode 60 / 120 / 200 x SL 1 / 1,5 / 2 / 3 ATR
  = 48 cellules, puis les 17 variantes de la famille 1.
- Famille 4 (on suit la sortie) : TF 1 / 2 / 3 / 5 x periode 60 / 120 / 200 x les 4 sorties A-D
  = 48 cellules, puis les 13 variantes de la famille 2.

Prediction ecrite avant : en M1, l'ATR du BTC est de l'ordre de 40 a 80 $ ; le spread de 17 $ en
represente donc 20 a 40 %. Je m'attends a ce que les deux familles PERDENT en M1 et M2 quel que soit
le reglage, et a ce que rien ne tienne en 2026. Le SL a 3 ATR est ajoute pour donner une chance au
retour a la mediane d'avoir des distances plus grandes que le spread.

## RESULTAT familles 3 et 4 (M1 a M5), 18 decembre 2026 : TOUT PERD, la prediction tient

PF sur 2025 des 48 cellules de base, par TF (plus bas / median / plus haut) :

| TF | retour a la mediane | on suit la sortie |
|---|---|---|
| M1 | 0,56 / 0,74 / 0,83 | 0,65 / 0,81 / 0,89 |
| M2 | 0,71 / 0,82 / 0,90 | 0,78 / 0,89 / 0,92 |
| M3 | 0,79 / 0,86 / 0,91 | 0,83 / 0,92 / 0,93 |
| M5 | 0,82 / 0,90 / 0,94 | 0,87 / 0,95 / 1,01 |

- 96 cellules : une seule atteint PF 1,01 (M5, on suit la sortie). Aucune n'est retenue.
- Plus la TF est petite, plus ca perd : c'est le spread (17 $) face a des mouvements de quelques dizaines
  de dollars. En M1, une position perd en moyenne 0,25 a 0,38 R.
- 2026 est PIRE que 2025 partout (M1 : PF 0,32 a 0,44). Explication : le BTC est passe d'environ
  93 000 $ a 45 000 $ ; ses mouvements en dollars ont rapetisse mais le spread est reste a 17 $, donc
  son poids a presque double.
- LIMITE DE LA METHODE vue ici : quand tout perd, « bat le hasard » ne veut plus rien dire. Les cellules M1
  battent le temoin a t = 15 a 30 parce que le temoin, avec des stops minuscules, paie le spread encore plus
  souvent. C'est pourquoi le verdict exige AUSSI PF > 1 ; aucune cellule M1 ne s'en approche.

## Famille 5 : la bascule de pente (idee du proprietaire, pre-enregistree le 18 decembre 2026, AVANT lancement)

Mot pour mot : « quand le canal est baissier que le prix sort par en haut ou bute en haut et que le canal
change pour etre haussier on ferme les short deja ouverts et on ouvre un long, et inversement ».

Regle codee (`'mode': 'bascule'`, `--famille bascule`) :
- a chaque fermeture de bougie de la TF, pente de la regression sur les bougies fermees ;
- la pente passe de negative a positive (zone morte `seuil` x ATR, 0 par defaut) -> on ferme la vente
  et on achete a l'ouverture de la minute suivante ; l'inverse vers le bas ;
- `cond` : 0 = la bascule suffit ; 1 = le prix doit avoir touche la ligne HAUTE (bascule vers le haut)
  ou BASSE (vers le bas) dans la bougie de la bascule ; 3 = dans l'une des 3 dernieres bougies.
  Si la condition manque, on ferme la position contraire sans en ouvrir ;
- sortie : la bascule suivante, ou un SL de 2 ATR (`sl`), ou aucun SL (`sl` = None, R compte en ATR).

1. Grille 2025 : TF 5 / 15 / 30 / 60 / 240 x periode 30 / 60 / 120 / 200 x cond 0 / 1 / 3 x SL aucun / 2 ATR
   = 120 cellules.
2. 6 variantes sur les 3 meilleures : zone morte 0,02 / 0,05 ATR, achats seuls, ventes seuls, SL 3 ATR, largeur 2,5.
3. et 4. : comme les autres familles. Le temoin : entree au hasard (meme heure, meme sens), sortie apres la
   MEME duree que le vrai trade.

Criteres : les memes. Prediction ecrite avant : une bascule de pente de regression arrive TARD (la pente
ne tourne qu'apres que le prix a deja beaucoup bouge) ; sur les petites TF elle va basculer tres souvent
et payer le spread a chaque fois. Je m'attends a des pertes en M5 / M15 et a un resultat proche de zero
en H1 / H4, sans rien de retenu.

## RESULTAT famille 5 (bascule de pente), 18 decembre 2026 : RIEN NE TIENT

- 120 cellules sur 2025 : 41 a PF > 1, mais 5 seulement battent le temoin a t > 2 (dont 2 avec 2 trades).
- La condition du proprietaire (« le prix a touche la ligne ») fait MOINS bien que la bascule seule :
  PF median 0,85 (touche dans la bougie) et 0,91 (dans les 3 dernieres) contre 0,96 sans condition.
- Les meilleures sont en M15 avec un canal court (30 bougies). En 2026, sans rien changer, elles perdent
  toutes : PF 0,82 a 0,89, 2 a 4 mois positifs sur 12.
- Ma prediction (pertes en M5 / M15, zero en H1 / H4) etait fausse dans le detail : 2025 etait meilleur
  en M5 / M15 et pire en H1 / H4. Elle etait juste sur le verdict.

## Famille 6 : deux canaux superposes (idee du proprietaire, pre-enregistree le 18 decembre 2026, AVANT lancement)

Mot pour mot : « une version qui trade juste quand 2 canaux sont pratiquement identiques [...] si le canal
P80 et P200 sont pratiquement poses a la meme place (ligne haut et ligne bas au meme niveau) on trade
normalement, quand un des 2 debalance on arrete de trader ».

Regle codee (`'jumeau': P2, 'accord': A`) : la methode de la famille 1 (contact de la ligne, TP a la
mediane, une position), et une entree n'est permise que si la ligne haute ET la ligne basse du 2e canal
(meme TF, periode P2) sont chacune a moins de A x la largeur du canal principal des siennes.

1. Grille 2025 : TF 1 / 5 / 15 / 60 x paires (80, 200), (60, 120), (120, 240) x accord 10 / 20 / 30 % ou
   SANS filtre (la meme cellule, pour comparer) x SL 1 / 2 ATR = 96 cellules.
2. Variantes sur les 3 meilleures : suiveur 1/1, stop a l'entree 0,6, achats seuls, ventes seuls, RSI >= 70.
3. et 4. : comme les autres familles, memes criteres.

Mesure ajoutee : pour chaque cellule, le filtre contre la MEME cellule sans filtre (R moyen par trade).
Prediction ecrite avant : le filtre choisit bien des moments de range, donc il devrait AMELIORER le R moyen
par trade par rapport a la meme cellule sans filtre ; mais comme la famille 1 perd en moyenne 0,05 a 0,1 R
par trade (le spread), je doute qu'il suffise a passer PF > 1 les deux annees.

## Famille 7 : les petites TF en fenetres de 2 mois (pre-enregistre le 18 decembre 2026, AVANT lancement)

Demande du proprietaire : « sur une annee complete c'est fort probable que rien ne soit positif [...]
rejoue sur 2 mois maximum pour les petites TF ».

`--fenetres` : 100 cellules (TF 1 / 2 / 3 / 5 ; retour a la mediane, on suit la sortie, deux canaux
80 / 200) jouees sur 2025-2026, puis decoupees en 12 fenetres de 2 mois.

Deux lectures, fixees avant :
1. **Combien de fenetres sont positives** pour chaque cellule. Une cellule positive sur une fenetre ne prouve
   rien : sur 100 cellules x 12 fenetres, des centaines de cases seront positives par hasard.
2. **La seule regle utilisable en vrai, « suivre le gagnant »** : a chaque fenetre, on prend la cellule qui a
   eu le meilleur PF sur la fenetre PRECEDENTE (au moins 30 trades) et on la joue sur la fenetre suivante, sans
   la regarder. C'est ce que ferait quelqu'un qui change de reglage tous les 2 mois.
   Critere : PF > 1 sur l'ensemble des 11 fenetres jouees ET au moins 7 fenetres sur 11 positives.

Prediction ecrite avant : beaucoup de cases positives (le hasard sur 2 mois), mais « suivre le gagnant »
ne fera pas mieux que zero : le meilleur reglage d'une periode courte ne reste pas le meilleur ensuite.

## RESULTAT famille 6 (deux canaux superposes), 18 decembre 2026 : RIEN NE TIENT

- Le filtre ameliore le R moyen dans 35 cellules sur 70 : une sur deux, comme une piece de monnaie.
  Ma prediction (« il ameliorera le R moyen ») est FAUSSE.
- Le seul endroit ou il semble aider : H1, canal 80 contre 200, accord 20 % (PF 2025 : 0,99 -> 1,56 et
  1,01 -> 1,50, mais 47 et 64 trades). Le protocole ne l'a pas envoye en 2026 (le classement par l'ecart au
  temoin a choisi des cellules M1 sans filtre, qui perdent toutes : voir la limite notee aux familles 3-4).
  Verification HORS protocole, faite apres coup et donc indicative : en 2026, ces cellules H1 PERDENT
  (PF 0,66 a 0,88, 2 a 3 mois positifs sur 10 a 12). L'effet de 2025 ne se reproduit pas.
- Correction de methode pour la suite : le choix de l'etape 1 doit exiger PF > 1 en plus de l'ecart au temoin.

## Le but du proprietaire : retirer avant la ruine (18 decembre 2026)

Message : « si on a une configuration qui fait du profit considerablement avant de finir par tout perdre,
ca me convient ». Mesure : `tools/retrait_avant_ruine.py`. Sur les vrais trades du banc, dans leur ordre
reel, ~300 departs differents ; on part de 1 000 $, on retire a l'objectif, la ruine est a 100 $.

| strategie (periode) | risque / trade | objectif | atteint | ruine | moyenne par essai |
|---|---|---|---|---|---|
| CanalContact M15 (2025-26, PF 0,86) | 5 % | x1,5 | 30 % | 67 % | -450 $ |
| CanalContact M15 | 10 % | x2 | 21 % | 78 % | -464 $ |
| retour M5, SL 2 (PF 0,88) | 10 % | x1,5 | 32 % | 67 % | -418 $ |
| cassure M30, canal 200 (2026 seul, PF 1,08) | 5 % | x1,5 | 67 % | 0 % | +223 $ |
| cassure M30, canal 200 (2026 seul) | 10 % | x2 | 44 % | 40 % | +63 $ |

Lecture : avec une strategie perdante, le retrait reussit parfois (20 a 38 % des essais) mais la MOYENNE par
essai reste tres negative, quel que soit le risque ou l'objectif : choisir quand s'arreter ne change pas le
signe d'une esperance negative. Seule la cassure M30 a une moyenne positive, et elle est elle-meme a la
limite (PF 1,08 sur le banc, soit environ 1,04 contre MT5) ; ses departs se chevauchent, donc les %
sont moins precis qu'ils n'en ont l'air.

## Famille 6 bis : deux canaux STRICTEMENT superposes (pre-enregistre le 18 decembre 2026, AVANT lancement)

Le proprietaire : « tu laisses trop de % similaire, il doit etre plus strict, les 2 doivent pratiquement etre
un par-dessus l'autre ». Accord 2 %, 3 % et 5 % de la largeur (au lieu de 10 / 20 / 30 %).
TF 1 / 5 / 15 / 60 x paires (80, 200), (60, 120), (120, 240) x SL 1 / 2 ATR, sur 2025 ET 2026 separement,
chaque cellule comparee a la MEME cellule sans filtre.
Critere : la cellule filtree a PF > 1 les deux annees, au moins 30 trades par annee, et fait mieux que la
meme cellule sans filtre les deux annees. Prediction : tres peu de trades ; le filtre strict ne passera pas
le critere des 30 trades en H1, et ne suffira pas a passer PF > 1 ailleurs.

## Famille 7 : resultats (18 decembre 2026)

100 cellules M1 a M5 (retour, cassure, deux canaux), 12 fenetres de 2 mois (1 200 cases).
- **70 cases sur 1 200** ont un PF > 1 avec au moins 30 trades (6 %) : ce qu on attend du hasard.
- **Suivre le gagnant** (prendre la meilleure cellule des 2 mois precedents, la jouer sur les 2 suivants) :
  **-190 R au total, 3 fenetres gagnantes sur 11**. Critere (PF > 1 au total ET 7 fenetres sur 11) : **echoue**.
  Le gagnant d une fenetre ne dit rien de la suivante (ex. PF 1,72 sur nov.-dec. 2025 -> 0,64 ensuite).
- Aucune cellule fixe n est positive sur l ensemble ; la meilleure (M5 p80 + jumeau 200 a 10 %, SL 2) : -52,6 R, 4 fenetres sur 12.
- Prediction verifiee : beaucoup de cases positives isolees, aucun moyen de les choisir a l avance.

Resultats : `docs/resultats/banc_canal_btc_fenetres_2mois_20261218.json`.

## Famille 6 bis : resultats -- deux canaux presque colles (18 decembre 2026)

Retour vers la mediane, accord 2 / 3 / 5 % de la largeur, paires 60/120, 80/200, 120/240, TF M1, M5, M15, H1,
SL 1 et 2 ATR : 72 cellules filtrees, chacune comparee a la meme sans filtre, 2025 et 2026 separement.

- **1 cellule sur 72** passe les trois criteres (PF > 1 les deux annees, >= 30 trades par an, mieux que sans
  filtre les deux annees) : M15, 120/240, accord 5 %, SL 1 ATR (52 trades, PF 1,60 en 2025 ; 41 trades, PF 1,07
  en 2026). Sur 72 essais, 1 a 4 passages sont attendus par hasard. Ses voisines ne tiennent pas en 2026
  (accord 3 % SL 2 : 0,82 ; accord 5 % SL 2 : 0,70 ; accord 2 % : 0,90 et 0,79) : **non retenue**.
- H1 : la prediction etait juste, 1 a 20 trades par an : on ne peut rien conclure.
- M1 et M5 : le filtre ameliore souvent le PF, mais tout reste tres perdant (PF 0,3 a 0,9) : le spread domine.
- Conclusion : meme tres strict, le filtre « deux canaux superposes » ne cree pas d avantage stable.

Resultats : `docs/resultats/banc_canal_btc_jumeaux_stricts_20261218.json`.

## Vitesse contre retrait (20 decembre 2026, demande du proprietaire)

Question : « un EA qui fait beaucoup de trades rapidement pour monter le solde et retirer avant la ruine ».
Mesure : vrais trades du banc (prix PU Prime, 2025-01 -> 2026-12-16, ordre reel), ~400 departs glissants
a 1 000 $, ruine a 100 $, retrait a x1,5. Outil : `tools/retrait_vitesse.py`.

| reglage | trades/jour | R moyen | meilleur risque | retrait | ruine | moyenne par depot |
|---|---|---|---|---|---|---|
| M1 retour | 113 | -0,48 | 20 % | 22 % | 78 % | -664 $ |
| M5 retour | 17 | -0,14 | 20 % | 38 % | 62 % | -424 $ |
| M15 retour (CanalContact) | 5 | -0,11 | 20 % | 43 % | 57 % | -360 $ |
| H1 retour | 1 | -0,11 | 20 % | 40 % | 58 % | -390 $ |
| M30 cassure (CanalCassure) | 2 | +0,08 | 5 % | 83 % | 0 % | +336 $ (delai median 31 j) |

**Plus il y a de trades, pire c est.** Chaque trade paie le spread de 17 $ : sur M1, il coute en moyenne
la moitie du risque. Avec un R moyen negatif, le moyen de maximiser la chance de retrait est de risquer
GROS sur PEU de trades (20 % ici), jamais l inverse ; meme ainsi la moyenne par depot reste negative.
Le seul reglage a moyenne positive est M30 cassure, et ses chiffres incluent 2025 (l annee qui l a choisi) :
a confirmer dans MT5 (`docs/MISSION_CLAUDE_CODE_CANAL_CASSURE.md`).
