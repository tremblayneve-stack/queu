# Le seuil du biais inverse : la condition 2

Ecrit le 16 decembre 2026 AVANT de lancer les 12 passes.

## Ce qu on teste

`InpBiaisCanal2 = 4` (INVERSE SEULEMENT) a passe la condition 1 sur trois
fenetres : tenue 3/3 et sommet 3/3, et il ne ruine nulle part. Mais son seuil
est fige a 50 % de la hauteur du gardien. **La condition 2 demande ses
voisines.** Quatre cellules, trois fenetres, 12 passes :

```
s00_temoin   InpBiaisCanal2=0
s40          InpBiaisCanal2=4  InpBiaisSeuilPct=40
s50          InpBiaisCanal2=4  InpBiaisSeuilPct=50   <- le candidat
s60          InpBiaisCanal2=4  InpBiaisSeuilPct=60
```

Fenetres 2025.04-08, 2026.04-08, 2026.08-12. Depot 10 000 $. Ticks reels
(`-Model 4`). Sa grille en service : 0.05 / 0.15 / 0.25 / 0.35 / 0.45 / 0.55,
`InpLotMult=1.0`, SL panier 3000 $.

## Les trois seuils ne font PAS « le meme filtre, plus ou moins large »

Lu dans `BiaisBloque` :

```cpp
if(pos <= s)            favori = 1;
else if(pos >= 1.0 - s) favori = -1;
```

Le `else if` change tout :

| seuil | ce que ca fait vraiment |
|---|---|
| 40 | frontiere a 0.50, **plus une bande morte de 20 %** ou rien n est bloque |
| 50 | frontiere a 0.50, aucune bande morte : le filtre a toujours un avis |
| 60 | la frontiere **se deplace** a 0.60. Pas de chevauchement : la premiere branche gagne |

Donc 60 n est pas « 50 en plus severe », c est un filtre **asymetrique**.

## Ce que les 1 008 397 bougies disent du brut

Les quatre tranches du gardien, rendement brut a 1 h, en R (R = demi-largeur
du canal 80) :

```
tranche     cote touche        n      brut R     +/- 95%
<= 0.40     bas  (long)     51095   -0.0508   +/- 0.0220
<= 0.40     haut (short)     6372   +0.1937   +/- 0.0635
0.40-0.50   bas  (long)      5793   +0.0631   +/- 0.0607
0.40-0.50   haut (short)     5541   +0.0898   +/- 0.0684
0.50-0.60   bas  (long)      5015   +0.0242   +/- 0.0652
0.50-0.60   haut (short)     5999   +0.1122   +/- 0.0631
>= 0.60     bas  (long)      5893   +0.1154   +/- 0.0595
>= 0.60     haut (short)    48980   -0.0121   +/- 0.0215
```

Ce que chaque seuil autorise, en mode 4 :

```
seuil   n autorise    brut R     +/- 95%   part des touches
40          34613    +0.1032   +/- 0.0259     25.7 %
50          22821    +0.1110   +/- 0.0321     16.9 %
60          23805    +0.1296   +/- 0.0318     17.7 %
```

**Les trois intervalles se recouvrent.** Le brut ne les separe pas.

## LE PIEGE, et c est lui qui fonde ma prediction

```
seuil    longs   shorts   part de shorts
40       16701    17912     51.7 %   equilibre
50       10908    11913     52.2 %   equilibre
60        5893    17912     75.2 %   DESEQUILIBRE
```

Le BTC a perdu **52 %** sur les deux ans de donnees. Un filtre a 75 % short y
touche une rente qui n a rien a voir avec le canal. L avantage brut superieur
du seuil 60 est donc **suspect** : il peut n etre que ce penchant.

Et les trois fenetres du banc **montent toutes** : +14,7 %, +12,2 %, +25,3 %.
Sur le banc, le penchant short devient un **vent de face**.

## MA PREDICTION, chiffree

1. **s60 fera PIRE que s50 sur le sommet, sur les trois fenetres.** Son
   avantage brut vient du penchant short, et les trois fenetres montent.
2. **s40 fera PIRE que s50.** La bande morte laisse passer 52 % de touches en
   plus pour un brut par trade plus faible (+0.1032 contre +0.1110 R), et
   chaque touche de plus paie un spread de ~0,10 R.
3. **Donc s50 sera le pic : la condition 2 PASSE.**
4. **Les quatre perdent encore de l argent** (PF < 1 partout). Le brut net du
   meilleur est +0,031 R par trade au mieux, ce qui ne porte pas une grille a
   six crans.

Si s60 bat s50, ma lecture du penchant est fausse OU le penchant paie meme a
contre-courant, et il faudra 65, 70, 80 avant de parler de pic.

Si s40 bat s50, c est la bande morte qui aide, donc moins de filtre vaut mieux
que plus -- et il faudra 30, 20, 10.

## Ce qui ne sera toujours pas fait apres ces 12 passes

La **condition 4** : le raffinement de la grille. Dans ce depot, le pic s est
deplace a CHAQUE raffinement. Tant qu elle n est pas faite, INVERSE SEULEMENT
reste un candidat.
