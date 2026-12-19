# Pre-enregistrement : les heures de trading du FVGLE

Ecrit le 2026-12-09, **avant** la premiere passe. Rien dans ce fichier ne
sera modifie apres avoir vu un resultat ; les corrections sont ajoutees
datees a la fin.

## D ou vient la question

L utilisateur constatait que le FVGLE du 399 ne prend pas de trades. Le
journal du 2026-12-09 montre trois setups refuses pour `confluences < 3`
(11:59, 12:24, 12:49 NY), puis un quatrieme a 14:20 refuse avec le motif
explicite **« setup valide mais hors des sessions autorisees »**, 3/5
confluences et score 83.

Deux verrous distincts ont ete trouves, et ils portent sur les **memes**
heures :

1. `TradingWindow()` n autorise que l union des trois fenetres activees :
   02:00-05:00 et 08:00-11:30 NY. Hors de la, aucune entree, quel que soit
   le score.
2. C3 (`InVolatileSession`) est fausse exactement sur ces memes heures, donc
   hors session le plafond de confluences tombe a 4, et en pratique a 2-3.

Les deux ensemble expliquent le silence. Lever un seul des deux ne suffit
pas : les setups de 11:59/12:24/12:49 avaient 1 a 2 confluences (verrou 2),
celui de 14:20 en avait 3 mais etait hors heures (verrou 1).

## Ce qui a ete mis en service AVANT la mesure, et pourquoi

Sur demande explicite et repetee de l utilisateur (« je veux qu il trade »,
« enleve sa »), deux entrees ont ete ajoutees et mises a `true` par defaut,
puis deployees sur le 399 le 2026-12-09 a 14:23 :

- `InpToutesHeures` : `TradingWindow()` cesse de filtrer par session. Le
  week-end, `InpForbiddenHours` et le filtre d annonces restent actifs.
- `InpSessionAcquise` : C3 est comptee acquise hors session volatile.

**Ceci n est pas mesure.** C est un choix du proprietaire du compte, pris en
connaissance du fait que le reglage en service (`profil 1`, score 55 = cellule
c005 du §42) perdait deja 716,67 a la confirmation et 598,34 en t3. La mesure
ci-dessous sert a dire s il faut revenir en arriere.

Consequence a retenir : **le defaut du depot a change**. Toute mesure
ulterieure doit fixer ces deux entrees explicitement dans sa grille.

## Hypothese

H1 : autoriser le trading hors des sessions volatiles ameliore le resultat net.
H0 : cela le degrade ou n y change rien.

## La grille : 2 x 2, pour separer les deux effets

| cellule | InpToutesHeures | InpSessionAcquise | ce que c est |
|---|---|---|---|
| h001 | false | false | l etat d avant le 2026-12-09, identique a c005 du §42 |
| h002 | true  | false | heures ouvertes, C3 continue de couter une confluence |
| h003 | false | true  | C3 acquise, mais heures toujours fermees |
| h004 | true  | true  | **ce qui est en service depuis 14:23** |

Tous les autres parametres sont ceux du 399 : `InpProfile=1`,
`InpMinScore=55`, `InpForbiddenHours=15:00-16:10`, `InpNewsFilter=true`,
`InpMaxDDPct=8.0`.

## Les trois fenetres

Les memes que le §42, pour que les tableaux soient comparables.

| fenetre | du -> au |
|---|---|
| calibrage | 2026.06.01 -> 2026.12.01 |
| confirmation | 2026.01.01 -> 2026.06.01 |
| t3 (anterieure) | 2025.06.01 -> 2026.01.01 |

NAS100.s M5, ticks reels (Model=4), installation du banc `C:\MT5_Demo3`.

## La regle de decision, ecrite d avance

`h004` est **gardee en service** seulement si les trois conditions tiennent :

1. `h004` fait mieux que `h001` en net dollars sur **chacune** des deux
   fenetres de controle (confirmation ET t3) prises separement. La fenetre de
   calibrage ne compte pas pour cette condition.
2. Le classement des quatre cellules transfere : Spearman > 0 entre le
   calibrage et chacune des deux fenetres de controle.
3. La p-valeur de permutation de la meilleure cellule est < 0,05 apres
   correction pour les quatre comparaisons.

Si une seule condition echoue, **retour a `h001`** sur le 399, c est-a-dire
les deux entrees a `false`.

Si `h002` ou `h003` gagne seule, cela designe lequel des deux verrous valait
la peine d etre leve, et c est ce reglage-la qui est applique, pas `h004`.

## Ce que je m interdis

- Ajouter une cellule apres avoir vu les resultats.
- Juger sur le nombre de trades : plus de trades n est pas un avantage.
- Juger sur la fenetre de calibrage seule.
- Oublier que le compte de confluences du banc Python n a que quatre termes
  (C4 implicite) ; cette mesure passe par le testeur MT5, pas par le banc.
