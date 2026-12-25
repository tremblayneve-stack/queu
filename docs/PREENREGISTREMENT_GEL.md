# Pre-enregistrement : le gel du canal au changement de cote

Ecrit le 19 decembre 2026 AVANT de lancer, pour ne pas pouvoir rhabiller
apres coup ce que la mesure aura rendu.

## Ce que la batterie teste

Son observation : quand le canal se retourne, les niveaux de sortie se
deplacent avec lui et ferment le panier en perte sans que le prix ait bouge
contre lui. Le gel memorise le canal pour que les sorties restent sur les
niveaux d origine.

```
z0    gel inactif, canal vivant                        <- temoin
ze    photo des la premiere position
zr    photo au CHANGEMENT DE COTE, seuil 0,5 deg       <- sa demande
zr2   photo au changement de cote, seuil 2,0 deg
```

Trois fenetres de criblage, depot 10 000 $, ticks reels, garde de sens unique
neutralise partout : une variable a la fois.

## Mes predictions, chiffrees

1. **`zr` fera MOINS de trades que `z0`** (80 %). Un canal fige cesse de venir
   chercher le prix, donc les sorties a la bordure opposee se declenchent
   moins souvent, donc les cycles durent plus longtemps et s enchainent moins.

2. **`zr` tiendra PLUS longtemps que `z0`** (75 %). Consequence mecanique de
   la premiere, et c est precisement pourquoi la tenue ne prouvera rien : le
   piege de la tenue sans sommet s est presente six fois cette semaine.

3. **Le gain retirable de `zr` ne battra PAS `z0` sur les trois fenetres**
   (60 %). Le gel empeche aussi les sorties de suivre le prix quand il va dans
   le bon sens : la mediane figee est atteinte plus tot, donc on sort plus tot
   d un mouvement favorable. Je m attends a ce que les deux effets se
   compensent largement.

4. **`zr` et `zr2` rendront des chiffres proches** (70 %), parce que la mesure
   du 19 decembre montre qu un seuil de 5 degres ne retire que 11 % des
   changements de cote. Si les deux divergent beaucoup, c est que le seuil
   agit sur autre chose que ce que je crois, et il faudra comprendre quoi
   avant de retenir le moindre chiffre.

5. **`ze` tiendra plus longtemps que `zr`** (65 %), puisqu il fige plus tot et
   donc plus souvent.

## Ce qui compterait comme un succes

Les quatre conditions, comme pour toute idee : battre le temoin sur CHAQUE
fenetre sur le gain retirable, battre ses voisines, garder le meme classement
partout, et ne pas voir le pic se deplacer au raffinement.

Si seule la tenue s ameliore, ce n est pas un succes : c est le piege deja
rencontre, et je le dirai ainsi.

## Ce que la batterie ne peut pas dire

Elle ne mesure pas ce qu il a vu en direct -- un panier precis ferme en perte
par une bordure qui a bouge. Elle mesure la moyenne sur trois fenetres de
quatre mois. Un gel peut tres bien sauver le cas qu il a vu et couter
davantage ailleurs.

---

## Sa precision du 19 decembre, et la cellule ajoutee

« je veux juste qu on gelent quand des positions sont ouverte **pendant que le
prix est hors du canal haussier** et que le canal change pour devenir
baissier. normalement il aurais closer directement car le prix est deja sous
la mis du canal ou meme deja au bas, seulement dans ce cas la on reprend le
canal haussier qui as servi a ouvrir les positions. »

Ma condition etait trop large : je figeais a tout changement de cote, y
compris quand le prix est tranquillement au milieu du canal -- la ou il n y a
aucune sortie injustifiee a empecher, et ou figer ne fait que priver la
mediane de suivre le prix quand il va dans le bon sens. C est exactement le
cout que ma prediction 3 annoncait.

```
hors = (nV > 0 && bid > gf_haut)    // ventes ouvertes, prix au-dessus du haut
    || (nA > 0 && ask < gf_bas);    // achats ouverts, prix sous le bas
```

Nouvelle entree `InpFigeSiHors`, et la batterie passe a cinq cellules :

```
z0    canal vivant                                    <- temoin
ze    photo des la premiere position
zr    photo a tout changement de cote
zr2   idem, seuil de pente a 2,0 degres
zh    photo au changement de cote SEULEMENT si le prix est hors   <- sa version
```

**Prediction ajoutee : `zh` fera plus de trades que `zr` et moins que `z0`**
(75 %). Il gele moins souvent que `zr`, donc il laisse plus de sorties se
produire ; mais il en empeche quand meme, donc moins que le temoin. Si `zh`
rend exactement les chiffres de `zr`, c est que la condition « hors » est
presque toujours vraie au moment d un retournement, et la mesure ne separe
alors rien du tout.

## Deux defauts attrapes avant le lancement

1. **`zl` etait un doublon exact de `zr`** -- memes 135 cles, meme empreinte
   md5. Il aurait rendu les memes chiffres et j aurais pu y lire une
   confirmation. Retire.
2. **`InpFigePenteMin` etait VIDE** dans quatre cellules sur cinq. MT5 lit une
   cle vide comme zero ou l ignore, sans rien dire au journal. Les quatre
   auraient teste un seuil que je n avais pas choisi. Fixe a 0,5
   explicitement. (`InpLotsFixes` reste vide : la, c est voulu, c est ce qui
   demande la formule plutot que l echelle.)
