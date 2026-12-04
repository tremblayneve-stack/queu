# Mission pour Claude Code (poste Windows avec MetaTrader 5)

Ce fichier est destiné à **Claude Code, lancé sur l'ordinateur de l'utilisateur**,
où MetaTrader 5 est installé et connecté au compte PU Prime. Il explique tout le
projet, ce qui a déjà été fait, ce qui reste à faire et comment le faire, étape
par étape.

Le travail précédent a été fait dans un conteneur Linux sans MetaTrader : rien
de ce qui touche MT5 n'a pu être exécuté. **L'EA n'a jamais été compilé.**
C'est ta première tâche.

---

Une mission sœur, autonome, existe pour le BTC : `docs/MISSION_CLAUDE_CODE_VMODEL_BTC.md`.

## 0. Règles non négociables

1. **Jamais de trading réel.** Ne mets jamais `InpTradeEnabled=true` sur un
   graphique de compte réel. Le testeur de stratégie, oui. Un compte démo,
   seulement si l'utilisateur le demande explicitement.
2. **Ne modifie pas les paramètres de risque par défaut** (`InpRiskPct`,
   `InpDailyLossPct`, `InpMaxTradesDay`…) dans l'EA ou le preset. Tu peux en
   tester d'autres dans des copies de preset, en le disant.
3. **Sauvegarde avant d'écraser** quoi que ce soit dans le dossier de données
   MT5 (copie horodatée du fichier existant).
4. **Toute correction de logique dans l'EA doit être reportée dans
   `tools/vmodel22_sim.py`** (et inversement), puis les tests relancés. Les deux
   implémentations doivent rester identiques : c'est la garantie anti-bug du projet.
5. Travaille sur la branche `claude/vmodel-v22-hardened-mql5-3mev69`. Commits en
   français, petits et explicites. Ne pousse pas sur une autre branche.
6. Rends compte à l'utilisateur **en français simple** : il n'est pas
   développeur. Pas de jargon sans explication. Chiffres avec intervalles de
   confiance. Ne présente jamais un résultat non significatif comme une preuve.
7. Si une étape échoue et que tu ne peux pas la contourner proprement, arrête
   et explique ce qui bloque plutôt que d'improviser.

---

## 1. Le projet en bref

Dépôt GitHub `tremblayneve-stack/queu`, branche
`claude/vmodel-v22-hardened-mql5-3mev69`, pull request n° 1.

**V MODEL v2.3 Hardened** est un EA MQL5 pour **NAS100.s (PU Prime), graphique
M5, session de New York**, avec deux modes (`InpMode`).

**Mode RETOUR AU CANAL (défaut, c'est l'idée de l'utilisateur)** — peu importe
la tendance :

1. Un canal de régression linéaire (clôtures **M5** par défaut, 160 bougies =
   échelon 8N de la chaîne N/2N/4N/8N du moteur 2 de `QueuBreakoutEA`, bandes
   ± 2 dispersions). Le timeframe du canal est libre (`InpRegTF`) : M5, M10, M15…
2. Prix qui clôture **sous** le canal + FVG (n'importe quel type) qui est
   **≥ 50 % sous le canal** (chemin A) **ou** que le prix travaille pendant
   qu'il est hors du canal (chemin B) → **setup ACHAT armé**. Inverse au-dessus
   du canal → VENTE.
3. **Entrée** à la clôture de la première bougie M5 qui **revient dans le canal**
   (dans les 120 min), si fenêtre 10:00–15:00 NY, pas d'annonce, protections OK.
4. SL sous le plus bas depuis l'armement (20 à 42 pts). TP1 = **droite** du
   canal (30 %, puis break-even), TP2 = **bande opposée** (30 %), le reste en
   trailing. Fermeture forcée à 16:25 NY.

**Mode CONTINUATION (spécification v2.2 d'origine)** : scores de tendance sur
6 timeframes, armement au premier touch d'un FVG neuf dans le sens de la
tendance, 2 confirmations M5, TP 2,2R / 3,5R / liquidité. Conservé pour
comparer.

**Mode par défaut : signaux seulement** (`InpTradeEnabled=false`).

### Mesure intégrée (le cœur du travail quantitatif)

L'EA écrit trois CSV dans le dossier **commun** de MT5
(`%APPDATA%\MetaQuotes\Terminal\Common\Files\`) :

| Fichier | Contenu |
|---|---|
| `VMODEL22_decisions.csv` | une ligne par décision (armement, refus avec code, confirmation, entrée, sortie…) |
| `VMODEL22_shadow.csv` | **trades fictifs**, suivis avec une règle fixe (+2,2R / −1R / 24 bougies). Mode retour : chaque retour du prix dans le canal, avec ou sans FVG (`OK`, `SANS_FVG`, ou motif de refus). Mode continuation : chaque touch de FVG neuf, armé ou refusé. Plus des lignes `HASARD` (entrées au hasard, même règle) comme référence |
| `VMODEL22_trades.csv` | trades réels (vides en mode signaux) |

Les trades fictifs permettent de mesurer la **valeur de chaque filtre** (les
cas refusés auraient-ils fait mieux ou moins bien ?) et de comparer la
stratégie au **hasard** aux mêmes heures.

### Fichiers

| Chemin | Rôle |
|---|---|
| `MQL5/Experts/Queu/VModel22Hardened.mq5` | l'EA (autonome, seule dépendance `Trade/Trade.mqh`) |
| `MQL5/Presets/VModel22_NAS100_M5.set` | réglages par défaut |
| `tools/vmodel22_sim.py` | copie Python de la logique de l'EA ; écrit les mêmes 3 CSV |
| `tools/vmodel22_analyze.py` | rapport d'analyse (edge vs hasard, valeur des filtres, variables, taille d'échantillon) |
| `tools/vmodel22_export_mt5.py` | export des bougies M1 depuis MT5 (paquet Python `MetaTrader5`) |
| `tools/tests/test_vmodel22.py` | 33 tests (dont cohérence EA ↔ simulateur) |
| `tools/check_mql5_syntax.py` | contrôle de structure des sources MQL5 |
| `docs/VModel22Hardened.md` | documentation de l'EA et choix d'interprétation |
| `docs/VModel22_resultats_simulation.md` | constats sur données synthétiques |
| `docs/VMODEL22_news_exemple.csv` | format du fichier d'annonces |
| `MQL5/Experts/Queu/QueuBreakoutEA.mq5` + `MQL5/Include/Queu/Regression.mqh` | l'ancien EA dont vient la chaîne de régressions (moteur 2) |

### Ce que les simulations ont déjà montré (données synthétiques)

- La chaîne de mesure est fiable, pour les deux modes : pas d'edge détecté sur
  un marché aléatoire (contrôle négatif), edge détecté quand il en existe un
  (tendances pour la continuation, retour à la moyenne pour le retour au canal).
- **Mode retour** : 250 à 360 trades par an ; gagne si le prix revient vers sa
  moyenne, **perd quand le marché tend** avec un canal M15 (−0,22 R par trade) ; avec le canal M5
  (défaut), les objectifs sont plus proches et il ne perd plus en tendance
  (détails : `docs/VModel22_resultats_simulation.md`). La vraie
  question pour le NAS100 est donc : revient-il plus souvent dans son canal
  qu'il ne s'en échappe ?
- **Mode continuation** : très peu de trades (3 à 9 par an).
- La règle d'âge « brûle » 61 % des FVG ; l'option
  `InpYoungTouchConsumes=false` multiplie les trades par 9.
- Le filtre canal de régression divise les trades par deux ; son effet sur le
  résultat ne peut être jugé que sur données réelles.
- La limite de perte journalière (2,8 % = 17,5 R) n'est jamais atteignable avec
  7 trades maximum à 0,16 %.
- Les IC doivent être calculés par **bootstrap par jour** (les trades d'une
  même journée ne sont pas indépendants) : c'est ce que fait l'analyseur.

---

## 2. Préparation du poste

1. **Récupérer le code**

   ```powershell
   git clone https://github.com/tremblayneve-stack/queu.git   # si absent
   cd queu
   git fetch origin
   git checkout claude/vmodel-v22-hardened-mql5-3mev69
   git pull
   ```

2. **Python 3 (64 bits)** : vérifier `python --version`. Installer les paquets :

   ```powershell
   python -m pip install MetaTrader5 pytest
   ```

3. **Tests de base** (doivent tous passer avant de toucher à MT5) :

   ```powershell
   python -m pytest tools/tests/test_vmodel22.py -q
   python tools/check_mql5_syntax.py
   ```

4. **Localiser MetaTrader 5**
   - Exécutables : en général `C:\Program Files\MetaTrader 5\` ou
     `C:\Program Files\PU Prime MT5 Terminal\` (`terminal64.exe`,
     `metaeditor64.exe`). Cherche-les si besoin.
   - **Dossier de données** : `%APPDATA%\MetaQuotes\Terminal\<identifiant>\`
     (le sous-dossier contenant `MQL5\`). S'il y en a plusieurs, prends celui
     dont `origin.txt` pointe vers l'installation PU Prime, ou demande à
     l'utilisateur.
   - **Dossier commun** : `%APPDATA%\MetaQuotes\Terminal\Common\Files\`.

5. **Copier les fichiers dans MT5** (sauvegarde d'abord si un fichier existe) :

   | Source (dépôt) | Destination (dossier de données) |
   |---|---|
   | `MQL5/Experts/Queu/VModel22Hardened.mq5` | `MQL5\Experts\Queu\` |
   | `MQL5/Presets/VModel22_NAS100_M5.set` | `MQL5\Presets\` **et** `MQL5\Profiles\Tester\` |

6. **Fichier d'annonces** : copier `docs/VMODEL22_news_exemple.csv` vers
   `Common\Files\VMODEL22_news.csv`. Pour un backtest sur une année passée, il
   faut y mettre les vraies dates des annonces majeures de la période (FOMC,
   CPI, NFP) en **heure de New York**, au format `AAAA.MM.JJ HH:MM;3;libellé`.
   Sources : federalreserve.gov (FOMC), bls.gov (CPI, emploi). Si tu ne peux
   pas les obtenir de façon fiable, dis-le et lance les backtests avec
   `InpNewsFilter=false`, en le notant dans le rapport.

---

## 3. Étape 1 : compiler l'EA

```powershell
& "<chemin>\metaeditor64.exe" /compile:"<dossier de données>\MQL5\Experts\Queu\VModel22Hardened.mq5" /log:"<dossier de données>\compile_vm22.log"
```

- Le journal est en **UTF-16** : le lire avec
  `Get-Content -Encoding Unicode <log>`.
- Succès = `0 errors` et un fichier `VModel22Hardened.ex5` à côté du `.mq5`.
- **Corrige les erreurs dans le fichier du dépôt**, recopie-le, recompile, et
  ainsi de suite jusqu'à 0 erreur. Traite aussi les avertissements qui
  signalent un vrai problème (conversion avec perte, variable non initialisée).
- Points qui n'ont jamais été vérifiés par un compilateur, à surveiller :
  copies de structures contenant des `string` (`g_shadow[w] = g_shadow[k]`) ;
  `DEAL_FEE` ; `g_trade.SetTypeFillingBySymbol` ; arithmétique `datetime`
  (`t + (datetime)n`) ; `MathMax` sur des `long` ; constantes hexadécimales
  `uint` du hachage `fmix32`.
- Si une correction change la **logique** (et pas seulement la syntaxe),
  reporte-la dans `tools/vmodel22_sim.py` et relance les tests.
- Commit : « Corrige la compilation de VModel22Hardened ».

---

## 4. Étape 2 : premier contrôle visuel (5 minutes)

Ouvre MT5, attache l'EA à un graphique **NAS100.s M5** (compte démo ou réel,
mode signaux, `InpTradeEnabled=false`), puis vérifie avec l'utilisateur ou par
capture d'écran :

- l'**heure NY** affichée par le tableau de bord est la bonne (comparer à
  l'heure réelle de New York) ; sinon, régler `InpTimeMode` / `InpAlignedShiftH` ;
- les six timeframes ont un score (pas « n/d ») après quelques minutes ;
- l'onglet Experts montre le message de démarrage avec `params <empreinte>`.

Retire ensuite l'EA du graphique.

---

## 5. Étape 3 : backtests

### 5.1 Préparer

- **Ferme le terminal MT5** (sinon le fichier de configuration est ignoré).
- **Supprime ou déplace** les anciens `VMODEL22_*.csv` du dossier commun : les
  CSV sont écrits en **ajout**.
- Choisis la période : **au moins 12 mois**, idéalement 24, se terminant le
  mois dernier. Note les dates exactes.

### 5.2 Fichier de configuration du testeur

Crée `tester_vm22.ini` (ANSI ou UTF-16) :

```ini
[Tester]
Expert=Queu\VModel22Hardened
ExpertParameters=VModel22_NAS100_M5.set
Symbol=NAS100.s
Period=M5
Model=4
Optimization=0
FromDate=2025.01.01
ToDate=2025.12.31
Deposit=10000
Currency=USD
Leverage=100
Report=reports\vm22_signaux
ReplaceReport=1
ShutdownTerminal=1
Visual=0
```

`Model=4` = « Chaque tick basé sur les ticks réels ». Si les ticks réels ne
sont pas disponibles sur toute la période, utilise `Model=1` (OHLC M1) et
dis-le dans le rapport.

Lancement :

```powershell
& "<chemin>\terminal64.exe" /config:"<chemin complet>\tester_vm22.ini"
```

Le terminal s'ouvre, teste, puis se ferme. Vérifie ensuite dans le dossier
commun que `VMODEL22_decisions.csv` et `VMODEL22_shadow.csv` existent et ne
sont pas vides. Le journal du testeur est dans
`<dossier de données>\Tester\logs\` (UTF-16).

Si les paramètres du preset ne semblent pas appliqués (vérifie l'empreinte
`params` dans les CSV et le journal), convertis le `.set` en UTF-16 LE et
relance.

### 5.3 Les trois passes à faire

Range les CSV de chaque passe dans un dossier séparé du dépôt
(`resultats/<date>_<nom>/`, **sans les commiter s'ils sont gros**, voir § 8).

| Passe | Réglages (copie du preset) | Pourquoi |
|---|---|---|
| A. **Retour au canal, signaux** | preset tel quel (`InpMode=0`) | **la passe principale** : idée de l'utilisateur ; le fichier shadow contient chaque retour dans le canal, avec ou sans FVG |
| B. **Retour au canal, trading simulé** | `InpTradeEnabled=true` (testeur uniquement) | vrais trades avec gestion (TP droite / bande, BE, trailing) |
| C. **Continuation, pour comparer** | `InpMode=1`, `InpRegFilterOn=false`, `InpYoungTouchConsumes=false` | l'ancienne logique, avec le maximum d'armements |
| D. **Canal M10** | passe A avec `InpRegTF=10` | l'utilisateur hésite entre M5 et M10 : comparer |
| E. (si le temps le permet) **Canal M15** | passe A avec `InpRegTF=15` | troisième point de comparaison ; en simulation, plus lent = objectifs plus loin et pertes en tendance |

Pour chaque passe : supprimer les anciens CSV, lancer, déplacer les CSV.

---

## 6. Étape 4 : parité EA ↔ simulateur

But : prouver que l'EA fait exactement ce que fait la copie Python testée.

1. MT5 ouvert et connecté. Exporter les bougies M1 de la **même période** :

   ```powershell
   python tools/vmodel22_export_mt5.py --symbol NAS100.s --from 2025-01-01 --to 2026-01-01 --out resultats\NAS100_M1.csv
   ```

   Le script affiche la valeur de `--point` à utiliser.

2. Rejouer la passe A dans le simulateur, avec le même fichier d'annonces :

   ```powershell
   python tools/vmodel22_sim.py run --m1 resultats\NAS100_M1.csv --point <valeur> --mode signals --strategy revert --news "%APPDATA%\MetaQuotes\Terminal\Common\Files\VMODEL22_news.csv" --out resultats\sim_A

   (`--strategy cont` pour comparer avec la passe C ; `--reg-tf 10` ou
   `--reg-tf 15` pour les passes D et E.)
   ```

3. Comparer :

   ```powershell
   python tools/vmodel22_sim.py compare resultats\<passe A>\VMODEL22_decisions.csv resultats\sim_A\VMODEL22_decisions.csv
   ```

**Interprétation.** Des différences sont attendues pendant les **deux
premières semaines** (initialisation des EMA et de l'ATR, fenêtre de 400
bougies de l'EA). Ignore cette période. Ensuite, la concordance sur `ARM`
devrait dépasser 90 %. En dessous :

- prends 3 ou 4 désaccords, regarde les lignes des deux journaux (scores,
  raison), et trouve laquelle des deux implémentations s'écarte de la
  spécification (`docs/VModel22Hardened.md`) ;
- corrige-la, reporte la correction dans l'autre si besoin, relance les tests ;
- écarts déjà connus et acceptés (détail en tête de `vmodel22_sim.py`) :
  structure incrémentale contre fenêtre de 400 bougies, chemin intra-bougie M1
  pour la gestion, lots continus.

---

## 7. Étape 5 : analyse

Pour chaque passe :

```powershell
python tools/vmodel22_analyze.py --shadow <dossier>\VMODEL22_shadow.csv --trades <dossier>\VMODEL22_trades.csv --decisions <dossier>\VMODEL22_decisions.csv --out <dossier>\rapport.md
```

### Ce qu'il faut lire, dans l'ordre

1. **Section 1, ligne « touches − HASARD, apparié par heure »** (en mode
   retour, « touches » = retours dans le canal) : c'est LA réponse à « y a-t-il
   un edge ? ». Edge réel = IC entièrement au-dessus de 0. Regarde aussi
   l'espérance **nette** (après spread) : elle doit être positive pour que la
   stratégie gagne de l'argent.
2. **Section 2** : verdict de chaque filtre. En mode retour, la ligne
   `SANS_FVG` est la plus importante : si les retours **avec** FVG (`OK`) ne
   font pas nettement mieux que les retours **sans** FVG, la condition FVG
   n'apporte rien et un simple retour dans le canal suffirait.
3. **Section 3** (mode retour) : les scores dans le sens du trade
   (`local_dir`, `h1_dir`…) prédisent-ils le résultat ? Si les retours contre
   une forte tendance perdent nettement, un filtre de tendance serait justifié
   (à valider sur la seconde moitié). **Section 3 bis** (mode continuation) :
   le filtre canal aide-t-il ?
4. **Section 3** : quelles variables prédisent le résultat (p Bonferroni < 0,05
   et progression régulière des quintiles).
5. **Section 6** : nombre de trades nécessaires pour conclure.
6. **Section 7** (passe B) : espérance des vrais trades, raisons de sortie,
   profit factor, drawdown.

### Protocole contre le surapprentissage

Ne règle **rien** sur toute la période d'un coup :

1. Coupe la période en deux moitiés chronologiques (filtrer les CSV par date).
2. Toute idée d'ajustement (seuil, côté du canal, option) est choisie sur la
   **première moitié** uniquement.
3. Elle n'est retenue que si elle se confirme sur la **seconde moitié**, sans
   la retoucher.
4. Avec beaucoup de lignes testées, quelques résultats « significatifs »
   apparaissent par hasard (≈ 1 sur 20). Un seul résultat isolé ne prouve rien.

---

## 8. Livrables

1. **`docs/VModel22_resultats_reels.md`** (en français simple, pour un non-
   développeur), avec :
   - la période, le mode de ticks, les passes réalisées, ce qui n'a pas pu
     être fait et pourquoi ;
   - le résultat de la compilation et les corrections apportées ;
   - le taux de concordance EA ↔ simulateur ;
   - **la réponse claire, pour chaque mode** : bat-il le hasard sur NAS100,
     oui / non / on ne peut pas encore le dire, avec les chiffres et IC ;
   - en mode retour : la condition FVG apporte-t-elle quelque chose
     (`OK` vs `SANS_FVG`) ? Chemin A ou B ? La tendance compte-t-elle ?
   - le verdict pour chaque filtre ;
   - des recommandations concrètes, chacune avec son niveau de preuve, et
     validées sur la seconde moitié de la période ;
   - les prochaines étapes.
2. Les rapports `rapport.md` de chaque passe (dans `resultats/`).
3. Ne commite pas les gros CSV (bougies M1, journaux de plusieurs Mo) :
   ajoute `resultats/**/*.csv` au `.gitignore` et commite seulement les
   rapports Markdown.
4. Commit, push sur la branche, puis mets à jour la description de la PR n° 1
   avec un résumé des résultats.
5. Dans le chat, résume à l'utilisateur en 10 lignes maximum : le verdict,
   les 3 constats principaux, et ce que tu recommandes de faire ensuite.

---

## 9. Dépannage

| Problème | Piste |
|---|---|
| Le testeur ne démarre pas avec le `.ini` | un terminal est déjà ouvert : le fermer ; vérifier le chemin absolu du `.ini` |
| Les CSV sont absents | `InpWriteLogs=true` ? ils sont dans `Terminal\Common\Files`, pas dans le dossier du terminal ; en optimisation ils sont désactivés |
| Scores « n/d » ou code `DONNEES` en masse | historique H4 insuffisant pour l'EMA 200 : commencer le test plus tard ou télécharger l'historique (Centre d'historique) |
| Code `CANAL` « indisponible » en masse | moins de 160 bougies du timeframe du FVG : même cause |
| Heure NY fausse | `InpTimeMode` : vérifier le décalage du serveur ; PU Prime = serveur = NY + 7 h |
| Aucun ARM | normal sur courte période ; regarder l'entonnoir (section 8 du rapport) pour voir quel filtre bloque |
| `MetaTrader5.initialize()` échoue | Python 64 bits requis, terminal ouvert et connecté, ou passer `--terminal <chemin de terminal64.exe>` |
| Export M1 trop court | MT5 → Outils → Options → Graphiques → « Barres max. » = Illimité, redémarrer le terminal |
