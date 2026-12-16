# Pre-enregistrement : CanalContact sur les prix de PU Prime

Ecrit le 16 decembre 2026, AVANT de lancer la moindre passe. Aucun chiffre du
banc n existe au moment ou j ecris ceci.

## Ce que l autre session annonce

Ses mesures viennent de son simulateur Python sur les prix de **Binance**, sans
le spread de PU Prime ni glissement. Elle annonce elle-meme que ses chiffres sont
« trop beaux » et « a confirmer sur PU Prime » (section S39 de l annexe).

- l entree au contact de la ligne bat le hasard en M5, M15 et H1 ;
- un seul TP a la mediane bat deux TP ;
- le stop suiveur (0,65 ATR de declenchement, 0,5 ATR de distance) fait passer le
  PF de ~1,2 a ~1,7-1,9 ;
- le mode RSI 4 par-dessus le fait monter a 2,1-2,8 ;
- l idee du proprietaire (taille 1/1/2/3 quand le RSI monte) fait **moins bien**
  partout ; c est l inverse qui marche.

## Le banc

CanalContact, BTCUSD, ticks reels de PU Prime (100 % des ticks), depot 10 000 $,
`InpTradeEnabled=true`. Huit cellules : deux unites de temps (M15, H1) x quatre
versions (base, stop suiveur seul, RSI mode 4 seul, les deux). Trois fenetres de
quatre mois : 2025.04-08, 2026.04-08, 2026.08-12.

`InpRisquePct` reste a 0,25 % et une seule position a la fois : ce robot ne peut
pas vider le compte en quelques jours, donc le critere n est pas la tenue mais le
**net et le PF**, et le DD en controle.

## La regle, decidee maintenant

Une amelioration n est retenue que si elle remplit **les quatre** conditions :

1. elle bat sa version de base sur **chacune** des trois fenetres separement,
   jamais en moyenne ;
2. le **meme classement** des quatre versions sur les trois fenetres ;
3. l effet va dans le **meme sens** sur les deux unites de temps ;
4. le gain ne vient pas d une chute du nombre de trades sous 40 par fenetre, ou
   il n est plus mesurable.

## Ma prediction

Le coeur de la methode (contact de la ligne, TP a la mediane) est le **seul
avantage brut que ce depot ait jamais etabli** : le BTC revient a sa moyenne en
petite unite de temps. En M15 et H1, le spread de 17 $ est bien plus petit par
rapport a la distance parcourue qu en M1 ou il tue tout -- la section « cout du
spread selon l unite de temps » le chiffre a 0,209 R en M5 contre 0,019 R en H4.
Je m attends donc a ce que la **base ne soit pas ruineuse**, et c est deja plus
que tout ce qui a ete teste ici.

Sur les deux ameliorations, je m attends a ce qu **aucune ne passe les quatre
conditions** :

- le **stop suiveur** : je m attends a un PF en hausse et un net en BAISSE, parce
  qu il coupe les trades qui seraient revenus a la mediane. Un PF qui monte
  pendant que le net descend, c est la signature d un filtre, pas d un avantage.
  Je ne crois pas a un PF de 1,7-1,9 avec le spread reel.
- le **mode RSI 4** : il a ete trouve en regardant les donnees, sur la meme
  source que celle qui sert a le valider. C est la definition du surajustement.
  Je m attends a ce qu il ne transfere pas, et surtout a ce que son classement
  change d une fenetre a l autre.

Si une version interieure sort gagnante sur les trois fenetres et dans le meme
ordre sur les deux unites de temps, ma comprehension est fausse et je le dirai.
