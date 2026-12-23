# Pre-enregistrement : l unite de temps et la periode du canal

Ecrit le 22 decembre 2026, AVANT la premiere passe.

## Pourquoi ce test existe : deux defauts dans le precedent

En relisant `pconf2` (13 reglages x 3 fenetres), trois reglages tenaient leurs
trois fenetres ET finissaient positifs :

| reglage | 2025.05-09 | 2026.01-05 | 2026.09-12 |
|---------|-----------|------------|------------|
| c10_200 | +6 391 (PF 1,15, 670 trades) | +2 108 (1,07) | +5 552 (1,23) |
| c10_120 | +4 571 (1,11, 801 trades)    | +7 531 (1,33) | +1 816 (1,12) |
| c60_50  | +1 124 (1,16)               | +4 149 (1,53) | **+8** (1,00) |

Ca ressemblait au premier vrai resultat de toute la recherche. Ca n en est
pas un, pour deux raisons.

**1. Les fenetres n etaient pas aveugles.** Le criblage TF/periode
(`csg_tfper`) a tourne sur `f20260101`, `f20260601`, `f20260901`. La
« confirmation » `pconf2` a tourne sur `f20250501`, `f20260101`, `f20260901`.
**Deux fenetres sur trois sont communes.** Le reglage a ete choisi sur
f20260101 et f20260901, puis « confirme » sur f20260101 et f20260901. C est
circulaire. Il ne reste qu **une** observation honnete : f20250501.

**2. Chaque cellule changeait DEUX choses a la fois.** Le SL panier suivait la
largeur du canal :

| cellule | TF | periode | SL panier |
|---------|----|---------|-----------|
| c1_50   | 1  | 50      | 238 $     |
| c2_50   | 2  | 50      | 335 $     |
| c5_120  | 5  | 120     | 860 $     |
| c10_120 | 10 | 120     | 1 300 $   |
| c10_200 | 10 | 200     | **1 737 $** |
| c30_300 | 30 | 300     | 3 857 $   |

Or il est **deja etabli** (section 118) que le SL panier decide a lui seul de
la tenue et du sommet : 300 $ ruine 3 fenetres sur 3, 1 000 $ les tient
toutes. Les gagnantes sont donc celles dont le SL est large, et les perdantes
celles dont le SL est dans la zone deja refutee. **Le canal n est pas
attribuable.** C est une confusion de facteurs, pas un resultat.

**3. Et il n y avait aucun temoin.** Ce qui roule chez lui est M1 periode 80.
Ce reglage ne figure dans aucune des 13 cellules. Impossible de dire que
quoi que ce soit battait ce qu il a deja.

## Le test propre

Trois cellules, **le meme SL panier de 1 000 $ pour les trois** (son choix du
21 decembre, et le seul niveau qui ne ruine nulle part) :

- `w1_80`   : M1 periode 80 -- **le temoin, exactement ce qui roule chez lui**
- `w10_200` : M10 periode 200
- `w10_120` : M10 periode 120

Deux fenetres que la question TF/periode n a **jamais** vues, ni au criblage
ni en confirmation : **2025.01-05** et **2025.09-2026.01**.

## Ma prediction

Je n en fais pas. Deux fois de suite (SL panier a 3 000 $, gel du canal) j ai
annonce qu un succes 3/3 au criblage passerait, et deux fois il est tombe. Un
resultat de criblage ne predit rien.

## Les conditions, fixees maintenant

1. `w10_200` ou `w10_120` tient les deux fenetres (100 % des bougies).
2. Son gain retirable depasse celui du temoin `w1_80` sur les **deux**.
3. Son net final est positif sur les **deux**.

Les trois doivent passer. Deux fenetres, c est deux observations : meme un
succes complet ne fera que justifier un test plus large, pas un deploiement.

## Ce que ce test ne peut pas dire

Il ne separe pas l unite de temps de la periode : `w10_200` et `w10_120`
changent les deux par rapport au temoin. Si l un des deux passe, il faudra
une grille qui bouge un seul facteur a la fois.
