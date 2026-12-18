# La semaine du NAS rejouee sur 1000 $ a 5 % par trade

Meme semaine que `nas_fvgle_semaine.csv` : 56 trades fermes sur NAS100.s, du
11 au 18 decembre 2026, magique 20261210. Heures de New York.

## Ce qui est rejoue, et ce qui ne l est pas

**On ne rejoue pas les prix.** On rejoue les **R**, le resultat de chaque trade
en multiples de son risque. C est la seule grandeur qui se transpose a un autre
compte : elle ne depend pas de la taille de la position.

Le R vient du robot lui-meme (`profit / riskMoney`), et il a ete verifie :

- `profit_r` du CSV egale `profit / risque` a **0,005 pres** ;
- `risque` egale `dist * lot` a **0,005 $ pres** -- ce qui reconfirme au passage
  que 1 lot de NAS100.s vaut 1 $ par point.

Donc, si le robot avait pris les memes 56 decisions avec des positions
dimensionnees sur 1000 $ au lieu d un compte d environ 60 000 $, il aurait
obtenu les memes R.

## Le resultat

    depart            1000,00 $
    solde final       1624,78 $      +62,5 %
    sommet du solde   1656,15 $      gain retirable +656,15 $
    pire repli                        27,9 %
    pire serie perdante               3 trades d affilee
    ruine                             non

Le solde a la fin de chaque jour :

    11 decembre    855,00 $    -145,00
    14 decembre   1127,19 $    +272,19
    15 decembre   1181,89 $     +54,70
    16 decembre   1001,82 $    -180,07
    17 decembre   1509,08 $    +507,26
    18 decembre   1624,78 $    +115,70

**La semaine commence par deux journees perdantes** : apres le 16 au soir, le
compte etait revenu a 1001,82 $, soit exactement son depart apres cinq jours.
Tout le gain vient du 17.

## Les trois contraintes verifiees avant de conclure

**1. Le chevauchement.** Jusqu a **3 positions ouvertes en meme temps**, et 33
ouvertures sur 56 se font alors qu une autre court deja. « 5 % par trade » veut
donc dire jusqu a 15 % de risque porte a la fois. La simulation en tient compte :
chaque mise est 5 % du solde **a l instant de l ouverture**, pas du solde final.

Pour comparaison, les lectures plus simples donnent plus :

    A. 5 % a l ouverture, chevauchements reels   final 1624,78 $   sommet 1656,15
    B. 5 % l un apres l autre (cas d ecole)      final 1752,13 $   sommet 1791,42
    C. 50 $ fixes, sans composition              final 1661,00 $   sommet 1674,00

C est **A** qui est la reponse, les deux autres sont la pour montrer de combien
le chevauchement coute : environ 127 $ sur la semaine.

**2. Le lot minimum.** A 1000 $ et 5 %, il faut de **0,182 a 2,553 lot**, mediane
0,780. Tous au-dessus du minimum habituel de 0,10 : aucun trade n aurait ete
impossible a dimensionner.

**3. La marge.** C est la contrainte qui decide, et elle depend du levier
applique aux indices -- **que je ne peux lire nulle part** : ni dans le journal,
ni dans `symbols-700140399.dat`, qui est compresse. 1:100 est le levier du
compte, mais les courtiers appliquent souvent autre chose aux indices. Pire
rapport marge / solde du moment, atteint le 16 decembre a 03:00 :

    1:100    76 %   (813,92 $ de marge pour 1066,66 $ de solde)   tenable
    1:200    38 %                                                 tenable
    1:20    382 %                                                 APPEL DE MARGE

A 1:20, 43 ouvertures sur 56 seraient refusees et le rejeu ne vaut plus rien.
**Le chiffre de +62,5 % suppose donc un levier d au moins 1:100 sur NAS100.s.**

## Ce que ce rejeu ne dit pas

- **Le glissement.** Les R viennent de positions de 2 a 26 lots. A 0,18-2,55
  lot, le glissement serait plus faible, donc le resultat reel serait
  legerement MEILLEUR. Non quantifie.
- **Une semaine n est pas un echantillon.** 56 trades, moyenne +0,236 R, et
  tout le gain tient a une seule journee. Le meme robot a eu une semaine
  negative jusqu au 16 au soir.
- **Les positions encore ouvertes** au 18 ne sont pas comptees.

## Le fichier

`nas_rejeu_1000usd_5pct.csv` donne les 56 trades dans l ordre des fermetures :

    ouverture_ny ; fermeture_ny ; solde_avant ; risque_usd ; lot ;
    dist_points ; resultat_r ; pnl_usd ; solde_apres ; sortie
