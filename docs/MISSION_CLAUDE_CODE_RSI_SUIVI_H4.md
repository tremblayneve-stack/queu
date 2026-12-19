# Mission pour Claude Code -- RSI suivi H4 (BTC) et son filtre dans la grille

Ce fichier est **autonome**. Il est destine a Claude Code sur le poste Windows de
l utilisateur (MetaTrader 5, PU Prime). **Rien n a ete compile** : le travail a ete
fait dans un conteneur Linux sans MetaTrader.

## Pourquoi ce robot

C est la **seule** idee du depot qui a passe un test decide a l avance, sur une
periode jamais vue (registre, **section 23**) : sur le BTC en H4, un RSI 14 > 70
annonce plutot une continuation a la hausse, un RSI < 30 a la baisse. Ecart contre
le hasard apparie (heure, sens) : +0,39 R, p corrige 0,008, sur 2025-01 -> 2026-12.

Ce qui n est PAS prouve (section 23.3) : que l avantage survive au testeur MT5 et
aux frais reels, sur un autre instrument, et avec le chevauchement des positions.
**C est exactement ce que cette mission mesure.** Le dire tel quel a l utilisateur.

## La regle (figee : NE RIEN REGLER)

| | |
|---|---|
| Signal | a la cloture de chaque bougie H4 : RSI 14 (Wilder) > 70 -> ACHAT ; < 30 -> VENTE. Une entree a CHAQUE bougie qui remplit la condition |
| Stop | sous le plus bas de la bougie - 0,15 ATR (au-dessus du plus haut a la vente), borne entre 1,0 et 2,5 ATR 14 (Wilder) |
| Sortie | aucun objectif ; stop, ou apres 24 bougies H4 (96 h) |
| Taille | 0,25 % du solde risque par trade |

Fichiers :
- `MQL5/Experts/Queu/RsiSuiviH4.mq5` -- l EA, magic **20261230**, `InpTradeEnabled=false` par defaut ;
- `tools/rsi_suivi_sim.py` -- simulateur **identique** (teste : memes trades, au R pres, que le code
  de recherche qui a passe le test) ;
- tests : `python -m pytest tools/tests/test_rsi_suivi.py -q`.

## Regle de l utilisateur : rien avant 2025

Aucune donnee anterieure au **1er janvier 2025**. Toute la mission tient deja dans 2025-01 -> 2026-12.
Note honnete : la regle elle-meme a ete TROUVEE sur 2023-2024 (section 22.6) ; ses chiffres de 2025-2026
sont la confirmation. Sur les prix de Binance (section 29), **2025 seul** est faible (+6 %, PF 1,14)
et 2026 bon (+39 %, PF 2,18) : la moitie 2025 de l etape 4 est la plus a risque d echouer.

## Etape 1 : compiler

Copier `RsiSuiviH4.mq5` dans `C:\MT5_Demo3\MQL5\Experts\Queu\`, compiler dans MetaEditor : **0 erreur**.
(Jamais `C:\MT5_Demo2` : un robot y tourne en direct.)

## Etape 2 : le simulateur sur les vraies bougies

```powershell
python tools\rsi_suivi_sim.py --m5 C:\MT5_work\bougies\BTCUSD_M5_complet.csv --du 2025-01-01 --au 2026-12-01 --trades C:\MT5_work\resultats\rsih4\sim_btc.csv
```

Attendu (section 23.1) : environ **441 entrees, ~53 % d achats**. Un ecart important = STOP, le signaler.

## Etape 3 : le testeur, ticks reels

- BTCUSD, H4 (l unite du graphique ne change rien, l EA lit le H4), **Model 4 (ticks reels)**,
  2025.01.01 -> 2026.12.01, depot 10 000 $, commission reelle du compte.
- `.set` : les valeurs par defaut, sauf `InpTradeEnabled=true` (testeur seulement).
- Deux passes : sans delai, puis avec **delai d execution aleatoire** (glissement).

**Controle de parite** : `Common\Files\BT_RSIH4_BTCUSD_signaux.csv` (une ligne par signal) contre
`sim_btc.csv`. Les bougies de signal doivent concorder a **95 % au moins** (le RSI de l EA est amorce
sur 1000 bougies au lieu de tout l historique : quelques bougies a la limite de 70/30 peuvent differer).
Moins de 95 % = ne rien conclure, chercher la cause.

## Etape 4 : le verdict (criteres FIXES avant de voir les resultats)

Rapporter pour chaque moitie (2025, puis 2026) : net, PF, drawdown max, nombre de trades, part d achats,
positions simultanees max.

| Verdict | Condition |
|---|---|
| **TIENT** | PF > 1,0 sur **les deux** moitiees, ET drawdown max < 20 % |
| **NE TIENT PAS** | sinon. On ne change AUCUN reglage pour le rattraper |

## Etape 5 : un autre instrument (seulement si l etape 4 TIENT)

Memes reglages, sans rien changer, sur **XAUUSD.s** puis **NAS100.s** (2025.01 -> 2026.12).
Exporter d abord leur M5 long si besoin (`tools/export_m5.py`). Un avantage qui n existe que sur le BTC
reste fragile : le dire.

## Etape 6 : la combinaison avec la grille de l utilisateur

Deux facons, a mesurer toutes les deux :

1. **Le filtre dans la grille** (`CANAL_SCALP_GRID_V2G.mq5`, garde-fou 16, `InpRsiH4Filtre`) :
   RSI H4 > 70 -> la grille ne VEND plus (ni 1re position ni renfort) ; < 30 -> elle n ACHETE plus.
   Rien n est ferme. Ce sont les variantes **38_rsi_h4** et **39_rsi_h4_gardien200** de la mission
   `docs/MISSION_CLAUDE_CODE_CSG_GARDE.md` : les passer avec les autres (phase 2 sur les vrais SL
   panier, puis phase 4 sur la base choisie). Ce filtre est utile meme si l etape 4 echoue sur les
   frais : il ne paie aucun frais, il ne fait que refuser des entrees.
2. **Les deux robots cote a cote** (seulement si l etape 4 TIENT) : la grille (reglages reels de
   l utilisateur, magic 970600) et RsiSuiviH4 (magic 20261230) sont independants. Rapporter leur
   resultat **mois par mois** cote a cote sur la meme periode : est-ce que RsiSuiviH4 gagne les mois
   ou la grille perd (tendances fortes) ? Si oui, ils se compensent ; si non, le dire.

## Interdits

- Ne jamais mettre `InpTradeEnabled=true` hors du testeur sans l accord ecrit de l utilisateur.
- Ne regler aucune valeur de la regle (RSI, seuils, stop, 24 bougies) : c est la cellule testee,
  la changer annule le test.
- Ne pas utiliser `C:\MT5_Demo2`.
