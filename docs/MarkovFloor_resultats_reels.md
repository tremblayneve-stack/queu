# Quant Markov Floor — résultats sur données réelles

Mesures du 3 décembre 2026. Tout ce qui suit a été **appelé pour de vrai** :
le travail précédent avait été écrit d'après la documentation, sans accès au
réseau, et n'avait jamais pu être testé.

---

## 1. Le verdict, en une page

**Il n'y a pas d'avantage démontré, et le chiffre spectaculaire que le backtest
affiche est un défaut de mesure.**

Le backtest sur trois mois de données réelles rend **+141 127 $** et une
log-loss de **0,5204** contre **0,5523** pour le prix du marché — donc le
modèle prédirait mieux que le marché, ce qui est la condition numéro un.

Mais ces deux chiffres viennent de la comparaison de deux sources qui **n'ont
pas le même âge** :

- le prix BTC vient de Binance **à la seconde** ;
- le prix du marché vient de l'historique Polymarket **à la minute**.

Le modèle voit donc, à chaque pas, une information jusqu'à **60 secondes plus
fraîche** que la cotation à laquelle on le compare. En retardant le prix BTC de
60 secondes pour supprimer cet écart d'âge :

| | prix à la seconde | **prix retardé de 60 s** |
|---|---|---|
| net sur 3 mois | +141 127 $ | **−34 079 $** |
| par fenêtre | +6,660 $ | **−1,608 $** |
| IC 95 % | [+6,33 ; +7,03] | **[−1,83 ; −1,37]** |
| log-loss du modèle | 0,5204 | **0,5904** |
| log-loss du marché | 0,5523 | 0,5520 |
| le modèle bat-il le marché ? | oui | **NON** |

**L'avantage entier était l'écart d'âge entre les deux sources.** Une fois
supprimé, le modèle devient moins bon que le marché et la stratégie perd
1,61 $ par fenêtre.

C'est exactement ce que les tests synthétiques annonçaient : « sans marché en
retard ou mal coté, il n'y a pas d'avantage ».

Et le plancher de règlement se comporte comme annoncé lui aussi : dans un
marché efficace il **aggrave** la perte — −1,608 $ avec plancher contre
−1,205 $ sans.

---

## 2. Ce qui a été vérifié, et corrigé

### Les cinq points d'accès répondent

| donnée | résultat |
|---|---|
| Polymarket (gamma et CLOB) | **accessible** depuis ici, HTTP 200 des deux côtés. Pas de contournement |
| Binance 1 s | répond, et remonte bien au 1ᵉʳ septembre 2026 |
| Coinbase 1 min | répond |
| format du slug | **`btc-updown-5m-{début Unix}` était correct** |

Les deux lecteurs de prix étaient **justes**, y compris l'ordre de colonnes de
Coinbase `[temps, bas, haut, ouverture, clôture]` et son tri du plus récent au
plus ancien. Cinq tests rejouent désormais les **réponses réelles** capturées,
pour que ces formats ne puissent plus dériver sans qu'on le voie.

### Les frais : la forme était juste, le taux était faux

Le marché rend `feeSchedule = {exponent: 1, rate: 0.05, takerOnly: true,
rebateRate: 0.2}` et `feeType = crypto_btc_5m_15m_fees`.

Le code facturait **0,07** au lieu de **0,05** : **40 % de frais en trop**.
Corrigé, et `parse_market` **lit** désormais le barème dans le marché comme la
documentation officielle le demande, au lieu de le coder en dur.

`takerOnly` vaut vrai : un ordre limite qui **repose** ne paie rien. On facture
quand même le tarif taker, parce qu'un ordre qui repose n'est pas garanti
d'être exécuté — hypothèse prudente, et elle est écrite dans le code.

Contraintes nouvelles, désormais lues : pas de prix **0,01 $** et taille
minimale **5 jetons**.

### Le règlement n'est pas un prix spot

`resolutionSource` vaut `data.chain.link/streams/btc-usd-twap-60s-streams` :
une **moyenne pondérée par le temps sur 60 secondes**, publiée par Chainlink.

Mesuré sur 288 fenêtres réelles, contre l'issue **officielle** :

| approximation | désaccords |
|---|---|
| dernier prix Binance *(ce que le code faisait)* | **12,15 %** |
| **moyenne 60 s** | **1,05 %** |
| moyenne 30 s | 7,32 % |
| traiter l'égalité comme Up ou Down | aucun effet |

Une fenêtre sur huit était donc réglée à l'envers, ce qui faussait à la fois le
résultat et la calibration. Les désaccords se concentrent là où c'est serré :
73 % de fautes quand le prix bouge de 2 à 5 $ sur cinq minutes, 4,9 % au-delà
de 25 $.

**Découverte qui vaut mieux que prévu** : gamma rend `outcomePrices` pour un
marché résolu, donc on a l'**issue officielle** de chaque fenêtre. Le backtest
s'y règle maintenant — sur les 22 055 fenêtres jouées, **21 888 sont réglées
sur l'issue officielle** et 167 sur la moyenne 60 s.

### Trois défauts qui rendaient tout historique vide

1. **Gamma ne rend que les marchés ouverts.** Sans `&closed=true`, aucune
   fenêtre passée n'est trouvée : le téléchargeur rendait **zéro point** sur
   tout historique. Mesuré : 0 marché sans le drapeau, 1 avec.
2. **Le téléchargeur jetait le point du pas 0.** Il demandait l'historique à
   partir de `ts − 60` puis le filtrait avec `ts <= t`. Mesuré : **1 fenêtre
   reconstituée sur 288** avant correction, **284** après.
3. **L'affichage plantait sur un IC indéfini** (une seule journée de données).
   Il affiche maintenant « indéfini » et ajoute l'avertissement.

### Le gabarit du tableau de bord avait disparu du dépôt

`.gitignore` contenait `*.html`, ajouté pour écarter les rapports du testeur
MetaTrader, et il a empêché `tools/markov_floor/dashboard.html` d'être commité
— `git log --all` confirme qu'il n'a **jamais** existé dans le dépôt.
Reconstruit depuis le contrat, avec une exception dans `.gitignore`.

**29 tests passent.**

---

## 3. Le backtest réel, en détail

Données : **7 862 401** prix BTC à la seconde (100 % de couverture, zéro trou
de plus de 60 s) et **132 161** points Polymarket sur **22 083** fenêtres, du
1ᵉʳ septembre au 17 novembre 2026. BTC est passé de 78 581 $ à 59 618 $ sur la
période, soit **−24,1 %** : une période fortement orientée.

| | avec plancher | sans plancher |
|---|---|---|
| fenêtres jouées | 21 191, dont 20 731 tradées | idem |
| net | +141 127 $ | +71 287 $ |
| par fenêtre | +6,660 $ | +3,364 $ |
| écart-type | 17,86 $ | 22,99 $ |
| pire fenêtre | −23,71 $ | −23,71 $ |

**Sensibilité au demi-écart supposé** — et c'est un indice de plus que le
chiffre est faux :

| demi-écart | par fenêtre |
|---|---|
| 0,01 $ | +6,660 $ |
| 0,02 $ | +6,549 $ |
| 0,03 $ | +6,260 $ |

Un avantage réel de cette taille serait largement mangé en passant de 1 à
3 cents. Qu'il bouge à peine signifie qu'il est **trop gros pour être vrai** :
le modèle voit effectivement l'avenir de 0 à 60 secondes.

**Ce que le backtest historique ne peut pas faire.** Il n'existe **aucun
historique du carnet d'ordres**. Le prix d'achat est donc reconstitué comme
« dernier prix connu + demi-écart supposé », et le dernier prix connu est à la
minute. Il est structurellement impossible de mesurer un avantage de latence
sur des données historiques : la question ne peut être tranchée qu'en direct.

---

## 4. Verdict et étapes suivantes

**Y a-t-il un avantage mesurable après frais ? Non — pas sur données
historiques, et pas démontrable ainsi.**

Ce qui est établi :

1. Le modèle de Markov **ne bat pas** le prix du marché à information égale
   (log-loss 0,5904 contre 0,5520). La condition numéro un échoue.
2. À information égale, la stratégie **perd 1,61 $ par fenêtre**, IC 95 %
   [−1,83 ; −1,37], donc significativement.
3. Le **plancher aggrave** la perte dans ce cas (−1,608 contre −1,205), comme
   annoncé : chaque couverture repaie l'écart et les frais.
4. L'avantage apparent venait entièrement de l'**écart d'âge** entre une source
   à la seconde et une source à la minute.

Étapes suivantes, dans l'ordre :

1. **Le mode papier est le seul test qui reste** (étape 5 de la mission). Avec
   le carnet en direct, il mesure les deux seules choses qui décideraient :
   l'**écart réel** du carnet et sa profondeur, et le **retard éventuel des
   cotations sur le prix spot**. Si ce retard existe en direct, l'avantage de
   latence est réel ; sinon il n'y en a pas.
2. **Terminer le téléchargement** des trois mois complets (il s'arrêtait au
   17 novembre au moment de ces mesures) et refaire la passe sur l'ensemble.
3. Choisir les réglages sur la première moitié de la période et confirmer sur
   la dernière, sans y toucher — ce qui n'a pas de sens tant que le point 1
   n'a pas montré qu'il y a quelque chose à régler.

**Rien ici ne justifie de passer en réel**, et ce n'est pas proposé. Pour
mémoire, les risques qu'il faudrait de toute façon regarder en face : la
signature avec la clé privée d'un portefeuille crypto, la légalité de
Polymarket au Québec, l'écart entre le prix Binance et le règlement Chainlink,
et la liquidité réelle du carnet.

---

## 5. Où sont les fichiers

| | |
|---|---|
| tableaux de bord | `resultats/mf_part/`, `resultats/mf_retard60/`, `resultats/mf_hs0.02/`, `resultats/mf_hs0.03/`, `resultats/mf_retard/` (synthétique) |
| outils ajoutés | `tools/markov_floor_reglement.py` (écart Binance / règlement), `tools/markov_floor_retard.py` (le test du retard) |
| gros CSV | hors du dépôt, comme prévu : `resultats/btc_1s.csv` (150 Mo), `resultats/pm_5m.csv` |
