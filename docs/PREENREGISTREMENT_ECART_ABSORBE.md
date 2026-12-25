# Pre-enregistrement : l ecart absorbe (InpTolEcart), test apparie

Ecrit le 24 decembre 2026, **avant la premiere passe**.

## Pourquoi cette batterie, et pas celle que j avais annoncee

J ai propose au proprietaire de « remonter une batterie sur ce qui reste debout »
et j ai cite deux pistes. **Les deux etaient mauvaises, et je l ecris avant de
toucher au banc.**

### Le biais inverse du gardien : rien a raffiner

La condition 4 (raffiner la grille) n a jamais ete faite. Mesure prise avant de
la lancer : **les 61 passes des cinq batteries du gardien sont toutes negatives**,
et le t de l esperance par trade va de -3,14 a -11,01.

```
batterie  cellule              trades       net     PF   1.96ET       t
pbiais    f20260401_b4_inv       4312     -4753   0.85     1811   -5.14   <- le meilleur
pbiais    f20260801_b4_inv       4014     -6299   0.80     1817   -6.80
pbiais    f20250401_b4_inv       4586     -8191   0.84     2922   -5.49
pbiais    f20260401_b0_temoin    3261     -9874   0.73     2308   -8.39
```

Le meilleur reglage du depot est a **5,14 erreurs types sous l equilibre**.
Pour l atteindre il lui faut +1,10 $ par trade, soit +5,14 ET. **Aucun
raffinement de grille ne deplace un resultat de cinq erreurs types.** La
condition 4 est donc sans objet : je ne la lance pas.

### Le retour a la moyenne du BTC : piste close, et je le savais

Ma propre note de memoire dit, mot pour mot : « Ne jamais presenter ce signal
comme exploitable, et ne pas relancer de variante : les deux leviers restants
ont ete essayes et refutes. » Rendement -6,94 % sur deux ans au meilleur
reglage. **Je n aurais pas du la proposer.**

## La question qui reste, et qui n a jamais ete tranchee

Le proprietaire a demande, le 21 decembre : « souvent le prix frole la ligne
centrale du canal mais a cause du spread sa ne close pas, je veux que tu calcule
la difference et qu on trade comme si il n avais pas de spread. je vais encaisser
moi meme l ecart ».

L entree existe deja : `InpTolEcart` ramene **chaque test** sur le BID, donc
toucher une ligne a peine suffit a entrer, et toucher la mediane suffit a fermer.
Elle ne change rien a l execution : le testeur facture toujours l ecart reel.
Elle repond exactement a sa question -- l ecart fait-il manquer les touches ?

Deux batteries l ont effleuree et **aucune ne l a tranchee** :

- `ptol` : 18 passes a **zero trade** (les barres s arretaient au 10 novembre).
- `ptol2` : 18 passes sur des fenetres d une semaine, 170 a 567 trades, t de
  -5,49 a +1,20, et l absorption est tantot meilleure tantot pire :
  f20261020 tol -1801 contre t0 -1488 (pire), f20261027 tol +214 contre +129
  (mieux), f20261103 tol -388 contre -506 (mieux). **Du bruit.**

C est la seule question ouverte qui soit a la fois **demandee par le proprietaire**
et **tranchable avec la puissance disponible**.

## Le seuil de bruit, calcule AVANT de concevoir

Temoin de `pbiais`, meme geometrie, trois fenetres deja mesurees :

```
fenetre     trades       net   ET/trade   ecart/trade   en ET
20250401      5911     -9864      0,372        -1,669     4,5
20260401      3261     -9874      0,361        -3,028     8,4
20260801      2918     -9864      0,350        -3,380     9,6
```

Mediane : **4 030 trades par fenetre de 4 mois, ET de 0,361 $ par trade**.

MDE sur la difference appariee, borne haute (bras traites comme independants) :
1,96 x 0,361 x racine(2) = **1,00 $ par trade**, soit ~4 000 $ de net par
fenetre. Les deux bras partagent les memes ticks, donc le vrai MDE est plus petit.

Le cout de l ecart, pour comparaison : ecart median **17 $ par BTC**, au lot de
base (0,01 a 0,06 BTC) cela fait **0,17 a 1,02 $ par trade** -- dans la plage
detectable.

**Mais le trou a combler est de 1,67 a 3,38 $ par trade.** Meme recupere en
entier, l ecart ne le comble pas. Ce test ne cherche donc pas un robot rentable :
il repartit la perte entre « cout » et « signal ». C est une mesure d attribution.

## Le plan

Deux cellules, **appariees**, 161 entrees chacune, toutes explicites (aucun
defaut compile en jeu). **Une seule ligne fonctionnelle differe** :

```
base.set   InpTolEcart=false
bid.set    InpTolEcart=true
```

Geometrie : celle **en service sur le BTC du 399** -- canal M1 x80 dev 2.0,
gardien 200, stop de panier 300 $, 6 par sens, ecart mini 0,5 ATR.

Six fenetres de quatre mois, sans recouvrement, couvrant tout ce dont le banc a
les ticks :

```
f20250101  2025.01.01 - 2025.05.01
f20250501  2025.05.01 - 2025.09.01
f20250901  2025.09.01 - 2026.01.01
f20260101  2026.01.01 - 2026.05.01
f20260501  2026.05.01 - 2026.09.01
f20260901  2026.09.01 - 2026.11.01   (deux mois : les barres s arretent la)
```

**12 passes.** Pas de criblage, pas de fenetre aveugle : il n y a qu un seul
facteur binaire et rien a selectionner, donc rien a surajuster.

## Le critere, fixe maintenant

**Primaire** : le signe de la difference appariee `net(bid) - net(base)`, sur les
six fenetres. Il faut **6 sur 6 dans le meme sens** (p = 0,031). A 5 sur 6,
p = 0,219 : non concluant.

**Secondaire** : l ampleur, lue seulement si le signe est concluant -- la
difference mediane par trade, avec son intervalle.

**Garde de possibilite, avant toute lecture** : total des trades > 0, et aucune
passe a zero trade perdant.

## Les trois predictions

1. **Le bras `bid` prendra PLUS de trades que `base` sur les six fenetres.**
   C est mecanique -- toucher une ligne « a peine » suffit alors. Si ce n est pas
   le cas, l interrupteur ne fait pas ce que son commentaire annonce, et la
   batterie ne mesure pas ce que je crois.

2. **Le signe de la difference de net ne sera PAS le meme sur les six fenetres.**
   C est ma prediction principale, et elle dit que le test sera non concluant.

3. **Aucune passe, des deux bras, n atteindra l equilibre.** Le trou est de
   1,67 a 3,38 $ par trade ; l ecart au lot de base en vaut au plus 1,02.

Si la prediction 2 est fausse et que le signe est consistant, cela ne rend pas
le robot rentable : cela dit de quel cote l ecart joue, et de combien.
