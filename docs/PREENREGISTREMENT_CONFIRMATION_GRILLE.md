# Confirmation aveugle des candidates de la grande grille

Ecrit le 18 decembre, APRES le criblage mais AVANT d avoir lance la moindre
passe de confirmation. Les trois fenetres de confirmation n ont jamais ete
mesurees par aucune des 162 cellules.

## Ce que le criblage a donne

Temoin = `gh0v0e05c6m80s300`, le reglage en service sur le 399.
Gain retirable du temoin : +78 (2025-01), +1427 (2025-09), +303 (2026-05).

Cellules battant le temoin sur les 3 fenetres de criblage : **3 sur 162**.
Sur 2 fenetres : 20. Les trois gagnantes sont la MEME configuration a un
reglage pres :

    gh0v75e05c6m50s300   +291  +1507  +330
    gh0v0e05c6m50s300    +288  +1550  +331
    gh0v50e05c6m50s300   +287  +1747  +331

Elles ne different du temoin que par **m = 50 au lieu de 80** : fermer la
MOITIE du paquet a la mediane plutot que 80 %. Le reglage v (SL de panier
vert) les separe de 4 $ au plus -- il est quasi inerte, comme la section 93
l a deja etabli.

## Ce que le criblage NE dit PAS

Condition 2, dimension m : 50 bat 80 et 100 sur les trois fenetres, mais
**50 est le bord de la grille**. Un pic au bord n est pas un pic mesure : la
condition 4 (le pic ne se deplace pas au raffinement) est INJUGEABLE tant
que m < 50 n a pas ete teste. A faire apres, quoi qu il arrive ici.

Condition 2, dimensions e et c : la configuration gagnante (e05 c6) est un
**pic isole** parmi ses six voisines (+288/+1550/+331 contre +17 a +68 en
premiere fenetre). C est aussi la configuration du temoin, donc ce n est pas
la grille qui l a trouvee -- mais ca veut dire que le reglage en service est
sur une arete.

## La regle, posee maintenant

Les quatre cellules (3 candidates + temoin) passent sur les trois fenetres
aveugles : 2025.05-09, 2026.01-05, 2026.09-12. Douze passes.

- **3 fenetres sur 3** battues par au moins une candidate -> elle a gagne
  6 sur 6, et devient le premier reglage du depot a passer le protocole
  complet. Je le dirai, et je proposerai de raffiner m en dessous de 50.
- **2 sur 3** -> interessant, raffinement d abord, rien d annonce.
- **1 ou 0 sur 3** -> c etait du criblage, pas un avantage. 17e idee tombee.

Je ne changerai pas ce seuil apres avoir vu les chiffres.

## Mes predictions, chiffrees

1. Au moins une candidate bat le temoin sur les 3 fenetres aveugles : **40 %**.
   Trois cellules sur 162 au criblage, c est a peu pres ce que le hasard
   produit (162 x 1/8 = 20 attendues a 3/3 si tout etait du bruit -- il y en
   a eu 3, donc MOINS que le hasard, ce qui est en soi un signal que la
   grille ne contient presque aucun vrai effet).
2. Le facteur m reste ordonne pareil (50 > 80) sur les 3 fenetres : **55 %**.
3. Les trois candidates restent a moins de 50 $ l une de l autre : **70 %**.
4. Zero passe sur 12 finit au net positif : **85 %**.
5. Le temoin tient moins de 30 jours sur au moins 2 des 3 fenetres : **75 %**.
6. Une candidate tient PLUS longtemps que le temoin avec un sommet PLUS BAS
   (le piege de la tenue, septieme occurrence) : **45 %**.

## Ce que le point 1 veut dire

Si tout dans cette grille etait du bruit, 162 cellules x (1/2)^3 = **20
cellules** auraient du passer 3 sur 3 par pur hasard. Il y en a **3**. Le
criblage a donc produit MOINS de gagnantes que le hasard n en fabriquerait.
C est le signe que les cellules ne sont pas independantes (elles partagent le
meme robot) et surtout que la grande majorite des 162 est franchement pire
que le temoin. Autrement dit : six facteurs croises n ont presque rien
trouve, et le reglage que le proprietaire fait tourner est deja proche du
meilleur de la grille.
