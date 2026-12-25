# L ORDER BLOCK REAGIT-IL MIEUX QUE LE FVG ?

Pre-enregistre le 2026-12-08, AVANT la premiere passe.

## D ou vient la question

L utilisateur a vu un rectangle orange / rose sur le NAS100 et a suppose un
order block. **Ce n est pas ce que l EA dessine** : dans `Draw()`
(`FvgLiquidityEngine.mq5`), `g_ob` n apparait nulle part. Les order blocks ne
sont JAMAIS dessines ; ils ne servent qu a produire une etiquette de
confluence (`OverlapsOB`, ligne 786). Les seuls `OBJ_RECTANGLE` sont les FVG,
en IndianRed (M15) et Maroon (H1) pour les baissiers -- IndianRed est un rouge
rose qui, sur fond sombre, se lit comme du saumon. L orange de la ligne 1934
est un `OBJ_TREND`, une ligne tiretee de liquidite, pas un rectangle.

La question « l order block reagit-il mieux » reste entiere, et elle n a
jamais ete mesuree : l EA calcule des order blocks sans jamais les traiter
comme zone d entree.

## La definition, prise dans l EA et non inventee

Portage exact de la boucle `BuildOB` de `FvgLiquidityEngine.mq5` :

1. Pivots M15 de rayon 2 -> dernier swing haut `sh`, dernier swing bas `sl`.
2. **Cassure de structure** a la bougie k : cloture au-dessus de `sh`
   (haussier) ou au-dessous de `sl` (baissier). Chaque swing ne peut etre
   casse qu une fois.
3. On remonte de 1 a 10 bougies AVANT la cassure et on prend la **premiere
   bougie de couleur opposee**.
4. La zone est son **haut et son bas** (pas son corps).
5. `created` = cloture de la bougie de CASSURE, pas celle de l order block :
   la zone n existe pas avant qu on sache qu il y a eu cassure. Aucun regard
   vers l avenir.

## Ce qui est tenu identique, pour que la comparaison veuille dire quelque chose

Order blocks et FVG passent par **le meme** `apply()`, le meme `confirm()`,
le meme `stop_dist()`, le meme `outcome()`, le meme bootstrap par journees et
la meme reference HASARD appariee en heure NY et en sens. **La seule chose qui
change entre les deux familles est la definition de la zone.**

Deux consequences declarees d avance, parce qu elles desavantagent l order
block et qu il ne faudra pas les decouvrir apres coup :

- La bande de taille `[0,25 ; 3,00]` ATR et le plafond de remplissage de 75 %
  du banc s appliquent aussi aux order blocks, alors que l EA ne leur impose
  ni l une ni l autre. Les order blocks mesures ici sont donc **plus
  severement bornes** que ceux de l EA.
- La duree de vie est de 96 bougies M15, la meme que pour les FVG, la ou l EA
  garde ses order blocks sur 200 bougies.

Si l order block perd, ces deux points seront rappeles dans le verdict.

## Les hypotheses, figees

| code | zone | regle |
|---|---|---|
| `A_fvg` | FVG | frais, premier contact (hypothese A du banc fige) |
| `A_ob` | OB | frais, premier contact |
| `J_fvg` | FVG | A + confirmation M5 |
| `J_ob` | OB | A + confirmation M5 |
| `E_ob` | OB | A_ob + tendance H1 dans le sens |
| `H_ob` | OB | A_ob + chasse de stops opposee dans les 3 h |
| `Z_ob` | OB | **controle** : A_ob a CONTRESENS |
| `Z` | FVG | **controle** : A_fvg a CONTRESENS |

Huit hypotheses. La p-valeur de permutation de la MEILLEURE corrige les
comparaisons multiples sur les huit.

Quatre instruments : NAS100.s, SP500.s, DJ30.s, GER40.s, en M5, du 2025.01.02
au 2026.11.30 (`C:\MT5_work\bougies`).

## LA REGLE DE DECISION

**L order block est declare meilleur que le FVG** si et seulement si, **sur
chacun des quatre instruments** :

1. `A_ob` a un ecart au hasard superieur a `A_fvg`, **et** `J_ob` superieur a
   `J_fvg` ;
2. l IC 95 % de la meilleure des deux exclut zero ;
3. son esperance **nette** (apres spread) est positive ;
4. le controle `Z_ob` n est **pas** positif lui aussi -- s il l est, la zone
   capte de la volatilite, pas une direction ;
5. la p-valeur de permutation de la meilleure hypothese est < 0,05.

Si une seule condition manque sur un seul instrument, l order block n est pas
declare meilleur, et le registre dira laquelle.

## Ce qui est ecrit d avance, et ne sera pas renegocie

- **Le nombre d occurrences de chaque famille sera rapporte en premier.** Si
  l order block a l air meilleur en se declenchant dix fois moins, ce sera dit
  « plus rare », pas « meilleur ».
- **Si NI l order block NI le FVG ne battent le hasard**, la conclusion ecrite
  d avance est que le probleme n est pas le choix de la zone, et ce ne sera
  **pas** une raison d essayer un troisieme type de zone. Onze idees sont deja
  tombees sur ce banc ; une douzieme forme de rectangle n est pas une
  hypothese neuve, c est la meme hypothese repeinte.
- **Rien ne sera applique au 399.** Cette mesure ne propose aucun changement
  sur un compte en service.
