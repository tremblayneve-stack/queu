# Banc de l'indicateur « MTF LRC + VMC » de l'utilisateur (pre-enregistre le 23 decembre 2026, AVANT tout calcul)

Demande : a partir du Pine Script de l'utilisateur, un robot « solide » : quand le prix sort du canal
et qu'un point de couleur apparait, une position simple avec SL et TP ; lots fixes par couleur
(bleu 0,1, jaune 0,2, vert/rouge 0,3) ; tester plusieurs TF et alternatives.

## Ce que fait vraiment le script (lu ligne par ligne)

- Canal : `ta.linreg(close, 100, 0)` +/- 2 x `ta.stdev(close, 100)` (ecart-type du PRIX, pas des residus),
  sur 1, 3 et 5 min. `bot` = fermeture sous la ligne basse, `top` = au-dessus de la ligne haute.
- WaveTrend VMC (9, 12, 3) sur hlc3, sur 1, 3 et 5 min. Survente wt2 <= -60, zone chaude -45 a -60.
  Point vert : croisement wt1/wt2 vers le haut avec wt2 <= -60 (rouge : l'inverse au-dessus de 60).
- **Jaune** (achat) : prix sous le canal sur 2 TF, wt2 en zone chaude sur au moins 2 TF, aucune survente.
- **Bleu** (achat) : prix sous le canal sur les 3 TF, survente sur au moins 2 TF, aucun point vert.
  (Ce n'est PAS une divergence dans le code.)
- **Vert** (achat) : prix sous le canal sur les 3 TF, survente sur les 3, et un point vert sur une TF.
- Ventes : l'inverse au haut du canal (le « vert » de vente est le point rouge).
- Entree : machine a etats (une bougie de confirmation dans le sens ; sinon fermeture au-dela de la meche
  du point). SL = meche de la bougie du point, TP1 = 200 $ pour 0,08 lot, le reste suit un stop ATR.

**Repeinture** : sur un graphique 5 min, `request.security` en 3 min peut lire une bougie 3 min qui finit
APRES la bougie 5 min (une minute de futur), et `calc_on_every_tick` fait apparaitre / disparaitre des
points en direct. Le banc n'utilise QUE des bougies deja fermees : ses resultats peuvent etre moins
beaux que le testeur TradingView, c'est voulu.

## Moteur

`tools/banc_vmc.py`, prix PU Prime BTCUSD M1 (spread reel). Signal a la fermeture de la bougie de decision
(la plus grande TF du trio), entree a l'ouverture de la minute suivante, sorties minute par minute
(stop avant objectif), une position a la fois. Temoin : entrees au hasard meme heure, meme sens,
memes distances de SL et TP, meme duree max.

## Les 224 reglages

15 jeux de signaux :
- le script tel quel (1/3/5, canal 100) ;
- le script + **ta condition « canal 200 »** : le prix doit aussi etre sorti du canal 200 en M1, M3, M5, M15, M30 ou H1 ;
- le trio 1/3/5 avec un canal 200 ;
- les trios 5/15/30, 15/30/60, 30/60/240, avec un canal 100 ou 200.

x 2 entrees (machine a etats du script / directe apres le point) x 2 sens (**contrer** = comme
l'indicateur, achat au bas du canal / **suivre** = l'inverse) x 4 sorties :
X1 SL meche du point + TP 200 $ (le script) ; X2 SL meche + TP 2 R ; X3 SL 1 ATR + TP 2 ATR ;
X4 sortie apres 12 bougies, SL 2 ATR.

Pour chaque reglage, en plus : le resultat par couleur, et le resultat en dollars avec trois tailles
de lots : les tiennes (bleu 0,1 / jaune 0,2 / vert 0,3), egales (0,2), inversees (0,3 / 0,2 / 0,1).

## Regle de decision (identique aux autres bancs)

Etape 1 (2025) : PF > 1 avec au moins 50 trades, les 12 meilleurs en R total.
Etape 2 : RETENU seulement si les six criteres sont vrais : PF > 1 en 2025 et en 2026 ; bat le hasard
(t > 2) en 2025 et en 2026 ; PF > 1 en 2026 avec glissement 5 $ et spread x1,5 ; au moins 60 % de mois
positifs en 2026. Lots : on garde les tiens seulement s'ils font mieux que des lots egaux LES DEUX annees.

## Prediction (ecrite avant)

- Sens « contrer » (celui de l'indicateur, parier sur le retour) : perdant en M1-M5, comme toutes les
  idees de retour testees sur ce BTC (le spread de 17 $ pese lourd face a un TP de 200 $).
- 0 reglage retenu, au mieux 1 sur les trios lents (30/60/240).
- Tes lots par couleur : utiles seulement si le vert fait nettement mieux que le bleu et le jaune ;
  je prevois des couleurs a peu pres equivalentes (avant les 2 premiers mois : vert trop rare pour conclure).

## Resultats (23 decembre 2026) -- `docs/resultats/banc_vmc_20261223.json`

**Le script tel quel** (1/3/5, canal 100, machine a etats, sens de l'indicateur), 2025, environ 300 trades :

| sortie | PF | total | bleu | jaune | vert |
|---|---|---|---|---|---|
| X1 (le script : SL meche, TP 200 $) | 0,68 | -57 R | 194 trades, -0,21 R | 105, -0,15 R | 11, -0,07 R |
| X2 (TP 2 R) | 0,71 | -64 R | -0,23 | -0,12 | -0,70 |
| X3 (SL 1 ATR, TP 2 ATR) | 0,79 | -48 R | -0,12 | -0,19 | -0,45 |
| X4 (sortie au temps) | 0,90 | -15 R | -0,06 | -0,04 | +0,07 |

**Etape 1** : 28 reglages sur 224 a PF > 1 en 2025. PF median : 0,81 en « contrer » (sens de
l'indicateur, 14 reglages > 1), 0,92 en « suivre » (32 reglages > 1). Ta condition « canal 200 »
n'aide pas le sens de l'indicateur.

**Etape 2 : 0 retenu** (prediction : 0, au mieux 1 sur un trio lent). Le plus proche :

| reglage | 2025 | 2026 | stress 2026 | manque |
|---|---|---|---|---|
| 5/15/30 canal 200, entree directe, **suivre**, SL meche + TP 200 $ | 78 trades PF 1,62 t +1,7 | 88 PF 1,33 t +1,95, 8/12 mois | 1,20 | bat le hasard (t 1,7 et 1,95 < 2) |
| script + canal 200 en M5, direct, suivre, X4 | 126 PF 1,21 t +0,4 | 160 PF 1,17 t +0,6 | 1,04 | bat le hasard, mois positifs |
| 5/15/30 canal 100, direct, suivre, X4 | 57 PF 1,22 | 65 PF 1,14 | 1,08 | bat le hasard, mois |
| (9 autres) | | PF 0,68 a 1,04 en 2026 | | |

Voisins du plus proche (calcul ajoute apres, en « suivre ») : en 5/15/30 canal 200, 6 sorties sur 8
gagnent en 2026 mais seulement 4 sur 8 en 2025 ; 30 a 90 trades par an : trop peu pour conclure.

**Couleurs** (mediane sur toutes les cellules) : aucune couleur ne bat clairement les autres ;
le **jaune est le pire** dans les deux sens (-0,19 R en contrer, -0,32 R en suivre). Le vert est trop
rare (6 a 11 trades par an) pour etre mesure.

**Tes lots** (bleu 0,1 / jaune 0,2 / vert 0,3) : ils perdent MOINS que des lots egaux dans 96 cellules
sur 154 en 2025, mais seulement parce que les cellules sont perdantes et que tu mets le plus petit lot
sur le bleu, la couleur la plus frequente. Sur le reglage le plus proche (gagnant), les lots egaux
font mieux les deux annees (2025 : +949 $ contre +777 $ ; 2026 : +719 $ contre +640 $).

**Conclusion** : comme pour tous les bancs precedents, parier sur le retour (le sens de l'indicateur)
perd sur ce BTC ; suivre la sortie fait mieux, sans passer les criteres. Pas de robot construit.

## Famille 2 : autres logiques, autres TF, DIVERGENCES (pre-enregistre le 23 decembre 2026, AVANT le calcul)

Demande : « test autre chose, d'autre TF d'autre logique », puis « avec des divergences ».
Moteur : `tools/banc_vmc2.py` branche sur `tools/banc_methodes.py` (signal a la fermeture, entree minute
suivante, une position, temoin au hasard ; sorties E1 SL 1 ATR TP 2 ATR, E2 stop suiveur 2 ATR,
E3 sortie apres 12 bougies). TF : M5, M15, M30, H1, H4. Chaque reglage en suivre ET en contrer.

| famille | logique (sens « suivre ») |
|---|---|
| V_point | le point VMC seul sur UNE TF (croisement sous -60 ou -45) : achat |
| V_div | divergence sur les points : point vert plus bas que le precedent, wt2 plus haut : achat |
| **V_div_rsi** | divergence RSI 14 classique sur creux / sommets confirmes (k = 3 ou 5 bougies de chaque cote) |
| **V_div_wt** | la meme avec WaveTrend wt2 |
| **V_div_canal** | divergence WaveTrend ET le creux (sommet) est sorti du canal 100 : ton idee avec une vraie divergence |
| V_tendance | repli dans la tendance : canal qui monte, prix au-dessus du milieu, croisement WT sous 0 : achat |
| V_htf | pente du canal H4 (bougie fermee) + point VMC dans le meme sens |
| V_lrc_wt | sortie du canal 100 ou 200 avec l'elan WT dans le meme sens : on suit |

Les creux et sommets ne sont connus que k bougies apres (verifie par un test : couper les donnees ne
change aucun signal passe). 468 reglages. Meme regle de decision (12 meilleurs de 2025, six criteres).

**Prediction** : 0 retenu. Les divergences (parier sur le retournement) perdent en contrer comme en
suivre, au mieux autour de PF 1. Les meilleurs : V_tendance et V_lrc_wt en suivre sur M30 a H4.

## Famille 3 : divergence RSI + prix hors du canal -> retour au MILIEU (idee de l'utilisateur, pre-enregistre AVANT le calcul)

« Quand il y a une divergence sur le RSI et que le prix est hors du canal, ca pourrait fortifier les
chances de retourner au milieu du canal. » Moteur : `tools/banc_div_milieu.py`.

- Achat : creux confirme plus bas que le precedent (< 60 bougies), RSI 14 plus haut, creux SOUS la ligne
  basse du canal (100 ou 200, 2 ecarts-types). Vente : l'inverse.
- TP = **milieu du canal** a la confirmation. SL = derriere le creux + 0,25 ATR, ou 1 ATR. Sortie apres 96 bougies.
- 40 reglages : M5, M15, M30, H1, H4 x canal 100 / 200 x creux k 3 / 5 x 2 SL. Temoin au hasard
  (meme heure, meme sens, memes distances). Toutes les cellules rapportees en 2025 ET 2026 (pas de tri).

**Regle** : l'idee tient si au moins un reglage passe les six criteres ET que la majorite des 40 a un PF > 1
les deux annees (sinon le meilleur est de la chance).
**Prediction** : la divergence augmente la part de TP touches par rapport au hasard, mais pas assez pour
couvrir les pertes : majorite des PF sous 1, 0 reglage retenu.

### Resultats famille 2 (23 decembre 2026)

- Etape 1 : 114 reglages sur 468 a PF > 1 en 2025 (>= 50 trades). **Etape 2 : 0 retenu** : les 12 meilleurs
  de 2025 perdent TOUS en 2026 (PF 0,67 a 0,91), aucun ne bat le hasard en 2026.
- Divergences : la mediane des PF reste sous 1 (RSI 0,91 contrer / 0,97 suivre ; WaveTrend 0,82 / 1,03).
  Le meilleur reglage a divergence (WaveTrend M30 suivre, stop suiveur) : PF 1,23 en 2025, 0,84 en 2026.
- Prediction : juste pour le 0 retenu ; fausse pour V_tendance / V_lrc_wt (pas meilleurs que le reste).
- Resultats complets : `docs/resultats/banc_vmc2_20261223.json`.

### Resultats famille 3 : divergence RSI + hors canal -> milieu (23 decembre 2026)

- **1 reglage sur 40** a un PF > 1 les deux annees : M240 canal 100 k5 SL 1 ATR (PF 1,25 / 1,43), avec 3 et
  5 trades seulement : rien a conclure. La regle demandait la majorite : **l'idee ne tient pas**.
- Le TP au milieu est touche 34 % du temps en moyenne : pas plus que le hasard (t entre -3,5 et +1,6).
- Le meilleur de 2025 (M15 canal 200 k5 SL pivot : PF 1,48, 103 trades) fait 0,44 en 2026.
- Prediction : juste.

### Mois haussiers et mois baissiers (demande de l'utilisateur : « 2025 haussier, 2026 baissier »)

Chaque mois classe haussier ou baissier (cloture du mois au-dessus ou sous son ouverture). Les reglages
qui gagnaient en 2025 et perdent en 2026 perdent AUSSI dans les mois haussiers de 2026 (ex. divergence
RSI hors canal : PF 0,39 en mois haussiers 2026 ; repli dans la tendance contrer : 0,70). Ce n'est donc
pas la direction du marche qui explique l'echec, c'est le hasard de 2025. Ceux qui tiennent les deux
annees tiennent dans les deux sortes de mois : VMC 5/15/30 sens inverse (PF 1,20 a 2,03 dans les quatre
cases), Elan BTC M15 (1,06 a 1,54), CanalCassure M30 (1,08 a 1,41).

### Robot construit : `MQL5/Experts/Queu/VmcCassure.mq5` (magic 20261290, signaux seulement)

Le reglage le plus proche de passer (5/15/30, canal 200, sens inverse, entree directe, SL meche, TP 200 $,
sortie apres 96 bougies M30), lots fixes par couleur (egaux par defaut : mesure) ou risque %, objectif de
retrait. Mission : `docs/MISSION_CLAUDE_CODE_VMC_CASSURE.md`. Tests : `tools/tests/test_vmc_cassure.py`.
