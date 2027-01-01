# Rapport de recherche quantitative — refonte NAS et BTC

## Pour Jeremy — calibrage PU Prime du 24 decembre 2026

Compte d'abord en **demo PU Prime**. Commission posee a **0**. Spread BTC environ **17 $**, spread NAS lu dans le CSV. Lot minimum **0,01**, pas **0,01**. Les chiffres ci-dessous viennent de `python3 tools/calibrate_jeremy.py` sur les prix 2025-2026. Les fichiers 2024 PU Prime ne sont pas encore la : le chargeur les prendra tout seul des qu'ils s'appelleront `BTCUSD_M1_2024.csv.gz`, `BTCUSD_M5_2024.csv.gz` et `NAS100_s_M5_2024.csv.gz` dans `docs/donnees/`.

### Ce qu'il faut charger en demo, un EA par compte

| Compte | EA | Preset | Magic | Risque |
|---|---|---|---|---|
| BTC demo 1 000 $ | `Elan.mq5` | `Elan_BTCUSD_M15_demo1000.set` | 20261260 | 0,50 % |
| NAS demo 1 000 $, DD le plus bas | `ReplisNAS.mq5` | `ReplisNAS_NAS100_H1_demo1000.set` | 20261280 | 0,40 % |
| NAS demo 1 000 $, plus de trades | `Elan.mq5` | `Elan_NAS100_H1_demo1000.set` | 20261270 | 0,25 % |
| BTC demo 1 000 $, second modele | `VmcCassure.mq5` | `VmcCassure_BTCUSD_M30_demo1000.set` | 20261290 | 0,50 %, mode risque |
| NAS prop, un seul EA | `ReplisNAS.mq5` | `ReplisNAS_NAS100_prop.set` | 20261281 | 0,40 % |
| BTC recolte 500 $ | `Elan.mq5` | `Elan_BTCUSD_M15_recolte500.set` | 20261261 | 2,00 % |

`InpTradeEnabled` reste **false** tant que la demo n'a pas ete verifiee dans le testeur. Pour trader la demo : le passer a true, compte demo seulement.

VmcCassure est un robot **BTC**, pas NAS. Ne pas le mettre sur un challenge NAS.

### Lot minimum sur 1 000 $

| EA | Perte mediane a 0,01 lot | En % de 1 000 $ | A 0,50 % de risque |
|---|---|---|---|
| Elan BTC, stop 3 ATR M15 | 6,76 $ | 0,68 % | le budget est 5 $ : **la plupart des trades sont refuses** (399 sur 549) |
| VmcCassure | environ 5,7 $ | 0,57 % | 96 trades sur 166 refuses a 0,50 % |
| Elan NAS, stop 1 ATR H1 | 0,80 $ | 0,08 % | le lot peut monter au-dessus de 0,01 |
| ReplisNAS, stop 3 ATR H1 | 2,40 $ | 0,24 % | faisable ; a 0,25 % quelques stops larges sont refuses |

Sur 1 000 $, le risque **minimum reel** d'Elan BTC n'est pas 0,25 % : a 0,25 % presque rien ne passe. Le plus petit risque qui trade encore souvent est environ **0,75 % a 1,0 %**, et le drawdown monte alors a 7,7 % puis 15,0 %. Pour le DD le plus bas en acceptant de sauter les stops trop larges : **0,50 %**, DD mesure 6,1 %, seulement 150 trades pris.

Courbes 1 000 $, lot 0,01, 2025-2026 :

| EA | Risque | Fin | DD max | Pire jour | Trades pris / refuses |
|---|---|---|---|---|---|
| ReplisNAS | 0,40 % | 1 035 $ | **2,4 %** | -0,7 % | 160 / 2 |
| ReplisNAS | 0,50 % | 1 047 $ | 3,6 % | -1,0 % | 162 / 0 |
| Elan NAS | 0,25 % | 1 086 $ | 4,9 % | -0,9 % | 485 / 2 |
| Elan BTC | 0,50 % | 1 061 $ | 6,1 % | -1,3 % | 150 / 399 |
| VmcCassure | 0,50 % | 1 042 $ | 2,5 % | -0,9 % | 70 / 96 |

### Prop firm NAS

Aucun des deux modeles NAS ne passe un challenge +8 % de facon fiable dans le Monte Carlo (3 000 tirages, fenetres de 250 trades, echec a -5 % jour ou -10 % total) :

| EA | Risque | P(challenge +8 %) | P(echec DD) | P(challenge +10 %) |
|---|---|---|---|---|
| ReplisNAS | 0,40 % | 0 % | 0 % | 0 % |
| ReplisNAS | 0,50 % | 0 % | 0 % | 0 % |
| Elan NAS | 0,40 % | 20 % | 3 % | 2 % |
| Elan NAS | 0,50 % | 33 % | 29 % | 7 % |

ReplisNAS est le bon candidat **apres** un compte finance, parce que le DD reste petit. Il est trop lent pour un challenge +8 %. Elan NAS a 0,50 % passe parfois, et echoue aussi souvent par le drawdown. **Ne pas acheter un challenge sur ces chiffres.**

Les presets prop coupent a 4 % de perte du jour et 8 % de DD total, refusent le spread au-dela de 350 points, et ferment a 22:00 serveur si `InpAllowOvernight=false`.

### Recolte BTC, depot 500 $, objectif +250 $

Monte Carlo 5 000 cycles, lot 0,01, spread et swap inclus. Un cycle s'arrete a +50 %, a la ruine, ou apres 400 trades. Les jours medians du bootstrap ne sont pas des jours calendaires fiables : le tableau donne les trades medians jusqu'au +50 %.

Elan BTC sans filtre, ruine = -50 % (250 $) :

| Risque | P(toucher 750 $ avant 250 $) | P(ruine -50 %) | EV par cycle | Trades medians si succes |
|---|---|---|---|---|
| 1,5 % | 46 % | 0 % | +123 $ | 173 |
| **2,0 %** | **58 %** | **0 %** | **+158 $** | **178** |
| 2,5 % | 67 % | 0,4 % | +186 $ | 152 |
| 3,0 % | 76 % | 2,4 % | +209 $ | 132 |

Avec ruine = -100 % (0 $), a 2,0 % : meme taux de succes 58 %, ruine observee 0 % dans ces 400 trades. Le risque le plus bas qui atteint **au moins 50 % de cycles gagnants** avec une esperance positive est **2,0 %**.

Filtrer Elan pour ne garder que le regime range fait passer le seuil a 1,5 % (53 % de succes), mais ce filtre n'est pas dans l'EA livre : il reste une mesure, pas un preset.

VmcCassure a 2,0 % donne 84 % de succes dans le banc Python. C'est plus beau qu'Elan, et moins solide : 166 trades seulement, et le preset d'origine en lots fixes 0,20 est inutilisable sur 500 $. Le preset de recolte recommande reste **Elan a 2,0 %**. Vmc est le second essai, en demo, avec `VmcCassure_BTCUSD_M30_recolte500.set`.

Quand l'equite touche 750 $ ou 250 $, l'EA ferme et s'arrete. Pour repartir apres un retrait : `InpRepartir=true`, puis le remettre a false.

### Magics

Les collisions `20261160` et `20261170` sont separees : `VModelBTC_Trail` passe a **20261161**, `VModelGold` a **20261171**. Les presets de recolte et prop utilisent des magics neufs, distincts des presets demo.

## Canal et martingale — balayage 2025 / 2026

Script : `python3 tools/sweep_canal_martingale.py`. Resultats : `docs/resultats/canal_martingale_20261224.json`.

Regles du moteur : canal sur bougies de TF **deja fermees** ; execution M5 ; dans une meme bougie le renfort adverse passe avant la sortie ; spread PU Prime ; swap BTC ; commission 0 ; lot arrondi a 0,01. La reclaim et la cassure n'entrent qu'a l'ouverture **suivante**.

Balayage 2025, une couche : 288 cellules (TF 15/30/60/240, periodes 20/34/50/100, canaux linreg/donchian/keltner, entrees touche/reclaim/cassure, sorties mediane/bande opposee). 60 cellules ont PF > 1 sans ruine. Les meilleures sont des retours vers la bande opposee.

Puis 512 variantes de martingale : multiplicateurs 1,0 / 1,3 / 1,5 / 2,0, plafonds 1/3/4/6, ecart 0,5 ou 1 ATR, filtre de regime ou non. Compte 500 $.

| Config choisie sur 2025 | 2025 PF / net / DD | 2026 | Cycle 2026 +50 % avant -50 % |
|---|---|---|---|
| M30 keltner 100, reclaim, 3 couches, regime | 1,31 / +1 199 $ / 35 % | PF 0,52, ruine | 0 % succes, EV -256 $ |
| H1 keltner 100, reclaim, 1 couche, regime | 1,20 / +269 $ / 34 % | PF 0,58, ruine | 0 % succes, EV -254 $ |
| H1 linreg 50, reclaim, 1 couche | 1,20 / +436 $ / 41 % | PF 0,37, ruine en 34 jours | 0 % succes, EV -251 $ |
| Grille type demo, 6 couches, lot 0,05 | PF 0,79, ruine | ruine en 4 jours | EV 2026 -321 $ |

Aucune martingale du balayage n'a une esperance de cycle positive en 2026. NAS : les meilleures cellules 2025 restent perdantes en 2026 (PF 0,79 a 0,86).

| Moteur, recolte 500 $ | P(750 $ avant 250 $) | EV par cycle |
|---|---|---|
| Elan BTC, risque 2 % | **58 %** | **+158 $** |
| Meilleur canal choisi sur 2025 | **0 %** en 2026 | **-251 $ a -256 $** |
| Grille demo approximee | 0 % en 2026 | **-321 $** |

Le canal peut gagner en 2025 et ruiner en 2026. La martingale n'ameliore pas l'esperance avant la ruine. Pour la recolte 500 $, Elan BTC a 2 % reste devant. Presets `CanalMartingaleCalib_BTC_*.set` : NON RETENU, magics 20261330 et 20261331, trading eteint.

## Ecarts elargis entre renforts

Second balayage : `docs/resultats/canal_martingale_wide_20261224.json`, 2 880 cellules 2025. Ecarts ATR 0,5 a 4,0 ; ecart progressif ×1,5 ou ×2,0 par couche ; ecarts fixes BTC 500 a 3 000 $. Meme discipline : canal ferme, M5, renfort adverse avant la sortie, spread, swap, lot 0,01. Choix sur 2025, lecture 2026 separee. Compte 500 $, cible 750 $, ruine 250 $.

Les cinq meilleures esperances 2025 sont toutes des ecarts fixes en dollars, souvent 1 500 ou 3 000 $, avec 3 a 6 couches. En 2025 elles enchainent les cycles. En 2026 elles ruinent toutes.

| Famille, champion 2025 | 2025 PF / EV cycle | 2026 PF / net | 2026 P(750 avant 250) | Jours avant ruine 2026 | EV 2026 |
|---|---|---|---|---|---|
| Dollar 1 500 $, 6 couches, mult 2,0 | 6,52 / +617 $ | 0,35 / -377 $ | 0 % | 27 | -377 $ |
| Dollar 3 000 $, 6 couches, mult 1,5 | 1,92 / +372 $ | 0,30 / -269 $ | 0 % | 27 | -269 $ |
| ATR 4,0, 6 couches | 1,41 / +315 $ | 0,30 / -346 $ | 0 % | — | -346 $ |
| Progressif, base 2 ATR, pas ×1,5 | 1,19 / +310 $ | 0,62 / -254 $ | 0 % | — | -254 $ |
| Elan BTC, risque 2 % | — | — | **58 %** | — | **+158 $** |

Sur la meilleure base une couche de 2025, avec 4 couches et mult 1,5, l'ecart plus large retarde la ruine sans l'eviter : ecart 0,5-1 ATR ruine en 5 jours en 2026 ; 1,5-4 ATR en 11 jours ; progressif en 11 jours ; dollar 3 000 $ en 26 jours. Toutes finissent a -50 %, EV negative.

NAS, renforts a 1 / 2 / 4 ATR : 2026 reste perdant (PF 0,61 a 0,82). L'ecart 4 ATR reduit la perte (-72 $ contre -252 $ a 1 ATR) mais ne cree pas d'esperance positive.

Elargir l'ecart donne plus d'air a la grille. Cela ne suffit pas a survivre a 2026, et cela ne bat pas Elan BTC pour la recolte. Les presets restent NON RETENU. `CanalMartingaleCalib.mq5` accepte maintenant `InpSpacingDollar` et `InpStepMult` pour rejouer ces ecarts en demo, trading eteint.

## CANAL_SCALP_GRID_V2 — ecart ATR contre ecart en %

Calibrage de l'EA reel `MQL5/Experts/Crib/CANAL_SCALP_GRID_V2.mq5`, pas de la grille multiplicative des deux sections precedentes. Script : `python3 tools/calib_csg_v2.py`. Chiffres : `docs/resultats/canal_scalp_grid_v2_calib_20261224.json`.

Regles reprises de l'EA : canal de regression lineaire, deviation 2,0, ecart-type de population ; premiere entree sur touche de la bande exterieure ; un seul sens ; au plus 6 positions ; lots 0,01 puis +0,01, et en comparaison 0,01 fixe ; tolerance de touche 0,15 ATR ; un ajout par bougie de la TF du canal ; partiel 80 % a la mediane puis runner avec SL a un quart de largeur du canal ; spread PU Prime bougie par bougie ; swap BTC, triple le vendredi ; commission 0. Le canal est lu sur la derniere bougie de TF **deja fermee**. L'EA live inclut la bougie en cours ; ici elle est exclue.

Compte 500 $. Ruine a 250 $. Recolte a 750 $. Grille 2025 : 6 000 cellules (TF M1/M5/M15/M30/H1, periodes 30/60/120/200, ecarts ATR 0,5 a 3,0 et ecarts 0,5 % a 3,0 %, declencheurs touche/cloture/direct, sorties mediane 80, mediane 100, cible 1 $ ou 2 $ par 0,01 lot, bande opposee, lots croissants ou plats). Choix sur 2025, lecture 2026 separee. 87 cellules ne ruinent pas en 2025. Les 87 ont ete relues en 2026.

### Baseline demandee

M1, periode 120, 0,5 ATR, lots +0,01, 6 positions, renfort sur touche, sortie 80 % mediane, sans filtre de regime.

| Annee | n | Gagnants | Perdants | Winrate | Pic cloture | Pic MTM | Min | Final | PF | Net | Ruine | P(750 avant 250) | EV cycle | Cycles |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025 | 170 | 133 | 37 | 78,2 % | 842 $ (2025-01-04) | 843 $ (2025-01-04) | 217 $ | 217 $ | 0,81 | -283 $ | 2025-01-06 | 50 % | -142 $ | 2 |
| 2026 | 40 | 24 | 16 | 60,0 % | 500 $ (2026-01-01) | 501 $ (2026-01-01) | 250 $ | 250 $ | 0,25 | -250 $ | 2026-01-02 | 0 % | -250 $ | 1 |

La baseline touche 750 $ le 4 janvier 2025, puis ruine le 6 janvier. En 2026 elle ruine le 2 janvier.

### Meilleures cellules ATR choisies sur 2025

| Config 2025 | 2025 n / winrate / PF / net / ruine | 2025 pic cloture / pic MTM / min | 2025 recolte | 2026 n / winrate / PF / net / ruine | 2026 pic cloture / pic MTM / min / final | 2026 recolte |
|---|---|---|---|---|---|---|
| H1 p120, 0,5 ATR, touche, cible 1 $, lots +0,01 | 1429 / 99,9 % / 9150 / +2698 $ / non | 3198 $ (2025-12-30) / 3198 $ / 311 $ | 100 %, EV +254 $, 10 cycles | 44 / 97,7 % / 0,27 / -253 $ / 2026-01-14 | 594 $ (2026-01-13) / 608 $ (2026-01-14) / 247 $ / 247 $ | 0 %, EV -253 $, 1 cycle |
| H1 p120, 0,5 ATR, direct, cible 1 $, lots +0,01 | 1456 / 99,9 % / 9145 / +2697 $ / non | 3197 $ (2025-12-30) / 3197 $ / 393 $ | 100 %, EV +254 $, 10 cycles | 46 / 97,8 % / 0,28 / -251 $ / 2026-01-14 | 595 $ (2026-01-13) / 610 $ (2026-01-14) / 249 $ / 249 $ | 0 %, EV -251 $, 1 cycle |
| H1 p120, 3,0 ATR, cloture, cible 2 $, lots plats | 603 / 99,5 % / 122 / +1402 $ / non | 1902 $ (2025-12-30) / 1903 $ / 338 $ | 100 %, EV +253 $, 5 cycles | 38 / 97,4 % / 0,26 / -270 $ / 2026-02-02 | 597 $ (2026-01-28) / 602 $ (2026-01-30) / 230 $ / 230 $ | 0 %, EV -270 $, 1 cycle |

La cible 1 $ par 0,01 lot gagne presque chaque panier de 1 $ a 15 $, puis un seul panier perd environ 250 $ a 350 $. Le PF 2025 est enorme parce que la perte unique de 2025 est petite. En 2026 cette perte unique arrive en janvier.

### Meilleures cellules en % choisies sur 2025

| Config 2025 | 2025 n / winrate / PF / net / ruine | 2025 pic cloture / pic MTM / min | 2025 recolte | 2026 n / winrate / PF / net / ruine | 2026 pic cloture / pic MTM / min / final | 2026 recolte |
|---|---|---|---|---|---|---|
| H1 p60, 3,0 %, cloture, bande opposee, lots plats | 252 / 71,0 % / 1,49 / +1077 $ / non | 1577 $ (2025-12-31) / 1578 $ / 340 $ | 100 %, EV +280 $, 3 cycles | 15 / 53,3 % / 0,22 / -253 $ / 2026-01-30 | 515 $ (2026-01-04) / 519 $ / 247 $ / 247 $ | 0 %, EV -253 $, 1 cycle |
| M30 p120, 3,0 %, cloture, bande opposee, lots plats | 239 / 69,9 % / 1,44 / +917 $ / non | 1417 $ (2025-12-31) / 1418 $ / 340 $ | 100 %, EV +279 $, 3 cycles | 22 / 63,6 % / 0,44 / -272 $ / 2026-02-05 | 515 $ (2026-01-04) / 520 $ / 228 $ / 228 $ | 0 %, EV -272 $, 1 cycle |
| M15 p200, 3,0 %, cloture, mediane 80, lots +0,01 | 452 / 69,5 % / 1,57 / +1044 $ / non | 1779 $ (2025-11-21) / 1786 $ (2025-10-11) / 353 $ | 100 %, EV +277 $, 4 cycles | 45 / 71,1 % / 0,46 / -265 $ / 2026-02-06 | 587 $ (2026-01-28) / 593 $ / 235 $ / 235 $ | 0 %, EV -265 $, 1 cycle |

### Ce qui survit a 2026, sans passer la regle

Parmi les 87 survivantes 2025, deux comptes ne sont pas ruines a la fin de 2026. Aucune des 87 n'a a la fois P(750 avant 250) >= 50 % et une esperance de cycle positive.

| Config | 2025 n / winrate / PF / net | 2025 pic cloture / min / final | 2026 n / winrate / PF / net | 2026 pic cloture / pic MTM / min / final | 2026 recolte |
|---|---|---|---|---|---|
| M15 p200, 3,0 %, cloture, mediane 80, lots plats | 452 / 65,7 % / 1,08 / +154 $ | 871 $ (2025-06-27) / 402 $ / 654 $ | 477 / 69,6 % / 0,95 / -100 $ | 756 $ (2026-07-13) / 757 $ (2026-07-02) / 273 $ / 400 $ | 50 %, EV -3 $, 2 cycles |
| M15 p200, 3,0 %, cloture, mediane 100, lots plats | 452 / 65,7 % / 1,07 / +149 $ | 865 $ (2025-06-27) / 402 $ / 649 $ | 477 / 69,6 % / 0,94 / -104 $ | 754 $ (2026-07-13) / 756 $ / 273 $ / 396 $ | 50 %, EV -4 $, 2 cycles |

Le taux de 50 % vient d'un cycle gagne puis d'un cycle ruine. L'esperance reste negative. Le compte continu finit 2026 vers 400 $, sous le depot.

Filtres sur la meilleure cellule ATR 2025 : le stop panier a 20 $ ou 100 $, et le filtre de regime D1, font ruiner cette cellule des 2025. Ils ne creent pas de survie 2026.

**Verdict CANAL_SCALP_GRID_V2 : NON RETENU.** Aucun preset. L'ecart en % et l'ecart ATR plus large retardent parfois la ruine. Ils ne donnent pas, hors echantillon 2026, une recolte +50 % avant -50 % avec esperance positive. Elan BTC a 2 % reste la reference de recolte sur ces fichiers : 58 % et EV +158 $.

## CANAL_SCALP_GRID_V2 — lots ×3, compte 2 000 $

Script : `python3 tools/calib_csg_v2_x3.py`. Chiffres : `docs/resultats/canal_scalp_grid_v2_x3_2000_20261224.json`.

Lots demandes : 0,01 puis ×3, soit 0,01 / 0,03 / 0,09 / 0,27 / 0,81 / 2,43. La formule de l'EA, avec `InpLotIncrement=0,01` et `InpLotMult=3`, donnerait 0,01 / 0,06 / 0,27. La suite demandee correspond a `InpLotIncrement=0` et `InpLotMult=3`. Plafonds testes : 4, 5 et 6 positions, soit 3, 4 et 5 renforts.

Compte 2 000 $. Deux ruines : -50 % a 1 000 $, et wipe a 0 $ ou stop-out. Recolte a 3 000 $. Les journaux du testeur du depot sont en levier 1:100. Un ajout est refuse si la marge depasse l'equite. Le stop-out est suppose a 50 % de niveau de marge, defaut MT5 : le niveau PU Prime n'est pas dans les fichiers. Spread, swap, commission 0, canal sur bougie fermee, execution M1.

Grille 2025 : 9 000 cellules. 369 ne touchent pas 1 000 $ en 2025. Les 369 ont ete relues en 2026. Choix des tableaux ci-dessous : meilleures esperances de recolte -50 % sur 2025, puis lecture 2026.

### Baseline ×3

M1, periode 120, 0,5 ATR, touche, mediane 80, 6 positions, lots ×3.

| Annee | Regle | n | Gagnants | Perdants | Winrate | Pic cloture | Pic MTM | Min | Final | PF | Net | Date ruine |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025 | -50 % | 170 | 135 | 35 | 79,4 % | 5 072 $ (2025-01-04) | 5 146 $ (2025-01-04) | 966 $ | 966 $ | 0,90 | -1 034 $ | 2025-01-06 |
| 2025 | wipe | 252 | 193 | 59 | 76,6 % | 5 072 $ (2025-01-04) | 5 146 $ (2025-01-04) | 4 $ | 4 $ | 0,84 | -1 996 $ | pas a 0 $, compte a 4 $ |
| 2026 | -50 % | 38 | 27 | 11 | 71,1 % | 2 000 $ (2026-01-01) | 2 010 $ (2026-01-01) | 905 $ | 905 $ | 0,32 | -1 095 $ | 2026-01-02 |
| 2026 | wipe | 204 | 127 | 77 | 62,3 % | 2 000 $ (2026-01-01) | 2 010 $ (2026-01-01) | 4 $ | 4 $ | 0,53 | -1 996 $ | pas a 0 $, compte a 4 $ |

| Annee | Recolte 3 000 avant 1 000 | Recolte 3 000 avant wipe |
|---|---|---|
| 2025 | 50 %, EV -258 $, 4 cycles | 67 %, EV -469 $, 3 cycles |
| 2026 | 0 %, EV -1 095 $, 1 cycle | 0 cycle decide : le compte finit a 4 $ sans toucher exactement 0 $ |

### Meilleures cellules ATR choisies sur 2025

Les trois premieres sont M5, periode 60, 3,0 ATR, renfort sur cloture.

| Config | 2025 -50 % | 2026 -50 % | 2026 wipe | Recolte 2026, 3 000 avant 1 000 | Recolte 2026, 3 000 avant wipe |
|---|---|---|---|---|---|
| 6 positions, mediane 80 | 4 584 paniers, 80,4 %, PF 1,77, +12 380 $, pic 15 503 $ le 2025-10-17, min 1 936 $, pas de ruine | 231 paniers, 82,3 %, PF 0,30, -1 101 $, pic 2 216 $ le 2026-01-18, min 899 $, ruine 2026-01-19 | 680 paniers, min 3 $, final 3 $ | 0 %, EV -1 101 $, 1 cycle | 0 cycle, compte a 3 $ |
| 6 positions, mediane 100 | 4 585 paniers, 80,2 %, PF 1,77, +12 327 $, pic 14 855 $ le 2025-11-11, min 1 930 $ | 231 paniers, PF 0,29, -1 112 $, ruine 2026-01-19 | 357 paniers, min -104 $, ruine 2026-01-30 | 0 %, EV -1 112 $ | 0 %, EV -2 104 $ |
| 5 positions, mediane 100 | 4 585 paniers, PF 1,61, +10 757 $, pic 14 246 $ le 2025-10-12, min 1 930 $ | meme ruine 2026-01-19, -1 112 $ | meme wipe 2026-01-30 | 0 %, EV -1 112 $ | 0 %, EV -2 104 $ |

### Meilleures cellules en % choisies sur 2025

| Config | 2025 -50 % | 2026 -50 % | 2026 wipe | Recolte 2026, 3 000 avant 1 000 | Recolte 2026, 3 000 avant wipe |
|---|---|---|---|---|---|
| M15 p200, 2,0 %, direct, mediane 80, 6 positions | 452 paniers, 74,6 %, PF 13,16, +26 405 $, pic 28 910 $ le 2025-12-01, pic MTM 35 727 $ le 2025-10-11, min 1 353 $ | 39 paniers, 74,4 %, PF 0,17, -1 091 $, pic 2 167 $ le 2026-01-28, ruine 2026-01-30 | min -3 $, ruine 2026-01-30 | 0 %, EV -1 091 $ | 0 %, EV -2 003 $ |
| M15 p200, 2,0 %, direct, mediane 100, 6 positions | 452 paniers, PF 12,98, +25 926 $, min 1 353 $ | ruine 2026-01-30, -1 091 $ | ruine 2026-01-30, -2 003 $ | 0 %, EV -1 091 $ | 0 %, EV -2 003 $ |
| M30 p60, 1,5 %, cloture, mediane 100, 6 positions | 771 paniers, 74,7 %, PF 8,56, +24 006 $, pic 26 012 $ le 2025-12-30, min 1 739 $ | 83 paniers, 78,3 %, PF 0,67, -2 024 $, pic 6 019 $ le 2026-02-05, ruine 2026-02-06 | meme chemin, ruine 2026-02-06 | 50 %, EV -1 012 $, 2 cycles | 50 %, EV -1 012 $, 2 cycles |

Plafonner a 3 ou 4 renforts ne sauve pas ces champions 2025. Sur la cellule M5 ATR, 5 positions et 6 positions ruinent le meme jour de 2026.

### Cellules qui passent 2026, hors du top 2025

Parmi les 369 survivantes 2025, 21 passent en 2026 la recolte 3 000 $ avant 1 000 $ avec EV positive. Elles n'etaient pas les meilleures de 2025. Exemple ATR exprimable en partie seulement : H1, periode 200, 1,5 ATR, cloture, cible 1 $ par 0,01 lot, 6 positions. 2025 : 1 147 paniers, 99,7 %, PF 344, +2 083 $, min 1 278 $. 2026 : 939 paniers, 933 gagnants, 6 perdants, 99,4 %, PF 131, +2 453 $, pic 4 453 $ le 2026-12-15, min 1 725 $, recolte 100 %, EV +1 002 $, 2 cycles. Exemple en % : H1, periode 60, 3,0 %, direct, mediane 100, 6 positions. 2026 : 401 paniers, 72,6 %, PF 2,44, +3 922 $, min 1 282 $, recolte 100 %, EV +1 869 $, 2 cycles. Cette cellule etait 69e sur 369 pour l'esperance 2025.

Aucun preset. Les champions choisis sur 2025 echouent en 2026. Les cellules qui passent 2026 n'ont pas ete choisies sur 2025. De plus l'EA ne sait pas mesurer un ecart en %, ni le declencheur direct, et son mode cloture n'applique pas l'ecart minimum teste ici.

**Verdict lots ×3 sur 2 000 $ : NON RETENU pour un preset.** La baseline ruine a -50 % en janvier des deux annees. Les tops 2025 ruinent en janvier ou fevrier 2026.

## Batterie multi-instruments — 30 decembre 2026

Scripts : `python3 tools/batterie_multi.py` puis `python3 tools/batterie_iteration.py`. Chiffres : `docs/resultats/batterie_multi_instruments_20261230.json`. Donnees externes : `docs/donnees/externes/README.md`.

Compte 1 000 $, lot fixe 0,01, commission 0. Choix sur 2025, lecture 2026, stress spread ×1,5. Les historiques PU Prime du depot commencent en 2025 : BTCUSD M1/M5 et NAS100.s M5. Il n'y a pas de CSV PU Prime pour l'or, le US30, le GER40, l'ETH ou le forex. Ces marches ont ete telecharges chez Dukascopy ou Binance, en M5, 2024-2026. Leurs resultats sont marques **donnees externes, indicatif**. Le spread applique est un spread PU Prime suppose, pas le spread du fichier source.

La batterie a relu les EA du depot. Les scripts de diagnostic (`DIAG_SWAP`, `MESURE_CANAL`, `VERSE_M1`) ne tradent pas. `FundingExtremeBTC` n'a pas ete teste : le CSV de funding n'est pas dans le depot. Les EA sans simulateur de parite MT5 sont indicatifs. Un proxy FVG ou Donchian ne vaut pas l'EA V Model ou Confluence.

Regle stricte de cette passe : plateau de parametres choisi sur 2025, PF > 1 en 2026, PF > 1 sous stress, pas de ruine, DD dans la limite, et PF > 1 en 2024 quand 2024 existe. Un PF a peine au-dessus de 1 avec un net de quelques dollars n'est pas interessant.

### Passes numeriques, non retenues

| Combo | Donnees | 2026 n | Gagnants | Perdants | PF 2026 | Net 2026 | DD 2026 | Pic 2026 | Pourquoi ce n'est pas retenu |
|---|---|---|---|---|---|---|---|---|---|
| Elan BTCUSD M15 | PU Prime | 320 | 141 | 179 | 1,06 | +46 $ | 13,3 % | 1 094 $ | 2024 Binance PF 0,98, net -16 $ |
| Elan NAS100 H1 | PU Prime | 303 | 124 | 179 | 1,08 | +15 $ | 3,1 % | 1 019 $ | net 2026 trop mince ; 2024 seulement sur proxy USTEC |
| ReplisNAS | PU Prime | 108 | 56 | 52 | 1,05 | +4 $ | 1,7 % | 1 022 $ | 2024 proxy USTEC PF 0,94 |
| ORB GER40 30 min | externe | 249 | 120 | 129 | 1,03 | +3 $ | 1,5 % | 1 005 $ | 2024 PF 1,003, stress PF 1,002 |
| ORB or 30 min | externe | 248 | 85 | 163 | 1,13 | +316 $ | 19,6 % | 1 387 $ | 2024 PF 0,92, net -65 $ |

Les autres EA testes sur PU Prime echouent en 2026 ou ruinent : RsiSuiviH4 BTC, BtcRetourMoyenne, moyennes mobiles BTC, Donchian, CanalContact, CanalCassure, VmcCassure, FVG, V Model, NAS ORB, overnight, pullback, ensemble, regime BTC, et les grilles canal. La moyenne mobile FX sur 7 paires a un PF 2025 entre 0,31 et 0,61.

Portefeuille 2026 des trois passes PU Prime, un compte de 1 000 $, lot 0,01 : final 1 065 $, net +65 $, DD 14,2 %. Le DD tient sous 20 %. Le net ne justifie pas de les lancer ensemble : Elan BTC echoue en 2024, ReplisNAS aussi sur le proxy 2024, et Elan NAS gagne 15 $ en 2026.

**Verdict batterie : aucun combo interessant. Aucun preset.** Ne pas deployer ces EA sur le petit compte a partir de cette passe. Demo seulement, et seulement pour observer, pas parce que le hors echantillon a tenu.

## Premiere bougie de l'open US — 30 decembre 2026

Script : `python3 tools/us_open_first_candle.py`. Chiffres : `docs/resultats/us_open_premiere_bougie_20261230.json`.

Regle : a 09:30 New York, premiere bougie de X minutes. Verte : achat a l'ouverture suivante. Rouge : vente. Doji : pas de trade. Compte 1 000 $, lot 0,01. Le fade est le controle inverse.

Horloge PU Prime : dans NAS100.s M5, le volume median de 16:30 serveur reste environ deux fois celui de 15:30, y compris du 10 au 28 mars 2025, du 27 au 31 octobre 2025, et du 9 au 27 mars 2026. L'open cash reste donc a **16:30 serveur toute l'annee** dans ces fichiers. Les jours feries US et les seances ecourcees sont exclus. Dukascopy et Binance sont en UTC, convertis avec `America/New_York`. GER40 utilise 09:00 `Europe/Berlin`.

Sanity NAS100.s, bougie M5 de 16:30 : 2025-01-15 close 21119,9 ; 2025-03-10 close 19807,9 ; 2025-10-27 close 25704,3 ; 2026-03-09 close 24467,6.

NAS100.s PU Prime, stop a l'autre bout de la premiere bougie, cible 1R : 2026 PF 0,82 / 0,87 / 0,95 pour X = 5 / 10 / 15. Aucune cellule NAS PU Prime ne passe 2026.

| Cellule | 2024 | 2025 | 2026 | Stress 2026 | Lecture |
|---|---|---|---|---|---|
| USTEC X=3, stop oppose, trailing | 234 trades, PF 1,15, +5 $ | PF 1,18, +8 $ | 234 trades, 79 gagnants, 155 perdants, PF 1,29, +18 $, DD 0,9 %, pic 1 019 $ | PF 1,22 | PF stable, net de quelques dollars a 0,01 lot. Donnee externe. |
| BTCUSD X=15, stop oppose, sortie 120 min | Binance 2024 PF 1,32, +157 $ | PF 1,04, +32 $ | 232 trades, 82 gagnants, 150 perdants, PF 1,18, +102 $, DD 7,9 %, pic 1 114 $ | PF 1,14 | 2025 a peine au-dessus de 1. Le voisin X=10 ne tient pas le stress 2026. |
| NAS100.s X=5, trailing | pas de 2024 PU Prime | PF 1,24, +13 $ | PF 1,03, +3 $ | — | X=15 trailing perd en 2025 et 2026. Pas un plateau. |

Echelle des cibles, USTEC X=3, stop oppose, 2026 : 0,25R PF 0,96 ; 0,5R PF 0,85 ; 0,75R PF 0,76 ; 1R PF 0,83 ; 1,5R PF 0,92 ; 2R PF 0,98 ; 3R PF 1,00 ; 4R PF 0,94 ; 5R PF 1,02, net +2 $. Les cibles proches perdent. Les cibles lointaines ne creent pas d'avantage net.

Or : la cible 1R X=1 gagne en 2026 (PF 1,12, +66 $) mais perd en 2024 (PF 0,50) et en 2025 (PF 0,99). Controle 03:00 New York, or X=5 : PF 2026 0,88. BTC controle 03:00 X=5 : PF 2026 0,51. Le fade perd aussi. L'heure de 09:30 n'est pas un tirage au hasard, mais cela ne suffit pas a faire un systeme stable sur le NAS PU Prime.

Filtres testes seuls sur les deux meilleures cellules : lundi-jeudi et gap dans le sens de la bougie. USTEC reste positif, avec un net 2026 de +24 $ au mieux. BTC gap 2026 : PF 1,46, +112 $. Ces filtres ont ete lus apres le choix 2025, donc ils ne servent pas a retenir la cellule.

**Verdict : NON RETENU.** Pas d'EA `UsOpenFirstCandle.mq5`, pas de preset. Le NAS PU Prime ne confirme pas 2026. L'or echoue en 2024. Le BTC a un resultat 2026 positif sur une sortie, sans plateau de voisinage.

---

Date : 24 decembre 2026.
Donnees de decision : prix PU Prime du depot, spread reel bougie par bougie.
Protocole ecrit avant le calcul : `docs/PREENREGISTREMENT_QUANT_OVERHAUL.md`.
Chiffres bruts : `docs/resultats/quant_overhaul_20261224.json`.
Relance : `python3 tools/run_quant_suite.py`.

**Verdict.** Aucune des nouvelles architectures n'a passe la regle de retention
(PF > 1,05 en 2025 et en 2026, assez de trades, PF > 1 sous stress 2026).
Les temoins deja presents dans le depot restent meilleurs sur ces fichiers :
Elan BTC, Elan NAS, ReplisNAS. Ce rapport ne promet aucun gain.

---

## 1. Audit du depot

### 1.1 Deux branches, un seul jeu de donnees utile

| Branche | Contenu |
|---|---|
| `claude/allo-nc6j5i` (branche par defaut) | Ancien socle QueuBreakoutEA, or et BTC, sans les historiques PU Prime |
| `claude/vmodel-v22-hardened-mql5-3mev69` | Travail reel de decembre 2026 : EA, bancs, registre, donnees |

L'audit et les backtests ont ete faits sur la seconde branche. La branche par
defaut ne contient ni `BTCUSD_M5.csv.gz` ni `NAS100_s_M5.csv.gz`.

### 1.2 Ce qui existait

Plateforme : MetaTrader 5, fichiers `.mq5`. Courtier documente : PU Prime.
Symboles : `BTCUSD`, `NAS100.s`. Compte demo cite : 700140399. Capital de test
habituel : 10 000 $.

Familles d'EA deja dans le depot :

| Famille | Exemples | Probleme principal deja mesure dans le depot |
|---|---|---|
| Cassure / regression Queu | `QueuBreakoutEA.mq5` | Socle de septembre, pas calibre sur les CSV PU Prime publies plus tard |
| Grille martingale | `CANAL_SCALP_GRID_V2*.mq5` | Renforts et lots croissants : ruine en 13 a 22 jours selon les mesures du registre |
| Canal contact / cassure | `CanalContact.mq5`, `CanalCassure.mq5` | Les PF 2,1 a 2,8 venaient d'un moteur qui voyait le plus haut de la bougie avant qu'il arrive. Corrige, CanalContact M15 tombe vers PF 0,86 |
| FVG | `FvgLiquidityEngine.mq5` | 13 idees, aucune ne bat le hasard. Abandonne |
| V Model | `VModel22Hardened.mq5`, `VModelBTC.mq5` | Retour au canal : moins bien que le hasard sur NAS |
| Elan / Replis | `Elan.mq5`, `ReplisNAS.mq5` | Registre section 127 : au banc MT5 ticks reels, Elan BTC, Elan NAS et ReplisNAS tiennent 2026 (PF 1,21 / 1,20 / 1,28). Ils n'ont pas passe les six criteres du banc Python |
| RSI H4, funding, VMC | `RsiSuiviH4.mq5`, `FundingExtremeBTC.mq5`, `VmcCassure.mq5` | VmcCassure tient aussi 2026 au banc MT5 (PF 1,24, section 127). RSI H4 a passe un test Python pre-enregistre, pas encore les ticks PU Prime. Funding : pas d'edge prouve |

Collisions de magic deja dans le code, a ne pas fusionner sur un meme compte :

| Magic | Fichiers |
|---|---|
| 20261160 | `VModelBTC.mq5` et `VModelBTC_Trail.mq5` |
| 20261170 | `VModel22Trail.mq5` et `VModelGold.mq5` |

CanalCassure, section 127 : **ne tient pas**. La parite 2025 echoue (PF banc 1,35, PF MT5 1,21). Le preset de retrait a atteint +50 % en 35 jours en 2026, mais ce gain ne se lit pas tant que le verdict de mesure est negatif.

Defauts transversaux :

- Le spread BTC PU Prime vaut environ 17 $ et ne bouge presque pas. En M1 il
  mange 20 a 40 % d'un ATR. Toute methode a stop serre est morte avant le signal.
- Le swap BTC a l'achat vaut environ -35 $ par nuit et par lot. Un suivi de
  tendance qui garde plusieurs nuits paie ce portage.
- Plusieurs robots du depot n'ont jamais ete compiles ici : cet environnement
  n'a pas MetaEditor.
- Les grilles melangent le signal et la taille. Une esperance negative plus une
  martingale donne une ruine, pas un edge.

### 1.3 Audit des historiques

Format commun : `temps_serveur;open;high;low;close;volume;spread`.
Le spread est en points. Point = 0,01 pour BTCUSD et pour NAS100.s
(230 points NAS = 2,30 points d'indice). OHLC traite comme le bid.

| Fichier | Bougies | Debut | Fin | Qualite |
|---|---|---|---|---|
| `BTCUSD_M1.csv.gz` | 1 008 397 | 2025-01-01 00:00 | 2026-12-16 00:00 | 0 OHLC incoherent, 6 bougies a range nul |
| `BTCUSD_M5.csv.gz` | 201 746 | 2025-01-01 00:00 | 2026-12-16 00:00 | 0 OHLC incoherent |
| `NAS100_s_M5.csv.gz` | 138 485 | 2025-01-02 01:00 | 2026-12-15 23:55 | 0 week-end, trous = fermetures normales |

BTC M5, spread en points : min 360, mediane 1694, p90 1894, max 1995.
Soit environ 16,94 $ en mediane. Le volume est un compte de ticks, pas un volume
de bourse.

NAS M5, spread en points : min 0, mediane 230, p90 230, max 380.
Soit environ 2,30 points d'indice. 16:30 serveur correspond a 9:30 New York
(deja verifie dans le depot par le pic de volume).

Trous BTC notables : plusieurs week-ends ou le flux s'arrete 1 a 2 jours
(aout, septembre, novembre 2025, janvier 2026), plus une coupure d'environ
2 jours fin octobre 2025. Ce ne sont pas des bougies manquantes isolees au
milieu d'une seance liquide.

**2024 n'est pas dans les fichiers PU Prime.** La consigne du depot interdit
d'utiliser des donnees anterieures au 1er janvier 2025 pour choisir un reglage.
Pour decrire le cycle 2024 seulement, un fichier de contexte a ete ajoute :
`docs/donnees/BTCUSDT_BINANCE_D1_2024_2025_contexte.csv` (Binance, journalier,
sans spread courtier). Aucun P&L de robot n'est calcule dessus.

### 1.4 Cycles BTC reellement observes

| Periode | Source | Ouverture | Plus haut | Plus bas | Cloture | Variation |
|---|---|---|---|---|---|---|
| 2024 | Binance, contexte | 42 284 | 108 353 | 38 555 | 94 592 | **+124 %** haussier |
| 2025 | PU Prime | 93 888 | 126 188 | 74 496 | 87 787 | **-6,5 %** sur l'annee civile |
| 2026 jusqu'au 16 dec. | PU Prime | 87 787 | 97 926 | 40 839 | 45 173 | **-48,5 %** baissier |

Lecture importante pour Jeremy : 2024 est bien un marche haussier. 2026 est bien
un marche baissier. **2025, sur le flux PU Prime, n'est pas un haussier propre.**
Le prix monte jusqu'a 126 188 puis rend tout et finit l'annee sous l'ouverture.
Un EA « specialiste haussier » calibre sur l'etiquette « 2025 = bull » serait
calibre sur une etiquette fausse.

NAS100.s : +19,8 % en 2025, +2,0 % en 2026. La hausse 2025 aide tout robot
qui achete sans filtre de hasard.

---

## 2. Detecteur de regime, regles objectives

Calcule sur la bougie **journaliere fermee**. Le regime d'un jour n'est utilisable
qu'a partir du jour suivant. Aucun regard sur la bougie en cours.

| Regime | Regle, toutes vraies |
|---|---|
| Haussier | cloture > EMA200, EMA50 > EMA200, rendement 60 jours > +8 % |
| Baissier | cloture < EMA200, EMA50 < EMA200, rendement 60 jours < -8 % |
| Range | tout le reste |

L'EMA200 a besoin de 200 jours. Les fichiers PU Prime commencent le 1er janvier
2025 : sans amorce, tout le premier semestre 2025 serait inclassable. L'EMA est
donc amorcee avec les clotures Binance 2024, uniquement pour l'etat du
detecteur. Le P&L reste 100 % PU Prime.

Jours classes apres amorce :

| Annee | Haussier | Baissier | Range |
|---|---|---|---|
| 2025 | 125 | 44 | 190 |
| 2026 | 39 | 160 | 150 |

Quand allumer quoi, si un jour un specialiste est confirme (ce n'est pas le cas
aujourd'hui) :

- Haussier : `BtcRegimeEA` mode 1, risque 0,40 %. Mode 2 seulement pour un
  compte dont la ruine est acceptee, et seulement si le R moyen est positif.
- Baissier : mode 3, ventes seulement.
- Range : mode 4, ou pause.
- Des que le regime change sur la cloture D1 : ne plus ouvrir. Laisser le stop
  gerer la position deja ouverte, ou la fermer a la main.
- Retrait : objectif d'equite atteint, robot arrete, retrait, nouveau depot de
  reference. Ne pas « laisser courir » un compte de recolte.

Aujourd'hui, la consigne operationnelle est plus simple : **ne pas deployer ces
nouveaux EA en reel.** Le detecteur est pret. Les specialistes ne le sont pas.

---

## 3. Hypotheses de cout

| Poste | BTCUSD | NAS100.s |
|---|---|---|
| Spread | colonne du fichier, mediane 16,94 $ | colonne du fichier, mediane 2,30 points |
| Glissement de base | 2 $ | 0,30 point |
| Stress 2026 | spread x 1,5 et glissement 5 $ | spread x 1,5 et glissement 1,0 point |
| Swap | long -34,97 $/nuit/lot, short 0, triple le vendredi | long -5,76, short +1,13, triple le vendredi |
| Commission | inconnue, posee a 0 | inconnue, posee a 0 |
| Contrat suppose | 1 lot = 1 BTC, 1 $ par dollar de prix | 1 lot = 1 $ par point d'indice (mesure du depot) |
| Capital des courbes | 10 000 $ | 10 000 $ |

Execution : signal a la cloture, entree a l'ouverture suivante, achat au ask.
Si stop et objectif tombent dans la meme bougie, le stop gagne.
Une position a la fois. Pas de martingale.

---

## 4. Nouvelles versions et resultats

Sharpe = Sharpe par trade, multiplie par la racine du nombre de trades.
Ce n'est pas un Sharpe annualise. Capital 10 000 $, risque indique dans le
tableau. 2025 = choix, 2026 = confirmation jamais utilisee pour choisir
le premier jeu de regles. Une seconde passe a corrige un bug du detecteur
(EMA200 sans amorce) apres une premiere lecture de 2026 : la confirmation
2026 des EA BTC n'est donc plus parfaitement vierge. Les chiffres restent
ceux de la passe corrigee.

### 4.1 NAS

| Version | Idee | Risque | 2025 trades / PF / DD | 2026 trades / PF / DD / Sharpe | Stress 2026 PF | Retenu |
|---|---|---|---|---|---|---|
| NasOrbRegime | Cassure du range 9:30-10:00 NY, filtre de largeur | 0,40 % | 20 / 1,56 / 0,7 % | 26 / 0,63 / 1,9 % / -0,89 | 0,60 | Non |
| NasTrendPullback | Repli H1 vers EMA20 dans la tendance, deux sens | 0,40 % | 182 / 0,83 / 8,9 % | 188 / 0,80 / 10,1 % / -1,35 | 0,77 | Non |
| NasEnsemble | Routeur tendance / range, coupe-circuit | 0,35 % | 51 / 0,45 / 6,7 % | 41 / 1,49 / 2,9 % / 1,12 | 1,44 | Non : 2025 negatif |
| NasOvernightTrend | Achat 23:00 serveur si veille > EMA50, sortie 16:30 | 0,40 % | 159 / 1,09 / 0,7 % | 132 / 0,81 / 1,1 % / -0,92 | 0,78 | Non |
| Temoin Elan NAS | Exces H1, deja dans le depot | 0,50 % | 253 / 1,09 / 9,2 % | 234 / 1,09 / 11,5 % / 0,59 | 0,96 | Temoin, pas un nouveau robot |
| Temoin ReplisNAS | RSI(2) au-dessus EMA200, deja dans le depot | 0,50 % | 92 / 1,21 / 3,4 % | 70 / 1,29 / 2,1 % / 0,92 | 1,25 | Temoin le plus calme |

NasOvernightTrend avait un PF brut de 1,50 sur 2025 dans un calcul close-to-open
simplifie. Rejoue dans le moteur avec stop de catastrophe, le PF 2025 tombe a
1,09, puis 0,81 en 2026. L'ecart entre les deux calculs est exactement le genre
d'optimisme que ce depot a deja paye.

### 4.2 BTC, ventilation par annee et par regime

Les specialistes ne tradent que dans leur regime. D'ou le petit nombre de trades.

| Version | Role | 2025 n / PF / net | 2026 n / PF / net / DD | Stress 2026 PF | Retenu |
|---|---|---|---|---|---|
| BtcBullSustainable | Haussier, suivi H4, 0,40 % | 17 / 0,89 / -38 $ | 3 / 0,50 / -25 $ / 0,5 % | 0,49 | Non |
| BtcBullHarvest | Haussier, 2,50 %, objectif +100 % | 26 / 0,58 / -1 160 $ | 6 / 0,49 / -313 $ / 5,2 % | 0,48 | Non |
| BtcBear | Baissier, ventes H4, 0,40 % | 10 / 0,16 / -223 $ | 27 / 1,18 / +98 $ / 2,3 % | 1,16 | Non : 2025 perd |
| BtcRange | Range, fade H1, 0,35 % | 6 / 2,11 / +119 $ | 7 / 0,55 / -79 $ / 1,8 % | 0,53 | Non : trop peu de trades, 2026 perd |
| BtcRegimeRouter / AllWeather | Routeur des trois | 33 / 0,82 / -112 $ | 37 / 0,98 / -15 $ / 3,0 % | 0,96 | Non |
| BtcHarvestCycle | Routeur a 3 %, piste recolte | 33 / 0,81 / -1 087 $ | 37 / 0,92 / -482 $ / 24,2 % | 0,90 | Non |
| Temoin Elan BTC | Grosse bougie M15, deja dans le depot | 271 / 1,22 / +1 190 $ | 278 / 1,17 / +1 009 $ / 8,8 % | 1,07 | Temoin |
| Temoin CanalCassure approx. | Cassure M30 Donchian, pas la parite exacte du canal | 236 / 0,89 / -833 $ | 228 / 0,84 / -702 $ / 13,1 % | 0,78 | Temoin negatif ici |

Elan BTC, seule serie BTC a PF > 1 les deux annees dans ce moteur, decoupee
par regime detecte sur 2026 :

| Regime 2026 | Trades | PF | Net |
|---|---|---|---|
| Haussier | 32 | 0,78 | -192 $ |
| Baissier | 132 | 1,01 | +15 $ |
| Range | 114 | 1,51 | +1 186 $ |

Meme le temoin le moins mauvais ne gagne pas dans le regime haussier detecte
en 2026. Un specialiste haussier n'a pas, sur ces fichiers, de matiere
suffisante : 2026 ne compte que 39 jours haussiers.

2024 : aucun trade PU Prime n'est calculable. Le contexte Binance dit seulement
que 2024 a ete un haussier de +124 %.

Sensibilite 2025, sans retoucher 2026 :

| Variante | Trades | PF 2025 |
|---|---|---|
| ORB 15 min | 84 | 1,13 |
| ORB 30 min | 20 | 1,56 |
| ORB 45 min | 9 | 4,22 |
| Bull trail 2,4 / 3,0 ATR | 8 | 0,17 / 0,11 |

Le PF 4,22 de l'ORB 45 min repose sur 9 trades. Ce n'est pas un plateau.
La regle de retention l'ecarte.

---

## 5. Piste B — recolte avant ruine

Les nouvelles versions de recolte ont un R moyen negatif. Monter le risque
sur une esperance negative augmente la vitesse de ruine. Les cycles Monte Carlo
de `BtcBullHarvest` et `BtcHarvestCycle` ne montrent pas d'esperance de retrait
positive utilisable : probabilite de toucher 2x avant ruine proche de zero,
profit median par cycle nul ou negatif.

Pour repondre quand meme a la question « si l'esperance etait positive » :
la seule serie BTC de ce moteur a R moyen positif est le **temoin Elan BTC**
(549 trades 2025-2026, R moyen +0,080, PF 1,19). Ce n'est pas une nouvelle
version, et Elan n'a toujours pas passe tous les criteres du depot. Sur ses R,
bootstrap 400 tirages, horizon 150 trades, ruine a -50 %, depart 1 000 $ :

| Risque / trade | Objectif | P(ruine) | P(2x avant ruine) | P(3x) | P(5x) | Profit moyen / cycle |
|---|---|---|---|---|---|---|
| 2 % | x2 | 0 % | 4 % | 0 % | 0 % | +42 $ |
| 3 % | x3 | 1 % | 16 % | 3 % | 0 % | +63 $ |
| 5 % | x5 | 17 % | 44 % | 22 % | 7 % | +205 $ |
| 5 % | x1,5 | 8 % | 1 % | 0 % | 0 % | +226 $ |

Lecture : avec un petit avantage par trade, l'objectif le plus souvent atteint
avant la ruine est le plus bas, pas x5. Le profit moyen est tire par quelques
cycles chanceux ; la mediane reste 0 parce que beaucoup de fenetres n'atteignent
ni l'objectif ni la ruine dans l'horizon. Ces cycles sont calcules sur les R du
moteur Python de ce rapport, pas sur les deals MT5. Le registre section 127 a
deja mesure Elan BTC en ticks reels 2026 : PF 1,21, +1 114 $ a 0,50 % de risque.
Cela confirme une petite esperance a faible risque. Cela ne confirme pas une
recolte a 5 % par trade.

---

## 6. Fichiers livres

Recherche :

- `research/quant/` : donnees, indicateurs, regimes, moteur, strategies, metriques, cycles
- `tools/run_quant_suite.py` : relance complete
- `tools/tests/test_quant_suite.py` : causalite, spread, stop avant objectif, regime du jour clos
- `docs/PREENREGISTREMENT_QUANT_OVERHAUL.md`
- `docs/resultats/quant_overhaul_20261224.json`

EA MQL5, tous en signaux seulement par defaut :

| Fichier | Magic | Role |
|---|---|---|
| `NasOrbRegime.mq5` | 20261301 | NAS, range d'ouverture |
| `NasTrendPullback.mq5` | 20261302 | NAS, repli de tendance |
| `NasEnsemble.mq5` | 20261303 | NAS, routeur. Cousin lisible du banc, pas une parite octet a octet |
| `NasOvernightTrend.mq5` | 20261304 | NAS, portage de nuit |
| `BtcRegimeEA.mq5` | 20261310 a 20261314 selon preset | BTC bull, harvest, bear, range, routeur |

Les EA n'ont pas ete compiles : pas de MetaEditor dans cet environnement.
`tools/check_mql5_syntax.py` : structure correcte. Le juge reste le testeur MT5.

---

## 7. Ce qui manque, questions pour Jeremy

1. Fiche symbole PU Prime complete : taille de contrat BTCUSD, tick value,
   commission, swap exact du compte qui tradera, levier BTC et NAS.
2. Les historiques PU Prime 2024. Sans eux, aucun EA ne peut etre mesure sur
   le haussier 2024 avec le spread reel.
3. Capital de depart reel, et s'il s'agit d'un compte perso ou d'une prop firm
   (perte journaliere max, perte totale max, news, overnight interdit ou non).
4. Le NAS overnight est interdit sur certaines prop firms. Le confirmer avant
   toute suite sur `NasOvernightTrend`.
5. Ticks reels ou seulement M1/M5 ? Le testeur MT5 en ticks reste le juge.
6. Heure serveur exacte en hiver et en ete, et si 16:30 serveur reste 9:30 NY
   toute l'annee.
7. Le registre section 127 a deja un banc MT5 2026 pour Elan, ReplisNAS et
   VmcCassure. Faut-il s'en tenir a ces trois-la, a risque faible, plutot que
   d'ajouter les EA non retenus de cette refonte ?
8. Pour la piste recolte : depot par cycle, seuil de ruine accepte, et multiple
   de retrait. Les chiffres ci-dessus utilisent 1 000 $, ruine a 500 $,
   objectifs x1,5 / x2 / x3 / x5.
9. Jeremy pense qu'un nouveau haussier BTC peut commencer. Le detecteur
   l'allumera seulement quand la cloture D1, l'EMA50, l'EMA200 et le rendement
   60 jours seront d'accord. Au 16 decembre 2026, le prix PU Prime est vers
   45 000 $, en regime baissier. Un specialiste haussier doit rester eteint
   tant que ces quatre conditions ne sont pas vraies.

---

## 8. Conclusion

La refonte a produit des architectures distinctes, un detecteur de regime
objectif, un moteur sans lookahead, et une mesure IS / OOS / stress / cycles.
Elle n'a pas produit un nouvel edge confirme. Sur les fichiers PU Prime
2025-2026, le spread, le swap et le changement de regime mangent les nouvelles
regles. Les robots a ne pas oublier restent Elan, ReplisNAS et VmcCassure,
deja mesures en ticks reels dans la section 127 du registre, a risque faible.
CanalCassure ne tient pas cette confirmation. Les nouveaux EA de cette refonte
restent eteints.

---

## 9. Familles simples, cassure de bougie d'ouverture, replay de deux semaines

Mesure du 30 decembre 2026. Lot 0,01. Choix sur 2025, lecture 2026, stress de spread x1,5, 2024 quand le fichier existe. PU Prime n'a pas de 2024. Or, GER40, indices US hors NAS100.s : Dukascopy, **donnees externes, indicatif**.

### Neuf familles

`tools/serie_strategies.py` a mesure 256 cellules. 46 passent le filtre plateau. Le passage le plus net est le breakout du range asiatique sur l'or : en 2026, sortie 16:00 NY, PF 1,50, +1 786 $ a 0,01 lot, et le stress reste au-dessus de 1. 2024 et 2025 sont aussi positifs. Le Donchian 20 quotidien sur l'or, detention d'une seance, et le squeeze H4 sur l'or passent aussi. Le momentum quotidien or mom2 gagne en 2026 mais le drawdown 2026 depasse 80 % a 0,01 lot.

### Cassure du haut et du bas de la bougie d'ouverture

`tools/opening_candle_breakout.py` : 1 540 cellules, timeframes 1 a 30 minutes, meches ou corps, 7 methodes d'entree, stop oppose, cible 1R. 586 cellules sont sur un plateau 2025. 93 passent 2026, le stress, et 2024 quand il existe. La meilleure lecture 2026 est l'or, open US, bougie 1 minute, corps, reintegration puis nouvelle cassure, PF 1,85, +188 $ a 1R.

L'echelle de cibles n'a ete jouee que sur la meilleure cellule 2025 de chaque instrument, stops oppose / milieu / une largeur, cibles 0,25R a 5R et sortie de seance. Sur l'or US, la sortie de seance avec stop oppose donne PF 2,68 et +899 $ en 2026, et 2024 reste positif. La methode "cloture" lit la cloture de la barre native, pas seulement la cloture de la timeframe demandee, sauf en 1 minute.

### Replay des deux dernieres semaines

`docs/resultats/replay_2_semaines_20261230.json`, 3 778 lignes. Fenetre PU Prime jusqu'au 15-16 decembre 2026. Fenetre externe jusqu'au 29 decembre 2026. Les grilles gardent leur progression de lots. Le classement n'est pas une preuve hors echantillon.

| Rang | Net | Trades | Instrument | Config |
|---|---|---|---|---|
| 1 | +299 $ | 187 | BTCUSD | CSG x3 chosen 1, capital simulateur 2 000 $ |
| 2 | +299 $ | 187 | BTCUSD | CSG x3 chosen 2 |
| 3 | +284 $ | 187 | BTCUSD | CSG x3 chosen 0 |
| 4 | +154 $ | 11 | XAUUSD | momentum quotidien mom2 |
| 5 | +154 $ | 11 | XAUUSD | momentum quotidien mom3 |
| 6 | +153 $ | 15 | BTCUSD | momentum quotidien mom1 |
| 7 | +153 $ | 15 | BTCUSD | momentum quotidien mom2 |
| 8 | +153 $ | 15 | BTCUSD | momentum quotidien mom3 |
| 9 | +142 $ | 4 | BTCUSD | RsiSuiviH4 65/35, proxy batterie |
| 10 | +115 $ | 8 | BTCUSDT 2024 | premiere bougie US, fenetre decembre 2024 |
| 11 | +109 $ | 3 | BTCUSD | RsiSuiviH4 70/30 |
| 12 | +97 $ | 11 | BTCUSD | range Londres, sortie 16:00 NY |
| 13 | +86 $ | 6 | BTCUSD | APEX Donchian H4 55, proxy |
| 14 | +84 $ | 8 | BTCUSDT 2024 | premiere bougie US 5R |
| 15 | +83 $ | 11 | XAGUSD | momentum quotidien mom2 |

### Plancher 400 $

`docs/resultats/risque_plancher_400_20261230.json`. Les trois grilles x3 ne tiennent pas le plancher sur 1 000 $, meme a 0,01. Les tailles des configs robustes sont dans `DEPLOIEMENT.md`.

## 10. Troisieme serie : dix familles nouvelles

Mesure du 31 decembre 2026. `tools/serie3_strategies.py`, 294 cellules. Lot 0,01, compte 1 000 $. Choix sur 2025 avec un voisin de grille encore au-dessus de PF 1. Lecture 2026, spread x1,5, et 2024. Or, indices hors NAS100.s, et BTC 2024 Binance : **donnees externes, indicatif**. Minutes plates des heures fermees retirees, fichiers bruts inchanges. Horloge PU Prime convertie en UTC avant les fenetres de seance. Avec 294 cellules, le passage exige aussi un shuffle des signes 2026 a p <= 0,01.

Calendriers : CPI et emploi BLS, FOMC federalreserve.gov. CPI d'octobre 2025 non publie. Emploi de septembre 2025 publie le 20 novembre 2025. Emploi de janvier 2026 publie le 11 fevrier 2026.

| Famille | Meilleure variante 2025 | 2024 PF / net | 2025 PF / net | 2026 n / PF / net / DD | Stress 2026 PF | Verdict |
|---|---|---|---|---|---|---|
| 2. Semaine precedente | Or, cassure semaine | 1,27 / +242 $ | 1,79 / +1 034 $ | 142 / 1,61 / +1 482 $ / 481 $ | 1,60 | retenu, p=0,01 |
| 3. NR / inside | Or, NR7 H4 | 1,22 / +61 $ | 1,42 / +280 $ | 191 / 1,59 / +878 $ / 310 $ | 1,56 | retenu, p=0,00 |
| 3. NR / inside | BTC, NR4 quotidien | 1,79 / +180 $ Binance | 1,90 / +276 $ | 74 / 2,07 / +232 $ / 64 $ | 2,03 | retenu, p=0,005 |
| 9. Londres 03-04 NY | Or, cassure | 1,18 / +290 $ | 1,22 / +565 $ | 256 / 1,44 / +1 870 $ / 273 $ | 1,43 | non retenu, p=0,02, proche du Londres deja livre |
| 4. Fenetre horaire | Or, 03-04 NY momentum | 0,82 / -357 $ | 1,26 / +657 $ | 249 / 1,45 / +1 960 $ / 609 $ | 1,44 | 2024 negatif |
| 9. Derniere heure | Or, momentum | 0,63 / -142 $ | 1,10 / +55 $ | 249 / 1,29 / +326 $ / 114 $ | 1,25 | 2024 negatif |
| 7. Jour de semaine | USTEC, mercredi long | 1,09 / +5 $ | 2,29 / +44 $ | 51 / 1,15 / +10 $ / 28 $ | 1,14 | shuffle p=0,37 |
| 1. RSI(2) | NAS, H4 5/95 | pas de 2024 | 2,19 / +18 $ | 40 / 0,85 / -7 $ / 23 $ | 0,84 | 2026 negatif |
| 8. Macro | Or, FOMC cassure | 1,09 / +6 $ | 1,31 / +18 $ | 8 / 1,36 / +39 $ / 66 $ | 1,35 | 8 trades, pas de shuffle |
| 10. Heure BTC | 23:00 UTC short | 0,90 / -40 $ | 1,29 / +112 $ | 347 / 0,95 / -18 $ / 86 $ | 0,87 | 2026 negatif |
| 7. Gap de semaine | GER40, fade | 1,02 / +0 $ | 1,69 / +4 $ | 52 / 0,47 / -8 $ / 10 $ | 0,45 | 2026 negatif |
| 6. Paires | US500/USTEC z1,5 | 1,74 / +17 $ | 0,74 / -11 $ | 18 / 0,51 / -37 $ / 51 $ | 0,51 | 2025 negatif |
| 5. Or session Asie | fade 8 $ | 1,05 / +13 $ | 0,81 / -287 $ | 731 / 0,76 / -1 113 $ / 1 305 $ | 0,74 | 2025 negatif |

Les NR quotidiens NAS, USTEC, US30 et GER40 passent 2025, 2026, le stress et le shuffle. Le net 2024 a 0,01 lot reste sous 15 $. NAS100.s n'a pas de 2024 PU Prime. Ils ne sont pas ajoutes au set demo. Le NR4 GER40, ajoute seul au set de 6, laisse le minimum flottant a 809 $ et 711 $ au stress : le plancher tient, le gain ajoute est d'environ 82 $ sur le passage continu.

Filtre macro sur le Londres or, sortie 16:00 NY : sauter CPI, NFP et FOMC retire 31, 29 et 31 trades. En 2024 le net des jours sautes est +119 $, donc le filtre aurait reduit le gain. En 2025 et 2026 ces jours sont negatifs (-222 $ et -192 $). Le filtre n'est pas stable sur les trois annees. Il n'est pas ajoute aux presets.

Ajout au set demo de 6 presets, GER40 a 0,10, flottant M1 adverse :

| Ajout | Continu net | Min flottant | Stress min | Stress net |
|---|---:|---:|---:|---:|
| Set de 6 | +9 986 $ | 809 $ | 710 $ | +8 003 $ |
| + or semaine | +12 743 $ | 781 $ | 681 $ | +10 695 $ |
| + or NR7 H4 | +11 205 $ | 797 $ | 694 $ | +9 144 $ |
| + BTC NR4 | +10 494 $ | 809 $ | 710 $ | +8 499 $ |
| + les trois retenus | +14 469 $ | 769 $ | 666 $ | +12 332 $ |
| + les trois et NR4 GER40 | +14 551 $ | 771 $ | 667 $ | +12 413 $ |

Les trois ajouts retenus gardent le minimum flottant au-dessus de 400 $, y compris le stress. Le net continu monte. Le minimum flottant baisse de 809 $ a 769 $, et de 710 $ a 666 $ au stress.

Presets, trading coupe : `QRE_XAUUSD_week_break.set` magic 20261328, `QRE_XAUUSD_nr7_h4.set` magic 20261329, `QRE_BTCUSD_nr4_d1.set` magic 20261330. Modes 5 et 6 de `QueuReplayEdge.mq5`. Pas de compilateur MQL5 dans cet environnement : controle statique seulement. Les stops n'ont pas de SL broker, comme le backtest. La sortie est persistee et les ordres en attente d'un jour ou d'une barre perimes sont annules au redemarrage.
