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

## 6. Ce qui reste à prouver

1. **La parité EA ↔ simulateur sur 12 mois**, qui demande l'historique M1
   complet. Le flux de graphiques du courtier ne sert BTCUSD M1 que depuis le
   21 septembre 2026 ; il faudrait un script MQL5 qui vide les bougies depuis
   l'intérieur du testeur.
2. **Le swap réellement mesuré** plutôt qu'estimé : ajouter une colonne swap au
   journal des trades, ou dépouiller l'historique des deals du testeur.
3. **Le chargement effectif du `VM22_live.set` corrigé par le robot en direct**,
   qui n'aura lieu qu'à son prochain redémarrage. Vérifié chargeable sur une
   copie dans Demo3, pas encore sur l'instance en production.
