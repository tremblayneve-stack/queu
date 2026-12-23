# Les comptes demo : ce qui va ou, et pourquoi

Ecrit le 16 decembre 2026. Un compte par robot, jamais deux robots sur le meme
symbole d un meme compte.

## Pourquoi un compte par robot

Les numeros magiques empechent deja un robot de toucher les positions d un autre,
mais ils n empechent pas le **partage de la marge**. Deux robots sur un compte se
ruinent l un l autre sans jamais se voir : quand le premier mange la marge, les
ordres du second sont refuses avec `[No money]`, et son rapport devient muet.
C est exactement ce qui a casse le banc Demo3 le 15 decembre.

Et surtout : si tout tourne sur un compte, une seule courbe de capital existe, et
plus aucune mesure n est attribuable a un robot.

## L attribution

| compte | install | robot | symbole | graphique | magique | depot |
|---|---|---|---|---|---|---|
| 700140399 (actuel) | `C:\MT5_Demo2` | CANAL_SCALP_GRID_V2 | BTCUSD | M1 | 970600 | en place |
| 700140399 (actuel) | `C:\MT5_Demo2` | FvgLiquidityEngine | NAS100.s | M5 | 20261210 | en place |
| a ouvrir, n 2 | a creer | CanalContact | BTCUSD | M15 | 20261240 | 10 000 $ |
| a ouvrir, n 3 | a creer | CanalContact | BTCUSD | H1 | 20261240 | 10 000 $ |
| a ouvrir, n 4 | a creer | RsiSuiviH4 | BTCUSD | H4 | 20261230 | 10 000 $ |

**Proposition du 23 decembre 2026 (5 nouveaux comptes, `docs/MODELES_DEMO.md`)** : ces modeles
remplacent les lignes n 2 a 4 ci-dessus si l utilisateur le confirme (CanalContact ne tient pas dans
le testeur, section 68 et suivantes) :

| compte | robot | symbole | graphique | magique | preset |
|---|---|---|---|---|---|
| a ouvrir, BTC 1 | Elan | BTCUSD | M15 | 20261260 | Elan_BTCUSD_M15.set (0,5 %) |
| a ouvrir, BTC 2 | CanalCassure | BTCUSD | M30 | 20261250 | CanalCassure_BTCUSD_M30_retrait.set (5 %, arret +50 %) |
| a ouvrir, NAS 1 | Elan | NAS100.s | H1 | 20261270 | Elan_NAS100_H1.set (0,5 %) |
| a ouvrir, NAS 2 | ReplisNAS | NAS100.s | H1 | 20261280 | ReplisNAS_NAS100_H1.set (0,5 %) |
| a ouvrir, 5e | RsiSuiviH4 | BTCUSD | H4 | 20261230 | voir sa mission |

Exception assumee a la regle des 0,25 % : 0,5 % sur les trois modeles « stables » (pire baisse du banc
2 a 8,5 %), 5 % sur CanalCassure a la demande de l utilisateur (plan « retirer avant la ruine »).

Les deux CanalContact portent le **meme** numero magique mais vivent sur des
comptes differents : aucun conflit. Sur un meme compte il en faudrait deux.

## Le calibrage : ce qui est deja decide, et ce qui attend une mesure

**Decide, et non negociable :**

- `InpTradeEnabled=true` seulement sur un compte demo, jamais ailleurs.
- `InpRisquePct=0.25` : 0,25 % du solde par trade. Sur 10 000 $, un trade perdant
  coute 25 $. Il faut 400 pertes d affilee pour vider le compte. C est le seul
  reglage du depot qui rend la ruine rapide impossible, et il ne bouge pas.
- Une seule position a la fois, aucun renfort. La martingale est ce qui a vide
  tous les comptes de ce depot, en 13 a 22 jours selon l echelle.

**En attente du banc (24 passes en cours, ticks reels de PU Prime) :**

- `InpSuiviDeclAtr` : 0 (eteint) ou 0,65 (stop suiveur).
- `InpRsiTfMode` : 0 (eteint) ou 4 (taille 3/2/1 + blocage au-dessus du seuil).
- `InpCanalTF` : 15 ou 60.

L autre session annonce un PF de 2,1 a 2,8 avec le suiveur et le mode 4 **sur les
prix de Binance, sans spread**. Elle ecrit elle-meme que ces chiffres sont « trop
beaux ». Tant que le banc n a pas parle, les quatre comptes partent avec les
options **eteintes** : c est la seule configuration dont la mecanique soit
etablie ailleurs que dans une optimisation.

## Ce que je ne peux pas faire

Ouvrir les comptes : il faut saisir un mot de passe, et je n en saisis aucun,
meme en demo. Tu crees les comptes, tu me donnes les numeros, et je prepare les
installs portables, les graphiques et les `.set`.

## La procedure d installation, une fois un compte ouvert

1. Copier une install portable vierge (ni `MT5_Demo2`, ni un banc).
2. Deposer `CanalContact.ex5` dans `MQL5\Experts\Queu\`.
3. Ouvrir le graphique du symbole a l unite de temps du tableau.
4. Charger le `.set` du compte, verifier `InpTradeEnabled` et `InpMagic`.
5. Noter dans le registre : date, compte, symbole, reglages exacts.

Toute modification d un reglage pendant que MT5 tourne est **perdue** : MT5
reecrit ses `.chr` depuis sa memoire a la fermeture propre. Un reglage se change
MT5 ferme, ou dans la fenetre des proprietes de l expert.
