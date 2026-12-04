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

---

## 6. La courbe complète du handicap, et ce qu'elle dit vraiment

Mesures refaites sur les **trois mois complets** : 25 882 fenêtres, **toutes
réglées sur l'issue officielle**. En retardant le prix BTC de 0 à 60 secondes
pour rogner l'avance que le montage donne au modèle :

| retard imposé | par fenêtre | IC 95 % | log-loss du modèle | bat le marché (0,5505) ? |
|---|---|---|---|---|
| 0 s | **+6,327 $** | [5,99 ; 6,71] | 0,5186 | oui |
| 2 s | +6,195 $ | [5,86 ; 6,58] | 0,5172 | oui |
| 10 s | +5,561 $ | [5,21 ; 5,92] | 0,5184 | oui |
| 20 s | +4,631 $ | [4,31 ; 4,96] | 0,5242 | oui |
| **30 s** | **+3,399 $** | [3,14 ; 3,66] | 0,5357 | oui |
| 45 s | +0,999 $ | [0,77 ; 1,22] | 0,5562 | **non** |
| 60 s | **−1,579 $** | [−1,78 ; −1,39] | 0,5894 | non |

**Ce que je dois corriger de ma première lecture.** J'avais dit que l'avantage
« entier » était l'écart d'âge. C'est trop tranché : il décroît **régulièrement**
et ne passe sous zéro que vers 50 secondes de handicap. À 10 secondes il reste
+5,56 $ par fenêtre.

**Pourquoi cela ne fait pourtant pas un avantage.** L'historique Polymarket est
à la minute, donc la cotation enregistrée a entre 0 et 60 secondes d'âge, soit
**30 en moyenne**. On pourrait croire qu'un retard de 30 s égalise les deux
camps — il laisse encore +3,40 $ par fenêtre. Mais c'est faux, pour une raison
qui tient à la stratégie elle-même :

> **elle n'entre que lorsqu'elle voit un avantage, c'est-à-dire précisément
> quand la cotation enregistrée est la plus périmée.**

Elle sélectionne donc les observations où son avance est maximale. Aucun retard
uniforme ne peut corriger cela : retarder de 30 s enlève l'avance moyenne, pas
l'avance *choisie*. Le montage historique est structurellement incapable de
donner la bonne réponse, quel que soit le handicap qu'on lui impose.

## 7. Le carnet réel — et là, la réponse est nette

Relevé en direct du carnet et du spot à la seconde (`tools/markov_floor_carnet.py`),
153 points. Aucun ordre envoyé.

| | mesuré | supposé par le backtest |
|---|---|---|
| **écart du carnet** | médiane **0,0100 $**, 75ᵉ 0,0300, pire 0,2000 | demi-écart 0,01, donc 0,02 |
| **profondeur au meilleur prix** | médiane **58 jetons**, 10ᵉ **6**, 90ᵉ 629 | **100** au premier niveau |
| **retard du carnet sur le spot** | maximum à **2 s** (corrélation 0,4412 contre 0,4092 à 0 s) | — |

- L'écart supposé était **pessimiste** en temps normal (1 cent réel contre 2
  supposés), mais le carnet s'ouvre parfois à 20 cents.
- La profondeur supposée était **optimiste** : une fois sur deux il y a moins de
  58 jetons au meilleur prix, une fois sur dix il n'y en a que 6, alors que la
  stratégie en veut 40 et plus. Et la taille minimale d'un ordre est de 5.
- **Le retard réel du carnet sur le spot est d'au plus 2 secondes, et il n'est
  pas distinguable de zéro** à cette taille d'échantillon (écart de 0,03 pour
  une erreur type d'environ 0,08).

C'est le point qui décide. Le test synthétique produisait +4,49 $ par fenêtre
avec un retard de **dix** secondes. Le retard réel est au mieux cinq fois plus
petit, et il faudrait l'extraire à travers un écart de 1 cent avec 58 jetons de
profondeur.

## 8. Verdict révisé

**Il n'y a pas d'avantage démontré, et la raison est plus précise qu'une erreur
de mesure : la question ne peut pas être tranchée par un backtest.**

1. Le résultat historique (+6,33 $ par fenêtre) vient d'une avance de 0 à 60
   secondes que le montage donne au modèle, et que la stratégie **sélectionne**
   en ne tradant que lorsqu'elle est maximale.
2. Aucun handicap uniforme ne corrige cette sélection, donc aucun chiffre tiré
   de l'historique ne vaut comme espérance.
3. Et la mesure en direct dit que **l'avance réelle disponible est d'au plus 2
   secondes**, non significative — contre les 10 secondes dont le test
   synthétique avait besoin pour gagner.

Le mode papier est en cours et reste le seul juge du résultat lui-même. Mais
les trois mesures du carnet suffisent déjà à dire que **la source d'avantage
que ce système visait semble ne pas exister sur ce marché**.

Rien ici ne justifie de passer en réel, et ce n'est pas proposé.

---

## 10. LE CHIFFRE FINAL : l'avance existe, et elle vaut presque exactement les frais

Le relevé du carnet a été refait sur **521 points** (22 minutes), ce qui divise
l'erreur type par deux. Deux de mes trois chiffres changent, et je les corrige.

| | 153 points | **521 points** |
|---|---|---|
| écart médian du carnet | 0,0100 $ | **0,0100 $** (75ᵉ 0,0200, pire 0,1400) |
| profondeur médiane | 58 jetons | **98 jetons** (10ᵉ **8**, 90ᵉ 1742) |
| retard du carnet sur le spot | 2 s, **non** significatif | **2 s, significatif** |

- **La profondeur supposée par le backtest était juste**, pas optimiste : 98
  jetons de médiane contre 100 supposés. Mais une fois sur dix il n'y en a que
  **8**, et la taille minimale d'un ordre est de 5.
- **Le retard de 2 secondes est réel** : corrélation 0,2447 à 2 s contre 0,1031
  à 0 s, soit un écart de 0,14 pour une erreur type de 0,044 — **3,2
  écarts-types**. Avec 153 points je disais « non distinguable de zéro » ;
  c'était un manque de données, pas une absence d'effet.

Il existe donc bien une avance de latence à prendre. **Que vaut-elle ?**

### Ce qu'une avance rapporte, mesuré sur 26 207 fenêtres

Taux de bonnes réponses en pariant dans le sens du mouvement déjà connu — c'est
la **borne supérieure** de ce qu'une avance peut donner :

| avance | bonnes réponses | marge sur le point mort | écarts-types | verdict |
|---|---|---|---|---|
| 1 s | 51,57 % | −0,18 pt | −0,6 | **ne paie pas** |
| **2 s** *(le retard réel)* | **52,50 %** | **+0,75 pt** | **2,4** | **paie, de justesse** |
| 3 s | 52,85 % | +1,10 pt | 3,5 | paie de justesse |
| 5 s | 54,37 % | +2,62 pt | 8,5 | paie nettement |
| 10 s | 56,19 % | +4,44 pt | 14,3 | paie nettement |

### Le point mort, avec l'écart et les frais mesurés

Un taker achète à 0,50 + écart/2 et paie `0,05 × p × (1−p)` de frais. Il reçoit
1 $ s'il a raison :

| écart du carnet | prix payé | frais | **point mort** |
|---|---|---|---|
| 0 c | 0,5000 | 0,0125 | 51,25 % |
| **1 c** *(médiane)* | 0,5050 | 0,0125 | **51,75 %** |
| **2 c** *(75ᵉ centile)* | 0,5100 | 0,0125 | **52,25 %** |
| 3 c | 0,5150 | 0,0125 | 52,75 % |

**Voilà toute l'histoire en deux nombres : l'avance réelle de 2 secondes vaut
52,50 % de bonnes réponses, et le point mort à l'écart médian est 51,75 %.**

La marge est de **+0,75 point**, soit 2,4 écarts-types. Réelle, mais au ras du
sol. Et **à l'écart du 75ᵉ centile (2 cents), le point mort monte à 52,25 % :
l'avance de 2 secondes ne paie alors plus du tout.**

Trois raisons de plus de ne pas s'y fier :

1. C'est une **borne supérieure**. Parier dans le sens du mouvement déjà connu
   est le maximum qu'une avance puisse rapporter ; un modèle ne fera pas mieux.
2. Il faut de la **profondeur au bon moment** : 8 jetons une fois sur dix.
3. Et il faut que le marché n'ait pas déjà intégré le mouvement — ce qui est le
   cas le plus souvent, puisque sa propre log-loss vaut 0,5505.

### Pourquoi le backtest paraissait brillant

Tout s'explique maintenant par une seule ligne : l'historique Polymarket est à
la minute, donc le montage donnait au modèle **30 à 60 secondes** d'avance.
À 30 secondes, le taux de bonnes réponses est de **60,98 %** pour un point mort
à 51,75 %. Évidemment que ça gagnait. Dans la réalité l'avance disponible est
de **2 secondes**, et elle vaut 52,50 %.

**Le backtest ne mentait pas sur l'arithmétique : il mentait sur l'avance.**

---

## 11. LE MODE PAPIER : propre, et non significatif

120 minutes de cotations **réelles**, ordres simulés, aucun ordre envoyé.

| | |
|---|---|
| fenêtres jouées | **12** |
| entrées / couvertures | 12 / **22** |
| résultat | **+132,12 $**, soit **+11,01 $** par fenêtre |
| écart-type par fenêtre | 27,46 $ |
| **IC 95 %** | **[−4,53 ; +26,55] $** |
| fenêtres positives | 8 sur 12 (**66,7 %**), IC 95 % [40 % ; 93 %] |
| pire recul | −16,87 $ |
| erreurs, images perdues | **0 et 0** |

**Zéro est dans l'intervalle. Ce résultat ne veut rien dire**, et je le présente
comme tel : douze fenêtres, c'est deux heures. Il faudrait **49 fenêtres**
(4,1 heures) pour conclure à cette moyenne-là — et comme la moyenne elle-même
est une estimation sur douze tirages, ce nombre est lui aussi incertain.

Pour remettre l'échelle en place : séparer **52,50 %** (ce que vaut l'avance
réelle de 2 secondes) de **51,75 %** (le point mort) demande des **milliers** de
fenêtres. Douze n'en approchent pas.

### Ce que le mode papier a quand même établi

1. **Le système fonctionne en direct.** Chaque fenêtre a trouvé son marché, donc
   le slug est bon. Zéro erreur, zéro image de tableau de bord perdue après le
   correctif du conflit d'écriture.
2. **L'écart du carnet est confirmé par une seconde source.** Vu en direct par
   la stratégie elle-même sur 82 observations : médiane **0,0100**, 90ᵉ centile
   0,0400, pire 0,0900. Mon relevé indépendant donnait médiane 0,0100 et 75ᵉ
   0,0200. Les deux mesures concordent.
3. **Le plancher coûte cher, et on le voit à l'œil.** 22 couvertures pour 12
   entrées. Un exemple du journal : entrée DOWN de 57 jetons à **20,05 $**,
   suivie d'une couverture UP de 50 jetons à **36,61 $** — presque le double de
   l'entrée, dépensé pour plafonner la perte. Et un autre : entrée UP à
   20,03 $, puis trois couvertures DOWN totalisant **29,79 $**.
4. **La calibration est indisponible** : trop peu de fenêtres terminées pour
   calculer une log-loss. C'est la mesure qui déciderait, et elle demande des
   jours, pas des heures.

---

## 12. Où sont les fichiers

| | |
|---|---|
| tableaux de bord | `resultats/mf_part/`, `resultats/mf_retard60/`, `resultats/mf_hs0.02/`, `resultats/mf_hs0.03/`, `resultats/mf_retard/` (synthétique) |
| outils ajoutés | `tools/markov_floor_reglement.py` (écart Binance / règlement), `tools/markov_floor_retard.py` (le test du retard) |
| gros CSV | hors du dépôt, comme prévu : `resultats/btc_1s.csv` (150 Mo), `resultats/pm_5m.csv` |
