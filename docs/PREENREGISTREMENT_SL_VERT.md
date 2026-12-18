# Le SL de panier vert : poser un stop au lieu de fermer

Ecrit le 18 decembre 2026 AVANT de lancer.

## Sa demande, et ce que j en fais

« A la place de closer directement quand le panier passe en profit je veux que
un SL se pose quand tout passe en profits et a environ la moitie de la distance
ou il se pose habituellement. »

Le stop habituel est `BreakEven` : a **mi-chemin entre l entree moyenne et la
mediane du canal**, soit la moitie de la moitie de la largeur du canal. Le
reglage code est `InpSLvertPct` : la FRACTION de ce chemin ou le stop se pose
quand le net du cote passe au vert. 50 % = le stop habituel.

**« La moitie de la distance habituelle » a deux lectures opposees :**

    25 %  la moitie de la distance mesuree depuis l ENTREE
          -> stop plus LOIN du prix, moins de profit protege, plus de place
    75 %  la moitie du chemin qui RESTE jusqu a la mediane
          -> stop plus PRES du prix, plus de profit protege

Les deux sont defendables. Je mesure les deux, avec 50 % en temoin interne et
l absence de stop vert en temoin externe.

## La mesure faite avant de lancer

Sur les 10 074 bougies M1 du 9 au 16 decembre, canal M1 x80 dev 2.0 :

    largeur mediane du canal                379,2 $
    chemin entree -> mediane (au plus)      190   $
    ecart (spread) median                    16,94 $
    plancher du courtier (2 x ecart)         33,9  $

    25 %  ->  47,4 $   au-dessus du plancher
    50 %  ->  94,8 $   au-dessus du plancher
    75 %  -> 142,2 $   au-dessus du plancher

Aucune des trois ne serait refusee sur un canal de largeur mediane. **Mais sur
les 10 % de canaux les plus etroits (189 $), la fraction a 25 % donne 23,6 $ et
serait RABATTUE** par le correctif du 17 decembre. Elle ne voudra donc pas tout
a fait dire ce qu elle annonce dans ces cas-la, et je le verifierai au journal.

## Les cellules

    v0   pas de stop vert (temoin)        InpSLvertPct = 0
    v25  stop a 25 % du chemin            InpSLvertPct = 25
    v50  stop a 50 % -- le stop habituel  InpSLvertPct = 50
    v75  stop a 75 % du chemin            InpSLvertPct = 75

Memes lots fixes (0,05 + 0,10 x 6 crans), depot 10 000 $, et les SIX FENETRES
MECANIQUES de la 88, 89 et 92 -- pas les deux semaines. La 92 vient de montrer
qu une semaine ne tranche rien : deux semaines disaient x1,46 et x1,67, six
fenetres ont dit 2 sur 6. 24 passes.

## Mes predictions, chiffrees

1. **Le stop vert REDUIT le gain retirable** sur au moins 4 fenetres sur 6
   (65 %). Un stop sous le prix coupe les paniers qui seraient revenus ; c est
   le meme mecanisme que la fermeture au vert, en moins brutal.

2. **Mais beaucoup moins que la fermeture au vert** : le sommet reste au-dessus
   de 50 % du temoin sur au moins 4 fenetres (80 %). Fermer divisait par 7 ;
   poser un stop doit couter bien moins.

3. **75 % coute plus cher que 25 %** au gain retirable, sur au moins 4 fenetres
   (70 %). Plus le stop est pres du prix, plus il se fait toucher par le bruit.

4. **Le stop vert AMELIORE la tenue** sur au moins 4 fenetres sur 6 (60 %) : il
   ferme des paniers avant qu ils grossissent. Mais le piege de la tenue sans
   sommet s est presente six fois -- je juge les deux ensemble.

5. **Aucune cellule ne finit au net positif** (90 %). Zero sur les 24 passes de
   la 92, zero sur les 30 de la 89.

6. **Le classement des trois fractions se deplace** d une fenetre a l autre, au
   moins 4 ordres distincts sur 6 (80 %). Aucun facteur de ce depot n a jamais
   garde son classement, sauf l echelle du levier.

## La regle de decision, posee d avance

Une fraction n est retenue que si elle bat le temoin `v0` au gain retirable sur
**au moins 5 fenetres sur 6** ET que sa voisine va dans le meme sens.

Si le stop vert baisse le sommet sur 4 fenetres ou plus, je le dis comme une
refutation, meme s il ameliore la tenue -- la tenue seule ne compte pas.

Si une fraction gagne 4 fenetres, c est « interessant, non retenu », et il faut
raffiner avant toute annonce. Pas d exception : c est exactement ce que la 91 a
cru voir sur deux semaines et que la 92 a retire.
