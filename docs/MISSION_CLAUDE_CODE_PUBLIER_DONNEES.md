# Mission pour Claude Code -- publier sur GitHub les donnees dont le Claude du cloud a besoin

Ce fichier est **autonome**. Poste Windows de l utilisateur (MetaTrader 5, PU Prime).
But : le Claude qui travaille dans le cloud n a ni MetaTrader ni les prix PU Prime. Pour calibrer son
simulateur de la grille (`tools/csg_sim.py`, registre section 30) et verifier CanalContact / RSI H4 sur les
vrais prix du courtier, il lui faut les 3 fichiers ci-dessous. **AUCUN ordre, rien a compiler pour trader.**

Tout va dans le dossier `docs/donnees/` (le `.gitignore` ignore `resultats/**/*.csv`, pas ce dossier).
Branche : `claude/vmodel-v22-hardened-mql5-3mev69` (git pull d abord).

## 1. Les reglages EXACTS de la grille qui tourne en demo

Dans le terminal ou `CANAL_SCALP_GRID_V2` tourne : clic droit sur le graphique -> Experts -> Proprietes ->
onglet **Parametres** -> **Enregistrer** -> `docs/donnees/csg_v2_demo.set`.
(Ou lire le `.chr` du graphique avec `python tools/lit_reglages_graphique.py` s il est plus simple.)
NE PAS toucher au robot, ne pas le redemarrer. Noter aussi dans le message de commit : le symbole,
l unite du graphique et depuis quand ces reglages sont en place.

## 2. Les bougies BTCUSD de PU Prime, 2025.01.01 -> aujourd hui

Toujours avec `C:\MT5_Demo3` (jamais `C:\MT5_Demo2`) :

```powershell
python tools\export_m5.py --tf M1 --gzip --du 2025-01-01 --au <date du jour> --symboles BTCUSD --sortie docs\donnees
```

Lire la ligne affichee :
- si l historique M1 commence vers le 2025.01.01 : garder `docs\donnees\BTCUSD_M1.csv.gz` ;
- s il commence plus tard (« ATTENTION : l historique commence ... ») : le garder QUAND MEME, et faire aussi
  `python tools\export_m5.py --tf M5 --gzip --du 2025-01-01 --au <date du jour> --symboles BTCUSD --sortie docs\donnees`.

Taille attendue : environ 8 a 15 Mo par fichier .gz. Si un fichier depasse 90 Mo, ne PAS le pousser (limite
GitHub) : le couper par annee (`--du 2025-01-01 --au 2026-01-01`, puis 2026) et renommer chaque morceau.

## 3. L historique des trades de la grille (pour rejouer les vrais SL panier)

Dans le terminal ou la V2 a tourne : script **lecture seule** `MQL5/Scripts/Queu/ExportDealsCSG.mq5`
(le copier dans `MQL5\Scripts\Queu\`, compiler, le glisser sur un graphique, `InpJours` = 365). Il ecrit
`MQL5\Files\deals_csg.csv` -> copier dans `docs/donnees/deals_csg.csv`.
Ce fichier contient l historique des trades du compte (aucun mot de passe). Si le depot GitHub est PUBLIC,
le dire a l utilisateur et lui demander son accord avant de pousser ce fichier.

## 4. Publier

```powershell
git add docs/donnees
git commit -m "Donnees pour le Claude du cloud : reglages de la grille en demo, bougies BTCUSD PU Prime, historique des trades"
git push -u origin claude/vmodel-v22-hardened-mql5-3mev69
```

Dire a l utilisateur ce qui a ete pousse (noms, tailles, premiere et derniere date des bougies) et ce qui
manque. Ne rien interpreter : l analyse est faite par le Claude du cloud.

## Interdits

- Modifier, arreter ou redemarrer le robot qui tourne.
- `InpTradeEnabled=true` ou tout ordre.
- Utiliser `C:\MT5_Demo2` pour l export.
- Pousser un fichier de plus de 90 Mo.
