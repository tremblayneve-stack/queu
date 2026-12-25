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

## Resultats (23 decembre 2026)

Reference achat-conserve : **+19,8 % en 2025, +2,0 % en 2026** (le NAS monte jusqu'a 30 400 puis redescend).

**Etape 1 (2025)** : 88 reglages sur 210 ont un PF > 1 (la hausse de 2025 aide). PF median par famille :
suivre > contrer partout sauf les croisements EMA ; N orb ~ 1,00 (rien) ; N rsi2 « suivre » 1,07.

**Etape 2 : 0 retenu** (prediction : 0 a 2). Les 12 confirmes :

| reglage | 2025 | 2026 | stress 2026 |
|---|---|---|---|
| E exces H1 k3 z2,5 suivre E1 | 252 trades PF 1,23 t +2,0 | 234 PF 1,22 t +1,2, 6/12 mois | 1,14 |
| A donchian H1 n55 suivre E1 | 238 PF 1,24 t +0,8 | 254 PF 1,14 t +0,5 | 1,08 |
| G veille M15 suivre E2 | 226 PF 1,35 t +2,5 | 218 PF 1,17 t +0,8 | 1,03 |
| A donchian H1 n20 contrer E3 | 317 PF 1,37 t +2,1 | 307 PF 1,10 t +0,4 | 1,05 |
| A donchian M15 n100 contrer E3 | 556 PF 1,20 t +2,0 | 546 PF 1,09 t +1,1 | 1,03 |
| (7 autres) | | PF 0,92 a 1,05 en 2026 | |

Aucun ne bat le hasard (t > 2) en 2026. Ma prediction sur N orb et N rsi2 etait fausse pour l'orb
(rien du tout) et a moitie juste pour le rsi2 (positif, mais trop peu de trades pour battre le hasard).

### Voisins (calcul ajoute APRES, donc moins fiable : `docs/resultats/banc_nas_voisins_20261223.json`)

- **Exces en H1 : plateau.** Les 5 variantes (k 2/3/6, z 2 a 3,5) ont un PF 0,99 a 1,24 en 2025 et
  **1,14 a 1,35 en 2026**, stress 1,07 a 1,25. En M30 et H2, ca ne tient pas : c'est un effet H1.
- **RSI(2) achats seulement en H1 : positif avec toutes les sorties** a RSI < 5 (PF 0,97 a 1,39 en 2025,
  1,21 a 1,54 en 2026), mais 65 a 120 trades par an seulement. En H4 : trop peu de trades, perdant en 2026.

### Ce qui en sort pour les comptes demo (`docs/MODELES_DEMO.md`)

- NAS n 1 : **Elan NAS** = exces H1 k3 z2,5 suivre E1 (le reglage de l'etape 2, pas le meilleur voisin).
- NAS n 2 : **ReplisNAS** = RSI(2) < 5 au-dessus de l'EMA 200, achats seulement, H1, sortie E3.
Ni l'un ni l'autre n'a passe les six criteres. Ce sont les deux meilleures pistes, pas des preuves.
