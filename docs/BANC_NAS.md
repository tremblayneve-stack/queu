# Banc des methodes sur le NAS100 (pre-enregistre le 23 decembre 2026, AVANT tout calcul)

Demande : deux robots NAS « stables et viables a long terme » pour de nouveaux comptes demo,
differents du robot FVG qui tourne deja (compte 399).

## Donnees et moteur

- `docs/donnees/NAS100_s_M5.csv.gz` (PU Prime, NAS100.s, M5, spread reel : 1,5 a 2 points en moyenne).
- Moteur : `tools/banc_methodes.py` (le meme que pour le BTC), branche sur le NAS par `tools/banc_nas.py`.
  Signal a la fermeture d'une bougie de la TF, entree a l'ouverture de la bougie M5 suivante
  (achat au ask, vente au bid), sorties jugees bougie M5 par bougie M5, stop avant objectif dans
  la meme bougie (prudent), une position a la fois.
- Heure serveur : 16:30 = 9:30 a New York (verifie : c'est la bougie M5 au plus gros volume).

## Les 210 reglages

| famille | idee | TF |
|---|---|---|
| A donchian 20 / 55 / 100 | cassure du plus haut / plus bas des n bougies | M15, H1, H4 |
| B EMA 20/50, 50/200, prix/200 | croisement | H1, H4 |
| C squeeze | Bollinger tres serre puis cassure | M15, H1 |
| E exces | gros mouvement sur 3 ou 6 bougies | M15, H1 |
| F grosse bougie | bougie de 2 ou 3 ATR fermee dans son extreme | M15, H1 |
| G veille | cassure du plus haut / plus bas de la veille | M15, H1 |
| **N orb** | cassure du range des 30 ou 60 premieres minutes de New York, dans les 4 h | M15 |
| **N rsi2** | repli : RSI(2) < 10 (ou 5) au-dessus de l'EMA 200 → achat ; l'inverse → vente | H1, H4 |

Chacun dans les deux sens (suivre / contrer) et avec trois sorties :
E1 stop 1 ATR objectif 2 ATR ; E2 stop 2 ATR suiveur 2 ATR ; E3 sortie apres 12 bougies, stop 3 ATR.

## Regle de decision (identique au BTC)

Etape 1 (2025) : garder PF > 1 avec au moins 50 trades, les 12 meilleurs en R total.
Etape 2 : un reglage est RETENU seulement si les six criteres sont vrais :
PF > 1 en 2025 ; PF > 1 en 2026 ; bat le hasard en 2025 (t > 2) ; bat le hasard en 2026 (t > 2) ;
PF > 1 en 2026 avec 1 point de glissement et spread x1,5 ; au moins 60 % de mois positifs en 2026.

Le temoin entre au hasard **dans le meme sens et a la meme heure** : un robot qui gagne seulement
parce que le NAS a monte (+20 % en 2025) ne bat PAS le temoin. C'est voulu : on cherche un
avantage de timing, pas la hausse du marche, qui se capture sans robot.

## Prediction (ecrite avant)

- Etape 1 : beaucoup de reglages « suivre a l'achat » gagnent en 2025 grace a la hausse.
- Etape 2 : 0 a 2 reglages retenus. Les plus probables : N rsi2 et N orb (les deux idees les plus
  documentees sur les indices americains). Rien de « contrer » sur les cassures.
- Si 0 retenu : le meilleur robot « stable » sur le NAS reste un robot de tendance a tres faible
  risque, et je le dirai comme tel (il gagne avec le marche, pas contre le hasard).

## Resultats

(a remplir apres le calcul)
