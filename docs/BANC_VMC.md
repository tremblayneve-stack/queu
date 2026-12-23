# Banc de l'indicateur « MTF LRC + VMC » de l'utilisateur (pre-enregistre le 23 decembre 2026, AVANT tout calcul)

Demande : a partir du Pine Script de l'utilisateur, un robot « solide » : quand le prix sort du canal
et qu'un point de couleur apparait, une position simple avec SL et TP ; lots fixes par couleur
(bleu 0,1, jaune 0,2, vert/rouge 0,3) ; tester plusieurs TF et alternatives.

## Ce que fait vraiment le script (lu ligne par ligne)

- Canal : `ta.linreg(close, 100, 0)` +/- 2 x `ta.stdev(close, 100)` (ecart-type du PRIX, pas des residus),
  sur 1, 3 et 5 min. `bot` = fermeture sous la ligne basse, `top` = au-dessus de la ligne haute.
- WaveTrend VMC (9, 12, 3) sur hlc3, sur 1, 3 et 5 min. Survente wt2 <= -60, zone chaude -45 a -60.
  Point vert : croisement wt1/wt2 vers le haut avec wt2 <= -60 (rouge : l'inverse au-dessus de 60).
- **Jaune** (achat) : prix sous le canal sur 2 TF, wt2 en zone chaude sur au moins 2 TF, aucune survente.
- **Bleu** (achat) : prix sous le canal sur les 3 TF, survente sur au moins 2 TF, aucun point vert.
  (Ce n'est PAS une divergence dans le code.)
- **Vert** (achat) : prix sous le canal sur les 3 TF, survente sur les 3, et un point vert sur une TF.
- Ventes : l'inverse au haut du canal (le « vert » de vente est le point rouge).
- Entree : machine a etats (une bougie de confirmation dans le sens ; sinon fermeture au-dela de la meche
  du point). SL = meche de la bougie du point, TP1 = 200 $ pour 0,08 lot, le reste suit un stop ATR.

**Repeinture** : sur un graphique 5 min, `request.security` en 3 min peut lire une bougie 3 min qui finit
APRES la bougie 5 min (une minute de futur), et `calc_on_every_tick` fait apparaitre / disparaitre des
points en direct. Le banc n'utilise QUE des bougies deja fermees : ses resultats peuvent etre moins
beaux que le testeur TradingView, c'est voulu.

## Moteur

`tools/banc_vmc.py`, prix PU Prime BTCUSD M1 (spread reel). Signal a la fermeture de la bougie de decision
(la plus grande TF du trio), entree a l'ouverture de la minute suivante, sorties minute par minute
(stop avant objectif), une position a la fois. Temoin : entrees au hasard meme heure, meme sens,
memes distances de SL et TP, meme duree max.

## Les 224 reglages

15 jeux de signaux :
- le script tel quel (1/3/5, canal 100) ;
- le script + **ta condition « canal 200 »** : le prix doit aussi etre sorti du canal 200 en M1, M3, M5, M15, M30 ou H1 ;
- le trio 1/3/5 avec un canal 200 ;
- les trios 5/15/30, 15/30/60, 30/60/240, avec un canal 100 ou 200.

x 2 entrees (machine a etats du script / directe apres le point) x 2 sens (**contrer** = comme
l'indicateur, achat au bas du canal / **suivre** = l'inverse) x 4 sorties :
X1 SL meche du point + TP 200 $ (le script) ; X2 SL meche + TP 2 R ; X3 SL 1 ATR + TP 2 ATR ;
X4 sortie apres 12 bougies, SL 2 ATR.

Pour chaque reglage, en plus : le resultat par couleur, et le resultat en dollars avec trois tailles
de lots : les tiennes (bleu 0,1 / jaune 0,2 / vert 0,3), egales (0,2), inversees (0,3 / 0,2 / 0,1).

## Regle de decision (identique aux autres bancs)

Etape 1 (2025) : PF > 1 avec au moins 50 trades, les 12 meilleurs en R total.
Etape 2 : RETENU seulement si les six criteres sont vrais : PF > 1 en 2025 et en 2026 ; bat le hasard
(t > 2) en 2025 et en 2026 ; PF > 1 en 2026 avec glissement 5 $ et spread x1,5 ; au moins 60 % de mois
positifs en 2026. Lots : on garde les tiens seulement s'ils font mieux que des lots egaux LES DEUX annees.

## Prediction (ecrite avant)

- Sens « contrer » (celui de l'indicateur, parier sur le retour) : perdant en M1-M5, comme toutes les
  idees de retour testees sur ce BTC (le spread de 17 $ pese lourd face a un TP de 200 $).
- 0 reglage retenu, au mieux 1 sur les trios lents (30/60/240).
- Tes lots par couleur : utiles seulement si le vert fait nettement mieux que le bleu et le jaune ;
  je prevois des couleurs a peu pres equivalentes (avant les 2 premiers mois : vert trop rare pour conclure).

## Resultats

(a remplir apres le calcul)
