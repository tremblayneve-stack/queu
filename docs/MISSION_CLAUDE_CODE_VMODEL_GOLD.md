# Mission pour Claude Code — V MODEL **GOLD** (or, XAUUSD — poste Windows avec MetaTrader 5)

Ce fichier est **autonome** : il suffit à faire tout le travail sur l'or (XAUUSD). Il
est destiné à Claude Code, lancé sur l'ordinateur de l'utilisateur, où
MetaTrader 5 (PU Prime) est installé et connecté.

Des missions sœurs existent pour le NAS100 (`docs/MISSION_CLAUDE_CODE_VMODEL22.md`)
et le BTC (`docs/MISSION_CLAUDE_CODE_VMODEL_BTC.md`). Les trois robots sont
indépendants : magic, fichiers et mémoire différents. Si la mission BTC a déjà
été faite sur ce poste, la compilation et l'installation sont presque
identiques : le code de l'or est celui du BTC, seuls les réglages propres à
l'actif changent.

**L'EA or n'a jamais été compilé** : le travail précédent a été fait dans un
conteneur Linux sans MetaTrader. C'est ta première tâche.

---

## 0. Règles non négociables

1. **Jamais de trading réel.** Ne mets jamais `InpTradeEnabled=true` sur un
   graphique de compte réel. Le testeur de stratégie, oui. Un compte démo,
   seulement si l'utilisateur le demande explicitement.
2. **Ne modifie pas les règles de risque par défaut** (`InpRiskPct` 0,16 %,
   `InpMaxTradesDay` 7, `InpMaxConsecLoss` 4, `InpDailyLossPct` 2,8 %) dans
   l'EA ou le preset. Tu peux en tester d'autres dans des copies de preset, en
   le disant.
3. **Sauvegarde avant d'écraser** quoi que ce soit dans le dossier de données
   MT5 (copie horodatée).
4. **Toute correction de logique dans `VModelGold.mq5` doit être reportée dans
   `VModelGold.mq5` (même code), dans `VModel22Hardened.mq5` si elle touche la
   logique commune, et dans `tools/vmodel22_sim.py`** (`gold_params()` /
   `--asset gold`). Un test vérifie que le code de l'or et celui du BTC ne
   diffèrent que par les réglages propres à l'actif.
   Puis relancer les tests. EA et simulateur doivent rester identiques.
5. Branche de travail : `claude/vmodel-v22-hardened-mql5-3mev69`. Commits en
   français, petits et explicites.
6. Rends compte **en français simple** : l'utilisateur n'est pas développeur.
   Chiffres avec intervalles de confiance ; ne présente jamais un résultat non
   significatif comme une preuve.
7. Si une étape bloque et que tu ne peux pas la contourner proprement, arrête
   et explique.

---

## 1. La stratégie or

**Idée de l'utilisateur** : le prix évolue dans le canal de la chaîne de
régressions linéaires, en sort de temps en temps, puis y revient. Il l'a
observée à l'œil sur le BTC et veut la tester sur l'or avec les mêmes règles.
**Ta mission est de vérifier si elle tient sur l'or, avec des chiffres.**

**Règles (`MQL5/Experts/Queu/VModelGold.mq5`)**, peu importe la tendance :

1. **Canal** : régression linéaire des clôtures **M5** sur 160 bougies
   (environ 13 h ; échelon 8N de la chaîne N/2N/4N/8N avec N = 20, comme le
   moteur 2 de `QueuBreakoutEA`). Bandes = droite ± 2 × dispersion. Le canal
   est ajusté sur les bougies déjà fermées et prolongé jusqu'à l'instant
   présent ; le tableau de bord l'affiche.
2. **Armement d'un ACHAT** (inverse pour une VENTE) : une bougie M5 clôture
   **sous** le canal, et un FVG actif (M5, M15, M30 ou H1, haussier ou
   baissier, **de n'importe quelle taille**) remplit l'une des deux conditions :
   - **chemin A** : au moins `InpRegMinOutPct` (**50 %** par défaut) du FVG est
     sous le canal, mesuré à la création du FVG ;
   - **chemin B** : le FVG est moins sorti, mais la bougie le travaille
     (chevauche sa zone) alors que le prix est hors du canal.
3. **Entrée** à la clôture de la **première bougie M5 qui revient dans le
   canal**, dans les 120 minutes. **Toutes les heures de cotation, du lundi au
   vendredi** (`InpUseEntryWindow=false`, `InpTradeWeekend=false`). Les
   annonces économiques majeures bloquent l'entrée : l'or y est très sensible
   (FOMC, CPI, NFP).
4. **Stop** : sous le plus bas atteint depuis l'armement (ou pivot M5/M15),
   + 0,15 ATR. Distance entre **1 et 2,5 ATR M5**, sinon refus.
5. **Objectifs** : TP1 = **droite** du canal (30 %, puis stop au
   break-even) ; TP2 = **bande opposée** (30 %) ; le reste en trailing sous les
   pivots M5. **Fermeture forcée à 16:25 NY** (`InpForceCloseOn=true`) :
   aucune position pendant la pause quotidienne de 17:00 (spread élargi,
   swap) ni pendant le week-end. Refus si la bande opposée est à moins de 1 R.
6. **Risque** : 0,16 % par trade, 1 position à la fois, 7 trades par jour
   maximum, journée bloquée après 4 pertes consécutives ou −2,8 %.

**Toutes les distances sont en multiples de l'ATR M5** (taille moyenne des
bougies M5), jamais en dollars fixes : la volatilité de l'or varie beaucoup
d'une journée à l'autre. Dans les journaux CSV, les colonnes `_pts` sont en
**dollars**.

**Choix faits à la place de l'utilisateur (à vérifier par les mesures)** :
fermeture forcée à 16:25 NY (passe F sans elle), tous les FVG comptés (taille
minimum 0, comme le BTC), canal M5.

**Question ouverte (posée pour le BTC, même question pour l'or) : faut-il
exiger que le FVG soit à 50 % ou à 100 % hors du canal ?** Le robot est réglé à 50 %. Chaque trade fictif
enregistre la part exacte hors canal (`reg_contre_pct`), donc l'analyse peut
comparer « au moins 50 % » et « 100 % » sans relancer de test. La passe C
(ci-dessous) le vérifie aussi en vrais trades.

### Fichiers

| Chemin | Rôle |
|---|---|
| `MQL5/Experts/Queu/VModelGold.mq5` | l'EA or (autonome, seule dépendance `Trade/Trade.mqh`) |
| `MQL5/Presets/VModelGold_M5.set` | réglages par défaut |
| `tools/vmodel22_sim.py` | copie Python de la logique ; pour l'or : `--asset gold` |
| `tools/vmodel22_analyze.py` | rapport d'analyse (identique au NAS100) |
| `tools/vmodel22_export_mt5.py` | export des bougies M1 depuis MT5 |
| `tools/tests/test_vmodel22.py` | 61 tests, dont 8 propres à l'or |
| `docs/VMODEL22_news_exemple.csv` | format du fichier d'annonces (commun aux deux robots) |

### Ce que l'EA écrit (dossier `%APPDATA%\MetaQuotes\Terminal\Common\Files\`)

| Fichier | Contenu |
|---|---|
| `VMGOLD_decisions.csv` | une ligne par décision (armement, refus avec code, retour dans le canal, entrée, sortie…) |
| `VMGOLD_shadow.csv` | **trades fictifs** : chaque retour du prix dans le canal, avec ou sans FVG (`OK` = trade pris, `SANS_FVG`, ou motif de refus), suivi avec une règle fixe (+2,2 R / −1 R / 24 bougies), plus des lignes `HASARD` (entrées au hasard, même règle, même calcul du stop) comme référence |
| `VMGOLD_trades.csv` | trades réels (vides en mode signaux) |

### Ce que les simulations ont déjà montré (données synthétiques)

Pour l'or : voir `docs/VModel22_resultats_simulation.md`, section « Version or ».
En bref, sur l'or synthétique : environ 950 trades par an ; aucun faux avantage
sur un marché aléatoire (calibration sur 8 années : −0,011 ± 0,009 R) ;
avantage détecté quand le prix revient vers sa moyenne (+0,09 R) ; pas de perte
en tendance avec le canal M5.
Pour mémoire, sur le BTC synthétique :

- La méthode de mesure est fiable sur le BTC : 1 fausse alerte sur 12 périodes
  aléatoires (≈ 5 % attendus) ; sur 8 années aléatoires complètes, l'écart
  moyen avec le HASARD vaut +0,009 ± 0,012 R, soit aucun biais. Quand le prix revient réellement vers sa
  moyenne, l'avantage est détecté.
- **Avec tous les FVG comptés, presque chaque sortie du canal en a un** :
  la condition FVG filtre très peu (quelques dizaines de retours `SANS_FVG`
  par an sur plus de 2 000). Ce qui fera la différence, c'est plutôt le seuil
  (50 % ou 100 %) et le chemin (A ou B).
- Environ 1 200 trades par an : le plafond de 7 trades par jour est souvent
  atteint. Un an de données suffit largement pour conclure.
- Un défaut de méthode a été trouvé et corrigé : la référence HASARD utilise
  maintenant exactement le même calcul de stop que les retours dans le canal.

---

## 2. Préparation du poste

1. **Code**

   ```powershell
   git clone https://github.com/tremblayneve-stack/queu.git   # si absent
   cd queu
   git fetch origin
   git checkout claude/vmodel-v22-hardened-mql5-3mev69
   git pull
   ```

2. **Python 3 (64 bits)** : `python -m pip install MetaTrader5 pytest`

3. **Tests** (doivent tous passer avant de toucher à MT5) :

   ```powershell
   python -m pytest tools/tests/test_vmodel22.py -q
   python tools/check_mql5_syntax.py
   ```

4. **MetaTrader 5**
   - Exécutables : `terminal64.exe`, `metaeditor64.exe` (souvent dans
     `C:\Program Files\MetaTrader 5\` ou `C:\Program Files\PU Prime MT5 Terminal\`).
   - Dossier de données : `%APPDATA%\MetaQuotes\Terminal\<identifiant>\`
     (celui qui contient `MQL5\` ; `origin.txt` indique l'installation).
   - Dossier commun : `%APPDATA%\MetaQuotes\Terminal\Common\Files\`.

5. **Nom exact du symbole or chez PU Prime** : ouvre la fenêtre « Observation
   du marché » et cherche l'or (`XAUUSD`, `XAUUSD.s`, `GOLD`…). Note-le : il
   sert partout ci-dessous (`<SYMBOLE>`). Note aussi, dans les spécifications
   du symbole : heures de cotation et pause quotidienne, spread typique, swap,
   taille de contrat, lot minimum.

6. **Copier dans MT5** (sauvegarde d'abord si le fichier existe) :

   | Source | Destination |
   |---|---|
   | `MQL5/Experts/Queu/VModelGold.mq5` | `MQL5\Experts\Queu\` |
   | `MQL5/Presets/VModelGold_M5.set` | `MQL5\Presets\` **et** `MQL5\Profiles\Tester\` |

7. **Annonces** : `Common\Files\VMODEL22_news.csv` (commun aux trois robots).
   Format `AAAA.MM.JJ HH:MM;3;libellé`, en **heure de New York**, avec les
   vraies dates des FOMC, CPI et NFP de la période testée (federalreserve.gov,
   bls.gov). Si tu ne peux pas les obtenir de façon fiable, dis-le et lance les
   tests avec `InpNewsFilter=false`, en le notant.

---

## 3. Étape 1 : compiler

```powershell
& "<chemin>\metaeditor64.exe" /compile:"<dossier de données>\MQL5\Experts\Queu\VModelGold.mq5" /log:"<dossier de données>\compile_vmgold.log"
Get-Content -Encoding Unicode "<dossier de données>\compile_vmgold.log"
```

- Succès = `0 errors` et `VModelGold.ex5` créé.
- Corrige dans le fichier du dépôt, recopie, recompile jusqu'à 0 erreur. Les
  mêmes corrections s'appliquent très probablement à `VModel22Hardened.mq5`
  (code commun) : fais-les aussi et compile-le pour vérifier.
- Points jamais vérifiés par un compilateur : constantes `const` à la place
  d'`input` pour les réglages figés ; copies de structures contenant des
  `string` ; `DEAL_FEE` ; `SetTypeFillingBySymbol` ; arithmétique `datetime` ;
  appels de fonctions définies plus bas dans le fichier ; hachage `fmix32`
  (constantes `uint`).
- Commit : « Corrige la compilation de VModelGold » (et reporter dans
  `VModelBTC.mq5`, même code).

---

## 4. Étape 2 : contrôle visuel (5 minutes)

Attache l'EA à un graphique **<SYMBOLE> M5** (mode signaux) et vérifie avec
l'utilisateur ou par capture d'écran :

- l'heure NY affichée est juste (PU Prime : serveur = NY + 7 h) ;
- la ligne « Canal M5 : bas / droite / haut » s'affiche, et le canal
  correspond à ce que l'utilisateur voit sur son graphique ;
- le message de démarrage `[VMGOLD] ... params <empreinte>` apparaît dans
  l'onglet Experts.

Retire ensuite l'EA du graphique.

---

## 5. Étape 3 : backtests

### Préparer
- **Ferme MT5** avant chaque lancement par fichier de configuration.
- **Déplace les anciens `VMGOLD_*.csv`** du dossier commun avant chaque passe
  (les CSV sont écrits en ajout).
- Période : **12 mois minimum**, se terminant le mois dernier.

### Fichier de configuration `tester_vmgold.ini`

```ini
[Tester]
Expert=Queu\VModelGold
ExpertParameters=VModelGold_M5.set
Symbol=<SYMBOLE>
Period=M5
Model=4
Optimization=0
FromDate=2025.01.01
ToDate=2025.12.31
Deposit=10000
Currency=USD
Leverage=100
Report=reports\vmgold_A
ReplaceReport=1
ShutdownTerminal=1
Visual=0
```

```powershell
& "<chemin>\terminal64.exe" /config:"<chemin complet>\tester_vmgold.ini"
```

`Model=4` = ticks réels ; sinon `Model=1` (OHLC M1), à signaler. Si les
paramètres ne semblent pas appliqués (vérifie la colonne `params` des CSV),
convertis le `.set` en UTF-16 LE.

### Passes (une copie du preset par passe ; CSV rangés dans `resultats/btc_<date>_<passe>/`)

| Passe | Réglages | Pourquoi |
|---|---|---|
| A. **Référence, signaux** | preset tel quel | **la passe principale** : tous les retours dans le canal, avec part hors canal, chemin, heure et jour |
| B. **Trading simulé** | `InpTradeEnabled=true` (testeur uniquement) | vrais trades : TP droite / bande, break-even, trailing, fermeture 16:25 |
| C. **FVG à 100 % hors canal** | `InpRegMinOutPct=100` | la question de l'utilisateur, en vrais armements |
| D. **Canal M10** | `InpRegTF=10` | comparer M5 et M10 |
| E. (si le temps le permet) **Chemin A seul** | `InpMRAllowPriceOutside=false` | confirmer en vrais trades ce que l'analyse dira de A contre B |
| F. **Sans fermeture forcée** | passe B avec `InpForceCloseOn=false` | la fermeture à 16:25 est un choix par défaut, pas une décision de l'utilisateur : mesurer ce qu'elle coûte ou rapporte, swap compris |

---

## 6. Étape 4 : parité EA ↔ simulateur

1. MT5 ouvert et connecté. Exporter les bougies M1 de la même période :

   ```powershell
   python tools/vmodel22_export_mt5.py --symbol <SYMBOLE> --from 2025-01-01 --to 2026-01-01 --out resultats\GOLD_M1.csv
   ```

   Le script affiche la valeur de `--point`.

2. Rejouer la passe A :

   ```powershell
   python tools/vmodel22_sim.py run --asset gold --m1 resultats\GOLD_M1.csv --point <valeur> --mode signals --news "%APPDATA%\MetaQuotes\Terminal\Common\Files\VMODEL22_news.csv" --out resultats\sim_gold_A
   python tools/vmodel22_sim.py compare resultats\<passe A>\VMGOLD_decisions.csv resultats\sim_gold_A\VMODEL22_decisions.csv
   ```

   (Le simulateur nomme ses fichiers `VMODEL22_*.csv` ; les colonnes sont
   identiques à celles de l'EA or.)

3. Ignore les **deux premières semaines** (initialisation des moyennes et de
   l'ATR). Ensuite, la concordance sur `ARM` devrait dépasser 90 %. Sinon,
   examine 3 ou 4 désaccords, trouve laquelle des deux implémentations s'écarte
   des règles du § 1, corrige, reporte, relance les tests. Écarts déjà connus
   et acceptés : voir l'en-tête de `vmodel22_sim.py` (structure incrémentale,
   chemin intra-bougie M1, lots continus).

---

## 7. Étape 5 : analyse

Pour chaque passe :

```powershell
python tools/vmodel22_analyze.py --shadow <dossier>\VMGOLD_shadow.csv --trades <dossier>\VMGOLD_trades.csv --decisions <dossier>\VMGOLD_decisions.csv --out <dossier>\rapport.md
```

### Les questions, dans l'ordre

1. **L'idée tient-elle sur l'or ?** Section 1, ligne
   « touches − HASARD, apparié par heure » (ici « touches » = retours dans le
   canal). Avantage réel = IC entièrement au-dessus de 0. Puis l'espérance
   **nette** (après spread) : elle doit être positive.
2. **50 % ou 100 % hors canal ?** Section 3 bis, ligne « côté opposé au
   trade », seuils ≥ 50 % et ≥ 100 % : espérance nette, IC « passent −
   refusés », comparaison au HASARD. Puis la passe C en vrais trades.
3. **Chemin A ou chemin B ?** Section 3 ter.
4. **La condition FVG sert-elle ?** Section 2, ligne `SANS_FVG` (elle sera
   probablement très petite : le dire).
5. **Quelles heures, quels jours ?** Section 5, par heure NY et par jour de
   semaine. Asie, Londres ou New York ? Une fenêtre horaire améliorerait-elle
   le résultat (`InpUseEntryWindow`) ?
6. **La tendance compte-t-elle ?** Section 3 : les scores « dans le sens du
   trade » prédisent-ils le résultat ? Si les retours contre une forte tendance
   perdent nettement, un filtre de tendance serait justifié.
7. **Les vrais trades** (passe B, section 7) : espérance, raisons de sortie,
   profit factor, drawdown, part des sorties `FERMETURE_1625`.
8. **Canal M5 ou M10 ?** Compare les passes A et D sur les points 1, 2 et 7.
9. **Fermeture forcée ou non ?** Compare les passes B et F, swap compris.

### Protocole contre le surapprentissage

1. Coupe la période en deux moitiés chronologiques (filtre les CSV par date).
2. Choisis chaque réglage (seuil, chemin, heures, canal) sur la **première
   moitié** seulement.
3. Ne le retiens que s'il se confirme sur la **seconde moitié**, sans y
   toucher.
4. Avec beaucoup de lignes testées, environ 1 résultat « significatif » sur
   20 l'est par hasard : un résultat isolé ne prouve rien.

---

## 8. Livrables

1. **`docs/VModelGold_resultats_reels.md`**, en français simple, avec :
   - période, mode de ticks, passes réalisées, ce qui n'a pas pu être fait ;
   - compilation : erreurs corrigées ;
   - concordance EA ↔ simulateur ;
   - **la réponse claire : l'idée (l'or revient dans son canal) donne-t-elle
     un avantage mesurable ?** Oui, non ou pas encore tranché, avec chiffres
     et IC ; et, si la mission BTC a été faite, la comparaison avec le BTC ;
   - **50 % ou 100 %**, chemin A ou B, heures et jours, M5 ou M10, fermeture
     forcée ou non : verdict et niveau de preuve de chacun, validés sur la
     seconde moitié ;
   - coût réel du spread et du swap ;
   - recommandations concrètes et prochaines étapes.
2. Les `rapport.md` de chaque passe dans `resultats/`. Ne commite pas les gros
   CSV : ajoute `resultats/**/*.csv` au `.gitignore`.
3. Commit, push sur la branche, puis mets à jour la description de la PR n° 1.
4. Dans le chat, résume à l'utilisateur en 10 lignes maximum : le verdict,
   la réponse 50 % / 100 %, et ce que tu recommandes ensuite.

---

## 9. Dépannage

| Problème | Piste |
|---|---|
| Le testeur ignore le `.ini` | MT5 déjà ouvert : le fermer ; chemin absolu du `.ini` |
| CSV absents | ils sont dans `Terminal\Common\Files` et commencent par `VMGOLD_` ; `InpWriteLogs=true` ? |
| « Canal M5 : historique insuffisant » | moins de 160 bougies M5 fermées : attendre ou télécharger l'historique |
| Presque tout refusé `SL_LARGE` | l'or peut faire de grandes excursions (annonces) : regarder dans le rapport la distance brute des stops ; tester `InpSLMaxAbs=3.5` dans une copie du preset, en le signalant |
| Presque tout refusé `SPREAD` / `SPREAD_SL` | spread du broker élevé : le mesurer et le signaler, ne pas relâcher le filtre sans le dire |
| Trous de données vers 17:00 NY | pause quotidienne normale de l'or ; les bougies manquantes ne posent pas de problème |
| `MetaTrader5.initialize()` échoue | Python 64 bits, terminal ouvert et connecté, ou `--terminal <chemin de terminal64.exe>` |
| Export M1 trop court | MT5 → Outils → Options → Graphiques → « Barres max. » = Illimité, puis redémarrer |
