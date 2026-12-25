# La meme semaine a 2 % et 3 % par trade

Memes 56 trades, meme methode que `nas_rejeu_1000usd_5pct.NOTES.md` : on rejoue
les **R**, pas les prix, avec une mise de X % du solde **a l instant de
l ouverture** -- donc en tenant compte des chevauchements reels (jusqu a 3
positions ensemble). Depart 1000 $, levier 1:100.

## Les trois taux cote a cote

    risque      final     gain      sommet   retirable    repli   marge max
    2 %       1263,78   +26,4 %    1271,51     +271,51    11,6 %      31 %
    3 %       1391,31   +39,1 %    1405,14     +405,14    17,2 %      46 %
    5 %       1624,78   +62,5 %    1656,15     +656,15    27,9 %      76 %

Le solde a la fin de chaque jour :

                        2 %        3 %        5 %
    11 decembre      940,80     911,80     855,00
    14 decembre     1064,67    1090,28    1127,19
    15 decembre     1088,06    1124,78    1181,89
    16 decembre     1020,02    1020,16    1001,82
    17 decembre     1225,79    1329,71    1509,08
    18 decembre     1263,78    1391,31    1624,78

**Le profil est le meme aux trois taux** : cinq jours a plat ou en perte, puis
tout le gain le 17. Au soir du 16, les trois comptes sont a 1020, 1020 et
1002 $ -- c est-a-dire nulle part.

Le plus bas point est touche le **11 decembre a 02:43** dans les trois cas,
apres trois pertes d affilee :

    2 %    940,80 $      3 %    911,80 $      5 %    855,00 $

## Le rendement par point de risque

    2 %  ->  13,2 % de gain par point de risque   |  5,80 points de repli
    3 %  ->  13,0 %                               |  5,73
    5 %  ->  12,5 %                               |  5,58

**Les deux montent un peu moins vite que le risque**, pas seulement le gain.
C est le frein de la composition : une perte de X % retire plus qu un gain de
X % n ajoute. Le rapport gain / repli reste donc quasiment constant -- 2,28 puis
2,27 puis 2,24. Dans cette fourchette, monter le risque n achete rien de gratuit
et ne coute rien de special non plus : ca multiplie les deux cotes a l identique.

## Les contraintes, aux deux nouveaux taux

**Le lot minimum.** A 3 % et a 5 %, aucun probleme. **A 2 %, deux trades tombent
sous 0,10 lot** -- les deux avec un stop tres large :

    16 decembre 21:35   il faudrait 0,074 lot (stop a 275,8 points)
    17 decembre 12:10   il faudrait 0,081 lot (stop a 273,1 points)

Forces a 0,10 lot, ils risquent 2,7 % et 2,5 % au lieu de 2,0 %. L effet sur la
semaine est **negligeable : +2,16 $** sur le solde final (1265,93 au lieu de
1263,78). Le chiffre de 1263,78 $ est donne sans forcage ; les deux se valent.

**La marge.** Pire rapport marge / solde du moment, atteint le 16 decembre :

    levier      2 %     3 %     5 %
    1:100       31 %    46 %    76 %      tous tenables
    1:200       15 %    23 %    38 %      tous tenables
    1:20       153 %   229 %   382 %      APPEL DE MARGE aux trois taux

Baisser le risque ne sauve pas le scenario si le levier des indices est 1:20 :
**meme 2 % deborde**, parce que c est le chevauchement de trois positions qui
immobilise la marge, pas la taille d une seule. Le taux de marge des indices
reste illisible pour moi -- `symbols-700140399.dat` est compresse.

## Ce que ca ne dit pas

Les memes reserves qu a 5 % : une semaine n est pas un echantillon, 56 trades
dont tout le gain tient a une journee, le glissement non quantifie (il jouerait
en faveur des petits lots), et les positions encore ouvertes au 18 ne sont pas
comptees.

## Les fichiers

`nas_rejeu_1000usd_2pct.csv` et `nas_rejeu_1000usd_3pct.csv`, memes colonnes
que celui a 5 % :

    ouverture_ny ; fermeture_ny ; solde_avant ; risque_usd ; lot ;
    dist_points ; resultat_r ; pnl_usd ; solde_apres ; sortie
