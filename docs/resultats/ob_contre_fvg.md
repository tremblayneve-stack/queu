# Banc de mesure FVG

Regle de sortie identique pour toutes les entrees, HASARD compris : cloture M5, stop au dernier swing M5 + 0,2 ATR (borne 1 a 2,5 ATR), +2.0 R / -1 R, 48 bougies au plus. **Ecart** = esperance brute de l'hypothese moins celle du HASARD **a la meme heure NY et dans le meme sens**, IC 95 % par bootstrap de jours. Moities = meme ecart sur la 1re et la 2e moitie de la periode.

## NAS100_s_M5

494 jours (2025.01.02 -> 2026.11.27), coupure des moities au 2025.12.16. HASARD : 21337 entrees, esperance brute +0.008 R. Contacts et confirmations enregistres : 17832.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A_fvg | FVG M15 frais, premier contact | 3593 | +0.028 | -0.028 | **+0.019** | [-0.026 ; +0.070] | +0.010 | +0.030 | = hasard |
| A_ob | ORDER BLOCK M15 frais, premier contact | 3123 | +0.004 | -0.072 | **-0.005** | [-0.056 ; +0.044] | +0.010 | -0.017 | = hasard |
| J_fvg | FVG frais + confirmation M5 | 1495 | +0.020 | -0.044 | **+0.009** | [-0.061 ; +0.082] | -0.018 | +0.043 | = hasard |
| J_ob | ORDER BLOCK frais + confirmation M5 | 1342 | +0.012 | -0.064 | **+0.003** | [-0.075 ; +0.073] | -0.024 | +0.033 | = hasard |
| E_ob | OB frais + tendance H1 dans le sens | 1804 | +0.050 | -0.026 | **+0.044** | [-0.026 ; +0.110] | +0.058 | +0.031 | = hasard |
| H_ob | OB frais + chasse opposee dans les 3 h | 1101 | +0.018 | -0.054 | **+0.009** | [-0.064 ; +0.088] | +0.049 | -0.034 | = hasard |
| Z_ob | controle : OB frais a CONTRESENS | 3123 | -0.016 | -0.093 | **-0.023** | [-0.071 ; +0.026] | -0.003 | -0.049 | = hasard |
| Z | controle : FVG frais a CONTRESENS | 3593 | -0.034 | -0.090 | **-0.043** | [-0.089 ; +0.001] | -0.019 | -0.065 | = hasard |

Meilleur ecart observe : **+0.044 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.082 R une fois sur 20. **p-value du meilleur = 0.419** : le meilleur ecart est a la portee du hasard seul (8 essais) ; rien ici n'est une decouverte.

## SP500_s_M5

494 jours (2025.01.02 -> 2026.11.27), coupure des moities au 2025.12.16. HASARD : 21337 entrees, esperance brute +0.001 R. Contacts et confirmations enregistres : 18861.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A_fvg | FVG M15 frais, premier contact | 3681 | +0.052 | -0.066 | **+0.053** | [+0.012 ; +0.098] | +0.048 | +0.060 | MEILLEUR et stable |
| A_ob | ORDER BLOCK M15 frais, premier contact | 3149 | -0.013 | -0.170 | **-0.015** | [-0.061 ; +0.032] | -0.054 | +0.024 | = hasard |
| J_fvg | FVG frais + confirmation M5 | 1646 | +0.037 | -0.092 | **+0.038** | [-0.026 ; +0.102] | +0.022 | +0.060 | = hasard |
| J_ob | ORDER BLOCK frais + confirmation M5 | 1399 | -0.037 | -0.189 | **-0.039** | [-0.110 ; +0.029] | -0.043 | -0.034 | = hasard |
| E_ob | OB frais + tendance H1 dans le sens | 1758 | -0.019 | -0.173 | **-0.023** | [-0.085 ; +0.042] | -0.043 | -0.001 | = hasard |
| H_ob | OB frais + chasse opposee dans les 3 h | 1101 | +0.024 | -0.124 | **+0.018** | [-0.062 ; +0.102] | -0.040 | +0.067 | = hasard |
| Z_ob | controle : OB frais a CONTRESENS | 3149 | +0.002 | -0.155 | **+0.001** | [-0.045 ; +0.047] | +0.035 | -0.029 | = hasard |
| Z | controle : FVG frais a CONTRESENS | 3681 | -0.020 | -0.139 | **-0.022** | [-0.067 ; +0.023] | +0.003 | -0.049 | = hasard |

Meilleur ecart observe : **+0.053 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.078 R une fois sur 20. **p-value du meilleur = 0.213** : le meilleur ecart est a la portee du hasard seul (8 essais) ; rien ici n'est une decouverte.

## DJ30_s_M5

494 jours (2025.01.02 -> 2026.11.27), coupure des moities au 2025.12.16. HASARD : 21337 entrees, esperance brute +0.004 R. Contacts et confirmations enregistres : 17619.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A_fvg | FVG M15 frais, premier contact | 3491 | +0.040 | -0.035 | **+0.042** | [-0.001 ; +0.089] | +0.024 | +0.059 | = hasard |
| A_ob | ORDER BLOCK M15 frais, premier contact | 3010 | +0.015 | -0.094 | **+0.014** | [-0.029 ; +0.057] | +0.012 | +0.017 | = hasard |
| J_fvg | FVG frais + confirmation M5 | 1593 | -0.001 | -0.082 | **+0.002** | [-0.071 ; +0.069] | -0.048 | +0.048 | = hasard |
| J_ob | ORDER BLOCK frais + confirmation M5 | 1290 | +0.004 | -0.103 | **+0.000** | [-0.069 ; +0.075] | +0.014 | -0.009 | = hasard |
| E_ob | OB frais + tendance H1 dans le sens | 1703 | +0.055 | -0.051 | **+0.055** | [-0.010 ; +0.120] | +0.093 | +0.018 | = hasard |
| H_ob | OB frais + chasse opposee dans les 3 h | 1068 | +0.058 | -0.045 | **+0.058** | [-0.023 ; +0.140] | +0.053 | +0.063 | = hasard |
| Z_ob | controle : OB frais a CONTRESENS | 3010 | -0.005 | -0.113 | **-0.007** | [-0.053 ; +0.041] | -0.018 | +0.003 | = hasard |
| Z | controle : FVG frais a CONTRESENS | 3491 | +0.010 | -0.065 | **+0.006** | [-0.039 ; +0.051] | +0.023 | -0.012 | = hasard |

Meilleur ecart observe : **+0.058 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.081 R une fois sur 20. **p-value du meilleur = 0.196** : le meilleur ecart est a la portee du hasard seul (8 essais) ; rien ici n'est une decouverte.

## GER40_s_M5

486 jours (2025.01.02 -> 2026.11.27), coupure des moities au 2025.12.12. HASARD : 19213 entrees, esperance brute +0.025 R. Contacts et confirmations enregistres : 16686.

| | hypothese | n | E brut | E net | ecart au hasard | IC 95 % | 1re moitie | 2e moitie | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A_fvg | FVG M15 frais, premier contact | 3530 | +0.045 | -0.047 | **+0.025** | [-0.015 ; +0.072] | +0.032 | +0.018 | = hasard |
| A_ob | ORDER BLOCK M15 frais, premier contact | 2739 | +0.033 | -0.091 | **+0.007** | [-0.044 ; +0.059] | +0.024 | -0.014 | = hasard |
| J_fvg | FVG frais + confirmation M5 | 1557 | +0.017 | -0.081 | **-0.006** | [-0.068 ; +0.057] | +0.033 | -0.054 | = hasard |
| J_ob | ORDER BLOCK frais + confirmation M5 | 1175 | +0.083 | -0.037 | **+0.053** | [-0.022 ; +0.131] | +0.112 | -0.019 | = hasard |
| E_ob | OB frais + tendance H1 dans le sens | 1561 | +0.067 | -0.050 | **+0.040** | [-0.037 ; +0.109] | +0.066 | +0.014 | = hasard |
| H_ob | OB frais + chasse opposee dans les 3 h | 931 | +0.007 | -0.095 | **-0.012** | [-0.102 ; +0.083] | +0.038 | -0.063 | = hasard |
| Z_ob | controle : OB frais a CONTRESENS | 2739 | +0.005 | -0.119 | **-0.016** | [-0.066 ; +0.034] | -0.059 | +0.025 | = hasard |
| Z | controle : FVG frais a CONTRESENS | 3530 | +0.009 | -0.083 | **-0.013** | [-0.059 ; +0.033] | -0.003 | -0.027 | = hasard |

Meilleur ecart observe : **+0.053 R**. Sous le hasard (permutation), le meilleur des hypotheses atteint +0.087 R une fois sur 20. **p-value du meilleur = 0.306** : le meilleur ecart est a la portee du hasard seul (8 essais) ; rien ici n'est une decouverte.

## Verdict (regle ecrite avant les donnees)

Une hypothese est RETENUE si, sur au moins 2 instruments : IC 95 % de l'ecart > 0, ecart positif sur les deux moities, et p-value du meilleur < 0,05 sur cet instrument.

| hypothese | NAS100_s_M5 | SP500_s_M5 | DJ30_s_M5 | GER40_s_M5 | retenue ? |
|---|---|---|---|---|---|
| A_fvg FVG M15 frais, premier contact | non +0.019 | non +0.053 | non +0.042 | non +0.025 | non |
| A_ob ORDER BLOCK M15 frais, premier contact | non -0.005 | non -0.015 | non +0.014 | non +0.007 | non |
| J_fvg FVG frais + confirmation M5 | non +0.009 | non +0.038 | non +0.002 | non -0.006 | non |
| J_ob ORDER BLOCK frais + confirmation M5 | non +0.003 | non -0.039 | non +0.000 | non +0.053 | non |
| E_ob OB frais + tendance H1 dans le sens | non +0.044 | non -0.023 | non +0.055 | non +0.040 | non |
| H_ob OB frais + chasse opposee dans les 3 h | non +0.009 | non +0.018 | non +0.058 | non -0.012 | non |
| Z_ob controle : OB frais a CONTRESENS | non -0.023 | non +0.001 | non -0.007 | non -0.016 | non |
| Z controle : FVG frais a CONTRESENS | non -0.043 | non -0.022 | non +0.006 | non -0.013 | non |

**Aucune hypothese retenue.** Construire un robot FVG sur ces bases serait construire sur du hasard.

