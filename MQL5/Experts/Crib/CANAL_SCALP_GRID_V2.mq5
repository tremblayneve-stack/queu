//+------------------------------------------------------------------+
//|  CANAL_SCALP_GRID.mq5                                            |
//|  Scalp du canal de regression, methode manuelle de Jeremy :       |
//|    - vente sur la ligne HAUTE, achat sur la ligne BASSE           |
//|    - si le prix continue contre soi : on AJOUTE dans le meme sens |
//|      a chaque nouvelle touche, lot en progression DOUCE           |
//|    - retour a la MEDIANE : on solde 80 % du panier                |
//|    - les 20 % restants courent jusqu'a la ligne OPPOSEE           |
//|    - une fois les 80 % pris, le stop des runners passe au BE      |
//|    - plancher : si le panier perd InpStopPanierUSD, on solde tout |
//+------------------------------------------------------------------+
#property copyright "recherche EA"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

input group "General"
input long   InpMagic          = 970600;
input int    InpSlippage       = 100;
input bool   InpTradeEnabled   = false;   // false = aucun ordre reel
input double InpEquityStopUSD  = 0.0;     // ferme tout et arrete si equite <= seuil (0 = off)
bool         g_equityStopped   = false;

input group "Canal de regression"
input int    InpCanalTF        = 1;      // TF du canal, en MINUTES
input int    InpCanalPeriode   = 120;    // barres de la regression
input double InpCanalDev       = 2.0;    // demi-largeur, en ecarts-types
input double InpTolAtr         = 0.15;   // tolerance de "touche", en ATR de la TF du canal
//--- 19 decembre 2026, demande du proprietaire : « souvent le prix frolle la
//    ligne centrale du canal mais a cause du spread sa ne close pas, je veux
//    que [...] on trade comme si il n avais pas de spread. je vais encaisser
//    moi meme l ecart ».
//    Le test d un ACHAT est deja  bid >= niveau  : il porte sur le prix que le
//    graphique affiche, donc l ecart ne le penalise pas. Le test d une VENTE
//    est  ask <= niveau , donc le prix affiche doit descendre d UN ECART SOUS
//    le niveau avant que ca declenche. La correction est donc ASYMETRIQUE :
//    elle ne touche que les ventes, et elle les aligne sur les achats.
//    Mesure du 19 decembre sur les 1 008 397 bougies M1 de 2025-2026 :
//      ecart median                                      16,94 $
//      la mediane touchee au prix affiche              548 067 bougies
//      la mediane touchee apres l ecart                501 537 bougies
//      MANQUEES a cause de l ecart                      46 530 bougies, 8,49 %
//    Il sait et accepte que l EXECUTION, elle, paiera toujours l ecart.
input bool   InpTolEcart = false;  // absorber l ecart : tout tester sur le BID

input group "Grid d'ajout (moyenner dans l'adverse)"
input double InpLotBase        = 0.01;   // lot de la premiere position
input double InpLotIncrement   = 0.01;   // ajout FIXE de lot a chaque palier
input double InpLotMult        = 1.0;    // multiplicateur en plus (1.0 = aucun)
input int    InpMaxParSens     = 20;     // positions max d'un meme sens
//--- 19 decembre 2026 : JAMAIS long et short en meme temps.
//    Le proprietaire l a signale une premiere fois le 11 decembre -- « jamais
//    plus que 6 possition en meme temps car ces sencer fermer le 20 % restant
//    sur la ligne oposser et ces la meme qui ouvre la nouvelle position » --
//    j ai cherche le garde, constate qu il n existait pas, et je n ai NI code
//    NI consigne. Il a du me le redemander huit jours plus tard.
//    InpMaxParSens plafonne un SENS : a 6, le robot pouvait donc porter 6
//    achats ET 6 ventes, soit 12 positions. InpSensUnique refuse toute entree
//    tant qu une position du sens oppose est ouverte. L ordre dans OnTick le
//    permet sans rien perdre : les sorties sont traitees AVANT les entrees,
//    donc le reste part a la bordure opposee, puis le sens inverse s ouvre --
//    au tick suivant si la sortie a rendu la main.
//    Le meme garde existe dans le FVGLE du NAS depuis plus longtemps, a true.
input bool   InpSensUnique = true;  // JAMAIS long et short en meme temps
input double InpEcartMinAtr    = 0.5;    // ecart mini depuis le dernier ajout, en ATR
//====== FILTRE D'INCLINAISON DU CANAL (19 aout, idee user) ==================
// Le 19/08 le BTC est monte de 66 000 a 69 900 : le canal etait incline a
// +55/+62 degres et la grille a vendu son sommet SIX fois, chargeant jusqu'au
// cran 6 (2,43 lots) -> -6 670 $ en une journee. L'angle est mesure ainsi :
//    angle = atan( montee sur toute la longueur / hauteur du canal )
// definition INDEPENDANTE de l'echelle du graphique : 45 degres = le canal
// monte exactement de sa propre hauteur sur sa longueur.
// Au-dela de +InpPenteMaxDeg  : on n'ouvre plus de VENTE (pas de short du haut
//                               d'un canal qui grimpe fort)
// En dessous de -InpPenteMaxDeg : on n'ouvre plus d'ACHAT (idem canal rouge)
// Le filtre s'applique AUX TROIS chemins d'entree, donc il bloque aussi les
// crans suivants -- sinon la grille continue de charger dans la tendance une
// fois lancee, ce qui est precisement ce qui coute cher.
// 0 = filtre inactif (comportement d'origine inchange).
input double InpPenteMaxDeg    = 0.0;    // 0 = inactif ; sinon seuil en degres
//====== BASCULE DE PERIODE SELON L'INCLINAISON (19 aout, idee user) ========
// Mesure sur 7 jours de trades REELS : au-dela de +30 deg (jauge commune p60),
// le canal COURT gagne (+25 a +18 $/trade) et le canal LONG s'effondre
// (-9 a -89 $/trade). En dessous, c'est l'inverse : le canal long domine
// partout, y compris a plat. Rejeu : p120 seul -7 679, p30 seul +2 409,
// bascule a +30 deg -> +4 363. Plateau stable de +20 a +35 deg.
//
// La jauge est une regression INDEPENDANTE (InpJaugePeriode) : sans elle, un
// canal court et un canal long ne mesurent pas le meme angle sur le meme
// marche (medianes +42,8 contre +13,3 deg), et le seuil ne voudrait rien dire.
// 0 = bascule inactive, on garde InpCanalPeriode comme avant.
input double InpBasculeDeg     = 0.0;    // 0 = inactif ; sinon seuil en degres
input int    InpPeriodeRapide  = 30;     // periode au-DESSUS du seuil
input int    InpPeriodeLente   = 120;    // periode en DESSOUS
input int    InpJaugePeriode   = 60;     // periode de la jauge d'inclinaison
input bool   InpBasculeSiPlat  = true;   // ne changer que si AUCUNE position ouverte
input int    InpEntreesParBougie = 1;    // ajouts max DANS une meme bougie (la variante x3
                                         // renforce en quelques secondes, pas en quelques
                                         // minutes : il lui faut plus que 1)

input group "Sortie"
input double InpPartMediane    = 80.0;   // % du panier ferme au retour a la mediane
input bool   InpBEapresPartiel = true;   // stop des runners au break-even ensuite
input double InpBEmargeAtr     = 0.05;   // marge du BE, en ATR
input bool   InpDessinCanal  = true;   // Dessiner les lignes du canal et les niveaux de declenchement

//--- PANNEAU DE P&L PAR PANIER (demande du proprietaire, 16 decembre).
//    L onglet « Trade » de MT5 donne le profit POSITION PAR POSITION. Le robot,
//    lui, decide sur le NET DU COTE : c est ce net que InpStopPanierUSD surveille,
//    et il n apparait nulle part dans le terminal. Ce panneau l affiche, avec la
//    distance qui reste avant le SL panier.
input bool   InpPanneau      = true;   // Afficher le panneau de P&L par panier (coin haut gauche)
input int    InpPanneauX     = 10;     //   sa distance au bord gauche, en pixels
input int    InpPanneauY     = 20;     //   sa distance au bord haut, en pixels
input int    InpPanneauTaille= 9;      //   taille de la police
input int    InpCanal2Per    = 200;    // Canal GARDIEN : periode (0 = ne pas le dessiner)
input double InpCanal2Dev    = 2.0;    // Canal GARDIEN : largeur, en ecarts-type
input color  InpCoulHausse   = clrMediumSeaGreen;  // couleur du canal quand il MONTE
input color  InpCoulBaisse   = clrTomato;          // couleur du canal quand il DESCEND
input color  InpCoulGardien  = clrDodgerBlue;      // couleur du canal gardien
input bool   InpSLsuiviCanal = true;   // SL a mi-chemin : le recalculer a chaque tick pour suivre le canal
input double InpSLsuiviPasAtr= 0.05;   // pas mini avant de redeplacer le SL, en ATR (evite le mitraillage)
input bool   InpSLmiChemin     = true;   // SL des runners a MI-CHEMIN entre l'entree moyenne et la mediane (au lieu du break-even)
input bool   InpFermeSiSLrefuse = true;  // si le SL du quart de canal est refuse : FERMER le cote

//--- MODE DE SORTIE (17 aout, chantier #4). Le diagnostic D1 a montre que
//    l'EA ne raisonne JAMAIS en profit de panier : il solde 80 % du volume du
//    cote des que le prix touche la mediane, quel que soit le net. Or la
//    mediane est une regression GLISSANTE qui monte chercher le prix : sur le
//    0970 le paquet du 16 aout 19:46 s'est solde a -334 $ parce que la mediane
//    avait pris +160 points pendant que les ventes etaient ouvertes.
//    Trois modes, pour departager par la mesure :
//      0 = C, la mecanique actuelle : 80 % a la mediane + 20 % de runner
//      1 = A, close PANIER pur : a la mediane on ne ferme QUE si le net est
//          au-dessus de la cible, et alors on ferme TOUT le cote d'un coup
//      2 = B, la regle de Jeremy : a la mediane la plus GROSSE et les PETITES
//          ferment a 100 %, les MOYENNES a 80 %, et le stop du reste monte
//          sur la premiere ligne de fibo du canal
input int    InpModeSortie        = 0;
input double InpCibleNetPanierUSD = 0.0;  // mode A : net minimal pour solder (0 = des que positif)
input bool   InpNetGlobal         = false;// mode A : juger sur le net des DEUX cotes
input int    InpBNbMoyennes       = 2;    // mode B : nb de rangs "moyens" apres la plus grosse
input double InpBPartMoyennes     = 80.0; // mode B : % ferme sur les moyennes
input string InpFiboNiveaux       = "23.6,38.2,50.0,61.8,78.6"; // mode B : fibos du canal
input bool   InpTracePaquets      = false;// trace chaque paquet de sortie (mesure)

//--- STOP SUIVEUR SUR FIBOS (17 aout, idee Jeremy). L'alternative douce au
//    coupe-circuit : au lieu de solder brutalement le panier a -500 $, on
//    borne chaque position par un stop pose a l'exterieur du canal (ecart
//    ligne extreme -> 1re ligne de fibo) qui se resserre de niveau en niveau
//    au fur et a mesure que le prix va dans le bon sens. Question mesuree :
//    est-ce que ca fait baisser le pire flottant PORTE sans tuer le rendement.
//--- CANAL FIGE A L'ENTREE (17 aout, idee Jeremy). Reponse directe au defaut
//    D1 : la mediane est une regression GLISSANTE qui monte chercher le prix,
//    si bien qu'un cycle se solde "au retour a la mediane" alors que le prix
//    n'est jamais revenu (paquet du 16 aout a -334 $ sur le 0970). Ici on
//    photographie le canal quand la 1re position du cycle s'ouvre, et toutes
//    les SORTIES du cycle visent ces niveaux figes. Les ENTREES continuent de
//    se decider sur le canal vivant.
input bool   InpCanalFige    = false;  // refute le 22 dec. 2026 : part ETEINT
input bool   InpFigeAuRetourne = true;  //     ne figer QU AU changement de cote (sinon des la 1re position)
input double InpFigePenteMin   = 0.5;   //     au-dela de ce nombre de degres le canal a un cote
   // 20 decembre, mesure pgel : restreindre le gel aux cas ou le prix
   // est HORS du canal donne un gain moindre (+1515 contre +1818) et
   // meurt 3 fois sur 3 en ne laissant que 48 $, contre 2 fois sur 3
   // et 1231 $ pour le gel large. Defaut mis a false pour cette raison.
input bool   InpFigeSiHors    = false;  //     ne figer que si le prix est HORS du canal memorise
//--- SL DUR A DISTANCE FIBO, ARME A SATURATION (17 aout, idee Jeremy).
//    L'alternative au coupe-circuit : au lieu de solder le panier a -500 $,
//    on pose un stop de marche au moment PRECIS ou le dernier renfort tombe
//    (grille pleine). Les cycles normaux ne recoivent rien — seuls les cycles
//    satures, qui sont toute la queue dangereuse, sont bornes.
//    Distance = l'ecart entre la ligne extreme du canal et la Nieme ligne de
//    fibo, reporte au-dela du dernier renfort.
//      0 = desarme | 1 = distance de la 1re fibo | 2 = distance de la 2e
input int    InpSLsatFibo    = 0;
input bool   InpSLsuiveur    = false;
input int    InpReculFibo    = 2;      // nb de niveaux de fibo de recul du stop
//--- rang du placement INITIAL du stop suiveur, quand le prix n'a pas encore
//    franchi assez de niveaux : 1 = ecart jusqu'a la 1re ligne de fibo,
//    2 = jusqu'a la 2e. Reporte vers l'EXTERIEUR du canal.
input int    InpSLinitFibo   = 1;

//--- FAMILLE 2 (18 aout, idee Jeremy) : partiel 80 % a la mediane + runner
//    avec ratchet. Trois briques, toutes desactivables :
//      InpSLposeInit : pose un SL DUR a l'ouverture de chaque position, a
//        l'ecart "ligne extreme -> Nieme fibo" reporte vers l'exterieur.
//        0 = aucun (comportement actuel), 1 = 1re fibo, 2 = 2e fibo.
//      InpRatchetMed : une fois les 80 % pris et le prix reparti au-dela de
//        la mediane, des qu'il franchit la fibo suivante on remonte le stop
//        du runner SUR LA MEDIANE — celle du moment du partiel, pas la
//        courante, sinon le niveau derive avec le canal.
//--- MECANISME D'ENTREE DES RENFORTS (18 aout, idee Jeremy).
//    0 = actuel : chaque renfort attend une nouvelle TOUCHE de l'extremite
//        du canal, avec l'ecart minimum InpEcartMinAtr depuis le dernier.
//    1 = sur CLOTURE : la premiere position s'ouvre toujours sur la touche,
//        mais chaque renfort suivant se pose des qu'une bougie M1 CLOTURE
//        au-dela du dernier engagement, dans le sens adverse. C'est une
//        confirmation par cloture plutot qu'un simple effleurement de ligne.
//    2 = PYRAMIDAGE : l'inverse du moyennage. On n'ajoute pas quand ca perd,
//        on ajoute quand ca GAGNE. Des que le declencheur de profit tient
//        InpBougiesConfirm clotures M1 d'affilee, on ouvre TOUS les crans
//        restants d'un coup, dans le sens du mouvement favorable.
input int    InpModeRenfort  = 0;
//--- le declencheur de profit, commun au pyramidage et a la sortie F3 :
//      1 = T1, CHAQUE position du cote est individuellement dans le vert
//      2 = T2, seul le NET du cote est positif
input int    InpDeclProfit   = 1;
input int    InpBougiesConfirm = 2;   // clotures M1 consecutives de confirmation
//--- SORTIE F3 : solder tout le panier quand le declencheur de profit tient
//    InpCloseVertBougies clotures d'affilee. Alternative au partiel median,
//    qui vise un niveau de canal glissant au lieu d'un etat de profit reel.
//--- CIBLE DE PROFIT PROPORTIONNELLE AU VOLUME (18 aout, idee Jeremy).
//    On solde TOUT le panier des que le net atteint
//        (volume total en lots / 0.01) x InpCibleParUnite
//    Autrement dit : 1 $ vise par tranche de 0,01 lot engagee. Plus la grille
//    grossit, plus la cible monte — elle suit l'exposition au lieu d'etre fixe.
//    0 = desactive.
input double InpCibleParUnite = 0.0;
//--- TRAILING A DISTANCE FIXE (18 aout, idee Jeremy). Rien a voir avec les
//    fibos : le stop suit simplement a InpTrailPoints unites de prix derriere,
//    et ne recule jamais. Sur l'or, 5 = 5 dollars l'once.
//    C'est un 7e dispositif de bornage par position ; les six precedents ont
//    tous detruit le rendement. Mesure, pas pari.
input double InpTrailPoints  = 0.0;
input bool   InpCloseVert    = false;
input int    InpCloseVertBougies = 2;
//--- ARMEMENT DU STOP (18 aout) : le stop suiveur ne s'applique qu'a partir
//    du PREMIER des deux evenements — grille saturee, ou cycle passe en
//    profit. Pendant la construction de la grille, on ne borne pas.
input bool   InpSLarmeProfit = false;
input int    InpSLposeInit   = 0;
input bool   InpRatchetMed   = false;
input string InpFiboSL       = "23.6,38.2,50.0,61.8,78.6";

//============ SORTIE ICHIMOKU (groupe B, 18 aout) =========================
// Fermer 100 % du panier au RETOUR sur la Tenkan ou la Kijun, mesurees sur une
// TF FINE (M1 ou M2). Le canal decide toujours l'ENTREE ; seule la sortie change.
// 3 = DEUX ETAGES : InpIchiPart % au retour sur la TENKAN, le reste au retour
//     sur la KIJUN. Idee de Jeremy : le prix touche la Tenkan bien avant que la
//     mediane GLISSANTE ne soit rejointe, donc on encaisse plus tot et en profit,
//     puis on laisse le reliquat viser la Kijun (plus lente, plus loin).
input int    InpIchiSortie   = 0;      // 0=inactif, 1=Tenkan 100%, 2=Kijun 100%, 3=2 etages
input int    InpIchiTF       = 1;      // TF en minutes de l'Ichimoku (1 ou 2)
input int    InpIchiTenkanN  = 9;
input int    InpIchiKijunN   = 26;
input int    InpIchiSenkouN  = 52;
input double InpIchiPart     = 80.0;   // mode 3 : % ferme sur la TENKAN
input bool   InpIchiSiProfit = false;  // (18 aout) la sortie Ichimoku (1/2/3) ne
                                        // ferme QUE si le cote est en profit
input bool   InpFermSiPositif = false;
input int    InpPauseVertMin  = 0;     // (24 aout) minutes de pause apres une
                                        // fermeture "tous verts" -- sans elle la
                                        // grille rouvre dans la seconde au meme
                                        // endroit. 0 = pas de pause.
input bool   InpFermTousVerts = false; // (19 aout) ferme 100% quand TOUTES les
                                        // positions du cote sont vertes en meme
                                        // temps (utilise InpDeclProfit=1) // (18 aout) ferme 100% du panier (achat ou
                                        // vente) des que son net repasse positif

//============ FERMER SEULEMENT EN PROFIT (groupe D, 18 aout) ==============
// Le partiel au retour a la mediane ne part QUE si le panier est en profit.
// Sinon on garde et on attend que le canal revienne favorable. La perte reste
// bornee par le SL dur pose a l'ouverture (InpSLposeInit).
input bool   InpMedSiProfit  = false;

//============ SL DOLLAR + TRAILING DOLLAR, PAR POSITION (18 aout) ==========
// Independant du SL fibo (InpSLposeInit/InpSLsuiveur). Chaque position de la
// grille recoit SON PROPRE stop, calcule sur SON PROPRE volume (les crans
// d'une grille x1,5 ou x3 n'ont pas le meme poids). Le stop ne recule jamais.
input double InpSLdollar     = 0.0;    // SL initial, en $ par POSITION (0 = inactif)
input double InpTrailDollar  = 0.0;    // trailing, en $ par POSITION (0 = inactif)

input group "SORTIE SIMPLE (4 decembre 2026)"
input bool   InpSortieSimple      = false;  // true = UNE SEULE sortie : 100 % a la bordure opposee
input bool   InpSortieAucune      = false;  // TEMOIN PASSIF : aucune sortie, seul le plancher ferme
input double InpVerrouDeclUSD     = 300.0;  // profit du panier ou le verrou s arme, en $ (0 = inactif)
input double InpVerrouPlancherUSD = 100.0;  // $ conserves a cet instant
input double InpVerrouPente       = 0.75;   // part de chaque $ suivant qui est verrouillee
input int    InpSafetyNbMin       = 0;      // SECURITE : positions ouvertes mini pour armer (0 = inactif)
input double InpSafetyPlancherUSD = -50.0;  // SECURITE : net du panier ou tout est ferme, en $
input double InpSortiePartMed    = 80.0;   // % soldes a la MEDIANE du canal ; le reste a la bordure

input group "Plancher"
input double InpStopPanierUSD  = 20.0;   // perte totale qui solde tout (0 = aucun)
//--- 16 decembre, idee du proprietaire : « peut-etre simplement baser le SL sur le
//    nombre de lots ouverts. Plus il y a de lots ouverts, plus le SL se resserre,
//    pour que quand le dernier renfort se pose on soit expose beaucoup donc on
//    risque moins. »
//    Mode 1 : le seuil n est plus un montant fixe mais une COURSE ADVERSE permise,
//    exprimee en largeurs du canal, qui retrecit a chaque cran ouvert. Le montant
//    en dollars en decoule : course x largeur x volume du cote.
input int    InpStopMode       = 0;      // 0 = dollars fixes (ci-dessus) | 1 = course de canal qui se resserre
input double InpStopCourse     = 2.0;    //   mode 1 : course permise au 1er cran, en largeurs de canal
input double InpStopResserre   = 0.75;   //   mode 1 : resserrement par cran supplementaire (1.0 = aucun)
input double InpStopPlancher   = 0.30;   //   mode 1 : course minimale, en largeurs (garde-fou)
//--- COUPE-CIRCUIT DE QUEUE (15 aout, idee Jeremy). Mesure : les episodes qui
//    n'ont PAS sature la grille ne descendent jamais sous -111 $ (p30) ou
//    -149 $ (p120) ; TOUTES les grosses pertes viennent d'episodes ou le
//    plafond de renforts a ete atteint. Conditionner le stop a « grille pleine »
//    capture donc la totalite de la queue sans toucher aux cycles normaux.
//    Apres declenchement on observe un cooldown, le temps que le regime passe.
input bool   InpDeclSLmaxRenfort = false; // n'armer le stop QUE si la grille est pleine
input double InpCooldownH        = 24.0;  // pause apres declenchement, en heures
//--- (19 aout) la pause ne part qu'apres N declenchements RAPPROCHES, pas des
//    le premier. But : laisser passer un accident isole, mais se retirer quand
//    la journee est structurellement mauvaise (19/08 : 6 coupe-circuits en une
//    seance, -6 671 $). 1 = comportement d'origine.
input int    InpSLavantPause     = 1;     // nb de coupe-circuits avant la pause
input double InpFenetreSLh       = 4.0;   // fenetre glissante de comptage, en heures

input group "Divers"
input int    InpAtrLen         = 14;
input bool   InpJournal        = false;

//--- INSTRUMENTATION (15 aout) : mesurer ce qui doit dimensionner le SL de
//    panier — a quelle frequence le plafond de renforts est atteint, et
//    jusqu'ou le panier descend avant de se denouer.
int      g_epMaxA = 0, g_epMaxV = 0;   // positions max par sens dans l'episode
double   g_epPire = 0.0;               // pire net de l'episode, en devise
double   g_epEqDeb = 0.0;              // equity au debut de l'episode
bool     g_epActif = false;
int      g_epNum = 0;
double   g_picNet = 0.0;               // sommet du net du panier, pour le verrou
bool     g_safetyArme = false;         // securite du panier renforce : armee ?
datetime g_repriseApres = 0;   // fin du cooldown apres coupe-circuit
datetime g_slDates[];          // horodatage des coupe-circuits recents

CTrade   trade;
int      h_ichi = INVALID_HANDLE;
bool     g_ichiEtage1[2] = {false, false};   // mode 3 : le 1er etage est-il pris ?
double   g_haut = 0, g_bas = 0, g_med = 0, g_atr = 0;
// Parametres de la regression, conserves pour le dessin incline du canal.
double   g_regA = 0, g_regB = 0, g_regSd = 0;
int      g_regN = 0;
double   g_penteBrute = 0;   // coefficient 'a' de la regression
int      g_perCourante = 0;  // periode reellement utilisee (bascule)
//--- niveaux EFFECTIFS des sorties : le canal vivant, ou celui fige a l'entree
double   g_xh = 0, g_xb = 0, g_xm = 0;
double   gf_haut = 0, gf_bas = 0, gf_med = 0;
bool     gf_actif = false;
int      gf_sens = 0;          // 19 dec : cote du canal au dernier tick non fige
datetime g_bougie = 0;
datetime g_bougieM1 = 0;   // derniere bougie M1 traitee pour les renforts sur cloture
int      g_vertPyr[2];     // clotures consecutives ou le declencheur de profit tient
int      g_vertClose[2];   // idem, pour la sortie F3
int      g_entrees = 0;   // ajouts deja faits dans la bougie en cours
double   g_dernierAjout[2];   // 0 = achat, 1 = vente : prix du dernier engagement
bool     g_partielPris[2];    // 80 % deja soldes pour ce sens
double   g_medPartiel[2];     // mediane figee a l'instant du partiel, pour le ratchet
bool     g_beAttente[2];       // le BE attend que le marche lui laisse la place
int      g_cycles = 0;

//--- COMPTABILITE DE PAQUET : un « paquet » = toutes les clotures declenchees
//    par un meme evenement (touche de la mediane, touche de la ligne opposee,
//    coupe-circuit...). C'est l'unite qui interesse Jeremy : il veut savoir si
//    un paquet se solde vert ou rouge, et ce que le runner rapporte ou coute.
double   g_paqPnl = 0.0;
double   g_paqVol = 0.0;
int      g_paqNb  = 0;

//--- L ecart du moment, en prix. Vaut 0 quand InpTolEcart est faux, donc le
//    comportement d origine est conserve au centime.
double EcartPrix()
  {
   if(!InpTolEcart) return(0.0);
   double a = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double b = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   return(a > b ? a - b : 0.0);
  }

int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   ArrayInitialize(g_dernierAjout, 0.0);
   g_partielPris[0] = false; g_partielPris[1] = false;
   g_beAttente[0] = false;    g_beAttente[1] = false;
   if(InpCanalPeriode < 20) { Print("InpCanalPeriode >= 20"); return(INIT_FAILED); }

   // (5 decembre 2026) L EA annonce lui-meme les reglages qui decident de sa
   // sortie. Sans ca, on ne peut pas savoir depuis l exterieur si un reglage
   // change dans la fenetre des proprietes a bien ete pris : une fermeture
   // instantanee ressemble a un bug de code alors que c est un input reste faux.
   PrintFormat("[CSG] sortie simple=%s | part mediane=%.0f%% | SL runners=%s | suivi canal=%s (pas %.2f ATR) | verrou %.0f$/%.0f$/%.2f "
               "|| ancienne mecanique : tous verts=%s, ferme si positif=%s, "
               "trail $=%.2f, SL $=%.2f, cible/unite=%.2f, close vert=%s",
               InpSortieSimple ? "OUI" : "non", InpSortiePartMed,
               InpSLmiChemin ? "MI-CHEMIN entree/mediane" : "break-even",
               (InpSLsuiviCanal && InpSLmiChemin) ? "OUI" : "non", InpSLsuiviPasAtr,
               InpVerrouDeclUSD, InpVerrouPlancherUSD, InpVerrouPente,
               InpFermTousVerts ? "OUI" : "non", InpFermSiPositif ? "OUI" : "non",
               InpTrailDollar, InpSLdollar, InpCibleParUnite,
               InpCloseVert ? "OUI" : "non");
   if(InpIchiSortie > 0)
     {
      h_ichi = iIchimoku(_Symbol, Tf(InpIchiTF), InpIchiTenkanN,
                         InpIchiKijunN, InpIchiSenkouN);
      if(h_ichi == INVALID_HANDLE) { Print("iIchimoku impossible"); return(INIT_FAILED); }
     }
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int raison)
  {
   if(h_ichi != INVALID_HANDLE) IndicatorRelease(h_ichi);
   ObjectsDeleteAll(0, "CSG_c_");
   ObjectsDeleteAll(0, "CSG_p_");
   ChartRedraw(0);
  }

//--- GROUPE B : le prix est-il revenu SUR la Tenkan (1) ou la Kijun (2) ?
//    Pour un panier ACHETEUR, "revenir" = le prix remonte jusqu'a la ligne.
bool RetourLigne(bool achat, int buf, double ask, double bid)
  {
   if(h_ichi == INVALID_HANDLE) return(false);
   double v[];
   if(CopyBuffer(h_ichi, buf, 0, 1, v) != 1) return(false);
   if(v[0] <= 0.0) return(false);
   return(achat ? (bid >= v[0]) : (ask - EcartPrix() <= v[0]));
  }
bool RetourIchi(bool achat, double ask, double bid)
  {
   if(InpIchiSortie <= 0 || h_ichi == INVALID_HANDLE) return(false);
   return(RetourLigne(achat, (InpIchiSortie == 1) ? 0 : 1, ask, bid));
  }

ENUM_TIMEFRAMES Tf(int m)
  {
   switch(m)
     { case 1: return(PERIOD_M1);   case 2: return(PERIOD_M2);   case 3: return(PERIOD_M3);
       case 4: return(PERIOD_M4);   case 5: return(PERIOD_M5);   case 6: return(PERIOD_M6);
       case 10: return(PERIOD_M10); case 12: return(PERIOD_M12); case 15: return(PERIOD_M15);
       // sans ce case 20 la cellule tf20 retombait sur M1 et redonnait, au
       // trade pres, les chiffres du canal M1 : un doublon deguise en mesure
       case 20: return(PERIOD_M20); case 30: return(PERIOD_M30); case 60: return(PERIOD_H1);
       // 18 aout : 120 et 240 manquaient a leur tour et retombaient sur M1.
       case 120: return(PERIOD_H2); case 240: return(PERIOD_H4); }
   return(PERIOD_M1);
  }

//--- inclinaison du canal, en degres (voir InpPenteMaxDeg)
double PenteDeg()
  {
   double h = g_haut - g_bas;
   if(h <= 0.0) return(0.0);
   int np_ = (g_perCourante > 0 ? g_perCourante : InpCanalPeriode);
   return(MathArctan(g_penteBrute * (np_ - 1) / h) * 180.0 / M_PI);
  }
//--- true = cette entree est INTERDITE par l'inclinaison courante
bool PenteBloque(bool achat)
  {
   if(InpPenteMaxDeg <= 0.0) return(false);
   double d = PenteDeg();
   if(!achat && d >  InpPenteMaxDeg) return(true);   // canal qui monte -> pas de vente
   if( achat && d < -InpPenteMaxDeg) return(true);   // canal qui descend -> pas d'achat
   return(false);
  }

//--- angle de la JAUGE : regression independante, sert uniquement a choisir
//    la periode. Ne touche pas au canal de trading lui-meme.
double AngleJauge()
  {
   int n = (InpJaugePeriode > 5 ? InpJaugePeriode : 60);
   double c[];
   if(CopyClose(_Symbol, Tf(InpCanalTF), 0, n, c) != n) return(0.0);
   double sx=0, sy=0, sxx=0, sxy=0;
   for(int i=0; i<n; i++){ sx+=i; sy+=c[i]; sxx+=(double)i*i; sxy+=(double)i*c[i]; }
   double den = n*sxx - sx*sx;
   if(MathAbs(den) < 1e-12) return(0.0);
   double a = (n*sxy - sx*sy)/den;
   double b = (sy - a*sx)/n;
   double s2=0;
   for(int i=0; i<n; i++){ double e=c[i]-(a*i+b); s2+=e*e; }
   double sd = MathSqrt(s2/n);
   if(sd <= 0.0) return(0.0);
   return(MathArctan(a*(n-1)/(2.0*InpCanalDev*sd)) * 180.0 / M_PI);
  }

//--- periode a utiliser maintenant. InpBasculeSiPlat evite de changer le canal
//    sous des positions deja ouvertes : leur cible de sortie se deplacerait
//    brutalement, ce qui n'est pas ce qu'on veut mesurer.
int PeriodeCourante()
  {
   if(InpBasculeDeg <= 0.0) return(InpCanalPeriode);
   if(g_perCourante == 0) g_perCourante = InpCanalPeriode;
   if(InpBasculeSiPlat && PositionsTotal() > 0)
     {
      for(int i = PositionsTotal()-1; i >= 0; i--)
        {
         ulong t = PositionGetTicket(i);
         if(t == 0) continue;
         if(PositionGetInteger(POSITION_MAGIC) == InpMagic
            && PositionGetString(POSITION_SYMBOL) == _Symbol) return(g_perCourante);
        }
     }
   double d = AngleJauge();
   g_perCourante = (d >= InpBasculeDeg ? InpPeriodeRapide : InpPeriodeLente);
   return(g_perCourante);
  }

//--- canal + ATR sur la TF du canal
// Dessine le canal. Les lignes PLEINES sont les bornes du canal ; les lignes
// POINTILLEES sont les vrais niveaux de declenchement, a InpTolAtr * ATR en
// deca, car la touche est testee avec cette tolerance (toucheHaut/toucheBas).
//--- 12 decembre : une regression lineaire sur n bougies, pour le canal gardien.
//    Meme calcul que MajCanal, mais sans toucher aux globales du canal de trading.
bool Regression(ENUM_TIMEFRAMES tf, int n, double &a, double &b, double &sd)
  {
   if(n < 3) return(false);
   double c[];
   if(CopyClose(_Symbol, tf, 0, n, c) != n) return(false);
   double sx = 0, sy = 0, sxx = 0, sxy = 0;
   for(int i = 0; i < n; i++)
     { sx += i; sy += c[i]; sxx += (double)i * i; sxy += (double)i * c[i]; }
   double den = n * sxx - sx * sx;
   if(MathAbs(den) < 1e-12) return(false);
   a = (n * sxy - sx * sy) / den;
   b = (sy - a * sx) / n;
   double s2 = 0;
   for(int i = 0; i < n; i++) { double e = c[i] - (a * i + b); s2 += e * e; }
   sd = MathSqrt(s2 / n);
   return(sd > 0.0);
  }

//--- pose ou deplace une droite du canal
void Droite(string nom, datetime t1, double p1, datetime t2, double p2,
            color col, int sty, int lar, string info)
  {
   if(ObjectFind(0, nom) < 0)
     {
      ObjectCreate(0, nom, OBJ_TREND, 0, t1, p1, t2, p2);
      ObjectSetInteger(0, nom, OBJPROP_BACK, true);
      ObjectSetInteger(0, nom, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, nom, OBJPROP_HIDDEN, true);
      ObjectSetInteger(0, nom, OBJPROP_RAY_LEFT, false);
      ObjectSetInteger(0, nom, OBJPROP_RAY_RIGHT, true);
     }
   else
     {
      ObjectMove(0, nom, 0, t1, p1);
      ObjectMove(0, nom, 1, t2, p2);
     }
   ObjectSetInteger(0, nom, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nom, OBJPROP_STYLE, sty);
   ObjectSetInteger(0, nom, OBJPROP_WIDTH, lar);
   ObjectSetString(0, nom, OBJPROP_TOOLTIP, info);
  }

void DessineCanal()
  {
   if(!InpDessinCanal || MQLInfoInteger(MQL_OPTIMIZATION)) return;
   if(g_regSd <= 0.0 || g_regN < 2 || g_atr <= 0.0) return;
   ENUM_TIMEFRAMES tf = Tf(InpCanalTF);
   // c[0] est la bougie la PLUS ANCIENNE de la periode, c[n-1] la courante.
   datetime t1 = iTime(_Symbol, tf, g_regN - 1);   // debut de la regression
   datetime t2 = iTime(_Symbol, tf, 0);            // bougie courante
   if(t1 == 0 || t2 == 0 || t2 <= t1) return;

   double dev = InpCanalDev * g_regSd;
   double tol = InpTolAtr * g_atr;
   double m1  = g_regB;                            // mediane au debut
   double m2  = g_regA * (g_regN - 1) + g_regB;    // mediane maintenant

   //--- 12 decembre, demande du proprietaire : UNE SEULE couleur pour tout le
   // canal, donnee par le SENS de la regression. Vert des deux cotes et au
   // centre quand elle monte, rouge des deux cotes et au centre quand elle
   // descend. La pente brute suffit : c est elle qui definit le sens du canal.
   color coul = (g_regA >= 0.0) ? InpCoulHausse : InpCoulBaisse;
   string sens = (g_regA >= 0.0) ? "haussier" : "baissier";

   Droite("CSG_c_haut", t1, m1 + dev, t2, m2 + dev, coul, STYLE_SOLID, 2,
          "canal haut (" + sens + ")");
   Droite("CSG_c_med",  t1, m1,       t2, m2,       coul, STYLE_DASH,  1,
          "mediane de la regression (" + sens + ")");
   Droite("CSG_c_bas",  t1, m1 - dev, t2, m2 - dev, coul, STYLE_SOLID, 2,
          "canal bas (" + sens + ")");


   //--- LE PRIX REELLEMENT PAYE, demande du 12 decembre.
   // Le graphique dessine le BID. Or une VENTE s ouvre au bid mais se FERME a
   // l ask, et un ACHAT s ouvre a l ask mais se ferme au bid. Les deux
   // operations qui passent par l ask se declenchent donc quand le prix VISIBLE
   // est deja un ecart PLUS BAS que la ligne -- c est ce qui a fait croire le
   // 12 decembre a 15h35 que le robot ne fermait pas alors qu il lui manquait
   // 1,59 $. Ces trois pointilles montrent ou le bid doit arriver.
   double ecart = SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ecart < 0.0) ecart = 0.0;
   string se = DoubleToString(ecart, _Digits);

   Droite("CSG_c_dv", t1, m1 + dev - tol, t2, m2 + dev - tol, coul, STYLE_DOT, 1,
          "ouverture VENTE : le bid suffit, pas d ecart a payer");
   Droite("CSG_c_da", t1, m1 - dev + tol - ecart, t2, m2 - dev + tol - ecart,
          coul, STYLE_DOT, 1,
          "ouverture ACHAT : le bid doit descendre jusqu ici, l ask vaut +" + se);
   Droite("CSG_c_xv", t1, m1 - ecart, t2, m2 - ecart, coul, STYLE_DOT, 1,
          "fermeture VENTE a la mediane : le bid doit descendre jusqu ici, l ask vaut +" + se);

   //--- LE CANAL GARDIEN, periode reglable. Meme regression, plus longue, et une
   // couleur a lui pour qu on ne le confonde pas avec le canal de trading.
   if(InpCanal2Per > 2)
     {
      double a2, b2, sd2;
      if(Regression(tf, InpCanal2Per, a2, b2, sd2))
        {
         datetime g1 = iTime(_Symbol, tf, InpCanal2Per - 1);
         if(g1 > 0 && t2 > g1)
           {
            double d2 = InpCanal2Dev * sd2;
            double q1 = b2;
            double q2 = a2 * (InpCanal2Per - 1) + b2;
            string ig = "canal gardien, periode " + IntegerToString(InpCanal2Per);
            //--- 16 decembre : le proprietaire veut « juste le gardien toujours
            //    bleu ». Il l est deja, et sans condition -- InpCoulGardien est
            //    passee telle quelle, alors que le canal de TRADING, lui, bascule
            //    vert/rouge selon la pente. Le bleu est donc le seul repere qui ne
            //    change jamais. Je remets ses traits comme ils etaient : plein en
            //    haut et en bas, pointille au milieu, comme le canal de trading.
            Droite("CSG_c_g2h", g1, q1 + d2, t2, q2 + d2, InpCoulGardien, STYLE_SOLID, 1, ig + " (haut)");
            Droite("CSG_c_g2m", g1, q1,      t2, q2,      InpCoulGardien, STYLE_DOT,   1, ig + " (milieu)");
            Droite("CSG_c_g2b", g1, q1 - d2, t2, q2 - d2, InpCoulGardien, STYLE_SOLID, 1, ig + " (bas)");
           }
        }
     }
   else
     {
      ObjectDelete(0, "CSG_c_g2h");
      ObjectDelete(0, "CSG_c_g2m");
      ObjectDelete(0, "CSG_c_g2b");
     }
   ChartRedraw(0);
  }

bool MajCanal()
  {
   ENUM_TIMEFRAMES tf = Tf(InpCanalTF);
   int n = PeriodeCourante();
   double c[];
   if(CopyClose(_Symbol, tf, 0, n, c) != n) return(false);
   double sx = 0, sy = 0, sxx = 0, sxy = 0;
   for(int i = 0; i < n; i++)
     { sx += i; sy += c[i]; sxx += (double)i * i; sxy += (double)i * c[i]; }
   double den = n * sxx - sx * sx;
   if(MathAbs(den) < 1e-12) return(false);
   double a = (n * sxy - sx * sy) / den;
   double b = (sy - a * sx) / n;
   double s2 = 0;
   for(int i = 0; i < n; i++) { double e = c[i] - (a * i + b); s2 += e * e; }
   double sd = MathSqrt(s2 / n);
   if(sd <= 0.0) return(false);
   g_penteBrute = a;
   g_regA = a; g_regB = b; g_regSd = sd; g_regN = n;
   g_med  = a * (n - 1) + b;
   g_haut = g_med + InpCanalDev * sd;
   g_bas  = g_med - InpCanalDev * sd;
   MqlRates r[];
   int m = CopyRates(_Symbol, tf, 0, InpAtrLen + 2, r);
   if(m < InpAtrLen + 2) return(false);
   double s = 0;
   for(int i = m - InpAtrLen; i < m; i++)
      s += MathMax(r[i].high - r[i].low,
           MathMax(MathAbs(r[i].high - r[i-1].close), MathAbs(r[i].low - r[i-1].close)));
   g_atr = s / InpAtrLen;
   DessineCanal();
   return(g_atr > 0.0);
  }

//--- etat d'un sens : nombre, volume, prix moyen, net
void Cote(bool achat, int &n, double &vol, double &moy, double &net)
  {
   n = 0; vol = 0; moy = 0; net = 0;
   double pv = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      bool a = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      if(a != achat) continue;
      double v = PositionGetDouble(POSITION_VOLUME);
      n++; vol += v; pv += v * PositionGetDouble(POSITION_PRICE_OPEN);
      net += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
     }
   if(vol > 0) moy = pv / vol;
  }

double NetTotal()
  {
   double s = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      s += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
     }
   return(s);
  }

double LotNorme(double lot)
  {
   double mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(st <= 0.0) st = mn;
   lot = MathFloor(lot / st + 0.0000001) * st;
   if(lot < mn) lot = mn;
   if(lot > mx) lot = mx;
   return(lot);
  }

//--- encaisse le resultat REEL du dernier ordre de cloture passe par `trade`
void Encaisser()
  {
   ulong d = trade.ResultDeal();
   if(d == 0) return;
   if(!HistoryDealSelect(d))
     {
      // en backtest le deal peut ne pas etre encore dans le cache selectionne
      HistorySelect(TimeCurrent() - 86400, TimeCurrent() + 60);
      if(!HistoryDealSelect(d)) return;
     }
   g_paqPnl += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP)
             + HistoryDealGetDouble(d, DEAL_COMMISSION);
   g_paqVol += HistoryDealGetDouble(d, DEAL_VOLUME);
   g_paqNb++;
  }

void PaquetDebut() { g_paqPnl = 0.0; g_paqVol = 0.0; g_paqNb = 0; }

void PaquetFin(string type, bool achat)
  {
   if(g_paqNb == 0) return;
   if(InpTracePaquets)
      PrintFormat("PAQUET %s sens=%s n=%d vol=%.2f pnl=%.2f",
                  type, (achat ? "A" : "V"), g_paqNb, g_paqVol, g_paqPnl);
  }

//--- "23.6,38.2" -> tableau de doubles
int ListeFibo(double &out[])
  {
   ArrayResize(out, 0);
   string p[];
   int n = StringSplit(InpFiboNiveaux, ',', p);
   for(int i = 0; i < n; i++)
     {
      string s = p[i];
      StringTrimLeft(s); StringTrimRight(s);
      if(StringLen(s) == 0) continue;
      double v = StringToDouble(s);
      if(v <= 0.0 || v >= 100.0) continue;
      int k = ArraySize(out);
      ArrayResize(out, k + 1);
      out[k] = v;
     }
   return(ArraySize(out));
  }

//--- MODE B : premiere ligne de fibo du canal au-dela du prix, dans le sens
//    defensif. Les niveaux sont mesures sur la HAUTEUR du canal, 0 % = ligne
//    basse, 100 % = ligne haute. Pour une vente le stop se pose sur le premier
//    fibo AU-DESSUS du prix ; pour un achat, le premier EN DESSOUS.
bool PremierFibo(bool achat, double prix, double &niveau)
  {
   double f[];
   int n = ListeFibo(f);
   if(n == 0) return(false);
   double h = g_haut - g_bas;
   if(h <= 0.0) return(false);
   double best = 0.0; bool trouve = false;
   for(int i = 0; i < n; i++)
     {
      double y = g_bas + h * f[i] / 100.0;
      if(!achat && y > prix && (!trouve || y < best)) { best = y; trouve = true; }
      if(achat  && y < prix && (!trouve || y > best)) { best = y; trouve = true; }
     }
   if(!trouve) return(false);
   niveau = NormalizeDouble(best, _Digits);
   return(true);
  }

//--- pose un stop absolu sur tout ce qui reste d'un sens (mode B)
void StopSur(bool achat, double niveau)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if((PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) != achat) continue;
      trade.PositionModify(t, niveau, PositionGetDouble(POSITION_TP));
     }
  }

//--- "23.6,38.2" -> tableau trie croissant (liste du stop suiveur)
int ListeSL(double &out[])
  {
   ArrayResize(out, 0);
   string p[];
   int n = StringSplit(InpFiboSL, ',', p);
   for(int i = 0; i < n; i++)
     {
      string s = p[i];
      StringTrimLeft(s); StringTrimRight(s);
      if(StringLen(s) == 0) continue;
      double v = StringToDouble(s);
      if(v <= 0.0) continue;
      int k = ArraySize(out);
      ArrayResize(out, k + 1);
      out[k] = v;
     }
   ArraySort(out);
   return(ArraySize(out));
  }

//--- niveau du stop suiveur : InpReculFibo crans DERRIERE le prix, du cote
//    defensif. Tant que le prix n'a pas franchi assez de niveaux, le stop
//    reste a l'exterieur du canal, a l'ecart "extremite -> 1re fibo".
bool NiveauSLsuiveur(bool achat, double prix, double &niv)
  {
   double f[];
   int n = ListeSL(f);
   if(n == 0) return(false);
   double h = g_xh - g_xb;
   if(h <= 0.0) return(false);
   double p = 100.0 * (prix - g_xb) / h;
   int recul = MathMax(InpReculFibo, 1);
   int ri = MathMax(1, MathMin(InpSLinitFibo, n));   // rang du placement initial
   if(achat)
     {
      int k = -1;
      for(int i = n - 1; i >= 0; i--) if(f[i] < p) { k = i; break; }
      int c = k - (recul - 1);
      if(k < 0 || c < 0) { niv = g_xb - h * f[ri - 1] / 100.0; return(true); }
      niv = g_xb + h * f[c] / 100.0;
     }
   else
     {
      int k = -1;
      for(int i = 0; i < n; i++) if(f[i] > p) { k = i; break; }
      int c = k + (recul - 1);
      if(k < 0 || c > n - 1) { niv = g_xh + h * (100.0 - f[n - ri]) / 100.0; return(true); }
      niv = g_xb + h * f[c] / 100.0;
     }
   return(true);
  }

//--- SL DUR pose une seule fois, quand le cote vient de saturer.
//    On mesure l'ecart sur la hauteur du canal AU MOMENT de la saturation,
//    puis on le reporte au-dela du dernier renfort : c'est le point ou l'on
//    accepte d'avoir eu tort.
bool g_slSatPose[2] = {false, false};

void PoserSLsaturation(bool achat, double ask, double bid)
  {
   int idx = achat ? 0 : 1;
   if(g_slSatPose[idx]) return;
   double f[];
   int n = ListeSL(f);
   if(n == 0) return;
   int rang = MathMax(1, MathMin(InpSLsatFibo, n));
   double h = g_haut - g_bas;
   if(h <= 0.0) return;
   // 1re fibo depuis le haut = 78.6 -> ecart 21.4 % ; depuis le bas = 23.6 %
   double ecart = achat ? h * f[rang - 1] / 100.0
                        : h * (100.0 - f[n - rang]) / 100.0;
   double mini = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   double sp   = ask - bid;
   double plancher = MathMax(mini + sp, 2.0 * sp);
   if(ecart < plancher) ecart = plancher + _Point;
   double niv = achat ? NormalizeDouble(bid - ecart, _Digits)
                      : NormalizeDouble(ask + ecart, _Digits);
   int pose = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if((PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) != achat) continue;
      if(trade.PositionModify(tk, niv, PositionGetDouble(POSITION_TP))) pose++;
     }
   g_slSatPose[idx] = true;
   if(InpJournal)
      PrintFormat("SL SATURATION %s : %d position(s) bornees a %.2f (ecart %.2f)",
                  (achat ? "achat" : "vente"), pose, niv, ecart);
  }

//--- niveau du SL DUR pose a l'ouverture : l'ecart entre la ligne extreme et
//    la Nieme ligne de fibo, reporte VERS L'EXTERIEUR du canal.
double NiveauSLpose(bool achat, double ask, double bid)
  {
   double f[];
   int n = ListeSL(f);
   if(n == 0) return(0.0);
   int rg = MathMax(1, MathMin(InpSLposeInit, n));
   double h = g_haut - g_bas;
   if(h <= 0.0) return(0.0);
   double ecart = achat ? h * f[rg - 1] / 100.0
                        : h * (100.0 - f[n - rg]) / 100.0;
   double mini = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   double sp = ask - bid;
   double plancher = MathMax(mini + sp, 2.0 * sp);
   if(ecart < plancher) ecart = plancher + _Point;
   return(achat ? NormalizeDouble(g_bas - ecart, _Digits)
                : NormalizeDouble(g_haut + ecart, _Digits));
  }

//--- RATCHET : apres le partiel, si le prix a franchi la premiere fibo
//    au-dela de la mediane, on verrouille le runner sur la mediane du partiel.
void Ratchet(bool achat, double ask, double bid)
  {
   int s = achat ? 0 : 1;
   if(!g_partielPris[s] || g_medPartiel[s] <= 0.0) return;
   double f[];
   int n = ListeSL(f);
   if(n == 0) return;
   double h = g_xh - g_xb;
   if(h <= 0.0) return;
   double seuil = 0.0;
   if(achat) { for(int i = 0; i < n; i++) if(f[i] > 50.0) { seuil = g_xb + h*f[i]/100.0; break; } }
   else      { for(int i = n-1; i >= 0; i--) if(f[i] < 50.0) { seuil = g_xb + h*f[i]/100.0; break; } }
   if(seuil <= 0.0) return;
   bool franchi = achat ? (bid >= seuil) : (ask - EcartPrix() <= seuil);
   if(franchi) StopSur(achat, NormalizeDouble(g_medPartiel[s], _Digits));
  }

//--- TRAILING FIXE : le stop se cale a InpTrailPoints derriere le prix, dans
//    le sens defensif, et ne se desserre jamais.
//--- valeur d'un point pour UN lot, et distance-prix pour `usd` $ sur `vol` lots
double DollarParPoint()
  {
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(ts <= 0.0) return(0.0);
   return(tv / ts);
  }
double DistanceDollar(double usd, double vol)
  {
   double dpp = DollarParPoint();
   if(dpp <= 0.0 || vol <= 0.0) return(0.0);
   return(usd / (vol * dpp));
  }

//--- SL + TRAILING EN DOLLARS, POSITION PAR POSITION. Chaque position garde
//    son propre stop, calcule sur son propre volume. Ne recule jamais.
void GererDollarGrille(double ask, double bid)
  {
   if(InpSLdollar <= 0.0 && InpTrailDollar <= 0.0) return;
   double mini = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   double sp = ask - bid;
   double plancher = MathMax(mini + sp, 2.0 * sp) + _Point;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      bool   achat = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      double vol   = PositionGetDouble(POSITION_VOLUME);
      double ouv   = PositionGetDouble(POSITION_PRICE_OPEN);
      double sl    = PositionGetDouble(POSITION_SL);
      double prix  = achat ? bid : ask;
      double niv   = 0.0;

      if(InpSLdollar > 0.0)
        {
         double d = DistanceDollar(InpSLdollar, vol);
         if(d > 0.0) niv = achat ? (ouv - d) : (ouv + d);
        }
      if(InpTrailDollar > 0.0)
        {
         double d = DistanceDollar(InpTrailDollar, vol);
         if(d > 0.0)
           {
            double ns = achat ? (prix - d) : (prix + d);
            if(niv == 0.0) niv = ns;
            else if(achat ? (ns > niv) : (ns < niv)) niv = ns;
           }
        }
      if(niv <= 0.0) continue;
      if(achat  && niv > bid - plancher) niv = bid - plancher;
      if(!achat && niv < ask + plancher) niv = ask + plancher;
      niv = NormalizeDouble(niv, _Digits);
      if(sl > 0.0 && (achat ? (niv <= sl) : (niv >= sl))) continue;
      if(MathAbs(niv - sl) < _Point) continue;
      trade.PositionModify(t, niv, PositionGetDouble(POSITION_TP));
     }
  }

void TrailingFixe(double ask, double bid)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      bool achat = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      double niv = achat ? NormalizeDouble(bid - InpTrailPoints, _Digits)
                         : NormalizeDouble(ask + InpTrailPoints, _Digits);
      double sl = PositionGetDouble(POSITION_SL);
      bool mieux = achat ? (sl == 0.0 || niv > sl) : (sl == 0.0 || niv < sl);
      bool valide = achat ? (niv < bid) : (niv > ask);
      if(mieux && valide)
         trade.PositionModify(t, niv, PositionGetDouble(POSITION_TP));
     }
  }

//--- applique le stop suiveur a TOUTES les positions du magic
void AppliquerSLsuiveur(double ask, double bid)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      bool achat = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      double prix = achat ? bid : ask;
      double niv;
      if(!NiveauSLsuiveur(achat, prix, niv)) continue;
      niv = NormalizeDouble(niv, _Digits);
      double sl = PositionGetDouble(POSITION_SL);
      bool mieux = achat ? (sl == 0.0 || niv > sl) : (sl == 0.0 || niv < sl);
      bool valide = achat ? (niv < bid) : (niv > ask);
      if(mieux && valide)
         trade.PositionModify(t, niv, PositionGetDouble(POSITION_TP));
     }
  }

//--- MODE A : solde TOUT un cote d'un coup, sans runner
void FermerCote(bool achat)
  {
   for(int passe = 0; passe < 10; passe++)
     {
      int reste = 0;
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong t = PositionGetTicket(i);
         if(t == 0) continue;
         if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
         if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
         if((PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) != achat) continue;
         if(trade.PositionClose(t, InpSlippage)) Encaisser(); else reste++;
        }
      if(reste == 0) break;
     }
  }

//--- MODE B : la regle de Jeremy. On classe les positions du cote par volume
//    DECROISSANT. Rang 0 = la plus grosse -> 100 %. Rangs 1..InpBNbMoyennes =
//    les "moyennes" -> InpBPartMoyennes %. Tout le reste = les "petites" ->
//    100 %, fermees EN MEME TEMPS que la grosse.
void FermerModeB(bool achat)
  {
   ulong  tk[]; double vl[];
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if((PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) != achat) continue;
      ArrayResize(tk, n + 1); ArrayResize(vl, n + 1);
      tk[n] = t; vl[n] = PositionGetDouble(POSITION_VOLUME); n++;
     }
   if(n == 0) return;
   for(int i = 0; i < n - 1; i++)          // tri decroissant, n est petit
      for(int j = i + 1; j < n; j++)
         if(vl[j] > vl[i])
           { double v = vl[i]; vl[i] = vl[j]; vl[j] = v;
             ulong  u = tk[i]; tk[i] = tk[j]; tk[j] = u; }

   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(st <= 0.0) st = mn;
   int finMoy = MathMin(InpBNbMoyennes, n - 1);   // rangs 1..finMoy = moyennes
   for(int i = 0; i < n; i++)
     {
      bool moyenne = (i >= 1 && i <= finMoy);
      if(!moyenne)
        { if(trade.PositionClose(tk[i], InpSlippage)) Encaisser(); continue; }
      double part = MathFloor(vl[i] * InpBPartMoyennes / 100.0 / st) * st;
      if(part < mn)                          // trop petite pour etre coupee
         continue;                           // on la laisse courir entiere
      if(part >= vl[i])
        { if(trade.PositionClose(tk[i], InpSlippage)) Encaisser(); }
      else if(trade.PositionClosePartial(tk[i], part, InpSlippage)) Encaisser();
     }
  }

void ToutFermer(string raison)
  {
   for(int passe = 0; passe < 10; passe++)
     {
      int reste = 0;
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong t = PositionGetTicket(i);
         if(t == 0) continue;
         if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
         if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
         if(trade.PositionClose(t, InpSlippage)) Encaisser(); else reste++;
        }
      if(reste == 0) break;
     }
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong t = OrderGetTicket(i);
      if(t == 0) continue;
      if(OrderGetInteger(ORDER_MAGIC) != InpMagic) continue;
      if(OrderGetString(ORDER_SYMBOL) != _Symbol) continue;
      trade.OrderDelete(t);
     }
   g_partielPris[0] = false; g_partielPris[1] = false;
   g_beAttente[0] = false;    g_beAttente[1] = false;
   g_medPartiel[0]  = 0.0;   g_medPartiel[1]  = 0.0;
   g_vertPyr[0] = 0; g_vertPyr[1] = 0; g_vertClose[0] = 0; g_vertClose[1] = 0;
   g_dernierAjout[0] = 0.0;  g_dernierAjout[1] = 0.0;
   g_cycles++;
   if(InpJournal) PrintFormat("cycle %d solde (%s)", g_cycles, raison);
  }

//--- ferme une FRACTION du volume d'un sens, en soldant les positions
//    une a une puis en coupant partiellement la derniere
void FermerFraction(bool achat, double pct)
  {
   int n; double vol, moy, net;
   Cote(achat, n, vol, moy, net);
   if(vol <= 0.0) return;
   double cible = vol * pct / 100.0;
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(st <= 0.0) st = mn;
   double faits = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0 && faits < cible - st / 2.0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      bool a = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      if(a != achat) continue;
      double v = PositionGetDouble(POSITION_VOLUME);
      double reste = cible - faits;
      if(v <= reste + st / 2.0)
        { if(trade.PositionClose(t, InpSlippage)) { faits += v; Encaisser(); } }
      else
        {
         double part = MathFloor(reste / st) * st;
         if(part >= mn && part < v && trade.PositionClosePartial(t, part, InpSlippage))
           { faits += part; Encaisser(); }
         break;
        }
     }
  }

//+------------------------------------------------------------------+
//|  LE SEUIL DU SL PANIER, selon le nombre de crans ouverts.         |
//|                                                                   |
//|  Mode 0 : le montant fixe d avant, inchange.                      |
//|  Mode 1 : l idee du proprietaire. La course adverse permise part  |
//|  de InpStopCourse largeurs de canal au premier cran et se         |
//|  resserre de InpStopResserre a chaque cran supplementaire, sans   |
//|  jamais descendre sous InpStopPlancher largeur.                   |
//|                                                                   |
//|  Pourquoi la largeur du canal et pas un montant : c est la seule  |
//|  unite qui suit la volatilite. Un seuil en dollars absolus ne     |
//|  veut rien dire quand le volume va de 0,05 a 1,80 BTC -- mesure   |
//|  faite le 16 decembre : a 3000 $ il exigeait 4,9 largeurs de      |
//|  canal a plein panier, donc il ne se declenchait jamais.          |
//+------------------------------------------------------------------+
double SeuilPanier(int n, double vol)
  {
   if(InpStopMode == 0 || n <= 0 || vol <= 0.0)
      return InpStopPanierUSD;
   double larg = g_haut - g_bas;
   if(larg <= 0.0)
      return InpStopPanierUSD;                       // canal pas encore calcule
   double course = InpStopCourse * MathPow(InpStopResserre, n - 1);
   if(course < InpStopPlancher)
      course = InpStopPlancher;
   double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double size = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double parPoint = (size > 0.0 ? tick / size : 1.0);   // $ par unite de prix, par lot
   return course * larg * vol * parPoint;
  }

//--- stop au break-even sur ce qui reste d'un sens
void BreakEven(bool achat)
  {
   int n; double vol, moy, net;
   Cote(achat, n, vol, moy, net);
   if(n == 0 || moy <= 0.0) return;
   double plancher = achat ? moy + InpBEmargeAtr * g_atr : moy - InpBEmargeAtr * g_atr;
   double be = plancher;
   if(InpSLmiChemin && g_haut > g_bas)
     {
      //--- 11 decembre, 19h20 : la regle du proprietaire, dite mot pour mot --
      // "obligatoirement un SL se pose a la distance que represente la moitie de la
      // moitie de la largeur du canal". La moitie de la largeur est la distance du
      // milieu a une bande ; sa moitie est donc le QUART de la largeur, et c est
      // exactement le mi-chemin entree/mediane quand l entree est sur la bande.
      // Exprimee en geometrie du canal, cette distance ne depend plus de la derive
      // de l entree moyenne -- la derive est precisement ce qui faisait naitre le
      // stop derriere le marche les 11 decembre a 18:02 et a 19:14 (section 61).
      // Elle suit le canal, puisque g_haut et g_bas sont recalcules a chaque bougie.
      // 19 decembre, audit : le quart se calculait sur le canal VIVANT
      //    pendant que les sorties lisent la photo. Avec le gel actif le
      //    stop se serait deplace alors qu il doit « garder le SL initial ».
      double quart = (g_xh - g_xb) / 4.0;
      be = achat ? moy + quart : moy - quart;
     }
   be = NormalizeDouble(be, _Digits);

   //--- 11 decembre 2026 : CONSTAT EN DIRECT, 18:02:42 a 18:03:39.
   // Quand le partiel se fait a l equilibre -- le cas d une vente dont l entree
   // moyenne est SOUS la mediane, donc du mauvais cote -- le niveau calcule tombe
   // DERRIERE le marche : be = 46794.35 pour un ask de 46801.13. Le courtier le
   // refuse ([Invalid stops]) et la boucle le renvoyait a chaque tick, puisque
   // sl restait a 0 : 1436 refus en 58 secondes, cinq par tick, et le reste de
   // la grille sans aucun stop pendant tout ce temps.
   // Il n y a alors rien a proteger : le gain n existe pas encore. On attend que
   // le marche laisse la place, on le dit UNE fois, et on n envoie rien. Le SL
   // panier et le suiveur de canal restent les filets pendant l attente.
   double askBE = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bidBE = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double miniBE = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   double spBE  = askBE - bidBE;
   double margeBE = MathMax(miniBE + spBE, 2.0 * spBE);
   int    cote = (achat ? 0 : 1);
   bool   place = achat ? (be <= bidBE - margeBE) : (be >= askBE + margeBE);
   if(!place)
     {
      //--- 16 decembre 2026 : LE CORRECTIF, apres mesure.
      // Du 11 au 16 decembre : 88 refus et PAS UN SEUL stop pose. Verifie dans le
      // journal des trades : zero "accepted modify ... sl:" en six jours.
      // Et la marge qui refusait n etait meme pas celle du courtier --
      // margeBE valait 2 x spread dans les 88 cas, donc SYMBOL_TRADE_STOPS_LEVEL
      // est inferieur a un spread. C est MON propre garde-fou qui bloquait.
      // Fermer le cote etait alors un abandon deguise : le runner etait solde au
      // marche au lieu de courir jusqu a la ligne opposee.
      // On RABAT desormais le niveau sur le plus proche qui passe. Le stop est un
      // peu moins serre que le quart de canal, mais il EXISTE : la regle du
      // proprietaire, "obligatoirement un SL se pose", est enfin tenue.
      double rabat = NormalizeDouble(achat ? bidBE - margeBE : askBE + margeBE, _Digits);
      //--- il ne protege un gain que s il reste du bon cote de l entree moyenne.
      bool utile = achat ? (rabat > moy) : (rabat < moy);
      if(utile)
        {
         if(InpJournal)
            PrintFormat("SL RABATTU %s : quart de canal %.2f trop pres du marche (bid %.2f ask %.2f, marge %.2f) -- pose a %.2f, gain protege %.2f par lot",
                        (achat ? "achat" : "vente"), be, bidBE, askBE, margeBE, rabat,
                        (achat ? rabat - moy : moy - rabat));
         be    = rabat;
         place = true;
        }
      //--- "si le courtier refuse on ferme la position". On n en arrive la que si
      // MEME le niveau rabattu serait du mauvais cote de l entree moyenne : il n y
      // a alors aucun gain a proteger, seulement une perte a figer. On solde.
      else if(InpFermeSiSLrefuse)
        {
         PrintFormat("SL IMPOSSIBLE %s : meme rabattu a %.2f il est du mauvais cote de l entree moyenne %.2f (bid %.2f ask %.2f) -- FERMETURE du cote",
                     (achat ? "achat" : "vente"), rabat, moy, bidBE, askBE);
         FermerCote(achat);
         g_beAttente[cote] = false;
         return;
        }
      if(!place)
        {
         if(InpJournal && !g_beAttente[cote])
            PrintFormat("BE EN ATTENTE %s : niveau %.2f derriere le marche (bid %.2f ask %.2f, marge mini %.2f) -- aucun gain a proteger, rien envoye",
                        (achat ? "achat" : "vente"), be, bidBE, askBE, margeBE);
         g_beAttente[cote] = true;
         return;
        }
     }
   if(g_beAttente[cote] && InpJournal)
      PrintFormat("BE POSABLE %s : niveau %.2f (bid %.2f ask %.2f)",
                  (achat ? "achat" : "vente"), be, bidBE, askBE);
   g_beAttente[cote] = false;

   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      bool a = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      if(a != achat) continue;
      double sl = PositionGetDouble(POSITION_SL);
      // Le stop ne bouge que dans le BON sens, et seulement si le gain depasse
      // InpSLsuiviPasAtr * ATR : sans ce pas, un recalcul a chaque tick enverrait
      // des centaines de modifications par minute au courtier.
      double pas = (InpSLsuiviPasAtr > 0.0 ? InpSLsuiviPasAtr * g_atr : 0.0);
      if((a && (sl == 0.0 || be > sl + pas)) || (!a && (sl == 0.0 || be < sl - pas)))
         trade.PositionModify(t, be, PositionGetDouble(POSITION_TP));
     }
  }

//--- le declencheur de profit d'un cote : T1 = chaque position dans le vert,
//    T2 = seul le net du cote est positif.
bool DeclProfit(bool achat)
  {
   int n = 0;
   double net = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if((PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) != achat) continue;
      double p = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
      n++; net += p;
      if(InpDeclProfit == 1 && p <= 0.0) return(false);   // T1 : une seule rouge suffit
     }
   if(n == 0) return(false);
   return(InpDeclProfit == 1 ? true : net > 0.0);
  }

//+------------------------------------------------------------------+
//|  LE PANNEAU. Ecrit une ligne par objet OBJ_LABEL, prefixe CSG_p_,  |
//|  pour que OnDeinit les enleve sans toucher aux lignes du canal     |
//|  (prefixe CSG_c_). Aucun calcul propre : il recoit ce que OnTick   |
//|  a deja mesure, donc il ne peut pas afficher autre chose que ce    |
//|  que le robot utilise pour decider.                                |
//+------------------------------------------------------------------+
void Ligne(int i, string texte, color couleur)
  {
   string nom = "CSG_p_" + IntegerToString(i);
   if(ObjectFind(0, nom) < 0)
     {
      ObjectCreate(0, nom, OBJ_LABEL, 0, 0, 0);
      ObjectSetInteger(0, nom, OBJPROP_CORNER, CORNER_LEFT_UPPER);
      ObjectSetInteger(0, nom, OBJPROP_XDISTANCE, InpPanneauX);
      ObjectSetInteger(0, nom, OBJPROP_YDISTANCE, InpPanneauY + i * (InpPanneauTaille + 6));
      ObjectSetString(0, nom, OBJPROP_FONT, "Consolas");
      ObjectSetInteger(0, nom, OBJPROP_FONTSIZE, InpPanneauTaille);
      ObjectSetInteger(0, nom, OBJPROP_SELECTABLE, false);
      ObjectSetInteger(0, nom, OBJPROP_HIDDEN, true);
      ObjectSetInteger(0, nom, OBJPROP_BACK, false);
     }
   ObjectSetString(0, nom, OBJPROP_TEXT, texte);
   ObjectSetInteger(0, nom, OBJPROP_COLOR, couleur);
  }

string Dollars(double v)
  {
   return((v >= 0 ? "+" : "-") + DoubleToString(MathAbs(v), 2) + " $");
  }

void Panneau(double ask, double bid, int nA, int nV, double volA, double volV,
             double moyA, double moyV, double netA, double netV)
  {
   if(!InpPanneau) { ObjectsDeleteAll(0, "CSG_p_"); return; }

   //--- 16 decembre, demande du proprietaire, mot pour mot : « je veux pas voir
   //    csg btcusd canal m1 x80 ni le SL panier et la pause dans le petit tableau.
   //    je veux le petit tableau ecrit en jaune pour bien le voir. »
   //    Donc : pas d en-tete, aucune ligne de SL panier ni de pause, tout en jaune.
   color jaune = clrYellow;
   double net = netA + netV;
   int i = 0;

   Ligne(i++, StringFormat("  haut %s", DoubleToString(g_haut, _Digits)), jaune);
   Ligne(i++, StringFormat("  med  %s   <- cible du partiel", DoubleToString(g_med, _Digits)), jaune);
   Ligne(i++, StringFormat("  bas  %s", DoubleToString(g_bas, _Digits)), jaune);
   Ligne(i++, StringFormat("  spread %.2f $   ATR %.2f   tol %.2f",
         ask - bid, g_atr, InpTolAtr * g_atr), jaune);

   if(nA > 0)
      Ligne(i++, StringFormat("ACHATS  %d pos  %.2f lot  moy %s  net %s",
            nA, volA, DoubleToString(moyA, _Digits), Dollars(netA)), jaune);
   else
      Ligne(i++, "ACHATS  --", jaune);

   if(nV > 0)
      Ligne(i++, StringFormat("VENTES  %d pos  %.2f lot  moy %s  net %s",
            nV, volV, DoubleToString(moyV, _Digits), Dollars(netV)), jaune);
   else
      Ligne(i++, "VENTES  --", jaune);

   if(nA + nV > 0)
      Ligne(i++, StringFormat("PANIER  %d pos  %.2f lot  net %s",
            nA + nV, volA + volV, Dollars(net)), jaune);
   else
      Ligne(i++, "PANIER  a plat", jaune);

   // on efface les lignes d un affichage precedent plus long que celui-ci
   for(int k = i; k < 12; k++) ObjectDelete(0, "CSG_p_" + IntegerToString(k));
   ChartRedraw(0);
  }

void OnTick()
  {
   if(InpEquityStopUSD > 0.0 && AccountInfoDouble(ACCOUNT_EQUITY) <= InpEquityStopUSD)
     {
      if(!g_equityStopped)
        {
         ToutFermer("equity stop");
         g_equityStopped = true;
         PrintFormat("CANAL : arret equite %.2f <= %.2f", AccountInfoDouble(ACCOUNT_EQUITY), InpEquityStopUSD);
        }
      return;
     }
   if(g_equityStopped) return;
   if(!InpTradeEnabled) return;
   if(!MajCanal()) return;

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0.0 || bid <= 0.0) return;
   double tol = InpTolAtr * g_atr;

   int nA, nV; double volA, volV, moyA, moyV, netA, netV;
   Cote(true,  nA, volA, moyA, netA);
   Cote(false, nV, volV, moyV, netV);

   Panneau(ask, bid, nA, nV, volA, volV, moyA, moyV, netA, netV);

   // DEFAUT CORRIGE (2026-12-10, observe en direct par le proprietaire).
   // g_dernierAjout ne retombait a zero que dans ToutFermer() : cible
   // atteinte, coupe-circuit, verrou ou panier vert. Un cote vide par un
   // STOP gardait donc son prix de dernier engagement pour toujours, et
   // la condition d ecartement (InpEcartMinAtr) interdisait de rouvrir
   // tant que le prix n avait pas depasse ce vieux niveau de 0,5 ATR.
   // Mesure du 2026-12-10 : panier vendeur ouvert a 47673 puis 47700,74,
   // 80 % fermes a la mediane, runner solde par le SL a mi-chemin. La
   // memoire restait a 47700,74 et le robot a refuse toutes les touches
   // suivantes du haut du canal, le prix etant redescendu vers 47500.
   // InpSLmiChemin rend ce piege FREQUENT, puisqu il solde les runners
   // par stop au lieu de passer par ToutFermer.
   // Un cote sans aucune position n a pas de dernier engagement : on
   // remet son etat a neuf, comme le fait ToutFermer pour les deux.
   if(nA == 0 && g_dernierAjout[0] != 0.0)
     { g_dernierAjout[0] = 0.0; g_partielPris[0] = false; g_medPartiel[0] = 0.0;
       g_vertPyr[0] = 0; g_vertClose[0] = 0;
       if(InpJournal) Print("cote ACHAT vide : memoire d ecartement remise a zero"); }
   if(nV == 0 && g_dernierAjout[1] != 0.0)
     { g_dernierAjout[1] = 0.0; g_partielPris[1] = false; g_medPartiel[1] = 0.0;
       g_vertPyr[1] = 0; g_vertClose[1] = 0;
       if(InpJournal) Print("cote VENTE vide : memoire d ecartement remise a zero"); }

   //--- LE GEL. 19 decembre 2026, sa precision : « le canal doit ce figer
   //    SEULEMENT quand il change de cote ». Donc gf_* SUIT le canal vivant
   //    tant que le cote ne change pas, et s arrete de le suivre au moment du
   //    changement : la photo est celle d AVANT le retournement, pas celle de
   //    l instant du retournement -- sinon on figerait un canal deja retourne.
   //    Mesure du 19 decembre sur 1 008 397 bougies M1 : le cote change toutes
   //    les 76 minutes en mediane, et le seuil n y change presque rien (76 min
   //    a 0 degre, 86 min a 5), donc ce n est pas un tremblement de bruit.
   if(nA + nV == 0) { gf_actif = false; gf_sens = 0; }
   else
     {
      double pd = PenteDeg();
      int    cote = (pd > InpFigePenteMin) ? 1 : ((pd < -InpFigePenteMin) ? -1 : gf_sens);
      if(!InpFigeAuRetourne)
        {
         // l ancien comportement : photo au premier tick du cycle
         if(!gf_actif)
           { gf_actif = true; gf_haut = g_haut; gf_bas = g_bas; gf_med = g_med; }
        }
      else if(!gf_actif)
        {
         // 19 decembre, sa precision : « je veux juste qu on gelent quand des
         // positions sont ouverte PENDANT QUE LE PRIX EST HORS DU CANAL
         // haussier et que le canal change pour devenir baissier ». Sans cette
         // condition on figeait aussi un canal qui se retourne alors que le
         // prix est tranquillement au milieu -- la ou il n y a aucune sortie
         // injustifiee a empecher, et ou figer ne fait que priver la mediane
         // de suivre le prix quand il va dans le bon sens.
         bool hors = !InpFigeSiHors
                     || (nV > 0 && bid  > gf_haut)   // ventes ouvertes en haut
                     || (nA > 0 && ask  < gf_bas);   // achats ouverts en bas
         if(gf_sens != 0 && cote != 0 && cote != gf_sens && hors)
           {
            gf_actif = true;      // gf_* garde la photo d AVANT ce tick
            if(InpJournal)
               PrintFormat("GEL : le canal passe de %s a %s -- canal memorise haut=%.2f med=%.2f bas=%.2f",
                           gf_sens > 0 ? "haussier" : "baissier",
                           cote    > 0 ? "haussier" : "baissier",
                           gf_haut, gf_med, gf_bas);
           }
         else
           { gf_haut = g_haut; gf_bas = g_bas; gf_med = g_med; }
        }
      if(!gf_actif) gf_sens = cote;
     }
   bool fige = (InpCanalFige && gf_actif);
   g_xh = fige ? gf_haut : g_haut;
   g_xb = fige ? gf_bas  : g_bas;
   g_xm = fige ? gf_med  : g_med;

   // SUIVI DU SL A MI-CHEMIN (2026-12-10, demande du proprietaire).
   // BreakEven() n etait appele qu AU MOMENT du partiel : le stop etait pose
   // une fois contre la mediane de cet instant, puis ne bougeait plus, alors
   // que le canal continuait de se deplacer. On le recalcule donc a chaque
   // tick pour tout cote dont les 80 % sont deja pris. Le garde-fou de
   // BreakEven ne deplace le stop que dans le sens favorable, donc c est un
   // vrai suivi : il se resserre quand le canal va dans notre sens et reste
   // ou il est quand le canal revient contre nous.
   if(InpSLsuiviCanal && InpSLmiChemin)
     {
      if(nA > 0 && g_partielPris[0]) BreakEven(true);
      if(nV > 0 && g_partielPris[1]) BreakEven(false);
     }

   // --- suivi de l'episode : du premier ouvert au retour a plat
   int ntot = nA + nV;
   double netTot = netA + netV;
   if(ntot > 0)
     {
      if(!g_epActif)
        {
         g_epActif = true; g_epMaxA = 0; g_epMaxV = 0; g_epPire = 0.0;
         g_epEqDeb = AccountInfoDouble(ACCOUNT_EQUITY);
        }
      if(nA > g_epMaxA) g_epMaxA = nA;
      if(nV > g_epMaxV) g_epMaxV = nV;
      if(netTot < g_epPire) g_epPire = netTot;
     }
   else if(g_epActif)
     {
      g_epActif = false; g_epNum++;
      if(InpJournal)
         PrintFormat("EPISODE %d  maxA=%d  maxV=%d  plafond=%s  pireNet=%.2f  pirePctEq=%.3f",
                     g_epNum, g_epMaxA, g_epMaxV,
                     ((g_epMaxA >= InpMaxParSens || g_epMaxV >= InpMaxParSens) ? "OUI" : "non"),
                     g_epPire, (g_epEqDeb > 0 ? 100.0 * g_epPire / g_epEqDeb : 0.0));
     }

   // 0 ter. LE SL DUR DE SATURATION. On le pose au tick ou le cote atteint
   //        son plafond de renforts, et une seule fois par cycle.
   if(InpSLsatFibo > 0 && !InpSortieSimple)
     {
      if(nA == 0) g_slSatPose[0] = false;
      if(nV == 0) g_slSatPose[1] = false;
      if(nA >= InpMaxParSens) PoserSLsaturation(true,  ask, bid);
      if(nV >= InpMaxParSens) PoserSLsaturation(false, ask, bid);
     }

   // 0 bis A. SL + TRAILING EN DOLLARS, par position (18 aout, independant du
   //          reste : peut cohabiter avec le SL fibo si les deux sont actifs,
   //          mais dans les tests on desactive l'un ou l'autre pour comparer).
   if((InpSLdollar > 0.0 || InpTrailDollar > 0.0) && !InpSortieSimple && (nA + nV) > 0)
      GererDollarGrille(ask, bid);

   // 0 bis. LE STOP SUIVEUR, applique avant tout le reste : il borne chaque
   //        position par un stop qui se resserre de fibo en fibo.
   if(InpSLsuiveur && !InpSortieSimple && (nA + nV) > 0)
     {
      // AJOUT 1 : on n'arme qu'au premier des deux evenements — grille pleine,
      // ou cycle deja dans le vert. Sinon on borne pendant la construction.
      bool armeA = (!InpSLarmeProfit) || (nA >= InpMaxParSens) || (netA > 0.0);
      bool armeV = (!InpSLarmeProfit) || (nV >= InpMaxParSens) || (netV > 0.0);
      if(armeA || armeV) AppliquerSLsuiveur(ask, bid);
     }

   // 0 ter bis. LE TRAILING A DISTANCE FIXE
   if(InpTrailPoints > 0.0 && !InpSortieSimple && (nA + nV) > 0) TrailingFixe(ask, bid);

   // 0 quater. LA CIBLE PROPORTIONNELLE : des que le net vaut 1 $ par tranche
   //           de 0,01 lot engagee, on solde le panier entier.
   if(InpCibleParUnite > 0.0 && !InpSortieSimple && (nA + nV) > 0)
     {
      double volTot = volA + volV;
      double cible  = (volTot / 0.01) * InpCibleParUnite;
      if((netA + netV) >= cible)
        {
         PaquetDebut();
         ToutFermer("cible proportionnelle atteinte");
         PaquetFin("CIBLE", true);
         return;
        }
     }

   // 1. LE COUPE-CIRCUIT. Deux modes :
   //    - classique : des que le net tombe sous le seuil ;
   //    - conditionnel : seulement si la grille est PLEINE, ce qui laisse
   //      passer tous les cycles normaux et ne coupe que les accidents.
   //    Dans les deux cas, on observe ensuite un cooldown.
   if((InpStopPanierUSD > 0.0 || InpStopMode == 1) && (nA + nV) > 0)
     {
      double netTotal = netA + netV;
      bool pleine = (nA >= InpMaxParSens || nV >= InpMaxParSens);
      //--- le seuil depend maintenant du cote le PLUS charge : c est lui qui porte
      //    le risque, et c est sur lui que le proprietaire veut resserrer.
      int    nMax   = MathMax(nA, nV);
      double volMax = (nA >= nV ? volA : volV);
      double seuil  = SeuilPanier(nMax, volMax);
      if(seuil > 0.0 && netTotal <= -seuil && (!InpDeclSLmaxRenfort || pleine))
        {
         PaquetDebut();
         ToutFermer(pleine ? "coupe-circuit grille pleine" : "plancher de perte");
         PaquetFin("STOP", true);
         // on note ce declenchement, puis on ne compte que ceux qui tombent
         // dans la fenetre glissante -- les plus vieux sont oublies.
         int nsl = ArraySize(g_slDates);
         ArrayResize(g_slDates, nsl + 1);
         g_slDates[nsl] = TimeCurrent();
         int recents = 0;
         datetime limite = TimeCurrent() - (datetime)(InpFenetreSLh * 3600.0);
         for(int z = ArraySize(g_slDates) - 1; z >= 0; z--)
            if(g_slDates[z] >= limite) recents++;
         if(InpCooldownH > 0.0 && recents >= MathMax(InpSLavantPause, 1))
           {
            g_repriseApres = TimeCurrent() + (datetime)(InpCooldownH * 3600.0);
            if(InpJournal)
               PrintFormat("COUPE-CIRCUIT  net=%.2f  maxA=%d maxV=%d  (%d en %.1f h)  pause jusqu'a %s",
                           netTotal, nA, nV, recents, InpFenetreSLh, TimeToString(g_repriseApres));
           }
         return;
        }
     }

   // 1 ter. LE TEMOIN PASSIF (8 decembre 2026).
   //   Ajoute parce que le bras "temoin" de la section 29 du registre n etait
   //   PAS passif : avec InpModeSortie = 0 le code tombait dans le MODE C et
   //   executait l ancienne sortie mediane sans que personne l ait demande.
   //   Aucun reglage ne permettait de n avoir AUCUNE sortie. Desormais si.
   //   A InpSortieAucune = true, plus rien ne ferme une position en dehors du
   //   plancher de perte ci-dessus (InpStopPanierUSD) et des stops deja poses
   //   sur le serveur. Ni mediane, ni bordure, ni verrou, ni Ichimoku, ni
   //   "des que c est vert". C est le zero contre lequel toute sortie doit
   //   etre mesuree.
   //   ATTENTION, erreur commise et corrigee le jour meme : un `return`
   //   ici coupait AUSSI les entrees, qui sont traitees plus bas dans la
   //   meme fonction. Le bras temoin n ouvrait alors rien du tout et son
   //   rapport annonçait 0 transaction. Chaque sortie est donc gardee une
   //   a une ci-dessous, verrou compris, et les entrees restent intactes.

   // 2. SORTIES — trois mecaniques, selon InpModeSortie
   // 1 bis. LE VERROU PAR PALIERS, EN DOLLARS BRUTS (4 decembre 2026).
   //   Le profit du panier monte ; on retient un plancher qui ne redescend
   //   JAMAIS. A InpVerrouDeclUSD de sommet on garde InpVerrouPlancherUSD,
   //   puis chaque dollar suivant en verrouille InpVerrouPente. Avec
   //   300 / 100 / 0,75 : sommet 300 -> plancher 100, sommet 400 -> 175,
   //   sommet 500 -> 250. La respiration (sommet - plancher) passe donc de
   //   200 a 225 a 250 $ : elle s elargit, comme demande.
   // SECURITE DU PANIER RENFORCE (19 decembre 2026, demande du proprietaire) :
   //   « quand au moins 4 positions sont ouvertes et que le pnl du panier passe
   //   en profit, je veux un SL panier a -50 $ ».
   //   Elle s ARME quand les DEUX conditions sont vraies EN MEME TEMPS : au
   //   moins InpSafetyNbMin positions ouvertes ET net du panier > 0. Une fois
   //   armee elle le reste tant que le panier n est pas vide : sinon un renfort
   //   de plus, ou un aller-retour sous zero, la desarmerait au pire moment.
   //   Ensuite, si le net retombe a InpSafetyPlancherUSD, tout est ferme.
   //   Ce plancher est BIEN plus serre que InpStopPanierUSD : il ne le remplace
   //   pas, il se declenche AVANT lui, mais seulement sur un panier qui a deja
   //   ete vert avec au moins InpSafetyNbMin positions.
   if(nA + nV == 0) g_safetyArme = false;
   else if(InpSafetyNbMin > 0 && !InpSortieAucune)
     {
      if(!g_safetyArme && nA + nV >= InpSafetyNbMin && netTot > 0.0)
        {
         g_safetyArme = true;
         if(InpJournal)
            PrintFormat("SECURITE armee : %d positions, net %.2f $ -> plancher %.2f $",
                        nA + nV, netTot, InpSafetyPlancherUSD);
        }
      if(g_safetyArme && netTot <= InpSafetyPlancherUSD)
        {
         PaquetDebut();
         ToutFermer(StringFormat("securite %.2f $ (%d positions, plancher arme)",
                                 InpSafetyPlancherUSD, nA + nV));
         PaquetFin("SECURITE", true);
         g_safetyArme = false;
         g_picNet     = 0.0;
         return;
        }
     }
   if(nA + nV == 0) g_picNet = 0.0;
   else if(InpSortieSimple && InpVerrouDeclUSD > 0.0 && !InpSortieAucune)
     {
      if(netTot > g_picNet) g_picNet = netTot;
      if(g_picNet >= InpVerrouDeclUSD)
        {
         double verrou = InpVerrouPlancherUSD
                       + InpVerrouPente * (g_picNet - InpVerrouDeclUSD);
         if(netTot <= verrou)
           {
            PaquetDebut();
            ToutFermer(StringFormat("verrou %.2f $ (sommet %.2f $)", verrou, g_picNet));
            PaquetFin("VERROU", true);
            g_picNet = 0.0;
            return;
           }
        }
     }

   // 2 bis. LA SORTIE SIMPLE (4 decembre 2026) : UNE SEULE REGLE.
   //   100 % du cote est ferme quand le prix atteint la bordure OPPOSEE du
   //   canal, celle par laquelle on n est PAS entre. Rien d autre ne ferme :
   //   ni mediane, ni partiel, ni Ichimoku, ni "des que c est vert". Seuls
   //   subsistent le plancher de perte (InpStopPanierUSD) et le verrou.
   // SORTIE SIMPLE (5 decembre 2026) : deux etages, et rien d autre.
   //   1. a la MEDIANE du canal -> on solde InpSortiePartMed % et on remonte
   //      le stop du reste a l entree MOYENNE du panier (BreakEven).
   //   2. a la BORDURE OPPOSEE  -> on solde ce qui reste.
   // Le continue empeche les deux etages sur le meme tick : si le prix
   // traverse mediane et bordure d un coup, le reste part au tick suivant.
   // g_partielPris repasse a faux a chaque renfort, donc un panier renforce
   // rejoue son etage median sur sa nouvelle entree moyenne.
   if(InpSortieSimple && !InpSortieAucune)
     {
      for(int s = 0; s < 2; s++)
        {
         bool ach2 = (s == 0);
         if((ach2 ? nA : nV) <= 0) continue;
         bool med2 = ach2 ? (bid >= g_xm) : (ask - EcartPrix() <= g_xm);
         bool opp2 = ach2 ? (bid >= g_xh - tol) : (ask - EcartPrix() <= g_xb + tol);

         if(!g_partielPris[s] && med2 && InpSortiePartMed > 0.0)
           {
            PaquetDebut();
            FermerFraction(ach2, InpSortiePartMed);
            PaquetFin("MEDIANE", ach2);
            g_partielPris[s] = true;
            g_medPartiel[s]  = g_xm;
            BreakEven(ach2);            // stop du reste a l entree moyenne
            continue;
           }

         if(!opp2) continue;
         PaquetDebut();
         FermerFraction(ach2, 100.0);
         PaquetFin(g_partielPris[s] ? "RESTE_BORDURE" : "BORDURE_OPPOSEE", ach2);
         g_partielPris[s] = false;
         g_ichiEtage1[s]  = false;
        }
     }

   // L ANCIENNE MECANIQUE, INTACTE : elle n est simplement pas parcourue
   // quand InpSortieSimple est vrai. Rien n a ete supprime.
   if(!InpSortieSimple && !InpSortieAucune)
   for(int s = 0; s < 2; s++)
     {
      bool achat = (s == 0);
      int    nc   = achat ? nA : nV;
      double netc = achat ? netA : netV;
      if(nc <= 0) continue;
      if(InpRatchetMed) Ratchet(achat, ask, bid);

      //--- (18 aout) FERMETURE TOTALE DU PANIER des qu'il repasse positif.
      // "toutes les positions au vert" implique le net du cote positif : la
      // seule condition qui compte est donc netc>0 (elle couvre les deux cas
      // demandes -- tout vert, ou simplement le total qui repasse positif).
      // (19 aout) fermeture quand TOUTES les positions du cote sont vertes
      // EN MEME TEMPS. Plus strict que le net positif : avec la martingale, les
      // gros crans recents peuvent etre largement verts pendant que le 1er cran
      // est encore rouge. DeclProfit(InpDeclProfit=1) renvoie faux des qu'une
      // seule est rouge. Immediat, SANS les bougies de confirmation de
      // InpCloseVert -- cette confirmation rendait la sortie catastrophique
      // (-5 196 a 1 bougie sur l'ecran du 7-14 aout).
      if(InpFermTousVerts && DeclProfit(achat))
        {
         PaquetDebut();
         FermerFraction(achat, 100.0);
         PaquetFin("TOUS_VERTS", achat);
         g_partielPris[s] = false;
         g_ichiEtage1[s] = false;
         if(InpPauseVertMin > 0)
            g_repriseApres = TimeCurrent() + (datetime)(InpPauseVertMin * 60);
         continue;
        }

      if(InpFermSiPositif && netc > 0.0)
        {
         PaquetDebut();
         FermerFraction(achat, 100.0);
         PaquetFin("PANIER_POSITIF", achat);
         g_partielPris[s] = false;
         g_ichiEtage1[s] = false;
         continue;
        }

      //--- GROUPE B : sortie sur retour Tenkan / Kijun
      if(InpIchiSortie == 3)
        {
         // etage 1 : InpIchiPart % sur la TENKAN (buffer 0)
         if(!g_ichiEtage1[s] && RetourLigne(achat, 0, ask, bid) && (!InpIchiSiProfit || netc > 0.0))
           {
            PaquetDebut();
            FermerFraction(achat, InpIchiPart);
            PaquetFin("TENKAN_1", achat);
            g_ichiEtage1[s] = true;
            continue;
           }
         // etage 2 : le reliquat sur la KIJUN (buffer 1)
         if(g_ichiEtage1[s] && RetourLigne(achat, 1, ask, bid) && (!InpIchiSiProfit || netc > 0.0))
           {
            PaquetDebut();
            FermerFraction(achat, 100.0);
            PaquetFin("KIJUN_2", achat);
            g_ichiEtage1[s] = false; g_partielPris[s] = false;
            continue;
           }
        }
      else if(InpIchiSortie > 0 && RetourIchi(achat, ask, bid) && (!InpIchiSiProfit || netc > 0.0))
        {
         PaquetDebut();
         FermerFraction(achat, 100.0);
         PaquetFin(InpIchiSortie == 1 ? "TENKAN" : "KIJUN", achat);
         g_partielPris[s] = false;
         continue;
        }

      // "le prix est revenu a la mediane", et "il a atteint la ligne opposee"
      bool mediane = achat ? (bid >= g_xm) : (ask - EcartPrix() <= g_xm);
      bool oppose  = achat ? (bid >= g_xh - tol) : (ask - EcartPrix() <= g_xb + tol);

      //--- MODE A : rien ne se ferme tant que le panier n'est pas dans le vert.
      //    On ne solde pas un cote a perte parce que la mediane est montee le
      //    chercher : on attend qu'il vaille la cible, puis on prend TOUT.
      if(InpModeSortie == 1)
        {
         if(!mediane) continue;
         double juge = (InpNetGlobal ? (netA + netV) : netc);
         if(juge <= InpCibleNetPanierUSD) continue;
         PaquetDebut();
         if(InpNetGlobal) { FermerCote(true); FermerCote(false); }
         else               FermerCote(achat);
         PaquetFin("PANIER", achat);
         g_partielPris[s] = false;
         if(InpNetGlobal) break;      // les deux cotes sont soldes
         continue;
        }

      //--- MODE B : la grosse et les petites a 100 %, les moyennes a 80 %,
      //    puis le stop du reste sur la premiere ligne de fibo du canal.
      if(InpModeSortie == 2)
        {
         if(!g_partielPris[s] && mediane)
           {
            PaquetDebut();
            FermerModeB(achat);
            PaquetFin("MEDIANE_B", achat);
            g_partielPris[s] = true;
            double niv;
            if(PremierFibo(achat, achat ? bid : ask, niv)) StopSur(achat, niv);
            else if(InpBEapresPartiel)                     BreakEven(achat);
           }
         else if(g_partielPris[s] && oppose)
           {
            PaquetDebut();
            FermerFraction(achat, 100.0);
            PaquetFin("RUNNER", achat);
           }
         continue;
        }

      //--- GROUPE D : ne solder le 80 % QUE si le cote est dans le vert.
      //    Sinon on garde : le canal glissant finit souvent par revenir
      //    favorable. La perte reste bornee par le SL dur d'ouverture.
      if(InpMedSiProfit && mediane && netc <= 0.0) continue;

      //--- MODE C : la mecanique actuelle, inchangee (reference)
      if(!g_partielPris[s] && mediane)
        {
         PaquetDebut();
         FermerFraction(achat, InpPartMediane);
         PaquetFin("MEDIANE", achat);
         g_partielPris[s] = true;
         g_medPartiel[s] = g_xm;          // la mediane du moment, figee pour le ratchet
         if(InpBEapresPartiel) BreakEven(achat);
        }
      else if(g_partielPris[s] && oppose)
        {
         PaquetDebut();
         FermerFraction(achat, 100.0);
         PaquetFin("RUNNER", achat);
        }
     }

   // 3. ENTREES — rien tant que le cooldown court
   if(g_repriseApres > 0 && TimeCurrent() < g_repriseApres) return;
   // quota d'ajouts par bougie de la TF du canal
   datetime bt = iTime(_Symbol, Tf(InpCanalTF), 0);
   if(bt != g_bougie) { g_bougie = bt; g_entrees = 0; }
   if(g_entrees >= (InpEntreesParBougie > 0 ? InpEntreesParBougie : 1)) return;

   //--- SORTIE F3 et ENTREE E3 : tout se joue sur CLOTURE de bougie M1.
   if((InpCloseVert && !InpSortieSimple) || InpModeRenfort == 2)
     {
      datetime btv = iTime(_Symbol, PERIOD_M1, 0);
      if(btv != g_bougieM1)
        {
         g_bougieM1 = btv;
         for(int s = 0; s < 2; s++)
           {
            bool ach = (s == 0);
            int nc = ach ? nA : nV;
            if(nc <= 0) { g_vertPyr[s] = 0; g_vertClose[s] = 0; continue; }
            bool vert = DeclProfit(ach);
            g_vertPyr[s]   = vert ? g_vertPyr[s] + 1   : 0;
            g_vertClose[s] = vert ? g_vertClose[s] + 1 : 0;
            // F3 : le panier est confirme vert -> on solde TOUT
            if(InpCloseVert && !InpSortieSimple && g_vertClose[s] >= MathMax(InpCloseVertBougies, 1))
              {
               PaquetDebut();
               ToutFermer("panier vert confirme");
               PaquetFin("VERT", ach);
               g_vertPyr[0] = g_vertPyr[1] = 0;
               g_vertClose[0] = g_vertClose[1] = 0;
               return;
              }
            // E3 : on presse le gagnant — tous les crans restants d'un coup
            if(InpModeRenfort == 2 && nc < InpMaxParSens && !PenteBloque(ach)
               && g_vertPyr[s] >= MathMax(InpBougiesConfirm, 1))
              {
               for(int k = nc; k < InpMaxParSens; k++)
                 {
                  double lp = LotNorme((InpLotBase + InpLotIncrement * k) * MathPow(InpLotMult, (double)k));
                  double sp2 = (InpSLposeInit > 0 ? NiveauSLpose(ach, ask, bid) : 0.0);
                  bool okp = ach ? trade.Buy(lp, _Symbol, 0.0, sp2, 0.0, "CSG A" + IntegerToString(k + 1))
                                 : trade.Sell(lp, _Symbol, 0.0, sp2, 0.0, "CSG V" + IntegerToString(k + 1));
                  if(!okp) break;
                  g_dernierAjout[s] = ach ? ask : bid;
                 }
               g_vertPyr[s] = 0;
              }
           }
        }
     }

   //--- MODE 1 : les renforts se posent sur CLOTURE de bougie M1 au-dela du
   //    dernier engagement. Un seul par bougie, par construction.
   if(InpModeRenfort == 1)
     {
      datetime bt1 = iTime(_Symbol, PERIOD_M1, 0);
      if(bt1 != g_bougieM1)
        {
         g_bougieM1 = bt1;
         double cl[];
         if(CopyClose(_Symbol, PERIOD_M1, 1, 1, cl) == 1)
           {
            if(nV > 0 && nV < InpMaxParSens && !PenteBloque(false) && g_dernierAjout[1] > 0.0
               && cl[0] > g_dernierAjout[1])
              {
               double lv = LotNorme((InpLotBase + InpLotIncrement * nV) * MathPow(InpLotMult, (double)nV));
               double sv = (InpSLposeInit > 0 ? NiveauSLpose(false, ask, bid) : 0.0);
               if(trade.Sell(lv, _Symbol, 0.0, sv, 0.0, "CSG V" + IntegerToString(nV + 1)))
                 { g_dernierAjout[1] = bid; g_partielPris[1] = false; }
              }
            if(nA > 0 && nA < InpMaxParSens && !PenteBloque(true) && g_dernierAjout[0] > 0.0
               && cl[0] < g_dernierAjout[0])
              {
               double la = LotNorme((InpLotBase + InpLotIncrement * nA) * MathPow(InpLotMult, (double)nA));
               double sa = (InpSLposeInit > 0 ? NiveauSLpose(true, ask, bid) : 0.0);
               if(trade.Buy(la, _Symbol, 0.0, sa, 0.0, "CSG A" + IntegerToString(nA + 1)))
                 { g_dernierAjout[0] = ask; g_partielPris[0] = false; }
              }
           }
        }
     }

   // 19 decembre 2026, ce qu il a vu en direct : « l ea ouvre des short car le
   // prix est au top du canal haussier mais ensuite avant que le prix touche le
   // milieu ou le SL panier, le canal bougent et devient baissier (donc le prix
   // est deja pratiquement au bas du canal) et l ea ferme le tout meme en
   // perte. je ne veux pas sa. »
   //
   // Rien ne ferme « sur retournement » : la cause est que les NIVEAUX de
   // sortie sont recalcules a chaque tick sur le canal courant. Le prix n a pas
   // besoin de descendre, c est la bordure qui monte jusqu a lui. Le gel
   // (InpCanalFige) photographie le canal au premier tick du cycle et les
   // sorties l utilisent deja via g_xh / g_xb / g_xm -- mais les ENTREES, elles,
   // lisaient encore le canal vivant. Les deux lisent desormais la photo, donc
   // « on continue le trade comme si le canal etait encore le meme ». Quand le
   // gel est inactif, g_xh vaut g_haut : le comportement reste identique.
   bool toucheHaut = (bid >= g_xh - tol);
   bool toucheBas  = (ask - EcartPrix() <= g_xb  + tol);

   //--- DIAGNOSTIC (11 decembre) : le proprietaire constate que le prix touche la
   //    ligne basse sans qu un achat parte. Le graphique dessine le BID, mais la
   //    touche acheteuse est testee sur l ASK, donc le BID doit descendre un ecart
   //    complet SOUS la ligne visible. Cette ligne, une par bougie du canal,
   //    donne les nombres pour le prouver ou le refuter. Elle n agit sur rien.
   if(InpJournal)
     {
      static datetime derDiag = 0;
      datetime bDiag = iTime(_Symbol, Tf(InpCanalTF), 0);
      if(bDiag != derDiag)
        {
         derDiag = bDiag;
         double ecDiag = ask - bid;
         PrintFormat("TOUCHE bas=%s haut=%s | bid=%.2f ask=%.2f ecart=%.2f | "
                     "canal bas=%.2f med=%.2f haut=%.2f | tol=%.2f (%.2f x ATR %.2f) | "
                     "bid-bas=%+.2f marge achat=%+.2f | nA=%d nV=%d",
                     toucheBas ? "OUI" : "non", toucheHaut ? "OUI" : "non",
                     bid, ask, ecDiag, g_bas, g_med, g_haut,
                     tol, InpTolAtr, g_atr,
                     bid - g_bas, (g_bas + tol) - ask, nA, nV);
        }
     }

   // vente sur la ligne haute (en mode 1, la touche n'ouvre que le PREMIER cran)
   // 19 decembre 2026, sa precision : « si il ouvre des short en haut du canal
   // quand le prix touche le bas on close les short et ensuite on ouvre des
   // long ». La fermeture a la bordure opposee solde bien 100 % du cote
   // (FermerFraction(ach2, 100.0)), mais nA et nV ont ete comptes TOUT EN HAUT
   // de la fonction : apres cette fermeture ils sont perimes, et le garde
   // lirait encore l ancien compte, donc il refuserait l entree inverse au
   // meme tick. On recompte ici, et seulement quand le garde est actif, pour
   // que le comportement d origine reste identique au centime quand il ne
   // l est pas.
   int nAg = nA, nVg = nV;
   if(InpSensUnique)
     {
      int    nx; double vx, mx, px;
      Cote(true,  nx, vx, mx, px); nAg = nx;
      Cote(false, nx, vx, mx, px); nVg = nx;
     }

   if(toucheHaut && (!InpSensUnique || nAg == 0) && !PenteBloque(false) && (InpModeRenfort == 0 ? nV < InpMaxParSens : nV == 0))
     {
      if(g_dernierAjout[1] == 0.0 || (bid - g_dernierAjout[1]) >= InpEcartMinAtr * g_atr)
        {
         double lot = LotNorme((InpLotBase + InpLotIncrement * nV) * MathPow(InpLotMult, (double)nV));
         double sl0 = (InpSLposeInit > 0 ? NiveauSLpose(false, ask, bid) : 0.0);
         if(trade.Sell(lot, _Symbol, 0.0, sl0, 0.0, "CSG V" + IntegerToString(nV + 1)))
           { g_dernierAjout[1] = bid; g_partielPris[1] = false; g_entrees++; }
        }
     }
   // achat sur la ligne basse (idem)
   if(toucheBas && (!InpSensUnique || nVg == 0) && !PenteBloque(true) && (InpModeRenfort == 0 ? nA < InpMaxParSens : nA == 0))
     {
      if(g_dernierAjout[0] == 0.0 || (g_dernierAjout[0] - ask) >= InpEcartMinAtr * g_atr)
        {
         double lot = LotNorme((InpLotBase + InpLotIncrement * nA) * MathPow(InpLotMult, (double)nA));
         double sl0 = (InpSLposeInit > 0 ? NiveauSLpose(true, ask, bid) : 0.0);
         if(trade.Buy(lot, _Symbol, 0.0, sl0, 0.0, "CSG A" + IntegerToString(nA + 1)))
           { g_dernierAjout[0] = ask; g_partielPris[0] = false; g_entrees++; }
        }
     }
  }
//+------------------------------------------------------------------+
