# Observation en direct du FVGLE sur le 399

Depart : **2026-12-09 16:34:17** (heure NY), empreinte des parametres
**`103924C1`**. Decision du proprietaire du compte : laisser tourner deux jours
tel quel, puis ajuster.

## Ce qui tourne

Compte demo 700140399, NAS100.s M5, `C:\MT5_Demo2`. Tous les filtres d entree
ont ete retires a la demande expresse du proprietaire, apres lui avoir presente
les mesures de la section 46.

| reglage | avant | en service |
|---|---|---|
| `InpMinConfluences` | 3 | **1** |
| `InpMinScore` | 55 | **0** |
| `InpFlatBeforeClose` | true | **false** |
| `InpNewsFilter` | true | **false** |
| `InpMaxDDPct` | 8,0 | **100,0** |
| `InpDailyLossPct` | 2,0 | **100,0** |
| `InpMaxPerDirection` | 1 | **3** |
| `InpStopMaxATR` | 4,0 | **10,0** |
| `InpMaxSpreadStopPct` | 10,0 | **100,0** |
| `InpFvgMaxFillPct` | 75,0 | **100,0** |
| `InpFvgMaxATR` | 3,0 | **10,0** |
| `InpFvgMaxDistATR` | 4,0 | **10,0** |
| `InpToutesHeures` | false | **true** |
| `InpFvgMinATR` | 0,25 | **0,05** |
| `InpArmeMinutes` | -- | **30** (neuf) |
| `InpEntreeReSortie` | -- | **true** (neuf) |
| `InpEntreeLiquidite` | -- | **true** (neuf) |

Sauvegarde du graphique d avant : `chart02.chr.avant_tout_ouvert_20261209_*`.

## Premier trade, et ce qu il apprend deja

```
16:34  VENTE 4.54 lot @ 26874.00  stop 27009.04 (1.51 ATR)
       4/5 [C2C3C4C5]  score 83  FVG frais ne d un sweep oppose
```

**C1 etait FAUX** : le biais H1 etait haussier et le moteur a vendu. C est le
fonctionnement d origine, pas une consequence du desserrage -- a 4 confluences
sur 5, ce trade passait aussi l ancien seuil de 3, et meme un seuil de 4. La
tendance H1 n est qu une confluence parmi cinq, jamais un filtre dur. Un
`InpC1Obligatoire` a ete propose au proprietaire et mis en attente.

## Ce que deux jours peuvent et ne peuvent pas dire

Le banc annonce, pour des reglages voisins, de l ordre de 2 a 3 trades par
jour : deux jours donneront donc **5 a 6 observations**. Avec une esperance
mesuree autour de -1,3 a -1,9 $ par trade et un ecart-type bien plus grand, un
echantillon de cette taille ne peut pas distinguer un robot perdant d un robot
neutre. Deux jours verts ne prouveront rien, deux jours rouges non plus.

Ce que l observation PEUT donner, et c est sa vraie valeur : la **parite** avec
le banc. Si le direct prend 5 trades la ou le banc en annonce 5, les backtests
decrivent bien ce qui tourne. S il en prend 0 ou 30, ils ne le decrivent pas,
et toute la section 46 serait a relire. C est la question ouverte de la
section 44 depuis des mois.

## A faire a la relecture, le 2026-12-11

1. Compter les trades reels et les comparer au compte attendu du banc.
2. Rejouer au banc **exactement** ces deux journees avec l empreinte
   `103924C1`, et comparer trade par trade.
3. Ne tirer aucune conclusion sur la rentabilite.
