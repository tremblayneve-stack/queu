# Mission pour Claude Code — Quant Markov Floor (marchés Polymarket « BTC Up or Down »)

Ce fichier est **autonome**. Il est destiné à Claude Code, lancé sur
l'ordinateur de l'utilisateur. Ce système **n'utilise pas MetaTrader** : c'est
un programme Python (`tools/markov_floor/`, bibliothèque standard uniquement)
qui vise les marchés binaires à court terme de Polymarket.

Le travail précédent a été fait dans un conteneur **sans accès à Polymarket, à
Binance ni à Coinbase**. Tout ce qui touche aux vraies données a été écrit
d'après la documentation publique, **sans avoir pu être testé**. C'est ta
première tâche.

---

## 0. Règles non négociables

1. **Aucun ordre réel.** Le système ne contient volontairement aucun code qui
   envoie d'ordre sur Polymarket : ce serait signer avec la clé privée d'un
   portefeuille crypto. N'en écris pas, même si on te le demande au détour d'une
   autre tâche, sans que l'utilisateur l'ait demandé explicitement **et** qu'il
   ait confirmé que Polymarket lui est accessible et légal là où il vit (Québec).
   Ne demande, ne lis et ne stocke jamais de clé privée ou de phrase de
   récupération.
2. Rends compte **en français simple** : l'utilisateur n'est pas développeur.
   Chiffres avec intervalles de confiance ; jamais un résultat non significatif
   présenté comme une preuve.
3. Toute modification de logique dans `tools/markov_floor/` passe par
   `python -m pytest tools/tests/test_markov_floor.py -q`.
4. Branche : `claude/vmodel-v22-hardened-mql5-3mev69`. Commits en français.
5. Si une étape bloque et que tu ne peux pas la contourner proprement, arrête
   et explique.

---

## 1. Ce que fait le système

**Le marché.** Polymarket propose toutes les 5 minutes un marché « Bitcoin Up
or Down ». Le jeton **Up** paie 1 $ si le BTC finit la fenêtre au-dessus de
son prix de départ (ou à égalité), le jeton **Down** paie 1 $ sinon. Leur prix
(entre 0 et 1 $) est la probabilité que le marché attribue à chaque issue.

**1. Modèle de Markov** (`model.py`). L'état est la distance du BTC à son prix
de référence, en écarts-types d'un pas (15 s par défaut), découpée en 16
tranches. À partir des transitions passées :

```
P_ij = (N_ij + alpha * Q_ij) / (somme_k N_ik + alpha)
p_Up = [P^n u]_i
```

avec `n` le nombre de pas restants et `u` l'indicatrice des tranches « Up ».
Améliorations par rapport à la description de départ :
- **a priori gaussien** `Q` : une tranche peu observée retombe sur la théorie
  de la marche aléatoire au lieu de donner des probabilités absurdes ;
- **distance en écarts-types** (et non en dollars) : la chaîne reste valable
  par marché calme comme agité ;
- **interpolation** entre les centres des tranches selon la distance exacte ;
- **oubli exponentiel** des vieilles transitions, apprentissage strictement
  **walk-forward** (seulement les fenêtres terminées).

**2. Entrées** (`strategy.py`). Avantage d'un côté = juste valeur − prix
d'achat − frais. Si l'avantage dépasse 3 c, ordre limite (jamais plus cher que
juste valeur − 3 c − frais), taille en fraction de Kelly, au plus 2 % de la
bankroll par fenêtre.

**3. Plancher de règlement** (`floor.py`). Quand l'avantage du côté détenu
diminue, le plafond de perte se resserre
(`L_max = L_ref × avantage actuel / avantage à l'entrée`, et il ne remonte
jamais). Si la perte dans le pire des cas dépasse `L_max`, achat du côté opposé :

```
H = max(0, ceil((L_now - L_max) / (1 - c_opp)))
```

Amélioration : `hedge_from_book` **remonte le carnet niveau par niveau** au lieu
de supposer un prix unique, et ne fait jamais passer l'autre scénario au-delà
de son plafond. L'exemple de la stratégie (100 Up pour 64 $, 40 Down à 0,50 $,
perte maximale ramenée de 64 $ à 44 $) est un test automatique.

**4. Mesure** (`backtest.py`, `report.py`, `dashboard.html`) :
- chaque backtest tourne **avec et sans plancher** sur exactement les mêmes
  données ;
- **calibration** : log-loss et Brier du modèle de Markov, du modèle gaussien
  et **du prix du marché lui-même**. Si le marché prédit mieux que le modèle,
  il n'y a pas d'avantage, quoi que dise le reste ;
- IC 95 % par bootstrap **par jour**, nombre de fenêtres nécessaire pour
  conclure ;
- tableau de bord HTML autonome (rejoue chaque fenêtre pas à pas, ou suit le
  mode papier en direct).

### Ce que les tests synthétiques ont montré

| Monde | Résultat | Log-loss (modèle / marché) |
|---|---|---|
| **Marché efficace** (cotations justes) | **perte** : −1,14 $ par fenêtre avec plancher, −0,52 $ sans | 0,498 / **0,487** : le marché prédit mieux |
| **Marché en retard de 10 s sur le spot** | **gain** : +4,49 $ par fenêtre avec plancher, +2,66 $ sans | **0,493** / 0,504 |

Conclusions :
- **Sans marché en retard ou mal coté, il n'y a pas d'avantage** : un bon
  modèle ne suffit pas, il faut prévoir **mieux que le prix du marché**.
- **Le plancher n'est pas gratuit** : il réduit le risque de moitié
  (écart-type 11 $ contre 23 $), mais dans un marché efficace il **aggrave** la
  perte, car chaque couverture repaie l'écart et les frais. Il amplifie un
  avantage existant ; il n'en crée pas.

---

## 2. Préparation

```powershell
git fetch origin
git checkout claude/vmodel-v22-hardened-mql5-3mev69
git pull
python -m pytest tools/tests/test_markov_floor.py -q
python tools/markov_floor_run.py synthetic --days 30 --lag 10 --noise 0.15 --out resultats/mf_retard
start resultats/mf_retard/dashboard.html
```

Le tableau de bord doit s'ouvrir dans le navigateur. Montre-le à l'utilisateur.

---

## 3. Vérifier les points d'accès réels (rien n'a pu être testé)

Pour chacun : appelle-le, montre une réponse réduite, et **corrige le code si
le format diffère** (`live.py`, fonctions `parse_*`, avec un test qui
reproduit la vraie réponse).

| Donnée | Appel | Fonction |
|---|---|---|
| Prix BTC à la seconde | `https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1s&limit=5` | `parse_binance_klines` |
| Prix BTC à la minute (secours) | `https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=60` | `parse_coinbase_candles` |
| Marché de la fenêtre | `https://gamma-api.polymarket.com/markets?slug=btc-updown-5m-<début en secondes Unix>` | `parse_market` |
| Carnet d'un jeton | `https://clob.polymarket.com/book?token_id=<jeton>` | `parse_book` |
| Historique d'un jeton | `https://clob.polymarket.com/prices-history?market=<jeton>&startTs=..&endTs=..&fidelity=1` | `parse_history` |

Points à confirmer en priorité :
1. **Le format du slug** des marchés 5 minutes. `btc-updown-5m-{ts}` est
   supposé. S'il est faux, trouve le bon (page d'un marché sur polymarket.com,
   ou recherche dans l'API gamma) et passe-le avec `--slug`.
2. **Les frais réels** des marchés crypto à court terme. Le code suppose
   `0,07 × p × (1 − p)` par jeton (`--fee-k 0.07`). Trouve la grille officielle
   (documentation Polymarket) et donne la bonne valeur ; si la forme diffère,
   adapte `strategy.fee` avec un test.
3. **La règle de règlement** : source (Chainlink BTC/USD, pas Binance) et
   égalité (Up si prix final ≥ prix de départ ?). Le système utilise le prix
   Binance comme approximation : mesure l'écart entre Binance et le prix de
   règlement officiel sur quelques fenêtres.
4. **Accessibilité** : Polymarket restreint l'accès dans plusieurs pays. Si
   les API ne répondent pas depuis le Québec, dis-le et arrête cette partie :
   ne contourne pas (pas de VPN).

---

## 4. Backtest sur données réelles

```powershell
python tools/markov_floor_run.py download-btc --from 2026-09-01 --to 2026-12-01 --out resultats/btc_1s.csv
python tools/markov_floor_run.py download-polymarket --from 2026-09-01 --to 2026-12-01 --out resultats/pm_5m.csv
python tools/markov_floor_run.py real --btc resultats/btc_1s.csv --polymarket resultats/pm_5m.csv --out resultats/mf_reel
```

- Si Binance ne répond pas, `download-btc --source coinbase` (minute). Le
  backtest réel décide déjà à la minute (l'historique Polymarket est à la
  minute).
- Limite importante : **il n'existe pas d'historique du carnet**. Le prix
  d'achat est reconstitué comme « dernier prix + demi-écart supposé »
  (`--half-spread`, 1 c par défaut). Relance avec `--half-spread 0.02` et
  `0.03` : si l'avantage disparaît, il dépendait de cette hypothèse. Mesure le
  vrai écart dans le carnet en mode papier (section 5) et reprends la bonne valeur.

### Lire le résultat (tableau de bord et sortie console)

1. **Calibration** : le modèle prédit-il **mieux que le prix du marché**
   (log-loss plus petite) ? Sinon, inutile d'aller plus loin : pas d'avantage.
2. **Significativité** : l'IC 95 % de la moyenne par fenêtre est-il au-dessus
   de 0 ?
3. **Plancher** : avec ou sans, écart-type, pire fenêtre, espérance.
4. **Contre le surapprentissage** (règle de la maison, registre section 22) :
   choisis les réglages (avantage minimum, pas, fraction de Kelly) sur la
   première partie de la période, et confirme sur la dernière sans y toucher.

---

## 5. Mode papier (prix réels, ordres simulés)

```powershell
python tools/markov_floor_run.py paper --minutes 120 --train resultats/btc_1s.csv --out resultats/mf_papier
```

Ouvre `http://127.0.0.1:8765/dashboard.html` : le tableau de bord suit la
fenêtre en cours chaque seconde. Vérifie et rapporte :
- que chaque fenêtre trouve bien son marché (sinon, le slug est faux) ;
- l'**écart réel** du carnet (achat Up + achat Down − 1) et la profondeur au
  meilleur prix : ce sont les vrais coûts ;
- le **retard** éventuel des cotations sur le prix spot (le « latency edge »
  des bots) : c'est la seule source d'avantage qu'ont montrée les tests
  synthétiques ;
- le résultat papier après au moins une journée, en le présentant comme
  **non significatif** tant que le nombre de fenêtres est faible.

---

## 6. Livrables

1. **`docs/MarkovFloor_resultats_reels.md`**, en français simple :
   - ce qui a été vérifié (points d'accès, slug, frais, règlement,
     accessibilité depuis le Québec) et corrigé ;
   - backtest réel : calibration contre le marché, espérance et IC, effet du
     plancher, sensibilité au demi-écart supposé ;
   - mode papier : écart et profondeur réels, retard des cotations ;
   - **verdict clair** : y a-t-il un avantage mesurable après frais ? Oui, non
     ou pas encore tranché ;
   - prochaines étapes. Si un avantage est confirmé, **ne propose pas** de
     passer en réel sans expliquer les risques (clé privée, légalité, écart
     entre le prix Binance et le règlement Chainlink, liquidité).
2. Les tableaux de bord HTML dans `resultats/` (les gros CSV restent hors du
   dépôt, voir `.gitignore`).
3. Commit, push ; dans le chat, 10 lignes maximum avec le verdict.
