# Pre-enregistrement : le SL qui se resserre, resserrement x0,75

Ecrit le 16 decembre 2026, **avant** d avoir lance la moindre passe. Le
proprietaire a choisi x0,75 entre les deux resserrements proposes.

## Les quatre cellules

Toutes sur son echelle fixe (0,05 / 0,15 / 0,25 / 0,35 / 0,45 / 0,55 = 1,80 BTC),
depot 10 000 $, sa sortie 80/20, ticks reels.

| cellule | SL panier | proportionnel | resserrement | la course au 1er cran |
|---|---|---|---|---|
| r0_temoin | 3 000 $ | non | aucun | seuil fixe, 4,9 largeurs a plein panier |
| r1_fixe300 | 300 $ | non | aucun | seuil fixe, 0,49 largeur a plein panier |
| r2_prop | 1 231 $ | oui | aucun | **2,00 largeurs, CONSTANTE** |
| r3_resserre | 1 231 $ | oui | **x0,75** | **2,00 largeurs, qui RETRECIT** |

r2 et r3 ne different que par le resserrement : c est la seule comparaison qui
isole l idee du proprietaire. r0 et r1 sont les deux references de la section 71.

## Ce que je predis, et pourquoi

**1. r0 ne se declenchera presque jamais.** Deja etabli : a 2400 et 3000 $ le banc
rend les trois memes nombres que sans stop du tout.

**2. r2 et r3 tiendront plus longtemps que r0.** Parce qu ils se declenchent, et
qu un stop qui se declenche empeche le solde de passer sous zero (section 71 :
-12 128 $ sans stop contre -9 950 $ avec).

**3. Je predis que r3 fera MOINS BIEN que r1 sur la tenue.** Voici le raisonnement,
pose avant la mesure : le plafond de r3 a plein panier vaut 292 $, soit presque
exactement le 300 $ de r1 -- donc la ou les paniers meurent vraiment, les deux
seuils sont identiques. La difference porte sur les **petits** paniers : r1 laisse
un seul cran de 0,05 BTC courir 6 000 $ de mouvement, r3 le coupe a 34 $. r3
tuera donc beaucoup de paniers d un ou deux crans qui seraient revenus a la
mediane. Beaucoup de petites pertes a la place de quelques grosses.

**4. Et je predis qu aucune des quatre ne finira positive.** Le spread du BTC en
M5 prend 0,209 R par trade (section 14.3) ; aucun reglage de stop ne cree un
avantage, il ne fait que repartir les pertes autrement.

## Ce qui me ferait changer d avis

Si r3 tient plus longtemps que r1 **sur les trois fenetres**, mon raisonnement du
point 3 est faux : cela voudrait dire que les petits paniers coupes tot ne
revenaient pas a la mediane aussi souvent que je le crois, et que l intuition du
proprietaire sur l exposition vaut mieux que mon calcul de plafond.

Si r3 bat r2 sur les trois fenetres, le resserrement lui-meme apporte quelque
chose, independamment du niveau -- et il faudra alors tester x0,60 et x0,85 pour
voir si le pic se deplace quand on raffine la grille (condition 4).
