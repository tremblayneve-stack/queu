# Donnees externes

Ces fichiers ne sont pas des exports PU Prime. Les resultats de batterie qui les utilisent sont marques **donnees externes, indicatif**.

## Sources

| Fichier | Source | Instrument source | Periode |
|---|---|---|---|
| `XAUUSD_M1_DUKASCOPY.csv.gz` | Dukascopy M1 BID | XAUUSD | 2024-01-01 a 2026-12-29 UTC |
| `USTEC_M1_DUKASCOPY.csv.gz` | Dukascopy M1 BID | US Tech 100 | idem |
| `US500_M1_DUKASCOPY.csv.gz` | Dukascopy M1 BID | US 500 | idem |
| `US30_M1_DUKASCOPY.csv.gz` | Dukascopy M1 BID | US 30 | idem |
| `GER40_M1_DUKASCOPY.csv.gz` | Dukascopy M1 BID | Germany 40 | idem |
| `XAGUSD_M1_DUKASCOPY.csv.gz` | Dukascopy M1 BID | XAGUSD | idem |
| `ETHUSD_M1_DUKASCOPY.csv.gz` | Dukascopy M1 BID | ETHUSD | idem |
| `EURUSD_M1_DUKASCOPY.csv.gz` | Dukascopy M1 BID | EURUSD | idem |
| `GBPUSD_M1_DUKASCOPY.csv.gz` | Dukascopy M1 BID | GBPUSD | idem |
| `USDJPY_M1_DUKASCOPY.csv.gz` | Dukascopy M1 BID | USDJPY | idem |
| `XAUUSD_M5_DUKASCOPY.csv.gz` | Dukascopy, `dukascopy-node`, bougies M5 BID | XAUUSD | 2024-01-01 a 2026-12-29 UTC |
| `EURUSD_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | EURUSD | idem |
| `GBPUSD_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | GBPUSD | idem |
| `USDJPY_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | USDJPY | idem |
| `ETHUSD_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | ETHUSD | idem |
| `DEUIDXEUR_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | Germany 40 | idem |
| `USA30IDXUSD_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | US 30 | idem |
| `USATECHIDXUSD_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | US Tech 100, proxy NAS hors PU Prime | idem |
| `BTCUSDT_M5_BINANCE.csv.gz` | Binance `data.binance.vision`, klines spot M5 | BTCUSDT | 2024-01-01 a 2026-12-29 UTC |
| `ETHUSDT_M5_BINANCE.csv.gz` | Binance spot M5 | ETHUSDT | idem |
| `SOLUSDT_M5_BINANCE.csv.gz` | Binance spot M5 | SOLUSDT | idem |
| `XAGUSD_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | XAGUSD | idem |
| `USA500IDXUSD_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | US 500 | idem |
| `AUDUSD_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | AUDUSD | idem |
| `USDCAD_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | USDCAD | idem |
| `NZDUSD_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | NZDUSD | idem |
| `EURJPY_M5_DUKASCOPY.csv.gz` | Dukascopy M5 BID | EURJPY | idem |
| `BNBUSDT_M5_BINANCE.csv.gz` | Binance spot M5 | BNBUSDT | idem |
| `XRPUSDT_M5_BINANCE.csv.gz` | Binance spot M5 | XRPUSDT | idem |

## Horodatage

Les CSV sont en **UTC**. Dans la batterie, l'heure est decalee vers une heure serveur PU Prime approchee : UTC+2, ou UTC+3 pendant l'heure d'ete americaine. Ce n'est pas l'heure serveur historique du courtier.

## Bid / ask et spread

Les bougies Dukascopy sont le **BID**. Le ask n'est pas telecharge. La colonne `spread` n'est pas le spread Dukascopy. C'est un spread PU Prime Standard suppose, constant, applique a l'achat :

| Instrument | Spread suppose | Point du fichier |
|---|---|---|
| XAUUSD | 0,30 $ (30 points) | 0,01 |
| EURUSD | 1,3 pip | 0,00001 |
| GBPUSD | 1,5 pip | 0,00001 |
| USDJPY | 1,4 pip | 0,001 |
| ETHUSD | 1,50 $ | 0,01 |
| GER40 | 1,80 point | 0,01 |
| US30 | 2,50 points | 0,01 |
| US Tech 100 | 2,30 points | 0,01 |
| BTCUSDT | 17,00 $ | 0,01 |
| ETHUSDT | 1,50 $ | 0,01 |
| SOLUSDT | 0,05 $ | 0,001 |

Le stress multiplie ce spread par 1,5. Commission posee a 0. Les swaps des instruments externes sont des hypotheses prudentes notees dans `tools/batterie_multi.py`, pas des swaps lus sur un compte PU Prime.

Fichiers M1 ajoutes pour le test de la premiere bougie : `USTEC_M1_DUKASCOPY.csv.gz`, `US500_M1_DUKASCOPY.csv.gz`, `US30_M1_DUKASCOPY.csv.gz`, `GER40_M1_DUKASCOPY.csv.gz`, `XAUUSD_M1_DUKASCOPY.csv.gz`, `BTCUSDT_M1_2024_BINANCE.csv.gz`. Spreads supposes : USTEC 2,3 points, US500 0,6, US30 2,5, GER40 1,8, or 0,30 $, BTC 17 $.

## Ce qui reste PU Prime

`docs/donnees/BTCUSD_M1.csv.gz`, `BTCUSD_M5.csv.gz` et `NAS100_s_M5.csv.gz` restent les seuls historiques PU Prime du depot. BTCUSDT Binance 2024 sert de controle de regime, hors courtier.

Relance du telechargement Dukascopy : `npx dukascopy-node`. Relance Binance : `python3 tools/download_externes.py` apres avoir deja les fichiers Dukascopy, ou seulement la partie Binance du script.
