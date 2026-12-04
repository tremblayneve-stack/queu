# Mission pour Claude Code — FVG Liquidity Engine NAS100 (poste Windows avec MetaTrader 5)

Ce fichier est **autonome**. Il est destiné à Claude Code, lancé sur
l'ordinateur de l'utilisateur, où MetaTrader 5 (PU Prime) est installé.
Explication complète de la stratégie : `docs/FvgLiquidityEngine.md`.

Le robot est indépendant des autres :

- magic 20261210 ;
- fichiers `FVGLE_*` ;
- variables globales `FVGLE_*`.

**L'EA n'a jamais été compilé.** C'est ta première tâche.

---

## 0. Règles non négociables

1. **Jamais de trading réel.**
   - Ne mets jamais `InpTradeEnabled=true` sur un graphique de compte réel.
   - Le testeur, oui. Un compte démo, seulement si l'utilisateur le demande
     explicitement.
2. **Les réglages par défaut sont pré-enregistrés.**
   - N'en change aucun avant la fin de l'étape 4.
   - Pas d'optimisation.
   - Toute variante va dans une **copie** du preset, en le disant.
3. **Sauvegarde avant d'écraser** quoi que ce soit dans le dossier de données MT5.
4. Une correction de compilation **ne doit pas changer la logique**. Si une
   correction de logique est nécessaire :
   - décris-la dans le compte rendu ;
   - lance `python -m pytest tools/tests/test_fvgle.py -q` ;
   - lance `python tools/check_mql5_syntax.py`.
5. Branche : `claude/vmodel-v22-hardened-mql5-3mev69`. Commits en français.
   Résultats dans `docs/REGISTRE_VERIFICATIONS.md`, nouvelle section, avec
   PROUVÉ / NON PROUVÉ / PROUVÉ QUE NON.
6. Rends compte **en français simple**.
   - Chiffres avec intervalles de confiance.
   - Jamais un résultat non significatif présenté comme une preuve.
7. Si une étape bloque et que tu ne peux pas la contourner proprement, arrête
   et explique.

---

## 1. Compiler

1. Copie `MQL5/Experts/Queu/FvgLiquidityEngine.mq5` dans
   `<données MT5>\MQL5\Experts\Queu\`, et le preset
   `MQL5/Presets/FvgLiquidityEngine_NAS100_M5.set` dans
   `<données MT5>\MQL5\Presets\`.
2. Compile avec MetaEditor en ligne de commande, comme pour les autres robots
   (`metaeditor64.exe /compile:... /log`).
3. **0 erreur exigée.** Les avertissements sont à lister, et à corriger s'ils
   révèlent un vrai problème (conversion de type perdant des données, variable
   non initialisée).

## 2. Contrôle visuel (10 minutes)

Testeur en mode visuel, `NAS100.s` M5, une semaine récente, preset par défaut. Vérifie :

- les rectangles FVG apparaissent après la **clôture** de la 3e bougie, jamais
  avant ;
- les lignes de liquidité (PDH/PDL, Asie, Londres, equal highs/lows) sont aux
  bons prix ;
- le biais H1 s'affiche ;
- `FVGLE_NAS100.s_decisions.csv` contient des CONTACT et des REJET avec des
  raisons lisibles ;
- l'heure NY des lignes est juste : une ouverture de NY à 09:30 doit tomber
  sur 16:30 serveur.

Fais une capture d'écran.

## 3. La mesure principale (une seule passe, réglages par défaut)

- `NAS100.s`, M5, **ticks réels**, du 2025.01.02 au 2026.11.27.
- Dépôt 10 000, preset par défaut (signaux seulement).
- Puis :

```
python tools/fvgle_analyze.py --shadow "<Common\Files>\FVGLE_NAS100.s_shadow.csv" ^
    --decisions "<Common\Files>\FVGLE_NAS100.s_decisions.csv" ^
    --split-date 2026.01.01 --out docs/resultats/fvgle_nas100.md
```

(vide ou renomme les fichiers `FVGLE_*` dans Common\Files avant la passe : le
robot ajoute à la suite)

À rapporter :

- **Section 1 :**
  - TOUCH contre HASARD ;
  - OK contre HASARD ;
  - écart **apparié heure + sens** et son IC.
- **Section 2 :** quels critères C1..C5 sont UTILES (IC à 99 %).
- **Section 3 :** le score et le nombre de confluences sont-ils croissants ?
- **Section 5 :** ce qui tient en sélection (2025) **et** en confirmation (2026).
- **Section 6 :** le nombre de trades nécessaires.

Rappel : ces 23 mois ont déjà servi à mesurer d'autres idées de FVG (registre,
sections 6 et 7, aucun avantage). Un résultat positif ici reste **suspect**
jusqu'à l'étape 4.

## 4. Confirmation sur d'autres indices (mêmes réglages, aucun changement)

1. Repère chez PU Prime les noms exacts de l'US500, du US30 et du GER40 (et
   leurs suffixes, ex. `.s`).
2. Pour chacun, même passe que l'étape 3.
   - Avant de lancer : vérifie que `InpAlignedShiftH=7` reste juste (heure
     serveur).
   - Le GER40 ouvre à 03:00 NY. Avec `InpNYFirst2hOnly=true`, il est mesuré à
     l'ouverture de NY, ce qui est voulu : même règle partout.
3. Tableau récapitulatif, avec une ligne par indice :
   - n ;
   - écart TOUCH − HASARD ;
   - écart OK − HASARD ;
   - leurs IC.

**Verdict :**

- **Avantage** : seulement si OK (ou TOUCH) bat le hasard sur le NAS100 en
  confirmation **et** sur au moins deux des trois autres indices, dans le même
  sens.
- **Absence d'avantage** : si l'écart est nul partout, écris-le clairement.

## 5. Contrôle de l'exécution (seulement si l'étape 4 est positive)

- Copie du preset avec `InpTradeEnabled=true`, **dans le testeur seulement**,
  NAS100 2026.
- Vérifie dans `FVGLE_NAS100.s_trades.csv` et le journal :
  - les partiels à 1 R et 2 R ;
  - le break-even après TP1 ;
  - le trail ;
  - la sortie à 16:50 NY ;
  - la pause après 3 pertes consécutives.
- Puis : `python tools/fvgle_analyze.py --trades ...`.
- Compare l'espérance des trades à celle des trades fictifs OK. Un gros écart
  signale un bug de gestion ou un effet de la gestion à mesurer séparément.

## 6. Compte rendu

1. Section « FVG Liquidity Engine » dans `docs/REGISTRE_VERIFICATIONS.md`.
2. Rapports dans `docs/resultats/`.
3. Commit, push.
4. Résumé en français simple pour l'utilisateur :
   - y a-t-il un avantage, oui ou non ;
   - avec quelle certitude ;
   - que faire ensuite.
