# Rapport V MODEL v2.2


## 1. Trades fictifs : chaque touch de FVG neuf, arme ou refuse

Regle fixe et identique pour tous : entree a la cloture de la bougie de touch, 1 R = extreme de la bougie + buffer (borne 20..42 pts), sortie a +2.2 R ou -1 R, sinon valorisation apres l'horizon. Net = brut - spread/R.
| mesure | valeur |
|---|---|
| reference HASARD : n | 17218 |
| reference HASARD : esperance brute (R) | +0.014 |
| reference HASARD : taux TP1 avant SL | 27.9 % sur 12921 |
| **touches - HASARD, apparie par heure : esperance brute (R)** | **-0.016  IC 95 % [-0.085 ; +0.060]** |
| touches - HASARD, apparie par heure : taux TP1 | -3.7 points  IC 95 % [-6.5 ; -0.5] |
| part des touches couverte par l'appariement | 100.0 % |
| touches suivis | 1828 |
| esperance brute (R) | -0.004 |
| cout moyen du spread (R) | -0.084 |
| esperance nette (R) | -0.088 |
| IC 95 % nette (bootstrap) | [-0.153 ; -0.019] |
| p-value brute vs 0 (hasard) | 0.888 |
| taux TP1 avant SL (resolus) | 24.0 % sur 1194 |
| taux theorique sans memoire 1/(1+2.2) | 31.2 % |

Lecture : la comparaison qui compte est touches contre HASARD (memes bougies, meme regle de sortie, entrees tirees au hasard). Le taux theorique de 31.2 % est seulement indicatif : la regle prudente (TP et SL dans la meme bougie = perte) et le controle bougie par bougie le biaisent vers le bas, meme sans aucun edge. Un edge reel = esperance brute des touches nettement superieure a celle du HASARD (IC de la difference > 0).

### 1 bis. Le score Local au moment du touch

| population (10h-15h NY) | n | Local moyen (sens) | part Local >= 48 |
|---|---|---|---|
| touches de FVG | 560 | -33.5 | 0.2 % |
| bougies au hasard | 3624 | -0.3 | 20.3 % |

Un touch de FVG haussier se produit quand le prix vient de BAISSER : les scores rapides (M1, M5) sont alors au plus bas. Si la part des touches avec Local >= 48 est nettement inferieure a celle des bougies au hasard, la condition d'armement contredit le setup qu'elle est censee filtrer.

### 2. Valeur de chaque filtre

| groupe | n | TP1 | SL | E brut | E net | IC 95 % net | IC arme - refuse | verdict |
|---|---|---|---|---|---|---|---|---|
| OK (arme) | 1004 | 14.0 % | 51.1 % | -0.06 | -0.12 | [-0.20 ; -0.03] |  | reference |
| HASARD (toutes heures) | 17218 | 20.9 % | 54.1 % | +0.01 | -0.12 | [-0.14 ; -0.10] |  | etalon |
| HASARD (10h-15h NY) | 3624 | 17.6 % | 49.4 % | +0.01 | -0.09 | [-0.13 ; -0.05] |  | etalon fenetre |
| SPREAD_SL | 388 | 23.7 % | 54.1 % | +0.10 | -0.05 | [-0.19 ; +0.12] | [-0.23 ; +0.09] | indetermine |
| SL_LARGE | 241 | 9.1 % | 34.9 % | +0.04 | -0.03 | [-0.15 ; +0.10] | [-0.24 ; +0.06] | indetermine |
| NON_ARME | 149 | 12.1 % | 51.7 % | -0.04 | -0.11 | [-0.32 ; +0.12] | [-0.24 ; +0.22] | indetermine |
| SANS_FVG | 32 | 25.0 % | 59.4 % | +0.02 | -0.07 | [-0.66 ; +0.60] | [-0.71 ; +0.56] | indetermine |
| SPREAD | 14 | 35.7 % | 35.7 % | +0.48 | +0.06 | [-0.50 ; +0.89] | [-1.00 ; +0.46] | indetermine |

Tous les IC de ce rapport (sauf section 7) sont obtenus en reechantillonnant des JOURS entiers : les touches d'une meme journee partagent le meme chemin de prix et ne sont pas independants.
Un filtre est UTILE si les touches qu'il refuse font nettement moins bien que ceux qu'on arme (IC de la difference entierement > 0). FENETRE, AGE, CONCURRENT et SETUP_ARME ne sont pas des filtres de qualite mais leur resultat dit si l'on rate quelque chose. Attention : avec 8 groupes, un IC a 95 % qui exclut 0 par pur hasard est attendu environ 0.4 fois ; ne retenir que ce qui se repete sur une autre periode.

### 3. Quelles variables predisent le resultat ?

| variable | n | rho Spearman | p perm. | p Bonferroni | Q1 (bas) | Q2 | Q3 | Q4 | Q5 (haut) |
|---|---|---|---|---|---|---|---|---|---|
| score Local dans le sens du trade | 1828 | +0.075 | 0.002 | 0.026 | -0.09 | -0.06 | +0.07 | +0.01 | +0.04 |
| score Global (sens) | 1828 | +0.056 | 0.020 | 0.260 | -0.12 | +0.04 | -0.04 | +0.13 | -0.03 |
| score Superieur (sens) | 1828 | -0.006 | 0.809 | 1.000 | -0.09 | +0.08 | +0.09 | -0.05 | -0.04 |
| score M5 (sens) | 1828 | +0.041 | 0.073 | 0.948 | +0.02 | -0.06 | +0.02 | -0.05 | +0.04 |
| score M15 (sens) | 1828 | +0.023 | 0.343 | 1.000 | -0.15 | -0.06 | +0.21 | -0.05 | +0.03 |
| score H1 (sens) | 1828 | +0.011 | 0.620 | 1.000 | -0.08 | +0.07 | -0.09 | +0.11 | -0.03 |
| score H4 (sens) | 1828 | -0.003 | 0.894 | 1.000 | -0.01 | -0.08 | +0.09 | +0.04 | -0.06 |
| age du FVG (bougies) | 1828 | +0.000 | 1.000 | 1.000 | -0.06 | +0.09 | +0.09 | +0.02 | -0.15 |
| taille du FVG / ATR M5 | 1828 | +0.020 | 0.406 | 1.000 | -0.05 | +0.00 | -0.04 | +0.10 | -0.03 |
| distance de stop brute (pts) | 1828 | +0.088 | 0.001 | 0.013 | +0.02 | -0.07 | -0.09 | +0.10 | +0.01 |
| part du FVG hors canal de regression (%) | 1828 | +0.073 | 0.003 | 0.039 | -0.12 | +0.01 | -0.01 | +0.19 | -0.08 |
| part hors canal, cote oppose au trade (%) | 1828 | +0.075 | 0.003 | 0.039 | -0.11 | -0.00 | -0.02 | +0.20 | -0.08 |
| part hors canal, cote du trade (%) | 1828 | -0.022 | 0.338 | 1.000 | -0.07 | +0.09 | +0.10 | +0.04 | -0.19 |

Q1..Q5 : esperance brute (R) par quintile de la variable. Une variable utile montre une progression reguliere ET une p Bonferroni < 0,05. Avec 13 variables testees, une p brute de 0,05 arrive par hasard environ une fois sur 20.

### 3 bis. Filtre canal de la chaine de regressions : FVG hors du canal

Chaque touch porte la part de son FVG situee hors du canal de regression a la creation du FVG, que le filtre soit actif ou non. On compare les touches qui passeraient le filtre a ceux qui ne le passeraient pas, et au HASARD aux memes heures.
| cote | seuil | n passent | n refuses | E net passent | IC passent - refuses (brut) | passent - HASARD (brut, apparie) | verdict |
|---|---|---|---|---|---|---|---|
| un cote ou l'autre | >= 25 % | 1389 | 439 | -0.046 | [+0.002 ; +0.304] | +0.022 [-0.059 ; +0.110] | AIDE |
| un cote ou l'autre | >= 50 % | 1361 | 467 | -0.038 | [+0.021 ; +0.329] | +0.030 [-0.054 ; +0.118] | AIDE |
| un cote ou l'autre | >= 75 % | 1166 | 662 | -0.054 | [-0.053 ; +0.218] | +0.015 [-0.075 ; +0.113] | indetermine |
| un cote ou l'autre | >= 100 % | 1014 | 814 | -0.028 | [-0.002 ; +0.254] | +0.040 [-0.059 ; +0.141] | indetermine |
| cote oppose au trade (repli profond) | >= 25 % | 1365 | 463 | -0.038 | [+0.027 ; +0.326] | +0.031 [-0.053 ; +0.118] | AIDE |
| cote oppose au trade (repli profond) | >= 50 % | 1352 | 476 | -0.037 | [+0.025 ; +0.331] | +0.032 [-0.053 ; +0.120] | AIDE |
| cote oppose au trade (repli profond) | >= 75 % | 1160 | 668 | -0.052 | [-0.050 ; +0.224] | +0.016 [-0.075 ; +0.114] | indetermine |
| cote oppose au trade (repli profond) | >= 100 % | 1009 | 819 | -0.025 | [+0.004 ; +0.259] | +0.043 [-0.056 ; +0.147] | AIDE |
| cote du trade (extension) | >= 25 % | 24 | 1804 | -0.496 | [-0.848 ; +0.056] | -0.443 [-0.862 ; +0.050] | indetermine |
| cote du trade (extension) | >= 50 % | 9 | 1819 | -0.286 | [-0.989 ; +0.424] | -0.262 [-1.021 ; +0.404] | indetermine |
| cote du trade (extension) | >= 75 % | 6 | 1822 | -0.350 | [-1.028 ; +0.641] | -0.303 [-1.052 ; +0.639] | indetermine |
| cote du trade (extension) | >= 100 % | 5 | 1823 | -0.595 | [-1.052 ; +0.529] | -0.543 [-1.077 ; +0.551] | indetermine |

Mode RETOUR AU CANAL : lire la ligne << cote oppose au trade >> (un FVG SOUS le canal pour un ACHAT). Le seuil 100 % = FVG entierement hors du canal. Seuls les retours dans le canal precedes d'une condition FVG ont une valeur ; les retours SANS_FVG sont exclus de ce tableau.
Le filtre AIDE si les touches qui le passent font nettement mieux que ceux qu'il refuse (IC entierement > 0). Il ne suffit pas qu'il reduise le nombre de trades. Avec 9 lignes testees, une ligne favorable sur 9 peut etre due au hasard : la confirmer sur une autre periode.

### 3 ter. Mode retour : chemin A contre chemin B

| chemin | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| A : FVG hors canal (>= seuil) | 1203 | 15.3 % | 45.5 % | +0.05 | -0.03 | [-0.11 ; +0.05] |
| B : prix hors canal dans le FVG | 444 | 17.1 % | 59.7 % | -0.13 | -0.23 | [-0.36 ; -0.10] |

Difference A - B (R net) : IC 95 % [+0.039 ; +0.351].

### 4. Balayage du seuil Local (tous touches, toutes autres conditions ignorees)

| seuil Local | n | E net | IC 95 % |
|---|---|---|---|
| >= -40 | 926 | -0.050 | [-0.146 ; +0.045] |
| >= -30 | 711 | -0.039 | [-0.142 ; +0.069] |
| >= -20 | 558 | -0.037 | [-0.149 ; +0.077] |
| >= -10 | 409 | -0.020 | [-0.142 ; +0.099] |
| >= 0 | 265 | +0.043 | [-0.117 ; +0.205] |
| >= 10 | 142 | -0.060 | [-0.262 ; +0.144] |
| >= 20 | 61 | -0.152 | [-0.420 ; +0.139] |
| >= 30 | 27 | -0.524 | [-0.858 ; -0.135] |
| >= 40 | 12 | -0.398 | [-0.992 ; +0.210] |
| >= 50 | 6 | -0.806 | [-1.114 ; -0.238] |

Si l'esperance ne monte pas avec le seuil, le score Local ne trie pas les setups : le seuil ne fait que reduire le nombre de trades.

### 5. Decoupages

**Par timeframe du FVG**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| H1 | 262 | 17.9 % | 56.1 % | -0.06 | -0.16 | [-0.33 ; +0.01] |
| M15 | 573 | 14.3 % | 47.5 % | +0.01 | -0.07 | [-0.18 ; +0.05] |
| M30 | 318 | 14.5 % | 48.4 % | -0.05 | -0.13 | [-0.27 ; +0.02] |
| M5 | 675 | 16.4 % | 49.6 % | +0.03 | -0.06 | [-0.17 ; +0.06] |

**Par heure NY du touch**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| 00 | 55 | 12.7 % | 60.0 % | -0.20 | -0.31 | [-0.64 ; +0.04] |
| 01 | 68 | 23.5 % | 42.6 % | +0.22 | +0.12 | [-0.22 ; +0.47] |
| 02 | 55 | 10.9 % | 41.8 % | +0.00 | -0.09 | [-0.41 ; +0.25] |
| 03 | 79 | 16.5 % | 57.0 % | -0.10 | -0.20 | [-0.51 ; +0.16] |
| 04 | 70 | 18.6 % | 41.4 % | +0.21 | +0.10 | [-0.26 ; +0.51] |
| 05 | 63 | 11.1 % | 55.6 % | -0.19 | -0.31 | [-0.62 ; +0.04] |
| 06 | 65 | 9.2 % | 50.8 % | -0.15 | -0.26 | [-0.54 ; +0.08] |
| 07 | 51 | 15.7 % | 62.7 % | -0.10 | -0.21 | [-0.59 ; +0.24] |
| 08 | 80 | 18.8 % | 61.3 % | -0.08 | -0.17 | [-0.47 ; +0.17] |
| 09 | 100 | 26.0 % | 48.0 % | +0.18 | +0.11 | [-0.17 ; +0.41] |
| 10 | 106 | 17.9 % | 50.9 % | -0.01 | -0.07 | [-0.33 ; +0.21] |
| 11 | 114 | 2.6 % | 54.4 % | -0.31 | -0.37 | [-0.55 ; -0.15] |
| 12 | 112 | 8.9 % | 55.4 % | -0.24 | -0.31 | [-0.52 ; -0.07] |
| 13 | 126 | 10.3 % | 50.0 % | -0.09 | -0.17 | [-0.40 ; +0.10] |
| 14 | 102 | 11.8 % | 53.9 % | -0.13 | -0.21 | [-0.45 ; +0.03] |
| 15 | 95 | 20.0 % | 38.9 % | +0.23 | +0.15 | [-0.13 ; +0.45] |
| 16 | 66 | 22.7 % | 47.0 % | +0.26 | +0.17 | [-0.19 ; +0.58] |
| 17 | 60 | 23.3 % | 46.7 % | +0.16 | +0.06 | [-0.31 ; +0.40] |
| 18 | 66 | 22.7 % | 39.4 % | +0.35 | +0.28 | [-0.07 ; +0.65] |
| 19 | 55 | 10.9 % | 54.5 % | -0.07 | -0.15 | [-0.51 ; +0.21] |
| 20 | 67 | 29.9 % | 40.3 % | +0.32 | +0.25 | [-0.15 ; +0.63] |
| 21 | 54 | 18.5 % | 38.9 % | +0.16 | +0.07 | [-0.30 ; +0.45] |
| 22 | 56 | 16.1 % | 44.6 % | +0.10 | +0.01 | [-0.33 ; +0.37] |
| 23 | 63 | 6.3 % | 49.2 % | -0.29 | -0.38 | [-0.61 ; -0.12] |

**Par jour de la semaine (NY)**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| 1-lun | 330 | 16.4 % | 47.9 % | +0.06 | -0.02 | [-0.18 ; +0.15] |
| 2-mar | 252 | 14.7 % | 50.8 % | -0.05 | -0.13 | [-0.28 ; +0.05] |
| 3-mer | 264 | 17.8 % | 50.0 % | +0.05 | -0.03 | [-0.19 ; +0.16] |
| 4-jeu | 223 | 14.8 % | 49.8 % | -0.00 | -0.07 | [-0.24 ; +0.12] |
| 5-ven | 264 | 13.6 % | 50.4 % | -0.07 | -0.15 | [-0.35 ; +0.08] |
| 6-sam | 126 | 11.9 % | 46.0 % | -0.10 | -0.21 | [-0.41 ; +0.03] |
| 7-dim | 369 | 17.3 % | 50.9 % | +0.01 | -0.09 | [-0.23 ; +0.06] |

**Par sens**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| VENTE | 884 | 15.2 % | 51.7 % | -0.05 | -0.14 | [-0.24 ; -0.04] |
| ACHAT | 944 | 16.1 % | 47.8 % | +0.04 | -0.04 | [-0.13 ; +0.05] |


### 6. Combien de donnees faut-il ?

Esperance nette observee -0.088 R, ecart-type 1.21 R : il faudrait environ **1466** trades pour qu'une esperance de cette taille soit significative (5 %, puissance 80 %).

## 8. Entonnoir de decisions

| etape | nombre | part des touches |
|---|---|---|
| touches de FVG neuf | 2012 | 100 % |
| armes | 1899 | 94.4 % |
| confirmations | 0 |  |
| annules / expires | 252 |  |
| refus a l'entree | 643 |  |
| signaux / entrees | 1004 | 49.9 % |

**Raisons des refus d'armement**
| code | nombre | part |
|---|---|---|
| MAX_TRADES | 113 | 100.0 % |
