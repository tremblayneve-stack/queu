# Pre-enregistrement : la duree de la pause apres un mouvement fort

Ecrit le 2026-12-12 a 18h40, **avant** de lancer. Demande du proprietaire : « le 1 h de pause
est peut-etre trop long aussi, 15 m ou 30 m pourrait etre mieux. »

## Une correction qui tient toujours

Aucun reglage en service ne pause une heure. `InpCooldownH = 0.0`, `InpPicPauseMin = 30`,
`InpFortMinutes = 30`. Le 60 minutes venait de **mes** cellules de la batterie du pic, un choix
que je n avais pas annonce. La duree qu on teste ici est `InpFortMinutes`.

## Le banc

    cellules   temoin (aucun detecteur) | 15 min | 30 min | 60 min
    detecteurs les TROIS ensemble -- impulsion, volume, compression
    fenetres   2026.04.01-2026.08.01 et 2026.08.01-2026.12.01
    passes     8
    depot      10 000 $, ticks reels (Model=4), BTCUSD M5, canal M1
    banc       Demo3, binaire du 18h04, 127 556 octets

Les trois detecteurs ensemble parce que c est la seule combinaison qui ait passe le critere de
tenue sur les deux fenetres (correction de la section 71) -- et parce qu une duree de pause ne
veut rien dire si aucun detecteur ne declenche jamais.

## La regle de decision, figee maintenant

Une duree est retenue seulement si :

1. elle ameliore la **tenue** et le **sommet** contre le temoin, sur **chacune** des deux
   fenetres separement ;
2. elle est **meilleure que les deux autres durees** sur **chacune** des deux fenetres -- pas
   en moyenne, pas une fois sur deux ;
3. l ordre des trois durees est **le meme** sur les deux fenetres.

La condition 3 est nouvelle, et elle vient d etre payee deux fois : a la section 77 le pic du
sommet etait a 140 sur une fenetre et a 180 sur l autre, et a la section 80 trois paires de
chiffres sur quatre changeaient de signe entre les fenetres. Un classement qui se reordonne
d une fenetre a l autre ne designe rien. **Si les trois durees ne se classent pas pareil des
deux cotes, aucune n est retenue, meme si l une passe les conditions 1 et 2.**

## Ce que cette batterie ne pourra pas etablir

Trois durees seulement, donc si 15 ou 60 gagne, c est un **optimum de bord** et la grille devra
etre elargie avant de conclure -- meme interdiction qu a la section 77.

Les deux fenetres sont celles des sections 71, 77 et 80 : partiellement brulees, toujours dans
2026, pas hors echantillon. Le net restera probablement negatif partout.

Et les detecteurs eux-memes ne sont pas acquis : deux des trois (volume de ticks, compression
Bollinger) etaient **muets** sur la fenetre d avril a la section 71, identiques au temoin au
dollar pres. Si la pause ne change rien ici, la premiere hypothese a verifier sera que les
detecteurs n ont pas declenche du tout -- pas que la duree est indifferente.
