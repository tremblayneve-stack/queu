# Banc de mesure FVG

Regle de sortie identique pour toutes les entrees, HASARD compris : cloture M5, stop au dernier swing M5 + 0,2 ATR (borne 1 a 2,5 ATR), +2.0 R / -1 R, 48 bougies au plus. **Ecart** = esperance brute de l'hypothese moins celle du HASARD **a la meme heure NY et dans le meme sens**, IC 95 % par bootstrap de jours. Moities = meme ecart sur la 1re et la 2e moitie de la periode.

## NAS100_s_M5

495 jours (2025.01.02 -> 2026.11.30), coupure des moities au 2025.12.16. HASARD : 21371 entrees, esperance brute +0.008 R. Contacts et confirmations enregistres : 11243.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A_petit | contact d un FVG frais de taille < 0,25 ATR | 1158 | +0.007 | -0.065 | **+0.002** | [-0.079 ; +0.076] | +0.025 | -0.027 | = hasard |
| A_grand | contact d un FVG frais de taille >= 0,25 ATR (bande actuelle) | 3596 | +0.028 | -0.028 | **+0.019** | [-0.026 ; +0.070] | +0.010 | +0.030 | = hasard |
| J_petit | LE CAS DE L UTILISATEUR : rejet sur meche dans un FVG < 0,25 ATR | 460 | -0.061 | -0.135 | **-0.060** | [-0.174 ; +0.059] | -0.112 | -0.011 | = hasard |
| J_grand | rejet sur meche dans un FVG >= 0,25 ATR | 1495 | +0.020 | -0.044 | **+0.010** | [-0.062 ; +0.082] | -0.018 | +0.044 | = hasard |
| J_tout | rejet sur meche, toutes tailles | 1955 | +0.001 | -0.065 | **-0.006** | [-0.067 ; +0.058] | -0.040 | +0.031 | = hasard |
| Z | controle : A_petit a CONTRESENS | 1158 | -0.010 | -0.082 | **-0.016** | [-0.098 ; +0.069] | -0.033 | -0.004 | = hasard |

Meilleur ecart observe : **+0.019 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.107 R une fois sur 20. **p-value du meilleur = 0.831** : le meilleur ecart est a la portee du hasard seul (6 essais) ; rien ici n'est une decouverte.

## SP500_s_M5

495 jours (2025.01.02 -> 2026.11.30), coupure des moities au 2025.12.16. HASARD : 21371 entrees, esperance brute +0.000 R. Contacts et confirmations enregistres : 12210.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A_petit | contact d un FVG frais de taille < 0,25 ATR | 1339 | -0.005 | -0.163 | **-0.001** | [-0.073 ; +0.075] | +0.008 | -0.009 | = hasard |
| A_grand | contact d un FVG frais de taille >= 0,25 ATR (bande actuelle) | 3686 | +0.054 | -0.065 | **+0.055** | [+0.013 ; +0.099] | +0.048 | +0.063 | MEILLEUR et stable |
| J_petit | LE CAS DE L UTILISATEUR : rejet sur meche dans un FVG < 0,25 ATR | 569 | -0.009 | -0.173 | **-0.003** | [-0.105 ; +0.108] | -0.045 | +0.040 | = hasard |
| J_grand | rejet sur meche dans un FVG >= 0,25 ATR | 1647 | +0.038 | -0.091 | **+0.040** | [-0.024 ; +0.105] | +0.022 | +0.063 | = hasard |
| J_tout | rejet sur meche, toutes tailles | 2216 | +0.026 | -0.112 | **+0.029** | [-0.029 ; +0.086] | +0.005 | +0.057 | = hasard |
| Z | controle : A_petit a CONTRESENS | 1339 | +0.008 | -0.150 | **+0.012** | [-0.066 ; +0.088] | -0.086 | +0.115 | = hasard |

Meilleur ecart observe : **+0.055 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.100 R une fois sur 20. **p-value du meilleur = 0.292** : le meilleur ecart est a la portee du hasard seul (6 essais) ; rien ici n'est une decouverte.

## DJ30_s_M5

495 jours (2025.01.02 -> 2026.11.30), coupure des moities au 2025.12.16. HASARD : 21371 entrees, esperance brute +0.004 R. Contacts et confirmations enregistres : 11794.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A_petit | contact d un FVG frais de taille < 0,25 ATR | 1375 | +0.011 | -0.096 | **+0.003** | [-0.061 ; +0.074] | +0.011 | -0.001 | = hasard |
| A_grand | contact d un FVG frais de taille >= 0,25 ATR (bande actuelle) | 3496 | +0.040 | -0.035 | **+0.042** | [-0.001 ; +0.087] | +0.024 | +0.059 | = hasard |
| J_petit | LE CAS DE L UTILISATEUR : rejet sur meche dans un FVG < 0,25 ATR | 591 | +0.119 | +0.004 | **+0.113** | [-0.001 ; +0.231] | +0.211 | +0.005 | = hasard |
| J_grand | rejet sur meche dans un FVG >= 0,25 ATR | 1595 | -0.003 | -0.083 | **+0.001** | [-0.069 ; +0.068] | -0.048 | +0.045 | = hasard |
| J_tout | rejet sur meche, toutes tailles | 2186 | +0.030 | -0.060 | **+0.031** | [-0.028 ; +0.088] | +0.025 | +0.035 | = hasard |
| Z | controle : A_petit a CONTRESENS | 1375 | +0.009 | -0.098 | **+0.005** | [-0.066 ; +0.084] | -0.020 | +0.034 | = hasard |

Meilleur ecart observe : **+0.113 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.106 R une fois sur 20. **p-value du meilleur = 0.037** : le meilleur ecart depasse ce que le hasard produit seul.

## GER40_s_M5

487 jours (2025.01.02 -> 2026.11.30), coupure des moities au 2025.12.12. HASARD : 19247 entrees, esperance brute +0.024 R. Contacts et confirmations enregistres : 11149.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A_petit | contact d un FVG frais de taille < 0,25 ATR | 1113 | +0.034 | -0.099 | **+0.009** | [-0.068 ; +0.098] | -0.014 | +0.036 | = hasard |
| A_grand | contact d un FVG frais de taille >= 0,25 ATR (bande actuelle) | 3533 | +0.046 | -0.047 | **+0.027** | [-0.013 ; +0.075] | +0.032 | +0.020 | = hasard |
| J_petit | LE CAS DE L UTILISATEUR : rejet sur meche dans un FVG < 0,25 ATR | 468 | +0.079 | -0.060 | **+0.054** | [-0.076 ; +0.180] | +0.049 | +0.068 | = hasard |
| J_grand | rejet sur meche dans un FVG >= 0,25 ATR | 1558 | +0.018 | -0.081 | **-0.005** | [-0.066 ; +0.062] | +0.033 | -0.051 | = hasard |
| J_tout | rejet sur meche, toutes tailles | 2026 | +0.032 | -0.076 | **+0.009** | [-0.049 ; +0.064] | +0.037 | -0.024 | = hasard |
| Z | controle : A_petit a CONTRESENS | 1113 | +0.017 | -0.115 | **-0.007** | [-0.084 ; +0.066] | +0.010 | -0.030 | = hasard |

Meilleur ecart observe : **+0.054 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.115 R une fois sur 20. **p-value du meilleur = 0.389** : le meilleur ecart est a la portee du hasard seul (6 essais) ; rien ici n'est une decouverte.

## Verdict (regle ecrite avant les donnees)

Une hypothese est RETENUE si, sur au moins 2 instruments : IC 95 % de l'ecart > 0, ecart positif sur les deux moities, et p-value du meilleur < 0,05 sur cet instrument.

| hypothese | NAS100_s_M5 | SP500_s_M5 | DJ30_s_M5 | GER40_s_M5 | retenue ? |
|---|---|---|---|---|---|
| A_petit contact d un FVG frais de taille < 0,25 ATR | non +0.002 | non -0.001 | non +0.003 | non +0.009 | non |
| A_grand contact d un FVG frais de taille >= 0,25 ATR (bande actuelle) | non +0.019 | non +0.055 | non +0.042 | non +0.027 | non |
| J_petit LE CAS DE L UTILISATEUR : rejet sur meche dans un FVG < 0,25 ATR | non -0.060 | non -0.003 | non +0.113 | non +0.054 | non |
| J_grand rejet sur meche dans un FVG >= 0,25 ATR | non +0.010 | non +0.040 | non +0.001 | non -0.005 | non |
| J_tout rejet sur meche, toutes tailles | non -0.006 | non +0.029 | non +0.031 | non +0.009 | non |
| Z controle : A_petit a CONTRESENS | non -0.016 | non +0.012 | non +0.005 | non -0.007 | non |

**Aucune hypothese retenue.** Construire un robot FVG sur ces bases serait construire sur du hasard.

