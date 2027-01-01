# Deploiement

Date : 30 decembre 2026.

Compte vise : demo PU Prime, 1 000 $, commission 0. Plancher demande par Jeremy : l'equite ne doit pas passer sous 400 $. Tous les presets ci-dessous ont `InpTradeEnabled=false` et un arret a 400 $.

Les fichiers PU Prime du depot s'arretent au 15-16 decembre 2026. L'or, le GER40 et les autres symboles hors depot sont des donnees Dukascopy, marquees **donnees externes, indicatif**. Ce n'est pas le spread du compte qui tradera.

## Verdict

Les trois premieres configs du replay de deux semaines, sur un symbole tradable, sont trois variantes de `CANAL_SCALP_GRID_V2` en lots x3 sur BTCUSD. Sur un compte de 1 000 $, aucune taille ne respecte le plancher de 400 $. Le lot de base 0,01 suffit a passer sous 400 $ en 2026 et sur les deux semaines rejouees a ce capital. Les presets sont livres pour la demo, trading coupe, avec l'arret a 400 $. Ils ne sont pas une taille valide.

Le replay classe le gain des grilles sur le simulateur Python, capital de depart 2 000 $ comme dans l'etude x3. Le meme chemin, rejoue a 1 000 $, ne donne pas le meme resultat : la marge et le stop-out dependent du capital.

## Choix agressif - base sur les 2 dernieres semaines (risque accepte par Jeremy)

Fenetre PU Prime BTCUSD : 2 au 16 decembre 2026. Classement au gain net du simulateur.

| Rang | Config | Magic | Lot | Net 2 semaines | Net 2026 | Pire equite historique | MC equite min 5 % | Proba de toucher 400 $ en 1 mois |
|---|---|---|---|---|---|---|---|---|
| 1 | CSG x3, M5, periode 60, ATR 3, sortie mediane 100, 6 couches | 20261311 | aucun lot ne tient le plancher | +299 $ a 2 000 $ ; -1 521 $ a 1 000 $ | -854 $ a 1 000 $ | sous 400 $ | sous 400 $ | 4,2 % au lot 0,01, et le chemin historique casse deja le plancher |
| 2 | meme grille, 5 couches | 20261312 | aucun | meme ordre de grandeur | -854 $ | sous 400 $ | sous 400 $ | 3,4 % |
| 3 | meme grille, sortie 80 % puis break-even | 20261313 | aucun | +284 $ a 2 000 $ ; -1 523 $ a 1 000 $ | -852 $ | sous 400 $ | sous 400 $ | 3,4 % |

Fichiers :

- `MQL5/Experts/Crib/CANAL_SCALP_GRID_V2.mq5` + `MQL5/Presets/CSG_V2_BTC_x3_2sem_A.set`
- `MQL5/Presets/CSG_V2_BTC_x3_2sem_B.set`
- `MQL5/Presets/CSG_V2_BTC_x3_2sem_C.set`

Graphique BTCUSD M5, un EA par compte. Le preset rapproche la grille testee : lot 0,01, increment 0, multiplicateur 3, ecart 3 ATR, verrou dollar et stop panier a 0. Le declencheur "close" du simulateur n'a pas d'interrupteur identique dans l'EA. La demo MT5 reste le juge.

`InpTradeEnabled=false`. `InpEquityStopUSD=400` ferme les positions de ce magic et arrete l'EA.

Juste derriere, le replay de deux semaines place le momentum quotidien or et BTC. L'or mom2 passe sous 400 $ en 2026 au lot 0,01 (equite min 362 $). Le BTC mom1 a une equite min Monte Carlo de 352 $. Ni l'un ni l'autre n'est taille.

## Verification QueuReplayEdge, logique de l'EA

`tools/verif_qre_presets.py` rejoue chaque preset avec les regles de `QueuReplayEdge.mq5` : stop au niveau, et si la barre ouvre deja au-dela du niveau, fill a l'open. Compte de reference 1 000 $. Le pire DD est l'ecart pic-creux en dollars, au lot du preset.

| Preset | Lot | Annee | Trades | Wins | Losses | PF | Net | Pire DD |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Or Londres, 16:00 NY | 0,01 | 2024 | 248 | 114 | 134 | 1,32 | +413 $ | 142 $ |
| Or Londres, 16:00 NY | 0,01 | 2025 | 241 | 116 | 125 | 1,23 | +522 $ | 390 $ |
| Or Londres, 16:00 NY | 0,01 | 2026 | 239 | 125 | 114 | 1,39 | +1 437 $ | 311 $ |
| Or Londres, 2R | 0,01 | 2024 | 246 | 117 | 129 | 1,28 | +316 $ | 178 $ |
| Or Londres, 2R | 0,01 | 2025 | 233 | 119 | 114 | 1,21 | +369 $ | 250 $ |
| Or Londres, 2R | 0,01 | 2026 | 228 | 127 | 101 | 1,39 | +1 210 $ | 346 $ |
| GER40 Londres, 16:00 NY | 0,37 | 2024 | 252 | 114 | 138 | 1,26 | +847 $ | 245 $ |
| GER40 Londres, 16:00 NY | 0,37 | 2025 | 247 | 102 | 145 | 1,32 | +1 750 $ | 557 $ |
| GER40 Londres, 16:00 NY | 0,37 | 2026 | 248 | 104 | 144 | 1,18 | +1 080 $ | 635 $ |
| BTCUSD Londres, 16:00 NY | 0,03 | 2025 | 243 | 107 | 136 | 0,98 | -119 $ | 722 $ |
| BTCUSD Londres, 16:00 NY | 0,03 | 2026 | 237 | 99 | 138 | 1,22 | +716 $ | 461 $ |
| Or Donchian 20, stop 2 ATR | 0,01 | 2024 | 43 | 22 | 21 | 1,21 | +51 $ | 102 $ |
| Or Donchian 20, stop 2 ATR | 0,01 | 2025 | 53 | 29 | 24 | 1,32 | +212 $ | 209 $ |
| Or Donchian 20, stop 2 ATR | 0,01 | 2026 | 35 | 19 | 16 | 1,74 | +611 $ | 306 $ |
| Or squeeze H4, stop 2 ATR | 0,03 | 2024 | 78 | 41 | 37 | 1,44 | +293 $ | 207 $ |
| Or squeeze H4, stop 2 ATR | 0,03 | 2025 | 85 | 48 | 37 | 1,49 | +650 $ | 276 $ |
| Or squeeze H4, stop 2 ATR | 0,03 | 2026 | 74 | 35 | 39 | 1,11 | +267 $ | 385 $ |
| Or open US, reint_either | 0,05 | 2024 | 207 | 17 | 190 | 0,92 | -109 $ | 525 $ |
| Or open US, reint_either | 0,05 | 2025 | 204 | 20 | 184 | 1,34 | +739 $ | 428 $ |
| Or open US, reint_either | 0,05 | 2026 | 203 | 29 | 174 | 1,93 | +3 308 $ | 709 $ |

Ces chiffres remplacent ceux du tableau de taille ci-dessous quand les deux different. Le fill au gap, l'horloge BTC corrigee (serveur = New York + 7 h, puis Londres) et le Donchian 2024 sans le warmup de 130 barres de l'ancien script expliquent l'ecart. BTC 2025 perd. L'open or 2024 perd.

Donchian et squeeze portent maintenant un stop de protection a 2 ATR, pose chez le broker. L'ATR est la moyenne des 14 bougies closes du meme decoupage. Ce stop change les nets par rapport a la detention sans stop. L'heure de sortie est reconstruite au redemarrage depuis la variable globale, ou depuis `POSITION_TIME` si la variable manque. Une cloture refusee est retentee au tick suivant.

Horloge : `NyOffset` vaut -4 h l'ete US et -5 h l'hiver. En live comme dans le testeur, l'heure GMT est deduite du serveur PU Prime, serveur = New York + 7 h, parce que `TimeGMT()` du testeur n'est pas fiable. Les autres EA livres sur cette page n'ajoutent pas un offset New York positif : Elan, ReplisNAS et CANAL_SCALP_GRID_V2 ne convertissent pas New York. Les EA V Model soustraient deja 4 h ou 5 h.

Les feries sont calcules pour chaque annee, y compris 2027, avec la fermeture exceptionnelle du 9 janvier 2025.

Donchian et squeeze utilisent les bougies disponibles, comme `resample()`. L'or n'a pas de barre le samedi, et le dimanche soir rouvre. Un seau civil vide le samedi est une fermeture normale. Un trou en semaine est un historique manquant, et l'EA ne trade pas. Le signal est verrouille sur la bougie signal, pour ne pas le rejouer. Les nets 2024, 2025 et 2026 du tableau ci-dessus ne changent pas : le backtest Python comptait deja seulement les bougies disponibles.

Si le terminal etait eteint a l'heure de sortie, la position ou l'ordre en attente de la seance precedente est ferme ou annule des le redemarrage, meme avant l'heure de sortie du jour. Une cloture refusee est retentee.

Aucun compilateur MQL5 n'etait disponible ici. Le fichier a ete relu pour les identifiants. `InpTradeEnabled=false` et `InpEquityStopUSD=400` restent sur chaque preset.

## Feries, bougies plates, compte partage, devise

Le fichier Dukascopy brut n'est pas modifie. Les backtests or retirent seulement les minutes plates des heures fermees : samedi, dimanche avant 22:00 UTC, pause de 21:00 UTC du lundi au jeudi, 1er janvier et 25 decembre. 237 701 minutes plates ont ete retirees, 1 080 156 conservees. Une minute plate pendant la seance ouverte est gardee, faute de volume. MT5 ne cree pas de bougie sans tick, donc ces minutes fermees n'existeront pas sur le compte.

Apres ce filtre, les trous restants sont des fermetures attendues : samedi, dimanche avant la reprise, Vendredi saint, Noel, 1er janvier, et fins de seance avancees. `LoadClosedBuckets()` accepte ces trous. Un trou de semaine hors de cette liste reste un historique manquant. `tools/verif_qre_holidays.py` controle 2024, 2025 et 2026. Les fenetres qui finissent le 29 decembre 2026 ne sont plus bloquees par le 25 decembre.

Les autres fichiers M1 Dukascopy ont aussi beaucoup de minutes plates, surtout le dimanche : EURUSD 17 %, GER40 24 %, US30 22 %. Le preset GER40 ne trade pas le dimanche. BTCUSD PU Prime n'est pas ce fichier Dukascopy.

Compte partage, trades clotures seulement, depart 1 000 $ chaque annee. Le plus bas ferme reste au-dessus de 400 $, mais le flottant barre par barre n'a pas ete reconstruit. Ce n'est donc pas une preuve que le plancher tient pendant un trade ouvert.

| Ensemble | 2024 net | 2024 min | 2024 DD | 2025 net | 2025 min | 2025 DD | 2026 net | 2026 min | 2026 DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Les 7 presets | +1 812 $ | 659 $ | 752 $ | +4 124 $ | 948 $ | 998 $ | +8 629 $ | 880 $ | 1 077 $ |
| Sans BTC, GER40 0,37 et open or | +1 073 $ | 690 $ | 419 $ | +1 754 $ | 760 $ | 701 $ | +3 525 $ | 732 $ | 757 $ |

Le tableau ci-dessus ne compte que les trades clotures. La mesure flottante est dans la section suivante. La regle de Jeremy est le plancher a 400 $, pas un drawdown maximal de 600 $.

L'ancien arret a 400 $ ne fermait que le magic de cet EA. `InpCloseAllOnStop=true` ferme maintenant toutes les positions et tous les ordres du compte quand l'equite atteint 400, des qu'un EA recoit un tick.

Les resultats sont en dollars US. L'or utilise 100 $ par unite de prix et par lot 1,00. Un releve PU Prime en CAD ne change pas le signal, mais le P&L en CAD vaut le P&L en USD multiplie par USDCAD. `InpEquityStopUSD=400` est en devise du compte. Sur un compte CAD, 400 veut dire 400 CAD, pas 400 USD. Ouvrir la demo en USD pour que 1 000 et 400 correspondent a cette etude. Si le compte est en CAD, refaire la taille et le plancher dans cette devise.

## Configs robustes de ce tour, taille sous le plancher

Taille = plus grand multiple de 0,01 tel que le pire chemin 2024, 2025, 2026 et deux semaines, et le 5e percentile d'equite minimale du Monte Carlo, restent au-dessus de 400 $. Le Monte Carlo retire 1 000 fois les trades avec remise. La probabilite porte sur un mois, avec le nombre moyen de trades mensuels de 2026.

| Config | Donnees | Lot | Net 2 semaines a cette taille | Net 2026 a cette taille | Pire DD historique | DD MC 95 % | Proba 400 $ en 1 mois | Preset | Magic |
|---|---|---|---|---|---|---|---|---|---|
| Or, range Londres, sortie 16:00 NY | externe | 0,01 | -23 $ | +1 786 $ | 383 $ | 4 723 $ | 0 % | `QRE_XAUUSD_london_ny.set` | 20261321 |
| Or, range Londres, cible 2R | externe | 0,01 | -38 $ | +1 692 $ | 327 $ | 4 285 $ | 0 % | `QRE_XAUUSD_london_2r.set` | 20261322 |
| GER40, range Londres, sortie 16:00 NY | externe | 0,37 | +59 $ | +2 139 $ | 505 $ | 9 867 $ | 0,5 % | `QRE_GER40_london_ny.set` | 20261323 |
| BTCUSD PU Prime, range Londres, sortie 16:00 NY | PU Prime, pas de 2024 | 0,03 | +292 $ | +1 351 $ | 340 $ | 4 728 $ | 0 % | `QRE_BTCUSD_london_ny.set` | 20261324 |
| Or, Donchian 20 quotidien, une seance | externe | 0,01 | 0 $ (aucun trade) | +787 $ | 314 $ | 2 220 $ | 0 % | `QRE_XAUUSD_don20.set` | 20261325 |
| Or, squeeze H4, une barre | externe | 0,03 | 0 $ (aucun trade) | +1 142 $ | 363 $ | 3 840 $ | 0 % | `QRE_XAUUSD_squeeze_h4.set` | 20261326 |
| Or, cassure 1 min US, reintegration, stop oppose, sortie seance | externe | 0,05 | -134 $ | +4 496 $ | 468 $ | 9 124 $ | 0 % | `QRE_XAUUSD_open_reint.set` | 20261327 |

EA : `MQL5/Experts/Queu/QueuReplayEdge.mq5`. Un preset par graphique. L'EA lit Londres et New York a partir de `TimeGMT`, avec les changements d'heure UE et US.

Le DD Monte Carlo 95 % est un ecart pic-creux sur une suite de trades melanges. Il peut depasser 600 $ si le chemin est d'abord monte. Le critere de taille est l'equite minimale, pas cet ecart.

Ces configs robustes ne sont pas le choix agressif des deux semaines. Sur la fenetre de deux semaines, l'or Londres est legerement negatif. Le lot 0,37 sur GER40 vient d'un historique externe a faible perte par trade : un spread PU Prime plus large peut invalider cette taille. Rester a 0,01 tant qu'un export PU Prime n'a pas ete mesure.

## Equite flottante du compte partage

`tools/verif_qre_float.py` rejoue les presets ensemble. Chaque barre M1 marque le prix adverse : le plus bas pour un achat, le plus haut plus le spread pour une vente. Or Dukascopy filtre. Depart 1 000 $ pour 2024, 2025, 2026, et un passage continu 2024-2026. Le stress multiplie le spread par 1,5.

| Combinaison | Periode | Trades | Wins | Losses | Net | Min flottant | Plus haut | DD | DD % du pic |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Les 7, GER40 0,37 | continu | 3644 | 1504 | 2140 | +14 565 $ | 666 $ | 16 127 $ | 2 203 $ | 13,7 % |
| Les 7, GER40 0,37, spread x1,5 | continu | 3644 | 1481 | 2163 | +9 810 $ | 619 $ | 11 264 $ | 2 145 $ | 19,0 % |
| Les 7 sauf Londres 2R, GER40 0,10 | continu | 2937 | 1141 | 1796 | +9 986 $ | 809 $ | 11 359 $ | 1 953 $ | 17,2 % |
| Les 7 sauf Londres 2R, GER40 0,10, spread x1,5 | continu | 2937 | 1123 | 1814 | +8 003 $ | 710 $ | 9 382 $ | 1 967 $ | 21,0 % |
| Trio or : Londres NY, Donchian, squeeze | continu | 1096 | 549 | 547 | +4 456 $ | 766 $ | 5 861 $ | 761 $ | 13,0 % |
| Trio or, spread x1,5 | continu | 1096 | 541 | 555 | +4 228 $ | 753 $ | 5 638 $ | 766 $ | 13,6 % |
| Trio or + GER40 0,10 | continu | 1843 | 869 | 974 | +5 450 $ | 774 $ | 6 880 $ | 794 $ | 11,5 % |
| Trio or + BTC | continu | 1576 | 755 | 821 | +5 054 $ | 766 $ | 6 380 $ | 853 $ | 13,4 % |

Toutes ces combinaisons gardent le minimum flottant au-dessus de 400 $, y compris le stress. Le plus bas des 7 presets est 619 $ au spread x1,5. Le drawdown pic-creux depasse 600 $ parce que le compte est d'abord monte. Ce n'est pas une rupture du plancher.

La plus grande combinaison utile est les 7 presets. Pour la demo, retirer le doublon Londres 2R et baisser GER40 a 0,10 : le minimum flottant stress monte a 710 $. Le trio or reste le sous-ensemble le plus simple, minimum stress 753 $.

Marge estimee au dernier prix des fichiers, levier 1:100 : or 0,01 lot environ 35 $, or 0,05 environ 177 $, GER40 0,37 environ 98 $, GER40 0,10 environ 26 $, BTC 0,03 environ 14 $. Si toutes les positions or des presets sont ouvertes ensemble, environ 0,11 lot, la marge or a 1:100 est environ 390 $. PU Prime : le levier du compte s'applique a l'or, pas aux indices. Les indices ont une marge fixe. Le levier dynamique plafonne l'or a 1:100 et les indices a 1:100 autour du week-end, des feries or, et des news. L'appel de marge est a 50 % et le stop-out a 20 %. Avec ces marges, le stop-out broker arrive vers une equite bien inferieure a 400 $. Le plancher de l'EA est donc touche avant la liquidation, si la marge reelle du compte correspond a cette estimation. Verifier la specification MT5 du compte demo avant d'activer le trading.

L'arret etait enregistre par magic, sans numero de compte. Un autre EA pouvait reprendre si l'equite repassait au-dessus de 400 $, et le drapeau pouvait passer du compte demo au compte live sur le meme terminal. L'arret est maintenant aussi enregistre sous le numero de compte.

Demo conseillee : compte PU Prime en USD, 1 000 $, presets avec `InpTradeEnabled=false` jusqu'a verification des symboles, puis les 7 sauf Londres 2R, GER40 a 0,10, `InpEquityStopUSD=400`, `InpCloseAllOnStop=true`. Or et GER40 restent des donnees externes. Le spread PU Prime peut differer.

`QRE_GER40_london_ny.set` est maintenant a `InpLots=0.10`, pour que le chargement du preset corresponde a cette demo. Le tableau annuel plus haut reste la mesure a 0,37. Le passage flottant du set de 6 et du set de 9 utilise 0,10.

## Serie 3, ajouts possibles

Trois variantes passent 2025, 2026, le stress, 2024 et le shuffle a p <= 0,01. Lot 0,01. `InpTradeEnabled=false`, `InpEquityStopUSD=400`, `InpCloseAllOnStop=true`.

| Preset | Magic | Mode | 2024 | 2025 | 2026 | Stress 2026 |
|---|---|---|---|---|---|---|
| `QRE_XAUUSD_week_break.set` | 20261328 | 5, cassure des 5 jours precedents, sortie fin de jour UTC | 132 trades, PF 1,27, +242 $ | 156, PF 1,79, +1 034 $ | 142, PF 1,61, +1 482 $, DD 481 $ | PF 1,60, +1 460 $ |
| `QRE_XAUUSD_nr7_h4.set` | 20261329 | 6, NR7 H4, sortie fin de barre | 154, PF 1,22, +61 $ | 175, PF 1,42, +280 $ | 191, PF 1,59, +878 $, DD 310 $ | PF 1,56, +850 $ |
| `QRE_BTCUSD_nr4_d1.set` | 20261330 | 6, NR4 quotidien, sortie fin de jour UTC | 61, PF 1,79, +180 $, Binance | 64, PF 1,90, +276 $ | 74, PF 2,07, +232 $, DD 64 $ | PF 2,03, +225 $ |

Sur le set de 6, ajouter les trois garde le minimum flottant continu a 769 $ et 666 $ au spread x1,5, au-dessus de 400 $. Le net continu passe de +9 986 $ a +14 469 $, et de +8 003 $ a +12 332 $ au stress. Le NR4 GER40 n'est pas retenu. Marge en plus a 1:100 : or 0,01 environ 35 $ par preset, BTC 0,01 environ 5 $ au prix recent des fichiers. Le BTC 2024 est Binance, pas PU Prime. L'or reste Dukascopy.

Ces modes n'ont pas de stop broker, comme le backtest. Si le terminal est eteint a l'heure de sortie, la position est fermee au redemarrage. Ne pas activer le trading avant un test Strategy Tester sur le compte demo.

## Modes BTC agressifs, v1.20

Trois modes ajoutes a `QueuReplayEdge.mq5`. Depuis le 31 decembre 2026, les modes 7, 8 et 9 tournent sur BTCUSD avec les presets prudents, dans `Experts\QueuDev\QueuReplayEdge_v120.ex5`, sur le compte demo PU Prime 700140399 (profil QRE). Ils ont remplace `CANAL_SCALP_GRID_V2`. Jeremy a choisi de garder le calcul sur l'equite reelle : sur ce demo d'environ 110 000 USD, ils prennent leurs lots maximums (1,5, 2 et 1,5), et l'arret a 400 USD ne represente pas celui d'un compte de 1 000 USD. Recherche sur l'export PU Prime BTCUSD de Jeremy : spread 17,03 USD, swap -20 %/an sur les achats. Compilation sur le PC de Jeremy : 0 erreur, 0 avertissement. Presets en `InpTradeEnabled=false`, arret a 400, `InpCloseAllOnStop=true`.

| Mode | Preset | Magic | 2024 | 2025 | 2026 | Min flottant | Stress x1,5 | Recolte 500 vers 750 |
|---|---|---:|---|---|---|---|---|---|
| 7, range Asie M15, risque 6 %, plafond 1,50 | `QRE_BTCUSD_asia_brk.set` | 20261331 | +1 372 $ | +3 391 $ | +4 944 $ | 825 $, pire annee 725 $ | +6 405 $, min 804 $ | 90,2 % |
| 8, Supertrend D1 ATR 10 x 3,0, risque 10 %, plafond 2,00 | `QRE_BTCUSD_supertrend_d1.set` | 20261332 | +1 096 $ | +138 $ | +2 089 $ | 913 $, pire annee 777 $ | +3 315 $, min 913 $ | 75,8 % |
| 9, NR4 H4 et suiveur ATR, risque 6 %, plafond 1,50 | `QRE_BTCUSD_nr4_trail_h4.set` | 20261333 | +1 355 $ | +1 732 $ | +520 $ | 934 $, pire annee 678 $ | +3 480 $ | 75,2 % |

Mode 7 : 648 trades, 45,8 % gagnants. Mode 8 : 27 trades, 44,4 %, et +2 788 $ sur 2020-2023. Mode 9 : 266 trades, 33,8 %.

Les trois ensemble sur un seul compte de 1 000 USD, calcules sur l'equite partagee comme le fait l'EA (verifie le 1er janvier 2027) :
- Avec un depart a 1 000 USD au debut de chaque mois, de janvier 2024 a octobre 2026 (34 departs), les presets d'origine 6 % / 10 % / 6 % atteignent le plancher de 400 USD dans 6 departs sur 34. Avec 6 % / 10 % / 5 %, c'est 4 departs sur 34.
- Avec les presets prudents 4 % / 8 % / 4 %, le compte reste au-dessus de 557 USD sur les 34 departs, et juste au-dessus de 500 USD avec un spread 1,5 fois plus large.
- En continu de 2024 a 2026, les presets prudents font +37 252 USD en 940 trades (398 gagnants, 542 perdants), avec un minimum flottant de 913,50 USD, un sommet de 52 594 USD et un drawdown maximal de 60,5 % depuis un sommet.
- Pour les trois modes ensemble, utiliser `MQL5/Presets/QRE_BTCUSD_asia_brk_shared_prudent.set`, `MQL5/Presets/QRE_BTCUSD_supertrend_d1_shared_prudent.set` et `MQL5/Presets/QRE_BTCUSD_nr4_trail_h4_shared_prudent.set`. Ils partagent les magic numbers des presets d'origine : ne charger qu'une variante par mode.
- Ces simulations ne comprennent que les trois modes BTC, pas les autres EA du meme compte. Les grilles a stop de panier ont toutes casse le plancher de 400 USD.

Le risque en % atteint le plafond de lot si le solde demo est grand. Tester sur une demo de 1 000 USD, ou baisser `InpMaxLots`. Ces trois presets ne remplacent pas le set demo de 9.

## Ancien verdict, inchange pour Elan et ReplisNAS

Elan BTC M15, Elan NAS H1 et ReplisNAS NAS H1 restent les seuls passages PU Prime deja discutes. Ils ne passent pas la regle stricte 2024-2025-2026. Leurs presets restent en `InpTradeEnabled=false`.
