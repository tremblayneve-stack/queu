# Deploiement

Date : 30 decembre 2026.

## Verdict

Aucun EA n'est a deployer sur le compte reel a partir de la batterie du 30 decembre 2026.

Trois combinaisons PU Prime ont un PF superieur a 1 en 2025 et en 2026, avec un stress de spread : Elan sur BTCUSD M15, Elan sur NAS100.s H1, ReplisNAS sur NAS100.s H1. Elles ne passent pas la regle stricte. Elan BTC perd en 2024 sur BTCUSDT Binance. ReplisNAS perd en 2024 sur le proxy Dukascopy US Tech 100. Elan NAS gagne environ 15 $ en 2026 a 0,01 lot. Ce n'est pas un avantage deployable.

Aucun fichier `.set` nouveau n'est livre. Les presets deja presents restent en `InpTradeEnabled=false`.

## Si une demo est quand meme ouverte

Compte demo PU Prime seulement. Un EA par graphique. Magic distinct.

| Graphique | EA | Magic deja dans le depot | Trading |
|---|---|---|---|
| BTCUSD M15 | `Elan.mq5` | 20261260 | false |
| NAS100.s H1 | `Elan.mq5` | 20261270 | false |
| NAS100.s H1 | `ReplisNAS.mq5` | 20261280 | false |

Ne pas mettre deux EA avec le meme magic sur le meme compte. Ne pas lancer les grilles canal, V Model, FVG ou Confluence sur la foi de cette batterie : leurs proxies 2026 sont perdants ou en ruine, et ce ne sont pas des simulations de parite MT5.

Lot minimum 0,01. Sur 1 000 $, Elan BTC refuse un trade si la perte a 0,01 lot depasse `InpRisquePct`. A 0,50 %, la plupart des stops BTC depassent ce budget.

## Donnees encore absentes chez PU Prime

Le depot n'a toujours pas d'export PU Prime pour XAUUSD, XAGUSD, US30, US500, GER40, ETHUSD, EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, NZDUSD, EURJPY. Les fichiers Dukascopy et Binance dans `docs/donnees/externes/` ne remplacent pas un export du compte qui tradera.

Pour refaire la mesure sur PU Prime, exporter depuis MT5, separateur `;`, colonnes :

`temps_serveur;open;high;low;close;volume;spread`

Noms attendus : `XAUUSD_M5.csv.gz`, `US30_M5.csv.gz`, `GER40_M5.csv.gz`, `ETHUSD_M5.csv.gz`, `EURUSD_M5.csv.gz`, et les memes pour les autres symboles, dans `docs/donnees/`. Le spread est en points du symbole.

## Portefeuille

Les trois passes numeriques PU Prime, ensemble en 2026, finissent a 1 065 $ avec un DD de 14,2 %. Le compte ne ruine pas. Le gain de 65 $ sur l'annee, apres un 2024 defavorable pour deux des trois, ne suffit pas a les faire tourner ensemble.
