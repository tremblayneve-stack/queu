# V MODEL v2.2 — ce que disent les simulations

Ces résultats viennent de **données synthétiques**, pas du NAS100 réel. Ils ne
disent pas si la stratégie gagne sur le vrai marché. Ils disent :

1. si la chaîne de mesure (EA → journaux → analyse) est fiable ;
2. comment se comporte la logique de la spécification, indépendamment du marché.

Reproduire : `python3 tools/vmodel22_sim.py run --synthetic --days 365 --seed 3 [--trend 10] [--young-free] --out DIR`
puis `python3 tools/vmodel22_analyze.py --shadow DIR/VMODEL22_shadow.csv --trades DIR/VMODEL22_trades.csv --decisions DIR/VMODEL22_decisions.csv`.

## Quatre années simulées (365 jours chacune)

| Monde | Touches suivis | Touches − HASARD (R brut, IC 95 %) | Setups armés | Trades | Espérance des trades (IC 95 %) |
|---|---|---|---|---|---|
| Marché aléatoire | 5 109 | +0,02 [−0,03 ; +0,08] | 39 | 9 | −0,16 R [−1,00 ; +0,76] |
| Tendances réalistes (10 pts/h) | 5 096 | +0,05 [−0,00 ; +0,11] | 37 | 3 | −1,00 R |
| Tendances + `InpYoungTouchConsumes=false` | 3 690 | +0,03 [−0,03 ; +0,08] | 204 | 27 | +0,39 R [−0,30 ; +1,12] |
| Aléatoire + `InpYoungTouchConsumes=false` | 3 855 | −0,00 [−0,06 ; +0,04] | 174 | 32 | +0,26 R [−0,28 ; +0,84] |

## Constats

**1. Le robot ne trade presque jamais.** 3 à 9 trades par an avec la lecture
stricte de la spécification. À ce rythme, il faudrait des décennies pour savoir
si la stratégie a un edge. Les trades réels ne suffiront jamais à l'évaluer : il
faut les trades fictifs (5 000 par an).

**2. La règle d'âge brûle 61 % des FVG.** Le prix revient souvent dans un FVG
dans les 4 bougies qui suivent sa création. Ce premier touch est refusé
(`AGE`) mais il consomme quand même le FVG, qui ne pourra plus jamais armer.
Avec `InpYoungTouchConsumes = false`, les armements sont multipliés par 5 et
les trades par 9, sans fabriquer d'edge en marché aléatoire.

**3. Un bon backtest peut être du pur hasard.** Dernière ligne du tableau :
marché 100 % aléatoire, et pourtant +0,26 R par trade sur 32 trades. L'IC
[−0,28 ; +0,84] montre que cela ne prouve rien. C'est exactement le piège que
l'analyse doit éviter.

**4. Il faut comparer au hasard, pas à zéro.** Dans un monde à fortes
tendances (contrôle positif, 40 pts/h), même des entrées au hasard gagnent
+0,32 R : avec une sortie à +2,2 R contre −1 R, il suffit que les mouvements
soient amples. Le robot y affiche +0,36 R net, qui semble excellent mais vaut
à peine mieux que le hasard. La référence HASARD est donc indispensable.

**5. Les trades d'une même journée ne sont pas indépendants.** Sur 12 années
aléatoires, un bootstrap trade par trade donnait 3 intervalles sur 12 excluant
0 (attendu : environ 1 sur 20). Avec un bootstrap par jour : 2 sur 20, ce qui
est compatible avec le hasard. L'analyseur rééchantillonne donc par jour.

**6. Le filtre Local ne contredit pas le setup** (hypothèse testée et
rejetée). Au moment d'un touch, 22,6 % des cas ont un score Local ≥ 48, contre
23,5 % pour des bougies au hasard.

**7. Quand des tendances existent, les scores les détectent.** Contrôle
positif : la corrélation entre le score Local et le résultat atteint ρ = 0,60
(p < 0,001, Bonferroni), avec des quintiles qui montent régulièrement. Le
filtre Local y est jugé UTILE. La mécanique des scores fonctionne ; reste à
savoir si le NAS100 réel a des tendances qu'elle peut exploiter.

**8. La limite de perte journalière ne protège rien.** 2,8 % au risque de
0,16 % par trade, c'est 17,5 R. Avec 7 trades maximum par jour, la pire journée
normale est −7 R. La limite ne peut être atteinte qu'en cas de gap ou de
glissement extrême. Pour qu'elle serve, il faudrait environ 1 % (≈ 6 R).

**9. Le spread coûte environ 0,07 R par trade** (1,5 pt pour un stop de
20 à 42 pts). Un edge doit dépasser ce seuil pour exister après frais.

## Filtre canal de régression (v2.22)

Sur les mêmes mondes simulés (365 jours, graine 3) :

| | Marché aléatoire | Tendances 10 pts/h |
|---|---|---|
| Touches avec ≥ 50 % du FVG hors canal | 22 % | 23 % |
| … dont côté du trade (extension) | 18 % | 20 % |
| … dont côté opposé (repli profond) | 3 % | 4 % |
| Setups armés par an (sans → avec filtre) | 39 → 18 | 37 → 20 |
| Trades par an (sans → avec filtre) | 9 → 4 | 3 → 3 |
| Effet mesuré sur le résultat | aucun (IC contient 0) | aucun (IC contient 0) |

**Lecture.** Un FVG hors du canal est presque toujours un FVG d'*extension* :
il se forme pendant une impulsion qui sort du canal. Les FVG de repli profond
sous le canal sont rares (3 à 4 %). Sur données synthétiques, le filtre n'a
aucun effet sur le résultat. C'est attendu : ces marchés n'ont pas de
structure qui relierait le canal au résultat. **Seules les vraies données du
NAS100 diront s'il aide.** En revanche, il divise par deux un nombre de trades
déjà très faible.

## Mode retour au canal (v2.3, mode par défaut)

365 jours simulés, graine 3. « Retours − HASARD » compare les retours dans le
canal (tous, armés ou non) à des entrées au hasard aux mêmes heures.

| Monde | Retours − HASARD (R brut, IC 95 %) | Trades / an | Espérance des trades (IC 95 %) |
|---|---|---|---|
| Marché aléatoire | −0,04 [−0,13 ; +0,05] | 277 | −0,10 R [−0,29 ; +0,09] |
| Le prix revient vers sa moyenne (faible) | **+0,16 [+0,06 ; +0,25]** | 323 | +0,10 R [−0,09 ; +0,28] |
| Le prix revient vers sa moyenne (fort) | **+0,42 [+0,32 ; +0,52]** | 360 | **+0,21 R [+0,04 ; +0,39]** |
| Tendances (10 pts/h) | −0,11 [−0,21 ; +0,00] | 244 | **−0,22 R [−0,41 ; −0,01]** |

**Lecture.**

- La chaîne de mesure marche aussi pour ce mode : pas d'edge sur le hasard,
  edge détecté quand le prix revient réellement vers sa moyenne.
- **Ce mode perd quand le marché tend.** C'est logique, et c'est la question
  clé pour le NAS100 réel : sur 5 minutes à 2 heures, revient-il plus souvent
  dans son canal qu'il ne s'en échappe ?
- **Il trade beaucoup plus** (250 à 360 trades par an contre 3 à 9 en
  continuation) : un an de données suffit pour conclure.
- La condition FVG (`OK`) ne fait pas mieux qu'un simple retour dans le canal
  (`SANS_FVG`) sur ces données synthétiques. C'est attendu, puisqu'elles n'ont
  pas de structure propre aux FVG. Sur le NAS100 réel, la comparaison
  `OK` / `SANS_FVG` du rapport tranchera.

## Timeframe du canal : M5, M10 ou M15 (v2.31)

365 jours simulés, graine 3, mode retour au canal.

| Monde | Canal | Retours − HASARD (IC 95 %) | Trades / an | Espérance des trades (IC 95 %) | TP1 droite | TP2 bande | Sorties au SL | Gagnants |
|---|---|---|---|---|---|---|---|---|
| hasard | M5 | +0,01 [−0,06 ; +0,08] | 518 | +0,00 [−0,13 ; +0,12] | 1,55 R | 3,52 R | 58 % | 40 % |
| hasard | M10 | −0,07 [−0,15 ; +0,02] | 351 | −0,00 [−0,19 ; +0,20] | 2,76 R | 5,90 R | 68 % | 29 % |
| hasard | M15 | −0,04 [−0,13 ; +0,05] | 277 | −0,10 [−0,29 ; +0,09] | 2,87 R | 6,11 R | 70 % | 28 % |
| retour vers la moyenne | M5 | **+0,09 [+0,02 ; +0,17]** | 524 | +0,09 [−0,04 ; +0,23] | 1,50 R | 3,36 R | 55 % | 44 % |
| retour vers la moyenne | M10 | **+0,13 [+0,06 ; +0,21]** | 362 | +0,13 [−0,04 ; +0,32] | 2,28 R | 4,91 R | 62 % | 37 % |
| retour vers la moyenne | M15 | **+0,16 [+0,06 ; +0,25]** | 323 | +0,10 [−0,08 ; +0,29] | 2,48 R | 5,28 R | 63 % | 37 % |
| tendance | M5 | −0,04 [−0,12 ; +0,03] | 479 | +0,07 [−0,07 ; +0,22] | 1,65 R | 3,63 R | 56 % | 43 % |
| tendance | M10 | −0,06 [−0,15 ; +0,05] | 310 | +0,02 [−0,19 ; +0,23] | 2,64 R | 5,58 R | 68 % | 30 % |
| tendance | M15 | −0,11 [−0,21 ; +0,00] | 244 | **−0,22 [−0,40 ; −0,02]** | 2,85 R | 6,11 R | 73 % | 24 % |

**Lecture.** Plus le canal est rapide, plus les objectifs se rapprochent du
stop (droite à 1,5 R en M5 contre 2,9 R en M15), plus il y a de gagnants et
moins de sorties au stop. Surtout, **le canal M5 ne perd plus en tendance** :
il s'adapte au lieu de lutter contre elle. En contrepartie, l'avantage mesuré
quand le prix revient vers sa moyenne est un peu plus faible. **M5 devient le
défaut** ; le backtest réel tranchera entre M5, M10 et M15.

## Version or (VModelGold.mq5)

365 jours d'or synthétique (environ 4 000 $, 5 j / 7, fermeture 16:25 NY),
canal M5, distances en ATR, tous les FVG.

| Monde | Retours − HASARD (R brut, IC 95 %) | Trades / an | Gagnants | Espérance des trades (IC 95 %) |
|---|---|---|---|---|
| Marché aléatoire | +0,00 [−0,06 ; +0,08] | 944 | 41 % | −0,00 R [−0,08 ; +0,09] |
| Le prix revient vers sa moyenne | **+0,09 [+0,04 ; +0,16]** | 999 | 47 % | +0,04 R [−0,03 ; +0,13] |
| Tendances | +0,00 [−0,06 ; +0,07] | 907 | 38 % | +0,00 R [−0,11 ; +0,09] |

Calibration sur 8 années aléatoires : écart moyen avec le HASARD −0,011 ±
0,009 R, soit aucun biais. Comme pour le BTC, presque chaque sortie du canal a
un FVG (15 à 77 retours `SANS_FVG` par an). La mesure de l'avantage marche ;
seul l'historique réel de l'or dira s'il existe.

## Ce qu'il faut faire maintenant

1. Compiler l'EA, le lancer en testeur sur NAS100.s (ticks réels, 1 an ou plus),
   mode signaux.
2. Exporter les bougies M1 de la même période et lancer `vmodel22_sim.py compare`
   pour vérifier que l'EA et le simulateur prennent les mêmes décisions.
3. Lancer `vmodel22_analyze.py` sur le `VMODEL22_shadow.csv` produit par l'EA :
   la ligne « touches − HASARD, apparié par heure » répond à la question de
   l'edge ; la section 2 dit quels filtres garder.
4. Décider de `InpYoungTouchConsumes` et de la limite journalière d'après ces
   mesures, sur une période, puis vérifier sur une autre.
