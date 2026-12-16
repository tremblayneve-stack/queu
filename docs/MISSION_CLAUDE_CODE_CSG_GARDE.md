# Mission : mesurer les six garde-fous de CANAL_SCALP_GRID_V2G

Fichier autonome. A suivre etape par etape sur le PC Windows de l utilisateur.
Installation de test : **`C:\MT5_Demo3`** uniquement. **Jamais `C:\MT5_Demo2`** (un robot y tourne en reel).

## Ce qu est la V2G

`MQL5/Experts/Crib/CANAL_SCALP_GRID_V2G.mq5` = `CANAL_SCALP_GRID_V2` (la methode de grille de Jeremy)
plus cinq garde-fous sur les renforts. **La V2 n est pas modifiee** : ses 64 reglages et le controle
de `tools/set_depuis_graphique.py` restent valables.

| # | Garde-fou | Reglage | Ce qu il fait |
|---|---|---|---|
| 1 | Multiplicateur adaptatif selon l ATR | `InpMultAdaptAtr` | multiplicateur = 1 + (`InpLotMult` - 1) / volatilite. Volatilite = ATR(`InpAtrLen`) / ATR de reference (`InpVolRefBars` bougies de la TF du canal, bougies fermees). Sous 1,0 : rien ne change. Jamais au-dessus de `InpLotMult` |
| 2 | Renforts limites selon la volatilite | `InpRenfortsVol`, `InpRenfortsMin` | positions max par sens = `InpMaxParSens` / volatilite, jamais moins de `InpRenfortsMin`. Le SL de saturation et le coupe-circuit « grille pleine » suivent ce plafond reduit |
| 3 | Filtre Ichimoku M5 | `InpIchiFiltre`, `InpIchiFiltreTF`, `InpIchiFiltre1re` | Ichimoku 9/26/52 calcule a la main sur la derniere bougie M5 fermee. Tendance haussiere forte = cloture au-dessus du nuage + Tenkan > Kijun + nuage haussier : plus de renfort VENDEUR. Miroir a la baisse. La 1re position n est bloquee que si `InpIchiFiltre1re` |
| 4 | Plafond d exposition | `InpExpoMaxLots` | refuse tout ordre qui porterait le total des lots (achats + ventes, ce robot) au-dessus du plafond |
| 5 | Arret d urgence | `InpDDUrgencePct`, `InpDDReprise` | drawdown d equity depuis le sommet >= seuil : tout est ferme et plus rien n entre. En reel, l arret survit a un redemarrage (variables globales `CSG_<symbole>_<magic>_pic/arret`). Relance : `InpDDReprise=true` une fois, puis le remettre a `false` |

| 6 | Verrou de bascule (demande du 11 decembre) | `InpVerrouBascule`, `InpVerrouHeures`, `InpVerrouSeuilDeg` | sens du canal = signe de son inclinaison, relu a chaque bougie de la TF du canal. Baissier -> haussier : **achats seulement** pendant `InpVerrouHeures` (1 h). Haussier -> baissier : **ventes seulement**. Les positions deja ouvertes sont gerees normalement. Zone morte optionnelle autour de 0 degre |

| 7 | Multiplicateur selon le drawdown | `InpMultDD`, `InpMultDDPct` | a 0 % de drawdown d equity : `InpLotMult` ; baisse en ligne droite jusqu a x1,0 a `InpMultDDPct` (10 %). Avec le 1, on garde le plus petit des deux |
| 8 | Lots fixes par cran | `InpLotsFixes` | liste separee par des virgules (1re position, 1er renfort, ...). Vide = la formule de la V2. Remplie, le multiplicateur n a plus d effet |
| 9 | Detecteur de mouvement fort (demande du 12 decembre) | `InpFortImpuls`, `InpFortVolume`, `InpFortCompression`, `InpFortMinutes`... | relu a chaque bougie M1 fermee. **a. impulsion** : 3 ATR M1 habituels en 5 min ; **b. volume** : bougie M1 a 3 fois le volume de ticks habituel ; **c. compression** : Bollinger M5 (20, 2) parmi les 5 % les plus etroites des 100 dernieres bougies (cassure probable). Un declenchement = **aucune entree, ni 1re ni renfort, pendant 30 min** (prolongee a chaque nouveau declenchement). Positions ouvertes gerees normalement. « Habituel » = moyenne des 60 M1 avant la fenetre. Les annonces economiques ne sont pas couvertes (pas de calendrier dans le testeur) |
| 10 | Canal de la TF superieure (idee de l utilisateur, 12 decembre) | `InpSupSortie`, `InpSupBord`, `InpSupTF`, `InpSupBordPct`, `InpSupRetourPct` | meme canal que le robot, calcule en M5 (ou M3), bougies fermees. **a. sortie** : la bougie M5 ferme hors de son canal -> aucune entree 30 min (renouvele tant qu elle ferme dehors). **b. bordure** : prix colle au haut du canal M5 (au-dessus de 90 % de sa largeur) -> **plus de vente** tant qu il n est pas revenu au milieu (50 %) ; miroir en bas pour les achats. Idee : prix au plafond du M5 et sorti du M1 = BTC fort, ca peut continuer |
| 11 | Journee trop grande | `InpJourneeMax`, `InpJourneeX`, `InpJourneeJours` | ecart haut-bas du jour >= 1,5 x l ecart moyen des 20 derniers jours -> plus aucune entree jusqu au lendemain (jour serveur) |
| 12 | Spread qui s elargit | `InpSpreadPause`, `InpSpreadX` | spread >= 3 x le spread moyen des 60 dernieres M1 -> pause 30 min. Seul detecteur qui peut voir AVANT le mouvement |
| 13 | ADX | `InpAdxPause`, `InpAdxTF`, `InpAdxLen`, `InpAdxSeuil` | ADX(14) de la derniere bougie M5 fermee >= 30 -> pause 30 min |
| 14 | Canal gardien (idee de l utilisateur, 12 decembre) | `InpCanal2Per`, `InpCanal2Dev` | 2e canal sur la **meme TF** que le canal du robot, mais plus long (ex. robot sur 80, gardien sur 120). Prix dans le gardien : rien ne change. Prix **sorti** du gardien : tout est **gele** (aucune entree ni renfort, rien n est ferme) jusqu a ce qu il y rentre ; sorties et SL panier restent actifs, et pendant le gel la grille compte comme pleine pour le coupe-circuit (`InpDeclSLmaxRenfort`). Fin de journal : `V2G : canal gardien N : X sortie(s), Y h hors du canal` |
| 15 | SL panier proportionnel (12 decembre) | `InpStopProp` | `InpStopPanierUSD` est pense pour une grille pleine ; avec moins de positions il devient trop permissif. Seuil = `InpStopPanierUSD` x lots ouverts / lots d un cote plein, jamais plus large que le reglage. Meme distance de prix entre prix moyen et stop, quelle que soit la taille du panier. Le journal affiche le montant par lot |
| 16 | Filtre RSI H4 (13 decembre) | `InpRsiH4Filtre` | Le signal qui a passe le test pre-enregistre (registre, section 23). RSI 14 H4 (bougie fermee, Wilder) > 70 -> aucune VENTE ; < 30 -> aucun ACHAT (1re position et renforts). Rien n est ferme. Variantes 38 (seul) et 39 (avec le gardien 200). Voir aussi `docs/MISSION_CLAUDE_CODE_RSI_SUIVI_H4.md` |

Tous sont **eteints par defaut** : sans eux, la V2G doit faire exactement ce que fait la V2.
Numero magique par defaut **970610** (la V2 : 970600).

**A dire a l utilisateur des le debut** : le registre (sections 24 et 25) montre qu aucune configuration de
la V2 n est positive sur les deux fenetres. Ces garde-fous **limitent les degats** ; ils ne peuvent pas
creer un avantage qui n existe pas.

## Etape 1 : copier et compiler

```powershell
git pull
Copy-Item MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5 C:\MT5_Demo3\MQL5\Experts\Crib\
```
Compiler avec MetaEditor de `C:\MT5_Demo3` : **0 erreur, 0 avertissement**. Toute erreur : la corriger
dans le depot (commentaires sans accents), relancer `python -m pytest tools/tests/test_csg_garde.py -q`,
pousser.

## Etape 2 : les reglages reels de l utilisateur

Si `C:\MT5_Demo3\MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2.set` n existe pas ou date d avant son
dernier changement de reglages, le refaire depuis son graphique :
```powershell
python tools\set_depuis_graphique.py --graphique <son chartNN.chr> --source MQL5\Experts\Crib\CANAL_SCALP_GRID_V2.mq5 --sortie C:\MT5_Demo3\MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2.set
```
Il doit dire « les deux versions concordent ». Sinon : s arreter et le dire.

## ORDRE LOGIQUE DES TESTS (a suivre dans cet ordre)

Pourquoi un ordre : on elimine tot ce qui ne sert a rien, avec les passes les plus courtes, et on ne
teste les protections que sur la BONNE base. Chaque phase a une **porte** : si elle n est pas passee, on
s arrete et on le dit a l utilisateur. Toutes les valeurs restent celles figees dans `csg_garde_set.py`.
Un dossier de sortie **different** par phase (`-Sortie`), sinon les resultats se melangent.

| Phase | Quoi | Passes | Porte pour continuer |
|---|---|---|---|
| 1 | Controle : la V2G sans garde-fou = la V2 | 1 | -5 964 $ sur 2026.08-12 |
| 2 | Tri rapide sur les VRAIS SL panier | 10 SL x 45 variantes, fenetres de 1-2 jours | au moins un SL reproduit |
| 3 | Choisir la BASE : lots et ecart | 13 variantes x 2 fenetres | aucune (au pire, la base reste l original) |
| 4 | Protections retenues en 2, posees SUR la base | survivantes x 2 fenetres | au moins une protection utile |
| 5 | Combiner les protections utiles (3 au plus) | 1 a 3 x 2 fenetres | la combinaison fait mieux que la meilleure seule |
| 6 | Confirmer sur une periode JAMAIS utilisee | 2 (candidate et original) | la candidate tient |
| 7 | Demo, petits lots, 4 a 8 semaines | - | memes resultats qu au backtest |

**Phase 1 - controle** (quelques minutes)
```powershell
powershell -File tools\csg_garde.ps1 -Seulement 0 -Fenetres '2026.08.01-2026.12.01' -Sortie C:\MT5_work\resultats\p1
python tools\lit_csg_garde.py C:\MT5_work\resultats\p1
```
Pas -5 964 $ : on s arrete, la V2G ne reproduit pas la V2 et rien d autre n aurait de sens.

**Phase 2 - tri sur les vrais SL** (l etape 5 ci-dessous, avec toutes les variantes). C est le test le
plus RAPIDE (fenetres courtes) et le plus parlant pour l utilisateur. On garde pour la phase 4 chaque
protection qui **evite ou reduit** la perte sur au moins la moitie des SL reproduits, sans en rendre
aucun pire. Les autres sont **eliminees** : si une protection n aide meme pas les jours de perte, elle
n aidera pas ailleurs. Rappel : passer cette phase ne prouve rien ; ne pas la passer elimine.
Exceptions : les variantes de lots/ecart (8, 9, 10, 23 a 31) vont TOUTES en phase 3, elles changent tout
le comportement, pas seulement les jours de perte.

**Phase 3 - la base** (le levier deja prouve : ecart entre renforts et taille des lots)
```powershell
powershell -File tools\csg_garde.ps1 -Seulement '0,8,9,10,23,24,25,26,27,28,29,30,31' -Sortie C:\MT5_work\resultats\p3
python tools\lit_csg_garde.py C:\MT5_work\resultats\p3
```
Base = la case du tableau croise qui a le **plus petit drawdown en equity sur les deux fenetres** sans
net plus mauvais que l original, en preferant une case dont les voisines vont dans le meme sens. Si
aucune ne fait mieux que l original, la base reste l original (`-Base` vide).

**Phase 4 - les protections sur la base** (seulement les survivantes de la phase 2)
```powershell
powershell -File tools\csg_garde.ps1 -Base 25_e3p0_x2 -Seulement '0,15,16,35,36,37' -Sortie C:\MT5_work\resultats\p4
python tools\lit_csg_garde.py C:\MT5_work\resultats\p4
```
(exemple : remplacer `25_e3p0_x2` par la base choisie et la liste par les survivantes ; garder `0`, qui
est la base sans protection et sert de reference). Une protection est **utile** si elle baisse le
drawdown sur les deux fenetres sans baisser nettement le net. Sur une base deja tres prudente, il est
normal que plusieurs protections ne servent plus a rien : c est une bonne nouvelle, moins de pieces.

**Phase 5 - combiner** (3 protections au plus, les plus utiles de la phase 4)
```powershell
powershell -File tools\csg_garde.ps1 -Base '25_e3p0_x2+35_gardien200+36_stop_prop' -Seulement 0 -Sortie C:\MT5_work\resultats\p5
```
`+` empile les variantes. Comparer a la meilleure protection seule de la phase 4 : si la combinaison ne
fait pas mieux, garder la plus simple.

**Phase 6 - la preuve** (periode jamais utilisee pour choisir quoi que ce soit)
```powershell
powershell -File tools\csg_garde.ps1 -Base '<candidate de la phase 5>' -Seulement 0 -Fenetres '2025.01.01-2026.04.01' -Sortie C:\MT5_work\resultats\p6c
powershell -File tools\csg_garde.ps1 -Seulement 0 -Fenetres '2025.01.01-2026.04.01' -Sortie C:\MT5_work\resultats\p6o
```
La candidate doit faire mieux que l original sur 2025 aussi (drawdown, et net pas plus mauvais). Si elle
echoue ici, le choix des phases 3 a 5 etait de la chance : le dire, ne pas passer en demo. Si les ticks
de 2025 ne sont pas disponibles chez le courtier, prendre la plus longue periode disponible avant
2026.04 et le noter.

**Phase 7 - demo** : la candidate seule, sur un compte DEMO, lots minimums, 4 a 8 semaines, numero
magique 970610. Comparer chaque semaine aux backtests. Jamais sur le compte reel sans l accord ecrit de
l utilisateur.

Les etapes 3, 4 et 5 ci-dessous decrivent les outils en detail ; l ordre ci-dessus dit QUAND les lancer.
Lancer les 76 passes d un coup (etape 3 sans `-Seulement`) reste possible, mais prend plus de temps et
teste des protections sur une base qui ne sera peut-etre pas retenue.

## Les deux versions demandees le 11 decembre (en plus de l original)

| | Original (variante 0) | **Version B moderee** (variante 8) | **Version C optimisee** (variante 9) |
|---|---|---|---|
| multiplicateur | le sien (x3) | **x2** | **x2 au plus**, baisse avec le drawdown (x1 a 10 %) |
| positions max par sens | les siennes (6) | **4** | **4** |
| sortie | la sienne | **80/20** : 80 % a la mediane, 20 % de runner au break-even | **80/20** |
| filtre | aucun | **ATR adaptatif** : multiplicateur et nombre de renforts reduits quand l ATR depasse sa moyenne (garde-fous 1 et 2) | **tendance M5** : pas de renfort contre une tendance Ichimoku M5 forte (garde-fou 3) |
| exposition max | aucune | aucune | **0,49 lot** = les 4 crans de C |

**Version D lots fixes** (variante 10) : l original en tout, sauf les lots : **0,01 / 0,05 / 0,1 / 0,3 /
0,6 / 1** pour les positions 1 a 6 (`InpLotsFixes`, `InpMaxParSens=6`), soit 2,06 lots si un cote est
plein, contre 20,05 avec la formule x3 de l utilisateur.

« 80/20 » = `InpModeSortie=0`, `InpPartMediane=80`, `InpBEapresPartiel=true`, et les sorties qui la
remplaceraient coupees (`InpSortieSimple=false`, `InpIchiSortie=0`). Tous les autres reglages restent
ceux de l utilisateur : `csg_garde_set.py` affiche chaque reglage change (avant -> apres) ; recopier
ces lignes dans le registre. C garde la base de B (x2, 4 positions) pour que l ecart B / C ne vienne
que des filtres.

## Grille ecart entre renforts x lots (demande du 12 decembre)

Le seul levier deja **prouve** (registre 24.3) : plus d ecart entre les renforts = moins de drawdown, de
facon reguliere. Combine ici avec des lots qui grossissent moins. Tout le reste = l original.

| lots \ ecart (`InpEcartMinAtr`) | 1 ATR | 2 ATR | 3 ATR |
|---|---|---|---|
| x2 (`InpLotMult=2`) | 23 | 24 | 25 |
| x1,5 (`InpLotMult=1.5`) | 26 | 27 | 28 |
| lots fixes 0,01 / 0,05 / 0,1 / 0,3 / 0,6 / 1 | 29 | 30 | 31 |

`lit_csg_garde.py` imprime ce tableau (net / drawdown) pour chaque fenetre. Une case n est bonne que si
elle l est sur les deux fenetres ; une reponse reguliere d une case a l autre est plus credible qu une
case isolee.

## Etape 3 : les passes (valeurs FIGEES, ne pas les regler)

```powershell
powershell -File tools\csg_garde.ps1
```
Il fabrique 45 jeux de reglages (`tools/csg_garde_set.py`) : aucun garde-fou, chacun des cinq seul,
les cinq ensemble, le verrou de bascule seul, les versions B, C et D, puis le detecteur de mouvement
fort : chacun des trois detecteurs seul et les trois ensemble, puis le canal TF sup (sortie M5,
bordure M5, les deux en M3, les deux en M5), journee, spread, ADX, et 10 (M5) + 11 + 12 + 13 ensemble, la **grille ecart x lots** ci-dessous, et le canal gardien (periode 1,5 x et 2 x celle de
l utilisateur, puis son exemple : canal 80 / gardien 120, et un gardien 200 : sur sa capture BTCUSD M1 du
12 decembre, un SL panier est tombe quand le prix est sorti du canal P200 de son indicateur LRC), le SL panier
proportionnel seul, et le gardien 200 avec le SL panier proportionnel. Valeurs ecrites **avant** de voir un resultat : reference 500 bougies, multiplicateur plancher
1,0, renforts minimum 2, Ichimoku M5 sur les renforts seulement, plafond = les 4 premiers crans d un sens,
arret d urgence a 10 %, verrou de bascule 1 h sans zone morte. BTCUSD M5, ticks reels, fenetres
2026.04.01-08.01 et 2026.08.01-12.01 : 76 passes. Pour le detecteur, recopier la ligne de fin de journal
`V2G : mouvement fort ... en pause X h au total` : un detecteur qui met le robot en pause la moitie du
temps ne « protege » pas, il arrete de trader, et il faut le dire. Pour le verrou, noter aussi la ligne
`V2G : N bascule(s) du canal` en fin de journal : si le canal bascule des dizaines de fois par jour, le
verrou ne bloque presque rien d utile, et il faut le dire.

**Ne pas** relancer avec d autres valeurs pour « trouver mieux » : sur deux fenetres, ce serait
apprendre le passe.

## Etape 4 : lire et rendre compte

```powershell
python tools\lit_csg_garde.py C:\MT5_work\resultats\v2g_garde
```
1. **Controle d abord** : la ligne « aucun (controle) » de la fenetre 2026.08-12 doit rendre **-5 964 $**
   comme la V2 (registre 24.2). Sinon : ne rien conclure, chercher la difference, la corriger.
2. Comparer **original / B / C / D** sur les deux fenetres : net, drawdown en equity, PF, entrees.
   B, C ou D ne « bat » l original que si c est vrai sur **les deux** fenetres.
3. Un garde-fou est **utile** s il baisse le drawdown en equity sur **les deux** fenetres.
4. Dire clairement si le net reste negatif.
5. Verifier dans le journal du testeur la ligne `V2G : lots par cran [...]` et, pour la passe 5, la
   ligne `ARRET D URGENCE` si le seuil a ete touche.

Ajouter une section au registre `docs/REGISTRE_VERIFICATIONS.md` (tableau des 76 passes, controle,
verdict), puis commit et push sur la branche de travail.

## Etape 5 : les SL panier qui se sont VRAIMENT produits sur le compte

Demande de l utilisateur : sur ses vrais SL panier, les garde-fous auraient-ils empeche ou diminue la perte ?

1. Dans le terminal ou la V2 a tourne (compte de l utilisateur, **lecture seule**), lancer le script
   `MQL5/Scripts/Queu/ExportDealsCSG.mq5` (le copier dans `MQL5\Scripts\Queu\`, compiler, le glisser sur
   un graphique, `InpJours` = 180). Il ne trade pas ; il ecrit `MQL5\Files\deals_csg.csv`. Si la V2 a
   tourne sur plusieurs installations ou comptes, le faire dans chacune et rejouer chaque liste.
2. Trouver les SL panier :
   ```powershell
   python tools\csg_sl_reels.py extraire --deals <terminal>\MQL5\Files\deals_csg.csv --sortie C:\MT5_work\resultats\v2g_sl\sl_reels.csv
   ```
   Un SL panier = des positions « CSG A/V<n> » fermees ensemble (moins de 60 s) pour au moins 20 $ de
   perte (`--seuil` = le `InpStopPanierUSD` de l utilisateur s il est different). Les 10 plus recents.
   Recopier la liste dans le registre.
3. Rejouer chaque evenement avec les 45 variantes (ticks reels, du jour du debut du panier au lendemain du
   stop, sur le symbole de l evenement) :
   ```powershell
   powershell -File tools\csg_sl_reels.ps1
   python tools\csg_sl_reels.py lire --evenements C:\MT5_work\resultats\v2g_sl\sl_reels.csv --dossier C:\MT5_work\resultats\v2g_sl
   ```
4. **Controle** : un evenement ne compte que si le backtest SANS garde-fou reproduit un SL panier au meme
   moment (« reproduit »). Sinon (reglages changes depuis, panier commence la veille...), il est ecarte et
   on dit pourquoi. Aucun evenement reproduit = ne rien conclure.
5. **Le piege** : un filtre juge seulement sur les jours de perte parait toujours bon (un robot qui ne trade
   pas ne perd jamais). Un garde-fou n est retenu que s il aide sur les SL reels **ET** ne degrade pas les
   periodes completes de l etape 3. Le dire en ces termes a l utilisateur.

## Etape 6 (a la demande) : la version EPUREE reglee comme le demo

L utilisateur veut envoyer a un ami `MQL5/Experts/Crib/CANAL_SCALP_GRID_V2_EPURE.mq5` (la methode seule,
19 reglages) **exactement** comme la V2 qui tourne sur son demo. Ses valeurs sont dans le graphique :

```powershell
python tools\csg_epure_reglages.py --reglages <le chartNN.chr du graphique de la V2 sur le demo> --sortie C:\MT5_work\resultats\CANAL_SCALP_GRID_V2_EPURE.mq5
```

(`--reglages` accepte aussi un `.set` enregistre depuis l onglet Parametres du robot.)
- **OK** : la copie ecrite a pour valeurs par defaut celles du demo (numero magique compris). La compiler
  dans MetaEditor (0 erreur), puis la donner a l utilisateur avec la liste « Valeurs reprises du demo ».
- **REFUS** : une option retiree de la version epuree est ACTIVE sur le demo (l outil la nomme). Ne PAS
  bricoler : le dire a l utilisateur ; l option doit etre remise dans la version epuree.
- Ne jamais la poser sur un graphique : c est un fichier a donner, pas a lancer.

## Interdits

- `InpTradeEnabled` n existe pas dans ce robot : il trade des qu il est pose sur un graphique.
  **Ne jamais le poser sur un graphique de compte reel** sans l accord ecrit de l utilisateur.
- Ne pas lancer la V2 et la V2G sur le meme symbole avec le meme numero magique.
- Ne pas modifier `CANAL_SCALP_GRID_V2.mq5`.
