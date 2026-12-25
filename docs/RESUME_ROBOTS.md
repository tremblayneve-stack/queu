RÉSUMÉ DES ROBOTS COMMENCÉS CES DERNIERS JOURS (décembre 2026)

Règles communes à tous les robots ci-dessous :
- Rien n'a encore été compilé ni testé dans MetaTrader : tout a été écrit dans un serveur sans MetaTrader.
- Tous les chiffres viennent de simulations sur les prix du BTC de Binance, 2025 et 2026. Ils servent à comparer des versions entre elles, pas à prévoir des gains.
- Tous les robots démarrent en mode « signaux seulement » ou avec leurs options éteintes, sauf la grille V2 épurée (copie de ta V2, qui trade dès qu'elle est lancée).
- Chaque robot a son propre numéro magique : deux robots ne peuvent pas gérer les positions l'un de l'autre.
- Les missions pour Claude Code sur le PC sont dans le dossier docs/ (fichiers MISSION_CLAUDE_CODE_*.md).

====================================================================
1. CANAL_SCALP_GRID_V2G — ta grille avec 16 garde-fous
====================================================================
Fichier : MQL5/Experts/Crib/CANAL_SCALP_GRID_V2G.mq5 — numéro magique 970610
Mission : docs/MISSION_CLAUDE_CODE_CSG_GARDE.md

FONCTIONNEMENT
C'est une copie exacte de ta V2 (ta V2 n'est jamais modifiée), à laquelle j'ai ajouté des protections.
Sans aucune protection allumée, elle fait exactement la même chose que ta V2 :
- un canal de régression sur l'unité de temps du canal ;
- une vente au haut du canal, un achat au bas ;
- des renforts dans le sens perdant, avec des lots qui grossissent ;
- la sortie 80/20 : 80 % à la médiane, puis le reste avec un stop au prix d'entrée, fermé à la ligne opposée ;
- le SL panier, puis une pause.

PARAMÈTRES DE BASE (les mêmes que ta V2)
- InpCanalTF : unité de temps du canal, en minutes (1 = M1).
- InpCanalPeriode : nombre de bougies du canal (120).
- InpCanalDev : largeur du canal en écarts-types (2).
- InpTolAtr : tolérance pour considérer la ligne comme touchée (0,15 ATR).
- InpLotBase, InpLotIncrement, InpLotMult : lot de départ, ajout fixe et multiplicateur à chaque renfort.
- InpMaxParSens : nombre maximum de positions dans un même sens.
- InpEcartMinAtr : distance minimum entre deux renforts, en ATR (0,5).
- InpPartMediane (80 %), InpBEapresPartiel, InpBEmargeAtr : la sortie 80/20.
- InpStopPanierUSD : le SL panier en dollars ; InpCooldownH : la pause après un SL panier (24 h).

LES 16 GARDE-FOUS (tous éteints par défaut)
1. InpMultAdaptAtr : le multiplicateur baisse quand le marché est plus agité que d'habitude.
2. InpRenfortsVol : moins de renforts permis quand le marché est agité (au minimum InpRenfortsMin).
3. InpIchiFiltre : pas de renfort contre une tendance forte selon l'Ichimoku M5 (InpIchiFiltre1re = bloque aussi la 1re position).
4. InpExpoMaxLots : plafond du total des lots ouverts.
5. InpDDUrgencePct : arrêt d'urgence si le compte baisse de X % depuis son sommet (InpDDReprise pour relancer).
6. InpVerrouBascule : quand le canal passe de baissier à haussier, seulement des achats pendant InpVerrouHeures (1 h), et l'inverse.
7. InpMultDD : le multiplicateur baisse avec le drawdown, jusqu'à ×1 à −10 % (InpMultDDPct).
8. InpLotsFixes : une liste de lots fixes par renfort, par exemple 0.01,0.05,0.1,0.3,0.6,1.
9. Détecteur de mouvement fort, avec une pause de 30 min (InpFortMinutes) :
   9a InpFortImpuls : le prix a bougé de 3 ATR en 5 minutes ;
   9b InpFortVolume : volume 3 fois plus grand que d'habitude ;
   9c InpFortCompression : bandes de Bollinger M5 très serrées.
10. Canal sur une unité de temps supérieure (InpSupTF, M5 par défaut) :
   10a InpSupSortie : pause si la bougie ferme hors de ce canal ;
   10b InpSupBord : pas de vente quand le prix est collé au haut de ce canal (au-dessus de 90 %), jusqu'au retour sous 50 % ; l'inverse pour les achats.
11. InpJourneeMax : plus d'entrée quand la journée a déjà bougé 1,5 fois sa distance moyenne.
12. InpSpreadPause : pause quand le spread devient 3 fois plus grand que d'habitude.
13. InpAdxPause : pause quand l'ADX M5 est à 30 ou plus.
14. InpCanal2Per : canal gardien plus long (par exemple 200). Quand le prix en sort, on gèle tout : pas de nouvelle position ni de renfort, rien n'est fermé. InpCanal2Pct = 80 bloque déjà à 80 % du chemin vers le bord.
15. InpStopProp : SL panier proportionnel aux lots ouverts (avec moins de positions ouvertes, le stop se déclenche pour une perte plus petite).
16. InpRsiH4Filtre : pas de vente quand le RSI H4 est au-dessus de 70, pas d'achat quand il est sous 30.

VERSIONS PRÊTES À TESTER (fabriquées par tools/csg_garde_set.py)
- Original : tes réglages (×3, 6 positions, écart 0,5 ATR, SL panier 3 000 $).
- B (modérée) : ×2, 4 positions, sortie 80/20, garde-fous 1 et 2.
- C (optimisée) : ×2 qui baisse avec le drawdown, 4 positions, Ichimoku M5, exposition maximum 0,49 lot, sortie 80/20.
- D : ton original, mais avec tes lots fixes 0,01 / 0,05 / 0,1 / 0,3 / 0,6 / 1.
- Une grille « écart × lots » : écart de 1, 2 ou 3 ATR, avec ×2, ×1,5 ou tes lots fixes.
- ×1,5 avec 4 positions en canal de 200 et de 300, et tes lots fixes en canal de 200 et de 300.

CE QUE LES MESURES DISENT (simulation Binance, simulateur pas encore calibré sur ton compte)
- ×3 avec 6 positions = pile ou face : compte vidé en 2025, gros gain en 2026.
- Le canal gardien n'aide pas : il enlève plus de bons trades qu'il n'en évite de mauvais.
- La version la plus stable est ×1,5 avec 4 positions, en canal de 200 et sans gardien (perte maximum sous 9 %).
- Un écart plus grand entre les renforts réduit le risque.

====================================================================
1 bis. CANAL_SCALP_GRID_V2R — ta grille de démo + sortie à la ligne extérieure
====================================================================
Fichier : MQL5/Experts/Crib/CANAL_SCALP_GRID_V2R.mq5 — numéro magique 970630
Réglages : MQL5/Presets/CSG_V2R_demo_retour_ligne.set (option allumée) et CSG_V2R_demo_temoin.set (éteinte)
Mission : docs/MISSION_CLAUDE_CODE_CSG_V2R.md

FONCTIONNEMENT
- Copie exacte de ta V2 actuelle, avec tes réglages de démo (canal 80 en M1, lots 0,05 / 0,15 / 0,25 / 0,35 / 0,45 / 0,55,
  sortie 80 % à la médiane puis le reste à la bordure, verrou de profit, SL panier 3 000 $).
- Nouvelle option InpRetourLigne : chaque position posée EN DEHORS du canal est marquée « H » dans son commentaire.
  Quand plus de la moitié des positions d'un côté sont marquées, ce côté ne vise plus la médiane :
  il ferme 100 % dès que le prix revient toucher la ligne extérieure (la ligne du haut pour les ventes,
  celle du bas pour les achats).
- Option éteinte = exactement ta V2 (seul le numéro magique change).

====================================================================
2. CANAL_SCALP_GRID_V2_EPURE — ta V2 nettoyée, pour ton ami
====================================================================
Fichier : MQL5/Experts/Crib/CANAL_SCALP_GRID_V2_EPURE.mq5 — numéro magique 970620

FONCTIONNEMENT
La même méthode que ta V2, avec seulement les 19 réglages utiles. Toutes les options ajoutées pour les tests sont retirées.
Ordre à chaque tick :
1. le SL panier ;
2. la sortie 80/20 ;
3. les entrées : une vente au haut du canal, un achat au bas, et des renforts si le prix s'est éloigné d'au moins InpEcartMinAtr × ATR depuis le dernier ajout.

PARAMÈTRES
InpMagic, InpSlippage, InpCanalTF, InpCanalPeriode, InpCanalDev, InpTolAtr, InpLotBase, InpLotIncrement, InpLotMult, InpMaxParSens, InpEcartMinAtr, InpEntreesParBougie, InpPartMediane, InpBEapresPartiel, InpBEmargeAtr, InpStopPanierUSD, InpCooldownH, InpAtrLen, InpJournal.

À SAVOIR
Les valeurs par défaut sont celles du code, pas les tiennes. L'outil tools/csg_epure_reglages.py écrit une copie avec exactement tes réglages de démo, à partir de ton fichier .set. Il refuse si tu utilises une option qui a été retirée.

====================================================================
3. RsiSuiviH4 — suivre la force du BTC en H4
====================================================================
Fichier : MQL5/Experts/Queu/RsiSuiviH4.mq5 — numéro magique 20261230
Simulateur : tools/rsi_suivi_sim.py — Mission : docs/MISSION_CLAUDE_CODE_RSI_SUIVI_H4.md

FONCTIONNEMENT
C'est la seule idée du dépôt qui a passé un test décidé à l'avance.
À la fermeture de chaque bougie H4 :
- RSI 14 au-dessus de 70 → achat ;
- RSI 14 sous 30 → vente.
Il prend une entrée à chaque bougie qui remplit la condition, donc plusieurs positions peuvent être ouvertes en même temps.
Stop : sous le plus bas de la bougie moins 0,15 ATR (au-dessus du plus haut pour une vente), entre 1 et 2,5 ATR.
Il n'y a pas de TP. La position se ferme au stop, ou après 24 bougies H4 (4 jours).

PARAMÈTRES (ceux du test, à ne pas changer)
- InpTradeEnabled = false (signaux seulement).
- InpRsiLen 14, InpRsiHaut 70, InpRsiBas 30.
- InpAtrLen 14, InpSlBufferAtr 0,15, InpSlMinAtr 1, InpSlMaxAtr 2,5, InpBarresMax 24.
- InpRisquePct 0,25 % par trade ; InpMaxPositions 0 = sans limite (comme le test).
- InpAchats / InpVentes.

CE QUE LES MESURES DISENT
Sur Binance : +6 % en 2025 (faible) et +39 % en 2026. Le test strict est raté de peu. Le verdict viendra du testeur MetaTrader.

====================================================================
4. CanalContact — ta grille SANS martingale (une seule position)
====================================================================
Fichier : MQL5/Experts/Queu/CanalContact.mq5 — numéro magique 20261240
Réglages : MQL5/Presets/CanalContact_BTCUSD_M15.set et _H1.set (de base) ;
          CanalContact_BTCUSD_M15_suivi.set et _H1_suivi.set (version améliorée, section 39)
Simulateur : tools/canal_contact_sim.py — Mission : docs/MISSION_CLAUDE_CODE_CANAL_CONTACT.md

FONCTIONNEMENT
- Le même canal que ta V2.
- Vente quand le prix touche la ligne haute, achat quand il touche la ligne basse.
- TP : 100 % à la médiane du canal. SL : 1 ATR depuis le prix d'entrée.
- Une seule position à la fois, aucun renfort.
- Après une sortie, il attend la bougie suivante avant d'entrer de nouveau.
- Taille : chaque trade risque 0,25 % du compte.
- En mode signaux seulement, il suit une position fictive et écrit chaque résultat dans un fichier.

PARAMÈTRES
- InpTradeEnabled = false (signaux seulement).
- InpCanalTF : 15 (M15) ou 60 (H1).
- InpCanalPeriode 120, InpCanalDev 2, InpAtrLen 14, InpSlAtr 1.
- InpRsiH4Filtre (éteint) : pas de vente quand le RSI H4 est au-dessus de 70, pas d'achat quand il est sous 30 (InpRsiH4Haut / InpRsiH4Bas).
- InpRsiTfMode (0 = éteint) : le RSI 14 de l'unité de temps du canal, lu dans le sens du trade.
  1 = taille 1/1/2/3 quand le RSI monte (ton idée) ;
  2 = taille 3/2/1/1 (l'inverse) ;
  3 = pas de trade quand le RSI est à 75 ou plus ;
  4 = taille 3/2/1 ET pas de trade au-dessus du seuil 3 (75 en M15, 70 en H1 dans les réglages _suivi).
- InpSuiviDeclAtr (0 = éteint ; 0,65 dans les réglages _suivi) : stop suiveur. Une fois le prix à 0,65 ATR
  de l'entrée, le SL suit le meilleur prix à InpSuiviDistAtr (0,5) ATR, et ne recule jamais.
  Les seuils InpRsiTfSeuil1/2/3 valent 55, 65 et 75.
- InpRisquePct 0,25 % par unité de taille ; InpAchats / InpVentes.

CE QUE LES MESURES DISENT
- Entrer au contact de la ligne bat le hasard en M5, M15 et H1, en 2025 comme en 2026.
- Entrer au retour dans le canal fait moins bien que le hasard.
- Un seul TP à la médiane fait mieux que deux TP (70/30, 50/50, 30/70, 0/100).
- Le M1 perd : le spread de 17 $ mange le gain.
- Plus le RSI est haut au moment du contact, moins le trade est bon. Ton idée 1/1/2/3 fait moins bien partout ; l'inverse et le blocage à 75 font mieux. Ces deux-là ont été trouvés en regardant les données : ils sont à confirmer sur PU Prime.
- Le filtre RSI H4 aide nettement en H1.
- Section 39 : le stop suiveur est le plus gros gain (PF environ 1,7 à 1,9 au lieu de 1,2), et avec le
  mode 4 le PF passe à 2,1 à 2,8. Le filtre de mèche fait perdre, le filtre d'heures ne change presque rien.
  Ces chiffres sont « trop beaux » : à confirmer sur PU Prime, avec glissement.

====================================================================
4 bis. CanalCassure — on SUIT la sortie du canal (BTC M30, canal 200)
====================================================================
Fichier : MQL5/Experts/Queu/CanalCassure.mq5 — numéro magique 20261250
Réglages : MQL5/Presets/CanalCassure_BTCUSD_M30.set (mesure : 1 %, sans objectif)
           MQL5/Presets/CanalCassure_BTCUSD_M30_retrait.set (ton plan : 5 %, arrêt à +50 %)
Banc de référence : tools/banc_canal_btc.py — Mission : docs/MISSION_CLAUDE_CODE_CANAL_CASSURE.md

FONCTIONNEMENT
- Même canal que ta grille (200 bougies M30, 2 écarts-types, bougie en cours incluse).
- C'est l'inverse de CanalContact : le prix touche la ligne du HAUT → il ACHÈTE ; la ligne du BAS → il VEND.
- Pas d'objectif fixe. Stop de départ à 1,5 ATR.
- Dès que le trade gagne 1 ATR, le stop suit le meilleur prix à 1,5 ATR, une fois par minute, et ne recule jamais.
- Filtre de pente : pas d'achat si le canal descend fort (plus de 0,1 ATR par bougie), pas de vente s'il monte fort.
- Une seule position, aucun renfort ; après une sortie, il attend la bougie M30 suivante.
- Objectif de retrait : quand ton compte atteint le dépôt + X %, il ferme tout et S'ARRÊTE pour que tu retires.
  Pour repartir après le retrait : InpRepartir = true (le nouveau dépôt de référence = le solde à ce moment).

PARAMÈTRES PRINCIPAUX
InpTradeEnabled = false, InpCanalTF 30, InpCanalPeriode 200, InpCanalDev 2, InpAtrLen 14, InpSlAtr 1,5,
InpSuiviDeclAtr 1,0, InpSuiviDistAtr 1,5, InpPenteMaxAtr 0,1, InpRisquePct 5, InpObjectifPct 50,
InpDepotRef 0 (= solde au premier démarrage), InpRepartir false, InpAchats / InpVentes.

CE QU'ON SAIT
Sur le banc (prix PU Prime) : PF 1,35 en 2025, 1,08 en 2026, 0,99 en 2026 avec des frais un peu plus hauts.
Il N'A PAS passé les critères fixés d'avance. Construit pour ton plan « retirer avant la ruine ».
À vérifier dans MetaTrader avant tout dépôt réel.

====================================================================
4 ter. Elan — on SUIT un mouvement fort (BTC M15 et NAS H1)
====================================================================
Fichier : MQL5/Experts/Queu/Elan.mq5 — numéros magiques 20261260 (BTC) et 20261270 (NAS)
Réglages : MQL5/Presets/Elan_BTCUSD_M15.set (BTC « viable », 0,5 %)
           MQL5/Presets/Elan_NAS100_H1.set (NAS « stable » n° 1, 0,5 %)
Bancs : tools/banc_methodes.py (BTC), tools/banc_nas.py (NAS) — Mission : docs/MISSION_CLAUDE_CODE_MODELES_DEMO.md

FONCTIONNEMENT
- À la fermeture de chaque bougie, il regarde s'il vient d'y avoir un mouvement fort :
  - InpSignal = 1 (BTC) : une bougie plus grande que 3 fois sa taille normale (ATR), fermée tout près de son
    plus haut → achat, ou de son plus bas → vente ;
  - InpSignal = 2 (NAS) : le prix a bougé de plus de 2,5 ATR en 3 bougies → il suit ce sens.
- Il entre à l'ouverture de la bougie suivante.
- Sorties : stop à X ATR, objectif à Y ATR (0 = aucun), et sortie au temps après N bougies.
  BTC : stop 3 ATR, pas d'objectif, sortie après 12 bougies (3 h). NAS : stop 1 ATR, objectif 2 ATR, 48 bougies max.
- Une seule position, aucun renfort. Option d'objectif de retrait (comme CanalCassure), éteinte.

CE QU'ON SAIT (prix PU Prime)
BTC : PF 1,26 en 2025, 1,21 en 2026, 1,08 avec frais majorés. NAS : 1,23 / 1,22 / 1,14.
Les seuils voisins sont aussi positifs les deux années. N'a PAS passé tous les critères fixés d'avance.

====================================================================
4 quater. ReplisNAS — acheter un repli dans la tendance (NAS H1)
====================================================================
Fichier : MQL5/Experts/Queu/ReplisNAS.mq5 — numéro magique 20261280
Réglages : MQL5/Presets/ReplisNAS_NAS100_H1.set (NAS « stable » n° 2, 0,5 %)

FONCTIONNEMENT
- Achète quand le RSI(2) H1 passe sous 5 alors que le prix est au-dessus de sa moyenne EMA 200
  (le NAS monte, mais vient de reculer d'un coup).
- Sortie après 12 bougies (12 h), stop de secours à 3 ATR. Achats seulement.
- Une seule position, aucun renfort.

CE QU'ON SAIT
PF 1,39 en 2025, 1,36 en 2026, 1,32 avec frais majorés ; seulement 65 à 90 trades par an.
Il gagne surtout AVEC la hausse du NAS : il ne bat pas des achats au hasard. Le plus calme des quatre.

====================================================================
5. FundingExtremeBTC — le contre-pied du levier excessif
====================================================================
Fichier : MQL5/Experts/Queu/FundingExtremeBTC.mq5 — numéro magique 20261220
Simulateur : tools/funding_sim.py — Mission : docs/MISSION_CLAUDE_CODE_FUNDING_BTC.md

FONCTIONNEMENT
Le « funding » des contrats Binance montre si les traders sont trop nombreux à acheter ou à vendre avec du levier.
- Toutes les 8 h, il compare le funding aux 30 derniers jours.
- Funding très positif (z-score de +2 ou plus) : trop d'acheteurs → il cherche une vente.
- Funding très négatif (−2 ou moins) : trop de vendeurs → il cherche un achat.
- Il entre seulement si le prix confirme dans les 8 heures (croisement de l'EMA 20 en H1).
- Stop à 2 ATR, objectif à 2 fois le stop, stop au prix d'entrée à +1 R.
- Sortie au bout de 48 h ou quand le funding redevient normal.
- Une seule position à la fois.

PARAMÈTRES PRINCIPAUX
InpTradeEnabled = false, InpZLookback 90, InpZEntry 2, InpZExit 0,5, InpEmaPeriod 20, InpEntryHours 8, InpRiskPct 0,16 %, InpSlAtr 2, InpRR 2, InpBreakEvenR 1, InpMaxHoldHours 48, InpExitOnNormalize, InpMaxSpreadSlPct 10 %.
Dans le testeur, le funding vient d'un fichier CSV (tools/funding_download.py). En direct, il vient de Binance par Internet.

====================================================================
6. ABANDONNÉ : FvgLiquidityEngine (FVG sur le NAS100)
====================================================================
Le banc de mesure (tools/fvg_banc.py) a testé 13 idées FVG, et aucune ne bat le hasard. Ce robot ne doit pas être compilé ni repris.

====================================================================
OUTILS DE MESURE (aucun ordre)
====================================================================
- tools/csg_sim.py : simulateur de ta grille V2. Pas encore calibré : il attend ton fichier .set et les prix PU Prime.
- tools/canal_excursions.py : mesure les sorties du canal et la version simple contre le hasard.
- tools/csg_sl_reels.py : rejoue tes vrais SL panier.
- docs/MISSION_CLAUDE_CODE_PUBLIER_DONNEES.md : ce que ton Claude Code doit publier pour que je calibre tout.
