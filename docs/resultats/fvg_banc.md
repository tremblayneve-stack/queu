# Banc de mesure FVG

Regle de sortie identique pour toutes les entrees, HASARD compris : cloture M5, stop au dernier swing M5 + 0,2 ATR (borne 1 a 2,5 ATR), +2.0 R / -1 R, 48 bougies au plus. **Ecart** = esperance brute de l'hypothese moins celle du HASARD **a la meme heure NY et dans le meme sens**, IC 95 % par bootstrap de jours. Moities = meme ecart sur la 1re et la 2e moitie de la periode.

## NAS100_s_M5

491 jours (2025.01.08 -> 2026.11.30), coupure des moities au 2025.12.18. HASARD : 21199 entrees, esperance brute +0.008 R. Contacts et confirmations enregistres : 9156.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A | FVG M15 frais, premier contact | 3567 | +0.028 | -0.028 | **+0.020** | [-0.023 ; +0.066] | +0.011 | +0.029 | = hasard |
| B | FVG M15, tout contact (frais + reaction) | 6446 | +0.025 | -0.051 | **+0.018** | [-0.023 ; +0.063] | +0.019 | +0.019 | = hasard |
| C | A + ne d'une chasse de stops opposee | 1417 | +0.071 | +0.016 | **+0.064** | [-0.001 ; +0.133] | +0.004 | +0.118 | = hasard |
| D | A + liquidite non balayee a < 0,75 ATR | 841 | +0.055 | -0.013 | **+0.044** | [-0.045 ; +0.132] | +0.088 | +0.004 | = hasard |
| E | A + tendance H1 dans le sens | 2060 | +0.053 | -0.003 | **+0.045** | [-0.017 ; +0.108] | -0.015 | +0.113 | = hasard |
| F | A + zone discount / premium H1 | 1467 | -0.026 | -0.084 | **-0.036** | [-0.103 ; +0.027] | +0.007 | -0.079 | = hasard |
| G | A + 09:30-11:30 NY | 433 | +0.014 | -0.020 | **+0.006** | [-0.108 ; +0.121] | +0.031 | -0.012 | = hasard |
| H | A + chasse opposee dans les 3 h | 1197 | +0.066 | +0.009 | **+0.058** | [-0.010 ; +0.136] | +0.033 | +0.078 | = hasard |
| I | A + cascade avec un FVG H1 | 441 | +0.144 | +0.083 | **+0.136** | [+0.015 ; +0.268] | +0.086 | +0.186 | MEILLEUR et stable |
| J | A + confirmation M5 (entree a la confirmation) | 1483 | +0.020 | -0.044 | **+0.011** | [-0.061 ; +0.075] | -0.015 | +0.041 | = hasard |
| K | C + J : chasse, FVG, confirmation | 577 | +0.019 | -0.046 | **+0.012** | [-0.094 ; +0.113] | -0.122 | +0.157 | = hasard |
| L | 4 confluences sur 5 (profil conservateur) | 395 | +0.056 | -0.010 | **+0.046** | [-0.087 ; +0.163] | -0.064 | +0.170 | = hasard |
| M | 3 confluences sur 5 (profil agressif) | 873 | +0.034 | -0.033 | **+0.025** | [-0.066 ; +0.113] | -0.048 | +0.117 | = hasard |
| Z | controle : A a CONTRESENS | 3567 | -0.033 | -0.089 | **-0.041** | [-0.089 ; +0.005] | -0.022 | -0.059 | = hasard |

Meilleur ecart observe : **+0.136 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.145 R une fois sur 20. **p-value du meilleur = 0.060** : le meilleur ecart est a la portee du hasard seul (14 essais) ; rien ici n'est une decouverte.

## SP500_s_M5

491 jours (2025.01.08 -> 2026.11.30), coupure des moities au 2025.12.18. HASARD : 21199 entrees, esperance brute +0.001 R. Contacts et confirmations enregistres : 9697.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A | FVG M15 frais, premier contact | 3657 | +0.054 | -0.065 | **+0.055** | [+0.015 ; +0.096] | +0.047 | +0.064 | MEILLEUR et stable |
| B | FVG M15, tout contact (frais + reaction) | 6702 | +0.052 | -0.106 | **+0.053** | [+0.013 ; +0.094] | +0.048 | +0.061 | MEILLEUR et stable |
| C | A + ne d'une chasse de stops opposee | 1485 | +0.046 | -0.068 | **+0.044** | [-0.024 ; +0.119] | +0.028 | +0.058 | = hasard |
| D | A + liquidite non balayee a < 0,75 ATR | 859 | +0.111 | -0.038 | **+0.114** | [+0.023 ; +0.198] | +0.111 | +0.122 | MEILLEUR et stable |
| E | A + tendance H1 dans le sens | 2099 | +0.051 | -0.067 | **+0.054** | [-0.009 ; +0.108] | +0.036 | +0.080 | = hasard |
| F | A + zone discount / premium H1 | 1580 | +0.062 | -0.061 | **+0.059** | [-0.008 ; +0.129] | +0.094 | +0.024 | = hasard |
| G | A + 09:30-11:30 NY | 423 | +0.001 | -0.074 | **-0.016** | [-0.148 ; +0.116] | -0.064 | +0.047 | = hasard |
| H | A + chasse opposee dans les 3 h | 1231 | +0.052 | -0.065 | **+0.048** | [-0.026 ; +0.135] | -0.008 | +0.104 | = hasard |
| I | A + cascade avec un FVG H1 | 458 | +0.100 | -0.026 | **+0.104** | [-0.022 ; +0.235] | +0.064 | +0.163 | = hasard |
| J | A + confirmation M5 (entree a la confirmation) | 1630 | +0.035 | -0.094 | **+0.037** | [-0.024 ; +0.104] | +0.015 | +0.064 | = hasard |
| K | C + J : chasse, FVG, confirmation | 643 | +0.036 | -0.083 | **+0.039** | [-0.066 ; +0.144] | -0.027 | +0.100 | = hasard |
| L | 4 confluences sur 5 (profil conservateur) | 435 | +0.078 | -0.047 | **+0.083** | [-0.044 ; +0.203] | -0.032 | +0.221 | = hasard |
| M | 3 confluences sur 5 (profil agressif) | 983 | +0.024 | -0.104 | **+0.026** | [-0.053 ; +0.110] | +0.005 | +0.056 | = hasard |
| Z | controle : A a CONTRESENS | 3657 | -0.020 | -0.139 | **-0.022** | [-0.065 ; +0.020] | -0.001 | -0.045 | = hasard |

Meilleur ecart observe : **+0.114 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.153 R une fois sur 20. **p-value du meilleur = 0.140** : le meilleur ecart est a la portee du hasard seul (14 essais) ; rien ici n'est une decouverte.

## DJ30_s_M5

491 jours (2025.01.08 -> 2026.11.30), coupure des moities au 2025.12.18. HASARD : 21199 entrees, esperance brute +0.004 R. Contacts et confirmations enregistres : 9113.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A | FVG M15 frais, premier contact | 3470 | +0.040 | -0.035 | **+0.041** | [-0.003 ; +0.087] | +0.022 | +0.059 | = hasard |
| B | FVG M15, tout contact (frais + reaction) | 6273 | +0.016 | -0.088 | **+0.014** | [-0.027 ; +0.059] | +0.019 | +0.009 | = hasard |
| C | A + ne d'une chasse de stops opposee | 1415 | +0.014 | -0.057 | **+0.016** | [-0.053 ; +0.102] | +0.051 | -0.019 | = hasard |
| D | A + liquidite non balayee a < 0,75 ATR | 752 | +0.001 | -0.092 | **+0.004** | [-0.091 ; +0.098] | +0.023 | -0.015 | = hasard |
| E | A + tendance H1 dans le sens | 2032 | +0.034 | -0.040 | **+0.036** | [-0.023 ; +0.097] | +0.024 | +0.048 | = hasard |
| F | A + zone discount / premium H1 | 1520 | +0.047 | -0.033 | **+0.049** | [-0.016 ; +0.122] | -0.007 | +0.098 | = hasard |
| G | A + 09:30-11:30 NY | 440 | +0.035 | -0.008 | **+0.056** | [-0.067 ; +0.183] | -0.024 | +0.133 | = hasard |
| H | A + chasse opposee dans les 3 h | 1233 | +0.028 | -0.045 | **+0.030** | [-0.044 ; +0.122] | +0.024 | +0.037 | = hasard |
| I | A + cascade avec un FVG H1 | 466 | +0.041 | -0.039 | **+0.038** | [-0.081 ; +0.165] | -0.037 | +0.124 | = hasard |
| J | A + confirmation M5 (entree a la confirmation) | 1582 | +0.001 | -0.079 | **+0.003** | [-0.060 ; +0.075] | -0.045 | +0.046 | = hasard |
| K | C + J : chasse, FVG, confirmation | 638 | -0.085 | -0.161 | **-0.082** | [-0.174 ; +0.022] | -0.053 | -0.119 | = hasard |
| L | 4 confluences sur 5 (profil conservateur) | 431 | -0.048 | -0.126 | **-0.039** | [-0.158 ; +0.084] | -0.081 | +0.001 | = hasard |
| M | 3 confluences sur 5 (profil agressif) | 929 | +0.016 | -0.066 | **+0.021** | [-0.067 ; +0.115] | +0.011 | +0.027 | = hasard |
| Z | controle : A a CONTRESENS | 3470 | +0.008 | -0.067 | **+0.004** | [-0.042 ; +0.047] | +0.017 | -0.011 | = hasard |

Meilleur ecart observe : **+0.056 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.126 R une fois sur 20. **p-value du meilleur = 0.598** : le meilleur ecart est a la portee du hasard seul (14 essais) ; rien ici n'est une decouverte.

## GER40_s_M5

483 jours (2025.01.08 -> 2026.11.30), coupure des moities au 2025.12.16. HASARD : 19090 entrees, esperance brute +0.025 R. Contacts et confirmations enregistres : 9049.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A | FVG M15 frais, premier contact | 3502 | +0.045 | -0.047 | **+0.025** | [-0.016 ; +0.070] | +0.031 | +0.020 | = hasard |
| B | FVG M15, tout contact (frais + reaction) | 6248 | +0.019 | -0.108 | **-0.002** | [-0.042 ; +0.042] | +0.015 | -0.019 | = hasard |
| C | A + ne d'une chasse de stops opposee | 1287 | -0.014 | -0.095 | **-0.035** | [-0.107 ; +0.041] | -0.032 | -0.033 | = hasard |
| D | A + liquidite non balayee a < 0,75 ATR | 816 | +0.055 | -0.071 | **+0.035** | [-0.053 ; +0.123] | +0.040 | +0.039 | = hasard |
| E | A + tendance H1 dans le sens | 1999 | +0.041 | -0.049 | **+0.020** | [-0.040 ; +0.082] | +0.026 | +0.013 | = hasard |
| F | A + zone discount / premium H1 | 1466 | +0.024 | -0.072 | **+0.007** | [-0.068 ; +0.081] | +0.017 | +0.003 | = hasard |
| G | A + 09:30-11:30 NY | 353 | +0.141 | +0.099 | **+0.125** | [+0.001 ; +0.252] | +0.131 | +0.116 | MEILLEUR et stable |
| H | A + chasse opposee dans les 3 h | 1076 | -0.011 | -0.094 | **-0.034** | [-0.113 ; +0.046] | -0.030 | -0.030 | = hasard |
| I | A + cascade avec un FVG H1 | 482 | +0.131 | +0.034 | **+0.117** | [-0.006 ; +0.242] | +0.047 | +0.188 | = hasard |
| J | A + confirmation M5 (entree a la confirmation) | 1542 | +0.015 | -0.083 | **-0.009** | [-0.069 ; +0.051] | +0.025 | -0.050 | = hasard |
| K | C + J : chasse, FVG, confirmation | 542 | -0.103 | -0.183 | **-0.128** | [-0.230 ; -0.029] | -0.118 | -0.138 | PIRE |
| L | 4 confluences sur 5 (profil conservateur) | 396 | -0.080 | -0.152 | **-0.093** | [-0.211 ; +0.036] | -0.041 | -0.148 | = hasard |
| M | 3 confluences sur 5 (profil agressif) | 846 | +0.002 | -0.080 | **-0.018** | [-0.104 ; +0.068] | +0.035 | -0.074 | = hasard |
| Z | controle : A a CONTRESENS | 3502 | +0.010 | -0.083 | **-0.012** | [-0.058 ; +0.033] | -0.004 | -0.024 | = hasard |

Meilleur ecart observe : **+0.125 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.151 R une fois sur 20. **p-value du meilleur = 0.123** : le meilleur ecart est a la portee du hasard seul (14 essais) ; rien ici n'est une decouverte.

## Verdict (regle ecrite avant les donnees)

Une hypothese est RETENUE si, sur au moins 2 instruments : IC 95 % de l'ecart > 0, ecart positif sur les deux moities, et p-value du meilleur < 0,05 sur cet instrument.

| hypothese | NAS100_s_M5 | SP500_s_M5 | DJ30_s_M5 | GER40_s_M5 | retenue ? |
|---|---|---|---|---|---|
| A FVG M15 frais, premier contact | non +0.020 | non +0.055 | non +0.041 | non +0.025 | non |
| B FVG M15, tout contact (frais + reaction) | non +0.018 | non +0.053 | non +0.014 | non -0.002 | non |
| C A + ne d'une chasse de stops opposee | non +0.064 | non +0.044 | non +0.016 | non -0.035 | non |
| D A + liquidite non balayee a < 0,75 ATR | non +0.044 | non +0.114 | non +0.004 | non +0.035 | non |
| E A + tendance H1 dans le sens | non +0.045 | non +0.054 | non +0.036 | non +0.020 | non |
| F A + zone discount / premium H1 | non -0.036 | non +0.059 | non +0.049 | non +0.007 | non |
| G A + 09:30-11:30 NY | non +0.006 | non -0.016 | non +0.056 | non +0.125 | non |
| H A + chasse opposee dans les 3 h | non +0.058 | non +0.048 | non +0.030 | non -0.034 | non |
| I A + cascade avec un FVG H1 | non +0.136 | non +0.104 | non +0.038 | non +0.117 | non |
| J A + confirmation M5 (entree a la confirmation) | non +0.011 | non +0.037 | non +0.003 | non -0.009 | non |
| K C + J : chasse, FVG, confirmation | non +0.012 | non +0.039 | non -0.082 | non -0.128 | non |
| L 4 confluences sur 5 (profil conservateur) | non +0.046 | non +0.083 | non -0.039 | non -0.093 | non |
| M 3 confluences sur 5 (profil agressif) | non +0.025 | non +0.026 | non +0.021 | non -0.018 | non |
| Z controle : A a CONTRESENS | non -0.041 | non -0.022 | non +0.004 | non -0.012 | non |

**Aucune hypothese retenue.** Construire un robot FVG sur ces bases serait construire sur du hasard.

