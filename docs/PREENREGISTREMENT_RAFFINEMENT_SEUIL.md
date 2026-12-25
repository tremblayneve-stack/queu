# Le raffinement de la grille du seuil : la condition 4

Ecrit le 16 decembre 2026 AVANT de lancer les 18 passes.

## Pourquoi

La section 79 a montre que le 50 n est le pic d aucune fenetre : pente
descendante sur deux (le pic serait **sous 40**), pente montante sur la
troisieme (**au-dessus de 60**). La condition 4 demande donc de raffiner des
deux cotes. Six cellules, trois fenetres, 18 passes, toutes sur Demo3 --
l historique de Demo4 ne couvre pas 2025 (2 fichiers hcc contre 6).

```
s00_temoin   InpBiaisCanal2=0
s20  s30     InpBiaisCanal2=4, en dessous
s50          l ancre, deja mesuree
s70  s80     InpBiaisCanal2=4, au-dessus
```

## La courbe complete, mesuree sur 1 008 397 bougies

Rendement brut a 1 h, en R (R = demi-largeur du canal 80), mode 4 :

```
seuil   n autorise    part     brut R    +/- 95%   part de shorts
10         70952     52.7%    +0.0396   +/- 0.0181    50.9 %
20         58873     43.7%    +0.0574   +/- 0.0199    51.1 %
30         46709     34.7%    +0.0801   +/- 0.0222    51.5 %
40         34613     25.7%    +0.1032   +/- 0.0259    51.7 %
50         22821     16.9%    +0.1110   +/- 0.0321    52.2 %
60         23805     17.7%    +0.1296   +/- 0.0318    75.2 %
70         26142     19.4%    +0.1166   +/- 0.0306    92.0 %
80         30350     22.5%    +0.0904   +/- 0.0285    99.1 %
90         36152     26.8%    +0.0653   +/- 0.0260   100.0 %
```

Deux faits que cette courbe donne et que le banc ne donnait pas :

**1. En dessous de 50, la courbe monte sans un accroc** : 0,0396 → 0,0574 →
0,0801 → 0,1032 → 0,1110. Descendre sous 40 **degrade** l avantage brut.
C est le contraire de ce que le sommet du banc suggerait.

**2. La contamination directionnelle commence exactement a 60.** De 10 a 50 la
part de shorts ne bouge pas (50,9 a 52,2 %). A partir de 60 elle explose :
75 %, 92 %, 99 %, 100 %. Le BTC a perdu 52 % sur ces donnees, donc **tout ce
qui est au-dessus de 50 touche une rente directionnelle**, pas un avantage de
canal. La moitie propre de la courbe s arrete a 50, et **son maximum est 50**.

## Le confondant que je dois nommer avant de mesurer

Sur les 12 passes de la section 79, le sommet suit le nombre de trades :

```
2025.04  rho = +0.80
2026.04  rho = +0.40
2026.08  rho = +0.40
les 12   rho = +0.71
```

**+0,71, c est fort.** Le sommet n est donc pas un critere propre : une
cellule qui trade plus atteint un pic plus haut avant de mourir, sans etre
meilleure. Et c est precisement ce que fait un seuil bas : sa bande morte
s elargit, donc il bloque moins.

```
seuil   bande morte   part autorisee
50          0 %           16.9 %
40         20 %           25.7 %
30         40 %           34.7 %
20         60 %           43.7 %
```

## MA PREDICTION, chiffree

1. **s30 et s20 ruineront** : DD balance >= 99 % et solde final <= 300 $ sur
   les trois fenetres.
2. **Leur sommet sera pourtant >= celui de s40 sur au moins deux fenetres**,
   parce que le sommet suit le nombre de trades (rho +0,71) et qu ils tradent
   plus. Nombre de trades attendu sur 2026.04, en mettant a l echelle le 4 312
   de s50 : **s30 ~ 8 850, s20 ~ 11 150**.
3. **s80 sera le pire des six sur le sommet, sur les trois fenetres** : 99 %
   short sur trois fenetres qui montent de +14,7 %, +12,2 % et +25,3 %.
   s70 ~ 4 950 trades, s80 ~ 5 740.
4. **s50 restera le meilleur des six sur le drawdown ET sur le solde final,
   sur les trois fenetres**, comme a la section 79.
5. **Les six perdent encore** (facteur de profit < 1 partout).

## La regle de lecture, posee d avance

Si le sommet continue de monter quand le seuil baisse **pendant que le solde
s effondre**, alors le sommet est game par le nombre de trades et **il cesse
d etre un critere utilisable pour cette famille**. Dans ce cas je ne couronne
pas s20 : je dis que le critere est casse, et le classement se fait sur le
couple (drawdown, solde).

Si au contraire s30 et s20 baissent AUSSI sur le sommet, alors le sommet tient,
la courbe du banc rejoint celle des bougies, et **50 est un vrai pic**.
