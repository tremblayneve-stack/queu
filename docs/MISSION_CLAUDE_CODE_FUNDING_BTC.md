# Mission pour Claude Code — Funding extrême BTC (poste Windows avec MetaTrader 5)

> **REGLE PRIORITAIRE (13 decembre 2026)** : l utilisateur refuse toute donnee anterieure au
> **1er janvier 2025** (le marche du BTC a change). Les dates 2020, 2021 et 2023 plus bas sont
> **remplacees** : telechargement et testeur a partir du 2025.01.01 ; reglages choisis sur **2025**,
> confirmes sur **2026**. Moins d historique = moins de trades : le dire avec chaque resultat.

Ce fichier est **autonome** : il suffit à tout faire pour ce robot. Il est
destiné à Claude Code, lancé sur l'ordinateur de l'utilisateur, où MetaTrader 5
(PU Prime) est installé et connecté.

Ce robot est indépendant des robots V MODEL (NAS100, BTC, or) : magic,
fichiers et mémoire différents. Il peut tourner en même temps qu'eux.

**L'EA n'a jamais été compilé** : le travail précédent a été fait dans un
conteneur Linux sans MetaTrader ni accès à Binance. C'est ta première tâche.

---

## 0. Règles non négociables

1. **Jamais de trading réel.** Ne mets jamais `InpTradeEnabled=true` sur un
   graphique de compte réel. Le testeur, oui. Un compte démo, seulement si
   l'utilisateur le demande explicitement.
2. **Ne modifie pas le risque par défaut** (`InpRiskPct` 0,16 %) dans l'EA ou
   le preset ; d'autres valeurs seulement dans des copies de preset, en le disant.
3. **Sauvegarde avant d'écraser** quoi que ce soit dans le dossier de données MT5.
4. **Toute correction de logique dans `FundingExtremeBTC.mq5` doit être
   reportée dans `tools/funding_sim.py`**, puis
   `python -m pytest tools/tests/test_funding.py -q` doit passer. L'EA et le
   simulateur doivent rester identiques.
5. Branche : `claude/vmodel-v22-hardened-mql5-3mev69`. Commits en français.
6. Rends compte **en français simple** : l'utilisateur n'est pas développeur.
   Chiffres avec intervalles de confiance ; jamais un résultat non significatif
   présenté comme une preuve.
7. Si une étape bloque et que tu ne peux pas la contourner proprement, arrête
   et explique.

---

## 1. La stratégie

**Le funding** : sur les contrats perpétuels (Binance BTCUSDT), toutes les
8 h (00:00, 08:00, 16:00 UTC), les acheteurs paient les vendeurs si le funding
est positif, et l'inverse s'il est négatif. Un funding **extrêmement positif**
signifie que la foule est massivement acheteuse à levier ; **extrêmement
négatif**, massivement vendeuse. L'idée de l'utilisateur : **trader le
déséquilibre**, c'est-à-dire prendre le contre-pied, car ces excès se résorbent
souvent par un mouvement contraire (liquidations en cascade).

**Règles (`MQL5/Experts/Queu/FundingExtremeBTC.mq5`)**, à chaque bougie H1 fermée :

1. **Nouveau règlement** → z-score du taux par rapport aux 90 règlements
   précédents (30 jours). Option : seuils absolus (`InpSignal`).
2. **Extrême** : z ≥ +2 → foule trop longue → **VENTE** ; z ≤ −2 → foule trop
   courte → **ACHAT**.
3. **Confirmation par le prix** dans les 8 h : la bougie H1 croise l'EMA 20
   dans le sens du trade (`InpConfirm` : aucune / clôture du bon côté /
   croisement).
4. **Entrée** au marché. Stop = 2 × ATR H1, objectif = 2 × le stop,
   break-even à +1 R, sortie après 48 h ou quand le funding se normalise
   (|z| ≤ 0,5 au règlement suivant). Un trade par règlement, une position à
   la fois, risque 0,16 %.

**Aucun regard vers le futur** : un règlement n'est utilisé qu'à partir de son
heure. L'heure UTC est convertie en heure serveur avec l'heure d'été US
(PU Prime : GMT+2 l'hiver, GMT+3 l'été). Un premier code fourni par
l'utilisateur utilisait un décalage fixe, qui laissait le robot voir le funding
une heure trop tôt la moitié de l'année : c'est corrigé et testé.

**Source du funding** :
- **testeur** : un CSV dans `Common\Files` (`funding_BTCUSDT.csv`), car
  WebRequest ne fonctionne pas dans le testeur ;
- **direct** : Binance par WebRequest (`https://fapi.binance.com` doit être
  ajouté dans Outils → Options → Expert Advisors → URL autorisées), avec repli
  sur le CSV. Un règlement vieux de plus de 12 h est ignoré.

### Ce que l'EA écrit (dossier `%APPDATA%\MetaQuotes\Terminal\Common\Files\`)

| Fichier | Contenu |
|---|---|
| `FUNDBTC_decisions.csv` | chaque décision : funding extrême, confirmation, entrée, refus, sortie, bilan |
| `FUNDBTC_shadow.csv` | **trades fictifs**, tous avec la même règle (stop 2 ATR, objectif 2 R, 48 h). `EXTREME` = entrée au règlement extrême, sans attendre de confirmation ; `NORMAL` = règlement ordinaire (contre-pied du signe du funding) ; `OK` = entrée après confirmation ; `HASARD` = sens et heure tirés au hasard |
| `FUNDBTC_trades.csv` | vrais trades (vides en mode signaux) |

**Dans le testeur, ces fichiers s'appellent `BT_FUNDBTC_*.csv`** (marqueur `InpTestPrefix`,
meme regle que les EA V MODEL) : un backtest n'ecrit jamais dans les journaux du direct.
Dans les commandes ci-dessous, utilise donc les fichiers `BT_FUNDBTC_*` d'une passe du testeur.
Magic : **20261220** (20261180 est pris par `VModelBTC_Cont`).

### Fichiers du dépôt

| Chemin | Rôle |
|---|---|
| `MQL5/Experts/Queu/FundingExtremeBTC.mq5` | l'EA |
| `MQL5/Presets/FundingExtremeBTC_H1.set` | réglages par défaut |
| `tools/funding_download.py` | télécharge l'historique du funding (Binance, ou Bybit en secours) |
| `tools/funding_sim.py` | copie Python de la logique de l'EA (`run`, `compare`) |
| `tools/funding_analyze.py` | rapport d'analyse |
| `tools/vmodel22_export_mt5.py` | export des bougies M1 du BTC depuis MT5 |
| `tools/tests/test_funding.py` | 20 tests |

### Ce que la mission V MODEL a déjà établi sur ce poste (données réelles)

Lis `docs/REGISTRE_VERIFICATIONS.md` (sections 18 à 22) avant de commencer.
En bref : sur BTCUSD chez PU Prime, le **spread fixe d'environ 17 $** a tué
les stratégies M5 (avantage brut réel mais 5 à 10 fois plus petit que le
coût), et le **swap** coûte 20 % par an sur les achats. Ce robot travaille en
H1 avec un stop de 2 ATR H1, donc le spread y pèse bien moins ; reste à le
mesurer, swap compris.

### Ce que les simulations ont déjà montré (données synthétiques)

- La mesure est fiable : 0 fausse alerte sur 8 marchés où le funding ne
  prédit rien (écart moyen avec le HASARD : +0,006 R). Quand le funding
  extrême précède vraiment un retournement, l'effet est détecté et grandit
  avec |z|.
- **Peu de trades** : environ 55 règlements extrêmes par an, mais seulement 15
  à 28 confirmations. Les trades fictifs `EXTREME` sont donc l'outil principal.
  Il faut **plusieurs années** de données : le funding Binance existe depuis
  septembre 2019.
- Deux points à vérifier sur données réelles :
  - **attendre la confirmation peut coûter cher** : dans le monde où l'effet
    existe, `OK` a fait +0,45 R contre +0,71 R pour `EXTREME`, car le robot
    entre en retard ;
  - **la sortie « funding normalisé » coupe les gagnants** : les vrais trades
    ont fait +0,23 R contre +0,71 R pour les mêmes signaux tenus jusqu'à
    l'objectif.
- Sur un marché où le funding ne prédit rien, les vrais trades ont quand même
  affiché −0,12 R et un profit factor de 0,74 sur 3 ans, par pur hasard.
  Juger sur l'intervalle de confiance, jamais sur un seul chiffre.

---

## 2. Préparation

1. **Code** :

   ```powershell
   git clone https://github.com/tremblayneve-stack/queu.git   # si absent
   cd queu
   git fetch origin
   git checkout claude/vmodel-v22-hardened-mql5-3mev69
   git pull
   python -m pip install MetaTrader5 pytest
   python -m pytest tools/tests/test_funding.py -q
   python tools/check_mql5_syntax.py
   ```

2. **Historique du funding** (Binance, depuis septembre 2019) :

   ```powershell
   python tools/funding_download.py --symbol BTCUSDT --from 2019-09-01 --common
   ```

   `--common` copie aussi le fichier dans `Common\Files`. Si Binance ne répond
   pas (Binance a quitté le Canada en 2023 ; l'accès à ses données publiques
   depuis le pays de l'utilisateur n'est pas garanti) :

   ```powershell
   python tools/funding_download.py --symbol BTCUSDT --from 2020-03-01 --source bybit --common
   ```

   Dis à l'utilisateur quelle source a été utilisée. Si **aucune** ne répond,
   arrête-toi et explique : sans historique du funding, aucun test n'est
   possible. **En direct**, l'EA ne sait lire que Binance : si Binance est
   bloqué, il faudra rafraîchir le CSV régulièrement (tâche planifiée Windows
   qui relance le script) ; propose-le à l'utilisateur plutôt que de le faire
   sans accord.

3. **MetaTrader 5** : exécutables (`terminal64.exe`, `metaeditor64.exe`),
   dossier de données (`%APPDATA%\MetaQuotes\Terminal\<identifiant>\`, celui
   qui contient `MQL5\`) et dossier commun (`...\Terminal\Common\Files\`).
4. **Symbole BTC chez PU Prime** : dans « Observation du marché » (`BTCUSD`,
   `BTCUSD.s`…). Noté `<SYMBOLE>` ci-dessous. Relève spread, swap, lot minimum
   et jours de cotation. Vérifie jusqu'où remonte l'historique M1 du broker :
   c'est lui qui limite la période de test.
5. **Copier** (sauvegarde d'abord si le fichier existe) :
   `FundingExtremeBTC.mq5` → `MQL5\Experts\Queu\` ;
   `FundingExtremeBTC_H1.set` → `MQL5\Presets\` **et** `MQL5\Profiles\Tester\`.

---

## 3. Compiler

```powershell
& "<chemin>\metaeditor64.exe" /compile:"<dossier de données>\MQL5\Experts\Queu\FundingExtremeBTC.mq5" /log:"<dossier de données>\compile_fund.log"
Get-Content -Encoding Unicode "<dossier de données>\compile_fund.log"
```

Corrige jusqu'à 0 erreur (dans le fichier du dépôt, puis recopie). Points
jamais vérifiés par un compilateur : `StringSplit` avec un `char` ; copie de
structures contenant des `string` (`g_sh[w] = g_sh[k]`) ; `DEAL_FEE` ;
arithmétique `datetime` ; constantes `uint` du hachage `Fmix32` ;
`SetTypeFillingBySymbol`. Commit : « Corrige la compilation de FundingExtremeBTC ».

---

## 4. Contrôle visuel (5 minutes)

Attache l'EA à **<SYMBOLE> H1** (mode signaux). Le commentaire en haut du
graphique doit afficher l'heure NY, le dernier funding (taux, heure UTC, z) et
l'état « normal », « foule trop LONGUE » ou « foule trop COURTE ». En direct,
vérifie dans l'onglet Experts que WebRequest fonctionne, ou que le repli sur
le CSV est annoncé. Retire ensuite l'EA du graphique.

---

## 5. Backtests

- **Ferme MT5** avant chaque lancement par fichier de configuration.
- **Déplace les anciens `BT_FUNDBTC_*.csv`** du dossier commun avant chaque passe.
- Période : **la plus longue possible** (au moins 2 ans, idéalement depuis
  2020), limitée par l'historique BTC du broker. Le CSV du funding doit couvrir
  toute la période, plus 30 jours avant le début (initialisation du z-score).

`tester_fund.ini` :

```ini
[Tester]
Expert=Queu\FundingExtremeBTC
ExpertParameters=FundingExtremeBTC_H1.set
Symbol=<SYMBOLE>
Period=H1
Model=1
Optimization=0
FromDate=2021.01.01
ToDate=2025.12.31
Deposit=10000
Currency=USD
Leverage=100
Report=reports\fund_A
ReplaceReport=1
ShutdownTerminal=1
Visual=0
```

`Model=1` (OHLC M1) suffit pour une stratégie en H1 et accélère beaucoup les
tests sur plusieurs années. Fais **une** passe en `Model=4` (ticks réels) sur
la dernière année pour vérifier que les résultats ne changent pas.

```powershell
& "<chemin>\terminal64.exe" /config:"<chemin complet>\tester_fund.ini"
```

| Passe | Réglages (copie du preset) | Pourquoi |
|---|---|---|
| A. **Référence, signaux** | preset tel quel | **la passe principale** : tous les règlements, extrêmes ou non, avec leur trade fictif |
| B. **Trading simulé** | `InpTradeEnabled=true` | vrais trades : break-even, sorties temps et normalisation, swap |
| C. **Sans confirmation** | B avec `InpConfirm=0` | la confirmation fait-elle perdre une partie du mouvement ? |
| D. **Sans sortie « normalisé »** | B avec `InpExitOnNormalize=false` | cette sortie coupe-t-elle les gagnants ? |
| E. **Seuil plus strict** | A avec `InpZEntry=2.5` | des extrêmes plus rares, mais plus fiables ? |
| F. **Seuils absolus** | A avec `InpSignal=1` | comparer au réglage d'origine de l'utilisateur |

---

## 6. Parité EA ↔ simulateur

```powershell
python tools/vmodel22_export_mt5.py --symbol <SYMBOLE> --from 2021-01-01 --to 2026-01-01 --out resultats\BTC_M1.csv
python tools/funding_sim.py run --m1 resultats\BTC_M1.csv --point <valeur> --funding funding_BTCUSDT.csv --mode signals --out resultats\sim_fund_A
python tools/funding_sim.py compare resultats\<passe A>\FUNDBTC_decisions.csv resultats\sim_fund_A\FUNDBTC_decisions.csv
```

La concordance sur `FUNDING_EXTREME`, `CONFIRMATION` et `SIGNAL` devrait
dépasser 90 % après le premier mois (initialisation de l'EMA, de l'ATR et du
z-score). Sinon, examine 3 ou 4 désaccords, trouve laquelle des deux
implémentations s'écarte des règles du § 1, corrige, reporte, relance les tests.

---

## 7. Analyse

```powershell
python tools/funding_analyze.py --shadow <dossier>\FUNDBTC_shadow.csv --trades <dossier>\FUNDBTC_trades.csv --swap-long 20 --swap-short 0 --out <dossier>\rapport.md
python tools/funding_analyze.py --shadow <dossier>\FUNDBTC_shadow.csv --from 2023.01.01 --to 2025.12.31 --swap-long 20 --out <dossier>\rapport_selection.md
python tools/funding_analyze.py --shadow <dossier>\FUNDBTC_shadow.csv --from 2026.01.01 --swap-long 20 --out <dossier>\rapport_confirmation.md
```

**Swap** (lu sur le serveur PU Prime par la mission précédente,
`docs/REGISTRE_VERIFICATIONS.md` section 18) : BTCUSD, **−20 % par an sur les
achats, 0 sur les ventes**. Relis-le sur le serveur avant de l'utiliser : il
peut avoir changé. Ce robot tient jusqu'à 48 h, donc le swap compte.

**Témoin apparié en direction** (registre, section 20) : la ligne principale
« EXTREME − HASARD » compare les achats aux achats au hasard et les ventes aux
ventes au hasard, aux mêmes heures. La ligne « apparié par heure seulement »
est là pour mémoire : un écart entre les deux révèle un effet de la tendance
de fond du BTC, pas du funding.

### Les questions, dans l'ordre

1. **Le funding extrême annonce-t-il un retournement ?** Section 2, ligne
   **EXTREME − HASARD**. Effet réel = IC entièrement au-dessus de 0.
2. **Plus c'est extrême, mieux c'est ?** Section 3 : l'espérance doit monter
   avec |z|, et p < 0,05.
3. **La confirmation aide-t-elle ?** Section 2, ligne OK − EXTREME, et
   passes B contre C.
4. **Achats ou ventes ?** Section 4 : l'effet peut n'exister que d'un côté
   (par exemple après les excès acheteurs).
5. **Les vrais trades** (passes B, C, D) : espérance, profit factor,
   drawdown, raisons de sortie, **swap**.
6. **Combien d'années faut-il ?** Section 5 : si la réponse dépasse
   l'historique disponible, le dire clairement.

### Contre le surapprentissage (règle de la maison, registre section 22)

1. Tout réglage (confirmation, sortie, seuil) se **choisit sur 2023–2025**
   (`--from 2023.01.01 --to 2025.12.31`).
2. Il ne se retient que s'il se **confirme sur 2026** (`--from 2026.01.01`),
   sans y retoucher.
3. Tout témoin s'apparie **en direction**, et tout p se corrige pour le nombre
   de réglages essayés.
4. Avec 6 passes et plusieurs lignes par rapport, quelques résultats
   « significatifs » arrivent par hasard : un résultat isolé ne prouve rien.

---

## 8. Livrables

1. **`docs/FundingExtremeBTC_resultats_reels.md`**, en français simple :
   - source et période du funding, période et mode de ticks des tests,
     passes faites et non faites ;
   - compilation et parité EA ↔ simulateur ;
   - **la réponse claire : le funding extrême annonce-t-il un retournement
     du BTC ?** Oui, non ou pas tranché, avec chiffres et IC ;
   - confirmation, sortie « normalisé », seuil : verdict de chaque réglage,
     validé sur la seconde moitié ;
   - coût du spread et du swap ; nombre de trades par an ;
   - recommandations et prochaines étapes.
2. Les `rapport.md` de chaque passe dans `resultats/` ; ne commite pas les gros
   CSV (`resultats/**/*.csv` dans `.gitignore`).
3. Commit, push, puis mise à jour de la description de la PR n° 1.
4. Dans le chat : 10 lignes maximum, avec le verdict et la recommandation.

---

## 9. Dépannage

| Problème | Piste |
|---|---|
| « CSV introuvable » dans le journal | `funding_BTCUSDT.csv` absent de `Terminal\Common\Files` : relancer `funding_download.py --common` |
| Événements `DONNEES` en série | moins de 90 règlements avant le début du test : faire commencer le CSV au moins 30 jours plus tôt |
| Aucun `FUNDING_EXTREME` | heure du CSV mal convertie ? vérifier qu'un règlement de 08:00 UTC tombe à 10:00 (hiver) ou 11:00 (été) serveur dans `FUNDBTC_decisions.csv` |
| WebRequest échoue en direct | URL `https://fapi.binance.com` non autorisée, ou Binance bloqué dans le pays : repli sur le CSV (à rafraîchir) |
| Lot minimum dépasse le risque | stop de 2 ATR H1 trop large pour 0,16 % sur un petit compte : le signaler, ne pas monter le risque sans accord |
