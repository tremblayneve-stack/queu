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
| Or Londres, 16:00 NY | 0,01 | 2024 | 248 | 114 | 134 | 1,32 | +416 $ | 142 $ |
| Or Londres, 16:00 NY | 0,01 | 2025 | 241 | 116 | 125 | 1,23 | +525 $ | 387 $ |
| Or Londres, 16:00 NY | 0,01 | 2026 | 239 | 125 | 114 | 1,39 | +1 437 $ | 311 $ |
| Or Londres, 2R | 0,01 | 2024 | 246 | 117 | 129 | 1,28 | +316 $ | 178 $ |
| Or Londres, 2R | 0,01 | 2025 | 233 | 119 | 114 | 1,21 | +369 $ | 250 $ |
| Or Londres, 2R | 0,01 | 2026 | 228 | 127 | 101 | 1,39 | +1 210 $ | 346 $ |
| GER40 Londres, 16:00 NY | 0,37 | 2024 | 252 | 114 | 138 | 1,26 | +847 $ | 245 $ |
| GER40 Londres, 16:00 NY | 0,37 | 2025 | 247 | 102 | 145 | 1,32 | +1 750 $ | 557 $ |
| GER40 Londres, 16:00 NY | 0,37 | 2026 | 248 | 104 | 144 | 1,18 | +1 080 $ | 635 $ |
| BTCUSD Londres, 16:00 NY | 0,03 | 2025 | 243 | 107 | 136 | 0,98 | -119 $ | 722 $ |
| BTCUSD Londres, 16:00 NY | 0,03 | 2026 | 237 | 99 | 138 | 1,22 | +716 $ | 461 $ |
| Or Donchian 20, stop 2 ATR | 0,01 | 2024 | 43 | 23 | 20 | 1,19 | +45 $ | 104 $ |
| Or Donchian 20, stop 2 ATR | 0,01 | 2025 | 53 | 31 | 22 | 1,37 | +237 $ | 201 $ |
| Or Donchian 20, stop 2 ATR | 0,01 | 2026 | 35 | 19 | 16 | 1,75 | +621 $ | 315 $ |
| Or squeeze H4, stop 2 ATR | 0,03 | 2024 | 89 | 44 | 45 | 1,70 | +548 $ | 196 $ |
| Or squeeze H4, stop 2 ATR | 0,03 | 2025 | 67 | 40 | 27 | 1,35 | +368 $ | 229 $ |
| Or squeeze H4, stop 2 ATR | 0,03 | 2026 | 72 | 35 | 37 | 1,61 | +1 111 $ | 365 $ |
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

## Ancien verdict, inchange pour Elan et ReplisNAS

Elan BTC M15, Elan NAS H1 et ReplisNAS NAS H1 restent les seuls passages PU Prime deja discutes. Ils ne passent pas la regle stricte 2024-2025-2026. Leurs presets restent en `InpTradeEnabled=false`.
