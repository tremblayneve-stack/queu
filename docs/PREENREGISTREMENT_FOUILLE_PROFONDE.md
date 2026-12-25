# Pre-enregistrement : la fouille profonde du FVGLE

Ecrit le 2026-12-10 a 12h55, **AVANT la premiere passe**, a la demande du
proprietaire du compte : « backtest non stop en modifiant plusieurs choses
differentes a chaque fois pour vraiment creuser en profondeur ».

## Le probleme que cette demande pose, et comment il est neutralise

Faire varier plusieurs choses a la fois multiplie les chances qu une cellule
gagne par hasard. C est le mecanisme qui a produit les quatorze idees tombees,
et la section 46 en est le cas le plus net : 16 cellules positives sur la
fenetre qui servait a CHOISIR, 0 sur 20 sur les deux fenetres aveugles.

Trois regles ecrites d avance pour que la fouille veuille dire quelque chose.

**1. On juge sur les fenetres AVEUGLES, pas sur juin-decembre.** La fenetre
2026.06.01 -> 2026.12.01 est brulee : elle a servi a choisir et elle rend tout
beau. Elle n est plus utilisee pour decider de quoi que ce soit.

**2. Une cellule ne compte que si elle est positive sur les DEUX fenetres
aveugles**, 2026.01.01 -> 2026.06.01 et 2025.06.01 -> 2026.01.01, separement.
Positive sur une seule = rejetee.

**3. L ecart doit depasser le plancher de bruit du banc, 0,05 R.** En dessous,
c est du bruit, quel que soit le signe.

## Ce qui est attendu, dit d avance

**L hypothese nulle est que rien ne marchera.** Vingt configurations ont deja
echoue sur ces deux fenetres, dont celle d origine de l EA. La fouille sert a
savoir si une region du reglage echappe a cela, pas a trouver un gagnant
coute que coute. Si les passes rendent 0 cellule retenue, c est un resultat,
et il sera ecrit comme tel.

**Combien de cellules positives attendre par hasard.** A chaque passe de N
cellules sur une fenetre, environ N/2 seront positives par pur hasard si le
robot est neutre. L exigence des deux fenetres ramene cela a N/4. Une passe de
12 cellules peut donc rendre 3 fausses gagnantes sans qu il se passe rien.
**Aucune cellule ne sera presentee comme une trouvaille sans passer la regle 2
puis une troisieme verification sur des donnees qu elle n a jamais vues.**

## Passe 1 : C1 en filtre dur, la question du proprietaire

`InpC1Obligatoire` vient d etre code (0 erreur, 174 270 o). Il transforme C1
-- tendance HTF alignee -- en porte au lieu d un point parmi cinq.

| axe | valeurs |
|---|---|
| `InpC1Obligatoire` | false, true |
| `InpMinConfluences` | 2, 3, 4 |
| `InpEntreeLiquidite` | false, true |

12 cellules, fenetre aveugle 2026.01.01 -> 2026.06.01.

**Ce que le direct dit deja, et pourquoi ca ne suffit pas.** Les 5 trades clos
du 9 au 10 decembre : les 2 gagnants (+2,43 R, +1,45 R) etaient des VENTES
sans C1, les 2 perdants aussi (-1,00 R chacun), et le seul trade AVEC C1 a
perdu (-0,53 R). Le filtre aurait coute 1153,95 $ sur ces cinq trades. Cinq
trades ne prouvent rien : c est la raison de mesurer, pas une conclusion.

## Les passes suivantes, listees d avance

Pour qu on ne puisse pas choisir apres coup celle qui arrange :

- **Passe 2** : la meme grille sur la seconde fenetre aveugle, 2025.06.01 ->
  2026.01.01. Lancee quelle que soit la passe 1.
- **Passe 3** : les sorties. `InpTP1_R` 0,5/1,0/1,5 x `InpTP2_R` 2,0/3,0 x
  `InpTrailAfterTP1` false/true, 12 cellules, fenetre aveugle 1.
- **Passe 4** : l armement et la re-sortie. `InpArmeMinutes` 0/30/60 x
  `InpEntreeReSortie` false/true x `InpEntreeFVG` false/true, 12 cellules.
- **Passe 5** : les plafonds journaliers. `InpMaxTradesDay` 4/8/16 x
  `InpMaxConsecLoss` 3/4/6, 9 cellules. Jamais mesures a ce jour.

Toute passe ajoutee apres avoir vu un resultat sera marquee comme telle, en
exploration et non en test.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>
