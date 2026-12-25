# FVG Liquidity Engine — NAS100 (`FvgLiquidityEngine.mq5`)

> **ABANDONNE (4 decembre 2026).** Le banc de mesure a rendu son verdict :
> les treize idees FVG ont ete mesurees contre le hasard apparie par heure NY et
> par sens, sur quatre indices et 491 jours, et **aucune n'a ete retenue**. Les
> p-values du meilleur ecart valent 0,060 / 0,140 / 0,598 / 0,123 -- jamais 0,05.
>
> Ce robot **n'a jamais ete compile**, et il ne le sera pas : il n'y a pas de
> robot minimal a en tirer, puisqu'il ne reste aucune idee retenue. Voir la
> section 26 du registre et `docs/resultats/fvg_banc.md`. Le document ci-dessous
> est conserve comme trace de ce qui a ete mesure, pas comme specification.

Robot MT5 qui lit les **Fair Value Gaps (FVG)** comme des déséquilibres de
liquidité, dans leur contexte, au lieu de les traiter comme des signaux isolés.

> **Statut honnête.** Le code n'a **pas encore été compilé** (écrit dans un
> conteneur Linux sans MetaTrader) et **aucun avantage n'est prouvé**. Les
> mesures précédentes sur le NAS100 (registre, sections 6 et 7) n'ont trouvé
> **aucun avantage** aux entrées sur FVG, et le retour au canal faisait même
> moins bien que le hasard. Ce robot apporte des filtres nouveaux (liquidité,
> sweeps, order blocks, score), mais il doit être mesuré avant toute confiance.
> C'est pourquoi il enregistre lui-même des trades fictifs et une référence
> HASARD, et démarre en mode **SIGNAUX SEULEMENT**.

---

## 1. La logique, en clair

### 1.1 Trois unités de temps

| Unité | Rôle |
|---|---|
| **HTF** (H1 par défaut) | Le **biais** : cassure de structure (BOS / CHoCH) sur pivots confirmés, plus hauts / plus bas croissants (HH/HL) ou décroissants, zone **premium / discount** (au-dessus / en dessous du milieu du dernier range). Order blocks HTF. |
| **MTF** (M15) | Les **FVG qui comptent**, les order blocks, la **liquidité** : plus haut / plus bas de la veille (PDH/PDL), haut / bas de l'Asie et de Londres, equal highs / equal lows, swings. Les **sweeps** (mèche au-delà d'un niveau, clôture revenue en deçà). |
| **LTF** (M5) | Le **contact** avec le FVG M15, la **confirmation** (rejet, engulfing, absorption), l'entrée, le stop, la gestion. |

### 1.2 Détection des FVG (3 bougies, sans regard vers le futur)

- **Haussier** : bas de la bougie 3 > haut de la bougie 1 → zone `[haut 1 ; bas 3]`.
- **Baissier** : haut de la bougie 3 < bas de la bougie 1 → zone `[haut 3 ; bas 1]`.
  (bougie 1 = la plus ancienne. C'est la définition standard ; l'énoncé inversait
  les indices.)
- Né seulement à la **clôture** de la bougie 3.
- Filtres :
  - taille entre 0,25 et 3 ATR de son unité de temps (au-delà : bougie de news) ;
  - âge maximum 96 bougies (24 h en M15) ;
  - remplissage maximum 75 %.
- États :
  - **FRAIS** : jamais touché ;
  - **TOUCHÉ** : le prix est dedans ;
  - **RÉACTION** : touché, puis le prix est reparti dans son sens. Il peut servir
    une seconde fois (`InpUseReactionFvg`) ;
  - **MORT** : clôture au-delà du bord opposé, trop rempli ou trop vieux.
- **Sweep + FVG** : le FVG est marqué « né d'une chasse de stops » si la bougie
  de déplacement suit un sweep de la liquidité opposée (ex. sweep des plus bas,
  puis FVG haussier). C'est le setup **prioritaire** : il prend un bonus de score
  et coche automatiquement C2 et C5.

### 1.3 Score de qualité 0–100

| Composante | Poids | Calcul |
|---|---|---|
| Taille | 20 | idéale entre 0,5 et 1,5 ATR, dégressive au-delà |
| Fraîcheur | 15 | 1 − âge / âge max |
| Structure | 15 | FVG haussier en zone discount (ou baissier en premium) |
| Liquidité / OB | 20 | FVG dans un order block, ou à moins de 0,75 ATR d'un niveau de liquidité |
| État | 10 | frais > réaction ; pénalisé par le remplissage |
| **Cascade** | +10 | FVG du même sens qui se chevauchent sur H1 (0,6) et/ou M5 (0,4) |
| **Sweep + FVG** | +15 | né d'une chasse de stops opposée |

### 1.4 Les 5 confluences

| | Confluence |
|---|---|
| C1 | La tendance H1 (dernier BOS / CHoCH) va dans le sens du trade |
| C2 | Le FVG est dans un order block, près d'un niveau de liquidité, ou né d'un sweep |
| C3 | Le contact a lieu en session volatile (ouverture de NY, chevauchement Londres / NY, ouverture de Londres) |
| C4 | Confirmation M5 : rejet (mèche ≥ 55 %), engulfing, ou absorption (volume ≥ 1,8 × la moyenne, petit corps) |
| C5 | Une chasse de stops du côté opposé a eu lieu dans les 12 dernières bougies M15 |

Profils :

- **Conservateur** (par défaut) : 4 confluences sur 5 **et** un score ≥ 65.
- **Agressif** : 3 confluences sur 5 et un score ≥ 55.
- **Personnalisé** : tes propres seuils.

### 1.5 Déroulement d'un trade

1. Un FVG M15 frais (ou de réaction) est touché par une bougie M5.
   - Le robot enregistre un **trade fictif TOUCH**, pour la mesure.
2. Il attend la confirmation C4 pendant 3 bougies M5 au maximum : la bougie du
   contact et les deux suivantes.
3. Il calcule le score et les confluences.
   - S'ils suffisent, il enregistre un **trade fictif OK**.
   - Si l'heure le permet (par défaut **09:30–11:30 NY seulement**), hors
     annonces et heures interdites, il entre.
4. Entrée :
   - **au marché** (par défaut) ;
   - ou **ordre limite au milieu du FVG**, posé à l'approche, qui expire après
     6 bougies. Dans ce mode, C4 ne peut pas être obtenue avant le contact.
5. Stop :
   - au-delà du dernier swing M5 **et / ou** du bord opposé du FVG (par défaut
     le plus éloigné des deux), plus 0,2 ATR, plus le spread pour une vente ;
   - au minimum 1 ATR M5 ; refus au-delà de 4 ATR.
6. Gestion :
   - 40 % fermés à +1 R ;
   - break-even « intelligent » ensuite : il couvre le spread et la commission ;
   - 30 % fermés à +2 R ;
   - le reste suit le dernier swing M5 (trail structurel) ;
   - sortie après 6 h, ou à 16:50 NY.
7. Protections :
   - 1 position par sens ;
   - 4 trades par jour au maximum ;
   - 3 pertes consécutives arrêtent la journée ;
   - perte du jour ≥ 2 % (réalisée + latente) : tout est fermé et la journée
     est arrêtée ;
   - drawdown de 8 % depuis le plus haut : pause jusqu'à ce que tu mettes
     `InpResetDDPause=true` ;
   - spread > 10 % du stop : refus.
   - Tout cela est mémorisé (variables globales) et survit à un redémarrage.

### 1.6 Ce que le robot écrit (Common\Files)

Dans le testeur, les noms prennent le prefixe `BT_` (`BT_FVGLE_...`) : un backtest
n'ecrit jamais dans les journaux du direct.

| Fichier | Contenu |
|---|---|
| `FVGLE_<symbole>_decisions.csv` | chaque CONTACT, REJET (avec la raison exacte), SIGNAL, ENTREE, TP1, BE, TP2, TRAIL, SORTIE, BILAN |
| `FVGLE_<symbole>_shadow.csv` | trades fictifs TOUCH, OK, HASARD avec score, nombre de confluences et critères C1..C5 |
| `FVGLE_<symbole>_trades.csv` | trades réels (testeur) : paliers atteints, MFE / MAE, profit en R |

À l'écran :

- les FVG H1 / M15 sont dessinés en rectangles (l'infobulle donne le score
  détaillé) ;
- les niveaux de liquidité en pointillés (gris une fois balayés) ;
- le biais H1 est affiché en haut à droite ;
- un panneau d'état résume la situation.

---

## 2. Paramètres et valeurs par défaut (NAS100)

Preset : `MQL5/Presets/FvgLiquidityEngine_NAS100_M5.set`. Ces valeurs sont
**pré-enregistrées** : on les teste telles quelles, on ne les optimise pas avant
la confirmation hors échantillon.

| Groupe | Paramètre | Défaut | Note |
|---|---|---|---|
| Unités de temps | `InpHTF` / `InpMTF` / `InpLTF` | H1 / M15 / M5 | à lancer sur un graphique M5 |
| | `InpSymbol` | vide | vide = symbole du graphique (PU Prime : `NAS100.s`) |
| FVG | `InpFvgMinATR` / `InpFvgMaxATR` | 0,25 / 3,0 | |
| | `InpFvgMaxAgeBars` | 96 | |
| | `InpFvgMaxFillPct` | 75 | |
| Score | poids 20/15/15/20/10, bonus 10 et 15 | `InpMinScore` 55 | |
| Confluence | `InpProfile` | Conservateur | 4/5, score ≥ 65 |
| | `InpConfirmBars` | 3 | |
| | `InpSweepLookbackMTF` | 12 | |
| Entrée / sortie | `InpEntryMode` | Marché | |
| | `InpStopMode` | le plus large | |
| | stop min / max | 1 / 4 ATR M5 | |
| | TP1 / TP2 | 1 R 40 % / 2 R 30 % | |
| | `InpMaxHoldBars` | 72 | 6 h |
| Risque | `InpTradeEnabled` | **false** | signaux seulement |
| | `InpRiskPct` | 0,5 % | |
| | `InpDailyLossPct` | 2 % | |
| | `InpMaxDDPct` | 8 % | |
| | `InpMaxTradesDay` | 4 | |
| | `InpMagic` | 20261210 | |
| Sessions | `InpNYFirst2hOnly` | **true** | 09:30–11:30 NY |
| | `InpAlignedShiftH` | 7 | serveur PU Prime = NY + 7 h |
| | `InpNewsFile` | `VMODEL22_news.csv` | |
| Mesure | `InpShadowOn` | true | |
| | `InpShadowRR` | 2 | |
| | `InpShadowRandomEvery` | 6 | |

---

## 3. Comment le backtester sans se mentir

1. **Ticks réels** (« Every tick based on real ticks »), symbole `NAS100.s`,
   graphique M5.
   - Le spread est alors celui de l'historique.
   - Commission : `InpCommissionPerLot` = la commission aller-retour réelle du
     compte (0 sur un compte standard PU Prime, où le coût est dans le spread).
   - Glissement : activer un délai d'exécution aléatoire dans le testeur pour
     une passe de contrôle.
2. **Une seule passe** avec les réglages par défaut, période 2025.01.02 →
   2026.11.27, en mode signaux (trades fictifs).
   - Puis : `python tools/fvgle_analyze.py --shadow ... --split-date 2026.01.01`.
   - 2025 sert à la **sélection** ; 2026 à la **confirmation**.
3. **Le seul chiffre qui compte** : l'écart au **HASARD apparié par heure ET
   par sens**.
   - Une espérance positive sans écart au hasard veut seulement dire que le
     marché montait.
4. **Attention** : ces 23 mois de NAS100 ont déjà servi à tester d'autres idées
   de FVG.
   - Un résultat positif ici reste suspect tant qu'il n'est pas **répété sur
     d'autres indices, sans changer un seul réglage** : US500, US30, GER40.
     Les noms exacts sont à vérifier chez PU Prime.
5. Ensuite seulement : une passe avec `InpTradeEnabled=true` **dans le
   testeur**, pour vérifier l'exécution (partiels, break-even, trail) et
   mesurer l'effet de la gestion.

---

## 4. Idées d'évolution (à mesurer une par une, jamais toutes ensemble)

- **Flux d'ordres** : delta cumulé ou déséquilibre acheteurs / vendeurs dans le
  FVG (nécessite des données de carnet ou de ticks agressés, absentes des CFD
  MT5).
- **Profil de volume** : POC / zones de faible volume de la séance précédente
  comme liquidité supplémentaire.
- **Score appris** : remplacer les poids fixes par une régression logistique
  entraînée sur les trades fictifs de la période de sélection, puis figée.
- **Corrélation inter-marchés** : NAS100 contre ES / DXY au moment du sweep.
- **Sorties** : objectif sur le prochain niveau de liquidité opposé au lieu de
  R fixes.
