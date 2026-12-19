# Rapport V MODEL v2.2


## 1. Trades fictifs : chaque touch de FVG neuf, arme ou refuse

Regle fixe et identique pour tous : entree a la cloture de la bougie de touch, 1 R = extreme de la bougie + buffer (borne 20..42 pts), sortie a +2.2 R ou -1 R, sinon valorisation apres l'horizon. Net = brut - spread/R.
| mesure | valeur |
|---|---|
| reference HASARD : n | 17218 |
| reference HASARD : esperance brute (R) | +0.014 |
| reference HASARD : taux TP1 avant SL | 27.9 % sur 12921 |
| **touches - HASARD, apparie par heure : esperance brute (R)** | **-0.076  IC 95 % [-0.154 ; +0.003]** |
| touches - HASARD, apparie par heure : taux TP1 | -6.2 points  IC 95 % [-9.3 ; -2.9] |
| part des touches couverte par l'appariement | 100.0 % |
| touches suivis | 1423 |
| esperance brute (R) | -0.061 |
| cout moyen du spread (R) | -0.085 |
| esperance nette (R) | -0.146 |
| IC 95 % nette (bootstrap) | [-0.222 ; -0.063] |
| p-value brute vs 0 (hasard) | 0.050 |
| taux TP1 avant SL (resolus) | 21.7 % sur 922 |
| taux theorique sans memoire 1/(1+2.2) | 31.2 % |

Lecture : la comparaison qui compte est touches contre HASARD (memes bougies, meme regle de sortie, entrees tirees au hasard). Le taux theorique de 31.2 % est seulement indicatif : la regle prudente (TP et SL dans la meme bougie = perte) et le controle bougie par bougie le biaisent vers le bas, meme sans aucun edge. Un edge reel = esperance brute des touches nettement superieure a celle du HASARD (IC de la difference > 0).

### 1 bis. Le score Local au moment du touch

| population (10h-15h NY) | n | Local moyen (sens) | part Local >= 48 |
|---|---|---|---|
| touches de FVG | 370 | -29.9 | 0.8 % |
| bougies au hasard | 3624 | -0.3 | 20.3 % |

Un touch de FVG haussier se produit quand le prix vient de BAISSER : les scores rapides (M1, M5) sont alors au plus bas. Si la part des touches avec Local >= 48 est nettement inferieure a celle des bougies au hasard, la condition d'armement contredit le setup qu'elle est censee filtrer.

### 2. Valeur de chaque filtre

| groupe | n | TP1 | SL | E brut | E net | IC 95 % net | IC arme - refuse | verdict |
|---|---|---|---|---|---|---|---|---|
| OK (arme) | 759 | 12.4 % | 51.8 % | -0.12 | -0.18 | [-0.27 ; -0.08] |  | reference |
| HASARD (toutes heures) | 17218 | 20.9 % | 54.1 % | +0.01 | -0.12 | [-0.14 ; -0.10] |  | etalon |
| HASARD (10h-15h NY) | 3624 | 17.6 % | 49.4 % | +0.01 | -0.09 | [-0.13 ; -0.05] |  | etalon fenetre |
| SPREAD_SL | 309 | 21.0 % | 54.7 % | +0.04 | -0.11 | [-0.28 ; +0.06] | [-0.27 ; +0.13] | indetermine |
| SL_LARGE | 238 | 10.9 % | 40.3 % | +0.00 | -0.07 | [-0.21 ; +0.07] | [-0.27 ; +0.04] | indetermine |
| NON_ARME | 75 | 10.7 % | 56.0 % | -0.17 | -0.25 | [-0.57 ; +0.13] | [-0.29 ; +0.43] | indetermine |
| SANS_FVG | 36 | 16.7 % | 50.0 % | +0.09 | +0.02 | [-0.37 ; +0.45] | [-0.63 ; +0.21] | indetermine |
| SPREAD | 5 | 20.0 % | 80.0 % | -0.36 | -0.66 | [-1.36 ; +0.60] | [-1.00 ; +1.22] | indetermine |
| LOT | 1 | 0.0 % | 0.0 % | +0.28 | +0.27 | [n/d ; n/d] | [n/d ; n/d] | trop peu de donnees |

Tous les IC de ce rapport (sauf section 7) sont obtenus en reechantillonnant des JOURS entiers : les touches d'une meme journee partagent le meme chemin de prix et ne sont pas independants.
Un filtre est UTILE si les touches qu'il refuse font nettement moins bien que ceux qu'on arme (IC de la difference entierement > 0). FENETRE, AGE, CONCURRENT et SETUP_ARME ne sont pas des filtres de qualite mais leur resultat dit si l'on rate quelque chose. Attention : avec 9 groupes, un IC a 95 % qui exclut 0 par pur hasard est attendu environ 0.5 fois ; ne retenir que ce qui se repete sur une autre periode.

### 3. Quelles variables predisent le resultat ?

| variable | n | rho Spearman | p perm. | p Bonferroni | Q1 (bas) | Q2 | Q3 | Q4 | Q5 (haut) |
|---|---|---|---|---|---|---|---|---|---|
| score Local dans le sens du trade | 1423 | +0.020 | 0.430 | 1.000 | -0.03 | +0.00 | -0.10 | -0.08 | -0.09 |
| score Global (sens) | 1423 | +0.025 | 0.332 | 1.000 | -0.10 | +0.02 | -0.14 | +0.02 | -0.11 |
| score Superieur (sens) | 1423 | +0.017 | 0.526 | 1.000 | -0.19 | +0.04 | -0.11 | -0.09 | +0.05 |
| score M5 (sens) | 1423 | +0.018 | 0.492 | 1.000 | +0.09 | -0.10 | -0.18 | -0.11 | -0.01 |
| score M15 (sens) | 1423 | -0.029 | 0.254 | 1.000 | -0.10 | -0.03 | -0.07 | +0.03 | -0.14 |
| score H1 (sens) | 1423 | +0.015 | 0.604 | 1.000 | -0.14 | -0.13 | +0.12 | -0.18 | +0.01 |
| score H4 (sens) | 1423 | +0.023 | 0.392 | 1.000 | -0.19 | -0.00 | -0.05 | -0.12 | +0.05 |
| age du FVG (bougies) | 1423 | +0.000 | 1.000 | 1.000 | +0.02 | -0.21 | -0.02 | -0.14 | +0.04 |
| taille du FVG / ATR M5 | 1423 | +0.013 | 0.634 | 1.000 | -0.02 | -0.16 | -0.06 | -0.12 | +0.05 |
| distance de stop brute (pts) | 1423 | +0.102 | 0.001 | 0.013 | -0.04 | -0.06 | -0.22 | +0.06 | -0.05 |
| part du FVG hors canal de regression (%) | 1423 | +0.018 | 0.496 | 1.000 | +0.02 | -0.20 | -0.10 | -0.02 | -0.00 |
| part hors canal, cote oppose au trade (%) | 1423 | +0.019 | 0.451 | 1.000 | +0.01 | -0.20 | -0.10 | -0.02 | -0.00 |
| part hors canal, cote du trade (%) | 1423 | +0.021 | 0.424 | 1.000 | +0.02 | -0.20 | -0.06 | -0.12 | +0.06 |

Q1..Q5 : esperance brute (R) par quintile de la variable. Une variable utile montre une progression reguliere ET une p Bonferroni < 0,05. Avec 13 variables testees, une p brute de 0,05 arrive par hasard environ une fois sur 20.

### 3 bis. Filtre canal de la chaine de regressions : FVG hors du canal

Chaque touch porte la part de son FVG situee hors du canal de regression a la creation du FVG, que le filtre soit actif ou non. On compare les touches qui passeraient le filtre a ceux qui ne le passeraient pas, et au HASARD aux memes heures.
| cote | seuil | n passent | n refuses | E net passent | IC passent - refuses (brut) | passent - HASARD (brut, apparie) | verdict |
|---|---|---|---|---|---|---|---|
| un cote ou l'autre | >= 25 % | 1189 | 234 | -0.157 | [-0.277 ; +0.127] | -0.088 [-0.170 ; +0.002] | indetermine |
| un cote ou l'autre | >= 50 % | 1166 | 257 | -0.172 | [-0.350 ; +0.044] | -0.102 [-0.186 ; -0.012] | indetermine |
| un cote ou l'autre | >= 75 % | 1014 | 409 | -0.151 | [-0.174 ; +0.128] | -0.081 [-0.170 ; +0.015] | indetermine |
| un cote ou l'autre | >= 100 % | 912 | 511 | -0.125 | [-0.093 ; +0.206] | -0.054 [-0.148 ; +0.042] | indetermine |
| cote oppose au trade (repli profond) | >= 25 % | 1182 | 241 | -0.163 | [-0.318 ; +0.098] | -0.093 [-0.176 ; -0.003] | indetermine |
| cote oppose au trade (repli profond) | >= 50 % | 1164 | 259 | -0.170 | [-0.342 ; +0.052] | -0.101 [-0.185 ; -0.011] | indetermine |
| cote oppose au trade (repli profond) | >= 75 % | 1012 | 411 | -0.149 | [-0.167 ; +0.134] | -0.079 [-0.167 ; +0.017] | indetermine |
| cote oppose au trade (repli profond) | >= 100 % | 910 | 513 | -0.123 | [-0.089 ; +0.212] | -0.052 [-0.146 ; +0.045] | indetermine |
| cote du trade (extension) | >= 25 % | 7 | 1416 | +0.723 | [-0.963 ; +2.257] | +0.819 [-1.081 ; +2.196] | indetermine |
| cote du trade (extension) | >= 50 % | 2 | 1421 | n/d | n/d | n/d | n/d |
| cote du trade (extension) | >= 75 % | 2 | 1421 | n/d | n/d | n/d | n/d |
| cote du trade (extension) | >= 100 % | 2 | 1421 | n/d | n/d | n/d | n/d |

Mode RETOUR AU CANAL : lire la ligne << cote oppose au trade >> (un FVG SOUS le canal pour un ACHAT). Le seuil 100 % = FVG entierement hors du canal. Seuls les retours dans le canal precedes d'une condition FVG ont une valeur ; les retours SANS_FVG sont exclus de ce tableau.
Le filtre AIDE si les touches qui le passent font nettement mieux que ceux qu'il refuse (IC entierement > 0). Il ne suffit pas qu'il reduise le nombre de trades. Avec 9 lignes testees, une ligne favorable sur 9 peut etre due au hasard : la confirmer sur une autre periode.

### 3 ter. Mode retour : chemin A contre chemin B

| chemin | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| A : FVG hors canal (>= seuil) | 1091 | 13.7 % | 50.7 % | -0.08 | -0.17 | [-0.24 ; -0.07] |
| B : prix hors canal dans le FVG | 221 | 16.7 % | 49.3 % | +0.05 | -0.04 | [-0.24 ; +0.15] |

Difference A - B (R net) : IC 95 % [-0.328 ; +0.089].

### 4. Balayage du seuil Local (tous touches, toutes autres conditions ignorees)

| seuil Local | n | E net | IC 95 % |
|---|---|---|---|
| >= -40 | 815 | -0.168 | [-0.259 ; -0.071] |
| >= -30 | 653 | -0.170 | [-0.272 ; -0.053] |
| >= -20 | 553 | -0.156 | [-0.261 ; -0.039] |
| >= -10 | 444 | -0.138 | [-0.260 ; -0.010] |
| >= 0 | 324 | -0.152 | [-0.283 ; -0.017] |
| >= 10 | 203 | -0.103 | [-0.281 ; +0.088] |
| >= 20 | 121 | -0.119 | [-0.356 ; +0.134] |
| >= 30 | 79 | -0.018 | [-0.303 ; +0.281] |
| >= 40 | 46 | -0.012 | [-0.383 ; +0.391] |
| >= 50 | 24 | +0.199 | [-0.334 ; +0.793] |
| >= 60 | 10 | -0.241 | [-0.876 ; +0.505] |

Si l'esperance ne monte pas avec le seuil, le score Local ne trie pas les setups : le seuil ne fait que reduire le nombre de trades.

### 5. Decoupages

**Par timeframe du FVG**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| H1 | 171 | 16.4 % | 52.0 % | -0.03 | -0.12 | [-0.32 ; +0.08] |
| M15 | 494 | 15.4 % | 49.4 % | -0.01 | -0.09 | [-0.21 ; +0.01] |
| M30 | 305 | 11.8 % | 49.5 % | -0.13 | -0.21 | [-0.36 ; -0.05] |
| M5 | 453 | 13.2 % | 52.5 % | -0.08 | -0.17 | [-0.31 ; -0.01] |

**Par heure NY du touch**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| 00 | 59 | 11.9 % | 61.0 % | -0.24 | -0.34 | [-0.67 ; +0.04] |
| 01 | 48 | 14.6 % | 50.0 % | -0.09 | -0.20 | [-0.54 ; +0.14] |
| 02 | 57 | 15.8 % | 54.4 % | -0.07 | -0.16 | [-0.51 ; +0.22] |
| 03 | 49 | 26.5 % | 42.9 % | +0.30 | +0.19 | [-0.18 ; +0.56] |
| 04 | 51 | 5.9 % | 54.9 % | -0.18 | -0.30 | [-0.58 ; +0.01] |
| 05 | 42 | 9.5 % | 59.5 % | -0.22 | -0.33 | [-0.70 ; +0.08] |
| 06 | 68 | 7.4 % | 58.8 % | -0.30 | -0.38 | [-0.65 ; -0.12] |
| 07 | 54 | 22.2 % | 53.7 % | +0.13 | +0.02 | [-0.37 ; +0.44] |
| 08 | 55 | 18.2 % | 70.9 % | -0.29 | -0.37 | [-0.70 ; -0.02] |
| 09 | 80 | 22.5 % | 55.0 % | +0.03 | -0.03 | [-0.34 ; +0.28] |
| 10 | 95 | 15.8 % | 49.5 % | -0.01 | -0.06 | [-0.32 ; +0.24] |
| 11 | 80 | 7.5 % | 45.0 % | -0.15 | -0.21 | [-0.46 ; +0.05] |
| 12 | 63 | 15.9 % | 49.2 % | -0.06 | -0.13 | [-0.45 ; +0.20] |
| 13 | 63 | 12.7 % | 42.9 % | +0.03 | -0.04 | [-0.35 ; +0.26] |
| 14 | 69 | 13.0 % | 40.6 % | +0.17 | +0.09 | [-0.22 ; +0.42] |
| 15 | 56 | 17.9 % | 26.8 % | +0.39 | +0.30 | [+0.01 ; +0.62] |
| 16 | 56 | 19.6 % | 39.3 % | +0.05 | -0.05 | [-0.40 ; +0.36] |
| 17 | 51 | 13.7 % | 54.9 % | -0.07 | -0.18 | [-0.59 ; +0.28] |
| 18 | 52 | 1.9 % | 59.6 % | -0.54 | -0.63 | [-0.85 ; -0.37] |
| 19 | 53 | 13.2 % | 45.3 % | -0.03 | -0.11 | [-0.47 ; +0.25] |
| 20 | 63 | 14.3 % | 55.6 % | -0.08 | -0.16 | [-0.48 ; +0.17] |
| 21 | 56 | 14.3 % | 35.7 % | +0.19 | +0.12 | [-0.23 ; +0.50] |
| 22 | 51 | 17.6 % | 52.9 % | -0.06 | -0.16 | [-0.56 ; +0.27] |
| 23 | 52 | 3.8 % | 65.4 % | -0.48 | -0.57 | [-0.82 ; -0.29] |

**Par jour de la semaine (NY)**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| 1-lun | 278 | 14.7 % | 48.6 % | +0.02 | -0.06 | [-0.23 ; +0.14] |
| 2-mar | 246 | 13.0 % | 50.4 % | -0.08 | -0.16 | [-0.33 ; +0.05] |
| 3-mer | 198 | 13.6 % | 56.6 % | -0.17 | -0.25 | [-0.41 ; -0.06] |
| 4-jeu | 257 | 16.0 % | 50.6 % | -0.01 | -0.10 | [-0.28 ; +0.12] |
| 5-ven | 202 | 11.9 % | 50.5 % | -0.09 | -0.18 | [-0.39 ; +0.08] |
| 6-sam | 65 | 9.2 % | 52.3 % | -0.14 | -0.27 | [-0.59 ; +0.19] |
| 7-dim | 177 | 16.4 % | 48.0 % | -0.03 | -0.14 | [-0.35 ; +0.12] |

**Par sens**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| VENTE | 675 | 15.9 % | 52.7 % | -0.05 | -0.13 | [-0.25 ; -0.01] |
| ACHAT | 748 | 12.4 % | 48.9 % | -0.07 | -0.16 | [-0.26 ; -0.05] |


### 6. Combien de donnees faut-il ?

Esperance nette observee -0.146 R, ecart-type 1.18 R : il faudrait environ **508** trades pour qu'une esperance de cette taille soit significative (5 %, puissance 80 %).

## 8. Entonnoir de decisions

| etape | nombre | part des touches |
|---|---|---|
| touches de FVG neuf | 1727 | 100 % |
| armes | 1683 | 97.5 % |
| confirmations | 0 |  |
| annules / expires | 371 |  |
| refus a l'entree | 553 |  |
| signaux / entrees | 759 | 43.9 % |

**Raisons des refus d'armement**
| code | nombre | part |
|---|---|---|
| MAX_TRADES | 44 | 100.0 % |
