# Rapport V MODEL v2.2


## 1. Trades fictifs : chaque touch de FVG neuf, arme ou refuse

Regle fixe et identique pour tous : entree a la cloture de la bougie de touch, 1 R = extreme de la bougie + buffer (borne 20..42 pts), sortie a +2.2 R ou -1 R, sinon valorisation apres l'horizon. Net = brut - spread/R.
| mesure | valeur |
|---|---|
| reference HASARD : n | 17218 |
| reference HASARD : esperance brute (R) | +0.014 |
| reference HASARD : taux TP1 avant SL | 27.9 % sur 12921 |
| **touches - HASARD, apparie par heure : esperance brute (R)** | **+0.009  IC 95 % [-0.056 ; +0.075]** |
| touches - HASARD, apparie par heure : taux TP1 | -2.0 points  IC 95 % [-4.9 ; +0.8] |
| part des touches couverte par l'appariement | 100.0 % |
| touches suivis | 2119 |
| esperance brute (R) | +0.021 |
| cout moyen du spread (R) | -0.093 |
| esperance nette (R) | -0.072 |
| IC 95 % nette (bootstrap) | [-0.134 ; -0.009] |
| p-value brute vs 0 (hasard) | 0.427 |
| taux TP1 avant SL (resolus) | 25.5 % sur 1394 |
| taux theorique sans memoire 1/(1+2.2) | 31.2 % |

Lecture : la comparaison qui compte est touches contre HASARD (memes bougies, meme regle de sortie, entrees tirees au hasard). Le taux theorique de 31.2 % est seulement indicatif : la regle prudente (TP et SL dans la meme bougie = perte) et le controle bougie par bougie le biaisent vers le bas, meme sans aucun edge. Un edge reel = esperance brute des touches nettement superieure a celle du HASARD (IC de la difference > 0).

### 1 bis. Le score Local au moment du touch

| population (10h-15h NY) | n | Local moyen (sens) | part Local >= 48 |
|---|---|---|---|
| touches de FVG | 654 | -38.6 | 0.0 % |
| bougies au hasard | 3624 | -0.3 | 20.3 % |

Un touch de FVG haussier se produit quand le prix vient de BAISSER : les scores rapides (M1, M5) sont alors au plus bas. Si la part des touches avec Local >= 48 est nettement inferieure a celle des bougies au hasard, la condition d'armement contredit le setup qu'elle est censee filtrer.

### 2. Valeur de chaque filtre

| groupe | n | TP1 | SL | E brut | E net | IC 95 % net | IC arme - refuse | verdict |
|---|---|---|---|---|---|---|---|---|
| OK (arme) | 1151 | 15.3 % | 47.3 % | +0.01 | -0.06 | [-0.14 ; +0.03] |  | reference |
| HASARD (toutes heures) | 17218 | 20.9 % | 54.1 % | +0.01 | -0.12 | [-0.14 ; -0.10] |  | etalon |
| HASARD (10h-15h NY) | 3624 | 17.6 % | 49.4 % | +0.01 | -0.09 | [-0.13 ; -0.05] |  | etalon fenetre |
| SPREAD_SL | 529 | 22.3 % | 56.1 % | +0.04 | -0.11 | [-0.23 ; +0.02] | [-0.09 ; +0.19] | indetermine |
| SL_LARGE | 210 | 7.1 % | 42.4 % | -0.10 | -0.17 | [-0.31 ; -0.03] | [-0.03 ; +0.27] | indetermine |
| NON_ARME | 161 | 21.7 % | 47.2 % | +0.15 | +0.09 | [-0.14 ; +0.32] | [-0.39 ; +0.10] | indetermine |
| SANS_FVG | 41 | 14.6 % | 46.3 % | +0.09 | -0.01 | [-0.38 ; +0.42] | [-0.45 ; +0.35] | indetermine |
| SPREAD | 25 | 24.0 % | 52.0 % | +0.15 | -0.34 | [-0.91 ; +0.28] | [-0.42 ; +0.92] | indetermine |
| CIBLE | 2 | 0.0 % | 0.0 % | +0.55 | +0.53 | [+0.09 ; +0.98] | [-1.09 ; -0.09] | NUISIBLE (refuses nettement meilleurs) |

Tous les IC de ce rapport (sauf section 7) sont obtenus en reechantillonnant des JOURS entiers : les touches d'une meme journee partagent le meme chemin de prix et ne sont pas independants.
Un filtre est UTILE si les touches qu'il refuse font nettement moins bien que ceux qu'on arme (IC de la difference entierement > 0). FENETRE, AGE, CONCURRENT et SETUP_ARME ne sont pas des filtres de qualite mais leur resultat dit si l'on rate quelque chose. Attention : avec 9 groupes, un IC a 95 % qui exclut 0 par pur hasard est attendu environ 0.5 fois ; ne retenir que ce qui se repete sur une autre periode.

### 3. Quelles variables predisent le resultat ?

| variable | n | rho Spearman | p perm. | p Bonferroni | Q1 (bas) | Q2 | Q3 | Q4 | Q5 (haut) |
|---|---|---|---|---|---|---|---|---|---|
| score Local dans le sens du trade | 2119 | +0.018 | 0.432 | 1.000 | +0.08 | -0.03 | +0.04 | +0.10 | -0.09 |
| score Global (sens) | 2119 | -0.004 | 0.850 | 1.000 | +0.01 | +0.12 | -0.00 | -0.00 | -0.01 |
| score Superieur (sens) | 2119 | -0.022 | 0.298 | 1.000 | +0.06 | +0.05 | -0.06 | -0.04 | +0.09 |
| score M5 (sens) | 2119 | +0.007 | 0.718 | 1.000 | +0.02 | +0.03 | +0.05 | +0.05 | -0.05 |
| score M15 (sens) | 2119 | -0.016 | 0.474 | 1.000 | -0.04 | +0.03 | +0.12 | -0.01 | +0.01 |
| score H1 (sens) | 2119 | -0.001 | 0.965 | 1.000 | -0.03 | +0.09 | -0.01 | +0.03 | +0.02 |
| score H4 (sens) | 2119 | -0.006 | 0.771 | 1.000 | +0.08 | -0.05 | +0.03 | -0.04 | +0.09 |
| age du FVG (bougies) | 2119 | +0.000 | 1.000 | 1.000 | -0.03 | +0.03 | +0.11 | +0.08 | -0.08 |
| taille du FVG / ATR M5 | 2119 | -0.044 | 0.047 | 0.610 | +0.09 | -0.03 | +0.12 | -0.01 | -0.06 |
| distance de stop brute (pts) | 2119 | +0.051 | 0.014 | 0.182 | +0.04 | +0.13 | -0.08 | +0.07 | -0.04 |
| part du FVG hors canal de regression (%) | 2119 | +0.014 | 0.531 | 1.000 | +0.01 | +0.08 | -0.04 | +0.03 | +0.02 |
| part hors canal, cote oppose au trade (%) | 2119 | +0.018 | 0.399 | 1.000 | -0.02 | +0.10 | -0.04 | +0.05 | +0.02 |
| part hors canal, cote du trade (%) | 2119 | -0.055 | 0.008 | 0.104 | -0.03 | +0.04 | +0.11 | +0.10 | -0.11 |

Q1..Q5 : esperance brute (R) par quintile de la variable. Une variable utile montre une progression reguliere ET une p Bonferroni < 0,05. Avec 13 variables testees, une p brute de 0,05 arrive par hasard environ une fois sur 20.

### 3 bis. Filtre canal de la chaine de regressions : FVG hors du canal

Chaque touch porte la part de son FVG situee hors du canal de regression a la creation du FVG, que le filtre soit actif ou non. On compare les touches qui passeraient le filtre a ceux qui ne le passeraient pas, et au HASARD aux memes heures.
| cote | seuil | n passent | n refuses | E net passent | IC passent - refuses (brut) | passent - HASARD (brut, apparie) | verdict |
|---|---|---|---|---|---|---|---|
| un cote ou l'autre | >= 25 % | 1544 | 575 | -0.071 | [-0.164 ; +0.129] | +0.005 [-0.068 ; +0.080] | indetermine |
| un cote ou l'autre | >= 50 % | 1516 | 603 | -0.060 | [-0.129 ; +0.165] | +0.016 [-0.057 ; +0.090] | indetermine |
| un cote ou l'autre | >= 75 % | 1246 | 873 | -0.080 | [-0.156 ; +0.093] | -0.004 [-0.086 ; +0.083] | indetermine |
| un cote ou l'autre | >= 100 % | 1068 | 1051 | -0.077 | [-0.146 ; +0.113] | +0.000 [-0.090 ; +0.099] | indetermine |
| cote oppose au trade (repli profond) | >= 25 % | 1524 | 595 | -0.062 | [-0.130 ; +0.156] | +0.013 [-0.061 ; +0.088] | indetermine |
| cote oppose au trade (repli profond) | >= 50 % | 1509 | 610 | -0.060 | [-0.126 ; +0.166] | +0.016 [-0.057 ; +0.090] | indetermine |
| cote oppose au trade (repli profond) | >= 75 % | 1240 | 879 | -0.081 | [-0.157 ; +0.091] | -0.005 [-0.087 ; +0.083] | indetermine |
| cote oppose au trade (repli profond) | >= 100 % | 1063 | 1056 | -0.078 | [-0.150 ; +0.108] | -0.001 [-0.093 ; +0.096] | indetermine |
| cote du trade (extension) | >= 25 % | 20 | 2099 | -0.703 | [-1.020 ; -0.092] | -0.602 [-1.011 ; -0.050] | NUIT |
| cote du trade (extension) | >= 50 % | 7 | 2112 | -0.184 | [-1.049 ; +1.366] | -0.097 [-1.055 ; +1.512] | indetermine |
| cote du trade (extension) | >= 75 % | 6 | 2113 | -0.022 | [-1.048 ; +2.163] | +0.055 [-1.063 ; +2.202] | indetermine |
| cote du trade (extension) | >= 100 % | 5 | 2114 | +0.183 | [-1.047 ; +2.202] | +0.270 [-1.068 ; +2.280] | indetermine |

Mode RETOUR AU CANAL : lire la ligne << cote oppose au trade >> (un FVG SOUS le canal pour un ACHAT). Le seuil 100 % = FVG entierement hors du canal. Seuls les retours dans le canal precedes d'une condition FVG ont une valeur ; les retours SANS_FVG sont exclus de ce tableau.
Le filtre AIDE si les touches qui le passent font nettement mieux que ceux qu'il refuse (IC entierement > 0). Il ne suffit pas qu'il reduise le nombre de trades. Avec 9 lignes testees, une ligne favorable sur 9 peut etre due au hasard : la confirmer sur une autre periode.

### 3 ter. Mode retour : chemin A contre chemin B

| chemin | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| A : FVG hors canal (>= seuil) | 1365 | 15.0 % | 46.7 % | +0.02 | -0.07 | [-0.15 ; +0.01] |
| B : prix hors canal dans le FVG | 552 | 19.9 % | 55.3 % | -0.01 | -0.12 | [-0.25 ; +0.01] |

Difference A - B (R net) : IC 95 % [-0.093 ; +0.204].

### 4. Balayage du seuil Local (tous touches, toutes autres conditions ignorees)

| seuil Local | n | E net | IC 95 % |
|---|---|---|---|
| >= -40 | 967 | -0.072 | [-0.158 ; +0.013] |
| >= -30 | 683 | -0.118 | [-0.212 ; -0.015] |
| >= -20 | 499 | -0.162 | [-0.267 ; -0.054] |
| >= -10 | 351 | -0.142 | [-0.265 ; -0.020] |
| >= 0 | 214 | -0.072 | [-0.225 ; +0.102] |
| >= 10 | 94 | -0.031 | [-0.284 ; +0.231] |
| >= 20 | 29 | -0.194 | [-0.622 ; +0.261] |
| >= 30 | 14 | -0.406 | [-0.899 ; +0.159] |
| >= 40 | 5 | -0.192 | [-1.207 ; +1.091] |

Si l'esperance ne monte pas avec le seuil, le score Local ne trie pas les setups : le seuil ne fait que reduire le nombre de trades.

### 5. Decoupages

**Par timeframe du FVG**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| H1 | 284 | 19.0 % | 58.1 % | -0.07 | -0.18 | [-0.36 ; -0.00] |
| M15 | 674 | 14.1 % | 47.0 % | +0.01 | -0.07 | [-0.17 ; +0.03] |
| M30 | 342 | 16.7 % | 48.8 % | +0.01 | -0.08 | [-0.22 ; +0.07] |
| M5 | 819 | 18.3 % | 47.5 % | +0.07 | -0.03 | [-0.14 ; +0.09] |

**Par heure NY du touch**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| 00 | 71 | 22.5 % | 49.3 % | +0.11 | -0.02 | [-0.37 ; +0.36] |
| 01 | 72 | 11.1 % | 52.8 % | -0.10 | -0.21 | [-0.49 ; +0.09] |
| 02 | 60 | 13.3 % | 43.3 % | -0.05 | -0.14 | [-0.43 ; +0.17] |
| 03 | 73 | 19.2 % | 57.5 % | -0.05 | -0.17 | [-0.49 ; +0.20] |
| 04 | 87 | 20.7 % | 49.4 % | +0.13 | +0.01 | [-0.28 ; +0.31] |
| 05 | 59 | 22.0 % | 44.1 % | +0.19 | +0.08 | [-0.28 ; +0.46] |
| 06 | 62 | 22.6 % | 43.5 % | +0.22 | +0.11 | [-0.26 ; +0.48] |
| 07 | 60 | 21.7 % | 60.0 % | -0.03 | -0.19 | [-0.59 ; +0.27] |
| 08 | 68 | 14.7 % | 69.1 % | -0.30 | -0.40 | [-0.66 ; -0.09] |
| 09 | 111 | 18.9 % | 56.8 % | -0.04 | -0.11 | [-0.36 ; +0.17] |
| 10 | 136 | 11.8 % | 52.9 % | -0.13 | -0.18 | [-0.39 ; +0.04] |
| 11 | 133 | 9.0 % | 47.4 % | -0.15 | -0.22 | [-0.42 ; -0.01] |
| 12 | 160 | 12.5 % | 44.4 % | -0.02 | -0.09 | [-0.28 ; +0.11] |
| 13 | 116 | 12.9 % | 56.9 % | -0.19 | -0.27 | [-0.48 ; -0.05] |
| 14 | 109 | 11.9 % | 47.7 % | -0.03 | -0.12 | [-0.33 ; +0.15] |
| 15 | 80 | 20.0 % | 45.0 % | +0.13 | +0.03 | [-0.28 ; +0.35] |
| 16 | 89 | 12.4 % | 47.2 % | -0.00 | -0.08 | [-0.35 ; +0.19] |
| 17 | 79 | 19.0 % | 51.9 % | +0.04 | -0.06 | [-0.43 ; +0.32] |
| 18 | 87 | 17.2 % | 43.7 % | +0.16 | +0.07 | [-0.23 ; +0.37] |
| 19 | 63 | 17.5 % | 44.4 % | +0.15 | +0.05 | [-0.32 ; +0.42] |
| 20 | 104 | 21.2 % | 47.1 % | +0.11 | +0.01 | [-0.26 ; +0.29] |
| 21 | 75 | 29.3 % | 38.7 % | +0.41 | +0.33 | [-0.00 ; +0.66] |
| 22 | 88 | 23.9 % | 39.8 % | +0.33 | +0.24 | [-0.04 ; +0.54] |
| 23 | 77 | 15.6 % | 42.9 % | -0.04 | -0.13 | [-0.40 ; +0.17] |

**Par jour de la semaine (NY)**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| 1-lun | 310 | 17.1 % | 50.3 % | +0.04 | -0.05 | [-0.22 ; +0.15] |
| 2-mar | 287 | 13.6 % | 52.6 % | -0.10 | -0.18 | [-0.32 ; -0.02] |
| 3-mer | 337 | 19.3 % | 52.2 % | +0.02 | -0.07 | [-0.22 ; +0.09] |
| 4-jeu | 270 | 17.4 % | 47.4 % | +0.07 | -0.00 | [-0.13 ; +0.12] |
| 5-ven | 273 | 13.6 % | 46.5 % | -0.05 | -0.13 | [-0.30 ; +0.07] |
| 6-sam | 190 | 12.1 % | 44.7 % | +0.02 | -0.12 | [-0.31 ; +0.09] |
| 7-dim | 452 | 20.4 % | 47.6 % | +0.10 | -0.01 | [-0.17 ; +0.15] |

**Par sens**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| VENTE | 1013 | 17.6 % | 49.1 % | +0.03 | -0.06 | [-0.15 ; +0.03] |
| ACHAT | 1106 | 16.1 % | 48.9 % | +0.01 | -0.08 | [-0.17 ; +0.00] |


### 6. Combien de donnees faut-il ?

Esperance nette observee -0.072 R, ecart-type 1.22 R : il faudrait environ **2262** trades pour qu'une esperance de cette taille soit significative (5 %, puissance 80 %).

## 8. Entonnoir de decisions

| etape | nombre | part des touches |
|---|---|---|
| touches de FVG neuf | 2225 | 100 % |
| armes | 2107 | 94.7 % |
| confirmations | 0 |  |
| annules / expires | 190 |  |
| refus a l'entree | 766 |  |
| signaux / entrees | 1151 | 51.7 % |

**Raisons des refus d'armement**
| code | nombre | part |
|---|---|---|
| MAX_TRADES | 118 | 100.0 % |
