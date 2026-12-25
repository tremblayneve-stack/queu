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
