# Pre-enregistrement : les six robots neufs au banc MT5

Ecrit le 24 decembre 2026, AVANT la premiere passe. Aucun chiffre MT5 n existe
encore pour ces robots.

## Ce que je teste, et ce que je ne teste PAS

Le proprietaire a demande que les robots du nouveau depot passent au banc MT5
en ticks reels. Avant de lancer, j ai calcule ce que leur nombre de trades
permet de conclure. La reponse change la question.

### Les trades attendus, lus dans QUANT_REPORT.md

    robot                 2025  2026   MDE          verdict possible ?
    NasOrbRegime            20    26   +0,35 R      RIEN
    NasTrendPullback       182   188   +0,12 R      quelque chose
    NasEnsemble             51    41   +0,25 R      tres peu
    NasOvernightTrend      159   132   +0,14 R      quelque chose
    BtcBullSustainable      17     3   +0,53 R      RIEN
    BtcBullHarvest          26     6   +0,42 R      RIEN
    BtcBear                 10    27   +0,39 R      RIEN
    BtcRange                 6     7   +0,65 R      RIEN
    BtcRegimeRouter         33    37   +0,28 R      tres peu

MDE = plus petit avantage par trade que ce nombre de trades peut distinguer de
zero, a 1,96 erreur type, avec une dispersion prudente de 1,2 R par trade. Un
avantage reel de ce genre de systeme tourne entre 0,05 et 0,15 R par trade. Il
faut 553 trades pour distinguer +0,10 R, et 2 213 pour +0,05 R.

### Consequence, et elle vaut dans LES DEUX SENS

Quatre configurations sur neuf ne peuvent rien dire du tout. Le « Non » que le
rapport leur donne n est pas plus fonde qu un « Oui » : BtcRange a 6 et 7
trades, BtcBullSustainable 3 trades en 2026. A n = 3, ni le succes ni l echec
ne sont mesurables. Je ne reprendrai donc pas ces verdicts a mon compte, ni
pour les confirmer ni pour les contredire.

C est la lecon de la section 135, appliquee avant de depenser des passes au
lieu d apres.

## Donc ce que cette batterie teste VRAIMENT : la parite du portage

Une seule question a laquelle n = 20 repond bien : **le robot MQL5 fait-il les
memes trades que le banc Python ?** Le nombre de trades est une mesure de
comptage, pas une moyenne bruitee : a 20 trades attendus, en voir 19 ou 21 dit
quelque chose, alors que leur moyenne ne dit rien.

**Critere de parite, fixe maintenant** : le nombre de trades MT5 doit tomber a
15 % pres du nombre annonce par le banc Python, par annee et par robot. Hors
de cette marge, le portage MQL5 ne fait pas ce que le banc Python faisait, et
AUCUN chiffre du rapport ne s applique au robot qu on poserait sur un compte.

## Mes predictions, nominatives

1. La parite echouera pour au moins trois des neuf configurations. Les robots
   a tres peu de trades (BtcRange, BtcBullSustainable, BtcBullHarvest) sont
   les plus fragiles : un seul filtre qui mord differemment change leur compte
   de moitie.
2. NasTrendPullback et NasOvernightTrend, les deux seuls ou un verdict est
   possible, sortiront un PF inferieur a 1 sur les deux annees -- le rapport
   les donne deja a 0,83 / 0,80 et 1,09 / 0,81, et le banc Python est
   d environ +0,04 de PF plus optimiste que MT5 (section 127).
3. Aucune des neuf ne montrera un avantage par trade superieur a 1,96 erreur
   type sur son propre nombre de trades.

## Ce que je ne ferai pas

Je ne proposerai aucune de ces configurations pour un compte demo sur la foi de
cette batterie, meme si la parite passe. La parite valide le PORTAGE, pas la
strategie.

## Reglages du banc

Ticks reels PU Prime, Model 4, depot 10 000 $, 24 mois de ticks presents pour
NAS100.s et BTCUSD (202501 a 202612). Deux fenetres : 2025.01.01-2026.01.01 et
2026.01.01-2026.12.01. Neuf presets en CRLF propre, dont trois ecrits depuis
les defauts compiles parce que le depot n en fournit aucun (NasOrbRegime,
NasTrendPullback, NasEnsemble) -- ecrits explicitement pour que le controle
rapport-contre-set de la section 131 ait quelque chose a comparer.
