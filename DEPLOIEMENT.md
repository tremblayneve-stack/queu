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
