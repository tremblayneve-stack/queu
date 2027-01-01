# Pre-enregistrement — refonte quantitative NAS / BTC (24 decembre 2026)

Ecrit AVANT le premier calcul de la nouvelle suite. Les fenetres, les couts
et la regle de decision ne bougent plus apres lecture des resultats.

## Donnees

- Decision et confirmation : uniquement les fichiers PU Prime du depot
  `docs/donnees/BTCUSD_M5.csv.gz`, `docs/donnees/BTCUSD_M1.csv.gz`,
  `docs/donnees/NAS100_s_M5.csv.gz`.
- 2024 n'existe PAS dans les fichiers PU Prime. Un fichier de contexte
  Binance journalier (`BTCUSDT_BINANCE_D1_2024_2025_contexte.csv`) sert
  UNIQUEMENT a decrire le cycle 2024. Aucun P&L de robot n'est calcule dessus :
  ce n'est pas le flux du courtier, et le spread PU Prime y est absent.
- Decoupage : **2025 pour choisir**, **2026 pour confirmer**. 2026 n'entre
  dans aucun choix de parametre.

## Cout (hypotheses, faute de fiche broker complete)

- OHLC = bid. Achat a `open + spread + glissement`, vente au bid moins glissement.
- Spread = colonne du fichier × 0,01 (BTC et NAS : le point vaut 0,01).
- Glissement de base : BTC 2 $, NAS 0,30 point d'indice.
- Stress 2026 : spread × 1,5 et glissement BTC 5 $ / NAS 1,0 point.
- Swap overnight, valeurs mesurees du depot : BTC long −34,97 $/nuit/lot,
  short 0 ; NAS long −5,76, short +1,13 ; triple le vendredi.
- Commission : inconnue, posee a 0 et dite comme telle.
- Capital de depart des courbes : 10 000 $. Cycles de retrait BTC : 1 000 $.

## Regimes BTC (detecteur objectif, bougie journaliere FERMEE)

- HAUSSIER : cloture > EMA200, EMA50 > EMA200, rendement 60 jours > +8 %.
- BAISSIER : cloture < EMA200, EMA50 < EMA200, rendement 60 jours < −8 %.
- RANGE : tout le reste.
- En plus du detecteur, chaque EA BTC est ventile par annee civile
  (2024 contexte seulement, 2025, 2026) et par regime detecte.

## Familles nouvelles (pas un retune des EA existants)

NAS, viables long terme :
1. `NasOrbRegime` — cassure du range 9:30-10:00 NY, filtre de largeur d'OR
   et de volatilite, une sortie avant la cloture cash.
2. `NasTrendPullback` — repli structurel H1 vers l'EMA20 dans le sens EMA50/EMA200,
   stops de swing, les deux sens.
3. `NasEnsemble` — routeur tendance / range, coupe-circuit journalier et total,
   taille normalisee par l'ATR.

BTC :
4. `BtcBullSustainable` — suivi de tendance H4, achats seulement, actif seulement
   en regime haussier, risque 0,40 %.
5. `BtcBullHarvest` — meme famille d'entree, risque agressif, pyramide de gains
   (pas de martingale), objectif de retrait.
6. `BtcBear` — ventes H4, actif seulement en regime baissier.
7. `BtcRange` — fade H1 des extremes, actif seulement en regime range.
8. `BtcRegimeRouter` — allume 4, 6 ou 7 selon le detecteur.
9. `BtcAllWeather` — piste A, meme routeur avec risque de survie.
10. `BtcHarvestCycle` — piste B, cycle depot → composition → retrait → reset.

Temoins rejoues dans le MEME moteur, pour comparer : Elan BTC, Elan NAS,
ReplisNAS, CanalCassure (logique simplifiee fidele aux presets).

## Regle de decision

Un candidat est RETENU seulement si, parametres figes sur 2025 :
- PF > 1,05 en 2025 ET en 2026 ;
- au moins 40 trades en 2025 et 30 en 2026 (20 / 15 pour les EA de regime rare) ;
- PF > 1,00 en 2026 sous stress de cout ;
- max DD 2026 < 25 % a risque de survie, ou cycle de retrait a esperance nette
  positive pour la piste B ;
- les voisins immediats du parametre principal restent du meme signe de PF
  en 2025.

Si rien n'est retenu, le rapport l'ecrit tel quel.
