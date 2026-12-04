# Instructions pour Claude Code — dépôt Queu

- L'utilisateur parle français et n'est pas développeur : réponds en français simple.
- EA MQL5 dans `MQL5/`, outils Python (bibliothèque standard) dans `tools/`.
- Code source : commentaires en français **sans accents** (compatibilité MetaEditor et CSV).
- Avant tout commit qui touche `VModel22Hardened.mq5`, `VModelBTC.mq5`, `VModelGold.mq5` ou `tools/vmodel22_*.py` :
  `python -m pytest tools/tests/test_vmodel22.py -q` et `python tools/check_mql5_syntax.py`.
- Les EA V MODEL (NAS100, BTC et or) et `tools/vmodel22_sim.py` doivent rester **identiques en logique** :
  toute modification de l'un se reporte dans les autres (BTC = `btc_params()` / `--asset btc`, or = `gold_params()` / `--asset gold`).
- Ne jamais activer le trading réel (`InpTradeEnabled=true`) hors testeur de stratégie.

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

FVG Liquidity Engine NAS100 (`FvgLiquidityEngine.mq5`, FVG M15 + liquidite + structure H1, score 0-100, 5 confluences) :
suivre **`docs/MISSION_CLAUDE_CODE_FVGLE.md`** (fichier autonome) ; analyse `tools/fvgle_analyze.py` ;
tests : `python -m pytest tools/tests/test_fvgle.py -q`.

Quant Markov Floor (`tools/markov_floor/`, Python, marches Polymarket BTC Up/Down 5 min, AUCUN ordre reel) :
suivre **`docs/MISSION_CLAUDE_CODE_MARKOV_FLOOR.md`** (fichier autonome) ;
tests : `python -m pytest tools/tests/test_markov_floor.py -q`.
