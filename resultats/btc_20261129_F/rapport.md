# Rapport V MODEL v2.2


## 1. Trades fictifs : chaque touch de FVG neuf, arme ou refuse

Regle fixe et identique pour tous : entree a la cloture de la bougie de touch, 1 R = extreme de la bougie + buffer (borne 20..42 pts), sortie a +2.2 R ou -1 R, sinon valorisation apres l'horizon. Net = brut - spread/R.
| mesure | valeur |
|---|---|
| reference HASARD : n | 17218 |
| reference HASARD : esperance brute (R) | +0.014 |
| reference HASARD : taux TP1 avant SL | 27.9 % sur 12921 |
| **touches - HASARD, apparie par heure : esperance brute (R)** | **-0.014  IC 95 % [-0.067 ; +0.042]** |
| touches - HASARD, apparie par heure : taux TP1 | -1.5 points  IC 95 % [-3.6 ; +0.6] |
| part des touches couverte par l'appariement | 100.0 % |
| touches suivis | 3077 |
| esperance brute (R) | +0.000 |
| cout moyen du spread (R) | -0.109 |
| esperance nette (R) | -0.108 |
| IC 95 % nette (bootstrap) | [-0.158 ; -0.058] |
| p-value brute vs 0 (hasard) | 0.987 |
| taux TP1 avant SL (resolus) | 26.2 % sur 2256 |
| taux theorique sans memoire 1/(1+2.2) | 31.2 % |

Lecture : la comparaison qui compte est touches contre HASARD (memes bougies, meme regle de sortie, entrees tirees au hasard). Le taux theorique de 31.2 % est seulement indicatif : la regle prudente (TP et SL dans la meme bougie = perte) et le controle bougie par bougie le biaisent vers le bas, meme sans aucun edge. Un edge reel = esperance brute des touches nettement superieure a celle du HASARD (IC de la difference > 0).

### 1 bis. Le score Local au moment du touch

| population (10h-15h NY) | n | Local moyen (sens) | part Local >= 48 |
|---|---|---|---|
| touches de FVG | 932 | -44.2 | 0.3 % |
| bougies au hasard | 3624 | -0.3 | 20.3 % |

Un touch de FVG haussier se produit quand le prix vient de BAISSER : les scores rapides (M1, M5) sont alors au plus bas. Si la part des touches avec Local >= 48 est nettement inferieure a celle des bougies au hasard, la condition d'armement contredit le setup qu'elle est censee filtrer.

### 2. Valeur de chaque filtre

| groupe | n | TP1 | SL | E brut | E net | IC 95 % net | IC arme - refuse | verdict |
|---|---|---|---|---|---|---|---|---|
| OK (arme) | 1350 | 19.5 % | 53.8 % | +0.00 | -0.10 | [-0.16 ; -0.03] |  | reference |
| HASARD (toutes heures) | 17218 | 20.9 % | 54.1 % | +0.01 | -0.12 | [-0.14 ; -0.10] |  | etalon |
| HASARD (10h-15h NY) | 3624 | 17.6 % | 49.4 % | +0.01 | -0.09 | [-0.13 ; -0.05] |  | etalon fenetre |
| NON_ARME | 1532 | 19.8 % | 54.8 % | +0.02 | -0.10 | [-0.17 ; -0.02] | [-0.08 ; +0.08] | indetermine |
| SL_LARGE | 110 | 9.1 % | 44.5 % | -0.11 | -0.18 | [-0.38 ; +0.02] | [-0.13 ; +0.30] | indetermine |
| SANS_FVG | 40 | 17.5 % | 62.5 % | -0.17 | -0.25 | [-0.66 ; +0.25] | [-0.37 ; +0.57] | indetermine |
| SPREAD | 35 | 20.0 % | 68.6 % | -0.17 | -0.68 | [-1.08 ; -0.18] | [+0.05 ; +1.01] | UTILE (refuses nettement moins bons) |
| CIBLE | 9 | 0.0 % | 33.3 % | -0.01 | -0.05 | [-0.54 ; +0.46] | [-0.57 ; +0.52] | indetermine |
| LOT | 1 | 0.0 % | 0.0 % | +0.09 | +0.08 | [n/d ; n/d] | [n/d ; n/d] | trop peu de donnees |

Tous les IC de ce rapport (sauf section 7) sont obtenus en reechantillonnant des JOURS entiers : les touches d'une meme journee partagent le meme chemin de prix et ne sont pas independants.
Un filtre est UTILE si les touches qu'il refuse font nettement moins bien que ceux qu'on arme (IC de la difference entierement > 0). FENETRE, AGE, CONCURRENT et SETUP_ARME ne sont pas des filtres de qualite mais leur resultat dit si l'on rate quelque chose. Attention : avec 9 groupes, un IC a 95 % qui exclut 0 par pur hasard est attendu environ 0.5 fois ; ne retenir que ce qui se repete sur une autre periode.

### 3. Quelles variables predisent le resultat ?

| variable | n | rho Spearman | p perm. | p Bonferroni | Q1 (bas) | Q2 | Q3 | Q4 | Q5 (haut) |
|---|---|---|---|---|---|---|---|---|---|
| score Local dans le sens du trade | 3077 | +0.005 | 0.781 | 1.000 | +0.09 | -0.05 | -0.02 | +0.03 | -0.04 |
| score Global (sens) | 3077 | +0.006 | 0.768 | 1.000 | -0.02 | -0.01 | +0.03 | +0.03 | -0.02 |
| score Superieur (sens) | 3077 | +0.002 | 0.894 | 1.000 | -0.05 | -0.01 | +0.04 | -0.01 | +0.03 |
| score M5 (sens) | 3077 | -0.010 | 0.546 | 1.000 | -0.00 | +0.04 | +0.03 | +0.01 | -0.08 |
| score M15 (sens) | 3077 | -0.009 | 0.600 | 1.000 | +0.01 | -0.04 | -0.00 | +0.01 | +0.04 |
| score H1 (sens) | 3077 | +0.009 | 0.631 | 1.000 | -0.09 | -0.01 | +0.02 | +0.05 | +0.03 |
| score H4 (sens) | 3077 | -0.018 | 0.342 | 1.000 | +0.05 | +0.01 | -0.08 | +0.09 | -0.06 |
| age du FVG (bougies) | 3077 | +0.000 | 1.000 | 1.000 | -0.09 | +0.05 | +0.04 | -0.02 | +0.02 |
| taille du FVG / ATR M5 | 3077 | +0.004 | 0.822 | 1.000 | -0.04 | +0.08 | -0.01 | -0.08 | +0.06 |
| distance de stop brute (pts) | 3077 | +0.028 | 0.144 | 1.000 | +0.05 | +0.02 | +0.09 | -0.08 | -0.08 |
| part du FVG hors canal de regression (%) | 3075 | +0.013 | 0.488 | 1.000 | -0.03 | +0.07 | -0.02 | +0.01 | -0.03 |
| part hors canal, cote oppose au trade (%) | 3075 | +0.010 | 0.594 | 1.000 | -0.01 | +0.06 | -0.02 | +0.01 | -0.03 |
| part hors canal, cote du trade (%) | 3075 | +0.028 | 0.113 | 1.000 | -0.09 | +0.06 | +0.01 | -0.02 | +0.05 |

Q1..Q5 : esperance brute (R) par quintile de la variable. Une variable utile montre une progression reguliere ET une p Bonferroni < 0,05. Avec 13 variables testees, une p brute de 0,05 arrive par hasard environ une fois sur 20.

### 3 bis. Filtre canal de la chaine de regressions : FVG hors du canal

Chaque touch porte la part de son FVG situee hors du canal de regression a la creation du FVG, que le filtre soit actif ou non. On compare les touches qui passeraient le filtre a ceux qui ne le passeraient pas, et au HASARD aux memes heures.
| cote | seuil | n passent | n refuses | E net passent | IC passent - refuses (brut) | passent - HASARD (brut, apparie) | verdict |
|---|---|---|---|---|---|---|---|
| un cote ou l'autre | >= 25 % | 2120 | 955 | -0.115 | [-0.171 ; +0.059] | -0.028 [-0.088 ; +0.037] | indetermine |
| un cote ou l'autre | >= 50 % | 2098 | 977 | -0.111 | [-0.156 ; +0.076] | -0.024 [-0.083 ; +0.042] | indetermine |
| un cote ou l'autre | >= 75 % | 1601 | 1474 | -0.110 | [-0.129 ; +0.075] | -0.024 [-0.092 ; +0.047] | indetermine |
| un cote ou l'autre | >= 100 % | 1244 | 1831 | -0.107 | [-0.124 ; +0.080] | -0.025 [-0.100 ; +0.060] | indetermine |
| cote oppose au trade (repli profond) | >= 25 % | 2105 | 970 | -0.116 | [-0.176 ; +0.059] | -0.029 [-0.089 ; +0.037] | indetermine |
| cote oppose au trade (repli profond) | >= 50 % | 2092 | 983 | -0.113 | [-0.163 ; +0.072] | -0.025 [-0.085 ; +0.040] | indetermine |
| cote oppose au trade (repli profond) | >= 75 % | 1595 | 1480 | -0.113 | [-0.133 ; +0.072] | -0.026 [-0.095 ; +0.046] | indetermine |
| cote oppose au trade (repli profond) | >= 100 % | 1239 | 1836 | -0.111 | [-0.131 ; +0.075] | -0.028 [-0.104 ; +0.057] | indetermine |
| cote du trade (extension) | >= 25 % | 15 | 3060 | +0.056 | [-0.676 ; +1.008] | +0.142 [-0.653 ; +0.944] | indetermine |
| cote du trade (extension) | >= 50 % | 6 | 3069 | +0.467 | [-1.018 ; +2.216] | +0.596 [-1.090 ; +2.192] | indetermine |
| cote du trade (extension) | >= 75 % | 6 | 3069 | +0.467 | [-1.018 ; +2.216] | +0.596 [-1.090 ; +2.192] | indetermine |
| cote du trade (extension) | >= 100 % | 5 | 3070 | +0.803 | [-1.018 ; +2.237] | +0.899 [-1.090 ; +2.324] | indetermine |

Mode RETOUR AU CANAL : lire la ligne << cote oppose au trade >> (un FVG SOUS le canal pour un ACHAT). Le seuil 100 % = FVG entierement hors du canal. Seuls les retours dans le canal precedes d'une condition FVG ont une valeur ; les retours SANS_FVG sont exclus de ce tableau.
Le filtre AIDE si les touches qui le passent font nettement mieux que ceux qu'il refuse (IC entierement > 0). Il ne suffit pas qu'il reduise le nombre de trades. Avec 9 lignes testees, une ligne favorable sur 9 peut etre due au hasard : la confirmer sur une autre periode.

### 3 ter. Mode retour : chemin A contre chemin B

| chemin | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| A : FVG hors canal (>= seuil) | 1017 | 16.5 % | 51.0 % | -0.02 | -0.12 | [-0.19 ; -0.04] |
| B : prix hors canal dans le FVG | 488 | 23.0 % | 58.0 % | +0.02 | -0.11 | [-0.22 ; +0.01] |

Difference A - B (R net) : IC 95 % [-0.148 ; +0.137].

### 4. Balayage du seuil Local (tous touches, toutes autres conditions ignorees)

| seuil Local | n | E net | IC 95 % |
|---|---|---|---|
| >= -40 | 1146 | -0.123 | [-0.208 ; -0.034] |
| >= -30 | 732 | -0.118 | [-0.230 ; -0.002] |
| >= -20 | 449 | -0.087 | [-0.232 ; +0.058] |
| >= -10 | 283 | -0.079 | [-0.255 ; +0.094] |
| >= 0 | 162 | +0.015 | [-0.207 ; +0.259] |
| >= 10 | 82 | -0.180 | [-0.455 ; +0.102] |
| >= 20 | 38 | -0.036 | [-0.435 ; +0.389] |
| >= 30 | 21 | -0.041 | [-0.622 ; +0.582] |
| >= 40 | 12 | +0.011 | [-0.730 ; +0.752] |
| >= 50 | 7 | -0.100 | [-1.063 ; +0.906] |

Si l'esperance ne monte pas avec le seuil, le score Local ne trie pas les setups : le seuil ne fait que reduire le nombre de trades.

### 5. Decoupages

**Par timeframe du FVG**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| H1 | 538 | 23.6 % | 57.1 % | +0.07 | -0.05 | [-0.19 ; +0.08] |
| M15 | 990 | 17.0 % | 53.0 % | -0.03 | -0.14 | [-0.22 ; -0.05] |
| M30 | 295 | 22.0 % | 55.9 % | +0.02 | -0.11 | [-0.28 ; +0.07] |
| M5 | 1254 | 18.3 % | 53.3 % | -0.01 | -0.11 | [-0.18 ; -0.03] |

**Par heure NY du touch**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| 00 | 87 | 20.7 % | 55.2 % | +0.01 | -0.11 | [-0.35 ; +0.17] |
| 01 | 73 | 16.4 % | 49.3 % | +0.15 | +0.03 | [-0.27 ; +0.36] |
| 02 | 85 | 21.2 % | 49.4 % | +0.07 | -0.04 | [-0.32 ; +0.27] |
| 03 | 121 | 24.8 % | 52.9 % | +0.11 | -0.02 | [-0.27 ; +0.27] |
| 04 | 113 | 18.6 % | 60.2 % | -0.08 | -0.20 | [-0.44 ; +0.06] |
| 05 | 130 | 14.6 % | 57.7 % | -0.11 | -0.24 | [-0.47 ; +0.02] |
| 06 | 119 | 22.7 % | 52.1 % | +0.11 | -0.03 | [-0.28 ; +0.22] |
| 07 | 125 | 23.2 % | 61.6 % | -0.04 | -0.17 | [-0.43 ; +0.11] |
| 08 | 117 | 27.4 % | 59.0 % | +0.12 | -0.00 | [-0.26 ; +0.29] |
| 09 | 196 | 18.4 % | 59.7 % | -0.10 | -0.18 | [-0.36 ; +0.02] |
| 10 | 224 | 19.2 % | 53.6 % | -0.02 | -0.09 | [-0.27 ; +0.11] |
| 11 | 237 | 9.7 % | 52.3 % | -0.16 | -0.24 | [-0.38 ; -0.07] |
| 12 | 192 | 17.7 % | 56.2 % | -0.03 | -0.12 | [-0.30 ; +0.07] |
| 13 | 157 | 18.5 % | 47.1 % | +0.13 | +0.04 | [-0.18 ; +0.25] |
| 14 | 122 | 17.2 % | 51.6 % | -0.00 | -0.10 | [-0.32 ; +0.14] |
| 15 | 98 | 26.5 % | 48.0 % | +0.17 | +0.01 | [-0.26 ; +0.29] |
| 16 | 87 | 21.8 % | 51.7 % | +0.02 | -0.11 | [-0.43 ; +0.21] |
| 17 | 103 | 18.4 % | 52.4 % | +0.03 | -0.09 | [-0.36 ; +0.21] |
| 18 | 125 | 20.0 % | 55.2 % | +0.03 | -0.08 | [-0.32 ; +0.16] |
| 19 | 123 | 21.1 % | 56.1 % | +0.03 | -0.10 | [-0.34 ; +0.17] |
| 20 | 135 | 23.7 % | 56.3 % | +0.05 | -0.08 | [-0.33 ; +0.19] |
| 21 | 106 | 18.9 % | 54.7 % | -0.03 | -0.16 | [-0.41 ; +0.10] |
| 22 | 94 | 13.8 % | 47.9 % | -0.07 | -0.18 | [-0.43 ; +0.08] |
| 23 | 108 | 16.7 % | 51.9 % | -0.04 | -0.14 | [-0.42 ; +0.13] |

**Par jour de la semaine (NY)**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| 1-lun | 442 | 18.8 % | 60.2 % | -0.06 | -0.16 | [-0.30 ; -0.01] |
| 2-mar | 460 | 21.3 % | 56.7 % | +0.00 | -0.09 | [-0.21 ; +0.04] |
| 3-mer | 469 | 19.4 % | 56.7 % | -0.06 | -0.14 | [-0.26 ; -0.02] |
| 4-jeu | 412 | 22.3 % | 47.8 % | +0.15 | +0.07 | [-0.08 ; +0.22] |
| 5-ven | 342 | 22.5 % | 51.8 % | +0.08 | -0.01 | [-0.16 ; +0.14] |
| 6-sam | 419 | 15.0 % | 49.9 % | -0.02 | -0.21 | [-0.31 ; -0.10] |
| 7-dim | 533 | 16.1 % | 54.4 % | -0.05 | -0.17 | [-0.30 ; -0.03] |

**Par sens**
| groupe | n | TP1 | SL | E brut | E net | IC 95 % net |
|---|---|---|---|---|---|---|
| VENTE | 1535 | 19.4 % | 55.0 % | -0.02 | -0.13 | [-0.20 ; -0.05] |
| ACHAT | 1542 | 18.9 % | 53.3 % | +0.02 | -0.09 | [-0.17 ; -0.01] |


### 6. Combien de donnees faut-il ?

Esperance nette observee -0.108 R, ecart-type 1.28 R : il faudrait environ **1096** trades pour qu'une esperance de cette taille soit significative (5 %, puissance 80 %).

## 7. Trades

| mesure | valeur |
|---|---|
| trades | 1350 |
| jours avec trade | 340 |
| taux de gain | 30.8 % |
| esperance (R) | -0.095 |
| IC 95 % (bootstrap) | [-0.192 ; +0.004] |
| p-value vs 0 | 0.060 |
| somme (R) | -127.64 |
| profit factor | 0.86 |
| drawdown max (R) | -150.05 |
| trades necessaires pour conclure | 3004 |

**Par raison de sortie**
| sortie | n | part | E (R) |
|---|---|---|---|
| SL | 898 | 66.5 % | -1.03 |
| BE | 235 | 17.4 % | +0.33 |
| TRAIL_SL | 217 | 16.1 % | +3.31 |

Trades perdants passes d'abord par +1 R : 189 sur 917. Rendement capture / MFE moyen : -5.3 %.
Limite de perte journaliere 2.8 % = 17.5 R au risque de 0.16 % ; pire journee possible avec 7 trades a -1 R = 7 R. La limite journaliere ne peut PAS etre atteinte hors gaps/glissement : elle ne protege rien dans les conditions normales.

## 8. Entonnoir de decisions

| etape | nombre | part des touches |
|---|---|---|
| touches de FVG neuf | 3267 | 100 % |
| armes | 1548 | 47.4 % |
| confirmations | 0 |  |
| annules / expires | 43 |  |
| refus a l'entree | 155 |  |
| signaux / entrees | 1350 | 41.3 % |

**Raisons des refus d'armement**
| code | nombre | part |
|---|---|---|
| POSITION | 1370 | 79.7 % |
| JOUR_BLOQUE | 278 | 16.2 % |
| MAX_TRADES | 71 | 4.1 % |
