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
//|  V2G (11 decembre 2026) = V2 + CINQ GARDE-FOUS DES RENFORTS,     |
//|  tous DESACTIVES par defaut : sans eux, la V2G fait EXACTEMENT   |
//|  ce que fait la V2 (memes 64 reglages, memes ordres).            |
//|   1. multiplicateur de lot adaptatif selon l'ATR                 |
//|   2. nombre de renforts limite selon la volatilite               |
//|   3. filtre Ichimoku M5 : pas de renfort contre une tendance     |
//|      forte                                                       |
//|   4. plafond d'exposition totale (lots)                          |
//|   5. arret d'urgence sur drawdown d'equity                       |
//|   6. verrou de bascule : le canal passe de baissier a haussier   |
//|      -> achats seulement pendant 1 h (et l'inverse)              |
//|   7. multiplicateur variable selon le drawdown d'equity           |
//|   8. lots FIXES par cran (liste), au lieu de la formule          |
//|   9. detecteur de mouvement fort : AUCUNE entree pendant 30 min  |
//|  10. canal de la TF superieure (M3/M5) : sortie et bordure       |
//|  11. journee deja trop grande, 12. spread qui s'elargit, 13. ADX |
//|  14. canal GARDIEN : meme TF, periode plus longue ; prix dehors  |
//|  15. SL panier PROPORTIONNEL aux lots reellement ouverts         |
//|      = aucune entree ni renfort                                  |
//|  Ces garde-fous REDUISENT le risque ; ils ne creent pas          |
//|  d'avantage (registre, sections 24 et 25 : la grille perd).      |
//+------------------------------------------------------------------+
#property copyright "recherche EA"
#property version   "1.10"
#property strict
#include <Trade/Trade.mqh>

input group "General"
input long   InpMagic          = 970610;   // V2G : distinct de la V2 (970600)
input int    InpSlippage       = 100;

input group "Canal de regression"
input int    InpCanalTF        = 1;      // TF du canal, en MINUTES
input int    InpCanalPeriode   = 120;    // barres de la regression
input double InpCanalDev       = 2.0;    // demi-largeur, en ecarts-types
input double InpTolAtr         = 0.15;   // tolerance de "touche", en ATR de la TF du canal
//--- Le graphique dessine le BID. Or les tests du cote VENDEUR sont faits sur
//    l ASK, qui vaut bid + ecart (17 $ sur BTCUSD chez PUPrime). Un achat a la
//    ligne basse exige donc que le BID descende un ecart complet SOUS la ligne
//    visible, et une sortie vendeuse a la mediane exige un ecart de plus. Les
//    ventes partent a l heure, les achats partent tard : une asymetrie de 17 $,
//    constatee en direct le 11 decembre.
//    A true, chaque test est ramene sur le BID -- le prix que tu vois. Toucher
//    une ligne, meme a peine, suffit alors a entrer, et toucher la mediane
//    suffit a fermer, des deux cotes.
input bool   InpTolEcart        = false;  // absorber l ecart : tout tester sur le BID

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

//--- ENTRER HORS DU CANAL (18 decembre, demande du proprietaire). Au lieu
//    d'entrer AU CONTACT d'une ligne externe, on attend que le prix SORTE du
//    canal et s'en ecarte de InpEntreeHorsPct % de la LARGEUR du canal.
//    0 = la mecanique actuelle, l'entree au contact.
//    Mesure du 18 decembre sur les 7 113 bougies de la semaine 11-18 decembre :
//    la largeur mediane du canal M1 x80 dev 2.0 vaut 8,56 ATR (355 points), donc
//      10 %  = 0,86 ATR =  36 points
//      25 %  = 2,14 ATR =  89 points  <- la ou le 6e renfort se poserait
//      50 %  = 4,28 ATR = 178 points  <- « la moitie de la distance du canal »
//    Le proprietaire a decrit ces deux dernieres comme la meme chose ; elles ne
//    le sont pas, d'ou les deux niveaux.
input double InpEntreeHorsPct = 0.0;   // % de la largeur du canal AU-DELA de la bordure
//--- TP et SL en % de la LARGEUR du canal, pour la version a UNE position.
//    En pourcentage et non en dollars : un seuil en dollars absolus ne veut plus
//    rien dire des que la taille change (le piege trouve le 11 decembre).
//    0 = aucun.
input double InpTPpct         = 0.0;   // take profit, en % de la largeur du canal
input double InpSLpct         = 0.0;   // stop loss, en % de la largeur du canal

// --- 18 decembre : divergences RSI / WaveTrend (le coeur du VuManChu Cypher B).
//     Le proprietaire veut entrer sur une divergence, cachee comprise, quand le
//     prix touche la bordure du canal ou en est sorti. La sortie hors canal est
//     deja reglee par InpEntreeHorsPct ; ces entrees-ci ne font qu AJOUTER la
//     condition de divergence par-dessus la touche.
input bool   InpDivActive  = false;  // exiger une divergence pour entrer
input int    InpDivOsc     = 0;      // 0 = WaveTrend (Cypher B), 1 = RSI
input bool   InpDivCachee  = true;   // accepter aussi les divergences CACHEES
input bool   InpDivReguli  = true;   // accepter les divergences regulieres
input int    InpDivLook    = 60;     // bougies examinees pour les pivots
input int    InpDivFractal = 2;      // bougies de chaque cote d un pivot
input int    InpWtCanal    = 9;      // WaveTrend : longueur du canal (n1)
input int    InpWtMoyenne  = 12;     // WaveTrend : longueur de la moyenne (n2)
input int    InpDivRsiPer  = 14;     // RSI : periode

// --- 18 decembre : entrer a la RE-INTEGRATION du canal.
//     Sa demande : « une version qui attend une sortie du canal, re integration
//     pour prendre position ». Le prix doit d abord SORTIR de la bordure d au
//     moins InpReintegrPct % de la largeur, puis REVENIR dedans dans un delai
//     de InpReintegrMax bougies. Sorti par le HAUT puis revenu -> on vend ;
//     sorti par le BAS puis revenu -> on achete. La cassure ratee, autrement dit.
//     Sa gestion de sortie ne change pas : 80 % a la mediane, SL a mi-chemin
//     entre l entree moyenne et la mediane, les 20 % restants a la bordure
//     opposee -- c est deja ce que font InpSortiePartMed, InpSLmiChemin et la
//     boucle de sortie simple.
input bool   InpReintegr    = false;  // entrer a la re-integration du canal
input double InpReintegrPct = 25.0;   // % de la largeur a depasser pour armer
input int    InpReintegrMax = 30;     // bougies max entre la sortie et le retour

//--- SL DE PANIER VERT (18 decembre, demande du proprietaire). Au lieu de FERMER
//    le cote des que son net passe en profit (InpFermSiPositif, refute : sommet
//    divise par 7), on POSE un stop et on laisse courir.
//    La valeur est la FRACTION du chemin entre l'entree moyenne et la mediane du
//    canal ou le stop se pose. Le stop habituel (BreakEven) est a 50 % de ce
//    chemin -- « la moitie de la moitie de la largeur du canal ».
//    Il a demande « environ la moitie de la distance ou il se pose
//    habituellement », ce qui se lit de deux facons :
//      25 % = la moitie de la distance mesuree depuis l'ENTREE -> stop plus LOIN
//             du prix, moins de profit protege, plus de place pour courir
//      75 % = la moitie de la distance qui RESTE jusqu'a la mediane -> stop plus
//             PRES du prix, plus de profit protege
//    Les deux sont defendables, donc les deux sont mesurees, avec 50 % en temoin.
//    0 = eteint.
input double InpSLvertPct     = 0.0;   // fraction du chemin entree->mediane, 0 = eteint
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
input bool   InpSLsuiviCanal = true;   // SL a mi-chemin : le recalculer a chaque tick pour suivre le canal
input double InpSLsuiviPasAtr= 0.05;   // pas mini avant de redeplacer le SL, en ATR (evite le mitraillage)
input bool   InpFermeSiSLrefuse = false; //    si meme le SL rabattu est impossible : fermer le cote
input bool   InpSLmiChemin   = true;   // SL des runners a MI-CHEMIN entre l entree moyenne et la mediane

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
input bool   InpCanalFige    = true;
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

//============ GARDE-FOUS DES RENFORTS (11 decembre 2026) ===================
// Volatilite = ATR(InpAtrLen) / ATR de reference (moyenne des vrais ecarts
// sur InpVolRefBars bougies), sur la TF du canal, bougies FERMEES, recalcule
// une fois par bougie. 1,0 = volatilite habituelle ; 2,0 = deux fois plus
// agite que d'habitude. Les garde-fous 1 et 2 ne font RIEN sous 1,0 : ils ne
// rendent jamais la grille plus agressive que vos reglages.
input group "GARDE-FOUS DES RENFORTS (V2G)"
input bool   InpMultAdaptAtr   = false;  // 1. multiplicateur adaptatif : mult = 1 + (InpLotMult - 1) / volatilite
input int    InpVolRefBars     = 500;    //    bougies de l'ATR de reference (TF du canal)
input double InpMultMin        = 1.0;    //    plancher du multiplicateur adapte
input bool   InpRenfortsVol    = false;  // 2. positions max par sens = InpMaxParSens / volatilite
input int    InpRenfortsMin    = 2;      //    jamais moins de N positions par sens
input bool   InpIchiFiltre     = false;  // 3. pas de renfort contre une tendance forte (Ichimoku 9/26/52)
input int    InpIchiFiltreTF   = 5;      //    TF du filtre, en minutes (5 = M5)
input bool   InpIchiFiltre1re  = false;  //    le filtre bloque aussi la PREMIERE position
input double InpExpoMaxLots    = 0.0;    // 4. plafond d'exposition : lots totaux achats + ventes (0 = inactif)
input double InpDDUrgencePct   = 0.0;    // 5. arret d'urgence : drawdown d'equity depuis le sommet, en % (0 = inactif)
input bool   InpDDReprise      = false;  //    true UNE fois pour relancer apres un arret d'urgence
// 6. VERROU DE BASCULE. Sens du canal = signe de son inclinaison (meme mesure
// que InpPenteMaxDeg), relu une fois par bougie de la TF du canal. Haussier
// au-dessus de +InpVerrouSeuilDeg, baissier sous -InpVerrouSeuilDeg ; entre
// les deux le sens ne change pas (evite les bascules sur place a pente nulle).
// Baissier -> haussier : seuls les ACHATS peuvent s'ouvrir pendant
// InpVerrouHeures. Haussier -> baissier : seules les VENTES. Les positions deja
// ouvertes continuent d'etre gerees normalement.
input bool   InpVerrouBascule  = false;  // 6. verrou de bascule du canal
input double InpVerrouHeures   = 1.0;    //    duree du verrou, en heures
input double InpVerrouSeuilDeg = 0.0;    //    zone morte autour de 0, en degres

//--- 9. GARDE-FOU DE PIC (11 decembre 2026, idee du proprietaire).
//    La section 53 a mesure, sur 190 506 bougies M1 et avec temoin par
//    decalage circulaire, qu apres une bougie dont l etendue depasse trois
//    fois la moyenne des cinquante precedentes :
//      - la probabilite d une expansion de volatilite est multipliee par 12,2
//      - celle d une course de plus de 2,5 ecarts-type par 3,5
//    Ce drapeau ne se leve que 2,1 % du temps, donc s abstenir dessus coute
//    presque aucune occasion. Il bloque TOUTE entree -- premier cran comme
//    renfort -- pendant InpPicPauseMin minutes.
//    ATTENTION : la section 53 etablit que la SUITE est plus grande, PAS que
//    le panier aurait perdu. Ce garde-fou est donc une HYPOTHESE a mesurer,
//    pas un resultat. Eteint par defaut.
input double InpPicAtrMult      = 0.0;   // 9. pic : etendue / moyenne 50 qui bloque (0 = inactif)
input int    InpPicPauseMin     = 30;    //    duree du blocage, en minutes
input int    InpPicRefBars      = 50;    //    bougies de reference pour la moyenne
// 7. MULTIPLICATEUR SELON LE DRAWDOWN. Drawdown d'equity depuis le sommet :
// a 0 % le multiplicateur vaut InpLotMult ; il baisse en ligne droite et vaut
// 1,0 (lots sans effet de levier) a InpMultDDPct % et au-dela. Se combine avec
// le 1 : on garde le plus PETIT des deux multiplicateurs.
input bool   InpMultDD         = false;  // 7. multiplicateur variable selon le drawdown
input double InpMultDDPct      = 10.0;   //    drawdown (%) ou le multiplicateur tombe a 1,0
// 8. LOTS FIXES PAR CRAN. Liste separee par des virgules, ex. "0.01,0.05,0.1,0.3,0.6,1" :
// 1re position 0,01, 1er renfort 0,05, etc. Vide = la formule de la V2
// (InpLotBase, InpLotIncrement, InpLotMult). Quand la liste est remplie, le
// multiplicateur (et donc les garde-fous 1 et 7) n'a plus d'effet ; au-dela du
// dernier cran on reprend le dernier lot. Regler InpMaxParSens = nombre de lots.
input string InpLotsFixes      = "";     // 8. lots fixes par cran (vide = formule)
// 9. DETECTEUR DE MOUVEMENT FORT. Relu a chaque bougie M1 FERMEE. Si un des
// detecteurs actifs se declenche : AUCUNE nouvelle position (ni 1re, ni
// renfort) pendant InpFortMinutes ; un nouveau declenchement prolonge la
// pause. Les positions ouvertes restent gerees normalement.
//  a. IMPULSION (mouvement en cours) : le prix a bouge d'au moins
//     InpFortImpulsAtr fois l'ATR M1 habituel en InpFortImpulsBars minutes.
//  b. VOLUME (mouvement en cours ou qui demarre) : la derniere bougie M1 a
//     au moins InpFortVolumeX fois le volume de ticks habituel.
//  c. COMPRESSION (mouvement sur le point d'arriver) : la largeur des
//     bandes de Bollinger M5 (20, 2) est parmi les InpFortCompPct % les plus
//     etroites des InpFortCompBars dernieres bougies M5. Un marche tres
//     comprime finit en general par une cassure ; c'est le detecteur le plus
//     discutable pour une grille, qui gagne justement dans le calme.
// "Habituel" = moyenne des InpFortRefBars bougies M1 AVANT la fenetre jugee,
// pour que le mouvement ne gonfle pas sa propre reference.
// Les annonces economiques ne sont pas couvertes : le calendrier MT5 n'existe
// pas dans le testeur.
input bool   InpFortImpuls     = false;  // 9a. impulsion en cours
input int    InpFortImpulsBars = 5;      //     fenetre, en bougies M1
input double InpFortImpulsAtr  = 3.0;    //     deplacement mini, en ATR M1 habituel
input bool   InpFortVolume     = false;  // 9b. explosion du volume de ticks
input double InpFortVolumeX    = 3.0;    //     multiple du volume M1 habituel
input bool   InpFortCompression= false;  // 9c. compression Bollinger M5 (cassure probable)
input int    InpFortCompBars   = 100;    //     bougies M5 de comparaison
input double InpFortCompPct    = 5.0;    //     percentile de largeur qui declenche
input int    InpFortRefBars    = 60;     //     bougies M1 de reference
input int    InpFortMinutes    = 30;     //     duree de la pause, en minutes (sert aussi a 10a, 12, 13)
// 10. CANAL DE LA TF SUPERIEURE (demande du 12 decembre). Meme canal que
// celui du robot (InpCanalPeriode bougies, InpCanalDev ecarts-types), calcule
// sur InpSupTF minutes (3 ou 5), bougies FERMEES.
//  a. SORTIE : la derniere bougie InpSupTF a cloture HORS de son canal ->
//     aucune entree pendant InpFortMinutes (renouvele tant qu'elle ferme dehors).
//  b. BORDURE : le prix est colle a la ligne haute du canal superieur (au-dessus
//     de InpSupBordPct % de sa largeur) -> plus de VENTE tant qu'il n'est pas
//     revenu a InpSupRetourPct % (le milieu). Miroir en bas pour les achats.
//     Idee : prix au plafond du M5 ET sorti du M1 = BTC fort, ca peut pousser.
input bool   InpSupSortie      = false;  // 10a. pause si la bougie TF sup ferme hors de son canal
input bool   InpSupBord        = false;  // 10b. pas de vente collee au haut du canal TF sup (miroir achats)
input int    InpSupTF          = 5;      //      TF superieure, en minutes
input double InpSupBordPct     = 90.0;   //      "colle" = au-dessus de ce % de la largeur
input double InpSupRetourPct   = 50.0;   //      on revend a nouveau une fois revenu sous ce %
// 11. JOURNEE TROP GRANDE : l'ecart haut-bas du jour atteint InpJourneeX fois
// l'ecart moyen des InpJourneeJours derniers jours -> plus aucune entree
// jusqu'a la bougie D1 suivante (jour serveur).
input bool   InpJourneeMax     = false;  // 11. journee deja trop grande
input double InpJourneeX       = 1.5;    //     multiple de l'ecart quotidien moyen
input int    InpJourneeJours   = 20;     //     jours de reference
// 12. SPREAD : le spread courant atteint InpSpreadX fois le spread moyen des
// InpFortRefBars bougies M1 -> pause InpFortMinutes. Les courtiers ecartent
// avant les chocs : c'est le seul detecteur qui peut voir AVANT le mouvement.
input bool   InpSpreadPause    = false;  // 12. spread qui s'elargit
input double InpSpreadX        = 3.0;    //     multiple du spread moyen
// 13. ADX : ADX(InpAdxLen) de la derniere bougie InpAdxTF fermee >= InpAdxSeuil
// (marche en tendance) -> pause InpFortMinutes.
input bool   InpAdxPause       = false;  // 13. tendance forte selon l'ADX
input int    InpAdxTF          = 5;      //     TF de l'ADX, en minutes
input int    InpAdxLen         = 14;
input double InpAdxSeuil       = 30.0;
// 14. CANAL GARDIEN (demande du 12 decembre). Un 2e canal de regression sur la
// MEME TF que le canal du robot (InpCanalTF), mais sur InpCanal2Per bougies
// (ex. 120 quand le robot trade un canal de 80). Tant que le prix est DANS le
// canal gardien, rien ne change ; des qu'il en sort (au-dela de sa bordure de
// InpCanal2Dev ecarts-types), plus aucune entree, ni 1re ni renfort, jusqu'a
// ce qu'il y rentre. Positions ouvertes gerees normalement (sorties et SL panier
// restent actifs : le gel ne ferme rien et ne retire aucune protection).
input int    InpCanal2Per      = 0;      // 14. periode du canal gardien (0 = inactif)
input int    InpBiaisCanal2    = 0;      // 20. biais du gardien : 0 inactif | 1 priorise | 2 seulement | 3 INVERSE priorise | 4 INVERSE seulement
input double InpBiaisSeuilPct  = 50.0;   //     frontiere, en % de la hauteur du gardien (50 = deux moities exactes)
input double InpCanal2Dev      = 2.0;    //     demi-largeur, en ecarts-types
input double InpCanal2Pct      = 100.0;  //     bloque des que le prix depasse ce % de la demi-largeur (100 = hors du canal ; 80 = proche du bord)
//--- 12 decembre, demande du proprietaire : « va falloir qu un SL se pose pour les
//    positions deja ouvertes quand le gardien empeche les renforts ». Jusqu ici le gel
//    arretait les renforts et laissait les positions nues : le SL dur de saturation
//    (PoserSLsaturation) ne se declenche qu au plafond REEL de renforts, et il est de
//    toute facon eteint par InpSortieSimple. Ce garde-ci est independant des deux.
input bool   InpSLsurGel       = false;  // 14b. poser un SL dur sur les positions ouvertes quand le gardien gele
input double InpSLgelAtr       = 2.0;    //      sa distance, en ATR (0 = la bande du gardien)

//+------------------------------------------------------------------+
//|  15. SORTIE RAPIDE QUAND LE CANAL SE RETOURNE CONTRE LE PANIER    |
//|                                                                  |
//|  Demande du proprietaire, 14 decembre. Le cas qu il decrit : le   |
//|  canal est baissier, le prix touche le HAUT, on vend -- donc on   |
//|  vend DANS le sens du canal, a son extreme contraire. Si le canal |
//|  se retourne haussier AVANT que les 80 % soient soldes, la these  |
//|  de l entree n existe plus : il veut alors sortir des que le      |
//|  panier du cote est en profit, et un SL panier plus serre tant    |
//|  que ce profit ne vient pas. Et symetriquement a l achat.         |
//|                                                                  |
//|  Ce garde ne depend PAS de InpVerrouBascule : MajVerrou() sort    |
//|  immediatement quand le verrou est eteint, donc g_canalSens reste |
//|  a zero. Le sens est donc recalcule ici, pour lui seul.           |
//+------------------------------------------------------------------+
input group "Sortie sur retournement"
input bool   InpRetournSortie  = false;  // 15. sortie rapide quand le canal se retourne contre le panier
input double InpRetournSeuilDeg= 0.0;    //     zone morte autour de 0 pour juger le sens, en degres
input double InpRetournProfitUSD = 0.0;  //     ferme tout des que le net du cote atteint ce gain, en $
input double InpRetournStopUSD = 0.0;    //     SL panier resserre pendant le retournement, en $ (0 = inactif)
input bool   InpRetournSuivre  = false;  //     apres la sortie, ouvrir dans le NOUVEAU sens du canal
input double InpRetournSuivreLot = 0.0;  //     son lot (0 = InpLotBase)
// 15. SL PANIER PROPORTIONNEL (demande du 12 decembre). InpStopPanierUSD est
// pense pour une grille PLEINE. Avec moins de positions (gel, renforts limites),
// les lots sont plus petits et ce montant devient trop permissif. Ici le seuil
// suit les lots ouverts : seuil = InpStopPanierUSD x lots ouverts / lots d'un
// cote plein (InpMaxParSens crans). Jamais plus large que InpStopPanierUSD.
// Equivaut a garder la meme DISTANCE de prix entre le prix moyen et le stop.
input bool   InpStopProp       = false;  // 15. SL panier proportionnel aux lots ouverts
//--- 16 decembre, idee du proprietaire : le garde-fou 15 garde une COURSE ADVERSE
//    CONSTANTE a tous les crans (seuil / volume = InpStopPanierUSD / g_volPlein).
//    Lui veut qu elle RETRECISSE : « plus il y a de lots ouverts, plus le SL se
//    resserre, pour que quand le dernier renfort se pose on soit expose beaucoup
//    donc on risque moins. » Ce facteur l applique, cran par cran.
input double InpStopResserre   = 1.0;    // 21. resserrement par cran (1.0 = aucun, 0.75 = son idee)
input double InpStopPlancher   = 0.15;   //     fraction minimale du seuil plein (garde-fou)

// 16. FILTRE RSI H4 (demande du 13 decembre). Le seul signal du depot qui a passe
// un test pre-enregistre (registre, section 23) : sur le BTC en H4, un RSI 14 > 70
// annonce plutot une CONTINUATION a la hausse, un RSI < 30 a la baisse. La grille
// fait l'inverse (elle vend les hausses). Ici : RSI H4 (bougie fermee, Wilder) au-
// dessus de InpRsiH4Haut -> aucune VENTE (ni 1re ni renfort) ; sous InpRsiH4Bas ->
// aucun ACHAT. Rien n'est ferme. Meme calcul que RsiSuiviH4.mq5.
input bool   InpRsiH4Filtre    = false;  // 16. pas de grille contre un RSI H4 extreme
input double InpRsiH4Haut      = 70.0;   //     RSI H4 au-dessus : pas de vente
input double InpRsiH4Bas       = 30.0;   //     RSI H4 en dessous : pas d'achat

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
//--- garde-fous V2G
double   g_volRatio = 1.0;      // ATR courant / ATR de reference
datetime g_volBar = 0;
int      g_ichiTend = 0;        // +1 tendance haussiere forte, -1 baissiere forte, 0 sinon
datetime g_ichiBar = 0;
double   g_eqPic = 0.0;         // sommet d'equity, pour l'arret d'urgence
bool     g_arretUrgence = false;
string   g_dernierBlocage = "";
int      g_canalSens = 0;       // +1 haussier, -1 baissier, 0 pas encore connu
datetime g_canalBar = 0;
int      g_verrouSens = 0;      // +1 achats seulement, -1 ventes seulement
datetime g_verrouFin = 0;
int      g_nbBascules = 0;
double   g_lotsFixes[];         // 8. liste lue au demarrage (vide = formule)
datetime g_fortBar = 0;         // 9. derniere bougie M1 jugee
datetime g_fortFin = 0;         //    fin de la pause en cours
datetime g_fortDebut = 0;
int      g_fortNb[8];           //    declenchements : impulsion, volume, compression, sortie TF sup,
                                //    journee, spread, ADX, blocages bordure TF sup
datetime g_supBar = 0;          // 10. canal TF sup : derniere bougie calculee
double   g_supA = 0, g_supB = 0, g_supSd = 0;
int      g_supN = 0;
bool     g_supSansVente = false, g_supSansAchat = false;
datetime g_jourBar = 0;         // 11.
double   g_jourMoy = 0;
bool     g_jourBloque = false;
double   g_spreadRef = 0;       // 12. spread moyen, en points
int      h_adx = INVALID_HANDLE;// 13.
bool     g_canal2Dehors = false;// 14.
int      g_rsiH4Sens = 0;       // 16. +1 = RSI H4 haut (pas de vente), -1 = bas (pas d'achat)
datetime g_rsiH4Bar = 0;        // 16.
double   g_rsiH4 = 50.0;        // 16.
int      g_rsiH4Refus = 0;      // 16.
datetime g_canal2Depuis = 0;
long     g_canal2Secondes = 0;
int      g_canal2Nb = 0;
double   g_volPlein = 0.0;      // 15. lots d'un cote plein (InpMaxParSens crans)
bool     g_beAttente[2];       // 17 dec : le BE attend que le marche lui laisse la place
double   g_fracSL = 50.0;      // 18 dec : fraction du chemin entree->mediane
bool     g_slVert[2];          // 18 dec : stop de panier vert deja pose
bool     g_sortiArme[2];       // 18 dec : le prix est sorti, on attend son retour
datetime g_sortiBougie[2];     // quand il est sorti, pour le delai
long     g_fortSecondes = 0;    //    temps total en pause
bool     g_ichiEtage1[2] = {false, false};   // mode 3 : le 1er etage est-il pris ?
double   g_haut = 0, g_bas = 0, g_med = 0, g_atr = 0;
double   g_penteBrute = 0;   // coefficient 'a' de la regression
double   g_regA = 0, g_regB = 0, g_regSd = 0;   // pour dessiner le canal
int      g_regN = 0;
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
int      g_cycles = 0;

//--- COMPTABILITE DE PAQUET : un « paquet » = toutes les clotures declenchees
//    par un meme evenement (touche de la mediane, touche de la ligne opposee,
//    coupe-circuit...). C'est l'unite qui interesse Jeremy : il veut savoir si
//    un paquet se solde vert ou rouge, et ce que le runner rapporte ou coute.
double   g_paqPnl = 0.0;
double   g_paqVol = 0.0;
int      g_paqNb  = 0;

int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   ArrayInitialize(g_dernierAjout, 0.0);
   g_partielPris[0] = false; g_partielPris[1] = false;
   g_beAttente[0] = false;   g_beAttente[1] = false;
   g_slVert[0]    = false;   g_slVert[1]    = false;
   g_sortiArme[0] = false;  g_sortiArme[1] = false;
   g_sortiBougie[0] = 0;    g_sortiBougie[1] = 0;
   g_fracSL       = 50.0;
   if(InpCanalPeriode < 20) { Print("InpCanalPeriode >= 20"); return(INIT_FAILED); }
   if(!InitGardeFous()) return(INIT_FAILED);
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
   if(h_adx != INVALID_HANDLE) { IndicatorRelease(h_adx); h_adx = INVALID_HANDLE; }
   if(FortActif())
     {
      if(g_fortFin > g_fortDebut) g_fortSecondes += (long)(MathMin((double)TimeCurrent(), (double)g_fortFin) - (double)g_fortDebut);
      PrintFormat("V2G : mouvement fort  impulsion %d  volume %d  compression %d  sortie TF sup %d  spread %d  ADX %d "
                  "declenchement(s) ; en pause %.1f h au total", g_fortNb[0], g_fortNb[1], g_fortNb[2], g_fortNb[3],
                  g_fortNb[5], g_fortNb[6], g_fortSecondes / 3600.0);
   if(InpJourneeMax) PrintFormat("V2G : journee trop grande : %d jour(s) bloque(s)", g_fortNb[4]);
   if(InpCanal2Per > 0)
     {
      if(g_canal2Dehors) g_canal2Secondes += (long)(TimeCurrent() - g_canal2Depuis);
      PrintFormat("V2G : canal gardien %d : %d sortie(s), %.1f h hors du canal au total", InpCanal2Per, g_canal2Nb, g_canal2Secondes / 3600.0);
     }
   if(InpRsiH4Filtre) PrintFormat("V2G : filtre RSI H4 : %d entree(s) refusee(s)", g_rsiH4Refus);
   if(InpSupBord)    PrintFormat("V2G : bordure TF sup : %d tentative(s) d entree refusee(s)", g_fortNb[7]);
     }
   if(InpVerrouBascule) PrintFormat("V2G : %d bascule(s) du canal, donc %d verrou(s) de %.1f h", g_nbBascules, g_nbBascules, InpVerrouHeures);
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
   double m1 = g_regB;                             // mediane au debut
   double m2 = g_regA * (g_regN - 1) + g_regB;     // mediane maintenant
   string nom[5] = {"CSG_c_haut", "CSG_c_med", "CSG_c_bas", "CSG_c_dv", "CSG_c_da"};
   double p1[5]; double p2[5];
   p1[0] = m1 + dev;       p2[0] = m2 + dev;        // borne haute
   p1[1] = m1;             p2[1] = m2;              // mediane
   p1[2] = m1 - dev;       p2[2] = m2 - dev;        // borne basse
   p1[3] = m1 + dev - tol; p2[3] = m2 + dev - tol;  // declenchement VENTE
   p1[4] = m1 - dev + tol; p2[4] = m2 - dev + tol;  // declenchement ACHAT
   color  col[5] = {clrTomato, clrGray, clrMediumSeaGreen, clrTomato, clrMediumSeaGreen};
   int    sty[5] = {STYLE_SOLID, STYLE_DASH, STYLE_SOLID, STYLE_DOT, STYLE_DOT};
   int    lar[5] = {2, 1, 2, 1, 1};
   string txt[5] = {"canal haut", "mediane de la regression", "canal bas",
                    "niveau de declenchement VENTE", "niveau de declenchement ACHAT"};
   for(int i = 0; i < 5; i++)
     {
      if(ObjectFind(0, nom[i]) < 0)
        {
         ObjectCreate(0, nom[i], OBJ_TREND, 0, t1, p1[i], t2, p2[i]);
         ObjectSetInteger(0, nom[i], OBJPROP_COLOR, col[i]);
         ObjectSetInteger(0, nom[i], OBJPROP_STYLE, sty[i]);
         ObjectSetInteger(0, nom[i], OBJPROP_WIDTH, lar[i]);
         ObjectSetInteger(0, nom[i], OBJPROP_BACK, true);
         ObjectSetInteger(0, nom[i], OBJPROP_SELECTABLE, false);
         ObjectSetInteger(0, nom[i], OBJPROP_HIDDEN, true);
         ObjectSetInteger(0, nom[i], OBJPROP_RAY_LEFT, false);
         ObjectSetInteger(0, nom[i], OBJPROP_RAY_RIGHT, true);  // prolonge a droite, comme TradingView
         ObjectSetString(0, nom[i], OBJPROP_TOOLTIP, txt[i]);
        }
      else
        {
         ObjectMove(0, nom[i], 0, t1, p1[i]);
         ObjectMove(0, nom[i], 1, t2, p2[i]);
        }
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

//--- Date de la PREMIERE entree de chaque cote, pour la duree du panier.
//    Le proprietaire a precise le 11 decembre que son argument sur un stop
//    serre ne porte pas sur le panier suivant mais sur le TEMPS : perdre
//    500 $ deux fois en une heure vaut mieux que bloquer le capital cinq
//    heures pour perdre 3000 $. La duree est donc la quantite a mesurer.
datetime g_paqDebut[2] = {0, 0};

//--- garde-fou de pic : jusqu a quand toute entree est refusee
datetime g_picJusqua = 0;
datetime g_picBar    = 0;
double   g_picRatio  = 0.0;   // le dernier ratio observe, pour la trace

void PaquetDebut() { g_paqPnl = 0.0; g_paqVol = 0.0; g_paqNb = 0; }

void PaquetFin(string type, bool achat)
  {
   if(g_paqNb == 0) return;
   int sp = (achat ? 0 : 1);
   long duree = (g_paqDebut[sp] > 0 ? (long)(TimeCurrent() - g_paqDebut[sp]) : -1);
   if(InpTracePaquets)
      PrintFormat("PAQUET %s sens=%s n=%d vol=%.2f pnl=%.2f min=%d",
                  type, (achat ? "A" : "V"), g_paqNb, g_paqVol, g_paqPnl,
                  (int)(duree >= 0 ? duree / 60 : -1));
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
bool     g_slGelPose[2] = {false, false};// 14b. SL de gel deja pose, par sens
double   g_canal2Haut = 0, g_canal2Bas = 0;// 14. les bornes du gardien, pour le SL de gel
int      g_sensRet = 0;          // 15. sens du canal pour la sortie sur retournement
datetime g_sensRetBar = 0;       //     la bougie ou il a ete calcule
int      g_sensEntree[2] = {0, 0};// 15. sens du canal quand le cote s est ouvert

//--- 14b. LE SL DUR DU GEL. Pose un stop sur chaque position ouverte du sens, au tick
//    ou le canal gardien gele la grille. Une seule fois par cycle et par sens : le
//    drapeau ne retombe que quand le sens se vide. Independant de InpSLsatFibo et de
//    InpSortieSimple, pour que le gel protege meme la configuration en service.
void PoserSLgel(bool achat, double ask, double bid)
  {
   int idx = achat ? 0 : 1;
   if(g_slGelPose[idx]) return;
   int n; double vol, moy, net;
   Cote(achat, n, vol, moy, net);
   if(n == 0) return;
   double ecart;
   if(InpSLgelAtr > 0.0)
      ecart = InpSLgelAtr * g_atr;
   else
     {
      // 0 = la bande du gardien : la distance qui reste jusqu au bord qu on vient de
      // franchir. Si elle est deja derriere nous, on retombe sur 1 ATR.
      double bord = achat ? g_canal2Bas : g_canal2Haut;
      ecart = achat ? (bid - bord) : (bord - ask);
      if(ecart <= 0.0) ecart = g_atr;
     }
   double mini = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   double sp   = ask - bid;
   double plancher = MathMax(mini + sp, 2.0 * sp);
   if(ecart < plancher) ecart = plancher + _Point;
   double niv = achat ? NormalizeDouble(bid - ecart, _Digits)
                      : NormalizeDouble(ask + ecart, _Digits);
   int pose = 0, rate = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if((PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) != achat) continue;
      if(trade.PositionModify(tk, niv, PositionGetDouble(POSITION_TP))) pose++;
      else rate++;
     }
   g_slGelPose[idx] = true;
   if(InpJournal)
      PrintFormat("SL GEL %s : %d position(s) bornees a %.2f (ecart %.2f, %d refus) -- gardien %d",
                  (achat ? "achat" : "vente"), pose, niv, ecart, rate, InpCanal2Per);
  }
void PoserSLsaturation(bool achat, double ask, double bid)
  {
   int idx = achat ? 0 : 1;
   if(g_slSatPose[idx]) return;
   double f[];
   int n = ListeSL(f);
   if(n == 0) return;
   int rang = MathMax(1, MathMin(InpSLsatFibo, n));
   double h = g_xh - g_xb;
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

//+------------------------------------------------------------------+
//| WaveTrend -- l oscillateur du VuManChu Cypher B                   |
//|                                                                   |
//| AVERTISSEMENT HONNETE : le proprietaire pense m avoir donne le    |
//| Pine du Cypher B. Il n est NI dans le depot (aucun .pine, le seul |
//| « PineParity » porte le canal de regression de LonesomeTheBlue),  |
//| NI sur la machine (quatre .pine dans Telechargements, aucun ne    |
//| contient « wavetrend » ni « cypher »). Ce portage vient donc de   |
//| la definition STANDARD du WaveTrend, pas d une parite verifiee    |
//| ligne a ligne comme l a ete le canal de regression :              |
//|    ap  = (haut + bas + cloture) / 3                               |
//|    esa = EMA(ap, n1)                                              |
//|    d   = EMA(|ap - esa|, n1)                                      |
//|    ci  = (ap - esa) / (0.015 * d)                                 |
//|    wt1 = EMA(ci, n2)                                              |
//| Si le Pine arrive, une passe de parite tranchera l ecart.         |
//+------------------------------------------------------------------+
bool WaveTrendSerie(int besoin, double &wt[])
  {
   ENUM_TIMEFRAMES tf = Tf(InpCanalTF);
   int n1 = MathMax(2, InpWtCanal), n2 = MathMax(2, InpWtMoyenne);
   int chauffe = 10 * (n1 + n2);              // amorce des moyennes exponentielles
   int tot = besoin + chauffe;
   MqlRates r[];
   ArraySetAsSeries(r, true);
   if(CopyRates(_Symbol, tf, 0, tot, r) < tot) return false;

   double k1 = 2.0 / (n1 + 1.0), k2 = 2.0 / (n2 + 1.0);
   double esa = 0.0, de = 0.0, tci = 0.0;
   ArrayResize(wt, besoin);
   ArraySetAsSeries(wt, true);
   // on remonte du plus ANCIEN vers le plus recent : r[] est en serie
   for(int x = tot - 1; x >= 0; x--)
     {
      double ap = (r[x].high + r[x].low + r[x].close) / 3.0;
      if(x == tot - 1) { esa = ap; de = 0.0; tci = 0.0; }
      else
        {
         esa = k1 * ap + (1.0 - k1) * esa;
         de  = k1 * MathAbs(ap - esa) + (1.0 - k1) * de;
         double ci = (de > 0.0) ? (ap - esa) / (0.015 * de) : 0.0;
         tci = k2 * ci + (1.0 - k2) * tci;
        }
      if(x < besoin) wt[x] = tci;
     }
   return true;
  }

//+------------------------------------------------------------------+
//| La divergence : +1 haussiere, -1 baissiere, 0 aucune              |
//|                                                                   |
//| Pivots par fractale (InpDivFractal bougies de chaque cote), comme |
//| le Cypher B. On compare les DEUX derniers pivots de l oscillateur |
//| au prix des memes bougies :                                       |
//|   reguliere haussiere : prix plus BAS,  oscillateur plus HAUT     |
//|   cachee    haussiere : prix plus HAUT, oscillateur plus BAS      |
//|   reguliere baissiere : prix plus HAUT, oscillateur plus BAS      |
//|   cachee    baissiere : prix plus BAS,  oscillateur plus HAUT     |
//+------------------------------------------------------------------+
int DivergenceSens()
  {
   // La detection remonte 60 bougies et refait les moyennes exponentielles :
   // la calculer a chaque tick couterait des heures de banc. Une fois par
   // bougie du canal suffit, le resultat ne change pas entre deux bougies.
   static datetime derBougie = 0;
   static int      derSens   = 0;
   datetime b = iTime(_Symbol, Tf(InpCanalTF), 0);
   if(b == derBougie) return derSens;
   derBougie = b;
   derSens   = DivergenceCalcul();
   return derSens;
  }

int DivergenceCalcul()
  {
   int look = MathMax(20, InpDivLook), f = MathMax(1, InpDivFractal);
   double osc[];
   ENUM_TIMEFRAMES tf = Tf(InpCanalTF);

   if(InpDivOsc == 1)
     {
      int h = iRSI(_Symbol, tf, MathMax(2, InpDivRsiPer), PRICE_CLOSE);
      if(h == INVALID_HANDLE) return 0;
      ArraySetAsSeries(osc, true);
      if(CopyBuffer(h, 0, 0, look + 2 * f + 2, osc) < look + 2 * f + 2) return 0;
     }
   else if(!WaveTrendSerie(look + 2 * f + 2, osc)) return 0;

   // les deux derniers creux, puis les deux derniers sommets de l oscillateur
   int bas1 = -1, bas2 = -1, hau1 = -1, hau2 = -1;
   for(int i = f + 1; i < look && (bas2 < 0 || hau2 < 0); i++)
     {
      bool creux = true, somm = true;
      for(int k = 1; k <= f; k++)
        {
         if(osc[i] > osc[i - k] || osc[i] > osc[i + k]) creux = false;
         if(osc[i] < osc[i - k] || osc[i] < osc[i + k]) somm = false;
        }
      if(creux) { if(bas1 < 0) bas1 = i; else if(bas2 < 0) bas2 = i; }
      if(somm)  { if(hau1 < 0) hau1 = i; else if(hau2 < 0) hau2 = i; }
     }

   if(bas1 >= 0 && bas2 >= 0)
     {
      double p1 = iLow(_Symbol, tf, bas1), p2 = iLow(_Symbol, tf, bas2);
      if(InpDivReguli && p1 < p2 && osc[bas1] > osc[bas2]) return +1;
      if(InpDivCachee && p1 > p2 && osc[bas1] < osc[bas2]) return +1;
     }
   if(hau1 >= 0 && hau2 >= 0)
     {
      double p1 = iHigh(_Symbol, tf, hau1), p2 = iHigh(_Symbol, tf, hau2);
      if(InpDivReguli && p1 > p2 && osc[hau1] < osc[hau2]) return -1;
      if(InpDivCachee && p1 < p2 && osc[hau1] > osc[hau2]) return -1;
     }
   return 0;
  }


double NiveauSLpose(bool achat, double ask, double bid)
  {
   double f[];
   int n = ListeSL(f);
   if(n == 0) return(0.0);
   int rg = MathMax(1, MathMin(InpSLposeInit, n));
   double h = g_xh - g_xb;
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

//--- stop au break-even sur ce qui reste d'un sens
void BreakEven(bool achat)
  {
   int n; double vol, moy, net;
   Cote(achat, n, vol, moy, net);
   if(n == 0 || moy <= 0.0) return;
   double plancher = achat ? moy + InpBEmargeAtr * g_atr : moy - InpBEmargeAtr * g_atr;
   double be = plancher;
   if(InpSLmiChemin && g_xm > 0.0)
     {
      // 18 decembre : la fraction etait 50 % en dur. g_fracSL vaut 50 partout
      // sauf pendant le SL de panier vert, qui la met a InpSLvertPct.
      double mi = moy + (g_xm - moy) * g_fracSL / 100.0;
      // jamais un stop PIRE que le break-even : si la mediane est du mauvais cote de
      // l entree moyenne (grille moyennee a la baisse), on garde le plancher.
      be = achat ? MathMax(mi, plancher) : MathMin(mi, plancher);
     }
   be = NormalizeDouble(be, _Digits);

   //--- 17 decembre 2026 : LA TEMPETE DE STOPS REFUSES.
   // Le journal du testeur du 16 decembre pesait 71,85 Go, rempli a 98 % de la
   // MEME modification refusee ([Invalid stops]) renvoyee a chaque tick. La cause
   // est le garde-fou de la boucle ci-dessous : il tient sur << sl == 0.0 >>, donc
   // il ne protege QU UNE FOIS LE STOP POSE. Quand le courtier refuse, sl reste a 0
   // et la condition redevient vraie au tick suivant, sans fin -- et la grille court
   // SANS AUCUN STOP pendant tout ce temps. Toutes les passes de banc anterieures
   // ont donc tourne avec des runners sans protection.
   // Correctif porte de la V2 en service, ou il tient depuis le 16 decembre : on
   // RABAT le niveau sur le plus proche que le courtier accepte ; s il n y a aucun
   // gain a proteger, on attend en silence et on ne le dit qu une fois.
   double askBE   = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bidBE   = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double miniBE  = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   double spBE    = askBE - bidBE;
   double margeBE = MathMax(miniBE + spBE, 2.0 * spBE);
   int    cote    = (achat ? 0 : 1);
   bool   place   = achat ? (be <= bidBE - margeBE) : (be >= askBE + margeBE);
   if(!place)
     {
      double rabat = NormalizeDouble(achat ? bidBE - margeBE : askBE + margeBE, _Digits);
      bool   utile = achat ? (rabat > moy) : (rabat < moy);
      if(utile)
        {
         if(InpJournal && !g_beAttente[cote])
            PrintFormat("SL RABATTU %s : %.2f trop pres du marche (bid %.2f ask %.2f, marge %.2f) -- pose a %.2f",
                        (achat ? "achat" : "vente"), be, bidBE, askBE, margeBE, rabat);
         be    = rabat;
         place = true;
        }
      else if(InpFermeSiSLrefuse)
        {
         if(InpJournal)
            PrintFormat("SL IMPOSSIBLE %s : meme rabattu a %.2f est du mauvais cote de l entree moyenne %.2f -- FERMETURE du cote",
                        (achat ? "achat" : "vente"), rabat, moy);
         FermerCote(achat);
         g_beAttente[cote] = false;
         return;
        }
      if(!place)
        {
         if(InpJournal && !g_beAttente[cote])
            PrintFormat("BE EN ATTENTE %s : niveau %.2f derriere le marche (bid %.2f ask %.2f) -- rien envoye",
                        (achat ? "achat" : "vente"), be, bidBE, askBE);
         g_beAttente[cote] = true;   // <- le garde qui coupe la tempete
         return;
        }
     }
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
//| GARDE-FOUS DES RENFORTS (V2G, 11 decembre 2026)                   |
//| Desactives, chaque fonction rend la valeur de la V2 : InpMaxParSens,|
//| le lot (InpLotBase + InpLotIncrement*k) * InpLotMult^k, et "oui".  |
//+------------------------------------------------------------------+
string GVcsg(string k) { return "CSG_" + _Symbol + "_" + IntegerToString(InpMagic) + "_" + k; }

bool InitGardeFous()
  {
   //--- Section 52 bis : les reglages exprimes en ARGENT ABSOLU cessent de
   //    vouloir dire la meme chose des que la taille change. Le proprietaire
   //    a trouve ce defaut sur le coupe-circuit le 11 decembre, et l audit a
   //    montre que trois autres portent le meme piege. Ils valent 0 partout,
   //    donc ce refus ne change rien aujourd hui -- il rend le piege
   //    IMPOSSIBLE demain. Les mettre a l echelle de l exposition, ou les
   //    exprimer en ATR ou en pourcentage, avant de les activer.
   if(InpSLdollar > 0.0 || InpTrailDollar > 0.0 || InpCibleNetPanierUSD > 0.0)
     {
      Print("V2G : REFUS -- InpSLdollar, InpTrailDollar et InpCibleNetPanierUSD");
      Print("V2G : sont en dollars ABSOLUS et ne sont pas mis a l echelle de");
      Print("V2G : l exposition. Sur une grille plus legere ils ne declenchent");
      Print("V2G : jamais, sur une plus lourde ils declenchent tout de suite.");
      Print("V2G : les remettre a 0, ou les caler comme InpStopPanierUSD.");
      return(false);
     }
   g_volRatio = 1.0; g_volBar = 0; g_ichiTend = 0; g_ichiBar = 0; g_dernierBlocage = "";
   g_canalSens = 0; g_canalBar = 0; g_verrouSens = 0; g_verrouFin = 0; g_nbBascules = 0;
   g_fortBar = 0; g_fortFin = 0; g_fortDebut = 0; g_fortSecondes = 0; ArrayInitialize(g_fortNb, 0);
   g_supBar = 0; g_supN = 0; g_supSansVente = false; g_supSansAchat = false;
   g_jourBar = 0; g_jourMoy = 0; g_jourBloque = false; g_spreadRef = 0;
   g_canal2Dehors = false; g_canal2Depuis = 0; g_canal2Secondes = 0; g_canal2Nb = 0;
   g_rsiH4Sens = 0; g_rsiH4Bar = 0; g_rsiH4 = 50.0; g_rsiH4Refus = 0;
   if(InpCanal2Per > 0 && InpCanal2Per < 20) { Print("V2G : InpCanal2Per >= 20"); return(false); }
   if(InpAdxPause && h_adx == INVALID_HANDLE)
     {
      h_adx = iADX(_Symbol, Tf(InpAdxTF), InpAdxLen);
      if(h_adx == INVALID_HANDLE) { Print("V2G : iADX impossible"); return(false); }
     }
   g_eqPic = AccountInfoDouble(ACCOUNT_EQUITY);
   g_arretUrgence = false;
   // en direct, le sommet et l'arret survivent a un redemarrage ; en testeur on part de zero
   if(!MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_OPTIMIZATION))
     {
      if(GlobalVariableCheck(GVcsg("pic")))   g_eqPic = MathMax(g_eqPic, GlobalVariableGet(GVcsg("pic")));
      if(GlobalVariableCheck(GVcsg("arret"))) g_arretUrgence = (GlobalVariableGet(GVcsg("arret")) > 0.5);
     }
   if(InpDDReprise)
     {
      g_arretUrgence = false;
      g_eqPic = AccountInfoDouble(ACCOUNT_EQUITY);
      Print("V2G : arret d'urgence leve, sommet remis a l'equite actuelle. Remettre InpDDReprise = false.");
     }
   if(InpDDUrgencePct > 0.0 && !MQLInfoInteger(MQL_TESTER))
     {
      GlobalVariableSet(GVcsg("pic"), g_eqPic);
      GlobalVariableSet(GVcsg("arret"), g_arretUrgence ? 1.0 : 0.0);
     }
   if(InpVolRefBars < InpAtrLen + 1 && (InpMultAdaptAtr || InpRenfortsVol))
     { Print("V2G : InpVolRefBars doit depasser InpAtrLen"); return(false); }
   // 8. lots fixes
   ArrayResize(g_lotsFixes, 0);
   string lf = InpLotsFixes;
   StringTrimLeft(lf);
   StringTrimRight(lf);
   if(lf != "")
     {
      string morceaux[];
      int nm = StringSplit(lf, ',', morceaux);
      for(int i = 0; i < nm; i++)
        {
      StringTrimLeft(morceaux[i]);
      StringTrimRight(morceaux[i]);
         double v = StringToDouble(morceaux[i]);
         if(v <= 0.0) { PrintFormat("V2G : InpLotsFixes illisible (\"%s\")", morceaux[i]); return(false); }
         int z = ArraySize(g_lotsFixes);
         ArrayResize(g_lotsFixes, z + 1);
         g_lotsFixes[z] = v;
        }
      if(ArraySize(g_lotsFixes) != InpMaxParSens)
         PrintFormat("V2G : ATTENTION %d lots fixes pour InpMaxParSens = %d", ArraySize(g_lotsFixes), InpMaxParSens);
     }
   // echelle des lots telle que reglee (volatilite habituelle), pour verifier d'un coup d'oeil
   string ech = "";
   double cumul = 0.0;
   for(int k = 0; k < InpMaxParSens && k < 30; k++)
     {
      double l = (ArraySize(g_lotsFixes) > 0 ? LotNorme(g_lotsFixes[MathMin(k, ArraySize(g_lotsFixes) - 1)])
                  : LotNorme((InpLotBase + InpLotIncrement * k) * MathPow(InpLotMult, (double)k)));
      cumul += l;
      ech += StringFormat("%s%d:%.2f", (k > 0 ? " " : ""), k + 1, l);
     }
   PrintFormat("V2G : lots par cran [%s] ; total si les %d crans d'un sens sont ouverts = %.2f lots", ech, InpMaxParSens, cumul);
   g_volPlein = cumul;
   if(InpStopProp)
      PrintFormat("V2G : SL panier proportionnel : %.0f $ pour %.2f lots ouverts, soit %.0f $ par lot",
                  InpStopPanierUSD, g_volPlein, g_volPlein > 0.0 ? InpStopPanierUSD / g_volPlein : 0.0);
   PrintFormat("V2G : multiplicateur selon le drawdown=%s (x%.2f a 0 %%, x1 a %.1f %%)", InpMultDD ? "oui" : "non", InpLotMult, InpMultDDPct);
   PrintFormat("V2G : mouvement fort  impulsion=%s (%.1f ATR en %d min)  volume=%s (x%.1f)  compression=%s (%.0f %% de %d M5)  pause %d min",
               InpFortImpuls ? "oui" : "non", InpFortImpulsAtr, InpFortImpulsBars,
               InpFortVolume ? "oui" : "non", InpFortVolumeX,
               InpFortCompression ? "oui" : "non", InpFortCompPct, InpFortCompBars, InpFortMinutes);
   PrintFormat("V2G : verrou de bascule=%s (%.1f h, zone morte %.1f deg)", InpVerrouBascule ? "oui" : "non", InpVerrouHeures, InpVerrouSeuilDeg);
   PrintFormat("V2G : sortie simple=%s | part mediane=%.0f%% | SL runners=%s | suivi canal=%s (pas %.2f ATR) | temoin passif=%s",
               InpSortieSimple ? "OUI" : "non", InpSortiePartMed,
               InpSLmiChemin ? "MI-CHEMIN entree/mediane" : "break-even",
               (InpSLsuiviCanal && InpSLmiChemin) ? "OUI" : "non", InpSLsuiviPasAtr,
               InpSortieAucune ? "OUI" : "non");
   PrintFormat("V2G : garde-fou de pic=%s (etendue > x%.2f de la moyenne %d, pause %d min)",
               InpPicAtrMult > 0.0 ? "OUI" : "non", InpPicAtrMult, InpPicRefBars, InpPicPauseMin);
   PrintFormat("V2G : garde-fous  mult.ATR=%s  renforts/vol=%s  Ichimoku M%d=%s  expo max=%s  urgence DD=%s%s",
               InpMultAdaptAtr ? "oui" : "non", InpRenfortsVol ? "oui" : "non", InpIchiFiltreTF,
               InpIchiFiltre ? "oui" : "non",
               InpExpoMaxLots > 0.0 ? DoubleToString(InpExpoMaxLots, 2) + " lots" : "non",
               InpDDUrgencePct > 0.0 ? DoubleToString(InpDDUrgencePct, 1) + " %" : "non",
               g_arretUrgence ? "  ** ARRET D'URGENCE EN COURS : aucune entree **" : "");
   return(true);
  }

//--- volatilite relative, sur bougies FERMEES de la TF du canal, une fois par bougie
//--- Detecte un pic d etendue sur la DERNIERE bougie M1 FERMEE, et arme le
//    blocage. Une seule evaluation par bougie : pas de recalcul par tick.
void MajPic()
  {
   if(InpPicAtrMult <= 0.0) return;
   datetime b = iTime(_Symbol, PERIOD_M1, 0);
   if(b == g_picBar) return;
   g_picBar = b;
   int n = MathMax(InpPicRefBars, 5);
   MqlRates r[];
   int m = CopyRates(_Symbol, PERIOD_M1, 1, n + 1, r);   // r[m-1] = la plus recente fermee
   if(m < n + 1) return;
   double s = 0.0;
   for(int i = 0; i < m - 1; i++) s += (r[i].high - r[i].low);
   double moy = s / (m - 1);
   if(moy <= 0.0) return;
   double et = r[m - 1].high - r[m - 1].low;
   g_picRatio = et / moy;
   if(g_picRatio >= InpPicAtrMult)
     {
      g_picJusqua = TimeCurrent() + (datetime)(InpPicPauseMin * 60);
      if(InpJournal)
         PrintFormat("V2G : PIC etendue x%.2f (seuil x%.2f) -> aucune entree jusqu a %s",
                     g_picRatio, InpPicAtrMult, TimeToString(g_picJusqua, TIME_MINUTES));
     }
  }
void MajVolatilite()
  {
   if(!InpMultAdaptAtr && !InpRenfortsVol) return;
   datetime b = iTime(_Symbol, Tf(InpCanalTF), 0);
   if(b == g_volBar) return;
   int need = InpVolRefBars + 1;
   MqlRates r[];
   int m = CopyRates(_Symbol, Tf(InpCanalTF), 1, need, r);   // r[0] = la plus ancienne
   if(m < need) return;                                      // nouvel essai au tick suivant
   double sC = 0.0, sR = 0.0;
   for(int i = 1; i < m; i++)
     {
      double tr = MathMax(r[i].high - r[i].low,
                  MathMax(MathAbs(r[i].high - r[i-1].close), MathAbs(r[i].low - r[i-1].close)));
      sR += tr;
      if(i >= m - InpAtrLen) sC += tr;
     }
   double court = sC / InpAtrLen, ref = sR / (m - 1);
   g_volRatio = (ref > 0.0 ? court / ref : 1.0);
   g_volBar = b;
  }

//--- 1. multiplicateur effectif : jamais au-dessus de InpLotMult
double MultEffectif()
  {
   if((!InpMultAdaptAtr && !InpMultDD) || InpLotMult <= 1.0) return(InpLotMult);
   double plancher = MathMin(InpLotMult, MathMax(1.0, InpMultMin));
   double m = InpLotMult;
   if(InpMultAdaptAtr && g_volRatio > 1.0)                       // 1. selon l'ATR
      m = MathMin(m, MathMax(1.0 + (InpLotMult - 1.0) / g_volRatio, plancher));
   if(InpMultDD && InpMultDDPct > 0.0)                           // 7. selon le drawdown
     {
      double f = MathMax(0.0, 1.0 - DDequite() / InpMultDDPct);
      m = MathMin(m, MathMax(1.0 + (InpLotMult - 1.0) * f, plancher));
     }
   return(MathMin(InpLotMult, m));
  }

//--- sommet d'equity (suivi a chaque tick, sert au 5 et au 7) et drawdown en %
void MajPicEquite()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq > g_eqPic) g_eqPic = eq;
  }
double DDequite()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   return(g_eqPic > 0.0 ? MathMax(0.0, 100.0 * (g_eqPic - eq) / g_eqPic) : 0.0);
  }

//--- 2. positions max par sens : jamais au-dessus de InpMaxParSens
int MaxRenforts()
  {
   if(!InpRenfortsVol || g_volRatio <= 1.0) return(InpMaxParSens);
   int m = (int)MathFloor(InpMaxParSens / g_volRatio);
   int plancher = MathMax(1, MathMin(InpRenfortsMin, InpMaxParSens));
   return(MathMin(InpMaxParSens, MathMax(plancher, m)));
  }

//--- lot du cran k (k = 0 pour la 1re position)
double LotCran(int k)
  {
   int nf = ArraySize(g_lotsFixes);
   if(nf > 0) return(LotNorme(g_lotsFixes[MathMin(k, nf - 1)]));
   return(LotNorme((InpLotBase + InpLotIncrement * k) * MathPow(MultEffectif(), (double)k)));
  }

//--- 3. Ichimoku 9/26/52 calcule A LA MAIN sur bougies fermees de InpIchiFiltreTF
//    (pas de iIchimoku : son nuage est decale de 26 bougies vers l'avant et la
//    lecture de ce decalage est une source d'erreur classique). Le nuage SOUS
//    la bougie 1 est celui calcule 26 bougies plus tot.
//    Tendance haussiere forte : cloture au-dessus du nuage, Tenkan > Kijun,
//    nuage haussier (Senkou A > Senkou B). Baissiere forte : le miroir.
double MiHL(const MqlRates &r[], int debut, int n)
  {
   double h = r[debut].high, l = r[debut].low;
   for(int i = debut + 1; i < debut + n; i++) { h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); }
   return((h + l) / 2.0);
  }

void MajIchiFiltre()
  {
   if(!InpIchiFiltre) { g_ichiTend = 0; return; }
   ENUM_TIMEFRAMES tf = Tf(InpIchiFiltreTF);
   datetime b = iTime(_Symbol, tf, 0);
   if(b == g_ichiBar) return;
   MqlRates r[];
   ArraySetAsSeries(r, true);
   if(CopyRates(_Symbol, tf, 1, 80, r) < 80) return;          // r[0] = derniere bougie fermee
   double tenkan = MiHL(r, 0, 9), kijun = MiHL(r, 0, 26);
   double spanA = (MiHL(r, 26, 9) + MiHL(r, 26, 26)) / 2.0;
   double spanB = MiHL(r, 26, 52);
   double c = r[0].close;
   if(c > MathMax(spanA, spanB) && tenkan > kijun && spanA > spanB)      g_ichiTend = 1;
   else if(c < MathMin(spanA, spanB) && tenkan < kijun && spanA < spanB) g_ichiTend = -1;
   else                                                                  g_ichiTend = 0;
   g_ichiBar = b;
  }

double VolumeTotal()
  {
   double v = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      v += PositionGetDouble(POSITION_VOLUME);
     }
   return(v);
  }

void NoteBlocage(string m)
  {
   if(InpJournal && m != g_dernierBlocage) Print("V2G : " + m);
   g_dernierBlocage = m;
  }

//--- 3 et 4 : cette position (cran k, lot) peut-elle s'ouvrir ?
//--- 6. sens du canal, une fois par bougie ; une bascule arme le verrou
void MajVerrou()
  {
   if(!InpVerrouBascule) return;
   datetime b = iTime(_Symbol, Tf(InpCanalTF), 0);
   if(b == g_canalBar) return;
   g_canalBar = b;
   double d = PenteDeg();
   int sens = g_canalSens;
   if(d >  InpVerrouSeuilDeg) sens = 1;
   else if(d < -InpVerrouSeuilDeg) sens = -1;
   if(g_canalSens != 0 && sens != g_canalSens)
     {
      g_verrouSens = sens;
      g_verrouFin = TimeCurrent() + (datetime)(InpVerrouHeures * 3600.0);
      g_nbBascules++;
      if(InpJournal)
         PrintFormat("V2G : BASCULE du canal %s -> %s (%.1f deg) : %s seulement jusqu'a %s",
                     sens > 0 ? "baissier" : "haussier", sens > 0 ? "haussier" : "baissier", d,
                     sens > 0 ? "achats" : "ventes", TimeToString(g_verrouFin));
     }
   g_canalSens = sens;
  }

//--- 9. detecteur de mouvement fort, une fois par bougie M1 fermee
bool FortActif() { return(InpFortImpuls || InpFortVolume || InpFortCompression || InpSupSortie || InpSpreadPause || InpAdxPause); }

double LargeurBB(const double &c[], int fin)       // c[] du plus ancien au plus recent
  {
   double sm = 0.0, s2 = 0.0;
   for(int i = fin - 19; i <= fin; i++) sm += c[i];
   sm /= 20.0;
   for(int i = fin - 19; i <= fin; i++) s2 += (c[i] - sm) * (c[i] - sm);
   return(sm > 0.0 ? 4.0 * MathSqrt(s2 / 20.0) / sm : 0.0);
  }

void MajFort()
  {
   if(!InpFortImpuls && !InpFortVolume && !InpFortCompression) return;
   datetime b = iTime(_Symbol, PERIOD_M1, 0);
   if(b == g_fortBar) return;
   int n = MathMax(1, InpFortImpulsBars), ref = MathMax(10, InpFortRefBars);
   MqlRates r[];
   ArraySetAsSeries(r, true);                                  // r[0] = derniere M1 fermee
   if(CopyRates(_Symbol, PERIOD_M1, 1, n + ref + 1, r) < n + ref + 1) return;
   g_fortBar = b;
   string pourquoi = "";
   int qui = -1;
   if(InpFortImpuls)
     {
      double tr = 0.0;
      for(int i = n; i < n + ref; i++)
         tr += MathMax(r[i].high - r[i].low, MathMax(MathAbs(r[i].high - r[i+1].close), MathAbs(r[i].low - r[i+1].close)));
      tr /= ref;
      double dep = MathAbs(r[0].close - r[n].close);
      if(tr > 0.0 && dep >= InpFortImpulsAtr * tr)
        { qui = 0; pourquoi = StringFormat("impulsion %.1f ATR en %d min", dep / tr, n); }
     }
   if(qui < 0 && InpFortVolume)
     {
      double v = 0.0;
      for(int i = 1; i <= ref; i++) v += (double)r[i].tick_volume;
      v /= ref;
      if(v > 0.0 && r[0].tick_volume >= InpFortVolumeX * v)
        { qui = 1; pourquoi = StringFormat("volume x%.1f", r[0].tick_volume / v); }
     }
   if(qui < 0 && InpFortCompression)
     {
      int nb = MathMax(20, InpFortCompBars);
      double c[];
      if(CopyClose(_Symbol, PERIOD_M5, 1, nb + 19, c) == nb + 19)      // c[] : plus ancien d'abord
        {
         double w = LargeurBB(c, nb + 18);
         int plusEtroites = 0;
         for(int j = 19; j <= nb + 18; j++) if(LargeurBB(c, j) <= w) plusEtroites++;
         if(w > 0.0 && 100.0 * plusEtroites / nb <= InpFortCompPct)
           { qui = 2; pourquoi = StringFormat("compression Bollinger M5 (%d sur %d)", plusEtroites, nb); }
        }
     }
   if(qui < 0) return;
   DeclencherPause(qui, pourquoi);
  }

//--- une pause "mouvement fort" de InpFortMinutes (prolongee si deja en cours)
void DeclencherPause(int qui, string pourquoi)
  {
   g_fortNb[qui]++;
   datetime fin = TimeCurrent() + InpFortMinutes * 60;
   if(TimeCurrent() >= g_fortFin)                       // nouvelle pause
     {
      if(g_fortFin > g_fortDebut) g_fortSecondes += (long)(g_fortFin - g_fortDebut);
      g_fortDebut = TimeCurrent();
     }
   g_fortFin = fin;
   if(InpJournal) PrintFormat("V2G : MOUVEMENT FORT (%s) : aucune entree jusqu'a %s", pourquoi, TimeToString(g_fortFin));
  }

//--- 10. canal de la TF superieure, recalcule a chaque bougie InpSupTF fermee
void MajCanalSup()
  {
   if(!InpSupSortie && !InpSupBord) return;
   ENUM_TIMEFRAMES tf = Tf(InpSupTF);
   datetime b = iTime(_Symbol, tf, 0);
   if(b != g_supBar)
     {
      int n = MathMax(20, InpCanalPeriode);
      double c[];
      if(CopyClose(_Symbol, tf, 1, n, c) != n) return;           // c[0] = la plus ancienne
      double sx = 0, sy = 0, sxx = 0, sxy = 0;
      for(int i = 0; i < n; i++) { sx += i; sy += c[i]; sxx += (double)i * i; sxy += (double)i * c[i]; }
      double den = n * sxx - sx * sx;
      if(MathAbs(den) < 1e-12) return;
      double a = (n * sxy - sx * sy) / den, bb = (sy - a * sx) / n, s2 = 0;
      for(int i = 0; i < n; i++) { double e = c[i] - (a * i + bb); s2 += e * e; }
      double sd = MathSqrt(s2 / n);
      if(sd <= 0.0) return;
      g_supA = a; g_supB = bb; g_supSd = sd; g_supN = n; g_supBar = b;
      // 10a. la bougie qui vient de fermer est-elle hors de son canal ?
      double m = a * (n - 1) + bb;
      if(InpSupSortie && (c[n-1] > m + InpCanalDev * sd || c[n-1] < m - InpCanalDev * sd))
         DeclencherPause(3, StringFormat("bougie M%d fermee hors de son canal", InpSupTF));
     }
   // 10b. position du prix dans le canal superieur, projete a la bougie en cours
   if(InpSupBord && g_supN > 0)
     {
      double m = g_supA * g_supN + g_supB, h = 2.0 * InpCanalDev * g_supSd;
      double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double pos = 100.0 * (bid - (m - InpCanalDev * g_supSd)) / h;   // 0 = bas, 100 = haut
      if(pos >= InpSupBordPct) g_supSansVente = true;
      else if(pos <= InpSupRetourPct) g_supSansVente = false;
      if(pos <= 100.0 - InpSupBordPct) g_supSansAchat = true;
      else if(pos >= 100.0 - InpSupRetourPct) g_supSansAchat = false;
     }
  }

//--- 16. RSI 14 de Wilder sur les bougies H4 FERMEES, recalcule a chaque
//    nouvelle bougie H4 (1000 bougies d'amorce). Meme calcul que RsiSuiviH4.mq5.
void MajRsiH4()
  {
   if(!InpRsiH4Filtre) return;
   datetime b = iTime(_Symbol, PERIOD_H4, 0);
   if(b == 0 || b == g_rsiH4Bar) return;
   double c[];
   ArraySetAsSeries(c, false);
   int n = CopyClose(_Symbol, PERIOD_H4, 1, 1000, c);
   if(n <= 15) return;
   g_rsiH4Bar = b;
   double mg = 0, mp = 0;
   for(int i = 1; i <= 14; i++) { double d = c[i] - c[i - 1]; if(d > 0) mg += d; else mp -= d; }
   mg /= 14.0; mp /= 14.0;
   for(int i = 15; i < n; i++)
     {
      double d = c[i] - c[i - 1];
      mg = (mg * 13.0 + (d > 0 ? d : 0.0)) / 14.0;
      mp = (mp * 13.0 + (d < 0 ? -d : 0.0)) / 14.0;
     }
   g_rsiH4 = (mp == 0.0) ? 100.0 : 100.0 - 100.0 / (1.0 + mg / mp);
   g_rsiH4Sens = (g_rsiH4 > InpRsiH4Haut) ? 1 : ((g_rsiH4 < InpRsiH4Bas) ? -1 : 0);
  }

//+------------------------------------------------------------------+
//|  20. LE BIAIS DU CANAL GARDIEN (16 decembre).                     |
//|                                                                   |
//|  Demande du proprietaire, mot pour mot : « quand le prix est dans |
//|  la partie basse du canal 200 on priorise ou meme prend seulement |
//|  les positions LONG a la touche du bas du canal 80, et inversement|
//|  quand le prix est dans la partie haute du canal 200 on priorise  |
//|  ou prend seulement des positions short a la touche de la ligne   |
//|  superieure du canal p80. »                                       |
//|                                                                   |
//|  Rien de nouveau n est mesure : g_canal2Haut et g_canal2Bas sont  |
//|  deja tenus a jour par MajCanal2(). On ne fait que lire OU le     |
//|  prix se trouve dedans, et refuser le sens contraire.             |
//|                                                                   |
//|  InpBiaisSeuilPct = 50 partitionne exactement le gardien en deux  |
//|  moities. En dessous de 50, il reste une bande NEUTRE au milieu ou|
//|  les deux sens restent permis : c est ce qui permet de tester     |
//|  « seulement les extremites » sans changer le reste du robot.     |
//+------------------------------------------------------------------+
bool BiaisBloque(bool achat, int n, double bid)
  {
   if(InpBiaisCanal2 == 0 || InpCanal2Per <= 0)
      return false;
   double h = g_canal2Haut - g_canal2Bas;
   if(h <= 0.0)
      return false;                                   // gardien pas encore calcule
   double pos = (bid - g_canal2Bas) / h;              // 0 = bas du gardien, 1 = haut
   double s   = InpBiaisSeuilPct / 100.0;
   int    favori = 0;                                 // +1 achat, -1 vente, 0 neutre
   if(pos <= s)
      favori = 1;                                     // partie BASSE -> on veut du LONG
   else if(pos >= 1.0 - s)
      favori = -1;                                    // partie HAUTE -> on veut du SHORT
   //--- 16 decembre : les modes 3 et 4 INVERSENT le favori. Mesure sur les vrais
   // prix du courtier, 1 008 397 bougies M1 : les touches que le biais du
   // proprietaire REFUSE rendent +0,11 R a une heure, contre -0,02 R pour celles
   // qu il garde. Six cellules sur six (2025 et 2026, horizons 30, 60 et 120 min)
   // disent la meme chose. Acheter le bas du canal 80 quand on est dans la partie
   // HAUTE du gardien, c est acheter un creux dans une tendance haussiere.
   if(InpBiaisCanal2 >= 3)
      favori = -favori;
   if(favori == 0)
      return false;                                   // bande neutre : rien n est bloque
   if((achat && favori > 0) || (!achat && favori < 0))
      return false;                                   // c est le sens favorise
   if(InpBiaisCanal2 == 2 || InpBiaisCanal2 == 4)
      return true;                                    // « seulement » : contraire interdit
   return (n > 0);                                    // « priorise » : contraire = 1er cran seul
  }

//--- 14. le prix est-il sorti du canal gardien (meme TF, periode InpCanal2Per) ?
//    Meme calcul que MajCanal (bougie en cours incluse), a chaque tick.
void MajCanal2()
  {
   if(InpCanal2Per <= 0) return;
   int n = InpCanal2Per;
   double c[];
   if(CopyClose(_Symbol, Tf(InpCanalTF), 0, n, c) != n) return;
   double sx = 0, sy = 0, sxx = 0, sxy = 0;
   for(int i = 0; i < n; i++) { sx += i; sy += c[i]; sxx += (double)i * i; sxy += (double)i * c[i]; }
   double den = n * sxx - sx * sx;
   if(MathAbs(den) < 1e-12) return;
   double a = (n * sxy - sx * sy) / den, b = (sy - a * sx) / n, s2 = 0;
   for(int i = 0; i < n; i++) { double e = c[i] - (a * i + b); s2 += e * e; }
   double sd = MathSqrt(s2 / n);
   if(sd <= 0.0) return;
   double m = a * (n - 1) + b;
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   g_canal2Haut = m + InpCanal2Dev * sd;      // les bandes pleines, pour le SL de gel (14b)
   g_canal2Bas  = m - InpCanal2Dev * sd;
   double lim = InpCanal2Dev * sd * InpCanal2Pct / 100.0;   // 13 decembre : bloquer AVANT la sortie
   bool dehors = (bid > m + lim || ask < m - lim);
   if(dehors && !g_canal2Dehors)
     {
      g_canal2Nb++; g_canal2Depuis = TimeCurrent();
      if(InpJournal) PrintFormat("V2G : prix SORTI du canal gardien %d : plus d'entree ni de renfort", n);
     }
   if(!dehors && g_canal2Dehors)
     {
      g_canal2Secondes += (long)(TimeCurrent() - g_canal2Depuis);
      if(InpJournal) PrintFormat("V2G : prix revenu dans le canal gardien %d", n);
     }
   g_canal2Dehors = dehors;
  }

//--- 11, 12, 13 : journee, spread, ADX
void MajMarche()
  {
   if(InpJourneeMax)
     {
      datetime d = iTime(_Symbol, PERIOD_D1, 0);
      if(d != g_jourBar)
        {
         MqlRates j[];
         int nj = MathMax(5, InpJourneeJours);
         if(CopyRates(_Symbol, PERIOD_D1, 1, nj, j) == nj)
           {
            double s = 0;
            for(int i = 0; i < nj; i++) s += j[i].high - j[i].low;
            g_jourMoy = s / nj; g_jourBar = d; g_jourBloque = false;
           }
        }
      double ecart = iHigh(_Symbol, PERIOD_D1, 0) - iLow(_Symbol, PERIOD_D1, 0);
      if(!g_jourBloque && g_jourMoy > 0.0 && ecart >= InpJourneeX * g_jourMoy)
        {
         g_jourBloque = true;
         g_fortNb[4]++;
         if(InpJournal) PrintFormat("V2G : JOURNEE TROP GRANDE (%.1f x la moyenne) : plus d'entree aujourd'hui", ecart / g_jourMoy);
        }
     }
   if(InpSpreadPause || InpAdxPause)
     {
      static datetime m1 = 0;
      datetime b = iTime(_Symbol, PERIOD_M1, 0);
      if(b != m1)
        {
         m1 = b;
         if(InpSpreadPause)
           {
            MqlRates r[];
            int ref = MathMax(10, InpFortRefBars);
            if(CopyRates(_Symbol, PERIOD_M1, 1, ref, r) == ref)
              { double s = 0; for(int i = 0; i < ref; i++) s += r[i].spread; g_spreadRef = s / ref; }
           }
         if(InpAdxPause)
           {
            double adx[];
            if(CopyBuffer(h_adx, 0, 1, 1, adx) == 1 && adx[0] >= InpAdxSeuil)
               DeclencherPause(6, StringFormat("ADX M%d = %.1f", InpAdxTF, adx[0]));
           }
        }
      if(InpSpreadPause && g_spreadRef > 0.0 && TimeCurrent() >= g_fortFin)
        {
         double sp = (SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID)) / _Point;
         if(sp >= InpSpreadX * g_spreadRef)
            DeclencherPause(5, StringFormat("spread %.0f points = x%.1f la moyenne", sp, sp / g_spreadRef));
        }
     }
  }

bool PeutRenforcer(bool achat, int k, double lot)
  {
   if(g_arretUrgence) return(false);
   //--- 9. garde-fou de pic : bloque le PREMIER cran comme les renforts,
   //    puisque PeutRenforcer est appele dans les deux cas.
   if(InpPicAtrMult > 0.0 && g_picJusqua > 0 && TimeCurrent() < g_picJusqua)
     {
      NoteBlocage(StringFormat("cran %d refuse : pic d etendue, pause jusqu a %s",
                               k + 1, TimeToString(g_picJusqua, TIME_MINUTES)));
      return(false);
     }
   if(FortActif() && TimeCurrent() < g_fortFin)
     { NoteBlocage(StringFormat("%s cran %d refuse : mouvement fort, pause jusqu'a %s", achat ? "achat" : "vente", k + 1, TimeToString(g_fortFin))); return(false); }
   if(InpCanal2Per > 0 && g_canal2Dehors)
     { NoteBlocage(StringFormat("%s cran %d refuse : prix hors du canal gardien %d", achat ? "achat" : "vente", k + 1, InpCanal2Per)); return(false); }
   if(InpJourneeMax && g_jourBloque)
     { NoteBlocage(StringFormat("%s cran %d refuse : journee deja trop grande", achat ? "achat" : "vente", k + 1)); return(false); }
   if(InpSupBord && ((!achat && g_supSansVente) || (achat && g_supSansAchat)))
     {
      g_fortNb[7]++;
      NoteBlocage(StringFormat("%s cran %d refuse : prix colle au %s du canal M%d", achat ? "achat" : "vente", k + 1,
                               achat ? "bas" : "haut", InpSupTF));
      return(false);
     }
   if(InpVerrouBascule && g_verrouSens != 0 && TimeCurrent() < g_verrouFin)
     {
      if(achat && g_verrouSens < 0)
        { NoteBlocage(StringFormat("achat cran %d refuse : verrou ventes seulement jusqu'a %s", k + 1, TimeToString(g_verrouFin))); return(false); }
      if(!achat && g_verrouSens > 0)
        { NoteBlocage(StringFormat("vente cran %d refusee : verrou achats seulement jusqu'a %s", k + 1, TimeToString(g_verrouFin))); return(false); }
     }
   if(InpIchiFiltre && (k >= 1 || InpIchiFiltre1re))
     {
      if(!achat && g_ichiTend > 0)
        { NoteBlocage(StringFormat("vente cran %d refusee : tendance haussiere forte (Ichimoku M%d)", k + 1, InpIchiFiltreTF)); return(false); }
      if(achat && g_ichiTend < 0)
        { NoteBlocage(StringFormat("achat cran %d refuse : tendance baissiere forte (Ichimoku M%d)", k + 1, InpIchiFiltreTF)); return(false); }
     }
   if(InpRsiH4Filtre && ((!achat && g_rsiH4Sens > 0) || (achat && g_rsiH4Sens < 0)))
     {
      g_rsiH4Refus++;
      NoteBlocage(StringFormat("%s cran %d refuse : RSI H4 %.1f (%s)", achat ? "achat" : "vente", k + 1, g_rsiH4,
                               g_rsiH4Sens > 0 ? "force haussiere" : "force baissiere"));
      return(false);
     }
   if(InpExpoMaxLots > 0.0)
     {
      double v = VolumeTotal();
      if(v + lot > InpExpoMaxLots + 1e-9)
        { NoteBlocage(StringFormat("%s cran %d refuse : exposition %.2f + %.2f > plafond %.2f lots",
                                   achat ? "achat" : "vente", k + 1, v, lot, InpExpoMaxLots)); return(false); }
     }
   return(true);
  }

//--- 5. arret d'urgence : drawdown d'equity depuis le sommet. Ferme tout, bloque
//    toute entree jusqu'a InpDDReprise = true. Le compte entier est mesure :
//    c'est un frein de secours, pas une regle de trading.
bool ControleUrgence()
  {
   if(InpDDUrgencePct <= 0.0) return(false);
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   bool direct = !MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_OPTIMIZATION);
   if(g_arretUrgence)
     {
      if(VolumeTotal() > 0.0) ToutFermer("arret d'urgence (positions restantes)");
      return(true);
     }
   if(eq >= g_eqPic)
     {
      g_eqPic = eq;
      if(direct) GlobalVariableSet(GVcsg("pic"), g_eqPic);
     }
   double dd = (g_eqPic > 0.0 ? 100.0 * (g_eqPic - eq) / g_eqPic : 0.0);
   if(dd < InpDDUrgencePct) return(false);
   g_arretUrgence = true;
   if(direct) GlobalVariableSet(GVcsg("arret"), 1.0);
   PrintFormat("V2G : ARRET D'URGENCE  drawdown %.2f %% (sommet %.2f, equite %.2f) : tout est ferme, "
               "plus aucune entree jusqu'a InpDDReprise = true", dd, g_eqPic, eq);
   PaquetDebut();
   ToutFermer("arret d'urgence");
   PaquetFin("URGENCE", true);
   return(true);
  }

//--- L ecart du moment, en prix. Vaut 0 quand InpTolEcart est faux, donc le
//    comportement d origine est conserve au centime.
double EcartPrix()
  {
   if(!InpTolEcart) return(0.0);
   double a = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double b = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   return(a > b ? a - b : 0.0);
  }
//--- 15. le sens du canal pour la sortie sur retournement, une fois par bougie
void MajSensRetourn()
  {
   if(!InpRetournSortie) return;
   datetime b = iTime(_Symbol, Tf(InpCanalTF), 0);
   if(b == g_sensRetBar) return;
   g_sensRetBar = b;
   double deg = PenteDeg();
   if(deg >  InpRetournSeuilDeg) g_sensRet = 1;
   else if(deg < -InpRetournSeuilDeg) g_sensRet = -1;
  }

//--- 15. le canal s est-il retourne contre ce cote, et faut-il solder ?
bool SortieRetourn(bool achat, int n, double net)
  {
   if(!InpRetournSortie || n == 0 || g_sensRet == 0) return(false);
   int s = (achat ? 0 : 1);
   if(g_sensEntree[s] == 0) return(false);          // sens d entree inconnu
   if(g_sensRet == g_sensEntree[s]) return(false);  // pas de retournement
   if(g_partielPris[s]) return(false);              // les 80 % sont deja soldes
   string r = "";
   if(net >= InpRetournProfitUSD) r = "RETOURNEMENT_PROFIT";
   else if(InpRetournStopUSD > 0.0 && net <= -InpRetournStopUSD) r = "RETOURNEMENT_STOP";
   if(r == "") return(false);
   if(InpJournal)
      PrintFormat("SORTIE RETOURNEMENT %s : cote %s, %d position(s), net %.2f $ -- canal entre %s, maintenant %s",
                  r, (achat ? "ACHAT" : "VENTE"), n, net,
                  (g_sensEntree[s] > 0 ? "haussier" : "baissier"),
                  (g_sensRet > 0 ? "haussier" : "baissier"));
   FermerCote(achat);
   PaquetFin(r, achat);
   g_partielPris[s] = false;
   g_slVert[s]      = false;   // 18 dec : le cote se vide, le stop vert aussi
   g_sensEntree[s] = 0;
   g_dernierAjout[s] = 0.0;
   // 15b. SUIVRE L IMPULSION. Demande du proprietaire le 14 decembre : « une
   //      version qui attend le quick exit ou le SL rapproche pour ouvrir des
   //      positions inverses, pour suivre la tendance forte impulsive ». On
   //      vient de solder un cote parce que le canal s est retourne CONTRE lui ;
   //      le nouveau sens est donc g_sensRet, et on ouvre dans ce sens-la.
   //      ATTENTION : cette entree ne passe par AUCUN des gardes d entree --
   //      ni touche de bordure, ni ecartement, ni plafond de renforts. C est
   //      voulu (c est une entree de momentum, pas de grille) mais cela veut
   //      dire qu elle peut s ouvrir n importe ou dans le canal.
   if(InpRetournSuivre)
     {
      bool sens = (g_sensRet > 0);          // canal haussier -> on achete
      int  s2 = (sens ? 0 : 1);
      int  n2; double v2, m2, t2;
      Cote(sens, n2, v2, m2, t2);
      if(n2 == 0)                           // jamais par-dessus un panier existant
        {
         double lot = LotNorme(InpRetournSuivreLot > 0.0 ? InpRetournSuivreLot : InpLotBase);
         double a2 = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
         double b2 = SymbolInfoDouble(_Symbol, SYMBOL_BID);
         double sl2 = (InpSLposeInit > 0 ? NiveauSLpose(sens, a2, b2) : 0.0);
         bool ok2 = sens ? trade.Buy(lot, _Symbol, 0.0, sl2, 0.0, "CSG SUIVI A")
                         : trade.Sell(lot, _Symbol, 0.0, sl2, 0.0, "CSG SUIVI V");
         if(ok2)
           {
            g_dernierAjout[s2] = sens ? a2 : b2;
            g_sensEntree[s2] = g_sensRet;   // la these est le NOUVEAU sens
            if(InpJournal)
               PrintFormat("SUIVI IMPULSION : %s %.2f lot apres %s", (sens ? "achat" : "vente"), lot, r);
           }
         else if(InpJournal)
            PrintFormat("SUIVI IMPULSION refuse : %d", trade.ResultRetcode());
        }
     }
   return(true);
  }

void OnTick()
  {
   MajPicEquite();
   if(ControleUrgence()) return;      // 5. avant tout le reste, meme sans canal
   if(!MajCanal()) return;
   MajVolatilite();
   MajPic();
   MajIchiFiltre();
   MajVerrou();
   MajFort();
   MajCanalSup();
   MajMarche();
   MajCanal2();
   MajSensRetourn();
   MajRsiH4();

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0.0 || bid <= 0.0) return;
   double tol = InpTolAtr * g_atr;

   int nA, nV; double volA, volV, moyA, moyV, netA, netV;
   Cote(true,  nA, volA, moyA, netA);
   Cote(false, nV, volV, moyV, netV);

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
   // tick pour tout cote dont le partiel est deja pris. Le garde-fou de
   // BreakEven ne deplace le stop que dans le sens favorable, donc c est un
   // vrai suivi.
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
                     ((g_epMaxA >= MaxRenforts() || g_epMaxV >= MaxRenforts()) ? "OUI" : "non"),
                     g_epPire, (g_epEqDeb > 0 ? 100.0 * g_epPire / g_epEqDeb : 0.0));
     }

   // 0 ter. LE SL DUR DE SATURATION. On le pose au tick ou le cote atteint
   //        son plafond de renforts, et une seule fois par cycle.
   if(InpSLsatFibo > 0 && !InpSortieSimple)
     {
      if(nA == 0) g_slSatPose[0] = false;
      if(nV == 0) g_slSatPose[1] = false;
      if(nA >= MaxRenforts()) PoserSLsaturation(true,  ask, bid);
      if(nV >= MaxRenforts()) PoserSLsaturation(false, ask, bid);
     }

   // 14b. le meme stop, mais declenche par le GEL du gardien et non par le plafond
   //      de renforts. C est la demande du 12 decembre : le gel arrete les renforts,
   //      donc les positions deja ouvertes ne doivent plus rester nues.
   if(InpSLsurGel && InpCanal2Per > 0)
     {
      if(nA == 0) g_slGelPose[0] = false;
      if(nV == 0) g_slGelPose[1] = false;
      if(g_canal2Dehors)
        {
         if(nA > 0) PoserSLgel(true,  ask, bid);
         if(nV > 0) PoserSLgel(false, ask, bid);
        }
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
      bool armeA = (!InpSLarmeProfit) || (nA >= MaxRenforts()) || (netA > 0.0);
      bool armeV = (!InpSLarmeProfit) || (nV >= MaxRenforts()) || (netV > 0.0);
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
   if(InpStopPanierUSD > 0.0 && (nA + nV) > 0)
     {
      double netTotal = netA + netV;
      // 14. gele par le canal gardien = plus aucun renfort possible : pour le
      //     coupe-circuit, la grille compte comme PLEINE (sinon, avec
      //     InpDeclSLmaxRenfort, le stop ne s'armerait jamais pendant le gel)
      bool pleine = (nA >= MaxRenforts() || nV >= MaxRenforts() || (InpCanal2Per > 0 && g_canal2Dehors));
      double seuilStop = InpStopPanierUSD;
      if(InpStopProp && g_volPlein > 0.0)            // 15. le seuil suit les lots ouverts
         seuilStop = InpStopPanierUSD * MathMin(1.0, VolumeTotal() / g_volPlein);
      //--- 21. le resserrement par cran. Le garde-fou 15 laisse la course adverse
      //    CONSTANTE ; ce facteur la fait retrecir. Compte sur le cote le plus
      //    charge, car c est lui qui porte le risque.
      if(InpStopResserre > 0.0 && InpStopResserre < 1.0)
        {
         int    nMax = MathMax(nA, nV);
         double f    = MathPow(InpStopResserre, MathMax(0, nMax - 1));
         if(f < InpStopPlancher) f = InpStopPlancher;
         seuilStop *= f;
        }
      if(netTotal <= -seuilStop && (!InpDeclSLmaxRenfort || pleine))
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
   // SORTIE SIMPLE, au niveau de la V2 du 4 decembre : etage MEDIANE puis
   // bordure opposee. g_partielPris repasse a faux a chaque renfort, donc un
   // panier renforce rejoue son etage median sur sa nouvelle entree moyenne.
   if(InpSortieSimple && !InpSortieAucune)
     {
      for(int s = 0; s < 2; s++)
        {
         bool ach2 = (s == 0);
         if((ach2 ? nA : nV) <= 0) continue;

         // 18 decembre, deuxieme demande : au lieu de FERMER le cote des que son
         // net passe au vert (InpFermSiPositif, refute -- sommet divise par 7), on
         // POSE un stop et on laisse courir. BreakEven fait deja tout le travail
         // difficile (rabat sur la distance minimale du courtier, journal, attente
         // silencieuse) : on lui prete juste une autre fraction le temps de l appel.
         // 18 decembre, DIAGNOSTIC : declencher sur « net > 0 » ne marche pas. Le
         // journal montre le panier qui passe au vert pour +0,01 a +1,72 $ : a cet
         // instant le prix vient tout juste de franchir l entree moyenne, donc le
         // chemin entree->mediane est quasi nul, la fraction demandee tombe sous la
         // distance minimale du courtier, et BreakEven la RABAT au meme niveau pour
         // les trois fractions. Resultat mesure : 24 passes identiques au cent pres,
         // 202 declenchements pour zero effet, 25 276 rabats.
         // On arme donc le stop seulement quand le niveau demande est REELLEMENT
         // posable : il faut que le prix ait avance d au moins (plancher / fraction)
         // au-dela de l entree moyenne. A 75 % il faut ~45 $, a 50 % ~68 $, a 25 %
         // ~136 $ de course -- c est la condition que « quand tout passe en profit »
         // ne garantissait pas.
         bool vertArmable = false;
         if(InpSLvertPct > 0.0 && !g_slVert[s] && (ach2 ? netA : netV) > 0.0)
           {
            int nv; double volv, moyv, netv;
            Cote(ach2, nv, volv, moyv, netv);
            if(nv > 0 && moyv > 0.0 && g_xm > 0.0)
              {
               double miv  = moyv + (g_xm - moyv) * InpSLvertPct / 100.0;
               double spv  = SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID);
               double minv = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
               double mgv  = MathMax(minv + spv, 2.0 * spv);
               vertArmable = ach2 ? (miv <= SymbolInfoDouble(_Symbol, SYMBOL_BID) - mgv)
                                  : (miv >= SymbolInfoDouble(_Symbol, SYMBOL_ASK) + mgv);
              }
           }
         if(vertArmable)
           {
            g_fracSL = InpSLvertPct;
            BreakEven(ach2);
            g_fracSL = 50.0;
            g_slVert[s] = true;
            if(InpJournal)
               PrintFormat("SL PANIER VERT %s : net %.2f -- stop pose a %.0f %% du chemin entree->mediane",
                           (ach2 ? "achat" : "vente"), (ach2 ? netA : netV), InpSLvertPct);
           }

         // L ancienne fermeture au vert reste disponible, mais refutee (section 91).
         if(InpFermSiPositif && (ach2 ? netA : netV) > 0.0)
           {
            PaquetDebut();
            FermerFraction(ach2, 100.0);
            PaquetFin("PANIER_POSITIF", ach2);
            g_partielPris[s] = false;
            g_slVert[s]      = false;
            continue;
           }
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
         g_slVert[s]      = false;   // 18 dec : le cote se vide, le stop vert aussi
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
         g_slVert[s]      = false;   // 18 dec : le cote se vide, le stop vert aussi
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
         g_slVert[s]      = false;   // 18 dec : le cote se vide, le stop vert aussi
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
         g_slVert[s]      = false;   // 18 dec : le cote se vide, le stop vert aussi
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
         g_slVert[s]      = false;   // 18 dec : le cote se vide, le stop vert aussi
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
            if(InpModeRenfort == 2 && nc < MaxRenforts() && !PenteBloque(ach)
               && g_vertPyr[s] >= MathMax(InpBougiesConfirm, 1))
              {
               for(int k = nc; k < MaxRenforts(); k++)
                 {
                  double lp = LotCran(k);
                  if(!PeutRenforcer(ach, k, lp)) break;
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
            if(nV > 0 && nV < MaxRenforts() && !PenteBloque(false) && g_dernierAjout[1] > 0.0
               && cl[0] > g_dernierAjout[1])
              {
               double lv = LotCran(nV);
               double sv = (InpSLposeInit > 0 ? NiveauSLpose(false, ask, bid) : 0.0);
               if(PeutRenforcer(false, nV, lv) && trade.Sell(lv, _Symbol, 0.0, sv, 0.0, "CSG V" + IntegerToString(nV + 1)))
                 { g_dernierAjout[1] = bid; g_partielPris[1] = false; }
              }
            if(nA > 0 && nA < MaxRenforts() && !PenteBloque(true) && g_dernierAjout[0] > 0.0
               && cl[0] < g_dernierAjout[0])
              {
               double la = LotCran(nA);
               double sa = (InpSLposeInit > 0 ? NiveauSLpose(true, ask, bid) : 0.0);
               if(PeutRenforcer(true, nA, la) && trade.Buy(la, _Symbol, 0.0, sa, 0.0, "CSG A" + IntegerToString(nA + 1)))
                 { g_dernierAjout[0] = ask; g_partielPris[0] = false; }
              }
           }
        }
     }

   // 18 decembre : avec InpEntreeHorsPct > 0 on n'entre plus au CONTACT,
   // mais seulement une fois le prix SORTI du canal de ce % de sa largeur.
   double hors = (InpEntreeHorsPct > 0.0)
                 ? (g_haut - g_bas) * InpEntreeHorsPct / 100.0 : 0.0;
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
   bool toucheHaut = (bid >= g_xh + hors - tol);
   bool toucheBas  = (ask - EcartPrix() <= g_xb - hors + tol);

   // --- RE-INTEGRATION DU CANAL (18 decembre) -------------------------------
   // Le prix doit SORTIR d au moins InpReintegrPct % de la largeur, puis
   // REVENIR dedans dans les InpReintegrMax bougies. On remplace alors la
   // condition de touche : sorti par le haut puis revenu -> vente ; sorti par
   // le bas puis revenu -> achat.
   if(InpReintegr)
     {
      double larg0 = g_haut - g_bas;
      double marge = larg0 * InpReintegrPct / 100.0;
      datetime bNow = iTime(_Symbol, Tf(InpCanalTF), 0);

      // 1) armement : le prix est franchement SORTI
      if(bid >= g_haut + marge) { g_sortiArme[1] = true; g_sortiBougie[1] = bNow; }
      if(bid <= g_bas  - marge) { g_sortiArme[0] = true; g_sortiBougie[0] = bNow; }

      // 2) peremption : le retour n est jamais venu a temps
      for(int s = 0; s < 2; s++)
        {
         if(!g_sortiArme[s]) continue;
         int ecoule = iBarShift(_Symbol, Tf(InpCanalTF), g_sortiBougie[s], false);
         if(ecoule > InpReintegrMax) g_sortiArme[s] = false;
        }

      // 3) declenchement : le prix est REVENU dans le canal
      bool reHaut = (g_sortiArme[1] && bid < g_haut);
      bool reBas  = (g_sortiArme[0] && bid > g_bas);
      if(reHaut) g_sortiArme[1] = false;
      if(reBas)  g_sortiArme[0] = false;

      toucheHaut = reHaut;   // sorti par le haut, revenu -> on vend
      toucheBas  = reBas;    // sorti par le bas,  revenu -> on achete
     }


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

   if(toucheHaut && (!InpSensUnique || nAg == 0) && (!InpDivActive || DivergenceSens() < 0) && !PenteBloque(false) && !BiaisBloque(false, nV, bid) && (InpModeRenfort == 0 ? nV < MaxRenforts() : nV == 0))
     {
      if(g_dernierAjout[1] == 0.0 || (bid - g_dernierAjout[1]) >= InpEcartMinAtr * g_atr)
        {
         double lot = LotCran(nV);
         double sl0 = (InpSLposeInit > 0 ? NiveauSLpose(false, ask, bid) : 0.0);
         double larg = g_haut - g_bas;
         if(InpSLpct > 0.0) sl0 = NormalizeDouble(ask + larg * InpSLpct / 100.0, _Digits);
         double tp0 = (InpTPpct > 0.0)
                      ? NormalizeDouble(bid - larg * InpTPpct / 100.0, _Digits) : 0.0;
         if(PeutRenforcer(false, nV, lot) && trade.Sell(lot, _Symbol, 0.0, sl0, tp0, "CSG V" + IntegerToString(nV + 1)))
           { g_dernierAjout[1] = bid; g_partielPris[1] = false; g_entrees++; }
        }
     }
   // achat sur la ligne basse (idem)
   if(toucheBas && (!InpSensUnique || nVg == 0) && (!InpDivActive || DivergenceSens() > 0) && !PenteBloque(true) && !BiaisBloque(true, nA, bid) && (InpModeRenfort == 0 ? nA < MaxRenforts() : nA == 0))
     {
      if(g_dernierAjout[0] == 0.0 || (g_dernierAjout[0] - ask) >= InpEcartMinAtr * g_atr)
        {
         double lot = LotCran(nA);
         double sl0 = (InpSLposeInit > 0 ? NiveauSLpose(true, ask, bid) : 0.0);
         double larg = g_haut - g_bas;
         if(InpSLpct > 0.0) sl0 = NormalizeDouble(bid - larg * InpSLpct / 100.0, _Digits);
         double tp0 = (InpTPpct > 0.0)
                      ? NormalizeDouble(ask + larg * InpTPpct / 100.0, _Digits) : 0.0;
         if(PeutRenforcer(true, nA, lot) && trade.Buy(lot, _Symbol, 0.0, sl0, tp0, "CSG A" + IntegerToString(nA + 1)))
           { g_dernierAjout[0] = ask; g_partielPris[0] = false; g_entrees++; }
        }
     }
  }
//+------------------------------------------------------------------+
