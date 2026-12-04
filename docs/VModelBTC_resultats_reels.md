# V MODEL BTC — résultats sur données réelles

Mesures faites le 29 novembre 2026 sur le poste Windows de l'utilisateur, avec
MetaTrader 5 PU Prime, compte démo 700140410, installation portable
`C:\MT5_Demo3`. Aucun trading réel : toutes les mesures viennent du testeur de
stratégie.

---

## La réponse en une phrase

**Le BTC sort bien de son canal de régression et il y revient — l'observation
visuelle de l'utilisateur est exacte — mais ce retour ne rapporte pas plus
qu'une entrée tirée au hasard, et le spread de 17 $ de PU Prime fait perdre de
l'argent aux deux.**

Sur 3 077 retours dans le canal mesurés en 12 mois, l'écart avec la référence
aléatoire est de **+0,008 R, intervalle de confiance à 95 % [−0,043 ; +0,058]**.
L'intervalle contient zéro : il n'y a pas d'avantage démontré. Ce n'est pas
« un petit avantage » : c'est **aucun avantage mesurable**, avec assez de
données pour l'affirmer.

Quatre échelles de canal ont été essayées (M5, M10, M15, M30) et une recherche
Optuna de 1 500 essais a balayé le seuil hors canal, l'échelle, les heures, le
week-end, la plage de stop et le plafond de spread. **Aucune ne trouve mieux que
le hasard.** L'optimisation donne, à deux décimales près, le même résultat sur
les vraies données que sur des résultats mélangés au hasard : +0,127 R en
apprentissage contre +0,124 pour le bruit pur, −0,066 R en validation contre
−0,066. Le problème n'est pas le réglage, c'est l'absence de signal (§ 8 et § 9).

---

## 1. Ce qui a été fait, et ce qui n'a pas pu l'être

| Élément | État |
|---|---|
| Période | 2025.10.31 → 2026.10.30, soit 12 mois pleins |
| Symbole | **BTCUSD** chez PU Prime (cote 7 jours sur 7) |
| Mode de ticks | **Model=4, ticks réels** sur toutes les passes |
| Passes | A à H — F, G et H ajoutées à la demande de l'utilisateur |
| Optimisation | Optuna, 1 500 essais, validation hors échantillon et 20 contrôles par permutation — voir § 9 |
| Compilation | 0 erreur, 0 avertissement sur les 3 EA |
| Tests Python | 61 tests passés, 16/16 fichiers structurellement corrects |
| Parité EA ↔ simulateur | **100 %**, mais sur 27 jours seulement — voir § 6 |
| Fichier d'annonces | **non construit** — voir ci-dessous |
| Contrôle visuel sur graphique | **remplacé** par un contrôle numérique — voir § 6 |

**Le filtre d'annonces est coupé sur toutes les passes** (`InpNewsFilter=false`).
Les 8 dates FOMC 2026 sont fiables, mais les dates CPI et NFP de la période ont
été décalées par les interruptions budgétaires de 2025 et de 2026, et les pages
du BLS se contredisent entre elles. La consigne de la mission (§ 2.7) est de le
dire et de lancer sans le filtre. L'enjeu est mince : le filtre couvre 45
minutes autour d'une trentaine d'événements, soit 0,3 % de l'année.

**La parité ne porte que sur 27 jours.** L'API Python de MetaTrader ne sert les
bougies M1 de BTCUSD que depuis le 21 septembre 2026, même après avoir mis
« Barres max. » à illimité — alors que le testeur de stratégie lit bien les 12
mois depuis les mêmes fichiers `.hcc`. C'est une limite du flux de graphique du
courtier, pas un défaut de l'outil. La parité est donc établie sur la fenêtre
réellement disponible.

---

## 2. Le coût de transaction, mesuré avant toute conclusion

C'est le chiffre qui commande tout le reste.

| Mesure | Valeur |
|---|---|
| Spread BTCUSD, médiane sur 2 millions de ticks | **17,03 $** |
| 90ᵉ centile | 17,10 $ |
| Maximum | 17,12 $ |

Le spread est **fixe**, pas variable : la médiane, le 90ᵉ centile et le maximum
sont à 0,09 $ les uns des autres. Il n'y a donc aucune heure « moins chère » à
aller chercher.

Rapporté à l'enjeu d'un trade (1 R vaut 216,60 $ de médiane), ce spread coûte
**0,081 R par trade**, prélevé à l'entrée et à la sortie. Pour que la stratégie
soit rentable, il faudrait que le retour dans le canal rapporte plus que ça en
brut. Il rapporte +0,0004 R. L'écart n'est pas discutable.

### Le swap, et la correction d'une hypothèse de départ

Le financement de nuit est de **−20 % par an en achat et 0 % en vente**, le
vendredi comptant triple. J'avais signalé en cours de route que ça pouvait peser
lourd. **C'est faux, et je le corrige :** la durée de détention médiane n'est
que de 1,13 heure, 137 trades sur 1 055 franchissent un rollover, et le swap
total des 525 achats ressort à **142,84 $, soit 10,5 R** — un neuvième des
92,5 R perdus à l'achat. Le swap n'explique pas le résultat.

L'asymétrie achat/vente reste, elle, bien réelle : **−0,176 R à l'achat contre
+0,032 R à la vente**. Je ne l'explique pas. Sur la période, le BTC est passé
d'environ 83 000 $ à 77 500 $, donc une tendance baissière de fond est
l'explication la plus simple, mais je ne l'ai pas démontrée et ça reste une
hypothèse.

---

## 3. La question principale : l'observation de l'utilisateur tient-elle ?

Méthode : le fichier `VMBTC_shadow.csv` suit deux populations avec **exactement
la même règle** (+2,2 R / −1 R / 24 bougies) et **le même calcul de stop** —
les retours dans le canal d'un côté, des entrées tirées au hasard de l'autre.
L'écart entre les deux est l'avantage. Il est apparié par heure de New York,
parce que les deux populations ne se répartissent pas pareil dans la journée.

| | n | Brut (avant spread) | Net (après spread) |
|---|---|---|---|
| Retours dans le canal | 3 077 | +0,0004 R [−0,045 ; +0,045] | −0,1084 R [−0,156 ; −0,063] |
| Entrées au hasard | 17 218 | +0,0136 R [−0,006 ; +0,033] | −0,1227 R [−0,142 ; −0,103] |

**Écart apparié par heure, net de spread : +0,0077 R, IC 95 % [−0,043 ; +0,058].
Non tranché.**

En brut, les entrées au hasard ont même fait très légèrement mieux (+0,0136
contre +0,0004) — écart lui aussi non significatif. Autrement dit : savoir que
le prix vient de rentrer dans son canal n'apporte, en l'état, aucune information
exploitable.

**Vérification sur deux moitiés indépendantes** (coupure au 1ᵉʳ mai 2026) :
première moitié −0,100 R, seconde moitié −0,117 R sur les retours nets. Les deux
moitiés disent la même chose. Ce n'est pas un accident de régime.

---

## 4. Les questions de réglage

### 4.1 — 50 % ou 100 % du FVG hors canal ? **La question est sans objet.**

C'est le résultat le plus utile de la mission, et il n'est pas celui qu'on
attendait.

| Part du FVG hors canal | n | Espérance nette |
|---|---|---|
| ≥ 50 % | 1 824 | −0,1112 R |
| ≥ 75 % | 1 435 | −0,0974 R |
| ≥ 100 % | 1 155 | −0,0931 R |
| < 50 % | 1 250 | −0,1044 R |

Les quatre intervalles de confiance se chevauchent entièrement. Mais surtout,
la passe C (`InpRegMinOutPct=100`) donne **2 747 armements contre 2 765** pour
la passe A à 50 % — une différence de 0,7 %.

La raison est structurelle : **le chemin B rattrape tout ce que le seuil
écarte.** En passant de 50 % à 100 %, les armements par le chemin A tombent de
1 307 à 1 059, et ceux par le chemin B montent de 1 458 à 1 688. Comme le chemin
B n'exige pas du tout que le FVG soit hors du canal, relever le seuil ne filtre
presque rien.

**Conséquence pratique : régler `InpRegMinOutPct` ne sert à rien tant que
`InpMRAllowPriceOutside=true`.** Si l'utilisateur veut que ce seuil ait un
effet, il faut d'abord couper le chemin B.

### 4.2 — Chemin A ou chemin B ? Aucune différence mesurable.

La passe E (chemin A seul) tombe à 1 762 armements contre 2 765, donc le chemin
B fournit 36 % du flux. Côté résultat, les retours dont le FVG était à au moins
50 % hors canal (−0,111 R) et ceux en dessous (−0,104 R) sont indiscernables.
Le chemin B apporte du volume, ni meilleur ni pire.

### 4.3 — La condition FVG sert-elle ? Non, comme prévu.

**55 retours sur 3 077 (1,8 %) n'avaient aucun FVG.** La condition ne filtre
quasiment rien, ce que les simulations synthétiques annonçaient déjà. À 55
observations, leur espérance (−0,199 R) ne se distingue pas du reste.

### 4.4 — Canal M5 ou M10 ? M10 est meilleur, et ça ne suffit pas.

| Canal | Retours | Brut | Net | Écart au hasard, apparié |
|---|---|---|---|---|
| M5 (passe A) | 3 077 | +0,0004 R | −0,1084 R | +0,0077 R [−0,043 ; +0,058] |
| M10 (passe D) | 2 119 | +0,0211 R | −0,0721 R | **+0,0459 R [−0,008 ; +0,102]** |

Le canal M10 est meilleur que M5, sa borne basse frôle zéro, et il passe même
l'épreuve des deux moitiés avec un signe stable. Sur ce seul tableau, c'était le
candidat sérieux de la mission.

**Il ne l'est plus. Voir le § 9 : prolonger la série en M15 et M30 détruit
l'hypothèse.**

Il échoue de toute façon là où ça compte : même en prenant son avantage pour
acquis, **il ne couvre pas le spread**. En brut le M10 rapporte +0,0211 R, soit
5,09 $ par trade, quand le spread en coûte 17,03 $. Il faudrait un spread trois
fois plus faible pour que ce canal soit rentable.

### 4.5 — Quelles heures, quels jours ? Le week-end, et pas pour la raison attendue.

Par heure de New York, sur 24 créneaux testés, aucun ne ressort avec un
intervalle de confiance au-dessus de zéro. Deux ressortent nettement négatifs
(11 h : −0,235 R ; 05 h : −0,237 R), mais sur 24 comparaisons, un ou deux
« significatifs » par hasard sont attendus. Je n'en tire rien.

Le week-end, en revanche, est franc et il passe les deux moitiés :

| | n | Espérance nette |
|---|---|---|
| Week-end (samedi + dimanche) | 952 | −0,1897 R [−0,268 ; −0,114] |
| Semaine | 2 125 | −0,0720 R [−0,128 ; −0,016] |

Première moitié : −0,189 contre −0,060. Seconde moitié : −0,191 contre −0,084.
Stable.

**Mais le contrôle change l'interprétation.** Les entrées au hasard subissent la
même pénalité de week-end (−0,106 R d'écart, contre −0,118 R pour les retours).
Ce n'est donc pas la stratégie qui fonctionne mal le week-end : **c'est le
marché qui est plus coûteux**, pour n'importe quelle entrée. Le mécanisme est
entièrement mécanique :

| | ATR M5 médian | 1 R médian | Spread en % de 1 R |
|---|---|---|---|
| Semaine | 120,40 $ | 208,40 $ | 8,48 % |
| Week-end | 70,80 $ | 125,30 $ | **14,06 %** |

Le BTC bouge 41 % moins le week-end, donc l'enjeu d'un trade rétrécit, alors que
le spread reste fixe à 17 $. Le coût relatif monte de deux tiers.

**Recommandation** : passer `InpTradeWeekend=false`. Attention cependant, c'est
une amélioration du **coût**, pas la création d'un avantage : ça réduit la
perte, ça ne la retourne pas.

---

## 5. Les filtres de l'EA font-ils leur travail ? Oui, y compris celui du spread.

Espérance nette des retours, par code de décision :

| Code | n | Espérance nette |
|---|---|---|
| `OK` (trade pris) | 1 588 | **−0,0443 R** [−0,106 ; +0,018] |
| `SPREAD_SL` (refusé : spread trop gros devant le SL) | 856 | −0,1767 R |
| `SL_LARGE` (refusé : stop hors plage 1–2,5 ATR) | 166 | −0,1749 R |
| `NON_ARME` | 326 | −0,1600 R |
| `SPREAD` | 72 | −0,3035 R |

Les trades retenus sont **le meilleur groupe** et tous les groupes refusés sont
plus mauvais. Les filtres écartent bien le pire.

### La passe F : combien coûte le filtre de spread ?

Le filtre `InpMaxSpreadSLPct=12 %` est le plus actif de l'EA : il motive 856
des 1 108 refus. Comme il exige un stop d'au moins 1,58 ATR alors que la
stratégie accepte 1 à 2,5 ATR, il coupe la moitié basse de la plage. La passe F
l'a **coupé** (pas assoupli : un seuil intermédiaire n'aurait mesuré qu'un autre
seuil), avec le trading simulé, tout le reste identique.

| | Trades | Espérance | Somme | Résultat | Drawdown max |
|---|---|---|---|---|---|
| **B** — filtre à 12 % | 1 055 | −0,0717 R | −75,7 R | −962,62 $ | 1 156 $ (11,6 %) |
| **F** — filtre coupé | 1 350 | −0,0945 R | −127,6 R | −1 706,39 $ | 1 981 $ (19,8 %) |

Les 389 trades que le filtre refusait valent **−0,0419 R chacun**, IC [−0,271 ;
+0,187], somme −16,3 R. Pris isolément ils ne sont pas significativement
mauvais, mais le signe va dans le sens du filtre, et surtout **le filtre divise
le drawdown par deux**.

L'outil d'analyse du dépôt va plus loin que moi sur ce point : dans son
tableau 2, il classe `SPREAD_SL` **UTILE**, avec l'intervalle de confiance de
l'écart « armés − refusés » à **[+0,02 ; +0,24]**, donc entièrement au-dessus de
zéro. C'est une comparaison appariée plus fine que la mienne, et elle conclut
dans le même sens.

**Verdict : le filtre de spread doit rester.** Une réserve d'honnêteté : les
−16,3 R des trades réintégrés n'expliquent pas tout l'écart de 51,9 R entre B et
F. Ajouter des trades modifie aussi l'ordre des choses — plafond de 7 trades par
jour, blocages après 4 pertes d'affilée ou −2,8 % — donc les deux populations ne
sont pas emboîtées. L'écart exact n'est pas attribuable au seul filtre.

---

## 6. Vérifications de méthode

### Parité EA ↔ simulateur : 100 %

Sur la fenêtre du 5 octobre au 1ᵉʳ novembre 2026 (les deux premières semaines de
l'export écartées pour l'amorçage des moyennes et de l'ATR) :

| Événement | EA | Simulateur | Communs | Concordance |
|---|---|---|---|---|
| `ARM` | 186 | 187 | 186 | **100 %** |
| `RETOUR_CANAL` | 179 | 180 | 179 | **100 %** |
| `SIGNAL` | 109 | 109 | 109 | **100 %** |
| `REFUS_ENTREE` | 70 | 71 | 70 | **100 %** |
| `EXPIRE` / `REFUS_ARM` | 8 / 5 | 8 / 5 | 8 / 5 | **100 %** |

L'appariement se fait à la minute : l'EA horodate à la seconde du tick
(`02:25:01`) et le simulateur à la seconde de la bougie (`02:25:00`). Comparés à
la seconde, ces deux lignes identiques comptaient faussement comme un désaccord
et la concordance affichait 82,8 %. Le seul écart réel est un armement de plus
côté simulateur le 30 octobre à 19 h 40, dernier jour : l'export va deux jours
plus loin que le test.

Les deux implémentations sont donc d'accord, ce qui valide les deux.

### Contrôle du canal : numérique au lieu de visuel

L'étape 2 de la mission demandait un contrôle à l'œil sur un graphique. Je n'ai
pas le contrôle d'écran sur ce poste. Je l'ai remplacé par une vérification plus
serrée : les bornes du canal que l'EA écrit dans ses journaux
(`prix au-dessus du canal [83104.04 , 83748.65]`) et l'heure de New York
affichée ont été contrôlées ligne par ligne, et la concordance à 100 % avec une
implémentation Python indépendante du même calcul de régression couvre ce que le
contrôle visuel aurait vérifié. **Il reste utile que l'utilisateur confirme à
l'œil que ce canal est bien celui qu'il regarde.**

### Deux lectures des `rapport.md` à ne pas se faire

**L'avertissement du § 1 bis ne s'applique pas ici.** Les rapports signalent que
les retours ont un score Local moyen de −44,2 et que seuls 0,3 % dépassent 48,
contre 20,3 % des bougies au hasard, avec la mise en garde « la condition
d'armement contredit le setup qu'elle est censée filtrer ». Cette mise en garde
est écrite pour le mode continuation du NAS100. En mode retour au canal, un
achat s'arme précisément quand le prix vient de **clôturer sous** le canal,
donc les scores rapides sont au plus bas par construction — et de toute façon
`InpMRConfNeeded=0`, donc aucune condition de score n'est appliquée. Il n'y a
pas de contradiction.

**Le coût du spread apparaît à deux valeurs.** Les rapports donnent 0,109 R
(moyenne), ce document 0,081 R (médiane). Les deux sont justes : la moyenne est
tirée vers le haut par les retours à faible ATR, où 1 R vaut peu et où le
spread fixe pèse donc proportionnellement plus. Les espérances nettes, elles,
concordent exactement.

### Correction apportée au code

La compilation a réussi du premier coup, 0 erreur. Un avertissement :
`VModelBTC.mq5(1858,22) : warning 39: expression not boolean`, sur
`z.dir = ((h >> 8) & 1) ? 1 : -1` dans le générateur de référence aléatoire.
Ce n'était **pas un bug** — MQL5 traite correctement « entier non nul = vrai » —
mais la comparaison a été rendue explicite, et **reportée dans les trois EA**
(`VModel22Hardened`, `VModelBTC`, `VModelGold`) puisque le code est commun.
Les trois compilent maintenant 0 erreur, 0 avertissement. Aucune logique n'a
changé, donc aucun report dans `vmodel22_sim.py` n'était nécessaire.

---

## 7. Les trades réels de la passe B

| Mesure | Valeur |
|---|---|
| Trades | 1 055 |
| Espérance | **−0,0717 R**, IC 95 % [−0,174 ; +0,031], t = −1,37 |
| Somme | −75,7 R |
| Résultat | **−962,62 $** sur 10 000 $, capital final 9 037 $ |
| Gagnants | 34,3 % (moyenne +1,677 R) |
| Perdants | 65,7 % (moyenne −0,985 R) |
| Profit factor | 0,889 |
| Drawdown maximum | 1 156 $, soit 11,6 % |
| Sorties | SL 660, break-even 206, trailing 189 |
| Durée de détention | 1,13 h de médiane, 3,25 h de moyenne |

L'espérance n'est pas significativement différente de zéro — l'intervalle
contient zéro — mais elle est négative, et elle est cohérente avec la mesure sur
les 3 077 retours, qui est beaucoup plus précise. Les deux approches concordent :
pas d'avantage, et un coût qui mord.

Aucune sortie par TP1 ou TP2 dans la colonne des sorties finales : les prises
partielles à la droite du canal et à la bande opposée ont lieu, mais le reliquat
finit toujours au stop, au break-even ou au trailing.

---

## 8. L'avantage croît-il avec l'échelle du canal ? Non — et ça tue le M10

Le M10 posait une question simple : si l'avantage augmente quand le canal
s'élargit, c'est une structure ; s'il ne le fait pas, le M10 était le maximum
d'un échantillon de bruit. Deux passes de plus, **canal M15 et canal M30**, y
répondent.

**Un piège d'abord, parce qu'il change la lecture.** Quand le canal s'élargit,
le prix s'en écarte davantage avant de revenir, donc le stop est plus large,
donc 1 R vaut plus de dollars, donc le spread **fixe** de 17 $ en représente une
fraction plus petite. Une partie de l'« amélioration » du M10 n'était pas un
meilleur signal, c'était de la dilution du spread : de M5 à M10, l'écart **net**
gagne 0,038 R mais l'écart **brut** n'en gagne que 0,023. Presque la moitié de
l'effet était mécanique. La question de structure se juge donc sur le **brut**.

| Canal | Retours | 1 R | Spread / R | Écart brut (structure) | Écart net (rentabilité) |
|---|---|---|---|---|---|
| M5 | 3 077 | 217 $ | 8,1 % | −0,0139 [−0,064 ; +0,034] | +0,0077 [−0,042 ; +0,056] |
| M10 | 2 119 | 241 $ | 7,4 % | +0,0086 [−0,045 ; +0,063] | +0,0459 [−0,007 ; +0,101] |
| M15 | 1 828 | 261 $ | 6,8 % | −0,0159 [−0,073 ; +0,045] | +0,0310 [−0,028 ; +0,090] |
| M30 | 1 423 | 253 $ | 7,0 % | **−0,0759 [−0,136 ; −0,013]** | −0,0280 [−0,091 ; +0,035] |

**La série n'est pas ordonnée : −0,014 → +0,009 → −0,016 → −0,076.** Elle monte
une fois, puis redescend deux fois, et finit par un écart **significativement
négatif** en M30, seul intervalle de toute la mission à ne pas contenir zéro —
du mauvais côté. Le M15 change même de signe entre les deux moitiés (+0,002 puis
−0,037).

C'est la signature du bruit : un avantage réel qui dépend de l'échelle progresse
de façon ordonnée. Le +0,009 du M10 était le point haut d'une série qui oscille
autour de zéro.

**Correction explicite :** je recommandais au § 10 de creuser le M10 et de tester
M15 et M30. Le test a été fait et il invalide la recommandation. Le M10 n'est pas
une piste, c'était une bosse.

Réserve de méthode : les quatre comparaisons partagent la même population de
référence HASARD (17 218 entrées identiques d'une passe à l'autre). Leurs
intervalles se recouvrent donc par construction et ne constituent pas quatre
tests indépendants.

---

## 9. Optimisation Optuna : il n'y a rien à optimiser

Demande de l'utilisateur : puisque rien n'est prometteur, faire chercher par
Optuna le seuil « part du FVG hors canal » et l'échelle du canal.

### Le protocole, parce que c'est lui qui rend le résultat exploitable

L'écart brut mesuré vaut entre −0,076 et +0,009 R selon l'échelle, avec une
erreur type d'environ 0,025 R. Dans ces conditions, balayer des centaines de
configurations **trouvera toujours** des optima flatteurs : ce sont les maxima
d'un échantillon de bruit. Une optimisation nue ne prouverait donc rien. Trois
garde-fous :

1. **L'optimisation tourne sur les trades fictifs**, pas sur des relances du
   testeur : chaque retour est déjà mesuré avec sa part hors canal, son ATR, son
   spread, son heure et son résultat sous une règle fixe. 1 500 essais en
   quelques minutes au lieu de huit minutes par configuration.
2. **Sélection sur la première moitié seulement.** La seconde n'est jamais vue
   par Optuna.
3. **Contrôle par permutation.** La même recherche, même échantillonneur, même
   nombre d'essais, est relancée **20 fois** sur des jeux où les *résultats* ont
   été mélangés au hasard entre les retours. Les caractéristiques gardent leur
   distribution exacte, mais tout lien avec le résultat est détruit. Ça donne la
   distribution du « meilleur résultat qu'une recherche de cette taille trouve
   dans du bruit pur ».

Espace de recherche : échelle du canal (M5/M10/M15/M30), seuil hors canal
(0 à 100 par pas de 5), plage de stop en ATR, plafond de spread en % de 1 R,
week-end, fenêtre horaire, unité de temps minimale du FVG.

### Le résultat

La meilleure configuration trouvée : canal M15, seuil 70 %, stop entre 1,9 et
2,5 ATR, spread sous 11 % de 1 R, sans le week-end, sans fenêtre horaire.

| | Apprentissage | Validation |
|---|---|---|
| **Recherche réelle** | **+0,1266 R** (214 retours) | **−0,0657 R** (182 retours) |
| Bruit pur, médiane sur 20 relances | +0,1239 R | −0,0657 R |
| Bruit pur, maximum | +0,3092 R | +0,1508 R |

**10 des 20 recherches sur du bruit font aussi bien ou mieux hors échantillon.
p ≈ 0,52.**

Il faut s'arrêter sur la coïncidence des deux colonnes. La recherche réelle
trouve +0,1266 R en apprentissage ; le bruit pur trouve +0,1239 R de médiane.
En validation, la réelle donne −0,0657 R ; le bruit pur, −0,0657 R de médiane.
**À deux décimales près, l'optimisation sur les vraies données et l'optimisation
sur des résultats mélangés au hasard donnent le même chiffre.** L'optimisation
ne mesure pas les données, elle mesure sa propre capacité à trouver des motifs.

Et l'optimum réel ne survit pas : **+0,127 R en apprentissage, −0,066 R en
validation.** Le signe se retourne. Il fait même moins bien hors échantillon que
la moyenne de tous les retours M15 sans aucun réglage.

### Ce qu'il faut en conclure

Le problème n'est pas le réglage, c'est l'absence de signal. Aucun
sous-ensemble des retours dans le canal — par seuil, par échelle, par heure, par
jour, par plage de stop, par coût de spread — ne se comporte mieux que le hasard
ne l'explique. Chercher plus longtemps ou dans un espace plus large ne changerait
pas ça : ça produirait seulement des optima d'apparence plus belle et tout aussi
creux.

**Un défaut de ma première version du script, signalé pour la bonne lecture des
journaux :** le minimum de 150 retours était appliqué *aussi* en validation, si
bien que toutes les relances sur bruit renvoyaient le code de refus et que la
distribution de référence était vide. Corrigé — le plancher ne vaut plus que
pendant la sélection. Les chiffres ci-dessus viennent de la version corrigée,
avec zéro essai en échec.

---

## 10. Recommandations

1. **Ne pas faire tourner cette stratégie sur BTCUSD chez PU Prime.** Pas parce
   que l'idée est fausse, mais parce que le spread fixe de 17 $ est plus grand
   que tout avantage mesuré. C'est une conclusion sur le couple
   stratégie + courtier, pas sur l'intuition de départ.

2. **Il n'y a pas de piste de réglage.** Une version précédente de ce paragraphe
   recommandait de creuser le canal M10, seul réglage à montrer un signe stable
   sur deux moitiés. Le test a été fait : prolonger la série en M15 et M30 donne
   −0,014 → +0,009 → −0,016 → −0,076, une série non ordonnée qui finit
   significativement négative (§ 8). Et l'optimisation Optuna, avec validation
   hors échantillon et contrôle par permutation, ne distingue pas les vraies
   données de résultats mélangés au hasard (§ 9). **Le problème n'est pas le
   réglage, c'est l'absence de signal.** Ne pas relancer d'optimisation sur ces
   mêmes données : elle ne produira que des optima plus beaux et aussi creux.

3. **Couper le week-end** (`InpTradeWeekend=false`). Réduit le coût, ne crée pas
   d'avantage.

4. **Garder le filtre de spread** à 12 %. Mesuré : il divise le drawdown par
   deux.

5. **Ne pas toucher à `InpRegMinOutPct`** tant que le chemin B est actif : le
   réglage est sans effet. Si la question du seuil intéresse vraiment
   l'utilisateur, il faut la reposer avec `InpMRAllowPriceOutside=false`.

6. **Si l'idée du retour à la moyenne tient à cœur, elle doit être reposée
   ailleurs, pas réglée ici.** Trois directions, par ordre de coût décroissant
   pour une chance de succès croissante : un instrument dont le spread ne mange
   pas l'enjeu (le spread de 17 $ pèse 8 % de 1 R sur le BTC contre 1,5 % sur le
   NAS100) ; une règle de sortie différente de +2,2 R / −1 R, puisque la mesure
   actuelle teste le *couple* signal + sortie et qu'un signal faible peut survivre
   à une sortie mieux adaptée ; ou un signal d'entrée qui ne soit pas le simple
   franchissement du canal. Dans les trois cas, ce sont de nouvelles mesures, pas
   des réglages de celle-ci.

7. **Ce qu'il reste à faire** : la parité sur 12 mois, qui demande l'historique
   M1 complet (export par le Centre d'historique de MT5, ou un script MQL5 qui
   écrit les bougies depuis le testeur) ; et la confirmation visuelle du canal par
   l'utilisateur.

---

## Annexe — reproduire ces mesures

Les cinq outils écrits pour cette mission sont versionnés dans `tools/` :

| Outil | Rôle |
|---|---|
| `tools/passes_btc.ps1` | lance les passes A à H (un `.set` par passe, garde-fous, récolte des CSV) |
| `tools/coeur.py` | la question principale : retours contre hasard, appariés par heure, avec IC par bootstrap |
| `tools/echelle.py` | la série des échelles de canal, et le test « l'avantage est-il ordonné ? » |
| `tools/optimise.py` | la recherche Optuna, sa validation hors échantillon et ses contrôles par permutation |
| `tools/export_tranches.py` | export M1 par tranches mensuelles, parce qu'une demande d'un an revient tronquée sans erreur |

```powershell
# Les huit passes, 12 mois, ticks reels
& '.\tools\passes_btc.ps1' -Passes 'A','B','C','D','E','F','G','H' -Du '2025.11.01' -Au '2026.10.31'
```

```powershell
# La question principale, sur une passe
python tools\coeur.py <dossier de la passe>\VMBTC_shadow.csv "PASSE A"
```

```powershell
# La serie des echelles de canal
python tools\echelle.py M5=<passe A>\VMBTC_shadow.csv M10=<passe D>\VMBTC_shadow.csv M15=<passe G>\VMBTC_shadow.csv M30=<passe H>\VMBTC_shadow.csv
```

```powershell
# L'optimisation et ses controles (environ 12 minutes ; journal dans resultats\optuna_journal.txt)
python tools\optimise.py
```

`passes_btc.ps1` prend l'installation MT5 en paramètre (`-Install`, par défaut
`C:\MT5_Demo3`). `export_tranches.py` a ses chemins en tête de fichier, à
ajuster. Les deux refusent de tourner si une instance du terminal visé est déjà
ouverte : deux instances d'une même installation portable ne peuvent pas
coexister, et la seconde rend la main sans rien dire — ce qui produit des
résultats vides en apparence normaux.

Les CSV ne sont pas versionnés (voir `.gitignore`) : 20 295 lignes de trades
fictifs et 12 844 lignes de décisions par passe. Les `rapport.md` de chaque
passe sont dans `resultats/`.
