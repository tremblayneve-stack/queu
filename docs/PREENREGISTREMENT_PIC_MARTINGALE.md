# Le frein de la bougie sur la martingale : la confirmation

Ecrit le 17 decembre AVANT de lancer les 10 passes. Reference : section 83.

## Ce qui est deja mesure

Sur la martingale x3 (`InpLotMult=3.0`, base 0.01), batterie `ppicref`, deux
fenetres :

    reglage      2026.04    2026.08
    temoin        +1638      +2338
    5 bougies    +13071      +4523
    10 bougies    +5940      +2890
    20 bougies    +3987      +3273
    50 bougies    +7920      +8729

Quatre sur quatre, deux sur deux. Mais le temoin meurt en 0,5 et 2,7 jours, et
le frein est refute sur les lots fixes (section 82).

## UN BIAIS QUE JE DOIS DECLARER AVANT DE MESURER

La fenetre qui manque a `ppicref` est 2025.04-08. Or c est **exactement** la
seule des trois fenetres ou le frein a aide les lots fixes (facteurs 2,18x a
2,63x, section 82) ; sur les deux autres il nuisait.

Choisir cette fenetre-la maintenant, c est choisir un terrain que je sais deja
favorable au frein. **Un 3/3 obtenu ainsi ne vaut presque rien.** J ajoute donc
une quatrieme fenetre, 2025.08-12, qu aucune des deux familles n a jamais
touchee. C est elle qui porte la preuve ; 2025.04-08 ne fait que completer la
serie.

## Ma prediction, ecrite d avance

1. **2025.04-08 : au moins un reglage bat le temoin.** Forte probabilite (~80 %),
   puisque cette fenetre favorise le frein dans la famille soeur. Cela donnera un
   3/3 apparent, que je ne traiterai PAS comme une confirmation.
2. **2025.08-12 (la fenetre aveugle) : je ne sais pas.** Je refuse de parier dans
   un sens. Si je devais, je dirais 50/50 -- et c est precisement pour ca qu elle
   vaut la peine d etre tiree.
3. **La condition 2 echoue encore** : le classement des quatre reglages ne sera
   pas le meme sur les quatre fenetres. Onzieme fois. Je donne 9 chances sur 10.
4. **Le temoin de la martingale meurt vite sur les deux fenetres** -- sous 5
   jours -- et les cellules freinees tiennent beaucoup plus longtemps. 8 sur 8.
5. **Au moins une cellule depasse +10 000 $ de gain retirable**, la martingale
   fabriquant de grosses amplitudes. Je donne 7 chances sur 10.
6. **Aucune cellule ne finit en profit.** PF sous 1,00 partout.

## La regle de lecture, posee d avance

Le critere reste le gain retirable (sommet du solde moins depot, lu par la
division). La question n est pas « le frein gagne-t-il sur 2025.04 » mais :

**sur la fenetre AVEUGLE 2025.08-12, le frein bat-il le temoin ?**

- S il la bat et garde donc 4 fenetres sur 4, c est le premier resultat de ce
  depot qui survit a une fenetre choisie sans savoir ce qu elle contient. Il
  devient le candidat a confirmer sur un symbole autre que le BTC.
- S il echoue sur la fenetre aveugle, je conclus que les deux fenetres de
  `ppicref` etaient un coup de chance de selection, et le frein tombe
  entierement -- sur la martingale comme sur les lots fixes.
- S il la bat mais que les facteurs restent sous 1,20 en median sur les quatre
  fenetres, je le dis : l effet existe mais ne paie pas.
