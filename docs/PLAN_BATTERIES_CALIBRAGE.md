# Le plan des batteries : ce qu il est utile de mesurer, et dans quel ordre

Ecrit le 16 decembre 2026. Onze idees ont ete refutees dans ce depot. Ce plan
n ajoute pas une douzieme variante au hasard : il part de la **seule loi
quantitative etablie** et la met en danger.

## Ce qui est etabli, et qui sert de socle

1. **Le BTC revient a sa moyenne en petite unite de temps.** Avantage brut
   mesure ailleurs dans ce registre : **+0,043 R par trade**.
2. **Le cout du spread tombe plus vite que racine(TF)** (section 14.3) :

| | M5 | M15 | M30 | H1 | H4 |
|---|---|---|---|---|---|
| cout BTC, en R par trade | 0,2090 | 0,1028 | 0,0672 | 0,0432 | 0,0187 |

3. **CanalContact mesure sur les vrais ticks** (section 68) donne, par trade :

| TF | fenetre | net $/tr | net R/tr | cout R | **brut reconstitue** |
|---|---|---|---|---|---|
| M15 | 2025.04 | -2,55 | -0,102 | 0,103 | **+0,001** |
| M15 | 2026.04 | -1,88 | -0,075 | 0,103 | **+0,028** |
| H1 | 2025.04 | -0,42 | -0,017 | 0,043 | **+0,026** |
| H1 | 2026.04 | +0,43 | +0,017 | 0,043 | **+0,060** |

**Le brut reconstitue vaut +0,029 R en moyenne, et il est positif sur les quatre
cellules.** C est la meme grandeur que le +0,043 R mesure par un chemin
completement different. Deux mesures independantes qui se rejoignent, ce n est
pas rien dans un depot ou tout meurt.

L avantage existe donc. Il est juste plus petit que le peage, sauf en H1 ou les
deux s annulent.

## Batterie A -- L ECHELLE DU TEMPS (celle qui compte)

**La question :** si l avantage brut est a peu pres constant et que le peage
tombe avec l unite de temps, il doit exister une unite ou le net devient positif.
Laquelle ?

Cellules : `InpCanalTF` = 15, 30, 60, 240, version de base seulement (mode RSI 0,
pas de stop suiveur, `InpSlAtr` 1,0, `InpCanalPeriode` 120, `InpCanalDev` 2,0).
Trois fenetres : 2025.04-08, 2026.04-08, 2026.08-12. Les cellules M15 et H1
existent deja : seules M30 et H4 sont a lancer.

**Prediction chiffree, ecrite avant :**

| TF | cout | net attendu, par trade |
|---|---|---|
| M30 | 0,0672 R | **-1,66 $ a -0,17 $** -- encore negatif |
| H4 | 0,0187 R | **-0,45 $ a +1,04 $** -- la seule qui puisse etre positive |

Et l ordre attendu est **monotone** : M15 < M30 < H1 < H4 sur le gain par trade,
sur chacune des trois fenetres.

**Ce qui la refute :** un ordre non monotone, ou un H4 franchement negatif. Si le
H4 sort a -2 $ par trade, la loi du spread ne gouverne pas ce robot et tout ce
raisonnement tombe.

## Batterie B -- LA LARGEUR DU CANAL (conditionnelle a A)

Meme mecanique que A, par un autre chemin : un canal plus large donne des trades
plus rares et plus grands, donc un peage plus petit **en proportion**.

`InpCanalDev` = 1,5 / 2,0 / 2,5 / 3,0 a l unite de temps gagnante de A, trois
fenetres. Lancee seulement si A tient. Prediction a ecrire a ce moment-la, pas
maintenant : je ne connais pas encore l unite gagnante.

## Batterie C -- L ASYMETRIE ACHAT / VENTE

La section 65 montre que les deux contacts sont testes sur le **bid** : une vente
se fait sur la ligne, un achat un spread au-dessus. L asymetrie vaut un spread
entier et ne touche qu un sens.

Cellules : `InpAchats`/`InpVentes` en trois etats (les deux, achats seuls, ventes
seuls), a l unite gagnante, trois fenetres.

**Prediction :** les ventes font mieux que les achats, de l ordre d un spread par
trade. Si les achats font mieux, le defaut du code n est pas ce qui gouverne, et
il faudra chercher ailleurs.

## Batterie D -- LA GEOMETRIE DU STOP

`InpSlAtr` = 0,5 / 1,0 / 1,5 / 2,0. Un stop plus large change le R, donc le cout
en R du meme spread. Un stop de 2 ATR divise par deux le cout relatif du peage --
mais double la perte quand il touche.

**Prediction :** le gain par trade en R s ameliore quand le stop s elargit, et le
net total ne suit pas, parce que les pertes grossissent autant. Donc : PF en
hausse, net stable ou en baisse.

## La regle, pour les quatre

Les **quatre conditions** habituelles, plus une specifique a A : l ordre doit
etre **monotone**, pas seulement different du temoin. Un classement qui saute
est un classement tire au sort, et c est exactement ce qui a tue les sections 35,
51, 53 et 67.

## Et une regle de banc, payee aujourd hui

**Un seul lanceur par banc, jamais deux en attente.** `metatester64` disparait
entre deux passes, donc une boucle qui attend sa disparition peut croire le banc
libre au milieu d une batterie. Le 16 decembre, trois lanceurs se sont marches
dessus : 10 rapports perdus sur 24.
