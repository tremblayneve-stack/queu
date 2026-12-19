# V MODEL v2.3 Hardened — retour au canal (et continuation)

EA autonome : `MQL5/Experts/Queu/VModel22Hardened.mq5`
Preset : `MQL5/Presets/VModel22_NAS100_M5.set`
Instrument : **NAS100.s (PU Prime)**, graphique **M5**, magic `20261150`.

> Mode par défaut : **signaux seulement** (`InpTradeEnabled = false`). Le plan
> de trade est dessiné sur le graphique, écrit dans le journal Experts et dans
> `VMODEL22_decisions.csv`. Aucun ordre n'est envoyé.

## Deux modes (`InpMode`)

| Mode | Idée | Défaut |
|---|---|---|
| `VM_MODE_REVERT` — **retour au canal** | Peu importe la tendance : un FVG **sous** le canal de la chaîne de régressions arme un **ACHAT**, un FVG **au-dessus** arme une **VENTE**. On mise sur le retour du prix vers le canal, puis au-delà. | **oui** (v2.3) |
| `VM_MODE_CONT` — continuation | La spécification v2.2 d'origine : retour dans un FVG neuf dans le sens de la tendance multi-timeframe. | non |

### Mode retour au canal, en détail

1. **Le canal** : régression linéaire des clôtures sur `InpRegTF` (défaut
   **M5** ; M10, M15 ou tout autre timeframe possible), échelon 8N de la chaîne
   N/2N/4N/8N (160 bougies, N = 20, soit environ 13 h en M5), bandes = droite ±
   2 × dispersion. Un seul canal pour tout l'EA, ajusté sur les bougies déjà
   fermées et prolongé jusqu'à l'instant présent. Il est affiché dans le
   tableau de bord (bas, droite, haut, et position du prix).
2. **Ce qui arme un ACHAT** (inverse pour une VENTE) : une bougie M5 clôture
   **sous** le canal, et un FVG actif (M5, M15, M30 ou H1, haussier ou
   baissier, pas déjà utilisé) remplit l'une des deux conditions :
   - **chemin A** : au moins `InpRegMinOutPct` (50 %) du FVG est sous le canal,
     mesuré à la création du FVG ;
   - **chemin B** (`InpMRAllowPriceOutside`) : le FVG est moins sorti, mais la
     bougie le travaille (chevauche sa zone) alors que le prix est hors du canal.
3. **Entrée** : à la clôture de la **première bougie M5 qui revient dans le
   canal**, dans les `InpMRArmMinutes` (120 min). Les confirmations M5 sont
   optionnelles (`InpMRConfNeeded`, 0 par défaut). La fenêtre 10:00–15:00 NY,
   les annonces et les protections sont vérifiées au moment de l'entrée.
   Les scores de tendance ne filtrent pas, mais ils sont journalisés pour
   mesurer si la tendance compte quand même.
4. **Stop** : sous le plus bas atteint depuis l'armement (ou pivot M5/M15),
   + 3 pts, borné 20..42 pts.
5. **Objectifs** : TP1 = **droite de régression** (30 % fermés, puis SL au
   break-even + 0,5) ; TP2 = **bande opposée** (30 %) ; le reste en trailing
   sous les pivots M5 au-delà. Pas de TP broker. Refus si la bande opposée est
   à moins de `InpMRMinRewardR` (1 R), ou si le prix a déjà dépassé la droite.
6. Les FVG ne sont pas « invalidés » par une clôture au-delà de leur bord dans
   ce mode : ils restent utilisables jusqu'à leur âge maximum.

**Trades fictifs du mode retour** : une ligne par retour du prix dans le canal,
**avec ou sans** FVG. Code `OK` = trade pris ; `SANS_FVG` = retour sans
condition FVG ; `FENETRE`, `ANNONCE`, `SL_LARGE`, `CIBLE`… = motif du refus.
Comparer `OK` à `SANS_FVG` dit si la condition FVG apporte quelque chose par
rapport à un simple retour dans le canal.

## Installation

1. Copier `VModel22Hardened.mq5` dans `MQL5/Experts/Queu/` et le preset dans `MQL5/Presets/`.
2. Compiler dans MetaEditor (**F7**). Fichier autonome, seule dépendance : `Trade/Trade.mqh`.
3. Attacher à un graphique NAS100.s M5, charger le preset.
4. Journaux : `Fichier → Ouvrir le dossier de données commun → Files` :
   `VMODEL22_trades.csv` et `VMODEL22_decisions.csv` (séparateur `;`).

## Heure New York

| `InpTimeMode` | Principe | Testeur |
|---|---|---|
| `VM_TIME_NY_ALIGNED` (défaut) | serveur = NY + `InpAlignedShiftH` h toute l'année (PU Prime : GMT+2/+3 calé sur les dates DST US → 7 h) | identique |
| `VM_TIME_AUTO` | décalage serveur/GMT mesuré en direct, puis UTC → NY selon les règles DST US | repli sur ALIGNÉ |
| `VM_TIME_MANUAL` | décalage GMT fixe du serveur (+1 h l'été US si coché) | identique |

Le tableau de bord affiche l'heure NY calculée : **vérifiez-la** contre une
horloge de New York avant toute autre chose.

## Ce que fait l'EA, bougie M5 par bougie M5

1. **Structure et scores** sur M1, M5, M15, M30, H1, H4 (bougies fermées
   seulement ; un pivot de longueur L n'est utilisé qu'après la clôture des L
   bougies de droite).
   Score = 40·structure + 20·HH/HL + 15·EMA 20/50/100/200 + 15·pente EMA20 +
   10·momentum 8 bougies, divisé par 2 en consolidation.
   Local = .25 M1 + .40 M5 + .35 M15 ; Supérieur = .30 M30 + .35 H1 + .35 H4 ;
   Global = .65 Local + .35 Supérieur.
2. **FVG** M5/M15/M30/H1 (M1 et H4 calculés, n'arment pas), tailles min
   8/14/20/28 points, âge max 120 bougies de leur timeframe.
3. **Armement** au premier touch d'un FVG *neuf* : âge ≥ 4 bougies, Local ≥ 48,
   Global ≥ 28, garde Supérieur ≤ −52 ⇒ Local ≥ 62, M5 > −50, fenêtre
   10:00–15:00 NY. Le touch consomme le FVG, qu'il arme ou non.
4. **Confirmations** : 2 bougies M5 distinctes parmi BOS (swing L3 < 25 bougies),
   IFVG (FVG contraire ≤ 20 bougies), pin bar, engulfing, double bottom/top
   (≥ 0,7 ATR, contexte contraire). Annulation si clôture au-delà du bord opposé,
   expiration après 60 min.
5. **Entrée** après revalidation complète (scores, fenêtre, limites, spread).
6. **Gestion** : 30 % à 2,2 R + BE +0,5 ; 30 % à 3,5 R ; trailing pivot M5 L3
   ± 3 pts ; TP3 broker sur la liquidité ; fermeture 16:25 NY ; coupure à
   −2,8 % journalier (réalisé + latent, ce magic uniquement).

## Choix d'interprétation (là où la spécification laisse du jeu)

Ces points sont codés tels quels ; chacun est un paramètre ou une fonction
isolée, facile à changer.

- **Unités** : « points » = points d'indice (1.0 de prix NAS100), via
  `InpIndexPoint`. Ce ne sont pas des `_Point` broker.
- **Âge minimum de 4 bougies** : compté en bougies du timeframe *du FVG*
  (cohérent avec l'âge max de 120). Un FVG H1 arme donc au plus tôt 4 h après sa
  création.
- **Fenêtre d'armement** : jugée sur l'heure d'ouverture de la bougie de touch
  (10:00 ≤ ouverture < 15:00). L'entrée exige l'heure courante < 15:00.
- **Plusieurs FVG touchés sur la même bougie** : priorité au timeframe le plus
  élevé, puis au plus grand. Les autres sont consommés et journalisés en refus.
- **Confirmations** : une bougie compte pour une confirmation même si plusieurs
  types y apparaissent (tous sont journalisés).
- **Stop loss** : candidats dans l'ordre — plus bas depuis l'armement (M5),
  dernier pivot M5 L3, dernier pivot M15 L3. Le premier ≤ 42 pts est retenu,
  puis porté à 20 pts minimum. Aucun ≤ 42 ⇒ trade refusé.
- **TP3** : liquidité = pivots non balayés M5 (L3), M15, M30, H1, H4 et
  haut/bas de la veille ; on prend le plus proche offrant ≥ 4 R après le
  retrait de 1,5 pt, sinon 4,5 R.
- **Ventes** : SL et TP3 décalés du spread courant (ils se déclenchent au Ask).
- **Partiels** : 30 % du volume *initial*. Si le lot minimum l'empêche, le
  palier est franchi sans fermeture (journalisé) et le BE s'applique quand même.
- **Mode signaux** : chaque signal compte dans le maximum de trades du jour
  (pour que le rythme des signaux reflète celui du trading réel).
- **Pertes consécutives** : remises à zéro chaque jour de trading (17:00 NY).
- **InpMaxPositions** : la gestion suit une seule position ; la valeur est
  forcée à 1.

## Journaux

`VMODEL22_decisions.csv` — une ligne par décision : `ARM`, `REFUS_ARM`,
`CONFIRM`, `ANNUL`, `EXPIRE`, `ENTREE`, `SIGNAL`, `REFUS_ENTREE`, `TP1`, `TP2`,
`BE`, `TRAIL`, `SORTIE_FORCEE`, `SORTIE`, `STOP_JOUR` (+ `ETAT` si
`InpLogEveryBar`). Colonnes : heures serveur/NY, sens, FVG (tf, bornes, âge),
les 3 scores agrégés et les 6 scores, états M5/M15, spread, confirmations,
raison exacte.

`VMODEL22_trades.csv` — une ligne par trade fermé : ouverture/fermeture NY,
sens, zone FVG, confirmations, scores à l'entrée, entrée/SL/distance,
TP1/TP2/TP3 et source, lot, risque, spread, paliers atteints, MFE/MAE (R),
profit (argent et R), raison de sortie (`SL`, `BE`, `TRAIL_SL`, `TP3`,
`FERMETURE_1625`, `PERTE_JOUR`, `MANUEL`…).

## Mesurer avant d'optimiser (v2.21)

Trois fichiers de plus pour savoir **quelles règles servent vraiment**.

### Trades fictifs — `VMODEL22_shadow.csv`

Chaque premier touch d'un FVG neuf (armé **ou refusé**) est suivi comme un
trade fictif, avec une règle unique : entrée à la clôture de la bougie de touch,
1 R = extrême de cette bougie + 3 pts (borné 20..42), sortie à +2,2 R ou −1 R,
sinon valorisation après 24 bougies M5. La colonne `code` dit pourquoi le touch
a été refusé (`LOCAL`, `GLOBAL`, `AGE`, `FENETRE`, `ANNONCE`, `CONCURRENT`…)
ou `OK` s'il a armé. On peut alors comparer les refusés aux armés : un filtre
dont les refusés font aussi bien que les armés ne sert à rien.

Les lignes `HASARD` sont la **référence** : une bougie M5 sur 6, sens tiré au
hasard (tirage déterministe, identique dans l'EA et le simulateur), même règle
de sortie. Un edge réel = des touches qui font mieux que le HASARD aux mêmes
heures.

### Filtre d'annonces

`InpNewsFilter` bloque armement et entrée de 15 min avant à 30 min après chaque
annonce d'impact ≥ 3 listée dans `Common\Files\VMODEL22_news.csv` (format et
exemple : [`VMODEL22_news_exemple.csv`](VMODEL22_news_exemple.csv)). Le FOMC
tombe à 14:00, en pleine fenêtre d'entrée. Le calendrier MQL5 ne fonctionne pas
dans le testeur : un fichier sert aux deux.

### Version et empreinte

Chaque ligne des trois CSV se termine par `version;params` : la version de
l'EA et une empreinte (FNV-1a) de tous les paramètres de décision. Deux lignes
avec la même empreinte viennent exactement du même réglage. **Après une mise à
jour, supprimez les anciens CSV** (les colonnes ont changé).

### Mode continuation : filtre canal (v2.22)

En mode continuation seulement : un setup ne s'arme que si **au moins 50 % du
FVG est hors du canal de régression** (`InpRegFilterOn`).

- Canal : régression OLS des clôtures sur l'échelon `InpRegRung` de la chaîne
  N, 2N, 4N, 8N (défaut : 8N = 160 bougies, N = 20), bandes = droite ±
  `InpRegChannelMult` × dispersion (défaut 2, erreur-type). Même calcul que
  `Regression.mqh` ; `InpRegDevMode = VM_DEV_PINE` reproduit l'indicateur
  TradingView de LonesomeTheBlue.
- Mesuré avec le canal unique (`InpRegTF`), à la **création** du FVG : pas de
  repaint, la valeur ne bouge plus ensuite.
- `InpRegSide` : `VM_REG_ANY` (défaut, l'un ou l'autre côté),
  `VM_REG_COUNTER` (côté opposé au trade : FVG haussier sous la bande basse,
  repli profond), `VM_REG_WITH` (côté du trade : FVG haussier au-dessus de la
  bande haute, extension).
- Refus journalisé avec le code `CANAL`. Les colonnes `reg_hors_pct`,
  `reg_contre_pct` et `reg_sens_pct` du fichier des trades fictifs sont
  remplies **même filtre coupé** : la section « 3 bis » du rapport d'analyse
  dit si le filtre améliore réellement les résultats, pour chaque côté et
  pour les seuils 25 / 50 / 75 %.

### Option `InpYoungTouchConsumes`

`true` (défaut, lecture stricte de la spécification) : un touch survenant avant
l'âge minimum de 4 bougies « brûle » le FVG. `false` : ce touch ne compte pas,
le FVG reste neuf. Voir les résultats de simulation pour l'effet.

## Outils hors MetaTrader

| Outil | Rôle |
|---|---|
| `tools/vmodel22_sim.py` | Copie Python de la logique de l'EA. Tourne sur des bougies M1 exportées de MT5 ou synthétiques, écrit les mêmes trois CSV. `compare` mesure la concordance des décisions EA / simulateur. |
| `tools/vmodel22_analyze.py` | Rapport : edge vs HASARD (apparié par heure), valeur de chaque filtre, variables prédictives (corrélation de rang, permutation, Bonferroni), balayage du seuil Local, découpages, taille d'échantillon nécessaire, trades, entonnoir. IC par bootstrap **par jour**. |
| `tools/tests/test_vmodel22.py` | 44 tests : mode retour au canal, canal de régression, heure NY/DST, pivots, BOS/CHoCH, FVG, trades fictifs, gestion, absence de regard vers le futur, cohérence EA/simulateur (valeurs par défaut, colonnes, tirage HASARD, preset), analyseur, contrôles négatif et positif de bout en bout. |

```
python3 -m pytest tools/tests/test_vmodel22.py -q
python3 tools/vmodel22_sim.py run --m1 NAS100_M1.csv --point 0.01 --out sim_nas
python3 tools/vmodel22_analyze.py --shadow VMODEL22_shadow.csv --trades VMODEL22_trades.csv \
        --decisions VMODEL22_decisions.csv --out rapport.md
python3 tools/vmodel22_sim.py compare ea/VMODEL22_decisions.csv sim_nas/VMODEL22_decisions.csv
```

Résultats sur données synthétiques : [VModel22_resultats_simulation.md](VModel22_resultats_simulation.md).

## Redémarrage

Position (ticket, R initial, palier, BE en attente, MFE/MAE, TP) et compteurs
du jour sont dans les GlobalVariables `VM22_<magic>_*` ; les textes (zone FVG,
confirmations, source TP3) dans `Common\Files\VMODEL22_ctx_<magic>.txt`. Une
position du magic sans trace persistante est adoptée (palier estimé depuis le
SL). En testeur, ces variables sont effacées à chaque passe.

## Avant de passer en réel

1. Vérifier l'heure NY affichée et le spread typique de NAS100.s.
2. Laisser tourner en signaux, puis lire `VMODEL22_decisions.csv` : quelle
   condition refuse le plus ? Les refus ont-ils du sens sur le graphique ?
3. Backtester en « Chaque tick basé sur les ticks réels » ; la gestion
   (partiels, BE, trailing) est tick par tick.
4. Démo, puis réel avec `InpTradeEnabled = true` au risque par défaut (0,16 %).

Aucune performance n'est promise : la spécification vise une espérance proche
de zéro ou légèrement positive après spread, et des données propres pour itérer.
