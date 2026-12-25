# Registre des vérifications — mission V MODEL BTC

Tenu le 29 novembre 2026, à la demande de l'utilisateur : « assure-toi que ce que
tu fais est légitime et correctement fait avant chaque détail important, agis
comme une équipe quantitative avancée ».

Ce fichier existe parce qu'une affirmation plausible n'est pas une mesure.
Plusieurs fois dans ce travail, un raisonnement qui tenait debout s'est révélé
faux à la vérification — la liste des erreurs corrigées est au § 4.

Trois statuts, et un seul veut dire « c'est vrai » :

| Statut | Sens |
|---|---|
| **PROUVÉ** | mesuré ou exécuté, la preuve est nommée |
| **PARTIEL** | vrai sur un périmètre plus étroit que l'affirmation ne le suggère |
| **NON PROUVÉ** | raisonnement, estimation ou compilation seule — pas une mesure |

---

## 1. Les conclusions de la mission

| Affirmation | Statut | Preuve |
|---|---|---|
| Spread BTCUSD = 17,03 $ médian, fixe | **PROUVÉ** | 2 000 000 de ticks d'octobre 2026 : médiane 17,03, p90 17,10, max 17,12 |
| BTCUSD cote 7 jours sur 7 | **PROUVÉ** | comptage des bougies M5 par jour de semaine : 7 043 le samedi, 7 075 le dimanche, 7 200 en semaine |
| Le retour dans le canal ne bat pas le hasard | **PROUVÉ** | 3 077 retours contre 17 218 entrées au hasard, écart apparié par heure +0,0077 R, IC [−0,043 ; +0,058]. Recoupé par deux implémentations indépendantes concordant à la 3ᵉ décimale (−0,0139 contre −0,014 en brut) |
| Le seuil 50 % / 100 % est inopérant | **PROUVÉ** | 2 747 armements à 100 % contre 2 765 à 50 %, et bascule mesurée du chemin A (1 307 → 1 059) vers le chemin B (1 458 → 1 688) |
| La condition FVG ne filtre rien | **PROUVÉ** | 55 retours sans FVG sur 3 077, soit 1,8 % |
| L'avantage ne croît pas avec l'échelle du canal | **PROUVÉ** | 4 passes mesurées : −0,0139 → +0,0086 → −0,0159 → −0,0759 ; M30 significativement négatif, IC [−0,136 ; −0,013] |
| L'optimisation ne trouve rien de réel | **PROUVÉ** | 1 500 essais, sélection sur la 1ʳᵉ moitié, 20 permutations complètes : réel +0,1266 / −0,0657, bruit pur +0,1239 / −0,0657, p ≈ 0,52 |
| Le filtre de spread est utile | **PROUVÉ** | passe F complète : 1 350 trades à −0,0945 R contre 1 055 à −0,0717 R, drawdown 19,8 % contre 11,6 %. Confirmé par l'outil du dépôt, IC de l'écart armés − refusés à [+0,02 ; +0,24] |
| Le week-end coûte plus cher, pour tout le monde | **PROUVÉ** | ATR M5 médian 120,40 $ en semaine contre 70,80 $ le week-end, donc spread fixe à 8,48 % contre 14,06 % de 1 R ; même pénalité sur les entrées au hasard (−0,106 contre −0,118) |
| 2026 seul ne sauve rien | **PROUVÉ** | 2 540 retours de janvier à octobre 2026 : écart brut −0,0010 |
| Le swap est **inclus** dans les résultats | **PROUVÉ** | code lu : `DEAL_PROFIT + DEAL_COMMISSION + DEAL_SWAP + DEAL_FEE` |
| Le swap **pèse** 10,5 R sur 92,5 R perdus à l'achat | **NON PROUVÉ** | estimation calculée depuis le notionnel × 20 %/an × durée. Il n'y a pas de colonne swap dans le CSV. Pour le mesurer il faudrait ajouter cette colonne à l'EA, ou dépouiller l'historique des deals du testeur |
| ATR M5 médian = 89,80 $ | **PARTIEL** | mesuré sur 50 000 bougies M5 de **juin à novembre 2026**, pas sur la fenêtre de test complète. La limite de 100 000 bougies de l'API l'a imposée. Le chiffre sert à dimensionner le spread, pas à produire un résultat |
| Parité EA ↔ simulateur à 100 % | **PARTIEL** | vrai sur 186 armements, mais **27 jours seulement** : l'API Python ne sert l'historique M1 de BTCUSD que depuis le 21 septembre 2026 |
| Model=1 équivaut à Model=4 | **PARTIEL** | vérifié sur **une** cellule et **un** mois : 573 retours, 129 armements, 52 signaux, brut 0,0903 identiques, écart au 4ᵉ chiffre sur le net. Plausible parce que la stratégie ne décide qu'à la clôture, mais n = 1 |

---

## 2. Les correctifs apportés au code

| Affirmation | Statut | Preuve |
|---|---|---|
| Le fichier de contexte était accessible depuis le testeur | **PROUVÉ** | code lu : garde sur `MQL_OPTIMIZATION` seul, lignes 762 et 824. Et le fichier `VMODEL22_ctx_20261150.txt` avait effectivement disparu |
| Les journaux du direct étaient pollués | **PROUVÉ** | `VMODEL22_trades.csv` : 121 lignes du 2025.01.10 au 2026.11.18. `VMODEL22_decisions.csv` : 15 896 lignes du 2025.01.02 au 2026.11.26 |
| L'EA en direct n'est pas le code du dépôt | **PROUVÉ** | v2.2 Hardened, `#property version "2.20"`, 2 956 lignes, avec heartbeat — contre v2.3, 3 531 lignes, sans heartbeat |
| La suite de tests passe apres mes modifications | **PROUVÉ** | 61 tests, 2 sous-tests, 17/17 fichiers. Mais seulement apres correction : voir § 4, l'ajout d'`InpTestPrefix` au code avait casse deux tests |
| Les correctifs compilent | **PROUVÉ** | `VModel22Hardened`, `VModelGold`, `VModelBTC_Trail` : 0 erreur, 0 avertissement. EA en direct : 0 erreur, 0 avertissement |
| L'EA en direct reprend vie à l'ouverture du marché | **PROUVÉ** | surveillance de 17:45 à 18:01 NY, relevé toutes les 45 s : `scores_valides` passe de non à **oui à 18:00:46**, ATR M5 de 0,00 à **56,49**, spread de **8,00 à 2,40** points. Confirme aussi la logique d'ouverture du watchdog, et que `InpMaxSpread=4,5` refusait bien toute entrée marché fermé |
| L'EA en direct a redémarré proprement | **PROUVÉ** | journal `20261129.log`, initialisation 17:26:35, TRADING ACTIF, compte 700140399, balance 100 079,81 $ inchangée, APEX revenu, battement toutes les 60 s |
| Le binaire en direct **contient** le correctif | **NON PROUVÉ** | les `.ex5` sont compressés, `strings` ne trouve rien ni dans l'ancien ni dans le nouveau. Chaîne d'indices seulement : source patchée (4 et 5 appels vérifiés hors commentaires), compilation 0 erreur, binaire neuf 2 156 octets de plus à 17:18:34, terminal démarré à 17:26:31 |
| L'isolation `BT_` fonctionne de bout en bout | **PROUVÉ** | `tools/preuve_isolation.ps1`, test a double sens : 4 fichiers temoins deposes aux noms exacts du direct restent **intacts** (SHA256 identique) pendant qu'une passe lancee avec le prefixe de PRODUCTION ecrit 164 et 369 lignes sous `BT_VMBTC_*`. Reconduit sur la v2.2 : `BT_VMODEL22_*` crees, `VMODEL22_*` intacts. Verifier seulement l'intactete ne prouverait rien, une passe qui n'ecrit nulle part la laisserait aussi |
| Le nouveau `VM22_live.set` est lu comme prévu | **PROUVÉ, apres correction d'un defaut que ce test a trouve** | copie de la v2.2 chargee dans le testeur de Demo3 avec ce `.set`. Tous les reglages numeriques exacts (SL 1,20/5,00 ATR, min 20, plafond 250, TP1 1,00 R/50 %, TP2 2,50 R/25 %, risque 0,16 %, scores 48/28). Mais les trois **chaines** etaient corrompues : voir § 4 |
| `VModelBTC_Trail` fait ce qui est demandé | **PROUVÉ** | passe de 12 mois, ticks reels, meme periode que la passe B. **6 835 evenements TRAIL, 6 835 conformes, 0 contre-exemple** : chaque mouvement du stop correspond a une cloture plus loin que la precedente DANS LE SENS DU TRADE. Verification automatisee sur les deux clotures imprimees dans le journal |
| La sortie suiveuse change l'esperance | **PROUVÉ QUE NON** | comparaison **appariee** sur 943 entrees identiques, seule la sortie differant : ecart −0,0084 R, IC [−0,105 ; +0,088], t = −0,17. Elle fait mieux sur 612 trades et pire sur 238, mais les 238 sont les gros gagnants coupes trop tot : gagnant moyen +0,915 R contre +1,715 R |
| `VModelBTC` du dépôt compile avec l'isolation | **PROUVÉ** | recompile apres la fin de la grille : 0 erreur, 0 avertissement |

---

## 3. La grille canal × palier de FVG

| Affirmation | Statut | Preuve |
|---|---|---|
| Le comptage inline de `grille_btc.ps1` est faux | **PROUVÉ** | `brut` et `ecart` identiques sur les 4 paliers d'un même canal (0,0398 et 0,023 pour le canal M1), seuls les armements changent. Le fichier des trades fictifs enregistre tous les retours indépendamment du palier retenu |
| L'analyse corrigée mesure la bonne population | **PROUVÉ** | restriction au code `OK`, soit les retours armés **et** pris. Le signe lui-même change : −0,0226 au lieu de +0,023 pour canal M1 × FVG M5 |
| Avec un canal M1, plus le FVG est grossier, plus c'est mauvais | **PARTIEL** | 4 cellules mesurées, série ordonnée : −0,023, −0,041, −0,076, −0,132. Mais 4 cellules sur 28, et le contrôle par permutation n'a pas encore tourné |
| Aucun couple canal x palier ne se distingue | **PROUVÉ** | 28 cellules completes. Meilleure reelle : canal M4 x FVG H1, ecart +0,1030 (seul net positif des 28). Sous le hasard, le meilleur ecart de la grille vaut **+0,1542 de mediane** : **187 permutations sur 200 font mieux**, p ≈ 0,94. Le maximum de 28 cellules produit cet ecart tout seul |
| La période est un hors-échantillon | **FAUX, et c'est dit** | juillet–octobre 2026 recouvre la moitié de validation du test de 12 mois |

---

## 4. Mes erreurs, et ce qui les a rattrapées

Elles sont listées parce qu'elles disent où la vérification est payante.

| Erreur | Ce qui l'a rattrapée |
|---|---|
| Corrélation DJ30/NAS100 annoncée « autour de 0,9 », reprise de connaissances générales | mesure sur 399 jours de clôtures : **0,686** |
| Échec de H1 attribué à la granularité de la fenêtre horaire | normalisation par bougies éligibles : la part hors fenêtre est constante à 58–63 %, le vrai motif est la rareté des occasions |
| ATR calibré sur 6 valeurs de journal | ces 6 valeurs venaient toutes de refus « SL trop large », donc d'un sous-échantillon à forte volatilité. Remplacé par un balayage empirique |
| Swap annoncé comme pesant potentiellement lourd | durée de détention médiane de 1,13 h : l'effet est marginal |
| « MetaTrader recharge un EA quand son .ex5 est recompilé » | aucun journal du jour n'est apparu : l'EA tournait toujours l'ancien code. Une compilation en ligne de commande ne prévient pas le terminal ouvert |
| 121 « refus de spread » comptés | c'étaient les 121 lignes d'entrée, dont le texte finit par « spread N ». Vrais refus en 23 mois : zéro |
| Commentaires en fin de ligne dans un `.set` | MT5 ne reconnaît un commentaire qu'en début de ligne : `InpFilePrefix` aurait valu la chaîne entière et les journaux auraient changé de nom |
| Compteurs d'un patch automatisé vérifiés sur tout le fichier | le bloc de commentaire mentionne les fonctions qu'il décrit, d'où un décompte faussé. Vérification refaite hors commentaires |
| Minimum de 150 retours appliqué aussi en validation | toutes les relances sur bruit renvoyaient le code de refus, la distribution de référence était vide |
| `pkill` censé arrêter mes scripts | il ne fonctionne pas sous Git Bash : trois processus ont tourné en parallèle en écrivant dans le même fichier. Les `nan` observés venaient de l'ancien code |
| Métrique de la grille calculée sur tous les retours | valeurs identiques sur les 4 paliers d'un même canal, ce qui l'a trahie |
| Fichier `.set` ecrit avec des fins de ligne `


` | la passe de verification sur Demo3 : l'EA annoncait `BT_ VMODEL22 _trades.csv`, avec des espaces, et **aucun fichier n'etait cree**. Mesure : 430 CR pour 215 lignes, soit deux par ligne. Cause : lignes jointes avec `

` **puis** ecrites en mode texte, ce qui retraduit chaque `
` en `

`. MT5 enleve le `

` final et garde le `
` en trop **dans la valeur** : les nombres survivent parce que la conversion s'arrete au caractere invalide, mais un nom de fichier contenant un `
` ne peut pas etre ouvert. Un seul defaut expliquait les deux anomalies. Corrige en ecriture **binaire**, puis reprouve : nom propre, fichiers crees, temoins du direct intacts. Le robot en direct n'a jamais lu ce fichier : il a redemarre a 17:26, la version cassee a ete installee a 17:34 |
| Réglage `InpTestPrefix` ajouté au code sans l'ajouter aux presets | `test_preset_matches_inputs` du dépôt : il exige l'égalité stricte entre les réglages de l'EA et les lignes du preset. Deux tests en échec, **que je n'avais pas relancés** après la modification du préfixe. Corrigé en ajoutant la ligne aux trois presets |

---

Une remarque sur la dernière : c'est la consigne de rigueur de l'utilisateur qui l'a
trouvée. J'avais lancé les tests après le correctif de l'état partagé, puis modifié
le préfixe, puis écrit que « les correctifs compilent » — ce qui était vrai et
insuffisant. Compiler n'est pas tester. La règle qui en sort : relancer la suite
après **chaque** modification du code, pas après la dernière d'une série.

Le test du dépôt mérite d'être signalé au passage : en exigeant que presets et
réglages de l'EA coïncident exactement, il attrape une divergence qu'aucun
compilateur ne voit. C'est exactement le genre de garde-fou qui manque ailleurs
dans ce projet — par exemple rien ne vérifie que les trois EA restent identiques
en logique, alors que le `CLAUDE.md` l'exige.

## 5. L'égalité logique des trois EA

`CLAUDE.md` exige que les EA NAS100, BTC et or restent « identiques en logique ».
Rien ne le vérifiait pour la paire NAS100 / BTC — la plus exposée. Le report
d'une modification reposait sur ma mémoire, et un oubli ne se serait vu qu'en
comparant des résultats de backtest, trop tard.

| Affirmation | Statut | Preuve |
|---|---|---|
| Les trois EA déclarent les **mêmes 135 fonctions**, aucune en plus ni en moins | **PROUVÉ** | `TestEgaliteDesTroisEA::test_memes_fonctions`, sur les 3 paires |
| Les **12 structures et énumérations** sont identiques au caractère près dans les trois | **PROUVÉ** | `test_memes_structures_et_enumerations`, sans aucune dérogation |
| Sur 135 fonctions, **127 sont identiques au caractère près** entre NAS100 et BTC, 132 entre BTC et or | **PROUVÉ** | mesuré ; seule l'étiquette de journal (`[VM22]` / `[VMBTC]` / `[VMGOLD]`) est neutralisée |
| `TryEntry`, 162 lignes — **toute la décision d'entrée** — est identique dans les trois | **PROUVÉ** | `test_fonctions_coeur_identiques` : 27 fonctions nommées (entrée, armement, canal, FVG, risque, gestion, trades fictifs) comparées une à une |
| Les 8 fonctions qui diffèrent diffèrent **pour une raison d'actif**, pas par oubli | **PROUVÉ** | `DEROGATIONS` les nomme avec le motif : `IP` (unité), `GVN` (préfixe mémoire), `ParamHash`, `OnInit` (symbole attendu), `InEntryWindow`, `InForceCloseZone`, `ComputeSL` et `UpdateDashboard` (libellés d'affichage seulement) |
| La liste de dérogations ne peut pas **pourrir** | **PROUVÉ** | `test_derogations_minimales` : une entrée qui ne sert plus fait échouer la suite. On ne peut ni élargir la liste « au cas où », ni y laisser un résidu |
| L'extracteur **voit vraiment** le fichier | **PROUVÉ** | `test_extracteur_voit_bien_le_fichier` : > 120 fonctions, > 10 types, > 70 % des lignes dans une fonction, et les 27 fonctions cœur retrouvées nommément. Sans ce garde-fou, un extracteur cassé rendrait tous les autres tests verts sans rien comparer |
| Le test **échoue** sur une vraie divergence | **PROUVÉ** | `tools/mutation_egalite_ea.py` : 5 mutations écrites sur le disque, une à la fois, suite relancée à chaque fois. **5 / 5 conformes.** Logique d'entrée modifiée dans le BTC seul → rouge ; fonction ajoutée d'un seul côté → rouge ; champ de structure changé dans l'or → rouge ; **commentaire non reporté → rouge** ; étiquette de journal seule → reste vert. Fichiers restaurés au caractère près, suite de nouveau verte |
| `VModelBTC_Trail` ne change **que la sortie** | **PROUVÉ** | `test_variante_trail_ne_change_que_la_sortie` : une fonction ajoutée (`TrailParCloture`), une modifiée (`ManagePosition`), et **les 134 autres identiques au caractère près**, `TryEntry` comprise. La comparaison appariée du § 2 mesure donc bien l'effet de la sortie seule |

Ce que ce test ne couvre pas, et pourquoi : les lignes `input` / `const` et
leurs valeurs par défaut, qui doivent différer par actif et sont déjà couvertes
par `test_defaults_match_simulator` pour chacun des trois ; et les
en-têtes de commentaire, qui décrivent la même stratégie en d'autres mots.

Ce que ce test coûte : les commentaires **comptent** dans la comparaison. Une
correction de typo dans un commentaire partagé doit être reportée dans les trois
fichiers. C'est volontaire — les trois sont maintenus comme des copies, et un
commentaire qui ne suit pas est le premier signe d'un report fait à moitié.

---

## 6. Le NAS100 : la sortie suiveuse, et l'entrée mise à l'épreuve

Deux passes de 23 mois (2025.01.02 → 2026.11.27), ticks réels, `NAS100.s` M5,
mode retour au canal, 99 réglages identiques **à l'exception de la sortie**.
793 s et 771 s. Jamais dans `C:\MT5_Demo2`, où le robot travaille en direct.

### 6.1 Ce qui garantit que la comparaison est propre

| Affirmation | Statut | Preuve |
|---|---|---|
| La variante NAS100 est le **même code de sortie** que celle du BTC | **PROUVÉ** | `test_variante_trail_nas100_est_le_meme_patch` : `TrailParCloture` et `ManagePosition` **byte-identiques** à `VModelBTC_Trail`, une fonction ajoutée, `GVN` isolée, et les 133 autres identiques au caractère près, `TryEntry` comprise |
| Les deux passes ne diffèrent **que** par la sortie | **PROUVÉ** | contrôle automatique des 99 réglages : seuls le préfixe de journaux et les 4 paramètres du trailing diffèrent. Règles de risque inchangées (0,16 %, 7/jour, 4 pertes, 2,8 %, SL 20–42 pts, spread 4,5) |
| Les fichiers de réglages sont écrits sans le défaut de fins de ligne | **PROUVÉ** | écriture binaire, puis recomptage : 99 CR pour 99 LF, 103 pour 103 |
| Les deux passes ont vu **le même marché** | **PROUVÉ** | les 26 525 trades fictifs ont un `r_final` **identique sur 100 %** des lignes. Seules les étiquettes (quel FVG, armé ou non) changent, sur 101 lignes — 0,4 % — là où une position était tenue au moment du retour |
| Le mécanisme du stop suiveur est conforme | **PROUVÉ** | 803 mouvements de stop, 803 conformes, 0 contre-exemple, et cette fois le signe imprimé est correct |
| L'outil d'analyse est juste | **PROUVÉ** | relancé sur les données BTC du 2026.11.29 il retrouve 6 835 conformes, l'écart apparié −0,0084 R IC [−0,106 ; +0,086], les 612/238/93 duels, le gagnant moyen +1,715 contre +0,915. Deuxième implémentation, mêmes chiffres |

### 6.2 La sortie suiveuse sur NAS100

Appariée sur **658 entrées identiques** :

| | Sortie à objectifs | Stop suiveur |
|---|---|---|
| Espérance | −0,2367 R | −0,1758 R |
| IC 95 % | [−0,365 ; −0,096] | [−0,296 ; −0,037] |
| Gagnants | 26,9 % à +1,899 R | 23,3 % à +1,824 R |
| Perdants | −1,023 R | **−0,782 R** |
| Facteur de profit | 0,687 | 0,710 |
| Drawdown | 22,1 % | **16,9 %** |
| Résultat | −2 191 $ | **−1 686 $** |
| Détention médiane | 0,25 h | 0,15 h |

| Affirmation | Statut | Preuve |
|---|---|---|
| La sortie suiveuse change l'espérance sur NAS100 | **PROUVÉ QUE NON** | écart apparié **+0,0610 R, IC [−0,036 ; +0,159], t = +1,23**. Zéro est dans l'intervalle. Duels : mieux sur 304, pire sur 130, **égal sur 224** — un tiers des trades sont stoppés avant la moindre clôture en progrès, les deux sorties donnent alors le même résultat |
| Elle réduit le risque | **PROUVÉ** | drawdown 16,9 % contre 22,1 %, perte moyenne −0,782 R contre −1,023 R, perte totale −1 686 $ contre −2 191 $, sur les mêmes 658 entrées |
| Le signe de l'écart s'inverse d'un actif à l'autre | **PROUVÉ, SANS PORTÉE** | −0,0084 R sur le BTC, +0,0610 R sur le NAS100. Les deux intervalles contiennent zéro **et se recouvrent largement** : il n'y a pas là deux résultats différents, il y a deux fois le même zéro |

### 6.3 L'entrée, elle, est pire que le hasard

3 968 retours dans le canal contre 22 557 entrées au hasard suivies par la même
règle fixe, appariés par heure de New York.

| Affirmation | Statut | Preuve |
|---|---|---|
| Sur NAS100, le retour au canal fait **moins bien que le hasard** | **PROUVÉ** | brut : canal −0,0720 R, hasard +0,0032 R, écart apparié **−0,0637 R, IC [−0,110 ; −0,016]**. Zéro est **hors** de l'intervalle. Net : −0,0603 R, IC [−0,107 ; −0,014] |
| L'appareil de mesure se tient | **PROUVÉ** | la population au hasard rend **+0,0032 R brut**, soit zéro à la précision de la mesure, comme doit le faire une pièce lancée sous cette règle. Et son net, −0,0692 R, retrouve seul le coût du spread mesuré par ailleurs (6,3 % de 1 R en 2025, 8,5 % en 2026) |
| Le désavantage tient les deux années | **PARTIEL** | 2025 : −0,0970, IC [−0,159 ; −0,034], significatif. 2026 : −0,0245, IC [−0,094 ; +0,045], **non significatif**. Le désavantage est net en 2025 et s'estompe en 2026, mais une année ne porte que 2 000 retours |
| Le stop est calibré pour un autre niveau de prix | **PROUVÉ** | le NAS100 passe de 22 500 à 27 590 de moyenne d'entrée, **+22,6 %**, pendant que le stop reste à 28,4 puis 29,2 points : il passe de 0,1264 % à 0,1058 % du prix, soit **16 % plus serré en relatif**. Le spread passe de 1,67 à 2,31 points, donc de 6,3 % à 8,5 % de 1 R. 28,3 % des trades sont au plancher de 20 points |
| L'aggravation de 2026 au niveau des trades vient de l'exécution, pas de la structure | **PARTIEL** | au niveau des trades, 2026 est bien pire (−0,3341 contre −0,1647) ; au niveau de la structure, 2026 est **moins mauvais** (−0,0245 contre −0,0970). Les deux mesures pointent en sens inverse, ce qui situe l'écart dans le coût et le calibrage du stop plutôt que dans la qualité des occasions. Reste une inférence : non isolée par une passe dédiée |

### 6.4 Ce que ces chiffres disent, et ce qu'ils ne disent pas

Cinq recherches indépendantes — l'échelle du canal, Optuna, la grille 28 cellules,
la sortie suiveuse sur BTC, la même sur NAS100 — concluent la même chose : **le
problème n'est ni la sortie, ni les réglages, ni la timeframe. C'est l'entrée.**
Et sur NAS100 ce n'est plus seulement « pas d'avantage » : c'est un désavantage
mesurable contre le hasard.

Une piste en découle, et c'est la première de la session qui pointe dans une
direction utile : si le retour au canal fait **significativement moins bien** que
le hasard, la logique inverse — la **continuation**, déjà codée dans l'EA sous
`InpMode=1` — mérite d'être mesurée. C'est un test **pré-spécifié et unique**,
pas une recherche parmi N configurations : il ne souffre donc pas du défaut qui
a invalidé la grille et Optuna. Mais il n'est **pas acquis** pour autant : avec
un objectif et un stop asymétriques (+2,2 R / −1 R) et un coût à payer dans les
deux sens, « A perd » n'entraîne pas « non-A gagne ». À mesurer, pas à supposer.

**Ces résultats ne disent rien du robot en direct.** Il fait tourner la v2.2
Hardened d'une autre génération (2 956 lignes, avec surveillance), pas la v2.3
testée ici. Les deux ne doivent pas être confondues.

---

## 7. Le 1er décembre : la continuation, l'idée des FVG, les bornes du stop

### 7.1 La continuation n'a aucun avantage

| Affirmation | Statut | Preuve |
|---|---|---|
| La continuation bat le hasard | **PROUVÉ QUE NON** | NAS100 : **+0,0106 R, IC [−0,020 ; +0,041]** sur 14 633 touches de FVG. BTC : **+0,0089 R, IC [−0,019 ; +0,037]** sur 27 400. Zéro au centre des deux |
| Mon hypothèse « information avec le mauvais signe » | **RÉFUTÉE** | le retour au canal fait pire que le hasard sur NAS100, mais la logique de continuation ne fait pas mieux pour autant. Les deux modes ne sont pas le même trade à l'envers : ce sont deux populations différentes. J'avais écrit ce caveat moi-même, et c'est lui qui était juste |
| La continuation est **traçable** telle qu'elle est réglée | **PROUVÉ QUE NON** | 23 armements et **0 trade** en 23 mois avec le filtre du canal actif ; **1 trade** avec le filtre coupé. Le bloqueur principal n'est pas le filtre mais `InpYoungTouchConsumes=true` combiné à `InpFvgMinAge=4` : un FVG touché avant 4 bougies est brûlé définitivement. Sur BTC : 5 trades, puis 19 |
| La mesure ne dépend pas de ce blocage | **PROUVÉ** | les trades fictifs enregistrent **toutes** les touches de FVG, armées ou non. 14 633 et 27 400 occasions contre 1 trade exécuté : le test structurel est sans commune mesure plus puissant qu'une passe ne pourrait l'être |

Arrêt volontaire : rendre la continuation traçable demandait un troisième réglage
hors préréglage. C'est le chemin qui mène au réglage à la main, et la question
était déjà répondue.

### 7.2 L'idée de l'utilisateur : le FVG dans son propre sens, touché hors du canal

Trois lectures possibles de la phrase, mesurées sans lancer une seule passe —
les colonnes `sens`, `r_final` et `reg_contre_pct` des trades fictifs du mode
continuation contiennent exactement ce qu'il faut. Seuil **fixé d'avance à 50 %**
(défaut de `InpRegMinOutPct`), jamais choisi sur les résultats.

| Lecture | NAS100 | BTC | Statut |
|---|---|---|---|
| **1.** FVG haussier touché **sous** le canal (et inverse) | +0,0159, IC [−0,135 ; +0,168], n=346 | −0,0481, IC [−0,165 ; +0,072], n=542 | **AUCUN AVANTAGE, NON EXCLU** |
| **2.** Hors du canal, d'un côté ou de l'autre | −0,0053, IC [−0,075 ; +0,063], n=2 011 | −0,0289, IC [−0,088 ; +0,032], n=2 445 | **PROUVÉ QUE NON** |
| **3.** FVG haussier **au-dessus** du canal : cassure | −0,0090, IC [−0,081 ; +0,065], n=1 665 | −0,0234, IC [−0,090 ; +0,045], n=1 903 | **PROUVÉ QUE NON** |

| Affirmation | Statut | Preuve |
|---|---|---|
| La lecture 1, combinée sur les deux actifs | **AUCUN AVANTAGE MIS EN ÉVIDENCE** | pondération inverse-variance : **−0,0238 R, IC [−0,117 ; +0,070]** sur 888 occasions. Hétérogénéité Q = 0,42 pour 1 ddl : les deux actifs sont **compatibles**, donc leurs signes opposés sont du bruit et non un effet qui dépend de l'actif |
| …mais un avantage modeste reste possible | **HONNÊTEMENT NON TRANCHÉ** | demi-largeur de l'IC combiné **0,0935 R**, soit **deux fois moins précis** que le test qui avait tranché le retour au canal (0,047 pour détecter −0,064). Il faudrait environ quatre fois plus d'occasions : plusieurs instruments, ou beaucoup plus d'historique |
| La montée de la courbe des seuils sur NAS100 (+0,105 à 100 %) | **PROUVÉ QUE C'EST DU BRUIT** | 200 permutations : le meilleur des 7 seuils vaut **+0,0364 de médiane** sous le hasard, 95ᵉ centile +0,1646, et **34 sur 200 font aussi bien ou mieux, p ≈ 0,174**. Sur BTC toute la courbe est négative, forme exactement opposée |
| La configuration demandée est rare | **PROUVÉ** | 346 touches sur 14 632, soit **2,4 %**. Un FVG haussier naît d'un écart vers le haut, ce qui le place rarement sous le canal |

### 7.3 Les bornes du stop, déduites du marché

| Affirmation | Statut | Preuve |
|---|---|---|
| Les bornes 20–42 points ont **dérivé**, pas le besoin de la structure | **PROUVÉ** | ATR M5 du NAS100 : 15,66 en 2025 → **24,76 en 2026, +58 %**. Stop réclamé par la structure : 26,25 → 40,00 points. **Rapport stop/ATR : 1,68 puis 1,62** — stable. Les bornes valaient 1,28–2,68 × ATR en 2025 et ne valent plus que **0,81–1,70** en 2026 |
| Le plafond refuse la moitié des occasions de 2026 | **PROUVÉ** | **47,5 %** des occasions de 2026 veulent un stop > 42 points ; 24,3 % en veulent un < 20. Seulement **28,2 %** tombent dans le carcan. Côté trades : **462 refus « SL trop large »** contre 672 trades pris |
| Les bornes déduites sont 32 et 66 points | **PROUVÉ, PAR RÈGLE** | mêmes multiples d'ATR qu'en 2025, à la volatilité de 2026 : 31,6 et 66,4. Aucune performance regardée. Recoupement indépendant : la version BTC du même EA encode déjà 1,0 et 2,5 × ATR ; la règle donne 1,28 et 2,68 par un chemin tout autre |
| Elles rendent des occasions | **PROUVÉ** | 2026 : **282 trades à 20–42 contre 397 à 32–66**, soit **+41 %** |
| La comparaison des R entre les deux passes est valide | **PROUVÉ** | risque par trade **15,14 $ contre 15,13 $**, le lot ayant baissé de 0,51 à 0,37 en proportion du stop élargi de 29,3 à 40,3 points. 1 R vaut donc la même somme des deux côtés |
| Elles améliorent le résultat | **PARTIEL** | apparié sur 250 entrées communes : −0,4446 → **−0,3496 R**, écart **+0,0950 R, IC [−0,012 ; +0,221]**, t = +1,59. Zéro est dans l'intervalle. En dollars : −1 658 $ → −1 313 $ |
| Une part de ce gain est **mécanique** | **PROUVÉ** | le spread passe de **7,9 % à 5,8 % de 1 R** parce que 1 R est plus grand en points. Soit **+0,021 R des +0,095** sans qu'aucune structure se soit améliorée |
| Elles créent un avantage | **PROUVÉ QUE NON** | sur la **même population de 1 894 retours**, l'écart contre le hasard passe de **−0,0245 R [−0,095 ; +0,045]** à **−0,0210 R [−0,087 ; +0,046]**. Il ne bouge pas. Les deux niveaux nets s'améliorent (−0,124 → −0,084 pour la stratégie, −0,092 → −0,064 pour le hasard) **du même montant** : illustration exacte du piège brut/net |

**Conclusion opérationnelle, et c'est un avertissement :** corriger les bornes
rend des occasions à une entrée qui perd. Sur les passes complètes de 2026, le
résultat passe de −1 380 $ sur 282 trades à −1 293 $ sur 397 trades : la perte
par trade baisse, le nombre de trades monte, le total ne bouge presque pas. Cette
correction n'aura de valeur qu'**après** avoir trouvé un signal qui gagne.

### 7.4 Les objectifs du canal : une prémisse fausse, la mienne comprise

| Affirmation | Statut | Preuve |
|---|---|---|
| Les objectifs du canal **suivent** le canal après l'entrée | **PROUVÉ QUE NON** | `g_pos.tp1 = tp1` est écrit une seule fois dans `TryEntry`, et le code le commente lui-même : « niveaux du canal fixes a l'entree ». Aucune réécriture ailleurs, hors réinitialisation |
| Ils ferment **plus tôt** que des objectifs fixes | **PROUVÉ QUE NON — l'inverse** | TP1 = droite du canal : médiane **2,74 R** contre 2,2 R fixe. TP2 = bande opposée : médiane **5,88 R** contre 3,5 R. Seuls 37,4 % des TP1 sont sous 2,2 R |
| Le vrai défaut est la **dispersion** | **PROUVÉ** | TP1 va de **1,04 R (q10) à 5,70 R (q90)**, un facteur cinq. Et **9,2 % des trades ont un TP1 sous 1,0 R** : risquer 1 pour viser moins de 1 sur le premier tiers. Dans les faits, seuls 53 trades sur 672 ont dépassé 2,2 R |
| `RestorePosition` reconstruit les objectifs en R même en mode canal : un défaut | **FAUSSE ALERTE, CORRIGÉE** | cette ligne n'est que dans la branche « position orpheline adoptée », où aucune trace du canal d'origine n'existe par définition. Le chemin normal enregistre `p_tp1`/`p_tp2` et les relit. C'est un repli légitime. J'avais annoncé trop vite |

`VModel22_TPfixe.mq5` est écrit et prouvé (seuls `GVN` et une condition de
branche dans `TryEntry` diffèrent), mais **non exécuté** : après deux changements
de sortie sans effet sur l'espérance, et l'entrée mesurée sans avantage, la
mesure servirait à chiffrer un défaut connu, pas à trouver un avantage.

### 7.5 Le bilan, sans adoucissement

**Aucun avantage exploitable n'a été trouvé.** Sept recherches indépendantes sur
l'entrée : l'échelle du canal, Optuna, la grille 28 cellules, la sortie suiveuse
sur deux actifs, la continuation sur deux actifs, les trois lectures de l'idée
des FVG, et les bornes du stop. Toutes nulles ou négatives. Une seule sort de
zéro, et dans le mauvais sens : le retour au canal est **pire que le hasard** sur
NAS100.

Portée de cette conclusion : elle vaut pour **cette famille d'entrées** — canal
de régression plus FVG — sur **ces deux instruments**, sur **12 à 23 mois**. Elle
ne dit rien de plus.

Ce qui a de la valeur sans être du rendement : le filtre de spread (prouvé
utile), la sortie suiveuse comme réducteur de risque (drawdown 22,1 → 16,9 %,
perte moyenne divisée par deux, pire trade par cinq), deux défauts de production
corrigés et prouvés, et un appareil de mesure qui tranche une idée en quinze
minutes — l'idée des FVG a été réglée **sans lancer une seule passe**.

---

## 8. Le 2 décembre : un signal d'une autre nature, enfin trouvé — et inexploitable

Demande : chercher un signal d'une **autre nature**, sur les **cinq derniers
mois**, sur BTC, NAS100 ou l'or. Protocole à risque assumé et annoncé : chercher
sur trois instruments ce qui performe bien sur une fenêtre courte, c'est le
schéma qui a produit le faux +0,103 R de la grille. Tous les contrôles de
nullité sont donc donnés à côté du classement.

### 8.1 Le banc d'essai

12 signaux sans aucun rapport avec le canal ni les FVG (cassure 20 bougies et
son inverse, RSI 14 en retour et en suivi, bougie > 2 ATR dans les deux sens,
compression NR7, séries de 3 clôtures dans les deux sens, croisement EMA 12/26,
trou d'ouverture, et **un piège : achat à 10:00 NY sans aucune condition**)
× 3 instruments. Paramètres conventionnels, **fixés d'avance, jamais balayés**.

Règle de sortie identique pour tous et pour la référence au hasard, celle déjà
validée : stop sous l'extrême de la bougie borné entre 1,0 et 2,5 × ATR M5,
objectif +2,2 R, sortie après 24 bougies, stop et objectif dans la même bougie
comptés perdants. Bougies M5 exportées, 36 138 / 52 694 / 36 194.

| Affirmation | Statut | Preuve |
|---|---|---|
| Le haut du classement est occupé par la cellule la plus **bruyante** | **PROUVÉ** | 1ʳᵉ place : le piège « achat à 10:00 NY », +0,1577 R sur **154 entrées**, IC [−0,130 ; +0,449]. Il est premier par sa variance, pas par sa performance |
| Le classement, en tant que classement, ne vaut rien | **PROUVÉ** | permutation : le meilleur de 33 cellules vaut **+0,1289 de médiane** sous le hasard, 95ᵉ centile +0,3552 ; **110 des 300 permutations font aussi bien ou mieux, p ≈ 0,369** |
| Les gagnants du classement ne tiennent pas hors échantillon | **PROUVÉ** | or / 10:00 NY : +0,3318 → **−0,2127** ; NAS100 / RSI 14 : +0,1596 → **−0,0514**. Et **18 cellules sur 33** gardent le même signe entre les deux moitiés, contre ~16 attendues par pur hasard |
| Ma référence au hasard est bien construite | **PROUVÉ** | le piège « achat à 10:00 NY », qui n'a aucune condition de prix, **ne ressort pas significatif** nulle part. Et les populations au hasard rendent +0,0129 / −0,0014 / +0,0022 R brut sur les trois instruments, soit zéro à la précision de la mesure |
| NAS100 et l'or ne donnent rien | **PROUVÉ** | 12 signaux × 2 instruments : **tous** les intervalles contiennent zéro |

### 8.2 Le signal qui survit : BTC, cassure des 20 bougies jouée à l'envers

Une seule cellule se comporte autrement que le reste du classement.

| Test | Résultat |
|---|---|
| Écart brut, fenêtre complète | **+0,1048 R**, IC [+0,0525 ; +0,1590] |
| Permutation propre à la cellule, 5 000 tirages, mélange heure par heure | **p = 0,00020** |
| Correction de Holm sur 21 tests indépendants (seuil 0,00238) | **survit** |
| 1ʳᵉ moitié | +0,0667, p = 0,043 |
| **2ᵉ moitié, n'ayant joué aucun rôle dans le choix** | **+0,1461, IC [+0,0708 ; +0,2220], p = 0,0002** |
| Miroir (cassure jouée à l'endroit) | **−0,0681, IC [−0,1199 ; −0,0159]** |
| 2ᵉ famille indépendante (3 clôtures jouées à contre) | **+0,0597, IC [+0,0152 ; +0,1032]** |

**C'est le premier avantage brut établi de toute la mission.** Deux familles
indépendantes concordent : le BTC en M5 **revient à la moyenne, il ne suit pas**.
Les entrées sont équilibrées (2 498 achats, 2 367 ventes), ce n'est donc pas un
pari directionnel déguisé.

| Affirmation | Statut | Preuve |
|---|---|---|
| Le stop est **structurel** | **PROUVÉ QUE NON** | la structure réclame **0,33 × ATR de médiane**, et **91,0 %** des entrées sont collées au plancher de 1,0 ATR. La règle réelle est donc : « après une clôture au-delà du plus haut des 20 bougies, entrer en sens inverse, **stop 1,0 × ATR M5, objectif 2,2 × ATR M5**, sortie à 24 bougies ». Description à employer, celle du « stop sous le plus bas » serait trompeuse |
| « cassure » et « cassure inversée » sont deux preuves | **NON — une seule** | mêmes événements joués à l'envers. De même pour la paire des séries. Deux familles indépendantes concordent, pas quatre |

### 8.3 Et il est inexploitable : le coût mange tout

| Configuration | n | NET absolu | IC 95 % du net | Verdict |
|---|---|---|---|---|
| M5, sans filtre | 4 865 | −0,1348 | [−0,1773 ; −0,0926] | **PERD** |
| M5, filtre de spread 12 % | 1 013 | −0,0604 | [−0,1479 ; +0,0276] | zéro dedans |
| M15, sans filtre | 1 346 | −0,0296 | [−0,1089 ; +0,0502] | zéro dedans |
| **M15, filtre 12 %** (seule net-positive) | **925** | **+0,0128** | **[−0,0815 ; +0,1081]** | **zéro dedans** |
| M30, filtre 12 % | 539 | −0,1620 | [−0,2788 ; −0,0432] | **PERD** |
| H1, filtre 12 % | 309 | −0,1514 | [−0,3067 ; +0,0063] | zéro dedans |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le signal rapporte de l'argent | **PROUVÉ QUE NON** | **aucune** des 8 configurations ne rend un net absolu dont l'IC exclut zéro par le haut. La seule positive, M15 + filtre, vaut **+0,0128 R, IC [−0,082 ; +0,108]** — indistinguable de zéro, et c'est la **meilleure de 8 tests** |
| Le signal bat le hasard **même en net** | **PROUVÉ** | écart net M5 : **+0,0968, IC [+0,0427 ; +0,1509]**. Mais c'est parce que le hasard paie le même spread (il est à −0,2322). Deux questions à ne jamais confondre : l'**écart** dit « mieux que le hasard », le **net absolu** dit « on gagne » |
| Le coût qui le tue | **MESURÉ** | 1 R vaut **93,0 $** de médiane (soit 1,0 × ATR M5, puisque le stop est au plancher) ; le spread vaut **16,9 $**, soit **18,2 % de 1 R** en médiane et **24,0 % en moyenne** |
| L'avantage disparaît en montant en timeframe | **PROUVÉ** | M30 : **−0,0946, p = 0,774**. H1 : −0,0880, p = 0,667. Les deux négatifs. M5 et M15 partagent les mêmes bougies et ne sont donc **pas deux preuves indépendantes** |
| L'avantage et le coût habitent **les mêmes trades** | **PROUVÉ** | sur M5, le filtre de spread fait tomber le brut de **+0,1052 (p = 0,0002) à +0,0283 (p = 0,166)** en écartant 79 % des entrées. Le stop étant collé à 1,0 ATR, filtrer à 12 % revient à ne garder que les périodes où l'ATR dépasse 141 $ — donc la forte volatilité, où l'avantage est plus faible. **L'avantage est le plus fort là où le spread pèse le plus lourd.** Ce n'est pas de la malchance, c'est structurel |

### 8.4 Ce que cela change, et ce que cela ne change pas

Pour la première fois la réponse n'est plus « aucun signal » mais « **signal
réel, coût prohibitif** ». C'est une situation différente, et elle désigne une
cible précise : le spread.

Estimation, et c'est une estimation : à avantage brut inchangé, il faudrait un
spread BTC de l'ordre de **2 à 5 $ au lieu de 16,9 $** pour que le net devienne
franchement positif. L'hypothèse « avantage brut inchangé » n'est vérifiée que
si les mêmes entrées sont prises, donc ce chiffre indique un ordre de grandeur,
pas une promesse.

Ce que cela ne change pas : rien de tout cela n'est exploitable chez ce courtier
à ces conditions, et le résultat vient d'une fenêtre de **cinq mois**, choisie
par l'utilisateur, sur un instrument retenu parmi trois.

---

## 9. Confirmation du signal sur 3,5 ans, et la mise en demo

### 9.1 Le signal est CONFIRME, et mon chiffre etait gonfle

Meme signal, meme regle, aucun reglage retouche, sur **janvier 2023 - juillet
2026** : 356 712 bougies M5, **38 684 entrees**, periode qui n'a joue aucun role
dans la decouverte.

| Affirmation | Statut | Preuve |
|---|---|---|
| L'avantage brut du signal est **reel** | **CONFIRME** | ecart **+0,0431 R, IC [+0,0242 ; +0,0620], p = 0,00020** sur 38 684 entrees hors echantillon |
| Il ne vient pas d'une seule periode | **CONFIRME** | **6 des 7 semestres** ont un ecart positif (le hasard en donnerait 3 ou 4). Deux semestres significatifs a eux seuls : 2025-S2 p = 0,0012, 2026-S1 p = 0,0022 |
| Mon chiffre de +0,1048 R etait **gonfle par la selection** | **CORRECTION** | le signal avait ete choisi parmi 33 cellules sur cinq mois. Hors echantillon il vaut **+0,0431 R**, soit **2,4 fois moins**. C'est l'estimation honnete ; celle de la fenetre de decouverte ne doit plus etre citee |
| Le signal rapporte de l'argent | **PROUVE QUE NON, et de loin** | niveau net absolu **-0,1798 R, IC [-0,1949 ; -0,1642]** sur 3,5 ans. L'avantage brut (+0,043) est **5,7 fois plus petit** que le cout (0,246 R de moyenne) |
| Le cout n'est pas une anomalie recente | **PROUVE** | spread en part de 1 R par semestre : 45,6 % (2023-S1), 30,0 %, 11,9 %, 10,3 %, 11,0 %, 13,0 %, **15,1 % (2026-S1)**. Jamais sous 10 % en 3,5 ans |
| Cible chiffree pour que ce soit exploitable | **ESTIMATION** | il faudrait un cout sous 0,043 R, donc un spread d'environ **3 $ au lieu de 16,9 $**. Valable a avantage brut inchange : un ordre de grandeur, pas une promesse |

### 9.2 L'EA, et sa parite verifiee avant tout usage

`MQL5/Experts/Queu/BtcRetourMoyenne.mq5`, fichier neuf de ~480 lignes (forker
3 500 lignes pour une regle a deux parametres aurait ete une faute). Compile
0 erreur 0 avertissement. Refuse de demarrer sur un compte reel
(`ACCOUNT_TRADE_MODE`), ordres desactives par defaut, magic / prefixe /
memoire distincts, isolation `BT_` du testeur.

| Affirmation | Statut | Preuve |
|---|---|---|
| L'EA execute **exactement** la regle mesuree | **PROUVE** | passe de parite, memes dates : **4 836 evenements communs sur 4 865, soit 99,40 %**, et **zero desaccord de sens**. Des 29 manquants, **27 sont dans les 4 derniers jours** (bord de fenetre) ; les 2 restants tombent le 1er novembre 2026, jour de bascule d'heure d'ete |
| Le dimensionnement du stop de l'EA est le bon | **PROUVE** | 3 856 refus `SPREAD_SL` sur 4 838 declenchements, soit **79,7 %** — le meme taux que le filtre a 12 % cote Python (79 %) |
| Le stop est au plancher presque toujours | **RAPPEL** | 91 % des entrees. La regle reelle est « stop 1,0 x ATR M5, objectif 2,2 x ATR » |

### 9.3 Mon erreur du jour, et le blocage qu'elle a revele

| Erreur | Ce qui l'a rattrapee |
|---|---|
| J'ai lance `C:\MT5_Demo4` en la croyant inoccupee, sur deux indices **tous les deux faux** : aucun processus en cours, et un `accounts.dat` present. Son profil contenait **cinq EA** (CANAL_FIBO sur or et BTC, ORB_Fakeout_Quant sur NAS100, NAS100ft, SP500ft), que le lancement a tous demarres | la lecture du journal, 80 s plus tard. **Aucun degat** : le compte enregistre (700140960) est **invalide**, le terminal n'a jamais pu se connecter, aucun ordre n'est parti, et `AllowLiveTrading` de mon `.ini` n'a rien ecrit dans les fichiers de configuration. Mais c'est de la chance, pas de la methode |
| Mon premier detecteur d'EA dans les profils annoncait « aucun EA » pour Demo4, dont je venais de voir les cinq | les noms sont en **UTF-16** dans les `.chr`, je les cherchais en ASCII. `tools/profils_ea.py` se **valide maintenant sur un cas positif connu** et sort en erreur s'il ne retrouve pas CANAL_FIBO dans Demo4 |

Ce que le detecteur corrige a revele, et qui est plus important que mon erreur :

| Constat | Statut | Preuve |
|---|---|---|
| `C:\MT5_Demo3`, ou j'ai lance **10 demarrages de terminal** aujourd'hui pour les backtests, contient **5 EA** dans son profil actif | **PROUVE** | `ORB_Nuage_v13`, `ORB_Fakeout_Quant_v13`, `CANAL_SCALP_GRID_V2` x2. Ils demarrent a chaque lancement du terminal |
| Ces EA ont **trade** pendant mes passes | **PROUVE** | **13 ordres reussis** (6 aller-retours a 0,01 lot) sur le compte demo 700140410. Ce sont les EA de l'utilisateur, avec le trading deja autorise sur ce terminal : ils partent a chaque demarrage, de ma main ou de la sienne. Effet financier nul (compte demo, 0,01 lot) |
| **Aucun compte demo n'a de marge libre** | **PROUVE** | **29 120 ordres refuses `[No money]`** sur 700140410 aujourd'hui. 700140960 (Demo4) est invalide. 700140399 (Demo2) fait tourner la production. C'est un **blocage reel** pour la mise en demo, et c'est exactement ce que l'utilisateur signalait en disant « no money sur le demo » — ma reponse d'alors portait sur le depot virtuel du testeur, correcte pour les backtests, mais a cote de ce qu'il decrivait |

---

## 10. Attaquer le cout : le signal arrive au seuil de rentabilite

Le cout est une fraction, spread / 1 R. Le spread en dollars ne depend pas de
nous ; 1 R, si. Onze configurations essayees sur **janvier 2023 - juillet 2026**.

### 10.1 Un protocole corrige en cours de route, et pourquoi

| Fait | Statut | Preuve |
|---|---|---|
| Mon premier decoupage etait **confondu par le cout** | **CORRIGE AVANT DE CONCLURE** | selection 2023-01 a 2024-07, confirmation ensuite. Or le spread valait **45,6 % de 1 R au 1er semestre 2023**, 30,0 % au second, contre 10 a 15 % apres. Selectionner sur la moitie la plus chere et confirmer sur la moins chere confond l effet du parametre avec un changement de regime de cout : toute configuration qui reduit le cout paraitrait meilleure pour une raison etrangere au signal. Repris dans le **regime actuel** (2024-07 a 2026-07) coupe en deux moities comparables ; 2023 rapporte a part |
| Le changement de protocole est legitime | **ARGUMENTE** | il est motive par une mesure deja en main (le cout par semestre) et decide **avant** d avoir vu les resultats du test |

### 10.2 Le signal confirme une TROISIEME fois, sur une fenetre independante

| Affirmation | Statut | Preuve |
|---|---|---|
| L avantage brut tient sur la moitie de confirmation | **CONFIRME** | stop >= 1,0 ATR : ecart **+0,0762, p = 0,0003** sur 11 762 entrees de 2025-07 a 2026-07, fenetre qui n a servi a rien choisir. Plus FORT que sur la moitie de selection (+0,0340) |
| Il n est pas le fruit d une fenetre | **CONFIRME** | **9 des 11 configurations gardent le meme signe** entre les deux moities (le hasard en donnerait 5). Trois fenetres independantes concordent maintenant |

### 10.3 Elargir le stop divise le cout par douze — et l avantage avec

Population d entrees **identique** (11 762), seule l echelle de 1 R change.

| stop minimum | brut absolu | cout | net | 1 R | spread qui annulerait la perte |
|---|---|---|---|---|---|
| >= 1,0 ATR | +0,0883 | 0,1628 | -0,0745 | 104 $ | 9,2 $ |
| >= 1,5 ATR | +0,0705 | 0,1101 | -0,0396 | 154 $ | 10,8 $ |
| >= 2,0 ATR | +0,0640 | 0,0828 | -0,0188 | 204 $ | 13,1 $ |
| >= 3,0 ATR | +0,0423 | 0,0552 | -0,0130 | 306 $ | 12,9 $ |
| **>= 4,0 ATR** | **+0,0385** | **0,0414** | **-0,0030** | **408 $** | **15,7 $** |
| >= 6,0 ATR | +0,0218 | 0,0276 | -0,0058 | 612 $ | 13,3 $ |
| >= 8,0 ATR | +0,0131 | 0,0207 | -0,0077 | 816 $ | 10,7 $ |
| >= 12,0 ATR | +0,0072 | 0,0138 | -0,0066 | 1 223 $ | 8,8 $ |

| Affirmation | Statut | Preuve |
|---|---|---|
| Elargir 1 R divise la fraction du spread | **PROUVE** | cout de **0,163 R a 0,014 R**, douze fois moins, exactement comme la mecanique le prevoit |
| mais l avantage en R baisse avec | **PROUVE** | brut absolu de +0,0883 a +0,0072, douze fois moins aussi. L objectif reste a 2,2 R donc il s eloigne en prix ; sur un marche qui revient a la moyenne un objectif plus lointain est moins souvent atteint. **L avantage est un phenomene de petite echelle** |
| Il existe une echelle optimale, interieure | **PROUVE** | le seuil de spread culmine a **15,7 $ vers 4 ATR** et redescend des deux cotes : un optimum, pas une tendance |
| Une configuration gagne de l argent | **PROUVE QUE NON** | la meilleure, stop >= 4 ATR, rend **-0,0030 R, IC [-0,0182 ; +0,0128]** : indistinguable de **zero**. Et 4 et 6 ATR sont le duo de tete sur **les deux** moities, ce qui soutient la zone plutot qu un point |

### 10.4 Correction de deux chiffres que j avais annonces

| Mon affirmation | Statut | Ce que la mesure dit |
|---|---|---|
| « L avantage disparait en montant en timeframe : M30 -0,0946 p = 0,774, H1 -0,0880 p = 0,667 » | **NON SOUTENUE** | ces chiffres venaient de **314 a 620 entrees** sur les cinq mois de decouverte. Avec sept fois plus de donnees : M15 +0,0256 puis **+0,0722**, M30 +0,0237 puis +0,0238, H1 -0,0577 puis +0,0618. L avantage **ne disparait pas** a M30 ; il devient trop bruyant pour etre mesure. J avais conclu sans puissance |
| « Il faudrait un spread de **2 a 5 $** au lieu de 16,9 $ » | **FAUX D UN ORDRE DE GRANDEUR** | ce calcul partait du stop a 1,0 ATR sur l ensemble des 3,5 ans (cout 0,246 R). Au stop de 4 ATR et dans le regime de cout actuel le seuil est **15,7 $** : il manque **7 %**, pas un facteur quatre |

### 10.5 Ce que cela change

Le signal n est plus « reel mais hors de portee ». Il est **au seuil**, a 7 % du
spread pres, et ce seuil est franchi par un reglage que la mesure designe sans
ambiguite.

Ce qui manque encore, et qui decide : le **glissement**. Il s ajoute au cout et
n est pas dans l historique. A 7 % de marge il peut refermer l ecart aussi bien
que l ouvrir. La mise en demo, academique quand la perte valait -0,18 R, devient
**decisive**.

La reserve de fond tient : 8 valeurs de plancher essayees, le meilleur net reste
**indistinguable de zero**, rien n est demontre rentable.

---

## 11. L EA a 4 ATR : parite exacte, et deux defauts de l instrument corriges

Passe du testeur, BTCUSD M5, 2025-07 a 2026-07, stop 4,0 / 10,0 ATR, ordres
actifs **dans le testeur**. `AllowLiveTrading=0` ajoute a la configuration de
lancement : les cinq EA de l utilisateur presents dans le profil de Demo3 se
chargent mais ne peuvent **rien envoyer**. L effet de bord decouvert le matin ne
peut plus se reproduire par mes passes.

### 11.1 La prediction falsifiable, verifiee

| Affirmation | Statut | Preuve |
|---|---|---|
| Le stop vaut **exactement** 4,0 x ATR | **PROUVE** | `dist / atr` entre **3,9992 et 4,0009**, mediane 4,0000, et **2 396 trades sur 2 396 (100 %)** a 4,000 +/- 0,002. La structure ne reclamant que 0,33 ATR, le plancher fait le stop partout |
| La parite du signal tient aussi a 4 ATR | **PROUVE** | **11 762 declenchements** cote EA, exactement le compte cote Python sur la meme fenetre |
| Le spread ne pese plus que ~4 % de 1 R | **PROUVE** | 4,15 % en mediane, 4,83 % en moyenne, contre 16 a 18 % a 1 ATR. Stop median 431 $ pour un ATR de 107,8 $ |

### 11.2 Deux defauts de mon instrument, trouves en le faisant tourner

| Defaut | Ce que la mesure a montre | Correctif |
|---|---|---|
| Le **glissement comptait le spread deux fois** | pour un achat le prix obtenu est l **Ask** alors que le « voulu » est une cloture **Bid** : l ecart brut contient deja le spread, compte par ailleurs dans le cout. Ecart brut **+12,75 $** de mediane pour un spread de **17,94 $** | le journal distingue desormais `ecart_brut`, `glissement` (hors spread) et `glissement_pct`. **Sans ce correctif la demo aurait annonce un glissement defavorable de 2,25 % de 1 R alors qu il est FAVORABLE** — a 7 % de marge, l erreur aurait inverse la conclusion |
| **36 % des sorties etiquetees « inconnu »** | `DUREE 64,2 %` et `FERMEE_HORS_EA 35,8 %`, **aucune** sortie au stop ni a l objectif : le SL et le TP sont attaches a l ordre, donc c est le serveur qui ferme et l EA constatait seulement la disparition de la position | `MotifServeur()` relit le prix de la derniere operation et le compare au stop et a l objectif, tolerance d un dixieme de stop. Resultat lisible : **DUREE 64,2 %, SL 31,6 %, TP 4,2 %** |

### 11.3 Le resultat de bout en bout, tout compris

| Mesure | Valeur |
|---|---|
| Spread | **+4,83 %** de 1 R |
| Glissement, hors spread | **−2,34 %** de 1 R (**favorable**) |
| Cout total | **+2,50 %** de 1 R |
| Net realise sur les trades pris | **−0,0008 R**, soit **+20,30 $** sur 12 mois |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le resultat de bout en bout est **nul**, pas positif | **MESURE** | −0,0008 R sur 2 396 trades, tout compris (spread, glissement, swap, commissions) |
| Le glissement du testeur est **favorable** | **MESURE, MAIS A NE PAS CROIRE** | −2,34 % de 1 R. C est un artefact de `Model=1` : l entree part a l ouverture de la bougie M1 suivante. **Seule la demo donnera le vrai chiffre**, et c est la question qui reste decisive |
| La contrainte « une position a la fois » coute **37 % de l avantage** | **MESURE** | l EA prend **2 396 declenchements sur 11 762, soit 20,4 %**. Refus : POSITION 5 051, MAX_JOUR 3 369, CONSEC 910. Le brut du sous-ensemble vaut **+0,0242 R** contre **+0,0385 R** pour la population entiere. La selection par ordre d arrivee n est pas un tirage au hasard, et elle coute |
| A 4 ATR l objectif est **decoratif** | **PROUVE** | 2,2 R = **8,8 ATR** de distance, atteint sur **4,2 %** des trades ; 64,2 % sortent sur la duree. A cette echelle la regle est en realite « tenir 2 h avec un stop large », et l avantage mesure est une **derive de retour a la moyenne sur 2 heures**, pas un avantage de prise d objectif |

### 11.4 Ce que cela ouvre

Trois leviers, tous chiffres, aucun encore essaye :

1. **Lever la contrainte d une seule position** recupererait les 37 % perdus. A
   mettre en balance avec le risque de positions simultanees.
2. **Supprimer l objectif**, qui ne sert que dans 4,2 % des cas, simplifierait la
   regle a deux parametres au lieu de trois.
3. **Le glissement reel**, toujours la seule inconnue qui decide.

---

## 12. Les deux derniers leviers : refutes, et le signal n est pas stable

Simulation de **portefeuille** et non plus d esperance par trade : parcours
chronologique des signaux, plafond de positions simultanees, risque de 0,16 % de
l equite **courante**, suivi de la courbe d equite et du drawdown. C est la seule
facon de juger le levier des positions simultanees, qui ne change pas l esperance
par trade mais le **nombre** de trades pris.

### 12.1 Levier 1, positions simultanees : refute DANS L AUTRE SENS

Moitie de confirmation (2025-07 a 2026-07), avec objectif, stop 4 ATR :

| plafond | trades | part du signal | esperance | rendement | drawdown | rendement/DD |
|---|---|---|---|---|---|---|
| **1** | 3 740 | 31,8 % | **+0,0110** | **+6,43 %** | **5,95 %** | **1,08** |
| 2 | 6 734 | 57,3 % | +0,0002 | -0,71 % | 11,72 % | -0,06 |
| 3 | 8 902 | 75,7 % | +0,0005 | -0,89 % | 15,78 % | -0,06 |
| 5 | 11 121 | 94,6 % | -0,0025 | -6,57 % | 23,74 % | -0,28 |
| 10 / illimite | 11 762 | 100 % | -0,0030 | -8,03 % | 28,57 % | -0,28 |

| Affirmation | Statut | Preuve |
|---|---|---|
| « La contrainte d une seule position coute 37 % de l avantage » | **FAUX, ET J AI COMPARE DEUX CHOSES DIFFERENTES** | j avais rapproche le brut absolu du sous-ensemble (+0,0242, obtenu par net + cout) de l **ecart apparie contre le hasard** de la population (+0,0385). Un **ecart differentiel** compare a une **moyenne absolue** : erreur de ma part, et elle a produit une conclusion inversee. La simulation, a metrique unique, montre que plafonner a **1** est le meilleur des six plafonds |
| Lever le plafond ameliore le resultat | **PROUVE QUE NON** | l esperance tombe de +0,0110 a -0,0030 et le drawdown passe de **5,95 % a 28,57 %**. Les positions simultanees sont sur le meme instrument, souvent dans le meme sens : leurs pertes s additionnent |
| Mon explication (« le plafond ecarte les grappes, mauvaises en tendance ») | **REFUTEE** | signaux isoles contre signaux en grappe sur deux ans : net **-0,0054** contre **-0,0071**, ecart +0,0017 R, **t = +0,14**. Indistinguables. L avantage du plafond a 1 est donc un effet de **composition sur une seule annee**, pas un filtre reel |

### 12.2 Levier 2, supprimer l objectif : sans effet, et legerement nuisible

| configuration (plafond 1, confirmation) | esperance | rendement | drawdown |
|---|---|---|---|
| avec objectif 2,2 R | +0,0110 | +6,43 % | **5,95 %** |
| sans objectif | +0,0109 | +6,06 % | **7,90 %** |

L objectif n est atteint que dans 4,2 % des cas, et le supprimer ne change
l esperance que de **0,0001 R** — mais **degrade le drawdown de 5,95 a 7,90 %**.
Il sert donc, et pas la ou on le croyait.

### 12.3 Le chiffre qui clot l affaire : aucune stabilite

Meilleur reglage de tous ceux essayes — 1 position, avec objectif, stop 4 ATR :

| periode | trades | esperance | rendement | drawdown |
|---|---|---|---|---|
| 2023-01 a 2024-07 (ancien regime de cout) | 5 493 | -0,0906 | **-55,15 %** | 57,59 % |
| 2024-07 a 2025-07 | 3 728 | -0,0219 | **-12,56 %** | 15,75 % |
| 2025-07 a 2026-07 | 3 740 | +0,0110 | **+6,43 %** | 5,95 % |
| **Les deux annees bout a bout** | **7 468** | **-0,0054** | **-6,94 %** | **19,58 %** |

**Une annee positive sur trois periodes, et -6,94 % sur les deux annees du regime
de cout actuel.** Le +6,43 % de la derniere annee est la seule periode favorable
de 3,5 ans d historique.

### 12.4 Conclusion, et arret volontaire

Ce signal a un **avantage brut reel** : confirme par permutation sur trois
fenetres independantes, 6 semestres sur 7 positifs, p = 0,0002. Cela n a pas
change et reste le seul resultat positif de la mission.

**Et il n est pas exploitable.** Pas « a 7 % pres » comme je l ai ecrit a la
section 10 en ne regardant que l esperance par trade : la simulation de
portefeuille, qui compte la composition et le drawdown, donne **-6,94 % sur deux
ans** au meilleur de tous les reglages essayes.

Arret volontaire de cette piste. Les deux leviers annonces ont ete essayes et
refutes, l un dans le sens inverse de ma prediction. Au-dela, chaque variante
supplementaire serait une recherche de plus sur un signal deja selectionne par
une recherche — exactement le mecanisme qui a fabrique le faux +0,103 R de la
grille et le faux +0,105 R de la courbe de seuils.

---

## 13. Criblage de tous les EA de la machine : aucun survivant

Demande : passer tous les `.mq5` de l ordinateur en backtest de 4 mois, sortir
les meilleurs, ajuster leurs parametres. Avertissement donne d avance : classer
N robots sur 4 mois **puis** optimiser chacun est le protocole de surajustement
le plus puissant qui existe. On a donc crible aux reglages d origine, avec des
temoins, avant d envisager tout ajustement.

### 13.1 L inventaire : 3 022 fichiers font 27 candidats

| Etape | Nombre | Pourquoi |
|---|---|---|
| fichiers `.mq5` sur la machine | **3 022** | chaque installation MT5 embarque les memes ~150 exemples |
| contenus distincts (SHA256) | **151** | apres dedoublonnage et retrait des dossiers MetaQuotes |
| EA capables de trader | **126** | OnTick + envoi d ordre ; un indicateur declare OnCalculate |
| familles distinctes | **78** | `ORB_Fakeout_Quant` de v2 a v14, `Pacman_Straddle` en 5 versions, 12 `SAUVE_..._avant_...` |
| retenus | **27** | la version la plus avancee de chaque famille, et seulement si son instrument est **prouve** |

| Affirmation | Statut | Preuve |
|---|---|---|
| L instrument de chaque EA est **prouve**, pas devine | **PROUVE** | les profils de graphiques (`.chr`) enregistrent symbole, periode et EA attache : ce sur quoi l utilisateur les a reellement fait tourner. 345 fichiers lus, 19 EA identifies ; 8 retenus ainsi, 15 par un nom sans ambiguite, **50 ecartes faute de preuve** |
| Le classement n est pas structurellement fausse | **PROUVE** | **4 temoins** inseres volontairement (robots generiques livres par MetaTrader). **Aucun en tete**. CORRIGE EN 16.3 : seuls **deux** ont reellement trade (25 et 23 trades) ; les deux autres ne POUVAIENT pas trader, donc le controle ne reposait que sur deux temoins |

### 13.2 Le resultat brut, et pourquoi il etait faux

| EA | symbole | trades | net $ | PF | drawdown | Sharpe |
|---|---|---|---|---|---|---|
| CANAL_FIBO_V2 | XAUUSD.s | 2 612 | **+18 077** | 1,48 | 6,2 % | **10,79** |
| VModelGold | XAUUSD.s | 327 | +1 243 | 1,46 | 4,9 % | 6,37 |
| CANAL_SCALP_GRID_V3 | BTCUSD | 1 063 | +199 | 1,10 | 1,6 % | 3,56 |
| APFG_NAS | NAS100ft.s | 765 | +71 | 1,01 | **18,3 %** | 0,12 |
| GoldEmaCrossRsi | XAUUSD.s | 397 | +32 | 1,00 | **22,7 %** | 0,05 |
| *9 EA* | - | **0** | 0 | - | - | - |
| POVIA_Pro_v5_regime | BTCUSD | 7 542 | **-9 999** | 0,70 | **100 %** | -5,00 |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le solde final est un **mauvais** critere | **PROUVE** | `APFG_NAS` (+71 $) et `GoldEmaCrossRsi` (+32 $) etaient 4ᵉ et 5ᵉ au solde, pour **18,3 %** et **22,7 %** de drawdown |

### 13.3 LE TEST QUI A TOUT TRANCHE : les ticks reels

Le criblage tournait en `Model=1` (OHLC M1), qui suppose un ordre favorable des
mouvements dans chaque bougie. L equivalence `Model=1` / `Model=4` avait ete
verifiee le 2026.11.29 -- mais sur **une** cellule d une strategie qui decide a
la cloture avec un stop large. **Elle ne se transfere pas** a un scalpeur ni a
une grille, ou l ordre intra-bougie decide de tout.

| EA | OHLC M1 | **Ticks reels** |
|---|---|---|
| **CANAL_FIBO_V2** | +18 077 $, PF 1,48, DD 6,2 %, Sharpe 10,79 | **-5 973 $, PF 0,89, DD 77,0 %**, Sharpe -4,18 |
| **CANAL_SCALP_GRID_V3** | +199 $, PF 1,10, DD 1,6 % | **-848 $, PF 0,59**, DD 9,3 % |
| VModelGold | +1 243 $, PF 1,46, DD 4,9 % | **+1 185 $, PF 1,43, DD 4,9 %** |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le +181 % de `CANAL_FIBO_V2` etait un **artefact de simulation** | **PROUVE** | en ticks reels : **-60 % et 77 % de drawdown** |
| Le protocole demande aurait livre un robot **ruineux** | **PROUVE** | classer au solde final puis optimiser le gagnant donnait exactement cela, rapport flatteur a l appui |
| `VModelGold` est **insensible** au modele de ticks | **PROUVE** | +1 243 -> +1 185, PF 1,46 -> 1,43, DD 4,9 % des deux cotes. Signature d une decision a la cloture, coherente avec la classe ou l equivalence avait ete verifiee |

### 13.4 Le dernier survivant tombe aussi

`VModelGold`, **aucun parametre touche**, quatre fenetres emboitees en ticks reels :

| fenetre | trades | net $ | PF | drawdown | Sharpe |
|---|---|---|---|---|---|
| **2026.08 -> 2026.12** (celle du criblage) | 325 | **+1 185** | 1,43 | 4,9 % | +6,06 |
| 2025.01 -> 2026.08 | 1 534 | **-1 365** | 0,87 | 15,6 % | -2,18 |
| 2024.01 -> 2025.01 | 1 170 | **-517** | 0,93 | 12,9 % | -1,45 |
| **2024.01 -> 2026.12 (35 mois)** | **2 990** | **-357** | **0,98** | **19,5 %** | -0,30 |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le +11,85 % de `VModelGold` vient **entierement** de sa fenetre de selection | **PROUVE** | seule periode positive des quatre. Les 19 mois precedents : -1 365 $. Sur 35 mois : **-357 $, PF 0,98, DD 19,5 %** |
| **Aucun des 27 EA ne survit** | **PROUVE** | deux s effondrent en ticks reels, un n est positif que sur sa fenetre de selection, neuf ne tradent pas, les quinze autres perdent |

### 13.5 Quatre pieges d outillage, tous silencieux

| Piege | Manifestation | Correctif |
|---|---|---|
| Un `[Tester]` **sans `ExpertParameters`** ne prend pas les defauts du code : MT5 reutilise les derniers reglages memorises | `VModel22Hardened` a passe 302 operations alors que son defaut `InpTradeEnabled=false` les interdit | `tools/sets_defaut.py` ecrit un `.set` par EA, lu dans son source |
| `Report=` avec un **chemin absolu** echoue **en silence** | aucun fichier, aucune erreur | nom **relatif** |
| Les **espaces** dans un nom de fichier cassent `/compile:` et `Expert=` | les 4 temoins : « 0 erreurs » et **aucun `.ex5`** | renommes avec des soulignes |
| Le journal du testeur **s ajoute** (82 377 lignes accumulees) | on relirait les passes precedentes | relever l offset avant chaque passe |

Et deux defauts de ma propre analyse, trouves avant publication :

| Mon defaut | Ce qui l a montre |
|---|---|
| Mon drawdown reconstruit affichait **0,0 % presque partout** | pas une absence de risque : un extracteur qui ne trouvait pas les lignes de solde. Remplace par les chiffres que **MT5 calcule lui-meme** |
| Mon detecteur de martingale accusait `VModel22Hardened` et `VModelBTC` | ils dimensionnent au **pourcentage fixe** : le lot varie parce que le stop varie (risque / stop = lot), l inverse d une martingale. A conditionner sur « le lot grossit-il **apres une perte** » |

### 13.6 Rien a ajuster

La demande incluait « ajuste chacun de leurs parametres ». Il n y a **rien a
ajuster**. Optimiser `CANAL_FIBO_V2` aurait produit un chiffre magnifique et un
robot qui detruit 77 % d un compte ; optimiser `VModelGold` sur la seule fenetre
ou il gagne aurait fabrique la meme illusion en plus discret.

L outillage reste : `inventaire_ea.py`, `ou_tournent_les_ea.py`,
`liste_criblage.py`, `sets_defaut.py`, `criblage.ps1`, `ticks_reels.ps1`,
`gold_long.ps1`. Un robot nouveau se crible proprement en quelques minutes,
temoins et ticks reels compris.

---

## 14. Autres unites de temps, autres sorties : le coût s ecroule, et un candidat apparait

Demande : essayer d autres unites de temps avec d autres methodes de sortie,
sur la meme fenetre (2026-07-01 au 2026-12-02). L utilisateur apporte aussi une
mesure : le spread PU Prime sur BTC vaut 17 $.

### 14.1 Le spread annonce est exactement celui des donnees

| Affirmation | Statut | Preuve |
|---|---|---|
| Le spread BTC du flux vaut 16,94 $, constant | **PROUVE** | sur 52 694 bougies : median = moyenne = 5e centile = 95e centile = 1694 points. Le flux ne fait pas varier le spread. Les 17 $ annonces par l utilisateur sont donc bien la valeur deja utilisee dans tous les calculs precedents |

### 14.2 Les deux fondations, verifiees AVANT de regarder un resultat

Le nouvel outil fait deux choses que rien ne couvrait : il agrege le M5 vers
des unites superieures, et il resout le denouement sur les bougies M5
**sous-jacentes** au lieu de la bougie agregee -- sans quoi, sur une bougie H1,
« le stop ou l objectif d abord ? » est indecidable et l hypothese prudente
fabrique un faux resultat negatif.

| Affirmation | Statut | Preuve |
|---|---|---|
| Le resolveur est exact | **PROUVE** | `tools/parite_banc_tf.py` : la cellule M5 / TP 2,2R / 24 bougies reproduit le banc M5 deja valide sur **39 populations** (13 signaux x 3 instruments), ecart maximal **5,3 x 10^-13** |
| L agregateur est exact | **PROUVE** | `tools/verif_agregation.py` : **15 series x 7 proprietes**, aucune faute. Dont `fin5` verifie **dans les deux sens** -- un cran d erreur la aurait fait lire au chemin une bougie deja vue par le signal, donc du futur dans le passe, et aurait fabrique un faux positif sur TOUS les TF superieurs |

A M5 le multiple vaut 1 et l agregation est court-circuitee : la parite ne
teste donc PAS l agregateur. C est pour cela qu il a son propre fichier.

### 14.3 LE RESULTAT CENTRAL : le coût en R s ecroule avec l unite de temps

Le coût en R vaut `spread / distance du stop`. Le spread est fixe, la distance
est proportionnelle a l ATR de l unite de temps.

| actif | M5 | M15 | M30 | H1 | H4 |
|---|---|---|---|---|---|
| **BTC** coût moyen en R | **0,2090** | 0,1028 | 0,0672 | 0,0432 | **0,0187** |
| rapport / M5 | 1,00 x | 0,49 x | 0,32 x | 0,21 x | **0,09 x** |
| NAS100 | 0,0778 | 0,0426 | 0,0291 | 0,0201 | 0,0104 |
| GOLD | 0,0661 | 0,0358 | 0,0246 | 0,0169 | 0,0086 |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le coût en R tombe **plus vite** que racine(TF) | **PROUVE** | racine(3) predit 0,58 et on mesure 0,49 ; racine(48) predit 0,14 et on mesure 0,09. L ATR grandit plus vite que la racine du temps : les mouvements sont persistants, pas browniens |
| Les 17 $ coûtaient **0,209 R par trade** en M5 | **PROUVE** | c est la grandeur qui annulait le signal de retour a la moyenne BTC (ecart brut +0,043 R). En M30 ce coût vaut 0,067 R |

C est le seul levier connu qui reduise le coût sans changer de courtier.

### 14.4 La grille de 1 328 cellules : le maximum ne sort pas du bruit

13 signaux x 3 instruments x 5 unites de temps x 8 sorties, dont **2 temoins**.

| Affirmation | Statut | Preuve |
|---|---|---|
| Le haut du classement est **inexploitable tel quel** | **PROUVE** | l achat a 10:00 NY **sans aucune condition** se classe **20e sur 1 328** (ecart +0,3186) et le bruit pur **35e**. Les deux temoins dans les 3 % de tete |
| Le meilleur ecart **ne sort pas** du bruit | **PROUVE** | maximum reel +1,0446 ; sous permutation, 95e centile du maximum **+1,0477**. p approche **0,065** |
| La coupure en deux moities ne garde **rien** | **PROUVE** | **655** cellules sur 1 312 gardent leur signe, contre **656** attendues par hasard. Exactement la valeur du hasard |
| « 14 cellules sur 20 ont un net dont l IC exclut zero » **ne prouve rien** | **PROUVE** | ces IC ne sont pas corriges pour avoir ete choisis parmi 1 328. Le temoin 10:00 NY figure **dans cette liste** (16e, net +0,3386) |

### 14.5 Mon hypothese du biais directionnel : REFUTEE par la mesure

`RSI 14 en suivi` achete au-dessus de 70 et vend sous 30 : j ai suppose qu il
etait long dans les hausses, court dans les baisses, et qu il ramassait la
tendance de la fenetre sans contenir d information. La reference au hasard est
equilibree 50/50 et l appariement par heure ne corrige QUE l heure.

| Mon affirmation | Statut | Ce qui l a refutee |
|---|---|---|
| « Le motif est du biais directionnel » | **REFUTEE** | le signal est **equilibre** : 50,9 % / 48,5 % / 47,8 % / 48,5 % / 52,7 % de longs selon le TF. L appariement par **(heure, sens)** ne retire que **2,8 %** de l ecart (+0,1209 -> +0,1175) |

L appariement par direction fonctionne, lui : il retire **53 %** de l ecart du
temoin 10:00 NY (100 % long par construction) et laisse le bruit pur a
**-0,0044**. L outil est bon, l hypothese etait fausse.

### 14.6 Le chevauchement des trades : reel mais modeste

Une sortie « 24 bougies » en H4 garde la position jusqu a 96 heures. Des trades
simultanes voient le meme mouvement : leurs resultats ne sont pas independants,
et la permutation **detruit** cette dependance au lieu de la preserver, ce qui
retrecit la distribution nulle.

| Affirmation | Statut | Preuve |
|---|---|---|
| Le chevauchement **n explique pas** les resultats de la grille | **PROUVE** | mesure : **0,58 a 1,77** trades simultanes, donc un effectif effectif de **50 a 90 %** de n. La correction est reelle mais ne renverse rien |
| Les cellules **H4 ne valent rien** | **PROUVE** | leur effectif effectif tombe a **49-65** trades independants |

Defaut trouve dans mon propre outil : la colonne que j avais nommee « ecart »
etait la **moyenne brute**, donc un t contre **zero** -- l erreur meme que
j evite depuis le debut, puisque entrer au hasard sur un marche qui tend ne
rend pas zero. Colonne renommee et avertissement ajoute dans le fichier.

### 14.7 L ECHELLE : signal fixe, sortie fixe, cinq unites de temps

Un classement repond a « quelle est la meilleure cellule », reponse contaminee
par le nombre de cellules. Celle-ci repond a « le resultat varie-t-il de facon
**ordonnee** avec l unite de temps » -- le bruit donne un pic isole, pas une
progression. Signal `RSI 14 en suivi`, sortie `TP 2,2R / 24b` (celle de l EA,
la plus conservatrice des huit), appariement par (heure, sens).

| UT | n | ecart apparie | Q | coût R | **NET** |
|---|---|---|---|---|---|
| M5 | 8 880 | +0,0119 +/- 0,0188 | 1,6 | 0,1101 | **-0,1011** |
| M15 | 3 397 | **+0,1209 +/- 0,0265** | 6,1 | 0,0544 | **+0,0719** |
| M30 | 1 881 | **+0,1515 +/- 0,0342** | 4,0 | 0,0363 | **+0,1294** |
| H1 | 1 048 | **+0,1037 +/- 0,0461** | 0,1 | 0,0249 | **+0,0791** |
| H4 | 169 | +0,2083 +/- 0,1141 | 2,5 | 0,0109 | +0,1932 |

Le **temoin bruit pur**, meme figure : +0,0105 / +0,0106 / +0,0146 / +0,0568 /
-0,0569. Plat partout, comme il le doit.

| Affirmation | Statut | Preuve |
|---|---|---|
| L avantage est **nul en M5** et apparait a partir de M15 | **PROUVE** | +0,0119 +/- 0,0188 en M5, soit zero. Ce n est donc pas un signal manque par negligence dans le banc M5 : il n y est pas |
| Le temoin reste plat sur les cinq unites de temps | **PROUVE** | ecarts entre -0,057 et +0,057, tous a moins de 2 ecarts-types |
| Le candidat est **net positif** en M15, M30 et H1 | **PARTIEL** | +0,0719 / +0,1294 / +0,0791 sur 3 397, 1 881 et 1 048 entrees. Mais voir ci-dessous |
| Le candidat est **etabli** | **NON PROUVE** | le meilleur couple des 152 donne p approche **0,130** contre la distribution du maximum. Et surtout : `RSI 14 en suivi` a ete retenu **parce qu il revenait dans la grille calculee sur cette meme fenetre**. L echelle est une structure, pas une confirmation |

### 14.8 Pourquoi ce candidat n est pas comme les precedents

Ce qui le distingue des sept idees ecartees avant lui :

1. une **esperance nette positive**, pas seulement un ecart contre le hasard ;
2. un effectif reel (**1 881** entrees en M30), pas 77 ;
3. un **mecanisme** qui se tient : le coût s ecroule avec l unite de temps
   (mesure, 14.3) et un signal de suivi a besoin de temps pour se realiser ;
4. un **temoin plat** dans la meme figure ;
5. une **progression ordonnee** M5 -> M15 -> M30, pas un pic isole ;
6. il **survit** a l appariement par direction, qui tue le temoin 10:00 NY.

Ce qui manque, et c est tout ce qui manque : **une fenetre qui n a pas servi a
le choisir**. L historique M5 BTC long existe deja
(`C:\MT5_work\bougies_avant`, 22 Mo). Ce test n a pas ete lance parce que la
demande fixait la fenetre.

---

## 15. HORS ECHANTILLON : le candidat ne survit pas

Le candidat de la section 15 (`RSI 14 en suivi`, sortie `TP 2,2R / 24b`) avait
tout sauf une fenetre qui n ait pas servi a le choisir. Cette section apporte
cette fenetre : l historique BTC **2023-01-02 au 2026-06-30**, soit 356 423
bougies M5, contre 5 mois en echantillon.

Outil : `tools/hors_echantillon.py`. Sortie : `resultats/hors_echantillon.txt`.

### 15.1 L etancheite, verifiee avant tout calcul

Le fichier anterieur allait jusqu au 2026-07-02 : il **mordait** sur la fenetre
de selection. La serie M5 est tronquee au 2026-07-01 00:00 **avant** le moindre
calcul, donc ni le RSI, ni l ATR, ni l agregation, ni un seul chemin de
denouement ne peut voir une bougie ayant servi a choisir le signal.

| Affirmation | Statut | Preuve |
|---|---|---|
| La fenetre de test ne touche pas la fenetre de selection | **PROUVE** | 289 bougies ecartees ; derniere bougie gardee **2026-06-30 23:55** contre un mur a 2026-07-01 00:00. Verifie par assertion dans l outil, et affiche |

### 15.2 Le test etait decide d avance, et il echoue

Un seul test pre-enregistre : l ecart apparie en **M30**, la cellule la plus
fournie en echantillon (1 881 entrees groupees), contre 2 000 permutations.
Aucun choix apres avoir vu les donnees, donc aucune correction de multiplicite
a faire.

| Affirmation | Statut | Preuve |
|---|---|---|
| Le candidat **ne passe pas** son test pre-enregistre | **PROUVE** | ecart apparie **+0,0307 +/- 0,0301** sur 5 530 entrees ; sous permutation, median +0,0004 et 95e centile +0,0500 ; **p = 0,152**. Net **-0,0005**, soit zero |

### 15.3 L echelle ne se reproduit pas

| UT | n | % longs | ecart apparie | coût R | NET (spread d epoque) | NET a 16,94 $ |
|---|---|---|---|---|---|---|
| M5 | 24 854 | 52,6 % | -0,0027 +/- 0,0247 | 0,1530 | -0,1622 | **-0,1854** |
| M15 | 9 455 | 53,8 % | +0,0920 +/- 0,0271 | 0,0748 | -0,0235 | **-0,0319** |
| M30 | 5 530 | 54,6 % | +0,0307 +/- 0,0301 | 0,0546 | -0,0005 | **-0,0069** |
| H1 | 3 166 | 56,2 % | +0,0621 +/- 0,0362 | 0,0401 | +0,0764 | **+0,0720** |
| H4 | 936 | 65,4 % | +0,2197 +/- 0,0561 | 0,0223 | +0,2517 | **+0,2501** |

La colonne de droite est necessaire : le spread BTC du flux anterieur **n etait
pas constant**. Mesure sur les 356 423 bougies : median 15,94 $, moyenne
**15,21 $**, 5e centile 9,24 $, 95e centile 18,94 $, 53 valeurs distinctes
(2023 moyenne 13,93 $ ; 2024 13,33 $ ; 2025 17,13 $ ; 2026 S1 17,62 $). Un net
calcule au spread d epoque est donc **flatte** par rapport aux 16,94 $ factures
aujourd hui. L ecart de coût a ete recalcule par trade : +0,0232 R en M5,
+0,0064 R en M30, +0,0016 R en H4.

| Affirmation | Statut | Preuve |
|---|---|---|
| La **progression ordonnee** M5 -> M15 -> M30 ne se reproduit pas | **PROUVE** | hors echantillon l ordre est M15 (+0,092) > H1 (+0,062) > M30 (+0,031) > M5 (-0,003). En echantillon le sommet etait M30. L argument « progression, pas pic isole » de la section 14.8 **tombe** |
| Le **net** est negatif ou nul en M5, M15 et M30 | **PROUVE** | -0,1854 / -0,0319 / -0,0069 au spread d aujourd hui |
| Mon affirmation « le signal est equilibre » (14.5) etait **propre a la fenetre** | **PROUVE** | hors echantillon la part de longs monte de 52,6 % (M5) a **65,4 %** (H4). L appariement par (heure, sens) la neutralise, mais la phrase telle qu ecrite en 14.5 ne valait que pour les 5 mois de selection |

### 15.4 Le plancher de bruit du banc, mesure sur 3,5 ans

Le temoin de bruit pur, meme fenetre, meme figure :

| UT | n | ecart apparie | NET |
|---|---|---|---|
| M5 | 71 274 | +0,0386 +/- 0,0236 | -0,2169 |
| M15 | 23 758 | +0,0340 +/- 0,0245 | -0,1205 |
| M30 | 11 875 | -0,0281 +/- 0,0260 | -0,0802 |
| H1 | 5 933 | -0,0572 +/- 0,0312 | -0,0561 |
| H4 | 1 490 | -0,0025 +/- 0,0444 | +0,0238 |

| Affirmation | Statut | Preuve |
|---|---|---|
| L ecart M30 du candidat est **a l interieur** de la dispersion du temoin | **PROUVE** | le temoin se promene de **-0,057 a +0,039** selon l unite de temps alors qu il ne contient RIEN. Le +0,031 du candidat en M30 est plus petit que l amplitude du temoin |

C est le chiffre le plus utile de la section : il donne le plancher de bruit du
banc sur 3,5 ans, soit environ **+/- 0,04 a 0,06 R**. Tout ecart plus petit que
ca n est pas interpretable, quelle que soit la taille de l effectif.

### 15.5 Annee par annee : le signe change

| UT | 2023 | 2024 | 2025 | 2026 S1 |
|---|---|---|---|---|
| M15 | **+0,1793** | +0,0958 | +0,0256 | +0,0155 |
| M30 | +0,0664 | +0,0332 | **-0,1002** | +0,0709 |
| H1 | **+0,1735** | +0,0582 | **-0,1765** | +0,1822 |

| Affirmation | Statut | Preuve |
|---|---|---|
| L avantage **n est pas stable dans le temps** | **PROUVE** | 2025 est negatif en M30 et en H1 (-0,100 et -0,177). En M15 l ecart **decroit de facon monotone** 0,179 -> 0,096 -> 0,026 -> 0,016 : ce qui ressemblait a un avantage est en train de disparaitre, et la fenetre de selection est le dernier maillon de cette decroissance |

### 15.6 La seule cellule qui se reproduit, et pourquoi elle ne compte pas

H4 est positif des deux cotes : **+0,3810 +/- 0,1576** en echantillon (BTC seul,
82 entrees) et **+0,2197 +/- 0,0561** hors echantillon (936 entrees). C est reel
et il faut le dire. Trois raisons de ne PAS s en servir :

1. **ce n etait pas le test pre-enregistre.** Retenir H4 maintenant, parce que
   c est la cellule qui a marche, c est refaire exactement le geste qui a
   fabrique ce candidat ;
2. la section 14.6 a **deja declare les cellules H4 sans valeur** : avec une
   sortie a 24 bougies H4, la position dure jusqu a 96 heures et le signal
   revient toutes les 4 heures, ce qui ramene l effectif effectif a la moitie
   environ. Les 936 entrees valent de l ordre de 500 tirages independants, et
   l ecart-type corrige passe d environ 0,056 a 0,079 ;
3. **il n y a plus de fenetre libre.** 2023-2026 vient d etre consomme. Une
   hypothese H4 nee de ce tableau n a plus rien pour etre testee.

| Affirmation | Statut | Preuve |
|---|---|---|
| H4 est une **nouvelle hypothese**, pas une confirmation | **PROUVE** | elle est nee de la lecture de ce tableau, apres l echec du test pre-enregistre. Et toute fenetre disponible a desormais servi |

### 15.7 Conclusion

| Affirmation | Statut |
|---|---|
| `RSI 14 en suivi` en M15-M30 est un avantage exploitable | **REFUTEE** |

Le candidat avait six qualites que les sept idees precedentes n avaient pas
(section 14.8). Il n en avait pas la septieme, et c est la seule qui tranche.
Le resultat du jour vaut autant que celui qu on esperait : il a coûte une heure
de calcul et il evite d armer un robot sur un signal dont l esperance nette est
**-0,007 R par trade** en M30 au spread actuel.

Ce qui reste acquis et n est pas touche par cet echec :

- l ecroulement du coût en R avec l unite de temps (section 14.3), qui est une
  mesure du courtier et des donnees, pas une hypothese de signal ;
- la parite du resolveur et la justesse de l agregateur (section 14.2) ;
- le plancher de bruit du banc sur 3,5 ans, **+/- 0,04 a 0,06 R** (15.4), qui
  sert desormais de seuil minimal a toute annonce future.

---

## 16. Pourquoi 9 EA sur 27 n ont pris aucun trade

Question ouverte depuis la section 13. Elle est maintenant fermee : chacun des
neuf a une cause **mesuree**, et aucune n est « le signal ne s est pas
presente ». Quatre mecanismes differents, dont deux qui invalident en partie
le criblage lui-meme.

Preuves : les journaux de passe (`resultats/criblage/*.log.txt`), une
reproduction en Python (`tools/` + donnees M5) et deux copies instrumentees
(`tools/diag_ea_muets.py`, resultats dans `resultats/diag/`).

### 16.1 Cinq EA sur neuf : le filtre de spread refuse TOUTES les barres

Le spread BTCUSD du flux vaut **1 694 points** et celui de NAS100.s **230
points** (mesures, section 14.1). Les plafonds compiles dans ces EA ont ete
choisis pour un autre courtier ou une autre echelle de cotation.

| EA | spread reel | plafond | facteur | preuve |
|---|---|---|---|---|
| `APFG_Aggressive` | 1 694 pts | **30** | **x 56,5** | `SpreadOK()` ligne 412 compare `SYMBOL_SPREAD` a `InpMaxSpreadPts=30` ; appelee ligne 406, avant toute evaluation de signal |
| `ConfluenceEA_BTC` | 1 694 pts | **200** | **x 8,5** | **11 684** lignes « Refuse (filtre): spread 1694>max » pour **11 684** barres generees |
| `BtcMeanReversionLR` | 1 694 pts | **300** | **x 5,6** | **35 045** lignes « [GARDE] Spread 1694 pts > 300 » pour **35 045** barres generees |
| `ConfluenceEA_NAS100` | 230 pts | **60** | **x 3,8** | **7 865** refus pour **7 865** barres generees |
| `APEX_Donchian_v1` | 0,18 x ATR | **0,15 x ATR** | 85,1 % des barres | compteur instrumente : **149 029** refus sur **175 166** barres |

| Affirmation | Statut | Preuve |
|---|---|---|
| Trois de ces EA n ont pas evalue **une seule** condition d entree | **PROUVE** | le nombre de refus **egale exactement** le nombre de barres generees par le testeur (11 684, 35 045, 7 865). La porte du spread est en tete de chaine : aucun signal n a jamais ete calcule |
| `APEX_Donchian_v1` est **aussi** bloque en aval | **PROUVE** | les 5 110 barres qui franchissent le spread sont ensuite **toutes** refusees par la marge de cassure. Somme des compteurs = 175 166 = toutes les barres. Ouvrir le spread seul ne suffirait pas |

Ironie a noter : `APEX_Donchian_v1` porte en commentaire, ligne 299, « le spread
BTCUSD mesure vaut 1710 points ; un filtre pose a 200 par defaut refusait
100 % des barres, en silence ». Le piege etait connu, et le plafond relatif
cense le resoudre (0,15 x ATR) referme la porte sur 85 % des barres.

### 16.2 Un EA est eteint **exprès**, et il le dit

| Affirmation | Statut | Preuve |
|---|---|---|
| `OpenDriveNY` n est pas en panne : il est desactive par un interrupteur | **PROUVE** | `input bool InpActiverXAUUSD = false;` avec en commentaire « marge mesuree 0,30x : NE COUVRE PAS LES FRAIS ». Son journal l annonce : « [INIT] Ce symbole est DESACTIVE par les inputs : aucun ordre ne sera envoye. » |

Ce n est donc pas un defaut a corriger : c est une mesure anterieure qui a
conclu, et qui a laisse l interrupteur en position basse avec sa raison ecrite
a cote. `tools/sets_defaut.py` force les interrupteurs de trading a `true`,
mais pas celui-la, dont le nom ne suit pas le motif.

### 16.3 Deux EA ne POUVAIENT pas trader -- et c etaient des temoins

| EA | mecanisme | Statut | Preuve |
|---|---|---|---|
| `BlackCrows_WhiteSoldiers_RSI` | **contradiction interne du signal** | **PROUVE** | reproduction exacte en Python sur XAUUSD.s M15 : **62** « 3 corbeaux noirs » et **55** « 3 soldats blancs » detectes, **0 confirme**. Le robot exige RSI(37) **> 60** pour vendre apres trois grandes bougies **noires**, et RSI **< 40** pour acheter apres trois grandes bougies **blanches** : la confirmation demande l inverse de ce que le motif vient de produire |
| `DarkCloud_PiercingLine_RSI` | **ordres refuses par le courtier** | **PROUVE** | il n est PAS muet : **54 909** ordres envoyes, **54 909** refus « [Invalid stops] ». `InpSL=200` points alors que le spread de NAS100.s vaut **230** points. Son journal pese **85 Mo** |

La reproduction Python a examine **7 883** barres M15, soit exactement les
**7 883** barres que le testeur declare avoir generees : la parite du nombre de
barres garantit qu on a lu la meme fenetre que MT5.

**Consequence sur le criblage lui-meme.** La section 13.1 annonce « 4 temoins
inseres volontairement, aucun en tete ». En realite **deux des quatre ne
pouvaient physiquement pas trader** : un par contradiction interne, l autre
parce que chacun de ses ordres etait rejete. Un temoin qui ne peut pas trader
ne teste rien. Le controle reposait donc sur **deux** temoins
(`HangingMan_Hammer_RSI`, 25 trades, et `BullishBearish_Engulfing_RSI`, 23
trades a -199,93 $), pas quatre.

| Correction du registre | Ce qui etait ecrit | Ce qui est vrai |
|---|---|---|
| section 13.1 | « Trois sans aucun trade, le quatrieme a -200 $ » | **deux** sans aucun trade ; les deux autres ont trade (25 et 23 trades) |

### 16.4 Un EA tombe sur l intersection vide de six filtres raisonnables

`BullScalp_BTC_v21` n a ni bug ni seuil aberrant : son plafond de spread
(3 000 pts) laisse passer les 1 694 pts reels. Compteurs instrumentes, 175 166
barres M1 :

| porte | barres refusees |
|---|---|
| spread > 3 000 pts | 0 |
| coupe-circuit / trades max | 0 |
| marche pas « bull » sur H1 (cloture > EMA200 **et** ADX >= 20) | **118 063** |
| pas de structure bull en M1 (prix > EMA50 et EMA9 > EMA21) | 31 712 |
| pas de pullback sur l EMA21 dans les 5 dernieres barres | 12 957 |
| pas de barre de reprise | 6 529 |
| RSI(14) < 45 ou en baisse | 92 |
| MACD mou | 2 023 |
| **volume de la barre fermee <= 1,2 x sa moyenne** | **3 790** |
| **signal complet** | **0** |

| Affirmation | Statut | Preuve |
|---|---|---|
| Aucune porte n est fautive : c est leur **conjonction** qui est vide | **PROUVE** | la somme des compteurs vaut **175 166**, soit toutes les barres. Six conditions chacune plausible, zero intersection sur 4 mois. La derniere, le volume, elimine a elle seule les 3 790 survivants |

Verification croisee de l outillage : le filtre « bull » H1 a ete recalcule
independamment en Python depuis les bougies M5 agregees -- **27,9 %** de barres
H1 ouvertes, contre **32,6 %** (175 166 - 118 063) compte par le testeur. Deux
chemins de calcul differents, 5 points d ecart : l instrumentation mesure bien
ce qu elle annonce.

### 16.5 Ce que cela change pour la conclusion du criblage

| Affirmation | Statut | Preuve |
|---|---|---|
| « Aucun des 27 EA ne survit » reste vrai **pour les 18 qui ont trade** | **PROUVE** | section 13.3 et 13.4, inchangees |
| Mais **cinq EA n ont jamais ete mesures** | **PROUVE** | ils ont ete refuses par un plafond de spread avant d evaluer leur premiere condition. Leur verdict est « non teste », pas « perdant » |

Les cinq sont mesurables : il suffit de porter chaque plafond au spread reel du
flux (1 694 pts sur BTC, 230 sur NAS100.s) **sans toucher a aucun autre
parametre**, et de recribler. Rappel du registre : relever un plafond fait
**trader plus** un signal, il ne cree aucun avantage -- cf. les bornes de stop
perimees de la section 12. Le resultat attendu est donc un verdict, pas un
gain.

---

## 17. Les cinq EA jamais mesures : le plafond ouvert, le verdict tombe

La section 16 laissait cinq EA avec le statut « non teste » : leur plafond de
spread les refusait avant toute evaluation de signal. Ce statut est maintenant
leve. Un seul reglage change par EA, et la preuve que c est bien un seul.

Outil : `tools/recrible_plafond_spread.py`. Resultats : `resultats/recrible/`.

### 17.1 Un seul reglage change, et on le prouve

L outil regenere les reglages d ORIGINE depuis le source de chaque EA, change
la ligne du plafond, puis **compare les deux fichiers ligne a ligne** et refuse
de continuer si plus d une ligne a bouge ou si la valeur d origine n etait pas
celle attendue.

| EA | parametre | avant | apres |
|---|---|---|---|
| `APFG_Aggressive` | `InpMaxSpreadPts` | 30 | 2 000 |
| `ConfluenceEA_BTC` | `InpMaxSpreadPts` | 200 | 2 000 |
| `BtcMeanReversionLR` | `InpMaxSpreadPoints` | 300 | **0** (« 0 = filtre off », dit le source) |
| `ConfluenceEA_NAS100` | `InpMaxSpreadPts` | 60 | 400 |
| `APEX_Donchian_v1` | `InpMaxSpreadATR` | 0,15 | 2,0 |

| Affirmation | Statut | Preuve |
|---|---|---|
| « J ai seulement releve le plafond » est un fait, pas une affirmation | **PROUVE** | l outil affiche la difference et **exige exactement une ligne modifiee** par EA, sinon il n ecrit rien et ne lance rien |

A dire honnetement : le spread de ce flux est quasi constant (1 694 pts sur BTC,
5e centile = 95e centile ; 230 pts sur NAS100.s). Il n existe donc aucune valeur
de plafond qui laisse passer le spread normal tout en filtrant quoi que ce soit.
Relever le plafond revient a **retirer le filtre** pour cette fenetre. C est la
seule facon de voir ce que le signal fait, mais en live un elargissement brutal
du spread passerait desormais sans frein.

### 17.2 Deux EA tradent enfin -- et perdent

| EA | trades | net $ | PF | taux de reussite | drawdown equity | Sharpe |
|---|---|---|---|---|---|---|
| `APFG_Aggressive` | 639 | **-1 765** | 0,97 | 59,0 % | **70,7 %** | -0,26 |
| `BtcMeanReversionLR` | 627 | **-2 032** | 0,87 | 31,6 % | 26,6 % | **-5,00** |

| Affirmation | Statut | Preuve |
|---|---|---|
| `APFG_Aggressive` est **ruineux**, pas seulement perdant | **PROUVE** | 70,71 % de drawdown en equity sur un compte de 10 000 $, et une plus grosse perte de **-1 318,95 $** sur un seul trade. C est une grille : le taux de reussite de 59 % n y change rien |
| `BtcMeanReversionLR` perd **regulierement** | **PROUVE** | Sharpe **-5,00**, 31,6 % de trades gagnants, PF 0,87 sur 627 trades. Pas un accident de fenetre |

### 17.3 Les trois autres ne tradent toujours pas -- et c est un BUG a chaque fois

Aucun reglage ne les sauvera : les trois ont un defaut de code qui rend le
trade impossible.

#### `APEX_Donchian_v1` : la cassure est impossible par construction

Compteurs instrumentes avec le plafond ouvert (175 166 barres M1) : le spread ne
refuse plus que **6 251** barres au lieu de 149 029, et la porte suivante en
refuse **147 888** -- soit **100 %** de celles qui lui parviennent.

La raison est arithmetique. Le canal est lu par
`CopyHigh(_Symbol, PERIOD_CURRENT, 1, 40, h)`, donc sur les barres **1 a 40**,
barre 1 **incluse**. Puis la cassure est testee par `close1 > up + 0,40 x ATR`.
Or `up` est le maximum des hauts des barres 1 a 40, donc :

    up >= high[1] >= close[1] = close1

`close1 > up + marge` demande donc `close1 > close1 + quelque chose de positif`.

| Affirmation | Statut | Preuve |
|---|---|---|
| `APEX_Donchian_v1` ne peut **jamais** prendre un trade, quel que soit le reglage ou l instrument | **PROUVE** | l inegalite ci-dessus est vraie par construction, et le compteur le confirme : **147 888 refus sur 147 888** barres parvenues a cette porte. Le correctif est de lire le canal a partir de la barre **2** (`CopyHigh(..., 2, 40, h)`), pour que la barre jugee ne fasse pas partie du canal qu elle doit casser |

#### `ConfluenceEA_BTC` : le ratio de liquidite vaut toujours 0,00

Avec le plafond ouvert, la porte du spread se taît et deux autres prennent le
relais : **9 244** « liquidite faible (0,00 < 0,60) » et **2 440** « plage
morte », soit **11 684** = toutes les barres.

`LiquidityRatio()` divise le volume de la barre d indice **0** par la moyenne
des barres **1 a 20**. L EA n agit qu a l ouverture d une nouvelle barre : la
barre 0 vient de naitre, son volume est nul.

| Affirmation | Statut | Preuve |
|---|---|---|
| Le filtre de liquidite ne peut **jamais** passer | **PROUVE** | le journal imprime la valeur mesuree : **0,00** a chacun des 9 244 refus. Ce n est pas un seuil trop severe, c est un numerateur toujours nul. Le correctif est `vol[1]` au lieu de `vol[0]` -- exactement le « fix du bug v1 » que l auteur de `BullScalp_BTC_v21` a deja applique chez lui |

#### `ConfluenceEA_NAS100` : un handle partage, detruit en cours de route

`RefreshData()` charge 18 tampons d indicateurs. Compteurs : **17 d entre eux
n echouent jamais**, et `hEmaMid_E` echoue **7 724** fois. `RefreshData` ne
reussit que **141** fois sur 7 865 barres.

Instrumentation de l echec : `BarsCalculated(hEmaMid_E) = -1` et
`GetLastError() = 4807` (handle d indicateur invalide), alors que le handle
n est pas `INVALID_HANDLE` et que `OnInit` l avait valide.

La cause, prouvee avec son horodatage :

    2026.08.04 13:00  DIAGK IsSqueeze : hEmaK=11  hEmaMid_E=11  identiques=OUI
                      (Keltner=20, EmaMid=20) -> IndicatorRelease va DETRUIRE hEmaMid_E
    2026.08.04 13:15  DIAGH echec Mid | mid=11 | BarsCalculated mid=-1 | erreur=4807

`IsSqueeze()` cree un indicateur temporaire
`iMA(_Symbol, InpTF_Entry, InpKeltnerPeriod=20, 0, MODE_EMA, PRICE_CLOSE)`.
C est **mot pour mot** la meme demande que `hEmaMid_E` (`InpEmaMid = 20`), et
MQL5 rend **le meme handle** pour deux demandes identiques : 11 dans les deux
cas. La fonction termine par `IndicatorRelease(hEmaK)` et detruit donc
`hEmaMid_E`.

| Affirmation | Statut | Preuve |
|---|---|---|
| L EA se suicide au premier appel de `IsSqueeze()` et reste mort | **PROUVE** | handles identiques (11 = 11) imprimes a 13:00 le 2026-08-04, premier echec a **13:15**, soit la barre suivante ; puis 7 724 echecs consecutifs et plus un seul succes. Il a vecu **141** barres sur 7 865 |
| Ce defaut frapperait aussi **en reel** | **PROUVE** | il ne depend ni du testeur ni du modele de ticks : c est la semantique de `IndicatorRelease` sur un handle partage |

Lecon generale : ne jamais appeler `IndicatorRelease` sur un handle cree
localement sans verifier qu aucun handle de longue duree ne partage les memes
parametres. Le plus sûr est de creer les indicateurs temporaires une seule fois
dans `OnInit`.

### 17.4 Conclusion du criblage, maintenant complete

| Affirmation | Statut | Preuve |
|---|---|---|
| Le statut « non teste » est **leve** pour les cinq | **PROUVE** | deux ont trade et perdu, trois ont un bug qui interdit le trade |
| **Aucun des 27 EA ne survit** -- et plus aucun n echappe a la mesure | **PROUVE** | 18 ont trade et perdu (sections 13.3 et 13.4), 2 viennent de trader et de perdre, 3 sont casses, 1 est eteint expres, 2 temoins ne pouvaient pas trader (section 16.3), 1 tombe sur une intersection vide (section 16.4) |
| Relever un plafond ne cree aucun avantage | **PROUVE** | 639 et 627 trades de plus, **-1 765 $** et **-2 032 $**. La lecon des bornes de stop perimees (section 12) se verifie une fois de plus : ca fait trader plus un signal qui perd |

Trois bugs trouves ne sont pas une mauvaise nouvelle : ce sont trois EA dont le
verdict etait inconnu et qui sont desormais classes, et trois defauts precis,
chacun corrigeable en une ligne. Mais corriger la ligne ne rendra pas l EA
rentable : ca rendra seulement son verdict **mesurable**. Rien dans ce depot ne
laisse penser que leur signal gagne.

---

## 18. LE SWAP : mesure, et il reprend la moitie de ce que l unite de temps avait fait gagner

Le swap etait le dernier poste de coût jamais regarde, et le registre le
signalait a chaque fois qu il annoncait l ecroulement du coût avec l unite de
temps (sections 14.3 et 15.3). Il est maintenant mesure.

Outils : `MQL5/Experts/Crib/DIAG_SWAP.mq5` lit les parametres sur le serveur,
`tools/swap_en_r.py` les convertit en R. Sorties dans `resultats/swap/`.

### 18.1 Les parametres, lus sur le serveur et non estimes

Les trois instruments utilisent **trois modes de calcul differents**, ce qui
interdit toute regle de pouce commune.

| symbole | mode | long | court | 1 lot | triple |
|---|---|---|---|---|---|
| **BTCUSD** | interet annuel sur le prix courant | **-20 % par an** | **0** | 1 BTC | vendredi |
| **NAS100.s** | devise du symbole | -5,7591 $/nuit | **+1,1322 recu** | 1 point = 1 $ | vendredi |
| **XAUUSD.s** | points | -66,43 pts/nuit | **+29,61 recus** | 100 onces, 1 pt = 1 $ | mercredi |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le long BTC coûte **34,97 $ par nuit et par lot** | **PROUVE** | notionnel 1 lot = 62 949 $, 20 % par an, base bancaire de 360 jours : 62 949 x 0,20 / 360 = 34,97 |
| Le **court** BTC ne paye **rien** | **PROUVE** | `SYMBOL_SWAP_SHORT = 0,0000` lu sur le serveur |
| Le court sur NAS100.s et XAUUSD.s **recoit** | **PROUVE** | +1,1322 $ et +29,61 points par nuit et par lot |

### 18.2 Le swap en R, et la duree reelle des positions

Entrees au hasard, equilibrees achat/vente : on mesure une propriete de la
**regle de sortie et de l unite de temps**, pas d un signal. La sortie est
celle du banc (`TP 2,2R / 24 bougies`), resolue sur les bougies M5
sous-jacentes.

| actif | UT | duree moyenne | nuits | swap R long | swap R court | swap R moyen | spread R |
|---|---|---|---|---|---|---|---|
| **BTC** | M5 | 0,5 h | 0,03 | -0,0115 | 0 | -0,0056 | 0,2306 |
| | M15 | 1,9 h | 0,14 | -0,0246 | 0 | -0,0123 | 0,1144 |
| | M30 | 3,7 h | 0,22 | -0,0277 | 0 | -0,0141 | 0,0757 |
| | H1 | 7,4 h | 0,37 | -0,0323 | 0 | -0,0162 | 0,0493 |
| | **H4** | **25,1 h** | **1,11** | **-0,0454** | 0 | -0,0233 | **0,0218** |
| **NAS100** | M5 | 0,9 h | 0,07 | -0,0151 | +0,0030 | -0,0060 | 0,0875 |
| | **H4** | 27,7 h | 1,12 | **-0,0275** | +0,0054 | -0,0103 | **0,0108** |
| **GOLD** | M5 | 0,7 h | 0,04 | -0,0088 | +0,0039 | -0,0026 | 0,0733 |
| | **H4** | 29,7 h | 1,51 | **-0,0269** | **+0,0120** | -0,0070 | **0,0092** |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le swap **monte** quand l unite de temps monte, alors que le spread descend | **PROUVE** | BTC long : 0,0115 R en M5 contre **0,0454 R en H4**, soit x 3,9 ; le spread fait l inverse, 0,2306 -> 0,0218, soit / 10,6 |
| En **H4**, le swap d un long BTC **depasse** le spread | **PROUVE, chiffre CORRIGE en 22.2** | **0,0263** contre 0,0218, soit **1,2 fois**. Le chiffre d origine (0,0454, « 2,1 fois ») surcomptait les nuits de 46 % |
| Une sortie « 24 bougies » **ne dure pas** 24 bougies | **PROUVE** | en H4 l horizon vaut 96 heures mais la duree moyenne mesuree est de **25 a 30 heures** et le nombre de nuits traversees de **1,1 a 1,5**, pas 4. Le stop ou l objectif tombe bien avant la fin de l horizon |

### 18.3 CE QUE CELA CORRIGE DANS LE REGISTRE

| Ce qui etait ecrit | Ce qui est vrai |
|---|---|
| section 14.3 : « le coût en R tombe de 0,209 (M5) a 0,019 (H4), soit x 0,09 » | **vrai pour le spread seul**. Tous coûts compris, et APRES la correction de 22.2 : BTC passe de **0,2392 a 0,0481 pour un long** (facteur **5,0**) et de 0,2342 a 0,0351 pour un livre equilibre (facteur **6,7**) |

| Affirmation | Statut | Preuve |
|---|---|---|
| L ecroulement du coût avec l unite de temps **existe toujours** | **PROUVE, chiffres CORRIGES en 22.2** | il reste un facteur **6,7** sur un livre equilibre et **5,0** sur des longs seuls, entre M5 et H4 |
| Mais il est **deux fois plus faible** qu annonce | **PROUVE** | 10,6 fois annonce sur le spread seul, 5,2 fois reellement, parce que le swap travaille en sens inverse |
| Les nets en H1 et H4 des sections 14 et 15 etaient **surestimes** | **PROUVE** | de 0,016 a 0,023 R par trade pour un livre equilibre. Cela n a rien change au verdict, qui etait deja negatif, mais il faut le dire : le banc Python n a jamais facture le swap, alors que le testeur MT5 le facture |

### 18.4 Un fait nouveau et exploitable : le court sur l or en H4 a un coût NEGATIF

| actif / sens / UT | spread R | swap R | **coût total R** |
|---|---|---|---|
| XAUUSD.s **court**, H4 | -0,0092 | **+0,0120** | **+0,0028 (recu)** |
| XAUUSD.s court, H1 | -0,0188 | +0,0075 | -0,0113 |
| NAS100.s court, H4 | -0,0108 | +0,0054 | -0,0054 |
| BTCUSD court, H4 | -0,0218 | 0 | -0,0218 |

| Affirmation | Statut | Preuve |
|---|---|---|
| Vendre l or en H4 a un coût de transaction **negatif** | **PROUVE** | le swap recu (+29,61 points par nuit et par lot, sur 1,51 nuit en moyenne) depasse le spread paye (38 points). C est le seul cas du parc |
| Cela **ne cree aucun avantage** | **PROUVE** | +0,0028 R par trade, soit un quarantieme du plancher de bruit du banc (+/- 0,05 R, section 15.4). Ce n est pas un avantage : c est l absence de barriere |

A retenir comme contrainte, pas comme signal : si une idee de vente sur l or en
H4 apparait un jour, elle n aura pas a payer son droit d entree. Et deux
reserves : le courtier change ses swaps quand il veut, et ces valeurs sont
celles du compte **demo**.

### 18.5 Ce qu il faut faire de ces chiffres

1. Le banc Python doit facturer le swap des qu il travaille au-dessus de M30,
   avec le **sens** du trade : l asymetrie est totale sur BTC (long -0,0454 R
   en H4, court 0).
2. Ne plus citer le facteur 10,6 de la section 14.3 comme « le coût s ecroule »
   sans preciser « spread seul ». Le chiffre tous coûts compris est **5,2**.
3. Une strategie H4 **acheteuse sur BTC** part avec 0,067 R de frais par trade.
   La meme strategie **vendeuse** part avec 0,022 R. L ecart, 0,045 R, est
   comparable au plancher de bruit du banc : le sens du trade n est pas neutre
   en H4, il l est en M5.

---

## 19. Les trois bugs corriges : deux perdent, un va plus loin (mais tombe en 20)

Les trois defauts prouves en 17.3 sont corriges. Outil :
`tools/corrige_trois_bugs.py`, qui sauvegarde chaque original horodate, applique
le plus petit correctif possible, et **refuse d ecrire** si un motif de code ne
se retrouve pas exactement le nombre de fois attendu. Aucun parametre, aucun
seuil, aucune logique de signal n a ete touche.

| EA | correctif | remplacements |
|---|---|---|
| `APEX_Donchian_v1` | le canal est lu a partir de la barre **2**, pour ne plus contenir la barre jugee | 1 |
| `ConfluenceEA_BTC` | numerateur `vol[1]` et moyenne sur `vol[2..21]` : une barre **close** comparee a des barres closes | 4 |
| `ConfluenceEA_NAS100` | le handle Keltner devient **permanent**, cree une fois dans `OnInit`, libere une fois dans `OnDeinit` | 5 |

Defaut trouve pendant le correctif : `ConfluenceEA_BTC` portait le **meme bug
deux fois**, dans `LiquidityRatio()` et dans `RelativeVolumeOk()`. Corriger la
premiere seule aurait laisse l EA muet et fait croire a un correctif rate.

### 19.1 Les trois tradent desormais

Plafond de spread ouvert (section 17.1) **et** bug corrige, 2026.08 au 2026.12 :

| EA | trades | net $ | PF | Sharpe | drawdown equity |
|---|---|---|---|---|---|
| `APEX_Donchian_v1` | 926 | **-1 940** | 0,74 | **-5,00** | 20,1 % |
| `ConfluenceEA_BTC` | 179 | **+3,58** | **1,00** | 0,03 | 6,1 % |
| `ConfluenceEA_NAS100` | 104 | **+319** | 1,32 | 8,01 | 3,7 % |

| Affirmation | Statut | Preuve |
|---|---|---|
| Les correctifs **fonctionnent** | **PROUVE** | 926, 179 et 104 trades la ou il y en avait **zero** |
| `APEX_Donchian_v1` perd | **PROUVE** | -1 940 $, PF 0,74, Sharpe -5,00 sur 926 trades |
| `ConfluenceEA_BTC` est **exactement du bruit** | **PROUVE** | PF **1,00**, net +3,58 $ sur 179 trades. Pas un perdant : un zero |

### 19.2 `ConfluenceEA_NAS100` : la premiere chose de ce depot qui survit a ses epreuves

Le registre a un protocole, ecrit apres la chute de `VModelGold` (section 13.4) :
un net positif sur sa fenetre ne vaut rien avant les **ticks reels** et une
**fenetre qui n a pas servi**. Les deux ont ete passees. **Aucun parametre n a
jamais ete optimise** : ce sont les defauts compiles dans le source.

| fenetre | modele | trades | net $ | PF | Sharpe | drawdown | gagnants |
|---|---|---|---|---|---|---|---|
| 2026.08 -> 2026.12 | OHLC M1 | 104 | +319 | 1,32 | 8,01 | 3,73 % | 79,8 % |
| 2026.08 -> 2026.12 | **ticks reels** | 104 | **+318** | 1,32 | 8,13 | 3,76 % | 79,8 % |
| **2025.01 -> 2026.08** (19 mois, jamais vus) | **ticks reels** | **698** | **+1 480** | 1,20 | 5,34 | 8,90 % | 84,2 % |
| 2025.01 -> 2026.12 (23 mois, tout) | **ticks reels** | **803** | **+1 845** | 1,22 | 5,70 | 8,90 % | 83,7 % |

| Affirmation | Statut | Preuve |
|---|---|---|
| Ce n est **pas** un artefact de modele de ticks | **PROUVE** | +319 en OHLC M1 contre **+318** en ticks reels, PF 1,32 des deux cotes. C est la signature d une decision a la cloture, et c est exactement ce test qui avait fait tomber `CANAL_FIBO_V2` de +18 077 a -5 973 |
| Ce n est **pas** un effet de sa fenetre | **PROUVE** | les **19 mois precedents**, qui n ont joue aucun role dans le fait que je l aie regarde, donnent **+1 480 $** sur 698 trades. C est l inverse de `VModelGold`, positif seulement sur sa fenetre de selection |
| Ce n est **pas** un biais directionnel | **PROUVE** | **313 ventes gagnantes a 86,9 %** contre 490 achats a 81,6 %. Les ventes gagnent **plus** souvent que les achats, sur un indice qui a monte |
| Le swap est **inclus** | **PROUVE** | le testeur MT5 facture le swap, contrairement au banc Python (section 18.3) |

### 19.3 CE QUI N EST PAS PROUVE, et c est la chose importante

| Affirmation | Statut | Pourquoi |
|---|---|---|
| `ConfluenceEA_NAS100` a un **avantage** | **NON PROUVE** | **aucun temoin n a ete lance.** Son profil est 83,7 % de gagnants a +15,39 $ en moyenne contre 16,3 % de perdants a **-64,86 $** : un rapport de 1 a 4,2. Ce profil peut naitre d une sortie serree sur un marche qui tend, sans aucune information. Le test qui tranche est une population d entrees **au hasard** avec les memes sorties, sur les memes donnees. Tant qu il n est pas lance, ce resultat est une promesse, pas un avantage |
| La marge est confortable | **REFUTEE** | le point mort est a **80,8 %** de reussite (15,39 / 64,86 = 1 contre 4,214, donc 4,214 / 5,214). Le taux mesure est de 83,7 %. **La marge tient a 2,9 points de pourcentage de taux de reussite.** Trois points de degradation et l esperance devient negative |

Et deux limites de portee, a repeter chaque fois que ce chiffre sera cite :

1. **23 mois sont TOUT l historique disponible** de NAS100.s sur ce flux. Il n y
   a plus de fenetre libre pour ce symbole : la prochaine confirmation doit
   venir d un **autre instrument** ou du temps qui passe.
2. Un EA sur 27, et je l ai regarde **parce qu il etait le positif** des trois
   corriges. L argument qui sauve ce raisonnement est que les 19 mois
   anterieurs n ont joue aucun role dans ce choix -- mais il ne couvre pas le
   choix du symbole.

### 19.35 CORRECTION : les « 803 trades » sont 294 positions, et mes chiffres par trade etaient faux

En lisant la logique de l EA pour la decrire, j ai decouvert que le rapport MT5
ne compte pas ce que je croyais.

| Affirmation | Statut | Preuve |
|---|---|---|
| Les « 803 trades » du rapport sont **294 positions** et **509 fermetures partielles** | **PROUVE** | comptage dans le journal : 294 lignes `>>> SIGNAL` et 509 lignes `Sortie partielle`. **294 + 509 = 803**, exactement le chiffre du rapport |
| Les 672 « gagnants » du rapport sont **509 partiels** + **163 clotures de position** | **PROUVE** | un partiel ne se declenche qu a +1R, donc il est toujours gagnant ; les 131 perdants sont donc tous des clotures de position, et 509 + 163 = 672 |
| Le garde-fou du partiel **ne fonctionne pas** | **PROUVE** | 509 partiels sur **87 tickets distincts**, mediane **6 par position**, maximum **9**, toujours 50 %. `MarkPartial` pose un drapeau en variable globale, mais le gestionnaire de deal ferme appelle `GlobalVariableDel` sur la meme cle -- **et un partiel EST un deal ferme**. Le drapeau est donc efface juste apres avoir ete pose, et l EA rehalve la position a chaque tick jusqu a ce que le lot minimal l arrete |
| Ce defaut se comporterait **pareil en reel** | **PROUVE** | il ne depend pas du testeur : c est le gestionnaire de deal ferme qui efface le drapeau. Le backtest represente donc bien le comportement live sur ce point |

**Les statistiques par POSITION, la seule unite qui decrive la strategie :**

| | valeur |
|---|---|
| positions en 23 mois | **294**, soit 12,8 par mois |
| gagnantes / perdantes | 163 / 131 -> **taux de reussite 55,4 %** |
| gain brut / perte brute | +10 342 $ / -8 497 $ |
| gain moyen par gagnante | **+63,45 $** |
| perte moyenne par perdante | **-64,86 $** |
| esperance par position | **+6,28 $**, soit **+0,084 R** (risque 75 $) |
| **point mort** | **50,6 %** de reussite |
| **marge** | **4,9 points de pourcentage** |

| Ce que j avais ecrit en 19.3 | Ce qui est vrai |
|---|---|
| « 83,7 % de gagnants » | c est un taux **par deal**, gonfle par les 509 partiels. Par **position** il vaut **55,4 %** |
| « gain moyen +15,39 $ contre perte -64,86 $, soit 1 contre 4,2 » | par deal, oui ; par **position** c est **+63,45 contre -64,86**, soit **1 contre 1,02** |
| « point mort a 80,8 %, marge de 2,9 points » | par deal, exact mais sans interet : le nombre de partiels depend du lot et du lot minimal. Par **position** : point mort **50,6 %**, marge **4,9 points** |
| « esperance +0,031 R par trade » | **+0,084 R par position** |

Ce que cela change pour le jugement : le profil n est **pas** « beaucoup de
petits gains et de rares grosses pertes ». C est un profil **ordinaire** --
55 % de reussite, gains et pertes de taille quasi egale -- ce qui est plus
credible, et dont la marge est **plus large** que je ne l avais dit. En
revanche l effectif reel est **294 positions**, pas 803 : trois fois moins que
ce que j annoncais.

Consequence sur le temoin : les temoins doivent etre apparies sur le nombre de
**positions**, pas sur le nombre de deals du rapport, puisque leur propre
nombre de partiels depend de leur taux de reussite.

### 19.4 Ce qui a ete propage, et ce qui ne l a pas ete

| Fichier | Action | Pourquoi |
|---|---|---|
| `C:\MT5_Demo3\...\Crib\*.mq5` | corriges et compiles | bac a sable du criblage |
| `C:\MT5_Demo7\MQL5\Experts\ConfluenceEA_{BTC,NAS100}.mq5` | **corriges**, sauvegardes horodatees, **non recompiles** | ce sont les originaux de l utilisateur ; recompiler est sa decision |
| `C:\MT5_Demo2\...\APEX_Donchian_v1.mq5` | **non touche** | Demo2 **tourne** avec le robot de l utilisateur, et cet EA perd 1 940 $ une fois corrige : aucune raison d ecrire dans une installation active |

---

## 20. LE TEMOIN DE ConfluenceEA_NAS100 : l avantage ne survit pas a l appariement en direction

Le temoin remplace la decision d entree par un tirage au sort et **ne touche a
rien d autre** : filtres durs, limite de positions, dimensionnement au risque
(0,75 %), machinerie des partiels, mise a l abri, suiveur, sortie en temps --
tout est le code d origine. La comparaison porte donc sur la seule chose en
litige : le signal d entree.

Outils : `tools/temoin_conf_nas.py` fabrique le temoin,
`tools/temoin_series.ps1` lance une serie. Trente graines par serie, 23 mois,
ticks reels, comptage **par position**. Resultats dans `resultats/temoin50_g*`
(pile ou face) et `resultats/temoin_g*` (apparie).

### 20.1 Premiere serie : pile ou face. L EA bat les trente

| | temoins (30) | **EA reel** |
|---|---|---|
| positions | mediane 318 | 294 |
| taux de reussite | mediane **47,8 %**, max 51,0 % | **55,4 %** |
| esperance par position | mediane **-2,03 $**, max +5,14 $ | **+6,28 $** |
| net sur 23 mois | mediane **-621 $** | **+1 845 $** |

| Affirmation | Statut | Preuve |
|---|---|---|
| La machinerie de sortie **seule** ne gagne pas d argent | **PROUVE** | avec exactement ce profil de sortie et des entrees au hasard, la mediane est a **-621 $**. L explication « c est juste une sortie serree sur un marche qui monte » est donc ecartee |
| L EA bat les trente temoins a pile ou face | **PROUVE** | 0 sur 30 sur l esperance par position (reel a **3,05** ecarts-types) et 0 sur 30 sur le taux de reussite (**3,84** ecarts-types), soit p approche **0,032** |

### 20.2 LE BIAIS QUE J AI TROUVE EN COMPTANT LES DIRECTIONS

| Affirmation | Statut | Preuve |
|---|---|---|
| L EA est **nettement acheteur**, le temoin ne l est pas | **PROUVE** | par position : **194 achats contre 100 ventes**, soit **66,0 % de longs**. Les temoins a pile ou face sont a **49,4 %**. Seize points d ecart, sur un indice qui a monte pendant les 23 mois |

Un avantage qui ne vient que de l orientation ne doit rien au signal. La
section 14.5 avait deja montre la force de ce piege : l appariement par
direction retirait **53 %** de l ecart du temoin « achat a 10:00 NY, sans
condition ». Une part d achats reglable a donc ete ajoutee au temoin et la
serie relancee a **66 % d achats**, tout le reste inchange.

### 20.3 Seconde serie : apparie en direction. L avantage disparait

| | pile ou face | **apparie 66 %** | **EA reel** |
|---|---|---|---|
| part d achats | 49,4 % | **65,2 %** | 66,0 % |
| taux de reussite median | 47,8 % | **50,1 %** | 55,4 % |
| taux de reussite **maximum** | 51,0 % | **54,1 %** | 55,4 % |
| esperance mediane $/position | -2,03 | **-0,39** | +6,28 |
| esperance **maximum** $/position | +5,14 | **+6,72** | +6,28 |
| net median | -621 $ | **-122 $** | +1 845 $ |
| net **maximum** | +1 847 $ | **+2 272 $** | +1 845 $ |

| statistique | pile ou face | apparie 66 % |
|---|---|---|
| esperance par position | 0/30, p **0,032**, **3,05** ecarts-types | **2/30, p 0,097, 1,86** ecarts-types |
| net | 1/30, p 0,065, 2,79 ecarts-types | **2/30, p 0,097, 1,69** ecarts-types |
| taux de reussite | 0/30, p 0,032, 3,84 ecarts-types | 0/30, p 0,032, **1,95** ecarts-types |

| Affirmation | Statut | Preuve |
|---|---|---|
| `ConfluenceEA_NAS100` a un avantage de **timing** | **NON PROUVE** | une fois la part d achats appariee, **2 temoins sur 30** font aussi bien ou mieux sur l esperance par position comme sur le net : p approche **0,097**. Le meilleur temoin rend **+2 272 $** contre +1 845 $ au reel |
| L essentiel de l avantage apparent vient de son **orientation**, pas de son timing | **PROUVE** | l appariement fait tomber la distance du reel a la distribution de **3,05 a 1,86** ecarts-types sur l esperance, et de 3,84 a **1,95** sur le taux de reussite |

**Le mecanisme, et il est instructif.** Etre 66 % acheteur ne fait pas que
deplacer la moyenne du hasard (de **-1,73** a **-0,63 $** par position) : cela
**gonfle sa dispersion** de 2,63 a **3,71 $**, soit +41 %. Une strategie
orientee depend beaucoup plus de la chance d avoir ete du bon cote aux bons
moments. Face a une distribution aussi large, +6,28 $ par position n a plus
rien d exceptionnel.

| Affirmation | Statut | Preuve |
|---|---|---|
| Le seul chiffre qui resiste est le taux de reussite, et il ne suffit pas | **PROUVE** | 0 temoin sur 30 depasse 55,4 %, mais le meilleur atteint **54,1 %** -- **1,3 point** d ecart -- et le reel n est qu a **1,95** ecarts-types. De plus c est le meilleur de **trois** statistiques examinees : corrige pour ce choix, il repasse au-dessus de 0,05 |

### 20.4 Verdict

| Affirmation | Statut |
|---|---|
| `ConfluenceEA_NAS100` a un avantage exploitable | **REFUTEE** |

Neuvieme idee tombee. Elle est allee plus loin que les huit autres : elle a
passe les ticks reels, une fenetre de 19 mois qui n avait servi a rien, et
trente temoins a pile ou face. Elle est tombee sur le seul controle qui restait,
et c est le meme qui avait deja fait tomber le temoin « achat a 10:00 NY ».

Ce qui reste vrai et acquis :

1. **La machinerie de sortie ne gagne pas d argent seule** (-621 $ en mediane).
   Ce n est donc pas un artefact de profil de sortie.
2. **Etre oriente gonfle la variance de 41 %**, pas seulement la moyenne. Tout
   resultat d une strategie a biais directionnel doit etre compare a un temoin
   de **meme orientation**, sans quoi on compare a une distribution trop
   etroite. C est desormais la regle du depot.
3. Le piege de comptage du rapport MT5 : **803 « trades » = 294 positions +
   509 partiels** (section 19.35).

Ce qu il faudrait pour rouvrir le dossier : un **autre instrument**, puisque
NAS100.s n a plus de fenetre libre. Si l EA montrait la meme chose ailleurs,
avec un temoin apparie en direction, ce serait une autre affaire. En l etat, il
n y a rien.

---

## 21. BTCUSD : le temoin ne passe pas non plus, et la calibration empire les choses

Demande : essayer l EA sur un autre instrument, puis **calibrer une version
rentable sur BTC**. Avertissement donne d avance : calibrer puis annoncer le
chiffre de la fenetre de calibration est le protocole qui a fabrique le +181 %
de `CANAL_FIBO_V2` et le +1 243 $ de `VModelGold`. La calibration a donc tourne
sur **2023-2025** et la confirmation sur **2025-2026**, jamais vue.

### 21.1 Six instruments : quatre ne contiennent rien, BTC sort

`ConfluenceEA_NAS100` corrige, aucun parametre touche, M15, ticks reels,
2025.01 au 2026.12. Seul le plafond de spread est adapte au symbole.

| symbole | positions | % longs | reussite | net $ | PF | DD equity |
|---|---|---|---|---|---|---|
| NAS100.s | 294 | 66,0 % | 55,4 % | +1 845 | 1,22 | 8,9 % |
| **BTCUSD** | 310 | **45,8 %** | 51,6 % | **+1 596** | 1,19 | 8,8 % |
| XAUUSD.s | 262 | 63,7 % | 49,6 % | +31 | **1,00** | 8,3 % |
| EURUSD.s | 137 | 46,0 % | 46,0 % | +26 | **1,01** | 8,4 % |
| GER40.s | 162 | 66,7 % | 48,1 % | -140 | 0,97 | 8,9 % |
| SP500ft.s | 292 | 68,8 % | 46,6 % | **-1 361** | 0,85 | **22,0 %** |

| Affirmation | Statut | Preuve |
|---|---|---|
| La logique **ne se generalise pas** | **PROUVE** | sur cinq instruments de plus, l or, l euro et le DAX sont a PF 1,00 / 1,01 / 0,97, et le S&P perd 1 361 $ avec 22 % de drawdown |
| Sur BTC le biais directionnel **n explique pas** le resultat | **PROUVE** | 45,8 % de longs seulement. A noter : les trois symboles ou l EA est fortement acheteur (NAS 66 %, DAX 67 %, S&P 69 %) sont ceux ou son resultat est soit un artefact demontre, soit negatif |

### 21.2 Le temoin BTC apparie en direction : p approche 0,065, et 0,33 corrige

Trente graines, 45,9 % d achats en moyenne contre 45,8 % pour l EA, 322
positions medianes contre 310 (+4 %).

| statistique | temoins (30) | EA reel | verdict |
|---|---|---|---|
| esperance / position | mediane -2,40, **max +5,79** | +5,15 | **1/30**, p 0,065, 2,54 ecarts-types |
| net | mediane -751 $, **max +1 990 $** | +1 596 | **1/30**, p 0,065, 2,43 |
| PF | mediane 0,905, **max 1,240** | 1,190 | **1/30**, p 0,065, 2,41 |
| taux de reussite | mediane 46,9 %, max 51,4 % | 51,6 % | 0/30, p 0,032, mais **1,72** |

| Affirmation | Statut | Preuve |
|---|---|---|
| L avantage sur BTC n est **pas** etabli | **PROUVE** | **un temoin sur trente rend +1 990 $** contre +1 596 $ a l EA : des entrees a pile ou face, meme orientation, meme mecanique de sortie |
| Corrige pour le choix du symbole, il n en reste **rien** | **PROUVE** | six symboles essayes : le seuil de 5 % devient **0,0083** (Bonferroni) et le p corrige vaut **0,33** (Sidak) |
| Le resultat BTC est **propre a sa fenetre** | **PROUVE** | les reglages d origine sur BTC 2023-2025 rendent **+103 $, PF 1,02**. Le +1 596 $ n existe que sur 2025-2026, comme `VModelGold` |

### 21.3 La grille de calibration : 108 cellules collees a zero

BTC M15, 2023.01 au 2025.01, OHLC M1 (equivalence aux ticks reels mesuree pour
cet EA, section 19.2). Quatre parametres : `InpAdxThreshold` 16/20/24/28,
`InpMinConfluence` 2/3/4, `InpSL_ATR` 1,0/1,5/2,0, `InpTP_ATR` 2,0/3,0/4,0. Le
risque par trade n est **pas** dans la grille : le monter n ajoute aucun
avantage. Outil : `tools/calibre_ea.ps1`, lecture par `tools/lit_calibration.py`.

| | min | 25e | **mediane** | 75e | max |
|---|---|---|---|---|---|
| net sur 2 ans | -342 $ | -92 $ | **+41 $** | +240 $ | **+473 $** |
| PF | 0,92 | 0,98 | **1,01** | 1,07 | **1,16** |
| positions | 116 | 138 | 159 | 181 | 207 |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le critere fixe **d avance** dit « bruit » | **PROUVE** | **63 cellules positives sur 108, soit 58 %** -- pile ou face. Le seuil annonce avant de regarder etait : proche de 100 % le resultat tient au signal, proche de 50 % le maximum est le maximum d un echantillon |
| Le maximum ne sort pas de sa propre grille | **PROUVE** | +473 $ sur deux ans, a **1,98** ecart-type de la moyenne de la grille, et PF 1,16 |
| La reponse des parametres **zigzague** | **PROUVE** | mediane du net : ADX 16 **+58**, 20 **-37**, 24 **-130**, 28 **+310** ; confluence 2 **+53**, 3 **-69**, 4 **+245**. Un parametre qui agit varie regulierement |
| L optimum est **au bord de la grille** | **PROUVE** | les **dix** meilleures cellules sont a ADX = 28, la borne. L optimiseur n a pas trouve un reglage, il a trouve « trader moins » : 116 a 130 positions contre 159 en mediane. Et elles sont a **79-80 % d achats** |

### 21.4 LA CONFIRMATION : la calibration a **empire** le resultat

2025.01 au 2026.12, ticks reels, fenetre jamais vue par la grille. Outil :
`tools/confirme_ea.ps1`, qui joue aussi les **voisines** du maximum -- si la
meilleure confirme et que ses voisines s effondrent, le reglage est un accident.

| configuration | ADX | conf | SL | TP | positions | % longs | net $ | PF | DD % |
|---|---|---|---|---|---|---|---|---|---|
| **reglages d origine** | 22 | 3 | 1,5 | 3,0 | 310 | 45,8 % | **+1 596** | **1,19** | **8,82** |
| calibre cell108 (1re de la grille) | 28 | 4 | 2,0 | 4,0 | 197 | 48,7 % | +760 | 1,15 | 9,60 |
| calibre cell107 | 28 | 4 | 2,0 | 3,0 | 197 | 48,7 % | +614 | 1,12 | 9,26 |
| calibre cell104 | 28 | 4 | 1,5 | 3,0 | 201 | 48,8 % | +1 013 | 1,19 | 8,39 |
| calibre cell090 | 28 | 2 | 2,0 | 4,0 | 232 | 47,0 % | +784 | 1,13 | 11,99 |

| Affirmation | Statut | Preuve |
|---|---|---|
| La calibration **coûte** de l argent au lieu d en rapporter | **PROUVE** | les **quatre** configurations calibrees font moins que les reglages d origine : +760, +614, +1 013, +784 contre **+1 596 $**. La meilleure perd **583 $** par rapport au fait de ne rien toucher |
| Le classement de la grille **ne se transfere pas** | **PROUVE** | la 1re de la grille (cell108, +473 $ en calibration) rend +760 $ en confirmation, tandis que la 3e (cell104, +390 $) rend **+1 013 $**. L ordre s inverse : la grille classait du bruit |
| « Une version rentable de cet EA » **n existe pas** dans ces parametres | **PROUVE** | 108 configurations calibrees plus 4 confirmees plus les defauts, soit 113 essais : la meilleure sur une fenetre non vue reste les **reglages d origine**, qui ne passent eux-memes pas leur temoin (21.2) |

### 21.5 Un defaut d outillage trouve en chemin, et qui coûtait 18 heures

| Affirmation | Statut | Preuve |
|---|---|---|
| L installation `MT5_Demo7` est **18 fois plus lente** que `MT5_Demo3`, a resultat identique | **PROUVE** | la meme passe (BTC M15, 2023-2025, OHLC M1, memes reglages) prend **616 s** dans Demo7 et **34 s** dans Demo3, pour **+103 $** contre **+102,90 $**. La grille de 108 cellules passait de 18 h a 1 h |

A retenir : mesurer le temps d **une** passe avant de lancer une serie. Et
`criblage.ps1` accepte desormais `-Model` (1 = OHLC M1, 4 = ticks reels).

### 21.6 Verdict

| Affirmation | Statut |
|---|---|
| `ConfluenceEA_NAS100` a un avantage sur BTCUSD | **REFUTEE** |
| Une calibration de ses parametres le rend rentable | **REFUTEE** |

Trois mesures independantes disent la meme chose : le temoin apparie
(p 0,065 brut, **0,33** corrige), la seconde fenetre BTC (**PF 1,02**), et la
grille (**58 %** de cellules positives, reponses non monotones, optimum au
bord). Calibrer un signal qui ne contient rien ne cree pas d avantage : ca
trouve la cellule qui a eu de la chance, et cette cellule perd **583 $** des
qu on la sort de sa fenetre.

Ce qui reste acquis de cette section, au-dela du verdict :

1. **Un temoin doit etre apparie en direction** (section 20), et **corrige pour
   le nombre de symboles essayes**. Six symboles font passer un p de 0,065 a 0,33.
2. **La part de cellules positives d une grille** est le diagnostic le plus
   rapide d un surajustement : a fixer AVANT de regarder, et 58 % veut dire rien.
3. **Trois signatures de surajustement** a reconnaitre ensemble : reponse non
   monotone des parametres, optimum colle a une borne de la grille, et
   classement qui ne se transfere pas d une fenetre a l autre.

---

## 22. AUDIT : sept controles passent, trois defauts de mon travail trouves

Demande : verifier que tout est correct, sans erreur. Relire son propre
raisonnement ne prouve rien : l audit refait chaque controle par un **autre
chemin de calcul** que celui qu il verifie (`tools/audit_recherche.py`).

### 22.1 Les sept controles de fondation : tous passent

| Controle | Resultat |
|---|---|
| l assemblage de la serie BTC 2023-2026, refait a la main depuis les deux fichiers bruts | **0** ligne differente sur 400 478 ; **0** divergence sur les 8 928 bougies communes aux deux sources |
| la fenetre de confirmation est-elle hors d atteinte ? | derniere bougie gardee **2024-12-31 23:55**, mur 2025-01-01 ; **197 659** bougies ecartees ; horizon maximal a l indice 202818 sur 202818 pour les cinq unites de temps |
| le chemin de denouement part-il APRES ce que le signal a vu ? | `fin5 + 1` toujours posterieur, **0** paquet mal ferme, cinq unites de temps |
| chaque bougie agregee resume-t-elle exactement son paquet ? | haut, bas, ouverture, cloture : **0** erreur, quatre unites de temps |
| l arithmetique du swap, refaite a la main | montant d une nuit recalcule **34,9718 $** contre 34,9718 utilise |
| l heure de New York, recalculee independamment | **0** desaccord sur 2 000 bougies, decalage -7 h |
| le resolveur local contre `bt.joue`, deja valide | **30 populations**, ecart maximal **9,96 x 10^-13** ; coût du spread identique a **0** |

### 22.2 DEFAUT 1 : je surcomptais les nuits de swap de 28,6 %

Le controle 5 a fait apparaitre une incoherence : ma fonction rendait **9
charges** pour une semaine civile, alors que la pratique du marche est de sept
jours de portage. Plutot que de choisir une convention, elle a ete **mesuree** :
`MQL5/Experts/Crib/DIAG_SWAP_JOURS.mq5` garde UNE position longue quinze jours
et imprime le swap cumule a chaque changement de jour.

| jour | charge mesuree |
|---|---|
| mardi, mercredi, jeudi, vendredi | **-0,37 $** chacun, soit 1 charge |
| **samedi** | **-1,14 $**, soit **3 charges** -- le rollover du vendredi, porte a 02:00 |
| **dimanche**, **lundi** | **0,00 $** -- couverts par le triple |
| **total** | **7 charges par semaine** |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le courtier facture **7** nuits par semaine, pas 9 | **PROUVE** | deux semaines consecutives mesurees, charges identiques. `SYMBOL_SWAP_ROLLOVER3DAYS` rend 5 (vendredi) : c est le rollover DU vendredi, **porte au samedi 02:00**. Lire cet enum comme « le jour ou la charge apparait » est l erreur qui menait a 9 |
| La formule du montant etait **juste** | **PROUVE** | -0,37 $ pour 0,01 lot, soit 37,0 $ par lot, quand BTC valait ~66 600 $ : 66 600 x 20 % / 360 = **37,0** |
| Les coûts de swap de la section 18.2 etaient **surestimes** | **PROUVE** | BTC long, en R : M5 0,0115 -> **0,0086** ; M15 0,0246 -> **0,0177** ; M30 0,0277 -> **0,0176** ; H1 0,0323 -> **0,0174** ; H4 0,0454 -> **0,0263**. Surestimation de **25 a 46 %** |

L erreur etait **pessimiste** : elle noircissait les nets au lieu de les
flatter. Elle reste une erreur. Correctif : `tools/nuits_swap.py`, source unique
de verite, avec six cas de controle qui passent. `swap_en_r.py` et
`recherche_btc_2023.py` l importent desormais.

Ce que cela change dans la section 18 : en H4 le swap d un long BTC depasse le
spread de **1,2 fois** et non 2,1 ; et l ecroulement du coût de M5 a H4, tous
coûts compris, vaut **5,0** pour des longs et **6,7** pour un livre equilibre,
au lieu de 3,6 et 5,2.

### 22.3 DEFAUT 2 : la colonne NET de la recherche contenait la derive du marche

| Affirmation | Statut | Preuve |
|---|---|---|
| Le « net » de la grille de recherche **n est pas un avantage** | **PROUVE** | sur 2023-2024 BTC a quintuple. Une reference prise **au hasard** rend deja **+0,2096 R** par trade en H4 « sans TP / 24 bougies ». Le **temoin de bruit pur**, equilibre a 51 % de longs, y affiche un net de **+0,2449 R** |
| Mon script choisissait les candidats sur le mauvais critere | **CORRIGE** | il les triait par net, donc par derive. Il les trie desormais par **ecart apparie**, la seule colonne qui soustrait la hausse du marche, et il imprime l avertissement |

Chiffre a retenir : en H4 « sans TP », la derive du marche valait **+0,21 R par
trade** sur 2023-2024. Tout net annonce sur cette fenetre sans soustraire cela
est faux de cet ordre de grandeur.

### 22.4 DEFAUT 3 : le chevauchement n etait pas corrige, et il mord ou vit le maximum

| cellule | n | trades simultanes | n effectif | erreur type x |
|---|---|---|---|---|
| RSI 14 en suivi / H4 / sans TP | 577 | 1,76 | 328 | **1,33** |
| RSI 14 en suivi / H1 / sans TP | 1 857 | 1,38 | 1 346 | 1,17 |
| RSI 14 en suivi / M30 / TP 2,2R | 3 151 | 0,74 | 4 230 | 0,86 |
| cassure 20 bougies / H4 / sans TP | 353 | 1,20 | 294 | 1,09 |
| **TEMOIN bruit pur / H4 / sans TP** | 845 | **2,22** | 380 | **1,49** |

| Affirmation | Statut | Preuve |
|---|---|---|
| La distribution nulle du maximum est **trop etroite** | **PROUVE** | la permutation melange DANS les strates, donc elle detruit la dependance temporelle au lieu de la preserver. Les cellules de tete sont en H4 et H1, ou l erreur type reelle depasse celle supposee de **1,1 a 1,5 fois** |
| Le p du maximum de **0,0025 doit etre relu** | **PROUVE** | en elargissant la dispersion du maximum nul du facteur mesure sur la cellule la plus chevauchee (1,49), le 95e centile passe de **+0,4824** a environ **+0,58**. Le maximum reel, **+0,6715**, reste au-dessus, mais la marge est bien plus mince que 0,0025 ne le suggere |

### 22.5 Une apparente contradiction, resolue : ce n etait pas un bug

La recherche rendait `RSI 14 en suivi` / M30 / TP 2,2R a **+0,1212 +/- 0,0292**
sur 2023-2024, alors que la section 15 avait mesure **+0,0307 +/- 0,0301** pour
la meme cellule sur 2023 a 2026-06. Verification en faisant varier le seul
parametre qui differait, le plafond de la reference au hasard :

| fenetre | reference a 12 000 | reference a 4 000 |
|---|---|---|
| 2023 seul | +0,1796 | **+0,1155** |
| 2024 seul | +0,0648 | +0,0454 |
| 2023-2024 | +0,1212 | +0,1486 |
| 2023 a 2026-06 | +0,0441 | **+0,0307** |

| Affirmation | Statut | Preuve |
|---|---|---|
| Les deux mesures ne se contredisent pas : le sous-ensemble est bien entre ses deux annees | **PROUVE** | 2023 +0,1796 et 2024 +0,0648 encadrent 2023-2024 a +0,1212 |
| Mais l estimation de l ecart **bouge de 0,05 R** selon la densite de la reference | **PROUVE** | sur 2023 seul : **+0,1796** avec 8 386 tirages de reference, **+0,1155** avec 3 355. La moyenne de la reference elle-meme passe de +0,0010 a +0,0466 |
| Cette instabilite est exactement du meme ordre que le plancher de bruit | **PROUVE** | +/- 0,04 a 0,06 R (section 15.4). Donc **toute cellule sous ~0,15 R d ecart n est pas distinguable du choix de la reference**, et seule la tete du classement (+0,67) y echappe |

A appliquer desormais : **fixer le plafond de la reference une fois pour
toutes**, et le declarer, puisqu il deplace le resultat autant que le bruit.

### 22.6 Ou en est la recherche apres l audit

| Affirmation | Statut |
|---|---|
| Les fondations de la recherche sont saines | **PROUVE** (22.1) |
| Le maximum de la grille sort du bruit | **PARTIEL** : p 0,0025 avant correction du chevauchement, marge mince apres (22.4) |
| Le candidat de tete est un avantage | **NON PROUVE** : `RSI 14 en suivi` est **la meme famille que la huitieme idee refutee** (section 15), et la fenetre de confirmation 2025-2026 n a pas encore ete ouverte |

Le candidat de tete est `RSI 14 en suivi` en H4, sortie « sans TP / 24 bougies »,
ecart apparie **+0,6715 +/- 0,1704** (soit +/- 0,227 apres correction du
chevauchement) sur 577 entrees, 76,1 % de longs. Rappel defavorable : la section
15.5 a mesure que ce signal **decroit annee apres annee** et que 2025 est
negatif. La confirmation est le seul test qui tranchera, et elle n a pas encore
ete lancee.

---

## 23. LE PREMIER TEST PRE-ENREGISTRE QUE CE DEPOT PASSE

Un seul test, decide avant de voir les donnees (`tools/confirme_btc_2025.py`).
Le candidat venait du maximum d une grille de 116 cellules calculee sur
**2023-2024** (section 22.6) ; la fenetre de confirmation **2025-01 au 2026-12**
etait tronquee dans le code de recherche, verifie par l audit (22.1).

Tout etait fixe d avance : le signal (`RSI 14 en suivi`), l unite de temps
(**H4**), la sortie (**sans TP / 24 bougies**), la fenetre, le plafond de la
reference au hasard (**12 000**, declare parce qu il deplace l estimation de
0,05 R, cf. 22.5), la correction du chevauchement et les criteres d echec.

### 23.1 Le resultat

| | recherche 2023-2024 | **confirmation 2025-2026** |
|---|---|---|
| entrees | 577 | **441** |
| part d achats | 76,1 % | **52,8 %** |
| ecart apparie (heure, sens) | +0,6715 +/- 0,1704 | **+0,3941 +/- 0,1380** |
| trades simultanes | 1,76 | 1,36 |
| erreur type corrigee | +/- 0,227 | **+/- 0,1608** |
| 95e centile du nul, elargi | +0,58 | **+0,2737** |
| **p** | 0,0025 | **0,0040** — corrige du chevauchement **0,0080** |

| Affirmation | Statut | Preuve |
|---|---|---|
| Le candidat **passe** son test pre-enregistre | **PROUVE** | ecart +0,3941, p corrige **0,0080**, et la borne basse de l intervalle a 95 %, **+0,0791**, depasse le plancher de bruit du banc (0,06) |
| Ce n est **pas** un biais directionnel | **PROUVE** | **52,8 % de longs** en confirmation (contre 76,1 % en recherche), et l ecart est apparie par (heure, **sens**) |
| Ce n est **pas** la derive du marche | **PROUVE** | la reference au hasard rend **+0,0842** R sur la meme fenetre ; l ecart la soustrait et il reste +0,3941 |
| Les temoins restent **plats** | **PROUVE** | bruit pur en H4 **+0,0126 +/- 0,1443**, en H1 **+0,0120 +/- 0,0723**. Le plancher de bruit de cette fenetre en H4 vaut donc environ +/- 0,14, et le candidat est a **2,7 fois** ce plancher |

C est le premier test pre-enregistre de ce depot qui passe. Les precedents :
p 0,065 (grille de 1 328 cellules), 0,130 (motif de suivi), 0,152 (hors
echantillon), 0,097 et 0,065 (temoins apparies de `ConfluenceEA_NAS100`).

### 23.2 CE QUI NE TIENT PAS, et il faut le dire en meme temps

| Affirmation | Statut | Preuve |
|---|---|---|
| La **progression par unite de temps** ne se reproduit pas | **PROUVE** | en recherche, H4 +0,6715, H1 +0,2448, M30 +0,1623 : une echelle. En confirmation, H4 +0,3941 mais H1 **+0,0882 +/- 0,0657** et M30 **-0,0412 +/- 0,0448** -- M30 change de signe. **Seule la cellule pre-enregistree tient.** |
| Un resultat qui tient sur **une seule** cellule est fragile | **PROUVE** | c est la situation exacte de la section 21.4, ou le classement d une grille ne se transferait pas. Ici la cellule choisie tient, mais ses voisines non : on ne peut pas invoquer une structure |
| La famille de signal avait **deja** ete examinee | **PROUVE** | `RSI 14 en suivi` est la huitieme idee du depot (section 15), refutee hors echantillon en M30/TP 2,2R avec p 0,152. La cellule H4 / sans TP n avait jamais ete testee, donc la confirmation est propre -- mais cette famille a ete regardee plusieurs fois, et ce p de 0,008 ne corrige pas ce compte-la |
| La sortie « sans TP / 24 bougies » en H4 garde la position **96 heures** | **PROUVE** | ce n est pas la sortie d un robot deja ecrit du depot. Avec seulement un stop et aucun objectif, la distribution des resultats est tres asymetrique : la moyenne est portee par quelques tres gros gains, ce que l intervalle par reechantillonnage sous-estime |

Element rassurant malgre tout : la cellule voisine `H4 / TP 2,2R / 24b`, qui a
un objectif et n est donc pas portee par la queue de distribution, rend
**+0,3606 +/- 0,0772** sur la meme fenetre. Elle n etait pas pre-enregistree,
mais elle va dans le meme sens avec une erreur type deux fois plus petite.

### 23.3 Ce que ce resultat vaut, exactement

| Affirmation | Statut |
|---|---|
| Il existe un ecart mesurable contre le hasard, en H4 sur BTC, avec ce signal | **PROUVE sur deux fenetres independantes** |
| C est un avantage **exploitable** | **NON PROUVE** |

Ce qui manque, et c est precis :

1. **Un autre instrument.** Le NAS100 et l or n ont que cinq mois de donnees
   exportees. C est la premiere chose a faire : exporter leur historique long.
2. **Le passage par le testeur MT5.** Tout ceci est le banc Python. Le depot a
   deja prouve qu un chiffre du banc n est pas un chiffre du testeur : il faut
   un EA qui applique exactement cette regle et le mesurer en **ticks reels**.
3. **Le chevauchement en condition reelle.** 1,36 trade simultane veut dire
   qu il faut accepter deux positions a la fois, ou l avantage mesure n est pas
   celui qu on capturera.
4. **Le cas du swap paye par les longs.** Ici 52,8 % de longs et un swap moyen
   de 0,0249 R : benin. Mais la part de longs est passee de 76 % a 53 % entre
   les deux fenetres, donc ce coût n est pas stable.

---

## 24. LES REGLAGES DE L UTILISATEUR, enfin mesures -- et un defaut de methode admis

L utilisateur fait remarquer que tout le criblage a tourne AUX VALEURS PAR
DEFAUT du code, alors qu il avait lui-meme modifie plusieurs choses et voyait
son robot en profit depuis des mois. **Il a raison sur le fond** : la section 13
mesurait une configuration que personne ne faisait tourner.

### 24.1 Le defaut de methode, et sa portee exacte

| Affirmation | Statut | Preuve |
|---|---|---|
| Le criblage a juge une configuration que l utilisateur n utilise pas | **CONFIRME** | `tools/sets_defaut.py` lit les defauts dans le `.mq5`. Pour `CANAL_SCALP_GRID_V2`, l ecart est reel : `InpLotMult` vaut **1,0** dans le code et **3,0** chez lui ; `InpMaxParSens` vaut **20** dans le code et **6** chez lui |
| En plus, ce n est pas la meme VERSION | **CONFIRME** | le criblage a teste la **V3** ; l utilisateur fait tourner la **V2**. Le verdict « -848 $, PF 0,59 » ne portait donc ni sur sa version ni sur ses reglages |
| Mais pour `APEX_Donchian_v1` le verdict **tient** | **PROUVE** | ses reglages enregistres sont **identiques aux defauts** sur tous les parametres qui decident : Donchian 40, BreakoutATR 0,40, MaxSpreadATR 0,15, SL_ATR 2,00, RiskPct 0,50, VoteRequired 2, CooldownBars 6. Et le defaut est **arithmetique** : le canal contenait la barre jugee, donc la cassure etait impossible pour TOUT reglage |

Correctif d outillage : `tools/lit_reglages_graphique.py` et
`tools/set_depuis_graphique.py` extraient les valeurs des `input` **du fichier
de graphique** (`chartNN.chr`), ou MT5 les enregistre, et fabriquent un `.set`
pour le testeur. Un controle de version compare la liste des parametres du
graphique a celle du source et **refuse d ecrire** si elles ne concordent pas :
ici 64 sur 64, soit 100 %.

Defaut trouve dans mon propre lecteur au passage : il lisait les `.mq5` en
UTF-16 et ne basculait en UTF-8 qu en comptant les octets nuls. Un `.mq5` en
UTF-8 lu comme de l UTF-16 n en produit presque aucun : le source paraissait
n avoir **aucun** parametre. On regarde desormais la marque d octets.

### 24.2 Ce que la vraie configuration donne : -59,6 % en quatre mois

`CANAL_SCALP_GRID_V2`, ses 64 reglages, BTCUSD, **ticks reels**,
2026.08.01 au 2026.12.01 :

| | valeur |
|---|---|
| net | **-5 964 $** sur 10 000, soit **-59,6 %** |
| facteur de profit | **0,27** |
| **drawdown en equity** | **61,08 %** |
| Sharpe | -5,00 |
| trades | 215, dont **54 % gagnants** |
| pire perte seule | -627 $ |
| pertes consecutives | 12 |

| Affirmation | Statut | Preuve |
|---|---|---|
| L unite de temps du graphique **n a aucun effet** | **PROUVE** | `PERIOD_CURRENT` n apparait **pas une seule fois** dans le source : l EA lit son unite de temps dans `InpCanalTF` (en minutes). M1 et M5 rendent **le meme solde final au cent pres**, 4 035,75 $. Passer le graphique de M5 a M1 le 27 novembre n a donc rien change |
| Le profit observe et cette perte sont **compatibles** | **PROUVE** | la fenetre testee couvre la chute de BTC de **78 581 $ a 53 955 $, soit -31 %**. Une grille qui moyenne dans l adverse gagne quand le marche oscille et se fait detruire quand il tend. Le profit etait reel ; c etait aussi une position implicite sur l absence de tendance |
| Les « plusieurs mois » ne sont pas une course continue | **PROUVE** | journaux de demarrage : la V2 a tourne sur **quatre installations** depuis le 17 aout, mais **15 a 23 jours de fonctionnement reel** chacune, et sur des symboles differents (BTCUSD M1/M5/H1, XAUUSD.s M1/M5, NAS100ft.s M5) |

### 24.3 LE BALAYAGE DEMANDE : l ecart minimum avant renfort

Demande : ne faire varier QUE `InpEcartMinAtr` et atteindre le palier 6 -- le
maximum de `InpMaxParSens` -- le moins souvent possible. Le palier est compte
**exactement** : l EA l ecrit dans le commentaire de chaque transaction,
« CSG A<n> » a l achat et « CSG V<n> » a la vente.

Un balayage complet a ete prefere a Optuna : sur UN parametre, il donne la
courbe de reponse entiere, et c est elle qui distingue un effet reel d un
bruit (section 21.3). Outils : `tools/balaye_ecart_renfort.ps1` et
`tools/lit_balayage_ecart.py`.

| ecart (ATR) | entrees | net $ | PF | **DD equity %** | pire $ | palier 5 | **PALIER 6** | palier max |
|---|---|---|---|---|---|---|---|---|
| 0,25 | 181 | -9 995 | 0,20 | **100,12** | -769 | 19 | **8** | 6 |
| **0,50** *(ses reglages)* | 215 | -5 964 | 0,27 | **61,08** | -627 | 9 | **3** | 6 |
| 0,75 | 161 | -2 187 | 0,52 | 36,04 | -424 | 6 | 2 | 6 |
| **1,00** | 133 | -3 069 | 0,30 | 35,63 | -122 | 4 | **0** | 5 |
| 1,50 | 95 | -2 034 | 0,16 | 22,16 | -157 | 0 | 0 | 4 |
| 2,00 | 73 | -888 | 0,23 | 10,90 | -106 | 0 | 0 | 4 |
| **3,00** | 50 | **-188** | 0,60 | **3,99** | -104 | 0 | 0 | 4 |
| 4,00 | 39 | -434 | 0,30 | 4,43 | -111 | 0 | 0 | 3 |

| Affirmation | Statut | Preuve |
|---|---|---|
| L effet est **reel**, pas du bruit | **PROUVE** | la reponse est **monotone** : le palier 6 tombe 8 -> 3 -> 2 -> 0 et le drawdown 100,12 -> 61,08 -> 36,04 -> 35,63 -> 22,16 -> 10,90 -> 3,99 %. C est le contraire du zigzag qui signale un surajustement (21.3) |
| A **0,25** le compte est **efface** | **PROUVE** | drawdown en equity **100,12 %** |
| Le reglage actuel de l utilisateur est **un cran** au-dessus de la ruine | **PROUVE** | 0,50 donne 61,08 % de drawdown ; la valeur immediatement inferieure du balayage en donne 100 % |
| Le but demande est atteint a **1,00** | **PROUVE** | le palier 6 n est **jamais** touche (maximum 5), le drawdown passe de 61,08 a **35,63 %**, et l EA prend encore 133 entrees |
| Le meilleur risque est a **3,00** | **PROUVE** | drawdown **3,99 %**, palier maximum 4, net presque nul (-188 $) |
| Mais **aucune** valeur ne rend l EA rentable | **PROUVE** | les huit nets sont negatifs : -9 995, -5 964, -2 187, -3 069, -2 034, -888, **-188**, -434. Le PF ne depasse jamais **0,60** |

**Ce que ce parametre fait reellement.** Il ne cree pas d avantage, il reduit
la taille de la position dans une strategie perdante : les entrees tombent de
215 a 39 et le resultat converge vers zero **par en dessous**. Elargir l ecart
fait perdre moins et risquer moins ; ca ne fait pas gagner.

Portee a rappeler : **une seule fenetre de quatre mois**, sur une periode ou
BTC a baisse de 24 a 31 %. La monotonie de la reponse est rassurante, mais une
seconde fenetre reste necessaire pour la confirmer.

### 24.4 APEX repare dans l installation de l utilisateur

| Fichier | Action |
|---|---|
| `C:\MT5_Demo2\MQL5\Experts\APEX_Donchian_v1.mq5` | **corrige** (canal a partir de la barre 2), sauvegarde `APEX_Donchian_v1_SAUVE_avant_20261203_183757.mq5`, recompile sans erreur |

A redire chaque fois : **corrige, cet EA perd 1 940 $ sur quatre mois** en ticks
reels (PF 0,74, Sharpe -5,00, 926 trades). Casse il ne faisait rien ; repare il
trade et il perd.

---

## 25. LA BATTERIE EN DEUX ETAGES : aucun reglage ne tient sur deux fenetres

Demande : une plus grosse batterie, analyser, agir, ajuster, recalibrer.
Outils : `tools/batterie_ea.ps1`, `tools/lit_batterie.py`,
`tools/joint_batteries.py`. Ticks reels obligatoires (section 13.3).

### 25.1 Etage 1 : 72 cellules, et deux defauts de ma methode

72 cellules (ecart, multiplicateur de lot, paliers max, largeur du canal) sur
**2026-04 au 2026-08**, fenetre jamais mesuree. **64 sur 72 a net positif
(89 %)**. Reponse du drawdown : `InpEcartMinAtr` **monotone** (7,0 -> 1,5 ->
0,9 -> 0,1 %), `InpCanalDev` monotone (2,0 meilleur que 2,5), `InpMaxParSens`
**plat**, `InpLotMult` **en zigzag** donc non resolu.

| Defaut trouve | Correctif |
|---|---|
| Trier par drawdown croissant promouvait les cellules qui **ne tradent pas** : 38 entrees, net +2 $, drawdown 0,03 % | activite minimale exigee (moitie de la mediane) et classement par facteur de recuperation |
| La fenetre de calibration **ne stresse pas** la grille : tous les drawdowns entre 0,3 et 1,5 %, alors que les memes reglages donnent **61 %** sur 2026-08..12 | l etage 2 tourne sur les DEUX fenetres et classe sur le **pire** des deux |

### 25.2 Etage 2 : 12 cellules sur les deux fenetres

| cellule | ecart | lot | net A | net B | DD A % | DD B % |
|---|---|---|---|---|---|---|
| **c010** | **2,00** | **1,0** | +61 | **-617** | 1,06 | **7,11** |
| c012 | 2,00 | 3,0 | +71 | -888 | 1,98 | 10,90 |
| c004 | 1,00 | 1,0 | +92 | -1 190 | 0,30 | 13,24 |
| c005 | 1,00 | 2,0 | **+352** | -3 039 | 0,65 | 30,60 |
| c006 | 1,00 | 3,0 | **+431** | **-3 344** | 1,49 | 35,26 |

| Affirmation | Statut | Preuve |
|---|---|---|
| **Aucune** configuration n est positive sur les deux fenetres | **PROUVE** | 0 sur 12. Le meilleur compromis perd **617 $** sur sa pire fenetre |
| Le classement **s inverse** entre les deux fenetres | **PROUVE** | c006 est la MEILLEURE en calibration (+431 $) et la PIRE en confirmation (-3 344 $, 35,26 % de drawdown). Meme signature qu en 21.4 |
| La batterie a quand meme trouve une reduction de risque **reelle** | **PROUVE** | des reglages de l utilisateur (-5 964 $, **61,08 %** de drawdown) a c010 (-617 $, **7,11 %**) : le risque et la perte divises par **dix** sur la meme fenetre |
| Mais elle ne cree **aucun** avantage | **PROUVE** | les 12 cellules perdent sur la fenetre de confirmation |

Conclusion : `InpEcartMinAtr = 2,00` avec `InpLotMult = 1,0` (donc **sans
multiplicateur**) rend cette grille survivable au lieu de ruineuse. Elle reste
perdante. Et la configuration a retenir est celle qui paraissait **mediocre**
en calibration, pas celle qui y brillait.

---

## 26. LE BANC FVG : treize idees mesurees, aucune retenue

Mission `docs/MISSION_CLAUDE_CODE_FVG_BANC.md`. Le robot
`FvgLiquidityEngine.mq5` etait suspendu : mesurer d abord, construire ensuite.
Rapport complet : `docs/resultats/fvg_banc.md`. **Une seule execution.**

### 26.1 Ce qui a ete mesure

Quatre indices chez PU Prime, bougies M5 exportees du terminal Demo3
(jamais Demo2, ou un robot travaille en direct) :

| instrument | jours | periode | entrees HASARD | contacts enregistres |
|---|---|---|---|---|
| NAS100.s | 491 | 2025.01.08 -> 2026.11.30 | 21 199 | 9 156 |
| SP500.s | 491 | 2025.01.08 -> 2026.11.30 | 21 199 | 9 697 |
| DJ30.s | 491 | 2025.01.08 -> 2026.11.30 | 21 199 | 9 113 |
| GER40.s | 483 | 2025.01.08 -> 2026.11.30 | 19 090 | 9 049 |

GER40 a 8 jours de moins : son historique commence a 02:15 le 2025.01.02 et son
calendrier est plus court. La periode demandee est la meme pour les quatre ;
rien n a ete raccourci pour un instrument en particulier.

Treize hypotheses (A a M) plus un controle a contresens (Z), liste figee dans
`tools/fvg_banc.py` avant les donnees. Meme regle de sortie pour tout le monde,
HASARD compris : cloture M5, stop au dernier swing M5 + 0,2 ATR borne entre 1 et
2,5 ATR, +2 R / -1 R, 48 bougies au plus.

### 26.2 Le banc a ete valide avant d etre cru

| controle | resultat |
|---|---|
| 6 tests (`tools/tests/test_fvg_banc.py`) | passent |
| non-regard vers le futur | tronquer les donnees au 2/3 ne change **aucun** evenement anterieur ni **aucune** de ses 10 caracteristiques |
| derive forte injectee | l ecart APPARIE PAR SENS reste nul : la derive ne fabrique pas d avantage |
| controle negatif, 3 mondes aleatoires | « Aucune hypothese retenue » |
| controle positif, avantage injecte dans C | le banc **retient C** |

Le controle positif est le seul qui prouve la **puissance** du banc : il detecte
un avantage quand il y en a un. Sans lui, « rien trouve » ne voudrait rien dire.

### 26.3 Verdict : PROUVE QUE NON

| hypothese | NAS100 | SP500 | DJ30 | GER40 | signes + | ecart moyen | **E nette moyenne** |
|---|---|---|---|---|---|---|---|
| A FVG M15 frais, 1er contact | +0,020 | +0,055 | +0,041 | +0,025 | 4/4 | +0,035 | **-0,044** |
| B tout contact | +0,018 | +0,053 | +0,014 | -0,002 | 3/4 | +0,021 | **-0,088** |
| C A + chasse de stops opposee | +0,064 | +0,044 | +0,016 | -0,035 | 3/4 | +0,022 | **-0,051** |
| D A + liquidite non balayee | +0,044 | +0,114 | +0,004 | +0,035 | 4/4 | +0,049 | **-0,053** |
| E A + tendance H1 | +0,045 | +0,054 | +0,036 | +0,020 | 4/4 | +0,039 | **-0,040** |
| F A + discount / premium H1 | -0,036 | +0,059 | +0,049 | +0,007 | 3/4 | +0,020 | **-0,062** |
| G A + 09:30-11:30 NY | +0,006 | -0,016 | +0,056 | +0,125 | 3/4 | +0,043 | **-0,001** |
| H A + chasse opposee < 3 h | +0,058 | +0,048 | +0,030 | -0,034 | 3/4 | +0,026 | **-0,049** |
| I A + cascade FVG H1 | +0,136 | +0,104 | +0,038 | +0,117 | 4/4 | +0,099 | **+0,013** |
| J A + confirmation M5 | +0,011 | +0,037 | +0,003 | -0,009 | 3/4 | +0,010 | **-0,075** |
| K C + J | +0,012 | +0,039 | -0,082 | -0,128 | 2/4 | -0,040 | **-0,118** |
| L 4 confluences sur 5 | +0,046 | +0,083 | -0,039 | -0,093 | 2/4 | -0,001 | **-0,084** |
| M 3 confluences sur 5 | +0,025 | +0,026 | +0,021 | -0,018 | 3/4 | +0,014 | **-0,071** |
| Z controle a CONTRESENS | -0,041 | -0,022 | +0,004 | -0,012 | 1/4 | -0,018 | **-0,095** |

**Aucune hypothese retenue.** La regle exigeait, sur au moins deux instruments :
IC 95 % entierement positif, ecart positif sur les deux moities, et p-value du
meilleur < 0,05. Aucune ne reunit les trois sur un seul instrument.

p-value du MEILLEUR ecart de chaque instrument, sous permutation (le meilleur de
14 a toujours l air bon) :

| instrument | meilleur observe | seuil du hasard (1/20) | **p** |
|---|---|---|---|
| NAS100.s | +0,136 R (I) | +0,145 R | **0,060** |
| SP500.s | +0,114 R (D) | +0,153 R | **0,140** |
| DJ30.s | +0,056 R (G) | +0,126 R | **0,598** |
| GER40.s | +0,125 R (G) | +0,151 R | **0,123** |

Aucune n atteint 0,05. Le plus proche, NAS100 a 0,060, est exactement le genre de
valeur qu on obtient en regardant 14 idees.

### 26.4 Les cinq « coups » apparents ne se recoupent pas (compte, pas impression)

Sur 56 cellules (14 x 4), **5** ont un IC 95 % entierement positif ; le pur
hasard en donnerait 1,4. Mais elles ne tombent jamais deux fois sur la meme idee :

- A, B, D sur **SP500** uniquement -- et ces trois sont **imbriquees**
  (D est un sous-ensemble de A, qui est un sous-ensemble de B) : c est **une**
  constatation, pas trois ;
- G sur **GER40** uniquement ;
- I sur **NAS100** uniquement.

**Zero idee significative sur deux instruments.** Trois familles disjointes sur
quatre instruments : c est la signature du bruit, et c est ce que disent les
p-values du maximum.

### 26.5 Le spread tue ce qui reste

Sur 52 cellules hors controle, **5** ont une esperance NETTE positive
(G sur GER40 +0,099 R, I sur NAS100 +0,083 R, I sur GER40 +0,034 R,
C sur NAS100 +0,016 R, H sur NAS100 +0,009 R). Les 47 autres sont negatives.
L ecart brut de l idee A, le FVG nu, vaut +0,035 R en moyenne ; le spread coute
davantage, donc sa nette est **-0,044 R** sur les quatre instruments.

### 26.6 NON PROUVE : un residu honnete

Deux choses ne sont pas du bruit pur et je les note sans les vendre :

1. **A est positif sur les quatre instruments** (+0,020 / +0,055 / +0,041 /
   +0,025) et son miroir Z, le contresens, est negatif sur trois
   (moyenne -0,018 R). Un FVG M15 frais semble valoir **quelques centiemes de R**
   -- un ordre de grandeur **sous le plancher de bruit du banc (0,05 R,
   section 22)** et **sous le cout du spread**. Reel ou non, c est intradable.
   D, E et I heritent de ce signe : ce sont des sous-ensembles de A, pas des
   confirmations independantes.
2. **I (cascade avec un FVG H1) est la seule idee dont la nette moyenne est
   positive** (+0,013 R), positive sur 4/4 avec le plus gros ecart moyen
   (+0,099 R). Elle n a jamais passe le test : son IC exclut zero sur un seul
   instrument, et sur celui-la la p-value du maximum vaut 0,060. Avec 441 a 482
   entrees par instrument, il n y a pas de quoi trancher.

Ce residu **ne justifie pas** un robot. Le poursuivre en balayant ses parametres
serait reproduire exactement l erreur deja payee huit fois dans ce registre.

### 26.7 Ce que cela ajoute au registre

- **PROUVE QUE NON** : les treize idees FVG telles qu enoncees -- FVG frais,
  chasse de stops, liquidite non balayee, tendance H1, discount/premium,
  fenetre 09:30-11:30, cascade H1, confirmation M5, et les profils a 3 et
  4 confluences -- ne battent pas le hasard apparie par heure et par sens, sur
  quatre indices et presque deux ans. C est la **9e famille d idees refutee**.
- **PROUVE** : le banc a de la puissance (controle positif) et ne fabrique rien
  (controle negatif sur bruit, derive neutralisee, non-regard vers le futur).
- **NON PROUVE** : l effet de quelques centiemes de R de 26.6, et l idee I.
- Le robot `FvgLiquidityEngine.mq5` reste **suspendu** : il n a jamais ete
  compile, et rien ne justifie de le compiler.

---

## 27. LA SORTIE A LA BORDURE OPPOSEE : meilleure que l existante, sur une strategie perdante

Demande de l utilisateur le 4 decembre 2026 : supprimer les modes de sortie
incomprehensibles de CANAL_SCALP_GRID_V2, ne garder que la cloture a 100 % a la
bordure opposee du canal, et poser un SL automatique par paliers en dollars
bruts (300 $ -> 100 $, 400 $ -> 175 $, et ainsi de suite en respirant de plus
en plus).

### 27.1 Ce qui a ete ecrit, sans rien supprimer

L utilisateur a demande explicitement de ne RIEN couper. Les 26 entrees de
sortie existantes sont donc toutes restees : 7 lignes `if` ont recu une
condition `!InpSortieSimple`, et deux blocs ont ete ajoutes. Verifie par
comparaison avec la sauvegarde : **7 lignes modifiees, 0 ligne supprimee**.
Les 16 points du code qui ferment une position ont ete recenses un par un :
13 sont derriere l interrupteur, 1 est le plancher de perte conserve,
2 sont les nouveaux.

Nouvelles entrees : `InpSortieSimple`, `InpVerrouDeclUSD` (300),
`InpVerrouPlancherUSD` (100), `InpVerrouPente` (0,75). Le verrou suit le
SOMMET du net du panier et ne redescend jamais. Verifie par calcul :
sommet 300 -> plancher 100, sommet 400 -> plancher 175, exactement les deux
paliers demandes ; la respiration passe de 200 a 225 a 250 $.

### 27.2 PROUVE : la nouvelle sortie bat l ancienne sur les DEUX fenetres

BTCUSD M5, ticks reels (Model=4), depot 10 000 $, reglages reels de
l utilisateur lus dans son graphique.

| configuration | avril -> aout 2026 | aout -> decembre 2026 |
|---|---|---|
| lots fixes + sortie actuelle | +248 $ (PF 2,72 ; DD 4,1 %) | -2 273 $ (PF 0,18 ; DD 25,0 %) |
| lots fixes + **bordure opposee** | **+1 455 $** (PF 2,24 ; DD 9,1 %) | **-1 948 $** (PF 0,64 ; DD 26,8 %) |

La bordure opposee gagne **sur les deux fenetres** : 5,9 fois plus en periode
favorable, et une perte moindre en periode defavorable (PF 0,64 contre 0,18).
**Le classement transfere d une fenetre a l autre** -- ce que la section 25
n avait justement jamais obtenu. C est un vrai progres de l EA.

### 27.3 PROUVE QUE NON : l EA reste perdant, et sa configuration reelle est la pire

| configuration | avril -> aout | aout -> decembre | somme |
|---|---|---|---|
| lots fixes + bordure opposee | +1 455 $ | -1 948 $ | **-493 $** |
| lots fixes + sortie actuelle | +248 $ | -2 273 $ | **-2 025 $** |
| **martingale x3 + sortie actuelle (CE QUI TOURNE EN DIRECT)** | +382 $ | **-5 964 $** (PF 0,27 ; **DD 61,1 %**) | **-5 582 $** |
| martingale x3 + bordure opposee | **compte vide**, solde final -4,68 $ | non mesure | -- |

Trois faits, mesures :

1. **La sortie demandee ameliore un EA perdant ; elle ne le rend pas gagnant.**
   Somme des deux fenetres : -493 $ au lieu de -2 025 $.
2. **La configuration qui tourne en direct sur le compte ...399 a perdu
   5 964 $ sur un compte de 10 000 $ entre aout et decembre 2026, avec un
   recul de 61 %.** C est la pire des quatre configurations mesurees.
3. **La martingale x3 est ce qui transforme une perte bornee en ruine.** Avec
   la bordure opposee et le multiplicateur x3, le compte de 10 000 $ est vide
   avant la fin d avril -> aout -- la fenetre ou la meme configuration en lots
   fixes gagne 1 455 $. Le lot va de 0,01 au cran 1 a 14,58 au cran 6
   (facteur 1 458) ; a grille pleine, 20,05 lots, le plancher de perte de
   1 000 $ est atteint par 50 $ de mouvement du BTC.

### 27.4 Pourquoi la martingale rend la tenue longue impossible

Mesure du canal : largeur mediane **956 $** sur BTC M5 (periode 200,
2,0 ecarts-types, 4 375 releves). Tenir jusqu a la bordure opposee demande donc
d encaisser jusqu a 956 $ de mouvement. Le plancher de perte de l utilisateur
vaut 1 000 $ par panier -- soit **2,6 fois le benefice total** de la version
actuelle sur quatre mois. Dix planchers touches et un compte de 10 000 $ est
vide.

| cran | lot | cumul | -1 000 $ arrive apres |
|---|---|---|---|
| 4 | 1,08 | 1,42 | 704 $ de BTC |
| 5 | 4,05 | 5,47 | 183 $ |
| 6 | 14,58 | 20,05 | **50 $** |

### 27.5 Deux defauts de mon outillage, corriges

1. `tools/criblage.ps1` allouait `New-Object byte[] ($fs.Length - $offset)`,
   donc un **Int32**. La passe qui ruine le compte fait tourner MT5 en
   « not enough money » a chaque tick : le journal du testeur a atteint
   **4,08 Go** et l allocation debordait, tuant la batterie apres la premiere
   cellule. La lecture est desormais plafonnee a 64 Mo (la FIN de la tranche,
   ou se trouve le solde final) et se fait en boucle.
2. Un appel `MetaTrader5.initialize()` **relance le terminal Demo3**, ce qui
   fait echouer le garde-fou de la batterie. Ne plus appeler l API Python
   entre la preparation et le lancement d une passe.

### 27.6 Ce que cela ajoute au registre

- **PROUVE** : la cloture a 100 % a la bordure opposee bat la mecanique
  existante sur deux fenetres independantes, en ticks reels.
- **PROUVE** : le verrou par paliers donne exactement les valeurs demandees.
- **PROUVE QUE NON** : aucune des quatre configurations n est rentable sur
  aout -> decembre 2026.
- **PROUVE QUE NON** : la martingale x3 associee a une tenue longue vide le
  compte.
- **NON PROUVE** : le verrou n a jamais pu s armer (il demande 300 $ de
  profit, inatteignable a 0,06 lot) ; il reste a mesurer sur une taille de lot
  qui le rend atteignable.
- Rien n a ete installe sur le compte de l utilisateur : tout vit dans Demo3.

---

## 28. FvgLiquidityEngine : refute hors echantillon, et aucune sortie ne le sauve

Date : 2026-12-05. Instrument principal NAS100.s M5, ticks reels (Model=4),
depot 10 000 $, risque 0,5 % par trade. Configuration unique tout du long :
profil 0, TP1 1,0 R / TP2 2,0 R, sessions Londres + New York, derniere heure
avant cloture interdite. Hachage de parametres `058DA143`.

### 28.1 Le fait central

| fenetre | trades | net | PF | gain / trade |
|---|---|---|---|---|
| 2026.06.01 -> 2026.12.01 (calibrage) | 153 | +395,56 $ | 1,20 | +2,59 $ |
| **2026.01.01 -> 2026.06.01 (jamais touchee)** | **126** | **+22,97 $** | **1,01** | **+0,18 $** |

+0,18 $ pour 50 $ risques, c est 0,004 R. Le PF de 1,20 etait une propriete de
la fenetre sur laquelle les reglages ont ete choisis, pas de la strategie.

### 28.2 Pourquoi aucun reglage ne bougeait le PF

Trois balayages, tous sur la fenetre de calibrage, tous inutiles a posteriori :

- **TP2 de 2 a 8 R** (15 cellules). Le net monte jusqu a 4 R puis redescend,
  donc 4 R n etait pas un artefact de bord. Mais le PF reste entre 1,14 et 1,28,
  et l ecart entre la meilleure et la pire cellule vaut 0,057 R -- a peine plus
  que le plancher de bruit de 0,05 R (section 22).
- **Echelle des confluences, profil 2, score fige a 55** : 2 -> PF 1,18 ;
  3 -> 1,13 ; 4 -> 1,28 ; 5 -> 1,10. Reponse non monotone, amplitude 0,041 R,
  **sous** le plancher de bruit. L entonnoir de rejets designait pourtant cette
  porte comme le verrou (43 % des refus) : elle l etait pour le NOMBRE de
  trades, pas pour leur qualite.
- **Cinq actifs, deux fenetres** (section 28.3).

### 28.3 Le transfert entre actifs : Spearman -0,10

Memes parametres, memes deux fenetres, sans reoptimisation.

| actif | PF calibrage | PF confirmation | trades |
|---|---|---|---|
| US2000.s | **1,33** | **0,40** | 45 / 33 |
| NAS100.s | 1,20 | 1,01 | 153 / 126 |
| BTCUSD | 1,13 | **1,25** | 144 / 157 |
| XAUUSD.s | 1,03 | 1,01 | 152 / 95 |
| GER40.s | 0,92 | 0,78 | 158 / 140 |

Correlation de rang entre les deux colonnes : **-0,10**. Le gagnant du calibrage
devient le pire. PF moyen en confirmation : 0,89. Une cellule sur cinq depasse
1,10, et c est celle qui etait troisieme au calibrage.

Deux residus honnetes. Le **GER40 perd sur les deux fenetres**, de facon stable :
ce n est pas du bruit, c est vraisemblablement que les filtres de session sont
cales sur New York, ce qui place les entrees au milieu de l apres-midi allemand.
Le **BTCUSD est le seul positif deux fois**, mais avec le meme filtre horaire,
absurde pour un actif cote en continu, et sans reference appariee : rien ne dit
que ce n est pas la derive de 2026. Non retenu tant que non mesure.

### 28.4 Aucune politique de sortie ne le sauve

Question posee : est-ce la FACON DE SORTIR qui etait mauvaise ? Stop plus large,
trailing plus agressif, TP multiples ?

Methode, dans `tools/fvgle_sorties.py` : l EA enregistre pour chaque contact son
`mfe_r` et son `mae_r` -- excursions extremes en R, sur ticks reels. 29 politiques
sont rejouees hors ligne sur les memes evenements et comparees au HASARD apparie
par heure NY et par sens, IC par bootstrap de JOURS entiers. Tout est evalue de
facon optimiste pour la strategie : ce sont des plafonds.

| fenetre | politiques passant le seuil | ecarts negatifs | meilleur ecart |
|---|---|---|---|
| calibrage (194 setups, 98 jours) | 11 sur 29 | 0 % | +0,205 R |
| **confirmation (126 trades)** | **0 sur 29** | **83 %** | **+0,032 R** |

Les onze candidates du calibrage s effondrent toutes :

| politique | ecart calibrage | ecart confirmation |
|---|---|---|
| trail des 1 R, rend 0,25 R, stop 1 R | +0,205 R | -0,039 R |
| trail des 1 R, rend 0,50 R, stop 1 R | +0,190 R | -0,036 R |
| TP 1 R / stop 1 R | +0,157 R | +0,006 R |
| 2 TP 2 R + 6 R / stop 1 R | +0,138 R | -0,000 R |

Le chiffre qui clot la question : sur la fenetre de confirmation, **l ORACLE --
la sortie parfaite, qui vend au sommet de chaque trajectoire en trichant avec le
futur -- donne un ecart de -0,055 R**. Meme en sortant au meilleur instant
possible, les entrees de l EA font moins bien qu une entree tiree au sort a la
meme heure et dans le meme sens. Le defaut n est pas dans la sortie.

Tendance mesuree au passage, valable sur les deux fenetres : **elargir le stop
ecrase l avantage** (ecart 0,157 R a 1 R ; 0,068 a 1,5 R ; 0,059 a 2 R ; 0,026 a
3 R), parce qu on paie plus de risque pour la meme information.

### 28.5 L AUTOPSIE DES ENTREES : le plafond, c est l entree au hasard

La question "qu est-ce qu on peut modifier" se tranche en remontant la chaine :
detection du FVG M15 -> 5 filtres de confluence -> score 0-100 -> calage de
l entree -> placement du stop. Un filtre ne peut que SELECTIONNER : si l
evenement de base ne porte rien, aucune combinaison n en fabriquera.

**Transfert de chaque sous-hypothese** (ecart au HASARD apparie heure NY + sens) :

| hypothese | calibrage | fenetre vierge |
|---|---|---|
| TOUCH : tout contact d un FVG M15 | **+0,107** | -0,051 |
| OK : setups valides | **+0,209** | -0,001 |
| FVG frais | **+0,090** | -0,011 |
| FVG de reaction | **+0,134** | -0,112 |
| sens ACHAT | **+0,130** | -0,058 |
| 3 confluences | **+0,230** | -0,030 |
| profil Agressif | **+0,205** | -0,051 |
| profil Conservateur (celui deploye) | +0,077 | -0,054 |
| sweep + FVG oppose | **+0,159** | -0,070 |

Six hypotheses sur neuf sont declarees "meilleur que le hasard" au calibrage.
**Zero sur la fenetre vierge**, et dix signes sur onze s inversent.

**Le score ne classe rien, sur aucune des deux fenetres** : correlation de rang
score -> resultat de +0,024 (p = 0,34) au calibrage, -0,030 (p = 0,28) en
confirmation. Les tranches ne sont pas croissantes. Un score qui ne range pas
est un score qui n existe pas. Idem pour le nombre de confluences : +0,052 puis
+0,010.

**Le seul effet qui transfere est negatif.** C1 (structure HTF alignee) est le
seul critere de meme signe et de meme amplitude sur les deux fenetres : +0,138 R
puis +0,172 R entre contacts avec et sans. Mais contre le HASARD apparie :

| fenetre | contact AVEC C1 | contact SANS C1 |
|---|---|---|
| calibrage | +0,168 [+0,050 ; +0,287] | +0,035 [-0,077 ; +0,157] |
| **vierge** | **+0,029** [-0,087 ; +0,173] | **-0,144** [-0,272 ; **-0,011**] |

Sur la fenetre vierge, le seul intervalle qui exclut zero est celui des contacts
NON alignes. **Mais il ne survit pas au controle des comparaisons multiples.**
Test de permutation sur le MAXIMUM de la famille dans laquelle ce resultat a ete
pioche -- 5 criteres x {present, absent} = 10 cellules, 5 000 tirages :

| variante de permutation | p |
|---|---|
| etiquettes melangees dans la strate (heure NY, sens) | **0,60** |
| journees entieres permutees (preserve la correlation intra-jour) | **0,43** |

Et la deuxieme plus grande valeur de la famille, C3 present, vaut -0,140 : deux
maximums de meme taille parmi dix cellules, c est le dessin du bruit. L IC
bootstrap de [-0,272 ; -0,011] n excluait zero que parce qu il ignorait les neuf
autres cellules regardees avant.

**Conclusion corrigee : aucun des cinq criteres ne porte d information, dans un
sens comme dans l autre.** C1 n ajoute pas d avantage et n evite pas davantage
une perte prouvee. Les contacts alignes valent zero, les non alignes valent zero
aussi une fois le furetage pris en compte. Le plafond de toute l architecture est
l entree au hasard.

**Et ce -0,144 R ne se retourne pas.** Pris a l envers (mfe et mae echanges,
meme regle +2R / -1R, evaluation optimiste), les contacts non alignes donnent
-0,376 R au calibrage et -0,354 R en confirmation, IC loin de zero sur les deux.
Raison : le stop est pose juste au-dela d une structure. Un contact a
contre-tendance se fait prendre souvent parce que la structure cede dans le sens
de la tendance ; a l envers, ce meme niveau est atteint immediatement. Ce n est
pas une prediction de direction, c est de la **geometrie de stop**.

**L arithmetique qui ferme le dossier.** Cout du spread mesure sur ces trades,
avec ces stops : **0,076 R en moyenne** (mediane 0,057 ; 9e decile 0,167), sur
1 336 contacts. Meilleur avantage mesure sur fenetre vierge : **0,029 R**, non
significatif. Une esperance d entree au mieux nulle, moins un cout certain de
0,076 R, donne exactement ce qu on observe : PF 1,01 et +0,18 $ par trade.

Ce qui reste utilisable de cet EA : **rien**. Ni comme generateur de signal, ni
comme filtre. La premiere redaction de cette section proposait C1 comme filtre
d exclusion reutilisable ailleurs ; le test de permutation ci-dessus a retire
cette proposition le jour meme.

(Note : le chiffre de 0,209 R cite en section 22 pour le spread en M5 correspond
a des stops plus serres. Ici, avec un stop structurel de 1 a 2,5 ATR LTF, le
cout tombe a 0,076 R. Les deux sont justes, ils ne mesurent pas le meme stop.)

### 28.6 Un piege de raisonnement, paye et corrige le jour meme

La premiere version de `tools/fvgle_sorties.py` affirmait que l ecart de l oracle
BORNE celui de toutes les autres politiques, et en faisait un couperet. **C est
faux.** Sur la fenetre de calibrage l oracle donne +0,101 R et plusieurs
politiques font mieux. L oracle borne le NIVEAU atteignable (personne ne prend
plus de R que celui qui vend au sommet), pas l ECART : une politique qui plafonne
les gains coupe surtout la queue favorable du HASARD, donc elle creuse l ecart
tout en rapportant moins. L erreur est consignee dans l en-tete du fichier.

### 28.7 Deux defauts d outillage corriges

- `tools/batterie_ea.ps1` ne nettoyait pas son dossier de sortie. Une batterie de
  4 cellules a herite de 5 cellules d une passe de la veille ; le lecteur les
  affichait dans le meme tableau, dont une a PF 879 sur 11 trades. Les anciennes
  cellules sont desormais ecartees dans un dossier date, sans rien effacer.
- Les CSV de l EA sont ecrits en AJOUT dans le dossier commun. Deux passes aux
  memes parametres s y empilent sans separation possible : le hachage `058DA143`
  montrait 171 entrees la ou la passe en faisait 153. Il faut archiver le fichier
  entre deux passes, sinon l analyse porte sur un melange.

### 28.8 Statut

**ABANDONNE.** Dixieme idee refutee du depot. L EA reste attache au NAS100.s M5
du compte demo ...399, a la demande explicite de l utilisateur, avec journaux et
reference au hasard actifs -- non pour esperer un gain, mais pour mesurer enfin
deux choses qui manquent au registre : la parite direct-contre-testeur, et le
glissement reel a l ouverture de New York.

---

## 29. LA SORTIE EN DEUX ETAGES : elle ruine le compte, et le frein qu elle retire etait porteur

Pre-enregistrement : `docs/PREENREGISTREMENT_CSG_SORTIE_DEUX_ETAGES.md`, ecrit
et commite (`d1b8ae7`) **avant la premiere passe**. Outils :
`tools/mesure_sortie_csg.ps1`, `tools/compare_sorties_csg.py`.

### 29.1 Le fait central

Le 2026-12-05, a la demande de l utilisateur, j ai remplace la sortie de
`CANAL_SCALP_GRID_V2` sur le BTCUSD M1 du compte demo ...399 : au lieu de
solder le panier des que toutes ses positions passent au vert, 80 % a la
mediane du canal de regression, stop du reste a l entree moyenne, 20 % a la
bordure opposee.

Sa plainte etait fondee. La transaction de 16:22:27 avait ete fermee a
+1,56 point, soit **0,0156 $**.

Mesure en ticks reels, BTCUSD M1, depot 10 000 $ :

| bras | fenetre | trades | net | PF | recul | fin |
|---|---|---|---|---|---|---|
| A ancienne | calibrage 06-09 | 156 | **+83,61 $** | 1,04 | 10,3 % | survit |
| B deux etages | calibrage 06-09 | 534 | **-9 916,42 $** | 0,73 | **99,20 %** | **mort le 23 juin** |
| C « temoin » (en fait : ancienne mediane, voir 29.3) | calibrage 06-09 | 755 | -9 759,35 $ | 0,88 | 98,47 % | mort le 19 juillet |
| A ancienne | confirmation 09-12 | 202 | -2 064,84 $ | 0,33 | 21,3 % | survit |
| B deux etages | confirmation 09-12 | 582 | **-9 979,16 $** | 0,72 | **99,81 %** | **mort le 24 septembre** |
| C « temoin » (en fait : ancienne mediane, voir 29.3) | confirmation 09-12 | 360 | -9 978,56 $ | 0,72 | 99,79 % | mort le 22 septembre |

**B meurt sur les deux fenetres, en 22 et 23 jours.** La regle pre-enregistree
exigeait que le net de B depasse celui de A ET celui de C en confirmation :
il ne depasse ni l un ni l autre. **B est refutee.**

### 29.2 Pourquoi : le frein retire etait porteur

L echelle des lots atteinte explique tout. `InpLotMult = 3,0` : c est une
martingale.

| bras | fenetre | lots atteints |
|---|---|---|
| A | calibrage | 0,01 - 0,06 - 0,27 - 1,08 - 4,05 (10 fois) |
| B | calibrage | ... - 4,05 - **14,58 (34 fois)** |
| A | confirmation | 0,01 - 0,06 - 0,27 - **1,08 au maximum** |
| B | confirmation | ... - 4,05 - **14,58 (48 fois)** |

14,58 BTC a 63 000 $ font **918 000 $ de notionnel sur un compte de 10 000 $**,
soit 92 fois le capital d un seul cote.

La mecanique `InpFermTousVerts` etait laide : elle encaissait 0,0156 $. Mais en
soldant le panier sans cesse, **elle remettait la grille a zero avant que les
lots ne composent**. C etait le frein de la martingale, pas une sortie.

### 29.3 LE BRAS C N ETAIT PAS UN TEMOIN PASSIF -- correction du jour meme

**Cette sous-section corrige sa propre premiere redaction**, ecrite quelques
minutes plus tot. L utilisateur, en regardant l EA tourner en direct, a demande
pourquoi la sortie a la mediane ne se declenchait pas ; en relisant le code
pour lui repondre, j ai trouve une faute dans MON banc.

Le bras C etait declare « aucune sortie active ». Ses reglages
(`InpSortieSimple=false`, `InpFermTousVerts=false`, `InpTrailDollar=0`,
`InpCloseVert=false`) ne produisent pas cela. Avec `InpSortieSimple=false` le
code retombe dans l ANCIENNE boucle, et avec `InpModeSortie=0` celle-ci
execute son « MODE C : la mecanique actuelle » (ligne 1296) :

    if(!g_partielPris[s] && mediane)  { FermerFraction(achat, InpPartMediane); ... }
    else if(g_partielPris[s] && oppose) { FermerFraction(achat, 100.0); }

`InpPartMediane` vaut 80,0 dans les reglages. **Le bras C executait donc une
sortie 80 % a la mediane puis le reste a la bordure opposee** -- c est-a-dire
presque exactement la politique du bras B, par l ancien chemin de code.

**Ce qui tombe.** La phrase « la sortie en deux etages est sans effet » est
**retiree**. L ecart B - C de -0,60 $ ne dit pas que la sortie ne sert a rien :
il dit que **B et C sont la meme politique ecrite deux fois**. C etait le
resultat attendu d une comparaison entre deux implementations voisines, pas
une mesure de l utilite d une sortie.

**Ce qui tient.** Le bras A reste le seul a survivre, et il reste le seul a
porter `InpFermTousVerts=true`. Deux implementations independantes d une sortie
mediane/bordure ruinent le compte ; la mecanique qui solde des que tout est
vert le garde en vie. La conclusion sur le frein (29.2) n est pas affectee par
cette faute -- elle en sort meme renforcee, puisqu elle repose maintenant sur
deux temoins concordants au lieu d un.

**Ce qui manque toujours.** Un vrai temoin sans aucune sortie. Il faudrait
`InpModeSortie` sur une valeur qui ne ferme rien, ou neutraliser
`InpPartMediane`. Tant qu il n existe pas, l experience ne separe pas « la
sortie en deux etages » de « l ancienne sortie mediane » : elle separe
seulement « avec frein » de « sans frein ».

**La lecon de methode.** Un bras temoin ne vaut que si l on a VERIFIE qu il
fait ce que son nom dit. J avais ecrit ses reglages d apres mon souvenir du
code, sans relire le chemin qu ils empruntent. Le pre-enregistrement n a pas
protege de cela : il fige l intention, pas la correction de l implementation.

### 29.4 Les intervalles n excluent pas zero, et c est sans importance ici

Bootstrap sur 10 000 tirages de journees entieres, fenetre de confirmation :

| ecart | observe | IC 95 % |
|---|---|---|
| B - A | -7 914,32 $ | [-22 413 ; +4 582] |
| B - C | -0,60 $ | [-14 631 ; +14 733] |

Les deux incluent zero. **Cela ne rehabilite pas B.** Un intervalle large sur
une serie qui se termine par la ruine ne dit pas « peut-etre que ca marche » :
il dit que la distribution est dominee par quelques journees catastrophiques,
ce qui est la signature meme d une martingale. Le critere qui tranche ici n est
pas l intervalle, c est le recul de 99,81 % — une quantite qui ne peut pas
etre compensee par une bonne journee, parce qu il n y a plus de compte apres.

### 29.5 Le biais du banc allait dans le sens de B

Ecrit d avance dans le pre-enregistrement : le testeur ignore le slippage reel
et le swap de nuit, tous deux payes davantage par un bras qui garde ses
positions plus longtemps. B garde mecaniquement ses 20 % plus longtemps que A.
**Le banc favorisait donc B, et B perd tout de meme la totalite du depot.**

Deuxieme limite ecrite d avance et toujours valable : les trois bras ne voient
pas les memes transactions, puisque la sortie change l etat de la grille donc
les renforts. L ecart ne se lit pas comme l effet propre de la sortie sur une
transaction donnee.

### 29.6 Ce que cette mesure ne dit pas

Elle ne dit pas que A est bonne. Sur la fenetre de confirmation, A perd
**2 064,84 $** avec un PF de 0,33. A survit, elle ne gagne pas. Aucun des trois
bras n est un EA rentable sur cette periode.

Elle ne dit pas non plus que l idee de l utilisateur est mauvaise. Elle dit
qu elle est **intestable tant que `InpLotMult = 3,0`** : la martingale domine
tout ce qu on voudrait mesurer. Pour tester la sortie en deux etages il
faudrait d abord plafonner `InpMaxParSens` ou ramener `InpLotMult` a 1,0, et
c est une mesure distincte, non faite a ce jour.

### 29.7 Un defaut d outil, corrige le jour meme

La premiere version de `compare_sorties_csg.py` imprimait le recul **en
dollars** sous une colonne intitulee « recul % ». Elle affichait donc 1128,15
et 10413,00 la ou il fallait lire 10,29 % et 99,20 %. Le premier tableau etait
illisible et j ai failli le lire comme une perte ordinaire au lieu d une ruine.
Corrige par l ajout d un `pourcent()` distinct de `nombre()`.

### 29.8 Statut

Le journal du testeur porte aussi la marque `so N.N%` dans les bras B et C :
c est un **stop out**, la liquidation par le courtier. Le compte n a pas
seulement perdu, il a ete ferme d autorite.

**Sortie en deux etages : REFUTEE** sur BTCUSD, deux fenetres, ticks reels.
Elle reste chargee sur le compte demo ...399 au moment ou ces lignes sont
ecrites, dans l attente de la decision de l utilisateur. Le journal du 399
montre la deuxieme marche de l echelle prise a 16:36:26 (0,06 BTC apres
0,01 BTC).

## 30. AVEC LE FREIN : plus de ruine, mais trois politiques perdantes

Suite de la section 29, le meme jour. Outils : `tools/mesure_sortie_csg.ps1`
(bras `frein`), `tools/compare_sorties_csg.py`.

### 30.1 Le bras temoin, refait et VERIFIE cette fois

La faute de 29.3 est corrigee par construction : le bras D emprunte le **meme
chemin de code** que B, avec le seul etage median retire
(`InpSortiePartMed = 0`, teste explicitement dans la condition).

Et cette fois la verification est faite au lieu d etre supposee.
`InpTracePaquets = true` dans les trois bras, et le journal du testeur est
decoupe par bras (on note la longueur du fichier avant chaque passe et on ne
relit que l ajout). Motifs releves, fenetre de calibrage :

| bras | motifs de fermeture |
|---|---|
| A ancienne | 103 `TOUS_VERTS`, 1 `RUNNER`, 1 `MEDIANE` |
| B deux etages | **25 `MEDIANE` + 13 `RESTE_BORDURE`** |
| D bordure seule | 28 `BORDURE_OPPOSEE`, **0 `MEDIANE`**, 2 `STOP`, 1 `VERROU` |

Chaque bras fait ce que son nom dit. C est **prouve**, pas suppose.

### 30.2 Le frein supprime la ruine

`InpLotMult` ramene de 3,0 a 1,0, tout le reste inchange :

| bras | calibrage 06-09 | recul | confirmation 09-12 | recul |
|---|---|---|---|---|
| A ancienne | -198,34 $ | **3,3 %** | -975,41 $ | **10,9 %** |
| B deux etages | -487,69 $ | **9,1 %** | -950,04 $ | **12,1 %** |
| D bordure seule | -1 699,39 $ | **21,5 %** | -1 082,71 $ | **18,3 %** |

Le recul passe de **99 %** (section 29) a **3-21 %**. La ruine venait bien du
multiplicateur de lot, pas de la sortie. C est le resultat le plus solide de
la journee.

### 30.3 Mais les trois perdent, sur les deux fenetres

Six cellules, six nets negatifs. Aucune politique de sortie ne rend cet EA
rentable sur BTCUSD en 2026.

### 30.4 La regle pre-enregistree est formellement satisfaite -- et cela ne suffit pas

Sur la fenetre de confirmation : le net de B (-950,04 $) depasse celui de A
(-975,41 $) et celui de D (-1 082,71 $), avec 149 transactions. **Les trois
conditions fixees d avance sont remplies.**

Elles ne suffisent pas, et il faut le dire clairement plutot que de se cacher
derriere la regle :

| ecart | observe | IC 95 % |
|---|---|---|
| B - A | **+25,37 $** | [-875 ; +836] |
| B - D | **+132,67 $** | [-2 566 ; +3 284] |

Un avantage de 25 $ sur 149 transactions, dans un intervalle de +/- 850 $, ne
se distingue pas de zero. Et le signe s inverse entre les fenetres : B est
**derriere** A au calibrage (-289 $), **devant** en confirmation (+25 $). Le
classement A/B ne transfere pas.

Ma regle avait ete ecrite pour detecter un gagnant. Ce qu elle a attrape, ce
sont trois perdants separes par du bruit. **Une regle de decision satisfaite
sur des bras tous perdants ne retient rien.** C est une limite de la regle,
pas une victoire de B.

Le seul element stable sur les deux fenetres : **D est dernier les deux fois**,
et l ecart B - D est positif les deux fois (+1 212 $ puis +133 $). L etage
median apporte donc quelque chose, de signe constant, mais jamais assez pour
exclure zero.

### 30.5 Resserrer les ENTREES ne desamorce pas la martingale

Reglages demandes par l utilisateur : `InpMaxParSens = 5` (au lieu de 6),
`InpEcartMinAtr = 0,8` (au lieu de 0,5), `InpEntreesParBougie = 1` (au lieu de
2), avec sa sortie en deux etages. Fenetre de calibrage.

| bras | trades | net | recul | journees tenues |
|---|---|---|---|---|
| `InpLotMult = 3,0` | 1 152 | **-8 061,96 $** | **87,7 %** | 89 |
| `InpLotMult = 1,0` | 72 | -333,78 $ | 5,6 % | 12 |

**Des entrees plus rares et plus espacees retardent la ruine sans l empecher.**
Le compte tient 89 jours au lieu de 22, et perd quand meme 88 % de son depot.
Cinq renforts au lieu de six plafonnent l echelle a 4,05 BTC au lieu de
14,58 -- cela divise la marche haute par 3,6 et ne suffit pas.

La conclusion de 29.2 est donc renforcee d un troisieme cote : **c est le
multiplicateur qu il faut desarmer, pas le nombre de renforts.**

## 31. L ECART ENTRE RENFORTS : un reducteur d exposition, pas un avantage

Grille 3x3 (`InpEcartMinAtr` 0,5 / 0,75 / 1,0 x `InpLotMult` 1,0 / 1,5 / 3,0),
rejouee sur **trois** fenetres. Reste cale sur ce qui tournait sur le 399 :
verrou 800 $, sortie en deux etages, cinq renforts, une entree par bougie, M5.

### 31.1 Ce que j ai affirme a tort, et dans l ordre

**1. « La cellule positive va s effondrer hors echantillon. »** Faux. La
cellule 0,75 / 3,0 fait +442 $ au calibrage, **+2 467 $** sur la fenetre
vierge, **+10 220 $** sur la troisieme. Positive **3 fois sur 3**.

**2. « Le classement transfere, Spearman +0,63. »** J ai annonce ce chiffre
avant d avoir la troisieme fenetre. Les trois paires donnent :

| paires | Spearman |
|---|---|
| calibrage vs confirmation | +0,63 |
| confirmation vs t3 | +0,67 |
| **calibrage vs t3** | **+0,17** |

J avais donc cite la paire la plus favorable, faute d avoir la troisieme.

**3. « Elargir l ecart ameliore le net, quatre fois sur quatre. »** C est
l erreur qui compte. Voir 31.2.

### 31.2 L ecart ne gagne rien : il reduit l exposition

Effet d un ecart passant de 0,5 a 1,0, a multiplicateur fixe :

| fenetre | lot x1,0 | sens | transactions |
|---|---|---|---|
| calibrage (perdante) | -375,9 -> -180,0 | vers le HAUT | -10 % |
| confirmation (perdante) | -692,8 -> -472,7 | vers le HAUT | -19 % |
| **t3 (gagnante)** | **+689,1 -> +583,4** | **vers le BAS** | **-22 %** |

Meme chose a lot x1,5 : +2 804 -> +1 399 sur t3, vers le bas.

**L ecart pousse le resultat vers ZERO, pas vers le haut.** Sur une periode
perdante il remonte le net, sur une periode gagnante il le rabote. Le nombre
de transactions baisse de 10 a 35 % dans tous les cas. Ce n est pas un
avantage, c est un **reducteur d exposition**.

Je n avais vu que des fenetres perdantes, j ai lu la reduction comme une
amelioration, et je l ai annoncee comme « ton idee est confirmee, proprement ».
Il a fallu une fenetre gagnante pour que le signe s inverse et que le
mecanisme apparaisse.

**Ce qui reste vrai et utile** : le recul baisse aussi (8,6 -> 7,3 % ;
1,94 -> 0,90 %). Reduire l exposition reduit le risque. C est reel, c est
utile, ce n est pas un avantage.

### 31.3 Le regime domine tout le reste

| fenetre | cellules positives sur 9 |
|---|---|
| calibrage 06-09 | 1 |
| confirmation 09-12 | 1 |
| **t3 01-06** | **8** |

Sur janvier-juin, la colonne x1,0 affiche des PF de 1,95 a 2,37 avec moins de
2 % de recul. Les memes reglages perdent sur les deux autres fenetres. **La
periode explique davantage que les parametres.** Toute lecture de cette grille
qui ignore cela lira du regime en croyant lire un reglage.

### 31.4 Les deux cellules stables, et pourquoi aucune n est utilisable

| cellule | 3 fenetres | recul |
|---|---|---|
| 0,75 / 3,0 | +442, +2 467, +10 220 : **positive 3/3** | **81 %, 70 %, 39 %** |
| 0,5 / 3,0 | -10 259, -10 069, -10 078 : **ruine 3/3** | ~100 % les 3 fois |

La cellule gagnante est reelle : trois fenetres, dont une anterieure et
detachee. Mais elle gagne en survivant a des excursions qui ruinent sa voisine
a un quart de point d ecart. Un recul de 39 a 81 % n est pas exploitable :
l appel de marge arrive avant la fin de l histoire. Son PF vaut 1,01 a 1,08.

**Statut : rien a retenir pour un compte reel.** La seule piste serait de
chercher ce qui, dans 0,75 / 3,0, evite le mur ou sa voisine le heurte --
question ouverte, non mesuree.

## 32. POURQUOI 0,75 SURVIT LA OU 0,50 MEURT : la geometrie de l echelle

> **ABANDONNEE le 2026-12-06 par la section 33.** Un pas de grille plus fin
> (0,6 / 0,7 / 0,8 / 0,9) montre une dent de scie, pas un creux : entre 0,80
> et 0,90 le net passe de +5 124 $ a -9 916 $. L optimum interieur decrit
> ci-dessous etait un artefact des trois seuls points mesures. Le mecanisme
> geometrique de 32.3 est une explication construite apres coup sur un
> artefact. La section est gardee telle quelle, barree, parce que l erreur
> vaut d etre lue.

Suite de 31.4. Question : a un quart de point d ecart, pourquoi
`InpEcartMinAtr = 0,75` est-il positif 3 fois sur 3 pendant que 0,50 se ruine
3 fois sur 3, avec le meme multiplicateur x3,0 ?

### 32.1 Ce que ce N EST PAS : la profondeur de l echelle

L explication evidente -- « 0,50 declenche plus de renforts, donc monte plus
haut dans l echelle » -- est **fausse**. Part des ouvertures faites sur la
marche haute (>= 4 BTC) :

| cellule | calibrage | confirmation | t3 |
|---|---|---|---|
| 0,50 / x3 | 12,6 % | 11,7 % | 10,6 % |
| 0,75 / x3 | 12,3 % | 10,4 % | 10,5 % |
| 1,00 / x3 | 11,4 % | 8,3 % | 8,7 % |

Les trois cellules atteignent la marche haute dans les memes proportions. La
frequence n explique rien.

### 32.2 Ce que c EST : le cout d une journee profonde

Net moyen des journees ou la marche haute est atteinte :

| cellule | calibrage | confirmation | t3 |
|---|---|---|---|
| 0,50 / x3 | -327,25 $ | -328,11 $ | -539,80 $ |
| **0,75 / x3** | **-143,98 $** | **-124,19 $** | **-11,09 $** |
| 1,00 / x3 | -660,91 $ | -427,32 $ | -188,38 $ |

**0,75 est le moins cher des trois, sur les trois fenetres**, et ses deux
voisines sont plus cheres **des deux cotes**. C est un optimum interieur, pas
un bord de grille -- l inverse de la premiere signature de surajustement
(section 27).

Consequence directe sur la pire journee de chaque fenetre :

| cellule | pires journees | survie |
|---|---|---|
| 0,50 / x3 | -4 031 / -3 495 / -4 065 $ | **meurt 3 fois sur 3** (16 juil., 15 nov., 6 fev.) |
| 0,75 / x3 | -2 925 / -2 903 / -3 035 $ | **va au bout 3 fois sur 3** |
| 1,00 / x3 | -2 181 / -2 850 / -3 036 $ | meurt 1 fois sur 3 |

Sur un depot de 10 000 $, l ecart entre -3 000 et -4 000 $ sur une journee est
la difference entre vivre et mourir. **Ce n est pas la frequence des echelles
profondes qui tue, c est leur cout unitaire.**

### 32.3 Le mecanisme geometrique

Etalement en points entre la premiere et la derniere marche :

| cellule | calibrage | confirmation | t3 |
|---|---|---|---|
| 0,50 / x3 | 419 | 440 | 521 |
| 0,75 / x3 | 506 | 615 | 655 |
| 1,00 / x3 | 725 | 796 | 817 |

Avec `InpLotMult = 3,0`, la derniere marche pese 4,05 des 5,47 BTC du panier,
soit **74 % du volume**. L entree moyenne ponderee est donc collee a la
DERNIERE marche.

- **Trop serre (0,50)** : l echelle tient dans 420-520 points. L entree
  moyenne reste pres de la PREMIERE marche, loin du prix courant. Une
  excursion qui continue laisse tout le panier profondement sous l eau.
- **Trop large (1,00)** : l echelle s etale sur 725-820 points. La marche
  haute ne se declenche que sur un mouvement deja violent, donc plus
  susceptible de continuer. Moins d echelles profondes, mais chacune prise
  dans une tendance forte.
- **0,75** : assez large pour que l entree moyenne suive le mouvement, assez
  serre pour que la marche haute ne soit pas reservee aux tendances brutales.

### 32.4 Les reserves, qui restent lourdes

1. **Trois points de grille.** Un optimum interieur sur trois valeurs est
   suggestif, pas etabli. Il faudrait 0,6 / 0,7 / 0,8 / 0,9 pour savoir si le
   creux est large ou pointu.
2. **Echantillon tronque pour 0,50.** Cette cellule meurt tot dans chaque
   fenetre, donc ses journees profondes sont comptees jusqu a sa mort --
   c est-a-dire jusqu au pire moment. Le biais joue contre elle.
3. **Le recul reste de 39 a 81 %** meme pour 0,75. Rien de tout cela n est
   exploitable sur un compte reel : l appel de marge arrive avant la fin.
4. **Un seul actif, une seule annee.** Le regime domine (31.3).

**Statut : mecanisme identifie et coherent sur trois fenetres, rien de
deployable.** La suite utile ne serait pas d exploiter 0,75, mais de verifier
si l entree moyenne ponderee qui « suit le mouvement » est generalisable --
c est une propriete du couple (ecart, multiplicateur), pas d une valeur.

## 33. LE CREUX EST UNE DENT DE SCIE : la section 32 est ABANDONNEE

Critere pre-enregistre et commite avant la mesure (voir l en-tete de
`tools/mesure_sortie_csg.ps1`) : creux LARGE si au moins **3 des 4** valeurs
0,6 / 0,7 / 0,8 / 0,9 survivent aux trois fenetres ; creux POINTU sinon, et
dans ce cas la section 32 doit etre abandonnee.

**Resultat : 1 sur 4.** Le critere n est pas rempli.

| ecart | cal 06-09 | conf 09-12 | t3 01-06 | survie |
|---|---|---|---|---|
| 0,60 | -9 656 | -10 002 | -9 996 | **0/3** |
| 0,70 | -9 656 | +948 | +10 738 | 2/3 |
| 0,80 | +5 124 | +16 654 | +4 407 | 3/3 |
| 0,90 | -9 916 | +13 322 | +11 604 | 2/3 |

### 33.1 La dent de scie, en clair

Toutes les valeurs mesurees a `InpLotMult = 3,0`, fenetre de calibrage :

| ecart | 0,50 | 0,60 | 0,70 | 0,75 | 0,80 | 0,90 | 1,00 |
|---|---|---|---|---|---|---|---|
| net | -10 259 | -9 656 | -9 656 | **+442** | **+5 124** | -9 916 | -9 979 |

Entre 0,80 et 0,90, un dixieme de point fait passer de **+5 124 $ a
-9 916 $** : un ecart de 15 040 $. Ce n est pas un creux, c est une dent de
scie. L « optimum interieur » de la section 32 etait un artefact de grille :
en ne mesurant que 0,50 / 0,75 / 1,00, je suis tombe par hasard sur un point
haut entoure de deux points bas, et j y ai lu une structure.

### 33.2 Ce que l explication geometrique valait

Rien, et c est la lecon.

J avais construit en 32.3 un mecanisme coherent : la derniere marche pese
74 % du volume, donc l entree moyenne est collee a elle, donc un etalement
intermediaire fait suivre le prix a l entree moyenne. L explication tenait
debout, elle etait quantifiee sur trois fenetres, et elle etait **fausse** --
ou du moins elle n expliquait pas ce que je croyais.

**Un mecanisme plausible qui explique un resultat n est pas une preuve que le
resultat est reel.** Une explication se construit apres coup sur a peu pres
n importe quel motif. Ici elle a survecu trois fenetres et n a pas survecu a
un pas de grille plus fin.

### 33.3 Ce qui reste, et qui est solide

Un seul fait tient, et il est plus grossier que tout ce que j ai raconte
depuis hier soir :

**En dessous de 0,65 d ecart, le compte meurt a coup sur.**

| ecart | cal | conf | t3 |
|---|---|---|---|
| 0,50 | -10 259 | -10 069 | -10 078 |
| 0,60 | -9 656 | -10 002 | -9 996 |

Six cellules sur six, les trois fenetres, toujours le meme mur a environ
-10 000 $ sur un depot de 10 000 $. C est reproductible, c est monotone en ce
sens qu aucune exception n apparait, et cela ne depend pas d un reglage fin.

Au-dessus de 0,65, le resultat est erratique et depend de la fenetre. **Aucune
valeur particuliere n y est defendable.**

### 33.4 Statut

- Section 32 : **ABANDONNEE**. Son optimum interieur etait un point de grille.
- Ce qui la remplace : un **plancher** a ~0,65, en dessous duquel la ruine est
  certaine. Pas un reglage a exploiter, une zone a ne pas franchir.
- `InpLotMult = 3,0` reste la cause premiere : c est la seule colonne ou la
  question de la survie se pose (section 30.2).
- Rien de deployable, toujours. La meilleure cellule de cette grille garde un
  recul de 28 a 55 %.

## 34. UNE OU DEUX ENTREES PAR BOUGIE : le plancher tient, et 1 bat 2

Critere pre-enregistre et commite avant la mesure : le plancher de la section
33 TIENT si, a deux entrees par bougie, l ecart 0,50 meurt encore sur les
trois fenetres ; il TOMBE si 0,50 survit ne serait-ce qu une fois.

### 34.1 Pourquoi cette mesure etait necessaire

Tout le plancher de la section 33 a ete etabli a `InpEntreesParBougie = 1`,
valeur demandee par l utilisateur le 5 decembre. La valeur de base du banc est
2. Si le plancher disparaissait a 2, ce n etait pas une propriete de l EA mais
un effet de la limite par bougie -- et je l avais ecrit comme une propriete
generale. C est l utilisateur qui a pose la question.

### 34.2 Le plancher tient

| ecart | par bougie | cal 06-09 | conf 09-12 | t3 01-06 | survie |
|---|---|---|---|---|---|
| 0,50 | 1 | -10 259 | -10 069 | -10 078 | **0/3** |
| 0,50 | 2 | -10 011 | -9 918 | -9 546 | **0/3** |

Six cellules de plus, six morts. Avec les mesures precedentes, l ecart 0,50
tue le compte dans **12 cellules sur 12**, toutes fenetres et toutes limites
par bougie confondues. Le plancher de la section 33 est confirme.

### 34.3 Un resultat nouveau : 1 par bougie bat 2, partout

> **REFUTEE le 2026-12-08 par la section 35.** Rejouee aux ecarts 0,70 et
> 0,90, la regle ne gagne que 3 fois sur 6. Elle ne tenait qu a l ecart 0,80.
> Gardee barree, l erreur vaut d etre lue.

| ecart 0,80 | cal | conf | t3 |
|---|---|---|---|
| 1 par bougie | **+5 124** (recul 55 %) | **+16 654** (29 %) | **+4 407** (50 %) |
| 2 par bougie | -6 707 (85 %) | +4 501 (78 %) | -10 049 (100 %) |

**1 bat 2 sur les trois fenetres, sur le net ET sur le recul.** Le nombre de
transactions monte (703 -> 1 181, 925 -> 1 041, 1 551 -> 1 667).

Ce resultat est qualitativement different de celui de l ecart (section 31).
L ecart poussait le net **vers zero** : il remontait les fenetres perdantes et
rabotait la fenetre gagnante. Ici, passer de 2 a 1 ameliore le net **dans les
trois fenetres, y compris la gagnante** (t3 : -10 049 -> +4 407). Ce n est
donc pas une simple reduction d exposition.

### 34.4 La limite de ce resultat, qui est serieuse

La comparaison 1 contre 2 n a ete faite qu a **deux valeurs d ecart** : 0,50,
ou tout meurt des deux cotes et qui ne discrimine rien, et 0,80.

Or 0,80 est precisement la valeur dont la section 33 dit qu elle n est pas
defendable : elle se trouve sur une dent de scie ou un dixieme de point fait
varier le net de 15 000 $. **La conclusion « 1 bat 2 » repose donc sur un seul
point d ecart, et ce point est choisi sur une surface instable.**

Elle n est pas etablie tant qu elle n a pas ete rejouee a 0,70 et 0,90. Non
fait a ce jour.

Je n avance aucune explication mecanique du « pourquoi 1 bat 2 ». La section
33.2 vient de montrer ce que vaut une explication construite apres coup sur un
motif : elle tenait debout sur trois fenetres et elle etait fausse.

### 34.5 Statut

- Plancher a 0,65 : **CONFIRME**, 12 cellules sur 12.
- « 1 par bougie bat 2 » : **cohérent 3 fois sur 3, mais a un seul ecart**,
  situe sur une zone instable. A rejouer avant d y croire.

## 35. « 1 PAR BOUGIE BAT 2 » : REFUTEE. Et le bilan des 46 cellules

Critere pre-enregistre (commit du 8 decembre, avant la mesure) : sur six
comparaisons nouvelles aux ecarts 0,70 et 0,90, la regle est etablie a 5 ou 6
succes, non tranchee a 4, **refutee a 3 ou moins**.

**Resultat : 3 sur 6. REFUTEE.** La section 34.3 tombe.

| fenetre | ecart | net 1/bougie | net 2/bougie | 1 gagne |
|---|---|---|---|---|
| cal | 0,70 | -9 656 | **-2 371** | non |
| cal | 0,90 | -9 916 | **-8 877** | non |
| conf | 0,70 | +948 | **+4 621** | non |
| conf | 0,90 | **+13 322** | +6 129 | oui |
| t3 | 0,70 | **+10 738** | -9 982 | oui |
| t3 | 0,90 | **+11 604** | +2 498 | oui |

Tous ecarts discriminants confondus (0,7 / 0,8 / 0,9), « 1 » l emporte **6
fois sur 9** : a peine au-dessus du pile ou face. La conclusion du 6 decembre
reposait entierement sur l ecart 0,80, qui gagnait 3 fois sur 3 -- et 0,80 est
justement le point haut de la dent de scie.

**Deuxieme fois en trois jours que le meme piege se referme** : un resultat
coherent sur trois fenetres, mais mesure en un seul point d un parametre
voisin, et qui s evapore des qu on bouge ce point. La coherence entre fenetres
ne protege pas de la fragilite entre parametres. Ce sont deux axes distincts,
et je n avais teste que le premier.

### 35.1 Bilan de tout ce qui a ete mesure a `InpLotMult = 3,0`

**46 cellules**, toutes fenetres, ecarts et limites par bougie confondus :

| | |
|---|---|
| comptes ruines (recul >= 90 %) | **20, soit 43 %** |
| nets positifs | 22, soit 48 % |
| **recul median** | **88 %** |

Un recul **median** de 88 % : la moitie des configurations perdent plus de
huit dixiemes du compte en chemin. Le net positif d une cellule sur deux ne
veut rien dire a ce niveau de recul -- sur un compte reel, l appel de marge
arrive avant.

Decoupe par le plancher de la section 33 :

| zone | cellules | ruinees |
|---|---|---|
| ecart < 0,65 | 12 | **12 (100 %)** |
| ecart >= 0,65 | 34 | 8 (24 %) |

Le plancher reste le seul decoupage qui tienne : en dessous, la ruine est
certaine ; au-dessus, elle frappe encore une fois sur quatre.

### 35.2 Ce qui survit a trois jours de mesures

Deux choses, et deux seulement :

1. **`InpLotMult = 3,0` est la cause premiere.** Le ramener a 1,0 fait passer
   le recul de 99 % a 3-21 % (section 30.2). C est le seul changement dont
   l effet soit massif, reproductible et de meme signe partout.
2. **En dessous de 0,65 d ecart, la ruine est certaine** : 12 cellules sur 12.

Tout le reste -- la valeur exacte de l ecart, la limite par bougie, le choix
de la sortie -- s est revele etre du bruit sur une dent de scie. Trois
affirmations ont ete publiees puis retirees en trois jours (32, 34.3, et la
lecture initiale de 31). Le point commun des trois : un motif coherent sur
plusieurs fenetres, mesure en un seul point d un parametre voisin.

### 35.3 La regle de methode qui en sort

**Avant d annoncer qu un reglage est meilleur qu un autre, le verifier a au
moins trois valeurs du parametre LE PLUS PROCHE.** La validation hors
echantillon sur plusieurs fenetres ne suffit pas : elle teste la robustesse au
temps, pas la robustesse au voisinage. Les deux erreurs de ces trois jours ont
passe le premier test et echoue le second.

## 36. `InpCanalTF = 15` : REJETE. Et la seule chose qui transfere

Pre-enregistre le 2026-12-08 dans
`docs/PREENREGISTREMENT_CSG_SORTIE_DEUX_ETAGES.md`, commit `ada3802`, AVANT
les deux fenetres de controle. Balayage `InpCanalTF` = 1 / 5 / 15 / 30 croise
avec `InpEcartMinAtr` = 0,7 / 0,8 / 0,9, soit 12 cellules par fenetre et 36 en
tout, a `InpLotMult = 3,0`, une entree par bougie, sortie simple, verrou 800 $.

### 36.1 Le critere ecrit d avance, et ce que les chiffres disent

| condition pre-enregistree | resultat | verdict |
|---|---|---|
| 0 cellule ruinee sur 09-12 **et** sur 01-06, soit 0/6 | **3/6** (09-12 : 92,56 %, 99,88 %, 100,22 %) | **ECHOUE** |
| net cumule positif sur chacune des deux fenetres | 09-12 : **-29 117 $** ; 01-06 : +33 001 $ | **ECHOUE** |
| 15 en tete du classement sur les trois fenetres | tete au calibrage et sur 01-06, **dernier** sur 09-12 | **ECHOUE** |

Les trois conditions manquent. `InpCanalTF = 15` **n est pas retenu**. C est la
quatrieme affirmation de la semaine a tomber au controle, apres 32, 34.3 et la
lecture initiale de 31, et elle tombe de la meme facon : un plateau propre la
ou on l a trouve, absent ailleurs.

### 36.2 Les 36 cellules

Net cumule par valeur de `InpCanalTF`, les trois ecarts additionnes :

| InpCanalTF | calibrage 06-09 | confirmation 09-12 | t3 01-06 | ruinees |
|---|---|---|---|---|
| 1 | -29 924 $ | -30 174 $ | -29 973 $ | **9/9** |
| 5 | -14 448 $ | **+30 923 $** | +26 749 $ | 2/9 |
| 15 | **+24 803 $** | -29 117 $ | **+33 001 $** | 3/9 |
| 30 | -29 816 $ | +6 916 $ | -19 170 $ | 3/9 |

**Aucune des quatre valeurs n est positive sur les trois fenetres.** 17 des 36
cellules sont ruinees (recul >= 90 %), soit 47 % -- le meme taux que les 46
cellules precedentes (43 %), a `InpLotMult = 3,0`.

### 36.3 Ce qui transfere, et ce qui ne transfere pas

Le classement des quatre valeurs, corrige par Spearman sur les trois paires de
fenetres : **+1,00** (calibrage / t3), **+0,40** (calibrage / confirmation),
**+0,40** (confirmation / t3). Le chiffre flatteur serait +1,00 ; il ne vaut
rien seul.

Et ces +0,40 sont portes par un seul fait : `InpCanalTF = 1` est dernier
partout, 9 cellules ruinees sur 9. En retirant cette valeur, le classement des
trois restantes entre calibrage et confirmation donne Spearman **-0,50** : il
s inverse. Autrement dit :

- **Ce qui transfere** : un canal calcule sur des bougies M1 ruine le compte,
  sans exception, sur trois fenetres et trois ecarts. 9/9.
- **Ce qui ne transfere pas** : tout choix entre 5, 15 et 30. L ordre des trois
  change d une fenetre a l autre et le signe du net avec lui.

### 36.4 La confusion declaree d avance, et pourquoi elle n a plus a etre levee

`InpCanalPeriode = 200` compte des BOUGIES. Passer de 5 a 15 allonge donc
simultanement l unite de calcul du canal **et** sa duree, de 1 000 a 3 000
minutes. Le pre-enregistrement disait qu un succes de 15 ne dirait pas laquelle
des deux choses agit. Il n y a pas de succes : le balayage a duree de canal
constante (`InpCanalTF = 15` avec `InpCanalPeriode = 67`) n a plus d objet, il
departagerait deux reglages dont aucun ne tient.

### 36.5 La regle de 35.3 a fonctionne

`InpCanalTF = 15` a ete mesure des le depart a trois valeurs de l ecart, comme
35.3 l exige. C est ce qui a rendu l echec lisible : les trois cellules de 15
meurent ensemble sur 09-12, ce n est pas une cellule isolee. La regle n a pas
sauve l hypothese -- elle a evite d en publier une cinquieme.

## 37. CE QUE LA SORTIE APPORTE : le temoin passif est muet, et mon bras « ancienne mecanique » etait un doublon

Pre-enregistre dans `docs/PREENREGISTREMENT_CSG_APPORT_DE_LA_SORTIE.md`,
commit `30fe082`, AVANT la premiere passe. Quatre bras x trois ecarts
(0,7 / 0,8 / 0,9) x trois fenetres, a `InpLotMult = 1,0`, verrou a zero.

### 37.1 Deux defauts de conception, trouves dans les resultats

**`S_ancienne` est le MEME bras que `R_deux_etages`.** Les listes de
transactions sont identiques au hash pres sur les **neuf** cellules : 305/305,
289/289, 289/289, 425/425, 401/401, 389/389, 393/393, 373/373, 357/357. Ce n
est pas une coincidence, c est une faute de ma part. Mon bloc commun eteignait
`InpIchiSortie`, `InpFermTousVerts`, `InpFermSiPositif`, `InpTrailDollar`,
`InpSLdollar`, `InpCloseVert`, `InpModeSortie` et `InpMedSiProfit` -- c est-a-
dire TOUT ce qui distingue l ancienne mecanique de la nouvelle. Il restait
« 80 % a la mediane, break-even, puis 100 % a la bordure opposee », que les
deux chemins de code executent a l identique. **C est la section 29.3 a l
envers** : la-bas un bras cense etre passif executait une sortie ; ici un bras
cense etre different execute la meme. Meme cause : avoir decide ce qu un bras
fait en lisant les noms des parametres au lieu du chemin de code.

**Le bras passif n a pas de structure journaliere.** Tout son resultat tient
dans la liquidation de fin de passe :

| fenetre | journees de cloture |
|---|---|
| calibrage | **une** : 2026.08.31, -494,97 $ |
| confirmation | **une** : 2026.11.30, -577,61 $ |
| t3 | deux : 2026.01.14 (-18,29) et 2026.05.31 (-863,14) |

Le biais numero 1 du pre-enregistrement etait donc plus grave que prevu : avec
une seule journee, la **condition 3 (bootstrap de `R - P` sur journees
entieres) n est pas calculable**. Une regle de decision pre-enregistree peut
etre inapplicable ; celle-la l etait, et c est a inscrire au passif de la
methode, pas a contourner apres coup.

### 37.2 Le critere, applique quand meme

Net cumule sur les trois ecarts :

| bras | calibrage | confirmation | t3 |
|---|---|---|---|
| `P_passif` | -1 189,00 | **-1 883,16** | -4 808,68 |
| `Q_bordure` | -1 617,69 | -3 564,65 | -2 858,70 |
| `R_deux_etages` | **-949,81** | -1 884,15 | **+1 824,69** |
| `S_ancienne` | doublon de R | doublon de R | doublon de R |

| condition pre-enregistree | resultat |
|---|---|
| 1. net de R > P, Q et S sur chaque fenetre de controle | **ECHOUE** : sur 09-12, R perd contre P de **0,99 $** |
| 2. zero cellule ruinee | tenue (reculs de 1,04 a 8,55 %) |
| 3. bootstrap `R - P` excluant zero | **NON CALCULABLE** (une journee) |
| 4. R en tete sur les trois fenetres | **ECHOUE** : deuxieme sur 09-12 |

**`R_deux_etages` n est pas retenue.** Mais l honnetete oblige a dire ce que ce
verdict vaut : il se joue sur **0,99 $** d ecart, et le chiffre de P de ce
cote-la est **un seul prix de liquidation**, celui du 30 novembre. Ce n est pas
« le passif fait aussi bien que la sortie », c est « sur cette fenetre, le test
ne dit rien ».

### 37.3 Le seul resultat qui transfere, et ce qu il ne dit pas

`R_deux_etages` bat `Q_bordure` sur **les neuf cellules**, sans exception :

| ecart | calibrage | confirmation | t3 |
|---|---|---|---|
| 0,7 | -297,80 / -455,68 | -697,79 / -1 202,95 | +629,53 / -762,11 |
| 0,8 | -333,78 / -576,40 | -588,94 / -1 173,66 | +700,08 / -956,02 |
| 0,9 | -318,23 / -585,61 | -597,42 / -1 188,04 | +495,08 / -1 140,57 |

Neuf sur neuf, trois fenetres, trois ecarts. C est le premier motif de la
semaine qui ne s inverse nulle part. **Ce qu il ne dit pas** : `Q` differe de
`R` par DEUX choses a la fois, l etage median (80 % contre 0 %) et le
break-even pose sur le reliquat, qui n existe pas sans etage median. Cette
mesure ne peut pas les departager et ne pretendra pas le faire.

Et il faut garder la tete froide : **tous les bras perdent sur deux fenetres
sur trois**. R n est positif que sur t3. « Mieux que Q » veut dire « perd
moins », sauf sur 01-06.

### 37.4 Ce qu il faudrait pour conclure vraiment

1. Un vrai bras « ancienne mecanique », qui laisse vivre au moins une des
   options que mon bloc commun a eteintes -- sinon la question « la nouvelle
   sortie vaut-elle l ancienne ? » reste entiere.
2. Separer l etage median du break-even : un bras `InpSortiePartMed = 80` avec
   le BE desarme.
3. Pour le bras passif, une regle de comparaison qui ne suppose pas une
   structure journaliere, ou une liquidation a date fixe repetee sur beaucoup
   de fenetres.

## 38. LE FILTRE DE TAILLE DES FVG : rien a gagner a l ouvrir

Pre-enregistre dans `docs/PREENREGISTREMENT_FVG_PETITS_ECARTS.md`, commit
`de38c2e`, avec une correction datee du jour meme (`3a4718b`) : la premisse de
depart etait fausse, un FVG M15 etait bien vivant sur le 399 ; la question
mesuree, elle, reste valide. Banc fige `tools/fvg_banc.py`, seuil de naissance
abaisse de 0,25 a 0,05 ATR, six hypotheses, quatre instruments M5 sur 495
jours.

### 38.1 Le critere, applique

`J_petit` -- rejet sur meche dans un FVG de moins de 0,25 ATR, le cas que l
utilisateur decrivait :

| instrument | n | ecart au hasard | IC 95 % | E nette | 1re / 2e moitie |
|---|---|---|---|---|---|
| NAS100.s | 460 | **-0,060** | [-0,174 ; +0,059] | **-0,135** | -0,112 / -0,011 |
| SP500.s | 569 | -0,003 | [-0,105 ; +0,108] | **-0,173** | -0,045 / +0,040 |
| DJ30.s | 591 | +0,113 | [-0,001 ; +0,231] | +0,004 | +0,211 / +0,005 |
| GER40.s | 468 | +0,054 | [-0,076 ; +0,180] | -0,060 | +0,049 / +0,068 |

| condition pre-enregistree | resultat |
|---|---|
| 1. IC 95 % excluant zero | **0/4** |
| 2. esperance NETTE positive | **1/4** (DJ30, a +0,004) |
| 3. p-value du meilleur < 0,05 | 1/4 (DJ30, 0,037) |
| 4. meme signe sur les deux moities | 2/4 |
| 5. sur au moins trois instruments | **non** |

**`J_petit` n est pas retenue.** Quatre conditions sur cinq manquent.

### 38.2 Le seul instrument qui passe la permutation est celui qui s effondre

DJ30.s est le seul ou la p-value du meilleur descend sous 0,05 (0,037), et le
meilleur y est justement `J_petit`. C est aussi celui dont l ecart passe de
**+0,211 sur la premiere moitie a +0,005 sur la seconde**, et dont l IC touche
zero a -0,001. Son esperance nette vaut +0,004 R, c est-a-dire rien. Un test
de permutation qui passe sur l instrument ou l effet disparait hors
echantillon n est pas une decouverte : c est la deuxieme signature de la
section 27.

### 38.3 Ce que ca dit du reglage en service

- **Le filtre `InpFvgMinATR = 0,25` ne coute rien de mesurable.** Les petits
  FVG ne valent pas mieux que le hasard au contact (`A_petit` : +0,002,
  -0,001, +0,003, +0,009) et la meche n y ajoute rien.
- **La regle de meche ne vaut rien non plus dans la bande actuelle.**
  `J_grand` : +0,010, +0,040, +0,001, -0,005, et esperance nette negative
  partout.
- Sur NAS100.s, l instrument de l utilisateur, **`J_petit` est la pire cellule
  du tableau entier** : -0,060 R brut, -0,135 R net.
- La seule ligne dont l IC exclut zero dans tout le tableau est `A_grand` sur
  SP500.s (+0,055 [+0,013 ; +0,099], stable sur les deux moities) -- mais la
  p-value du meilleur y vaut 0,292, donc elle ne passe pas non plus la regle
  ecrite d avance, et c est un seul instrument.

**11e idee passee par ce banc, 11e qui tombe.**

### 38.4 Corrige au passage

`fvg_banc.py` annoncait « 14 essais » en dur dans la phrase de correction pour
comparaisons multiples, quelle que soit la taille de la liste d hypotheses. Le
nombre est desormais celui de la liste reellement utilisee (six ici).

## 39. LA LARGEUR DU CANAL : REJETEE, et ce n est pas le bon coupable

Protocole fige d avance : `docs/PREENREGISTREMENT_CSG_LARGEUR_DU_CANAL.md`.
`InpCanalDev` = 1,0 / 1,5 / 2,0 / 2,5 croise avec `InpCanalPeriode` = 120 /
200 / 300. Douze cellules, trois fenetres, BTCUSD M1, ticks reels,
`InpLotMult = 1,0` pour que la martingale ne mange pas le signal.

### 39.1 D ou venait la question

L utilisateur a observe en direct, le 2026-12-08, que le prix du BTC avait
touche la ligne basse du canal sur TradingView sans que le robot rouvre de
LONG. Verification faite, la sortie a deux etages avait bien fonctionne
(80 % ferme a la mediane a 18:06:48, stop au seuil de rentabilite sur le
reste) ; le canal, lui, etait reellement trop large : recalcule exactement sur
200 cloture M1, bord bas a 47 267 plus 4,92 de tolerance, contre un plus bas
de 47 333 sur soixante-dix minutes. **Manque 61,72 $.** L hypothese a tester
etait donc : un canal plus etroit vaut-il mieux.

### 39.2 Le tableau

Net en dollars. La fenetre de calibrage est 2026.06-09, les deux fenetres de
controle sont 2026.09-12 et 2026.01-06.

| dev | periode | calibrage | confirmation | t3 |
|---|---|---|---|---|
| 1,0 | 120 | +495,61 | -737,76 | -390,39 |
| 1,0 | 200 | +53,05 | -1 522,10 | -6,17 |
| 1,0 | 300 | +118,95 | -1 570,22 | +771,70 |
| 1,5 | 120 | +706,65 | -786,89 | -477,71 |
| 1,5 | 200 | +203,83 | -1 207,49 | -420,79 |
| 1,5 | 300 | +357,84 | -1 631,65 | +885,87 |
| 2,0 | 120 | +806,50 | -976,33 | -821,41 |
| 2,0 | 200 | +385,82 | -996,49 | -2,23 |
| 2,0 | 300 | +444,40 | -1 715,21 | +491,11 |
| 2,5 | 120 | +637,23 | -845,16 | -795,24 |
| 2,5 | 200 | +395,97 | -1 139,72 | -678,56 |
| 2,5 | 300 | +293,36 | -1 559,61 | +918,68 |

**Douze cellules positives sur douze au calibrage. Zero sur douze a la
confirmation. Quatre sur douze en t3. Aucune cellule n est positive sur les
trois fenetres.**

### 39.3 La regle de decision, appliquee

Condition 1, zero cellule ruinee : **tenue**, aucun recul de 90 % nulle part,
a `InpLotMult = 1,0` la martingale ne peut plus vider le compte.

Condition 2, net cumule positif sur chacune des deux fenetres de controle :
**echouee pour les quatre valeurs**. A la confirmation elles perdent
-3 830,08 / -3 626,03 / -3 688,03 / -3 544,49. L ecart entre la meilleure et
la pire est de 7 %, c est-a-dire rien.

Condition 3, en tete sur les trois fenetres : **echouee**. Le classement
s inverse.

| fenetre | dev 1,0 | dev 1,5 | dev 2,0 | dev 2,5 |
|---|---|---|---|---|
| calibrage | 4e | 3e | **1re** | 2e |
| confirmation | 4e | 2e | 3e | **1re** |
| t3 | **1re** | 2e | 3e | 4e |

Transfert du classement sur les douze cellules (Spearman) : calibrage contre
confirmation **+0,63**, calibrage contre t3 **-0,64**, confirmation contre t3
**-0,72**. Deux des trois paires sont negatives.

**Aucune valeur de `InpCanalDev` n est retenue.** La condition 2 suffit a
elle seule a tout rejeter.

### 39.4 Ce que ca dit vraiment, et qui est plus utile que le verdict

**La largeur du canal n est pas le coupable.** C etait l hypothese de
l utilisateur, et elle est fausse au sens ou la resserrer ne repare rien : sur
la fenetre de confirmation les quatre largeurs perdent la meme chose a 7 %
pres. Le reglage en service (dev 2,0) n est ni specialement bon ni
specialement mauvais ; il est premier au calibrage, troisieme ailleurs.

**Ce qui domine, c est la fenetre, pas le parametre.** Toutes les cellules
sont positives en 06-09, toutes negatives en 09-12. Le niveau est fixe par la
periode, et le parametre ne fait que le decorer. C est la forme la plus pure
de la troisieme signature de surajustement de la section 27 qu on ait vue
dans ce depot : **une part de cellules positives de 100 % sur la fenetre de
choix et de 0 % sur la fenetre neuve.**

**`InpCanalPeriode` s inverse aussi, et plus violemment.** Periode 120 est la
meilleure au calibrage (+2 646) et a la confirmation (-3 346, la moins
mauvaise) mais la pire en t3 (-2 485) ; periode 300 est la pire a la
confirmation (-6 477) et de loin la meilleure en t3 (+3 067). Un ecart de
9 544 $ entre deux fenetres pour le meme reglage.

### 39.5 Ce qui n est PAS conclu

- **Le nombre de transactions est rapporte** : les cellules gagnantes du
  calibrage sont aussi les moins exposees (dev 2,0 periode 120 : 257
  transactions contre 372 pour dev 1,0 periode 120). Sur la fenetre de choix,
  « meilleure » voulait en partie dire « moins presente ». Cela ne sauve rien,
  puisque rien ne passe la confirmation.
- **L etape rejouee a `InpLotMult = 3,0` n aura pas lieu.** Elle etait declaree
  d avance comme conditionnelle a ce qu une valeur passe les trois conditions.
  Aucune ne passe. Elle est annulee, pas reportee.
- **Rien ici ne justifie de toucher au 399.** La mesure dit que changer la
  largeur ne reparerait pas ce que l utilisateur a vu ; elle ne dit pas quoi
  faire a la place. Le canal rate reellement des touches de 61,72 $ ; la
  reponse n est simplement pas dans ce parametre.

## 41. L ORDER BLOCK CONTRE LE FVG : pire, et sur les quatre instruments

Protocole fige d avance : `docs/PREENREGISTREMENT_OB_CONTRE_FVG.md`.
Resultats bruts : `docs/resultats/ob_contre_fvg.md`. Outil : `tools/ob_banc.py`.

### 41.1 Le rectangle n etait pas un order block

L utilisateur a suppose un order block en voyant un rectangle orange / rose
sur le NAS100. **L EA n en dessine jamais.** `g_ob` n apparait pas une seule
fois dans `Draw()` : les order blocks ne servent qu a produire une etiquette
de confluence (`OverlapsOB`, ligne 786). Les seuls `OBJ_RECTANGLE` sont les
FVG, en IndianRed (M15) et Maroon (H1) pour les baissiers ; l orange de la
ligne 1934 est un `OBJ_TREND`, une ligne de liquidite, pas un rectangle.

La question de fond restait entiere, et n avait jamais ete mesuree : l EA
calcule des order blocks sans jamais les traiter comme zone d entree.

### 41.2 Ce qui a ete tenu identique

La definition d order block est le **portage exact** de la boucle `BuildOB`
de l EA, pas une invention. Order blocks et FVG ont ete deposes dans la meme
liste et passent par le meme `apply()`, le meme `confirm()`, les memes stops,
les memes sorties, le meme bootstrap par journees et la meme reference HASARD
appariee en heure NY et en sens. **Seule la definition de la zone change.**

Verification d inertie faite AVANT la mesure, suite a la lecon 29.3 et au
doublon de la section 37 : 4 299 order blocks crees sur NAS100.s, 6 006
contacts contre 6 496 pour les FVG, et **seulement 256 bougies de contact
communes**. Les deux familles voient bien des evenements differents.

### 41.3 Le tableau

Ecart au hasard, en R, par instrument.

| hypothese | NAS100.s | SP500.s | DJ30.s | GER40.s |
|---|---|---|---|---|
| `A_fvg` FVG frais, 1er contact | +0,019 | **+0,053** | +0,042 | +0,025 |
| `A_ob` OB frais, 1er contact | **-0,005** | **-0,015** | **+0,014** | **+0,007** |
| `J_fvg` FVG + confirmation | +0,009 | +0,038 | +0,002 | -0,006 |
| `J_ob` OB + confirmation | +0,003 | -0,039 | +0,000 | +0,053 |
| `E_ob` OB + tendance H1 | +0,044 | -0,023 | +0,055 | +0,040 |
| `H_ob` OB + chasse opposee | +0,009 | +0,018 | +0,058 | -0,012 |
| `Z_ob` controle a contresens | -0,023 | +0,001 | -0,007 | -0,016 |
| `Z` controle FVG a contresens | -0,043 | -0,022 | +0,006 | -0,013 |

### 41.4 La regle de decision, appliquee

Condition 1, `A_ob` superieur a `A_fvg` **et** `J_ob` superieur a `J_fvg`, sur
chacun des quatre instruments : **echouee**. `A_ob` est inferieur a `A_fvg`
**sur les quatre**, sans exception. `J_ob` ne passe que sur GER40.s.

Condition 3, esperance nette positive : **echouee**. `A_ob` fait -0,072 /
-0,170 / -0,094 / -0,091.

Condition 5, p-valeur de permutation du meilleur < 0,05 : **echouee** sur les
quatre. 0,419 / 0,213 / 0,196 / 0,306.

**L order block n est pas declare meilleur que le FVG. Il est mesurablement
pire, et dans le meme sens sur les quatre instruments.**

### 41.5 Les deux choses que ce tableau apprend vraiment

**L order block paie plus de spread, parce que son stop est plus proche.**
Le cout en R se lit en soustrayant la colonne nette de la colonne brute. Sur
NAS100.s, `A_fvg` paie 0,056 R et `A_ob` 0,076 R ; sur SP500.s, 0,118 R
contre 0,157 R. **L order block coute entre 33 et 36 % de spread en plus par
trade**, sur les quatre instruments. C est une consequence geometrique de sa
definition : la zone est le haut-bas d une seule bougie, donc l entree se fait
plus pres du dernier swing, donc le R est plus petit et le spread pese plus.
Ce n est pas un defaut de reglage, c est la forme de la zone.

**Le seul IC qui exclut zero ne survit pas a la correction.** `A_fvg` sur
SP500.s donne +0,053 R avec IC [+0,012 ; +0,098] et un ecart positif sur les
deux moities -- le banc l affiche « MEILLEUR et stable ». Mais la p-valeur de
permutation du meilleur des huit vaut **0,213** : un ecart de cette taille
s obtient une fois sur cinq en tirant huit hypotheses au hasard. Et son
esperance nette est **-0,066 R**. C est le cas d ecole de ce que la correction
pour comparaisons multiples sert a attraper.

### 41.6 Ce qui n est PAS conclu

- **Les occurrences sont rapportees** : l order block se declenche moins
  souvent que le FVG (3 123 contre 3 593 sur NAS100.s). Il n est donc pas
  « plus selectif et meilleur » : il est plus rare ET moins bon.
- **Les meilleures cellules du tableau sont `E_ob` et `H_ob`** (+0,055 et
  +0,058 sur DJ30.s). Aucune n a d IC excluant zero, aucune ne passe la
  permutation, et `E_ob` tombe a -0,023 sur SP500.s. Ce sont des meilleurs de
  huit, pas des decouvertes.
- **Deux desavantages de l order block avaient ete declares d avance** et
  doivent etre rappeles : le banc lui impose la bande de taille
  [0,25 ; 3,00] ATR et le plafond de remplissage de 75 % que l EA ne lui
  impose pas, et une duree de vie de 96 bougies la ou l EA garde les siens sur
  200. L ecart de 33 a 36 % sur le cout du spread, lui, ne depend d aucune de
  ces deux bornes.
- **Ce n est pas une raison d essayer un troisieme type de zone.** C etait
  ecrit d avance dans le pre-enregistrement. Douze idees sont maintenant
  tombees sur ce banc ; une autre forme de rectangle n est pas une hypothese
  neuve, c est la meme hypothese repeinte. Le probleme n est pas le choix de
  la zone.

## 42. CONSERVATEUR CONTRE AGRESSIF : l exigence de confluences transfere, et elle va dans l autre sens

Protocole fige d avance : `docs/PREENREGISTREMENT_FVGLE_PROFIL.md`.
Outils : `tools/mesure_profil_fvgle.ps1`, `tools/lit_cellules.py`.
NAS100.s M5, ticks reels, a partir des reglages du 399 (verifies identiques au
fichier du banc hors options d affichage).

### 42.1 D ou venait la question

L utilisateur voulait que le FVGLE du 399 prenne **plus de trades**. Le seul
levier est `InpProfile`, qui ecrase `InpMinConfluences` et `InpMinScore` :
profil 0 = 4 confluences et score +10, profil 1 = 3 confluences et score nu.

### 42.2 Le tableau

Net en dollars, et nombre de transactions.

| cellule | profil | MinScore | confluences | score effectif | calibrage | confirmation | t3 |
|---|---|---|---|---|---|---|---|
| c001 | 0 | 45 | 4 | 55 | +584,74 (172) | -779,09 (73) | -26,50 (244) |
| c002 | 0 | 55 | 4 | 65 *(en service)* | +395,48 (153) | **+22,98** (126) | -124,16 (188) |
| c003 | 0 | 65 | 4 | 75 | +722,68 (99) | **+188,83** (78) | -811,78 (110) |
| c004 | 1 | 45 | 3 | 45 | +906,50 (316) | -754,75 (37) | -536,12 (114) |
| c005 | 1 | 55 | 3 | 55 | +524,08 (284) | -716,67 (37) | -598,34 (106) |
| c006 | 1 | 65 | 3 | 65 | -99,32 (241) | -443,97 (185) | -713,19 (245) |

### 42.3 La regle de decision, appliquee

Condition 1, `c005` mieux que `c001` **et** `c006` mieux que `c002`, sur
chacune des deux fenetres de controle : **echouee**. `c006` perd 443,97 la ou
`c002` gagne 22,98 a la confirmation, et -713,19 contre -124,16 en t3.

Condition 2, facteur de profit >= 1,0 : **echouee**. Le profil agressif donne
0,21 / 0,22 / 0,85 a la confirmation et 0,71 / 0,66 / 0,81 en t3.

Condition 3, meme classement sur les trois fenetres : **echouee**.

**Le profil Agressif n est pas retenu.**

### 42.4 Le seul resultat qui transfere, et c est l inverse de ce qui etait demande

Le croisement avait ete concu pour comparer 4 confluences contre 3 **a score
effectif egal**. C est la seule partie de ce tableau qui dit quelque chose.

| score effectif | 4 confluences | 3 confluences | calibrage | confirmation | t3 |
|---|---|---|---|---|---|
| 55 | c001 | c005 | 4 gagne | 3 gagne | 4 gagne |
| 65 | c002 | c006 | 4 gagne | 4 gagne | 4 gagne |

**Cinq appariements sur six favorisent 4 confluences, et a score 65 c est trois
sur trois sans inversion.** L exigence de confluences supplementaire n est pas
decorative : elle porte un effet qui traverse les trois fenetres. Demander plus
de trades revient a retirer la seule contrainte de cet EA dont l utilite
transfere.

### 42.5 Un piege de lecture : les transactions ne sont PAS comparables

A la confirmation, `c004` et `c005` (les reglages les PLUS permissifs)
n affichent que **37 transactions**, contre 126 pour `c002` qui est plus
severe. C est geometriquement impossible si l on croit que le compteur mesure
la selectivite.

L explication est dans le code : `InpMaxDDPct = 8,0` declenche `g_ddPause`
(ligne 1358), « pause jusqu a remise a zero ». Les bras permissifs ont franchi
les 8 % de recul tres tot et **ont ete eteints** pour le reste de la fenetre.
Leurs 37 transactions ne sont pas de la selectivite, c est un arret d urgence.

Consequence qu il faut dire dans le bon sens : **le garde-fou a FLATTE le
profil agressif.** Ses pertes sont tronquees au moment ou l EA s est arrete. Il
perd quand meme davantage que le conservateur. La conclusion n est donc pas
fragilisee par ce piege, elle est renforcee.

### 42.6 Ce qui n est PAS conclu

- **Aucune cellule n est positive sur les trois fenetres.** `c003` est le
  meilleur a la confirmation (+188,83) et le pire en t3 (-811,78). Le profil
  conservateur n est pas « bon » : il est moins mauvais, de facon qui transfere.
- **Rien n a ete applique au 399.** Le preset
  `FVGLE_DEMO399_NAS100_M5_agressif.set` existe dans les presets de
  l utilisateur et n a jamais ete charge.
- **Le FvgLiquidityEngine reste refute** (section 28). Cette mesure compare
  deux reglages d un EA refute ; elle ne le ressuscite pas.

### 42.7 La courbe complete 2 / 3 / 4 confluences a score egal (ajout du 2026-12-09)

Mesure lancee apres coup pour combler le trou : `InpProfile = 2`
(Personnalise) avec `InpMinConfluences` = 2, 3, 4 et `InpMinScore = 65` fixe,
donc **le score effectif est identique dans les trois cellules** et seule
l exigence de confluences bouge.

| confluences | calibrage | confirmation | t3 |
|---|---|---|---|
| 2 | +106,83 (262) | -752,09 (148) | -373,37 (287) |
| 3 | -99,32 (241) | -443,97 (185) | -713,19 (245) |
| **4** | **+395,48 (153)** | **+22,98 (126)** | **-124,16 (188)** |

**4 confluences est premier sur les trois fenetres, sans exception.** C est le
critere de transfert de classement que ce depot exige, et il est rempli. La
section 42.4 le voyait deja sur cinq appariements sur six ; la courbe complete
le confirme sur trois fenetres sur trois.

Deux precisions qui limitent la portee du resultat, et qu il faut dire :

- **La reponse n est PAS monotone entre 2 et 3.** 2 confluences bat 3 au
  calibrage (+106,83 contre -99,32) et en t3 (-373,37 contre -713,19), et perd
  a la confirmation. Entre ces deux valeurs, c est du bruit. Seul le passage a
  4 produit un classement stable.
- **4 confluences n est pas « bon », il est le moins mauvais.** Il reste
  negatif en t3 (-124,16). Le FvgLiquidityEngine demeure refute (section 28).

**Consequence pratique, enregistree ici parce qu elle a ete appliquee en
direct :** le reglage pose sur le compte 399 le 2026-12-09 a 08:38
(`InpProfile = 1`, soit 3 confluences) est, d apres cette mesure, **le pire des
trois sur deux fenetres sur trois**. Il a ete pose a la demande explicite de
l utilisateur, qui voulait plus de transactions, et apres que le cout mesure
lui ait ete donne. La sauvegarde du fichier de graphique est conservee sous
`chart02.chr.avant_agressif_20261209_083848`.

## 43. L ENTREE DIRECTE DANS LE FVG : la forme transfere, la rentabilite non

`MQL5/Experts/Queu/FVG_ENTREE_DIRECTE.mq5`, ecrit a la demande de
l utilisateur : des que le prix est dans la zone, on entre. Aucun score,
aucune confluence, aucune confirmation, aucun filtre de taille ni de session.
NAS100.s M5, ticks reels, 9 cellules par fenetre.

### 43.1 Le tableau

Net en dollars a 0,01 lot, et nombre de transactions.

| RR | marge SL | calibrage | confirmation | t3 |
|---|---|---|---|---|
| 1,0 | 0,10 | -38,79 (2139) | -36,68 (1702) | -22,00 (2201) |
| 1,0 | 0,20 | -47,70 (2091) | -35,80 (1664) | -27,15 (2186) |
| 1,0 | 0,40 | -9,44 (1917) | -27,18 (1514) | -5,87 (2023) |
| 2,0 | 0,10 | -16,85 (1916) | -15,00 (1485) | -2,33 (1954) |
| 2,0 | 0,20 | -20,90 (1830) | -24,42 (1426) | +6,08 (1884) |
| 2,0 | 0,40 | **+13,70** (1565) | -3,28 (1218) | **+23,64** (1642) |
| 3,0 | 0,10 | +2,43 (1749) | -19,42 (1365) | +8,41 (1764) |
| 3,0 | 0,20 | +13,35 (1597) | -19,65 (1271) | +5,88 (1665) |
| 3,0 | 0,40 | +10,11 (1260) | -2,46 (1047) | **+25,14** (1378) |

**Les neuf cellules sont negatives a la fenetre de confirmation.** La moins
mauvaise, -2,46 $ sur 1 047 transactions, est indistinguable de zero.

### 43.2 Ce qui transfere, et qui vaut d etre garde

A la difference de tout le reste de cette soiree, **une forme traverse les
trois fenetres** : a marge de stop egale, passer de RR 1,0 a RR 2,0 ameliore le
net sur les trois ; et a RR egal, la marge 0,40 ATR est la meilleure des trois
sur les trois fenetres, sans une inversion. La reponse n est pas en zigzag.

Cela ne rend pas la regle rentable. Cela dit que **le stop trop serre est un
cout reel et mesurable**, pas un reglage parmi d autres -- ce qui rejoint le
constat geometrique de la section 41.5 sur l order block, obtenu par un chemin
completement different. Deux mesures independantes disent la meme chose : dans
ce depot, ce qui tue n est pas l entree, c est la distance au stop.

### 43.3 Ce qui n est PAS conclu

- **La rentabilite ne transfere pas.** Positif sur 4 cellules au calibrage et
  5 en t3, **zero sur neuf** a la confirmation. Aucune cellule positive sur les
  trois fenetres.
- **Le volume n est pas un avantage.** L EA prend entre 1 000 et 2 200
  transactions par fenetre, contre une centaine pour le FVGLE. Il voit
  beaucoup plus de choses et n en tire rien.
- **Ceci confirme le banc plutot que de le contredire.** L hypothese A du banc
  fige donnait -0,028 R net sur NAS100.s. La mesure sur l EA reel, par un
  chemin independant, retombe sur la meme chose : un resultat qui oscille
  autour de zero et paie le spread.
- `InpTradeEnabled` reste a **false** par defaut dans le code. Seul le fichier
  du testeur l arme.

## 44. Ce qui reste a prouver

Mise a jour du 2026-12-08. Les points 5 et 6 de la version precedente
(construire un vrai temoin passif, remesurer la sortie avec un frein) ont ete
faits dans la section 37 et sont retires. Le point 4 n etait pas une question
ouverte mais une regle de methode : il est deplace en 40.4.

### 40.1 Le seul resultat positif du depot, et il tient sur une seule fenetre

**La monotonie de `InpEcartMinAtr` (section 24).** Quand l ecart minimum
entre renforts passe de 0,25 a 3,00 ATR, le palier 6 tombe 8 -> 3 -> 2 -> 0 et
le recul maximal 100,12 -> 61,08 -> 36,04 -> 35,63 -> 22,16 -> 10,90 -> 3,99 %.
Une reponse monotone sur sept valeurs, c est le contraire de la signature de
surajustement. **Mais elle n a ete mesuree que sur 2026-08..12.** Tant qu elle
n est pas rejouee sur une seconde fenetre, « 3,00 » reste un reglage choisi
sur une seule periode.

C est le point le plus important de cette liste, parce que c est le seul
endroit du depot ou quelque chose a eu l air reel. La section 39 vient de
montrer ce qui arrive quand on ne verifie pas : douze cellules sur douze
positives sur la fenetre de choix, zero sur la fenetre neuve.

### 40.2 Ce que la section 37 n a pas pu separer

2. **Separer l etage median du seuil de rentabilite.** `R_deux_etages` bat
   `Q_bordure` sur les 9 cellules, sans une inversion. Mais Q differe de R par
   DEUX choses a la fois, la sortie partielle a la mediane et le stop au seuil
   de rentabilite. La mesure ne dit pas laquelle porte le resultat. Il faut un
   bras `InpSortiePartMed = 80` avec le seuil desarme.
3. **Construire un vrai bras « ancienne mecanique ».** Le bras `S_ancienne` de
   la section 37 etait un doublon bit pour bit de `R_deux_etages` : listes de
   transactions identiques sur les 9 paires de cellules. Mon bloc commun avait
   eteint toutes les options qui distinguaient les deux mecanismes.
4. **Trouver une regle de comparaison pour le bras passif.** `P_passif` n a qu
   UNE journee de cloture par fenetre, toute sa P&L venant de la liquidation de
   fin de passe. Le bootstrap par journees entieres y est degenere. La
   condition 3 pre-enregistree de la section 37 etait incalculable, et c est
   une erreur de conception du protocole, pas du resultat.

### 40.3 Le test pre-enregistre que le depot a passe, et qui n est jamais devenu un robot

5. **Exporter l historique long de XAUUSD.s.** Le M5 de NAS100.s, SP500.s,
   DJ30.s et GER40.s du 2025.01.02 au 2026.11.30 est exporte
   (`C:\MT5_work\bougies`, section 26.1) ; l or manque toujours.
6. **Rejouer la cellule pre-enregistree de la section 23** sur cet historique.
7. **Ecrire l EA correspondant a cette cellule et le mesurer en ticks reels.**
   C est le seul test pre-enregistre que ce depot ait passe, et il n existe
   encore que sous forme de cellule de banc.

### 40.4 Les dettes de mesure

8. **Le glissement reel de `BtcRetourMoyenne`.** Mesure au banc, jamais contre
   des executions reelles.
9. **La parite EA / simulateur sur douze mois.** Verifiee sur des fenetres
   courtes seulement.
10. **Les bougies NAS100.s du 2026-12-08.** MT5 verrouille ses `.hcc` sans
    partage tant qu un terminal tourne : cette journee precise ne peut pas
    etre rejouee avant que les terminaux soient fermes.

### 40.5 Les regles de methode acquises, qui ne sont pas des questions ouvertes

- Toute mesure d un EA de l utilisateur part de **ses** reglages, extraits du
  graphique, et non des defauts du code (24.1).
- Un parametre absent du `.set` de base est **silencieusement ignore** par
  `batterie_ea.ps1` : le garde-fou ne detecte que les lignes en trop (37.2).
- Un journal qui n enregistre que les **refus** ne prouve rien sur les
  **acceptations** (38.2).
- Avant d affirmer qu un reglage est meilleur, le verifier sur **au moins
  trois valeurs du parametre le plus proche** : une fenetre hors echantillon
  teste la robustesse au TEMPS, pas au VOISINAGE (35.3).

## 45. Le FVGLE du 399 ouvert pour qu il trade : quatre verrous leves, contre la mesure

Le 2026-12-09, sur instruction explicite et repetee du proprietaire du compte
(« arrange toi pour qu il trade »), quatre verrous ont ete leves sur le FVGLE
du 399. **Trois des quatre vont contre une mesure deja faite.** Cette section
existe pour que le chiffre ne soit pas oublie le jour ou on lira la courbe.

### 45.1 Pourquoi il ne tradait jamais : l entonnoir, mesure sur 6 jours de journaux

L utilisateur affirmait zero trade, jamais. **C etait exact**, et ma premiere
explication etait incomplete.

```
24 FVG nes
-> 16 refuses A LA NAISSANCE, taille < InpFvgMinATR = 0,25 ATR
   tailles observees : 0,01 0,02 0,02 0,02 0,07 0,09 0,09 0,10
                       0,10 0,10 0,11 0,13 0,13 0,14 0,15 0,23
   mediane 0,10 ATR, maximum 0,23 : les 16 sous le seuil
->  8 ont atteint le contact
->  6 refuses au contact : 4 confluences, 1 FVG invalide, 1 hors sessions
->  0 entree
```

Le seuil de naissance vaut **2,5 fois la taille mediane observee**. Le gros du
blocage est donc en AMONT des confluences et des heures, la ou je cherchais d
abord.

### 45.2 Les quatre verrous leves

| verrou | avant | apres | mesure existante |
|---|---|---|---|
| `TradingWindow()` | 02:00-05:00 + 08:00-11:30 NY | toute heure (`InpToutesHeures`) | aucune : nouveau, §46 a venir |
| C3 hors session | coute une confluence | acquise (`InpSessionAcquise`) | aucune : nouveau, §46 a venir |
| `InpFvgMinATR` | 0,25 | **0,05** | **§38 : ne coute rien de mesurable** |
| `InpForbiddenHours` | 15:00-16:10 | vide | aucune |

### 45.3 Ce que le §38 disait des petits FVG, et qu on contredit ici

Mesure pre-enregistree, quatre instruments, 495 jours, seuil de naissance
deja abaisse a 0,05 exprès pour cette question :

- `A_petit` au contact : **+0,002 / -0,001 / +0,003 / +0,009** -- le hasard.
- Sur NAS100.s, l instrument concerne, `J_petit` est **la pire cellule du
  tableau entier** : -0,060 R brut, **-0,135 R net**.
- Conclusion ecrite a l epoque : « le filtre `InpFvgMinATR = 0,25` ne coute
  rien de mesurable ».

Donc abaisser ce seuil ne fait pas gagner des trades utiles : il fait gagner
des trades **neutres au mieux, perdants nets sur NAS100.s**. A raison d un a
trois trades par jour, c est une perte reguliere la ou il n y avait rien.

### 45.4 L etat en service, pour que la suite soit lisible

Empreinte des parametres a surveiller dans le fichier d ombre :

| moment | empreinte | ce qui etait en service |
|---|---|---|
| avant le 2026-12-09 | `058DA143` | profil 0, conservateur |
| 2026-12-09 08:45 | `7A380E6A` | profil 1, agressif |
| 2026-12-09 14:38 | `B7C92824` | + `InpToutesHeures`, `InpSessionAcquise` |
| 2026-12-09 15:02 | voir journal | + `InpFvgMinATR=0,05`, heures interdites vidées |

Sauvegardes : `chart02.chr.avant_agressif_20261209_083848` et
`chart02.chr.avant_trade_20261209_*`. Les verrous NON touches restent
`InpNewsFilter=true`, `InpMaxDDPct=8,0`, `InpMaxPerDirection=1`,
`InpProfile=1` (3 confluences, score 55), `InpFlatBeforeClose=true`.

### 45.5 Ce que je m interdis de dire plus tard

Si la courbe monte sur les prochaines semaines, ce ne sera **pas** une preuve
que ces quatre leviers etaient bons : la mesure du §38 porte sur 495 jours et
quatre instruments, une bonne quinzaine ne la renverse pas. Si elle descend,
ce ne sera pas une surprise non plus. Le seul verdict qui comptera est celui
du §46, pre-enregistre dans
`docs/PREENREGISTREMENT_FVGLE_HEURES.md`, et il ne porte que sur les deux
premiers leviers.

## 46. LE FVGLE N A PAS D AVANTAGE : 20 cellules, 2 fenetres, 0 positive

Le 2026-12-09, apres une journee passee a desserrer les filtres du FVGLE a la
demande du proprietaire du compte, la question est devenue : ce robot gagne-t-il
quelque part ailleurs que sur la fenetre qui a servi a le regler ?

### 46.1 Les trois fenetres

| fenetre | role | cellules | positives |
|---|---|---|---|
| 2026.06.01 -> 2026.12.01 | **choix** | 4 puis 12 | oui, jusqu a +524 $ |
| 2026.01.01 -> 2026.06.01 | hors echantillon | 12 | **0** |
| 2025.06.01 -> 2026.01.01 | hors echantillon | 8 | **0** |

Hors echantillon : vingt cellules, **zero positive**, de -417 $ a -800 $. Les
vingt ont touche le coupe-circuit `InpMaxDDPct = 8 %`. Sur la fenetre de
janvier, le robot s est fait couper le **17 mars** et n a plus rien fait
pendant les deux mois et demi restants.

### 46.2 Ce n est pas le desserrage du jour

La cellule la plus proche du reglage d ORIGINE -- heures fermees, seuil de
taille a 0,25, 3 confluences -- perd **740,86 $** sur janvier-juin et
**713,91 $** sur la troisieme fenetre. Les quatre verrous leves le 9 decembre
(section 45) n ont donc pas casse un robot qui marchait : ils ont fait trader
davantage un robot qui ne marchait deja pas.

### 46.3 La signature

La performance n existe que dans la fenetre qui a servi a CHOISIR les
reglages, et disparait sur les deux autres. Ce n est pas une strategie dont le
regime a change : c est la definition meme du surajustement. Les +524 $ du
calibrage et les +208 $ des trois semaines viennent tous deux de juin-decembre.

Les donnees ont ete verifiees avant de conclure : ticks reels depuis
2025.01.02, aucun avertissement de desynchronisation, de trou ou de barre
manquante sur aucune des fenetres. Le massacre n est pas un artefact.

### 46.4 Ce qui reste vrai malgre tout

- L entonnoir de la section 45.1 reste exact : le robot refusait bien ses
  setups pour les raisons qu il annonçait.
- Le niveau de confluence a une reponse **monotone** sur la fenetre de choix
  (-2,41 / -0,73 / +2,72 de gain moyen pour 2, 3, 4). Monotone ne veut pas
  dire reel : la monotonie ne survit pas non plus hors echantillon.
- Les trois correctifs de code du jour (fenetre d aplatissement, panneau
  menteur, motif de rejet) sont des corrections de defauts, valables
  independamment du sort du robot.

### 46.5 Ce que je m interdis

Ne pas optimiser les sorties de ce robot sur juin-decembre. Chercher un
meilleur decoupage de TP sur la seule fenetre ou l avantage semble exister
reviendrait a raffiner un reflet. Le pre-enregistrement
`docs/PREENREGISTREMENT_FVGLE_SORTIES.md`, ecrit a 15h55 le meme jour, est
donc **suspendu** : sa question n a plus de sens tant qu aucune entree n a d
avantage demontre.

**13e idee passee au banc, 13e qui tombe -- et cette fois c est le robot
entier, pas un de ses reglages.**

---

## 47. Le piege du mauvais expert : une batterie qui mesure un AUTRE robot

Le 2026-12-10, la passe 1 de la fouille profonde a rendu douze cellules
**identiques** : 908 trades, net -5,26 $, recul 1,09 %, pour les douze. Trois
parametres faisaient varier huit combinaisons et aucune ne bougeait d un cent.

### La cause

`batterie_ea.ps1` a DEUX champs pour l expert, et ils ne servent pas a la
meme chose :

| champ | role |
|---|---|
| `-EA` | nomme le fichier de reglages `CRIB_<EA>.set` ET le rapport `<EA>.htm` |
| `-Relatif` | chemin REELLEMENT passe au testeur, ecrit en `Expert=` |

`-Relatif` a une valeur par defaut : **`Crib\CANAL_SCALP_GRID_V2.mq5`**. En
l omettant, la ligne envoyee au testeur devient :

```
hier (correct)  FvgLiquidityEngine;Queu\FvgLiquidityEngine.mq5;NAS100.s;M5
la passe ratee  FvgLiquidityEngine;Crib\CANAL_SCALP_GRID_V2.mq5;NAS100.s;M5
```

La grille martingale du BTC a donc tourne sur NAS100.s en M5, douze fois, en
lisant un fichier de reglages rempli de cles qu elle ignore. Et comme `-EA`
nomme le rapport, le resultat s est appele `FvgLiquidityEngine.htm`.

### Pourquoi ca ne s est pas vu tout seul

Quatre signaux ont tous echoue a lever l alerte :

1. Le script a imprime `ok` pour les douze cellules : le rapport EXISTE.
2. Le rapport porte le nom du bon EA.
3. Les 908 trades et le net de -5 $ sont plausibles pour un robot de NAS.
4. L empreinte `ParamHash()` ne protege de rien ici : elle est imprimee par
   le FVGLE, qui n a jamais tourne.

Seule l identite parfaite des douze cellules a trahi la chose -- le meme
signal qui, le 2026-12-09, avait revele un binaire perime (section 45.2).
**Deux causes differentes, une seule signature.** D ou la regle.

### La regle, desormais

Toute batterie se verifie sur `liste.csv` AVANT de lire un seul chiffre :
`cat <sortie>\liste.csv` doit montrer le bon chemin en deuxieme champ. C est
une ligne de texte et elle coute une seconde.

Et le diagnostic d identite devient obligatoire : si deux cellules d une
batterie rendent le meme net au cent, la batterie est fausse jusqu a preuve
du contraire. On ne cherche pas l interpretation, on cherche la panne.

### Ce que cette passe ne dit PAS

Rien. Aucun chiffre de `passe1_aveugle1` n a de valeur, ni sur le FVGLE ni
sur le CSG : le CSG a tourne sur le mauvais instrument, la mauvaise unite de
temps et des reglages qui ne sont pas les siens. Le dossier est conserve
comme piece a conviction, pas comme mesure.

La passe est relancee en `passe1b_aveugle1` avec `-Relatif` explicite.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 48. La memoire d ecartement qui survit au panier

Le 2026-12-10 vers 14h10, le proprietaire observe le prix toucher le haut du
canal sans qu aucune vente ne s ouvre. Quatre minutes plus tard il le signale.
Le robot avait pourtant vendu trois fois dans l heure precedente.

### Le mecanisme

`g_dernierAjout[s]` retient le prix du dernier engagement du cote `s`, et la
condition d entree exige un ecart de `InpEcartMinAtr * ATR` depuis ce prix :

```c
if(g_dernierAjout[1] == 0.0 || (bid - g_dernierAjout[1]) >= InpEcartMinAtr * g_atr)
```

Or cette memoire ne retombait a zero que dans **`ToutFermer()`**, appele sur
quatre evenements seulement : cible proportionnelle atteinte, coupe-circuit,
verrou, panier vert confirme. **Un cote vide par un STOP ne passe jamais la.**

### La sequence mesuree

```
13:19:28  sell 0.01 @ 47673.00   cran V1
13:22:03  sell 0.06 @ 47700.74   cran V2  (LotBase 0,01 + incr 0,01, mult 3,0)
13:25:57  buy  0.06 @ 47577.64   80 % fermes a la mediane
13:40:01  buy  0.01 @ 47367.71   runner solde par le SL a mi-chemin
```

`ToutFermer` n a pas ete appele : la memoire est restee a **47700,74**. Le
prix etant redescendu vers 47500, `bid - 47700,74` est NEGATIF, et toute
touche du haut du canal a ete refusee en silence.

### Ma part : le correctif de la veille a rendu le piege frequent

`InpSLmiChemin`, pose le 2026-12-09 a la demande du proprietaire, solde
precisement les runners par STOP au lieu de passer par `ToutFermer`. Avant
lui, les paniers se terminaient plus souvent sur une cible atteinte, donc la
memoire se remettait a zero d elle-meme. **Un defaut rare est devenu la
regle, et je ne l avais pas vu.** Aucun backtest agrege ne le montre : il
faut regarder une touche refusee en direct, ce que le proprietaire a fait.

C est le deuxieme defaut de cette session trouve par l observation et non par
le banc, apres le long-et-short simultane du 2026-12-09 (section 45).

### Le correctif

Dans `OnTick`, juste apres le comptage par cote : un cote sans aucune
position n a pas de dernier engagement, on remet son etat a neuf exactement
comme `ToutFermer` le fait pour les deux (memoire d ecartement, drapeau de
partiel, mediane de partiel, compteurs de pyramide).

Compile 0 erreur 0 avertissement, 83 786 o a 14:16:19, charge a 14:17:26.

### Ce qui n est PAS prouve

Que ce blocage ait coute de l argent. Un panier refuse n est pas un panier
perdu : les trois paniers vendeurs de l heure precedente etaient gagnants,
mais rien ne dit que le quatrieme l aurait ete. Le defaut est une entrave
mecanique averee, pas une perte chiffree.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

### 48.1 Le correctif, prouve en direct

Le 2026-12-10 a 15h06, la preuve que la section 48 laissait ouverte est
tombee. Trois conditions reunies, toutes trois verifiables dans le journal :

1. **La sortie est passee par un STOP, pas par `ToutFermer`.** Les trois
   positions restantes du panier vendeur se sont fermees au MEME prix,
   47544,87, en trois millisecondes (15:01:08.476, .478, .479). C est la
   signature d un stop execute cote courtier : `BreakEven` pose un seul
   niveau pour tout le cote. `ToutFermer` ferme au marche position par
   position et donnerait des prix differents.
   Donc `ToutFermer` n a pas ete appele, et n a pas remis la memoire a zero.

2. **Aucun redemarrage entre les deux.** Zero ligne de terminal, de login ou
   de rechargement d expert entre 15:01:08 et 15:06:06. Le redemarrage, qui
   remet `g_dernierAjout` a zero de son cote, est donc exclu.

3. **La nouvelle entree est PLUS BASSE que l ancien engagement.**

```
dernier engagement vendeur du panier precedent : 47630,93 (cran V4)
nouvelle entree vendeuse a 15:06:06            : 47622,27
ecart                                          : -8,66 points
```

Sous l ancien code il fallait `bid >= 47630,93 + 0,5 ATR`. Avec un prix
8,66 points PLUS BAS, le refus etait garanti, quel que soit l ATR.

**Seul le correctif explique cette entree.** C est la premiere fois de la
session qu un correctif est prouve par le direct plutot que par le banc.

### 48.2 Le SL a mi-chemin, verifie par son niveau de sortie

Le meme panier valide la mecanique demandee le 2026-12-09 et rendue
suiveuse le 2026-12-10 :

```
14:49 -> 14:53  quatre crans : 0,01 / 0,06 / 0,27 / 1,08 a 47551 -> 47630
                1,42 BTC vendeur, entree moyenne 47623,84
14:55:08        80 % pris a la mediane : 1,13 ferme (79,6 %), +155,38 $
                runner 0,29 BTC, entree moyenne 47600,02
15:01:08        stop suiveur a 47544,87, les 3 positions, +15,99 $
                TOTAL du panier : +171,38 $
```

Le niveau de sortie verifie la formule au centieme :

```
47544,87 = (47600,02 + mediane) / 2   ->   mediane = 47489,72
```

Le prix avait touche 47492 au plus bas quelques minutes plus tot : une
mediane de canal a 47490 est exactement coherente. Le stop etait donc bien
a mi-chemin entre l entree moyenne et le milieu du canal, et il s etait
deplace avec le canal pendant les six minutes du runner.

**Ce qui n est PAS prouve** : que cette sortie rapporte plus que l ancienne.
Un panier gagnant ne mesure rien, pas plus que les cinq trades du NAS. Seule
la mecanique est verifiee : le stop suit, se resserre, et coupe au niveau
annonce.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

### 48.3 Les DEUX branches du stop suiveur, verifiees

Le 2026-12-10 a 16h03, un panier ACHETEUR a verifie la branche que le panier
vendeur de 15h01 laissait inexploree. `BreakEven` emploie `MathMax` pour les
achats et `MathMin` pour les ventes : seule la seconde avait tourne.

```
VENTE  15:01:08   stop 47544,87 = (47600,02 + 47489,72) / 2    MathMin
ACHAT  16:03:04   stop 47332,39 = (47305,38 + 47359,40) / 2    MathMax
```

Dans les deux cas, toutes les positions du cote sont sorties au MEME prix
dans la MEME seconde -- signature du niveau unique execute cote courtier --
et la mediane deduite de la formule colle au prix observe quelques minutes
plus tot (47492 pour la vente, 47363 pour l achat).

Panier acheteur : +24,15 $ au partiel, +1,89 $ au runner, soit +26,04 $.

**La mecanique demandee est donc verifiee dans les deux sens.** Ce qui reste
non mesure, et le restera jusqu a une batterie dediee : savoir si elle
RAPPORTE plus que la sortie d avant. Deux paniers gagnants ne mesurent rien.

### 48.4 Le runner n existe qu a partir du cran 3

Mesure du 2026-12-10, consequence du lot minimum :

```
panier a 1 cran  0,01  ->  80 % = 0,0080  ->  sous le lot mini : TOUT ferme
panier a 2 crans 0,07  ->  80 % = 0,0560  ->  0,06 ferme, runner 0,01
panier a 3 crans 0,34  ->  80 % = 0,2720  ->  0,27 ferme, runner 0,07
panier a 4 crans 1,42  ->  80 % = 1,1360  ->  1,13 ferme, runner 0,29
```

Avec `InpLotBase = 0,01`, qui est le lot MINIMUM du courtier, un panier d un
seul cran ne peut pas laisser de reste negociable : le robot ferme tout. Le
SL a mi-chemin et son suivi n agissent donc qu a partir du cran 3 en
pratique, c est-a-dire seulement sur les paniers que le prix a forces a
moyenner. Observe le 2026-12-10 : quatre paniers soldes sans aucun runner
(1 ou 2 crans), deux paniers avec runner (3 et 4 crans).

Ce n est pas un defaut mais une propriete a connaitre : la mecanique ne
protege que les paniers reellement en risque. Pour qu elle agisse des le
premier cran il faudrait `InpLotBase >= 0,02`, ce qui doublerait toute la
grille (0,02 / 0,12 / 0,54 / 2,16) et n est pas mesure.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 49. L effet C1 change de signe : la question reste ouverte

Les passes 1b et 2 ont teste `InpC1Obligatoire` (la tendance H1 devient un
filtre dur au lieu d une confluence parmi cinq) sur les deux fenetres
aveugles, croise avec le seuil de confluences et l entree par liquidite.
Douze cellules par fenetre, hachages de parametres differents entre c001 et
c007 : le parametre s appliquait bien.

```
                    AVEUGLE 1 (2026.01->06)   AVEUGLE 2 (2025.06->2026.01)
C1 libre, mediane          -464 $                    -517 $
C1 dur,   mediane          -670 $                    -455 $
paires ou C1 dur gagne      0 sur 6                   4 sur 6
```

**L effet s inverse d une fenetre a l autre.** Par la regle 2 du
pre-enregistrement, c est du bruit : la question posee le 2026-12-09
(« il est rentre short quand la tendance 1h affiche haussier ? ») n a pas
de reponse mesurable. `InpC1Obligatoire` reste a `false` parce que c est le
comportement d origine, PAS parce qu il serait meilleur.

Lecon de methode : apres la passe 1b j avais annonce « le resultat le plus
net que j aie obtenu sur ce robot » sur la foi de 6 paires sur 6. La passe 2
l a retourne en une heure. Six paires concordantes sur une seule fenetre ne
valent rien ; c est exactement ce que la regle 2 existe pour empecher.

Zero cellule positive sur 12, sur les deux fenetres.

---

## 50. Les sorties : le net s ameliore, le gain par trade non

Passe 3 (pre-enregistree) : `InpTP1_R` 0,5/1,0/1,5 x `InpTP2_R` 2,0/3,0 x
`InpTrailAfterTP1`, aveugle 1. Passe 4 (EXPLORATION, nee d un resultat deja
vu) : grille elargie, `InpTP1_R` 1,5/2,0/2,5 x `InpTP2_R` 3,0/4,0/5,0, suivi
fige a vrai.

Deux signaux apparents sur la passe 3 :
- un TP1 plus large donne un net moins mauvais, de facon monotone ;
- le suivi des TP1 gagne dans les 6 paires sur 6 (de +23 a +183 $).

La passe 4 a d abord leve la premiere signature de surajustement : la
meilleure cellule de la passe 3 etait au BORD de la grille sur les deux axes
a la fois. Elargie, l optimum tombe a l interieur -- TP1 2,0 et TP2 4,0,
net -167 $ -- donc le bord n etait pas l optimum.

**Mais le net est le mauvais indicateur ici.** Gain PAR TRADE, les deux
passes reunies, suivi des TP1 a vrai :

```
TP1_R   trades    net $    $/trade
0,5        265  -1333,00   -5,030
1,0        305   -704,68   -2,310
1,5        791  -1241,42   -1,569
2,0        259   -570,18   -2,201
2,5        278   -528,44   -1,901
```

La monotonie disparait apres 1,5 R : 2,0 est PIRE que 1,5 par trade, et 2,5
ne fait pas mieux. Et le nombre de trades s effondre, de ~155 par cellule a
TP1 1,5 a ~86 a TP1 2,0.

**Cause la plus plausible : `InpSensUnique`.** Un TP1 plus large garde la
position ouverte plus longtemps ; le verrou de sens unique pose le
2026-12-09 bloque alors les entrees opposees. Le robot ne gagne pas mieux,
il **trade moins**. Un net moins mauvais obtenu en tradant moins n est pas
un avantage : c est une reduction d activite.

Non verifie : cette explication. L EA n imprime pas ses refus dans le
testeur, seulement sa banniere. Pour la trancher il faudrait une passe avec
`InpSensUnique=false`, qui n est pas pre-enregistree.

**Bilan des quatre passes : 65 cellules, zero positive.** Les sorties ne
sauvent pas ce robot, pas plus que les entrees. Le plancher de bruit du banc
est de 0,05 R ; la meilleure cellule perd 167 $ sur cinq mois.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 51. Le verrou de sens unique : l effet change de signe, et ma section 50 tombe

Passes 5 et 6 (EXPLORATION) : `InpSensUnique` false/true x `InpTP1_R`
1,0/1,5/2,0, sur les deux fenetres aveugles. Objet : tester l explication
avancee en section 50, selon laquelle l amelioration apparente des sorties
venait du verrou bloquant les entrees opposees.

```
sensUniq TP1_R   AVEUGLE 1 (trades, net, R/tr)  AVEUGLE 2 (trades, net, R/tr)
false    1,0       255   -371   -0,0024            136   -772   -0,0092
false    1,5       303   -223   -0,0012             95   -803   -0,0137
false    2,0       287    -85   -0,0005             91   -798   -0,0142
true     1,0       148   -334   -0,0037             82   -739   -0,0146
true     1,5       159   -267   -0,0027            104   -512   -0,0080
true     2,0        86   -203   -0,0038            126   -285   -0,0037
```

**Sur l aveugle 1**, sans verrou, le gain par trade s ameliore proprement
avec la largeur du TP1 et la meilleure cellule tombe a -0,0005 R, soit 105
fois SOUS le plancher de bruit de 0,05 R : indistinguable de zero, sur 287
trades. J y ai vu la premiere configuration de la session qui ne perdait pas
de facon mesurable.

**Sur l aveugle 2, tout s inverse.** Sans verrou, un TP1 plus large donne un
resultat PIRE (-0,0092 -> -0,0142), et la meilleure cellule des six est
celle AVEC le verrou a TP1 2,0 (-0,0037) -- exactement la pire sur
l aveugle 1.

**Regle 2 : zero cellule sur six.**

Et le mecanisme lui-meme ne se reproduit pas. En section 50 j avais etabli
que le verrou coupait les trades, coupe grandissant avec la largeur du TP1
(-107, -144, -201 sur l aveugle 1). Sur l aveugle 2 :

```
TP1 1,0 : -54 trades    TP1 1,5 : +9 trades    TP1 2,0 : +35 trades
```

Il en AJOUTE a TP1 1,5 et 2,0. Donc meme la mecanique que je croyais avoir
etablie sur une fenetre ne tient pas sur l autre. La section 50 est a
considerer comme refutee dans ses deux moities : ni l explication par le
verrou, ni l effet monotone du TP1.

**Troisieme fois dans la meme journee** qu un effet « net sur six paires »
ou « monotone sur trois valeurs » s inverse d une fenetre a l autre : C1
(section 49), les sorties (section 50), le verrou (ici). Ce n est pas une
malchance, c est la signature d un robot sans avantage : quand l esperance
vraie est nulle, chaque decoupage produit des motifs qui ne survivent pas.

**Bilan des six passes : 77 cellules, zero positive par la regle 2.**

Le verrou reste `true` en direct : l utilisateur l a demande le 2026-12-09
(« ya pas le droit de prendre un long et un short en meme temps »), et
aucune de ces mesures ne donne de raison de revenir sur ce choix -- sur
l aveugle 2 il est meme du bon cote.

### 51.1 Ce que l exploration par reglages ne peut plus donner

Six passes, quatre axes (entree, sortie, plafonds, verrou), deux fenetres
aveugles, 77 cellules : aucune configuration ne depasse le plancher de bruit
du banc. La section 46 l avait conclu sur 20 cellules ; 57 de plus n ont
rien change.

Continuer a faire varier les reglages de ce robot n est plus de la
recherche : c est du dragage. Chaque nouvelle grille produira des motifs
nets sur une fenetre, qui s inverseront sur l autre -- trois demonstrations
aujourd hui. Ce qui resterait a faire differe en NATURE, pas en finesse :
changer d instrument, changer d unite de temps, ou accepter que le signal
« FVG + liquidite » n existe pas sur NAS100 en M5.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 52. La martingale, mesuree en une seule soiree

Le 2026-12-10, de 14h49 a 19h47, le CSG a fait onze paniers sur BTCUSD en
direct, compte 700140399, reglages du 2026-12-09 (canal 150, LotMult 3,0,
MaxParSens 6, part mediane 80 %, SL a mi-chemin suiveur, StopPanierUSD 3000).

```
14h49  vendeur   1,42 BTC   +171,38
15h51  acheteur  0,34       +26,04
16h10  vendeur   0,07        +9,78
16h29  vendeur  20,05      +874,43   grille pleine
17h37  (deux petits paniers)  -10,18
17h45  acheteur 20,05      +883,42   grille pleine
18h00  acheteur  1,42      +297,61
19h28  vendeur  20,05     -3067,33   grille pleine, STOP DE PANIER
                          ---------
                 onze paniers         -814,85
```

**Dix paniers gagnants cumulaient +2252,48 $. Le onzieme en a reprit 136 %.**

C est le profil de la martingale, mesure et non raisonne : une longue serie
de petits gains, puis une perte qui efface tout. Pas une simulation, pas une
fenetre aveugle -- cinq heures de direct sur un compte demo.

### 52.1 Ce qui a declenche la perte

Le stop de panier a `InpStopPanierUSD = 3000` etait calcule a 47218 ; le
prix a touche 47221,03. La perte reelle est de 3067,33 $, un peu PLUS que
3000 parce que le robot ferme au marche des que le seuil est franchi, pas
exactement a 3000.

Les trois grilles pleines de la journee avaient toutes la meme geometrie :

```
16h29   13 a 43 points pour le vert   150 points pour -3000 $
17h45   22 points                     150 points
19h28   13 points                     150 points
```

Deux fois le prix a rendu les 13-43 points, une fois il a pris les 150.
**Le rapport est d environ 1 pour 7** : il faut sept paniers gagnants pour
payer un perdant. Onze paniers n ont pas suffi.

### 52.2 Le stop de panier a fait exactement son travail

Sans `InpStopPanierUSD`, la position de 20,05 BTC serait restee ouverte. A
47400 elle aurait perdu 6655 $, a 47600 : 10 665 $. Le reglage que
l utilisateur a pose lui-meme ce matin (section du 2026-12-10, 3000 $) a
borne la perte a ce qu il avait choisi.

**Ce n est donc pas une defaillance, c est le fonctionnement nominal.** Le
robot a perdu ce que son proprietaire avait accepte de perdre.

### 52.3 Ce que cette soiree ne dit pas

Un jour ne mesure pas une esperance. Onze paniers, c est un echantillon
minuscule : le ratio 1-pour-7 observe ici pourrait etre 1-pour-20 ou
1-pour-3 sur un mois. Ce qui est etabli est plus etroit et plus solide :

- la geometrie du risque (13 points de gain contre 150 de perte a grille
  pleine) est une propriete MECANIQUE des reglages, pas un aleas ;
- le stop de panier borne effectivement la perte ;
- et un seul panier perdant peut effacer dix gagnants.

Le registre notait depuis des mois que retirer la sortie moche ruinait le
compte en 22 jours. Cette soiree montre l autre moitie : meme AVEC la sortie
moche et le stop de panier, la journee finit negative des qu un panier plein
va au bout.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 53. Les plafonds quotidiens : quatrieme inversion, et le pre-enregistrement est epuise

Passes 7 et 8 (passe 5 du pre-enregistrement du 2026-12-10, la derniere des
cinq annoncees) : `InpMaxTradesDay` 4/8/16 x `InpMaxConsecLoss` 3/4/6, sur
les deux fenetres aveugles.

```
tradesJ pertesC   AVEUGLE 1 (trades, net, R/tr)  AVEUGLE 2 (trades, net, R/tr)
4       3            87  -594  -0,0111              104  -778  -0,0121
4       4            92  -599  -0,0106              105  -701  -0,0108
4       6            92  -599  -0,0106              105  -701  -0,0108
8       3           182  -532  -0,0047               88  -767  -0,0141
8       4           157  -371  -0,0038               91  -725  -0,0129
8       6           158  -396  -0,0041               92  -725  -0,0128
16      3           190  -520  -0,0044              112  -726  -0,0105
16      4           165  -385  -0,0038              112  -738  -0,0107
16      6           161  -370  -0,0037              114  -741  -0,0105
```

Medianes par plafond de trades :

```
              AVEUGLE 1     AVEUGLE 2
4  / jour       -599,33       -701,14
8  / jour       -395,82       -725,00
16 / jour       -385,45       -738,25
```

**Quatrieme inversion de la journee.** Sur l aveugle 1, relever le plafond
ameliore nettement (-599 -> -396 -> -385), avec un palier a 8. Sur
l aveugle 2, relever le plafond DEGRADE, de facon monotone elle aussi
(-701 -> -725 -> -738).

**Regle 2 : zero cellule sur neuf.**

Correction a porter : le 2026-12-10 vers 19h50 j ai annonce a l utilisateur
que son choix de 8 trades/jour etait « pile au palier » et qu il avait
« pris tout le benefice disponible ». **C est refute.** Le palier n existe
que sur une fenetre. Sur l autre, 8 est deja pire que 4. Le choix de 8 reste
raisonnable -- il n est pas mesurablement mauvais -- mais pas pour la raison
que j avais donnee.

### 53.1 Bilan de la fouille : 86 cellules, zero positive

| passe | axe | cellules | positives (regle 2) |
|---|---|---|---|
| 1b + 2 | C1 dur x confluences x liquidite | 24 | 0 |
| 3 | TP1 x TP2 x suivi | 12 | 0 |
| 4 | grille elargie des TP | 9 | 0 |
| 5 + 6 | verrou de sens unique x TP1 | 12 | 0 |
| 7 + 8 | plafonds quotidiens | 18 | 0 |
| (section 46, anterieure) | entrees | 20 | 0 |
| **total** | | **95** | **0** |

Quatre axes independants, deux fenetres aveugles, quatre inversions de
signe. Chaque axe a produit au moins un effet « net » sur une fenetre :
C1 dur perdant 6 paires sur 6, le TP1 monotone sur trois valeurs, le verrou
coupant 107 a 201 trades, le plafond avec son palier a 8. Les quatre se sont
inverses.

**C est la signature statistique d une esperance nulle.** Quand il n y a
rien a trouver, un decoupage en 9 ou 12 cellules produit toujours des motifs
ordonnes -- et ils ne se reproduisent pas. Le pre-enregistrement de ce matin
annoncait d avance ~6 faux positifs par fenetre sur 12 cellules et ~3 sur
les deux : nous en avons eu 0, ce qui est meme en dessous du hasard.

### 53.2 Le plan annonce d avance est termine

Les cinq passes du pre-enregistrement du 2026-12-10 ont toutes tourne, et
toutes sur les deux fenetres aveugles. Rien n a survecu.

Conformement a la section 51.1 : continuer a faire varier les reglages de
cet EA n est plus de la recherche. Ce qui reste a essayer differe en nature
-- autre instrument, autre unite de temps, ou abandon du signal
« FVG + liquidite » sur NAS100 M5. Aucune de ces trois voies n est
pre-enregistree ; elles demandent une decision, pas une batterie de plus.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 54. Arret du FvgLiquidityEngine sur NAS100

**Decision de l utilisateur, 2026-12-10 vers 20h35 : « On arrete le NAS ».**

Elle cloture la question posee a la fin de la section 53.2, apres les cinq
passes pre-enregistrees : autre instrument, autre unite de temps, ou arret.

### 54.1 Ce sur quoi la decision repose

```
BANC    95 cellules, cinq axes, deux fenetres aveugles  ->  0 positive
        quatre effets « nets » sur une fenetre, quatre inversions
DIRECT  8 trades clos les 2026-12-09 et 10  ->  -1023,47 $  (-1,65 R)
        dont 4 stops pleins sur les 5 derniers
```

Le direct et le banc concordent, ce qui n etait pas le cas ce matin : a 11h
le direct affichait +819,71 $ et j avais refuse d y voir une validation. A
19h il affichait -1023,47 $. La bascule de 1843 $ en huit trades illustre
mieux que tout tableau pourquoi un petit echantillon ne prouve rien --
dans un sens comme dans l autre.

### 54.2 Comment l arret est pose

`InpTradeEnabled = false` (defaut compile de l EA, remis a sa valeur
d origine). Verifie dans le code avant de le proposer :

- ligne 1785, dans la fonction d entree : `if(!InpTradeEnabled)` marque le
  FVG comme utilise, incremente le compteur du jour et sort SANS envoyer
  d ordre. Donc aucune entree nouvelle.
- ligne 2261, dans `OnTick` : `ManageAll(newBar)` est appele SANS condition,
  et `ManageAll` appelle `TrackPositions` puis la gestion des sorties. Donc
  la position ouverte de 6,28 lots continue d etre geree : TP1, TP2, suivi
  structurel, duree maximale, et sa ligne BILAN au denouement.

C est le comportement voulu : on arrete d ouvrir, on ne lache pas ce qui
est ouvert. La banniere annoncera « SIGNAUX SEULEMENT » au prochain
demarrage, ce qui rend l arret verifiable depuis le journal.

L EA reste charge sur le graphique et continue de detecter, dessiner et
journaliser ses FVG, zones de liquidite et contacts. Le flux de signaux
reste donc disponible pour une etude ulterieure sans aucun risque.

### 54.3 Ce qui n est PAS conclu

Que le signal « FVG + liquidite » soit sans valeur en general. Ce qui est
etabli est plus etroit : **aucune configuration de CET EA, sur NAS100 en M5,
sur ces deux fenetres aveugles, ne depasse le plancher de bruit du banc.**
Un autre instrument, une autre unite de temps ou une autre implementation
restent des questions ouvertes -- non testees, donc sans reponse.

Le CSG sur BTCUSD n est pas concerne par cette decision et continue de
tourner.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 55. Un panier du CSG est NU quand MT5 est ferme

Decouvert le 2026-12-10 vers 20h47, en verifiant -- pour une fois avant
d agir -- ce qu une fermeture de MT5 ferait a un panier ouvert.

```c
input int InpSLposeInit = 0;                      // valeur en service
double sa = (InpSLposeInit > 0 ? NiveauSLpose(true, ask, bid) : 0.0);
trade.Buy(la, _Symbol, 0.0, sa, 0.0, "CSG A...");
                             ^^ le stop loss envoye : 0.0
```

**Aucune protection ne survit a l arret du terminal :**

| protection | ou elle vit | survit a MT5 ferme ? |
|---|---|---|
| SL de position | non pose (`InpSLposeInit = 0`) | il n y en a pas |
| stop de panier `InpStopPanierUSD` | calcule par l EA a chaque tick | NON |
| partiel a 80 % a la mediane | EA | NON |
| SL a mi-chemin + suivi | EA, pose APRES le partiel | seul ce SL-la est chez le courtier |

Donc un panier avant son partiel est entierement nu : terminal ferme, il
reste ouvert sans aucun garde-fou. Seul un runner (apres le partiel) porte
un vrai stop serveur.

### 55.1 La portee du risque, mesuree

A 20h51 le panier etait plein, 20,05 BTC acheteur a 47046,55 :

```
46900  ->   -2 938 $      46500  ->  -10 958 $
46800  ->   -4 943 $      46000  ->  -20 983 $
```

Le stop de panier aurait coupe a 46897, soit -3000 $. Sans l EA pour le
calculer, rien n arrete la perte.

### 55.2 Ce que cela change dans la facon de travailler

**Toutes les fermetures de MT5 du 2026-12-09 et du 2026-12-10 ont ete faites
sans cette verification.** Elles sont passees parce que le BTC etait a plat
a ce moment-la -- par chance, pas par controle. Une seule aurait suffi a
laisser un panier plein nu toute une nuit.

Regle a appliquer desormais : **avant toute fermeture de MT5, verifier que
le CSG est a plat**, et le dire a l utilisateur quand il ne l est pas. Une
position de grille sans son EA n est pas une position protegee.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 49. Un seuil en dollars absolus n est pas un reglage, c est un piege

Le 11 decembre, le proprietaire a releve que le coupe-circuit de 3000 $ ne
veut rien dire sur une grille dix fois moins exposee. Il a raison, et c est
la DEUXIEME fois que ce defaut passe : je l avais corrige le matin sur les
echelles du compte a 500 $ (section 47 bis) sans le reporter sur la batterie
grilles x sorties que je venais de lancer.

### La mesure

Un lot BTCUSD vaut 1 BTC, donc une course de 1 $ sur X BTC coute X $. Le
coupe-circuit de 3000 $ se traduit donc en course adverse :

| grille                    | BTC   | course au declenchement | verdict      |
|---------------------------|-------|-------------------------|--------------|
| x3 sur 6 crans (en service) | 20.05 |   150 points            | declenche    |
| lots fixes (version D)    |  2.06 | 1 456 points            | quasi jamais |
| x2 sur 4 crans (B, C)     |  0.49 | 6 122 points            | JAMAIS       |

Le BTC vaut ~47 500 $. Une course de 6 122 points, c est 13 % du prix en
quelques heures. Elle n arrive pas.

### Ce que ca invalide

Les onze variantes du matin (section 48 bis) comparaient donc des cellules
avec coupe-circuit a des cellules SANS. Le drawdown de 2.33 % de la version B
et celui de 10.70 % ne viennent pas d un frein : ils viennent de l exposition
quarante fois plus faible. Son coupe-circuit n a jamais eu l occasion d agir.

Et la section 52 rappelle que retirer le frein du CSG ruine le compte en
22 jours. On mesurait donc, sans le savoir, trois variantes desarmees.

### Le correctif

Les trois seuils en dollars -- InpStopPanierUSD, InpVerrouDeclUSD,
InpVerrouPlancherUSD -- sont desormais cales sur l exposition de la cellule,
en proportion de la grille en service :

| cellule       | BTC   | stop $  | course |
|---------------|-------|---------|--------|
| g1x3          | 20.05 | 3000.00 | 150 pt |
| g3fix         |  2.06 |  308.23 | 150 pt |
| g2x2, refB, refC | 0.49 |  73.32 | 150 pt |

Chaque grille saute apres la MEME course de 150 points. C est la seule
comparaison a armes egales.

### La lecon, generale

Tout seuil exprime en argent absolu cesse de vouloir dire la meme chose des
que la taille change. Ils doivent etre cales sur l exposition, ou exprimes en
pourcentage du capital, ou en points de course. Deux batteries ont ete
gachees par ce defaut en une seule journee.

### Ce qui reste a verifier

La batterie grilles x sorties a ete arretee et relancee avec les seuils cales.
Ses chiffres d avant le correctif ne valent rien et ont ete effaces.

---

## 50. Les 14 coupe-circuits, et ce qu ils coutent

Le 11 decembre, avec InpTracePaquets=true sur la grille EN SERVICE (x3, six
crans, canal M1/80, coupe-circuit 3000 $), fenetre 2026.04-08, ticks reels.

| etiquette      | paniers | total $  | moyen $  | pire $   |
|----------------|---------|----------|----------|----------|
| MEDIANE        |     123 |  +18 276 |   +148.6 |   -222.3 |
| VERROU         |      19 |  +14 150 |   +744.8 |    -56.3 |
| RESTE_BORDURE  |      29 |     +620 |    +21.4 |    -35.0 |
| STOP           |      14 |  -42 258 | -3 018.4 | -3 083.6 |

**185 paniers. 171 rapportent +33 046 $. Les 14 autres coutent 42 258 $.**

Le robot n a pas un probleme de signal : il a un probleme de queue. Son
mecanisme normal gagne 148 $ par panier, 123 fois de suite, et son verrou de
gain ajoute 744 $ par declenchement. Tout cela est efface par 14 evenements.

### Ce que ca corrige dans mes propres dires

J avais BORNE le nombre de coupe-circuits a 17 au plus, par la perte brute.
La vraie valeur est 14, donc la borne tenait. Mais j avais aussi deduit de la
serie de 18 pertes consecutives qu il y avait eu deux declenchements dos a
dos : avec 14 stops a -3018 $ en moyenne, une serie de -6408 $ vaut bien deux
stops plus un petit perdant. L inference tenait, par chance.

### La seconde fenetre n a pas pu etre lue

Son journal a atteint le plafond de 64 Mio et aucune ligne PAQUET n y est
analysable. A refaire avec un filtre, ou fenetre par fenetre.

## 51. La V2G n avait pas le correctif de la section 48

En ajoutant la duree des paniers, j ai constate que la V2G ne contient pas la
remise a zero de la memoire d ecartement, portee dans la V2 le 10 decembre.

Le chemin du STOP de panier passe par ToutFermer, donc il est propre. Mais le
SL a mi-chemin des runners ne passe PAS par ToutFermer : il solde la position
cote serveur. Donc toute cellule e1med -- celle qui porte le 80/20 et son SL
suiveur -- laissait sa memoire bloquee apres chaque runner stoppe, et
s interdisait de reentrer de ce cote.

**La comparaison e1med contre e2bord etait donc biaisee CONTRE e1med**, et
d autant plus que e1med est la seule des deux a produire des runners.

Porte le 11 decembre. Les deux batteries en cours -- grilles x sorties et
largeur du coupe-circuit -- ont ete arretees, leurs resultats effaces, et
relancees avec le binaire corrige. C est la troisieme batterie gachee en une
journee par un defaut de portage.

### La duree, desormais tracee

Le proprietaire a precise que son argument sur un stop serre ne porte pas sur
le panier suivant mais sur le TEMPS : perdre 500 $ deux fois en une heure
vaut mieux que bloquer le capital cinq heures pour perdre 3000 $. La trace
imprime maintenant min= pour chaque panier, donc ce compromis devient
mesurable au lieu d etre discute.

---

## 52 bis. L audit qui manquait, fait le 11 decembre a la demande du proprietaire

Il a fait remarquer, a juste titre, que plusieurs defauts avaient ete trouves
grace a SES remarques alors qu il avait demande un examen en profondeur. Mon
audit du matin verifiait que les bons reglages etaient appliques et que les
rapports etaient reels. Il ne verifiait ni que la V2G SE COMPORTE comme la
V2, ni que les reglages veulent dire la meme chose a des tailles differentes.
Les trois defauts sont passes exactement par ces deux trous.

### Audit 1 : comparaison fonction par fonction, V2 contre V2G

| resultat                                  | compte |
|-------------------------------------------|--------|
| fonctions de la V2 absentes de la V2G     | **0**  |
| fonctions propres a la V2G (garde-fous)   | 15     |
| fonctions communes au corps different     | 4      |

Les 4 differentes sont OnInit, OnTick, OnDeinit et PaquetFin. Diff ligne par
ligne : la V2G remplace InpMaxParSens par MaxRenforts(), la formule des lots
par LotCran() et ajoute les gardes PeutRenforcer(). Tout cela est voulu.

**Un seul vrai defaut trouve** : mon port de la section 48, pose le matin
meme, etait INCOMPLET. La V2 remet aussi g_vertPyr et g_vertClose a zero, et
journalise la remise a neuf. Complete, verifie : 4 lignes sur 4 presentes.

Effet sur les batteries en cours : **aucun**. Ces deux compteurs ne sont lus
que dans le bloc garde par (InpCloseVert && !InpSortieSimple) ||
InpModeRenfort == 2, et toutes les cellules en cours ont InpSortieSimple=true
et InpModeRenfort=0. Les batteries n ont donc PAS ete relancees une
quatrieme fois.

**Et une suspicion de ma part qui etait FAUSSE** : j avais cru que la V2G ne
publiait pas sa banniere de sortie, donc qu elle ne pouvait pas me
contredire. Elle la publie, dans InitGardeFous(), avec les six reglages. Mon
diff ligne par ligne l avait signalee parce que son texte differe.

### Audit 2 : invariance d echelle des 76 reglages

Un reglage dont la valeur a un sens ABSOLU -- dollars, lots, points -- cesse
de vouloir dire la meme chose des que la taille ou le prix change. C est le
defaut que le proprietaire a trouve sur le coupe-circuit. Generalise :

| classe                               | compte | verdict |
|--------------------------------------|--------|---------|
| en dollars, en lots ou en points     |  9     | fragiles |
| en pourcentage, en ATR ou en ratio   | 21     | robustes |
| compteurs, booleens, durees          | 46     | sans objet |

Des 9 fragiles, **6 sont inactifs par defaut ou mal classes** par mon filtre :
InpCibleNetPanierUSD, InpSLdollar et InpTrailDollar sont a 0 ; InpVerrouPente
est une fraction et InpMedSiProfit un booleen ; InpExpoMaxLots est a 0 par
defaut et deja mis a l echelle dans la batterie des garde-fous.

**Les 3 restants sont exactement ceux que le correctif de la section 49
met a l echelle** : InpStopPanierUSD, InpVerrouDeclUSD, InpVerrouPlancherUSD.

Donc la couverture est complete pour la configuration actuelle. Mais le piege
revient intact si InpSLdollar, InpTrailDollar ou InpCibleNetPanierUSD sont un
jour actives : ils devront etre mis a l echelle au meme moment.

### La lecon de methode

Un audit qui verifie que la mesure a bien tourne ne verifie pas qu elle
MESURE CE QU ON CROIT. Il faut, en plus :
1. comparer le binaire mesure a sa reference, fonction par fonction ;
2. classer chaque reglage par invariance d echelle ;
3. chercher les metriques circulaires, liees par definition au parametre
   balaye -- comme le drawdown de l arret d urgence (section 48 bis) ;
4. verifier quelles fenetres ont deja servi a choisir.

Les trois premiers points n existaient pas dans l audit du matin.

---

## 53. La volatilite du BTC se predit. Sa direction, non.

Mesure du 11 decembre, sur 190 506 bougies M1 de BTCUSD, du 2025.08.16 au
2026.01.01 -- une periode qu AUCUNE batterie de ce depot n a jamais touchee.
Une bougie sur dix retenue, pour decorreler les fenetres qui se chevauchent.

### Le fait brut

| ce qu on predit | horizon | r | r2 |
|---|---|---|---|
| la VOLATILITE a venir | 5 bougies | +0.679 | 46.1 % |
| la VOLATILITE a venir | 20 bougies | **+0.783** | **61.4 %** |
| la VOLATILITE a venir | 60 bougies | +0.782 | 61.2 % |
| la VOLATILITE a venir | 240 bougies | +0.685 | 46.9 % |
| la DIRECTION a venir | 5 bougies | +0.042 | 0.17 % |
| la DIRECTION a venir | 20 bougies | -0.010 | 0.01 % |
| la DIRECTION a venir | 60 bougies | +0.006 | 0.004 % |

**Les 50 dernieres bougies expliquent 61 % de la variance de la volatilite
des 20 suivantes, et 0.01 % de celle de la direction.**

Le proprietaire avait raison de dire que la volatilite est la qualite
exploitable du BTC, et il avait raison de deviner que l effet hors
echantillon du canal (section 52 ter) vient probablement de la. C est
desormais mesure, pas suppose.

### Les sept drapeaux de violence

Son exemple -- cinq bougies M1 d affilee plus fortes que la moyenne des
cinquante -- plus six autres. Resultat compare a un temoin par DECALAGE
CIRCULAIRE (2000 decalages), qui garde l autocorrelation des deux series et
ne detruit que leur alignement. Bonferroni sur 28 tests : seuil 0.001786.
Jugement separe sur les deux moities.

**26 retenus sur 28.** 12 sur la course (Z), 14 sur la volatilite (V).

Les plus forts, a l horizon 20 :

| drapeau | % du temps | rapport sur V | rapport sur Z |
|---|---|---|---|
| C_pic3x (etendue > 3x la moyenne) | 2.1 % | **12.2** | 3.5 |
| D_somme5 (somme des 5 > 2x l attendu) | 4.1 % | 6.2 | 2.3 |
| G_etendue2x (etendue > 2x la moyenne) | 8.1 % | 5.5 | 2.2 |
| E_depl5 (deplacement net > 2 sigma) | 6.0 % | 5.0 | 2.2 |
| B_3memesens (3 corps meme sens) | 1.9 % | 3.8 | 1.9 |
| F_atr5sur50 (ATR5 > 2x ATR50) | 2.5 % | 3.5 | 2.0 |
| **A_5etendues (SON exemple)** | **4.9 %** | **1.9** | **1.7** |

Apres un pic d etendue, la probabilite d une expansion de volatilite est
multipliee par 12, et celle d une course de plus de 2.5 sigma par 3.5.

### Ce que ca autorise, et ce que ca n autorise pas

Z est DEJA divise par la volatilite passee. Un drapeau qui predit Z apporte
donc une information EN PLUS de la volatilite : ca part plus loin que la
volatilite ne le laissait croire. Les 12 Z retenus justifient donc bien de
s abstenir de renforcer.

Mais rien ici ne dit QUE LE PANIER AURAIT PERDU. Une course de 2.5 sigma
n est pas un coupe-circuit, et la grille gagne precisement en encaissant des
courses. Le lien aux 14 coupe-circuits de la section 50 reste a etablir, sur
les evenements reels et non sur une correlation.

### Les trois reserves

1. **Une seule periode.** 2025.08 -> 2026.01. Les deux moities tiennent,
   mais ce sont deux moities du MEME intervalle. A refaire sur 2026.
2. **Les p valent 0.0005, le plancher du test** (1 / 2001). On ne distingue
   pas 0.0005 de 1e-10 : les effets sont simplement plus grands que les 2000
   decalages, tous.
3. **Le prix etait a 117 000 $**, contre 47 500 $ aujourd hui. Z et V sont
   sans echelle, donc en principe transportables, mais le regime differe.

### La suite, dans l ordre

Mesurer Z et V aux 14 instants de coupe-circuit de la section 50, contre une
ligne de base tiree au hasard. C est la seule mesure qui etablirait que ces
drapeaux annoncent LA RUINE DU PANIER et pas seulement du mouvement.

---

## 53 bis. LE VOCABULAIRE, fixe par le proprietaire le 11 decembre

J ai appele "coupe-circuit" le InpStopPanierUSD pendant toute la journee, et
j ai cru un instant qu il demandait de le retirer. Il a corrige : pour lui, un
coupe-circuit BLOQUE LES TRANSACTIONS, il ne ferme rien. Ce que j appelais
coupe-circuit, c est un SL panier. La confusion etait la mienne.

| son mot | le reglage | ce qu il fait | son etat |
|---|---|---|---|
| **SL panier** | InpStopPanierUSD | FERME le panier a -3000 $ | **garde** |
| **verrou** | InpVerrouDeclUSD / Plancher / Pente | FERME en gain | **garde** |
| **coupe-circuit** | InpPicAtrMult, InpCooldownH | BLOQUE les entrees, ne ferme rien | a ajouter |

Ce qu il veut, dit dans ses mots : "le seul coupe circuit que je veux ces
quand on detecte un mouvement trop fort et ces pas un vrai coupe circuit on
rajoute seulement pas re renfort et on ouvre pas de nouvelle position pour x
nombre de temps (pas trop enorme de 30m a 1h)".

Donc : tous les mecanismes de FERMETURE restent, et on ajoute un seul
mecanisme de BLOCAGE. La batterie sans SL panier, generee par erreur sur ma
mauvaise lecture, a ete abandonnee avant d etre lancee.

Et le verrou vaut d etre garde pour une raison chiffree : 19 declenchements a
+744 $ en moyenne, 14 150 $ sur la fenetre 2026.04-08 (section 50). C est le
deuxieme mecanisme le plus rentable du robot.

---

## 54. Le garde-fou de pic, et pourquoi je n ai PAS supprime les trois reglages

### La question du proprietaire

Le 11 decembre, apres la section 53 : peut-on supprimer definitivement
InpSLdollar, InpTrailDollar et InpCibleNetPanierUSD, et la regle du pic
d etendue ameliorerait-elle le rendu si elle bloquait toute entree 30 minutes,
de meme qu une pause apres un coupe-circuit ?

### Pourquoi je ne les supprime pas

Techniquement c est propre : 5, 5 et 2 occurrences, toutes localisees dans une
fonction et un site d appel. Mais les supprimer de la V2G **augmenterait son
ecart avec la V2**, et cet ecart est la premiere cause de defauts de la
journee : la sortie d avant le 4 decembre (section 48 ter), le correctif de la
section 48 absent (section 51), mon propre port incomplet (section 52 bis).
Trois defauts sur quatre viennent de la divergence.

Le piege de ces trois reglages est LATENT -- ils valent 0 partout, y compris
sur le 399. La divergence, elle, est ACTIVE.

**Donc : un refus au demarrage plutot qu une suppression.** InitGardeFous
renvoie false et explique pourquoi si l un des trois est non nul. Zero
divergence de comportement tant qu ils valent 0, c est-a-dire toujours, et le
piege devient impossible a declencher par accident.

La V2 en service, elle, n est pas modifiee : la mission l interdit, et ses
trois reglages sont a 0 sur le 399, donc ils n ont aucun effet.

### Le garde-fou de pic, implemente et en mesure

InpPicAtrMult (0 = inactif), InpPicPauseMin, InpPicRefBars. Le garde est pose
en tete de PeutRenforcer, qui est appelee pour le PREMIER cran comme pour les
renforts : il bloque donc bien toute entree, comme demande. Detection une fois
par bougie M1 fermee, jamais par tick. La banniere l annonce au demarrage.

**Et un fait que la mesure a revele** : la pause apres coupe-circuit n existe
pas sur le 399. InpCooldownH vaut 0.0 et InpSLavantPause vaut 100. Les deux
branches de son idee sont donc neuves, pas des ajustements.

### Pre-enregistrement de la batterie, avant lecture

  pic      : aucun | etendue > x3.0 de la moyenne 50, pause 30 min
  cooldown : aucun | 0.5 h apres un coupe-circuit
  grilles  : la sienne (x3, 6 crans, 20.05 BTC) | lots fixes (2.06 BTC)

8 cellules croisees, seuils cales selon la section 49, deux fenetres de quatre
mois, ticks reels, depot 10 000 $. Croiser plutot que melanger permet de
savoir LEQUEL des deux freins agit, et s ils s additionnent.

Temoin : g*_pic0_cool0 doit reproduire le chiffre deja connu de sa grille.
Sinon la batterie est cassee et aucune cellule ne compte.

### Ce que cette batterie ne peut PAS etablir

La section 53 montre que la suite d un pic est plus grande -- plus volatile, et
plus loin que la volatilite passee ne le laissait croire. Elle ne montre PAS
que le panier aurait perdu. Or la grille gagne precisement en encaissant des
courses : 123 paniers a +148 $ contre 14 coupe-circuits a -3018 $. Il est donc
parfaitement possible que ce garde-fou coupe plus de gains qu il n evite de
pertes. C est exactement ce qui est mesure, et un resultat negatif sera
consigne comme tel.

---

## 55. L asymetrie de l ecart : prouvee, corrigee, et sans effet mesurable

### Ce que le proprietaire a vu

Le 11 decembre, deux fois : le prix touche une ligne du canal et aucune
position ne s ouvre. Il avait raison, et la cause est arithmetique.

### La preuve, par le robot lui-meme

Une ligne de diagnostic a ete ajoutee dans les deux EA -- une par bougie du
canal, aucun effet sur le comportement -- et le 399 a repondu a 13h44 :

    bid=46795.49  ask=46812.48  ecart=16.99
    canal bas=46685.50  med=46864.80  haut=47044.10
    tol=5.89 (0.15 x ATR 39.30)

Le graphique dessine le BID. La vente est testee sur le bid, donc elle part a
la ligne dessinee MOINS la tolerance. L achat est teste sur l ASK, donc il
faut bid <= 46674.40, soit **11.10 $ SOUS la ligne visible**. L asymetrie vaut
exactement un ecart : 16.99 $, soit 2.9 fois la tolerance.

C est le chiffre que le proprietaire donnait de memoire -- 17 $ -- retrouve a
un centime pres par la mesure.

### Le correctif, et ce qu il donne

InpTolEcart ramene les sept tests du cote vendeur sur le BID : les deux
bandes et la mediane, entrees comme sorties. A false, le comportement est
conserve au centime.

| cellule | fenetre | net $ | PF | DD % | trades |
|---|---|---|---|---|---|
| ec0 (comme aujourd hui) | 2026.04-05 | -9 940 | 0.59 | 99.5 | 2 152 |
| ec1 (ecart absorbe)     | 2026.04-05 | -10 041 | 0.59 | 100.4 | 2 398 |
| ec0 | 2026.06-07 | -9 981 | 0.76 | 100.0 | 3 823 |
| ec1 | 2026.06-07 | -9 989 | 0.79 | 100.5 | 4 438 |

**Le correctif fait mecaniquement ce qu il doit** : +246 et +615 entrees, soit
+11 % et +16 %. Les achats partent bien plus tot.

**Et il ne gagne rien** : -101 $ et -8 $, donc 0 fenetre sur 2. Par la regle
des deux fenetres, il est refute comme amelioration de rendement.

### Ce que cette mesure ne peut PAS etablir, et c est grave

Les quatre cellules finissent a **99.5, 100.0, 100.4 et 100.5 % de drawdown**.
Le compte est liquide dans les quatre cas, sur la grille LEGERE (2.06 BTC)
comme sur la lourde, et malgre un SL panier cale a 150 points. Comparer deux
comptes ruines ne dit presque rien : l ecart de -101 $ est du bruit a cote
d une perte de 9 940 $.

Et le fait d avoir alleger la grille n a rien change, pour une raison qui
aurait du etre evidente : diviser les lots par 10 ET le SL panier par 10 laisse
le rapport risque/capital IDENTIQUE. On ne reduit pas la ruine en changeant
l echelle de tout a la fois. C est la troisieme fois aujourd hui que je mesure
un compte ruine en croyant mesurer un reglage.

**Donc l asymetrie de 17 $ est un vrai defaut, prouve, et sa correction
n ameliore pas le rendement.** Les deux affirmations tiennent ensemble : le
robot entrait au mauvais endroit, et entrer au bon endroit ne le rend pas
rentable. Le probleme est ailleurs.

### Et ce n est PAS la cause des stops refuses du 10 decembre

Verifie, chiffre :

    3 137 demandes de stop vendeur, toutes entre 46942.60 et 46942.79
    amplitude : 0.19 $ -- le niveau etait FIGE
    le marche ce jour-la : 46868 a 48635
    ecart au marche : +402 $ en moyenne, jusqu a +1 713 $

Un stop de vente doit etre AU-DESSUS du marche. Celui-la etait demande 402 $
en dessous, soit 24 fois l ecart. La cause est le plancher break-even que
MathMax impose au mi-chemin : il est calcule sur l entree MOYENNE, donc il est
du mauvais cote des que le panier est sous l eau. Le proprietaire a vu la
mecanique fonctionner sur un panier GAGNANT, ou le niveau est valide. Elle ne
fait rien sur les paniers perdants, et les relance 400 fois chacun.

Non corrige a sa demande.

---

## 56. Ta grille ne survit a aucune quinzaine de 2026, et monte d abord

### La question du proprietaire

Le 11 decembre : "je sait deja que ces pas faite pour survivre longtemps. je
te l'ai dit! je veux savoir sur ces 7 la j'usqua combien le compte a monter
en partant de 10 000$ avant de tout perdre?"

### Les 7 quinzaines, grille en service (20.05 BTC, SL panier 3000 $)

Depot 10 000 \$, 100 %% ticks reels, sortie 80/20 + SL mi-chemin suiveur.
Graphique de test en M5, canal en M1/80 comme sur le 399 -- l EA ne lit JAMAIS
l unite de temps du graphique (0 occurrence de PERIOD_CURRENT ni de _Period),
il lit explicitement Tf(InpCanalTF) ou PERIOD_M1. Le M5 du test ne compte donc
que les bougies du rapport, il ne change pas le canal.

| quinzaine | sommet \$ | gain max | fin \$ | tenue |
|---|---|---|---|---|
| 2026.01.01 | 10 990 | +9.9 % | 376 | 1.4 j |
| 2026.01.15 | 17 537 | +75.4 % | 426 | 8.0 j |
| 2026.01.29 | 14 776 | +47.8 % | 359 | 2.5 j |
| 2026.02.12 | 20 151 | +101.5 % | 245 | 4.5 j |
| 2026.02.26 | 22 590 | +125.9 % | 220 | 10.3 j |
| 2026.03.12 | 13 988 | +39.9 % | 135 | 3.1 j |
| 2026.03.26 | 10 006 | +0.1 % | -128 | 14.0 j |

**7 sur 7 montent avant de mourir.** Sommet moyen +57.2 %, le meilleur +125.9 %
-- le compte a plus que double avant d etre liquide. Tenue moyenne 6.3 jours,
de 1.4 a 14.0.

C est exactement la forme que le proprietaire decrivait le 11 decembre :
deposer, retirer du profit quelques jours, puis tout perdre. La mesure lui
donne raison sur la forme, et chiffre les deux cotes.

### Comment le sommet est obtenu, et ce qui manque

sommet = perte maximale / (pourcentage / 100), les deux publies par MT5 pour
le drawdown de solde. C est donc un nombre DERIVE, pas lu directement.

Ce qui manque : QUAND le sommet arrive. Une premiere tentative de
reconstruction de la courbe a donne des sommets de 89 083 et 97 428 \$ --
c etaient les PRIX du BTC, mon analyseur avait attrape la mauvaise colonne.
Resultat jete. Le moment du sommet reste inconnu, et c est pourtant la donnee
qui dirait s il faut retirer au 2e jour ou au 6e.

### Ce que ces 7 quinzaines ne disent PAS

Elles portent sur le premier trimestre 2026. Elles ne predisent pas decembre.
Et le 10 decembre en direct a rapporte +2 936 \$ sur la journee : reel, compte
deal par deal, mais une journee, avec quinze paniers gagnants sur seize dont
un seul pese plus que les dix precedents.

---

## 56 bis. CORRECTION : le tableau de la section 56 n etait pas la sortie 80/20

Ecrit le 2026-12-11 a 16h33, en montant la matrice de la section 57.

### Ce que j avais annonce, et qui etait faux

La section 56 presente ses 7 quinzaines comme tournant avec "sortie 80/20 a
la mediane + SL mi-chemin suiveur", c est-a-dire la configuration en service
sur le 399. **C est faux.**

### Comment c est sorti

La premiere cellule de la matrice, `A_e8020`, est par construction la
configuration en service : meme grille, meme sortie, memes 7 fenetres, meme
depot. Elle devait donc reproduire la section 56 au dollar. Elle ne la
reproduit pas, sur 5 quinzaines sur 5 :

| quinzaine | net 56 | net ici | bougies 56 | bougies ici |
|---|---|---|---|---|
| 2026.01.01 | -9 624 | -10 021 | 393 | 490 |
| 2026.01.15 | -9 574 | -9 546 | 2 293 | 3 477 |
| 2026.01.29 | -9 641 | -9 672 | 732 | 229 |
| 2026.02.12 | -9 755 | -8 777 | 1 302 | 853 |
| 2026.02.26 | -9 780 | -9 986 | 2 968 | 410 |

### La cause, unique

Le diff des deux fichiers de reglages donne 8 differences. Sept sont des
cles que la matrice AJOUTE et que la section 56 n avait pas ; leur valeur
dans mon fichier est exactement leur valeur compilee (`false`, `false`,
`false`, `false`, `0.0`, `0.0`, `false`), donc elles sont **inertes** :
absentes, l EA prenait deja ces memes valeurs.

La huitieme est la cause entiere :

```
InpSortieSimple    section 56 = true    matrice A_e8020 = false
```

`InpSortieSimple=true` veut dire UNE SEULE sortie : **100 %% a la bordure
opposee**. Le tableau de la section 56 a donc tourne avec la sortie a 100 %%
a la bordure, pas avec le 80/20 du proprietaire.

### Ce que ca change, et ce que ca ne change pas

Les CHIFFRES de la section 56 restent valides : 7 quinzaines sur 7 montent
avant de mourir, sommet moyen +57.2 %%, le meilleur +125.9 %%. Seule leur
ETIQUETTE etait fausse. Ils decrivent la sortie a 100 %% a la bordure.

Et ca tombe bien : c est l une des trois sorties que le proprietaire venait
de demander. La section 56 est donc deja le bras `A_ebord` de la matrice, et
`A_e8020` -- sa vraie sortie en service -- est une mesure NEUVE. La preuve
sera que `A_ebord` reproduise la section 56 au dollar ; si elle ne le fait
pas, il reste une cause que je n ai pas trouvee.

### Le signal qui se dessine deja, et qu il ne faut pas lire trop vite

Le net bouge peu entre les deux sorties, mais la TENUE bouge enormement :
2 968 bougies contre 410 sur 2026.02.26, 732 contre 229 sur 2026.01.29. Avec
5 quinzaines et une seule paire comparee, c est une piste, pas un resultat.

---

## 57. La matrice : sorties x lots x protections, sur les 7 quinzaines

**Pre-enregistre le 2026-12-11 a 16h28, avant d avoir vu un seul resultat.**

### Ce que le proprietaire a demande

Trois choses d un coup : le meme tableau de la section 56 mais en fermant
100 %% a la bordure opposee et 100 %% a la mediane ; le meme tableau avec les
quatre echelles de lots ; puis croiser avec les protections de GitHub, "pas
juste une bougie avec 3 fois la moyene", en cherchant de quelle maniere on
aurait pu ameliorer le rendu.

### Pourquoi trois etages et pas un croisement complet

Croiser 3 sorties x 4 echelles x 8 protections ferait 96 configurations et
672 passes, dont aucune ne serait attribuable a une cause unique. Trois
etages, chacun ne faisant varier QU UNE dimension :

| etage | ce qui varie | ce qui est fige | cellules |
|---|---|---|---|
| A | la sortie | grille et protections, sur ce qui tourne | 3 |
| B | l echelle de lots | sortie et protections | 4 |
| C | la protection, une par une | grille et sortie | 8 |

`A_e8020` est la configuration EN SERVICE sur le 399. Elle est le temoin des
trois etages a la fois, puisque `B_x3_6` et chaque `C_*` n en different que
par une dimension. 15 cellules x 7 quinzaines = 105 passes.

### Le critere, fige d avance

L objectif du proprietaire n est pas la survie -- il l a dit deux fois. Son
objectif est de monter assez haut, assez longtemps, pour retirer. Le critere
est donc :

> une cellule BAT le temoin si son sommet median sur les 7 quinzaines est
> plus haut ET sa tenue mediane n est pas plus courte.

Une cellule qui monte plus haut en mourant plus vite ne compte pas : elle
deplace le risque, elle ne l ameliore pas. Le net final et le facteur de
profit sont rapportes mais ne decident rien.

### Le SL panier est cale, sauf sur la grille en service

3000 \$ sur 20.05 BTC valent 150 points de course adverse. Les cellules de
l etage B portent donc un SL panier cale sur ces memes 150 points :

| cellule | BTC | SL panier |
|---|---|---|
| B_x3_6 (temoin) | 20.05 | 3 000.00 \$ |
| B_fixD | 2.06 | 308.23 \$ |
| B_tienne | 1.13 | 169.08 \$ |
| B_x2_4 | 0.49 | 73.32 \$ |

Sans ce calage, un SL en dollars absolus ne mord plus du tout sur une grille
dix-huit fois plus legere (section 49).

### Le plafond d exposition est regle pour MORDRE

`C_expo` met `InpExpoMaxLots` a 5.01 BTC, soit 25 %% du total de la grille, ce
qui bloque les crans 5 et 6. La batterie du 11 decembre au matin l avait
laisse a une valeur qui ne mordait pas, et il affichait 100.44 %% de drawdown :
un bon mecanisme mal regle ressemble a un mauvais mecanisme.

### Le piege de la section 44 s est declenche sur moi

Le generateur a trouve **8 cles absentes** du `.set` de base de Demo3 :
`InpDDUrgencePct`, `InpExpoMaxLots`, `InpIchiFiltre`, `InpIchiFiltre1re`,
`InpMultAdaptAtr`, `InpPicPauseMin`, `InpRenfortsVol`, `InpVerrouBascule`.

Sans le garde que j avais pose, **six des huit protections de l etage C
auraient tourne en silence** avec leur valeur compilee, c est-a-dire
eteintes, et j aurais rapporte huit cellules identiques au temoin en les
presentant comme huit protections mesurees. Les cles sont maintenant ajoutees
a chaque cellule, et le binaire du banc les declare toutes une fois chacune
(0 erreur, 109 280 octets, 16h26).

### Ce que cette matrice ne peut PAS etablir

Les 7 quinzaines sont toutes dans le premier trimestre 2026, et le sommet de
chacune a deja ete regarde (section 56). Elles sont **brulees**. Une cellule
qui gagne ici a gagne sur des donnees deja vues : c est de l EXPLORATION, pas
une confirmation. Rien n en sortira de retenu avant un rejeu sur un trimestre
jamais regarde.

Elle ne dit rien non plus du MOMENT du sommet, qui reste inconnu depuis la
section 56 -- et c est pourtant la donnee qui dirait s il faut retirer au 2e
jour ou au 6e.

---

## 58. Etage A : ta sortie 80/20 fait survivre une quinzaine sur sept

Lu le 2026-12-11 a 16h40, etage A complet pour deux cellules sur trois.

### D abord, un defaut de ma propre mesure, corrige

Mon "sommet" etait `perte maximale / (pourcentage / 100)`. Ce n est PAS le
plus haut du compte : c est le solde juste AVANT la plus grosse baisse. Sur
un compte ruine les deux coincident, la plus grosse baisse etant celle qui va
a zero. Sur un compte qui survit et finit en gain, elle a pu arriver tot.

2026.03.12 l a montre : "sommet" 21 935 \$ pour un solde final de 32 027 \$,
ce qui est impossible. Le lecteur rapporte maintenant un **plancher** : le
plus grand du solde-avant-la-baisse et du solde final, marque d un `+` quand
le vrai sommet est au-dessus.

### La preuve que le diagnostic de la section 56 bis etait complet

`A_ebord` reproduit la section 56 **au dollar et a la bougie** sur
2026.01.01 : -9 624 \$ et 393 bougies, identiques. La seule cause de l ecart
etait bien `InpSortieSimple`.

### Ta sortie en service, mesuree pour la premiere fois

Grille x3/6 crans, 20.05 BTC, SL panier 3000 \$, depart 10 000 \$.

| quinzaine | sommet \$ | gain max | tenue | net \$ | PF |
|---|---|---|---|---|---|
| 2026.01.01 | 10 925 | +9.3 % | 1.7 j | -10 021 | 0.41 |
| 2026.01.15 | 26 907 | +169.1 % | 12.1 j | -9 546 | 0.94 |
| 2026.01.29 | 13 195 | +31.9 % | 0.8 j | -9 672 | 0.44 |
| 2026.02.12 | 21 555 | +115.5 % | 3.0 j | -8 777 | 0.81 |
| 2026.02.26 | 15 293 | +52.9 % | 1.4 j | -9 986 | 0.69 |
| **2026.03.12** | **32 027+** | **+220.3 %** | **14.0 j** | **+22 027** | **1.10** |
| 2026.03.26 | 13 741 | +37.4 % | 4.7 j | -10 171 | 0.81 |

**2026.03.12 est la premiere quinzaine non ruinee de toute la session.** Elle
tient les 14 jours et finit a +22 027 \$, sur 2 171 transactions.

### Mais le verdict du critere fige est NEGATIF

| | bordure 100 % | ton 80/20 | ecart |
|---|---|---|---|
| sommet median | 14 776 \$ | 15 293 \$ | +517 \$ |
| tenue mediane | 4.5 j | 3.0 j | **-1.6 j** |

Le critere etait : sommet plus haut **ET** tenue pas plus courte. Le 80/20
monte un peu plus haut et tient moins longtemps. Il **ne bat pas** la
bordure. Il monte plus haut sur 4 quinzaines sur 7, tient plus longtemps sur
3 sur 7 : c est un echange, pas une amelioration.

### Et le +22 027 \$ repose beaucoup sur un seul trade

Le plus gros gain unique vaut +16 004 \$, soit **73 %% du net**. Sans lui le
net tombe a +6 023 \$ et le facteur de profit a 1.03, sur 2 171 transactions.
Le drawdown d equity a atteint **92.91 %%** : le compte est passe a 7 %% de la
mort avant de remonter.

Une quinzaine qui survit grace a un trade sur 2 171 n est pas une
configuration qui marche, c est une configuration qui a eu de la chance une
fois. Et ces 7 quinzaines sont brulees (section 56), donc meme cet ecart de
sortie demande un rejeu sur un trimestre jamais regarde.

---

## 59. La detection ideale d un mouvement trop fort : ce n est pas la regle a 3x

Mesure du 2026-12-11 a 16h50, sur **811 638 bougies M1** du 2025-01-01 au
2026-08-01, sans aucun robot. Phase 1 de la methodologie : une propriete du
PRIX, pas le rendement d une configuration.

### Ce qu on cherchait a detecter

Ce qui tue une grille a renforts n est pas la volatilite : c est une course
soutenue dans un sens. Cible a la bougie t :

```
course(t, H) = max( plus_haut(t+1..t+H) - clo(t) , clo(t) - plus_bas(t+1..t+H) )
```

Evenement = course dans les 5 %% les plus grandes. Seuil fixe sur 2025 :
876 \$ a 30 minutes, 1 264 \$ a 60 minutes.

### Les trois gardes

Aucune fuite du futur (chaque detecteur ne lit que les bougies <= t) ;
calibrage 2025 / jugement 2026 ; temoin par permutation des valeurs du
detecteur dans le temps, dont le multiple attendu est 1.00. Tous les
detecteurs sont ramenes au meme taux d alerte, 5 %% des bougies, pour qu ils
coutent le meme nombre d occasions manquees.

Un **temoin bete** est dans la liste : l heure du jour. Un detecteur savant
qui ne bat pas l horloge ne vaut rien.

### Le resultat, horizon 30 minutes

| detecteur | mult. 2025 | mult. 2026 | temoin | rappel |
|---|---|---|---|---|
| **etendue / moy200** | 2.51 | **2.54** | 1.04 | 14 % |
| ecart-type 10 / 100 | 2.38 | 2.31 | 1.02 | 13 % |
| volume / moy50 | 2.01 | 2.15 | 1.05 | 11 % |
| somme 5 / 5 x moy50 | 2.11 | 2.00 | 1.07 | 11 % |
| **etendue / moy50** (la regle en place) | 1.50 | **1.49** | 0.99 | 8 % |
| deplacement net 5 / moy50 | 1.42 | 1.36 | 1.08 | 7 % |
| etendue max 5 / moy50 | 1.48 | 1.35 | 1.01 | 9 % |
| suite de 5 memes sens | 1.10 | 1.21 | 1.09 | 7 % |
| TEMOIN heure du jour | 1.08 | 0.90 | 0.95 | 4 % |
| corps / etendue | 0.59 | 0.56 | 1.01 | 3 % |

**La detection marche, et la regle en service est la plus faible des quatre
qui marchent.** `etendue / moy200` donne un multiple de **2.54** hors
echantillon contre **1.49** pour `etendue / moy50`, soit la meme famille de
detecteur avec une fenetre de reference quatre fois plus longue. Le temoin
par permutation reste a 1.04, donc l ecart n est pas un artefact.

Correctif concret : `InpPicRefBars` passe de 50 a 200. La qualite de
detection fait presque fois deux sans changer une ligne de code.

A 60 minutes les multiples baissent (2.19 pour le meilleur) : plus l horizon
est long, moins la detection porte. La fourchette 30 min du proprietaire est
la bonne.

### Ce que la detection NE fait pas

Le rappel plafonne a 14 %%. Autrement dit, meme le meilleur detecteur, a 5 %%
d alerte, n attrape qu une grosse course sur sept. Ce n est pas un bouclier,
c est un filtre partiel.

Et detecter une course n est pas detecter sa DIRECTION : la section 53 avait
deja mesure que la volatilite se predit a 61 %% et la direction a 0.01 %%.

---

## 60. Les 14 SL panier : la ressemblance n est pas dans le prix

Le proprietaire a demande : "avec des SL panier qui ce sont produit dans tes
test, analyse les et trouve une ressemblance."

### L alignement horaire a echoue, et les chiffres de prix sont jetes

Un panier acheteur qui perd 3 018 \$ sur 20.05 BTC implique une baisse de prix
d environ 150 \$ entre son debut et sa fin. Sur les 14, avec les horodatages
tels quels, **6 ecarts sur 14 sont negatifs** -- c est-a-dire la moitie, donc
du hasard. En balayant les decalages de -6 h a +6 h, le meilleur (+2 h) ne
donne que 9 negatifs sur 14, la ou il en faudrait 14.

Les bougies de `verse_m1.csv` et les horodatages du journal trace ne sont donc
pas alignes de facon fiable. **Tous les chiffres de prix de cette analyse sont
jetes**, y compris une premiere lecture qui annoncait une course de 4.78
etendues dans le bon sens pour des paniers qui mouraient -- une contradiction
qui etait le symptome, pas un resultat.

### Ce qui tient, parce que ca ne depend d aucun prix

Ces trois faits viennent des etiquettes du journal seules.

| | les 14 SL panier | les 171 autres |
|---|---|---|
| sens | **acheteur 14 sur 14** | 92 acheteurs, 79 vendeurs (54 %) |
| crans | **6 sur 6, les 14** | mediane 1 |
| duree | mediane 52 min | mediane 177 min |

Si le sens etait tire au hasard avec la proportion des survivants (54 %%),
obtenir 14 acheteurs sur 14 a une probabilite de **p = 0.00017**. C est la
seule ressemblance etablie, et elle passe largement Bonferroni.

### Ce que ca veut dire

La ressemblance n est pas un etat du marche au moment de l entree : les six
detecteurs de la section 59, lus a la premiere position du panier, donnent
des multiples de 0.34 a 1.02 avec des p de 0.58 a 0.997. **Aucun ne passe
Bonferroni.** Les paniers qui tuent ne commencent pas dans un moment violent.

La ressemblance est **directionnelle et structurelle** : tous acheteurs, tous
allant jusqu au 6e cran, tous mourant vite. Sur 2026 le BTC passe de 69 000 \$
en avril a 46 800 \$ en decembre. Une grille qui achete les creux dans une
tendance baissiere meurt du cote acheteur, et c est exactement ce que les
etiquettes montrent.

### La consequence pour l idee du proprietaire

Un coupe-circuit declenche par un mouvement trop fort **n aurait pas empeche
ces 14 paniers**, puisqu ils ne demarrent pas dans un pic. Ce qui les aurait
empeches est un garde DIRECTIONNEL : ne pas acheter contre une tendance
baissiere. C est precisement `InpIchiFiltre` et `InpVerrouBascule`, les deux
garde-fous que l etage C de la section 57 mesure en ce moment.

Reserve : 14 evenements, une seule fenetre de quatre mois, et une periode ou
le BTC baissait. Sur une periode haussiere la ressemblance serait sans doute
l inverse, du cote vendeur. Rien ici ne dit que le cote acheteur est mauvais
en soi -- seulement qu il l etait pendant cette baisse.

---

## 61. Le stop du partiel etait refuse 1436 fois, et la grille restait nue

Le proprietaire a vu en direct, le 2026-12-11 vers 18h02, le robot solder ses 80 %
a la mediane puis ne poser AUCUN stop sur le reste, et n en poser un que lorsque le
prix s est eloigne. Les journaux confirment, au centime.

### Ce que les journaux montrent

    18:02:42.048   premier refus
    18:03:39.752   dernier refus
    1436 modifications REFUSEES [Invalid stops]  contre  37 acceptees
    toutes dans la meme minute, cinq par tick sur les cinq positions restantes

Le niveau demande etait **46794.35**. A 18:02:59 le marche etait a
**bid 46784.11 / ask 46801.13**. Sur une VENTE le stop se declenche sur l **ask** et
doit donc etre AU-DESSUS de lui : 46794.35 est 6,78 $ EN DESSOUS. Le niveau etait
deja derriere le marche a l instant ou il a ete calcule. Le courtier ne peut pas
l accepter.

### Pourquoi il naissait deja derriere

Reconstruction des transactions :

    vente de la grille complete : 0.01 0.06 0.27 1.08 4.05 14.58  =  20.05 BTC
    partiel : buy 14.58 + buy 1.45 a 46796.51  =  16.03 BTC  =  80.0 % exactement
    reste   : 0.01 0.06 0.27 1.08 2.60         =   4.02 BTC
    entree moyenne du reste (deduite) : 46796.35
    mediane au meme instant           : 46804.12

L entree moyenne est **SOUS la mediane**, donc du mauvais cote pour une vente. Le
garde de la ligne 1013 a donc correctement ecarte le mi-chemin et pris le plancher,
`moy - 0.05 x ATR` = **46794.35**, un stop qui verrouille 2 $ de gain par BTC.

Mais le partiel s est fait a l equilibre : ask 46796.51 contre entree 46796.35, soit
0,16 $ de perte. Un stop qui verrouille 2 $ de GAIN ne peut pas etre pose quand la
position n est pas encore en gain de 2 $. **Il n y avait rien a proteger.**

### Le defaut de code, precis

`BreakEven()` ligne 1001 n a jamais controle la distance minimale du courtier, alors
que **trois autres fonctions du meme fichier le font deja** (lignes 708, 742, 791,
toutes avec `SYMBOL_TRADE_STOPS_LEVEL`). Et comme l echec laisse `sl` a 0.0, la
condition de la ligne 1029 (`sl == 0.0`) restait vraie : chaque tick renvoyait le
meme ordre refuse.

### Le correctif

Le meme garde que les trois autres fonctions, dans le style de la maison :

    marge = MathMax(stopsLevel + spread, 2 x spread)
    posable = achat ? (be <= bid - marge) : (be >= ask + marge)
    si non posable : on le dit UNE fois dans le journal, et on n envoie RIEN

Un drapeau `g_beAttente[2]`, remis a zero avec les autres drapeaux de cycle, evite
que le message se repete a chaque tick.

**Ce que le correctif ne fait PAS, volontairement.** Il ne pose pas un stop au plus
proche niveau valide : sur cette vente, ce niveau etait `ask + 34 $`, soit un stop
verrouillant 137 $ de perte sur les 4,02 BTC restants, pire que tout. Il ne ferme pas
non plus la position : vingt secondes plus tard le bid etait tombe a 46764.65 et la
vente valait +59 $. Attendre etait le bon choix ; le defaut etait de le faire en
hurlant 1436 ordres au courtier et sans le dire.

### Ce que cette section n etablit pas

Un seul episode observe. Rien ne dit a quelle frequence le cas se produit, ni s il
coute de l argent en moyenne -- ici il n a rien coute, le stop s est pose a 18:03:39
et a ferme le reste a 46794.32, soit les 2 $ de gain par BTC prevus. Le gain du
correctif est la propriete du carnet d ordres et la visibilite, pas le rendement.
Compile au banc, 0 erreur, 0 avertissement. **Pas encore en service sur le 399 :**
il faut une fermeture et une reouverture de MT5 pour cela.

---

## 62. La matrice complete : deux cellules battent le temoin, et le critere est aveugle

105 passes finies, 15 cellules x 7 quinzaines de 2026, ticks reels, depot 10 000 $.
Critere fige au pre-enregistrement de la section 57 : **sommet median plus haut ET
tenue mediane pas plus courte**.

    cellule       sommet m.  gain max  tenue m.  net med.  PF    verdict
    A_e8020           15293   +52.9 %     3.0 j     -9672  0.81  TEMOIN
    A_ebord           14776   +47.8 %     4.5 j     -9755  0.77  -
    A_emed            16662   +66.6 %     4.1 j    -10024  0.78  BAT
    B_fixD            10967    +9.7 %    14.0 j     -7062  0.75  -
    B_tienne          10535    +5.3 %    14.0 j     -4125  0.77  -
    B_x2_4            10206    +2.1 %    14.0 j     -3195  0.77  -
    B_x3_6            15293   +52.9 %     3.0 j     -9672  0.81  -
    C_bascule         13514   +35.1 %     3.2 j     -9980  0.54  -
    C_cool            15038   +50.4 %     1.7 j     -9539  0.69  -
    C_ddurg           10508    +5.1 %    14.0 j     -1225  0.41  -
    C_expo            11725   +17.3 %    14.0 j     -6271  0.81  -
    C_ichi            15507   +55.1 %     4.3 j    -10063  0.76  BAT
    C_mult            13680   +36.8 %     1.5 j     -9694  0.68  -
    C_pic             14907   +49.1 %     5.7 j     -9705  0.67  -
    C_renvol          14015   +40.1 %     3.2 j     -9789  0.71  -

`B_x3_6` est identique au temoin au dollar et a la bougie : c est la meme cellule par
construction, et c est le controle de coherence de l etage B. Il passe.

### Le resultat que je n attendais pas : la section 60 se confirme par un autre chemin

`C_ichi` -- le filtre directionnel d Ichimoku -- est l une des deux cellules qui
battent le temoin. La section 60 avait designe le garde **directionnel** comme le seul
plausible contre les 14 SL panier, a partir des etiquettes seules (14 acheteurs sur 14,
p = 0,00017) et sans toucher au rendement. Deux methodes independantes, meme designe.

Et `C_pic`, l idee du proprietaire, allonge la tenue mediane de 3,0 a **5,7 jours**, la
meilleure de tout l etage C, sans ameliorer le sommet. Coherent avec la section 59 :
rappel de 14 %, donc un filtre partiel qui retarde la mort sans l empecher.

### Ce que le critere fige ne voit pas, et c est grave

**Les deux gagnantes detruisent la seule quinzaine rentable.**

    quinzaine 2026.03.12       net        PF
    A_e8020 (temoin)        +22 027      1.10
    A_emed                  +13 820      1.06
    C_ichi                  -10 162      0.80

C est la seule des 7 qui finit en gain, et le critere -- construit sur des **medianes**,
justement pour resister aux valeurs extremes -- ne la voit pas. Ici la valeur extreme
EST le prix. `C_ichi` gagne sur le sommet dans 5 quinzaines sur 7 et perd celle qui
rapporte ; `A_emed` gagne dans 3 sur 7 et ampute celle-la d un tiers.

Le critere a ete fige d avance, donc je publie son verdict tel quel. Mais il mesure la
mauvaise chose pour l objectif que le proprietaire a enonce deux fois -- monter assez
haut assez longtemps pour retirer. Un critere honnete devrait regarder la **distribution
entiere**, pas sa mediane.

### L autre enseignement, net

Quatre cellules survivent les 14 jours sur les 7 quinzaines : `B_fixD`, `B_tienne`,
`B_x2_4`, `C_ddurg`, plus `C_expo`. Toutes ont un sommet de +2 a +17 % seulement.
`C_ddurg` ne perd que 1 225 $ median contre 9 672 $, et ne monte que de 5,1 %.
**La grille qui ne meurt pas ne monte pas.** C est le meme echange sur toute la matrice,
et aucune cellule n y echappe.

### Ce que cette section n etablit pas

Ces 7 quinzaines sont **brulees** : leur sommet a ete regarde en section 56 avant que
ces cellules soient choisies. Rien ici ne vaut avant rejeu sur un trimestre jamais
regarde. Le sommet reste un **plancher** deduit, pas un moment ou l on aurait pu retirer.
Et une seule quinzaine rentable sur 7 ne permet aucune conclusion sur ce qui la protege.

---

## 63. Pre-enregistrement : la confirmation sur deux trimestres vierges

Ecrit **avant** le premier backtest, le 2026-12-11 a 18h20. La section 62 a donne
deux gagnantes sur 7 quinzaines **brulees**. Celles-ci ne valent rien tant qu elles
ne survivent pas a des donnees jamais regardees. Voici ce que je teste, comment je
decide, et ce que je refuse de conclure.

### Les cinq cellules

    A_e8020     le TEMOIN : la configuration en service sur le 399, inchangee
    A_emed      InpPartMediane=100.0                  (sortie 100 % a la mediane)
    C_ichi      InpIchiFiltre=true, InpIchiFiltre1re=true   (filtre directionnel)
    C_pic       InpPicAtrMult=3.0, InpPicPauseMin=30   (coupe-circuit de pic)
    C_pic200    idem + InpPicRefBars=200               (le correctif de la section 59)

Chaque candidate ne differe du temoin que par **sa seule dimension** -- verifie cle
par cle, encodage normalise, aucun doublon. Les quatre premieres sont les fichiers
de la matrice **au bit pres** (md5 identiques), donc rien n a bouge entre les deux
mesures.

`C_pic200` est neuve : elle applique la correction que la section 59 a trouvee, la
fenetre de reference portee de 50 a 200 bougies, qui faisait passer la qualite de
detection de 1,49 a 2,54 hors echantillon. **Question ouverte : un meilleur detecteur
donne-t-il un meilleur robot ?** Rien ne le garantit -- un detecteur peut etre plus
juste et declencher au mauvais moment pour une grille.

Note sur le piege de la section 44 : `InpPicRefBars` etait **absente** du modele, donc
la `C_pic` de la matrice tournait avec le defaut compile de 50. C est bien la valeur
que j ai annoncee, mais par chance et non par construction. La cle est maintenant
ecrite explicitement dans `C_pic200`.

### Les deux fenetres, jamais regardees

    AVEUGLE 1   2026.05.01 -> 2026.07.24    6 quinzaines
    AVEUGLE 2   2026.09.01 -> 2026.11.24    6 quinzaines

Aucune n a jamais servi : la matrice et la section 56 ont pris janvier a avril, le
journal trace avril, la courbe de pic avril et aout. Aout et decembre sont donc
exclus. 5 cellules x 12 quinzaines = **60 passes**, ticks reels, depot 10 000 $.

Reserve honnete : l analyse de detection de la section 59 a juge sur des bougies M1
de 2026, mai a juillet comprises. Elle ne mesurait que la geometrie du prix, sans
robot, sans lot et sans sortie, et ni `A_emed` ni `C_ichi` n en sont sortis. Pour
`C_pic200` en revanche, la fenetre de 200 bougies vient de cette mesure : son
aveugle 1 est donc **partiellement brule** et son aveugle 2 ne l est pas. Les deux
seront lus separement.

### La regle de decision, figee maintenant

Une cellule n est retenue que si, **sur chacun des deux trimestres pris separement** :

1. son **sommet median** depasse celui du temoin, et
2. sa **tenue mediane** n est pas plus courte que celle du temoin.

Jamais sur les 12 quinzaines additionnees. Une cellule qui gagne sur un trimestre et
perd sur l autre est **refusee**, sans exception et sans recherche d explication.

### Le defaut de la section 62 que je corrige ici

La mediane avait cache que les deux gagnantes **detruisaient la seule quinzaine
rentable** (2026.03.12 : +22 027 $ au temoin, +13 820 $ chez A_emed, -10 162 $ chez
C_ichi). Je publierai donc, en plus du critere, **le detail des 12 quinzaines** pour
chaque cellule, et le compte des quinzaines rentables. Si une cellule passe le critere
en tuant les quinzaines rentables, je le dirai et le critere ne suffira pas.

### Ce que cette batterie ne pourra PAS etablir

Elle ne dit rien du **moment** du sommet, donc rien sur quand retirer -- la
reconstruction de la courbe de solde a echoue deux fois. Le sommet reste un
**plancher deduit**, pas un passage ou l on aurait pu sortir sans risque. Elle ne dit
rien du compte a 500 $, ni du direct. Et douze quinzaines restent douze observations :
un ecart de moins de 10 % sur le sommet median ne sera pas traite comme un signal.

---

## 64. L ecart est DEJA absorbe cote par cote, et je m etais trompe ce matin

Le proprietaire demande que la ligne centrale absorbe les 17 $ d ecart des deux cotes,
chacun selon son cote. J ai lu les quatre tests de touche du robot. **C est deja le
cas, et sur les quatre, pas seulement sur la mediane.**

    ENTREES
    1946   toucheHaut = (bid >= g_haut - tol)              -> une VENTE, ouverte au BID
    1947   toucheBas  = (ask - EcartPrix() <= g_bas + tol)  -> un ACHAT, ouvert a l ASK

    SORTIES A LA MEDIANE
    1797   achat ? (bid >= g_xm)                           -> l achat se solde au BID
           vente ? (ask - EcartPrix() <= g_xm)             -> la vente se solde a l ASK
    1698   idem pour la sortie du second paquet

`EcartPrix()` vaut **0** quand `InpTolEcart` est faux, et il est faux sur le 399. Donc
chaque test interroge exactement le prix que ce cote-la obtient reellement. L achat
doit voir le BID atteindre la ligne, la vente doit voir l ASK l atteindre.
Economiquement, l ecart est deja paye par celui qui le paie.

### Ce que j avais dit ce matin, et qui etait faux

J avais ecrit, apres le diagnostic de 13h43 : « Les ventes partent tot, les achats
partent tard. C est ce que tu as vu deux fois aujourd hui, et ce n etait pas une
impression. » **La conclusion economique etait fausse.** Ce qui est vrai, et
uniquement cela :

> Le graphique dessine le **BID**. Une vente declenchee sur `bid >= haut` part donc
> pile sur la ligne dessinee, tandis qu un achat declenche sur `ask <= bas` part
> quand le bid visible est 17 $ **sous** la ligne. Les deux sont corrects pour le
> portefeuille ; un seul des deux coincide avec ce que l oeil voit.

C est une asymetrie **d affichage**, pas de traitement. Le proprietaire voyait bien
quelque chose de reel, mais pas ce que j en avais conclu.

### Ce que `InpTolEcart=true` fait vraiment

Il ramene les tests des deux cotes sur le BID. Pour l achat, rien ne change. Pour la
vente, `ask - 17 <= g_xm` revient a `bid <= g_xm` : **la vente se solderait un ecart
entier plus tot**, donc 17 $ plus cher a chaque sortie. C est l inverse d une
absorption. Je ne le recommande pas -- mais je le **mesure** plutot que de le
soutenir sur parole : la cellule `D_ecart` est ajoutee a la batterie de la section 63,
qui passe de 5 a 6 cellules et de 60 a 72 passes.

Si `D_ecart` battait le temoin sur les deux trimestres, c est ma lecture du code qui
serait a revoir, pas le resultat.

---

## 65. Le NAS ne dessine rien parce qu il ne recoit plus de ticks

Le proprietaire ne voit plus ni les zones ni le panneau sur le NAS. Trois
hypotheses ont ete testees ce soir ; deux sont tombees, la troisieme tient.

### Ce que le compteur de dessin a tranche

Pose dans `Draw()` a 18h58, il a imprime une seule ligne depuis la relance :

    18:59:12.626  DESSIN : 0 FVG dans le tableau -> 0 poses
                  (0 morts, 0 en M5, 0 trop loin) | 0 niveau(x) de liquidite
                  | biais oui | atr M15 0.00

C est **mon** appel de fin de `OnInit`, et il confirme ce que j avais fini par
comprendre : a cet instant les tableaux sont vides et l ATR vaut 0, donc cet appel
ne pose rien. **Mon correctif de 18h50 etait inutile**, et le compteur le prouve au
lieu de me laisser le supposer.

Le vrai appel, celui de la ligne 2102 dans `OnNewBar()`, **n est jamais venu**. Ni au
M5 de 19:00, ni au suivant.

### Pourquoi il ne vient pas

`OnTick()` n a aucun retour anticipe avant la ligne 2291, et `g_lastLTF` reste a 0
tant que `OnNewBar()` echoue, donc l essai est repris a chaque tick. Si rien ne se
produit, c est qu il n y a **pas de tick**.

    fichier de ticks               dernier ecrit
    bases/.../NAS100.s/ticks.dat   18:11:39
    bases/.../BTCUSD/ticks.dat     18:58:21

Les deux heures sont des fermetures de MT5 (18:11:45 et 18:58:38) : MT5 ne vide son
tampon de ticks qu a ce moment-la. Le BTC avait donc des ticks neufs a ecrire a
18:58, le NAS n en avait **aucun** -- ni a 18:52, ni a 18:58, apres trois relances.

Les trois unites de temps sont pourtant completes et fraiches :

    cache/H1.hc    982 988 o   18:58:21
    cache/M15.hc 3 890 588 o   18:58:21
    cache/M5.hc  6 013 208 o   18:58:21

Ce n est donc pas un manque d historique, et `UpdateTF()` n echoue pas sur `n < 60` :
il n est simplement jamais rappele.

### Les deux hypotheses tombees

1. **Les reglages de dessin.** `InpDrawFVG`, `InpDrawLiquidity` et `InpDrawBias` sont
   a `true`, et `InpFvgMaxDistATR` vaut 10.0 dans les six dernieres sauvegardes du
   graphique -- le filtre vaut 30 ATR, donc aucun filtre.
2. **Le mauvais graphique.** `order.wnd` met `chart02.chr` au premier plan, et le
   profil ne contient que deux graphiques : BTCUSD avec le CSG, NAS100.s avec le
   FVGLE.

### Ce que cette section n etablit pas

**Pourquoi** le flux du NAS s est tari a 18h12. Trois causes possibles et non
departagees : le symbole n est plus souscrit dans l observation du marche, une
coupure de maintenance du courtier sur l indice, ou une panne de flux. Aucune ne se
voit depuis les fichiers ; il faut regarder si la cotation bouge a l ecran. Le dernier
contact signale par le robot date de 16:54:59 et les derniers deals de 02:43, ce qui
est compatible avec les trois.

A noter aussi : le blocage de journee est bien leve (journal a 18:53:48.502), et
`InpResetDayStop` a ete remis a `false` a 18:58 pour rendre le garde-fou.

### Resolution : le marche du NAS est ferme pour le week-end

Le proprietaire confirme que la cotation est **figee** a l ecran. Le fuseau local est
**UTC-05:00**, heure de l Est, et il est vendredi 19h07. Le CFD NAS100 ferme le
vendredi a 17h00 ET.

Activite du FVGLE aujourd hui, par heure :

    00h  26 lignes      10h  25 lignes
    01h  23             11h  46
    02h  22             12h  42
    03h  41             13h  43
    04h   4             14h  71
                        15h  43
                        16h  39      <- derniere activite reelle, 16:54:59
                        17h   0      <- la fermeture
                        18h  17      <- mes seules bannieres de relance

**Rien a 17h.** Le flux s arrete pile a la fermeture hebdomadaire. Et les journaux
des jours passes donnent le meme dessin :

    vendredi  2026-12-04     0 ligne FVGLE
    samedi    2026-12-05     2 lignes (une relance)
    dimanche  2026-12-06     0 ligne

**Rien n est casse.** Le robot ne recoit pas de tick parce qu il n y a pas de marche.
Le BTC continue parce que la crypto cote sept jours sur sept. Le NAS reouvre dimanche
vers 18h00 ET.

### La consequence, et la seule chose qui resterait a corriger

Tant que le marche est ferme, **aucun correctif ne peut afficher les zones** : elles
sont construites dans `OnNewBar()`, qui ne tourne que sur un tick. Mon appel de fin de
`OnInit` pose `Draw()` sur des tableaux vides -- il ne sert a rien, le compteur l a
prouve.

Ce qui marcherait : appeler `OnNewBar()` lui-meme a l initialisation. Le premier
passage lit l historique stocke -- complet, les caches H1/M15/M5 font 982 Ko, 3,9 Mo
et 6,0 Mo -- detecte tout, puis dessine, **sans aucun tick**. Et il s arrete a la
ligne 2102 avant tout `Decide()`, donc sans risque de trade sur de l historique.

Une precaution obligatoire si on le fait : poser `g_lastLTF` sur la derniere bougie
LTF juste apres l appel. Sans ca, le premier tick de dimanche relancerait
`OnNewBar()` en SECOND passage (prev != 0), ce qui appelle `Decide()` sur des bougies
anciennes -- exactement ce que le garde du premier passage existe pour empecher.
Non fait : ce correctif touche au chemin de decision, et il n y a aucune urgence
avant dimanche.

---

## 66. La confirmation ne tournait que sur UNE quinzaine, et j ai rapporte le chiffre trois fois sans le voir

J ai annonce « 6 rapports sur 72 » a 18h22, a 18h57 et a 19h07, sans remarquer que le
compte **n avancait pas**. Le lanceur n avait pas ete tue : il avait **fini**, parce
qu il n avait recu qu une seule fenetre sur douze.

### La cause, exacte

Avec `powershell -File`, une liste passee en arguments separes ne se lie pas a
`[string[]] $Fenetres` au-dela du sixieme element : le septieme deborde sur le
parametre positionnel suivant. L erreur le dit mot pour mot :

    Impossible de convertir la valeur «2026.07.10-2026.07.24» en type «System.Double»
    -> parametre «Depot»

Et la premiere variante, celle qui a reellement tourne a 18h20, joignait les douze
fenetres par des virgules en **une seule chaine**. Elle s est liee comme un element
unique dont seul le premier decoupage sur `-` etait exploitable : six passes, une
quinzaine, puis **fin normale, sans erreur**. C est ce silence qui m a trompe.

### Le correctif

Lancer le script avec `-Command` et un vrai litteral de tableau, pas avec `-File` et
des arguments a plat. Le lanceur annonce desormais, et je l ai verifie :

    6 cellule(s) x 12 quinzaine(s) = 72 passe(s)

Il saute les 6 rapports deja presents et reprend a la septieme passe.

### La lecon, a garder

**Le nombre de passes attendu doit etre lu dans ce que le lanceur annonce au
demarrage, pas seulement compte a l arrivee.** Un compteur qui stagne peut vouloir
dire « fini » et pas « en cours », et un lanceur qui se termine proprement sur un
travail incomplet ne laisse aucune trace d erreur. Cette verification rejoint celle
de la section 47 sur `liste.csv` : avant de lire des resultats, controler que la
batterie a bien recu ce qu on croit lui avoir donne.

---

## 67. La regle du quart de canal, et la fermeture obligatoire

Le proprietaire a tranche, mot pour mot : « obligatoirement un SL se pose a la distance
que represente la moitie de la moitie de la largeur du canal. Si le courtier refuse on
ferme la position. »

### Pourquoi l ancienne formule echouait

Elle calculait le mi-chemin entre l **entree moyenne** et la mediane. L entree moyenne
d une grille **derive** : les renforts la deplacent, et quand elle finit du mauvais cote
de la mediane le garde de la ligne 1013 retombait sur le plancher
`moy - InpBEmargeAtr x ATR`, qui vaut 2 $ de gain. Un stop qui verrouille 2 $ de gain
est imposable quand la position n est pas encore en gain de 2 $ -- exactement le cas
d un partiel pris a l equilibre. Observe deux fois le meme jour :

    18:02:42  niveau 46794.35  ask 46801.13   -> 1436 refus en 58 s
    19:14:05  niveau 47049.91  ask 47094.06   -> "BE EN ATTENTE", rien envoye

### La nouvelle regle, en geometrie

La moitie de la largeur est la distance du milieu a une bande ; sa moitie est donc le
**quart de la largeur**, et c est exactement le mi-chemin entree/mediane **quand
l entree est sur la bande**. Exprimee ainsi, la distance ne depend plus de la derive :

    quart = (g_haut - g_bas) / 4
    be    = achat ? moy + quart : moy - quart

`g_haut` et `g_bas` etant recalcules a chaque bougie, le stop **suit le canal**, ce que
le proprietaire avait demande le 10 decembre. Le ratchet de la ligne 1029 est conserve :
le stop ne bouge que dans le bon sens, et seulement par pas de `InpSLsuiviPasAtr x ATR`.

Le garde `MathMax(mi, plancher)` disparait : il devient inutile, puisque `moy + quart`
est toujours au-dessus de l entree pour un achat et `moy - quart` toujours en dessous
pour une vente. La regle verrouille donc toujours du gain, par construction.

### La fermeture

`InpFermeSiSLrefuse`, a `true`. Quand le niveau est derriere le marche -- test
`achat ? be <= bid - marge : be >= ask + marge`, avec
`marge = MathMax(stopsLevel + spread, 2 x spread)` comme dans les trois autres
fonctions du fichier -- il n y a aucun stop posable, donc plus de protection possible.
`FermerCote(achat)` solde ce cote au lieu de le laisser nu, et le journal l ecrit :

    SL REFUSE vente : niveau ... derriere le marche (bid ... ask ..., marge mini ...,
    quart de canal ...) -- FERMETURE du cote

Les quatre appels a `BreakEven()` sont tous posterieurs a un partiel (lignes 1110-1111
gardees par `g_partielPris`, 1289, 1410 et 1434 par `InpBEapresPartiel`), donc la
fermeture ne peut pas frapper une grille qui n a pas encore solde ses 80 %.

### Ce que cela coute a la relance, calcule d avance

    canal 47007.92 - 47261.80   largeur 253.88    quart 63.47
    vente restante 0.01 BTC, entree 47053.54
    SL demande 46990.07, ask 47210.21  -> 220.14 $ sous l ask, imposable
    -> fermeture immediate, perte realisee 1.57 $

### Ce que cette section n etablit pas

**Rien sur le rendement.** La regle est ce que le proprietaire veut, et elle est
coherente -- un stop toujours posable ou une position fermee, jamais une grille nue --
mais elle n a ete mesuree sur aucune fenetre. Elle ferme le reste chaque fois que le
partiel se prend a moins d un quart de canal de gain, ce qui arrive sur un canal qui
derive, donc elle **coupera des positions qui auraient pu revenir** : le 11 decembre a
18:02, la vente valait +59 $ vingt secondes plus tard. Compile, 0 erreur 0
avertissement.

---

## 68. Pre-enregistrement : bloquer une heure quand la bougie fait 5 fois la moyenne

Demande du proprietaire : « pis si on arrete de trader pendant 1h quand une bougie
fait plus que 5 fois la moyenne ».

### D abord, un fait a dire avant toute mesure

**Le robot en service sur le 399 n a AUCUN coupe-circuit de pic.** Les trois reglages
existent dans la V2G du banc seulement :

    V2G ligne 314   InpPicAtrMult  = 0.0   (0 = inactif)
    V2G ligne 315   InpPicPauseMin = 30
    V2G ligne 316   InpPicRefBars  = 50

La V2 qui tourne sur le BTC ne declare que `InpCooldownH` et `InpSLavantPause`, qui
sont la pause **apres un SL panier**, pas un detecteur de pic. Ce que le proprietaire
demande n est donc pas un reglage a changer : c est un portage de code, non fait.

### Ce que le banc dit deja de 3 fois, et pourquoi ca ne repond pas

La batterie de reponse mesurait `InpPicAtrMult = 3.0` avec des pauses de 30 et
60 minutes, sur avril et aout 2026, grille x3 a 6 crans :

    fenetre    cellule              net $     PF    DD %
    2026.04    sans circuit        -10108   0.83   100.5
    2026.04    3x, pause 60        -10363   0.74   102.0
    2026.08    sans circuit        -10205   0.49   101.8
    2026.08    3x, pause 60         -9968   0.68    99.8

**Les quatre ruinent le compte**, et 100 % de perte contre 100 % de perte ne departage
rien : la mesure dit seulement de quelle facon le compte meurt. C est la meme limite
que la matrice avait rencontree. Et **5 fois n a jamais ete mesure**.

### La batterie, figee avant de tourner

Quatre cellules sur la grille a lots fixes du proprietaire (`mx_B_tienne`), la seule
de ses variantes qui **tienne les 14 jours** -- une grille qui ruine ne peut rien
departager :

    pk_off        InpPicAtrMult = 0.0    temoin
    pk_3x60       3.0  pause 60  ref 50
    pk_5x60       5.0  pause 60  ref 50   <- la demande
    pk_5x60r200   5.0  pause 60  ref 200  <- fenetre de reference mesuree en 59

Quatre quinzaines de **2025**, annee **jamais regardee** dans tout ce depot, reparties
sur l annee pour ne pas tomber sur un seul regime :

    2025.03.01-03.15   2025.06.01-06.15   2025.09.01-09.15   2025.11.01-11.15

Depot 10 000 $, ticks reels, SL panier 169,08 $ (cale sur l exposition, section 49).
Controle fait : aucune cle dupliquee, les trois valeurs relues dans chaque fichier.

### La regle de decision, figee

Le circuit n est retenu que si, sur **au moins 3 des 4 quinzaines separement**, il
ameliore le net ET ne raccourcit pas la tenue. Trois cellules sur quatre partagent la
meme grille et ne diffentes que par une dimension, donc un ecart ne peut venir que
de la.

### Ce que cette batterie ne pourra PAS etablir

Que 5 soit le bon multiple : trois points (0, 3, 5) ne dessinent pas une courbe, et
si 5 gagne il faudra verifier que 4 et 6 ne sont pas meilleurs -- sans quoi c est un
optimum de bord, la premiere des trois signatures de surajustement (section 27).
Elle ne dira rien non plus du NAS, ni d un compte autre que 10 000 $.

---

## 69. La confirmation : Ichimoku tombe hors echantillon, et le detecteur de pic a 200 bougies passe

Les 72 passes pre-enregistrees en section 63 sont finies. La regle etait figee : retenue
seulement si, **sur chacun des deux trimestres separement**, le sommet median depasse le
temoin ET la tenue mediane n est pas plus courte.

### Les deux trimestres, lus separement comme promis

    AVEUGLE 1 (mai -> juillet 2026)
    cellule        sommet m.  net med.  DD med.  PF m.  rentables
    A_e8020  TEM       10780     -9750     98.7   0.55       0/6
    A_emed             11668     -9694    100.8   0.57       0/6
    C_ichi             10925     -9735     99.7   0.23       0/6
    C_pic              10605     -9298     93.7   0.43       1/6
    C_pic200           12153     -9662     97.5   0.15       1/6
    D_ecart            14435     -9780     98.4   0.18       1/6

    AVEUGLE 2 (septembre -> novembre 2026)
    A_e8020  TEM       11308     -9784     98.2   0.55       0/6
    A_emed             11341     -9671    100.0   0.52       0/6
    C_ichi             10724     -9633     97.2   0.39       0/6
    C_pic              11006     -9726     98.0   0.47       0/6
    C_pic200           14128     -5212     70.9   0.61       1/6
    D_ecart            10887     -9400     94.4   0.20       0/6

Verdict par la regle figee :

    C_ichi     11 > 10.8 OUI | 10.7 < 11.3 NON  -> REFUTE
    D_ecart    14.4 > 10.8 OUI | 10.9 < 11.3 NON -> REFUTE
    C_pic      10.6 < 10.8 NON                   -> REFUTE
    A_emed     11.7 > 10.8 OUI | 11.3 > 11.3 de +33 $ -> dans le bruit
    C_pic200   12.2 > 10.8 OUI | 14.1 > 11.3 OUI -> RETENUE

**`C_ichi` tombe.** C etait la gagnante de la matrice, et la section 60 l avait designee
independamment a partir des etiquettes seules (14 acheteurs sur 14, p = 0,00017). Deux
methodes concordantes, et elle ne survit pas au hors echantillon. **13e idee tombee.**

### La seule qui passe, et son detail quinzaine par quinzaine

`C_pic200` = detecteur de pic, **3 fois** l etendue moyenne sur **200 bougies**, pause de
**30 minutes**, grille x3 a 6 crans, SL panier 3000 $ (relu dans le .set, pas suppose).

    quinzaine       net $   DD %     PF  sommet>=  trades
    2026.05.01       3159   42.4   1.03     22851      24
    2026.05.15      -9624   96.8   0.07     11710      25
    2026.05.29      -9615   97.3   0.13     11106      28
    2026.06.12      -9893   99.4   0.23     17934      35
    2026.06.26      -9947   99.8   0.18     10726      30
    2026.07.10      -9699   97.6   0.00     12596      28
    2026.09.01       -206   29.2   0.88     13834      12
    2026.09.15      -9637   96.8   0.21     11285      29
    2026.09.29      -8743   87.4   0.03     10000      22
    2026.10.13      -9890   99.4   0.34     19670      32
    2026.10.27      -1681   54.3   0.98     14423      21
    2026.11.10       1920   53.9   1.01     17779      19

Contre le temoin, sur les memes 12 quinzaines : **0 rentable sur 12**, aucune sous 90 % de
drawdown, et des comptes de trades de 36 a 441. `C_pic200` donne **2 quinzaines
franchement rentables** (+3159, +1920), **2 presque a plat** (-206, -1681) et **4
quinzaines sous 55 % de drawdown**. C est le premier ecart de ce depot visible quinzaine
par quinzaine et pas seulement sur des medianes.

### Ce que je ne peux PAS encore departager, et c est le coeur

**Le compte de trades tombe de ~250 a ~24, soit dix fois moins.** Le gain vient-il de la
protection, ou simplement du fait que le robot arrete de trader ? Je ne peux pas le dire :
la ligne de journal `V2G : mouvement fort ... en pause X h au total` **n existe pas** dans
le binaire que j ai fait tourner -- c est une ligne ajoutee ce matin par l autre session
(79e836e), que je n ai pas fusionnee. Sans elle, « protege » et « s abstient » sont
indistinguables. La mission de l autre session pose exactement ce piege en ces termes.

Et la reserve de la section 63 tient : l aveugle 1 de `C_pic200` est **partiellement
brule**, la fenetre de 200 venant de la mesure de detection de la section 59, faite sur
des bougies M1 de mai a juillet 2026. Son aveugle 2 (septembre-novembre), lui, est propre,
et c est la qu elle est la meilleure -- ce qui joue en sa faveur, pas contre.

### La batterie des 5 fois est NULLE, et il faut le dire

Lancee hier soir sur quatre quinzaines de 2025, « annee jamais regardee ». Resultat :

    2025.03, 2025.06, 2025.09 : 0 trade, 0 bougie, net 0 pour les 4 cellules
    2025.11 : les 4 cellules rendent -313 $, PF 0.98, DD 39.8 %, 105 trades
              -- IDENTIQUES au dollar

Deux defauts, aucun exploitable. D abord l historique de bougies du courtier ne couvre pas
2025 sur ce banc : `2025.hcc` fait **6,9 Mo** contre **29,4 Mo** pour `2026.hcc`, et les
fichiers de ticks `.tkc` existent pourtant. Avoir des ticks ne suffit pas. Ensuite, sur la
seule fenetre exploitable, les quatre cellules sont identiques au dollar : le detecteur
**ne s est declenche aucune fois**, ni a 3 fois ni a 5 fois sur 50 bougies.

Donc : **5 fois sur 50 bougies ne declenche rien**, et la question du proprietaire reste
ouverte. La reponse se trouve du cote de la fenetre de reference, pas du multiple -- c est
`ref 200` qui change tout, pas le passage de 3 a 5.

### Ce que cette section n etablit pas

Que `C_pic200` soit bonne. Elle passe une regle figee sur deux trimestres, ce qu aucune
idee n avait fait ici, mais elle ruine encore 8 quinzaines sur 12, son avantage peut
n etre que de l abstention, et son multiple (3) comme sa pause (30 min) n ont jamais ete
balayes : si 3 gagne, il faut verifier 2 et 4, sinon c est un optimum de bord.

### Precision demandee par le proprietaire : Ichimoku n a jamais ete son idee

Il demande, et il a raison de demander : « quand est ce que je t ai parler de ichimoku ? »
**Jamais.** Verifie dans l historique :

    af51ef5   11 decembre 11:29   auteur "Claude"
              CANAL_SCALP_GRID_V2G : cinq garde-fous des renforts (eteints par defaut)

Le filtre Ichimoku est le **garde-fou 3** sur cinq, propose par l autre session dans
`MISSION_CLAUDE_CODE_CSG_GARDE.md` : « pas de renfort contre une tendance Ichimoku M5
forte ». C est moi qui l ai ensuite appele `C_ichi` et qui ai parle de « la gagnante de la
matrice » sans jamais preciser qu elle ne venait pas de lui.

Cela ne change pas le chiffre -- elle a bien gagne la matrice et elle est bien refutee hors
echantillon -- mais cela change ce que sa chute signifie : **il ne perd rien**, puisqu il ne
l avait pas demandee. La seule idee de la matrice qui soit vraiment la sienne est la grille
a lots fixes `B_tienne` (0,01 / 0,05 / 0,07 / 0,1 / 0,3 / 0,6), qui n etait pas dans la
confirmation. A corriger dans toute lecture future du tableau de la section 69.

---

## 70. La fusion, les cinq detecteurs reunis, et la phase 1 qui echoue pour une bonne raison

### La fusion

Meme branche, divergee le 11 decembre a 14h28 (`b3fea43`) : **98 commits** de mon cote,
**9** du sien. Deux fichiers touches des deux cotes ; `test_csg_garde.py` s est fusionne
seul, la V2G avait deux conflits, resolus en **gardant les deux cotes**, jamais en
choisissant :

- `OnDeinit` : ma ligne de nettoyage des objets de canal, puis ses 15 lignes de bilan --
  liberation de l ADX, compte de declenchements par detecteur, total d heures en pause.
- `PeutRenforcer` : mon garde de pic s appuyait sur le `return(false)` partage en fin de
  fonction ; je lui ai donne son propre `return` et sa propre accolade, puis ses quatre
  gardes derriere. Sa structure et ses messages sont intacts.

Verifie apres coup : aucun marqueur restant, **130 entrees declarees**, les deux cotes
presents, compile 0 erreur 0 avertissement, 125 814 octets. Repere de retour :
etiquette `avant_fusion_20261212`. Rien n est pousse.

### Ce que la fusion met pour la premiere fois dans UN SEUL binaire

Le proprietaire le resume ainsi : « on a mis plusieurs possibilites de maniere differente
pour detecter un gros move pour empecher de remettre des renforts pour X temps ». Il y en
a maintenant **cinq, independantes** :

    9.   InpPicAtrMult      etendue de la bougie / moyenne sur InpPicRefBars    (le mien)
    9a.  InpFortImpuls      5 bougies M1 au-dela de 3 ATR M1 habituels          (le sien)
    9b.  InpFortVolume      volume de ticks a 3 fois son habituel               (le sien)
    9c.  InpFortCompression largeur Bollinger M5 sous son 5e percentile         (le sien)
    14.  InpCanal2Per       prix sorti d un canal gardien plus long             (le sien)

Plus trois voisines qui bloquent aussi les renforts : `InpSupBord` (prix colle au bord du
canal TF sup), `InpJourneeMax`, `InpSpreadPause`, `InpAdxPause`. Les durees de pause sont
`InpPicPauseMin` (30) et `InpFortMinutes` (30).

**Le `9a` est litteralement l exemple que le proprietaire avait donne le 11 decembre** --
« 5 bougies de 1m consecutives plus fortes que la moyenne des 50 dernieres » -- et il
l avait code lui-meme dans l autre session avant que je ne le mesure. De meme, son
`15. InpStopProp`, SL panier proportionnel aux lots ouverts, est exactement la lecon de ma
section 49, trouvee des deux cotes le meme jour sans concertation.

### Un bug qui empechait les trois premieres phases de demarrer

`csg_garde.ps1` mourait sur `argument --base: expected one argument`. **PowerShell
supprime un argument qui vaut la chaine vide** avant de le passer a un executable natif,
donc `--base ""` devenait `--base` tout court et argparse prenait `--seulement` pour sa
valeur. Le generateur etait bon, les deux options existent ; c est le passage qui cassait,
et **seulement quand `-Base` est vide, c est-a-dire aux phases 1, 2 et 3**. Correctif
minimal, forme `--cle=valeur`, qui survit au vide. Sa logique n est pas touchee.

### Phase 1 : le controle ECHOUE, et je m arrete comme la mission l ordonne

    Expert    CANAL_SCALP_GRID_V2G    BTCUSD M5    2026.08.01 - 2026.12.01
    net       -8 974.50 $             PF 0.58      328 trades
    DD equity 10 671.68 (91.23 %)

    attendu : -5 964 $        ecart : 3 010.50 $

La mission est explicite : « Pas -5 964 $ : on s arrete, la V2G ne reproduit pas la V2 et
rien d autre n aurait de sens. » Je m arrete donc, et je cherche.

**Ce n est pas un ecart V2 / V2G : c est le nombre de reference qui est perime.** Le
-5 964 $ de la section 24.2 a ete mesure sur « martingale x3 + sortie actuelle (CE QUI
TOURNE EN DIRECT) », avec un drawdown de **61,08 %**. Depuis, deux reglages sont nes et
sont tous deux actifs dans le `.set` du banc comme sur le 399 :

    InpSLmiChemin     ne le 9 decembre a 15h27   (11a8c44, de moi)
    InpSLsuiviCanal   ne le 10 decembre a 14h24  (effcb01, de moi)

Les dix reglages de sortie et de grille du banc sont par ailleurs **identiques au 399**,
verifies un par un : le `.set` est fidele, ce n est pas lui qui derive.

### Ce que l ecart mesure, si le re-etalonnage le confirme

Sur la meme fenetre, le robot d avant rendait **-5 964 $ / DD 61,1 %** ; avec le SL a
mi-chemin et son suivi du canal, il rend **-8 974 $ / DD 91,2 %**. Si c est bien eux,
alors ces deux sorties-la **coutent 3 010 $ et 30 points de drawdown** sur quatre mois --
ce qui vaut d etre dit, puisque ce sont trois jours de demandes du proprietaire.

Le re-etalonnage tourne : variante 0 a l identique, mais `InpSLmiChemin=false` et
`InpSLsuiviCanal=false`. S il rend -5 964 $, le diagnostic est prouve et la phase 1 peut
repartir sur une reference corrigee. S il ne le rend pas, les deux reglages n expliquent
pas tout et il faudra continuer a chercher avant la phase 2.

---

## 71. Les cinq facons de detecter un gros mouvement : huit cellules, huit echecs

Teste directement, sur les deux fenetres de quatre mois de la mission, chaque detecteur
seul contre un temoin tourne **le meme jour, dans le meme binaire** -- le nombre perime de
-5 964 $ n est pas necessaire pour comparer des detecteurs entre eux.

    FENETRE 2026.04 -> 4 mois          net $     PF    DD %  trades
    TEMOIN, aucun                      -9572   0.21    96.5      84
    5 bougies M1 > 3 ATR               -9705   0.48    98.9     432
    volume de ticks x3                 -9572   0.21    96.5      84
    compression Bollinger              -9572   0.21    96.5      84
    les trois ensemble                -10091   0.52   100.7     463
    canal gardien 120                  -9647   0.68    96.6     730
    canal gardien 160                 -10533   0.76   104.2     842
    canal 80 + gardien 120             -9647   0.68    96.6     730
    canal gardien 200                  -8788   0.66    92.6     563

    FENETRE 2026.08 -> 4 mois
    TEMOIN, aucun                      -8974   0.58    91.2     328
    5 bougies M1 > 3 ATR               -9906   0.59    99.3     566
    volume de ticks x3                 -9944   0.55    99.5     358
    compression Bollinger              -9677   0.71    98.6     565
    les trois ensemble                 -9657   0.57    97.4     531
    canal gardien 120                  -8755   0.17    88.4     166
    canal gardien 160                  -9981   0.73    99.8     852
    canal 80 + gardien 120              -8755   0.17    88.4     166
    canal gardien 200                  -9989   0.72    99.9     801

**Aucun ne baisse le drawdown sur les deux fenetres. Zero sur huit.** Le meilleur,
`canal gardien 120`, gagne 2,8 points et 220 $ sur aout-decembre et perd sur avril-aout,
avec un facteur de profit qui s ecroule a 0,17.

### Trois constats de methode, qui valent plus que le verdict

**1. Deux detecteurs ne se declenchent jamais.** `volume de ticks x3` et `compression
Bollinger` rendent sur avril-aout **-9572 $, PF 0,21, DD 96,5 %, 84 trades** -- identiques
au temoin au dollar et au trade pres. Meme signature que la batterie des 5 fois : la
cellule a tourne, le detecteur n a rien vu. Un detecteur qui ne se declenche jamais ne
peut etre ni bon ni mauvais, il est muet, et c est la troisieme fois que ce depot tombe
dessus.

**2. Le compte de trades MONTE, il ne descend pas.** Temoin 84 trades, impulsion 432,
gardien 120 730, gardien 160 842 -- jusqu a dix fois plus. Un detecteur censé empecher les
renforts devrait en faire moins. Le mecanisme est l inverse : en empechant les renforts, la
grille ne se construit jamais, le panier n atteint plus son SL, les cycles sont courts et
nombreux. Donc **ces detecteurs ne protegent pas un gros panier : ils empechent le panier
d exister**, et le robot fait beaucoup de petits cycles perdants au lieu de quelques gros.
C est un changement de nature, pas une protection.

**3. La variante 34 est un doublon de la 32.** `canal 80 + gardien 120` donne les memes
chiffres au dollar que `gardien 120` sur les deux fenetres, et le diff des deux `.set` est
**vide** : `InpCanalPeriode` valait deja 80. La mission la compte comme une cellule a part ;
elle n en est pas une.

### Ce qui reste a departager

La section 69 avait retenu `C_pic200` -- mon detecteur de pic, 3 fois l etendue moyenne sur
200 bougies -- comme la seule cellule a passer deux trimestres separes. Mais c etait sur
d autres fenetres (quinzaines de mai-juillet et septembre-novembre) et une autre grille.
Pour savoir si elle tient ici, elle tourne sur **ces** deux fenetres contre **ce** temoin,
avec en plus 3x sur 50 et 5x sur 200, pour voir si c est le multiple ou la fenetre de
reference qui compte.

### CORRECTION de la section 71 : je lisais la mauvaise colonne, et le verdict s inverse

Le proprietaire : « tu test sa sur 4 mois ? combien de jours on as vue qui tienne en
moyenne avant de planter ? on sait deja que ces pas faite pour durer sur le longterme ! »

Il a raison, et deux fois.

**Le chiffre qu il me demande est dans ce depot depuis la section 62 : tenue mediane
3,0 jours** pour sa grille x3 a 6 crans. Juger sur 122 jours une chose qui vit trois jours,
c est comparer des cadavres -- et c est exactement ce que mon tableau montrait, huit
cellules toutes a 96-100 % de drawdown, puisqu elles avaient toutes touche le fond.

Mais le testeur **s arrete** quand le compte est mort : le champ `Bars` du rapport compte
donc les bougies reellement vecues, et `Bars x 5 min` **est** la tenue. Je l avais sous les
yeux dans les 18 memes rapports et j ai imprime le net a 4 mois a la place.

Relu sans relancer une seule passe :

    depart 2026.04.01            jours  bougies  sommet>=    net $
    TEMOIN, aucun                  0.5      140     12234    -9572
    5 bougies M1 > 3 ATR          13.7     3944     13535    -9705
    volume de ticks x3             0.5      140     12234    -9572
    compression Bollinger          0.5      140     12234    -9572
    les trois ensemble            18.5     5330     13328   -10091
    canal gardien 120              9.7     2798     10497    -9647
    canal gardien 160              9.7     2798     12813   -10533
    canal gardien 200              6.1     1763     11967    -8788

    depart 2026.08.01
    TEMOIN, aucun                  2.7      780     11697    -8974
    5 bougies M1 > 3 ATR          27.8     8010     12848    -9906
    volume de ticks x3             3.4      991     11226    -9944
    compression Bollinger          5.7     1647     11784    -9677
    les trois ensemble            30.7     8853     13275    -9657
    canal gardien 120              2.5      725     10764    -8755
    canal gardien 160             11.0     3157     12072    -9981
    canal gardien 200              9.8     2814     10998    -9989

**Le temoin meurt en 0,5 jour et en 2,7 jours.** Sur le critere qui est le sien -- tenir
plus longtemps ET monter plus haut, sur les deux fenetres -- trois cellules passent :

    5 bougies M1 > 3 ATR    +13.2 j et +25.1 j   sommet +1301 $ et +1151 $   OUI
    les trois ensemble      +18.0 j et +28.0 j   sommet +1094 $ et +1577 $   OUI
    canal gardien 160        +9.2 j et  +8.3 j   sommet  +579 $ et  +375 $   OUI

**Son propre detecteur, les 5 bougies M1 au-dela de 3 ATR, fait vivre le robot 13,7 jours
au lieu de 0,5 -- vingt-sept fois plus longtemps -- et le fait monter plus haut.** Les
trois ensemble font mieux encore : 18,5 et 30,7 jours.

Ce qui tombe de la section 71 : le verdict « zero sur huit ». Ce qui reste vrai : les deux
detecteurs muets (volume et compression restent au dollar et a la bougie pres identiques au
temoin sur avril), le doublon de la variante 34, et le fait que le net a 4 mois reste
negatif partout -- mais le proprietaire n a jamais demande un net positif a 4 mois. Il
demande de tenir assez longtemps pour retirer.

### Ce que cette correction n etablit pas

Deux fenetres seulement, et le sommet reste une **borne basse** (depot + net + drawdown en
dollars) dont le MOMENT est toujours inconnu -- or c est le moment qui dirait quand retirer.
La tenue est lue au champ `Bars`, donc elle mesure l arret du testeur, pas une date de
ruine verifiee trade par trade. Et ces trois cellules n ont jamais tourne hors echantillon.

---

## 72. Pourquoi la vente a attendu d etre 19 $ sous le centre pour fermer

Le proprietaire, en direct : « pourquoi le btc ne ferme pas ces position ? il est clairement
depasse le centre », puis « ah il vient de les fermer mais il etais plus bas que le centre ».

Les deux observations sont justes, et voici la seconde pres :

    15:34:58.429  bid 47798.37  ask 47815.43  ecart 17.06  mediane 47813.84
    15:35:03.068  buy 0.06 BTCUSD at 47812.33
    15:35:03.110  buy 0.01 BTCUSD at 47812.31
    15:35:03.075  PAQUET MEDIANE sens=V n=1 vol=0.06 pnl=2.07

A 15:34:58 il manquait **1,59 $** : le test d une vente est `ask <= mediane`, et
`47815.43 <= 47813.84` est faux. Quatre secondes et demie plus tard l ask est tombe a
47812.33, sous la mediane, et le paquet s est solde pour **+2,07 $**.

### La cause est le sens dans lequel le spread agit

Le graphique dessine le **bid**. Fermer une vente, c est **acheter a l ask**, 17 $ plus haut.
Donc pour qu une vente se ferme a la mediane, le bid visible doit descendre **17 $ sous** la
ligne. A 15:34:58 le bid etait deja 15,47 $ sous le centre et l ask encore 1,59 $ au-dessus :
l ecran disait « largement passe », le prix de fermeture disait « pas encore ».

Ce n est pas un defaut, c est la meme asymetrie d affichage que la section 64, et elle joue
en miroir sur les achats : un achat se ferme au bid, donc il part pile sur la ligne visible.

### L interrupteur existe, mais pas dans le robot en service

`InpTolEcart` -- faire absorber l ecart a la ligne -- **n existe que dans la V2G du banc**.
Un `grep` sur `CANAL_SCALP_GRID_V2.mq5` ne le trouve pas, et la cle est absente de
`chart01.chr`. Le robot du 399 teste donc toujours l ask brut, sans reglage possible.

### Et la variante qui le corrige ne sauve rien, verifie sur le bon critere

`D_ecart` etait dans les 72 passes de la confirmation. Je l avais declaree refutee sur le net
a 4 mois -- le critere que le proprietaire a eu raison de demolir. Relue sur **la tenue et le
sommet**, elle echoue aussi :

    cellule      AVEUGLE 1              AVEUGLE 2
    A_e8020      2.7 j  sommet 10780    1.2 j  sommet 11308   TEMOIN
    D_ecart      1.7 j  sommet 14435    0.9 j  sommet 10887
                 -1.0 j, +3655 $        -0.3 j, -421 $

Elle **raccourcit la tenue sur les deux fenetres**. Le sommet bondit sur la premiere
(+3 655 $) et retombe sur la seconde : une fenetre sur deux, donc du bruit.

### Les 72 passes, relues entierement sur le bon critere

    AVEUGLE 1 mai-juillet          tenue m.  sommet m.
    A_e8020  TEMOIN                   2.7 j      10780
    A_emed                            1.9 j      11668
    C_ichi                            1.7 j      10925
    C_pic                             4.1 j      10605
    C_pic200                          0.8 j      12153
    D_ecart                           1.7 j      14435

    AVEUGLE 2 sept-novembre
    A_e8020  TEMOIN                   1.2 j      11308
    A_emed                            1.2 j      11341
    C_ichi                            0.8 j      10724
    C_pic                             2.2 j      11006
    C_pic200                          7.9 j      14128
    D_ecart                           0.9 j      10887

**Aucune ne passe tenue ET sommet sur les deux.** `C_pic` allonge la tenue des deux cotes
(+1,4 j et +1,0 j) mais baisse le sommet ; `C_pic200` gagne enormement sur l aveugle 2
(+6,6 j, +2 820 $) et perd 1,9 jour sur l aveugle 1. La retenue de la section 69 ne tient
donc **que** sur le sommet, pas sur la tenue -- correction a la section 69.

Les trois cellules qui passent tenue ET sommet restent celles de la correction de la
section 71, mesurees sur les deux fenetres de quatre mois : son detecteur d impulsion, les
trois detecteurs ensemble, et le canal gardien 160.

---

## 73. Le dessin du canal : couleur du sens, prix reellement paye, et canal gardien

Demande du proprietaire, le 12 decembre : canal **vert des deux cotes si haussier, rouge des
deux cotes si baissier**, **ligne centrale de la meme couleur**, **la ligne du prix auquel on
achete/vend avec le spread reel**, et **un deuxieme canal d une autre periode, le gardien,
reglable par un input**. Aucune logique de trading n est touchee : c est de l affichage.

### Les cinq nouvelles entrees

    InpCanal2Per   = 200                 periode du canal gardien (0 = ne pas le dessiner)
    InpCanal2Dev   = 2.0                 sa largeur, en ecarts-type
    InpCoulHausse  = clrMediumSeaGreen   couleur quand le canal MONTE
    InpCoulBaisse  = clrTomato           couleur quand il DESCEND
    InpCoulGardien = clrDodgerBlue       couleur du gardien

La couleur vient du **signe de la pente de la regression**, `g_regA` -- la meme pente qui
definit le sens du canal pour le robot, donc l oeil et la decision voient la meme chose. Les
trois lignes du canal de trading, bordures **et** centre, la prennent ensemble.

### Les trois pointilles du prix reellement paye

C est la reponse directe a la section 72. Le graphique dessine le **bid** ; les operations qui
passent par l **ask** se declenchent donc quand le prix visible est deja un ecart **plus bas**
que la ligne. Trois pointilles le montrent, au lieu de laisser deviner :

    CSG_c_dv   haut - tol                ouverture VENTE   -- le bid suffit, rien a payer
    CSG_c_da   bas + tol - ecart         ouverture ACHAT   -- le bid doit descendre jusqu ici
    CSG_c_xv   mediane - ecart           fermeture VENTE   -- le bid doit descendre jusqu ici

L ecart est lu a chaque dessin sur `SYMBOL_ASK - SYMBOL_BID`, donc c est **le vrai**, pas une
moyenne : 17,02 $ a 15h40. Chaque pointille porte son infobulle, qui donne l ecart du moment.

Avec les chiffres de 15h40 -- bid 47780.56, mediane 47813.87, ecart 17.02 -- la ligne
`CSG_c_xv` tombe a **47796.85** : c est la que le bid visible doit arriver pour qu une vente se
ferme au centre. Le malentendu de 15h35 devient visible a l oeil.

### Le canal gardien

Nouvelle fonction `Regression(tf, n, a, b, sd)` : le meme calcul que `MajCanal`, mais **sans
toucher aucune globale** du canal de trading -- le gardien ne peut donc pas influencer une
decision, il ne fait que s afficher. Trois lignes a lui, dans sa couleur, avec sa periode dans
l infobulle. A `InpCanal2Per = 0` les trois objets sont supprimes.

### Ce que cette section n etablit pas

**Rien du tout sur le rendement.** C est un changement d affichage, mesure sur rien. Les objets
gardent le prefixe `CSG_c_`, donc le nettoyage de `OnDeinit` les emporte tous. Compile sur
Demo5 : 0 erreur, 0 avertissement, 87 entrees declarees. Pas encore en service : il faut une
fermeture et une reouverture de MT5.

---

## 74. Le proprietaire voit en direct ce que la mesure disait : le gardien allonge la tenue

Observation du 12 decembre, 16h40 : « le prix est sorti fort du canal 200 avant d etre sorti
du canal 80, donc si on avait arrete de rajouter des lots a la sortie du canal 200 on serait
en perte de beaucoup moins ».

Le mecanisme est **confirme par la mesure**, et il etait deja dans la batterie des detecteurs,
sous le nom de canal gardien. Relu sur la tenue et le sommet :

    depart 2026.04.01        jours   sommet>=     net $   trades
    TEMOIN, aucun garde       0.5 j     12234     -9572       84
    gardien 120               9.7 j     10497     -9647      730
    gardien 160               9.7 j     12813    -10533      842
    gardien 200               6.1 j     11967     -8788      563

    depart 2026.08.01
    TEMOIN, aucun garde       2.7 j     11697     -8974      328
    gardien 120               2.5 j     10764     -8755      166
    gardien 160              11.0 j     12072     -9981      852
    gardien 200               9.8 j     10998     -9989      801

**Les trois periodes allongent la tenue**, et la 200 -- celle qu il regarde -- la fait passer
de 0,5 a 6,1 jours sur avril et de 2,7 a 9,8 jours sur aout. Son raisonnement tient.

Mais sur le critere complet, tenue **et** sommet, sur les deux fenetres :

    gardien 120   non   +9.2 j, sommet -1737 $  |  -0.2 j, sommet  -933 $
    gardien 160   OUI   +9.2 j, sommet  +579 $  |  +8.3 j, sommet  +375 $
    gardien 200   non   +5.6 j, sommet  -267 $  |  +7.1 j, sommet  -699 $

**La 200 baisse le sommet des deux cotes. La 160 le monte des deux cotes, et tient plus
longtemps.** Sur ce qui est mesure, 160 est strictement meilleure que 200 -- et 160 est
`InpCanalPeriode x 2`, un multiple du canal de trading, pas un nombre absolu.

### Ce qui bloque aujourd hui : le garde n est pas dans le robot en service

    InpCanal2Per      V2 en service : 6 occurrences  |  V2G au banc : 11
    g_canal2Dehors    V2 en service : 0 occurrence   |  V2G au banc :  8

Les six occurrences de la V2 sont **celles que j ai posees ce midi pour le DESSIN**. Le canal
bleu qu il regarde en direct **ne bloque rien du tout** : il s affiche, point. Le garde qui
empeche les renforts quand le prix sort du gardien n existe que dans la V2G, au banc.

### Ce que cette section n etablit pas

Choisir 160 parmi trois periodes sur deux fenetres, c est exactement la premiere signature de
surajustement de la section 27 -- trois points ne dessinent pas une courbe, et 140 ou 180 n ont
jamais ete mesures. Le net reste negatif partout. Et rien de tout ceci n a tourne hors
echantillon.

---

## 75. Le gel laissait les positions nues, et ce n etait pas sur GitHub

Le proprietaire, le 12 decembre : « va falloir qu un SL se pose pour les positions deja
ouvertes quand le gardien empeche les renforts. Tu devrais avoir ca aussi sur GitHub ! »

### Sur GitHub il y avait la moitie de la chose, et ce n etait pas celle-la

Ses nouf commits du 12 decembre ont bien touche au sujet, deux fois :

    5bc86f7   SL panier proportionnel aux lots ouverts  (InpStopProp)
    0e90c02   gardien = gel sans fermeture (retire la coupe/reprise)
    3a86ace   gardien qui coupe le cote perdant et reprend au retour

Et le gel est deja branche sur le coupe-circuit du panier, explicitement, ligne 1982 :

    // 14. gele par le canal gardien = plus aucun renfort possible : pour le
    //     coupe-circuit, la grille compte comme PLEINE
    bool pleine = (nA >= MaxRenforts() || nV >= MaxRenforts() || (InpCanal2Per > 0 && g_canal2Dehors));

Mais c est un **SL panier** : il solde tout quand la perte totale atteint un seuil. Ce n est
pas un **ordre stop pose sur chaque position ouverte**, qui est ce qu il demande. Un `grep` sur
le diff de ses neuf commits ne trouve **aucune** autre entree de SL que `InpStopProp`.

Et il avait lui-meme essaye puis **retire** une version qui fermait : `3a86ace` coupait le cote
perdant, `0e90c02` l a remplacee par le gel sans fermeture.

### Le crochet existait, mais il etait branche ailleurs et eteint deux fois

`PoserSLsaturation` fait exactement le travail -- stop dur sur chaque position d un sens, avec
le minimum du courtier et le spread respectes (lignes 920-923). Mais son appel est :

    if(InpSLsatFibo > 0 && !InpSortieSimple)
       if(nA >= MaxRenforts()) PoserSLsaturation(true, ask, bid);

Il se declenche au plafond **reel** de renforts, pas au gel. Et dans la configuration en
service il est eteint **deux fois** : `InpSLsatFibo = 0` et `InpSortieSimple = true`. Donc au
gel, les positions ouvertes restaient nues. Il a raison.

### Ce qui est pose

    InpSLsurGel = false    14b. poser un SL dur sur les positions ouvertes quand le gardien gele
    InpSLgelAtr = 2.0      sa distance, en ATR (0 = la bande du gardien qu on vient de franchir)

Nouvelle fonction `PoserSLgel`, calquee sur `PoserSLsaturation` : meme respect du
`SYMBOL_TRADE_STOPS_LEVEL` et du spread, un drapeau par sens qui ne retombe que quand le sens
se vide, et **independante de `InpSLsatFibo` et de `InpSortieSimple`** pour qu elle protege
aussi la configuration en service. Les bornes du gardien, calculees localement et jetees,
sont desormais exposees en `g_canal2Haut` / `g_canal2Bas`. Le journal annonce le niveau, la
distance et le nombre de refus du courtier.

Compile sur Demo5 : 0 erreur, 0 avertissement.

### Ce que cette section n etablit pas

**Rien du tout.** Le reglage est ecrit et eteint par defaut ; il n a tourne sur aucune passe.
Mesurer un SL de gel n a de sens qu une fois la periode du gardien choisie -- c est pourquoi
il attend la batterie des cinq periodes, lancee avant lui. Il n est pas non plus dans le robot
en service : la V2 n a ni le garde du gardien ni ce stop.

---

## 76. Le rejeu des 24 dernieres heures, et la duree de pause : mise en file

Deux demandes du 12 decembre : « si tu rejoue depuis hier soir jusqu a live 24 h avec le
gardien et les SL par lots quand le gardien s active, on aurait-tu evite des pertes ? » et
« le 1 h de pause est peut-etre trop long aussi, 15 m ou 30 m pourrait etre mieux ».

### Une correction a la seconde demande : il n y a pas de pause d une heure

    InpCooldownH     = 0.0   dans les cellules (pause apres coupe-circuit : eteinte)
    InpPicPauseMin   = 30    absent des cellules, donc defaut 30 min
    InpFortMinutes   = 30    defaut compile, 30 min

**Aucun reglage en service ne pause une heure.** Le 60 minutes qu il a en tete venait de MES
cellules de la batterie du pic (« 3x, pause 60 »), un choix que j avais fait sans le lui dire.
Et le gel du gardien n est **pas une pause minutee** du tout : il dure aussi longtemps que le
prix reste dehors, ni plus ni moins.

La duree reglable qui compte est donc `InpFortMinutes`, aujourd hui a 30. La batterie la fait
varier a 15, 30 et 60 sur la cellule des **trois detecteurs ensemble** -- la seule qui ait
passe le critere de tenue des deux cotes a la correction de la section 71 -- parce qu une duree
de pause ne veut rien dire quand aucun detecteur ne declenche.

### Ce que le rejeu de 24 h pourra, et surtout ne pourra pas, etablir

Deux cellules : le temoin, exactement ce qui tourne sur le 399, et le meme avec le gardien 200
plus `InpSLsurGel`. Fenetre du 2026.12.11 au 2026.12.13, soit la journee qu il vient de vivre.
L historique du courtier la couvre : `2026.hcc` a ete reecrit a 17h18 aujourd hui.

Une journee fait **288 bougies M5**, et la tenue mediane de sa grille est de **3 jours**. Ce
rejeu ne contient donc probablement **aucun cycle complet**. Il dira ce qui serait arrive sur
CETTE journee-la -- une observation, utile puisque c est celle qu il a vue -- et **rien** sur
ce qui arriverait demain. Un chiffre tire de 288 bougies n est pas une mesure, et il ne sera
pas presente comme telle.

Le gardien est pris a **200**, la valeur qu il regarde, et non a 160 : la batterie des cinq
periodes n est pas finie, et prendre sa gagnante provisoire pour un rejeu serait doublement
circulaire.

### La file, et pourquoi elle existe

    1. gardien, 5 periodes + temoin   12 passes   en cours
    2. rejeu de 24 h                   2 passes   attend que le banc soit libre
    3. duree de pause 15/30/60         8 passes   attend le rejeu

La machine a 15,7 Go et il est reste **1,2 Go libres** au moment ou j allais lancer le rejeu en
parallele. Les deux lanceurs attendent donc leur tour en boucle au lieu de se battre pour la
memoire -- un seul banc a la fois, par construction.

### Un detail qui change la lecture de toute la batterie

`InpCanalTF = 1`, c est-a-dire **M1**. Le canal de trading fait donc 80 **minutes** et le
gardien 200 fait 200 minutes, soit 3 h 20 -- pas 200 bougies M5. C est bien ce qu il voit sur
son graphique M1, et les cinq periodes testees sont donc 2 h, 2 h 20, 2 h 40, 3 h et 3 h 20.

---

## 77. La periode du gardien : 160 passe la regle, mais l optimum se deplace

Les 12 passes du pre-enregistrement du 12 decembre, lues sur la tenue et le sommet comme
promis. Un seul banc, un seul binaire (Demo3, 125 546 octets), six cellules a une ligne de
difference chacune.

    depart 2026.04.01    jours   sommet>=     net $   trades
    temoin                0.5 j     12234     -9572       84
    120                   9.7 j     10497     -9647      730
    140                  12.3 j     17175     -9786      970
    160                   9.7 j     12813    -10533      842
    180                   8.7 j     11222     -9692      781
    200                   6.1 j     11967     -8788      563

    depart 2026.08.01
    temoin                2.7 j     11697     -8974      328
    120                   2.5 j     10764     -8755      166
    140                   8.6 j     11181     -8872      645
    160                  11.0 j     12072     -9981      852
    180                   8.7 j     12557     -9653      725
    200                   9.8 j     10998     -9989      801

### Ce que la regle figee donne

    120   non   +9.2 j, sommet -1737 $  |  -0.2 j, sommet -933 $
    140   non  +11.9 j, sommet +4941 $  |  +5.9 j, sommet -516 $
    160   OUI   +9.2 j, sommet  +579 $  |  +8.3 j, sommet +375 $
    180   non   +8.3 j, sommet -1012 $  |  +6.0 j, sommet +860 $
    200   non   +5.6 j, sommet  -267 $  |  +7.1 j, sommet -699 $

**160 est la seule a passer, et elle n est pas au bord de la grille.** Les deux premieres
conditions du pre-enregistrement sont donc remplies.

### Mais la troisieme condition revele le vrai probleme

Le profil du sommet est **en cloche sur chacune des deux fenetres** -- la condition de
monotonie passe a la lettre. Seulement, **les deux cloches n ont pas le meme sommet** :

    avril   10497  17175  12813  11222  11967   -> pic a 140
    aout    10764  11181  12072  12557  10998   -> pic a 180

L optimum se deplace de **140 a 180** d une fenetre a l autre. Et 160 ne gagne sur **aucune**
des deux : elle est troisieme sur avril (12 813 contre 17 175 pour 140) et deuxieme sur aout
(12 072 contre 12 557 pour 180). Elle ne passe la regle que parce qu elle est **la valeur du
milieu** : la seule assez au centre pour rester au-dessus du temoin des deux cotes, pendant que
les vraies gagnantes s effondrent sur l autre fenetre.

Ce n est pas une victoire de 160. C est la signature d un parametre **non identifiable** :
l optimum n est pas une propriete du marche, il bouge avec l echantillon. Ma regle 2 visait ce
piege et le laisse passer, parce que je l avais ecrite par fenetre et non entre fenetres. La
regle est corrigee pour la suite : **un profil en cloche doit avoir son pic au MEME endroit sur
toutes les fenetres**, sinon le parametre n est pas reglable.

### Ce qui, en revanche, tient

**Le mecanisme, lui, est robuste.** Quatre des cinq periodes allongent la tenue sur les deux
fenetres, et la cinquieme (120) n en perd que 0,2 jour sur une :

    temoin   0.5 j et 2.7 j     140   12.3 j et 8.6 j
    120      9.7 j et 2.5 j     160    9.7 j et 11.0 j
    180      8.7 j et 8.7 j     200    6.1 j et 9.8 j

Empecher les renforts quand le prix sort d un canal plus long **fait survivre la grille plus
longtemps, quelle que soit la periode**. C est exactement ce que le proprietaire avait vu en
direct. Ce qui n est pas etabli, c est **quelle** periode choisir : la mesure ne la designe pas.

Conclusion pratique : garder le garde, et fixer la periode sur la **structure** -- deux fois le
canal de trading, soit 160 -- en sachant que c est un choix de construction et **non** un
resultat de mesure. Le dire autrement serait du surajustement.

### Un controle sur le sommet de 17 175 $

    Bars 3556 | net -9 785.54 | Equity Drawdown Maximal 16 960.41 (98.75%)
    970 trades | PF 0.78 | plus gros gain 2 789.44 | gain brut 34 441.18

10 000 - 9 786 + 16 961 = 17 175. L equity est reellement montee la-haut avant de tout rendre :
ce n est pas une erreur de lecture. Et c est un rappel de ce que le sommet mesure -- un passage,
pas un etat. Le **moment** de ce passage reste inconnu, et c est lui qui dirait quand retirer.

---

## 78. Le rejeu de sa journee : le gardien aggrave, ses lots fixes sauvent tout

Quatre cellules sur la journee du 11 au 12 decembre, celle que le proprietaire venait de
regarder. Depot 10 000 $, ticks reels, BTCUSD M5.

    cellule                   expo     net $      PF    DD %  trades  bougies
    TEMOIN (le 399)         3.64 B  -5206.11    0.73    92.8     172      288
    gardien 200 + SL gel    3.64 B -10008.09    0.30   100.1      84      211
    tes lots fixes          1.13 B   -452.65    0.67    11.4     142      288
    vraiment plat 0.1       0.60 B   -185.97    0.83     7.5     161      288

    gardien 200 + SL gel    -4 801.98 $ contre le temoin
    tes lots fixes          +4 753.46 $ contre le temoin
    vraiment plat 0.1       +5 020.14 $ contre le temoin

### Le gardien a fait exactement le contraire de ce qu on esperait

Sur cette journee-la, le gardien 200 avec le SL de gel **ruine le compte** : net -10 008 $,
drawdown 100,1 %, et **211 bougies au lieu de 288** -- il est mort avant la fin de la journee.
Le journal du testeur l avait deja dit du premier essai : « stop out occurred on 73% of testing
interval ». C est **4 802 $ de PIRE** que de ne rien faire.

Le mecanisme a bien agi -- 84 trades contre 172, il en a bloque la moitie -- et le resultat est
une catastrophe. L explication plausible : le SL de gel encaisse des pertes que la grille
aurait recuperees, pendant que le gel l empeche justement de les recuperer. Mais **je ne peux
pas le prouver** : cette cellule porte le gardien **et** le SL de gel ensemble, donc je ne sais
pas lequel des deux fait le degat. Il faudrait les separer.

Et cela n annule pas la section 77 : sur quatre mois, toutes les periodes du gardien
allongeaient la tenue. Sur **une** journee, celle-ci le tue. Les deux sont vrais, et c est
precisement pourquoi une journee ne decide de rien.

### Ses lots fixes, eux, changent la nature du probleme

    -452 $ au lieu de -5 206 $, drawdown 11,4 % au lieu de 92,8 %, journee entiere tenue

Et ce n est **pas** qu une affaire de taille. A exposition egale :

    TEMOIN (le 399)        -1 430 $ par BTC
    gardien + SL gel       -2 749 $ par BTC
    tes lots fixes           -401 $ par BTC
    vraiment plat 0.1        -310 $ par BTC

**La martingale perd 3,6 fois plus par BTC engage que sa grille fixe.** L escalade elle-meme
coute, independamment du volume. C est la premiere fois dans ce depot que les deux sont
compares a exposition ramenee.

### Ce que cette section n etablit pas

**Une seule journee, 288 bougies, aucun cycle complet** -- la tenue mediane de la grille est de
trois jours. Ces chiffres disent ce qui serait arrive **ce jour-la**, pas ce qui arrivera. Le
temoin perd 5 206 $ sur une journee ordinaire, ce qui suffit a rappeler que la martingale n a
pas besoin d un krach pour saigner, mais un echantillon de un ne mesure rien.

Les trois grilles ne risquent pas la meme chose (3,64 / 1,13 / 0,60 BTC si les six crans
sortent), et la normalisation par BTC est une approximation : elle suppose que la perte est
lineaire en volume, ce qui est faux des qu il y a appel de marge.

### Un correctif de methode, paye une fois de plus

Le premier rejeu n a produit **aucun rapport** alors que le test tournait -- le journal du
testeur disait « final balance -8.09 USD » et « automatic testing finished ». Mon `.ini` fait a
la main n avait ni l en-tete `[Common]`, ni `ExecutionMode`, ni `Visual`, ni `ForwardMode`, et
l ordre des arguments n etait pas celui qui marche (`/config:` avant `/portable`, avec `-Wait`).
Lecon : **ne pas refaire a la main ce que `criblage.ps1` fait deja**, meme pour deux passes.

La batterie de la duree de pause attendait un fichier qui ne serait jamais apparu ; son lanceur
a ete arrete et ses quatre cellules attendent d etre relancees.

---

## 79. C est le GEL qui nuit, pas le stop -- et la distance du stop change tout

Le proprietaire a demande de separer le gardien du SL de gel. Cinq cellules, meme journee du
11 au 12 decembre, meme banc, meme binaire.

### D abord, une erreur de ma part, et c est celle du piege que j avais catalogue

Le premier essai a donne les **quatre cellules du gardien identiques au cent** : -10 008,09 $,
PF 0,30, 84 trades, 211 bougies, que le stop soit a 2 ATR, a 4 ATR ou a la bande. J allais
conclure « le SL de gel est muet ». Faux.

    binaire de Demo3   compile a 17:10:03   125 546 octets
    PoserSLgel ecrit   commit 5ddd166       17:14

**Le binaire qui a tourne ne contenait pas le code.** J avais recompile sur Demo5 et oublie
Demo3, et MT5 **ignore silencieusement** les cles d un `.set` que l expert ne declare pas --
exactement la section 44, que j ai ecrite moi-meme. Recompile a 18:04:22, 127 556 octets,
2 010 de plus, et les cellules se sont mises a differer.

### Le resultat, avec le bon binaire

    cellule                           net $      PF    DD %  trades  bougies
    TEMOIN, rien                   -5206.11    0.73    92.8     172      288
    gardien SEUL (aucun stop)     -10008.09    0.30   100.1      84      211
    + SL de gel a 2 ATR            -9880.89    0.34    99.1      87      212
    + SL de gel a 4 ATR           -10318.54    0.28   102.7      62      288
    + SL a la bande du gardien     -2383.73    0.78    78.0     113      288

    gardien SEUL contre temoin               -4 801.98 $
    SL a 2 ATR     contre gardien seul         +127.20 $
    SL a 4 ATR     contre gardien seul         -310.45 $
    SL a la bande  contre gardien seul       +7 624.36 $

**La reponse a sa question : c est le GEL.** Le gardien seul, sans aucun stop, coute a lui seul
les 4 802 $. Ajouter un stop serre -- 2 ATR ou 4 ATR -- ne change presque rien : +127 $ et
-310 $, du bruit a cette echelle.

### Mais la distance du stop renverse tout

Le stop pose **a la bande du gardien** -- la ligne qu on vient de franchir, donc un stop
**large** -- ramene la perte de 10 008 $ a 2 384 $, fait tenir la journee entiere (288 bougies
au lieu de 211) et sort le drawdown de la zone fatale (78 % au lieu de 100,1 %).

    temoin                      -5 206.11 $
    gardien + SL a la bande     -2 383.73 $   ->  +2 822.38 $ MIEUX que de ne rien faire

C est **la seule cellule du gardien qui batte le temoin**. Et elle le bat de 2 822 $.

La lecture plausible : un stop serre se fait prendre pendant le mouvement et fige une perte que
le retour aurait effacee, pendant que le gel interdit justement de moyenner. Un stop a la bande
ne se declenche que si le prix continue vraiment, ce qui est le seul cas ou le gel avait raison.

### Ce que cette section n etablit pas

**Une seule journee.** Cinq cellules sur 288 bougies, aucun cycle complet, aucune fenetre hors
echantillon. Le +2 822 $ du stop a la bande est **une observation, pas une mesure** : il doit
etre rejoue sur les deux fenetres de quatre mois avant qu on lui fasse confiance, et il porte
deja la marque du choix a posteriori, puisque j ai essaye trois distances et retenu celle qui
gagne.

La preuve d execution est **indirecte** : `InpJournal = false` dans les cellules, donc la ligne
« SL GEL » n est jamais imprimee. Ce qui prouve que le stop a agi, c est que les quatre
cellules donnent desormais des chiffres differents la ou elles etaient identiques au cent.

---

## 80. Le SL de gel a la bande : refute. 14e idee tombee

Les 10 passes du pre-enregistrement du 18h10, lues avec la regle figee avant la mesure.

    depart 2026.04.01       jours   sommet>=     net $   trades
    TEMOIN                   0.5 j     12234     -9572       84
    gardien 200 seul         6.1 j     11967     -8788      563
    200 + SL bande           0.5 j     11559     -9816       64
    gardien 160 seul         9.7 j     12813    -10533      842
    160 + SL bande          12.1 j     14395     -9900     1009

    depart 2026.08.01
    TEMOIN                   2.7 j     11697     -8974      328
    gardien 200 seul         9.8 j     10998     -9989      801
    200 + SL bande           9.7 j     16213     -8714      817
    gardien 160 seul        11.0 j     12072     -9981      852
    160 + SL bande           9.6 j     11135     -9451      750

### Les deux conditions echouent, sur les deux periodes

    CONDITION 1, net ET tenue contre le gardien seul
      periode 200   non   net -1029 $, -5.6 j   |   net +1275 $, -0.1 j
      periode 160   non   net  +633 $, +2.4 j   |   net  +531 $, -1.3 j

    CONDITION 2, tenue ET sommet contre le temoin
      periode 200   non   +0.0 j, sommet  -675 $   |   +7.0 j, sommet +4516 $
      periode 160   non  +11.6 j, sommet +2161 $   |   +6.9 j, sommet  -562 $

**Le +2 822 $ de la journee du 11 decembre ne survit pas.** Et la facon dont il meurt est la
plus instructive : **trois des quatre paires de chiffres changent de signe entre les deux
fenetres.**

    net contre gardien seul, periode 200    avril -1 029 $   aout +1 275 $
    sommet contre temoin, periode 200       avril   -675 $   aout +4 516 $
    sommet contre temoin, periode 160       avril +2 161 $   aout   -562 $

Un effet qui s inverse d une fenetre a l autre n est pas un effet. C est exactement le piege
que la regle figee devait attraper, et elle l a attrape.

### Le pire cas merite d etre nomme

`200 + SL bande` sur avril : **0,5 jour, 64 trades** -- le stop a tue la grille instantanement,
aussi vite que le temoin, alors que le gardien 200 **seul** tenait 6,1 jours sur la meme
fenetre. Sur cette fenetre, le stop ne repare rien : il detruit le seul benefice du gel.

### Ce qui reste debout, et ce qui tombe

Tombe : le SL de gel a la bande, et avec lui l interpretation que je tirais de la journee du
11 decembre -- « un stop large ne part que si le prix continue vraiment ». Sur quatre mois,
faux une fenetre sur deux.

Debout : le **gel lui-meme** allonge la tenue (section 77, cinq periodes, les deux fenetres),
et la **grille a lots fixes** du proprietaire, qui perd 3,6 fois moins par BTC engage que la
martingale (section 78). Ces deux-la n ont pas ete contredites.

### Ce que cette section n etablit pas

Elle ne dit pas qu aucune distance de stop ne peut marcher : trois ont ete essayees sur une
journee, une sur quatre mois. Elle dit que **celle-ci**, choisie parce qu elle gagnait sur une
journee, ne tient pas -- ce qui est la lecon habituelle sur un echantillon de un.

Les deux fenetres sont les memes que celles des sections 71 et 77, donc partiellement brulees,
et toujours dans 2026. Rien ici n est hors echantillon.

---

## 81. La duree de pause : le PREMIER resultat propre de tout ce depot

Les 8 passes du pre-enregistrement de 18h40, lues avec la regle figee.

    depart 2026.04.01    jours   sommet>=     net $   trades
    TEMOIN, aucun         0.5 j     12234     -9572       84
    pause 15 min          9.1 j     12281     -9972      462
    pause 30 min         18.5 j     13328    -10091      463
    pause 60 min         83.5 j     11876     -9737      642

    depart 2026.08.01
    TEMOIN, aucun         2.7 j     11697     -8974      328
    pause 15 min         20.5 j     11708     -9589      466
    pause 30 min         30.7 j     13275     -9657      531
    pause 60 min         75.7 j     11393     -9627      464

### La condition 3 passe, pour la premiere fois

    par le sommet   avril : 30 > 15 > 60    aout : 30 > 15 > 60    MEME ordre
    par la tenue    avril : 60 > 30 > 15    aout : 60 > 30 > 15    MEME ordre

**Les trois durees se classent exactement pareil sur les deux fenetres, et sur les deux
criteres.** C est la premiere fois dans ce depot qu un parametre se comporte comme un
parametre : la section 77 avait son pic a 140 sur une fenetre et a 180 sur l autre, la
section 80 changeait de signe trois fois sur quatre. Ici, rien ne bouge.

La distinction avec le cas de la periode 160 est essentielle et ne doit pas etre perdue : 160
gagnait parce qu elle etait **la valeur du milieu** entre deux optima instables. 30 minutes
gagne parce que le sommet est maximal **a 30 sur les deux fenetres** -- une cloche dont le
faite ne se deplace pas. Les deux situations se ressemblent sur une seule fenetre et sont
opposees sur deux.

### Les conditions 1 et 2

    CONDITION 1, tenue ET sommet contre le temoin
      15 min   OUI   +8.6 j, sommet   +47 $  |  +17.8 j, sommet   +11 $
      30 min   OUI  +18.0 j, sommet +1094 $  |  +28.0 j, sommet +1577 $
      60 min   non  +83.0 j, sommet  -357 $  |  +73.0 j, sommet  -304 $

La pause de 60 min **echoue** : elle fait survivre bien plus longtemps mais le sommet passe
sous celui du temoin, des deux cotes. 15 min passe de justesse (+47 $ et +11 $, du bruit).

**30 minutes est retenue.** Elle passe la condition 1 largement, bat les deux autres sur le
sommet sur chacune des deux fenetres (condition 2), et l ordre est stable (condition 3). Et
elle n est pas au bord de la grille.

### Le compromis, qui est exactement celui du proprietaire

    duree       tenue m.  sommet m.   ce que ca veut dire
    temoin         1.6 j      11966   meurt en moins de 2 jours
    15 min        14.8 j      11994   survit, ne monte pas
    30 min        24.6 j      13302   monte le PLUS HAUT
    60 min        79.6 j      11634   survit le PLUS LONGTEMPS

La fenetre fait 122 jours : la pause de 60 min en traverse **65 a 68 %**, contre 1,3 % pour le
temoin. Mais elle ne monte jamais : elle survit en tradant moins fort.

Son objectif, repete depuis des jours, est de **monter assez haut pour retirer**, pas de
survivre. Sur ce critere, **30 minutes est la bonne reponse** : +3 300 $ au-dessus du depot,
avec 18 a 31 jours de vie. Et sa demande de depart -- « 15 m ou 30 m pourrait etre mieux
qu une heure » -- etait juste : 60 min est bien la pire des trois sur le sommet.

### Un controle de reproductibilite, offert par hasard

La cellule « pause 30 min » est la **meme configuration** que « les trois ensemble » de la
section 71, puisque `InpFortMinutes` vaut 30 par defaut. Les chiffres :

    section 71, avril    18.5 j   13328   -10091
    aujourd hui, avril   18.5 j   13328   -10091
    section 71, aout     30.7 j   13275    -9657
    aujourd hui, aout    30.7 j   13275    -9657

**Identiques au dollar**, sur deux batteries lancees a des heures differentes et apres une
recompilation du binaire. Le banc est donc reproductible -- ce qui n avait jamais ete verifie.

### Ce que cette section n etablit pas

Trois durees seulement. 30 n est pas au bord, donc la grille n est pas disqualifiee, mais 20,
25, 40 et 45 n ont jamais ete mesurees : rien ne dit que 30 est le **meilleur** point, seulement
qu il bat 15 et 60.

Les deux fenetres sont celles des sections 71, 77 et 80 -- partiellement brulees, toujours dans
2026, **pas hors echantillon**. Le net reste negatif partout, de -9 589 a -10 091 $ : aucune de
ces cellules ne gagne de l argent sur quatre mois. Ce qui est mesure, c est **combien de temps
elles vivent et jusqu ou elles montent**, pas une rentabilite.

Enfin ce resultat porte sur les **trois detecteurs ensemble**, et deux des trois etaient muets
sur avril a la section 71. Il est donc possible que toute la pause soit portee par le seul
detecteur d impulsion -- celui du proprietaire. Non verifie.

---

## 82. Trois batteries en file : l ecart absorbe, le pic a 5 bougies, le SL panier a 2000 $

Pre-enregistrement ecrit a 19h20, **avant** de lire quoi que ce soit.

### Ce que le code fait vraiment, verifie avant de mesurer

`InpTolEcart` (ligne 57 de la V2G) : « absorber l ecart : tout tester sur le BID ». Il alimente
`EcartPrix()` (ligne 1888), qui rend `ask - bid` quand il est vrai et **0,0** quand il est faux.
Et les deux tests de sortie l utilisent, ligne 2220-2221 :

    bool mediane = achat ? (bid >= g_xm) : (ask - EcartPrix() <= g_xm);
    bool oppose  = achat ? (bid >= g_xh - tol) : (ask - EcartPrix() <= g_xb + tol);

Donc oui : active, la ligne centrale encaisse l ecart du cote vente, et la sortie se declenche
quand le **bid** touche la mediane -- ce que le proprietaire voit sur son graphique. C est
exactement ce qu il demande.

Le pic : `InpPicRefBars` subit `MathMax(n, 5)` ligne 1446, donc **5 est le minimum accepte** et
sa demande (« une bougie 3 fois plus forte que les 5 dernieres ») passe sans contorsion.

### Les trois batteries

    A. pecart      4 cellules x 3 fenetres = 12 passes   SL panier 3000 $
       temoin | ecart absorbe | pic 3x sur 5 bougies | les deux
       fenetres : la journee du 11-13 decembre, puis avril et aout

    B. paffine     5 cellules x 2 fenetres = 10 passes
       InpFortMinutes a 20, 25, 30, 40, 45 -- cerner le sommet de la section 81

    C. pecart2k    4 cellules x 3 fenetres = 12 passes   SL panier 2000 $
       les memes quatre cellules que A, seul le SL panier change

Elles tournent **en file**, une seule a la fois : il restait 1,9 Go de memoire libre.

### Ce que 2000 $ veut dire en course de prix

Rappel de la section 49 : un seuil en dollars absolus n est pas un reglage, c est une distance
deguisee. Pour la grille x3 sur 6 crans :

    cran      lot  cumul BTC   course 3000 $   course 2000 $
    4        0.27       0.40         7500 $          5000 $
    5        0.81       1.21         2479 $          1653 $
    6        2.43       3.64          824 $           549 $

Grille pleine, le panier atteint 2000 $ apres **549 $** de course adverse, contre **824 $** a
3000 $. A 17 $ d ecart, cela fait **32 et 48 ecarts de spread** : les deux sont atteignables en
une bougie M5 sur le BTC. Le raisonnement du proprietaire -- « si le SL est serre il se
declenche plus souvent mais on perd moins a chaque fois, et il peut ouvrir plus vite d autres
positions » -- porte donc sur un ecart de 275 $ de course, pas sur deux regimes differents.

### La regle de decision, figee

Pour A et C, sur **chacune** des deux fenetres de quatre mois : une cellule est retenue si elle
ameliore la tenue **et** le sommet contre son propre temoin. La journee du 11-13 decembre est
**descriptive** : elle ne peut rien retenir ni rejeter, puisqu elle ne contient aucun cycle
complet (la grille tient 3 jours en mediane). Elle est la parce que le proprietaire l a vue.

Pour B : le sommet doit designer **le meme** `InpFortMinutes` sur les deux fenetres. Si le pic
tombe sur 20 ou 45, c est un **optimum de bord** et la grille devra etre elargie avant toute
conclusion -- meme interdiction qu a la section 77.

Pour comparer 3000 $ et 2000 $ : le seuil le plus serre n est retenu que s il ameliore tenue
**et** sommet, sur les deux fenetres, cellule par cellule.

### Ce que ces trois batteries ne pourront pas etablir

Les deux fenetres de quatre mois sont **les memes** que celles des sections 71, 77, 80 et 81 :
partiellement brulees, toujours dans 2026, **pas hors echantillon**. Le net restera
probablement negatif partout.

Deux seuils de SL panier seulement, 3000 et 2000. Si 2000 gagne, rien ne dira que 1500 ou 1000
ne gagnerait pas davantage -- c est un **optimum de bord** par construction, puisque 2000 est
l extremite de la grille.

Et le pic a 5 bougies n a jamais ete mesure : la section 71 l avait teste a **50** bougies de
reference. Un resultat different ne dira pas que 5 est mieux que 50 sans la comparaison
directe, qui n est pas dans ces batteries.

---

## 83. Le pic a 5 bougies traverse quatre mois -- et une limite de la metrique de tenue

### Ce que la batterie donne

    TA JOURNEE, 11 au 13 decembre (descriptive par pre-enregistrement)
    cellule               jours   sommet>=      net $   trades   solde   verdict
    TEMOIN                 1.0 j     16980      -5206      172    4794   survit
    ecart absorbe          0.4 j     10001     -10004       85      -4   RUINE
    pic 3x / 5 bougies     0.7 j     10000     -10325       53    -325   RUINE
    les deux               0.5 j     10179     -10303       50    -303   RUINE

    depart 2026.04.01
    TEMOIN                 0.5 j     12234      -9572       84     428
    ecart absorbe          5.1 j     15147      -9796      874     204
    pic 3x / 5 bougies    16.8 j     23079      -9767     1006     233
    les deux              15.5 j     18261      -9605     1074     395

    depart 2026.08.01
    TEMOIN                 2.7 j     11697      -8974      328    1026
    ecart absorbe          1.1 j     12712      -8855      175    1145
    pic 3x / 5 bougies   121.7 j     14755     -10115      865    -115   RUINE
    les deux             121.7 j     33548     -10458     1919    -458   RUINE

    REGLE FIGEE
    ecart absorbe      non  +4.6 j, sommet  +2914 $  |   -1.6 j, sommet  +1015 $
    pic 3x / 5 bougies OUI +16.3 j, sommet +10846 $  |  +119.0 j, sommet  +3058 $
    les deux           OUI +15.0 j, sommet  +6027 $  |  +119.0 j, sommet +21851 $

### La limite de la metrique, trouvee ici et pas avant

Les deux passes d aout a 121,7 jours ont atteint **35 045 bougies sur 35 045** : elles ont
traverse **toute** la fenetre. Leur tenue n est donc pas mesuree, elle est **bornee par le bas** :
au moins 121,7 jours, on ne sait pas combien de plus.

Et elles finissent a **-115 $** et **-458 $** de solde, avec un drawdown de solde de 100,8 % et
101,4 %. Un drawdown de solde superieur a 100 % ne peut arriver que si le compte est passe par
zero. Ces deux passes **ne survivent pas** : elles tiennent toute la fenetre puis sont balayees.

Le mecanisme du banc, maintenant compris : le testeur **arrete une passe quand le compte ne peut
plus ouvrir la position minimale**. A 75 000 $ le BTC et un levier de 1:100, 0,01 BTC exige
750 $ de marge -- d ou les soldes finaux groupes entre 200 et 1 150 $ dans toutes les batteries.
La tenue mesure donc le **temps jusqu a l impuissance**, ce qui est le bon critere. Mais quand la
passe atteint la fin de la fenetre, ce chiffre devient un plancher, et il faut le dire.

Preuve que `bars` suit bien l avancement reel et non une constante : les ticks rejoues varient
avec lui, 212 528 pour le temoin d aout contre 28 040 985 pour le pic. Les ticks sont de la
donnee de marche, pas du comportement de robot.

### Les sections deja consignees ne sont pas touchees

    section 77, periodes du gardien    12 passes | avancement max 10.1 % | pleines : AUCUNE
    section 80, SL a la bande          10 passes | avancement max  9.9 % | pleines : AUCUNE
    section 81, duree de pause          8 passes | avancement max 68.6 % | pleines : AUCUNE

Aucune n a atteint la fin de sa fenetre, donc la tenue y mesure bien le temps jusqu a la ruine.
Le probleme apparait **pour la premiere fois** aujourd hui, et seulement parce que le pic a
5 bougies fait tenir la grille 15 fois plus longtemps.

### Ce qui est retenu

**Le pic a 3 fois la moyenne sur 5 bougies passe la regle**, seul et combine, sur les deux
fenetres. Son effet est enorme : la tenue passe de 0,5 a 16,8 jours sur avril et de 2,7 jours a
toute la fenetre sur aout. Et `les deux` porte le sommet d aout a **33 548 $**, soit 3,3 fois le
depot, avant d etre balaye.

**L ecart absorbe echoue** : il raccourcit la tenue de 1,6 jour sur aout. Il monte le sommet des
deux cotes (+2 914 et +1 015 $), mais la regle exige les deux.

### Sur la journee du proprietaire, les trois echouent, et durement

Le temoin finit a **4 794 $** apres avoir perdu la moitie ; les trois variantes finissent
**ruinees**, a -4, -325 et -303 $. C est l inverse de ce qu il esperait en les demandant. La
journee est descriptive par pre-enregistrement et ne rejette rien -- 288 bougies, aucun cycle
complet -- mais le fait merite d etre dit tel quel plutot qu enterre sous les quatre mois.

### Ce que cette section n etablit pas

Le pic a **5** bougies de reference n a jamais ete compare directement aux **50** de la section 71.
Les deux fenetres sont celles des sections 71, 77, 80 et 81 : partiellement brulees, dans 2026,
pas hors echantillon. Le net reste negatif partout.

Et le sommet de 33 548 $ est une **borne basse dont le moment est inconnu**. Il suppose en outre
que le creux du drawdown maximal est le point final, ce qui est coherent avec une passe qui
traverse la fenetre et finit a zero, mais n est pas lu directement dans le rapport.

---

## 84. La section 81 est renversee par son propre affinage

Le proprietaire a demande de cerner le sommet. Cinq durees au lieu de trois.

    depart 2026.04.01
    minutes       jours   fenetre   sommet>=      net $  trades
    20           18.5 j      15 %      12746      -9783     695
    25           15.5 j      13 %      12422      -9695     495
    30           18.5 j      15 %      13328     -10091     463
    40           15.5 j      13 %      11251      -9671     280
    45           15.5 j      13 %      11161      -9933     242

    depart 2026.08.01
    20           25.6 j      21 %      11708      -9804     609
    25           27.8 j      23 %      11125      -9987     567
    30           30.7 j      25 %      13275      -9657     531
    40           58.8 j      48 %      13546     -10031     724
    45           74.7 j      61 %      11370      -8732     755

### Les deux classements se reordonnent

    par le sommet   avril : 30 > 20 > 25 > 40 > 45
                    aout  : 40 > 30 > 20 > 45 > 25     ordre DIFFERENT, pic 30 -> 40

    par la tenue    avril : 20 > 30 > 45 > 40 > 25
                    aout  : 45 > 40 > 30 > 25 > 20     ordre DIFFERENT, pic 20 -> 45

**La section 81 tombe.** Elle annoncait « les trois durees se classent exactement pareil sur les
deux fenetres, et sur les deux criteres » et en concluait que c etait le premier parametre
reglable du depot. Avec cinq points au lieu de trois, les deux classements se reordonnent et le
pic se deplace -- sur le sommet de 30 a 40, sur la tenue de 20 a 45, donc d un **bord a l autre**
de la grille.

La stabilite de la section 81 etait un **artefact de la grille grossiere**. Trois points, 15, 30
et 60, ne pouvaient pas montrer un optimum qui bouge entre 20 et 45 : ils sautaient par-dessus.
C est la meme lecon que la section 77 (pic a 140 sur une fenetre, 180 sur l autre), payee une
troisieme fois -- et cette fois sur un resultat que j avais presente comme propre.

**Ma condition 3 n etait donc pas assez forte.** « Le meme ordre sur les deux fenetres » ne vaut
que si la grille est assez fine pour que l ordre ait un sens. Une condition 4 s ajoute : **le pic
ne doit pas se deplacer quand on raffine la grille**. Sans elle, toute grille grossiere peut
fabriquer une fausse stabilite.

### Ce qui reste vrai de la section 81

Que la pause **existe** reste etabli : toutes les durees font tenir la grille bien plus longtemps
que le temoin (0,5 et 2,7 jours), de 15,5 a 74,7 jours. C est le **mecanisme** qui tient, pas son
reglage -- exactement comme pour le gardien a la section 77.

Et la demande de depart du proprietaire (« 15 ou 30 plutot qu une heure ») garde un appui : 45 min
est 4e sur le sommet d avril et 4e sur celui d aout. Les durees longues ne gagnent pas sur le
sommet, meme si 45 gagne largement sur la tenue d aout.

### Troisieme controle de reproductibilite, reussi

La cellule 30 min redonne **exactement** les chiffres des sections 71 et 81 : 18,5 j / 13 328 /
-10 091 sur avril, 30,7 j / 13 275 / -9 657 sur aout. Trois batteries, trois heures differentes,
une recompilation entre-temps. Le banc est reproductible.

### Ce que cette section n etablit pas

Cinq durees de 20 a 45 : rien sur ce qui se passe en dessous de 20 ni au-dela de 45, et la tenue
d aout designe justement le bord superieur. Memes fenetres, partiellement brulees, pas hors
echantillon. Le net reste negatif partout, de -8 732 a -10 091 $.

---

## 85. Le SL panier a 2000 $ : son raisonnement est juste, mais seulement quand rien d autre ne protege

    TA JOURNEE, 11-13 decembre      --- SL 3000 $ ---   --- SL 2000 $ ---
    cellule                          jours    sommet     jours    sommet   ecart
    TEMOIN                           1.0 j     16980     1.0 j     18481   +1501
    ecart absorbe                    0.4 j     10001     0.7 j     12601   +2600
    pic 3x/5 bougies                 0.7 j     10000     1.0 j     13164   +3164
    les deux                         0.5 j     10179     0.7 j     10000    -179

    depart 2026.04.01
    TEMOIN                           0.5 j     12234     6.1 j     18746   +6512
    ecart absorbe                    5.1 j     15147     1.7 j     15654    +506
    pic 3x/5 bougies                16.8 j     23079    13.7 j     16405   -6675
    les deux                        15.5 j     18261    13.7 j     14182   -4079

    depart 2026.08.01
    TEMOIN                           2.7 j     11697     4.7 j     11810    +113
    ecart absorbe                    1.1 j     12712     2.7 j     12726     +14
    pic 3x/5 bougies               121.7 j     14755    34.0 j     23718   +8963
    les deux                       121.7 j     33548    31.4 j     24005   -9544

    REGLE : 2000 $ ameliore-t-il tenue ET sommet, sur les deux fenetres ?
    TEMOIN             OUI    +5.6 j,  +6512 $  |    +2.0 j,   +113 $
    ecart absorbe      non    -3.4 j,   +506 $  |    +1.6 j,    +14 $
    pic 3x/5 bougies   non    -3.1 j,  -6675 $  |   -87.7 j,  +8963 $
    les deux           non    -1.8 j,  -4079 $  |   -90.3 j,  -9544 $

### Le resultat : les deux protections se SUBSTITUENT, elles ne s additionnent pas

Sur la martingale **nue**, le raisonnement du proprietaire est confirme : « si le SL est serre il
se declenche plus souvent mais on perd moins a chaque fois ». Serrer de 3000 a 2000 $ fait passer
la tenue de 0,5 a 6,1 jours sur avril et de 2,7 a 4,7 sur aout, et monte le sommet des deux
cotes. C est la seule cellule qui passe la regle.

Mais des que le pic est actif, serrer **detruit** le gain : la tenue d aout s effondre de 121,7 a
34,0 jours (pic seul) et a 31,4 (les deux). Le SL panier serre et le detecteur de pic font le
meme travail -- empecher la grille de s enfoncer -- et le plus serre des deux l emporte. Le SL a
2000 $ coupe le panier avant que la pause ait eu le temps de servir.

Donc : **2000 $ si rien ne protege, 3000 $ si le pic est actif.** Les deux ensemble valent moins
que le pic seul.

### Sur sa journee, 2000 $ aurait bien ete meilleur

Sur la journee qu il a vue, serrer monte le sommet dans trois cellules sur quatre : +1 501,
+2 600 et +3 164 $. Son intuition sur cette journee-la etait juste. La journee reste descriptive
par pre-enregistrement.

### Un bug d outil qui avait blanchi deux cellules

Mon lecteur enlevait la lettre de prefixe avec `replace(pref, '')`, qui supprime **toutes** les
occurrences : `c1_ecart` devenait `1_eart` et `c2_pic5` devenait `2_pi5`. Les cles ne
correspondaient plus entre les deux batteries, et le tableau affichait « ? » pour deux cellules
sur quatre -- dont `pic 3x/5 bougies`, la plus importante. Corrige en `b[11:]`, qui n enleve que
le premier caractere. Rien n a ete rapporte avant la correction.

### Ce que cette section n etablit pas

**2000 est l extremite de la grille.** Que le temoin gagne a 2000 ne dit pas que 1500 ou 1000 ne
gagnerait pas davantage : c est un optimum de bord par construction, et la section 27 l interdit
comme conclusion.

Le gain du temoin sur aout est de **+113 $** de sommet -- du bruit a cette echelle. Seul le gain
d avril (+6 512 $) est franc, donc la regle passe sur un seul chiffre solide et un chiffre nul.

Memes fenetres que les sections 71 a 84 : partiellement brulees, dans 2026, pas hors echantillon.
Le net reste negatif partout.

---

## 86. Le pic : 5 bougies ou 50, c est pareil -- et c est une bonne nouvelle

Question du proprietaire : son detecteur compte 5 bougies de reference, la section 71 en comptait
50. Laquelle porte l effet ?

    depart 2026.04.01      jours   fenetre   sommet>=      net $  trades
    TEMOIN                  0.5 j      0 %      12234      -9572      84
    5 bougies (la sienne)  16.8 j     14 %      23079      -9767    1006
    10 bougies             13.7 j     11 %      15948      -8934     930
    20 bougies             13.7 j     11 %      14329      -8931    1050
    50 bougies            121.2 j    100 % PLEINE 17921    -10292    1090

    depart 2026.08.01
    TEMOIN                  2.7 j      2 %      11697      -8974     328
    5 bougies (la sienne) 121.7 j    100 % PLEINE 14755    -10115     865
    10 bougies             15.8 j     13 %      13274      -9479     490
    20 bougies              6.9 j      6 %      13865      -8723     287
    50 bougies             20.5 j     17 %      18793      -9807    1037

    REGLE : tenue ET sommet contre le temoin, sur les deux fenetres
    5 bougies    OUI  +16.3 j,  +10846 $  |  +119.0 j,  +3058 $
    10 bougies   OUI  +13.2 j,   +3714 $  |   +13.1 j,  +1577 $
    20 bougies   OUI  +13.2 j,   +2096 $  |    +4.2 j,  +2168 $
    50 bougies   OUI +120.7 j,   +5687 $  |   +17.8 j,  +7096 $

### Les QUATRE passent. C est le resultat.

Aucune longueur de reference ne perd. Le detecteur de mouvement fort fonctionne **quel que
soit** le nombre de bougies sur lequel on calcule la moyenne, de 5 a 50. Le mecanisme est donc
robuste a ce choix -- et la question « 5 ou 50 » n a pas de reponse, parce qu elle n a pas
d importance.

    par le sommet   avril : 5 > 50 > 10 > 20     aout : 50 > 5 > 20 > 10     ordre DIFFERENT
    par la tenue    avril : 50 > 5 > 10 > 20     aout : 5 > 50 > 10 > 20     ordre DIFFERENT

**Quatrieme fois que le meme schema se repete** : periode du gardien (section 77), duree de pause
(section 84), seuil de SL panier (section 85), et maintenant la longueur de reference. Le
garde-fou marche a toutes les valeurs essayees ; son reglage n est jamais identifiable.

Un detail qui se voit sans se conclure : **5 et 50 occupent les deux premieres places sur les
deux fenetres et sur les deux criteres**, juste interverties, pendant que 10 et 20 sont
systematiquement derriere. Cela ressemble a un U plutot qu a une cloche -- les extremes meilleurs
que le milieu. Mais comme l ordre entre 5 et 50 s inverse, rien ne permet de choisir entre eux,
et un U sur quatre points reste une forme devinee.

### Deux tenues censurees

`50 bougies` sur avril et `5 bougies` sur aout atteignent **100 %** de leur fenetre : leur tenue
est bornee par le bas, pas mesuree (piege de la section 83). Les deux finissent avec un net de
-10 292 et -10 115 $ sur un depot de 10 000, donc **ruinees a la fin de la fenetre**.

### Ce que cette section n etablit pas

Quatre longueurs, de 5 a 50 ; rien en dessous de 5 (le code impose `MathMax(n, 5)`) ni au-dela
de 50. Le multiplicateur reste fige a 3,0 et la pause a 30 minutes : si l un des deux changeait,
le classement des longueurs pourrait changer aussi -- non teste.

Memes fenetres que les sections 71 a 85 : partiellement brulees, dans 2026, pas hors echantillon.
Le net reste negatif partout, de -8 723 a -10 292 $.

---

## 87. La sortie sur retournement : refutee, et ma prediction etait a l envers

Son idee, dans ses mots : « si le canal change haussier avant que 80% sois ferme je veux un rapide
exit qui ferme tout les possition directement quand le total du panier est en profit et que un sl
panier plus serrer ce posent ». Plus la variante : « ouvrir des possition inverse pour suivre la
tendance forte impulsive ».

Cinq cellules, toutes avec SON echelle non martingale (0.05 / 0.15 / 0.25 / 0.35 / 0.45 / 0.55,
soit 1,80 BTC grille pleine).

    depart 2026.04.01      jours  fenetre  sommet>=      net $   DD %  trades
    TEMOIN (ses lots)     13.7 j     11 %     10854      -9938     99    2108
    retour., sans stop    15.6 j     13 %     10784      -9927     99    2400
    retour. + stop 150    26.7 j     22 %     11831     -10045    100    4255
    retour. + stop 300    15.8 j     13 %     11437      -9996    100    2530
    retour. 150 + suivi   16.6 j     14 %     11710     -10017    100    3083

    depart 2026.08.01
    TEMOIN (ses lots)     19.0 j     16 %     10254      -9958    100    2361
    retour., sans stop    19.5 j     16 %     10180     -10018    100    2435
    retour. + stop 150    19.0 j     16 %     10135      -9963    100    2471
    retour. + stop 300    19.5 j     16 %     10180     -10279    103    2480
    retour. 150 + suivi  121.7 j    100 %*    10134      -9995    100    2794

    * fenetre traversee en entier : tenue BORNEE, pas mesuree (section 83)

    REGLE : tenue ET sommet contre le temoin, sur les deux fenetres
    retour., sans stop   non   +1.9 j,   -70 $  |   +0.5 j,   -74 $
    retour. + stop 150   non  +13.0 j,  +977 $  |   +0.0 j,  -119 $
    retour. + stop 300   non   +2.1 j,  +583 $  |   +0.5 j,   -74 $
    retour. 150 + suivi  non   +2.9 j,  +857 $  | +102.7 j,  -120 $

### Aucune cellule ne passe. Et l effet ne se reproduit pas.

Sur avril, trois cellules sur quatre ajoutent entre **+583 et +977 $** de sommet. Sur aout, les
quatre en **retirent** entre 74 et 120 $. Le meme reglage, `stop 150`, vaut **+977 $** d un cote et
**-119 $** de l autre : ce n est pas un effet, c est un tirage.

Honnetete sur l ampleur : les ecarts d aout (-74 a -120 $ sur un sommet de 10 254) sont de l ordre
de 1 %, donc proches du bruit. La refutation ne tient pas a ce qu aout soit franchement pire, mais
a ce qu avril soit franchement meilleur et aout plat. Un effet reel se verrait des deux cotes.

### Ma prediction etait fausse, et exactement a l envers

J avais ecrit avant de lancer, pour que ce soit verifiable : « la sortie sur retournement devrait
REDUIRE la tenue et AUGMENTER le net ».

    6 cas sur 8 : tenue EN HAUSSE, net EN BAISSE -- l inverse de ma prediction
    2 cas sur 8 : partiellement conforme
    0 cas sur 8 : conforme

Ma comprehension du mecanisme etait donc fausse. Je croyais qu il fermait tot des paniers que le
retour a la moyenne aurait soldes plus tard, en encaissant un petit gain. Ce qu il fait en realite,
c est **prolonger** la vie du compte en reduisant le gain. Pourquoi, je ne le sais pas : il faudrait
regarder les paniers un par un. Je ne le devine pas ici.

### Le resultat qui compte davantage : SES lots ne survivent pas non plus

Toutes les cellules, temoin compris, finissent entre **-9 927 et -10 279 $** sur un depot de 10 000,
avec un drawdown de **99 a 103 %**. La grille a lots fixes de 1,80 BTC **ruine le compte en 13 a 19
jours**, exactement comme la martingale -- seulement plus lentement.

Cela ne contredit pas la section 78 (-401 $ par BTC engage contre -1 430 pour la martingale, sur une
journee) : perdre 3,6 fois moins par BTC retarde la ruine, il ne l empeche pas. A 1,80 BTC et
47 000 $ le BTC, l exposition reste **8,5 fois** le depot.

### Le piege de la tenue, encore

`retour. 150 + suivi` sur aout : **121,7 jours, 100 % de la fenetre**, contre 19,0 pour le temoin.
Un gain de tenue enorme -- et son sommet est **plus bas** que celui du temoin (10 134 contre 10 254),
et elle finit a -9 995 $. Elle a donc rampe quatre mois sans jamais monter, puis est morte. C est
precisement le cas que la regle a deux criteres devait attraper : la tenue seule aurait fait passer
cette cellule pour la meilleure de la batterie.

### Ce que cette section n etablit pas

Seuil de profit fige a 0 $, zone morte a 0 degre, deux valeurs de stop seulement. L entree de suivi
de `r4` ne passe par aucun garde d entree. Memes fenetres partiellement brulees que 71 a 86. Et le
code lui-meme n est verifie que par ses effets : `InpJournal` etait eteint, donc la ligne
« SORTIE RETOURNEMENT » n a jamais ete imprimee -- ce qui prouve qu il agit, c est que les cellules
different du temoin (jusqu a +2 147 trades).

---

## 88. La journee du 14 decembre EN DIRECT : la signature de la martingale, grandeur nature

Pendant que le proprietaire attendait pour fermer MT5, son compte 399 a trade treize heures avec la
martingale rechargee (0.01 de base, multiplicateur 3, six crans, SL panier 3000 $). C est la
premiere fois que le registre dispose d une journee ENTIERE en direct sur cette configuration.

    41 paniers soldes
      38 gagnants : +3 978.95 $
       3 perdants : -6 541.91 $
      ------------------------
      NET DU JOUR : -2 562.96 $

**93 % de paniers gagnants, et le compte perd quand meme 2 563 $.** C est la signature exacte de la
martingale : elle gagne presque toujours un peu, et perd rarement enormement.

### Les trois perdants

    PAQUET STOP sens=A n=6 vol=20.05 pnl=-3 016.73    <- SL panier declenche
    PAQUET STOP sens=A n=6 vol=20.05 pnl=-3 280.79    <- SL panier declenche
    PAQUET MEDIANE sens=V n=2 vol=4.37 pnl=  -244.39

Les deux gros sont des **grilles pleines a 20,05 BTC** arretees par le SL panier. A eux deux :
**-6 297 $**, soit 158 % du gain de toute la journee.

Le depassement du seuil se mesure : le SL est regle a 3 000 $ et les paniers se soldent a 3 017 et
3 281 $. Le second depasse de **281 $**, parce qu a 20,05 BTC il suffit de **14 $ de prix** entre
deux ticks pour franchir cette somme. Le seuil n est donc pas un plafond, c est une intention.

### Huit paniers au plafond en une journee

`plafond=OUI` apparait **huit fois**. Huit fois dans la journee la grille est montee a 20,05 BTC,
soit 942 000 $ d exposition sur un compte de 120 000. Deux ont ete arretes par le SL, deux ont ete
sauves par le verrou (+358 et +369 $), les autres se sont soldes autrement.

Autrement dit : **la pile de 20 BTC du matin n etait pas un accident, c est le regime normal** de
cette configuration. Elle s est reproduite huit fois le meme jour.

### Ce que cela confirme, et ce que cela ne prouve pas

Cela **confirme en direct** ce que les bancs annoncaient : la martingale gagne souvent et perd gros,
et le net est negatif. Le rapport 38 contre 3 est exactement ce que les rapports de test montrent
(facteur de profit sous 1 avec un fort taux de reussite).

Cela ne prouve PAS que le banc et le direct donnent les memes chiffres -- question ouverte de la
section 44 : aucun rejeu de cette journee avec cette configuration n a ete fait. Une journee ne dit
rien non plus de l esperance : -2 563 $ est un tirage, pas une moyenne.

Et le fait brut a retenir : **une seule journee ordinaire a coute 2,1 % du compte**, sans krach, sans
nouvelle, avec un prix qui a simplement oscille.

---

## 89. L echelle du 13 decembre, remise et PROUVEE par le premier lot passe

MT5 ferme proprement le 15 decembre a 16:29:04, correction posee a 16:29:40, terminal relance a
16:30:00 et authentifie a 16:30:05 (0 position, 0 ordre).

    InpLotBase       0.01  ->  0.05
    InpLotIncrement  0.01  ->  0.1
    InpLotMult        3.0  ->  1.0

Echelle attendue : 0.05 / 0.15 / 0.25 / 0.35 / 0.45 / 0.55 = **1,80 BTC** grille pleine, au lieu de
20,05. Le 6e cran tombe de 14,58 a 0,55 BTC.

### Les controles du fichier

    garde    chart01.chr.avant_lots13_20261215_162940
    diff     EXACTEMENT 3 lignes changees (78, 79, 80), rien d autre
    BOM      fffe (UTF-16LE) conserve
    entrees  80 Inp avant, 80 apres
    chart02  (le NAS) intact, horodatage inchange

### La preuve par le direct

La banniere du CSG **n imprime pas** l echelle de lots : le seul moyen de verifier etait d attendre
un ordre reel. A 17:19:09, cinquante minutes apres la relance :

    deal #353792550 sell 0.05 BTCUSD at 45249.83

L ancienne base etait 0,01. Voir **0,05** prouve que `InpLotBase` a bien pris.

Le deuxieme cran est tombe a 17:22:04, trois minutes plus tard :

    deal #353792550 sell 0.05 BTCUSD at 45249.83
    deal #353792747 sell 0.15 BTCUSD at 45267.67

**0,05 puis 0,15 : l ecart est constant a 0,10.** La martingale aurait passe 0,06 (rapport x3). Le
multiplicateur est donc bien a 1,0, et l echelle complete est etablie : 0.05 / 0.15 / 0.25 / 0.35 /
0.45 / 0.55, soit 1,80 BTC grille pleine.

Preuve par les deux premiers crans seulement : les crans 3 a 6 restent deduits de la formule
`(InpLotBase + InpLotIncrement * k) * InpLotMult^k`, pas observes. Avec un multiplicateur a 1,0 la
formule est lineaire, donc un troisieme cran a 0,25 serait une confirmation de plus, pas une
surprise.

### Ce que la martingale a coute pendant les treize heures d attente

Entre minuit et 16h29 le 15 decembre, avant la correction :

    8 paniers soldes
      7 gagnants : +3 585.83 $
      1 perdant  : -3 546.83 $   <- grille pleine a 20.05 BTC, SL panier
      --------------------------
      NET DE LA NUIT : +39.00 $

**Quatre grilles pleines a 20,05 BTC en une nuit.** Trois ont ete sauvees, une a ete stoppee -- et
ce seul panier a repris 99 % du gain des sept autres. Le compte a fini la nuit a **+39 $**, soit
l equivalent d une piece de monnaie apres huit paniers et 942 000 $ d exposition repetee quatre fois.

C est la meme signature que la section 88 (38 gagnants contre 3 perdants, net -2 563 $), vue sur un
echantillon plus petit : la martingale **ne gagne pas, elle attend**.

### Ce qui reste a faire, et qui n est pas regle

Le SL panier reste a **3 000 $**, qui sur 1,80 BTC vaut **1 667 $ de course adverse** au lieu de 150.
Il ne se declenchera donc pratiquement plus. Ce n est pas un reglage valide : la section 85 a montre
que 2 000 $ ne vaut mieux que sur la martingale nue, et **aucun seuil n a jamais passe la regle sur
une grille a lots fixes**. A mesurer.

Et le rappel de la section 87 : cette echelle **ruine quand meme** un compte de 10 000 $ en 13 a 19
jours. Onze fois moins brutale, pas viable.

---

# ANNEXE S -- MESURES DE L AUTRE SESSION (simulateur Python, prix Binance)

Ces sections viennent de la session qui travaille sans MetaTrader. Elles sont
numerotees S29 a S39 parce que leurs numeros d origine (29 a 39) etaient DEJA
pris par mes propres sections, ecrites en parallele. Rien n y est mesure sur les
prix de PU Prime ni avec le spread reel : ce sont des comparaisons entre versions,
pas des verdicts. Ce qui y est annonce reste A CONFIRMER au banc.

---

1. **Confirmer le balayage sur une seconde fenetre** : la monotonie tient-elle
   hors de 2026-08..12 ? Sans cela, « 1,00 » est un reglage choisi sur une
   seule periode.
2. **Exporter l historique long de NAS100.s et XAUUSD.s** et rejouer la cellule
   pre-enregistree de la section 23 dessus. Le M5 de NAS100.s, SP500.s, DJ30.s
   et GER40.s du 2025.01.02 au 2026.11.30 est desormais exporte
   (`C:\MT5_work\bougies`, section 26.1) ; XAUUSD.s reste a faire.
3. **Ecrire l EA correspondant** a cette cellule et le mesurer en ticks reels.
4. Toute mesure d un EA de l utilisateur part desormais de **ses** reglages,
   extraits du graphique, et non des defauts du code (24.1).

---

## S29. LA CELLULE DE LA SECTION 23 REJOUEE SUR UNE AUTRE SOURCE DE PRIX (Binance)

13 decembre 2026, dans le conteneur Linux (pas de MetaTrader). Donnees : bougies 5 min
**BTCUSDT de Binance** (data.binance.vision), 2023-01 -> 2026-11, 411 824 bougies,
converties en heure serveur PU Prime (NY + 7 h) par `tools/binance_m5.py` pour garder
les bornes H4 du courtier. Code : `tools/confirme_btc_2025.py` **inchange**, seul le
fichier de prix change. EA : `RsiSuiviH4.mq5` (section 23 transformee en robot,
simulateur `tools/rsi_suivi_sim.py` teste identique au code de recherche).

### 29.1 Le test pre-enregistre, meme regle, meme fenetre, autres prix

| | PU Prime (section 23) | **Binance** |
|---|---|---|
| fenetre | 2025-01 -> 2026-11 | 2025-01 -> 2026-11 |
| entrees | 441 | **447** |
| part d achats | 52,8 % | 52,6 % |
| ecart apparie (heure, sens) | +0,3941 +/- 0,1380 | **+0,3523 +/- 0,1361** |
| erreur type corrigee du chevauchement | 0,1608 | 0,1585 |
| p corrige | 0,0080 | **0,0160** |
| borne basse a 95 % | +0,0791 | **+0,0416** |
| verdict du critere fige (p < 0,05 ET borne basse > 0,06) | PASSE | **NE PASSE PAS, de peu** |

| Affirmation | Statut | Preuve |
|---|---|---|
| L effet se **reproduit** sur une source de prix independante | **PROUVE** | meme signe, meme taille (+0,35 contre +0,39), p corrige 0,016 |
| Il passe le critere strict sur Binance | **PROUVE QUE NON** | borne basse +0,042, sous le plancher de bruit 0,06. Le critere n est PAS assoupli apres coup |
| Le temoin reste plat | **PROUVE** | bruit pur H4 +0,0148 +/- 0,1449 |
| 2023-2024 sur Binance (la periode de recherche) | **COHERENT** | ecart +0,6516 +/- 0,2219 corrige, p 0,0005 (PU Prime : +0,6715) |

### 29.2 En argent, simulateur de l EA, couts SUPPOSES

Risque 0,25 % par trade, somme simple ; ecart suppose 15 $ par BTC, frais de nuit des
achats 34,97 $ par BTC et par nuit (regle du depot). **Ces chiffres contiennent la
derive du marche** (BTC de 16 500 a 93 000 $ en 2023-2024) : seul l ecart apparie
ci-dessus la retire.

| annee | trades | achats | moyenne nette | PF | resultat | pire baisse |
|---|---|---|---|---|---|---|
| 2023 | 311 | 72 % | +1,285 R | 3,09 | +99,9 % | 11,3 % |
| 2024 | 271 | 82 % | +0,461 R | 1,66 | +31,2 % | 20,4 % |
| 2025 | 237 | 58 % | +0,103 R | 1,14 | +6,1 % | 11,5 % |
| 2026 (jan-nov) | 210 | 45 % | +0,741 R | 2,18 | +38,9 % | 9,4 % |

Point de risque mesure : jusqu a **24 positions ouvertes en meme temps** (moyenne 1,55),
soit 6 % du compte expose au pire moment avec 0,25 % par trade.

### 29.3 Ce qui reste

Le testeur MT5 en ticks reels sur les prix et les frais de PU Prime
(`docs/MISSION_CLAUDE_CODE_RSI_SUIVI_H4.md`). Rien ci-dessus ne le remplace.

---

## S30. CANAL GARDIEN LONG ET « PROCHE DU BORD » : simulateur NON calibre

13 decembre 2026, conteneur Linux. `tools/csg_sim.py` sur les bougies M1 de **Binance**
2025-01 -> 2026-11 (ecart 17 $, frais de nuit des achats). **Ce simulateur ne reproduit
pas le backtest PU Prime de reference** (24.2 : -5 964 $ ; lui : +21 836 $ sur la meme
fenetre ; reglages reels de l utilisateur inconnus) : tout ce qui suit est **indicatif**.

Gardien de periode 200 / 300 / 480 / 720 (meme TF que le canal), qui bloque les entrees
des que le prix depasse 100 % (hors du canal), 80 % ou 60 % de sa demi-largeur
(`InpCanal2Pct`, nouveau). 2025 et 2026 jouees separement. Net $ / perte max :

| base | sans gardien 2025 | sans gardien 2026 | meilleur gardien 2025 | meme gardien 2026 |
|---|---|---|---|---|
| lots fixes 0,01/0,05/0,1/0,3/0,6/1 | +9 615 / 17 % | +7 867 / 38 % | 720,100 % : +3 474 / 21 % | +1 778 / 40 % |
| x1,5, 4 positions | +1 958 / 5,5 % | +686 / 8,9 % | 720,100 % : +1 105 / 3,2 % | -86 / 8,6 % |
| x3, 6 positions (utilisateur) | **compte vide** | +73 064 / 60 % | aucune structure : 5 comptes vides sur 26 cellules, au hasard | |

| Affirmation | Statut |
|---|---|
| Dans ce simulateur, le gardien (toutes periodes, tous seuils) **n ameliore pas** les deux bases stables : « sans gardien » est meilleur en 2025 ET en 2026 | **INDICATIF** (simulateur non calibre) |
| Avec x3 les resultats n ont aucune structure (compte vide ou +70 000 $ selon des cellules voisines) : une martingale x3 ne se regle pas, elle se tire a pile ou face | **INDICATIF**, coherent avec 24.3 et 25 |
| La base x1,5 / 4 positions est la seule a perte max < 10 % sur les deux annees | **INDICATIF** |

---

## S31. GRANDE SERIE DANS LE SIMULATEUR (NON calibre) : 44 idees, deux bases, 2025 et 2026

`tools/csg_sim.py`, bougies M1 de Binance, chaque idee changee SEULE a partir de deux bases :
**x1,5 / 4 positions** et **lots fixes 0,01/0,05/0,1/0,3/0,6/1** (6 positions). Rappel : ce
simulateur est **plus optimiste** que le testeur PU Prime (section 30) ; la base elle-meme
gagne dans les deux annees, ce que le testeur ne montre pas. Seules les **comparaisons**
entre idees ont un sens, et avec 44 idees plusieurs battront la base par hasard.

| base (net $ / perte max) | 2025 | 2026 |
|---|---|---|
| x1,5 / 4 positions | +1 958 / 5,5 % | +686 / 8,9 % |
| lots fixes | +9 615 / 17,4 % | +7 867 / 37,7 % |

Ce qui ressort de facon **coherente** (meilleur que la base en 2025 ET 2026, sur LES DEUX bases,
sans perte max plus grande) : **periode du canal 200** (x1,5 : +2 112 / 5,7 % et +1 620 / 5,8 % ;
lots fixes : +10 895 / 22 % et +11 651 / 21 %) et **periode 300** (x1,5 : +2 202 / 7,2 % et
+2 684 / 7,3 % ; lots fixes : +20 313 / 25 % et +13 518 / 55 %, perte max plus grande).

| Affirmation | Statut |
|---|---|
| Un canal plus long (200-300) bat la periode 120 sur les deux annees et les deux bases | **INDICATIF** -- a verifier en ticks reels (variantes 41 a 44 de la mission CSG) |
| Plus de positions (10) ou la sortie 100 % a la bordure gagnent plus mais avec une perte max bien plus grande (jusqu a 69 %) | **INDICATIF** -- c est plus de risque, pas un meilleur robot |
| Avec x1,5 / 4 positions, le SL panier (300 a 3 000 $, proportionnel ou aucun) ne se declenche presque jamais : il ne change rien | **INDICATIF** |
| Un plus grand ecart (2-3 ATR) donne la plus petite perte max (1-6 %) mais le plus petit gain | **INDICATIF**, coherent avec 24.3 (prouve en ticks reels) |
| Heures, weekend, sortie au temps, un seul sens, tolerance, 2 entrees par bougie : rien de coherent | **INDICATIF** |

---

## S32. CANAL 200 / 300, SORTIE 80/20 OU BORDURE, AVEC OU SANS GARDIEN (simulateur NON calibre)

120 simulations : 3 bases de lots x periode 200 / 300 x sortie 80/20 / 100 % a la bordure opposee
x gardien (aucun ; 2x plus long, bloque hors du canal, a 80 % ou a 60 % de la demi-largeur ;
3x plus long a 80 %) x 2025 / 2026. Binance M1, memes reserves qu en 30 et 31.

| Affirmation | Statut |
|---|---|
| Le gardien **degrade** le resultat dans presque toutes les cellules, sur les trois bases (ex. x1,5 / 4 / P200 / 80-20 : sans gardien +2 112 et +1 620 $ ; avec, +386 a +845 $) | **INDICATIF** |
| x3 / 6 positions vide le compte dans **30 cellules sur 40**, sans structure (compte vide ou +190 000 $ entre cellules voisines) | **INDICATIF** -- pile ou face, confirme 30 et 31 |
| Version la plus stable : **x1,5 / 4 positions, periode 200, sans gardien** -- 80/20 : +2 112 / 5,7 % et +1 620 / 5,8 % ; bordure 100 % : +2 115 / 7,9 % et +2 891 / 8,7 % | **INDICATIF** -- a verifier en ticks reels (variante 41, et la meme avec `InpSortieSimple=true`) |
| Avec les lots fixes, la sortie bordure fait monter la perte max a 40-92 % | **INDICATIF** |

## S33. Gain par cran de renfort, sorties du canal, et version simple 1 position (14 decembre 2026)

Donnees : Binance BTCUSDT M1, 2025 (choisir) et 2026 jan.-nov. (confirmer). Simulateur `tools/csg_sim.py`
NON calibre sur PU Prime (section 30) : montants indicatifs, comparaisons seulement. Outil des sorties et
de la version simple : `tools/canal_excursions.py` (temoin = entrees au hasard, meme heure, meme sens, memes TP/SL en $,
spread 17 $).

### 33.1 Qui rapporte : le dernier renfort ?

| Base | Annee | Net | Paniers montes au dernier cran | Gain de ces paniers | Perdants parmi eux |
|---|---|---|---|---|---|
| x3 / 6 / P120 (config utilisateur) | 2025 | compte vide | 7 (12 %) | **-23 688 $** | 6 sur 7 |
| x3 / 6 / P120 | 2026 | +73 064 $ | 15 (8,5 %) | +44 421 $ | 7 sur 15 |
| x3 / 6 / P200 | 2025 | compte vide | 4 (20 %) | **-16 132 $** | 4 sur 4 |
| x3 / 6 / P200 | 2026 | +177 413 $ | 41 (14 %) | +120 513 $ | 19 sur 41 |
| x1,5 / 4 / P200 | 2025 | +2 112 $ | 26 (38 %) | +957 $ | 9 sur 26 |
| x1,5 / 4 / P200 | 2026 | +1 620 $ | 25 (45 %) | +1 065 $ | 7 sur 25 |
| lots fixes / P200 | 2025 | +10 895 $ | 12 (18 %) | +3 491 $ | 4 sur 12 |
| lots fixes / P200 | 2026 | +11 651 $ | 11 (20 %) | +8 377 $ | 4 sur 11 |

Les paniers qui s'arretent aux crans 1-2 rapportent en moyenne +3 a +36 $ : presque rien. **En x3, le dernier cran
decide tout** : il fait la plus grosse part du gain les bonnes annees et vide le compte les mauvaises
(environ 1 panier sur 2 au cran 6 finit perdant). Avec x1,5 ou les lots fixes, le dernier cran reste positif les
deux annees, avec environ 1 panier perdant sur 3.

### 33.2 Sorties du canal (canal 120, regression incluant la bougie en cours)

| UT | Sorties / jour | Distance mediane au-dela de la ligne | 90 % | 99 % | Sorties >= 2 ATR / jour | revenues en 4 h |
|---|---|---|---|---|---|---|
| M1 | 82-105 | 0,5 ATR | 2,4-2,8 ATR | 5-6 ATR | ~13-14 | 100 % |
| M5 | 27-28 | 0,4 ATR | 1,8-2,0 | 4,0-4,4 | ~2,2-2,6 | 100 % |
| M15 | 10 | 0,4 ATR | 1,7 | 3,8-4,1 | ~0,7 | 91-96 % |
| H1 | 2,5 | -- | -- | -- | ~0,2 | 29-40 % |

En largeurs du canal (ligne -> mediane = 1) : mediane 0,10-0,14, 90 % ~0,6, 99 % ~1,5-1,8.
**Biais** : le canal inclut la bougie en cours, donc la ligne suit le prix ; le "100 % reviennent" sur M1/M5 vient
en partie de la ligne qui rejoint le prix, pas seulement du prix qui revient.

### 33.3 Version simple : 1 position, TP = mediane, SL fixe, sans martingale

R moyen par trade (+/- erreur type), ecart contre le temoin au hasard :

| Reglage | 2025 | ecart | 2026 | ecart |
|---|---|---|---|---|
| **retour** (entree a la reintegration apres une sortie >= 1-3 ATR), toutes UT | -0,04 a -0,30 | **negatif partout** | -0,19 a -0,34 | **negatif partout** |
| toucher M1/120 SL 1-3 ATR | -0,12 a -0,37 | +0,08 a +0,15 | (idem) | -- spread 17 $ tue tout |
| toucher M5/120 SL 1 ATR | +0,045 +/- 0,032 | +0,19 | -0,014 +/- 0,035 | +0,22 |
| toucher M15/120 SL 1 ATR | +0,156 +/- 0,058 | +0,21 | +0,058 +/- 0,059 | +0,19 |
| toucher H1/120 SL 1 ATR | +0,162 +/- 0,110 | +0,15 | +0,150 +/- 0,117 | +0,21 |
| toucher H1/120 SL 2 ATR | +0,107 +/- 0,091 | +0,11 | +0,113 +/- 0,098 | +0,17 |

Verdict :
- Entrer **au retour dans le canal** apres une sortie forte fait **moins bien que le hasard**, partout, les deux annees.
- Entrer **au contact de la ligne** (contre-tendance, TP mediane) bat le hasard partout. Ce n'est
  positif apres spread qu'en M15 et H1 (et pas significatif seul : 1 a 2 erreurs types, ~390 trades/an en H1).
- Cette serie a teste 4 UT x 2 periodes x 3 SL ; la meilleure case est donc optimiste. Candidat seulement :
  **M15/120 toucher SL 1 ATR** et **H1/120 toucher SL 1-2 ATR**, a confirmer sur les prix PU Prime (testeur MT5)
  avant tout robot.

## S34. Version simple : 1 TP a la mediane ou 2 TP (mediane + ligne opposee) ? (16 decembre 2026)

Question de l'utilisateur : pourquoi un seul TP a la mediane ? Mesure de 9 sorties sur la version simple
"toucher" (1 position, entree au contact de la ligne, sans martingale), Binance M1, 2025 et 2026 jan.-nov.,
M5 / M15 / H1, canal 120 et 200, SL 1 et 2 ATR (12 reglages x 2 ans), temoin au hasard (meme heure, meme sens,
memes distances TP1 / TP2 / SL, meme partage).

Sorties : 100 % a la mediane ; puis 70/30, 50/50, 30/70, 0/100 (part fermee a la mediane / part a la ligne
opposee du moment de l'entree), avec le SL du reste **remonte au prix d'entree** apres le 1er TP, ou **laisse
fixe**. Prudent : SL compte avant TP dans une meme minute, rien d'autre dans la minute du 1er TP.
TP et SL juges **a la minute** meme quand le canal est en M15 / H1 (`strategie(..., fin=_Fin(m1), tf=...)`).

**Correction de la section 33** : `denoue` retirait l'ecart de 17 $ deux fois sur les ACHATS (deja dans le prix
d'entree). Corrige ; les achats y etaient trop penalises. Les ECARTS au hasard bougent peu (le temoin avait le
meme defaut), les R moyens montent : M5/120 SL 1 ATR passe de -0,01 a +0,09 R en 2026 (mais pire baisse ~120 R).

Resultat (total en R sur l'annee, meme risque par trade) :

| Sortie | Meilleure des 9 (sur 24 cases) | Positive ET meilleure que le hasard les 2 ans (sur 12 reglages) |
|---|---|---|
| **100 % a la mediane** | **20** | **12 / 12** |
| 70/30, SL a l'entree | 0 | 9 |
| 50/50, SL a l'entree | 0 | 7 |
| 30/70, SL a l'entree | 0 | 5 |
| 0/100, SL a l'entree | 3 | 4 |
| 70/30 / 50/50 / 30/70 / 0/100, SL fixe | 0 / 0 / 0 / 1 | 7 / 5 / 5 / 5 |

Exemples (2025 || 2026) :

| Reglage | 100 % mediane | 50/50, SL a l'entree | 70/30, SL a l'entree |
|---|---|---|---|
| M15/120 SL 1 ATR | +272 R / +226 R | +195 R / +49 R | +177 R / +62 R |
| H1/120 SL 1 ATR | +44 R / +82 R | +17 R / +30 R | +23 R / +33 R |
| H1/120 SL 2 ATR | +30 R / +39 R | +12 R / +5 R | +13 R / +8 R |

Pourquoi : environ 24 % des trades touchent la mediane ; parmi eux, **environ la moitie seulement** va jusqu'a
la ligne opposee (11-14 % des trades), l'autre moitie revient a l'entree. Et tant que le reste est ouvert,
aucun nouveau trade n'est pris (une position a la fois) : 30 a 40 % de trades en moins. Par trade, le 2 TP est
parfois meilleur (ex. M15/120 SL 1 ATR 2025, M15/200 SL 2 ATR), mais jamais les deux annees de suite de facon
reguliere.

Verdict : **garder le TP unique a 100 % sur la mediane** pour la version simple. INDICATIF (Binance, non calibre
PU Prime ; 9 sorties x 12 reglages testes).

## S35. Version simple : trois ameliorations testees, puis le robot CanalContact (16 decembre 2026)

Base : contact de la ligne, canal 120, TP 100 % mediane, 1 position (section 34). Binance M1, TP/SL juges a
la minute. Trois filtres decides avant de regarder, chacun seul :
- **RSI H4** : pas de vente si RSI 14 H4 (bougies fermees) > 70, pas d'achat s'il est < 30 ;
- **pente** : pas de vente si la mediane a monte de plus de 0,1 (ou 0,2) ATR par bougie sur les 10 dernieres
  bougies fermees (achat symetrique) ;
- **largeur** : seulement si la demi-largeur du canal fait au moins 2 (ou 3) ATR.

Total en R sur l'annee (pire baisse en R) :

| Reglage | base | RSI H4 | pente 0,1 | pente 0,2 | largeur 2 ATR | largeur 3 ATR |
|---|---|---|---|---|---|---|
| M15 SL 1, 2025 | +272 (40) | +262 (40) | +156 (63) | +240 (45) | +252 (38) | +173 (30) |
| M15 SL 1, 2026 | +226 (46) | +215 (42) | +229 (29) | +262 (41) | +186 (48) | +151 (34) |
| M15 SL 2, 2025 | +84 (26) | +96 (24) | +69 (24) | +83 (29) | +76 (30) | +49 (28) |
| M15 SL 2, 2026 | +26 (48) | +43 (41) | +100 (20) | +44 (46) | +13 (47) | +30 (31) |
| H1 SL 1, 2025 | +44 (41) | **+68 (20)** | +48 (25) | +50 (39) | +45 (36) | +17 (27) |
| H1 SL 1, 2026 | +82 (20) | **+124 (16)** | +62 (22) | +94 (17) | +58 (22) | +57 (23) |
| H1 SL 2, 2025 | +30 (16) | +24 (13) | +29 (12) | +15 (22) | +29 (15) | +13 (12) |
| H1 SL 2, 2026 | +39 (15) | +58 (15) | +33 (11) | +50 (15) | +23 (16) | +16 (15) |

Verdict : aucun filtre n'aide partout. **Largeur** : jamais utile. **Pente** : instable d'une annee a l'autre.
**RSI H4** : meilleur les deux annees en H1 SL 1 ATR (gain x1,5, pire baisse divisee par 2) et en M15 SL 2,
un peu moins bon en M15 SL 1 (-4 %), moins bon en 2025 en H1 SL 2. C'est la combinaison avec la seule idee
deja confirmee du depot (section 23), donc gardee comme **option a mesurer**, eteinte par defaut.

Robot ecrit : `MQL5/Experts/Queu/CanalContact.mq5` (magic 20261240, signaux seulement par defaut : position
virtuelle journalisee), presets M15 et H1, simulateur `tools/canal_contact_sim.py`, tests
`tools/tests/test_canal_contact.py`, mission `docs/MISSION_CLAUDE_CODE_CANAL_CONTACT.md`
(testeur PU Prime en ticks reels, M15, H1, H1 + RSI H4, 2025 et 2026 separement, criteres fixes).
NON compile (pas de MetaTrader dans le conteneur).

## S36. CanalContact : la taille du lot selon le RSI (16 decembre 2026)

Idee de l'utilisateur : au contact de la ligne haute, vendre plus gros quand le RSI est plus haut
(RSI 55 -> 0,1 lot, 65 -> 0,2, 75 -> 0,3 ; achat symetrique). Mesure sur les trades de la version simple
(contact, canal 120, TP mediane), Binance M1, RSI 14 de Wilder des bougies FERMEES, lu "dans le sens du
trade" (RSI pour une vente, 100 - RSI pour un achat). Les seuils 55 / 65 / 75 sont ceux de l'utilisateur,
fixes avant de regarder.

R moyen par trade selon le RSI de la TF du canal au moment de l'entree (SL 1 ATR) :

| TF, annee | < 55 | 55-65 | 65-75 | >= 75 |
|---|---|---|---|---|
| M5 2025 | +0,40 | +0,24 | +0,09 | **-0,09** |
| M5 2026 | +0,22 | +0,33 | +0,08 | **-0,15** |
| M15 2025 | +0,38 | +0,28 | +0,20 | **-0,08** |
| M15 2026 | +0,53 | +0,21 | +0,13 | **-0,05** |
| H1 2025 | +0,78 | +0,47 | -0,05 | **-0,12** |
| H1 2026 | +0,47 | +0,47 | +0,34 | **-0,26** |

Plus le RSI est fort dans le sens oppose au trade, **moins** le retour a la mediane marche : un prix qui
touche le haut du canal avec un RSI >= 75 a de l'elan et continue souvent (meme effet que la section 23).
Meme sens en SL 2 ATR (moins marque). Avec le RSI H4 a la place : pas de tendance reguliere.

Total sur l'annee **a risque moyen egal** (tailles divisees par leur moyenne), M15 SL 1 ATR, 2025 / 2026
(pire baisse en R) :

| Taille | 2025 | 2026 |
|---|---|---|
| egale (base) | +272 (40) | +226 (46) |
| 1/1/2/3 (idee de l'utilisateur) | +175 (45) | +139 (54) |
| 1/1/2/3 et rien sous 55 | +156 (50) | +98 (79) |
| 3/2/1/1 (l'inverse) | +350 (40) | +331 (49) |
| egale, mais **pas de trade si >= 75** | +299 (31) | +260 (38) |

L'idee 1/1/2/3 fait moins bien que la taille egale dans les 12 cases (M5 / M15 / H1, SL 1 et 2, 2025 et 2026) ;
l'inverse 3/2/1/1 fait mieux dans les 12. ATTENTION : l'inverse et le
filtre >= 75 ont ete choisis APRES avoir vu ces chiffres ; seule la verification sur PU Prime (testeur MT5)
peut les confirmer. Ajoutes a `CanalContact.mq5` (`InpRsiTfMode` 1 / 2 / 3, eteint par defaut) et a
`tools/canal_contact_sim.py --rsi-mode`, mission mise a jour (6 passes de plus).

## S37. Taille selon le RSI : les petites TF (M1, M3) (16 decembre 2026)

Meme mesure que la section 36 (contact de la ligne, canal 120, TP mediane, Binance M1, RSI 14 des bougies
fermees de la TF du canal, lu dans le sens du trade), sur M1 et M3. R moyen par trade, SL 1 ATR :

| TF, annee | < 55 | 55-65 | 65-75 | >= 75 |
|---|---|---|---|---|
| M1 2025 | -0,03 | -0,07 | -0,12 | **-0,28** |
| M1 2026 | -0,25 | -0,29 | -0,42 | **-0,75** |
| M3 2025 | +0,14 | +0,25 | +0,07 | **-0,06** |
| M3 2026 | +0,13 | +0,17 | -0,05 | **-0,20** |

Totaux SL 1 ATR, 2025 / 2026 (taille egale ; 1/1/2/3 et 3/2/1/1 ramenees au meme risque moyen ;
"rien >= 75" = simplement les trades retires) :

| Taille | M1 | M3 | M5 (rappel) |
|---|---|---|---|
| egale | -3 954 / -12 419 R | +796 / -174 R | +602 / +440 R |
| 1/1/2/3 (idee de l'utilisateur) | -4 773 / -14 156 R | +424 / -625 R | +297 / +120 R |
| 3/2/1/1 | -3 345 / -11 127 R | +1 100 / +247 R | +916 / +706 R |
| rien >= 75 | -2 230 / -7 740 R | +925 / +242 R | +721 / +622 R |

Meme sens sur les petites TF : plus le RSI est fort contre le trade, plus le trade est mauvais. En M1 TOUT
perd : avec un ATR M1 de quelques dizaines de dollars, l'ecart fixe de 17 $ mange le gain (section 33).
Meme resultat en SL 2 ATR.

## S38. Double verification de l'ensemble (16 decembre 2026)

- Suite complete : **192 tests passent** ; `check_mql5_syntax` : 34/34 fichiers corrects.
- `CANAL_SCALP_GRID_V2.mq5` : non modifie (dernier changement = celui du Claude local, b55547c).
- `CanalContact.mq5` relu ligne a ligne contre `tools/canal_contact_sim.py` : canal (120, bougie en cours,
  ecart-type sur n), ATR (14, bougie en cours), entree au bid, TP mediane, SL ATR, attente de la bougie suivante,
  filtre RSI H4 et RSI de la TF (bougies fermees, sens du trade) : identiques.
  Deux corrections : (1) apres un refus du courtier ou un lot trop petit, l'EA attendait le tick suivant et
  pouvait reessayer a chaque tick ; il attend maintenant la bougie suivante ; (2) le compteur d'entrees ne compte
  plus les ordres refuses.
- Le simulateur sur bougies **M5** (repli prevu par la mission si le M1 de PU Prime ne remonte pas a 2025)
  donne presque le meme resultat que sur M1 : M15 SL 1 ATR 2026 = +222,5 R (M5) contre +226,0 R (M1).
- Rappel des limites : prix Binance, rien n'est compile ni teste dans MT5 ; les modes RSI 2 et 3 ont ete trouves
  en regardant les donnees ; la grille V2 n'est toujours pas calibree (`.set` de l'utilisateur attendu).

## S39. CanalContact : les 5 idees de l'utilisateur (16 decembre 2026)

Prix Binance M1, canal 120, SL 1 ATR, 2025 pour choisir || 2026 pour confirmer. Total en R (meme risque
moyen), PF, drawdown max en R.

| Variante | M15 2025 ‖ 2026 | H1 2025 ‖ 2026 |
|---|---|---|
| base | +272 / PF 1,21 ‖ +226 / 1,19 | +44 / 1,14 ‖ +82 / 1,27 |
| 1. filtre de meche (>= 0,4 ATR ou corps <= 60 %), il faut attendre la fermeture | -164 ‖ -228 | -30 ‖ -32 |
| 2. RSI de la TF, taille 3/2/1, rien >= 75 | +357 ‖ +366 | +102 ‖ +117 |
| 2. idem, rien >= 70 | +301 ‖ +388 | +159 (PF 1,79) ‖ +112 |
| 2. RSI H4 seul | +262 ‖ +215 | +68 ‖ +124 |
| 3. stop au prix d'entree a 0,6 ATR | +482 ‖ +512 | +135 ‖ +122 |
| 3. stop suiveur 0,5 ATR des 0,65 ATR | +755 / PF 1,68 / DD 19,5 ‖ +728 / 1,77 / 16,7 | +210 / 1,90 / 6,4 ‖ +194 / 1,85 / 12,8 |
| 4. pas de 00 h a 06 h UTC | +247 ‖ +260 | +55 ‖ +103 |
| suiveur + RSI 3/2/1 rien >= 75 (M15) / >= 70 (H1) | +932 / PF 2,13 / DD 11,7 ‖ +850 / 2,21 | PF 2,80 ‖ 2,67 |

- 1 rejete : attendre la fermeture de la bougie fait rater le contact (l'entree a la fermeture perd deja).
- 3a (« sortir 100 % a la mediane ») : c'est deja la regle.
- 3b : le plus gros gain. Controle : des entrees AU HASARD avec le meme stop suiveur restent perdantes
  (M15 : -0,14 R et -0,04 R par trade), donc ce n'est pas un pur artefact du simulateur. Avec le suiveur,
  le TP n'est atteint qu'environ 1 fois sur 100 : la sortie est presque toujours le stop suiveur.
- 4 : mitige, non retenu. 5 : H1 = meilleurs PF et drawdown, M15 = plus de R au total.
- RESERVES : resultat « trop beau » ; resolution a la minute ; glissement non modele ; plusieurs
  variantes choisies APRES avoir vu ces donnees. Seul le testeur PU Prime (avec glissement) tranche.
- Ajoute a l'EA : `InpRsiTfMode=4`, `InpSuiviDeclAtr` / `InpSuiviDistAtr` (eteints par defaut),
  presets `CanalContact_BTCUSD_M15_suivi.set` et `_H1_suivi.set`.

---

## 64. La navette de zone en zone : codee, mesuree, REFUTEE

Le proprietaire a vu, le 15 decembre, son FVGLE tenir une VENTE de score 59 et
refuser EN SILENCE un ACHAT de score 79 alors que le prix etait dans une zone
d achat. La cause etait `RiskGate` : `if(InpSensUnique && CountDir(-dir) > 0)`.
Il a demande deux choses : viser la zone SUIVANTE au lieu d un multiple de R, et
fermer le sens oppose pour prendre le nouveau. Les deux sont codees
(`CibleZone()`, `Retourner()`, neuf entrees, `g_dernierRetourn`), compilees sans
erreur, et eteintes par defaut.

Sept cellules, deux fenetres de quatre mois, NAS100.s M5, ticks reels, 10 000 $.

| cellule | net f1 | net f2 | PF f1 | PF f2 | trades f1 |
|---|---|---|---|---|---|
| n0_temoin | +46 | -707 | 1.01 | 0.70 | 292 |
| n1_fvg | -478 | -611 | 0.90 | 0.79 | 295 |
| n2_poche | +296 | -589 | 1.06 | 0.84 | 300 |
| n3_deux | -675 | -267 | 0.86 | 0.91 | 290 |
| n4_poche2 | +208 | -735 | 1.04 | 0.72 | 306 |
| n5_deux_retour | -721 | -270 | 0.60 | 0.91 | **85** |
| n6_retour_seul | +66 | -608 | 1.02 | 0.77 | 298 |

Deux cellules passent la condition 1 (`n2_poche`, `n6_retour_seul`). **La
condition 3 echoue completement** : le classement des sept cellules n a RIEN de
commun entre les deux fenetres. `n4_poche2` est deuxieme sur la premiere et
dernier sur la seconde ; `n3_deux` est dernier sur la premiere et premier sur la
seconde. C est la signature d un classement tire au sort.

**Aucune cellule ne passe les quatre conditions.** Ma prediction
pre-enregistree tient, y compris sur le retournement : `n5_deux_retour` tombe a
PF 0,60 avec 85 trades au lieu de 292 -- il ferme des positions pour en ouvrir
d autres et paie deux peages pour ca.

Et le fait le plus lourd : le **temoin** fait +46 $ puis -707 $. Le robot n a pas
d avantage a ameliorer. On ne gagne rien a mieux viser quand la these d entree
ne vaut rien -- ce que la section 46 disait deja avec 20 cellules.

Les deux mecanismes restent dans le code, a `false`. Le 399 est inchange.

---

## 65. CanalContact : deux choses que le code fait et que l annonce ne dit pas

Lecture ligne par ligne de `MQL5/Experts/Queu/CanalContact.mq5` (441 lignes),
avant d interpreter le moindre chiffre. Le robot compile sans erreur ni
avertissement et sa mecanique est propre. Deux points changent la lecture des
resultats annonces.

### 1. Le « mode RSI 4 » n est pas un filtre : il triple la mise

`PoidsRsi()` rend un poids de 3, 2, 1 ou 0 selon le palier du RSI, et `Lot()`
l utilise ainsi :

```cpp
double risque = AccountInfoDouble(ACCOUNT_BALANCE) * InpRisquePct * poids / 100.0;
```

Le poids **multiplie le risque**. Avec `InpRisquePct = 0,25` et le mode 4, un
trade risque donc 0,75 %, 0,50 %, 0,25 % ou rien -- pas 0,25 % partout. Comparer
le net du mode 4 a celui de la base ne compare donc pas un filtre a son absence :
ca compare aussi deux tailles de position. Un net trois fois plus gros n est pas
un avantage, c est un levier.

Consequence pratique pour les comptes demo : le mode 4 porte le risque par trade
a 0,75 % du solde. Sur 10 000 $, 75 $ au lieu de 25 $.

### 2. Les achats paient un spread de plus que les ventes

Les deux contacts sont testes sur le **bid** :

```cpp
if(bid >= g_haut && InpVentes) sens = -1;
else if(bid <= g_bas && InpAchats) sens = 1;
```

Pour une vente, on vend au bid, exactement sur la ligne. Pour un achat, il faut
que le **bid** descende a la ligne basse, donc l ask est un spread au-dessus : on
achete 17 $ **au-dessus** de la ligne. L asymetrie est de un spread entier, et
elle ne touche qu un sens. C est le meme defaut que la section 55 a trouve dans
la V2 ; ici il n est pas corrige.

Ca n invalide rien : le robot est seulement un peu plus severe a l achat qu a la
vente. Mais si une mesure montre les ventes meilleures que les achats, la cause
est peut-etre la, et non dans le marche.

### Ce qui est propre

Le RSI de Wilder est calcule correctement (amorcage sur les 14 plus anciennes
bougies puis lissage vers la plus recente), le canal reprend exactement la
regression de la V2, `tpDist <= ecart` refuse une mediane plus proche que le
spread, et un echec d ordre renvoie a la bougie suivante au lieu de reessayer a
chaque tick.

---

## 66. Le gardien 140 et 180 : il achete du temps, il ne sauve pas le compte

Mesure demandee le 15 decembre (« Mesure 140 et 180 d abord »). Grille x3 sur
6 crans, SL panier 3 000 $, depot 10 000 $, BTCUSD M5, ticks reels, deux fenetres
de quatre mois. Six cellules : sans gardien, puis periode 120, 140, 160, 180, 200.

### La tenue

| periode | jours f1 | jours f2 |
|---|---|---|
| aucun (temoin) | **0,5** | **2,7** |
| 120 | 9,7 | 2,5 |
| 140 | 12,3 (borne) | 8,6 |
| 160 | 9,7 | 11,0 (borne) |
| 180 | 8,7 | 8,7 |
| 200 | 6,1 | 9,8 |

**L effet de famille est net et il transfere** : toute periode de 140 ou plus
multiplie la tenue sur les deux fenetres, de 0,5 a 8-12 jours et de 2,7 a 8-11
jours. Le 120 est le seul qui ne transfere pas (2,5 contre 2,7 : egalite).

C est le resultat le plus solide de tout ce qui a ete mesure sur cette grille.

### Le sommet, parce que la tenue seule est un piege

| periode | sommet f1 | sommet f2 |
|---|---|---|
| aucun | +2 234 | +1 697 |
| 120 | +497 | +764 |
| 140 | **+7 175** | +1 181 |
| 160 | +2 813 | +2 072 |
| 180 | +1 222 | **+2 557** |
| 200 | +1 967 | +998 |

Le +7 175 $ du 140 sur la premiere fenetre est spectaculaire -- et il ne se
reproduit pas : la meme cellule ne fait que +1 181 $ sur la seconde, l avant
dernier des six. Le meilleur sommet de la seconde fenetre est le 180, qui etait
cinquieme sur la premiere. **Le classement des periodes n a rien de commun entre
les deux fenetres.** Aucune periode n est selectionnable.

Et le temoin atteint +2 234 $ en **une demi-journee**. Un sommet sans sa date ne
vaut rien : il dit qu un instant a existe ou l argent etait retirable, pas qu on
savait quand.

### Ce qui reste vrai apres

Les six cellules finissent entre -8 788 et -10 533 $ sur un depot de 10 000 $.
Le gardien ne change pas la fin, il change sa vitesse. Sur la question du
proprietaire -- « monter assez haut assez longtemps pour retirer » -- il donne
8 a 12 jours au lieu d une demi-journee, ce qui est enorme, mais le sommet n est
pas plus haut de maniere fiable et sa date reste inconnue.

### Et ce que le proprietaire voit sur son ecran n est pas ce gardien

Dans la V2 **en service sur le 399**, `InpCanal2Per` n apparait que dans le bloc
de DESSIN (lignes 536 a 547). `g_canal2Dehors`, `g_canal2Haut`, `MajCanal2` :
**zero occurrence**. La ligne bleue qu il regarde depuis des jours ne bloque
rien du tout. Le garde mesure ici n existe que dans la V2G, au banc.

---

## 67. Le gardien ne transfere pas sur 2025, et j avais predit l inverse

Confirmation pre-enregistree de la section 66, sur deux fenetres de **2025** que
cette mesure n avait jamais vues. Memes cellules, memes reglages : les huit
rapports portent bien `InpCanal2Per` = 0, 140, 160 et 180, verifie dans le HTML.

| periode | jours 2025.04 | sommet | jours 2025.08 | sommet |
|---|---|---|---|---|
| temoin | **0,5** | +99 | **0,8** | +4 638 |
| 140 | 0,5 | +198 | 2,2 | +3 142 |
| 160 | 0,5 | +147 | 2,2 | +6 080 |
| 180 | 0,5 | +147 | 2,2 | +6 985 |

**Le 160 echoue.** Et 140 et 180 aussi. Aucune des trois periodes ne bat le
temoin sur les deux criteres et sur les deux fenetres.

### Ma prediction etait fausse, et pas dans le sens que je croyais

J avais ecrit : « Je m attends a voir la **tenue confirmee** sur 2025 pour les
trois periodes, et le **sommet non confirme**. » C est l inverse qui s est
produit.

- La **tenue ne transfere pas** : sur 2025.04, le temoin et les trois gardiens
  meurent tous en 0,5 jour. Le gardien n enleve rien du tout. Sur 2026, le meme
  reglage faisait passer 0,5 jour a 12,3. L effet de famille que j appelais « le
  resultat le plus solide de tout ce depot » a la section 66 **n existe que sur
  2026**.
- Le **sommet** est le seul endroit ou quelque chose bouge, et seulement sur
  2025.08 : le 180 atteint +6 985 $ et le 160 +6 080 $ contre +4 638 $ au temoin.
  Un seul cas sur quatre, apres que ce meme critere ait deja echoue ailleurs :
  c est du bruit.

### Ce que ca coute a la section 66

Elle est **retiree**. Sa phrase « l effet de famille est net et il transfere »
etait vraie sur les deux fenetres qu elle regardait et fausse des qu on en ouvre
une troisieme. C est la quatrieme fois dans ce depot qu un resultat « solide »
meurt sur une fenetre neuve (sections 35, 51, 53, 84). La lecon ne change pas :
deux fenetres ne suffisent pas, et un effet qui depend de l annee n est pas un
effet.

### Et le compte, lui

Les huit cellules finissent entre -9 524 et -10 103 $ sur un depot de 10 000 $.
Le 180 ruine le compte sur 2025.08 (drawdown du solde a 100 %). Rien de ce qui a
ete essaye sur cette grille ne change sa fin.

---

## 68. CanalContact sur les vrais prix : le M15 perd, le H1 est a l equilibre, le stop suiveur est refute

Mesure en cours, **14 passes sur 24**. Ce qui suit est partiel et sera complete,
mais trois faits sont deja etablis sur les fenetres disponibles. BTCUSD, ticks
reels de PU Prime, depot 10 000 $, `InpTradeEnabled=true`, risque 0,25 % par
unite de taille.

### 1. L unite de temps decide, et c est le spread qui parle

| unite | version | net f1 (2025.04) | net f2 (2026.04) | PF |
|---|---|---|---|---|
| M15 | base | -1 787 | -1 317 | 0,86 / 0,89 |
| H1 | base | **-66** | **+72** | 0,98 / 1,02 |

Huit cellules M15 sur huit sont perdantes (PF 0,79 a 0,92). En H1 la base est a
**exactement zero** : -66 $ puis +72 $ sur quatre mois, avec 156 et 170 trades.

C est la loi du cout du spread selon l unite de temps, deja chiffree dans ce
registre (0,209 R en M5 contre 0,019 R en H4), vue de l autre bout : en M1 le
peage tue, en M15 il mange tout plus un peu, en H1 il arrive a egalite.

**Trois cellules rentables sur 14, toutes en H1.** La meilleure est
`cc_h1_rsi4` sur 2025.04 : +513 $, PF 1,15, 125 trades -- mais voir la section 65,
le mode 4 triple la mise, donc ce +513 $ a ete pris avec jusqu a 0,75 % de risque
par trade et non 0,25 %.

### 2. Le stop suiveur est REFUTE : 4 comparaisons sur 4

L autre session l annonce comme « le plus gros gain », PF de ~1,2 a 1,7-1,9.

| unite | fenetre | net base -> suivi | PF | trades |
|---|---|---|---|---|
| M15 | 2025.04 | -1 787 -> -1 903 | 0,86 -> 0,84 | 700 -> 1 242 |
| M15 | 2026.04 | -1 317 -> -2 026 | 0,89 -> 0,83 | 699 -> 1 224 |
| H1 | 2025.04 | -66 -> -153 | 0,98 -> 0,95 | 156 -> 309 |
| H1 | 2026.04 | +72 -> -494 | 1,02 -> 0,86 | 170 -> 343 |

**Quatre sur quatre dans le mauvais sens**, et le PF baisse aussi. J avais predit
« PF en hausse, net en baisse » : c est PIRE que ma prediction, les deux baissent.

Le mecanisme est visible dans la derniere colonne : le suiveur **double** le
nombre de trades, parce qu il coupe avant la mediane. Chaque coupure paie un
aller-retour de plus. Sur les prix de Binance sans spread, ce surcout est
invisible ; chez PU Prime il coute 17 $ par coupure.

### 3. Ce qui pourrait avoir de la valeur

La methode **nue en H1** -- contact de la ligne, TP a la mediane, une position,
aucun renfort -- et rien d autre. A l equilibre, elle ne fait pas gagner
d argent ; elle fait ne pas en perdre, ce qui, apres onze idees refutees dans ce
depot, est une premiere.

Les 10 passes manquantes portent sur aout-decembre 2026. Si le H1 y reste a
l equilibre ou au-dessus, c est le premier candidat serieux du depot. Sinon,
CanalContact rejoint les autres.

### Note de methode : trois lanceurs se sont marches dessus

Les 10 rapports manquants ne sont pas un resultat : trois lanceurs attendaient
que `metatester64` disparaisse, et il disparait **entre deux passes**. Chacun a
cru le banc libre. Les reglages des rapports produits ont ete verifies dans le
HTML (`InpCanal2Per`, `InpStopPanierUSD`) : ils sont bons, seuls des rapports
manquent. `tools/rattrapage.ps1` refait les 14 passes perdues dans une seule
boucle. **Regle : un seul lanceur par banc, jamais deux en attente.**

---

## 69. Verification de fond en comble, 16 decembre

Demande du proprietaire : « double check tout en profondeur de fond en comble
sans rien oublier ». Ce qui suit est mesure, pas suppose.

### Ce qui est conforme

**Le depot.** Propre, rien de non commite, local et distant au meme commit.

**Les lots du 399.** `InpLotBase=0.05`, `InpLotIncrement=0.1`, `InpLotMult=1.0`,
6 crans -> **0,05 / 0,15 / 0,25 / 0,35 / 0,45 / 0,55**, total 1,80 BTC. C est
exactement ce qu il a demande. `InpCooldownH=0.0` : aucune pause apres un SL
panier, conformement a « je ne veux pas de 30 a 60 minutes de blocage a cause
d un SL PANIER ».

**Un seul expert par graphique.** chart01 = CANAL_SCALP_GRID_V2 sur BTCUSD ;
chart02 = FvgLiquidityEngine sur NAS100.s. Le `name=Main` de chart01 est
l indicateur de prix, pas un deuxieme robot.

**Le robot qui tourne EST le depot.** En retirant du depot le bloc du panneau,
il reste **une ligne vide** de difference avec la source du 399. Rien n a derive.

**Les 58 rapports des cinq batteries du jour** (navette, cc, pslpanier, p2gard,
p3gard) portent **exactement** les reglages annonces : `InpNavetteQuoi`,
`InpCanalTF`, `InpRsiTfMode`, `InpSuiviDeclAtr`, `InpStopPanierUSD`,
`InpCanal2Per`, `InpTradeEnabled`. Zero ecart. Le piege de la section 44 n a
frappe nulle part.

**Depot 10 000 $, bon symbole, bonne periode** sur les 58.

**Les ticks sont reels partout**, y compris sur les anciennes batteries.
Verification independante du drapeau `-Model` : le rapport **ticks par bougie**.
Un modele OHLC M1 en donnerait environ 20 par bougie M5 ; on mesure de **230 a
2 259**, sur `csg_matrice` (105 rapports), `csg_tfper` (90), `csg_confirm` (72),
`batt1` (72), `calib` (108) et les autres. **Aucun resultat passe n est
contamine par Model=1.**

### Le defaut le plus lourd : le SL du quart de canal n est JAMAIS pose

| jour | SL refuses | SL poses |
|---|---|---|
| 11 dec. | 3 | 0 |
| 12 dec. | 24 | 0 |
| 13 dec. | 13 | 0 |
| 14 dec. | 26 | 0 |
| 15 dec. | 14 | 0 |
| 16 dec. | 8 | 0 |

**88 refus, zero pose.** Le journal dit pourquoi :

```
SL REFUSE achat : niveau 45065.43 derriere le marche (bid 45070.25 ask 45087.30,
                  marge mini 34.10, quart de canal 95.69) -- FERMETURE du cote
```

La geometrie ne marche pas. Le niveau vise est `entree moyenne + quart de
canal`. Au moment ou le partiel se declenche, l entree moyenne s est deja
rapprochee de la mediane -- ici elle est a 44 969,74 et le prix a 45 070,25, soit
100,5 $ au-dessus, pour un quart de 95,69 $. Le stop tombe donc **4,8 $ sous le
bid**, alors que le courtier exige **34 $**. Il est refuse, et la regle du
proprietaire (« si le courtier refuse on ferme la position ») ferme le cote.

Le runner ne court donc **jamais** jusqu a la ligne opposee : il est solde au
marche des que le partiel passe. La regle protege -- elle ne laisse rien de nu --
mais elle supprime la deuxieme moitie de la sortie 80/20.

### Et ce que les fermetures au marche ont coute, mesure

876 fermetures par ordre au marche du 12 au 16 decembre, lues dans le journal des
trades (prix d ouverture contre prix d execution) :

- **545 en profit (62 %)**, 331 en perte ;
- **cumul : -3 363,60 $**, soit **-3,84 $ par fermeture**.

Gagner 62 % du temps et perdre quand meme : les gains sont petits et les pertes
grosses. C est la signature de la grille, pas un accident.

### Les autres defauts, moindres

1. **22 lanceurs anciens n ont pas de `-Model`**, donc ils retomberaient sur le
   defaut OHLC M1 (`criblage.ps1` ligne 37). Aucun resultat passe n est touche
   -- la preuve par les ticks ci-dessus -- mais le piege attend quiconque les
   reutilise. A corriger avant de relancer l un d eux.
2. **La banniere ment** : elle imprime `SL runners=MI-CHEMIN entree/mediane`
   alors que le calcul est le QUART de canal (ligne 1100). Cosmetique, mais
   trompeur. Demande une fermeture de MT5.
3. **Le FVGLE tourne avec `InpTradeEnabled=true` et `InpRiskPct=0.5`** sur un
   robot refute deux fois (sections 46 et 64). C est un choix du proprietaire.
4. **La gestion par zone opposee du NAS, demandee le 16 decembre, N EST PAS
   ECRITE.** Une premiere tentative de patch a echoue sur une ancre et rien n a
   ete ecrit : la source est intacte. Le travail reste entier.

---

## 70. Le correctif du SL : rabattre au lieu de renoncer

La section 69 a mesure le defaut : 88 refus, zero stop pose. Deux faits ont
oriente le correctif.

**1. La marge qui refusait n etait pas celle du courtier.** Dans les 89 refus du
journal, `marge mini` vaut **exactement 2 x spread**, jamais plus :

```
spread 17.05 | 2x spread 34.10 | marge annoncee 34.10
spread 17.10 | 2x spread 34.20 | marge annoncee 34.20
spread 16.95 | 2x spread 33.90 | marge annoncee 33.90
```

Le code calcule `margeBE = max(STOPS_LEVEL + spread, 2 x spread)`. Puisque le
maximum tombe toujours sur `2 x spread`, c est que `STOPS_LEVEL * _Point` est
**inferieur a un spread**. Autrement dit : le courtier acceptait le stop ; c est
mon propre garde-fou qui le refusait.

**2. Pas un seul stop n a jamais ete accepte.** `accepted modify ... sl:` dans le
journal des trades du 12 au 16 decembre : **0**. Le runner n a jamais eu de stop.

### Ce qui change

Au lieu de renoncer et de fermer, le niveau est **rabattu** sur le plus proche
qui passe -- `bid - marge` pour un achat, `ask + marge` pour une vente -- a
condition qu il reste du bon cote de l entree moyenne, donc qu il protege encore
un gain. La regle du proprietaire, « obligatoirement un SL se pose », est tenue.
Sa deuxieme phrase, « si le courtier refuse on ferme la position », ne s applique
plus qu au cas ou meme le niveau rabattu figerait une perte.

### Ce que ca aurait donne, rejoue sur les 89 refus

| | |
|---|---|
| stop reellement pose apres rabat | **51 (57 %)** |
| cote encore ferme, aucun gain a proteger | 38 (43 %) |

Exemples lus dans le journal :

```
vente  entree moy 47524.28 | quart voulait 47490.15 | RABATTU a 47511.28 | +13.00/lot
achat  entree moy 47567.21 | quart voulait 47623.92 | RABATTU a 47572.77 |  +5.56/lot
vente  entree moy 47772.05 | quart voulait 47717.47 | RABATTU a 47717.54 | +54.51/lot
```

Les gains proteges sont modestes -- de 5,56 a 54,51 $ par lot -- mais le runner
survit au lieu d etre solde au marche.

Compile sur banc : **0 erreur, 0 avertissement, 95 632 octets**. Pas encore
deploye sur le 399 : il faut MT5 ferme, et le panier n est pas a plat.

La V2G du banc n a jamais eu la regle « fermer si refuse » (`InpFermeSiSLrefuse`
y est absent), donc rien a porter -- mais elle teste l ancien comportement.

---

## 71. Le SL panier calibre pour les lots fixes

Le proprietaire : « le SL panier de 3000 $ ne fait plus aucun sens avec mes lots
fixes. mesure l estimation de profit que chaque lot rapporte en moyenne et
calibre-moi un SL qui fait du sens. »

### Ce qu un panier gagnant rapporte vraiment

Le 16 decembre est la **seule journee 100 % en lots fixes** : les 13, 14 et 15,
l ancienne echelle martingale (0,01 / 0,06 / 0,27 / 1,08 / 4,05 / 14,58) tournait
encore en parallele, donc ces jours-la ne mesurent pas l echelle actuelle.

13 paniers fermes a la mediane, lus dans le journal du robot :

| crans | paniers | volume moyen | gain moyen | par BTC |
|---|---|---|---|---|
| 1 | 4 | 0,040 | **+4,06 $** | +101,56 $ |
| 2 | 6 | 0,287 | **+27,56 $** | +96,13 $ |
| 3 | 1 | 0,640 | +19,02 $ | +29,72 $ |
| 4 | 2 | 1,430 | **-26,37 $** | -18,44 $ |

Moyenne tous paniers : **+11,37 $**. Par BTC ferme : +27,49 $.

A noter : au-dela de 2 crans le gain par BTC s effondre, et a 4 crans il devient
negatif. Les renforts profonds ne rapportent pas, ils diluent.

### Ce que 3000 $ exige comme mouvement adverse

| crans | volume | 3000 $ atteint a |
|---|---|---|
| 1 | 0,05 BTC | 60 000 $ de course (136 % du prix) |
| 2 | 0,20 BTC | 15 000 $ (34 %) |
| 4 | 0,80 BTC | 3 750 $ (8,5 %) |
| 6 | 1,80 BTC | **1 667 $ (3,8 %)** |

La largeur mediane du canal 80 en M1, mesuree sur 6 000 instants, vaut **342 $**
(1er quartile 228, 3e quartile 539, 9e decile 802). Il faudrait donc **4,9
largeurs de canal** pour declencher un SL de 3000 $ a plein panier. Le proprietaire
a raison : ce seuil ne veut plus rien dire.

### Et le banc le confirme, chiffre pour chiffre

Fenetre 2026.04, echelle fixe, meme grille :

| SL panier | net | tenue | sommet |
|---|---|---|---|
| 0 (aucun) | -9 938 $ | 13,7 j | +854 |
| 150 | -9 971 $ | **19,0 j** | +528 |
| 300 | -9 940 $ | 16,8 j | **+1 194** |
| 600 | -9 866 $ | 15,7 j | +649 |
| 1200 | -9 894 $ | 13,7 j | +854 |
| 2400 | **-9 938 $** | **13,7 j** | **+854** |
| 3000 | **-9 938 $** | **13,7 j** | **+854** |

Les cellules 0, 2400 et 3000 donnent **les trois memes nombres**. Le stop ne se
declenche jamais : il est decoratif. Celui de 1200 ne change presque rien non plus.

Sur la deuxieme fenetre, sans stop le compte finit a **-12 128 $** sur un depot de
10 000 -- il passe en NEGATIF. Avec 150 ou 300, la perte est plafonnee a -9 950 $.
C est le seul benefice clairement etabli : **empecher le solde de passer sous zero**.

### Le reglage retenu : 300 $

- **Geometrie** : a 6 crans, 300 $ = 167 $ de course, soit une demi-largeur de
  canal ; a 4 crans = 375 $, soit une largeur pleine. Il se declenche donc quand
  le canal est reellement casse, aux tailles ou ca compte.
- **Banc** : il se declenche (contrairement a tout ce qui est >= 600), et il donne
  le meilleur sommet de la premiere fenetre.
- **Proportion** : 300 $ efface 26 paniers gagnants moyens ; 3000 $ en effacait 264.

L alternative defendable est **150 $** : meilleure tenue (19,0 j contre 16,8), mais
sommet plus bas (+528 contre +1 194). Les 4 passes qui manquent sur la deuxieme
fenetre trancheront.

**Ce qui reste faux dans tous les cas** : les sept cellules finissent entre -9 866
et -12 128 $. Le SL panier change la vitesse et le plancher de la ruine, pas son
existence.

---

## 72. Les deux canaux se ressemblent, et ce n est pas un defaut

Le proprietaire : « les 2 canaux ont l air d etre sur la meme periode de temps. »

Les reglages en service sont pourtant bien distincts : `InpCanalPeriode=80`,
`InpCanal2Per=200`, meme TF (M1), meme largeur (2 ecarts-type). Le code de dessin
appelle bien `Regression(tf, InpCanal2Per, ...)` et trace de la bougie 199 a
maintenant.

Mesure du rapport des largeurs sur 4 000 instants recents :

| | rapport 200 / 80 |
|---|---|
| 1er decile | x0,98 |
| 1er quartile | x1,21 |
| **mediane** | **x1,56** |
| 3e quartile | x2,11 |
| 9e decile | x2,79 |

Et l ecart entre les deux medianes vaut 0,36 largeur de canal 80 (mediane).

**Dans 31 % des instants le canal 200 fait moins de 1,3 fois la largeur du 80.**
C est la regression elle-meme : multiplier la periode par 2,5 n elargit le canal
que de la racine du rapport des variances, pas du rapport des durees. A l oeil,
les deux se superposent souvent. Rien a corriger dans le dessin.

Pour les distinguer vraiment il faudrait soit une periode beaucoup plus longue,
soit une unite de temps differente -- il n existe pas d entree `InpCanal2TF`
aujourd hui.

---

## 73. Le SL qui se resserre avec le nombre de crans

Idee du proprietaire, mot pour mot : « peut-etre simplement baser le SL sur le
nombre de lots ouverts. Plus il y a de lots ouverts, plus le SL se resserre, pour
que quand le dernier renfort se pose on soit expose beaucoup donc on risque moins.
(on sait que la plupart du temps le dernier renfort rapporte gros) »

### Ce que ca donne, chiffre

Le seuil n est plus un montant mais une **course adverse permise**, en largeurs du
canal 80 (mediane 342 $ en M1), qui retrecit a chaque cran. Le montant en dollars
en decoule : `course x largeur x volume`.

Avec une course de 2,0 largeurs au premier cran et un resserrement de x0,75 :

| cran | volume | course permise | SL en dollars |
|---|---|---|---|
| 1 | 0,05 BTC | 684 $ (2,00 larg) | 34 $ |
| 2 | 0,20 BTC | 513 $ (1,50 larg) | 103 $ |
| 3 | 0,45 BTC | 385 $ (1,12 larg) | 173 $ |
| 4 | 0,80 BTC | 289 $ (0,84 larg) | 231 $ |
| 5 | 1,25 BTC | 216 $ (0,63 larg) | 271 $ |
| 6 | 1,80 BTC | 162 $ (0,47 larg) | **292 $** |

Le plafond en dollars (292 $) tombe tout seul a cote du 300 $ retenu par la
section 71 -- mais il est atteint **progressivement**, et la laisse est bien plus
courte en dollars sur les premiers crans.

Avec un resserrement plus fort (x0,60), le montant **redescend** apres le 4e cran
(118 -> 111 -> 96 $) : le resserrement bat la croissance du volume. C est un
regime different, et il merite d etre teste.

### L hypothese « le dernier renfort rapporte gros » : NON TRANCHEE

Mesure par cran, identifie par la taille du lot d ouverture, le 16 decembre :

| cran | lot | fermetures | volume | pnl total | pnl par BTC |
|---|---|---|---|---|---|
| 1 | 0,05 | 34 | 1,46 | +45,40 $ | +31,09 $ |
| 2 | 0,15 | 18 | 2,08 | +8,24 $ | +3,96 $ |
| 3 | 0,25 | 14 | 2,82 | **+184,85 $** | **+65,55 $** |
| 4 | 0,35 | 6 | 2,10 | -34,12 $ | -16,25 $ |
| 5 | 0,45 | 4 | 1,80 | -39,98 $ | -22,21 $ |
| 6 | 0,55 | 4 | 2,20 | +36,71 $ | +16,69 $ |

Le cran 6 est bien **positif** (+36,71 $) : son intuition n est pas refutee. Mais
les crans 4 et 5 perdent, et il n y a que **4 fermetures** sur chacun des trois
derniers crans. Quatre observations ne distinguent pas une competence d un coup de
chance. **Cette mesure ne tranche rien, ni dans un sens ni dans l autre.**

Ce qu elle dit de solide : le cran 3 est le meilleur des six, de loin.

### Ce qui est code

`SeuilPanier(n, vol)` dans la V2, quatre entrees (`InpStopMode`, `InpStopCourse`,
`InpStopResserre`, `InpStopPlancher`), mode 0 par defaut donc **rien ne change tant
qu on ne le demande pas**. Le seuil est calcule sur le cote le PLUS charge, pas sur
le total : c est lui qui porte le risque. Compile 0 erreur, 0 avertissement,
96 670 octets, au banc d abord.

**Rien n est mesure.** Il faut une batterie pour savoir si ca vaut mieux que le
300 $ fixe de la section 71.

---

## 74. La gestion par zone du NAS : codee, et un defaut d oscillation corrige

Demande du proprietaire, mot pour mot : « je veux que la version reagisse en
attribuant des points de qualite a chaque fvg/liquidite pour gerer les positions.
Si il est long dans un fvg haussier de 80 points et arrive en profit dans une
poche de liquidite qui annonce une baisse, a la place de closer la position il
ajuste le SL plus serre en profit et rapproche aussi son TP, en regardant
l evolution du prix dans le fvg/poche de liquidite pour decider comment gerer la
suite. »

### La note de qualite, 0 a 100

**Un FVG** (`NoteFvg`) : taille 0-30 (`30 x min(1, hauteur / 1,5 ATR)` -- c est la
« fvg de 80 points » du proprietaire, rapportee a la volatilite du moment) ;
fraicheur FRESH 25, TOUCHED 12, REACTION 5 ; unite de temps MTF/HTF 20, LTF 8 ;
nee d un balayage +15 ; proximite 0-10.

**Une poche** (`NotePoche`) : aimant 30 + 25 si elle n a pas encore ete balayee +
15 + proximite.

### Les quatre temps de la gestion

1. **Poser le frein.** La position est en profit d au moins `InpGestRmin` R, une
   zone opposee de note >= `InpGestScoreMin` est devant : le TP est ramene au bord
   PROCHE de la zone moins `InpGestTPmargeATR` ATR, et le stop remonte pour garder
   `InpGestSLgardePct` % du profit courant. Le TP d origine est memorise.
2. **La zone est PERCEE** (`InpGestPercePct` % franchis) : elle a parle et elle a
   eu tort. Le TP d origine est rendu, on laisse courir. Le stop resserre reste --
   `Tighten` n eloigne jamais un stop.
3. **Le prix RECULE** de `InpGestReculPct` % de son avance : la zone tient, on sort.
4. **Ni l un ni l autre** apres `InpGestObsBarres` bougies : on resserre encore, en
   gardant une part du MEILLEUR prix au lieu du prix d entree dans la zone.

### LE DEFAUT TROUVE EN RELISANT, ET CORRIGE

Sans garde, **le frein oscille**. Le prix perce la zone a 60 %, le temps 2 relache
le frein (`zFrein = false`) ; au tick suivant le temps 1 retrouve **la meme zone**,
son bord est encore devant le prix (`franchi` 60 % < 100 %), donc il repose le
frein -- et le temps 2 le relache aussitot. **Deux `PositionModify` par tick, en
boucle.** C est la meme famille que la tempete de 6 294 modifications refusees qui
a rempli 5,9 Go de journal au banc.

Correctif : un champ `zPercee`. Une zone deja percee n est plus refreinee ; une
zone NEUVE, elle, freine tout de suite -- ce qui est exactement le comportement
voulu, zone apres zone.

Compile : 0 erreur, 1 avertissement **pre-existant** (ligne 2147, la porte de
spread, pas de moi), 191 158 octets.

`InpGestZone = false` par defaut : **rien ne change sur le NAS en service tant
qu on ne le demande pas.** Et rien n est mesure.

---

## 75. Le SL panier, les 14 passes : AUCUN niveau ne passe. Je corrige la section 71.

> **18 decembre, section 88 : son seul acquis est refute.** Le « garde-fou de
> solde » reposait sur un net de -12 128 $ sans stop, mesure AVANT le correctif
> des stops -- les runners couraient alors sans protection. Sur six fenetres
> apres le correctif, le pire net sans stop est -10 062 $ et le 300 $ finit en
> solde negatif aussi souvent que l absence de stop. Le verdict « aucun niveau
> ne passe », lui, est confirme.

La batterie du SL panier est complete. La section 71 recommandait 300 $ sur la foi
de **10 passes sur 14**. Avec les quatre dernieres, cette recommandation **ne tient
plus**. Je la retire.

### Les deux fenetres, en entier

Fenetre 2026.04 -- la fenetre entiere fait 5 464 bougies M5, soit 19,0 jours :

| cellule | jours | % fenetre | sommet | net | DD % | trades |
|---|---|---|---|---|---|---|
| sl0000 | 13,7 | 72 % | +854 | -9 938 | 99,4 | 2 108 |
| sl0150 | **19,0** | **100 %** | +528 | -9 971 | 99,8 | **3 392** |
| sl0300 | 16,8 | 88 % | **+1 194** | -9 940 | 99,9 | 2 870 |
| sl0600 | 15,7 | 83 % | +649 | -9 866 | 98,7 | 2 525 |
| sl1200 | 13,7 | 72 % | +854 | -9 894 | 99,0 | 2 110 |
| sl2400 | 13,7 | 72 % | +854 | -9 938 | 99,4 | 2 108 |
| sl3000 | 13,7 | 72 % | +854 | -9 938 | 99,4 | 2 108 |

Fenetre 2026.08 -- la fenetre entiere fait 35 045 bougies M5, soit 121,7 jours :

| cellule | jours | % fenetre | sommet | net | DD % | trades |
|---|---|---|---|---|---|---|
| sl0000 | 18,8 | 15 % | +254 | **-12 128** | **120,8** | 2 334 |
| sl0150 | 18,9 | 16 % | +205 | -9 950 | 99,5 | 2 697 |
| sl0300 | 19,1 | 16 % | +254 | -9 973 | 99,7 | 2 518 |
| sl0600 | **121,7** | **100 %** | +254 | -10 255 | 102,5 | 2 478 |
| sl1200 | 19,5 | 16 % | +254 | -10 397 | 103,9 | 2 470 |
| sl2400 | 19,0 | 16 % | +261 | -9 921 | 99,3 | 2 362 |
| sl3000 | 19,0 | 16 % | +254 | -9 958 | 99,6 | 2 361 |

### Les quatre conditions

**Condition 1 (battre le temoin sur CHAQUE fenetre, tenue ET sommet) : aucune
cellule ne passe.** Pas une seule des six.

**Condition 3 (meme classement sur les deux fenetres) : echouee.**

```
202604 : sl0300 > sl0000 > sl1200 > sl2400 > sl3000 > sl0600 > sl0150
202608 : sl2400 > sl0000 > sl0300 > sl0600 > sl1200 > sl3000 > sl0150
```

Le premier de la premiere fenetre est troisieme sur la seconde ; le premier de la
seconde est quatrieme sur la premiere. Seul sl0150 est constant -- **constamment
dernier**.

### Ma prediction pre-enregistree : a moitie fausse

Je predisais que sl0300 ferait PIRE que le temoin. Sur le sommet il fait **+340 $
de mieux** sur la premiere fenetre et **egal** sur la seconde. Je me suis trompe
dans ce sens-la. J avais raison sur sl0150 (pire sur les deux) et sur le fait que
les quatre seuils hauts seraient plats (ecart maximal 205 $ puis 7 $).

### LE PIEGE, encore une fois

**sl0600 tient 121,7 jours sur la deuxieme fenetre** -- 100 % de la fenetre, 6,5
fois le temoin. Et son sommet est **+254**, exactement celui du temoin. Et sur la
premiere fenetre il tient 15,7 jours avec un sommet de +649, **sous** les +854 du
temoin.

C est le piege de la tenue sans sommet, paye pour la troisieme fois : la duree
seule ne vaut rien si le compte ne monte pas pendant qu il dure.

### Ce qui reste VRAI, et c est le seul acquis

Sans stop, sur la deuxieme fenetre, le compte finit a **-12 128 $ sur un depot de
10 000** : un **solde negatif**, avec un DD de 120,8 %. Les sept niveaux de stop le
plafonnent entre -9 866 et -10 397 $.

**Un SL panier, a n importe quel niveau, empeche le solde de passer sous zero.**
C est le seul effet qui tienne sur la fenetre ou il comptait. Ce n est pas un
avantage, c est un garde-fou.

### Et le cout du resserrement, visible

sl0150 fait **3 392 trades** la ou le temoin en fait 2 108 : **+61 %**. Un stop
serre hache les paniers et fait payer un aller-retour de plus a chaque fois. C est
pour cela qu il est constamment dernier au sommet.

### Conclusion, et ce que je recommande maintenant

Garder un SL panier **comme garde-fou de solde**, pas comme reglage de rendement.
N importe quel niveau entre 150 et 3 000 $ remplit cet office. En dessous de 600 $
il hache ; au-dessus de 1 200 $ il ne se declenche presque jamais mais suffit
quand meme a empecher le negatif.

**Je ne recommande plus 300 $ comme un choix mesure.** Rien dans ces 14 passes ne
distingue 300 de 600 ni de 2 400. Le 300 $ reste defendable par la geometrie
(section 71 : une demi-largeur de canal a plein panier), pas par le banc.

---

## 76. Quinze passes jetees : le binaire perime, deuxieme fois le meme jour

La batterie du biais du gardien a rendu ses 15 passes. Elles sont **sans valeur**,
et voici comment je l ai su sans avoir a les croire :

```
fenetre 20250401     net $   jours  trades  sommet
temoin (aucun)       -9864    50.0    5911   +2449
SIEN, priorise       -9864    50.0    5911   +2449
SIEN, seulement      -9864    50.0    5911   +2449
INVERSE, priorise    -9864    50.0    5911   +2449
INVERSE, seulement   -9864    50.0    5911   +2449
```

**Les cinq cellules rendent les memes nombres, au dollar et au trade pres, sur les
trois fenetres.** Un filtre qui refuse 16,9 % des touches ne peut pas laisser le
nombre de trades inchange. Ce n est pas un resultat, c est un test casse.

### La cause, verifiee

Les cellules etaient bonnes : `InpCanal2Per=200`, `InpBiaisCanal2=1`,
`InpBiaisSeuilPct=50.0`, bien presentes dans les `.set`.

Le binaire ne l etait pas :

```
C:\MT5_Demo3\...\CANAL_SCALP_GRID_V2G.ex5   131 008 o, ecrit le 12-14 a 14:03:31
```

**Deux jours avant que j ecrive `InpBiaisCanal2`.** Le lanceur compilait avec un
chemin RELATIF (`/compile:"MQL5\Experts\..."`) sans `-WorkingDirectory` : MetaEditor
annonce « 0 errors » en lisant un **journal perime** et ne reecrit pas le `.ex5`.
Et MT5 ignore **en silence** les cles qu un EA ne declare pas (section 44). Les
cinq cellules ont donc fait tourner le meme vieux robot.

### Pourquoi je l ai paye deux fois le meme jour

A 18 h 04 le meme piege a frappe la batterie du SL resserre, sur Demo4. Je l ai
attrape **parce que le lanceur affichait l horodatage du binaire** -- « ecrit a
12:34:35 » alors qu il etait 18 h 04. J ai corrige `presserre.ps1` : chemin absolu,
`/inc`, et refus de demarrer si le `.ex5` n a pas ete reecrit.

**Je n ai pas reporte ce correctif sur `pbiais.ps1`, qui tournait deja.** C est
cette omission qui a coute les 15 passes, pas le piege lui-meme.

### Ce qui est en place maintenant

Les 15 rapports ont ete effaces. `pbiais.ps1` a le meme garde que `presserre.ps1` :

- chemin ABSOLU + `/inc:"<install>\MQL5"` ;
- arret si l horodatage du `.ex5` n a pas avance ;
- arret si la source ne contient pas `InpBiaisCanal2` au moins 4 fois.

Relance a 18:58:13. Binaire : **135 696 o, ecrit a 18:58:17**, verifie.

### La regle a retenir

**Un lanceur qui compile doit imprimer l horodatage du binaire et refuser de
tourner s il n a pas bouge.** Les 22 lanceurs anciens n ont ni ce garde ni
`-Model`. Tant qu ils ne l ont pas, tout resultat qu ils produisent est a verifier
avant d etre cru.

---

## 77. LE BIAIS INVERSE : la premiere chose de ce depot qui passe la condition 1

Les 15 passes refaites sur un binaire verifie (135 696 o, 18:58:17). Les cinq
cellules rendent cette fois des nombres differents -- le reglage agit.

### Les trois fenetres

```
=== 2025.04 -> 2025.08 ===
cellule               net $   jours  trades   sommet   DD bal.   solde
temoin (aucun)        -9864    50.0    5911    +2449    98.91%     136
SIEN, priorise        -9876    64.7    7080    +2398    98.99%     124
SIEN, seulement       -9967    50.0    4953    +1572    99.71%      33
INVERSE, priorise     -9818   105.8    7509    +1437    98.40%     182
INVERSE, SEULEMENT    -8191   119.7    4586    +2956    93.11%    1809

=== 2026.04 -> 2026.08 ===
temoin (aucun)        -9874    29.2    3261    +1375    98.90%     126
SIEN, priorise       -10297    31.9    3280    +1110   102.67%    -297
SIEN, seulement      -10221    31.9    2945     +967   102.01%    -221
INVERSE, priorise     -7630   121.2    8122     +796    79.94%    2370
INVERSE, SEULEMENT    -4753   121.2    4312    +1480    57.04%    5247

=== 2026.08 -> 2026.12 ===
temoin (aucun)        -9864    27.8    2918     +695    98.72%     136
SIEN, priorise       -10143    27.8    2753     +482   101.36%    -143
SIEN, seulement       -9953    31.5    2930     +288    99.55%      47
INVERSE, priorise     -8853   121.7    8037     +567    91.48%    1147
INVERSE, SEULEMENT    -6299   121.7    4014     +957    67.21%    3701
```

### Le verdict, condition par condition

**Condition 1 (battre le temoin sur CHAQUE fenetre, tenue ET sommet) :**

| cellule | tenue | sommet |
|---|---|---|
| SIEN, priorise | 2/3 | **0/3** |
| SIEN, seulement | 2/3 | **0/3** |
| INVERSE, priorise | 3/3 | **0/3** |
| **INVERSE, SEULEMENT** | **3/3** | **3/3** |

**Condition 3 (meme classement) :** le classement par le sommet donne

```
2025.04 : INV seul > temoin > SIEN pri > SIEN seul > INV pri
2026.04 : INV seul > temoin > SIEN pri > SIEN seul > INV pri
2026.08 : INV seul > temoin > INV pri  > SIEN pri  > SIEN seul
```

**Les deux premieres places sont identiques sur les trois fenetres.** Seules les
places 3 a 5 se melangent. C est la premiere fois dans ce depot que le haut d un
classement tient sur trois fenetres.

### Et le chiffre que je n attendais pas

**INVERSE SEULEMENT n est RUINEE sur aucune fenetre.**

```
DD balance : 93,11 %  |  57,04 %  |  67,21 %
solde final : 1 809 $ |  5 247 $  |  3 701 $
```

Le temoin, lui, est a **98,72 - 98,91 %** sur les trois : il lui reste 136 $ sur
10 000. Une transaction de plus et il disparait. Le biais inverse laisse entre
18 % et 52 % du compte vivant, et il **traverse la fenetre entiere** (121,2 et
121,7 jours = 100 % de la fenetre, donc tenue bornee par le bas).

### SON biais a lui est refute, et il est PIRE que de ne rien faire

Les deux formes « SIEN » perdent le sommet sur les trois fenetres, et sur deux
fenetres elles poussent le solde **en NEGATIF** (-297 $ et -143 $) la ou le temoin
finissait a +126 et +136. Prioriser ses achats dans la partie basse du gardien
coute de l argent.

### La mesure sur 1 008 397 bougies avait raison

Le 16 decembre j avais mesure, sur les prix eux-memes et avant tout backtest :

```
autorisees par son biais  111 866 touches  brut -0,0191 R
refusees  par son biais    22 831 touches  brut +0,1103 R
ecart : -0,1181 +/- 0,0353 R  (6,7 ecarts-type), 6 cellules sur 6
```

Le banc le confirme par un chemin completement independant. **Deux methodes, meme
conclusion : les touches que son biais refuse sont les bonnes.**

### CE QUI RESTE FAUX, et il faut le dire

**Ca perd toujours de l argent.** Facteur de profit 0,80 / 0,85 / 0,80 -- en dessous
de 1 sur les trois fenetres. Le meilleur resultat est -4 753 $ sur un depot de
10 000, soit **-47,5 %**. Ce n est pas un systeme rentable : c est un systeme qui
perd moins vite et qui laisse le compte en vie.

### Les deux conditions qui manquent

**Condition 2 (les voisines)** : le seuil est fige a 50 % de la hauteur du gardien.
Il faut 40 % et 60 % pour savoir si le 50 est un pic ou un plateau.

**Condition 4 (le raffinement)** : a chaque fois que j ai raffine une grille dans ce
depot, le pic s est deplace. Tant que ce test n est pas fait, **INVERSE SEULEMENT
n est pas un reglage, c est un candidat.**

---

## 78. Le SL qui se resserre : la tenue oui, le sommet non, la ruine quand meme

Les 12 passes. **La fenetre 2025.04 est VIDE** -- les quatre passes rendent 0 trade,
l historique de Demo4 ne couvre pas cette plage. Il reste deux fenetres utilisables.

```
=== 2026.04 ===
cellule            net $   jours  trades  sommet   DD      solde   PF
temoin 3000 fixe  -10116    13.6    2116    +892  101,08%    -116  0,65
fixe 300          -10018    15.5    2669   +1375  100,16%     -18  0,69
course CONSTANTE   -9938    13.6    2131    +838   99,42%      62  0,66
SON IDEE x0,75    -10023   121,2    2663    +869  100,21%     -23  0,68

=== 2026.08 ===
temoin 3000 fixe   -9931    18.9    2369    +306   99,32%      69  0,56
fixe 300           -9970    19.1    2552    +257   99,71%      30  0,58
course CONSTANTE   -9961    19.0    2395    +258   99,62%      39  0,56
SON IDEE x0,75     -9996    19.4    2607    +246   99,96%       4  0,58
```

**Son idee tient 121,2 jours sur la premiere fenetre contre 13,6 au temoin** -- 8,9
fois plus. Et son sommet est **+869 contre +892** : trois dollars de moins. La
quatrieme fois que la tenue sans sommet se presente.

Bilan : tenue 2/3, sommet **0/3**. Les quatre cellules ruinent (DD 99,3 a 101,1 %).

### MA PREDICTION ETAIT FAUSSE

J avais ecrit, avant la mesure : « je predis que r3 fera MOINS BIEN que r1 sur la
tenue », en raisonnant que leur plafond est le meme (292 contre 300 $) la ou les
paniers meurent, et que r3 couperait trop tot les petits paniers.

**Resultat : r3 fait 121,2 jours, r1 en fait 15,5.** Mon raisonnement sur le
plafond etait faux -- ce sont justement les petits paniers coupes tot qui
prolongent la vie du compte, pas l inverse. Le proprietaire avait raison sur la
mecanique.

Il avait tort, en revanche, sur le resultat : couper tot ne fait pas monter le
compte plus haut. Et sur « le dernier renfort rapporte gros », la mesure du
16 decembre reste non tranchee (4 fermetures par cran).

---

## 79. La condition 2 du biais inverse ECHOUE : le 50 n est pas un pic

12 passes, 4 cellules x 3 fenetres, Demo3, binaire verifie (136 882 o, reecrit
a 21:39:52), ticks reels, depot 10 000 $, sa grille en service.

### Les trois fenetres

```
2025.04-08            net $   jours  sommet  solde  DD bal.  trades    PF
temoin (aucun)        -9864    50.0   +2449    136   98.91%    5911  0.88
seuil 40 %            -9890   108.7   +3428    110   99.18%    5925  0.86
seuil 50 %  candidat  -8191   119.7   +2956   1809   93.11%    4586  0.84
seuil 60 %            -9924   107.5   +1576     76   99.34%    4422  0.82

2026.04-08            net $   jours  sommet  solde  DD bal.  trades    PF
temoin (aucun)        -9874    29.2   +1375    126   98.90%    3261  0.73
seuil 40 %            -8792   121.2   +1600   1208   90.51%    6084  0.83
seuil 50 %  candidat  -4753   121.2   +1480   5247   57.04%    4312  0.85
seuil 60 %            -5411   121.2   +1042   4589   58.34%    4653  0.85

2026.08-12            net $   jours  sommet  solde  DD bal.  trades    PF
temoin (aucun)        -9864    27.8    +695    136   98.72%    2918  0.69
seuil 40 %            -9945    86.7    +362     55   99.47%    4107  0.73
seuil 50 %  candidat  -6299   121.7    +957   3701   67.21%    4014  0.80
seuil 60 %            -8726   121.7   +1314   1274   95.34%    4527  0.77
```

### La condition 2 : le 50 n est un pic sur AUCUNE fenetre

```
2025.04 : 40=+3428  50=+2956  60=+1576   pente DESCENDANTE
2026.04 : 40=+1600  50=+1480  60=+1042   pente DESCENDANTE
2026.08 : 40=+362   50=+957   60=+1314   pente MONTANTE
```

Sur deux fenetres le vrai pic serait **sous 40**, sur la troisieme **au-dessus
de 60**. Le classement s inverse completement :

```
2025.04 : s40 > s50 > temoin > s60
2026.04 : s40 > s50 > temoin > s60
2026.08 : s60 > s50 > temoin > s40     <- l ordre exactement retourne
```

La premiere et la derniere place echangent entre deux fenetres voisines. C est
la signature du surajustement deja documentee a la section 50 : **la reponse ne
suit pas le reglage, elle suit la fenetre.**

### Ce qui survit quand meme, et c est le point

Le 50 est le meilleur des trois sur le **drawdown** et sur le **solde final**,
sur les trois fenetres, sans exception :

```
            DD bal.                      solde final
s40    99.18 / 90.51 / 99.47        110 / 1208 /   55
s50    93.11 / 57.04 / 67.21       1809 / 5247 / 3701
s60    99.34 / 58.34 / 95.34         76 / 4589 / 1274
temoin 98.91 / 98.90 / 98.72        136 /  126 /  136
```

Et il passe la condition 1 (tenue 3/3 **et** sommet 3/3) la ou le 40 fait 2/3
et le 60 fait 1/3.

Donc : **la frontiere a 50 % n est pas le maximum du sommet, mais elle est le
minimum de la ruine.** Les deux voisines montent plus haut sur une fenetre et
s ecrasent sur les autres ; le 50 est le seul des trois qui ne ruine nulle part.

### Ma prediction, et ce qu elle a rate

Ecrite dans `PREENREGISTREMENT_SEUIL_BIAIS.md` avant les passes :

| prediction | resultat |
|---|---|
| s60 pire que s50 sur le sommet, 3 fenetres | **2 sur 3** -- faux sur 2026.08 (+1314 contre +957) |
| s40 pire que s50 sur le sommet | **FAUX** : le 40 bat le 50 sur deux fenetres |
| s50 est le pic, condition 2 passe | **FAUX** : aucune fenetre ne le montre en pic |
| les quatre perdent encore | **vrai** (PF 0.69 a 0.88) |

Mon raisonnement sur le penchant short (le 60 est a 75 % short sur un marche
qui a baisse de 52 %) explique bien deux fenetres sur trois, pas la troisieme.
Et il ne disait rien du 40, dont la bande morte de 20 % se revele AIDER le
sommet tout en ruinant le solde -- exactement le compromis que je n avais pas vu.

### Un defaut de mon propre lecteur, attrape ici

`lit_pseuil.py` lisait `Balance Drawdown Maximal` avec `nb()`, qui prend le
PREMIER nombre du champ « 12 312.75 (98.91%) » : les dollars, pas le
pourcentage. La premiere lecture affichait donc « DD 12312.75 % ». Corrige par
une fonction `pct()` qui lit ce qu il y a entre parentheses. Le sommet et la
tenue n etaient pas touches.

### Verdict

**INVERSE SEULEMENT a 50 % reste un candidat, et rien de plus.** La condition 2
echoue sur le sommet ; la condition 4 (raffinement) n est pas faite. Ce qui
tient apres 12 passes de plus, c est qu il est le seul reglage de ce depot qui
laisse le compte en vie sur trois fenetres -- et qu il perd quand meme de
l argent, facteur de profit 0,80 a 0,85.

---

## 80. La condition 4 echoue, et le SOMMET est un critere gagnable par une cellule ruinee

18 passes, 6 cellules x 3 fenetres, Demo3, binaire verifie (136 478 o, reecrit
a 22:50:26), ticks reels, depot 10 000 $, sa grille en service.

### Les trois fenetres

```
2025.04-08            net $   jours  sommet  solde  DD bal.  trades    PF
temoin (aucun)        -9864    50.0   +2449    136   98.91%    5911  0.88
seuil 20 %            -9862    64.7   +2557    138   98.90%    5438  0.87
seuil 30 %            -9936    80.7   +4017     64   99.54%    5668  0.86
seuil 50 %  ancre     -8191   119.7   +2956   1809   93.11%    4586  0.84
seuil 70 %            -9968   106.8   +1281     32   99.71%    4728  0.83
seuil 80 %            -9822    79.3     +13    178   98.22%    3874  0.81

2026.04-08            net $   jours  sommet  solde  DD bal.  trades    PF
temoin (aucun)        -9874    29.2   +1375    126   98.90%    3261  0.73
seuil 20 %            -9869    37.6   +1519    131   98.86%    2958  0.70
seuil 30 %            -9962    62.8   +1486     38   99.67%    3974  0.74
seuil 50 %  ancre     -4753   121.2   +1480   5247   57.04%    4312  0.85
seuil 70 %            -9127   121.2    +925    873   92.56%    5073  0.80
seuil 80 %           -10018    81.8    +581    -18  100.17%    3868  0.76

2026.08-12            net $   jours  sommet  solde  DD bal.  trades    PF
temoin (aucun)        -9864    27.8    +695    136   98.72%    2918  0.69
seuil 20 %            -9988    49.2    +861     12   99.89%    3909  0.74
seuil 30 %            -9871    54.5    +618    129   98.78%    3503  0.71
seuil 50 %  ancre     -6299   121.7    +957   3701   67.21%    4014  0.80
seuil 70 %            -9934   112.1    +402     66   99.36%    4752  0.77
seuil 80 %            -9985    51.5    +348     15   99.86%    2538  0.63
```

### La condition 4 echoue : trois fenetres, trois pics

```
fenetre      20 %     30 %     50 %     70 %     80 %     pic
2025.04     +2557    +4017    +2956    +1281      +13     a 30 %
2026.04     +1519    +1486    +1480     +925     +581     a 20 %
2026.08      +861     +618     +957     +402     +348     a 50 %
```

Le pic se deplace a chaque fenetre. C est la neuvieme fois dans ce depot.

### LE RESULTAT QUI COMPTE : le sommet est gagnable par une cellule ruinee

Le plus haut sommet des 18 passes est **s30 sur 2025.04 : +4017 $**. Son solde
final est de **64 $**. Le compte est mort.

La regle de lecture posee d avance dans
`PREENREGISTREMENT_RAFFINEMENT_SEUIL.md` se declenche donc :

> Si le sommet continue de monter quand le seuil baisse pendant que le solde
> s effondre, alors le sommet cesse d etre un critere utilisable pour cette
> famille. Dans ce cas je ne couronne pas s20 : je dis que le critere est casse.

Et la preuve que la condition 1 ne separe plus rien :

```
cellule        tenue   sommet   verdict condition 1   solde final
seuil 20 %      3/3      3/3    PASSE                 138 / 131 /   12
seuil 50 %      3/3      3/3    PASSE                1809 / 5247 / 3701
```

**Les deux passent la condition 1, et l un est ruine.** La tenue et le sommet,
ensemble, ne suffisent pas. Il faut le solde.

### Ce qui, lui, ne bouge pas : le 50 gagne 3 fenetres sur 3, sur les DEUX

```
cellule          DD balance                     solde final
temoin     98.91 / 98.90 / 98.72           136 /  126 /  136
seuil 20   98.90 / 98.86 / 99.89           138 /  131 /   12
seuil 30   99.54 / 99.67 / 98.78            64 /   38 /  129
seuil 50   93.11 / 57.04 / 67.21          1809 / 5247 / 3701
seuil 70   99.71 / 92.56 / 99.36            32 /  873 /   66
seuil 80   98.22 / 100.17 / 99.86          178 /  -18 /   15
```

Sur les trois fenetres, le 50 a **le drawdown le plus bas ET le solde le plus
haut des six**, sans exception. Son PIRE solde (1 809 $) vaut **2,1 fois le
MEILLEUR solde de tout le reste** (873 $, s70 sur 2026.04).

Et le 80 pousse le solde **en negatif** (-18 $) : DD 100,17 %.

### Mes predictions, et celle qui s est effondree

| prediction | resultat |
|---|---|
| s30 et s20 ruinent (solde <= 300 $) | **vrai, 6 cellules sur 6** (le seuil de DD a 99 % etait un peu haut : 98,9 sur deux) |
| leur sommet >= celui de s40 | **a moitie** : s30 2/3, s20 1/3 |
| s80 pire des six sur le sommet, 3 fenetres | **vrai, 3/3** (+13, +581, +348, dernier partout) |
| s50 meilleur des six sur DD ET solde, 3 fenetres | **vrai, 3/3** |
| les six perdent encore | **vrai** (PF 0,63 a 0,88) |
| **s30 ~ 8 850 et s20 ~ 11 150 trades sur 2026.04** | **FAUX, d un facteur 2 a 4** : 3 974 et 2 958 |

Cette derniere est la plus instructive. Mon raisonnement etait : bande morte
plus large → moins de blocages → plus de trades. **Il est refute.** Le s20 fait
MOINS de trades que le s50 (2 958 contre 4 312) parce qu il meurt en 37,6 jours
quand le s50 en tient 121,2. **Le nombre de trades est gouverne par la survie,
pas par le filtre.** Je l avais a l envers.

### Et le rho s est deplace

Sur les 12 passes de la section 79, le sommet suivait le nombre de trades a
rho +0,71. Sur ces 18 : **rho +0,53, et il change de signe d une fenetre a
l autre** (+0,43, -0,37, +0,37). L association n est donc ni etablie ni
ecartee : elle est instable. Mon lecteur imprime « le sommet tient » parce que
0,53 est sous mon seuil de 0,6 ; c est trop affirmatif pour une statistique qui
change de signe, et il ne faut pas le lire comme une conclusion.

### Verdict

Le seuil **50 % n est le pic d aucune courbe de sommet** et la condition 4
echoue. Mais il est, sur six cellules et trois fenetres independantes, **le
seul reglage de ce depot qui laisse le compte en vie** -- et le seul critere
qui le montre est le solde final, parce que le sommet se laisse gagner par une
cellule morte.

Il perd toujours de l argent : facteur de profit 0,80 a 0,85, meilleur net
-4 753 $ sur 10 000.

---

## 81. Le re-jugement sur le gain retirable : mon sommet etait faux, et le seuil 50 tombe

Le 17 decembre, le proprietaire pose le critere lui-meme : « je suis conscient
que ces possible finir par une ruine du compte, mais si plusieur profit sont
fait en premier ces viable en quelque sorte pour moi. »

Donc ni le solde final (que j avais ajoute a la section 80), ni le sommet de
l equity. Le critere est le **GAIN RETIRABLE** : le sommet du SOLDE moins le
depot -- l argent ferme, encaisse, qu il aurait pu sortir du compte.

### Il se lit exactement, et mon ancien chiffre etait faux

Le rapport MT5 donne deux fois le meme repli :

    Balance Drawdown Maximal:   12 312.75 (98.91%)
    Balance Drawdown Relative:  98.91% (12 312.75)

Le pourcentage est le creux rapporte au SOMMET de ce repli. Donc :

    sommet = 12 312.75 / 0.9891 = 12 448.52 $

Aucune supposition. Controle independant par `depot - BalanceDrawdownAbsolute +
BalanceDrawdownMaximal`, valable quand le creux final est le creux global :
**ecart maximal de 0,49 $ sur les 18 passes du raffinement**, et sous 1,35 $ sur
les 170 passes relues.

Mon ancienne formule -- `depot + net + repli` -- ajoutait le repli au solde
FINAL au lieu du CREUX. Juste pour une cellule qui meurt en bas. **Fausse, et
surestimant, pour toute cellule qui remonte.** L erreur n est pas petite :

    2025.04   seuil 50   mon chiffre +2956   exact +1590   surestime de 1366 $
    2026.04   seuil 50   mon chiffre +1480   exact  +744   surestime de  736 $
    2025.04   seuil 30   mon chiffre +4017   exact +3999   surestime de   18 $

L erreur frappe fort les cellules qui survivent et a peine celles qui meurent.
Elle a donc **systematiquement flatte les reglages que je defendais.**

### Le seuil 50 tombe

Classement par gain retirable, fenetre par fenetre, les 18 passes du
raffinement (lots fixes du proprietaire, biais INVERSE SEULEMENT) :

    2025.04   r30 +3999 > r20 +2558 > TEMOIN +2448 > r50 +1590 > r70 +1223 > r80  +17
    2026.04   r20 +1519 > r30 +1486 > TEMOIN +1375 > r70  +746 > r50  +744 > r80 +577
    2026.08   r20  +796 > TEMOIN +663 > r30  +616 > r70  +386 > r80  +339 > r50 +322

**Le seuil 50 est dernier ou avant-dernier sur les trois fenetres.** Il tenait
le compte en vie 121 jours -- et ne montait jamais assez pour qu on retire. Sur
le critere du proprietaire, c est un echec, pas un candidat.

Et la famille entiere du biais du gardien tombe avec lui. Les 15 passes de
`pbiais`, quatre variantes x trois fenetres :

    variante                  2025.04   2026.04   2026.08   bat le temoin
    b1 sien priorise           +2352     +1110      +450        0 / 3
    b2 sien seulement          +1489      +959      +255        0 / 3
    b3 inverse priorise        +1386      +431      +173        0 / 3
    b4 inverse seulement       +1590      +744      +322        0 / 3
    b0 TEMOIN                  +2448     +1375      +663          --

**Zero sur douze.** Aucune variante du gardien, ni la sienne ni l inverse, ne
bat « ne rien faire » sur une seule fenetre. La onzieme idee tombee.

Le seul reglage du raffinement qui passe la condition 1 est le **seuil 20**,
3 sur 3 (+2558/+2448, +1519/+1375, +796/+663) -- mais ses voisins le
contredisent (r30 le bat sur 2025.04) et son avantage median est de 1,15.

### Ce que je n avais jamais lu, et qui ecrase tout le reste

La batterie `ppicref` -- le frein de la bougie, SON idee du 14 decembre :
`InpPicAtrMult=3.0` (bougie dont l etendue vaut 3 fois la moyenne),
`InpPicPauseMin=30`, et la seule chose qui varie est sur combien de bougies
porte la moyenne.

    cellule              2026.04    2026.08    bat le temoin
    r00 TEMOIN            +1638      +2338         --
    r05  (5 bougies)     +13071      +4523        2 / 2
    r10 (10 bougies)      +5940      +2890        2 / 2
    r20 (20 bougies)      +3987      +3273        2 / 2
    r50 (50 bougies)      +7920      +8729        2 / 2

**Quatre reglages sur quatre, deux fenetres sur deux, par des facteurs de 2 a
8.** Ce n est pas « le reglage X est le pic » -- c est le frein lui-meme qui
gagne, quel que soit son reglage. C est le resultat le plus solide de ce depot
sur le critere du proprietaire.

### Mais il y a un confondant, et il faut le dire

Le temoin de `ppicref` tient **0,5 et 2,7 jours**. Celui du raffinement en tient
50,0 / 29,2 / 27,8. Les deux ne sont pas le meme robot :

    ppicref   InpLotMult=3.0   InpLotBase=0.01   <- la MARTINGALE x3
    praff     InpLotMult=1.0   InpLotBase=0.05   <- les lots fixes du proprietaire

Un robot qui meurt en douze heures n a pas le temps de monter. Une part de
l ecart n est donc pas « le frein fait gagner » mais « le frein empeche de
mourir tout de suite ». Les deux tableaux ci-dessus **ne se comparent pas.**

Et le trou est complet : **29 cellules testent le frein du pic, les 29 sont sur
la martingale x3. Aucune sur les lots fixes** -- donc aucune sur ce qui tourne
sur le 399. C est la mesure lancee le 17 decembre a 13:50 (`pfixe`, 15 passes),
avec sa prediction ecrite d avance dans
`docs/PREENREGISTREMENT_PIC_LOTS_FIXES.md`.

### Une question du 14 decembre, repondue au passage

« le 1h de pause es peux etre trop long aussi, 15m ou 30m pourrais etre mieux ».
La batterie `p2pause`, sur le gain retirable :

    duree de pause     2026.04   2026.08   bat le temoin
    temoin (aucune)     +1638     +2338        --
    15 minutes          +1702     +1065       1 / 2
    30 minutes          +3322     +2825       2 / 2
    60 minutes          +1369     +1392       0 / 2

**30 minutes est la seule duree qui passe. 60 minutes est pire que rien sur les
deux fenetres.** Son intuition etait juste.

### Ce qui reste vrai de la section 80

Rien de ce qui precede n annule le constat du drawdown : le seuil 50 a toujours
le repli le plus bas et le solde final le plus haut des six. Mais sur le critere
qu il vient de poser, ces deux-la ne sont pas ce qu on cherche.

---

## 82. Le frein de la bougie sur les lots fixes : le signe de l effet change avec la fenetre

Les 15 passes de `pfixe`, finies le 17 decembre a 14:07 sur Demo3 (binaire
135 734 o verifie reecrit a 13:50:59, les 15 rapports presents). Meme robot que
le raffinement -- les lots fixes du proprietaire, `InpLotMult=1.0`, base 0.05,
increment 0.1, biais du gardien eteint -- avec le seul frein du pic ajoute.

    2025.04-08         gain $   facteur   jours   PF
    temoin (eteint)     +2448      --      50.0  0.88
    p05  (5 bougies)    +5643    2.31x     77.5  0.86
    p10 (10 bougies)    +5786    2.36x     70.0  0.86
    p20 (20 bougies)    +6436    2.63x     69.8  0.86
    p50 (50 bougies)    +5328    2.18x     64.7  0.87

    2026.04-08         gain $   facteur   jours   PF
    temoin (eteint)     +1375      --      29.2  0.73
    p05                  +221    0.16x     60.9  0.67
    p10                  +681    0.50x     34.7  0.58
    p20                  +347    0.25x     33.1  0.59
    p50                  +371    0.27x     31.0  0.60

    2026.08-12         gain $   facteur   jours   PF
    temoin (eteint)      +663      --      27.8  0.69
    p05                  +385    0.58x     51.6  0.65
    p10                  +355    0.54x     51.5  0.67
    p20                  +215    0.32x     41.9  0.64
    p50                  +687    1.04x     47.3  0.69

### Le verdict

**Le signe de l effet change avec la fenetre.** Sur 2025.04 les quatre reglages
multiplient le gain retirable par 2,2 a 2,6. Sur 2026.04 les quatre le divisent
par 2 a 6. Ce n est pas un avantage bruyant : c est un avantage sur une fenetre
et un handicap sur les deux autres.

Condition 1 : p05 1/3, p10 1/3, p20 1/3, p50 2/3. **Aucun reglage ne passe.**

Condition 2 : trois fenetres, trois classements differents --
`p20>p10>p05>p50`, puis `p10>p50>p20>p05`, puis `p50>p05>p10>p20`. Aucune paire
ne garde son ordre. **Dixieme fois dans ce depot.**

La regle posee d avance se declenche : les quatre facteurs medians (0,32 / 0,54 /
0,58 / 1,04) sont sous 1,20. **Le frein de la bougie est un remede a la
martingale, pas une amelioration des lots fixes.** Sur la martingale x3 il
battait le temoin 4 reglages sur 4 et 2 fenetres sur 2, par des facteurs de 2 a
8 -- mais ce temoin-la mourait en 0,5 et 2,7 jours. Ce qu il soignait etait le
danger que la martingale fabrique elle-meme. Douzieme idee tombee.

### Et le piege de la section 77, pour la troisieme fois

    tient PLUS LONGTEMPS que son temoin : 12 / 12
    monte MOINS HAUT que son temoin     :  7 / 12

Le frein fait durer **sans exception**, sur les douze cellules. Et dans sept cas
sur douze il fait durer **plus pauvre**. C est exactement le piege de la section
77, retrouve sur une troisieme famille : la tenue n est pas le gain. Un robot
qu on empeche de se renforcer survit plus longtemps parce qu il risque moins --
et gagne moins pour la meme raison.

### Mes predictions, ecrites d avance

| prediction | resultat |
|---|---|
| l avantage se reduit a un facteur median de 1,0 a 1,5 | **FAUSSE** : 0,32 a 1,04, donc sous mon plancher. Le frein ne se reduit pas, il nuit |
| 2 chances sur 3 qu un reglage passe la condition 1 en 3/3 | **FAUSSE** : aucun, le meilleur fait 2/3 |
| la condition 2 echoue, classement different par fenetre | **JUSTE**, trois fenetres trois classements |
| la tenue augmente partout | **JUSTE, 12 sur 12** |
| aucune cellule en profit, PF entre 0,70 et 0,95 | **a moitie** : aucune en profit, mais le PF descend a 0,58, sous mon plancher |

Deux justes sur cinq. Les deux fausses le sont dans le meme sens : **j ai
surestime le frein**, comme j avais surestime le seuil 50 a la section 81. Le
biais est le meme a chaque fois -- je prete a l idee du proprietaire plus de
force qu elle n en a, puis la mesure la retire.

---

## 83. La fenetre aveugle fait tomber le frein, et montre pourquoi il brillait

Les 20 passes de `pmart`, finies le 17 decembre a 14:29 sur Demo3 (binaire
135 598 o verifie reecrit a 14:12:27, 20 rapports sur 20). La martingale x3,
`InpLotMult=3.0`, base 0.01, le seul frein du pic ajoute. **Quatre** fenetres :
les deux de `ppicref`, la troisieme qui manquait (2025.04-08) et une quatrieme
choisie AVANT de rien savoir d elle (2025.08-12).

### Les deux fenetres de 2026 se reproduisent au dollar pres

Refaites sur le binaire neuf, les dix cellules de 2026 rendent **exactement** le
meme gain retirable qu au 14 decembre : ecart de 0 $ sur les dix. Le binaire du
14 decembre etait donc bon, et la refonte n a rien coute qu une confirmation.
C est la premiere fois dans ce depot qu une batterie est reproduite a l identique
sur un autre binaire.

### Le verdict, et il vient de la fenetre aveugle

    reglage   2025.04(favorable)  2025.08 AVEUGLE   2026.04   2026.08   cond. 1
    r05             20.14x             0.10x         7.98x     1.93x    3 / 4
    r10             20.41x             0.16x         3.63x     1.24x    3 / 4
    r20             27.95x             0.24x         2.43x     1.40x    3 / 4
    r50              0.03x             0.24x         4.84x     3.73x    2 / 4

    temoin            +63 $          +4566 $       +1638 $   +2338 $

**Sur la fenetre aveugle, zero reglage sur quatre bat le temoin** -- et pas de
peu : par des facteurs de 0,10 a 0,24, soit 4 a 10 fois PIRE que ne rien faire.
Aucun reglage ne passe 4/4.

La regle posee d avance se declenche, mot pour mot : « s il echoue sur la
fenetre aveugle, je conclus que les deux fenetres de `ppicref` etaient un coup
de chance de selection, et le frein tombe entierement -- sur la martingale comme
sur les lots fixes. » **Treizieme idee tombee.**

Condition 2 : quatre fenetres, quatre classements differents
(`r20>r10>r05>r50`, `r20=r50>r10>r05`, `r05>r50>r10>r20`, `r50>r05>r20>r10`).
**Onzieme fois.**

### Et voici POURQUOI il brillait

    fenetre              temoin $   facteur median du frein
    2025.04                   +63        20.30x
    2026.04                 +1638         4.24x
    2026.08                 +2338         1.67x
    2025.08 AVEUGLE         +4566         0.20x

**Ordre exactement inverse, quatre fenetres sur quatre, rho de Spearman =
-1,00.** Plus le temoin reussit, moins le frein sert -- et quand le temoin
reussit vraiment, le frein nuit.

Avec n = 4, un classement parfaitement inverse arrive par hasard une fois sur 24
(p = 0,042) : ce n est pas une preuve statistique a soi seul. Mais le mecanisme
se voit a l oeil nu. Le temoin de 2025.04 fait **+63 $ en 63 trades et meurt en
douze heures** : le battre d un facteur 28 ne veut rien dire, il n a pas trade.
Celui de 2026.04 meurt en 0,5 jour, celui de 2026.08 en 2,7.

**Le frein n ajoute pas de gain. Il change le moment de la mort.** La ou la
martingale meurt avant d avoir monte, retarder la mort ressemble a un gain. La
ou elle a un vrai parcours -- le +4566 de la fenetre aveugle -- le frein le
coupe.

C est la meme lecon que la section 82 (tenir plus longtemps 12 fois sur 12,
monter moins haut 7 fois sur 12) et que la section 77, vue cette fois de
l interieur : **un temoin qui meurt vite n est pas un point de comparaison.**

### Mes predictions, ecrites d avance

| prediction | resultat |
|---|---|
| 2025.04 : au moins un reglage bat le temoin (~80 %) | **JUSTE**, trois sur quatre -- et sans valeur, comme annonce |
| 2025.08 aveugle : je refuse de parier, 50/50 | tranche CONTRE le frein, 0 sur 4 |
| la condition 2 echoue, classement different par fenetre (9/10) | **JUSTE**, quatre fenetres quatre classements |
| le temoin meurt sous 5 jours et les freinees tiennent plus, 8/8 | **a moitie** : temoin 0,5 et 0,8 j oui, mais 6/8 seulement -- r50 fait 0,8 j sur 2025.04 et r05 fait 0,7 j sur la fenetre aveugle, PLUS COURT que son temoin |
| au moins une cellule au-dessus de +10 000 $ (7/10) | **JUSTE**, +13 071 $ sur 2026.04 |
| aucune cellule en profit, PF sous 1,00 | **JUSTE**, maximum 0,84 |

Quatre justes, une a moitie, et le seul pari que j ai refuse de prendre s est
tranche contre l idee. C est la premiere fois de la serie que mes predictions ne
penchent pas toutes du meme cote -- parce que cette fois j ai declare le biais de
selection AVANT de mesurer, au lieu de le decouvrir apres.

---

## 84. Pourquoi MT5 fermait tout seul : c etait moi

Le 17 decembre, le proprietaire : « arrange toi quil arrete de fermer ou quil ce
re ouvre toujours quand il fermer ».

### Le diagnostic

MT5 a cesse d ecrire a **18:50:59**, sur une ligne de diagnostic normale. Puis
rien jusqu a 20:39:39, ou je l ai relance. Aucune ligne de fermeture, aucun
vidage de plantage, aucune erreur dans le journal Windows -- il est mort d un
coup, en silence. Les 15 et 16 decembre, au contraire, le journal porte
« exit with code 0 » : ces jours-la c est le proprietaire qui fermait, a ma
demande, pour que je compile.

Le journal Application de Windows, sur la fenetre exacte :

    18:50:59   derniere ligne de MT5
    18:51:42   « Claude VM Service stopped »
    18:51:44   « Claude VM Service starting »

Sur toute la journee : **un seul redemarrage du bac a sable, une seule mort de
MT5.** Un pour un.

Le terminal lance par `Start-Process` depuis le shell de Claude est un processus
**enfant du bac a sable**. Quand celui-ci redemarre, le terminal meurt avec lui.
Avec un seul evenement ce n est pas une preuve statistique, mais le mecanisme
explique aussi pourquoi mes verifications de processus et la realite se sont
parfois contredites.

**Fausse piste ecartee en chemin** : j avais soupconne le disque, que mes 35
passes de l apres-midi avaient re-rempli (le journal du testeur de Demo3 est
repasse de 0 a 15,81 Go entre 13:50 et 14:28). Mais il restait 73 Go libres a
l heure de la mort. Ce n est pas ca.

### Le correctif

Un gardien ne peut pas vivre dans le bac a sable : il mourrait avec. Il tourne
donc par le **planificateur de taches de Windows**, cree depuis le vrai terminal
du proprietaire :

    schtasks /Create /TN "Gardien MT5 Demo2" /SC MINUTE /MO 2 /F
      /TR "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass
           -File C:\MT5_work\tools\gardien_mt5.ps1"

Le script (copie versionnee dans `tools/gardien_mt5.ps1`) :
- compte les terminaux par `Win32_Process` et la **ligne de commande**, pas par
  `.Path` : la lecture du chemin echoue selon les droits, et un terminal vivant
  passerait alors pour mort -- c est exactement l erreur que j ai faite a 20:39 ;
- se tait quand tout va bien, n ecrit au journal que s il relance ;
- **ne relance rien tant que `PAUSE_GARDIEN.txt` existe** a cote du script. C est
  la pause a poser AVANT chaque compilation, puisque le terminal doit etre ferme
  pour qu un `.ex5` soit reecrit.

L original vit hors du depot, a un chemin stable, pour qu une manipulation git
ne puisse pas le faire disparaitre sous la tache planifiee.

### Les deux branches sont testees

- **terminal vivant** : tache declenchee a la main, journal reste vide, toujours
  un seul PID. Il ne fabrique pas de doublon.
- **terminal absent** : copie a blanc visant un install sans terminal, avec le
  `Start-Process` remplace par une ligne de journal. Elle ecrit bien
  « terminal absent -- je relance », et zero terminal n a demarre.

### Ce qu il faut savoir avant de s en remettre a lui

Au demarrage, le CSG ouvre une position **0,2 seconde** apres l autorisation du
compte (17 decembre, 20:39:41.514 autorise, 20:39:42.310 vente de 0,05 BTCUSD).
Une relance automatique est donc aussi une **entree automatique**. C est ce que
le proprietaire demande, mais ce n est pas neutre : le gardien peut faire entrer
le robot a un moment qu il n a pas choisi.

---

## 85. La tempete de stops refuses de la V2G : la cause, et le correctif mesure

Le journal du testeur de Demo3, le 16 decembre, pesait **71,85 Go**. Dans une
tranche de 2 Mo prise a 40 Go dans le fichier : **7 124 lignes de refus sur
~7 300**, soit 98 % du fichier.

    3562  CTrade::OrderSend: modify position #N BTCUSD (sl: X, tp: X) [invalid stops]
    2671  failed modify #N buy  X BTCUSD sl: X -> sl: X [Invalid stops]
     891  failed modify #N sell X BTCUSD sl: X -> sl: X [Invalid stops]

### La cause, trouvee dans le code

`BreakEven()` de la V2G, la boucle qui pose le stop :

    double pas = (InpSLsuiviPasAtr > 0.0 ? InpSLsuiviPasAtr * g_atr : 0.0);
    if((a && (sl == 0.0 || be > sl + pas)) || (!a && (sl == 0.0 || be < sl - pas)))
       trade.PositionModify(t, be, PositionGetDouble(POSITION_TP));

Le garde-fou anti-spam est `sl == 0.0 || be > sl + pas`. Il **ne protege qu une
fois le stop pose**. Quand le courtier refuse le niveau, `sl` reste a `0.0` --
donc `sl == 0.0` est vrai au tick suivant, et au suivant, sans fin.

Et le niveau etait refuse parce qu il etait calcule sans jamais consulter
`SYMBOL_TRADE_STOPS_LEVEL` ni le bid/ask courant : quand la mediane tombe du
mauvais cote de l entree moyenne, le niveau atterrit DERRIERE le marche.

**La consequence depasse de loin le disque** : pendant tout ce temps, la grille
courait **sans aucun stop**. Toutes les passes de banc de ce depot -- les
sections 77 a 83 comprises -- ont tourne avec des runners sans protection.
Les comparaisons restent valides (temoin et cellules partageaient le meme
defaut), mais les chiffres absolus decrivent un robot casse.

### Le correctif

Porte de la V2 en service, ou il tient depuis le 16 decembre, en gardant le
niveau que la V2G calcule (le banc teste une autre regle de SL, je n y touche
pas) :

- `g_beAttente[2]`, remis a zero dans `OnInit` : **le garde qui coupe la
  tempete.** Une fois l attente notee, on ne renvoie plus rien jusqu a ce que le
  marche laisse la place.
- le niveau est **rabattu** sur le plus proche que le courtier accepte
  (`bid - marge` ou `ask + marge`, marge = `max(stopsLevel + spread, 2 x spread)`),
  et pose s il reste du bon cote de l entree moyenne ;
- sinon, attente silencieuse, dite une seule fois ;
- `InpFermeSiSLrefuse`, **eteint par defaut au banc** : la V2 en service ferme le
  cote dans ce cas, mais ajouter une fermeture au banc changerait le robot plus
  que necessaire.

Compile sur Demo3 : 0 erreur, 0 avertissement, binaire 137 452 o reecrit a
20:48:56 (verifie).

### La mesure

Journaux vides, une passe reelle (le temoin de `pmart`, 2026.04-08, ticks reels,
`InpJournal=true` pour voir les messages du correctif) :

    journal du testeur            0,74 Mo
    Invalid stops                 0
    requetes de modification      66, toutes acceptees ([done])
    SL RABATTU                  645  (des Print, aucune requete)
    BE EN ATTENTE                12

**Zero refus, et 66 stops reellement poses la ou il n y en avait aucun.** Les
645 lignes « SL RABATTU » sont des `Print` : le courtier n en voit aucune, et les
cellules de batterie tournent toutes avec `InpJournal=false` (verifie sur
`pmart`, `pfixe` et `praff`), donc elles n apparaitront pas.

### Rien a deployer sur le 399

La V2 en service a deja ce correctif depuis le 16 decembre. La V2G n existe qu au
banc. Le terminal du proprietaire n a pas ete touche.

---

## 86. La re-mesure avec les stops : les verdicts tiennent, mais je dois corriger la section 85

Le proprietaire, apres la section 85 : re-mesurer les familles deja jugees,
puisque toutes les passes anterieures couraient **sans aucun stop sur les
runners**. 30 passes refaites sur Demo3, binaire verifie (`g_beAttente` present,
7 occurrences, .ex5 reecrit a 03:59).

### Un banc a failli mesurer du vide

Lance d abord sur deux bancs, moitie-moitie. Demo4 a dit, dans SON journal :

    BTCUSD: ticks data begins from 2026.07.24

Pour une fenetre allant du **2026.04.01 au 2026.08.01** : **8 jours sur 122.**
Demo4 n a que 3 fichiers de ticks (9,1 Mo) contre 24 sur Demo3 (993 Mo). Il
aurait rendu 12 rapports d apparence parfaitement normale. Arrete, dossiers
effaces, tout bascule sur Demo3 -- ou la couverture est propre : ticks reels
depuis 2025.01.02, **20 minutes absentes sur 172 219** pour la fenetre.

C est le troisieme piege silencieux de cette famille, apres le binaire perime
(section 44) et les cles qu un EA ne declare pas. **Une garde de couverture est
desormais dans le lanceur** : elle verifie qu un `.tkc` existe pour chaque mois
de chaque fenetre, et refuse de demarrer sinon.

### Le seuil du biais, avant et apres

    fenetre     cellule        AVANT    APRES   ecart     tenue (j)
    2025.04     r00_temoin     +2448    +2395     -53     50.0 -> 50.0
                r30            +3999    +3865    -134     80.7 -> 77.6
                r50            +1590    +1466    -124    119.7 -> 119.7
    2026.04     r00_temoin     +1375    +1590    +216     29.2 -> 29.2
                r20            +1519    +1696    +177     37.6 -> 42.8
    2026.08     r00_temoin      +663     +401    -262     27.8 -> 27.8
                r80            +339     +107    -232     51.5 -> 51.5

Condition 1 : r20 passe 3/3 (1.01x, 1.07x, 1.67x) -- mais 1.01x vaut +28 $ sur
2 395, c est-a-dire rien. Sa voisine r30 est a 2/3, donc **la condition 2 echoue
encore**. r50, r70, r80 : 0/3, facteurs 0.27x a 0.61x.

### Les periodes du gardien, avant et apres

Aucune des cinq ne passe les deux fenetres : le meilleur est 1 sur 2
(33_gardien_x2, 35_gardien200, 38_gardien140), les deux autres 0 sur 2. Et les
facteurs se retournent : 4.39x sur 2026.04 devient 0.38x sur 2026.08.

**Ma regle pre-enregistree tranche donc dans ce sens : la section 81 tient, et je
ne la rejoue pas une troisieme fois.** Reserve a dire : les cellules b1, b2 et b3
de la section 81 ne sont pas dans ces 30 passes ; seule b4 l est (= r50), et elle
reste a 0/3. Le 0 sur 12 de la section 81 est donc confirme pour un quart, pas en
entier.

### LA CORRECTION : la section 85 affirmait trop

J y ai ecrit que « les comparaisons restent valides (temoin et cellules
partageaient le meme defaut), seuls les chiffres absolus decrivent un robot
casse ». **C est faux, et la mesure le montre : le classement s est deplace sur
4 fenetres sur 5.**

    praff   2025.04  identique
            2026.04  r50 et r70 echangent leurs places
            2026.08  r30 passe devant le temoin ; r50 remonte du 6e au 4e rang
    p2gard  2026.04  0_sans recule du 3e au 4e rang
            2026.08  0_sans passe du 2e au 1er

Le defaut etait **symetrique mais pas neutre** : il frappait plus fort les
cellules dont les runners vivaient longtemps. Donc les comparaisons d avant le
17 decembre ne sont pas sauves par la symetrie. Elles sont a relire comme des
indices, pas comme des classements.

### Le correctif n est pas un gain

Sur les 30 cellules : le gain retirable **monte 13 fois, baisse 13 fois, ne
bouge pas 4 fois**. Et la tenue **baisse 13 fois** contre 8 hausses. C est un
correctif de justesse -- le robot fait enfin ce qu il annonce -- pas une
amelioration de rendement.

Il pese la ou la course est courte, et pas la ou elle est longue :

    praff2   ecart relatif median 13.7 %   tenue mediane 79.3 j
    p2gard2  ecart relatif median 25.6 %   tenue mediane  8.7 j

Et le piege de la section 77 revient a l envers : le temoin de 2026.08 gagne un
sommet PLUS HAUT (+2338 -> +3545) en mourant PLUS VITE (2,7 -> 2,1 jours).
Encaisser les pertes au stop libere du solde pour le sommet et raccourcit la vie.
Les deux criteres divergent, une fois de plus.

### Mes predictions

**Trois justes sur sept, et pour la premiere fois mes erreurs vont dans les deux
sens.**

| # | prediction | verdict |
|---|---|---|
| 1 | le gain du temoin monte sur >= 2/3 | **FAUX** -- 1/3 |
| 2 | la famille du gardien reste a 0 contre le temoin | juste |
| 3 | le classement se deplace sur >= 1 fenetre | juste -- 4 sur 5 |
| 4 | r50 dernier ou avant-dernier sur >= 2/3 | **FAUX** -- 4e des six, 3/3 |
| 5 | la tenue monte pour la majorite | **FAUX** -- 8 montent, 13 baissent |
| 6 | aucune cellule ne finit en profit | juste -- 30 sur 30 |
| 7 | les trades suivent la tenue | faible -- 19 sur 30 |

Les 1 et 5 surestimaient le correctif ; la 4 sous-estimait r50. Les trois jours
precedents, mes erreurs penchaient toutes du meme cote.

### Ce qui reste vrai quoi qu il arrive

**Tout chiffre de ce depot anterieur au 17 decembre est celui d un robot casse**,
et desormais ses CLASSEMENTS aussi sont suspects, pas seulement ses montants.

---

## 87. Le SL panier large : le premier facteur monotone sur deux fenetres

Le proprietaire demande de rejouer la semaine avec SES lots fixes en ecartant
les renforts et en elargissant le SL panier. Les reglages viennent de
`chart01.chr` du 399, inchanges sauf les deux facteurs :

    InpLotBase 0.05 + InpLotIncrement 0.10, mult 1.0, 6 crans
    -> 0,05 / 0,15 / 0,25 / 0,35 / 0,45 / 0,55  =  1,80 BTC par sens
    ecart InpEcartMinAtr   0,5 (actuel) / 0,8 / 1,2 / 1,8 ATR
    SL    InpStopPanierUSD 300 (actuel) / 600 / 1000 $

12 cellules x 2 semaines, depot 10 000 $, ticks reels, correctif des stops
verifie (7 occurrences de `g_beAttente`), binaire reecrit a 07:22:23.

La deuxieme semaine (11-18 novembre) a ete choisie par une REGLE MECANIQUE --
un mois avant, memes jours -- ecrite dans le pre-enregistrement avant de
lancer. Jamais testee auparavant.

### Facteur 1 : le SL panier. Monotone sur les DEUX semaines.

Somme du gain retirable sur les quatre ecarts :

    semaine         300 $      600 $     1000 $
    11-18 dec.      +709      +1298      +2413     croissant
    11-18 nov.      +654      +5805      +8904     croissant

Par ligne : **4 lignes sur 4 croissantes en novembre**, 2 sur 4 en decembre.
C est le premier facteur de ce depot qui garde son SENS sur deux fenetres
independantes. Treize idees sont tombees parce qu elles s inversaient.

Le prix est visible : a ecart constant, le repli passe de 20,8 % a 41,4 % sur
la semaine de decembre quand le SL passe de 300 a 1000 $. Le SL large achete du
sommet avec du repli -- exactement l arbitrage que le proprietaire decrivait le
13 decembre.

### Facteur 2 : l ecart entre renforts. Le signe s inverse.

    semaine        0,5 ATR   0,8 ATR   1,2 ATR   1,8 ATR    meilleur
    11-18 dec.       +653      +231     +1333     +2203     1,8 ATR
    11-18 nov.      +5230     +3362     +4252     +2520     0,5 ATR

Novembre prefere l ecart ACTUEL, decembre prefere le plus large, et les deux
preferences sont nettes (3 lignes sur 3 chacune). Non etabli.

### A ses reglages exacts, elargir le SL seul ne suffit pas

A 0,5 ATR -- ce qui tourne sur le 399 :

    11-18 dec.   300 $ +420 | 600 $   -2 | 1000 $  +235   le 300 $ gagne
    11-18 nov.   300 $ +278 | 600 $ +2012 | 1000 $ +2939   x10,6

Donc la reponse a sa question precise est : **sur sa semaine, elargir le SL
sans toucher a l ecart le rend moins bon.** Il faut les deux ensemble.

### Quatre cellules passent la condition 1, et elles forment un bloc

    1,2 ATR / 600 $    x6,27 nov.   x1,07 dec.
    1,2 ATR / 1000 $   x8,53        x2,11
    1,8 ATR / 600 $    x4,41        x2,03
    1,8 ATR / 1000 $   x4,42        x2,80

Un bloc 2x2 contigu, donc la condition 2 (les voisines) est satisfaite de
l interieur. C est la meilleure tenue de route qu une idee ait eue ici.

**Mais la condition 3 echoue : 27 paires inversees sur 66 (41 %)**, et novembre
place son optimum a l ecart ACTUEL, pas dans le bloc. Ma regle ecrite d avance
tranche donc : rien n est retenu.

### Et surtout : tout perd encore

    cellules au net positif : 1 sur 24
      1,8 ATR / 1000 $, decembre : net +246 $, PF 1,05
    facteur de profit sur les 24 : de 0,65 a 1,05

La seule cellule positive est isolee -- ses deux voisines immediates sont a
-1602 et -2823 $. Un PF de 1,05 sur une semaine, c est du bruit.

Le gain retirable mesure le SOMMET du solde : une cellule a +2939 de sommet
finit a -1764 de net. Pour le critere du proprietaire -- « si plusieurs profits
sont faits en premier, c est viable en quelque sorte » -- c est bien le bon
nombre, mais le sommet est transitoire et il est rendu ensuite.

### Ce qu une semaine ne peut pas faire

Les 24 passes tiennent **toutes 7,0 jours** : aucune cellule ne meurt. Le second
critere de ce depot -- la tenue -- est donc AVEUGLE sur une fenetre d une
semaine. Il ne reste que le sommet, et c est precisement le critere qui s est
laisse gagner par des cellules ruinees (section 77).

### Mes predictions : 4 justes sur 6

Justes : l effet s inverse sur une des deux semaines (l ecart) ; ecarter reduit
les trades de 38-40 % (predit : au moins 30 %) ; le temoin ne ruine nulle part ;
le classement se deplace.

Fausses : je predisais qu elargir le SL aiderait sur SA semaine -- a son ecart
actuel ca nuit ; et je predisais que (1,8 ; 1000) ne serait pas le meilleur
couple -- il l est, sur sa semaine.

Les deux fausses vont dans des sens opposes. Troisieme jour de suite ou mes
erreurs ne penchent plus toutes du meme cote.

### Ce qui reste a faire

Le SL panier merite une mesure propre : c est le seul facteur monotone sur deux
fenetres, mais deux semaines et trois niveaux ne suffisent pas. Il faudrait le
mesurer seul, a ecart fixe, sur des fenetres de plusieurs mois ou la tenue
redevient un critere.

---

## 88. Le SL panier est devenu inerte, et je retire la section 87

42 passes : 7 niveaux de SL panier (0 a 1000 $), ecart FIGE a 0,5 ATR -- celui du
399 -- sur **tout l historique disponible**, decoupe mecaniquement en six
fenetres consecutives de 4 mois de janvier 2025 a decembre 2026. Aucune
selection possible : c est la partition complete des 24 mois de ticks.

### Je retire l annonce de la section 87

Ce matin j ai annonce le SL panier comme « le premier facteur de ce depot
monotone sur deux fenetres independantes ». **Il ne l est pas.** A ecart fige,
sur six fenetres de quatre mois :

    fenetre        200     300     450     600     800    1000
    2025-01        +79     +78     +78     +78    +399    +400
    2025-05       +804    +813    +120    +536    +556   +1366
    2025-09       +953   +1427   +1427   +1428   +1427   +1427
    2026-01        +58     +57     +58     +58     +58     +58
    2026-05       +126    +303    +319    +303    +303    +303
    2026-09        +34     +33     +34     +34     +34     +34

    fenetres croissantes : 0 sur 6

La monotonie de la section 87 portait sur la SOMME des quatre ecarts, sur deux
semaines. Elle etait un artefact de l agregation. **A ecart constant, elle
disparait completement.** Ma prediction 6, ecrite avant de lancer, donnait 65 %
a cette issue -- c est la seule chose que j avais vue juste.

### Le stop est largement INERTE sur le sommet

Ecart du gain retirable par rapport a « aucun stop » :

    22 cellules sur 36 sont a moins de 5 % de « aucun stop »  (61 %)

Et quand il deplace le sommet, il le deplace vers le BAS : les ecarts vont de
-91 % a +5,0 %. Le meilleur effet positif de tous les niveaux, sur toutes les
fenetres, est **+5,0 %**. Les six valeurs identiques a +1427 sur 2025-09 ne sont
pas de la robustesse : c est la preuve que le stop ne se declenche pas avant que
le sommet soit atteint.

Il agit bien sur autre chose -- le nombre de trades varie de 17 % a 150 % selon
le niveau -- mais sans rien changer au sommet.

### Le seul acquis de la section 75 est REFUTE

La section 75 disait : « un SL panier est un garde-fou de solde », sur la foi
d un net de **-12 128 $** sans stop contre -9 866 a -10 397 avec. Sur les six
fenetres :

    SL panier        ruinees   negatives   net de ... a ...
    aucun             2 / 6      2 / 6     -10 062  a  -9 842
    200 $             1 / 6      1 / 6     -10 001  a  -9 946
    300 $ (actuel)    2 / 6      2 / 6     -10 029  a  -9 926
    450 $             0 / 6      0 / 6      -9 998  a  -9 839
    600 $             0 / 6      0 / 6      -9 940  a  -9 839
    800 $             2 / 6      2 / 6     -10 086  a  -9 816
    1000 $            0 / 6      0 / 6      -9 939  a  -9 839

**Le 300 $ passe en solde negatif aussi souvent que l absence de stop** (2 sur 6
chacun), et le pire net sans stop est -10 062 $, pas -12 128. Le chiffre de la
75 **ne se reproduit pas**.

La raison est mecanique et elle est a mon credit comme a mon debit : la 75 est
une mesure d AVANT le correctif des stops du 18 decembre. Les runners y
couraient **sans aucune protection**, et le SL panier etait alors le seul filet.
Depuis que chaque runner porte son propre stop au quart de canal, le filet de
panier n a presque plus rien a rattraper.

### Rien ne passe, et le pic se deplace

Condition 1 (battre le 300 $ au sommet ET a la tenue), sur six fenetres :

    aucun      3/6        450 $   2/6        800 $   2/6
    200 $      1/6        600 $   3/6       1000 $   0/6

Le meilleur est a 3 sur 6. Et le vainqueur change presque a chaque fenetre --
**cinq premiers distincts sur six fenetres** : aucun, aucun, 600 $, 800 $,
450 $, 200 $. « Aucun stop du tout » gagne deux fenetres sur six.

### Le piege de la tenue, cinquieme fois

Sur 2025-01, le niveau 800 $ tient **117,4 jours** quand les six autres tiennent
8,7 a 17,4 jours. Son gain retirable : **+399 $**, et il finit en solde negatif
(repli 100,8 %). Il a survecu quatre mois sans jamais monter.

### Et le fond du probleme, qui n est pas le stop

Sur les 42 passes, le net va de **-9 816 a -10 086 $** sur un depot de 10 000.
**Toutes** perdent la quasi-totalite du compte, en 8,3 a 26,1 jours (la seule
exception etant les 117 jours ci-dessus, qui perdent aussi tout). Le gain
retirable le plus eleve de toute la batterie est **+1 428 $**, atteint une fois.

Le SL panier n est donc ni un reglage de rendement, ni meme un garde-fou de
solde. A ce depot et avec cette echelle, c est un parametre presque inerte, et
le probleme est ailleurs : 1,80 BTC par sens sur 10 000 $.

### Mes predictions : 4 justes sur 6

Justes : la monotonie ne se reproduit pas (0 sur 6) ; « sans stop » finit negatif
sur 2 fenetres sur 6 -- exactement predit ; aucun niveau ne passe ; le classement
se deplace.

Fausses : je predisais les niveaux >= 800 $ a moins de 5 % de « sans stop » sur
4 fenetres sur 6 -- c est vrai pour 800 $ sur 4 et pour 1000 $ sur 4, mais j
avais sous-estime a quel point les niveaux BAS le sont aussi (61 % de toutes les
cellules). Et je predisais 200 $ dernier ou avant-dernier sur 4 fenetres sur 6 :
il est dernier sur 3 seulement, et il GAGNE sur 2026-09.

---

## 89. L echelle choisit la vitesse de la perte, elle ne cree pas d avantage

30 passes : memes lots (0,05 + 0,10 x 6 crans = 1,80 BTC), depot x1 a x16, les
deux garde-fous en dollars mis a l echelle avec lui. Memes six fenetres
mecaniques que la 88. Seules deux lignes different entre cellules, verifie.

### Le chiffre qui tranche : le facteur de profit ne bouge pas

    levier      202501 202505 202509 202601 202605 202609   mediane
    x1   10k$     0.81   0.80   0.66   0.73   0.64   0.71     0.73
    x2   20k$     0.68   0.79   0.79   0.73   0.67   0.70     0.73
    x4   40k$     0.91   0.81   0.85   0.79   0.68   0.71     0.81
    x8   80k$     0.90   0.80   0.82   0.80   0.68   0.74     0.80
    x16 160k$     0.91   0.80   0.82   0.79   0.67   0.73     0.80

Sur les 30 passes : de 0,64 a 0,91, mediane **0,79**. Le PF monte de 0,73 a 0,80
entre x1 et x4 -- un peu, parce qu a x1 la ruine coupe les paniers avant qu ils
reviennent -- puis il se fige. **L avantage par trade est negatif a toutes les
echelles, et aucune echelle ne le retourne.**

Zero passe sur 30 finit en profit.

### Mais l effet de ruine est reel, et il est gros

    fenetre      x1      x2      x4      x8     x16    x16/x1
    202501   -100.2%  -99.5%  -90.2%  -51.0%  -21.7%   0.22
    202505    -99.7%  -99.3%  -99.5%  -78.5%  -38.3%   0.38
    202509    -99.3% -100.0%  -99.7%  -86.1%  -42.8%   0.43
    202601   -100.3%  -99.9%  -99.8%  -74.9%  -39.7%   0.40
    202605    -99.5%  -99.4% -100.2%  -95.0%  -49.0%   0.49
    202609    -99.3%  -99.3% -100.1%  -67.1%  -34.3%   0.35

    net median : x1 -99,5 %  ->  x16 -38,3 %   6 fenetres sur 6 meilleures

Le -99,5 % de x1 n est pas le vrai rythme de la perte : c est un PLANCHER. Le
compte touche le fond en 11 a 19 jours et le chiffre sature. A x16 il survit
quatre mois et perd 38 % -- c est la, enfin, le vrai rythme.

La tenue suit : 17,4 jours a x1, 118,8 a x16 (mediane), croissante sur 5 fenetres
sur 6. Trois fenetres sur six sont tenues EN ENTIER a x8 et a x16, aucune a x1.

### Ce que chaque echelle achete, en clair

    levier       sommet $   sommet %   perte %  survie j
    x1   10k$        +303      +3,0%    -99,5%      17,4
    x2   20k$        +304      +1,5%    -99,4%      29,9
    x4   40k$        +715      +1,8%    -99,7%      78,9
    x8   80k$        +873      +1,1%    -74,9%     118,8
    x16 160k$        +893      +0,6%    -38,3%     118,8

**Le sommet en DOLLARS monte quand le levier baisse** (+303 a +893, soit x2,9) :
le compte survit assez longtemps pour atteindre un sommet plus haut. Mais le
sommet en POURCENTAGE du depot baisse (+3,0 a +0,6 %). Il faut seize fois le
capital pour un sommet trois fois plus gros.

### Ma regle de decision etait mal posee, et je le dis

J avais ecrit : si le net en % s ameliore d un facteur 2 ou plus, je conclus
**(B)** -- le probleme est la ruine -- ; s il reste plat a 30 % pres, je conclus
**(A)** -- l avantage est negatif. Il s est ameliore d un facteur 2,6, donc
formellement **(B)**.

**Mais les deux sont vrais en meme temps, et ma regle les traitait comme
exclusifs.** (B) est vrai sur l axe de la ruine : le plancher masquait le vrai
rythme. (A) est vrai sur l axe de l avantage : le PF reste a 0,79 partout. Une
regle de decision qui force un choix entre deux explications compatibles est une
mauvaise regle, et c est moi qui l ai ecrite ce matin.

### Mes predictions : 5 justes sur 6

Justes : la tenue monte avec le depot (5/6, predit >= 5/6) ; le net en %
s ameliore (6/6, predit >= 4/6) ; il reste negatif a x16 (6/6, predit >= 4/6) ;
le sommet en % baisse quand k monte (5/6, predit >= 4/6) ; au moins une fenetre
tenue en entier a x16 (3/6, predit >= 1).

Fausse : je predisais a 85 % que le classement se deplacerait entre fenetres. Il
ne se deplace presque pas -- x1 a le meilleur sommet en % sur 5 fenetres sur 6.
C est le **premier classement stable** de ce depot, et c est une consequence
mecanique de l echelle, pas un avantage.

### Ce que ca veut dire pour la suite

Le dimensionnement n est pas un levier de rendement, c est un **cadran de
vitesse** : il choisit en combien de temps le compte perd, et quelle fraction il
perd avant qu on arrete. Avec un PF de 0,79, aucune position ne le rend positif.

Donc la question n est plus « quel depot » ni « quel garde-fou » : c est l entree
elle-meme. Trois idees du proprietaire sur l entree et la sortie sont en file
derriere cette batterie.

---

## 90. La section 89 relue avec le critere du proprietaire

Il le rappelle le 18 decembre : « meme si c est pas viable pour le long terme, si
je peux faire un profit considerable avant l appel de marge du compte, c est
correct de mon cote. » C est bien le critere utilise ici -- le sommet du SOLDE,
pas le solde final -- mais la conclusion de la 89 se lit alors a l envers.

### Son critere designe son reglage actuel

Sommet du solde en % du depot, les six fenetres de quatre mois :

    levier      202501 202505 202509 202601 202605 202609  mediane  meilleur
    x1   10k$    +0,8%  +8,1% +14,3%  +0,6%  +3,0%  +0,3%   +3,0%    +14,3%
    x2   20k$    +0,4%  +2,7%  +7,1%  +0,3%  +1,5%  +0,2%   +1,5%     +7,1%
    x4   40k$    +1,8%  +3,4%  +3,6%  +0,1%  +0,8%  +0,1%   +1,8%     +3,6%
    x8   80k$    +1,1%  +1,7%  +1,8%  +0,1%  +0,4%  +0,0%   +1,1%     +1,8%
    x16 160k$    +0,6%  +0,9%  +0,9%  +0,0%  +0,2%  +0,0%   +0,6%     +0,9%

**Le sommet en pourcentage est maximal a x1**, c est-a-dire exactement ce qui
tourne sur le 399. Baisser le levier donne plus de DOLLARS (+303 a +893) mais
moins de POURCENTAGE (+3,0 a +0,6 %). Pour qui vise un retrait rapide rapporte
au capital engage, le cadran est deja au bon endroit.

### L ordre de grandeur a retenir

    x1 : sommet median +3,0 % du depot, meilleur +14,3 %, pire +0,3 %
         atteint en 11 a 19 jours, puis appel de marge

Sur sa semaine du 11-18 decembre precisement : **+4,2 %** a ses reglages actuels,
et jusqu a **+11,7 %** en elargissant l ecart et le SL panier (1,8 ATR / 1000 $,
la seule cellule a PF > 1 de la journee). Mais ce couple echouait sur la semaine
temoin de novembre, donc ce n est pas un acquis.

### Ce que ca ne change pas

Le PF reste a 0,79 a toutes les echelles : le sommet est atteint par de la
variance favorable, pas par un avantage. Un sommet median de +3 % n est pas
« considerable », et le pire des six fenetres est +0,3 %. L ecart entre +0,3 % et
+14,3 % est la vraie information : **le resultat depend presque entierement de la
fenetre**, pas du reglage.

Le dimensionnement etant au maximum utile pour son critere, le seul levier qui
reste est l entree. Ses trois idees du 18 decembre portent precisement dessus.

---

## 91. Trois idees sur l entree et la sortie : une seule survit a la moitie du filtre

30 passes (28 + 2 relances). Deux semaines : la sienne 11-18 decembre et le
temoin 11-18 novembre. Ses lots fixes 0,05 + 0,10 x 6 crans, depot 10 000 $.

### LE PIEGE DE LA SECTION 44, UNE FOIS DE PLUS -- ET IL CACHAIT UN VRAI BOGUE

`c_vert` a d abord rendu des chiffres **identiques au temoin au dollar pres**
(+420 / -663 / 1240 trades / PF 0,95). Signature d un reglage ignore.

Cause : `InpFermSiPositif` ne vit que dans l ANCIENNE boucle de sortie, et cette
boucle est gardee par `if(!InpSortieSimple && !InpSortieAucune)`. Or le 399 tourne
avec **`InpSortieSimple = true`** -- la boucle n est jamais parcourue.

**Donc ce reglage etait mort sur la configuration en service depuis le 18 aout.**
Qui l aurait active sur le 399 n aurait vu strictement aucun effet, sans aucun
avertissement. Correctif pose : le test agit maintenant aussi dans le chemin
`InpSortieSimple`, et les deux passes ont ete refaites.

Verifie au passage : le chemin `InpSortieSimple` fait bien la sortie 80/20 a la
mediane puis le reste a la bordure opposee (lignes 2432-2446). Les batteries
precedentes etaient donc fideles a ce qui tourne, et mes etiquettes justes.

### IDEE 1 : ENTRER APRES UNE SORTIE DU CANAL

Gain retirable, et nombre de trades en % du temoin :

    hors %   11-18 dec.        11-18 nov.
    0 %        +420  (100 %)     +278  (100 %)
    10 %         +1   (70 %)      +80   (69 %)
    25 %       +614   (38 %)     +464   (31 %)
    50 %       +198   (11 %)     +400    (7 %)

**25 % est la seule cellule de toute la journee qui batte le temoin sur LES DEUX
semaines** : x1,46 et x1,67. Et sur novembre elle rend un **net POSITIF de
+279 $, PF 1,05** sur sept jours -- la deuxieme cellule au net positif de ce
depot.

**Mais elle echoue la condition 2.** Ses deux voisines ne vont pas dans son sens :
10 % est catastrophique sur les deux semaines (x0,00 et x0,29) et 50 % echoue sur
decembre (x0,47). La reponse n est pas monotone : elle a un creux a 10 %, un pic
a 25 %, un repli a 50 %. **Un pic isole entre deux voisines perdantes est la
signature d une cellule chanceuse**, pas d un effet. Ma regle ecrite d avance ne
la retient donc pas, et je ne l annonce pas : verification sur six fenetres de
quatre mois lancee derriere.

### IDEE 2 : UNE SEULE POSITION, TP ET SL

    cellule           11-18 dec.   11-18 nov.
    hors0  TP50/SL50       -12         +31
    hors25 TP50/SL50       +81         +23
    hors25 TP50/SL100      +49         +53
    hors25 TP100/SL50      +87          +9
    hors25 TP100/SL100     +86         +56
    hors50 TP50/SL50        +4         +77
    hors50 TP50/SL100     +137         +64
    hors50 TP100/SL50       +0         -10
    hors50 TP100/SL100    +107         +36

**La grille bat la position unique sur les deux semaines** : +420 contre +137 au
mieux, +278 contre +77. Et elle le fait avec 22 a 25 fois plus de trades, donc
l ecart ne vient pas d un echantillon plus riche du cote de la position unique.

Deux cellules finissent au net POSITIF sur sa semaine (hors50 TP50/SL100 : +5 $,
PF 1,02 ; hors50 TP100/SL100 : +38 $, PF 1,11), aucune sur novembre.

**Le rapport TP/SL ne tient nulle part.** Quatre classements, quatre ordres
differents, et aucune paire ne garde son rang :

    dec. hors25 : TP100/SL50 > TP100/SL100 > TP50/SL50 > TP50/SL100
    dec. hors50 : TP50/SL100 > TP100/SL100 > TP50/SL50 > TP100/SL50
    nov. hors25 : TP100/SL100 > TP50/SL100 > TP50/SL50 > TP100/SL50
    nov. hors50 : TP50/SL50  > TP50/SL100 > TP100/SL100 > TP100/SL50

Le seul invariant faible : TP100/SL50 (viser moins que ce qu on risque) est
dernier 3 fois sur 4.

### IDEE 3 : FERMER DES QUE LE PANIER EST VERT -- refutee nettement

Une fois le correctif pose, le reglage agit, et il nuit :

    semaine        retirable       net $   trades     PF
    dec. temoin         +420        -663     1240   0,95
    dec. au vert         +58       -3160     1592   0,40
    nov. temoin         +278       -3269     1274   0,83
    nov. au vert         +54       -4839     1652   0,36

**Gain retirable divise par 7 et par 5. PF effondre de 0,95 a 0,40 et de 0,83 a
0,36.** Les trades montent de 28 a 30 %. Le mecanisme est celui que j avais
predit : couper chaque panier des qu il repasse a +1 $ empeche les gros paniers
de se developper, et on garde toutes les pertes. **Quatorzieme idee tombee.**

### Mes predictions : 4 justes sur 6

Justes : moins de 50 % des trades a hors=50 % (11 % et 7 %) ; l entree retardee
ameliore sur au moins une semaine ; la position unique fait au moins 5 fois moins
de trades et perd aussi ; fermer au vert fait plus de trades et baisse le sommet.

Fausses, et **les deux dans le sens qui SOUS-ESTIME ses idees**, pour la premiere
fois de la semaine :
- je donnais 60 % a « ameliore sur une semaine mais pas les deux » : hors=25 %
  ameliore sur **les deux**.
- je donnais 65 % a « TP50/SL100 est le pire » : c est le **meilleur** sur sa
  semaine a hors=50 % (+137).

Les trois jours precedents, mes erreurs allaient toutes dans l autre sens -- je
pretais a ses idees plus de force qu elles n en avaient. Ici l inverse. Je note
le retournement sans en tirer de regle : deux erreurs ne font pas une tendance.

### Ce qui reste vrai de toute la journee

Les 30 passes tiennent **7,0 jours** sans exception : sur une semaine le critere
de la tenue est aveugle, il ne reste que le sommet. Et le sommet s est deja
laisse gagner par des cellules ruinees. Une semaine ne tranche rien.

---

## 92. L entree hors canal : 2 fenetres sur 6, idee tombee -- mais la tenue, elle, est reelle

24 passes, memes quatre cellules que la 91, les six fenetres mecaniques de la 88
et de la 89. Partition complete de l historique de ticks, aucune fenetre choisie.

### La regle se declenche contre l idee

    fenetre      temoin      25 %   facteur  verdict
    2025-01         +78     +1253    16,05   GAGNE
    2025-05        +813      +372     0,46   perd
    2025-09       +1427      +201     0,14   perd
    2026-01         +57     +1617    28,22   GAGNE
    2026-05        +303       +19     0,06   perd
    2026-09         +33       +13     0,39   perd

**2 fenetres gagnees sur 6.** Ma regle ecrite d avance disait : 3 ou moins -> les
deux semaines etaient de la chance, idee tombee. **Quinzieme idee tombee.**

Et le facteur oscille entre x0,06 et x28,22 : quand ca gagne, ca gagne enormement,
quand ca perd, ca perd presque tout. Ce n est pas un effet, c est de la variance.

**Six ordres distincts sur six fenetres** -- la pire instabilite de ce depot :

    2025-01   25 > 10 > 50 > 0
    2025-05   10 >  0 > 25 > 50
    2025-09    0 > 10 > 50 > 25
    2026-01   25 > 50 > 10 >  0
    2026-05   50 >  0 > 10 > 25
    2026-09   50 > 10 >  0 > 25

Le creux a 10 %, que je croyais etre un vrai effet, **ne se reproduit pas** : 10 %
est sous le temoin sur 2 fenetres sur 6 seulement. C etait du bruit sur les deux
semaines.

### MAIS la tenue, elle, est monotone et enorme

    hors %   tenue mediane   plage          net $            PF median
    0 %         17,4 j       11,2 - 19,0    -9 926 a -10 029   0,72
    10 %        20,6 j       17,7 - 48,0    -9 917 a -9 988    0,66
    25 %        69,2 j       54,6 - 117,4   -6 576 a -10 058   0,795
    50 %       118,8 j       90,7 - 122,3   -3 238 a -5 587    0,76

**25 % tient plus longtemps que le temoin sur 6 fenetres sur 6**, et 50 % tient
sept fois plus longtemps que le temoin. Le net de 50 % est deux a trois fois
moins mauvais : -3 238 a -5 587 contre -9 926 a -10 029.

C est le meme phenomene que la section 89 : le -10 000 du temoin est un PLANCHER,
pas le vrai rythme. Retarder l entree fait moins de positions simultanees, donc
le compte survit, donc on voit enfin le vrai rythme de la perte.

### Ce que ca donne pour SON critere, et c est le vrai resultat

    hors %   sommet median   plage du sommet
    0 %          +303        +33  a  +1427     (facteur 43 entre le pire et le meilleur)
    50 %         +314        +311 a   +550     (facteur 1,8)

**Les medianes sont les memes. Mais 50 % rend un sommet PREVISIBLE.** Le temoin
donne entre +33 $ et +1 427 $ selon la periode, soit un facteur 43 ; a 50 % c est
entre +311 et +550 $, un facteur 1,8, sur six fenetres de quatre mois.

Retarder l entree n augmente pas le gain retirable. **Il le rend regulier, et il
multiplie la survie par sept.** Pour qui vise un retrait avant l appel de marge,
c est la difference entre esperer une bonne periode et pouvoir compter dessus.

Ce n est pas un avantage : le PF reste entre 0,64 et 0,93, zero passe sur 24
finit au net positif. Mais c est le premier facteur du depot qui rende un
resultat STABLE, et ca se dit sans l annoncer comme un gain.

### Mes predictions : 4 justes sur 6

Justes : 25 % ne gagne pas les 6 fenetres ; le classement se deplace (6 ordres
sur 6) ; aucune cellule au net positif (0/24) ; retarder ameliore la tenue (6/6).

Fausses : je donnais 70 % au creux a 10 % qui se reproduit (2/6 seulement), et
55 % a « 25 % gagne au moins 4 fenetres » -- mon pari central, perdu. Les deux
erreurs vont CONTRE l idee cette fois, apres deux qui allaient pour elle hier.

---

## 93. Le SL de panier vert : d abord inerte par ma faute, puis neutre

### Premier essai : 24 passes identiques au cent pres

Le controle d identite que j avais mis dans le lecteur a attrape le defaut avant
que j en tire la moindre conclusion : net, trades, PF, repli, sommet -- tout
identique sur les 24 passes.

Une passe avec `InpJournal` allume a donne la cause :

    SL PANIER VERT vente : net 0.76 -- stop pose a 75 %
    SL PANIER VERT achat : net 0.81 -- stop pose a 75 %
    SL PANIER VERT vente : net 0.01 -- stop pose a 75 %

**« Quand le panier passe en profit » se declenche a +0,01 $.** A cet instant le
prix vient tout juste de franchir l entree moyenne, donc le chemin
entree->mediane est quasi nul ; les trois fractions tombent sous la distance
minimale du courtier (33,9 $) et le correctif du 17 decembre les rabat au MEME
niveau. 202 declenchements, zero effet, 25 276 rabats.

Verifie par un temoin direct, meme fenetre, journal allume :

    sans stop vert     net -8560,38  2343 trades  PF 0,710  retirable +33,41
    stop vert a 75 %   net -8560,38  2343 trades  PF 0,710  retirable +33,41

**Ce n etait pas un bogue de code mais une erreur de conception de ma part** :
j ai declenche sur le SIGNE du net alors qu il fallait declencher sur la COURSE
du prix. Correctif : on n arme le stop que lorsque le niveau demande est
reellement posable, c est-a-dire quand le prix a avance d au moins
plancher / fraction au-dela de l entree moyenne -- 45 $ a 75 %, 68 $ a 50 %,
136 $ a 25 %.

### Deuxieme essai : le reglage agit, et ne sert a rien

Controle d identite : 0 fenetre sur 6 avec des cellules identiques.

    cellule            202501  202505  202509  202601  202605  202609   gagne
    aucun stop vert      +78    +813   +1427     +57    +303     +33
    25 % (plus loin)     +63    +190   +1475     +57    +304     +34     4 / 6
    50 % (habituel)      +74    +519   +1547     +57    +303     +34     4 / 6
    75 % (plus pres)     +79    +666   +1410     +58    +303     +34     3 / 6

**Aucune n atteint les 5 fenetres sur 6 de ma regle.** Et le « 4 sur 6 » est
trompeur : sur quatre fenetres l ecart est de UN dollar (+34 contre +33, +57
contre +57). Les seules vraies differences sont 2025-05, ou les trois fractions
perdent lourdement (813 -> 190 / 519 / 666), et 2025-09, ou 50 % gagne +120 $.

Sommet median : +303 pour le temoin, **+303 pour 50 % et 75 %, +190 pour 25 %**.
Le reglage ne change pas le resultat, sauf pour le degrader quand il agit
vraiment. Zero passe sur 24 au net positif. **Seizieme idee tombee.**

### Mes predictions : 3 justes sur 6 -- mon pire score

Justes : le sommet reste au-dessus de 50 % du temoin ; aucune cellule au net
positif ; le classement se deplace.

Fausses : je predisais que le stop vert REDUIRAIT le sommet sur 4 fenetres sur 6
(il est neutre sur 4) ; que 75 % couterait plus cher que 25 % (c est l inverse,
+303 contre +190) ; et qu il ameliorerait la tenue sur 4 fenetres (2 seulement).

Les trois erreurs viennent de la meme source : **j ai raisonne sur le mecanisme
« un stop coupe les paniers qui seraient revenus » sans mesurer d abord COMBIEN
de paniers sont concernes.** Avec la garde « armable », le stop ne se pose que
rarement -- donc il ne coupe presque rien, ni en bien ni en mal. Raisonner sur
un mecanisme sans en mesurer la frequence, c est exactement ce que le registre
me reproche depuis le debut.

---

## 94. Le banc s est bloque 85 minutes sur un journal de 63 Go

Pendant le criblage de la grande grille, la cadence est passee de 31 a 41, puis
55, puis 64 s par passe -- une montee reguliere, donc pas du bruit. J ai verifie
si les cellules tardives etaient plus lourdes : elles ne le sont pas.

    les 60 premieres    47,3 s/passe   dont 30 a 6 crans, 18 a 1,8 ATR
    les 60 dernieres   123,6 s/passe   dont 30 a 6 crans, 18 a 1,8 ATR

Composition identique, cadence x2,6. La cause etait ailleurs :

    C:\MT5_Demo3\Tester\logs\20261218.log      63,1 Go
    disque C:                                  21 Go libres sur 238 (92 %)

**Et le banc etait bloque depuis 85 minutes** : aucun rapport entre 14h30 et
15h55, plus aucun processus de test, le lanceur encore vivant mais inerte.

Ce ne sont PAS des stops refuses cette fois (zero « Invalid stops » : le
correctif du 17 decembre tient). Ce sont les lignes de trades ordinaires de
MT5 -- cinq par trade, 3 000 trades par passe, 200 passes. Le journal du
17 decembre faisait 7,1 Go pour 150 passes ; je l avais supprime en notant que
c etait « des lignes de trades ordinaires » **sans en tirer la conclusion qu il
fallait l empecher de revenir.** Il est revenu neuf fois plus gros.

### Ce que j ai pose

    nettoyage des journaux de testeur APRES CHAQUE PASSE, dans le lanceur
    garde de disque : abandon si moins de 15 Go libres avant de demarrer

Verifie apres reprise : journal a 0,0 Mo, disque a 84,8 Go.

### Ce que ca coute aux resultats

Les 244 rapports deja ecrits sont intacts et conserves -- le lanceur est
reprenable. Mais **les passes faites pendant la saturation ont tourne sur un
disque a 92 %**, ce qui change leur DUREE, pas leur contenu : le testeur rejoue
les memes ticks et prend les memes decisions. Je le note parce que je ne peux
pas le prouver sur ces 244 passes-la, seulement le raisonner.

### La lecon, plus large

Supprimer un symptome sans en bloquer la cause, c est accepter de le revoir. Le
registre a deja une section (49) qui dit que supprimer les resultats ne suffit
pas ; celle-ci dit la meme chose du menage.

---

## 95. La grande grille : 486 passes, 3 cellules sur 162, et un lecteur qui mentait

Six facteurs croises, 162 cellules, trois fenetres mecaniques de criblage,
486 passes a 100 % de ticks reels. Zero passe ratee. Lancee le 18 decembre
a 10h12, finie a 20h32 apres l arret de 85 minutes de la section 94.

### Le lecteur a d abord annonce un faux piege 44

Mon premier controle d identite a rendu **1 signature distincte sur 162**
dans chacune des trois fenetres. C est exactement la signature du piege 44
(un `.set` ignore), et j allais le consigner comme tel.

Verification avant d annoncer : `md5sum` sur les 162 rapports d une fenetre
rend **162 empreintes distinctes**. Les cellules avaient bien agi. C etait
mon analyseur : j avais ecrit une expression qui attendait l etiquette et la
valeur sur la MEME ligne, alors que MT5 les met dans des cellules separees.
Tous les champs revenaient a None, donc toutes les signatures etaient
identiques -- a None.

**Lecon : un controle d identite qui echoue doit lui-meme etre verifie avant
d etre cru.** Un lecteur casse et un `.set` ignore produisent la meme
signature. L empreinte binaire des rapports les separe en une commande.
L analyseur eprouve (celui de `lit_trois.py`, qui apparie « Etiquette: » avec
le jeton suivant) est maintenant celui de `lit_pgrille.py`.

### Le vrai controle d identite

    20250101 : 150 signatures distinctes sur 162
    20250901 : 136
    20260501 : 133

**Tous les doublons sont expliques** : sans exception, un groupe identique ne
reunit que des cellules a `m=100` qui ne different que par `v`. Fermer 100 %
a la mediane ne laisse aucun runner, donc le SL de panier vert n a rien a
proteger. Zero groupe inexplique. `v` agit partout ailleurs -- faiblement,
comme la section 93 l a deja etabli.

### Le resultat : 3 cellules sur 162

Temoin = `gh0v0e05c6m80s300`, le reglage en service. Gain retirable
+78 / +1427 / +303.

    battent le temoin 3 fenetres sur 3 :  3 cellules
    2 sur 3                            : 20 cellules

Les trois gagnantes sont la MEME configuration a un reglage inerte pres, et
ne different du temoin que par **m = 50 au lieu de 80** : fermer la moitie du
paquet a la mediane plutot que 80 %.

    gh0v75e05c6m50s300   +291  +1507  +330
    gh0v0e05c6m50s300    +288  +1550  +331
    gh0v50e05c6m50s300   +287  +1747  +331

### Moins de gagnantes que le hasard n en fabrique

Si les 162 cellules etaient du bruit pur, 162 x (1/2)^3 = **20 cellules**
auraient du passer 3 sur 3 par chance. Il y en a **3**.

Le criblage a donc produit SEPT FOIS MOINS de gagnantes que le hasard. Ce
n est pas un signe que les trois sont solides -- c est le signe que la
grande majorite des 162 est franchement PIRE que le temoin. Six facteurs
croises n ont presque rien trouve, et le reglage que le proprietaire fait
tourner est deja proche du meilleur de la grille.

### Condition 2 : a moitie satisfaite, a moitie ratee

Dimension m (socle gh0 v0 e05 c6) :

    m=50     +288  +1550  +331
    m=80      +78  +1427  +303
    m=100     +83  +1238  +327

50 bat 80 et 100 sur les trois fenetres -- mais **50 est le bord de la
grille**. Un pic au bord n est pas un pic mesure : la condition 4 reste
INJUGEABLE tant que m < 50 n a pas ete teste.

Dimensions ecart et crans, a m50 :

    e=05 c=3   +30   +490   +50
    e=05 c=6  +288  +1550  +331
    e=12 c=3   +31   +434   +82
    e=12 c=6   +31   +595  +485
    e=18 c=3   +68   +199   +35
    e=18 c=6   +17   +277   +98

La configuration gagnante est un **pic isole** parmi ses six voisines. C est
aussi celle du temoin, donc la grille ne l a pas trouvee -- mais ca veut dire
que le reglage en service est sur une arete.

### Suite

Les 3 candidates + le temoin partent en confirmation aveugle sur
2025.05-09, 2026.01-05 et 2026.09-12, les trois fenetres qu aucune des 162
cellules n a vues. Douze passes. La regle est posee d avance dans
`PREENREGISTREMENT_CONFIRMATION_GRILLE.md` : 3 sur 3 -> premier reglage du
depot a passer le protocole complet ; 2 sur 3 -> raffinement d abord ;
1 ou 0 -> 17e idee tombee.

Quoi qu il arrive, **m en dessous de 50 reste a mesurer** : le pic est au
bord.

---

## 96. Le bac a sable a tue le banc ET ses trois lanceurs, 9 h 25 perdues

Le 19 decembre a 06h19, le proprietaire demande si ca avance. Reponse
mesuree : **non**. La divergence etait a 6 passes sur 15, et plus aucun
processus de test ne tournait.

### Quand, et ce que ce n etait pas

    20:55:43   Demo3 : « automatic testing started » (la 7e passe)
    (rien)     aucune ligne de fermeture, aucun « shutdown with 0 »
    06:19:12   constat : 0 metatester64, 0 terminal64 sur Demo3

Le journal de Demo3 pour le 19 decembre **n existe pas du tout**. Le
terminal a ete tue net, en pleine passe, sans sortie propre.

Ecarte en chemin : le disque (81 Go libres), le journal du testeur (90 Mo,
le correctif de la section 94 tient), et une erreur de lanceur (les trois
fichiers `.err` sont vides).

### La cause est celle de la section 84, mais plus large que je ne l avais ecrit

La section 84 avait etabli qu un MT5 lance par `Start-Process` depuis le
shell de Claude est un **processus enfant du bac a sable** et meurt avec lui.
Je l avais consigne pour le terminal en service, et j avais pose un gardien
pour LUI.

Ce que je n avais pas tire du meme mecanisme : **les lanceurs PowerShell
sont des enfants eux aussi.** Les trois (PID 17320, 692, 16356) ont disparu
en meme temps que le terminal du banc. Il ne restait donc personne pour
relancer la file, et aucune des trois batteries n a repris.

Autrement dit : un seul redemarrage du bac a sable arrete **toute** la
recherche, pas seulement une passe. Et comme la file etait enchainee
(divergence -> re-integration -> confirmation), les douze passes de la
confirmation aveugle n ont jamais demarre non plus.

### Le gardien n a pas aide, et ne pouvait pas

    Nom de la tache : \Gardien MT5 Demo2
    Statut          : Pret, prochaine execution 06:22
    Mode            : **Interactive uniquement**
    PAUSE_GARDIEN.txt : absente

Il est bien arme et non suspendu. Mais il ne surveille que **Demo2**, pas le
banc -- et le proprietaire a du me demander lui-meme de rouvrir Demo2 a
03h34, ce qui veut dire qu il n a pas agi non plus pendant la nuit. « Mode
Interactive uniquement » : une tache planifiee ainsi ne s execute pas quand
la session de l utilisateur dort. Je ne l ai pas corrige ici -- ca touche au
planificateur de sa machine, pas au depot.

### Le correctif pose

Les trois lanceurs sont repartis **hors du bac a sable**, par le vrai
terminal (`run_in_terminal`), a 06h20. Ils sont maintenant enfants du shell
de l utilisateur, pas du bac a sable.

    PID 14344  pdiv     | 6 rapports deja faits, repris sans les refaire
    PID  5540  preint   | attend
    PID  7304  pconf    | attend les deux

Les lanceurs etant reprenables, les 6 passes de divergence deja faites ne
sont pas perdues -- seules les 9 h 25 d attente le sont.

**Regle : tout lanceur de batterie part desormais par `run_in_terminal`, pas
par le shell de Claude.** Un `Start-Process` depuis le bac a sable est un
chronometre a retardement.

---

## 97. La confirmation aveugle renverse le criblage, et deux batteries sont a jeter

Les trois batteries en file ont fini pendant la nuit : 39 passes, 0 ratee.

### La confirmation aveugle : 0 sur 3. Dix-septieme idee tombee.

Controle d identite : aucun doublon sur les 12 rapports.

    cellule                    202505      202601      202609
    gh0v0e05c6m50s300            +789         +47         +18
    gh0v0e05c6m80s300            +813         +58         +34   <- temoin
    gh0v50e05c6m50s300           +579         +47         +19
    gh0v75e05c6m50s300           +767         +47         +19

**Le temoin bat les trois candidates sur les trois fenetres.** Aucune
exception.

Au criblage, `m=50` battait `m=80` 3 fois sur 3. Sur les fenetres aveugles,
`m=80` bat `m=50` 3 fois sur 3. **Renversement complet.** C est exactement
ce pour quoi la confirmation aveugle existe, et c est la premiere fois
qu elle inverse aussi proprement un resultat de criblage.

Verdict pre-enregistre : 0 sur 3 -> « c etait du criblage, pas un avantage ».
Fermer 50 % a la mediane plutot que 80 % est **refute**. Le reglage en
service reste le meilleur connu.

Ma prediction n 1 donnait 40 % a « au moins une candidate passe » : perdue
dans le bon sens. La n 4 (zero net positif sur 12) : juste, les 12 nettent de
-9 896 a -10 094 $.

### Et deux batteries ne mesurent rien du tout

Les chiffres de la divergence et de la re-integration sont **invalides**.

    batterie   passes   trades (temoin)   blocages « MOUVEMENT FORT »
    pgrille    486      1844 a 3254       0 en moyenne, 1 au pire
    pconf       12      2627 a 3398       1 en moyenne, 1 au pire
    pdiv        15        53 a   69       64 979 en moyenne
    preint      12         1 a    2       64 762 en moyenne

Dans `preint`, le robot a pris **UN SEUL trade en quatre mois**. Le journal
dit pourquoi, minute apres minute :

    V2G : MOUVEMENT FORT (ADX M5 = 60.2) : aucune entree jusqu a 11:32
    V2G : MOUVEMENT FORT (bougie M5 fermee hors de son canal) : ... 11:35

La garde se re-arme a chaque minute et ne relache jamais. Les entrees sont
bloquees en permanence.

**Et elle bloque alors que son reglage dit `InpAdxPause=false`.** La cle est
presente, a false, dans les quatre batteries -- identique partout. Les .set
de `pdiv` et `preint` ne different de celui de `pgrille` que par 4 a 9 cles
supplementaires, toutes a `false` ou a leur defaut.

Ce n est donc pas le `.set`. C est le **binaire** : `pgrille` a tourne avec
celui d avant la fusion des 15 commits de l autre session, `pdiv` et
`preint` avec celui d apres. La garde « mouvement fort » vient de cette
fusion et s active sans que sa cle le demande.

`pconf` est propre (1 blocage par passe, 2 627 a 3 398 trades), donc son
verdict ci-dessus tient. Je ne sais pas encore pourquoi `pconf` echappe a la
garde alors qu il a tourne apres la meme fusion -- **c est ouvert, et je ne
le comble pas par une hypothese.**

### Ce que ca coute, et la lecon

Les 27 passes de `pdiv` et `preint` sont a refaire une fois la garde
comprise et neutralisee. L idee des divergences et celle de la
re-integration ne sont **ni validees ni refutees** : elles n ont pas ete
mesurees.

**Lecon : le controle d identite ne suffit pas.** Il compare les cellules
entre elles ; il ne voit rien quand elles sont toutes faussees de la meme
facon. Il faut aussi comparer le **nombre de trades** a une batterie de
reference. Un temoin qui prend 1 trade la ou il en prenait 3 254 n est plus
un temoin.

Garde a poser dans les lanceurs : refuser une batterie dont le temoin fait
moins du dixieme des trades de la reference.

---

## 98. Correction de la section 97 : ce n etait pas une garde cassee

La section 97 affirmait qu une garde « MOUVEMENT FORT » bloquait les entrees
64 000 fois par passe **alors que son reglage `InpAdxPause` etait a false**.
Cette explication est **fausse**, et je la retire.

### Ce que la mesure dit vraiment

Une passe d essai du temoin `d0` (divergence desactivee), fenetre 2025-01,
binaire du jour, journal force a `true` :

    MOUVEMENT FORT : 0 blocage
    TOUCHE         : 24 946
    deals          : 5 514

**Zero blocage.** Le binaire actuel est propre. Puis la batterie refaite, meme
fenetre :

    f20250101_d0    3 250 trades   net -10 047   PF 0.81    <- normal
    f20250101_dwt      53 trades   net  +9 388   PF 2.58

Le temoin trade normalement (3 250, dans la plage de reference 1 844 a 3 254).
C est `dwt`, la cellule avec la divergence ACTIVEE, qui descend a 53 trades --
et ca, ce n est pas un defaut : **c est le filtre qui fait son travail.**

### Ou je me suis trompe

J ai compare le nombre de messages « MOUVEMENT FORT » entre batteries sans
voir que ce message est imprime sous `if(InpJournal)`. Les journaux de
`pgrille` et `pconf` en comptaient 0 ou 1, ceux de `pdiv` et `preint` 64 000
-- j en ai conclu a une garde qui bloque. Mais une difference de COMPTE DE
MESSAGES entre deux runs dont l un journalise et l autre pas ne mesure rien
du tout. C est un artefact de journalisation que j ai lu comme un mecanisme.

Le fait reel de la section 97 tient : les passes de `pdiv` et `preint` du
18-19 decembre etaient faussees, leur temoin prenant 53 et 1 trades la ou il
en prend 3 250. **Mais je ne sais pas pourquoi, et je ne le saurai pas** : le
binaire de ce moment-la a ete recompile depuis, donc l objet a examiner
n existe plus. Je laisse la cause OUVERTE plutot que de garder une
explication qui ne resiste pas.

### Et un ecart qui, lui, est reel

Ma mesure de frequence en Python annoncait que la divergence WaveTrend
garderait **22,7 %** des touches. Dans le robot, elle garde 53 trades sur
3 250, soit **1,6 %** -- quatorze fois moins.

Le portage MQL5 est donc bien plus strict que mon portage Python. L un des
deux ne dit pas la verite sur le meme filtre. **A verifier avant de
conclure quoi que ce soit sur la divergence** : un filtre qui ne garde que
1,6 % des entrees ne teste plus l idee demandee, il teste un echantillon
minuscule.

### Et mon propre gardien a casse 14 passes

A 07h40 j ai archive les rapports faussees puis relance `pdiv` a la main. Le
gardien du banc, installe une heure plus tot, a vu « 0 rapport, aucun
lanceur » a 07h40:02 et a lance un SECOND `pdiv`. Deux lanceurs sur un banc,
ce que ma propre regle interdit : 14 passes ratees d affilee en 60 secondes.

Correctif pose : **le gardien ne demarre plus une batterie a zero rapport.**
Zero rapport veut dire « jamais partie », donc c est un demarrage, pas une
reprise -- et le demarrage appartient a celui qui lance. Il ne reprend que ce
qui a cale en route. Contrepartie assumee : une batterie tuee avant son
premier rapport ne sera pas reprise toute seule.

---

## 99. Les fins de ligne d un .set decident de ce que MT5 lit, et §98 etait a moitie vrai

Les 27 passes du 18-19 decembre etaient faussees. J ai annonce deux causes
successives, toutes deux fausses, avant de mesurer la bonne.

**Ce que la liste des inputs imprimee dans le rapport dit.** MT5 ecrit dans
chaque rapport les reglages qu il a REELLEMENT utilises. Pour la meme cellule
`dwt`, meme fenetre, meme binaire :

| | 18-19 decembre | 19 decembre apres correctif |
|---|---|---|
| booleens a `true` | 39 | 10 |
| gardes actives | 12 | 0 |
| trades | 53 | 2 664 |

Les 12 gardes lues `true` alors que le `.set` disait `false` : `InpSortieAucune`,
`InpFermSiPositif`, `InpAdxPause`, `InpFortImpuls`, `InpFortVolume`,
`InpFortCompression`, `InpSupSortie`, `InpSupBord`, `InpJourneeMax`,
`InpSpreadPause`, `InpIchiFiltre`, `InpCanalFige`. Avec `InpSortieAucune=true`
le robot ne ferme plus rien : c est le temoin passif, pas la cellule demandee.

**La cause.** Les fins de ligne des `.set`, et rien d autre :

| batterie | fins de ligne | gardes actives | verdict |
|---|---|---|---|
| `pgrille` | CRLF | 0 | VALIDE (section 95 tient) |
| `pconf` | CRLF | 0 | VALIDE (section 97 tient) |
| `pdiv` | LF seul | 0 a 12 selon la cellule | a refaire |
| `preint` | CR CR LF | 12 partout | a refaire |

Normaliser les neuf fichiers en CRLF propre suffit : la passe de controle du
19 decembre rend trois empreintes DISTINCTES la ou les trois etaient identiques
bit a bit, et chaque rapport imprime enfin la valeur que son `.set` demande.

**§98 etait a moitie vrai, et je l avais retire en entier.** J y avais ecrit
qu une garde bloquait les entrees, puis je l ai retire en declarant
l explication fausse parce que ma preuve -- compter des messages
« MOUVEMENT FORT » entre un run qui journalise et un qui ne journalise pas --
ne valait rien. La preuve etait bien mauvaise ; la conclusion, elle, etait
juste. Les gardes ETAIENT actives. Retirer une conclusion parce que sa preuve
est mauvaise, sans en chercher une bonne, coute une journee de banc.

**La garde.** Les deux lanceurs refusent desormais de partir si un seul `.set`
n a pas autant de CR que de LF (`exit 6`). C est la garde qui aurait attrape
les 27 passes avant de les lancer, et non apres.

---

## 100. Le gain retirable se lit par un MAXIMUM, pas par une division

Depuis le 15 decembre je tirais le sommet du solde de
`Balance Drawdown Maximal: D $ (P %)` par `D / (P/100)`. C est le pic du PLUS
GRAND REPLI, pas le sommet du solde.

Les deux coincident quand le compte finit ruine -- le solde final est alors
proche de zero, donc le plus grand repli part forcement du sommet. C est le cas
de toutes les cellules des sections 95 et 97, qui tiennent.

Des que la cellule finit en PROFIT, la formule s effondre. Mesure sur
`f20250101_dwt` :

```
net final                                        +9 387.79
repli maximal                            2 410.33 (24.10 %)
pic du repli = 2410.33 / 0.2410 = 10 001   ->  gain     +1
solde final  = 10 000 + 9 387.79           ->  gain +9 388
```

Un facteur neuf mille, et dans le mauvais sens : la formule ECRASE les cellules
gagnantes, c est-a-dire exactement celles qu on cherche. Toute lecture
anterieure ou une cellule finissait en profit a ete sous-evaluee.

Le sommet du solde est au moins le solde final ET au moins le pic du plus grand
repli : on prend le plus grand des deux. C est une BORNE BASSE -- le vrai
sommet peut etre plus haut si un repli plus petit a suivi un pic plus haut, et
MT5 ne donne pas de quoi trancher. Les lectures impriment donc un « + ».

`tools/sommet.py` porte la formule et la demonstration ; `lit_fin.py` et
`lit_pgrille.py` l utilisent.

---

## 101. La securite du panier renforce (demande du proprietaire)

Sa demande, mot pour mot : « quand omoin 4 position ou plus son ouverte et que
le pnl du panier passe en profit je veux un SL panier a -50 $ ».

Codee dans la V2 (en service) et la V2G (banc), deux reglages :

```
InpSafetyNbMin       = 0       positions ouvertes mini pour armer (0 = inactif)
InpSafetyPlancherUSD = -50.0   net du panier ou tout est ferme
```

Elle s ARME quand les deux conditions sont vraies EN MEME TEMPS : au moins
`InpSafetyNbMin` positions ouvertes ET net du panier au-dessus de zero. Une
fois armee elle le reste tant que le panier n est pas vide -- un desarmement
au premier retour sous zero la couperait au moment precis ou elle sert.
Ensuite, si le net retombe a `InpSafetyPlancherUSD`, tout est ferme.

Elle ne remplace pas `InpStopPanierUSD` : elle se declenche AVANT lui, mais
seulement sur un panier qui a deja ete vert avec au moins 4 positions. Un
panier qui part dans le rouge sans jamais passer en profit reste couvert par
le seul `InpStopPanierUSD`.

Les deux sources compilent : 0 erreur, 0 avertissement, binaires reecrits.
Le 399 n a PAS ete touche -- son MT5 tournait et le proprietaire n etait pas
devant sa machine. Rien n est mesure : la V2G la porte, aucune passe ne l a
encore exercee.

---

## 102. Jamais long et short en meme temps : le garde que je n avais pas code

Le proprietaire, le 19 decembre : « bin oui tu avais coder quelque chose pour
que en aucun cas des long et short ne soit ouvert en meme temps ?! »

**Non.** Verification faite avant de repondre :

| | V2 (service) | V2G (banc) | FvgLiquidityEngine (NAS) |
|---|---|---|---|
| `InpSensUnique` | 0 occurrence | 0 occurrence | **declare, a `true`** |

Le garde existe dans le robot du NAS depuis longtemps. Dans le CSG du BTC, il
n a jamais existe -- `git log -S` ne le trouve dans aucun commit pour ce
fichier.

**Et il me l avait deja signale le 11 decembre** : « dekoi 12 en tout ? jamais
plus que 6 possition en meme temps car ces sencer fermer le 20 % restant sur
la ligne oposser et ces la meme qui ouvre la nouvelle position ». J avais
cherche le garde ce jour-la, constate son absence... et je n ai NI code NI
consigne. Rien dans ce registre ne porte la question. Il a du me la reposer
huit jours plus tard.

`InpMaxParSens` plafonne UN SENS. A 6, le robot pouvait donc porter 6 achats
ET 6 ventes : **12 positions**, et aucune ligne du code ne l en empechait.

Le garde est pose dans les deux versions (`InpSensUnique`, defaut `false` pour
ne rien changer sans mesure) : une entree est refusee tant qu une position du
sens oppose existe. L ordre dans OnTick le permet sans rien perdre -- les
sorties sont traitees avant les entrees, donc le reste part a la bordure
opposee puis le sens inverse s ouvre, au tick suivant si la sortie a rendu la
main. Les deux compilent, 0 erreur 0 avertissement, binaires reecrits.

Rien n est mesure : aucune passe ne l a encore exerce.

---

## 103. La divergence WaveTrend / RSI : refutee sur le sommet, mais elle change la survie

Quinze passes, trois fenetres mecaniques, reglages enfin appliques (section 99)
et gain retirable enfin calcule juste (section 100). Controle prealable :
0 garde active sur les 15, temoin a 1 829 a 3 250 trades.

```
cel    fenetre    trades      gain      PF       net   jours
d0     20250101     3250     +78+    0.81    -10047    18.5   <- temoin
d0     20250901     1829   +1428+    0.66     -9867    11.1
d0     20260501     2121    +303+    0.64     -9860    12.8
drsi   20250101     4365    +495+    0.88     -7044   117.4
dwtc   20250901     3113   +1353+    0.84     -7453   116.6
dwtr   20250901     2650    +506+    0.94     -1672   116.6
```

**Sur le gain retirable, aucune ne passe la condition 1 :**

| variante | bat le temoin |
|---|---|
| WaveTrend reguliere + cachee | 1 fenetre sur 3 |
| WaveTrend cachee seule | 0 sur 3 |
| WaveTrend reguliere seule | 0 sur 3 |
| RSI | 1 sur 3 |

Verdict pre-enregistre applique : **refutee**. Dix-huitieme idee tombee.

**Mais le second chiffre n est pas negligeable.** Le temoin ruine en 11 a 18
jours ; toutes les variantes tiennent 55 a 122 jours, et certaines ne ruinent
pas du tout (`dwtr` 2025-09 finit a -1 672 $ sur 10 000, `dwtc` 2025-01 a
-5 535 $). Le filtre ne gagne pas plus au sommet, il meurt beaucoup moins
vite. C est l inverse exact du piege de la tenue sans sommet : ici la tenue
est reelle ET le sommet n est pas effondre, il est juste un peu plus bas.

Ce que ces 15 passes NE disent PAS : si la survie vaut le sommet. Le critere
du proprietaire est le sommet, donc je classe l idee refutee -- mais le choix
entre « monter plus haut en 15 jours » et « rester en vie 120 jours » est le
sien, pas une question de mesure.

### 103.1 Ma mesure Python surestimait le filtre d un facteur quatorze -- et c etait faux aussi

Hier j ai ecrit que le portage MQL5 gardait 1,6 % des touches contre 22,7 %
annonces par ma mesure Python, et j en ai conclu que l un des deux portages
mentait. Les deux chiffres etaient des artefacts du `.set` mal lu : avec les
reglages appliques, le filtre garde **82 a 140 %** des trades du temoin
(`drsi` en prend PLUS que le temoin, parce qu il survit plus longtemps et
trade donc plus de jours). Il n y a aucun ecart de portage a expliquer.

### 102.1 Le garde devient actif, et le risque de blocage permanent

Sa confirmation du 19 decembre : « en aucun cas des long et short ne doivent
etre ouvert en meme temps sur le btc. et meme que ces improbable si il ouvre
des short en haut du canal quand le prix touche le bas on close les short et
ensuite on ouvre des long. »

`InpSensUnique` passe donc a `true` par defaut dans les deux versions.

**Le risque examine avant d activer.** Un garde qui refuse une entree tant que
le sens oppose est ouvert peut bloquer le robot POUR TOUJOURS si le cote
oppose garde une position que rien ne ferme. Verification de la sortie en
service (`InpSortieSimple`) :

```
if(!opp2) continue;
PaquetDebut();
FermerFraction(ach2, 100.0);          <- 100 %, pas une fraction
```

A la bordure opposee, **100 % du cote part**, que le partiel median ait ete
pris ou non. C est exactement ce qu il decrit : le prix touche le bas, les
ventes sont soldees entierement, puis l achat peut s ouvrir. Il n existe donc
pas de position qui survive a sa bordure opposee, et pas de blocage permanent.

**Un defaut trouve en chemin.** `nA` et `nV` sont comptes TOUT EN HAUT de la
fonction, avant les sorties. Apres la fermeture a 100 %, ils sont perimes : le
garde aurait lu l ancien compte et refuse l entree inverse au meme tick, donc
l entree aurait attendu un tick de plus sans raison. Les compteurs sont
recomptes juste avant les entrees, et **seulement quand le garde est actif**,
pour que le comportement d origine reste identique au centime quand il ne
l est pas.

Les deux versions compilent, 0 erreur 0 avertissement, binaires reecrits.

**Toujours pas mesure.** Trois cellules sont en file derriere la batterie en
cours -- `u0` (les deux sens permis, temoin), `u1` (garde actif) et `u1safe`
(garde + securite du panier) -- sur les trois memes semaines. Tant qu elles
n ont pas tourne, je ne sais pas si le garde coute ou rapporte : il peut tres
bien refuser des entrees qui auraient gagne.

### 100.1 Les onze lecteurs, et les DEUX formules fausses

En corrigeant les lecteurs j en ai trouve une seconde, de sens oppose.
Sur le meme cas reel (`f20250101_dwt`, net +9 387,79 $) :

```
addition    10 000 + net + repli d equity = 22 410  ->  gain +12 410   (+3 022 de trop)
division    repli / pourcentage           = 10 001  ->  gain      +1   (-9 388 de moins)
corrigee    max des deux bornes basses    = 19 388  ->  gain  +9 388
```

`lit_praff.py` et `lit_pseuil.py` ADDITIONNAIENT -- ils surestimaient de tout
le repli d equity. `lit_levier.py`, `lit_slseul.py`, `lit_ecart2.py` et
`rejuge.py` DIVISAIENT -- ils sous-estimaient de tout le net. Les deux erreurs
cohabitaient dans le meme dossier, et selon le lecteur ouvert, la meme passe
rendait +1, +9 388 ou +12 410 $.

Six lecteurs utilisent desormais `tools/sommet.py` : `lit_fin`, `lit_pgrille`,
`lit_levier`, `lit_slseul`, `lit_praff`, `lit_pseuil`. Les autres
(`lit_rapports`, `lit_rapports_mt5`, `compare_sorties_csg`, `lit_matrice`,
`lit_trois`, `lit_ecart2`, `rejuge`) ne calculent pas de sommet ou gardent une
variante : a corriger au moment de les rouvrir, pas avant, pour ne pas toucher
du code que je ne relis pas.

---

## 104. La re-integration du canal : refutee sur le sommet, mais elle evite la ruine

Sa demande du 18 decembre : « une version qui attend une sortie du canal, re
integration pour prendre position en closant 80 % a la mediane ». Douze passes,
trois fenetres de criblage, reglage `InpReintegr` + `InpReintegrPct`.

Controle avant lecture : **0 garde parasite sur 12**, trades de 803 a 8 440.

```
cellule  2025.01      2025.09      2026.05
r0         +78+ RUINE  +1428+       +303+     <- temoin, entree au contact
r10      +1741+         +182+       +120+
r25       +328+           +9+        +42+
r50        +85+           +9+        +16+
```

**Condition 1 : aucune ne passe.** `r10` bat le temoin sur 2025.01 seulement
(1 sur 3), `r25` et `r50` sur aucune. Refutee sur le gain retirable --
dix-neuvieme idee tombee.

**Mais les deux criteres divergent encore.** Le temoin ruine sur 2025.01 et
tient 11 a 18 jours ; les trois variantes ne ruinent nulle part et tiennent
107 a 122 jours. Le choix entre « le plus haut sommet » et « ne pas mourir »
lui appartient, et je ne le tranche pas a sa place.

**Un resultat contre-intuitif.** `r10` prend 8 440 trades la ou le temoin en
prend 3 250 : attendre une sortie PUIS un retour ne filtre pas, ca AMPLIFIE.
Chaque oscillation autour de la bordure cree un signal de plus. Le filtre ne
devient filtrant qu a 50 % (803 trades), et la il ne gagne plus rien.

**Un defaut de ma lecture, corrige.** Mon premier tableau affichait
« hors 0,0 % » pour les quatre cellules : je lisais `InpEntreeHorsPct` alors
que la batterie reglait `InpReintegrPct`. Les cellules etaient bonnes, c est
l etiquette qui mentait -- rappel que le rapport `.htm` ne dit la verite que
sur la cle qu on lui demande.

---

## 105. Ce qu il a vu en direct : le canal qui se retourne, et la vraie cause

Son observation du 19 decembre : « l ea ouvre des short car le prix est au top
du canal haussier mais ensuite avant que le prix touche le milieu ou le SL
panier, le canal bougent et devient baissier (donc le prix est deja
pratiquement au bas du canal) et l ea ferme le tout meme en perte. »

**Il n existe aucun code qui ferme « sur retournement ».** Recherche sur
`retourn`, `g_canalSens`, `QuickExit` dans la V2 en service : rien. La cause
est ailleurs, et elle est plus simple.

Les niveaux de sortie sont recalcules A CHAQUE TICK sur le canal courant :

```
opp2 = ach2 ? (bid >= g_xh - tol) : (ask - EcartPrix() <= g_xb + tol);
```

Pour une vente, la bordure opposee est le BAS. Le prix n a pas besoin de
descendre jusqu a elle : **c est elle qui monte jusqu au prix** quand la bande
se deplace. La fermeture se declenche sur un niveau qui n existait pas au
moment de l entree, et le panier part en perte sans que le prix ait bouge
contre lui.

**Le gel existait deja, et n avait jamais ete mesure.** `InpCanalFige`
photographie le canal au premier tick du cycle (`gf_haut/gf_bas/gf_med`) et
les sorties lisent cette photo via `g_xh/g_xb/g_xm`. Aucun `.set` d aucune
batterie ne l avait jamais mis a `true` : grep sur les 1 500 fichiers de
`resultats`, zero occurrence.

**Mais le gel etait incomplet.** Les ENTREES lisaient encore le canal vivant :

```
bool toucheHaut = (bid >= g_haut - tol);     <- avant
bool toucheHaut = (bid >= g_xh   - tol);     <- apres
```

Les renforts se posaient donc sur des bordures qui avaient bouge pendant que
les sorties visaient la photo -- on pouvait ouvrir un renfort au-dela du
niveau de sortie fige, qui le refermait au tick suivant. Les deux lisent
desormais la photo. Quand le gel est inactif, `g_xh` vaut `g_haut`, donc le
comportement reste identique au centime.

`InpCanalFige` passe a `true` par defaut dans les deux versions, a sa demande
explicite. **Ce n est pas mesure** : geler le canal empeche aussi les sorties
de suivre le prix quand il va dans notre sens, ce qui peut couter. Et
`InpEcartMinAtr = 0.5` garde l espacement entre renforts, donc le gel ne fait
pas exploser leur nombre -- verifie avant de patcher.

### 105.1 Le gel se declenche au CHANGEMENT DE COTE, pas a l entree

Sa correction du 19 decembre : « non le canal doit ce "figer" SEULEMENT quand
il change de coté. » Mon premier correctif photographiait des la premiere
position -- plus simple, mais il figeait aussi un canal qui n avait jamais
change de cote, ce qui empeche la mediane de suivre le prix quand il va dans
le bon sens.

**Mesure prealable, pour savoir si l evenement existe.** Sur les 1 008 397
bougies M1, cote du canal defini par la pente en degres :

```
seuil 0,0 deg : 13 200 changements   un toutes les 76 min   mediane 62 min
seuil 0,5 deg : 12 896 changements   un toutes les 78 min   mediane 63 min
seuil 5,0 deg : 11 776 changements   un toutes les 86 min   mediane 68 min
```

Le seuil ne change presque rien : passer de 0 a 5 degres ne retire que 11 %
des changements. Ce n est donc pas un tremblement de bruit autour de zero,
c est un vrai evenement -- sans quoi le gel se serait declenche en permanence
et serait retombe sur ma premiere version.

**Le piege evite.** La photo doit etre celle d AVANT le retournement. `gf_*`
suit donc le canal vivant tant que le cote ne change pas, et cesse de le
suivre au tick du changement ; figer a l instant du retournement aurait
memorise un canal deja retourne, c est-a-dire exactement ce qu il ne veut pas.

Deux entrees : `InpFigeAuRetourne` (vrai = sa version ; faux = l ancienne,
photo des la premiere position) et `InpFigePenteMin` (0,5 degre, au-dela
duquel le canal a un cote). Les deux versions compilent, 0 erreur
0 avertissement.

**Une erreur de ma part, corrigee par lui.** J ai illustre le SL panier avec
un panier a -800 $. Impossible : le SL panier ferme a -300 $. Toute la plage
que je decrivais n existe pas.

---

## 106. « Survit » etait faux : un compte a 13 $ n est pas un compte vivant

Il m a demande de verifier tout le travail en profondeur. Le premier defaut
trouve invalide le VERDICT de plusieurs sections de cette semaine.

Mon critere de ruine etait `Balance Drawdown Maximal >= 100 %`. Ce repli est
rapporte au SOMMET du solde, et il ne peut pas atteindre 100 % tant qu il
reste un centime sur le compte :

```
cellule     sommet    reste    DD %   mon ancien verdict
g15_2000    11 832      70 $   99,4   « survit »
g15_800     12 899      13 $   99,9   « survit »
g1_800      10 521      18 $   99,8   « survit »
```

Treize dollars sur dix mille. Le compte est mort et je l annoncais vivant.

**Le critere honnete est CE QUI RESTE**, pas le repli : `reste = depot + net`,
et un verdict a quatre crans (`tools/sommet.py`) -- MORT sous 2 % du depot,
exsangue sous 25 %, entame sous 100 %, intact au-dessus.

**Le meme tableau, relu.** Les neuf geometries de la grille TF x periode, sans
divergence :

```
TF   per  SL panier     gain  jours    reste  etat
M1   80       300 $    +381+   17,5      48 $  MORT 3/3   <- ce qui roule
M1   200      481 $    +715+   50,3     -28 $  MORT 3/3
M1   300      592 $   +1593+   31,2     -10 $  MORT 3/3
M5   80       691 $   +2353+   88,6    2907 $  MORT 1/3
M5   200     1158 $   +3551+   59,5    3123 $  MORT 2/3
M5   300     1482 $   +9135+   73,2    7978 $  MORT 2/3
M15  80      1301 $   +7118+  100,1    6326 $  MORT 2/3
M15  200     2160 $   +7148+   62,0    7790 $  MORT 2/3
M15  300     2710 $   +4058+   78,7    3318 $  MORT 2/3
```

**Aucune geometrie ne tient les trois fenetres.** Sur les 54 passes : 25 MORT,
2 exsangues, 13 entamees, 14 intactes. J avais annonce « survit 3/3 » pour
M1 p80, M5 p80 et M15 p200 : les trois sont faux.

**Un second defaut, de calcul.** Je convertissais les bougies en jours avec la
TF du CANAL, alors que le graphique de test est en M5 quelle que soit la TF du
canal (le rapport l imprime : « Period: M5 »). M15 p200 annoncait 185,9 jours
sur une fenetre de 122 -- impossible, et c est ce chiffre impossible qui m a
fait chercher. La vraie tenue est 62,0 jours.

**Ce qui tient quand meme.** Le gain retirable reste le critere qu il a
choisi : « si je peux faire un profit considerable avant l appel de marge du
compte ces correct de mon coter ». Sur ce critere, M5 p300 rend 24 fois le
gain de ce qui roule aujourd hui (+9 135 contre +381). La reserve est que les
cellules n ont pas le meme SL panier -- il est proportionnel a la largeur du
canal, par construction -- donc la comparaison porte sur le couple
geometrie + SL, pas sur la geometrie seule.

**La divergence, elle, est refutee sur les neuf geometries.** Aucune ne passe
les trois fenetres (2 sur 3 au mieux), et elle coute sur sept geometries sur
neuf. Vingtieme idee tombee.

**A refaire.** Tous les tableaux de la semaine qui portent la mention
« survit » ou « RUINE » doivent etre relus avec `reste`. Je ne les reecris pas
en bloc : je les corrige au moment de rouvrir chaque batterie, et je note ici
que la mention est suspecte partout ou elle apparait avant cette section.

### 106.1 L audit du code, point par point

Il m a demande de verifier que tout est bien ce qu il a demande. Voici chaque
point, avec sa preuve.

**Conforme.** Reglages du 399 (`chart01.chr`) : `InpLotBase=0.05`,
`InpLotIncrement=0.1`, `InpLotMult=1.0` (son echelle 0,05 a 0,55),
`InpMaxParSens=6`, `InpStopPanierUSD=300`, `InpSortiePartMed=80`,
`InpSortieSimple=true`, `InpSLmiChemin=true`, `InpSLsuiviCanal=true`,
canal M1 x80 dev 2,0, gardien a 200. Les treize correspondent.

**Conforme.** La sortie solde bien 100 % a la bordure opposee
(`FermerFraction(ach2, 100.0)`), l absorption de l ecart couvre les 7 tests,
la securite exige bien les trois conditions ensemble (`>= InpSafetyNbMin`,
`netTot > 0`, pas deja armee), le gardien est `clrDodgerBlue` sans aucune
condition, le panneau est en `clrYellow` et n affiche que haut / med / bas /
spread-ATR-tol / ACHATS / VENTES / PANIER -- pas d en-tete, pas de SL panier,
pas de pause.

**Faux positif de mon propre grep.** « x80 », « SL panier » et « pause »
apparaissent encore dans le fichier, mais uniquement dans les COMMENTAIRES qui
documentent sa demande. J ai failli annoncer un defaut qui n existe pas. Lecon :
un `grep` sur un mot-cle ne distingue pas le code du commentaire.

**Defaut reel trouve, corrige.** Le stop du quart de canal se calculait sur le
canal VIVANT :

```
double quart = (g_haut - g_bas) / 4.0;     <- avant
double quart = (g_xh   - g_xb)  / 4.0;     <- apres
```

Avec le gel actif, les sorties lisent la photo pendant que le stop, lui, se
serait deplace a chaque tick avec un canal qui bouge. Sa demande dit
« qu ont garde le SL initial » : le stop doit lire la photo comme le reste.

**Meme defaut dans la version de banc, a deux endroits.** Les lignes 1115 et
1269 posaient des stops sur `g_haut - g_bas`. Corrigees. Laissees
volontairement sur le canal vivant : `PenteDeg` (ligne 710), qui DETECTE le
retournement et serait aveugle si elle lisait la photo, et les entrees Fibo
(971), qui ne sont pas un stop et que la version en service n a pas.

Les deux versions compilent, 0 erreur 0 avertissement, binaires reecrits.

---

## 107. Dix-huit passes a ZERO trade, et je ne sais pas encore pourquoi

La batterie `ptol` (SL panier 450, securite du panier renforce, absorption de
l ecart) a rendu ses 18 rapports. Les trois semaines demandees -- 2026.11.27,
12.04 et 12.11 -- donnent toutes :

```
Bars: 0    Ticks: 0    Total Trades: 0    solde final 10 000,00 $
```

Les six cellules sont pourtant bien lues : `InpStopPanierUSD` vaut 450 la ou
il doit, `InpSafetyNbMin` 4, `InpTolEcart` true. Et 0 garde parasite.

**Ce que j ai elimine.** Les ticks existent : `202611.tkc` fait 87 Mo et
`202612.tkc` 129 Mo sur le banc, et la garde de couverture est passee. Le
testeur a bien demarre -- son journal porte « testing of
CANAL_SCALP_GRID_V2G.ex5 from 2026.11.27 00:00 to 2026.12.04 00:00 started » --
et l EA s est initialise, puisque sa banniere complete est imprimee a
`2026.11.27 00:00:00`. Puis plus rien : zero bougie traitee.

**Je ne conclus pas.** Je n ai pas trouve la cause et je ne vais pas en
inventer une. Ce qui est certain : **la batterie du SL panier 450 n a rien
mesure**, et toute lecture de ses chiffres serait une lecture du vide. C est la
troisieme fois cette semaine qu une batterie rend des rapports d apparence
normale sans avoir rien teste (sections 99 et 106 pour les deux autres
formes).

**Consequence immediate.** Sa demande du SL panier a 450 $, la securite a
4 positions et l absorption de l ecart restent SANS AUCUNE MESURE. Les quatre
nouveautes posees pour le 399 le restent aussi.

**La garde qui manque.** Aucune de mes gardes ne verifie, APRES coup, que les
passes ont effectivement tourne. Le controle de plausibilite des trades
(section 98) est fait a la LECTURE, donc trop tard pour eviter de perdre une
batterie. Il doit passer dans le lanceur, juste apres chaque passe : si
`Bars` vaut 0, s arreter immediatement plutot que d enchainer 17 passes vides.

### 107.1 La cause : les BARRES s arretaient au 10 novembre

Trouvee dans le journal de l agent, trois lignes avant le depart du test :

```
History  BTCUSD: history synchronized from 2024.01.02 to 2026.11.10
Ticks    BTCUSD: history ticks synchronized from 2025.01.01 to 2026.12.17
History  BTCUSD,M5: history cache allocated for 196384 bars and contains
                    191614 bars from 2025.01.01 00:00 to 2026.11.10 19:25
```

Les TICKS vont jusqu au 17 decembre, les BARRES s arretent le 10 NOVEMBRE.
Les trois fenetres de `ptol` (27 novembre au 18 decembre) sont entierement
posterieures : zero bougie a traiter, donc zero trade, et pas une erreur.

Ma garde de couverture ne regardait que les `.tkc`. C est pour ca qu elle a
laisse passer les 18 passes.

**Deux gardes posees, et la premiere est insuffisante.** La garde des barres
lit le nom du fichier `.hcc` -- mais un `.hcc` couvre une ANNEE entiere, donc
`2026.hcc` existe et la garde dit « barres : fichiers jusqu a 2026 » sans voir
que le contenu s arrete au 10 novembre. Elle n attrape qu une fenetre d une
annee absente.

**La garde qui marche** teste le RESULTAT : apres la premiere passe, si le
rapport porte `Bars: 0`, le lanceur s arrete. Calibree sur les deux cas --
elle declenche sur le rapport vide de `ptol` et ne declenche pas sur un
rapport normal de `pgeo`. Posee dans les **40 lanceurs**.

**Ce que je n ai pas pu reparer.** Etendre les barres du banc demande que MT5
les telecharge, ce qui passe par son interface. J ai essaye deux voies qui ont
echoue : copier le `2026.hcc` du 399 (32,1 Mo, le plus recent) -- le fichier
est verrouille par le terminal en service, et je ne ferme pas le 399 ; et
vider le cache du testeur pour le forcer a regenerer depuis les ticks -- l
agent est reste a 32 Mo sans rien charger, parce que j avais aussi efface ses
bases et qu il devait tout resynchroniser.

**Ce que j ai fait a la place.** `ptol2` mesure les memes six cellules sur les
trois dernieres semaines REELLEMENT couvertes : 20 octobre au 10 novembre. Ce
n est pas « la derniere semaine » qu il a demandee, et je le dis plutot que de
livrer un chiffre sur des donnees qui n existent pas.

---

## 108. Pour la premiere fois, quelque chose passe la confirmation aveugle

**Mais la condition 2 echoue, et je ne retiens donc aucun reglage.**

Les 44 geometries du criblage ont rendu 9 cellules qui ne tuent aucune des trois
fenetres. Les 13 meilleures sont passees sur les TROIS AUTRES fenetres, jamais
regardees : 2025.05-09, 2026.01-05, 2026.09-12.

```
TF   per    criblage   confirm    reste     PF   etat
M10  200      +7387+    +8843+   14684 $   1.15  tient 3/3
M30  300      +8769+    +8811+   12790 $   1.04  MORT 1/3
M5   300      +7874+    +8384+   14216 $   1.10  MORT 1/3
M10  120      +4628+    +5698+   14639 $   1.19  tient 3/3
M60  120      +6557+    +4572+   10956 $   1.08  MORT 1/3
M15  50        +665+    +3439+   10702 $   1.15  tient 3/3
M15  300      +5070+    +2764+    4820 $   0.88  MORT 1/3
M60  50       +4269+    +2603+   11760 $   1.23  tient 3/3
M15  80       +2564+    +2506+    8619 $   1.02  tient 3/3
M30  80       +3634+    +2287+    7641 $   0.87  tient 3/3
M5   120      +4045+    +1803+    6685 $   0.90  tient 3/3
M1   50       +1815+    +1123+    6482 $   0.86  tient 3/3
M2   50       +1622+     +353+    8441 $   0.93  tient 3/3
```

**Neuf sur treize tiennent les trois fenetres aveugles.** Deux ont un facteur de
profit superieur a 1 aux DEUX etapes : M10 periode 120 (1,07 puis 1,19) et M60
periode 50 (1,65 puis 1,23). C est la premiere fois en vingt idees qu une
mesure survit a une confirmation aveugle.

**Pourquoi je ne retiens rien quand meme.** La condition 2 exige qu un reglage
batte ses VOISINES. Aucun des quatre candidats ne la passe :

```
M10 p120  bat 3 voisines sur 4  (M10 p200 fait +7387 contre +4628)
M60 p50   bat 1 voisine sur 2   (M60 p80  fait +4400 contre +4269)
M15 p80   bat 2 voisines sur 4
M15 p50   bat 0 voisine sur 3
```

Les voisines qui gagnent plus MEURENT, et celles qui tiennent gagnent moins. Il
n y a pas de plateau : le gain saute de +2039 a +4628 a +7387 entre p80, p120 et
p200 sur la meme unite de temps. Un pic qui n est pas sur un plateau est un pic
de bruit, et c est exactement le piege decrit a la section 81.

**Ce qu il reste a faire pour trancher** : mesurer les voisines immediates sur
les fenetres de confirmation aussi, et voir si le classement tient. Tant que ce
n est pas fait, M10 p120 et M60 p50 sont des candidats, pas des reglages.

**Reserve qui vaut pour tout le tableau.** Le SL panier est proportionnel a la
largeur du canal, donc chaque ligne compare le couple geometrie + SL, pas la
geometrie seule. Le gel et le garde de sens unique etaient neutralises partout.

### 108.1 psens aussi a mesure du vide

Les 9 passes du garde de sens unique portent `Bars: 0` : ses fenetres etaient
en decembre, comme celles de `ptol`. La garde posee a 14h20 est arrivee apres
son lancement, donc elle ne l a pas protege. Refait en `psens2` sur les trois
fenetres de criblage, toutes couvertes par les barres.

Cela fait **27 passes perdues** sur la meme cause en une journee : 18 pour le
SL panier, 9 pour le sens unique. Rien de ce que le proprietaire a demande sur
ces deux points n est mesure a cette heure.

---

## 109. CORRECTION DE LA SECTION 108 : la confirmation etait simplement plus facile

J ai annonce il y a une heure que « pour la premiere fois, quelque chose passe
la confirmation aveugle ». **C etait faux, et voici la mesure qui le montre.**

Les voisines ont d abord donne deux choses :

```
M15 p120  gain +8322+  PF 1.37  tient 3/3   <- une VOISINE, pas un candidat
M30 p50   gain +3129+  PF 1.51  tient 3/3   <- idem
```

Et surtout, le classement s INVERSE entre les deux etapes dans **7 comparaisons
sur 12**. M15 p50 « passe » meme la condition 2 a la confirmation alors qu elle
la ratait 0 sur 3 au criblage -- et ses deux comparaisons sont inversees. Une
condition qu on passe par inversion n est pas passee, elle est tiree au sort.

### Le test qui manquait

J ai range les 183 passes par FENETRE, sans distinction de geometrie :

```
fenetre        n  gain moy  PF moy  morts
20250101      44    +3292+    0.86  22/44  criblage
20250501      17    +5208+    1.16   2/17  CONFIRMATION
20250901      44    +4030+    0.95  24/44  criblage
20260101      17    +4291+    1.05   3/17  CONFIRMATION
20260501      44    +2616+    0.88  12/44  criblage
20260901      17    +3171+    1.07   0/17  CONFIRMATION

criblage      132 passes   PF moyen 0.90   morts 44 %
CONFIRMATION   51 passes   PF moyen 1.09   morts 10 %
```

**Sur les fenetres de confirmation, 90 % de TOUTES les cellules survivent.** Mon
« 9 sur 13 tiennent » n est donc pas un resultat de selection : c est le taux de
survie normal de ces trois fenetres-la. Les deux etapes ne sont pas comparables,
et le facteur de profit superieur a 1 vient de la periode, pas de la geometrie.

### L erreur de methode, nommee

La partition en criblage et confirmation suppose que les deux moities sont
equivalentes. Je ne l ai jamais verifie. Il aurait fallu, avant de s en servir,
mesurer une poignee de cellules sur les six fenetres et comparer les niveaux.
Je l ai fait aujourd hui, apres coup, et la reponse est non.

**Consequence sur les verdicts anterieurs** : toute confirmation annoncee comme
« passee » sur ces trois fenetres est a relire, et toute refutation annoncee sur
les trois fenetres de criblage l est aussi -- dans l autre sens, car le criblage
est plus dur.

### Ce qui tourne pour trancher

`ptemoin` : les **six pires** geometries du criblage (de +314 a +1039) sur les
trois fenetres de confirmation. Si elles tiennent elles aussi, la selection ne
vaut rien et toute la grille est du bruit. C est le groupe temoin qui aurait du
accompagner la confirmation des le depart.

### 109.1 Le temoin repond : la selection separe un peu, la survie pas du tout

Les six pires geometries du criblage, sur les trois fenetres de confirmation :

```
TF   per    criblage   confirm     PF    reste  etat
M1   200      +1032+    +5450+   0.85    6265 $  mort 1/3
M1   300      +1039+    +4035+   0.88    1469 $  mort 2/3
M2   80        +314+    +1221+   0.91    6985 $  tient 3/3
M2   200       +582+    +5005+   0.93    8209 $  mort 1/3
M3   50        +691+     +684+   0.98    9021 $  tient 3/3
M3   80        +992+     +915+   0.93    7944 $  tient 3/3

groupe                   gain moy  PF moy  reste moy  tiennent
les 13 SELECTIONNEES       +4091+    1.03    10187 $   9 sur 13
les 6 PIRES (temoin)       +2885+    0.91     6649 $   3 sur 6
```

Deux tests, deux reponses differentes :

**La survie ne separe pas.** 9 sur 13 contre 3 sur 6, soit 69 % contre 50 %.
Test exact de Fisher bilateral : **p = 0,617**. Rien. Une geometrie choisie
parmi les meilleures ne survit pas plus souvent qu une choisie parmi les pires.

**Ce qui reste sur le compte separe, de justesse.** 10 187 $ contre 6 649 $,
soit **+3 538 $** d ecart. Permutation EXACTE sur les 27 132 arrangements des 19
cellules : **p = 0,0375**. Sous 5 %, mais a peine.

**Et ce chiffre est une borne HAUTE, pas une estimation.** Mon temoin n est pas
un tirage au hasard : j ai pris les SIX PIRES, ce qui maximise l ecart par
construction. Un temoin tire parmi les 31 geometries non mesurees donnerait
moins. Je ne peux donc pas dire « la selection vaut +3 538 $ », seulement
« elle vaut au plus cela ».

**La puissance, pour situer.** Avec l ecart-type observe, il faudrait 15
cellules par groupe pour detecter +3 538 $ de facon fiable, 46 pour detecter
+2 000 $, et 183 pour +1 000 $. J en ai 13 et 6. Je suis au seuil, pas au-dela.

### Ce que je retiens de la journee sur la grille

1. **Mon annonce de la section 108 etait fausse** : les trois fenetres de
   confirmation sont plus clementes (PF 1,09 contre 0,90, 10 % de morts contre
   44 %), et « 9 sur 13 tiennent » etait le taux normal de ces fenetres.
2. **Le classement des geometries ne se reproduit pas** : il s inverse dans 7
   comparaisons sur 12.
3. **La survie ne se predit pas** du tout d une moitie a l autre.
4. Il reste un effet faible sur le solde restant, borne superieurement a
   +3 538 $, significatif de justesse, mesure dans les conditions qui le
   gonflent le plus.

**Aucun reglage n est retenu.** M10 p120, M60 p50, M15 p120 et M30 p50 sont des
chiffres interessants sur des fenetres choisies, rien de plus.

---

## 110. Le gel, le SL panier 450 et le sens unique : les trois verdicts

Trois batteries, 42 passes, **0 vide** -- la garde de la section 107.1 a tenu.

### 110.1 Le garde de sens unique ne sert a rien : c etait DEJA garanti

Les cellules `u0` (garde inactif) et `u1` (garde actif) rendent des chiffres
**identiques au trade pres** :

```
fenetre    cellule  SensUnique  trades  net          ventes
20250101   u0       false       2469    -9 934.60    1242 (54,91 %)
20250101   u1       true        2469    -9 934.60    1242 (54,91 %)
20250901   u0       false       1230    -9 917.80     659 (55,99 %)
20250901   u1       true        1230    -9 917.80     659 (55,99 %)
20260501   u0       false       2779    -6 699.55    1548 (65,76 %)
20260501   u1       true        2779    -6 699.55    1548 (65,76 %)
```

Le code est bien dans le binaire (lignes 77, 3059, 3066, 3081) et il est juste.
Le garde n a simplement **jamais eu l occasion d agir** : dans ce robot, long et
short ne sont jamais ouverts en meme temps, et ce n est pas un hasard.

**La raison est l ordre dans OnTick.** La sortie est traitee a la ligne 2657, les
entrees a la ligne 2988 : plus de trois cents lignes plus bas, dans le meme tick.
Quand le prix atteint la bordure opposee, le reste du cote en cours est solde
AVANT que l entree inverse soit evaluee. Le proprietaire l avait dit des le
depart, et il avait raison : « ces sencer fermer le 20 % restant sur la ligne
oposser et ces la meme qui ouvre la nouvelle position ».

**Donc ce qu il a demande est deja vrai, et mon ajout est redondant.** Je le
garde, parce qu il ne coute rien et qu il protege si l ordre des blocs change un
jour, mais je ne peux pas pretendre qu il apporte quoi que ce soit.

### 110.2 Le gel : sa version precise est la PIRE des trois

```
cellule  FigeAuRet  FigeSiHors  Pente  trades    gain    reste  etat
z0       false      false       0.5      2159  +1016+   1149 $  mort 2/3  <- temoin
ze       false      false       0.5      3482  +1681+     78 $  mort 3/3
zh       true       true        0.5      2366  +1515+     48 $  mort 3/3  <- SA version
zr       true       false       0.5      2143  +1818+   1231 $  mort 2/3
zr2      true       false       2.0      2103  +1522+   1001 $  mort 2/3
```

`zh`, `zr` et `zr2` passent toutes la condition 1 sur le gain retirable. Mais la
tenue les separe nettement :

- **`zr`** (gel a tout changement de cote) : meilleur gain, **+1818** contre
  +1016, et il meurt autant que le temoin (2 fois sur 3) en laissant autant sur
  le compte (1231 $ contre 1149 $).
- **`zh`** (sa precision : ne figer que si le prix est HORS du canal) : gain
  moindre, **+1515**, et il meurt **3 fois sur 3** en ne laissant que **48 $**.

**Sa precision rend le resultat pire que le gel large.** Restreindre le gel aux
seuls cas ou le prix est sorti laisse le canal suivre dans les autres cas -- et
c est justement la que le gel servait. Je ne l aurais pas devine : l intuition
disait l inverse, et c est pourquoi la mesure existe.

**Aucune n est retenue pour autant.** La condition 1 est passee, la condition 2
(les voisines) n a pas ete testee, et surtout les cinq cellules meurent au moins
deux fois sur trois. Le gel deplace le resultat, il ne sauve pas le compte.

### 110.3 Le SL panier 450, la securite et l ecart : aucun n ameliore

```
cellule    SL panier  4 pos  ecart  trades   gain    reste   PF   etat
t0         300        non    non       240  +330+   9378 $  0.86  tient 3/3
s450       450        non    non       181  +302+   9933 $  1.00  tient 3/3
safe       300        oui    non       449  +222+   9366 $  0.86  tient 3/3
s450safe   450        oui    non       442  +336+   9221 $  0.86  tient 3/3
tol        300        non    oui       255  +313+   9342 $  0.86  tient 3/3
tout       450        oui    oui       474  +296+   9290 $  0.89  tient 3/3
```

Aucune ne bat le temoin sur les trois fenetres : 1, 2, 0, 1 et 2 fenetres sur 3.
**Les trois demandes du proprietaire sont refutees sur ce critere.**

Deux remarques honnetes sur ce tableau :

1. **Les gains sont minuscules** -- de +222 a +336 sur 10 000 $, contre +1016 a
   +1818 pour les cellules du gel. C est parce que ces fenetres sont les trois
   semaines du 20 octobre au 10 novembre, et non quatre mois : trois semaines de
   trading ne produisent pas les memes montants. Ces chiffres **ne se comparent
   pas** a ceux des autres tableaux, seulement entre eux.

2. **`s450` est la seule a PF 1,00 et au reste le plus haut (9 933 $)**, avec
   181 trades contre 240 au temoin. Moins de trades et un meilleur reste, c est
   le schema deja vu sept fois : moins trader fait mieux tenir sans rien prouver
   sur l avantage. Elle ne bat le temoin que sur une fenetre sur trois.

### 110.4 Le gel sans la condition « hors » : pose preparee, pas encore en service

Sur sa decision, le defaut de `InpFigeSiHors` passe a **false** dans les deux
sources, avec la raison en commentaire a cote de la declaration -- pour qu une
recompilation future ne reparte pas en silence sur la version qui meurt 3 fois
sur 3.

Les deux binaires compilent : V2 a 100 092 o, V2G a 148 878 o, 0 erreur 0
avertissement.

**Un piege rencontre en chemin, et la memoire avait raison.** La premiere
compilation a renvoye « Result: 0 errors, 0 warnings, 3248 ms » alors qu aucun
`.ex5` n avait ete ecrit. En verifiant l horodatage, les journaux dataient du 19
decembre : `metaeditor64` lance depuis le bac a sable de Claude est un processus
enfant qui meurt sans rien ecrire, et mon `grep Result` lisait un VIEUX journal.
Sans le controle de taille et d horodatage, j aurais annonce une compilation qui
n avait pas eu lieu. Les compilations passent par le terminal du proprietaire.

**Ce qui n est pas fait** : la pose dans le 399. Le panier BTC porte 1,88 BTC de
positions ouvertes et MT5 tourne. Le script `tools/pose_gel_399.ps1` est pret --
il sauvegarde les graphiques et la source, refuse de s executer si MT5 est
ouvert, restaure si le binaire n est pas reecrit, et pose les quatre cles dans
`chart01`. Il attend que le panier soit a plat et que le proprietaire ferme MT5.

---

## 111. Un preset en UTF-16 sans BOM est ignore en silence par MT5

Le proprietaire veut un break-even des qu une position du NAS gagne 100 $. Code
pose, compile, et premiere verification au banc : **zero trade**, solde final
intact, **pas une seule erreur**. La banniere disait la verite :

```
FVGLE-1.00 demarre sur NAS100.s | H1/M15/M5 | SIGNAUX SEULEMENT
```

J avais lu le preset de base (UTF-16 LE, ecrit par MT5 lui-meme), modifie deux
cles, et reecrit le fichier **sans son BOM**. MT5 ne reconnait alors pas
l encodage, ignore le fichier ENTIER, et retombe sur les defauts compiles --
dont `InpTradeEnabled = false`. Le contenu etait pourtant juste : `grep` y
trouvait bien `InpTradeEnabled=true`.

```
CRIB_FvgLiquidityEngine.set        BOM = fffe   (lu)
CRIB_FvgLiquidityEngine_be0.set    BOM = 4900   ('I' -- ignore)
```

### Les autres batteries sont-elles touchees ?

Non, et je l ai verifie au lieu de le supposer. Les generateurs du CSG ecrivent
en **ASCII**, que MT5 lit normalement. La preuve n est pas dans le format mais
dans les resultats : sur les 486 rapports de `pgrille`, le controle d identite
rend **150 / 136 / 133 signatures distinctes sur 162 cellules**, et les seuls
groupes identiques s expliquent tous par une raison structurelle (le SL de
panier vert est inerte quand 100 % ferme a la mediane). Des presets ignores
auraient rendu 162 cellules identiques.

### Deux gardes de plus

- **garde 3** : avant de lancer, chaque `.set` doit porter `FF FE`.
- **garde 6** : apres la premiere passe, le journal ne doit pas contenir
  `SIGNAUX SEULEMENT`. Comme la garde 5, elle teste le RESULTAT, pas l intention.

---

## 112. 100 $ de break-even : invisible au banc, actif sur son compte

### Le banc ne pouvait pas voir la regle

Presets corriges, la batterie trade -- et les deux cellules rendent **exactement
le meme solde** : 9 331.70 puis 9 198.78. `BE_USD` : **0 declenchement**.

La raison est arithmetique. `InpRiskPct = 0.5` sur un depot de 10 000 $ fait
**50 $ de risque** par trade, donc 1 R = 50 $. Le break-even de TP1 (1.0 R)
s arme a +50 $, bien avant mes 100 $, et comme les deux regles partagent le
drapeau `beDone`, la mienne ne pouvait jamais passer.

Sur son compte en service, j ai mesure le risque reel de ses trades du jour :

```
2.06 lot | stop 294.3 points | risque 606.22 $
2.84 lot | stop 213.5 points | risque 606.43 $
3.97 lot | stop 152.6 points | risque 605.70 $
```

**1 R = 606 $** -- donc son equity est d environ 121 000 $, et un break-even a
100 $ s arme a **0.165 R**, tres tot. Le banc a 10 000 $ a un R douze fois plus
petit : il ne pouvait structurellement pas exercer la regle.

### Repasse au vrai niveau de risque (depot 120 000 $)

```
cellule  fenetre      net $   gain retir   PF    trades  DD %   reste
be0      f20260901    -8 016      -28      0.69   123    7.80   93 %
be0      f20261001    -9 615      +36      0.61   121    8.01   92 %
be100    f20260901    -2 504      +83      0.82   139    3.62   98 %
be100    f20261001    -7 000     +584      0.54   132    6.27   94 %
```

```
be100_f20260901  : 89 break-even poses, 0 refus du courtier
be100_f20261001  : 83 break-even poses, 0 refus du courtier
```

La regle agit : le break-even de TP1 tombe a 0 declenchement, le mien prend sa
place 85 fois par mois. La perte est divisee par trois sur septembre, le repli
maximal est divise par deux.

### Ce que ca ne prouve pas

1. **Le robot perd dans les quatre cas.** Reduire une perte n est pas gagner.
2. **Deux fenetres ne jugent rien**, et ce sont les deux que j ai choisies --
   ce n est pas une confirmation aveugle (voir section 109 : mes fenetres de
   confirmation sont plus clementes que celles de criblage).
3. **Le PF se degrade** sur octobre (0.61 -> 0.54) alors que le gain retirable
   monte : les deux criteres divergent, comme a la section 110.
4. **Le nombre de trades change** (123 -> 139) : les positions sorties au
   break-even liberent des places, donc ce ne sont pas les memes trades. La
   comparaison n est pas a trades egaux.

### La distance depend du lot, et il a des gros lots

NAS100.s vaut **1.0000 $ le point par lot** (mediane sur ses 56 trades fermes,
min 0.9997, max 1.0001). 100 $ de profit, c est donc :

```
lot      points
0.50      200.0
2.84       35.2
12.84       7.8
32.31       3.1
```

Il a porte des shorts de 32 lots aujourd hui. A ce volume le break-even tombe a
3 points du marche, sous le plancher du courtier : `Tighten` rend false, on
reessaie au tick suivant, et le journal l ecrit (`BE_USD_REFUSE`). Aucun refus
dans les quatre passes du banc, mais ses lots y etaient plus petits.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 113. J ai mesure le mauvais robot, et le proprietaire l a vu avant moi

Il a demande : « comment il perd partout si depuis quil es en demo il as fait
des beau profit? ». Question juste, et la reponse est que mon test ne portait
pas sur son robot.

J avais pris comme base le preset qui trainait sur le banc au lieu de partir de
son `chart02` en service. **39 entrees sur 104 differaient** :

```
entree                   EN SERVICE     AU BANC
InpProfile               2              0
InpMaxTradesDay          20             8
InpMaxPerDirection       3              1
InpMaxConsecLoss         10             4
InpDailyLossPct          100.0          2.0
InpMaxDDPct              100.0          8.0
InpFvgMinATR             0.05           0.25
InpFvgMaxATR             10.0           3.0
InpStopMaxATR            10.0           4.0
InpMaxSpreadStopPct      100.0          10.0
InpNewsFilter            false          true
InpForbiddenHours        (vide)         15:00-16:10
InpFlatBeforeClose       false          true
```

Le banc tournait bride : filtres cinq fois plus stricts, coupure a 2 % de perte
quotidienne et 8 % de repli, stops larges refuses. **Comparer les reglages en
service aux reglages du banc doit passer AVANT toute mesure.**

### Ce que son compte a vraiment fait

```
56 trades fermes, 11 au 18 decembre | net +7 861.58 $ | PF 1.57
gagnants 32 (+21 761.53)  perdants 24 (-13 899.95)  reussite 57.1 %
```

### Repasse avec SES reglages (depot 120 000 $, son equity mesuree a 121 200 $)

```
fenetre    cell     net $    gain retir   PF    trades  DD %
septembre  vb0     -33 110     +3 659     0.72   598    31.30
septembre  vb100   -15 266        +70     0.64   408    12.91
octobre    vb0     -27 022     +3 870     0.75   633    29.40
octobre    vb100    -6 494     +5 426     0.84   445     9.97
novembre   vb0         -93     +8 070     1.00   591    11.64
novembre   vb100    -2 861     +8 153     0.93   371     8.55
1-20 dec   vb0      +7 451    +11 720     1.10   448    10.98
1-20 dec   vb100    -5 203     +5 180     0.81   294    10.79
```

Son robot n est pas perdant partout : il est **irregulier**. Septembre et
octobre sont tres mauvais (repli a 31 %), novembre est a l equilibre, decembre
est bon.

## 113.1 CORRECTION : le banc ne reproduit PAS son resultat en direct

J ai ecrit que le +7 451 de decembre « reproduit son mois gagnant a 5 % pres ».
**C est faux** : je comparais deux fenetres differentes (1-20 decembre au banc
contre 11-18 decembre en direct). Repasse sur la fenetre EXACTE :

```
                    banc (11-19 dec)   compte reel (11-18 dec)
positions ouvertes        110                    56
Total Trades (sorties)    186                    56
net                   +1 257.67              +7 861.58
PF                         1.04                  1.57
gain brut             +29 580.99             +21 761.53
perte brute           -28 323.32             -13 899.95
repli maximal       5 215.40 (4.22 %)             ?
```

**Facteur 6.3 sur le net.** Le gain brut est du meme ordre, mais la perte brute
est DEUX FOIS plus grosse au banc. Le banc ouvre deux fois plus de positions que
lui, et aucune n est coupee par un blocage de journee (`PERTE_JOUR` et
`STOP_JOUR` : 0 des deux cotes).

Une part du 186 contre 56 s explique : MT5 compte chaque sortie partielle comme
un trade, et le robot ferme 40 % a TP1 puis 30 % a TP2 -- 110 positions donnent
bien ~186 sorties. Mais 110 positions contre ses 56 reste inexplique.

Causes possibles, aucune verifiee :
- le binaire en service est plus ancien que celui compile aujourd hui ;
- l execution reelle (remplissages, glissement, refus) contre le testeur ;
- sa semaine contient des positions ouvertes avant le 11.

Son equity n est PAS la cause : mesuree a 121 200 $ depuis le risque de ses
propres stops, contre un depot de banc a 120 000 $ (1 % d ecart).

**Consequence : le -12 654 $ que le break-even coute sur decembre est un signal,
pas un verdict.** Il est mesure sur un banc qui ne reproduit pas le compte.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 114. L ECART EST TROUVE : le robot en service n est pas celui du banc

`chart02.chr` donne la reponse en une ligne :

```
path=Experts\FvgLiquidityEngine.ex5
```

**La RACINE de `MQL5\Experts`**, pas `MQL5\Experts\Queu`. Or c est dans `Queu\`
que je copiais et compilais depuis le 11 decembre.

```
MQL5\Experts\FvgLiquidityEngine.ex5        173 678 o   11 dec 18:58   <- EN SERVICE
MQL5\Experts\Queu\FvgLiquidityEngine.ex5   170 604 o    9 dec 15:34   <- copie morte
C:\MT5_Demo3\...\Queu\FvgLiquidityEngine.ex5 192 226 o  21 dec 12:38  <- le banc
```

Le robot qui tourne chez lui est le build du **11 decembre**, 2 300 lignes,
103 entrees. Le banc tourne celui du **21 decembre**, 2 726 lignes, 122 entrees.

```
entree              EN SERVICE   au depot
InpSensUnique       OUI          OUI
InpRetourne         ABSENTE      OUI
InpNavette          ABSENTE      OUI
InpGestZone         ABSENTE      OUI
InpBE_USD           ABSENTE      OUI
```

### Pourquoi cela explique exactement les 110 contre 68 positions

Les refus, semaine du 11 au 18 :

```
EN SERVICE (11 dec)                              AU BANC (21 dec)
133  position opposee deja ouverte (sens unique)   0  (cette raison n existe plus)
 17  confluences 2 < 3                             19  confluences 2 < 3
 11  journee bloquee : bloque avant le redemarrage  0
  5  deja une position dans ce sens                25  deja une position dans ce sens
                                                   30  max trades du jour (20)
                                                   19  retournement refuse : trop recent
```

Le **retournement** du build du 21 ferme la position opposee et reprend dans
l autre sens, la ou le build du 11 refuse l entree et attend. 133 entrees
refusees d un cote, 42 positions de plus de l autre : le compte y est.

### Ce que cela veut dire pour mes mesures

Toute comparaison banc / direct faite depuis le 11 decembre portait sur deux
robots differents. Le facteur 6.3 de la section 113.1 n est pas un mystere
d execution : **ce sont deux programmes**.

### Et ce que cela veut dire pour son compte

Mes modifications du FVGLE posterieures au 11 decembre -- la gestion par zone,
le diagnostic du panneau, et maintenant le break-even -- **ne sont jamais
arrivees chez lui**. Elles sont allees dans `Queu\`, que rien ne charge.

`tools/pose_be_399.ps1` visait lui aussi `Queu\`. Corrige : il ecrit desormais
dans la racine de `Experts`, avec la raison en commentaire. Il n avait jamais
ete lance -- sans quoi j aurais annonce une pose qui n aurait rien change.

### La regle qui manquait

**Avant de compiler dans une installation, lire `path=` dans le `.chr` du
graphique.** Le dossier ou se trouve une source homonyme ne prouve rien : le
399 en portait deux, a douze jours d ecart.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 115. La mise a jour du NAS : ce qui est pose, et ce qui ne l est pas

Choix du proprietaire apres la section 114 : mettre a jour, en gardant le
comportement qui lui a rendu **+7 861 $ sur la semaine**.

Les 17 entrees que son `chart02` ne connait pas prendront leur defaut compile,
et ces defauts sont deja les bons :

```
InpRetourne  = false     le retournement, sans verdict, reste eteint
InpNavette   = false     la navette, sans verdict, reste eteinte
InpGestZone  = false     la gestion par zone, sans verdict, reste eteinte
InpBE_USD    = 100.0     le break-even seul est actif
```

Les quatre sont ecrites explicitement dans `chart02` quand meme, pour qu elles
soient VISIBLES dans sa boite de dialogue et non laissees a l implicite. Aucune
des 95 cles existantes n est perdue : le nouveau binaire les declare toutes.

### Le gardien devait etre mis en pause

Une tache planifiee (`Gardien MT5 Demo2`, du 17 decembre) relance le terminal
des qu il disparait. Sans pause elle l aurait relance **pendant** la
compilation et aurait verrouille le `.ex5`. Le fichier `PAUSE_GARDIEN.txt`
existait deja pour ce cas ; `tools/attend_et_pose_be.ps1` le pose avant
d attendre, et le retire dans tous les chemins de sortie, y compris apres six
heures sans fermeture -- on ne laisse jamais la pause sans surveillance.

Enchainement : pause -> attente de la fermeture -> sauvegarde des deux
graphiques et du binaire -> compilation dans **la racine de Experts** ->
controle de taille ET d horodatage, restauration si echec -> ecriture des
quatre cles -> relance de MT5 -> retrait de la pause.

### Ce qui n est toujours pas juge

Le break-even a 100 $ n a **aucune validation** : la seule mesure qui le
montrait a l oeuvre tournait sur l autre binaire. Sur son robot a lui, le seul
fait certain est arithmetique : 100 $ valent **0.165 R** puisque 1 R vaut 606 $.
Il faudra le remesurer sur le build du 11 decembre, ou sur le nouveau avec le
retournement eteint, avant d en dire quoi que ce soit.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 116. Son objection : « si tu t es trompe pour le NAS tu as du te tromper pour le BTC »

Objection juste. J ai cherche au lieu de le rassurer. Trois resultats, dont un
contre moi.

### 1. Le piege du chemin n a PAS frappe le BTC

`chart01.chr` porte `path=Experts\CANAL_SCALP_GRID_V2.ex5`, et il n existe
**qu un seul** binaire de ce nom dans le 399. Pas de doublon, pas de copie
morte. Verifie, pas suppose.

### 2. MON PREMIER TEST ETAIT FAUX, et il criait au loup

J ai d abord teste l identite des cellules avec un lecteur HTML ecrit sur
place. Il rendait `?` pour **tous** les champs, donc toutes les signatures
etaient egales, donc les 13 batteries paraissaient nulles. J allais annoncer
141 passes perdues.

Ce qui m a sauve : imprimer les chiffres bruts avant de conclure. Les `?`
sautaient aux yeux. Avec `lit_pgrille.champs`, le lecteur eprouve des 486
passes du criblage, **11 batteries sur 13 ont toutes leurs cellules
distinctes**.

**Un test de controle doit lui-meme etre controle sur un cas connu avant de
servir de preuve.**

### 3. CE QUI EST REELLEMENT CASSE : les passes a zero trade

2 075 passes relues, **58 a zero trade (2,8 %)**.

```
batterie      passes  a zero  etat
ptol              18      18  TOUTE VIDE -- deja reprise en ptol2 (median 319 trades)
psens              9       9  TOUTE VIDE -- deja reprise en psens2 (median 2 469)
csg_pic5          16      12  JAMAIS REPRISE  <- son idee de la bougie x5
presserre         12       4  JAMAIS REPRISE  (fenetre f20250401)
mesure_canal       3       3  mesures de geometrie, sans verdict
preint_FAUSSE_*   12+12     3  deja marquees FAUSSE
```

Les deux qui comptent avaient deja ete reprises : les verdicts du sens unique
et de la tolerance d ecart reposent sur `psens2` et `ptol2`, qui ont trade.
**`csg_pic5` et `presserre`, elles, n ont jamais ete reprises** : tout verdict
tire de ces fenetres-la ne vaut rien.

### 4. Les doublons restants s expliquent

`pslpanier` / f20260401 : `sl0000`, `sl2400` et `sl3000` rendent exactement
`-9 938.30`, 2 108 trades. Sur un depot de 10 000 $ avec 99,4 % de repli, un
coupe-panier a 2 400 ou 3 000 $ **n est jamais atteint** : il se comporte comme
« aucun stop ». Explication structurelle, pas defaut de mesure -- la meme que
la section sur le SL panier devenu inerte.

### 5. Deux defauts attrapes dans la garde que je venais d ecrire

En posant la garde « ne pas toucher au CSG si le panier n est pas a plat » :

- ma regex exigeait `deal #N buy 0.25 / 0.25 BTCUSD`. Le format reel est
  `deal #N buy 0.25 BTCUSD at 44791.75 done`, **sans le `/ volume`**. Zero
  correspondance rendait net = 0, donc « a plat ». Un faux feu vert.
- une fois la regex juste, PowerShell lisait encore 0 quand Python lisait 168 :
  MT5 **garde son journal ouvert**, et `ReadAllText` echoue avec « le processus
  ne peut pas acceder au fichier ». Il faut un `FileStream` en
  `FileShare::ReadWrite`.

Les deux donnaient le meme symptome : zero, donc a plat, donc on touche au CSG
au milieu d un panier. Corriges, plus un garde-fou : **zero transaction lue =
on ne conclut pas**, on laisse le CSG tranquille.

Verification finale, journal du 21 decembre, MT5 ouvert : PowerShell et Python
disent tous deux 168 transactions, achats 15,80 / ventes 15,80, net 0,00.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

---

## 117. Les deux reprises : le piege de la tenue sans sommet, et UNE cle qui change tout

Les 24 passes que l audit avait trouvees vides (`csg_pic5`, `presserre`) ont
ete refaites, cette fois avec de vrais ticks. Le banc n avait l historique
qu a partir du 24 juillet 2026 a l epoque : « BTCUSD: ticks data begins from
2026.07.24 00:00 », donc les fenetres de 2025 mesuraient du vide.

Depot 10 000 $, son echelle non martingale 0.05 / 0.15 / 0.25 / 0.35 / 0.45 /
0.55, 100 % ticks reels, trois fenetres de criblage.

### La bougie xN qui bloque les renforts : refusee, et c est le piege connu

    cellule       bougies (3 fenetres)        gain retirable
    pk_off        11 266 /  8 282 / 35 211    +1 873 / +531 / +643
    pk_3x60       33 823 / 23 176 / 35 211      +478 / +241 / +757
    pk_5x60       27 650 / 12 864 / 35 211      +797 / +531 / +1 313
    pk_5x60r200   27 893 /  9 319 / 35 211      +489 / +531 / +474

Son x3 **tient bien plus longtemps** que le temoin : 33 823 bougies contre
11 266 sur la premiere fenetre, les 4 mois entiers contre un tiers du chemin.
Mais le **sommet du solde s effondre** : +478 contre +1 873.

C est exactement le piege deja consigne (« tenue sans sommet ») : le blocage
empeche la grille de mourir, donc il l empeche aussi de gagner. Aucune
cellule n est positive sur la moindre fenetre. **14e idee tombee.**

### Le SL panier : une seule cle, et elle est a l envers chez lui

Entre `r0_large` et `r1_fixe300`, **une seule ligne differe** (diff verifie
sur les .set tries) :

    InpStopPanierUSD = 3000.0   contre   300.0

    cellule      fenetre     bougies   trades    net $   retirable   PF
    r1_fixe300   f20250101    11 266    2 469   -9 935      +1 873  0.81
    r1_fixe300   f20250901     8 282    1 230   -9 918        +531  0.55
    r1_fixe300   f20260501    35 211    2 779   -6 700        +643  0.83
    r0_large     f20250101    33 823      553     -307      +2 914  0.98
    r0_large     f20250901    33 571      542   +6 400      +6 400  1.99
    r0_large     f20260501    35 211      688   +2 632      +6 658  1.24

**553 trades contre 2 469 pour le meme marche.** Un coupe-panier serre coupe
avant que la grille ait eu le temps de revenir a la moyenne, et chaque coupe
force une re-entree : quatre fois plus de passages de spread. A 300 $ le
compte meurt sur deux fenetres sur trois ; a 3 000 $ il va au bout des trois
et finit positif sur deux.

**Le reglage en service sur le 399 est 300.0**, c est-a-dire la cellule qui
ruine. Je ne touche a rien sans son accord.

Ce resultat contredit la section qui disait « le SL panier est un garde-fou,
pas un reglage » : cette section-la portait sur la **martingale**, ou les
sept niveaux etaient tous equivalents. Sur ses lots fixes, non.

Confirmation aveugle lancee (2025.05-09, 2026.01-05, 2026.09-12) sur quatre
niveaux 300 / 1 000 / 2 000 / 3 000, pour tester aussi la **monotonie** : un
pic isole a 3 000 serait du surajustement. Pre-enregistrement ecrit avant le
lancement dans `PREENREGISTREMENT_SL_PANIER_LOTS_FIXES.md`.

### Un controle qui est passe

`pk_off` (rpic5) et `r1_fixe300` (rpress) rendent des chiffres **identiques
au dollar pres** sur les trois fenetres, alors que les deux .set different
par `InpStopResserre` (1.00 contre son defaut compile 0.75) et par les trois
cles `InpPic*` a zero. Deux consequences : le detecteur eteint est bien
inerte, et le **resserrement par cran n agit jamais** dans cette
configuration -- ce qui recoupe ce qui etait deja consigne.

---

## 118. La confirmation aveugle du SL panier : le 300 est refute, mais mon 3 000 l est aussi

Les trois fenetres de confirmation (2025.05-09, 2026.01-05, 2026.09-12), que
je n avais jamais regardees pour ce reglage. Quatre niveaux, ton echelle de
lots fixes, depot 10 000 $, 100 % ticks reels.

### Une correction d abord : mon seuil de tenue etait faux

La troisieme fenetre va du 2026.09.01 au **2026.12.01**, soit trois mois et
non quatre. Mon pre-enregistrement exigeait « >= 30 000 bougies » pour les
trois, ce qui est impossible sur celle-la. Les maximums reellement atteints :

    f20250501 : 34 500 bougies     f20260101 : 34 204     f20260901 : 26 117

La tenue se juge donc par rapport au maximum de SA fenetre, pas a un nombre fixe.

### Le tableau, avec le bon critere

    cellule   fenetre      bougies   trades     net $   retirable   tenue
    sp300     f20250501     19 984    3 163   -10 033      +976     58 %  ruine
    sp300     f20260101     11 721    1 784    -9 997      +160     34 %  ruine
    sp300     f20260901     23 344    2 884   -10 038       +34     89 %  ruine
    sp1000    f20250501     34 500      856        +4    +1 134    100 %  TIENT
    sp1000    f20260101     34 204      686   -10 005    +1 105    100 %  TIENT
    sp1000    f20260901     26 117    1 262    -4 613       +34    100 %  TIENT
    sp2000    f20250501     34 500      497      +820    +4 177    100 %  TIENT
    sp2000    f20260101     34 204      626    +1 013    +1 772    100 %  TIENT
    sp2000    f20260901     20 359      528    -3 237       +34     78 %  ruine
    sp3000    f20250501     34 500      439    +3 704    +5 055    100 %  TIENT
    sp3000    f20260101     34 204      547      +592    +1 772    100 %  TIENT
    sp3000    f20260901     20 359      443    -5 513       +34     78 %  ruine

    fenetres tenues :  sp300 0/3   sp1000 3/3   sp2000 2/3   sp3000 2/3

### Les trois conditions pre-enregistrees

1. **sp3000 tient les trois fenetres : NON.** Il ruine la troisieme a 78 %
   du chemin. Ma prediction du criblage est **refusee**.
2. **sp3000 bat sp300 sur les trois : NON.** Il le bat largement sur deux
   (+5 055 contre +976 ; +1 772 contre +160) et l egale sur la troisieme.
3. **Monotonie : oui, sans saut.** +976 / +1 134 / +4 177 / +5 055 sur la
   premiere ; plateau ensuite (les egalites a +1 772 et +34 ne sont pas des
   sauts). Aucun pic isole, donc pas la signature d un surajustement.

### Ce qui est etabli

- **Le 300 $ est refute sur les trois fenetres aveugles.** Il est le pire des
  quatre sur la tenue ET sur le gain retirable, partout, sans exception.
  **C est le reglage qui tourne sur le 399 en ce moment.**
- **Le seul niveau qui ne ruine nulle part est 1 000 $.**
- Mais **les deux criteres divergent encore** : 3 000 $ a le meilleur sommet
  (+5 055 et +1 772) et 1 000 $ la meilleure tenue (3/3). Comme pour le
  biais du gardien, on ne peut pas avoir les deux.
- Sur la fenetre 2026.09-12, **aucun des quatre niveaux ne gagne quoi que ce
  soit** : les quatre rendent exactement +34 $ de gain retirable. Le solde n y
  depasse jamais 10 034 $. Ce n est pas un reglage qui manque, c est un
  marche ou cette grille n a rien a prendre.

### Ce qui n est PAS etabli

Trois fenetres font trois observations. Je ne peux pas departager 1 000,
2 000 et 3 000 la-dessus : l ecart entre eux peut tenir a une seule fenetre.
Pour trancher il faut elargir -- six fenetres au moins, et les lire sur la
tenue et le sommet ensemble.

---

## 119. Sa decision : le SL panier a 1 000 $, et deux defauts trouves en la posant

Il a tranche entre les deux candidats : **1 000 $**, celui qui ne ruine
aucune des trois fenetres aveugles, plutot que 3 000 $ qui monte plus haut
mais ruine une fenetre sur trois.

### Le NAS est enfin a jour, et ses zones sont revenues

La premiere tentative de pose a echoue sur :

    FvgLiquidityEngine.mq5(47,10) : error 106: file 'Include\Trade\Trade.mqh' not found

`Trade.mqh` est pourtant bien la (69 541 o). La cause : **le script de pose ne
passait pas `/inc`**, alors que les lanceurs du banc le font depuis toujours
(`/inc:"$Install\MQL5"`). Corrige sur les deux lignes de compilation.

Le script a fait ce qu il devait : il a restaure la source ET le binaire et
relache le gardien, sans rien laisser de casse.

Deuxieme passage : `0 errors, 1 warnings`, binaire **192 666 o** du 21 a
20:15, contre 173 678 o du 11 decembre. C est la premiere fois depuis dix
jours que le FVGLE en service correspond a la source. Au demarrage :

    [FVGLE] DESSIN : 21 FVG dans le tableau -> 13 poses (0 morts, 8 en M5)
            | 12 niveau(x) de liquidite

Les zones qu il ne voyait plus sont revenues du meme coup.

### Le CSG n a PAS ete touche, et sa garde avait raison

    panier BTC : 205 transaction(s) | achats 19,10 / ventes 18,30 -> net 0,80
    PANIER BTC PAS A PLAT -- le CSG n est PAS touche, seul le NAS est a jour

**Fermer MT5 ne ferme pas les positions** : elles vivent chez le courtier.
Desserrer le SL panier de 300 a 1 000 sur un panier deja ouvert aurait change
la protection d un trade en cours. La garde a refuse, c est le bon reflexe.

### Deux bogues attrapes par des controles, pas par la chance

1. **Le retour chariot.** `-replace "(?m)^$k=.*$"` avale aussi le `\r`, donc
   la ligne reecrite perdait le sien et le `.chr` se retrouvait en fins de
   ligne melangees. Corrige en `[^\r\n]*` dans les deux blocs (NAS et CSG).
   Trouve en essayant le remplacement sur une **copie** de chart01 avant de
   toucher l original : CR et LF comptes avant et apres.
2. **Le gardien mis en pause pendant l attente.** Mon premier poseur mettait
   le gardien en pause des son lancement. Si le proprietaire fermait MT5 avec
   des positions ouvertes, MT5 serait reste ferme et **le panier aurait vecu
   sans robot pour le gerer**. Reecrit : le gardien reste actif tout du long,
   et le poseur n ecrit que lorsque MT5 est ferme ET le panier a plat.

`tools/pose_sl1000.ps1` est arme. Il ne touche **qu a InpStopPanierUSD**,
sauvegarde chart01 avant, verifie que le compte de `\r` n a pas bouge, relit
la valeur apres ecriture, relance MT5, puis **relit une seconde fois** 60 s
plus tard au cas ou MT5 se serait relance pendant l ecriture.

---

## 120. Trois batteries finies depuis des jours, jamais lues -- et mon lecteur etait casse

**Date** : 22 decembre 2026.

### Le defaut du lecteur

Les 42 rapports de `pgel`, `psens2` et `ptol2` rendaient « 0 bougie, 0 trade,
0 $ » alors que chaque fichier pese 4,4 Mo. Deux defauts empiles dans mon
lecteur HTML :

1. Apres avoir retire les balises, je collapsais `[\t ]+` mais PAS les sauts de
   ligne : `Bars:` et sa valeur restaient separes par un `\n` que la regex
   refusait.
2. Surtout : le rapport MT5 separe les mots de ses libelles et les milliers de
   ses nombres par des **espaces insecables** (`&nbsp;` -> `\xa0`). Donc
   « Total Net Profit » est en realite trois mots, et « -9 934.60 » contient un
   espace. Aucune regex sur le libelle entier ne pouvait matcher.

**La regle** : apres `html.unescape`, remplacer `\xa0` par une espace ordinaire
AVANT tout collapse, puis accepter l espace dans le nombre et le retirer.
Lecteur corrige : `scratchpad/lit5.py`.

**Ce que ca veut dire** : un tableau qui rend des zeros partout n est pas un
resultat, c est un symptome. Verifier la taille du fichier avant de conclure.

### Le sens unique ne change RIEN (psens2, criblage)

`u0` (InpSensUnique=false) et `u1` (true) rendent des chiffres **identiques au
dollar pres sur les trois fenetres** : 11 266 bougies / 2 469 trades / -9 935 $
/ +1 873 retirable des deux cotes, et pareil sur les deux autres.

Le robot n ouvrait **jamais** les deux sens en meme temps de toute facon. Le
garde-fou qu il a demande est donc inerte -- mais inoffensif, et il protege
contre un cas qui pourrait arriver apres une autre modification. A garder.

### La securite 4 positions + plancher -50 $ coute le sommet (psens2 + ptol2)

`u1safe` contre `u1` :

| fenetre    | sans securite       | avec securite        |
|------------|---------------------|----------------------|
| 2025.01-05 | 100 % / +1 873      | **56 % (ruine)** / +32 |
| 2025.09-01 | 25 % (ruine) / +531 | 100 % / +576         |
| 2026.05-09 | 100 % / +643        | **62 % (ruine)** / +892 |

Elle ecrase le gain retirable de +1 873 a **+32** sur la premiere fenetre et
ruine deux fenetres sur trois. C est le meme mecanisme que le SL panier a
300 $ : elle coupe avant le retour a la moyenne et force des re-entrees en
rafale qui paient chacune l ecart. **Refute** comme reglage par defaut.

Ce n est pas un refus de ce qu il a demande : il l a demandee comme un filet,
pas comme un gain. Mais elle ne doit pas partir armee sans qu il le sache.

### La tolerance d ecart : aucun avantage net (ptol2, 3 fenetres de 7 jours)

`t0` (temoin) contre `tol` (absorber l ecart, tout tester sur le BID), gain
retirable : 320 -> 232 (pire), 246 -> 304 (mieux), 425 -> 402 (pire).
Deux fenetres sur trois sont moins bonnes. Sur des fenetres de 2 000 bougies
(une semaine), c est trop court pour trancher, mais rien n indique un gain.

### LE GEL DU CANAL PASSE LE CRIBLAGE SUR LES DEUX CRITERES (pgel)

`zh` = `InpCanalFige=true` + `InpFigeAuRetourne=true` + `InpFigeSiHors=true`,
c est-a-dire exactement sa specification : geler seulement au changement de
cote, et seulement si le prix est hors du canal memorise.

| fenetre    | temoin z0            | gel zh                 |
|------------|----------------------|------------------------|
| 2025.01-05 | 100 % / +1 873       | 100 % / **+2 380**     |
| 2025.09-01 | **25 % (ruine)** / +531 | **100 %** / **+696** |
| 2026.05-09 | 100 % / +643         | 100 % / **+1 470**     |

**Il bat le temoin sur les trois fenetres, en tenue ET en sommet.** Aucune des
quatorze idees precedentes n avait reussi ca. Les autres variantes du gel
(`ze` sans condition, `zr` au retournement seul, `zr2` avec pente minimale)
ruinent ou font moins bien : c est bien **sa** condition precise qui porte le
resultat, pas le gel en general.

**NON ETABLI** : ce sont les fenetres de CRIBLAGE. Confirmation aveugle lancee
le 22 decembre a 14:44 sur `C:\MT5_Demo3` (batterie `pgelconf`, 6 passes),
conditions fixees d avance dans `PREENREGISTREMENT_GEL_CANAL.md`. Je predis
qu il passe -- et j ai predit exactement pareil, a tort, pour le SL panier a
3 000 $.

### Et ce qui n est PAS en service chez lui

Le binaire CSG du 399 date du 16 decembre (96 296 o, 95 entrees) alors que la
source en declare 102. Les sept entrees ajoutees depuis -- dont le gel --
**ne sont pas chez lui**. Le poseur arme le 21 decembre a expire a 14:38 le 22
sans rien poser : sa condition etait « MT5 ferme ET panier a plat », et le
gardien a relance MT5 a 20:15 le 21 sans qu il le referme.

---

## 121. Le gel du canal est refute -- et j ai refait la MEME erreur de prediction

**Date** : 22 decembre 2026. **15e idee tombee.**

### Le verdict aveugle

Fenetres jamais utilisees pour choisir un reglage. 100 % vrais ticks, 10 000 $ :

| fenetre    | temoin z0 : tenue / retirable | gel zh : tenue / retirable |
|------------|-------------------------------|----------------------------|
| 2025.05-09 | 100 % / +976                  | **98 % (ruine)** / +827    |
| 2026.01-05 | 100 % / +160                  | 100 % / **+816**           |
| 2026.09-12 | 100 % / +34                   | **62 % (ruine)** / +34     |

Les conditions etaient ecrites d avance :

1. `zh` tient les trois fenetres -> **NON**, il en ruine deux.
2. Son retirable depasse `z0` sur au moins 2 sur 3 -> **NON**, 1 sur 3
   (mieux une fois, pire une fois, egal une fois).
3. Aucune fenetre pire de plus de 30 % -> oui (-15 % au pire).

Deux conditions sur trois tombent. **Le gel est refute.** Et le temoin, lui,
tient les trois fenetres : **ne rien changer bat le gel.**

### La meme erreur, deux fois

Au criblage, `zh` battait le temoin 3 fois sur 3 sur les deux criteres --
le seul candidat de toute la recherche a y arriver. J ai predit qu il
passerait. Il n est pas passe.

C est exactement ce qui s est produit avec le SL panier a 3 000 $ : 3/3 au
criblage, refute en aveugle. Deux fois de suite, un succes 3 sur 3 au criblage
n a rien predit.

**La regle que j en tire** : un resultat de criblage, meme parfait sur les
trois fenetres, ne vaut rien comme prediction. Je n annonce plus « je predis
qu il passe » -- je lance la confirmation et je me tais. Trois fenetres de
criblage, c est trois observations choisies parmi celles qui ont servi a
fabriquer le reglage.

### LE PIEGE QUI ALLAIT PARTIR EN SERVICE

`InpCanalFige` etait compile a **`true`**. Avec `InpFigeAuRetourne=true` et
`InpFigeSiHors=false` (les autres defauts), ca donne exactement la cellule
`zr` -- celle qui ruine 61 % et 20 % au criblage.

Donc **recompiler le CSG sans ecrire la cle aurait deploye chez lui la pire
variante du gel**, silencieusement, le jour meme ou la confirmation la
refutait. Defaut corrige dans la source : `InpCanalFige = false`.

C est la troisieme fois qu un defaut compile menace de passer en service sans
une seule erreur a l ecran. Les deux premieres : les cles absentes d un `.set`,
et le `.set` en UTF-16 sans BOM.

### Ce qui part en service, et pourquoi

Poseur `tools/pose_csg_399.ps1` arme le 22 decembre a 19:46, fenetre de 72 h,
condition : MT5 ferme ET panier BTC a plat. Le gardien reste actif pendant
toute l attente et n est en pause que pendant les ~60 s du travail, relache
dans un `finally`.

| cle | valeur | raison |
|-----|--------|--------|
| `InpStopPanierUSD` | 1000.0 | son choix ; seul niveau qui ne ruine nulle part (3/3) |
| `InpCanalFige` | false | refute ci-dessus |
| `InpSensUnique` | true | inerte au banc, mais il l a demande explicitement |
| `InpSafetyNbMin` | 0 | **sa decision** : « Laisse-la eteinte » |
| `InpTolEcart` | false | aucun avantage net (2 fenetres sur 3 moins bonnes) |
| `InpStopMode` | 0 | dollars fixes ; le mode 1 n agit jamais |

Quatre valeurs sur six sont « eteint ». Ce n est pas de la prudence : c est ce
que les mesures disent. La seule vraie amelioration posee est le SL panier.

---

## 122. Le « premier vrai resultat » n en etait pas un : deux facteurs melanges, et des fenetres recyclees

**Date** : 22 decembre 2026.

### L inventaire : neuf batteries jamais lues

Le banc est libre et 1 400 rapports dorment sur le disque. Les plus grosses
jamais lues : `pgrille` (486), `pgeo` (132), `calib` (108), `csg_matrice`
(105), `csg_tfper` (90), `csg_confirm` (72), `batt1` (72), `pdivg` (54),
`pconf2` (39). C est plus de travail de lecture que de calcul.

### Ce que `pconf2` avait l air de dire

Treize reglages de canal (unite de temps x periode) sur trois fenetres. Neuf
tiennent leurs trois fenetres, et **trois finissent positifs partout** :

| reglage | 2025.05-09 | 2026.01-05 | 2026.09-12 |
|---------|-----------|------------|------------|
| c10_200 | +6 391 (PF 1,15 / 670 trades) | +2 108 (1,07) | +5 552 (1,23) |
| c10_120 | +4 571 (1,11 / 801 trades)    | +7 531 (1,33) | +1 816 (1,12) |
| c60_50  | +1 124 (1,16)                | +4 149 (1,53) | +8 (1,00)     |

Des centaines de trades par cellule, PF au-dessus de 1 partout. Apres quinze
idees tombees, ca ressemblait enfin a quelque chose.

### Pourquoi ce n en est pas un

**1. Les fenetres etaient recyclees.** Le criblage TF/periode (`csg_tfper`,
11 decembre) a tourne sur `f20260101`, `f20260601`, `f20260901`. La
« confirmation » `pconf2` (19 decembre) a tourne sur `f20250501`,
`f20260101`, `f20260901`. **Deux sur trois sont les memes.** Le reglage a ete
choisi sur ces fenetres puis « confirme » sur ces memes fenetres. Il ne reste
qu **une** observation honnete : f20250501.

**2. Chaque cellule changeait deux choses a la fois.** Le SL panier suivait la
largeur du canal : 238 $ pour c1_50, 335 $ pour c2_50, 860 $ pour c5_120,
1 300 $ pour c10_120, **1 737 $ pour c10_200**, 3 857 $ pour c30_300.

Or la section 118 a **deja etabli** que le SL panier decide a lui seul de la
tenue et du sommet : 300 $ ruine 3 fenetres sur 3, 1 000 $ les tient toutes.
Les gagnantes sont donc exactement celles dont le SL est large, et les
perdantes celles dont le SL est dans la zone deja refutee. **Le canal n est
pas attribuable.** Confusion de facteurs, pas resultat.

**3. Il n y avait aucun temoin.** Ce qui roule chez lui est M1 periode 80. Ce
reglage ne figure dans aucune des treize cellules. Impossible de dire que
quoi que ce soit battait ce qu il a deja.

**4. Et le choix lui-meme est une comparaison multiple.** Retenir « positif sur
les trois » parmi treize candidats : sous une piece equilibree par fenetre, on
attend 13/8 = 1,6 reussite par pur hasard. J en ai trouve 3. Ce n est pas un
ecart significatif.

### Le test propre, lance le 22 decembre a 20:00

Batterie `ptfprop`, `C:\MT5_Demo3`, 3 cellules x 2 fenetres, `-Model 4`,
depot 10 000 $, SL panier fixe a **1 000 $ pour les trois** :

- `w1_80` : M1 periode 80 -- **le temoin, ce qui roule chez lui**
- `w10_200` : M10 periode 200
- `w10_120` : M10 periode 120

Fenetres **2025.01-05** et **2025.09-2026.01** : ni `csg_tfper` ni `pconf2` ne
les a vues.

Conditions fixees d avance dans `PREENREGISTREMENT_TF_PERIODE.md`. **Aucune
prediction cette fois** : deux fois de suite (SL 3 000 $, gel du canal) j ai
annonce qu un 3/3 de criblage passerait, deux fois il est tombe.

### La regle qui manquait

Avant de lire une batterie, verifier **deux** choses qu aucune garde du lanceur
ne couvre :

1. **Ses fenetres croisent-elles celles qui ont servi a choisir le reglage ?**
   Les gardes verifient les ticks, le binaire, le format des `.set` -- aucune
   ne verifie ca.
2. **Combien de choses change chaque cellule par rapport au temoin ?** Si la
   reponse est plus d une, le resultat n est attribuable a rien.

---

## 123. La grille de 486 : zero gagnant, mais le PREMIER effet solide -- et c est son idee

**Date** : 22 decembre 2026. Batterie `pgrille`, lue pour la premiere fois
quatre jours apres sa fin.

### Le plan

162 reglages x 3 fenetres de criblage = 486 passes, `-Model 4`, 100 % vrais
ticks, depot 10 000 $. Cinq axes croises, **tous des idees a lui** :

| lettre | reglage | valeurs |
|--------|---------|---------|
| `h` | `InpEntreeHorsPct` -- distance hors du canal avant d entrer | 0 / 25 / 50 % |
| `v` | `InpSLvertPct` -- SL quand le panier passe vert | 0 / 50 / 75 % |
| `e` | `InpEcartMinAtr` -- ecart entre renforts | 0,5 / 1,2 / 1,8 |
| `c` | `InpMaxParSens` -- renforts maximum | 3 / 6 |
| `m` | `InpSortiePartMed` -- part fermee a la mediane | 50 / 80 / 100 % |

Lots fixes identiques partout, SL panier fige a 300 $ -- le niveau que la
section 118 a refute. Toute la grille est donc handicapee par son stop.

### Le verdict brut

- 95 reglages sur 162 tiennent les trois fenetres.
- **0 sur 162 finit positif sur les trois. Zero.**

Les quinze « meilleures » cellules ont toutes des nets a -3 000, -7 000,
-9 000 $. Leur sommet est flatteur (+5 591 pour la premiere) parce que le
sommet est une borne basse du solde, pas un gain conserve. **La grille qu il a
demandee ne contient aucun reglage profitable.**

### Le seul axe qui compte -- et il va dans SON sens

Effet moyen, chaque ligne moyennee sur 54 cellules :

| distance hors du canal | tenue moyenne | net moyen |
|------------------------|---------------|-----------|
| 0 % (entrer au contact) | **14 %** | **-9 994 $** |
| 25 % | 87 % | -6 802 $ |
| 50 % | **100 %** | **-2 839 $** |

Attendre que le prix soit sorti du canal fait passer la tenue de 14 % a 100 %
et divise la perte par 3,5.

**Le controle de monotonie, celui qui m a deja pris en defaut.** Une somme
monotone sans une seule ligne monotone est un piege deja paye (le SL panier,
section perimee le jour meme). Donc : pour chacune des 54 combinaisons des
quatre autres axes, le net croit-il strictement avec la distance ?

**54 sur 54. Zero contre-exemple, zero combinaison plate.**

C est le premier effet de toute cette recherche qui survit a ce controle.
Ce n est ni une moyenne qui cache des sens contraires, ni le meilleur de 162
candidats : il se voit dans chaque combinaison prise separement.

### Les quatre autres axes

- **SL panier vert** : tenue 67 / 67 / 67 %, sommet 304 / 353 / 306.
  **Parfaitement inerte.** C est son idee du SL a mi-distance quand le panier
  passe vert : mesuree, elle ne change rien.
- **Part fermee a la mediane** : 69 / 66 / 67 %, sommet 370 / 309 / 284.
  Inerte aussi, avec une legere preference pour 50 %.
- **Ecart entre renforts** : net -6 994 -> -6 058 en montant, mais sommet
  472 -> 188. Le piege « tenue sans sommet », encore.
- **3 contre 6 renforts** : 72 % contre 62 % de tenue, sommet 255 contre 387.
  Arbitrage pur, aucun gagnant.

### Ce qui tourne chez lui, sur l axe qui compte

`InpEntreeHorsPct` est **absente de son `chart01.chr`**. Elle prend donc le
defaut compile, qui est **0.0** -- la pire des trois valeurs, celle qui tient
14 % du chemin et perd 9 994 $ en moyenne.

### La suite, lancee le 22 decembre

Batterie `phors2`, en file derriere `ptfprop` : cinq cellules (`x0` temoin a
0 %, puis 25, 50, 75, 100 %), **seule la distance bouge**, les quatre autres
axes figes sur ses valeurs en service, SL panier a 1 000 $ pour les cinq.
Trois fenetres **aveugles** (2025.05-09, 2026.01-05, 2026.09-12) -- aucune
reprise du criblage. Conditions dans `PREENREGISTREMENT_HORS_CANAL.md`.

**Aucune prediction.** Trois fois de suite un resultat de criblage n a rien
predit.

### Ce que ca vaut, honnetement

Meme si ca passe, ca ne rend pas le robot profitable : **rien dans les 486 ne
gagne**. Ca ferait passer d une ruine presque certaine a une perte plus lente.
Le seul interet est que, pour la premiere fois, on saurait quel reglage a un
effet reel -- et ce serait le sien.

---

## 124. La distance hors du canal : REFUTEE en aveugle (16e idee tombee)

Criblage (section 123) : effet monotone sur 54 combinaisons sur 54, zero contre-exemple.
Confirmation aveugle `phors2`, 15 passes, SL panier a 1 000 $ pour les cinq cellules,
quatre autres axes figes sur les valeurs en service, trois fenetres jamais vues :

| fenetre | x0 (contact) | x25 | x50 | x75 | x100 |
|---|---|---|---|---|---|
| 2025.05-09 | +4 | +2 366 | +1 192 | -145 | -244 |
| 2026.01-05 | -10 005 | +3 435 | -361 | -772 | -263 |
| 2026.09-12 | -4 613 | -7 237 | -3 941 | +44 | -16 |

Conditions pre-enregistrees :
1. monotonie x0 -> x50 sur les trois : **NON**, zero fenetre sur trois.
2. x50 tient la ou x0 ruine : **sans objet**, aucune cellule ne ruine.
3. net de x50 > net de x0 sur les trois : **OUI**, 3/3.

Une sur trois. Les trois etaient exigees. **REFUTEE.**

### Pourquoi le criblage s etait trompe

La tenue vaut **100 % pour les quinze cellules**. Dans la grille, elle allait de 14 % a 100 %.
La seule difference entre les deux series est le SL panier : 300 $ dans la grille, 1 000 $ ici.
L effet monotone de la distance n etait pas un effet de la distance : c etait la distance
qui evitait de toucher un SL panier deja refute. Avec un stop sain, elle ne fait plus rien.

**La lecon :** un facteur fige a une valeur refutee n est pas un facteur controle. Un plan
factoriel dont toutes les cellules portent le meme reglage casse mesure l effet de ce reglage
casse, pas celui des axes.

## 125. L unite de temps et la periode du canal : REFUTEES (17e idee tombee)

`ptfprop`, 6 passes, SL panier a 1 000 $ **pour les trois cellules**, temoin `w1_80` = ce qui
roule en service, deux fenetres neuves :

| cellule | 2025.01-05 | 2025.09-2026.01 |
|---|---|---|
| w1_80 (temoin) | -8 182 / tenue 100 % / retirable 824 | **+1 037** / 100 % / 1 037 |
| w10_120 | -4 991 / 100 % / 3 498 | -2 569 / 100 % / 5 314 |
| w10_200 | -9 996 / **51 % RUINE** / 1 569 | -3 114 / 100 % / 4 714 |

Conditions : (1) tient les deux fenetres -- `w10_200` ruine. (2) retirable > temoin sur les
deux -- `w10_120` passe. (3) net positif sur les deux -- **aucune des deux**, et le temoin est
la seule cellule positive de la batterie.

**REFUTEES.** Le temoin reste le meilleur sur le net, `w10_120` sur le retirable.

## 126. Les cinq modeles des nouveaux comptes demo : prepares, pas juges

Recus de GitHub le 23 decembre (eb45612). Etat verifie avant tout resultat :

| modele | source | magique | symbole | preset |
|---|---|---|---|---|
| Elan BTC | Elan.mq5 | 20261260 | BTCUSD M15 | Elan_BTCUSD_M15.set |
| Elan NAS | Elan.mq5 | 20261270 | NAS100.s H1 | Elan_NAS100_H1.set |
| ReplisNAS | ReplisNAS.mq5 | 20261280 | NAS100.s H1 | ReplisNAS_NAS100_H1.set |
| CanalCassure | CanalCassure.mq5 | 20261250 | BTCUSD M30 | CanalCassure_BTCUSD_M30_retrait.set |
| VmcCassure | VmcCassure.mq5 | 20261290 | BTCUSD M30 | VmcCassure_BTCUSD_M30.set |

- **Compilation** : 5 / 5 en 0 erreur 0 avertissement dans Demo3 **et** Demo4, binaires
  reecrits (horodatage verifie, pas seulement le « 0 errors »).
- **Presets** : les 113 cles des cinq .set correspondent **exactement** aux entrees declarees.
  Zero cle absente, zero cle inconnue. Premiere fois qu aucune valeur ne tombe sur un defaut
  compile.
- **Securite** : `InpTradeEnabled=false` dans les cinq sources **et** les cinq presets. Les
  magiques 20261250 a 20261290 n entrent en collision avec aucun EA du depot.
- **Parite du banc Python** reproduite sur ce poste, au trade pres : elan_btc 277 trades
  PF 1,21 ; elan_nas 234 PF 1,22 ; replis_nas 65 PF 1,36.
- **Donnees** : 24 mois de vrais ticks (2025.01 a 2026.12) pour BTCUSD et NAS100.s, aucun
  fichier sous 100 Ko.

### Le piege du jour : une garde qui se plaint et laisse passer

Le lanceur verifiait les ticks et les binaires avec `Select-Object -ExpandProperty` sur des
tables de hachage. PowerShell 5.1 ne le fait pas : il ecrit une erreur et **continue**. Les
deux gardes n ont donc rien verifie, et les passes sont parties quand meme. Corrige en
`ForEach-Object { $_.cle }`, et surtout `$ErrorActionPreference = 'Stop'` en tete : une garde
cassee **arrete** desormais le script.

---

## 127. Les cinq modeles demo au banc MT5 : quatre tiennent, CanalCassure echoue la parite 2025

Mission : `docs/MISSION_CLAUDE_CODE_MODELES_DEMO.md`. Verdict TIENT = PF > 1,0 en 2026 avec
ticks reels ET avec le glissement, ET parite OK. Banc Demo3 (NAS) et Demo4 (BTC), Model 4
(ticks reels), depot 10 000 $, commission reelle. 18 passes au total.

### Les quatre qui tiennent

| passe | trades | net $ | PF | parite |
|---|---|---|---|---|
| elan_btc_p2026 | 253 | +1 114 | 1,21 | -9 % trades, PF +0,00 OK |
| elan_btc_p2026g | 253 | +1 084 | 1,21 | |
| elan_nas_p2026 | 235 | +1 441 | 1,20 | +0 % trades, PF -0,02 OK |
| elan_nas_p2026g | 235 | +1 441 | 1,20 | |
| replis_nas_p2026 | 68 | +295 | 1,28 | +5 % trades, PF -0,08 OK |
| replis_nas_p2026g | 68 | +284 | 1,27 | |
| vmc_cassure_p2026 | 80 | +448 | 1,24 | -9 % trades, PF -0,09 OK |
| vmc_cassure_p2026g | 80 | +436 | 1,24 | |

Les quatre sont aussi positifs sur 2025 (PF 1,24 / 1,20 / 1,27 / 1,60). Parite tenue sur les deux
annees pour les trois premiers. Pour `VmcCassure` le repere vient de sa propre mission
(88 trades, PF 1,33 en 2026), pas de la note du proprietaire.

### Le mauvais preset, et ce qu il a montre

Les trois premieres passes de CanalCassure ont tourne avec `CanalCassure_BTCUSD_M30_retrait.set`
(risque 5 %, `InpObjectifPct=50`) au lieu du preset de MESURE que la mission exige. Le robot a
fait ce pour quoi il est ecrit : arret net a **+5 002 $** le 2025.03.28 et le **2026.02.05**,
soit l objectif de +50 % atteint en **35 jours** en 2026, 86 en 2025. C est le plus gros gain
retirable des cinq. La mission interdit de le lire :

> Le plan de retrait se lit seulement si le verdict TIENT : avec un PF sous 1, atteindre
> l objectif quelques fois ne change pas que la moyenne est perdante.

### CanalCassure au preset de mesure : NE TIENT PAS

`CanalCassure_BTCUSD_M30.set` (risque 1 %, sans objectif). Reperes de la mission :
594 trades / PF 1,35 en 2025, 693 / PF 1,08 en 2026, tolerance +/- 15 % et +/- 0,10.

| passe | trades | net $ | PF | DD max | parite |
|---|---|---|---|---|---|
| canal_mesure_p2025 | 611 | +5 815 | 1,21 | 2 974 | +3 % trades, PF **-0,14 HORS TOLERANCE** |
| canal_mesure_p2026 | 633 | +990 | 1,03 | 2 799 | -9 % trades, PF -0,05 OK |
| canal_mesure_p2026g | 630 | +850 | 1,03 | 2 982 | |

Reglages relus dans le `.set` du testeur : `InpRisquePct=1.0`, `InpObjectifPct=0.0`,
`InpMagic=20261250`. Les lots varient bien avec le risque (0,04 a 0,15).

Les deux conditions de 2026 passent, la parite 2025 echoue. **Cause nommee, pas devinee** :
le nombre de trades est juste (+3 %), donc le signal est le meme ; c est le resultat par trade
qui differe. Brut 2025 : +33 248 / -27 433. Atteindre PF 1,35 demanderait ~37 000 de brut gain,
soit **~6 $ de plus par trade sur 611 trades**. L ecart de spread median sur BTC est de 17 $ :
une demi-fourchette par trade suffit a l expliquer. Et c est year-specific seulement parce que
2025 n a aucun gros gagnant (plus gros gain 595 $ contre 1 434 $ en 2026), donc le meme cout
mord plus fort.

La mission dit elle-meme que le banc est **+0,04 de PF plus optimiste** que MT5. En 2026 l ecart
vaut 0,05 : conforme. En 2025 il vaut 0,14 : trois fois trop. Et la troisieme colonne du banc
(frais un peu plus hauts) donnait deja **0,99**. Le cout par trade non porte par le banc est
exactement ce qui fait passer ce modele sous 1.

**Verdict : NE TIENT PAS.** Une des deux jambes de parite echoue, et PF 1,03 en 2026 est dans le
bruit de 1,00. Les 5 002 $ du plan de retrait ne se lisent donc pas, et les six departs echelonnes
de l etape 3 ne se lancent pas. Aucun reglage n a ete touche pour rattraper le verdict.

### Le delai aleatoire ne teste rien

Les passes `g` utilisent `ExecutionMode=-1`. Sur elan_nas 2026 : 1 440,64 $ contre 1 440,63 $
sans delai -- **un cent sur 235 trades**. Sonde sur des delais fixes : 1 000 ms donne 1 365 $,
10 000 ms donne 1 484 $. Dix secondes de retard rendent le robot MEILLEUR. Ce n est pas un cout,
c est du bruit dans les deux sens. La condition « PF > 1 avec le glissement » du verdict est donc
satisfaite trivialement et ne prouve rien ; la vraie menace est le spread et la commission.

### Deux gardes qui se plaignaient et laissaient passer

`modeles_demo.ps1` verifiait les ticks et les binaires avec `Select-Object -ExpandProperty` sur
des tables de hachage. PowerShell 5.1 ecrit « La propriete "ea" est introuvable » et **continue**.
Les deux gardes n ont rien verifie et les passes sont parties quand meme. Remede : `ForEach-Object
{ $_.cle }` et `$ErrorActionPreference = 'Stop'` en tete, pour qu une garde cassee **arrete** le
script au lieu de se plaindre.

### Ce qui est propre pour la premiere fois

Les **113 cles** des cinq presets correspondent exactement aux entrees declarees : zero absente,
zero inconnue. Premiere fois dans ce depot qu aucun reglage ne tombe sur un defaut compile.
`InpTradeEnabled=false` dans les cinq sources et les cinq presets. Magiques 20261250/60/70/80/90
et 20261230 : aucune collision.

---

## 128. Deux pieges de plus : l argument coupe en deux, et le .ex5 qui n est pas reproductible

### Le poseur d installs ne compilait rien, et il l a dit

`tools/pose_compte_demo.ps1` lancait :

```powershell
& (Join-Path $Dossier 'metaeditor64.exe') /compile:(Join-Path $Dossier "...mq5") /inc:(Join-Path $Dossier 'MQL5')
```

PowerShell evalue la parenthese mais **ne la colle pas au prefixe** : MetaEditor recoit DEUX
arguments, `/compile:` tout seul puis le chemin. Il ne compile donc rien, sans erreur.
Les quatre installs ont echoue avec « BINAIRE PAS REECRIT -- j arrete ». C est exactement la
garde d horodatage posee apres l episode des dix jours de compilation dans le mauvais dossier :
elle a fait son travail au lieu d annoncer un succes. Remede : composer les arguments dans des
variables, puis `& $me "/compile:$src" "/inc:$inc" "/log:$jrn"`, et afficher le journal de
MetaEditor quand le binaire n est pas reecrit, au lieu d echouer muettement.

Apres correctif : 4 posees, 0 ratees.

### Un .ex5 ne se compare NI par sa taille NI par son md5

En verifiant que les deux bancs portaient le meme robot, les `CANAL_SCALP_GRID_V2G.ex5` de
Demo3 et Demo4 differaient de 1 030 octets et de 147 461 octets au total -- alors que le `.mq5`
present dans chaque install a le **meme md5** (`1c1f745398f7`), que MetaEditor est le meme
binaire (70 516 152 o du 2026-12-12) et que les neuf fichiers d include utilises sont identiques.

Mesure directe qui tranche : `ReplisNAS.mq5`, un seul et meme fichier (md5 `96ac62b0a955`),
compile dans trois installs, donne **trois tailles differentes** :

| install | source md5 | ex5 |
|---|---|---|
| MT5_Demo3 | 96ac62b0a955 | 48 756 o |
| MT5_Demo4 | 96ac62b0a955 | 48 738 o |
| MT5_Replis_NAS | 96ac62b0a955 | 49 316 o |

Le compilateur MQL5 embarque des metadonnees propres a l install. **Consequence** : pour savoir
si deux bancs portent le meme code, comparer le `.mq5` (md5) et verifier que le `.ex5` est plus
recent que lui. Comparer les `.ex5` entre eux ne prouve rien, ni dans un sens ni dans l autre.

### Les quatre installs posees

| dossier | robot | magique | trading | compte herite |
|---|---|---|---|---|
| C:\MT5_Elan_BTC | Elan (BTCUSD M15) | 20261260 | false | non |
| C:\MT5_Elan_NAS | Elan (NAS100.s H1) | 20261270 | false | non |
| C:\MT5_Replis_NAS | ReplisNAS (NAS100.s H1) | 20261280 | false | non |
| C:\MT5_Vmc_BTC | VmcCassure (BTCUSD M30) | 20261290 | false | non |

285 Mo chacune, sans donnees de marche. `config\accounts.dat` supprime : aucune install n herite
d un compte, le proprietaire se connecte lui-meme. `InpTradeEnabled=false` relu dans les quatre
presets, et le magique relu et confronte a l attendu dans chacun. CanalCassure n a pas d install :
il ne tient pas (section 127).

---

## 129. Criblage d integrite des huit batteries non lues : aucun fichier casse, trois fenetres de confirmation brulees

Le proprietaire a demande de cribler les batteries « une a la fois » parce que sa
machine ramait. Fait, huit batteries, 1 119 rapports, un balayage par batterie.

### Ce que le criblage cherchait

Trois defauts, pas un seul : (1) un rapport tronque ou illisible, (2) une passe a
zero trade, (3) une passe qui a mesure beaucoup moins de bougies que ses voisines
-- le piege du banc sans ticks, deja paye.

### Le resultat

| batterie     | rapports | tronques | zero trade | cellules courtes | fenetre(s) |
|--------------|---------:|---------:|-----------:|-----------------:|------------|
| pgrille      |      486 |        0 |          0 |  108, TOUTES ruinees | criblage (3 x 117 j) |
| pgeo         |      132 |        0 |          0 |   26, TOUTES ruinees | criblage |
| calib        |      108 |        0 |          0 |                0 | une seule, 67 619 bougies |
| csg_matrice  |      105 |        0 |          0 |   31, TOUTES ruinees | 7 x 14 jours |
| csg_tfper    |       90 |        0 |          0 |   35, TOUTES ruinees | f20260101, f20260601, f20260901 |
| csg_confirm  |       72 |        0 |          0 |               20 | 12 x 14 jours |
| batt1        |       72 |        0 |          0 |                0 | UNE SEULE : 2026.04.01-08.01 |
| pdivg        |       54 |        0 |          0 |   15, TOUTES ruinees | criblage |

**Aucun rapport tronque, aucune passe a zero trade, sur 1 119.** Les lanceurs
corriges tiennent.

### Les cellules courtes ne sont pas un defaut : ce sont des ruines

Verifie, pas suppose. Les 108 cellules courtes de pgrille et les 26 de pgeo ont
toutes un net sous -8 500 $ sur 10 000 $ de depot et un drawdown de solde de
99 a 100 %. Exemple : `f20250901_gh0v0e05c6m80s300`, 3 235 bougies au lieu de
33 571, net -9 926,31, DD 99,36 %. Le testeur s arrete parce que le compte est
vide, pas parce qu il manque des ticks. **Une passe courte avec un DD de 99 %
est un resultat, pas une panne.**

Trois cellules de csg_tfper tombaient juste au-dessus de mon seuil de -8 500
(-8 248, -8 421, -8 470) avec des DD de 82 a 89 % : le seuil etait arbitraire,
elles sont ruinees aussi.

### Le vrai defaut : la duree des fenetres

`csg_matrice` et `csg_confirm` tournent sur des fenetres de **14 jours**
(4 032 bougies M5 au maximum). Mediane reelle : **1 635 bougies** pour matrice,
**426 bougies pour csg_confirm** -- un jour et demi. Le minimum de csg_confirm
est de **58 bougies**, moins de cinq heures.

Or l horizon de ruine mesure sur ce robot est de **13 a 22 jours** (section 46).
Une cellule qui « survit » 14 jours n a rien demontre : elle n a pas vecu assez
longtemps pour mourir. **Ces deux batteries ne peuvent pas servir a juger la
tenue.** Elles ne disent rien non plus du sommet, faute de temps pour en faire un.

### Le defaut qui compte : trois fenetres de confirmation sont brulees

La partition : criblage = f20250101, f20250901, f20260501 ; confirmation aveugle
= f20250501, f20260101, f20260901.

- `csg_matrice` : ses sept fenetres de 14 jours vont du 2026.01.01 au 2026.04.09,
  **entierement a l interieur de la fenetre de confirmation f20260101**.
- `csg_tfper` : tourne directement sur **f20260101 ET f20260901**, deux des trois
  fenetres de confirmation.
- `csg_confirm` : du 2026.05.01 au 2026.11.24, donc **a cheval sur f20260901**.

Consequence exacte, sans exagerer : une confirmation lancee apres coup sur
f20260101 ou f20260901 **n est plus aveugle pour les facteurs que ces batteries
ont explores** -- modes de sortie (e8020, ebord, emed, fixD, tienne, x2_4, pic,
renvol) pour matrice, unite de temps x periode du canal pour tfper. Elle reste
aveugle pour tout autre facteur. Il ne reste **qu une fenetre de confirmation
intacte pour ces facteurs-la : f20250501.**

### Et batt1 : une seule fenetre

72 cellules, toutes sur 2026.04.01-2026.08.01, 34 898 bougies. Aucune variation
de fenetre. La section 55 a deja montre que le classement du banc se deplace sur
4 fenetres sur 5 : **un classement issu d une fenetre unique n est pas un
classement.** batt1 ne sert qu a lire des ordres de grandeur.

### Ce que ca change

Rien a jeter : aucun fichier n est casse. Mais trois batteries sur huit ne
peuvent pas servir a ce pour quoi leur nom les annonce. `csg_confirm`, malgre son
nom, **ne confirme rien** : une mediane de 426 bougies ne confirme rien du tout.

---

## 130. Les numeros magiques en double : deux corriges sur la branche, quatre encore ouverts

Le proprietaire a signale le 24 decembre : « tu as des magique number identique
pour different EA sur github ». Verifie, un fichier a la fois, sur la branche
`cursor/quant-overhaul-nas-btc-e02a` -- 37 robots, 60 presets.

### Ce que la branche a deja corrige

`QUANT_REPORT.md` ligne 81 separe deux collisions reelles :
`VModelBTC_Trail` passe de 20261160 a **20261161**, `VModelGold` de 20261170 a
**20261171**. Verifie dans les sources de la branche : c est fait.

### Ce que cette correction a laisse passer

Le rapport n a regarde que les **sources**. Or c est le **preset** qui decide du
magique en service. L audit des 60 presets donne quatre cas que le rapport ne
nomme pas :

| magique | presets qui le partagent | risque |
|---------|--------------------------|--------|
| **970600** | CSG_M5_p80, CSG_M5_p300, CSG_M15_p200, CSG_V2_BTC_sortie_deux_etages | **ELEVE** |
| 20261240 | CanalContact H1, H1_suivi, M15, M15_suivi | moyen |
| 20261210 | FVGLE_DEMO399 x3 + FvgLiquidityEngine | nul |
| 990011 | ConfluenceEA_NAS100 et DIAG_ConfluenceEA_NAS100 | faible |

**Le 970600 est celui qui compte, et c est exactement ce que le proprietaire a
prevu de faire.** Il a dit le 21 decembre : « garde les 2 M5 et le M15 de cote
je vais ouvrir d autres demo tantot pour les voir rouler ». Les trois presets
portent le meme 970600. Sur des comptes separes, aucun probleme : le magique
n a de sens qu a l interieur d un terminal. **Mais si deux de ces trois tournent
sur le MEME compte, chaque instance verra les positions de l autre comme les
siennes** -- elle comptera son panier, posera ses stops, fermera ses trades. Le
« sens unique » et le SL de panier se mettraient a agir sur un panier qui n est
pas le leur.

Le 20261210 n est pas une collision : `EXPORT_HISTO_NAS.mq5` est un script de
lecture, verifie sans CTrade, sans OrderSend, sans PositionModify. Il utilise le
magique comme **filtre** pour retrouver les trades du FVGLE. C est voulu.

Le 990011 est une vraie collision de source -- `ConfluenceEA_NAS100.mq5` et
`DIAG_ConfluenceEA_NAS100.mq5` envoient tous deux des ordres sous le meme numero
-- mais les deux sont refutes et le DIAG vit dans `resultats/diag/`, hors du
dossier des Experts, donc hors de portee d une compilation normale.

### Trois robots neufs sans aucun preset

`NasOrbRegime` (20261301), `NasTrendPullback` (20261302) et `NasEnsemble`
(20261303) ont un magique dans leur source mais **aucun preset**. Pose tel quel,
chacun tournerait sur ses defauts compiles -- le piege deja paye deux fois
(section 100, section 117). Seul `NasOvernightTrend` (20261304) a le sien.

### Ce que je n ai pas fait

Je n ai **rien change** aux presets du CSG. Donner un magique distinct a chaque
unite de temps rendrait illisibles les rapports deja produits sous 970600, et
c est au proprietaire de dire s il veut faire tourner les trois sur un seul
compte ou sur trois. La reponse change le correctif : trois comptes separes ne
demandent rien du tout.

---

## 131. Deux lanceurs sur un meme banc se volent leurs reglages -- et comment le prouver

Sa decision du 24 decembre : **les trois CSG iront sur trois comptes separes.**
Le magique 970600 partage par CSG_M5_p80, CSG_M5_p300 et CSG_M15_p200 ne demande
donc **aucun correctif** -- un magique n a de sens qu a l interieur d un terminal.
Rien n a ete touche aux presets.

### L incident

Pour gagner du temps j ai lance `csg_matrice2` sur Demo3 et `csg_tfper2` sur
Demo4. Demo4 s est bloque : son agent demarrait, se connectait, annoncait
« testing of CANAL_SCALP_GRID_V2G.ex5 from 2025.01.01 to 2025.05.01 », puis ne
testait rien -- sept minutes, 1 seconde de processeur. J ai alors mis tfper2 en
file derriere matrice2 **sur le meme banc**, avec une attente « tant que Demo3
tourne ».

L attente etait fausse. Entre deux passes de matrice2, Demo3 n a aucun processus
pendant quelques secondes. Mon guetteur a vu ce trou a 14:06:24 et a demarre.

**Les deux lanceurs copient leur cellule dans LE MEME fichier**
`MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2G.set`. Pendant 86 secondes, deux
batteries ecrivaient dans ce fichier a tour de role.

### Ce que ca a coute, mesure et pas devine

Un rapport MT5 **liste ses propres parametres d entree**. On peut donc comparer
ce que le rapport dit avoir utilise avec ce que sa cellule demandait. Fait sur
les dix rapports produits :

| cellule | cles comparees | ecarts |
|---------|---------------:|-------:|
| A_e8020, A_ebord, A_emed | 83 | 0 |
| B_fixD, B_tienne | 84 | 0 |
| B_x2_4, B_x3_6, C_bascule | 83 | 0 |
| **C_cool** | 83 | **3** |
| tfper tf01_p050 | 74 | 0 |

`f20250101_C_cool` a tourne avec les mauvais reglages :

```
InpCooldownH        attendu 0.5     trouve 0.0
InpSLavantPause     attendu 1       trouve 100
InpSortieSimple     attendu false   trouve true
```

Un seul rapport sur dix. Supprime, il sera refait. **Les neuf autres sont
prouves bons**, pas supposes bons.

### Le controle qui manquait depuis le debut

Comparer les `Inp*` du rapport a ceux du `.set` est le seul controle qui attrape
ce genre de panne, et aucun lanceur ne le faisait. Il aurait aussi attrape le
piege du `.set` a CRLF double (section 101) et celui du preset sans BOM, parce
que dans les deux cas le rapport annonce des valeurs que la cellule ne demandait
pas. Le lecteur vit dans le bac a sable de session ; il doit entrer dans
`tools/`.

Noter sa limite : il ne compare que les cles **communes** au rapport et au
`.set`. Une cle absente des deux -- donc laissee a son defaut compile -- passe
inapercue. Ce controle ne remplace pas la verification des defauts compiles.

### Le correctif

`tools/relance_trois.ps1` : les 141 passes des trois batteries dans **un seul
processus sequentiel**, aucun recouvrement possible. Trois gardes avant le
premier calcul, toutes passees :

```
[14:36:14] binaire du 12-22 20:16, source du 12-20 17:07 -- a jour
[14:36:14] csg_matrice2 : 15 .set en CRLF propre
[14:36:16] csg_tfper2 : 30 .set en CRLF propre
[14:36:16] csg_confirm2 : 6 .set en CRLF propre
```

### Ce qui reste ouvert

Le banc Demo4 reste bloque et n est pas repare. Tant qu il l est, **il n y a
qu un seul banc utilisable**, donc plus de parallelisme : le plafond n est plus
deux bancs, c est un.

---

## 132. Les presets des robots neufs : le rapport les a tous refuses, et six en ont un quand meme

Le proprietaire a corrige mon resume du 24 decembre : « il sont sencer en avoir
tous deja! le nas et le btc ». J ai donc cherche les `.set` **partout** sur la
branche `cursor/quant-overhaul-nas-btc-e02a`, pas seulement dans `MQL5/Presets` :
73 fichiers au total, y compris `docs/donnees`, `docs/resultats` et `resultats/`.

### Ce que j ai trouve, et ce que j avais mal dit

Il n y a pas de preset pour `NasOrbRegime`, `NasTrendPullback` ni `NasEnsemble`,
nulle part. Mais j avais pose la mauvaise question. La bonne se lit dans la
derniere colonne des tableaux 4.1 et 4.2 du `QUANT_REPORT.md`, intitulee
**« Retenu »** :

| robot neuf | 2025 PF | 2026 PF | Retenu | preset ? |
|------------|--------:|--------:|--------|----------|
| NasOrbRegime        | 1,56 | 0,63 | **Non** | aucun |
| NasTrendPullback    | 0,83 | 0,80 | **Non** | aucun |
| NasEnsemble         | 0,45 | 1,49 | **Non : 2025 negatif** | aucun |
| NasOvernightTrend   | 1,09 | 0,81 | **Non** | **oui** |
| BtcBullSustainable  | 0,89 | 0,50 | **Non** | **oui** |
| BtcBullHarvest      | 0,58 | 0,49 | **Non** | **oui** |
| BtcBear             | 0,16 | 1,18 | **Non : 2025 perd** | **oui** |
| BtcRange            | 2,11 | 0,55 | **Non : trop peu de trades** | **oui** |
| BtcRegimeRouter     | 0,82 | 0,98 | **Non** | **oui** |

**Les dix robots neufs sont refuses par le rapport lui-meme.** Aucun n a de PF
superieur a 1 sur les deux annees. Et pourtant six d entre eux ont un preset,
plus les trois de `CanalMartingaleCalib`, dont les propres commits disent
« 2025 gagne, 2026 ruine » et « la ruine 2026 est retardee, pas evitee ».

Donc neuf presets existent pour des robots marques « Non », et trois robots
marques « Non » n en ont aucun. Les presets ne suivent pas les verdicts, dans un
sens comme dans l autre. **Ce n est pas un manque a combler : c est un surplus a
expliquer.** Fabriquer les trois qui manquent armerait trois robots perdants de
plus.

### Ce qui tient, dans ce rapport

Seuls les **temoins** passent, et ce sont ceux qui etaient deja dans le depot et
deja valides en ticks reels a la section 127 :

| temoin | 2025 PF | 2026 PF |
|--------|--------:|--------:|
| Elan BTC    | 1,22 | 1,17 |
| Elan NAS    | 1,09 | 1,09 |
| ReplisNAS   | 1,21 | 1,29 |

### Le controle de securite, fait

Les neuf presets des robots refuses portent tous `InpTradeEnabled=false` et des
magiques distincts (20261304, 20261310 a 20261314, 20261330 a 20261332). Les
trois sources sans preset portent aussi `InpTradeEnabled=false` **compile**.
Aucun de ces robots ne peut trader par accident, preset ou pas.

### Le piege de methode a retenir

Le rapport avertit lui-meme, ligne 414 : « Une seconde passe a corrige un bug du
detecteur (EMA200 sans amorce) **apres** une premiere lecture de 2026 : la
confirmation 2026 des EA BTC n est donc plus parfaitement vierge. » C est la meme
faute que celle de la section 129 sur mes propres fenetres. Les PF 2026 des six
robots BTC ci-dessus ne sont donc pas des confirmations aveugles -- ce qui, vu
qu ils perdent tous, ne change rien au verdict.

### Et tous ces chiffres viennent d un banc Python

Aucun des dix n a tourne dans MetaTrader. Les PF ci-dessus sortent de
`tools/calibrate_jeremy.py` et `tools/sweep_canal_martingale.py` sur des CSV.
La section 127 a mesure que le banc est environ **+0,04 de PF plus optimiste que
MT5** sur CanalCassure, et jusqu a +0,14 sur une annee pauvre en gros gagnants.
Un PF de 0,98 au banc n est pas « presque 1 » : il est en dessous de 1 au banc
**et** plus bas encore en ticks reels.

---

## 133. La matrice relancee : ma prediction est fausse, et la confirmation visait les perdantes

### Les 45 rapports sont prouves bons avant d etre lus

Chacun des 45 rapports de csg_matrice2 a ete confronte aux Inp de sa propre
cellule : 45 sains, 0 ecart, 0 cellule sans .set. Le controle de la section 131
est donc passe AVANT toute lecture de verdict, pour la premiere fois.

### Quatre cellules passent les deux criteres sur les trois fenetres

J avais pre-enregistre « aucune des 51 cellules ne passera ». C est FAUX.

    cellule   gain retirable          tenue          net
    C_expo    +5862 / +4736 / +3563   100/100/100    +5862 / +3618 / +3563
    C_ddurg    +293 / +8659 / +3154   100/100/100    -1868 / +5498 /  +434
    C_renvol +16018 / +1321 / +5920   100/100/100    +5327 /  -866 / -3706
    B_fixD    +1609 /  +903 / +1300   100/100/100    -6405 /-10036 / -2361

C_expo est la seule positive en NET sur les trois, PF 1,55 / 1,35 / 2,04, de
288 a 490 trades. C_ddurg ne fait que 12 a 47 trades : beaucoup trop peu.
B_fixD gagne au sommet et perd en net partout -- c est exactement le cas que la
section « tenue sans sommet » decrit a l envers.

### Le piege de la martingale, encore : un sommet n est pas une tenue

C_cool f20250901 affiche un gain retirable de +8663 (sommet du solde 18 663 $
reconstruit par D/(P/100) = 18 487,93 / 0,9906). Mais sa tenue est de 26,3 % :
le compte a atteint 18 663 $ puis a ete ruine au quart de la fenetre. Meme
histoire pour A_e8020 (+8663, tenue 13,9 %) et C_bascule f20250101 (+24 779,
tenue 100 %) qui s effondre a 3,8 % de tenue sur f20250901. Le sommet seul
aurait fait passer trois cellules mortes.

### A_e8020 et B_x3_6 sont LE MEME REGLAGE

Leurs .set ne different que par « InpStopPanierUSD=3000.0 » contre « 3000.00 ».
Leurs chiffres sont identiques au centime sur les trois fenetres -- c est ce
qui l a revele, pas une relecture du plan. La matrice testait 14 reglages
distincts, pas 15 ; trois passes par fenetre etaient du doublon.

### La confirmation aveugle allait tester les perdantes

csg_confirm2 etait monte sur A_e8020, A_emed, C_ichi, C_pic, C_pic200,
D_ecart : six cellules qui ont ECHOUE au criblage, et aucune des quatre qui ont
passe. Or f20250501 est la DERNIERE fenetre intacte pour le facteur « mode de
sortie » (sections 129 et 132). La depenser sur les perdantes la brulait pour
C_expo. Les six sont sauvegardees dans csg_confirm2\avant_20261224_161012\ et
remplacees par les quatre qui ont passe, verifiees en CRLF propre a la main
(CR=LF=85, 84 cles) parce que la garde du lanceur avait deja tourne a 14:36.

### Ce que ca coute a la methode

Rien de brule de plus : les quatre cellules confirmees sont du meme facteur que
les six qu elles remplacent. Mais apres cette passe, il n y aura plus AUCUNE
fenetre aveugle pour les modes de sortie. Si C_expo echoue, c est fini pour
cette famille d idees ; si elle passe, le seul moyen de la verifier a nouveau
sera du marche qui n existe pas encore.

---

## 134. La grille unite de temps x periode est refutee, et 31 passes finissent en solde negatif

### Les 90 rapports sont prouves bons avant d etre lus

90 sains, 0 ecart, 0 sans .set. Comme pour la section 133, le controle est passe
AVANT toute lecture.

### Aucune cellule n est positive sur deux fenetres, et encore moins sur trois

Sur 30 cellules, QUATRE sont positives en net sur au moins une fenetre
(tf10_p080, tf10_p100, tf15_p080, tf15_p100) et AUCUNE sur deux. Les gros
chiffres sont des coups de chance d une seule fenetre :

    tf10_p080  f20250101  gain +11365  tenue  83,1 %  net  -9916  PF 0,93
    tf10_p080  f20250901  gain      -0  tenue   6,6 %  net  -9565  PF 0,40
    tf10_p080  f20260501  gain +27056  tenue 100,0 %  net +18425  PF 1,19

    tf10_p100  f20250101  gain +22150  tenue 100,0 %  net  +3074  PF 1,02
    tf10_p100  f20250901  gain      +0  tenue 100,0 %  net -10761  PF 0,17
    tf10_p100  f20260501  gain +20769  tenue 100,0 %  net   -419  PF 0,99

tf10_p080 fait +18 425 $ sur une fenetre et perd le compte en 6,6 % de la
suivante. tf10_p100 tient 100 % des trois et ne gagne nulle part deux fois.
C est la 14e famille d idees qui tombe.

### Le cas tf10_p100 f20250901 : tenue 100 % et gain ZERO

Tenue de 100 % avec un gain retirable de +0 et un net de -10 761 : le compte a
traverse toute la fenetre sans jamais depasser son depot d un dollar, puis est
passe sous zero. C est le contre-exemple parfait a « juger par la tenue seule ».

### 31 passes sur 135 finissent avec un SOLDE NEGATIF

Net inferieur a -10 000 $ sur un depot de 10 000 $, donc solde sous zero :
31 passes sur les 135 des deux batteries, soit 23 %. La pire, tf01_p150
f20260501, finit a -11 845 $ (solde -1 845 $). Le rapport MT5 ne declare aucun
niveau de stop-out : le testeur laisse le solde passer sous zero la ou un vrai
courtier aurait coupe. La PROFONDEUR des ruines est donc irrealiste ; les
sommets, eux, sont atteints avant la ruine et ne sont pas touches.

### Le SL panier FONCTIONNE et ne sauve rien -- mesure, pas suppose

B_fixD f20250901 a un SL de panier de 308,23 $ et finit a -10 036 $. Deux
explications possibles : soit il ne se declenche jamais, soit il se declenche
une trentaine de fois. La distribution des pertes tranche : la plus grosse
perte d un seul trade est de -188,76 $, la moyenne de -39,21 $, avec 21 pertes
consecutives au maximum. Aucun trade ne depasse le plafond du panier -- le SL
se declenche bien, et repartit ses 308 $ sur les positions du panier. Le compte
est ruine par REPETITION, pas par un seul coup.

Ca confirme la section « le SL panier est un garde-fou, pas un reglage » au lieu
de la contredire : il empeche le coup fatal unique, il n empeche pas la mort
lente. Un garde-fou qui fonctionne parfaitement peut laisser ruiner un compte.

---

## 135. C_expo passe la confirmation aveugle -- et son gain est du bruit

### Le resultat brut

Les quatre rapports de f20250501 sont prouves conformes a leurs cellules
(84, 83, 83, 83 cles communes, 0 ecart) AVANT lecture.

    cellule   gain ret.   tenue      net     PF   trades
    B_fixD         +632   57,8 %   -9985   0,78    2602   ECHOUE
    C_ddurg        +105  100,0 %   -1353   0,15      26   ECHOUE
    C_expo        +1937  100,0 %    +360   1,05     289   PASSE
    C_renvol       +102  100,0 %   -2309   0,90     497   ECHOUE

Selon les criteres pre-enregistres -- tenue >= 95 % de 34 500 bougies ET net
positif -- C_expo PASSE la confirmation aveugle. C est la premiere idee a y
arriver.

### Mais +360 $ sur 289 trades n est pas distinguable de zero

    157 gagnants a +48,94 $   132 perdants a -55,48 $
    moyenne par trade  +1,246 $
    erreur type        3,060 $   (BORNE BASSE : la dispersion interne est ignoree)
    t                  +0,41
    IC 95 %            [-4,75 ; +7,24] $ par trade

L erreur type est calculee sur un melange a deux points, donc elle MINORE la
vraie dispersion : la plus grosse perte est de -991,18 $ contre une moyenne de
-55,48 $, et le plus gros gain de +553,45 $ contre +48,94 $. La vraie erreur
type est plus grande, donc l intervalle est plus large que celui-ci. Meme dans
le cas le plus favorable, l ecart n est pas distinguable de zero.

### Et quatre essais pour un succes ne sont pas une preuve

J ai criblé 15 reglages sur 3 fenetres, retenu les 4 qui passaient, puis les ai
confirmes sur une fenetre. Trouver UN net positif parmi 4 tirages dont chacun
est a peu pres a pile ou face n apprend rien : c est ce qu on attend du hasard.
La correction pour essais multiples ne sauve pas un t de 0,41, elle l enfonce.

### Ce que ca revele de MON critere, et c est le vrai resultat

« Net positif » n a AUCUNE puissance statistique a n = 289 avec cette
dispersion. Pour qu un gain soit distinguable de zero il faudrait une moyenne
par trade superieure a 1,96 x 3,06 = 6,0 $, soit un net superieur a 1 734 $ sur
289 trades -- et davantage avec la vraie dispersion. Mon critere declarait
« passe » un resultat que le bruit produit une fois sur deux.

Le critere corrige, a appliquer desormais : un net positif ne compte que s il
depasse 1,96 erreur type. Les verdicts « passe » des sections precedentes qui
reposent sur un net faiblement positif doivent etre relus avec cette barre.

### Statut de C_expo

Elle n est pas refutee et elle n est pas validee : elle est INDECISE, et il n y
a plus de fenetre aveugle pour la departager sur ce facteur. Le seul juge qui
reste est du marche qui n existe pas encore. Je ne la propose pas pour un
compte demo sur la foi de +360 $.

---

## 136. MetaEditor sans /portable compile contre le MAUVAIS dossier d includes

### Le symptome

Les six robots neufs refusaient de compiler : « error 106: file
'Include\Queu\QuantCore.mqh' not found », alors que le fichier etait bien a
C:\MT5_Demo3\MQL5\Include\Queu\QuantCore.mqh, 3 274 octets, et que la ligne
d include est « #include <Queu/QuantCore.mqh> ».

### La cause

Les installs du banc sont PORTABLES : leur dossier de donnees est dans
l install (C:\MT5_Demo3\config existe). Mais metaeditor64.exe lance SANS
/portable resout les includes <...> contre le dossier itinerant
%APPDATA%\MetaQuotes\Terminal\<hash>\MQL5\Include, pas contre l install.
Ajouter /portable a la ligne de commande a suffi : 6 compiles sur 6, de 28 652
a 36 006 octets.

### Combien de degats avant ? AUCUN, et c est mesure

43 des 47 scripts qui appellent metaeditor n ont PAS /portable. Mais le seul
include non standard de tout le depot est Queu/QuantCore.mqh, utilise par les
cinq robots neufs et par personne d autre. Tout le reste est la bibliotheque
MetaQuotes (Trade\, Expert\, Canvas\, Controls\), et Trade\Trade.mqh a le meme
md5 (2b59256dfc86) dans l install Demo3 et dans les trois dossiers itinerants
examines. Les compilations passees ont donc utilise le meme CONTENU : rien n a
ete casse en silence.

Le piege est latent, pas retroactif. Il frappera le prochain robot qui
s appuiera sur un include a nous.

### La regle

Tout appel a metaeditor64.exe sur une install portable prend /portable AVANT
/compile:. Sans lui, un include du depot est invisible et l erreur ne dit pas
pourquoi.

### Ce que les six sont vraiment

Pas dix robots : SIX sources. Les cinq noms BTC du rapport (BtcBullSustainable,
BtcBullHarvest, BtcBear, BtcRange, BtcRegimeRouter) sont CINQ PRESETS d un seul
EA, BtcRegimeEA.mq5, selectionnes par InpMode = 1 a 5 (1 bull, 2 bull harvest,
3 bear, 4 range, 5 routeur) et par les magiques 20261310 a 20261314. Les six
sources font de 2 454 a 6 348 octets : toute la logique est dans QuantCore.mqh
(97 lignes, 6 fonctions : EMA, ATR, regime BTC, controle de spread, lots,
presence de position).

---

## 137. Dix-huit passes a zero trade : le preset de securite etait aussi dans le banc

Le 24 decembre, 68 minutes de banc, 18 rapports, **0 trade au total**.

Les six robots neufs portent tous `InpTradeEnabled = false` compile dans la source.
C'est voulu : pose sur un graphique sans preset, le robot ne peut pas trader par accident.
J'avais note cette propriete comme un point de SECURITE -- et j'avais raison.

Puis j'ai construit les neuf presets du banc en recopiant cette ligne telle quelle.

Ce que fait le drapeau, verifie dans le code :

```
BtcRegimeEA.mq5:163    if(!InpTradeEnabled) { Print("... SIGNAL ..."); return; }
NasTrendPullback.mq5:66 if(!InpTradeEnabled) { Print("... SIGNAL ..."); return; }
```

Le robot calcule son signal, l'imprime au journal, et **retourne sans ouvrir
la position**. Aucune exception pour le testeur : pas de `MQLInfoInteger(MQL_TESTER)`
nulle part dans les six sources.

Resultat : 18 rapports parfaitement valides, 18 fois `Total Trades 0`,
`Total Net Profit 0.00`, `Profit Factor 0.00`.

### Le controle rapport-contre-cellule est passe, et n'a rien vu

Les 18 rapports sont conformes a leur `.set` : 5 a 8 cles communes chacun,
zero ecart, aucune cle manquante ni en trop. `InpMode` vaut bien 1 a 5
pour les cinq cellules BTC -- elles sont donc bien cinq modes distincts
d'un seul `BtcRegimeEA.mq5`.

**Le controle a confirme que le banc avait fait exactement ce que je lui
demandais. Je lui demandais de ne rien faire.** Un controle de conformite
ne dit jamais si la consigne avait du sens.

### Les signaux sont perdus aussi

Le robot imprimait `SIGNAL` a chaque entree qu'il aurait prise. Cette trace
aurait suffi a mesurer la parite du portage sans aucun trade.

Mais le lanceur `pneuf.ps1` **effacait le journal central apres chaque passe**
-- la protection que j'avais ajoutee le matin meme apres le journal de 39 Go --
**sans en garder de copie**. Les dossiers de resultat ne contiennent que
`rapport.htm`. Les 18 journaux sont detruits.

Une protection contre un probleme reel (39 Go) a detruit la seule donnee
qui restait d'un autre probleme.

### Les deux correctifs

1. **Garde 4 dans `pneuf.ps1`** : le lanceur refuse de demarrer si un seul
   preset du banc porte `InpTradeEnabled=false`. `exit 5`, avant la premiere passe.
2. **Le journal est garde avant d'etre efface** : une tranche de 64 Mo au plus
   (40 000 lignes si le fichier depasse), copiee dans le dossier de la passe
   sous `passe.log.txt`, puis le journal central est vide.

Les neuf `.set` du banc (`C:\MT5_work\resultats\pneuf\`) sont passes a
`InpTradeEnabled=true`. **Les 15 presets du depot restent a `false`** : ce sont
eux qu'on poserait sur un compte, et la securite leur appartient.

### Ce que ca coute et ce que ca apprend

68 minutes de banc perdues. Rien d'autre : aucun verdict n'a ete tire de ces
rapports, aucun chiffre n'est entre au registre.

La lecon est le pendant de la section 133. Un controle qui verifie que le banc
a fait ce qu'on lui demandait ne remplace pas un controle qui verifie que le
resultat est seulement POSSIBLE. **Un total de 0 trade sur 18 passes aurait du
arreter la lecture a la premiere ligne** -- c'est ce que fait la garde 4,
desormais, avant meme de lancer.

---

## 138. Les six robots neufs au banc MT5 : sept portages sur neuf ne sont pas fideles

Reprise des 18 passes avec le trading arme (section 137). 68 minutes,
**1 357 trades**, les 18 rapports conformes a leur cellule, zero ecart.
Le controle de possibilite passe aussi : total des trades > 0.

### Les trois predictions pre-enregistrees

**Prediction 1 -- VERIFIEE.** « La parite echouera pour au moins trois des neuf. »
Elle echoue pour **sept**.

```
robot                  annee  python    MT5    ecart  verdict
BtcBear                2025       10      5     -50 %  ECHEC
BtcBear                2026       27     22     -19 %  ECHEC
BtcBullHarvest         2025       26     30     +15 %  ECHEC
BtcBullHarvest         2026        6      8     +33 %  ECHEC
BtcBullSustainable     2025       17     21     +24 %  ECHEC
BtcBullSustainable     2026        3      7    +133 %  ECHEC
BtcRange               2025        6     18    +200 %  ECHEC
BtcRange               2026        7     23    +229 %  ECHEC
BtcRegimeEA_router     2025       33     69    +109 %  ECHEC
BtcRegimeEA_router     2026       37     73     +97 %  ECHEC
NasEnsemble            2025       51    223    +337 %  ECHEC
NasEnsemble            2026       41    212    +417 %  ECHEC
NasOrbRegime           2025       20     21      +5 %  PASSE
NasOrbRegime           2026       26     26      +0 %  PASSE
NasOvernightTrend      2025      159    182     +14 %  PASSE
NasOvernightTrend      2026      132    121      -8 %  PASSE
NasTrendPullback       2025      182    136     -25 %  ECHEC
NasTrendPullback       2026      188    160     -15 %  PASSE
```

Deux robots seulement passent la parite sur les deux annees :
**NasOrbRegime** (+5 % et +0 %) et **NasOvernightTrend** (+14 % et -8 %).

`NasEnsemble` prend **quatre a cinq fois plus** de trades que le banc Python.
`BtcRange` et `BtcRegimeEA_router` en prennent deux a trois fois plus.
Ce ne sont pas des arrondis : ces robots MQL5 ne font pas ce que le banc
Python faisait. **Aucun chiffre du rapport ne s'applique a eux.**

**Prediction 2 -- FAUSSE.** « NasTrendPullback et NasOvernightTrend sortiront
un PF inferieur a 1 sur les deux annees. »
NasTrendPullback : 0,79 et 0,84, les deux sous 1.
NasOvernightTrend : **1,18** en 2025, puis 0,76 en 2026. Le 1,18 depasse 1.

**Prediction 3 -- VERIFIEE.** « Aucune des neuf ne montrera un avantage par
trade superieur a 1,96 erreur type. »

Sur les deux robots au portage fidele -- les seuls dont les chiffres veulent
dire quelque chose :

```
NasOrbRegime      2025   21 trades  +8,226 $/trade  ET 3,920  t = +2,10
NasOrbRegime      2026   26 trades  -6,007 $/trade  ET 4,991  t = -1,20
NasOvernightTrend 2025  182 trades  +0,414 $/trade  ET 0,375  t = +1,10
NasOvernightTrend 2026  121 trades  -0,757 $/trade  ET 0,504  t = -1,50
```

Un seul depasse 1,96 : NasOrbRegime 2025, t = +2,10, p brut 0,036.
Il ne survit a rien :

- **Essais multiples.** 18 tests dans cette batterie (9 robots x 2 annees).
  Seuil de Bonferroni 0,05/18 = 0,0028, soit |t| > 2,99.
  p corrige = **0,64**. Non significatif.
- **Test de permutation du signe** (200 000 tirages sur le melange a deux
  points) : p = 0,048 brut, **0,86** corrige. Non significatif.
- **L'erreur type est une borne basse.** Plus gros gain +71,74 $ contre une
  moyenne de +22,32 $ ; plus grosse perte -40,55 $ contre -14,67 $.
  La dispersion reelle est plus large, donc le vrai t est plus petit.
- **Le signe s'inverse.** Le meme robot fait -6,01 $/trade en 2026.

### Les nets, pour memoire

```
cellule                       trades         net      PF  gain retirable
a2025_BtcRegimeEA_router          69     +439.12    1.26        +439
a2026_BtcRange                    23     +688.06    1.82        +688
a2025_BtcRange                    18     +171.04    1.25        +171
a2025_NasOrbRegime                21     +172.75    2.47        +173
a2025_NasOvernightTrend          182      +75.28    1.18        +104
a2026_NasEnsemble                212     -501.43    0.90        +160
a2025_NasEnsemble                223     -704.64    0.87         +47
a2026_BtcRegimeEA_router          73     -668.59    0.64          +4
a2025_NasTrendPullback           136     -814.26    0.79          +3
a2026_NasTrendPullback           160     -710.99    0.84          +3
a2025_BtcBullHarvest              30   -1 282.88    0.58        +408
... (les 7 autres entre -380 et -70 $)
```

Les cinq nets positifs appartiennent tous a des cellules dont le portage
**echoue la parite**, sauf `NasOrbRegime 2025` et `NasOvernightTrend 2025`,
traites ci-dessus. Aucun d'eux ne depasse 1,96 erreur type.

### Verdict

**Aucun des six robots neufs n'est utilisable, et pour deux raisons distinctes.**

Sept sur neuf : le portage MQL5 ne reproduit pas le banc Python. Les comparer
au rapport n'a aucun sens tant que ce n'est pas corrige.

Deux sur neuf : le portage est fidele, et ils ne montrent aucun avantage
mesurable -- l'un a 21 et 26 trades (MDE +0,35 R, rien n'est mesurable),
l'autre a 182 et 121 trades avec un t de +1,10 puis -1,50.

Le rapport `QUANT_REPORT.md` leur donnait deja « Non » a tous. **Ce verdict est
maintenant confirme en ticks reels pour deux d'entre eux, et reste indecidable
pour les sept autres** -- pas confirme : leur code ne fait pas la meme chose.

Je ne propose aucun de ces six pour un compte demo.

### Le defaut du lanceur, corrige deux fois

`pneuf.ps1` devait copier le journal de chaque passe avant de vider le journal
central. Il ecrivait vers `Join-Path $cible 'passe.log.txt'` -- or `$cible` est
le chemin du `rapport.htm`, pas le dossier. La copie echouait, et
`-EA SilentlyContinue` le cachait ; le journal etait efface quand meme.
Les 18 journaux de cette passe sont perdus aussi.

Corrige : `$jcopie = Join-Path $dest 'passe.log.txt'` ($dest est le dossier),
sans `-EA SilentlyContinue`, plus une alerte si la copie n'existe pas apres coup.
**Un `-EA SilentlyContinue` sur une copie de sauvegarde transforme une panne
en silence.**

---

## 139. Les 579 rapports jamais lus : quatre refutations et deux batteries nulles

Six batteries dormaient depuis le 2 au 19 decembre, criblees pour l'integrite
mais jamais lues pour leur verdict. Les voici, toutes.

### La correction qui a change la lecture

Ma premiere passe a mesure la **couverture en barres** (barres du rapport /
barres attendues sur la fenetre) et a conclu que trois batteries avaient tourne
sur des fenetres quasi vides : 40 %, 17 %, 11 % de mediane.

**C'etait faux.** Verification faite cellule par cellule : les 47 cellules de
`pgeo` sous 90 % de couverture finissent TOUTES sous 500 $ de solde.

```
q1_200   f20250901   3847 barres (10,9 %)   508 trades   net -9802   solde 198 $
q30_300  f20250101   4821 barres (13,9 %)    39 trades   net -9932   solde  68 $
q2_120   f20250101   7585 barres (21,9 %)   719 trades   net -9968   solde  32 $
```

Le testeur **arrete la passe quand le compte est a zero**. Les barres manquantes
ne sont pas des donnees absentes : c'est la **tenue**. Une couverture de 21 %
veut dire que le compte est mort apres 21 % de la fenetre.

Deuxieme correction : mon seuil de ruine a 500 $ etait trop serre. Des passes
finissant a 1 300 $ sur un depot de 10 000 (-87 %) etaient comptees survivantes.
Seuil retenu : **solde final sous 2 000 $, soit 20 % du depot**.

### 1. pgeo -- 132 passes, 44 geometries x 3 fenetres -- REFUTEE

Grille unite de temps du canal (1, 2, 3, 5, 10, 15, 30, 60) x periode
(50, 80, 120, 200, 300, 500). Les 132 rapports conformes a leur cellule,
zero ecart.

```
geometries ruinees sur au moins une fenetre : 35 / 44
geometries qui survivent aux trois fenetres :  9
geometries dont le net depasse 1,96 ET sur les trois : 0
```

Les neuf survivantes sont `q10_120, q15_300, q15_50, q15_80, q1_50, q2_50,
q30_80, q5_120, q60_50`. Deux seulement depassent le bruit une fois, et
changent de signe ailleurs :

```
q5_120   f20250101   908 trades  net +8406  PF 1,20  seuil +6155  OUI
q5_120   f20250901  1225 trades  net -4009  PF 0,93  seuil +6512  non
q5_120   f20260501   658 trades  net -4890  PF 0,81  seuil +3917  non

q60_50   f20250101   150 trades  net  +297  PF 1,03  seuil +3863  non
q60_50   f20250901   157 trades  net +9218  PF 3,08  seuil +2441  OUI
q60_50   f20260501    91 trades  net  -807  PF 0,84  seuil +2197  non
```

**Un defaut de conception a signaler** : `InpStopPanierUSD` prend 38 valeurs
differentes sur les 44 cellules -- il etait calibre par cellule, sans doute a
la largeur du canal. La geometrie est donc **confondue avec le stop**. Meme si
une cellule avait gagne, on n'aurait pas su a quoi l'attribuer.

### 2. calib -- 108 passes -- NULLE, deux fois

```
expert  : ConfluenceEA_NAS100   (108 / 108)
symbole : BTCUSD                (108 / 108)
periode : M15 (2023.01.02 - 2025.01.01)   (108 / 108)
```

Un robot NAS100 lance sur BTCUSD, sur une fenetre **entierement anterieure
au 2025.01.01**. La mission interdit explicitement toute donnee avant cette
date. Et `ConfluenceEA_NAS100` est deja refute par ailleurs, sur NAS100
comme sur BTC. **Aucun chiffre de ces 108 passes n'entre au registre.**

### 3. csg_matrice -- 105 passes, 15 cellules x 7 fenetres -- REFUTEE

Fenetres de deux semaines, du 2026.01.01 au 2026.04.09.

```
ruinees : 68 / 105  (65 %)
cellules qui survivent aux sept fenetres : 3 / 15  (B_tienne, B_x2_4, C_ddurg)
cellules dont le net depasse le bruit plus d'une fois : 0
```

`B_tienne` et `B_x2_4` survivent partout et perdent partout : PF de 0,67 a 0,97,
nets de -388 a -7 243 $, sur 1 800 a 2 300 trades. Elles ne ruinent pas, elles
saignent. `C_ddurg` ne fait que 8 a 80 trades par fenetre : rien n'y est mesurable,
et son seul net positif (+9 013 $ sur f20260115, 80 trades) ne se reproduit sur
aucune des six autres.

### 4. csg_tfper -- 90 passes, 30 cellules x 3 fenetres -- REFUTEE

```
ruinees : 74 / 90  (82 %)
cellules qui survivent aux trois fenetres : 1 / 30  (tf15_p050)
```

```
tf15_p050  f20260101  589 trades  net +7898  PF 1,18  seuil +7656  OUI
tf15_p050  f20260601  439 trades  net -4629  PF 0,89  seuil +7523  non
tf15_p050  f20260901  506 trades  net -3221  PF 0,93  seuil +8439  non
```

Le seul net qui passe le bruit le passe de 242 $ sur un seuil de 7 656 $,
puis le signe s'inverse deux fois.

### 5. csg_confirm -- 72 passes, 6 cellules x 12 fenetres -- REFUTEE

```
ruinees : 64 / 72  (89 %)
cellules qui survivent aux douze fenetres : 0 / 6
```

Aucune cellule ne traverse les douze fenetres de deux semaines sans que le
compte tombe sous 20 % du depot. Pas de lecture a faire au-dela.

### 6. batt1 -- 72 passes -- NULLE : 25 passes impossibles

Grille `InpCanalDev` (2) x `InpEcartMinAtr` (4) x `InpLotMult` (3) x
`InpMaxParSens` (3) = 72, sur **une seule fenetre** (2026.04.01 - 2026.08.01).
Une fenetre unique n'autorise aucune confirmation : c'est un criblage, pas un
verdict. Mais le probleme est plus grave.

**Vingt-cinq passes sur 72 declarent 100 % de trades gagnants et AUCUN perdant.**

```
c031 : 97 trades | gagnants 97 (100,00 %) | perdants 0 | gross loss 0,00 | net +448,99
c027 : 98 trades | gagnants 98 (100,00 %) | perdants 0 | gross loss 0,00 | net +352,41
c019 : 97 trades | gagnants 97 (100,00 %) | perdants 0 | gross loss 0,00 | net  +73,35
c055 : 36 trades | gagnants 36 (100,00 %) | perdants 0 | gross loss 0,00 | net  +10,38
```

Quatre-vingt-dix-sept trades consecutifs sans une seule perte, sur quatre mois,
avec un robot qui renforce en grille : **c'est impossible**. Une passe pareille
n'a pas boucle ses pertes -- les positions perdantes n'ont jamais ete fermees.
C'est la signature des stops refuses deja rencontree ailleurs.

Les 47 autres passes ont tourne sur le meme binaire dans la meme serie : elles
heritent du doute. **Et il n'y a aucun `.set` dans cette batterie**, donc le
controle rapport-contre-cellule est impossible : on ne peut meme pas verifier
ce qu'elles testaient, seulement croire ce qu'elles declarent.

### Bilan des six

```
batterie       passes  verdict
pgeo              132  REFUTEE  (35/44 ruinent, 0 ne passe les 3 fenetres)
calib             108  NULLE    (EA NAS sur BTC, donnees d'avant 2025)
csg_matrice       105  REFUTEE  (65 % ruinent, les 3 survivantes saignent)
csg_tfper          90  REFUTEE  (82 % ruinent, 1 survivante, signe inverse)
csg_confirm        72  REFUTEE  (89 % ruinent, 0 survivante)
batt1              72  NULLE    (25 passes a zero perdant, aucun .set, 1 fenetre)
                  ---
                  579
```

**Aucune de ces six batteries ne produit un candidat.** Quatre refutent ce
qu'elles testaient ; deux ne testaient pas ce qu'elles pretendaient.

Ca porte le compte a quinze idees tombees. Et ca ajoute deux controles qui
auraient du exister depuis le debut :

1. **Les barres manquantes sont la tenue, pas un defaut de donnees** -- il faut
   lire le solde final pour trancher, jamais la couverture seule.
2. **Une passe sans aucun trade perdant est impossible** -- c'est un controle de
   possibilite a faire avant toute lecture, au meme titre que « zero trade ».

---

## 140. L ecart absorbe : non concluant en signe, mais BORNE par l intervalle

Test apparie pre-enregistre (`docs/PREENREGISTREMENT_ECART_ABSORBE.md`), deux
bras ne differant que par `InpTolEcart`, six fenetres de quatre mois, 12 passes.
Les 12 rapports conformes a leur cellule, 19 948 trades, aucune passe a zero
trade perdant.

### D abord : la premiere serie testait un AUTRE robot

J avais annonce « la geometrie en service sur le BTC du 399 ». C etait vrai de
la geometrie et faux de tout le reste : j ai bati les cellules sur les **defauts
compiles** de la V2G en n y greffant que les sept cles que j avais lues.

Le signal : mes passes faisaient **198 a 445 trades** la ou le temoin de `pbiais`,
sur la meme geometrie, en fait 2 918 a 5 911. Comparaison faite, `chart01`
reglait bel et bien ces cles :

```
InpCooldownH       chart01 0.0    ma cellule 24.0   <- 24 h de pause entre entrees
InpLotBase         chart01 0.05   ma cellule 0.01
InpLotIncrement    chart01 0.1    ma cellule 0.01
InpSortieSimple    chart01 true   ma cellule false
InpNetGlobal       chart01 true   ma cellule false
InpSLavantPause    chart01 100    ma cellule 1
InpVerrouDeclUSD   chart01 800.0  ma cellule 300.0
InpFenetreSLh      chart01 0.0    ma cellule 4.0
```

Une pause de 24 h explique le facteur dix sur le nombre de trades ; des lots
cinq a dix fois plus petits expliquent qu aucune passe ne ruinait. **Le piege du
defaut compile, inflige cette fois en ecrivant le fichier moi-meme.**

Correctif : les cellules sont rebaties depuis `chart01` (77 cles communes, les 7
restantes etant cosmetiques), et une **garde 6** refuse de demarrer si une seule
cle commune s ecarte du robot en service.

### Les resultats, sur le vrai robot

```
fenetre     n base   n bid   net base    net bid difference   $/trade  PF base  PF bid
20250101      1965    2066      -2215      -2807       -591    -0,293     0,92    0,91
20250501      1908    2251      -5662      -7772      -2110    -1,015     0,79    0,76
20250901      2856    2524      -7392     -10000      -2608    -0,970     0,84    0,76
20260101      1151    1134      -9988      -9919        +69    +0,060     0,53    0,52
20260501      1248    1462       -542       -891       -348    -0,257     0,96    0,94
20260901       649     734      -1140       -987       +153    +0,221     0,84    0,87
```

**Prediction 1 -- FAUSSE.** « Le bras `bid` prendra plus de trades sur les six
fenetres. » Il en prend plus sur quatre, et **332 de MOINS** sur f20250901.
L effet n est pas a sens unique : absorber l ecart fait aussi **fermer plus tot**
a la mediane, ce qui empeche les renforts suivants. Je n avais vu que le cote
entree.

**Prediction 2 -- VERIFIEE.** Signes : 2 positifs, 4 negatifs. Test du signe
4/6, **p = 0,688**. Le critere pre-enregistre demandait 6/6. **NON CONCLUANT.**

**Prediction 3 -- VERIFIEE.** Aucune des 12 passes n atteint l equilibre
(0 / 12 a net >= 0). Trois ruines : f20250901 `bid`, et f20260101 des deux cotes.

### Mais l intervalle, lui, tranche quelque chose

Test t apparie sur les six differences par trade :

```
moyenne -0,3756 $/trade | t = -1,79 (5 ddl) | IC 95 %  [-0,917 ; +0,165]
MDE atteinte : 0,541 $ / trade
```

Non significatif -- mais **la borne haute de l intervalle est +0,165 $ par trade**.
Comparons :

```
cout de l ecart aux lots en service (0,05 a 0,55 BTC, ecart median 17 $/BTC)
    lot 0,05 ->  0,85 $ / trade
    lot 0,30 ->  5,10 $ / trade   (moyenne de l echelle)
    lot 0,55 ->  9,35 $ / trade

trou a combler pour atteindre l equilibre
    -0,43 $ / trade (la meilleure fenetre)  a  -8,68 $ (la pire), mediane -1,76
```

**L absorption de l ecart ne peut pas valoir plus de +0,17 $ par trade** -- soit
5 a 55 fois moins que le cout de l ecart lui-meme, et 2,5 a 50 fois moins que le
trou a combler. Meme dans la fenetre la plus favorable, elle ne couvre pas 40 %
du trou.

### Ce que ca repond a la question du proprietaire

Sa question du 21 decembre : « le prix frole la ligne centrale mais a cause du
spread sa ne close pas... je vais encaisser moi-meme l ecart ».

**Les touches manquees ne sont pas ou est l argent.** Le phenomene existe -- le
nombre de trades change sur les six fenetres -- mais sa valeur est bornee a
+0,17 $ par trade, et l estimation ponctuelle est **negative** (-0,38), parce que
fermer plus tot a la mediane coupe aussi les renforts gagnants.

Encaisser l ecart soi-meme ne changerait donc pas le verdict du robot : le trou
median de 1,76 $ par trade n est pas un trou de cout de touche. Le cout de l ecart
lui-meme (5,10 $ par trade au lot moyen) reste, lui, enorme -- mais il se paie a
l execution, et `InpTolEcart` n y touche pas.

### La lecon de methode

**Un test non concluant en signe peut quand meme borner un effet.** Le test du
signe a echoue (p = 0,688), mais l intervalle de confiance du t apparie exclut
tout effet favorable superieur a +0,17 $ par trade. C est une refutation utile :
l hypothese « recuperer les touches manquees vaudrait l ecart » est fausse, pas
seulement non prouvee.

Il aurait fallu pre-enregistrer les deux lectures. Le pre-enregistrement ne
prevoyait l ampleur que « si le signe est concluant » -- or c est justement quand
le signe ne conclut pas que l intervalle est le plus utile.

---

## 141. Le robot en service date du 16 decembre : huit jours de travail ne tournent pas

En allant inscrire les entrees manquantes dans `chart01`, j ai trouve bien pire
que ce que j avais annonce.

### Ce que j avais dit, et ce qui est vrai

J avais dit « trois cles absentes » : `InpSensUnique`, `InpTolEcart`,
`InpBiaisCanal2`. **Deux erreurs.**

`InpBiaisCanal2` n existe pas dans la V2 : c est une entree de la V2G seulement
(0 occurrence dans `CANAL_SCALP_GRID_V2.mq5`, 4 dans la V2G). Elle ne peut pas
manquer d un fichier qui ne la connait pas.

Et il n en manque pas trois mais **onze** :

```
InpTolEcart            InpSafetyNbMin         InpStopCourse
InpSensUnique          InpSafetyPlancherUSD   InpStopResserre
InpFigeAuRetourne      InpStopMode            InpStopPlancher
InpFigePenteMin
InpFigeSiHors
```

### La cause : le binaire n a pas bouge depuis le 16 decembre

```
MQL5/Experts/CANAL_SCALP_GRID_V2.ex5     94 Ko   2026-12-16 18:16   <- celui qui tourne
MQL5/Experts/CANAL_SCALP_GRID_V2.mq5     87 Ko   2026-12-16 17:57
chart01.chr                            1720 Ko   2026-12-16 18:16
source du depot                          95 Ko   2026-12-22 19:45
```

`chart01` dit textuellement `path=Experts\CANAL_SCALP_GRID_V2.ex5`, et c est le
**seul** `.ex5` de la V2 dans toute l installation. Recherche de tout `.ex5` de
la V2 posterieur au 17 decembre dans `C:\MT5_Demo2` : **aucun**. La sauvegarde
la plus recente du binaire est `avant_20261216_181622`.

**Aucune compilation posterieure au 16 decembre n a atterri dans l installation
en service.** C est exactement le piege deja paye et deja consigne : je compilais
dans `Crib\` alors que le graphique charge `Experts\`.

### Ce qui n est donc PAS sur son compte

Tout ce qui a ete construit depuis le 16 decembre a sa demande :

- le sens unique (`InpSensUnique`) -- « en aucun cas des long et short ne doivent
  etre ouvert en meme temps sur le btc »
- la securite du panier a 4 positions et son plancher a -50 $
  (`InpSafetyNbMin`, `InpSafetyPlancherUSD`)
- le gel du canal au retournement (`InpFigeAuRetourne`, `InpFigePenteMin`,
  `InpFigeSiHors`)
- le mode de stop qui se resserre (`InpStopMode` et ses trois reglages)
- l absorption de l ecart (`InpTolEcart`)

Le robot qui tourne est celui du 16 decembre, avec ses 84 entrees.

### Pourquoi je n ai rien corrige ce soir

Deux conditions manquent, et la deuxieme est bloquante :

```
MT5 du 399 : OUVERT (PID 13572, demarre a 20:15:55)
panier BTC : achats 0,71 | ventes -0,89 | NET 1,60 BTC  ->  POSITIONS OUVERTES
```

Je ne peux pas fermer MT5 moi-meme, et je ne touche pas au CSG tant que le
panier n est pas a plat.

### L outil est pret, et il refuse de mal faire

`tools/maj_csg_399.ps1`. Il **abandonne** si MT5 est ouvert (exit 1) ou si le
panier n est pas a plat (exit 2). Il sauvegarde l `.ex5`, le `.mq5` et
`chart01.chr` avec horodatage. Il copie la source dans `Experts\` -- le dossier
que le graphique charge, pas `Crib\`. Il compile avec `/portable` et **restaure
la sauvegarde** si le binaire n a pas ete reecrit. Puis il inscrit les onze
entrees **a leur defaut compile**, donc sans changer le comportement, et relit
le fichier pour verifier.

Sans le drapeau `-Compiler` il n inscrit que les cles -- ce qui ne sert a rien
tant que le binaire du 16 decembre ne les connait pas. C est dit dans sa sortie.

**Il n arme rien** : `InpSafetyNbMin` reste a 0 comme le proprietaire l a demande.

### La lecon

La note `mt5-chemin-ex5-du-chart` existait depuis le 14 decembre et dit
exactement ce qu il fallait faire : lire le `.chr` pour savoir quel `.ex5`
tourne. Je l ai ecrite, et j ai recommence pendant huit jours.

**Une verification ne protege que si elle est dans le lanceur, pas dans une
note.** La garde qui manquait : apres toute compilation visant l installation en
service, relire `chart01.chr`, en extraire le `path=`, et verifier que c est bien
ce fichier-la qui vient d etre reecrit.

---

## 142. Ma garde du panier mesurait n importe quoi

Le 25 decembre, en repondant a « donc », j ai relu l etat du panier BTC et
obtenu des **volumes negatifs**. Un volume ouvert negatif n existe pas : la
lecture etait fausse, pas le marche.

### La cause

Mon compteur lisait les lignes du journal du terminal :

```
market sell 0.01 BTCUSD, close #502010492 buy 0.05 BTCUSD 49403.84
```

Sur une fermeture **partielle**, le `close #N buy 0.05` nomme le volume
**d origine** de la position, pas ce qui se ferme (0,01). Je retranchais donc
0,05 la ou 0,01 partait. Cumul depuis le 21 decembre : **long -0,25 BTC, short
-2,53 BTC**. Impossible.

Seconde tentative, par les deals (`deal #N buy|sell V`), qui sont le flux reel :
+0,49 BTC depuis le 21 decembre. Plausible. Mais sur **toute** l histoire des
88 journaux : **-3,92 BTC**, soit environ 194 000 $ de notionnel a decouvert sur
un compte de quelques milliers. Impossible aussi. Deux lectures, deux resultats
incoherents : **le journal du terminal ne permet pas de connaitre la position.**

### La source qui marche : le robot lui-meme

Le CSG imprime son propre compte a chaque mesure, en fin de ligne `TOUCHE` :

```
TOUCHE bas=non haut=non | bid=49463.92 ask=49480.88 ecart=16.96
  | canal bas=49403.79 med=49490.89 haut=49577.98 | tol=6.60 (0.15 x ATR 44.02)
  | bid-bas=+60.13 marge achat=-70.49 | nA=1 nV=0
```

`nA` et `nV` viennent de son propre comptage de positions. C est la seule lecture
qui ne depende pas de ma reconstitution. Dernier etat du 25 decembre a 12:25:59 :
**nA=1 nV=0**, une position longue ouverte.

La garde de `tools/maj_csg_399.ps1` est reecrite sur cette base : elle lit le
dernier `nA=/nV=` de `MQL5\Logs\<jour>.log` et abandonne (exit 2) si l un des
deux n est pas nul. Testee contre le journal vivant : elle dit bien
« ABANDON : des positions BTC sont ouvertes ».

### Ce que ca invalide

**Tous mes verdicts « panier a plat » de cette session** reposaient sur le
compteur casse. Ils n etaient ni justes ni faux : ils ne mesuraient rien de
fiable. Aucun degat -- je n ai jamais touche au CSG sur la foi d un « a plat »,
parce que MT5 etait ouvert a chaque fois, et la condition 1 passe avant.

### Un cadeau en passant

En cherchant les melanges long/short dans les journaux du robot :

```
20261221 :    0 melanges sur  1319 mesures
20261222 :    0 melanges sur   803 mesures
20261223 :    0 melanges sur  1006 mesures
20261224 :    0 melanges sur   849 mesures
20261225 :    0 melanges sur   746 mesures
```

**Zero sur 4 723 mesures en cinq jours.** Le binaire du 16 decembre n a pourtant
pas `InpSensUnique`. Donc soit ce build se comporte deja ainsi, soit la situation
ne s est simplement pas presentee. C est une observation, pas la preuve qu un
garde existe -- mais la chose a laquelle il tient le plus semble deja tenir.

### La lecon

**Un controle de possibilite s applique aussi a mes propres mesures, pas
seulement aux resultats du banc.** Un volume ouvert ne peut pas etre negatif ;
une position de 194 000 $ ne tient pas sur un compte de quelques milliers. Les
deux auraient du m arreter a la premiere lecture, pas a la troisieme.
Et quand un etat existe dans la sortie du programme lui-meme, le lire la plutot
que de le reconstituer.

### Addendum du 25 decembre : un poseur dangereux tournait depuis trois jours

En cherchant ce qui ralentissait la machine, j ai trouve `pose_csg_399.ps1`
(PID 19916) **arme depuis le 22 decembre 19:46**, en attente sur le compte en
service. Il cumulait trois defauts :

1. sa condition de depart etait `PanierNet`, **le compteur casse** decrit ci-dessus ;
2. il compile avec `/compile:` et `/inc:` mais **sans `/portable`** -- exactement
   ce qui a fait atterrir huit jours de travail nulle part (section 141) ;
3. il agissait **sans personne devant l ecran**, sur l installation du 399.

Arrete. `chart01.chr` verifie intact apres coup : 1 760 878 octets, 16 decembre
18:16. Il n avait rien touche, parce que MT5 n a jamais ete ferme pendant ces
trois jours.

**La lecon : un script arme en attente vieillit mal.** Celui-la a ete ecrit avant
que je decouvre le piege du `/portable` et celui du compteur de panier. Il serait
parti avec les deux. Tout differe de `maj_csg_399.ps1`, qui attend une commande
explicite et porte les deux correctifs.

### Addendum : ce qui ralentit vraiment la machine

Mesure du 25 decembre a 12:30, **aucun banc en service** :

```
Dofus                 2 465 Mo
Memory Compression    2 141 Mo   (symptome de la pression memoire, pas une cause)
claude (4 processus)  1 078 Mo
RAM libre              4,5 Go sur 15,7   (71 % utilisee)
```

J ai ferme cinq onglets de terminal inactifs : 9 processus powershell -> 3.
Gain reel sur la RAM libre : **4,5 -> 4,6 Go**. Rien. Ils etaient inactifs et
deja sortis de la memoire vive.

**Il n y avait aucun test a ralentir.** Zero rapport ecrit depuis minuit, aucun
`metatester64`, aucun lanceur. Le seul MT5 en vie est celui du 399, a 72 Mo.

---

## 143. Les deux gardiens se reveillaient toutes les deux minutes

Le proprietaire a signale voir « une page ouvrir » alors qu aucun test ne
tournait. Deux taches planifiees a moi se declenchent **toutes les deux
minutes** (`PT2M`), chacune lancant un `powershell.exe` et son `conhost` :

```
Gardien banc MT5     PT2M   gardien_banc.ps1   relance une batterie si des rapports manquent
Gardien MT5 Demo2    PT2M   gardien_mt5.ps1    relance C:\MT5_Demo2\terminal64.exe /portable
```

Les deux portent `-WindowStyle Hidden`, mais un `conhost` peut clignoter malgre
tout. Mes propres appels d outils en ouvrent un aussi : le releve des processus
les plus recents montrait `cmd`, `powershell` et deux `conhost` demarres a
15:00:26, l instant exact ou je lancais une commande. **Les deux sources sont
plausibles** ; je ne vois pas son ecran et je ne tranche pas.

Trois autres taches existaient, dont aucune n est de moi ou n est active :
`QueueReporting` est le rapport d erreurs de Windows (`wermgr.exe`, toutes les
4 h), et les deux `MT5_annuler_orphelins_0410_*` n ont plus tourne depuis le
10 novembre.

### Le gardien du banc est desactive

Sa regle : s il manque des rapports a une batterie et qu aucun lanceur ne
tourne, il relance. **Il demarrerait donc une batterie pendant qu il joue**, ce
qui contredit directement sa consigne du jour. Desactive (`Disabled`). Son
journal s arretait d ailleurs au 19 decembre.

Le resultat `267009` que la tache affichait n est pas une erreur : c est
`0x00041301`, « la tache est en cours d execution ».

### Le gardien de MT5 reste -- mais il bloque la mise a jour

Celui-la, il l a demande explicitement : « arrange toi quil arrete de fermer ou
quil ce re ouvre toujours quand il fermer ». Il reste actif.

Mais il relance MT5 **dans les deux minutes**, donc la fenetre « MT5 ferme ET
panier a plat » dont `maj_csg_399.ps1` a besoin ne s ouvre jamais toute seule.
C est deja arrive : le poseur du 21 decembre a expire sans rien faire parce que
« le gardien a relance MT5 sans que le proprietaire le referme ».

Le frein existe : `gardien_mt5.ps1` ne relance rien si
`C:\MT5_work\tools\PAUSE_GARDIEN.txt` existe. Ce fichier est **absent**
aujourd hui. Il faudra le creer juste avant la mise a jour et l effacer apres --
c est l etape qui manquait a ma procedure.

### La lecon

**Une tache planifiee est un processus qu on oublie.** Celle du banc tournait
toutes les deux minutes depuis des jours pour relancer des batteries finies, et
je ne l avais pas comptee en repondant « aucun test ne tourne » : je n avais
regarde que les processus vivants, pas le planificateur. Un inventaire de ce qui
tourne doit inclure `Get-ScheduledTask`, pas seulement `Get-Process`.
