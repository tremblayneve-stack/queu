# Pre-enregistrement : le gel du canal au changement de cote

Ecrit le 22 decembre 2026, AVANT la premiere passe aveugle.

## Ce qu il a demande, dans ses mots

> « je veux juste qu'on gelent quand des positions sont ouverte pendant que le
> prix est hors du canal haussier et que le canal change pour devenir baissier.
> normalement il aurais closer directement car le prix est deja sous la mis du
> canal ou meme deja au bas, seulement dans ce cas la on reprend le canal
> haussier qui as servi a ouvrir les positions pour continuer a les gerer
> normalement »

Et sa correction, le meme jour :

> « non le canal doit ce "figer" SEULEMENT quand il change de coté. »

La cellule `zh` est exactement ca : `InpCanalFige=true` + `InpFigeAuRetourne=true`
(ne figer QU AU changement de cote) + `InpFigeSiHors=true` (ne figer que si le
prix est HORS du canal memorise). Le temoin `z0` a les trois a `false`.

## Ce que le criblage a rendu

Fenetres de criblage, 100 % vrais ticks, depot 10 000 $ :

| fenetre    | temoin z0 : tenue / retirable | gel zh : tenue / retirable |
|------------|-------------------------------|----------------------------|
| 2025.01-05 | 100 % / +1 873                | 100 % / **+2 380**         |
| 2025.09-01 | **25 % (ruine)** / +531       | **100 %** / **+696**       |
| 2026.05-09 | 100 % / +643                  | 100 % / **+1 470**         |

`zh` bat le temoin sur les trois fenetres, sur les DEUX criteres a la fois.
C est le premier candidat de toute cette recherche a reussir ca.

## Ma prediction, avant de voir les fenetres aveugles

Je predis que `zh` tient les trois fenetres aveugles (2025.05-09, 2026.01-05,
2026.09-12) et que son gain retirable depasse celui du temoin sur au moins
deux des trois.

Je l ecris en sachant que je me suis deja trompe exactement comme ca : au
criblage j avais predit que le SL panier a 3 000 $ tiendrait, et la
confirmation aveugle l a refuse (2 fenetres sur 3). Quatorze idees sont
tombees avant celle-ci.

## Les conditions, fixees maintenant

1. `zh` tient les TROIS fenetres aveugles (100 % des bougies de sa fenetre).
2. Son gain retirable depasse celui de `z0` sur au moins deux fenetres sur trois.
3. Aucune fenetre ou `zh` fait PIRE que `z0` de plus de 30 % sur le retirable.

Les trois doivent passer. Si une seule tombe, le gel est refuse et je le
consigne comme la 15e idee tombee, sans chercher de variante de rattrapage.

## Ce que ce test ne dit pas

Trois fenetres, c est trois observations. Meme un succes 3/3 ne prouve pas que
le gel marche : il dit seulement qu il n a pas ete refute la ou il n a pas
servi a choisir le reglage.
