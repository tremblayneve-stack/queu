# Pre-enregistrement : le biais directionnel du canal gardien

Ecrit le 16 decembre 2026, AVANT de lancer les 15 passes.

## Ce que le proprietaire demande

Mot pour mot : « quand le prix est dans la partie basse du canal 200 on priorise
ou meme prend seulement les positions LONG a la touche du bas du canal 80, et
inversement quand le prix est dans la partie haute du canal 200 on priorise ou
prend seulement des positions short a la touche de la ligne superieure du canal
p80. » Et : « ces sur sa aide sa ! »

## Ce que les prix disent deja, AVANT tout backtest

Mesure directe sur les 1 008 397 bougies M1 du courtier (2025-01-01 a 2026-12-16),
canal 80 et canal 200 recalcules a chaque bougie par la meme regression que l EA.

**Le filtre ne refuse que 16,9 % des touches** : les deux canaux sont d accord
83 % du temps.

**Et les touches refusees sont les MEILLEURES**, a une heure, en R (R = demi-largeur
du canal 80) :

| | touches | brut | cout du spread | net |
|---|---|---|---|---|
| autorisees par son biais | 111 866 | **-0,0191 R** | 0,1321 R | -0,1511 R |
| refusees par son biais | 22 831 | **+0,1103 R** | 0,1434 R | -0,0330 R |

Ecart net : **-0,1181 +/- 0,0353 R** a 95 %. L ecart est de 6,7 ecarts-type.

Et il tient aux quatre conditions :

| annee | horizon | autorisees | refusees | ecart |
|---|---|---|---|---|
| 2025 | 30 min | +0,0412 | +0,1266 | -0,0854 |
| 2026 | 30 min | -0,0172 | +0,0711 | -0,0883 |
| 2025 | 60 min | +0,0151 | +0,1363 | -0,1212 |
| 2026 | 60 min | -0,0538 | +0,0828 | -0,1365 |
| 2025 | 120 min | +0,0180 | +0,2101 | -0,1921 |
| 2026 | 120 min | -0,0380 | +0,0769 | -0,1149 |

**Six cellules sur six, meme sens.** Deux annees independantes, trois horizons,
et l ecart grandit avec l horizon au lieu de se dissoudre.

## L explication

Toucher le BAS du canal 80 tout en etant dans la partie HAUTE du canal 200, c est
un creux a l interieur d une tendance haussiere. Le biais du proprietaire refuse
exactement ces cas-la et garde les creux qui sont deja bas dans le grand canal --
c est-a-dire les creux d une tendance baissiere, qui continuent de descendre.

Le retour a la moyenne a 80 bougies est aide par l ALIGNEMENT DE TENDANCE a 200
bougies, pas par davantage de retour a la moyenne.

## La prediction, ecrite d avance

1. **Son biais (modes 1 et 2) fera PIRE que le temoin** sur la tenue et sur le
   sommet, sur les trois fenetres.
2. **Le biais INVERSE (modes 3 et 4) fera mieux que le temoin et mieux que le
   sien**, sur les trois fenetres.
3. Le mode 4 (« inverse seulement ») ne gardera qu environ **17 % des entrees** :
   peu de trades, donc une tenue plus longue mecaniquement. Il faudra lire le
   sommet en meme temps que la tenue -- c est le piege de la section 63.
4. **Aucun des cinq ne finira positif.** Meme les touches refusees rendent
   -0,033 R net une fois le spread paye. Le tri est reel, la rentabilite non.

**Ce qui me refute :** son biais qui bat le temoin, ou l inverse qui le perd. Si
l un des deux arrive, ma mesure sur 1 008 397 bougies ne gouverne pas ce robot et
je le dirai.

## Le protocole

- 5 cellules x 3 fenetres de 4 mois = 15 passes, ticks reels, depot 10 000 $
- fenetres : 2025.04-08, 2026.04-08, 2026.08-12
- grille : la sienne en service (0,05 / +0,1 / x1,0 / 6 crans, SL panier 3000 $)
- gardien 200, frontiere a 50 % (deux moities exactes)
- lu sur la TENUE (`Bars` x 5 min) **et** le SOMMET, jamais l un sans l autre

---

## Les quatre cas, dans les termes du proprietaire

Il a precise : « justement on achete pas dans la partie haute, on vend seulement ! »
Voici donc les quatre combinaisons separees, rendement a une heure en R, chacune
dans le sens que sa regle prendrait. Le cout du spread vaut environ 0,13 R.

| cas | ce que sa regle fait | touches | rendement |
|---|---|---|---|
| touche BAS + partie BASSE | **elle ACHETE** | 56 886 | **-0,0393 R** +/- 0,0207 |
| touche HAUT + partie HAUTE | **elle VEND** | 54 980 | **+0,0018 R** +/- 0,0203 |
| touche BAS + partie HAUTE | elle ne fait rien | 10 916 | +0,0738 R +/- 0,0440 |
| touche HAUT + partie BASSE | elle ne fait rien | 11 915 | **+0,1438 R** +/- 0,0465 |

**Les deux trades que sa regle garde sont les deux qui ne marchent pas**
(-0,039 R et +0,002 R). **Les deux qu elle refuse sont les deux qui marchent.**

Et ce n est pas une affaire d achat : le meilleur des quatre, **+0,1438 R**, est une
VENTE -- la touche de la bande haute alors que le prix est dans la partie BASSE du
gardien. Sa regle l interdit. C est aussi le seul des quatre qui depasse le cout du
spread, et de peu.

Pour lever toute ambiguite, les deux contre-sens ont ete mesures aussi : vendre a la
touche BASSE dans la partie haute rend **-0,0738 R**, acheter a la touche HAUTE dans
la partie basse rend **-0,1438 R**. Prendre le sens contraire a la bande touchee est
donc toujours perdant -- la bande, elle, donne bien le sens.

Le mode inverse (3 et 4) garde exactement les deux cas qui marchent.
