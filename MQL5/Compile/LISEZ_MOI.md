# Les binaires compiles, et les deux qui tournent vraiment

`.gitignore` ignore les `*.ex5`. Ceux-ci sont ajoutes de force, a la demande de
l utilisateur, pour que tout soit au meme endroit. Un `.ex5` ne se lit pas : la
verite est dans le `.mq5` correspondant, sous `MQL5/Experts/`.

## Ce qui tourne en ce moment sur le compte demo

| binaire | symbole | graphique | magique | reglages |
|---|---|---|---|---|
| `CANAL_SCALP_GRID_V2_EN_SERVICE.ex5` | BTCUSD | M1 | 970600 | `docs/donnees/csg_v2_demo.set` |
| `FvgLiquidityEngine_EN_SERVICE.ex5` | NAS100.s | M5 | 20261210 | `docs/donnees/fvgle_demo.set` |

Ce sont les deux fichiers que le terminal charge reellement, copies depuis
`C:\MT5_Demo2\MQL5\Experts\` sans y toucher. Les `.set` a cote sont lus en
LECTURE SEULE dans `chart01.chr` et `chart02.chr`.

Attention sur le FVGLE : `InpTradeEnabled=true` et `InpRiskPct=0.5`. Ce robot est
refute (section 46 : 20 cellules, 2 fenetres, 0 positive ; section 64 : la navette
aussi) et il trade quand meme. C est un choix de l utilisateur, pas un oubli.

## Ce que j ai compile le 16 decembre, et qui ne tourne nulle part

| binaire | source | etat |
|---|---|---|
| `CANAL_SCALP_GRID_V2_avec_panneau.ex5` | `Crib/CANAL_SCALP_GRID_V2.mq5` | pret, PAS encore pose sur le 399 |
| `CanalContact.ex5` | `Queu/CanalContact.mq5` | au banc, sections 65 et 68 |
| `RsiSuiviH4.ex5` | `Queu/RsiSuiviH4.mq5` | compile, jamais teste au banc |
| `FundingExtremeBTC.ex5` | `Queu/FundingExtremeBTC.mq5` | compile, 1 avertissement, jamais teste |
| `CANAL_SCALP_GRID_V2_EPURE.ex5` | `Crib/CANAL_SCALP_GRID_V2_EPURE.mq5` | compile, jamais teste |

`CANAL_SCALP_GRID_V2_avec_panneau.ex5` est la version EN SERVICE plus le panneau
de P&L par panier (`InpPanneau`, `InpPanneauX/Y/Taille`). Elle ne peut pas
remplacer celle du 399 tant que MT5 tourne : le terminal tient le fichier ouvert.

## Deux choses a ne pas oublier

- Deux installs ne produisent pas le meme binaire pour la meme source : la V2
  fait 93 Ko compilee sur Demo5 et la version en service en fait 88. **Un banc,
  un binaire, toute la batterie rejouee dessus.**
- `CanalContact` demarre avec `InpTradeEnabled=false` : au testeur, ca veut dire
  **zero ordre** et un rapport vide. Les 8 cellules du banc le forcent a `true`.
