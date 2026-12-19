# nas_fvgle_semaine.csv -- d ou viennent les chiffres

Historique des trades FERMES du compte demo 700140399, symbole **NAS100.s**,
numero magique **20261210**, du **11 decembre 2026** au 18 decembre inclus.
56 positions. Obtenu **en lecture seule** : aucun ordre passe, aucun reglage
modifie, le terminal n a pas ete ferme ni touche.

## Les colonnes

    ouverture_ny ; fermeture_ny ; sens ; lot ; prix_entree ;
    stop_initial ; prix_sortie ; profit_usd

**Les heures sont en heure de New York**, pas en heure serveur : c est ainsi que
le robot les enregistre (`ServerToNY`, FvgLiquidityEngine.mq5 ligne 1735). Les
deux premieres colonnes sont nommees en consequence, pour qu on ne s y trompe
pas si le fichier voyage seul.

## La source : le robot tient deja ce journal

`FvgLiquidityEngine` ecrit lui-meme un CSV de chaque position fermee, dans
`Common\Files\FVGLE_NAS100.s_trades.csv` (ligne 1741). Son profit vient de

    DEAL_PROFIT + DEAL_COMMISSION + DEAL_SWAP + DEAL_FEE

sommes sur tous les deals de la position (lignes 1706-1712). **Ce sont les
chiffres du courtier, pas une estimation.** Le filtre par magique est acquis par
construction : seule cette instance ecrit ce fichier, et le prefixe `BT_` separe
les passes de backtest (ligne 2542).

Sept colonnes sur huit s y lisent directement. La huitieme -- le **prix de
sortie** -- n y est pas : la colonne `sortie` du robot porte le MOTIF (SL, TRAIL,
BE, DUREE_MAX), pas un prix.

## Le prix de sortie : calcule, puis verifie deux fois

La taille de contrat de NAS100.s a ete **mesuree, pas supposee**. Sur les trades
ou le journal du terminal donne le prix de sortie et ou la position est sortie
en une seule fois :

    profit / ((sortie - entree) * lot)  =  0.99999  et  1.00001

Donc **1 lot = 1 $ par point d indice**. Il s ensuit, exactement :

    profit = somme_i (px_i - entree) * v_i * sens   avec   somme_i v_i = lot
    donc   entree + profit / (sens * lot)  =  somme_i px_i*v_i / lot

c est-a-dire le prix de sortie **pondere par le volume** -- vrai pour une sortie
unique comme pour une sortie en plusieurs fois (31 des 56 sont des sorties
echelonnees, paliers TP1 ou TP1+TP2).

Deux controles independants, qui ne partagent aucune hypothese :

1. **Les 22 sorties au stop sans palier.** Le prix calcule doit retomber sur le
   stop initial, et il le fait : ecart median **0,0003 point**, et 20 des 22 a
   moins de 0,01 point. Les deux restants (1,12 et 5,69 points) sont du
   glissement sur le stop, ce qui est normal.
2. **Les 6 positions dont le journal du terminal donne tout le volume ferme.**
   Le prix calcule contre le prix mesure : ecart median **0,0012 point**.

## Ce que le fichier ne contient pas

- Les positions encore **ouvertes** au 18 decembre : le robot n ecrit sa ligne
  qu a la fermeture.
- Le **detail des sorties partielles** : une position echelonnee donne une
  ligne, avec un prix de sortie pondere. Le detail tranche par tranche existe
  dans le CSV du robot (colonnes `paliers`, `mfe_r`, `mae_r`).
- Les trades des **9 et 10 decembre** (12 positions), ecartes parce que la
  demande part du 11.

## Le total

    56 trades | 32 gagnants (+21 761,53 $) | 24 perdants (-13 899,95 $)
    net +7 861,58 $ | meilleur +1 971,74 $ | pire -701,12 $

## Un outil ecarte

`MQL5\Scripts\EXPORT_HISTO_NAS.mq5` avait ete ecrit et compile pour lire
l historique par `HistorySelect`. Il n a **pas** servi : il aurait fallu le
glisser sur un graphique, et MetaTrader est accorde en lecture seule au controle
d ecran. Il reste dans le depot, inutilise, au cas ou.
