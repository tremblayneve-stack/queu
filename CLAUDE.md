# Instructions pour Claude Code — dépôt Queu

- L'utilisateur parle français et n'est pas développeur : réponds en français simple.
- EA MQL5 dans `MQL5/`, outils Python (bibliothèque standard) dans `tools/`.
- Code source : commentaires en français **sans accents** (compatibilité MetaEditor et CSV).
- Avant tout commit qui touche `VModel22Hardened.mq5`, `VModelBTC.mq5` ou `tools/vmodel22_*.py` :
  `python -m pytest tools/tests/test_vmodel22.py -q` et `python tools/check_mql5_syntax.py`.
- Les EA V MODEL (NAS100 et BTC) et `tools/vmodel22_sim.py` doivent rester **identiques en logique** :
  toute modification de l'un se reporte dans les autres (BTC = `btc_params()` / `--asset btc`).
- Ne jamais activer le trading réel (`InpTradeEnabled=true`) hors testeur de stratégie.

## Mission en cours

Compiler, backtester et analyser V MODEL v2.3 (mode retour au canal par defaut) sur le poste Windows de l'utilisateur :
suivre **`docs/MISSION_CLAUDE_CODE_VMODEL22.md`** étape par étape.

Version BTC (`VModelBTC.mq5`, retour au canal M5, distances en ATR, 24/7) :
suivre **`docs/MISSION_CLAUDE_CODE_VMODEL_BTC.md`** (fichier autonome).
