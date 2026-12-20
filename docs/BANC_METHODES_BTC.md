# Banc des methodes non encore testees -- BTC, prix PU Prime (pre-enregistre le 20 decembre 2026)

Demande du proprietaire : « tester differentes methodes qu on n a pas encore testees, de gauche a droite ».
Outil : `tools/banc_methodes.py` (AUCUN ordre) ; tests : `python -m pytest tools/tests/test_banc_methodes.py -q`.
Ce document est ecrit et pousse AVANT le lancement.

## Les familles (aucune n a ete mesuree dans ce depot sur le BTC PU Prime)

| | famille | signal (a la fermeture d une bougie de la TF) | reglages | TF |
|---|---|---|---|---|
| A | Donchian | cloture au-dela du plus haut / plus bas des N bougies precedentes | N 20, 55, 100 | M15, H1, H4 |
| B | Moyennes | EMA rapide croise EMA lente | 20/50, 50/200 | M15, H1, H4 |
| C | Compression | largeur Bollinger 20/2 dans les 10 % (ou 5 %) les plus etroites des 200 bougies, puis cloture hors bande | 10 %, 5 % | M15, H1 |
| D | Session | range des heures serveur [2 h, 10 h) puis cassure avant 18 h ; range [10 h, 15 h) puis cassure avant 21 h ; une par jour | 2 ranges | M15 |
| E | Exces | mouvement de K bougies > z ATR | K3 z2,5 ; K6 z3,5 | M15, H1 |
| F | Grosse bougie | etendue > x ATR et cloture dans les 20 % extremes | x 2, 3 | M15, H1 |
| G | Veille | cloture au-dela du plus haut / plus bas de la veille (premiere par jour et par cote) | -- | M15, H1 |
| H | Chiffres ronds | cloture qui franchit un multiple de 1 000 $ (ou 500 $) | 1000, 500 | M5, M15 |

Chaque signal est joue dans les deux sens : **suivre** et **contrer**.
Trois sorties (ATR de la TF au signal) : **E1** stop 1 ATR / objectif 2 ATR / 48 bougies max ;
**E2** stop 2 ATR qui suit le meilleur prix a 2 ATR / 96 bougies max ; **E3** sortie apres 12 bougies, stop de secours 3 ATR.
Total : **210 reglages**.

Execution : entree a l ouverture de la minute qui suit la fermeture du signal, achat au ask (spread reel
par minute), vente au bid ; stop avant objectif si les deux tombent dans la meme minute ; une position a la
fois par reglage ; resultat en R (distance du stop initial).

## La regle (fixee avant de voir les resultats)

1. **Etape 1 (2025 seulement)** : les 210 reglages. Sont gardes ceux qui ont **PF > 1 et au moins 50 trades** ;
   les **12** meilleurs par total R passent a l etape 2.
2. **Etape 2** : ces 12 sur 2025 et sur **2026** (jamais regarde), avec temoin (5 entrees au hasard par trade :
   meme heure, meme sens, meme ATR, memes sorties), puis 2026 avec glissement 5 $ et spread x1,5.
3. **Retenu** seulement si TOUT est vrai : PF > 1 en 2025 et en 2026 ; bat le hasard (t > 2) les deux annees ;
   PF > 1 en 2026 sous stress ; au moins 60 % de mois positifs en 2026.
4. Rien n est ajuste apres coup. Le banc est environ +0,04 de PF plus optimiste que MT5 (banc canal, §68) :
   un PF 2026 entre 1,00 et 1,05 compte comme zero.

## Prediction (ecrite avant)

Sur 210 reglages, une quinzaine auront PF > 1 en 2025 par simple hasard. Les familles de **tendance**
(A, B, E2) ont la meilleure chance de passer, parce que le BTC a fait de longues tendances en 2025-2026 et
que leurs gains par trade sont grands devant le spread. Les familles de **retour** (contrer, chiffres ronds,
M5) perdront a cause du spread de 17 $. Ma prediction : **0 ou 1 reglage retenu**.
