# La divergence RSI / WaveTrend a la bordure du canal

Ecrit le 18 decembre, avant la premiere passe.

## Sa demande, mot pour mot

« une version qui utilise le rsi/vumanchu cypherB je crois tavoir deja donner le
pinescrypt. sur une petite tf pour commencer 1M quand une divergence
haussiere(meme cache) apparait et que le prix est sur la ligne basse du canal ou
meme a l'exterieur on long. et inversement divergence baissiere on attend la
touche ou la sortie du canal et on rentre short. »

## Ce que je n ai PAS

Le Pine du VuManChu Cypher B n est ni dans le depot (aucun .pine ; le seul
« PineParity » porte le canal de regression de LonesomeTheBlue) ni sur la
machine (quatre .pine dans Telechargements, zero occurrence de « wavetrend » ou
« cypher »). Le portage vient donc de la definition STANDARD du WaveTrend, pas
d une parite verifiee ligne a ligne. Si le Pine arrive, une passe de parite
tranchera l ecart -- c est exactement ce que `tools/verify_pine_parity.py` a
fait pour le canal de regression.

## La frequence, mesuree AVANT de coder la batterie

Lecon du matin meme : j ai raisonne sur le mecanisme du stop de panier vert sans
mesurer sa frequence, et il s est revele quasi inerte apres 24 passes perdues.
Sur les 1 008 397 bougies M1 reelles, une bougie sur 20, canal M1 x80 dev 2 :

    prix sur ou hors la bordure        6,7 % en bas, 6,5 % en haut
    divergence haussiere WaveTrend     11,8 % reguliere, 11,6 % cachee
    les deux ensemble, WaveTrend       22,7 % des touches gardees
    les deux ensemble, RSI 14          14,1 % des touches gardees

**Le filtre n est pas inerte** : il garde une touche sur quatre (WaveTrend) ou
sur sept (RSI). Les divergences cachees font a peu pres doubler le compte, donc
les inclure change vraiment quelque chose.

## Les cellules

Base : sa configuration en service, celle du temoin de la grande grille --
0,05 + 0,10 par cran, 6 crans, 0,5 ATR, sortie 80 % a la mediane, SL panier
300 $, canal M1 x80, depot 10 000 $.

    d0     temoin, aucune divergence exigee
    dwt    WaveTrend, reguliere + cachee     (sa demande exacte)
    dwtr   WaveTrend, reguliere seule
    dwtc   WaveTrend, cachee seule
    drsi   RSI 14, reguliere + cachee

Trois fenetres de criblage, les memes que la grande grille : 2025-01, 2025-09,
2026-05. Les trois autres restent aveugles pour la confirmation.

## Mes predictions, chiffrees

1. Le nombre de trades tombe d un facteur 3 a 8 sur les cellules WaveTrend.
   **85 %** -- c est de l arithmetique, 22,7 % des touches gardees.
2. Au moins une cellule bat le temoin au gain retirable sur 2 fenetres sur 3.
   **70 %** -- avec 4 cellules, l attente par hasard pur est de 0,5 cellule.
3. AUCUNE ne bat le temoin sur les 3 fenetres. **55 %**.
4. Le facteur de profit MONTE sur les cellules WaveTrend (moins de trades, mieux
   choisis) meme si le gain retirable baisse. **60 %**.
5. La cellule « cachee seule » fait moins bien que « reguliere + cachee ».
   **50 %** -- je n ai aucune raison de trancher, je le note pour ne pas me
   raconter apres coup que je le savais.
6. Le classement des quatre se deplace d une fenetre a l autre, au moins
   3 ordres distincts sur 3. **75 %** -- c est arrive a chaque batterie.

## La regle, posee maintenant

Retenue seulement si une cellule bat le temoin au gain retirable sur les
3 fenetres de criblage ET sur les 3 fenetres aveugles de confirmation. 2 sur 3
au criblage = interessant, confirmation quand meme. 1 ou 0 = tombee.

Et le piege de la tenue, rencontre six fois : je juge la tenue ET le sommet
ensemble, jamais la tenue seule. Avec 3 a 8 fois moins de trades, une cellule
tiendra forcement plus longtemps -- ca ne vaut rien en soi.
