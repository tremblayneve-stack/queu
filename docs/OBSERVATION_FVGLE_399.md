# Observation en direct du FVGLE sur le 399

Depart : **2026-12-09 16:34:17** (heure NY), empreinte des parametres
**`103924C1`**. Decision du proprietaire du compte : laisser tourner deux jours
tel quel, puis ajuster.

## Ce qui tourne

Compte demo 700140399, NAS100.s M5, `C:\MT5_Demo2`. Tous les filtres d entree
ont ete retires a la demande expresse du proprietaire, apres lui avoir presente
les mesures de la section 46.

| reglage | avant | en service |
|---|---|---|
| `InpMinConfluences` | 3 | **1** |
| `InpMinScore` | 55 | **0** |
| `InpFlatBeforeClose` | true | **false** |
| `InpNewsFilter` | true | **false** |
| `InpMaxDDPct` | 8,0 | **100,0** |
| `InpDailyLossPct` | 2,0 | **100,0** |
| `InpMaxPerDirection` | 1 | **3** |
| `InpStopMaxATR` | 4,0 | **10,0** |
| `InpMaxSpreadStopPct` | 10,0 | **100,0** |
| `InpFvgMaxFillPct` | 75,0 | **100,0** |
| `InpFvgMaxATR` | 3,0 | **10,0** |
| `InpFvgMaxDistATR` | 4,0 | **10,0** |
| `InpToutesHeures` | false | **true** |
| `InpFvgMinATR` | 0,25 | **0,05** |
| `InpArmeMinutes` | -- | **30** (neuf) |
| `InpEntreeReSortie` | -- | **true** (neuf) |
| `InpEntreeLiquidite` | -- | **true** (neuf) |

Sauvegarde du graphique d avant : `chart02.chr.avant_tout_ouvert_20261209_*`.

## Premier trade, et ce qu il apprend deja

```
16:34  VENTE 4.54 lot @ 26874.00  stop 27009.04 (1.51 ATR)
       4/5 [C2C3C4C5]  score 83  FVG frais ne d un sweep oppose
```

**C1 etait FAUX** : le biais H1 etait haussier et le moteur a vendu. C est le
fonctionnement d origine, pas une consequence du desserrage -- a 4 confluences
sur 5, ce trade passait aussi l ancien seuil de 3, et meme un seuil de 4. La
tendance H1 n est qu une confluence parmi cinq, jamais un filtre dur. Un
`InpC1Obligatoire` a ete propose au proprietaire et mis en attente.

## Ce que deux jours peuvent et ne peuvent pas dire

Le banc annonce, pour des reglages voisins, de l ordre de 2 a 3 trades par
jour : deux jours donneront donc **5 a 6 observations**. Avec une esperance
mesuree autour de -1,3 a -1,9 $ par trade et un ecart-type bien plus grand, un
echantillon de cette taille ne peut pas distinguer un robot perdant d un robot
neutre. Deux jours verts ne prouveront rien, deux jours rouges non plus.

Ce que l observation PEUT donner, et c est sa vraie valeur : la **parite** avec
le banc. Si le direct prend 5 trades la ou le banc en annonce 5, les backtests
decrivent bien ce qui tourne. S il en prend 0 ou 30, ils ne le decrivent pas,
et toute la section 46 serait a relire. C est la question ouverte de la
section 44 depuis des mois.

## A faire a la relecture, le 2026-12-11

1. Compter les trades reels et les comparer au compte attendu du banc.
2. Rejouer au banc **exactement** ces deux journees avec l empreinte
   `103924C1`, et comparer trade par trade.
3. Ne tirer aucune conclusion sur la rentabilite.

---

## Interruption du 2026-12-10 : l observation repart a zero

Vers 11h26, sept terminaux MT5 se sont ouverts ensemble (restauration de
session Windows, aucune tache planifiee ni entree de demarrage trouvee). Celui
du 399 affichait un titre corrompu : un compte inexistant a 18 chiffres et
« Netting » alors que le compte est en Hedge.

### Ce qui a ete casse, et par quoi

| degat | cause | preuve |
|---|---|---|
| identifiant perdu | `accounts.dat` reecrit pendant la fermeture groupee que j ai lancee | authentification OK a 11:24:37, fichier reecrit a 11:29:17, plus aucune tentative ensuite ; taille passee a 4635 o, la signature d un fichier vide (les installs qui marchent font 6544 o) |
| liste de serveurs amputee | la corruption de 11h26 | le terminal connaissait `PUPrime-Demo` mais ne composait JAMAIS : aucune erreur reseau, aucune tentative. Remplacee par celle de Demo3, meme courtier -> connexion immediate |
| les deux graphiques vides | MT5 ecrit les `.chr` depuis la MEMOIRE a la fermeture ; les EA avaient ete retires par un delai de synchronisation | apres la fermeture de 11:47 : `EA=` vide, `0 parametres`. Restaures depuis une copie faite 30 secondes plus tot |
| 6 reglages BTC remplaces par les defauts d usine | le CSG recharge avec ses defauts compilees pendant les cycles de retrait, puis graves par une fermeture | 5 des 6 valeurs sont exactement celles de la source : `InpCanalPeriode=120`, `InpLotMult=1.0`, `InpMaxParSens=20`, `InpNetGlobal=false`, `InpSortieSimple=false`. **Reperage par le proprietaire du compte, pas par moi.** Restaures depuis la sauvegarde de 11:47 |

### La regle que j en tire

**Copier les `.chr` AVANT chaque fermeture de MT5, sans attendre un probleme.**
La fermeture de 11:47 a vide les deux fichiers ; seule une copie faite par
hasard trente secondes plus tot a sauve 164 parametres. Copies desormais en
double : dans le dossier MT5 et dans `sauvegardes_charts/`.

Et : ne pas conclure depuis un fichier chiffre. Mes tests sur `accounts.dat` et
`servers.dat` ont rendu « compte absent » et « PUPrime absent » pour les
installs qui fonctionnaient parfaitement. Trois conclusions tirees puis
retirees dans la meme heure, dont une sur un `strings` qui n existe pas sur
cette machine et dont l echec silencieux a ete lu comme un zero.

### Etat au 2026-12-10 12h10, nouveau depart de l observation

BTC : les reglages du 9 decembre, `InpSLmiChemin=true`, `InpSortieSimple=true`,
`InpPartMediane=80`, `InpLotMult=3.0`, `InpMaxParSens=6`, canal 150.

NAS : empreinte **`D3D06C77`**. Resserrage demande par le proprietaire pour
alleger le graphique (97 objets sauvegardes par MT5 a la fermeture de 12h06) :

| reglage | avant | apres | nature |
|---|---|---|---|
| `InpFvgMinATR` | 0,05 | 0,15 | mi-chemin vers l original 0,25 |
| `InpFvgMaxATR` | 10,0 | 3,0 | retour a l origine |
| `InpFvgMaxDistATR` | 10,0 | 4,0 | retour a l origine |
| `InpFvgMaxFillPct` | 100,0 | 75,0 | retour a l origine |
| `InpEqTolATR` | 0,10 | 0,07 | moins de sommets « egaux » |
| `InpEqLookbackMTF` | 64 | 32 | moitie de la profondeur |

**Effet mesure, et il est faible** : 8 zones de liquidite nees contre 9 avant,
0 evenement FVG contre 2. Deux evenements ne permettent aucune conclusion ; ce
resserrage n est pas mesure, il est esthetique.

### Les 5 trades NAS clos du 9 au 10 decembre

```
SL     VENTE   -613,08  (-1,00 R)
TRAIL  VENTE  +1488,18  (+2,43 R)   TP1 + TP2 + suivi
TRAIL  VENTE   +906,91  (+1,45 R)   TP1 + TP2 + suivi
SL     VENTE   -628,06  (-1,00 R)
DUREE  ACHAT   -334,24  (-0,53 R)   sortie forcee a 6 h
              ---------
               +819,71  (+1,35 R)
```

La sortie en trois etages a fonctionne comme prevu sur les deux gagnants.
**Cela ne valide rien** : la section 46 a mesure 20 cellules perdantes sur deux
fenetres aveugles, et 5 trades ne renversent pas cela. L engagement du
2026-12-09 tient : une courbe qui monte sur quelques jours ne sera pas
presentee comme une preuve que les leviers desserres etaient bons.

---

## La journee du 2026-12-10, close a 23h

### NAS100.s -- FvgLiquidityEngine

```
9 trades clos            -1624,21 $   (-2,65 R)
  dont 5 stops pleins d affilee entre 12h39 et 20h41
10e trade : TP1 (1,08 R) + TP2 (2,00 R)   +639,49 $
                         ----------
realise                   -984,72 $
ouvert : 3,20 lot acheteur, stop au break-even -> ne peut plus perdre
```

Le 10e trade est le PREMIER de la journee a parcourir toute sa mecanique de
sortie. Les neuf autres sont sortis par stop (6), par suivi (2) ou par duree
maximale (1) -- aucun n avait touche une cible.

Ce 10e trade est aussi celui que l utilisateur avait demande d empecher : il
est entre a 21h54, apres sa decision d arreter le NAS, parce que l arret
exige une fermeture de MT5 qui n a pas eu lieu. Note ici pour que le dossier
soit complet, non comme un argument : il ne pese pas contre les 95 cellules
de la section 53.

### BTCUSD -- CANAL_SCALP_GRID_V2

```
les dix premiers paniers  +2252,48 $
le stop de panier (19h47) -3067,33 $
les six suivants          +4736,43 $
                          ----------
realise                   +3921,58 $
ouvert : 0,30 BTC vendeur, SL a mi-chemin suiveur chez le courtier
```

Seize paniers, quinze gagnants. Le seul perdant pese plus que les dix qui le
precedent, et le panier suivant (20h55, +3617,88 $) l efface a lui seul.
C est la variance d une martingale, pas une esperance : la section 52.3 le
dit, et rien aujourd hui ne la modifie.

### Les mecaniques posees aujourd hui, et ce qu on en sait

| mecanique | section | etat |
|---|---|---|
| verrou de sens unique (FVGLE) | -- | pose, jamais declenche en direct |
| memoire d ecartement remise a zero | 48 | prouvee en direct (3 conditions) |
| SL a mi-chemin, les deux sens | 48.2 / 48.3 | verifie 4 fois par son niveau |
| SL suiveur du canal | -- | a sorti un runner par le HAUT a 22h13, +27,39 $ |
| dessin du canal facon TradingView | -- | pose |
| un panier est NU si MT5 ferme | 55 | prouve dans le code |

Aucune de ces mecaniques n a de rentabilite mesuree. Elles font ce qui leur
est demande ; c est tout ce qui est etabli.

### Ce qui attend

L arret du NAS (`InpTradeEnabled=false`) est pret et consigne en section 54.
Il exige une fermeture de MT5. Les graphiques sont sauvegardes en double
sous `BON_20261210_203651`.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>
