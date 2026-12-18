# Mission pour Claude Code -- CANAL_SCALP_GRID_V2R (sortie a la ligne exterieure)

Ce fichier est **autonome**. Il est destine a Claude Code sur le poste Windows de l utilisateur
(MetaTrader 5, PU Prime). **Rien n a ete compile** : le travail a ete fait dans un conteneur Linux.

## L idee de l utilisateur (18 decembre 2026)

Sa grille de demo (`CANAL_SCALP_GRID_V2`, reglages `docs/donnees/csg_v2_demo.set` : M1, canal 80,
lots 0,05 + 0,10 par cran, 6 crans, sortie simple 80 % mediane / reste bordure, verrou 800/100/0,75,
SL panier 3 000 $), avec UNE regle de plus :

> quand la **majorite** des positions d un cote ont ete posees **en dehors du canal**, on ne vise plus
> le retour a la mediane : on ferme **tout le cote** des que le prix **touche la ligne exterieure** du
> canal en revenant (plus proche des renforts).

## Le code

- `MQL5/Experts/Crib/CANAL_SCALP_GRID_V2R.mq5` : copie EXACTE de la V2 du 16 decembre + l option
  `InpRetourLigne` (false par defaut), magic **970630**. Seules differences avec la V2 (test
  `tools/tests/test_csg_v2r.py`) : le magic, une marque « H » au bout du commentaire d une position posee
  hors du canal (vente : bid > ligne haute ; achat : ask < ligne basse ; seulement si l option est
  allumee), et la sortie :
  - majorite = plus de la moitie des positions du cote portent la marque « H » ;
  - ventes : 100 % des que `ask <= ligne haute` ; achats : 100 % des que `bid >= ligne basse` ;
  - ce cote ne passe alors plus par la mediane ni la bordure ; le verrou et le SL panier restent actifs ;
  - ne joue qu avec `InpSortieSimple = true` (le reglage de la demo).
- Presets : `MQL5/Presets/CSG_V2R_demo_retour_ligne.set` (option allumee) et `CSG_V2R_demo_temoin.set`
  (option eteinte). Tous les autres reglages = ceux de la demo.
- **Ne pas modifier `CANAL_SCALP_GRID_V2.mq5`**, et ne jamais lancer la V2R sur le compte de la demo
  avec le magic 970600.

## Etape 1 : compiler

Copier `CANAL_SCALP_GRID_V2R.mq5` dans `C:\MT5_Demo3\MQL5\Experts\Crib\`, compiler : **0 erreur**.

## Etape 2 : controle (sans lui, rien ne compte)

BTCUSD, **ticks reels**, depot 10 000 $, commission reelle. `CSG_V2R_demo_temoin.set` contre la V2 avec
`csg_v2_demo.set` sur la meme periode (un mois suffit) : **meme net au cent pres, memes trades**.
Sinon s arreter et chercher la cause.

## Etape 3 : la mesure

Periodes **separees** : 2025.01.01 -> 2026.01.01 et 2026.01.01 -> 2026.12.16 (rien avant 2025).
Pour chacune : temoin et retour_ligne (4 passes). Rapporter : net, PF, drawdown max (% et $), nombre de
paniers, nombre de SL panier, nombre de sorties `RETOUR_LIGNE` (journal « V2R : N paniers soldes ») et
leur gain moyen.

Pour les paniers `RETOUR_LIGNE`, dire aussi ce que le temoin a fait sur le meme panier (meme heure
d ouverture) : mediane atteinte, ou SL panier. C est la vraie question : la ligne exterieure gagne-t-elle
moins par panier mais evite-t-elle des SL panier ?

## Etape 4 : verdict (fixe avant de voir les resultats)

| Verdict | Condition |
|---|---|
| **MIEUX** | net plus haut ET drawdown max pas plus haut que le temoin, **en 2025 et en 2026** |
| **PAS MIEUX** | sinon. Aucun reglage n est change pour le rattraper |

Si MIEUX : 2 a 4 semaines sur `C:\MT5_Demo3` (jamais `C:\MT5_Demo2`) avant d en parler pour la demo
principale. Ecrire les resultats dans `docs/REGISTRE_VERIFICATIONS.md` (nouvelle section), commit, push.
