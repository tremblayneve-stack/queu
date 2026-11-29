# Instructions pour Claude Code — dépôt Queu

- L'utilisateur parle français et n'est pas développeur : réponds en français simple.
- EA MQL5 dans `MQL5/`, outils Python (bibliothèque standard) dans `tools/`.
- Code source : commentaires en français **sans accents** (compatibilité MetaEditor et CSV).
- Avant tout commit qui touche `VModel22Hardened.mq5` ou `tools/vmodel22_*.py` :
  `python -m pytest tools/tests/test_vmodel22.py -q` et `python tools/check_mql5_syntax.py`.
- L'EA V MODEL et `tools/vmodel22_sim.py` doivent rester **identiques en logique** :
  toute modification de l'un se reporte dans l'autre.
- Ne jamais activer le trading réel (`InpTradeEnabled=true`) hors testeur de stratégie.

## Mission en cours

Compiler, backtester et analyser V MODEL v2.3 (mode retour au canal par defaut) sur le poste Windows de l'utilisateur :
suivre **`docs/MISSION_CLAUDE_CODE_VMODEL22.md`** étape par étape.
