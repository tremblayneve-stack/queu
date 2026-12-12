# Pre-enregistrement : le SL de gel pose a la bande du gardien

Ecrit le 2026-12-12 a 18h10, **avant** de lancer. Le stop a la bande a gagne 2 822 $ contre le
temoin sur **une** journee (section 79), apres que j aie essaye trois distances et retenu la
gagnante. C est un candidat, pas un resultat.

## Le banc

    cellules   temoin | gardien 200 seul | gardien 200 + bande
                      | gardien 160 seul | gardien 160 + bande
    fenetres   2026.04.01-2026.08.01 et 2026.08.01-2026.12.01
    passes     10
    depot      10 000 $, ticks reels (Model=4), BTCUSD M5, canal M1
    banc       Demo3, binaire du 18h04, 127 556 octets -- celui qui contient PoserSLgel

Deux periodes, parce que la section 77 a montre que la periode n est pas identifiable : juger
le stop sur une seule periode le rendrait indissociable du choix de cette periode.

## La regle de decision, figee maintenant

Le stop a la bande est retenu seulement si **les deux** conditions suivantes tiennent, sur
**chacune** des deux fenetres separement :

1. il ameliore le net **et** la tenue par rapport au **gardien seul** de la meme periode ;
2. il ne degrade ni la tenue ni le sommet par rapport au **temoin**.

La condition 1 isole l effet du stop. La condition 2 empeche de retenir une amelioration qui
ne serait qu une reparation partielle du degat cause par le gel : si gardien + stop reste pire
que ne rien faire, l ensemble est a jeter, quelle que soit la part sauvee par le stop.

Et pour que le resultat soit lisible : si le stop aide sur la periode 200 mais pas sur 160, ou
l inverse, alors **l effet du stop n est pas separable de la periode** et rien n est retenu.

## Ce que cette batterie ne pourra pas etablir

Deux fenetres de 2026, la seule annee dont ce banc ait un historique de bougies complet. Ce
n est **pas** hors echantillon, et ce sont les **memes** fenetres qui ont servi a la batterie
des periodes -- donc une partie de leur contenu est deja brulee par ce choix-la.

Le net restera tres probablement negatif partout : la question posee n est pas « est-ce
rentable » mais « le gel fait-il moins de degats avec un stop large qu il en fait sans ».

Enfin, la distance « a la bande » a ete choisie **apres** avoir vu trois resultats. Meme si
elle passe ici, il faudra une fenetre jamais regardee avant d en faire autre chose qu une
piste -- et le garde du gardien n est toujours pas dans le robot en service.
