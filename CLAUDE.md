# Instructions pour Claude Code — dépôt Queu

- L'utilisateur parle français et n'est pas développeur : réponds en français simple.
- EA MQL5 dans `MQL5/`, outils Python (bibliothèque standard) dans `tools/`.
- Code source : commentaires en français **sans accents** (compatibilité MetaEditor et CSV).
- Avant tout commit qui touche `VModel22Hardened.mq5`, `VModelBTC.mq5`, `VModelGold.mq5` ou `tools/vmodel22_*.py` :
  `python -m pytest tools/tests/test_vmodel22.py -q` et `python tools/check_mql5_syntax.py`.
- Les EA V MODEL (NAS100, BTC et or) et `tools/vmodel22_sim.py` doivent rester **identiques en logique** :
  toute modification de l'un se reporte dans les autres (BTC = `btc_params()` / `--asset btc`, or = `gold_params()` / `--asset gold`).
- Ne jamais activer le trading réel (`InpTradeEnabled=true`) hors testeur de stratégie.
- **Aucune donnee anterieure au 1er janvier 2025** (demande de l'utilisateur, 13 decembre 2026 : le marche,
  surtout le BTC, a change). Ni test, ni choix de reglage, ni comparaison. Decoupage par defaut :
  **2025 pour choisir, 2026 pour confirmer**. Toute date plus ancienne dans une mission est remplacee par le 2025.01.01.

## Mission en cours

Compiler, backtester et analyser V MODEL v2.3 (mode retour au canal par defaut) sur le poste Windows de l'utilisateur :
suivre **`docs/MISSION_CLAUDE_CODE_VMODEL22.md`** étape par étape.

Version BTC (`VModelBTC.mq5`, retour au canal M5, distances en ATR, 24/7) :
suivre **`docs/MISSION_CLAUDE_CODE_VMODEL_BTC.md`** (fichier autonome).

Version or (`VModelGold.mq5`, meme code que le BTC, 5 j / 7, fermeture 16:25 NY) :
suivre **`docs/MISSION_CLAUDE_CODE_VMODEL_GOLD.md`** (fichier autonome).

Funding extreme BTC (`FundingExtremeBTC.mq5`, contre-pied des desequilibres de levier, H1) :
suivre **`docs/MISSION_CLAUDE_CODE_FUNDING_BTC.md`** (fichier autonome). Logique identique a
`tools/funding_sim.py` ; tests : `python -m pytest tools/tests/test_funding.py -q`.

Banc de mesure FVG (`tools/fvg_banc.py`, AUCUN ordre) : mesurer chaque idee FVG contre le hasard AVANT tout robot :
suivre **`docs/MISSION_CLAUDE_CODE_FVG_BANC.md`** (fichier autonome) ; tests : `python -m pytest tools/tests/test_fvg_banc.py -q`.
`FvgLiquidityEngine.mq5` est ABANDONNE : le banc a rendu son verdict le 4 decembre 2026 et **aucune**
des treize idees FVG ne bat le hasard (section 26 du registre, `docs/resultats/fvg_banc.md`).
Ne pas le compiler, ne pas le tester, ne pas le reprendre en ajustant ses reglages : il n'a jamais ete
compile et rien ne justifie de le faire.

Quant Markov Floor (`tools/markov_floor/`, Python, marches Polymarket BTC Up/Down 5 min, AUCUN ordre reel) :
suivre **`docs/MISSION_CLAUDE_CODE_MARKOV_FLOOR.md`** (fichier autonome) ;
tests : `python -m pytest tools/tests/test_markov_floor.py -q`.

Grille de Jeremy avec garde-fous (`MQL5/Experts/Crib/CANAL_SCALP_GRID_V2G.mq5` = V2 + garde-fous des renforts, verrou de bascule, versions B, C et D (lots fixes), detecteur de mouvement fort, canal TF sup, journee, spread, ADX, grille ecart x lots, canal gardien, SL panier proportionnel ; rejeu des vrais SL panier (`tools/csg_sl_reels.py`),
tous eteints par defaut, magic 970610) : suivre **`docs/MISSION_CLAUDE_CODE_CSG_GARDE.md`** (fichier autonome) ;
tests : `python -m pytest tools/tests/test_csg_garde.py -q`. Ne pas modifier `CANAL_SCALP_GRID_V2.mq5`.

RSI suivi H4 (`RsiSuiviH4.mq5`, BTC H4, la seule idee qui a passe un test pre-enregistre, section 23 ;
magic 20261230, signaux seulement par defaut) : suivre **`docs/MISSION_CLAUDE_CODE_RSI_SUIVI_H4.md`** (fichier autonome).
Logique identique a `tools/rsi_suivi_sim.py` ; tests : `python -m pytest tools/tests/test_rsi_suivi.py -q`.
Son filtre dans la grille = garde-fou 16 de la V2G (`InpRsiH4Filtre`).

Canal contact (`CanalContact.mq5`, BTC, version simple de la grille SANS martingale : 1 position au contact
de la ligne, TP mediane, SL 1 ATR ; magic 20261240, signaux seulement par defaut) : suivre
**`docs/MISSION_CLAUDE_CODE_CANAL_CONTACT.md`** (fichier autonome). Logique identique a `tools/canal_contact_sim.py` ;
tests : `python -m pytest tools/tests/test_canal_contact.py -q`.

Canal cassure (`CanalCassure.mq5`, BTC M30, canal 200 : on SUIT la sortie du canal, SL 1,5 ATR, stop suiveur,
filtre de pente, objectif de retrait ; magic 20261250, signaux seulement par defaut ; n'a PAS passe les criteres
du banc, a verifier dans MT5) : suivre **`docs/MISSION_CLAUDE_CODE_CANAL_CASSURE.md`** (fichier autonome).
Logique identique a `tools/banc_canal_btc.py` (mode cassure) ; tests : `python -m pytest tools/tests/test_canal_cassure.py -q`.

Grille V2R (`MQL5/Experts/Crib/CANAL_SCALP_GRID_V2R.mq5` = copie exacte de la V2 + `InpRetourLigne` : quand la majorite
des positions d'un cote sont posees hors du canal, 100 % a la touche de la ligne exterieure ; magic 970630) :
suivre **`docs/MISSION_CLAUDE_CODE_CSG_V2R.md`** ; tests : `python -m pytest tools/tests/test_csg_v2r.py -q`.

Publier les donnees pour le Claude du cloud (reglages `.set` de la grille en demo, bougies BTCUSD PU Prime M1/M5
depuis 2025, historique des trades ; AUCUN ordre) : suivre **`docs/MISSION_CLAUDE_CODE_PUBLIER_DONNEES.md`**.

Modeles des nouveaux comptes demo (23 decembre 2026) : 2 BTC + 2 NAS, differents de ce qui tourne deja.
`Elan.mq5` (on suit un mouvement fort : BTC M15 grosse bougie magic 20261260, NAS H1 exces magic 20261270),
`ReplisNAS.mq5` (RSI(2) < 5 au-dessus de l EMA 200, achats seulement, magic 20261280) et `CanalCassure.mq5`
(BTC « croissance », 5 %, arret a +50 %). Aucun n a passe tous les criteres : suivre
**`docs/MISSION_CLAUDE_CODE_MODELES_DEMO.md`** (fichier autonome ; pourquoi et limites : `docs/MODELES_DEMO.md`).
Logique identique a `tools/banc_methodes.py` / `tools/banc_nas.py` ; tests : `python -m pytest tools/tests/test_modeles_demo.py -q`.

VMC cassure (`VmcCassure.mq5`, l'indicateur TradingView « MTF LRC + VMC » de l'utilisateur joue dans le sens
INVERSE : 5/15/30, canal 200, SL meche, TP 200 $ ; magic 20261290, signaux seulement ; n'a PAS passe tous les
criteres du banc) : suivre **`docs/MISSION_CLAUDE_CODE_VMC_CASSURE.md`** (fichier autonome).
Logique identique a `tools/banc_vmc.py` ; tests : `python -m pytest tools/tests/test_vmc_cassure.py -q`.


## QueuReplayEdge — contexte, modes, demo

Cette section decrit `MQL5/Experts/Queu/QueuReplayEdge.mq5` et les presets `MQL5/Presets/QRE_*.set`. Les chiffres viennent de `DEPLOIEMENT.md` et des tableaux de verification cites dedans. Ne rien ajouter qui ne soit pas dans le code ou dans ce fichier.

La regle plus haut, « aucune donnee anterieure au 1er janvier 2025 », reste l'instruction des missions V Model et des bancs. L'etude QueuReplayEdge, elle, lit aussi 2024 quand le fichier externe existe. Les fichiers PU Prime du depot n'ont pas de 2024.

### 1. Contexte

Jeremy trade en demo PU Prime, MetaTrader 5. Compte vise : 1 000 USD, commission 0. Plancher : l'equite ne doit pas passer sous 400 USD, soit au plus 60 % de baisse depuis 1 000. Lot minimum documente : 0,01.

Donnees :

- PU Prime : `docs/donnees/BTCUSD_M1.csv.gz`, `docs/donnees/BTCUSD_M5.csv.gz`, `docs/donnees/NAS100_s_M5.csv.gz`. Ces fichiers s'arretent au 15-16 decembre 2026. Pas de CSV PU Prime 2024, ni d'or, ni de GER40.
- Externes, marquees **donnees externes, indicatif** : Dukascopy M1 dans `docs/donnees/externes/`, dont `XAUUSD_M1_DUKASCOPY.csv.gz` et `GER40_M1_DUKASCOPY.csv.gz`. BTC 2024 : `docs/donnees/externes/BTCUSDT_M1_2024_BINANCE.csv.gz`.
- Les backtests or retirent les minutes plates des heures fermees. Le fichier brut n'est pas modifie. 237 701 minutes plates retirees, 1 080 156 conservees.

Chemins :

- EA : `MQL5/Experts/Queu/QueuReplayEdge.mq5`
- Presets : `MQL5/Presets/QRE_*.set`
- Outils : `tools/verif_qre_presets.py`, `tools/verif_qre_float.py`, `tools/verif_qre_buckets.py`, `tools/verif_qre_holidays.py`, `tools/serie3_strategies.py`, `tools/serie3_ajout_float.py`
- Resultats : `docs/resultats/`
- Rapports : `QUANT_REPORT.md`, `DEPLOIEMENT.md`

### 2. Fonctionnement de QueuReplayEdge

Un EA, un symbole, un magic. `InpTradeEnabled=false` : aucun ordre. Le graphique peut etre n'importe quel timeframe : les modes lisent des barres M1 avec `CopyRates`.

Horloge. PU Prime : serveur = New York + 7 h, toute l'annee dans les fichiers NAS verifies. `NyOffset` vaut -4 h en heure d'ete US et -5 h en heure d'hiver. Londres vaut +1 h en heure d'ete UK, sinon 0. Si `InpAlignServerNy=true`, ou dans le testeur, `GmtNow()` deduit GMT de `TimeCurrent()` via `ServerToGmt`. `TimeGMT()` du testeur n'est pas utilise dans ce cas. `InpUtcBars=true` decoupe les bougies D1/H4 en UTC. `false` les decoupe a l'heure serveur.

Feries US calcules pour chaque annee : Jour de l'an observe, MLK, Presidents Day, Vendredi saint, Memorial Day, Juneteenth, 4 juillet, Labor Day, Thanksgiving, Noel, et le 9 janvier 2025. `HolidayOrWeekend` saute samedi, dimanche et ces feries si `InpSkipHolidays=true`. Les modes Londres, open break et open color appellent ce filtre. Donchian, squeeze, semaine et NR ne l'appellent pas : ils lisent les bougies disponibles.

Bougies disponibles. `LoadClosedBuckets` copie jusqu'a 60 000 barres M1 et omet les intervalles sans barre, comme `resample()`. `ExpectedClosure` accepte samedi, dimanche avant 22:00, 1er janvier, 25 decembre, Vendredi saint, et des fins de seance avancees a partir de 20:00. Un autre trou fait echouer le chargement : l'EA ne trade pas et ecrit `trou d'historique`.

Magic. `Ours()` et les ordres en attente ne voient que le symbole du graphique et `InpMagic`. Les variables globales de travail sont `QRE_<magic>_day`, `_sig`, `_hold`, `_side`, `_exit`, `_stop`. Deux presets ne doivent pas partager un magic.

#### Mode 0 — range Londres

Range M1 de 00:00 a 07:00 Londres. A partir de 08:00, premiere cassure. Si une meme barre M1 casse les deux cotes, le haut est pris. Entree stop au niveau. Si le prix est deja au-dela, entree au marche. Stop a l'autre bout du range. Sortie selon `InpExitMode` : 0 = 16:00 Londres, 1 = 1R, 2 = 2R, 3 = 16:00 NY. Un seul essai par jour Londres. L'heure de sortie est enregistree dans `QRE_<magic>_exit`.

#### Mode 1 — Donchian quotidien

Derniere bougie quotidienne disponible. Achat si sa cloture depasse le plus haut des `InpDonchian` bougies precedentes. Vente si sa cloture casse le plus bas. Entree au marche. Detention jusqu'a la fin du jour en cours, `dayOpen + 86400 - 60`. Stop broker a `InpProtectAtrMult` fois l'ATR des 14 bougies du meme decoupage. Le preset or utilise `InpUtcBars=true` et `InpDonchian=20`.

#### Mode 2 — squeeze

Bougies de `InpSqueezeTfMin` minutes, 240 dans le preset. Sur les 20 bougies avant la bougie signal : squeeze si `2 * ecart-type < 1,5 * ATR`. Achat si la cloture signal depasse la moyenne + 2 ecarts-types. Vente sous la moyenne - 2 ecarts-types. Entree au marche. Detention d'une barre. Meme stop de protection ATR que le Donchian. Le preset or utilise `InpUtcBars=true`.

#### Mode 3 — cassure de la bougie d'ouverture apres reintegration

Bougie de `InpOpenTfMin` minutes a partir de 09:30 New York. `InpUseWicks=false` : le range est le corps. Apres la bougie, il faut une premiere cassure, puis une reintegration, puis une nouvelle cassure. Reintegration : le haut de la barre est dans le range, ou la cloture est strictement dans le range. `InpReintEither=true` : la seconde cassure peut etre de n'importe quel cote. `false` : seulement le cote de la premiere cassure. Fenetre : derniere barre d'ouverture + `InpEntryWindowMin` minutes, et avant 16:00 NY. Pour 1 minute, la fenetre finit a 11:30 NY. Entree stop au niveau du range. Stop selon `InpStopMode`. Cible `InpTargetR` si elle est > 0, sinon sortie a 16:00 NY. Le preset or : 1 minute, corps, `reint_either`, fenetre 120, stop oppose, cible 0.

#### Mode 4 — couleur de la premiere bougie

Meme bougie d'ouverture. Cloture > ouverture : achat. Cloture < ouverture : vente. Doji : pas de trade. Entree au marche des la fin de la bougie. Stop a l'oppose du range. Cible `InpTargetR` si > 0, sinon sortie a 16:00 NY. Aucun preset `QRE_*.set` du set demo n'utilise ce mode.

#### Mode 5 — cassure des 5 jours precedents

Les 5 dernieres bougies quotidiennes disponibles, hors le jour en cours. Achat stop au plus haut de ces 5 jours. Vente stop au plus bas. Si le prix est deja au-dela, entree au marche. La premiere execution annule l'autre ordre. Sortie a la fin du jour, `dayOpen + 86400 - 60`. Pas de stop broker : le backtest n'en a pas. Le preset or utilise `InpUtcBars=true`.

#### Mode 6 — NR4 / NR7

`InpNrLen >= 7` veut dire 7, sinon 4. La derniere bougie close de `InpNrTfMin` minutes doit avoir un range inferieur ou egal a celui de chacune des N bougies precedentes. Achat stop au haut de cette bougie, vente stop au bas. Premiere execution : l'autre ordre est annule. Sortie a la fin de la barre suivante. Pas de stop broker. Preset or : H4, NR7, `InpUtcBars=true`. Preset BTC : quotidien, NR4, `InpUtcBars=true`.

#### Modes 7, 8 et 9 — BTC agressif, v1.20

Ces trois modes lisent l'heure serveur `TimeCurrent()`, pas l'horloge New York. `InpRiskPct > 0` calcule le lot a partir de l'equite, de la distance du stop et du spread, puis le plafonne a `InpMaxLots`. `InpRiskPct = 0` garde `InpLots`. Les presets livrent `InpTradeEnabled=false`. Jeremy a compile cette version sur son PC : 0 erreur, 0 avertissement, fichier local `QueuDev/QueuReplayEdge_v120.mq5`.

Depuis le 31 decembre 2026, les modes 7, 8 et 9 tournent sur BTCUSD avec les presets prudents, dans `Experts\QueuDev\QueuReplayEdge_v120.ex5`, sur le compte demo PU Prime 700140399 (profil QRE). Ils ont remplace `CANAL_SCALP_GRID_V2`. Jeremy a choisi de garder le calcul sur l'equite reelle : sur ce demo d'environ 110 000 USD, ils prennent leurs lots maximums (1,5, 2 et 1,5), et l'arret a 400 USD ne represente pas celui d'un compte de 1 000 USD.

Mode 7, `RunAsiaBreak`. Range M15 de `InpAsiaStartH` a `InpAsiaEndH`, heures serveur. Preset : 00:00 a 06:00. Pas de trade le samedi et le dimanche serveur. Range de largeur <= 50 : pas d'ordre. Entree stop au haut et au bas, stop a l'autre bout, jusqu'a `InpAsiaEntryEndH` (15). A plat a partir de `InpAsiaExitH` (22). Si le range a deja ete casse sur une bougie M1 close avant le demarrage, la journee est sautee.

Mode 8, `RunSupertrendD1`. Supertrend sur les barres D1 closes, ATR `InpStAtrPeriod` (10), multiplicateur `InpStMult` (3,0). Entree au marche seulement dans les 15 minutes apres l'ouverture du jour serveur, et seulement si la direction change. Stop initial `InpSlAtrMult` fois l'ATR. Stop suiveur `InpTrailAtrMult` fois l'ATR, mis a jour a la cloture de chaque barre D1. Le preset utilise un stop initial de 2,0 ATR et un suiveur de 3,0 ATR.

Mode 9, `RunNrTrail`. Meme idee NR que le mode 6, mais `InpNrLen >= 2` est pris tel quel. Le preset est H4, NR4. Stops des deux cotes pendant la barre suivante. Stop initial `InpSlAtrMult` fois l'ATR 14. Le preset met 1,5. Stop suiveur `InpTrailAtrMult` (3,0), mis a jour sur M15. En fin de barre, les ordres non declenches sont annules. Si le niveau a deja ete casse avant le demarrage, la barre est sautee.

#### Redemarrage

`OnInit` relit `QRE_<magic>_stop`, l'arret du compte, et `QRE_<magic>_day`. `RestoreHold` relit l'heure de sortie, ou la reconstruit depuis `POSITION_TIME` si la variable manque. Donchian et semaine : fin du jour d'ouverture. Squeeze et NR : fin de la barre d'ouverture. `ManageHold` retente la cloture tant que la position existe. Modes Londres et ouverture : `FlattenIfDue` ferme une position ou annule un ordre dont l'heure de sortie est deja passee, meme si le terminal etait eteint. Modes 5 et 6 : un ordre en attente dont `QRE_<magic>_exit` est depasse est annule au tick suivant. Le verrou de jour ou de barre empeche de rejouer le meme signal.

Demarrage tardif. `OnInit` enregistre `g_runStartBar`, la bougie M1 du demarrage. Modes 0, 3, 5 et 6 : une cassure sur une bougie M1 close avant ce demarrage n'est pas rejouee, et le jour ou la barre est verrouille. Mode 1 : pas d'entree Donchian plus de 15 minutes apres l'ouverture du jour. En marche continue, le comportement ne change pas.

#### Arret d'equite

Si `InpEquityStopUSD > 0` et que l'equite du compte est <= ce seuil, l'EA s'arrete. `InpCloseAllOnStop=true` ferme toutes les positions et tous les ordres du compte, pas seulement ce magic. `false` ne ferme que ce magic. L'arret est ecrit dans `QRE_<magic>_stop` et dans `QRE_ACCT_<login>_stop`. Le numero de compte separe demo et live sur le meme terminal. Un autre EA QueuReplayEdge du meme compte voit l'arret de compte et ne reprend pas. `InpEquityStopUSD=0` desactive l'arret. Le seuil est dans la devise du compte. Sur un compte CAD, 400 veut dire 400 CAD.

### 3. Parametres

| Nom | Defaut | Sens | Valeurs |
|---|---|---|---|
| `InpTradeEnabled` | false | Envoie les ordres | true ou false. Les presets livrent false |
| `InpMagic` | 20261301 | Identifiant des positions de cet EA | Entier unique par preset |
| `InpLots` | 0.01 | Lot fixe, ramene au pas, au min et au max du symbole | > 0 |
| `InpEquityStopUSD` | 400 | Arret si equite <= seuil | 400 dans les presets. 0 desactive |
| `InpMode` | 0 | Famille | 0 a 6 |
| `InpSlippagePoints` | 30 | Deviation des ordres | points |
| `InpUtcBars` | false | Bougies D1/H4 en UTC | true pour Donchian, squeeze, semaine, NR des presets |
| `InpSkipHolidays` | true | Saute week-end et feries US | true ou false. Modes 0, 3 et 4 |
| `InpAlignServerNy` | true | GMT deduit du serveur PU Prime | true. Le testeur force aussi ce calcul |
| `InpProtectAtrMult` | 2.0 | Stop de protection Donchian et squeeze | 2.0 dans les presets. <= 0 : le mode n'entre pas |
| `InpCloseAllOnStop` | true | A l'arret, fermer tout le compte | true dans les presets |
| `InpNrTfMin` | 240 | Duree de barre NR, minutes | 240 or, 1440 BTC |
| `InpNrLen` | 7 | Longueur NR | >= 7 : NR7. Sinon NR4 |
| `InpOpenTfMin` | 1 | Duree de la bougie d'ouverture | 1 dans le preset open |
| `InpUseWicks` | false | Range d'ouverture | false = corps, true = meches |
| `InpReintEither` | true | Seconde cassure | true = n'importe quel cote |
| `InpEntryWindowMin` | 120 | Fenetre apres la derniere barre d'ouverture | 120 dans le preset open |
| `InpExitMode` | 2 | Sortie Londres | 0 = 16:00 Londres, 1 = 1R, 2 = 2R, 3 = 16:00 NY |
| `InpDonchian` | 20 | Periode Donchian | 20 dans le preset |
| `InpSqueezeTfMin` | 240 | Timeframe squeeze | 240 dans le preset |
| `InpTargetR` | 0 | Cible en R, modes 3 et 4 | 0 = sortie de seance |
| `InpStopMode` | 0 | Stop du mode 3 | 0 oppose, 1 milieu, 2 une largeur |
| `InpRiskPct` | 0.0 | Risque en % de l'equite, modes 7 a 9 | 0 = lot fixe `InpLots`. Presets : 6, 10 et 6 |
| `InpMaxLots` | 1.50 | Plafond de lot si `InpRiskPct > 0` | 1,50 modes 7 et 9, 2,00 mode 8 |
| `InpAsiaStartH` | 0 | Debut du range Asie, heure serveur | 0 dans le preset |
| `InpAsiaEndH` | 6 | Fin du range Asie, heure serveur | 6 dans le preset |
| `InpAsiaEntryEndH` | 15 | Fin de la fenetre d'entree Asie | 15 dans le preset |
| `InpAsiaExitH` | 22 | Mise a plat Asie, heure serveur | 22 dans le preset |
| `InpStAtrPeriod` | 10 | Periode ATR du Supertrend D1 | 10 dans le preset |
| `InpStMult` | 3.0 | Multiplicateur Supertrend | 3,0 dans le preset |
| `InpSlAtrMult` | 2.0 | Stop initial, modes 8 et 9 | 2,0 mode 8, 1,5 mode 9 |
| `InpTrailAtrMult` | 3.0 | Stop suiveur, modes 8 et 9 | 3,0 dans les presets |

### 4. Set demo recommande

Neuf presets. Un graphique chacun. `InpTradeEnabled=false`, `InpEquityStopUSD=400`, `InpCloseAllOnStop=true`.

`QRE_GER40_london_ny.set` est a `InpLots=0.10`. C'est plus propre que de laisser 0,37 et de demander un changement a la main. Le tableau annuel GER40 de `DEPLOIEMENT.md` reste la mesure a 0,37. Le flottant du set utilise 0,10. `DEPLOIEMENT.md` dit aussi, dans la section de taille : rester a 0,01 sur GER40 tant qu'un export PU Prime n'a pas ete mesure. Le spread PU Prime peut invalider 0,10 comme 0,37.

| Preset | Symbole | Mode | Lot | Magic | 2024 | 2025 | 2026 |
|---|---|---|---:|---:|---|---|---|
| `QRE_XAUUSD_london_ny.set` | XAUUSD | 0, sortie 16:00 NY | 0,01 | 20261321 | 248 trades, PF 1,32, +413 $ | 241, PF 1,23, +522 $ | 239, PF 1,39, +1 437 $ |
| `QRE_GER40_london_ny.set` | GER40 | 0, sortie 16:00 NY | 0,10 dans le fichier | 20261323 | mesure a 0,37 : 252, PF 1,26, +847 $ | 247, PF 1,32, +1 750 $ | 248, PF 1,18, +1 080 $ |
| `QRE_BTCUSD_london_ny.set` | BTCUSD | 0, sortie 16:00 NY | 0,03 | 20261324 | pas de fichier PU Prime | 243, PF 0,98, -119 $ | 237, PF 1,22, +716 $ |
| `QRE_XAUUSD_don20.set` | XAUUSD | 1 | 0,01 | 20261325 | 43, PF 1,21, +51 $ | 53, PF 1,32, +212 $ | 35, PF 1,74, +611 $ |
| `QRE_XAUUSD_squeeze_h4.set` | XAUUSD | 2 | 0,03 | 20261326 | 78, PF 1,44, +293 $ | 85, PF 1,49, +650 $ | 74, PF 1,11, +267 $ |
| `QRE_XAUUSD_open_reint.set` | XAUUSD | 3 | 0,05 | 20261327 | 207, PF 0,92, -109 $ | 204, PF 1,34, +739 $ | 203, PF 1,93, +3 308 $ |
| `QRE_XAUUSD_week_break.set` | XAUUSD | 5 | 0,01 | 20261328 | 132, PF 1,27, +242 $ | 156, PF 1,79, +1 034 $ | 142, PF 1,61, +1 482 $ |
| `QRE_XAUUSD_nr7_h4.set` | XAUUSD | 6, H4 NR7 | 0,01 | 20261329 | 154, PF 1,22, +61 $ | 175, PF 1,42, +280 $ | 191, PF 1,59, +878 $ |
| `QRE_BTCUSD_nr4_d1.set` | BTCUSD | 6, D1 NR4 | 0,01 | 20261330 | 61, PF 1,79, +180 $, Binance | 64, PF 1,90, +276 $ | 74, PF 2,07, +232 $ |

Or et GER40 : Dukascopy. BTC Londres 2025 perd. Open or 2024 perd. Ces deux presets restent dans le set parce que le passage flottant du set de 9 tient le plancher. Ce n'est pas une preuve separee pour chaque preset.

Flottant continu 2024-2026, depart 1 000 $, prix adverse M1, GER40 a 0,10 :

| Ensemble | Net | Min flottant |
|---|---:|---:|
| Set de 6, sans Londres 2R | +9 986 $ | 809 $ |
| Set de 6, spread x1,5 | +8 003 $ | 710 $ |
| Set de 9, les 6 plus semaine, NR7 or, NR4 BTC | +14 469 $ | 769 $ |
| Set de 9, spread x1,5 | +12 332 $ | 666 $ |

Le minimum du set de 9 reste au-dessus de 400 $, y compris au spread x1,5. Le drawdown pic-creux depasse 600 $ parce que le compte est d'abord monte. La regle est le plancher a 400 $.

Non recommandes :

- `QRE_XAUUSD_london_2r.set`, magic 20261322 : doublon du Londres or. Le set demo garde la sortie 16:00 NY.
- `CANAL_SCALP_GRID_V2` x3, presets `CSG_V2_BTC_x3_2sem_A.set`, `_B.set`, `_C.set`, magics 20261311 a 20261313 : sur 1 000 $, aucune taille ne tient le plancher de 400 $.
- Elan BTC M15, Elan NAS H1, ReplisNAS NAS H1 : `DEPLOIEMENT.md` dit qu'ils ne passent pas la regle stricte 2024-2025-2026. Presets en `InpTradeEnabled=false`.

### 5. Installation MT5

1. Copier `QueuReplayEdge.mq5` dans `MQL5/Experts/Queu/` du terminal, et les presets dans `MQL5/Presets/`.
2. Ouvrir le fichier dans MetaEditor et compiler. Aucun compilateur n'etait disponible dans l'environnement qui a ecrit ce depot : la compilation sur le poste de Jeremy est la premiere verification.
3. Un graphique par preset. Le code lit le M1 du symbole du graphique.
4. Attacher l'EA, charger le `.set`, verifier magic, mode, lot, `InpTradeEnabled=false`, `InpEquityStopUSD=400`, `InpCloseAllOnStop=true`.
5. Verifier le nom exact du symbole sur le compte PU Prime. Le depot utilise `BTCUSD` et `NAS100.s`. Il n'a pas de releve PU Prime pour XAUUSD ni GER40 : le suffixe eventuel se lit dans la fenetre des symboles, il n'est pas dans le depot. Lire aussi le pas de lot, le volume minimum, le spread et la marge.
6. Compte demo en USD. Sur un compte CAD, 1 000 et 400 ne correspondent plus a cette etude.
7. Strategy Tester : un preset, le symbole du compte, `InpTradeEnabled=true` seulement dans le testeur. L'horloge du testeur passe par `ServerToGmt`, pas par `TimeGMT()`.
8. Apres la checklist, et seulement sur la demo, passer `InpTradeEnabled=true` sur les graphiques retenus.

Checklist avant lancement :

- Compte demo USD, environ 1 000.
- Les 9 presets, pas le Londres 2R, pas les grilles x3.
- GER40 a 0,10.
- Magics 20261321, 20261323 a 20261330, tous differents.
- `InpTradeEnabled=false` tant que symboles, spread et marge ne sont pas lus.
- `InpCloseAllOnStop=true`.
- Journal : pas de `historique M1 absent` ni de `trou d'historique`.

A regarder chaque jour :

- Equite du compte, au-dessus de 400.
- Positions et ordres : un magic par graphique, pas de position orpheline apres l'heure de sortie.
- Journal Experts : `arret equite`, `stop refuse`, `ordre refuse`, `trou d'historique`.
- Si l'arret de compte est ecrit, aucun de ces EA ne doit rouvrir.

### 6. Regles si le code change

- Garder `InpTradeEnabled=false` par defaut et dans chaque `.set`.
- Garder `InpEquityStopUSD=400` et `InpCloseAllOnStop=true`.
- Un magic unique par preset. Ne pas reutiliser 20261321 a 20261333.
- Pas de lookahead : le signal se lit sur une bougie close, l'entree vient apres.
- Choisir sur 2025, confirmer sur 2026, stress spread x1,5, et 2024 quand le fichier existe.
- Toute modification de l'EA se reporte dans le backtest Python correspondant. `tools/verif_qre_presets.py` rejoue les presets d'origine. `tools/verif_qre_float.py` mesure le flottant. `tools/verif_qre_buckets.py` et `tools/verif_qre_holidays.py` couvrent week-end et feries. Les modes 5 et 6 sont rejoues par `tools/serie3_strategies.py` et `tools/serie3_ajout_float.py`.
- Bugs deja corriges, a ne pas reintroduire : `NyOffset` positif ; seaux civils qui bloquent le samedi ; feries et fins de seance traitees comme un historique manquant ; minutes plates Dukascopy des heures fermees laissees dans le backtest ; sortie seulement en memoire, perdue au redemarrage ; sortie de seance comparee seulement a l'heure du jour, donc une position de la veille restait ouverte ; arret enregistre sans numero de compte ; demarrage tardif qui rejouait les barres M1 depuis le debut de seance et entrait apres une cassure deja faite. Le 31 decembre 2026, le Londres BTC a vendu a 14:53 ET a 49309,17, alors que le backtest vendait a 49940,55 a 10:52. Les stops Londres or et semaine or etaient reposes. Correctif : modes 0, 3, 5 et 6 ignorent une cassure close avant le demarrage et verrouillent le jour ; le Donchian n'entre pas plus de 15 minutes apres l'ouverture du jour. Les outils `tools/verif_qre_*.py` rejouent une marche continue depuis le debut de seance : ils n'ont pas a changer.

L'instruction plus haut interdit d'activer le trading reel hors testeur. `DEPLOIEMENT.md` autorise la demo seulement apres verification des symboles. Ne pas activer un compte live.

### Modes BTC agressifs, hors du set demo de 9

Recherche sur l'export PU Prime BTCUSD de Jeremy : spread 17,03 USD, swap -20 %/an sur les achats. Compte de reference 1 000 USD. Ces chiffres ne remplacent pas le set demo de 9 presets.

| Mode | Preset | Magic | Reglage | Trades | 2024 | 2025 | 2026 | Min flottant | Stress x1,5 | Recolte 500 vers 750 |
|---|---|---:|---|---|---|---|---|---|---|---|
| 7 | `QRE_BTCUSD_asia_brk.set` | 20261331 | M15, risque 6 %, plafond 1,50 | 648, 45,8 % gagnants | +1 372 $ | +3 391 $ | +4 944 $ | 825 $, pire annee 725 $ | +6 405 $, min 804 $ | 90,2 % |
| 8 | `QRE_BTCUSD_supertrend_d1.set` | 20261332 | ATR 10 x 3,0, risque 10 %, plafond 2,00 | 27, 44,4 % | +1 096 $ | +138 $ | +2 089 $ | 913 $, pire annee 777 $ | +3 315 $, min 913 $ | 75,8 % |
| 9 | `QRE_BTCUSD_nr4_trail_h4.set` | 20261333 | H4 NR4, risque 6 %, plafond 1,50 | 266, 33,8 % | +1 355 $ | +1 732 $ | +520 $ | 934 $, pire annee 678 $ | +3 480 $ | 75,2 % |

Le mode 8 fait aussi +2 788 $ sur 2020-2023.

Les trois ensemble sur un seul compte de 1 000 USD, calcules sur l'equite partagee comme le fait l'EA (verifie le 1er janvier 2027) :
- Avec un depart a 1 000 USD au debut de chaque mois, de janvier 2024 a octobre 2026 (34 departs), les presets d'origine 6 % / 10 % / 6 % atteignent le plancher de 400 USD dans 6 departs sur 34. Avec 6 % / 10 % / 5 %, c'est 4 departs sur 34.
- Avec les presets prudents 4 % / 8 % / 4 %, le compte reste au-dessus de 557 USD sur les 34 departs, et juste au-dessus de 500 USD avec un spread 1,5 fois plus large.
- En continu de 2024 a 2026, les presets prudents font +37 252 USD en 940 trades (398 gagnants, 542 perdants), avec un minimum flottant de 913,50 USD, un sommet de 52 594 USD et un drawdown maximal de 60,5 % depuis un sommet.
- Pour les trois modes ensemble, utiliser `MQL5/Presets/QRE_BTCUSD_asia_brk_shared_prudent.set`, `MQL5/Presets/QRE_BTCUSD_supertrend_d1_shared_prudent.set` et `MQL5/Presets/QRE_BTCUSD_nr4_trail_h4_shared_prudent.set`. Ils partagent les magic numbers des presets d'origine : ne charger qu'une variante par mode.
- Ces simulations ne comprennent que les trois modes BTC, pas les autres EA du meme compte. Les grilles a stop de panier ont toutes casse le plancher de 400 USD.

Le risque en % atteint le plafond de lot si le solde demo est grand. Tester sur une demo de 1 000 USD, ou baisser `InpMaxLots`. `InpTradeEnabled=false` par defaut.

### 7. Limites

- Aucun compilateur MQL5 n'etait disponible dans l'environnement qui a ecrit ce depot. Jeremy a compile le correctif de demarrage tardif : 0 erreur, 0 avertissement, et l'EA tourne sur sa demo PU Prime.
- Or et GER40 sont des donnees Dukascopy, indicatives. Ce n'est pas le spread du compte.
- BTC 2024 du preset NR4 est Binance, pas PU Prime.
- Marge, levier et spread PU Prime doivent etre lus sur le compte avant d'activer le trading. Les marges de `DEPLOIEMENT.md` sont des estimations au dernier prix des fichiers, levier 1:100.
- Les modes 5 et 6 n'ont pas de stop broker, comme leur backtest.
