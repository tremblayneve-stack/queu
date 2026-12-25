# Pre-enregistrement : la periode du canal gardien

Ecrit le 2026-12-12 a 17h12, **avant** de lancer, parce que le proprietaire a refuse
de retenir 160 choisie parmi trois valeurs : « mesure 140 et 180 d abord ».

## La question

Le garde du canal gardien empeche les renforts quand le prix sort d un canal plus long que
celui de trading. Trois periodes ont ete mesurees (120, 160, 200) et 160 gagnait. Choisir le
meilleur de trois points, c est la **premiere des trois signatures de surajustement de la
section 27** : un optimum de bord ou un accident se lit pareil. Les deux crans manquants
disent si la reponse est une **courbe** ou du bruit.

## Le banc, et pourquoi tout est rejoue

    cellules   0 (temoin), 120, 140, 160, 180, 200   -- six, une seule ligne de difference chacune
    fenetres   2026.04.01-2026.08.01 et 2026.08.01-2026.12.01
    passes     12
    depot      10 000 $, ticks reels (Model=4), BTCUSD M5
    banc       Demo3, binaire recompile a 17h10 : 125 546 octets

Les trois periodes deja mesurees sont **rejouees**, et pas reprises de la batterie des
detecteurs : le binaire de Demo3 fait 125 546 octets quand celui de Demo5 en fait 125 814 pour
la **meme** source. Deux installs ne produisent donc pas le meme binaire, et comparer des
chiffres venus de deux bancs n a pas de sens. Un seul banc, un seul binaire, douze passes.

## La regle de decision, figee maintenant

Le critere est celui du proprietaire, etabli a la correction de la section 71 : **tenir plus
longtemps que le temoin ET monter plus haut**, sur **chacune** des deux fenetres separement.

Une periode n est retenue que si, en plus :

1. elle passe ce critere sur les deux fenetres ;
2. la reponse est **monotone ou en cloche** autour d elle -- si le profil saute dans tous les
   sens, c est du bruit et aucune periode n est retenue ;
3. elle n est pas au **bord** de la grille. Si 120 ou 200 gagne, la grille est trop etroite et
   il faut l elargir avant de conclure quoi que ce soit.

## Ce que cette batterie ne pourra pas etablir

Deux fenetres de quatre mois, toutes deux dans 2026, la seule annee dont ce courtier ait un
historique de bougies complet sur ce banc : ce n est **pas** hors echantillon. Le net restera
negatif partout, comme pour les huit detecteurs. Et la tenue est lue au champ `Bars` du
rapport, donc elle mesure l arret du testeur, pas une ruine verifiee trade par trade.

Enfin, le garde du gardien **n existe pas dans le robot en service** : quelle que soit la
periode retenue, rien ne changera sur le 399 avant un portage.
