//+------------------------------------------------------------------+
//|                                          FvgLiquidityEngine.mq5  |
//|                                                             Queu |
//|                                                                  |
//|  FVG LIQUIDITY ENGINE -- NAS100 (symbole configurable)           |
//|                                                                  |
//|  FR : Les Fair Value Gaps ne sont pas traites comme des signaux  |
//|  isoles mais comme des desequilibres de liquidite, lus dans leur |
//|  contexte : structure HTF, zones de liquidite (PDH/PDL, sessions,|
//|  equal highs/lows, swings), order blocks, sweeps, sessions et    |
//|  confirmation LTF. Chaque FVG recoit un score de qualite 0-100 ; |
//|  l'entree exige un score minimum ET N confluences sur 5.         |
//|  EN : FVGs are read as liquidity imbalances in context (HTF      |
//|  structure, liquidity pools, order blocks, sweeps, sessions, LTF |
//|  confirmation). Each FVG gets a 0-100 quality score; entry needs |
//|  a minimum score AND N of 5 confluences.                         |
//|                                                                  |
//|  Hierarchie / hierarchy :                                        |
//|    HTF (H1) : biais (BOS/CHoCH + HH/HL), premium / discount      |
//|    MTF (M15): FVG prioritaires, order blocks, liquidite          |
//|    LTF (M5) : contact, confirmation (rejet, engulfing,           |
//|               absorption), entree, stop, gestion                 |
//|                                                                  |
//|  Les 5 confluences / the 5 confluences :                         |
//|    C1 structure HTF alignee / HTF structure aligned              |
//|    C2 FVG dans une zone de liquidite ou un order block           |
//|    C3 contact pendant une session volatile (Londres, NY, overlap)|
//|    C4 confirmation LTF (rejet, engulfing, absorption)            |
//|    C5 chasse de stops recente du cote oppose (stop hunt fait)    |
//|                                                                  |
//|  Aucun regard vers le futur : tout est calcule sur des bougies   |
//|  FERMEES ; un pivot n'existe qu'apres ses bougies de droite.     |
//|  No look-ahead: closed bars only; pivots only once confirmed.    |
//|                                                                  |
//|  MESURE (obligatoire pour savoir si l'idee a un avantage) :      |
//|  chaque contact d'un FVG M15 donne un trade fictif (TOUCH) avec  |
//|  son score et ses 5 criteres ; chaque decision d'entree aussi    |
//|  (OK) ; plus une reference HASARD. tools/fvgle_analyze.py        |
//|  compare au hasard APPARIE PAR HEURE ET PAR SENS.                |
//|                                                                  |
//|  Par defaut : SIGNAUX SEULEMENT (InpTradeEnabled = false).       |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#property description "FVG Liquidity Engine : FVG + liquidite + structure + sessions, score 0-100, 5 confluences, NAS100"

#include <Trade/Trade.mqh>

#define LE_VERSION "FVGLE-1.00"

//+------------------------------------------------------------------+
//| Enumerations                                                      |
//+------------------------------------------------------------------+
enum ENUM_LE_TIMEMODE
  {
   LE_TIME_NY_ALIGNED = 0, // Serveur = NY + N h (PU Prime : 7)
   LE_TIME_AUTO       = 1, // Auto (direct) ; repli aligne en testeur
   LE_TIME_MANUAL     = 2  // Decalage GMT fixe (+1 h l'ete US si coche)
  };

enum ENUM_LE_PROFILE
  {
   LE_CONSERVATIVE = 0, // Conservateur : 4 confluences sur 5, score >= InpMinScore + 10
   LE_AGGRESSIVE   = 1, // Agressif : 3 confluences sur 5, score >= InpMinScore
   LE_CUSTOM       = 2  // Personnalise : InpMinConfluences, InpMinScore
  };

enum ENUM_LE_ENTRY
  {
   LE_ENTRY_MARKET = 0, // Au marche, a la cloture de la bougie de confirmation
   LE_ENTRY_LIMIT  = 1  // Ordre limite au milieu du FVG (CE), pose a l'approche
  };

enum ENUM_LE_STOP
  {
   LE_STOP_STRUCTURE = 0, // Au-dela du dernier swing LTF
   LE_STOP_FVG_EDGE  = 1, // Au-dela du bord oppose du FVG
   LE_STOP_WIDEST    = 2  // Le plus eloigne des deux
  };

//+------------------------------------------------------------------+
//| Parametres / inputs                                               |
//+------------------------------------------------------------------+
input group "=== Symbole et timeframes / Symbol & timeframes ==="
input string          InpSymbol       = "";        // Symbole (vide = celui du graphique ; ex. NAS100, US100)
input ENUM_TIMEFRAMES InpHTF          = PERIOD_H1; // HTF : biais et structure
input ENUM_TIMEFRAMES InpMTF          = PERIOD_M15;// MTF : FVG prioritaires, order blocks, liquidite
input ENUM_TIMEFRAMES InpLTF          = PERIOD_M5; // LTF : contact, confirmation, entree
input int             InpPivotHTF     = 3;         // Longueur des pivots HTF
input int             InpPivotMTF     = 2;         // Longueur des pivots MTF
input int             InpPivotLTF     = 2;         // Longueur des pivots LTF
input int             InpATRPeriod    = 14;        // Periode ATR (chaque timeframe)

input group "=== Reglages FVG / FVG settings ==="
input double InpFvgMinATR         = 0.25;      // Taille min (x ATR de son timeframe)
input double InpFvgMaxATR         = 3.0;       // Taille max (au-dela : bougie de news, ignore)
input int    InpFvgMaxAgeBars     = 96;        // Age max (bougies de son timeframe ; 96 M15 = 24 h)
input double InpFvgMaxDistATR     = 4.0;       // Distance max prix -> FVG pour l'afficher / poser une limite (x ATR MTF)
input double InpFvgMaxFillPct     = 75.0;      // Remplissage max avant de rejeter le FVG (%)
input bool   InpUseReactionFvg    = true;      // Accepter les FVG de reaction (deja touches une fois, ont rebondi)

input group "=== Score de qualite 0-100 / quality score ==="
input double InpWSize             = 20;        // Poids : taille relative a l'ATR
input double InpWAge              = 15;        // Poids : fraicheur
input double InpWStructure        = 15;        // Poids : position premium / discount HTF
input double InpWLiquidity        = 20;        // Poids : liquidite ou order block autour
input double InpWReaction         = 10;        // Poids : etat (frais / reaction)
input double InpWCascade          = 10;        // Bonus : FVG Cascade (HTF/MTF/LTF alignes)
input double InpWSweep            = 15;        // Bonus : sweep de liquidite + FVG oppose
input int    InpMinScore          = 55;        // Score minimum (profils Agressif et Personnalise)

input group "=== Confluence ==="
input ENUM_LE_PROFILE InpProfile  = LE_CONSERVATIVE; // Profil
input int    InpMinConfluences    = 3;         // Personnalise : confluences requises sur 5
input double InpLiqZoneATR        = 0.75;      // C2 : FVG a moins de X ATR MTF d'un niveau de liquidite
input double InpEqTolATR          = 0.10;      // Equal highs/lows : tolerance (x ATR MTF)
input int    InpEqLookbackMTF     = 64;        // Equal highs/lows : profondeur (bougies MTF)
input int    InpSweepLookbackMTF  = 12;        // C5 / Sweep+FVG : sweep dans les X bougies MTF
input int    InpConfirmBars       = 3;         // C4 : bougies LTF pour confirmer apres le contact
input double InpAbsorbVolMult     = 1.8;       // Absorption : volume tick >= X fois la moyenne 20
input double InpPinWickPct        = 55.0;      // Rejet : meche >= X % de la bougie

input group "=== Entree et sorties / entry & exits ==="
input ENUM_LE_ENTRY InpEntryMode  = LE_ENTRY_MARKET; // Type d'entree
input int    InpLimitExpiryBars   = 6;         // Limite : expiration (bougies LTF)
input ENUM_LE_STOP InpStopMode    = LE_STOP_WIDEST; // Placement du stop
input double InpStopBufferATR     = 0.20;      // Buffer au-dela du stop (x ATR LTF)
input double InpStopMinATR        = 1.0;       // Distance de stop min (x ATR LTF)
input double InpStopMaxATR        = 4.0;       // Distance de stop max (x ATR LTF ; au-dela : refus)
input double InpTP1_R             = 1.0;       // TP partiel 1 (R)
input double InpTP1_Pct           = 40.0;      // % du volume initial ferme a TP1
input double InpTP2_R             = 2.0;       // TP partiel 2 (R)
input double InpTP2_Pct           = 30.0;      // % du volume initial ferme a TP2
input bool   InpSmartBE           = true;      // Break-even apres TP1, couvrant spread et commission
input bool   InpTrailAfterTP1     = false;     // Trail structurel des TP1 (false = apres TP2)
input double InpTrailBufferATR    = 0.20;      // Trail : buffer sous / sur le swing LTF (x ATR LTF)
   // 21 decembre : le proprietaire veut un break-even des que la position
   // gagne un montant fixe, sans attendre TP1. ATTENTION : 100 $ ne veut pas
   // dire la meme distance selon le lot -- sur NAS100.s (1 $ le point par lot)
   // c est 200 points a 0.50 lot, 35 points a 2.84 lots, 3 points a 32 lots.
   // Sous le plancher du courtier le stop est refuse : on reessaie au tick suivant.
input double InpBE_USD            = 100.0;     // Break-even des ce profit flottant, en $ (0 = inactif)
input int    InpMaxHoldBars       = 72;        // Sortie apres X bougies LTF (0 = jamais ; 72 M5 = 6 h)
input bool   InpFlatBeforeClose   = true;      // Tout fermer avant la pause quotidienne
input int    InpFlatH             = 16;        // ... a HH (heure NY)
input int    InpFlatM             = 50;        // ... et MM

input group "=== Risque / risk ==="
input bool   InpTradeEnabled      = false;     // Trading reel (false = SIGNAUX SEULEMENT)
input double InpRiskPct           = 0.5;       // Risque par trade (% du balance)
input double InpDailyLossPct      = 2.0;       // Perte journaliere max (%, realise + latent) -> pause du jour
input double InpMaxDDPct          = 8.0;       // Drawdown max depuis le plus haut -> pause jusqu'a remise a zero
input bool   InpResetDDPause      = false;     // Mettre a true une fois pour lever la pause drawdown
input bool   InpResetDayStop      = false;     // Mettre a true une fois pour lever le blocage de la journee
input int    InpMaxTradesDay      = 4;         // Trades max par jour
input int    InpMaxConsecLoss     = 3;         // Pertes consecutives max (bloque la journee)
input int    InpMaxPerDirection   = 1;         // Positions max par direction
input double InpMaxSpreadStopPct  = 10.0;      // Refus si spread > X % du stop
input double InpCommissionPerLot  = 0.0;       // Commission aller-retour par lot (devise du compte)
input ulong  InpMagic             = 20261210;  // Magic number (distinct de tous les autres EA)
input string InpComment           = "FVGLE";   // Commentaire des ordres
input ulong  InpDeviationPts      = 30;        // Deviation max (points broker)

input group "=== Sessions et filtres / session filters ==="
input ENUM_LE_TIMEMODE InpTimeMode = LE_TIME_NY_ALIGNED; // Conversion serveur -> New York
input int    InpAlignedShiftH     = 7;         // Mode aligne : serveur - NY
input int    InpManualGMTOffset   = 2;         // Mode manuel : decalage GMT du serveur
input bool   InpManualServerUsDst = true;      // Mode manuel : le serveur suit l'heure d'ete US
input bool   InpNYFirst2hOnly     = true;      // Trader UNIQUEMENT 09:30-11:30 NY
input bool   InpTradeLondonOpen   = false;     // (si pas NY seulement) Londres 02:00-05:00 NY
input bool   InpTradeNYOpen       = true;      // (si pas NY seulement) NY 09:30-11:30
input bool   InpTradeOverlap      = true;      // (si pas NY seulement) chevauchement 08:00-11:00
input bool   InpToutesHeures      = true;      // Trader a TOUTE heure (ignore les fenetres de session ; heures interdites, week-end et annonces restent actifs)
input bool   InpC1Obligatoire     = false;     // C1 (tendance HTF alignee) devient un FILTRE DUR : aucun trade si elle manque
input bool   InpSensUnique        = true;      // JAMAIS long et short en meme temps : refuse une entree si une position opposee est ouverte
input bool   InpEntreeFVG         = true;      // Trader les FVG (false = NE trader QUE les niveaux de liquidite)
input bool   InpEntreeLiquidite   = true;      // Trader aussi les NIVEAUX DE LIQUIDITE balayes (meme armement, meme re-sortie)
input double InpLiqEpaisseurATR   = 0.25;      // Epaisseur de la zone fabriquee autour du niveau balaye (x ATR MTF)
input int    InpArmeMinutes       = 30;        // Un FVG touche reste ARME ce nombre de minutes meme si le prix le traverse (0 = desactive)
input bool   InpEntreeReSortie    = true;      // Entrer quand le prix RESSORT du FVG dans son sens (au lieu d attendre une bougie de reaction dedans)
input bool   InpSessionAcquise    = true;      // C3 comptee acquise hors session volatile (sinon elle coute une confluence)
input string InpForbiddenHours    = "";        // Heures interdites NY, ex. "12:00-13:00,15:50-16:10"
input bool   InpNewsFilter        = true;      // Bloquer autour des annonces (fichier Common\Files)
input string InpNewsFile          = "VMODEL22_news.csv"; // Meme format que les autres robots
input int    InpNewsBeforeMin     = 15;        // Minutes avant
input int    InpNewsAfterMin      = 30;        // Minutes apres

input group "=== Gestion par la zone opposee (16 decembre) ==="
//--- Demande du proprietaire, mot pour mot : « je veux que la version reagisse
//    en attribuant des points de qualite a chaque fvg/liquidite pour gerer les
//    positions. Si il est long dans un fvg haussier de 80 points et arrive en
//    profit dans une poche de liquidite qui annonce une baisse, a la place de
//    closer la position il ajuste le SL plus serre en profit et rapproche aussi
//    son tp, en regardant l evolution du prix dans le fvg/poche pour decider
//    comment gerer la suite. »
//
//    Chaque zone devant la position recoit une NOTE DE QUALITE de 0 a 100.
//    Au-dessus du seuil, on pose un FREIN -- on ne ferme pas : le stop est
//    resserre dans le profit, le TP est ramene au bord de la zone. Ensuite on
//    observe ce que le prix fait DANS la zone : s il la perce, on relache le TP
//    et on laisse courir ; s il recule, le stop resserre prend la main.
input bool   InpGestZone       = false;  // gerer la position selon la zone opposee
input int    InpGestScoreMin   = 40;     //   note minimale de la zone pour reagir (0-100)
input double InpGestRmin       = 0.5;    //   profit minimal avant de reagir, en R
input double InpGestSLgardePct = 50.0;   //   garder ce % du profit courant comme stop
input double InpGestTPmargeATR = 0.15;   //   TP ramene au bord de la zone, moins X ATR
input int    InpGestObsBarres  = 3;      //   bougies LTF d observation avant de reserrer
input double InpGestPercePct   = 60.0;   //   % de la zone franchi -> percee, on relache
input double InpGestReculPct   = 40.0;   //   % de recul depuis le meilleur -> on sort

input group "=== Navette de zone en zone / zone to zone ==="
input bool   InpNavette        = false;  // la cible est la zone suivante, pas un multiple de R
input int    InpNavetteQuoi    = 2;      // 0 = FVG seuls, 1 = poches seules, 2 = les deux
input int    InpNavetteSaut    = 1;      // 1 = la zone suivante, 2 = celle d apres
input double InpNavetteMinATR  = 0.5;    // distance minimale de la cible, en ATR LTF
input bool   InpNavetteExige   = false;  // vrai = refuser l entree s il n y a aucune zone devant
input bool   InpRetourne       = false;  // fermer le sens oppose et prendre celui-ci
input double InpRetourneMarge  = 10.0;   // le nouveau score doit battre l ancien de tant de points
input int    InpRetourneBars   = 6;      // bougies LTF minimales entre deux retournements

input group "=== Visuel et journaux / visual & logs ==="
input bool   InpDrawFVG           = true;      // Dessiner les FVG valides (M15)
input bool   InpDrawLiquidity     = true;      // Dessiner les niveaux de liquidite
input bool   InpDrawBias          = true;      // Afficher le biais HTF
input bool   InpVerbose           = true;      // Journal detaille (raisons d'acceptation / de rejet)
input bool   InpWriteLogs         = true;      // CSV dans Common\Files
input string InpFilePrefix        = "FVGLE";   // Prefixe des fichiers
input string InpTestPrefix        = "BT_";     // Marqueur ajoute aux journaux DANS LE TESTEUR (jamais en direct)
input bool   InpShadowOn          = true;      // Trades fictifs (mesure)
input int    InpShadowBars        = 48;        // Horizon des trades fictifs (bougies LTF)
input double InpShadowRR          = 2.0;       // Objectif des trades fictifs (R)
input int    InpShadowRandomEvery = 6;         // Reference HASARD : 1 bougie LTF sur N (0 = off)

//+------------------------------------------------------------------+
//| Constantes et structures                                          |
//+------------------------------------------------------------------+
#define LE_HTF 0
#define LE_MTF 1
#define LE_LTF 2
#define LE_NTF 3
#define LE_BARS 500

#define FS_FRESH     0   // jamais touche / never touched
#define FS_TOUCHED   1   // touche, en cours de contact / being touched
#define FS_REACTION  2   // touche puis reparti dans son sens / touched then rejected
#define FS_DEAD      3   // invalide, trop rempli ou perime / invalid

#define LQ_PDH   0
#define LQ_PDL   1
#define LQ_ASIAH 2
#define LQ_ASIAL 3
#define LQ_LONH  4
#define LQ_LONL  5
#define LQ_EQH   6
#define LQ_EQL   7
#define LQ_SWH   8
#define LQ_SWL   9

struct RatesBuf { MqlRates r[]; };

struct TFData
  {
   bool     valid;
   datetime lastBar;
   int      n;
   double   atr;
  };

// Fair Value Gap
struct FVG
  {
   int      tf;
   int      dir;          // +1 haussier, -1 baissier
   double   top, bot;
   datetime created;      // cloture de la bougie 3
   datetime c2time;       // ouverture de la bougie centrale (deplacement)
   int      state;        // FS_*
   int      touches;      // episodes de contact termines par un rejet
   datetime touchedAt;    // debut du contact en cours (fenetre d armement)
   int      deadWhy;      // 0 vivant, 1 hauteur nulle, 2 perime, 3 cloture au-dela, 4 trop rempli
   double   fill;         // remplissage max (0..1)
   bool     used;         // a deja donne un trade
   bool     sweep;        // ne d'un sweep de liquidite oppose (Sweep + FVG)
   double   atrAtBirth;
  };

// Niveau de liquidite
struct Pool
  {
   int      type;         // LQ_*
   int      side;         // +1 = liquidite au-dessus (achats stops des vendeurs), -1 = en dessous
   double   level;
   datetime formed;
   bool     swept;
   datetime sweptAt;
  };

// Order block
struct OB
  {
   int      tf;
   int      dir;
   double   top, bot;
   datetime t;
   bool     dead;
  };

// Chasse de stops
struct Sweep
  {
   int      side;         // cote de la liquidite chassee (+1 highs, -1 lows)
   double   level;
   datetime t;            // ouverture de la bougie MTF qui a chasse
   int      type;
  };

// Candidat : un FVG MTF en contact avec le prix LTF
struct Candidate
  {
   bool     active;
   int      fvgIdx;
   datetime fvgCreated;
   int      dir;
   datetime firstTouch;   // ouverture de la bougie LTF du premier contact
   int      barsLeft;
   bool     conf4;        // C4 obtenue
   string   conf4Tag;
  };

// Evaluation complete d'un FVG a un instant donne
struct Eval
  {
   double   score;
   double   sSize, sAge, sStruct, sLiq, sState, sCascade, sSweep;
   bool     c1, c2, c3, c4, c5;
   bool     c1dur;
   int      count;
   string   liqTag;
   string   reason;
  };

struct Shadow
  {
   datetime t;
   int      dir;
   string   code;
   string   reason;
   double   entry;
   double   R;
   double   spread;
   double   score;
   int      conf;
   string   flags;        // "C1C2..." pour l'analyse
   int      bars;
   double   mfe, mae;
   string   res;
   int      btr;
   double   rf;
  };

struct PosMeta
  {
   bool     active;
   ulong    ticket;
   ulong    ident;
   int      dir;
   double   entry;
   double   dist;
   double   initVol;
   double   riskMoney;
   int      stage;        // 0, 1 (TP1 fait), 2 (TP2 fait)
   bool     beDone;
   double   beLevel;
   datetime openTime;
   double   mfe, mae;
   double   score;
   int      conf;
   string   flags;
   string   closeReason;
   int      tries;
   //--- frein de zone opposee (16 decembre)
   bool     zFrein;       // le frein est-il pose ?
   double   zHaut, zBas;  // la zone qui l a declenche
   double   zScore;       // sa note de qualite
   double   zEntree;      // le prix a l instant de la pose
   double   zMeil;        // le meilleur prix atteint depuis
   datetime zBarre;       // derniere bougie LTF comptee
   int      zBarres;      // bougies passees sous le frein
   double   zTPorig;      // le TP d avant, pour le relacher
   bool     zPercee;      // cette zone a deja ete percee : ne plus la refreiner
  };

struct NewsEvent { datetime ny; string label; };

//+------------------------------------------------------------------+
//| Variables globales                                                |
//+------------------------------------------------------------------+
CTrade      g_trade;
string      g_sym;
ENUM_TIMEFRAMES g_tfs[LE_NTF];
int         g_piv[LE_NTF];
RatesBuf    g_rb[LE_NTF];
TFData      g_tf[LE_NTF];
int         g_hAtr[LE_NTF];
FVG         g_fvg[];
Pool        g_pool[];
OB          g_ob[];
Sweep       g_sweep[];
Candidate   g_cand[];
Shadow      g_sh[];
PosMeta     g_pos[];
datetime    g_dernierRetourn = 0;   // navette : dernier retournement, pour le frein
NewsEvent   g_news[];

int         g_htfTrend = 0;     // +1 / -1 / 0
int         g_htfHH = 0;        // +1 HH+HL, -1 LH+LL
double      g_rangeHi = 0, g_rangeLo = 0;
datetime    g_lastLTF = 0;
int         g_autoOffset = 0;
string      g_fileDec, g_fileSh, g_fileTr, g_hash;
string      g_last = "-";

// journee
int         g_dayKey = 0;
double      g_dayBal = 0;
datetime    g_dayStart = 0;
int         g_dayTrades = 0;
int         g_dayConsec = 0;
bool        g_dayStop = false;
string      g_dayStopWhy = "";
double      g_peakEq = 0;
bool        g_ddPause = false;

// ordre limite en attente
ulong       g_limitTicket = 0;
datetime    g_limitExpire = 0;
int         g_limitDir = 0;
double      g_limitDist = 0;
double      g_limitScore = 0;
int         g_limitConf = 0;
string      g_limitFlags = "";

//+------------------------------------------------------------------+
//| Utilitaires                                                       |
//+------------------------------------------------------------------+
double Clamp(double v, double lo, double hi) { return v < lo ? lo : (v > hi ? hi : v); }
string DirStr(int d)       { return d > 0 ? "ACHAT" : (d < 0 ? "VENTE" : "-"); }
string TfStr(int i)        { string s = EnumToString(g_tfs[i]); return StringSubstr(s, 7); }
int    Digits_()           { return (int)SymbolInfoInteger(g_sym, SYMBOL_DIGITS); }
string FP(double v)        { return DoubleToString(v, Digits_()); }
string F2(double v)        { return DoubleToString(v, 2); }
double Bid()               { return SymbolInfoDouble(g_sym, SYMBOL_BID); }
double Ask()               { return SymbolInfoDouble(g_sym, SYMBOL_ASK); }
double Pt()                { return SymbolInfoDouble(g_sym, SYMBOL_POINT); }
bool   LogsOn()            { return InpWriteLogs && !MQLInfoInteger(MQL_OPTIMIZATION); }

double NormPrice(double p)
  {
   double ts = SymbolInfoDouble(g_sym, SYMBOL_TRADE_TICK_SIZE);
   if(ts <= 0)
      return NormalizeDouble(p, Digits_());
   return NormalizeDouble(MathRound(p / ts) * ts, Digits_());
  }

double NormVolDown(double v)
  {
   double step = SymbolInfoDouble(g_sym, SYMBOL_VOLUME_STEP);
   if(step <= 0)
      step = 0.01;
   int vd = (int)MathMax(0, MathCeil(-MathLog10(step) - 1e-9));
   return NormalizeDouble(MathFloor(v / step + 1e-9) * step, vd);
  }

string CsvSafe(string s)
  {
   StringReplace(s, ";", ",");
   StringReplace(s, "\r", " ");
   StringReplace(s, "\n", " ");
   return s;
  }

void AppendCSV(string file, string header, string line)
  {
   if(!LogsOn())
      return;
   int h = FileOpen(file, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ | FILE_SHARE_WRITE);
   if(h == INVALID_HANDLE)
      return;
   if(FileSize(h) == 0)
      FileWriteString(h, header + ";version;params\r\n");
   FileSeek(h, 0, SEEK_END);
   FileWriteString(h, line + ";" + LE_VERSION + ";" + g_hash + "\r\n");
   FileClose(h);
  }

uint Fmix32(uint h)
  {
   h ^= h >> 16;
   h *= 0x85EBCA6B;
   h ^= h >> 13;
   h *= 0xC2B2AE35;
   h ^= h >> 16;
   return h;
  }

string ParamHash()
  {
   string k = StringFormat("%d|%d|%d|%d|%d|%d|%.3f|%.3f|%d|%.2f|%.1f|%d|%.1f|%.1f|%.1f|%.1f|%.1f|%.1f|%.1f|%d|%d|%d",
                           (int)InpHTF, (int)InpMTF, (int)InpLTF, InpPivotHTF, InpPivotMTF, InpPivotLTF, InpFvgMinATR,
                           InpFvgMaxATR, InpFvgMaxAgeBars, InpFvgMaxDistATR, InpFvgMaxFillPct, (int)InpUseReactionFvg,
                           InpWSize, InpWAge, InpWStructure, InpWLiquidity, InpWReaction, InpWCascade, InpWSweep,
                           InpMinScore, (int)InpProfile, InpMinConfluences);
   k += StringFormat("|%.2f|%.2f|%d|%d|%d|%.2f|%.1f|%d|%d|%d|%.2f|%.2f|%.2f|%.2f|%.1f|%.2f|%.1f|%d|%d|%.2f|%d|%d",
                     InpLiqZoneATR, InpEqTolATR, InpEqLookbackMTF, InpSweepLookbackMTF, InpConfirmBars, InpAbsorbVolMult,
                     InpPinWickPct, (int)InpEntryMode, InpLimitExpiryBars, (int)InpStopMode, InpStopBufferATR,
                     InpStopMinATR, InpStopMaxATR, InpTP1_R, InpTP1_Pct, InpTP2_R, InpTP2_Pct, (int)InpSmartBE,
                     (int)InpTrailAfterTP1, InpTrailBufferATR, InpMaxHoldBars, (int)InpNYFirst2hOnly);
   k += StringFormat("|%d|%d|%d|%s|%d|%d|%d|%.2f|%d|%d", (int)InpTradeLondonOpen, (int)InpTradeNYOpen, (int)InpTradeOverlap + 2 * (int)InpToutesHeures + 4 * (int)InpSessionAcquise,
                     InpForbiddenHours, (int)InpNewsFilter, InpShadowBars, InpShadowRandomEvery, InpShadowRR,
                     InpMaxPerDirection, (int)InpFlatBeforeClose);
   k += StringFormat("|%d|%d|%d|%.2f", InpArmeMinutes, (int)InpEntreeReSortie, (int)InpEntreeLiquidite + 2 * (int)InpEntreeFVG + 4 * (int)InpSensUnique + 8 * (int)InpC1Obligatoire, InpLiqEpaisseurATR);
   uint h = 2166136261;
   for(int i = 0; i < StringLen(k); i++)
     {
      h ^= (uint)StringGetCharacter(k, i);
      h *= 16777619;
     }
   return StringFormat("%08X", h);
  }

//+------------------------------------------------------------------+
//| Heure New York, sessions, annonces / NY time, sessions, news      |
//+------------------------------------------------------------------+
datetime NthSunday(int year, int month, int n)
  {
   MqlDateTime s;
   ZeroMemory(s);
   s.year = year;
   s.mon = month;
   s.day = 1;
   datetime t = StructToTime(s);
   TimeToStruct(t, s);
   int first = 1 + (7 - s.day_of_week) % 7;
   return t + (datetime)((first - 1 + 7 * (n - 1)) * 86400);
  }

bool IsUsDst(datetime utc)
  {
   MqlDateTime d;
   TimeToStruct(utc, d);
   return (utc >= NthSunday(d.year, 3, 2) + 7 * 3600 && utc < NthSunday(d.year, 11, 1) + 6 * 3600);
  }

datetime UtcToNY(datetime utc) { return utc - (datetime)((IsUsDst(utc) ? 4 : 5) * 3600); }

void RefreshServerOffset()
  {
   if(InpTimeMode != LE_TIME_AUTO || MQLInfoInteger(MQL_TESTER))
      return;
   long off = (long)(TimeTradeServer() - TimeGMT());
   g_autoOffset = (int)(MathRound(off / 900.0) * 900);
  }

datetime ServerToNY(datetime srv)
  {
   int mode = (int)InpTimeMode;
   if(mode == LE_TIME_AUTO && MQLInfoInteger(MQL_TESTER))
      mode = LE_TIME_NY_ALIGNED;
   if(mode == LE_TIME_NY_ALIGNED)
      return srv - (datetime)(InpAlignedShiftH * 3600);
   datetime utc;
   if(mode == LE_TIME_AUTO)
      utc = srv - (datetime)g_autoOffset;
   else
     {
      utc = srv - (datetime)(InpManualGMTOffset * 3600);
      if(InpManualServerUsDst && IsUsDst(utc))
         utc -= 3600;
     }
   return UtcToNY(utc);
  }

int  NYMin(datetime ny)  { return (int)(((long)ny % 86400) / 60); }
int  NYDow(datetime ny)  { MqlDateTime d; TimeToStruct(ny, d); return d.day_of_week; }

// Jour de trading : de 17:00 NY a 17:00 NY / trading day 17:00-17:00 NY
int TradingDayKey(datetime ny)
  {
   MqlDateTime d;
   TimeToStruct(ny + 7 * 3600, d);
   return d.year * 10000 + d.mon * 100 + d.day;
  }

datetime TradingDayStartNY(datetime ny)
  {
   long s = (long)ny + 7 * 3600;
   return (datetime)(s - s % 86400 - 7 * 3600);
  }

bool InRange(int m, int a, int b) { return m >= a && m < b; }

// C3 : contact pendant une session a forte volatilite (independamment de l'autorisation de trader)
bool InVolatileSession(datetime ny, string &tag)
  {
   int m = NYMin(ny);
   if(InRange(m, 570, 690))  { tag = "NY open"; return true; }
   if(InRange(m, 480, 660))  { tag = "overlap Londres/NY"; return true; }
   if(InRange(m, 120, 300))  { tag = "Londres open"; return true; }
   tag = "hors session volatile";
   return false;
  }

// Heures interdites : "HH:MM-HH:MM,HH:MM-HH:MM"
bool InForbidden(datetime ny)
  {
   if(InpForbiddenHours == "")
      return false;
   string parts[];
   int n = StringSplit(InpForbiddenHours, ',', parts);
   int m = NYMin(ny);
   for(int i = 0; i < n; i++)
     {
      string ab[];
      if(StringSplit(parts[i], '-', ab) != 2)
         continue;
      string a[], b[];
      if(StringSplit(ab[0], ':', a) != 2 || StringSplit(ab[1], ':', b) != 2)
         continue;
      int ma = (int)StringToInteger(a[0]) * 60 + (int)StringToInteger(a[1]);
      int mb = (int)StringToInteger(b[0]) * 60 + (int)StringToInteger(b[1]);
      if(InRange(m, ma, mb))
         return true;
     }
   return false;
  }

void LoadNews()
  {
   ArrayResize(g_news, 0);
   if(!InpNewsFilter || !FileIsExist(InpNewsFile, FILE_COMMON))
      return;
   int h = FileOpen(InpNewsFile, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ);
   if(h == INVALID_HANDLE)
      return;
   while(!FileIsEnding(h))
     {
      string ln = FileReadString(h);
      StringTrimLeft(ln);
      StringTrimRight(ln);
      if(ln == "" || StringGetCharacter(ln, 0) == '#')
         continue;
      string f[];
      if(StringSplit(ln, ';', f) < 2 || StringToInteger(f[1]) < 3)
         continue;
      int n = ArraySize(g_news);
      ArrayResize(g_news, n + 1);
      g_news[n].ny = StringToTime(f[0]);
      g_news[n].label = (ArraySize(f) > 2) ? f[2] : "";
     }
   FileClose(h);
  }

bool NewsBlocked(datetime ny, string &lab)
  {
   for(int i = 0; i < ArraySize(g_news); i++)
     {
      long d = (long)(g_news[i].ny - ny);
      if(d <= (long)InpNewsBeforeMin * 60 && d >= -(long)InpNewsAfterMin * 60)
        {
         lab = g_news[i].label;
         return true;
        }
     }
   return false;
  }

// Autorisation de chercher une entree a l'instant ny
bool TradingWindow(datetime ny, string &why)
  {
   int dow = NYDow(ny);
   if(dow == 0 || dow == 6)
     { why = "week-end"; return false; }
   int m = NYMin(ny);
   bool ok;
   if(InpToutesHeures)
      ok = true;
   else if(InpNYFirst2hOnly)
      ok = InRange(m, 570, 690);
   else
      ok = (InpTradeNYOpen && InRange(m, 570, 690)) || (InpTradeOverlap && InRange(m, 480, 660)) ||
           (InpTradeLondonOpen && InRange(m, 120, 300));
   if(!ok)
     { why = InpNYFirst2hOnly ? "hors des 2 premieres heures de NY (09:30-11:30)" : "hors des sessions autorisees"; return false; }
   // L aplatissement d avant cloture ferme TOUT entre InpFlatH et 17:00 NY.
   // Ouvrir dans cette fenetre revient a payer un spread pour une position
   // fermee dans la minute. Collision creee le 2026-12-09 par InpToutesHeures,
   // impossible tant que la porte des heures s arretait a 11:30.
   if(InpFlatBeforeClose && m >= InpFlatH * 60 + InpFlatM && m < 17 * 60)
     { why = "fenetre d aplatissement d avant cloture"; return false; }
   if(InForbidden(ny))
     { why = "heure interdite"; return false; }
   string lab = "";
   if(InpNewsFilter && NewsBlocked(ny, lab))
     { why = "annonce economique : " + lab; return false; }
   return true;
  }

//+------------------------------------------------------------------+
//| Donnees par timeframe / per-timeframe data                        |
//+------------------------------------------------------------------+
bool UpdateTF(int i, bool &isNew)
  {
   isNew = false;
   datetime t1 = iTime(g_sym, g_tfs[i], 1);
   if(t1 <= 0)
      return false;
   if(g_tf[i].valid && t1 == g_tf[i].lastBar)
      return true;
   ArraySetAsSeries(g_rb[i].r, true);
   int n = CopyRates(g_sym, g_tfs[i], 1, LE_BARS, g_rb[i].r);
   double atr[];
   ArraySetAsSeries(atr, true);
   if(n < 60 || CopyBuffer(g_hAtr[i], 0, 1, 1, atr) != 1 || atr[0] <= 0)
     {
      g_tf[i].valid = false;
      return false;
     }
   g_tf[i].n = n;
   g_tf[i].atr = atr[0];
   g_tf[i].lastBar = t1;
   g_tf[i].valid = true;
   isNew = true;
   return true;
  }

int TfSec(int i) { return PeriodSeconds(g_tfs[i]); }

// Pivots confirmes (serie : r[0] = derniere fermee)
bool PivHigh(int i, int p, int L)
  {
   int n = g_tf[i].n;
   if(p - L < 0 || p + L > n - 1)
      return false;
   double h = g_rb[i].r[p].high;
   for(int j = 1; j <= L; j++)
      if(g_rb[i].r[p - j].high >= h || g_rb[i].r[p + j].high > h)
         return false;
   return true;
  }

bool PivLow(int i, int p, int L)
  {
   int n = g_tf[i].n;
   if(p - L < 0 || p + L > n - 1)
      return false;
   double l = g_rb[i].r[p].low;
   for(int j = 1; j <= L; j++)
      if(g_rb[i].r[p - j].low <= l || g_rb[i].r[p + j].low < l)
         return false;
   return true;
  }

// Dernier pivot LTF sous (dir>0) ou au-dessus (dir<0) d'un prix
bool LastPivotLTF(int dir, double ref, double &lvl)
  {
   int L = InpPivotLTF;
   for(int p = L; p <= g_tf[LE_LTF].n - 1 - L && p < 200; p++)
     {
      if(dir > 0 && PivLow(LE_LTF, p, L) && g_rb[LE_LTF].r[p].low < ref)
        { lvl = g_rb[LE_LTF].r[p].low; return true; }
      if(dir < 0 && PivHigh(LE_LTF, p, L) && g_rb[LE_LTF].r[p].high > ref)
        { lvl = g_rb[LE_LTF].r[p].high; return true; }
     }
   return false;
  }

//+------------------------------------------------------------------+
//| Structure HTF : biais, HH/HL, premium / discount                  |
//+------------------------------------------------------------------+
void ComputeHTFStructure()
  {
   int i = LE_HTF, n = g_tf[i].n, L = InpPivotHTF;
   int trend = 0;
   double sh = 0, sl = 0, sh1 = 0, sh2 = 0, sl1 = 0, sl2 = 0;
   bool shb = true, slb = true;
   for(int k = n - 1 - 2 * L; k >= 0; k--)
     {
      int p = k + L;                                   // pivot confirme par la cloture de k
      if(PivHigh(i, p, L)) { sh2 = sh1; sh1 = g_rb[i].r[p].high; sh = sh1; shb = false; }
      if(PivLow(i, p, L))  { sl2 = sl1; sl1 = g_rb[i].r[p].low;  sl = sl1; slb = false; }
      double c = g_rb[i].r[k].close;
      if(!shb && sh > 0 && c > sh) { trend = 1;  shb = true; }
      if(!slb && sl > 0 && c < sl) { trend = -1; slb = true; }
     }
   g_htfTrend = trend;
   g_htfHH = (sh2 > 0 && sl2 > 0) ? ((sh1 > sh2 && sl1 > sl2) ? 1 : ((sh1 < sh2 && sl1 < sl2) ? -1 : 0)) : 0;
   g_rangeHi = sh1;
   g_rangeLo = sl1;
  }

//+------------------------------------------------------------------+
//| Order blocks (HTF et MTF)                                         |
//| Bullish OB = derniere bougie baissiere avant le deplacement qui   |
//| casse un swing haut (BOS). Mort si une cloture passe sous son bas.|
//+------------------------------------------------------------------+
void BuildOBs(int i)
  {
   // retire les anciens OB de ce timeframe
   int w = 0;
   for(int j = 0; j < ArraySize(g_ob); j++)
      if(g_ob[j].tf != i)
         g_ob[w++] = g_ob[j];
   ArrayResize(g_ob, w);
   int n = g_tf[i].n, L = (i == LE_HTF) ? InpPivotHTF : InpPivotMTF;
   double sh = 0, sl = 0;
   bool shb = true, slb = true;
   for(int k = n - 1 - 2 * L; k >= 0; k--)
     {
      int p = k + L;
      if(PivHigh(i, p, L)) { sh = g_rb[i].r[p].high; shb = false; }
      if(PivLow(i, p, L))  { sl = g_rb[i].r[p].low;  slb = false; }
      double c = g_rb[i].r[k].close;
      for(int d = -1; d <= 1; d += 2)
        {
         bool brk = (d > 0) ? (!shb && sh > 0 && c > sh) : (!slb && sl > 0 && c < sl);
         if(!brk)
            continue;
         if(d > 0) shb = true; else slb = true;
         for(int q = k + 1; q <= k + 10 && q < n; q++)
           {
            bool opp = (d > 0) ? (g_rb[i].r[q].close < g_rb[i].r[q].open) : (g_rb[i].r[q].close > g_rb[i].r[q].open);
            if(!opp)
               continue;
            OB o;
            o.tf = i;
            o.dir = d;
            o.top = g_rb[i].r[q].high;
            o.bot = g_rb[i].r[q].low;
            o.t = g_rb[i].r[q].time;
            o.dead = false;
            for(int z = k - 1; z >= 0; z--)              // mitigation complete : cloture au-dela
               if((d > 0 && g_rb[i].r[z].close < o.bot) || (d < 0 && g_rb[i].r[z].close > o.top))
                 { o.dead = true; break; }
            if(!o.dead && k < 200)
              {
               int m = ArraySize(g_ob);
               ArrayResize(g_ob, m + 1);
               g_ob[m] = o;
              }
            break;
           }
        }
     }
  }

bool OverlapsOB(int dir, double top, double bot, string &tag)
  {
   for(int j = 0; j < ArraySize(g_ob); j++)
      if(!g_ob[j].dead && g_ob[j].dir == dir && g_ob[j].bot <= top && g_ob[j].top >= bot)
        { tag = "OB " + TfStr(g_ob[j].tf); return true; }
   return false;
  }

//+------------------------------------------------------------------+
//| Liquidite : PDH/PDL, sessions Asie / Londres, equal highs/lows,   |
//| swings MTF ; et chasses de stops (sweeps) sur bougies MTF fermees |
//+------------------------------------------------------------------+
string PoolName(int t)
  {
   switch(t)
     {
      case LQ_PDH:   return "PDH";
      case LQ_PDL:   return "PDL";
      case LQ_ASIAH: return "Asie haut";
      case LQ_ASIAL: return "Asie bas";
      case LQ_LONH:  return "Londres haut";
      case LQ_LONL:  return "Londres bas";
      case LQ_EQH:   return "equal highs";
      case LQ_EQL:   return "equal lows";
      case LQ_SWH:   return "swing haut";
     }
   return "swing bas";
  }

void AddPool(int type, int side, double level, datetime formed)
  {
   if(level <= 0)
      return;
   int n = ArraySize(g_pool);
   ArrayResize(g_pool, n + 1);
   g_pool[n].type = type;
   g_pool[n].side = side;
   g_pool[n].level = level;
   g_pool[n].formed = formed;
   g_pool[n].swept = false;
   g_pool[n].sweptAt = 0;
  }

void BuildLiquidity()
  {
   ArrayResize(g_pool, 0);
   ArrayResize(g_sweep, 0);
   int m = LE_MTF, n = g_tf[m].n, L = InpPivotMTF, sec = TfSec(m);
   double atr = g_tf[m].atr;
   datetime nowBar = g_rb[m].r[0].time + sec;
   // veille (jour serveur = jour NY de 17:00 a 17:00 chez un serveur aligne)
   AddPool(LQ_PDH, 1, iHigh(g_sym, PERIOD_D1, 1), iTime(g_sym, PERIOD_D1, 0));
   AddPool(LQ_PDL, -1, iLow(g_sym, PERIOD_D1, 1), iTime(g_sym, PERIOD_D1, 0));
   // sessions du jour de trading courant (a partir des bougies LTF, une fois la session terminee)
   datetime dayNY = TradingDayStartNY(ServerToNY(nowBar));
   double ah = -DBL_MAX, al = DBL_MAX, lh = -DBL_MAX, ll = DBL_MAX;
   for(int k = 0; k < g_tf[LE_LTF].n; k++)
     {
      datetime ny = ServerToNY(g_rb[LE_LTF].r[k].time);
      if(ny < dayNY)
         break;
      long mins = ((long)(ny - dayNY)) / 60;            // minutes depuis 17:00 NY
      if(mins >= 60 && mins < 540)                      // Asie : 18:00 -> 02:00 NY
        { ah = MathMax(ah, g_rb[LE_LTF].r[k].high); al = MathMin(al, g_rb[LE_LTF].r[k].low); }
      else if(mins >= 540 && mins < 900)                // Londres : 02:00 -> 08:00 NY
        { lh = MathMax(lh, g_rb[LE_LTF].r[k].high); ll = MathMin(ll, g_rb[LE_LTF].r[k].low); }
     }
   long nowMins = ((long)(ServerToNY(nowBar) - dayNY)) / 60;
   datetime srvDay = nowBar - (datetime)((long)(ServerToNY(nowBar) - dayNY));
   if(nowMins >= 540 && ah > -DBL_MAX) { AddPool(LQ_ASIAH, 1, ah, srvDay + 540 * 60); AddPool(LQ_ASIAL, -1, al, srvDay + 540 * 60); }
   if(nowMins >= 900 && lh > -DBL_MAX) { AddPool(LQ_LONH, 1, lh, srvDay + 900 * 60); AddPool(LQ_LONL, -1, ll, srvDay + 900 * 60); }
   // swings et equal highs/lows MTF (confirmes)
   double ph[], pl[];
   datetime th[], tl[];
   ArrayResize(ph, 0); ArrayResize(pl, 0); ArrayResize(th, 0); ArrayResize(tl, 0);
   for(int p = L; p <= MathMin(n - 1 - L, InpEqLookbackMTF); p++)
     {
      datetime conf = g_rb[m].r[p - L].time + sec;      // confirme a la cloture de p-L
      if(PivHigh(m, p, L)) { int q = ArraySize(ph); ArrayResize(ph, q + 1); ArrayResize(th, q + 1); ph[q] = g_rb[m].r[p].high; th[q] = conf; }
      if(PivLow(m, p, L))  { int q = ArraySize(pl); ArrayResize(pl, q + 1); ArrayResize(tl, q + 1); pl[q] = g_rb[m].r[p].low;  tl[q] = conf; }
     }
   for(int a = 0; a < ArraySize(ph); a++)
     {
      if(a < 3)
         AddPool(LQ_SWH, 1, ph[a], th[a]);
      for(int b = a + 1; b < ArraySize(ph); b++)
         if(MathAbs(ph[a] - ph[b]) <= InpEqTolATR * atr)
           { AddPool(LQ_EQH, 1, MathMax(ph[a], ph[b]), th[a]); break; }
     }
   for(int a = 0; a < ArraySize(pl); a++)
     {
      if(a < 3)
         AddPool(LQ_SWL, -1, pl[a], tl[a]);
      for(int b = a + 1; b < ArraySize(pl); b++)
         if(MathAbs(pl[a] - pl[b]) <= InpEqTolATR * atr)
           { AddPool(LQ_EQL, -1, MathMin(pl[a], pl[b]), tl[a]); break; }
     }
   // balayage des bougies MTF posterieures a la formation : sweep (meche au-dela, cloture en deca) ou cassure
   for(int j = 0; j < ArraySize(g_pool); j++)
     {
      for(int k = n - 1; k >= 0; k--)
        {
         if(g_rb[m].r[k].time < g_pool[j].formed)
            continue;
         bool pierce = (g_pool[j].side > 0) ? (g_rb[m].r[k].high > g_pool[j].level) : (g_rb[m].r[k].low < g_pool[j].level);
         if(!pierce)
            continue;
         // La zone n est fabriquee qu a la TRANSITION vers balaye. Sans ce
         // garde, la boucle rejouant tout l historique a chaque bougie MTF
         // refabriquait une zone a chaque passage pour les niveaux deja
         // balayes : fuite observee en direct le 2026-12-09 a 16h25, le
         // niveau 26814.40 naissant deux fois en sept minutes.
         bool premier = !g_pool[j].swept;
         g_pool[j].swept = true;
         g_pool[j].sweptAt = g_rb[m].r[k].time;
         if(premier)
            ZoneLiquidite(j, g_rb[m].r[k].time);
         bool back = (g_pool[j].side > 0) ? (g_rb[m].r[k].close < g_pool[j].level) : (g_rb[m].r[k].close > g_pool[j].level);
         if(back)
           {
            int s = ArraySize(g_sweep);
            ArrayResize(g_sweep, s + 1);
            g_sweep[s].side = g_pool[j].side;
            g_sweep[s].level = g_pool[j].level;
            g_sweep[s].t = g_rb[m].r[k].time;
            g_sweep[s].type = g_pool[j].type;
           }
         break;
        }
     }
  }

// Sweep du cote oppose (side == -dir) dans les InpSweepLookbackMTF bougies MTF avant t
bool RecentSweep(int dir, datetime t, string &tag)
  {
   int span = InpSweepLookbackMTF * TfSec(LE_MTF);
   for(int s = 0; s < ArraySize(g_sweep); s++)
      if(g_sweep[s].side == -dir && g_sweep[s].t <= t && t - g_sweep[s].t <= span)
        { tag = "sweep " + PoolName(g_sweep[s].type); return true; }
   return false;
  }

// Niveau de liquidite le plus proche de la zone [bot, top] (0 si chevauchement)
double NearestPool(double top, double bot, string &tag)
  {
   double best = DBL_MAX;
   for(int j = 0; j < ArraySize(g_pool); j++)
     {
      double lv = g_pool[j].level;
      double d = (lv >= bot && lv <= top) ? 0 : MathMin(MathAbs(lv - top), MathAbs(lv - bot));
      if(d < best)
        { best = d; tag = PoolName(g_pool[j].type) + (g_pool[j].swept ? " (balaye)" : ""); }
     }
   return best;
  }

//+------------------------------------------------------------------+
//| Fair Value Gaps : detection 3 bougies et etats                    |
//|                                                                   |
//| Haussier : bas(bougie 3) > haut(bougie 1) -> zone [haut1, bas3].  |
//| Baissier : haut(bougie 3) < bas(bougie 1) -> zone [haut3, bas1].  |
//| (bougie 1 = la plus ancienne, 3 = la plus recente ; c'est la      |
//| definition standard, l'enonce inversait les indices.)             |
//| Filtres : taille entre InpFvgMinATR et InpFvgMaxATR x ATR, age,   |
//| remplissage. Etats : FRAIS -> TOUCHE -> REACTION (sorti dans son  |
//| sens) -> TOUCHE ... ; MORT si cloture au-dela du bord oppose,     |
//| remplissage > InpFvgMaxFillPct ou age > InpFvgMaxAgeBars.         |
//+------------------------------------------------------------------+
int FindFvg(int tf, int dir, datetime created)
  {
   for(int j = 0; j < ArraySize(g_fvg); j++)
      if(g_fvg[j].tf == tf && g_fvg[j].dir == dir && g_fvg[j].created == created)
         return j;
   return -1;
  }

// Applique une bougie (LTF ou du meme TF). Retourne +1 si nouveau contact (FRAIS ou REACTION -> TOUCHE).
int ApplyBar(FVG &f, const MqlRates &b, int tfSec)
  {
   if(f.state == FS_DEAD || b.time < f.created)
      return 0;
   double h = f.top - f.bot;
   if(h <= 0)
     { f.state = FS_DEAD; f.deadWhy = 1; return 0; }
   long age = (long)(b.time - f.created) / tfSec;
   if(age > InpFvgMaxAgeBars)
     { f.state = FS_DEAD; f.deadWhy = 2; return 0; }
   bool inZone = (f.dir > 0) ? (b.low <= f.top) : (b.high >= f.bot);
   bool dead = (f.dir > 0) ? (b.close < f.bot) : (b.close > f.top);
   double fill = (f.dir > 0) ? (f.top - b.low) / h : (b.high - f.bot) / h;
   if(inZone)
      f.fill = MathMax(f.fill, Clamp(fill, 0, 1));
   // Fenetre d armement : un FVG deja touche survit a la traversee pendant
   // InpArmeMinutes. Sans ca, un prix qui plonge sous la zone et remonte tue
   // le FVG avant d avoir pu en ressortir -- le cas observe le 9 decembre 2026
   // a 15:25 (contact 15:20, score 76, mort 5 minutes plus tard).
   bool arme = (InpArmeMinutes > 0 && f.state == FS_TOUCHED && f.touchedAt > 0 &&
                (long)(b.time - f.touchedAt) <= (long)InpArmeMinutes * 60);
   if((dead || f.fill * 100.0 > InpFvgMaxFillPct) && !arme)
     { f.state = FS_DEAD; f.deadWhy = dead ? 3 : 4; return 0; }
   if(f.state == FS_TOUCHED)
     {
      bool left = (f.dir > 0) ? (b.low > f.top) : (b.high < f.bot);   // reparti dans son sens
      if(left)
        {
         f.state = FS_REACTION; f.touches++; f.touchedAt = 0;
         return 2;   // RE-SORTIE : la zone a tenu, le prix en est ressorti dans son sens
        }
      return 0;
     }
   if(inZone && (f.state == FS_FRESH || f.state == FS_REACTION))
     {
      f.state = FS_TOUCHED;
      f.touchedAt = b.time;
      return 1;
     }
   return 0;
  }

// Fabrique une zone echangeable a partir d un niveau de liquidite balaye.
// Elle est rangee dans le MEME tableau que les FVG, donc elle herite sans rien
// dupliquer de l armement de 30 minutes, de l entree a la re-sortie, du compte
// des confluences, du placement du stop et des deux TP partiels.
// Demande du proprietaire du compte le 2026-12-09 : le graphique montrait 18
// niveaux de liquidite et 0 FVG vivant, donc le moteur regardait une carte
// vide pendant que le prix balayait des creux egaux et repartait.
void ZoneLiquidite(int ip, datetime quand)
  {
   if(!InpEntreeLiquidite)
      return;
   double atr = g_tf[LE_MTF].atr;
   if(atr <= 0.0 || InpLiqEpaisseurATR <= 0.0)
      return;
   // liquidite EN DESSOUS (side < 0) balayee -> on attend un retour vers le HAUT
   int dir = (g_pool[ip].side > 0) ? -1 : 1;
   double lvl = g_pool[ip].level, e = InpLiqEpaisseurATR * atr, top, bot;
   if(dir > 0) { top = lvl; bot = lvl - e; }
   else        { bot = lvl; top = lvl + e; }
   if(FindFvg(LE_MTF, dir, quand) >= 0)
      return;
   FVG f;
   f.tf = LE_MTF;
   f.dir = dir;
   f.top = top;
   f.bot = bot;
   f.created = quand;
   f.c2time = quand;
   f.state = FS_FRESH;
   f.touchedAt = 0;
   f.deadWhy = 0;
   f.touches = 0;
   f.fill = 0;
   f.used = false;
   f.sweep = true;            // nee d un balayage, par construction
   f.atrAtBirth = atr;
   int n = ArraySize(g_fvg);
   ArrayResize(g_fvg, n + 1);
   g_fvg[n] = f;
   if(InpVerbose)
      PrintFormat("[FVGLE] ZONE LIQUIDITE %s nee du balayage du niveau %.2f | zone %.2f-%.2f (%.2f ATR)",
                  DirStr(dir), lvl, bot, top, InpLiqEpaisseurATR);
  }

void DetectFVG(int i, datetime prev)
  {
   if(!InpEntreeFVG)
      return;   // isolation : seules les zones de liquidite alimentent le moteur
   int n = g_tf[i].n, sec = TfSec(i);
   double atr = g_tf[i].atr;
   int maxK = MathMin(n - 3, InpFvgMaxAgeBars);
   for(int k = maxK; k >= 0; k--)
     {
      if(prev > 0 && g_rb[i].r[k].time <= prev)
         continue;
      MqlRates c1 = g_rb[i].r[k + 2], c2 = g_rb[i].r[k + 1], c3 = g_rb[i].r[k];
      int dir = 0;
      double top = 0, bot = 0;
      if(c3.low > c1.high)       { dir = 1;  bot = c1.high; top = c3.low; }
      else if(c3.high < c1.low)  { dir = -1; top = c1.low;  bot = c3.high; }
      if(dir == 0)
         continue;
      double sz = top - bot;
      datetime created = c3.time + sec;
      if(FindFvg(i, dir, created) >= 0)
         continue;
      if(sz < InpFvgMinATR * atr || sz > InpFvgMaxATR * atr)
        {
         if(InpVerbose && i == LE_MTF && prev > 0)
            PrintFormat("[FVGLE] FVG %s %s rejete a la naissance : taille %.2f ATR hors [%.2f ; %.2f]",
                        TfStr(i), DirStr(dir), sz / atr, InpFvgMinATR, InpFvgMaxATR);
         continue;
        }
      FVG f;
      f.tf = i;
      f.dir = dir;
      f.top = top;
      f.bot = bot;
      f.created = created;
      f.c2time = c2.time;
      f.state = FS_FRESH;
      f.touchedAt = 0;
      f.deadWhy = 0;
      f.touches = 0;
      f.fill = 0;
      f.used = false;
      f.atrAtBirth = atr;
      string tg = "";
      f.sweep = RecentSweep(dir, c2.time, tg);           // deplacement ne apres une chasse oppose
      // historique : rejoue les bougies deja fermees de son timeframe
      for(int j = k - 1; j >= 0 && f.state != FS_DEAD; j--)
         ApplyBar(f, g_rb[i].r[j], sec);
      if(f.state == FS_DEAD)
         continue;
      int m = ArraySize(g_fvg);
      ArrayResize(g_fvg, m + 1);
      g_fvg[m] = f;
     }
  }

void CompactFVG()
  {
   int w = 0;
   for(int j = 0; j < ArraySize(g_fvg); j++)
     {
      if(g_fvg[j].state == FS_DEAD)
         continue;
      g_fvg[w++] = g_fvg[j];
     }
   ArrayResize(g_fvg, w);
  }

//+------------------------------------------------------------------+
//| Score de qualite 0-100 et confluences                             |
//+------------------------------------------------------------------+
// Cascade : FVG du meme sens, vivants, qui chevauchent la zone sur HTF et/ou LTF
double CascadeFactor(const FVG &f, string &tag)
  {
   bool h = false, l = false;
   for(int j = 0; j < ArraySize(g_fvg); j++)
     {
      if(g_fvg[j].state == FS_DEAD || g_fvg[j].dir != f.dir || g_fvg[j].tf == f.tf)
         continue;
      if(g_fvg[j].bot <= f.top && g_fvg[j].top >= f.bot)
        {
         if(g_fvg[j].tf == LE_HTF) h = true;
         if(g_fvg[j].tf == LE_LTF) l = true;
        }
     }
   tag = (h ? "HTF " : "") + (l ? "LTF" : "");
   return (h ? 0.6 : 0.0) + (l ? 0.4 : 0.0);
  }

// C4 : confirmation sur la bougie LTF fermee b (rejet, engulfing, absorption)
bool LTFConfirm(int dir, const FVG &f, string &tag)
  {
   if(g_tf[LE_LTF].n < 25)
      return false;
   MqlRates b = g_rb[LE_LTF].r[0], p = g_rb[LE_LTF].r[1];
   double rng = b.high - b.low;
   if(rng <= 0)
      return false;
   double body = MathAbs(b.close - b.open);
   bool intoZone = (dir > 0) ? (b.low <= f.top) : (b.high >= f.bot);
   // rejet : longue meche dans le FVG, cloture dans la bonne moitie
   double wick = (dir > 0) ? MathMin(b.open, b.close) - b.low : b.high - MathMax(b.open, b.close);
   if(intoZone && wick >= InpPinWickPct / 100.0 * rng && ((dir > 0) ? b.close >= b.low + 0.5 * rng : b.close <= b.high - 0.5 * rng))
     { tag = "rejet"; return true; }
   // engulfing
   bool eng = (dir > 0) ? (b.close > b.open && p.close < p.open && b.close >= p.open && b.open <= p.close)
                        : (b.close < b.open && p.close > p.open && b.close <= p.open && b.open >= p.close);
   if(eng && body > MathAbs(p.close - p.open))
     { tag = "engulfing"; return true; }
   // absorption : volume tick eleve, petit corps, cloture du bon cote (l'agresseur est absorbe)
   double avg = 0;
   for(int k = 1; k <= 20; k++)
      avg += (double)g_rb[LE_LTF].r[k].tick_volume;
   avg /= 20.0;
   if(intoZone && avg > 0 && (double)b.tick_volume >= InpAbsorbVolMult * avg && body <= 0.35 * rng &&
      ((dir > 0) ? b.close >= b.low + 0.5 * rng : b.close <= b.high - 0.5 * rng))
     { tag = "absorption"; return true; }
   return false;
  }

int RequiredConfluences() { return InpProfile == LE_CONSERVATIVE ? 4 : (InpProfile == LE_AGGRESSIVE ? 3 : InpMinConfluences); }
int RequiredScore()       { return InpProfile == LE_CONSERVATIVE ? InpMinScore + 10 : InpMinScore; }

void Evaluate(const FVG &f, datetime atTime, bool c4, Eval &e)
  {
   double atr = g_tf[LE_MTF].atr;
   // taille : ideale entre 0,5 et 1,5 ATR
   double r = (f.top - f.bot) / MathMax(f.atrAtBirth, 1e-9);
   double vs = (r < 0.5) ? Clamp((r - InpFvgMinATR) / MathMax(0.5 - InpFvgMinATR, 1e-9), 0, 1)
                         : (r <= 1.5 ? 1.0 : Clamp((InpFvgMaxATR - r) / MathMax(InpFvgMaxATR - 1.5, 1e-9), 0, 1));
   e.sSize = InpWSize * vs;
   // fraicheur
   double age = (double)(atTime - f.created) / TfSec(f.tf);
   e.sAge = InpWAge * Clamp(1.0 - age / InpFvgMaxAgeBars, 0, 1);
   // premium / discount : un FVG haussier vaut mieux sous l'equilibre du range HTF
   double mid = (f.top + f.bot) / 2.0;
   if(g_rangeHi > g_rangeLo && g_rangeLo > 0)
     {
      double eq = (g_rangeHi + g_rangeLo) / 2.0;
      e.sStruct = InpWStructure * ((f.dir > 0) ? (mid <= eq ? 1.0 : 0.0) : (mid >= eq ? 1.0 : 0.0));
     }
   else
      e.sStruct = InpWStructure * 0.5;
   // liquidite / order block
   string lt = "", ot = "";
   double dl = NearestPool(f.top, f.bot, lt);
   bool ob = OverlapsOB(f.dir, f.top, f.bot, ot);
   double vl = ob ? 1.0 : Clamp(1.0 - (dl - InpLiqZoneATR * atr) / MathMax(InpLiqZoneATR * atr, 1e-9), 0, 1);
   if(dl <= InpLiqZoneATR * atr)
      vl = 1.0;
   e.sLiq = InpWLiquidity * vl;
   e.liqTag = ob ? ot : (dl < DBL_MAX ? lt + StringFormat(" a %.2f ATR", dl / atr) : "aucune");
   // etat
   e.sState = InpWReaction * (1.0 - 0.5 * f.fill) * (f.touches == 0 ? 1.0 : (InpUseReactionFvg ? 0.8 : 0.0));
   // bonus
   string ct = "";
   e.sCascade = InpWCascade * CascadeFactor(f, ct);
   e.sSweep = f.sweep ? InpWSweep : 0.0;
   e.score = MathMin(100.0, e.sSize + e.sAge + e.sStruct + e.sLiq + e.sState + e.sCascade + e.sSweep);
   // confluences
   string st = "", sw = "";
   e.c1 = (g_htfTrend == f.dir);
   e.c2 = ob || dl <= InpLiqZoneATR * atr || f.sweep;
   e.c3 = InVolatileSession(ServerToNY(atTime), st) || InpSessionAcquise;
   e.c4 = c4;
   e.c5 = RecentSweep(f.dir, atTime, sw) || f.sweep;
   e.count = (int)e.c1 + (int)e.c2 + (int)e.c3 + (int)e.c4 + (int)e.c5;
   // C1 en filtre dur. Par defaut faux : les 5 trades clos du 2026-12-09/10
   // montrent que les 2 gagnants (+2,43 R et +1,45 R) etaient des VENTES sans
   // C1, et que le seul trade AVEC C1 a perdu (-0,53 R). 5 trades ne prouvent
   // rien : ce drapeau existe pour MESURER la question, pas pour la trancher.
   e.c1dur = (InpC1Obligatoire && !e.c1);
   e.reason = StringFormat("score %.0f (taille %.0f, age %.0f, structure %.0f, liquidite %.0f [%s], etat %.0f, cascade %.0f%s, sweep %.0f)",
                           e.score, e.sSize, e.sAge, e.sStruct, e.sLiq, e.liqTag, e.sState, e.sCascade,
                           ct == "" ? "" : " [" + ct + "]", e.sSweep);
  }

string Flags(const Eval &e)
  {
   return (e.c1 ? "C1" : "") + (e.c2 ? "C2" : "") + (e.c3 ? "C3" : "") + (e.c4 ? "C4" : "") + (e.c5 ? "C5" : "");
  }

//+------------------------------------------------------------------+
//| Journaux / logs                                                   |
//+------------------------------------------------------------------+
string DecHeader()
  {
   return "heure_serveur;heure_ny;evenement;sens;tf;fvg_bas;fvg_haut;score;confluences;criteres;tendance_htf;spread;raison";
  }

string ShHeader()
  {
   return "touch_ny;sens;code;raison;entree;r_pts;r_brut_pts;spread_pts;score;confluences;criteres;resultat;"
          "bougies_resultat;r_final;mfe_r;mae_r";
  }

string TrHeader()
  {
   return "ouverture_ny;fermeture_ny;sens;score;confluences;criteres;entree;sl;dist;lot;risque;paliers;mfe_r;mae_r;"
          "profit;profit_r;sortie;ticket";
  }

void LogDec(string ev, int dir, int tf, double bot, double top, double score, int conf, string flags, string reason)
  {
   g_last = ev + (dir != 0 ? " " + DirStr(dir) : "") + " : " + reason;
   if(InpVerbose)
      PrintFormat("[FVGLE] %s %s %s | %s", ev, DirStr(dir), tf >= 0 ? TfStr(tf) : "", reason);
   datetime srv = TimeCurrent();
   string line = TimeToString(srv, TIME_DATE | TIME_SECONDS) + ";" + TimeToString(ServerToNY(srv), TIME_DATE | TIME_SECONDS) + ";" +
                 ev + ";" + DirStr(dir) + ";" + (tf >= 0 ? TfStr(tf) : "") + ";" + (tf >= 0 ? FP(bot) : "") + ";" +
                 (tf >= 0 ? FP(top) : "") + ";" + (score >= 0 ? DoubleToString(score, 0) : "") + ";" +
                 (conf >= 0 ? IntegerToString(conf) : "") + ";" + flags + ";" + IntegerToString(g_htfTrend) + ";" +
                 FP(Ask() - Bid()) + ";" + CsvSafe(reason);
   AppendCSV(g_fileDec, DecHeader(), line);
  }

//+------------------------------------------------------------------+
//| Stop, taille de lot / stop & lot size                             |
//+------------------------------------------------------------------+
// Stop au-dela de la structure LTF et/ou du bord oppose du FVG, + buffer ATR, borne en ATR LTF.
bool ComputeStop(int dir, double entry, double zTop, double zBot, double spread, double &sl, double &dist, string &why)
  {
   double atr = g_tf[LE_LTF].atr, buf = InpStopBufferATR * atr;
   double s1 = 0, s2 = 0, lvl = 0;
   if(LastPivotLTF(dir, dir > 0 ? entry : entry - spread, lvl))
      s1 = (dir > 0) ? lvl - buf : lvl + buf + spread;
   if(zTop > zBot)
      s2 = (dir > 0) ? zBot - buf : zTop + buf + spread;
   double s;
   if(InpStopMode == LE_STOP_STRUCTURE || s2 == 0)
      s = s1;
   else if(InpStopMode == LE_STOP_FVG_EDGE || s1 == 0)
      s = s2;
   else
      s = (dir > 0) ? MathMin(s1, s2) : MathMax(s1, s2);
   if(s <= 0)
     { why = "aucun niveau de stop"; return false; }
   double d = (dir > 0) ? entry - s : s - entry;
   if(d <= 0)
     { why = "stop du mauvais cote"; return false; }
   if(d > InpStopMaxATR * atr)
     { why = StringFormat("stop trop large (%.2f ATR > %.2f)", d / atr, InpStopMaxATR); return false; }
   if(d < InpStopMinATR * atr)
     {
      d = InpStopMinATR * atr;
      s = (dir > 0) ? entry - d : entry + d;
     }
   sl = NormPrice(s);
   dist = MathAbs(entry - sl);
   return true;
  }

bool ComputeLot(int dir, double entry, double sl, double &lot, double &risk, string &why)
  {
   double budget = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPct / 100.0;
   double pr = 0, loss = 0;
   if(OrderCalcProfit(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, g_sym, 1.0, entry, sl, pr) && pr < 0)
      loss = -pr;
   else
     {
      double tv = SymbolInfoDouble(g_sym, SYMBOL_TRADE_TICK_VALUE_LOSS), ts = SymbolInfoDouble(g_sym, SYMBOL_TRADE_TICK_SIZE);
      if(tv <= 0 || ts <= 0)
        { why = "valeur du tick indisponible"; return false; }
      loss = MathAbs(entry - sl) / ts * tv;
     }
   loss += MathMax(0.0, InpCommissionPerLot);
   double vmin = SymbolInfoDouble(g_sym, SYMBOL_VOLUME_MIN), vmax = SymbolInfoDouble(g_sym, SYMBOL_VOLUME_MAX);
   lot = NormVolDown(budget / loss);
   if(lot < vmin - 1e-9)
     { why = StringFormat("lot minimum %.2f depasse le risque (%.2f > %.2f)", vmin, vmin * loss, budget); return false; }
   if(vmax > 0 && lot > vmax)
      lot = NormVolDown(vmax);
   double margin = 0;
   if(OrderCalcMargin(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, g_sym, lot, entry, margin) &&
      margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     { why = "marge insuffisante"; return false; }
   risk = lot * loss;
   return true;
  }

//+------------------------------------------------------------------+
//| Trades fictifs / shadow trades (mesure)                           |
//+------------------------------------------------------------------+
void AddShadow(datetime t, int dir, string code, string reason, double entry, double R, double score, int conf, string flags)
  {
   if(!InpShadowOn || MQLInfoInteger(MQL_OPTIMIZATION) || dir == 0 || R <= 0)
      return;
   int n = ArraySize(g_sh);
   ArrayResize(g_sh, n + 1, 64);
   g_sh[n].t = t;
   g_sh[n].dir = dir;
   g_sh[n].code = code;
   g_sh[n].reason = reason;
   g_sh[n].entry = entry;
   g_sh[n].R = R;
   g_sh[n].spread = Ask() - Bid();
   g_sh[n].score = score;
   g_sh[n].conf = conf;
   g_sh[n].flags = flags;
   g_sh[n].bars = 0;
   g_sh[n].mfe = 0;
   g_sh[n].mae = 0;
   g_sh[n].res = "";
   g_sh[n].btr = 0;
   g_sh[n].rf = 0;
  }

// Regle fixe : +InpShadowRR R ou -1 R (les deux dans la meme bougie = perte), sinon valorisation apres l'horizon
void UpdateShadows(const MqlRates &b)
  {
   int n = ArraySize(g_sh), w = 0;
   for(int k = 0; k < n; k++)
     {
      if(b.time > g_sh[k].t && g_sh[k].res == "")
        {
         double R = g_sh[k].R;
         int d = g_sh[k].dir;
         double fav = (d > 0) ? (b.high - g_sh[k].entry) / R : (g_sh[k].entry - b.low) / R;
         double adv = (d > 0) ? (b.low - g_sh[k].entry) / R : (g_sh[k].entry - b.high) / R;
         g_sh[k].bars++;
         g_sh[k].mfe = MathMax(g_sh[k].mfe, fav);
         g_sh[k].mae = MathMin(g_sh[k].mae, adv);
         if(adv <= -1.0)                    { g_sh[k].res = "SL";    g_sh[k].rf = -1.0; }
         else if(fav >= InpShadowRR)        { g_sh[k].res = "TP";    g_sh[k].rf = InpShadowRR; }
         else if(g_sh[k].bars >= InpShadowBars) { g_sh[k].res = "TEMPS"; g_sh[k].rf = d * (b.close - g_sh[k].entry) / R; }
         if(g_sh[k].res != "")
           {
            g_sh[k].btr = g_sh[k].bars;
            string line = TimeToString(ServerToNY(g_sh[k].t), TIME_DATE | TIME_MINUTES) + ";" + DirStr(d) + ";" + g_sh[k].code + ";" +
                          CsvSafe(g_sh[k].reason) + ";" + FP(g_sh[k].entry) + ";" + F2(R) + ";" + F2(R) + ";" + F2(g_sh[k].spread) + ";" +
                          DoubleToString(g_sh[k].score, 0) + ";" + IntegerToString(g_sh[k].conf) + ";" + g_sh[k].flags + ";" +
                          g_sh[k].res + ";" + IntegerToString(g_sh[k].btr) + ";" + DoubleToString(g_sh[k].rf, 3) + ";" +
                          DoubleToString(g_sh[k].mfe, 3) + ";" + DoubleToString(g_sh[k].mae, 3);
            AppendCSV(g_fileSh, ShHeader(), line);
            continue;
           }
        }
      if(w != k)
         g_sh[w] = g_sh[k];
      w++;
     }
   if(w != n)
      ArrayResize(g_sh, w, 64);
  }

//+------------------------------------------------------------------+
//| Journee, drawdown, protections / day, drawdown, protections       |
//+------------------------------------------------------------------+
string GVN(string k) { return "FVGLE_" + g_sym + "_" + IntegerToString((long)InpMagic) + "_" + k; }
double GVG(string k, double d = 0) { string n = GVN(k); return GlobalVariableCheck(n) ? GlobalVariableGet(n) : d; }
void   GVS(string k, double v) { GlobalVariableSet(GVN(k), v); }

void SaveDay()
  {
   GVS("day", g_dayKey);
   GVS("dbal", g_dayBal);
   GVS("dstart", (double)g_dayStart);
   GVS("dtr", g_dayTrades);
   GVS("dcons", g_dayConsec);
   GVS("dstop", g_dayStop ? 1 : 0);
   GVS("peak", g_peakEq);
   GVS("ddp", g_ddPause ? 1 : 0);
  }

void CheckDay()
  {
   datetime now = TimeCurrent(), ny = ServerToNY(now);
   int key = TradingDayKey(ny);
   if(key != g_dayKey)
     {
      g_dayKey = key;
      g_dayBal = AccountInfoDouble(ACCOUNT_BALANCE);
      g_dayStart = now - (datetime)((long)(ny - TradingDayStartNY(ny)));
      g_dayTrades = 0;
      g_dayConsec = 0;
      g_dayStop = false;
      g_dayStopWhy = "";
      SaveDay();
     }
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq > g_peakEq)
     { g_peakEq = eq; GVS("peak", g_peakEq); }
   if(!g_ddPause && g_peakEq > 0 && (g_peakEq - eq) / g_peakEq * 100.0 >= InpMaxDDPct)
     {
      g_ddPause = true;
      SaveDay();
      LogDec("PAUSE_DRAWDOWN", 0, -1, 0, 0, -1, -1, "", StringFormat("drawdown %.2f %% depuis le plus haut %.2f : pause jusqu'a InpResetDDPause=true",
             (g_peakEq - eq) / g_peakEq * 100.0, g_peakEq));
     }
  }

double DayPnL()
  {
   double sum = 0;
   if(HistorySelect(g_dayStart, TimeCurrent() + 60))
      for(int k = 0; k < HistoryDealsTotal(); k++)
        {
         ulong d = HistoryDealGetTicket(k);
         if(d == 0 || HistoryDealGetString(d, DEAL_SYMBOL) != g_sym || (ulong)HistoryDealGetInteger(d, DEAL_MAGIC) != InpMagic)
            continue;
         sum += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_COMMISSION) +
                HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_FEE);
        }
   for(int k = PositionsTotal() - 1; k >= 0; k--)
     {
      ulong t = PositionGetTicket(k);
      if(t > 0 && PositionGetString(POSITION_SYMBOL) == g_sym && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic)
         sum += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
     }
   return sum;
  }

int CountDir(int dir)
  {
   int c = 0;
   for(int k = PositionsTotal() - 1; k >= 0; k--)
     {
      ulong t = PositionGetTicket(k);
      if(t == 0 || PositionGetString(POSITION_SYMBOL) != g_sym || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      int pd = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
      if(pd == dir)
         c++;
     }
   if(g_limitTicket > 0 && g_limitDir == dir)
      c++;
   return c;
  }

bool RiskGate(int dir, string &why)
  {
   if(g_ddPause)                         { why = "pause drawdown"; return false; }
   if(g_dayStop)                         { why = "journee bloquee : " + g_dayStopWhy; return false; }
   if(g_dayTrades >= InpMaxTradesDay)    { why = StringFormat("max trades du jour (%d)", InpMaxTradesDay); return false; }
   if(g_dayConsec >= InpMaxConsecLoss)   { why = StringFormat("max pertes consecutives (%d)", InpMaxConsecLoss); return false; }
   if(CountDir(dir) >= InpMaxPerDirection) { why = "deja une position dans ce sens"; return false; }
   // Sens unique. Observe en direct le 2026-12-09 : vente 4,54 a 26874,00 a
   // 16h34 puis achat 2,68 a 26876,90 a 16h40, soit deux spreads et deux
   // commissions payes pour une exposition nette moindre, et deux stops
   // opposes dont l un se fera prendre pendant que l autre court.
   // InpMaxPerDirection ne voyait que le MEME sens.
   if(InpSensUnique && CountDir(-dir) > 0)
     { why = "position opposee deja ouverte (sens unique)"; return false; }
   return true;
  }

//+------------------------------------------------------------------+
//| Positions / position management                                   |
//+------------------------------------------------------------------+
string PK(ulong t, string k) { return "p" + IntegerToString((long)t) + "_" + k; }

void SavePos(int i)
  {
   ulong t = g_pos[i].ticket;
   GVS(PK(t, "dist"), g_pos[i].dist);
   GVS(PK(t, "vol"), g_pos[i].initVol);
   GVS(PK(t, "risk"), g_pos[i].riskMoney);
   GVS(PK(t, "stage"), g_pos[i].stage);
   GVS(PK(t, "be"), g_pos[i].beDone ? 1 : 0);
   GVS(PK(t, "mfe"), g_pos[i].mfe);
   GVS(PK(t, "mae"), g_pos[i].mae);
   GVS(PK(t, "score"), g_pos[i].score);
   GVS(PK(t, "conf"), g_pos[i].conf);
   GVS(PK(t, "zfr"), g_pos[i].zFrein ? 1 : 0);
   GVS(PK(t, "ztp"), g_pos[i].zTPorig);
  }

int FindPos(ulong ticket)
  {
   for(int i = 0; i < ArraySize(g_pos); i++)
      if(g_pos[i].ticket == ticket)
         return i;
   return -1;
  }

// Prend en charge toute position du magic non encore suivie (entree au marche, limite executee, redemarrage)
void TrackPositions(double dist = 0, double risk = 0, double score = -1, int conf = -1, string flags = "")
  {
   for(int k = PositionsTotal() - 1; k >= 0; k--)
     {
      ulong t = PositionGetTicket(k);
      if(t == 0 || PositionGetString(POSITION_SYMBOL) != g_sym || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      if(FindPos(t) >= 0)
         continue;
      int i = ArraySize(g_pos);
      ArrayResize(g_pos, i + 1);
      g_pos[i].active = true;
      g_pos[i].ticket = t;
      g_pos[i].ident = (ulong)PositionGetInteger(POSITION_IDENTIFIER);
      g_pos[i].dir = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
      g_pos[i].entry = PositionGetDouble(POSITION_PRICE_OPEN);
      g_pos[i].openTime = (datetime)PositionGetInteger(POSITION_TIME);
      double sl = PositionGetDouble(POSITION_SL);
      g_pos[i].dist = GVG(PK(t, "dist"), dist > 0 ? dist : (sl > 0 ? MathAbs(g_pos[i].entry - sl) : g_tf[LE_LTF].atr));
      g_pos[i].initVol = GVG(PK(t, "vol"), PositionGetDouble(POSITION_VOLUME));
      g_pos[i].riskMoney = GVG(PK(t, "risk"), risk);
      g_pos[i].stage = (int)GVG(PK(t, "stage"), 0);
      g_pos[i].beDone = GVG(PK(t, "be"), 0) > 0.5;
      g_pos[i].mfe = GVG(PK(t, "mfe"), 0);
      g_pos[i].mae = GVG(PK(t, "mae"), 0);
      g_pos[i].score = GVG(PK(t, "score"), score);
      g_pos[i].conf = (int)GVG(PK(t, "conf"), conf);
      g_pos[i].flags = flags;
      g_pos[i].closeReason = "";
      g_pos[i].tries = 0;
      g_pos[i].beLevel = 0;
      if(g_pos[i].riskMoney <= 0 && sl > 0)
        {
         double pr = 0;
         if(OrderCalcProfit(g_pos[i].dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, g_sym, g_pos[i].initVol, g_pos[i].entry, sl, pr) && pr < 0)
            g_pos[i].riskMoney = -pr;
        }
      SavePos(i);
      if(g_limitTicket > 0 && dist == 0 && !OrderSelect(g_limitTicket))   // limite executee
        {
         g_pos[i].score = g_limitScore;
         g_pos[i].conf = g_limitConf;
         g_pos[i].flags = g_limitFlags;
         g_limitTicket = 0;
         g_dayTrades++;
         SaveDay();
         LogDec("LIMITE_EXECUTEE", g_pos[i].dir, LE_MTF, 0, 0, g_pos[i].score, g_pos[i].conf, g_pos[i].flags, "ticket " + IntegerToString((long)t));
        }
     }
  }

double CurR(int i)
  {
   if(g_pos[i].dist <= 0)
      return 0;
   return (g_pos[i].dir > 0) ? (Bid() - g_pos[i].entry) / g_pos[i].dist : (g_pos[i].entry - Ask()) / g_pos[i].dist;
  }

bool Tighten(int i, double newSL, string tag)
  {
   if(!PositionSelectByTicket(g_pos[i].ticket))
      return false;
   newSL = NormPrice(newSL);
   double cur = PositionGetDouble(POSITION_SL), ts = SymbolInfoDouble(g_sym, SYMBOL_TRADE_TICK_SIZE);
   if(cur > 0 && ((g_pos[i].dir > 0 && newSL <= cur + ts * 0.5) || (g_pos[i].dir < 0 && newSL >= cur - ts * 0.5)))
      return true;                                     // jamais d'eloignement du stop
   long lvl = (long)MathMax((double)SymbolInfoInteger(g_sym, SYMBOL_TRADE_STOPS_LEVEL), (double)SymbolInfoInteger(g_sym, SYMBOL_TRADE_FREEZE_LEVEL));
   if((g_pos[i].dir > 0 && Bid() - newSL <= lvl * Pt()) || (g_pos[i].dir < 0 && newSL - Ask() <= lvl * Pt()))
      return false;
   if(!g_trade.PositionModify(g_pos[i].ticket, newSL, PositionGetDouble(POSITION_TP)))
      return false;
   LogDec(tag, g_pos[i].dir, -1, 0, 0, -1, -1, "", "stop " + FP(cur) + " -> " + FP(newSL));
   return true;
  }

void Partial(int i, double pct, string tag)
  {
   if(!PositionSelectByTicket(g_pos[i].ticket))
      return;
   double vol = PositionGetDouble(POSITION_VOLUME), vmin = SymbolInfoDouble(g_sym, SYMBOL_VOLUME_MIN);
   double v = NormVolDown(g_pos[i].initVol * pct / 100.0);
   if(v < vmin - 1e-9 || vol - v < vmin - 1e-9)
     {
      LogDec(tag, g_pos[i].dir, -1, 0, 0, -1, -1, "", "partiel impossible (lot minimum) : palier franchi sans fermeture");
      return;
     }
   if(g_trade.PositionClosePartial(g_pos[i].ticket, v))
      LogDec(tag, g_pos[i].dir, -1, 0, 0, -1, -1, "", StringFormat("ferme %.2f lot a %.2f R", v, CurR(i)));
  }

void ClosePos(int i, string why)
  {
   if(!PositionSelectByTicket(g_pos[i].ticket))
      return;
   g_pos[i].closeReason = why;
   if(g_trade.PositionClose(g_pos[i].ticket))
      LogDec("SORTIE", g_pos[i].dir, -1, 0, 0, -1, -1, "", why + StringFormat(" a %.2f R", CurR(i)));
  }

// Break-even "intelligent" : couvre spread deja paye et commission (net >= 0 au stop)
double SmartBE(int i)
  {
   double comm = 0, pr = 0;
   if(InpCommissionPerLot > 0 && OrderCalcProfit(ORDER_TYPE_BUY, g_sym, 1.0, g_pos[i].entry, g_pos[i].entry + 1.0, pr) && pr > 0)
      comm = InpCommissionPerLot / pr;                 // en prix
   double tick = SymbolInfoDouble(g_sym, SYMBOL_TRADE_TICK_SIZE);
   return (g_pos[i].dir > 0) ? g_pos[i].entry + comm + tick : g_pos[i].entry - comm - tick;
  }

void Finalize(int i)
  {
   if(!HistorySelectByPosition(g_pos[i].ident) && ++g_pos[i].tries < 50)
      return;
   double profit = 0;
   datetime ct = 0;
   long reason = -1;
   bool found = false;
   for(int k = 0; k < HistoryDealsTotal(); k++)
     {
      ulong d = HistoryDealGetTicket(k);
      if(d == 0 || (ulong)HistoryDealGetInteger(d, DEAL_POSITION_ID) != g_pos[i].ident)
         continue;
      profit += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_COMMISSION) +
                HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_FEE);
      long en = HistoryDealGetInteger(d, DEAL_ENTRY);
      if(en == DEAL_ENTRY_OUT || en == DEAL_ENTRY_OUT_BY || en == DEAL_ENTRY_INOUT)
        {
         datetime t = (datetime)HistoryDealGetInteger(d, DEAL_TIME);
         if(t >= ct) { ct = t; reason = HistoryDealGetInteger(d, DEAL_REASON); found = true; }
        }
     }
   if(!found && ++g_pos[i].tries < 50)
      return;
   string ex = g_pos[i].closeReason;
   if(ex == "")
      ex = (reason == DEAL_REASON_SL) ? (g_pos[i].stage >= 2 ? "TRAIL" : (g_pos[i].beDone ? "BE" : "SL")) : (reason == DEAL_REASON_TP ? "TP" : "AUTRE");
   double r = g_pos[i].riskMoney > 0 ? profit / g_pos[i].riskMoney : 0;
   if(profit < 0)
      g_dayConsec++;
   else if(profit > 0)
      g_dayConsec = 0;
   if(g_dayConsec >= InpMaxConsecLoss && !g_dayStop)
     { g_dayStop = true; g_dayStopWhy = StringFormat("%d pertes consecutives", g_dayConsec); }
   SaveDay();
   string pal = g_pos[i].stage == 0 ? "aucun" : (g_pos[i].stage == 1 ? "TP1" : "TP1+TP2");
   double sl = (g_pos[i].dir > 0) ? g_pos[i].entry - g_pos[i].dist : g_pos[i].entry + g_pos[i].dist;
   string line = TimeToString(ServerToNY(g_pos[i].openTime), TIME_DATE | TIME_MINUTES) + ";" +
                 TimeToString(ServerToNY(ct > 0 ? ct : TimeCurrent()), TIME_DATE | TIME_MINUTES) + ";" + DirStr(g_pos[i].dir) + ";" +
                 DoubleToString(g_pos[i].score, 0) + ";" + IntegerToString(g_pos[i].conf) + ";" + g_pos[i].flags + ";" +
                 FP(g_pos[i].entry) + ";" + FP(sl) + ";" + F2(g_pos[i].dist) + ";" + DoubleToString(g_pos[i].initVol, 2) + ";" +
                 F2(g_pos[i].riskMoney) + ";" + pal + ";" + F2(g_pos[i].mfe) + ";" + F2(g_pos[i].mae) + ";" + F2(profit) + ";" +
                 F2(r) + ";" + ex + ";" + IntegerToString((long)g_pos[i].ticket);
   AppendCSV(g_fileTr, TrHeader(), line);
   LogDec("BILAN", g_pos[i].dir, -1, 0, 0, g_pos[i].score, g_pos[i].conf, g_pos[i].flags, StringFormat("%s : %.2f (%.2f R)", ex, profit, r));
   GlobalVariablesDeleteAll(GVN("p" + IntegerToString((long)g_pos[i].ticket) + "_"));
   g_pos[i].active = false;
  }

// A chaque tick ; newBar = une bougie LTF vient de fermer (trail structurel, duree)
void ManageAll(bool newBar)
  {
   TrackPositions();
   datetime ny = ServerToNY(TimeCurrent());
   bool flat = InpFlatBeforeClose && NYMin(ny) >= InpFlatH * 60 + InpFlatM && NYMin(ny) < 17 * 60;
   double dayLim = -g_dayBal * InpDailyLossPct / 100.0;
   bool dayLoss = g_dayBal > 0 && (newBar || ArraySize(g_pos) > 0) && DayPnL() <= dayLim;   // historique : pas a chaque tick
   if(dayLoss && !g_dayStop)
     {
      g_dayStop = true;
      g_dayStopWhy = StringFormat("perte journaliere <= %.2f", dayLim);
      SaveDay();
      LogDec("STOP_JOUR", 0, -1, 0, 0, -1, -1, "", g_dayStopWhy);
     }
   for(int i = 0; i < ArraySize(g_pos); i++)
     {
      if(!g_pos[i].active)
         continue;
      if(!PositionSelectByTicket(g_pos[i].ticket))
        { Finalize(i); continue; }
      double r = CurR(i);
      g_pos[i].mfe = MathMax(g_pos[i].mfe, r);
      g_pos[i].mae = MathMin(g_pos[i].mae, r);
      if(flat)       { ClosePos(i, "FIN_DE_SEANCE"); continue; }
      if(dayLoss)    { ClosePos(i, "PERTE_JOUR"); continue; }
      if(newBar && InpMaxHoldBars > 0 && TimeCurrent() - g_pos[i].openTime >= (long)InpMaxHoldBars * TfSec(LE_LTF))
        { ClosePos(i, "DUREE_MAX"); continue; }
      // --- BREAK-EVEN EN DOLLARS (21 decembre). Des que le profit flottant de la
      // position atteint InpBE_USD, le stop passe au seuil de rentabilite, sans
      // attendre TP1. Le niveau est celui de SmartBE, qui couvre deja la commission
      // et un tick. Tighten refuse un stop trop pres du marche et rend false : on
      // reessaie alors au tick suivant, et beDone reste faux.
      if(InpBE_USD > 0 && !g_pos[i].beDone)
        {
         double flot = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
         if(flot >= InpBE_USD)
           {
            double niv = SmartBE(i);
            if(Tighten(i, niv, "BE_USD"))
               g_pos[i].beDone = true;
            else
               if(newBar)
                 {
                  long pl = (long)MathMax((double)SymbolInfoInteger(g_sym, SYMBOL_TRADE_STOPS_LEVEL),
                                          (double)SymbolInfoInteger(g_sym, SYMBOL_TRADE_FREEZE_LEVEL));
                  LogDec("BE_USD_REFUSE", g_pos[i].dir, -1, 0, 0, -1, -1, "",
                         StringFormat("profit %.2f $ atteint mais le break-even %.2f est trop pres du marche (plancher %d points) -- nouvel essai au tick suivant",
                                      flot, niv, (int)pl));
                 }
           }
        }
      if(g_pos[i].stage == 0 && r >= InpTP1_R)
        {
         Partial(i, InpTP1_Pct, "TP1");
         g_pos[i].stage = 1;
        }
      if(g_pos[i].stage >= 1 && InpSmartBE && !g_pos[i].beDone)
        {
         if(Tighten(i, SmartBE(i), "BE"))
            g_pos[i].beDone = true;                    // sinon : nouvel essai au tick suivant
        }
      if(g_pos[i].stage == 1 && r >= InpTP2_R)
        {
         Partial(i, InpTP2_Pct, "TP2");
         g_pos[i].stage = 2;
        }
      if(newBar && g_pos[i].stage >= (InpTrailAfterTP1 ? 1 : 2))
        {
         double lvl = 0, spread = Ask() - Bid();
         if(LastPivotLTF(g_pos[i].dir, g_pos[i].dir > 0 ? Bid() : Ask(), lvl))
            Tighten(i, g_pos[i].dir > 0 ? lvl - InpTrailBufferATR * g_tf[LE_LTF].atr : lvl + InpTrailBufferATR * g_tf[LE_LTF].atr + spread, "TRAIL");
        }
      GererZone(i, newBar);
      SavePos(i);
     }
   int w = 0;
   for(int i = 0; i < ArraySize(g_pos); i++)
      if(g_pos[i].active)
         g_pos[w++] = g_pos[i];
   ArrayResize(g_pos, w);
   // ordre limite expire
   if(g_limitTicket > 0 && TimeCurrent() > g_limitExpire)
     {
      if(OrderSelect(g_limitTicket) && g_trade.OrderDelete(g_limitTicket))
         LogDec("LIMITE_EXPIREE", g_limitDir, LE_MTF, 0, 0, g_limitScore, g_limitConf, g_limitFlags, "non executee a temps");
      g_limitTicket = 0;
     }
  }

//+------------------------------------------------------------------+
//| Entree / entry                                                    |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  LA NOTE DE QUALITE D UNE ZONE (0-100).                           |
//|                                                                   |
//|  Cinq composantes, chacune justifiee :                            |
//|   - taille  (0-30) : une zone epaisse resiste plus qu une mince.  |
//|                      Le proprietaire parle d un « fvg de 80       |
//|                      points » : la taille est bien ce qu il       |
//|                      regarde en premier.                          |
//|   - fraicheur (0-25) : une zone jamais touchee a encore tous ses  |
//|                      ordres ; une zone deja rejetee les a perdus. |
//|   - unite de temps (0-20) : une zone M15 engage plus de monde     |
//|                      qu une zone M5.                              |
//|   - balayage (0-15) : nee d un sweep, donc d une prise de         |
//|                      liquidite reelle et pas d un simple trou.    |
//|   - proximite (0-10) : plus elle est proche, plus elle est        |
//|                      immediate.                                   |
//+------------------------------------------------------------------+
double NoteFvg(int k, double px, double atr)
  {
   double h = g_fvg[k].top - g_fvg[k].bot;
   if(h <= 0.0 || atr <= 0.0)
      return 0.0;
   double n = 30.0 * MathMin(1.0, h / (1.5 * atr));
   if(g_fvg[k].state == FS_FRESH)         n += 25.0;
   else if(g_fvg[k].state == FS_TOUCHED)  n += 12.0;
   else if(g_fvg[k].state == FS_REACTION) n += 5.0;
   n += (g_fvg[k].tf == LE_MTF ? 20.0 : (g_fvg[k].tf == LE_HTF ? 20.0 : 8.0));
   if(g_fvg[k].sweep)
      n += 15.0;
   double mil = 0.5 * (g_fvg[k].top + g_fvg[k].bot);
   n += 10.0 * MathMax(0.0, 1.0 - MathAbs(px - mil) / (2.0 * atr));
   return MathMin(100.0, n);
  }

//--- Une poche de liquidite non balayee : c est un aimant, et son balayage
//    retourne le prix. C est exactement le cas que decrit le proprietaire --
//    « une poche de liquidite qui annonce une baisse ». Elle n a pas de hauteur
//    propre : on lui donne l epaisseur deja utilisee ailleurs dans ce robot.
double NotePoche(int k, double px, double atr)
  {
   if(atr <= 0.0)
      return 0.0;
   double n = 30.0;                                  // l aimant vaut la taille
   n += (g_pool[k].swept ? 5.0 : 25.0);              // fraicheur
   n += 15.0;                                        // un niveau, pas un trou
   n += 10.0 * MathMax(0.0, 1.0 - MathAbs(px - g_pool[k].level) / (2.0 * atr));
   return MathMin(100.0, n);
  }

//+------------------------------------------------------------------+
//|  LA ZONE OPPOSEE LA PLUS PROCHE, et sa note.                      |
//|                                                                   |
//|  Pour une position LONGUE, ce qui parle contre elle au-dessus du  |
//|  prix : un FVG BAISSIER, ou une poche de liquidite non balayee    |
//|  (side > 0). Symetrique pour une position courte.                 |
//|  Rend la zone qui CONTIENT le prix si elle existe, sinon rien :   |
//|  le frein ne se pose que lorsque le prix est DEDANS.              |
//+------------------------------------------------------------------+
bool ZoneOpposee(int dir, double px, double &sc, double &haut, double &bas, string &quoi)
  {
   double atr = g_tf[LE_LTF].atr;
   if(atr <= 0.0)
      return false;
   sc = -1.0;
   for(int k = 0; k < ArraySize(g_fvg); k++)
     {
      if(g_fvg[k].state == FS_DEAD)      continue;
      if(g_fvg[k].dir == dir)            continue;      // elle va dans notre sens
      if(px < g_fvg[k].bot || px > g_fvg[k].top) continue;
      double n = NoteFvg(k, px, atr);
      if(n > sc)
        { sc = n; haut = g_fvg[k].top; bas = g_fvg[k].bot; quoi = "FVG " + (g_fvg[k].dir > 0 ? "haussier" : "baissier"); }
     }
   double e = InpLiqEpaisseurATR * atr;
   for(int k = 0; k < ArraySize(g_pool); k++)
     {
      if(g_pool[k].swept)                continue;      // deja prise
      if(g_pool[k].side != dir)          continue;      // pas devant nous
      double t = g_pool[k].level + 0.5 * e, b = g_pool[k].level - 0.5 * e;
      if(px < b || px > t)               continue;
      double n = NotePoche(k, px, atr);
      if(n > sc)
        { sc = n; haut = t; bas = b; quoi = "poche " + PoolName(g_pool[k].type); }
     }
   return (sc >= 0.0);
  }

//+------------------------------------------------------------------+
//|  LE FREIN. On ne ferme pas : on resserre le stop dans le profit,  |
//|  on ramene le TP au bord de la zone, puis on OBSERVE.             |
//+------------------------------------------------------------------+
void GererZone(int i, bool newBar)
  {
   if(!InpGestZone)
      return;
   if(!PositionSelectByTicket(g_pos[i].ticket))
      return;
   double atr = g_tf[LE_LTF].atr;
   if(atr <= 0.0)
      return;
   int    dir = g_pos[i].dir;
   double px  = (dir > 0 ? Bid() : Ask());

   //================= 1) le frein n est pas pose : faut-il le poser ? ========
   if(!g_pos[i].zFrein)
     {
      if(CurR(i) < InpGestRmin)
         return;                                        // pas encore en profit
      double sc = 0, haut = 0, bas = 0; string quoi = "";
      if(!ZoneOpposee(dir, px, sc, haut, bas, quoi))
         return;
      if(sc < (double)InpGestScoreMin)
         return;
      //--- 16 decembre : SANS CE GARDE, le frein oscille. Le prix perce la zone a
      //    60 %, le frein se relache (zFrein = false) ; au tick suivant ce meme
      //    bloc retrouve LA MEME zone, son bord est encore devant le prix, donc il
      //    repose le frein -- et le bloc 2 le relache aussitot. Deux
      //    PositionModify par tick, en boucle. On refuse donc la zone deja percee ;
      //    une zone NEUVE, elle, freine tout de suite.
      if(g_pos[i].zPercee && MathAbs(haut - g_pos[i].zHaut) < Pt()
         && MathAbs(bas - g_pos[i].zBas) < Pt())
         return;
      //--- le TP resserre : le bord de la zone, moins une marge. S il est deja
      //    derriere le prix, la zone est franchie : rien a freiner.
      double tp = (dir > 0 ? haut - InpGestTPmargeATR * atr : bas + InpGestTPmargeATR * atr);
      if((dir > 0 && tp <= px) || (dir < 0 && tp >= px))
         return;
      //--- le stop resserre : garder une part du profit courant.
      double gain = (px - g_pos[i].entry) * dir;
      double sl   = g_pos[i].entry + dir * gain * InpGestSLgardePct / 100.0;
      g_pos[i].zTPorig = PositionGetDouble(POSITION_TP);
      if(g_trade.PositionModify(g_pos[i].ticket, PositionGetDouble(POSITION_SL), NormPrice(tp)))
         g_pos[i].zFrein = true;
      else
         return;                                        // nouvel essai au tick suivant
      Tighten(i, sl, "FREIN_SL");
      g_pos[i].zHaut   = haut;
      g_pos[i].zBas    = bas;
      g_pos[i].zScore  = sc;
      g_pos[i].zEntree = px;
      g_pos[i].zMeil   = px;
      g_pos[i].zBarre  = 0;
      g_pos[i].zBarres = 0;
      g_pos[i].zPercee = false;
      LogDec("FREIN_POSE", dir, -1, bas, haut, sc, g_pos[i].conf, "",
             StringFormat("%s note %.0f | TP %s -> %s | SL %s", quoi, sc,
                          FP(g_pos[i].zTPorig), FP(tp), FP(sl)));
      return;
     }

   //================= 2) le frein est pose : on observe ======================
   if((dir > 0 && px > g_pos[i].zMeil) || (dir < 0 && px < g_pos[i].zMeil))
      g_pos[i].zMeil = px;
   if(newBar)
     {
      datetime b = iTime(g_sym, g_tfs[LE_LTF], 0);
      if(b != g_pos[i].zBarre)
        { g_pos[i].zBarre = b; g_pos[i].zBarres++; }
     }
   double prof = g_pos[i].zHaut - g_pos[i].zBas;
   if(prof <= 0.0)
      return;

   //--- a) la zone est PERCEE : le prix l a traversee dans notre sens. Elle a
   //    parle et elle a eu tort. On relache le TP et on laisse courir ; le stop
   //    resserre, lui, reste -- Tighten n eloigne jamais un stop.
   double franchi = (dir > 0 ? (px - g_pos[i].zBas) : (g_pos[i].zHaut - px)) / prof;
   if(franchi >= InpGestPercePct / 100.0)
     {
      if(g_trade.PositionModify(g_pos[i].ticket, PositionGetDouble(POSITION_SL), g_pos[i].zTPorig))
        {
         g_pos[i].zFrein = false;
         g_pos[i].zPercee = true;      // ne plus refreiner sur celle-ci
         LogDec("FREIN_RELACHE", dir, -1, g_pos[i].zBas, g_pos[i].zHaut, g_pos[i].zScore,
                g_pos[i].conf, "", StringFormat("zone percee a %.0f %% -- TP rendu a %s",
                                                100.0 * franchi, FP(g_pos[i].zTPorig)));
        }
      return;
     }

   //--- b) le prix RECULE depuis son meilleur : la zone tient. On sort.
   double avance = (g_pos[i].zMeil - g_pos[i].zEntree) * dir;
   if(avance > 0.0)
     {
      double recul = (g_pos[i].zMeil - px) * dir;
      if(recul >= avance * InpGestReculPct / 100.0)
        {
         ClosePos(i, "FREIN_RECUL");
         return;
        }
     }

   //--- c) elle ne perce pas et ne recule pas : apres N bougies, on reserre
   //    encore, en gardant une part du MEILLEUR prix au lieu du prix d entree
   //    dans la zone.
   if(g_pos[i].zBarres >= InpGestObsBarres)
     {
      double g2 = (g_pos[i].zMeil - g_pos[i].entry) * dir;
      if(g2 > 0.0)
         Tighten(i, g_pos[i].entry + dir * g2 * InpGestSLgardePct / 100.0, "FREIN_SL2");
     }
  }

//+------------------------------------------------------------------+
//| NAVETTE : la cible est la zone suivante, pas un multiple de R.    |
//|                                                                   |
//| Demande du proprietaire le 2026-12-15 : une version qui se promene|
//| d un FVG a une poche de liquidite, ou a un autre FVG, ou a la     |
//| deuxieme poche.                                                   |
//|                                                                   |
//| Rend le bord PROCHE de la zone visee : le premier prix qui la     |
//| touche. Viser son milieu supposerait que le prix entre dedans, ce |
//| qu on ne sait pas d avance.                                       |
//+------------------------------------------------------------------+
bool CibleZone(int dir, double depuis, double &cible, string &quoi)
  {
   double bord[];
   string nom[];
   int    n    = 0;
   double mini = InpNavetteMinATR * g_tf[LE_LTF].atr;
   if(mini <= 0)
      return false;

   if(InpNavetteQuoi != 1)                      // les FVG encore vivants
      for(int i = 0; i < ArraySize(g_fvg); i++)
        {
         if(g_fvg[i].state == FS_DEAD)
            continue;
         double b = (dir > 0) ? g_fvg[i].bot : g_fvg[i].top;
         if(dir > 0 ? (b <= depuis + mini) : (b >= depuis - mini))
            continue;
         ArrayResize(bord, n + 1);
         ArrayResize(nom,  n + 1);
         bord[n] = b;
         nom[n]  = "FVG " + TfStr(g_fvg[i].tf);
         n++;
        }

   if(InpNavetteQuoi != 0)                      // les poches pas encore balayees
      for(int i = 0; i < ArraySize(g_pool); i++)
        {
         if(g_pool[i].swept)
            continue;
         double b = g_pool[i].level;
         if(dir > 0 ? (b <= depuis + mini) : (b >= depuis - mini))
            continue;
         ArrayResize(bord, n + 1);
         ArrayResize(nom,  n + 1);
         bord[n] = b;
         nom[n]  = "poche";
         n++;
        }

   if(n == 0)
      return false;

   for(int i = 1; i < n; i++)                   // tri par distance croissante
      for(int j = i; j > 0; j--)
        {
         bool avant = (dir > 0) ? (bord[j] < bord[j - 1]) : (bord[j] > bord[j - 1]);
         if(!avant)
            break;
         double tb = bord[j]; bord[j] = bord[j - 1]; bord[j - 1] = tb;
         string tn = nom[j];  nom[j]  = nom[j - 1];  nom[j - 1]  = tn;
        }

   int k = InpNavetteSaut - 1;
   if(k < 0)
      k = 0;
   if(k >= n)                                   // moins de zones que demande
      k = n - 1;
   cible = NormPrice(bord[k]);
   quoi  = StringFormat("%s, %d-e sur %d devant, a %s", nom[k], k + 1, n, FP(cible));
   return true;
  }

//+------------------------------------------------------------------+
//| RETOURNEMENT : fermer le sens oppose et prendre celui-ci.         |
//|                                                                   |
//| Observe en direct le 2026-12-15 : le robot tenait une VENTE de    |
//| score 59 ouverte a 19h49 et a refuse EN SILENCE un ACHAT de score |
//| 79 a 20h44, parce que InpSensUnique ne sait que refuser.          |
//|                                                                   |
//| Deux freins, sans lesquels il ferait l aller-retour a chaque      |
//| contact en payant le spread et la commission deux fois :          |
//|   - le nouveau score doit battre l ancien d au moins la marge     |
//|   - un nombre minimal de bougies LTF depuis le dernier retournement|
//+------------------------------------------------------------------+
bool Retourner(int dir, const Eval &e, string &why)
  {
   if(g_dernierRetourn > 0
      && TimeCurrent() - g_dernierRetourn < (datetime)(InpRetourneBars * TfSec(LE_LTF)))
     {
      why = StringFormat("retournement trop recent (%d bougies LTF de delai)", InpRetourneBars);
      return false;
     }

   double adverse = -1;                         // le meilleur score encore ouvert en face
   for(int i = 0; i < ArraySize(g_pos); i++)
      if(g_pos[i].active && g_pos[i].dir == -dir && g_pos[i].score > adverse)
         adverse = g_pos[i].score;
   if(adverse < 0)
     { why = "aucune position opposee a fermer"; return false; }
   if(e.score < adverse + InpRetourneMarge)
     {
      why = StringFormat("score %.0f ne bat pas %.0f + %.0f de marge", e.score, adverse, InpRetourneMarge);
      return false;
     }

   int ferme = 0;
   for(int i = ArraySize(g_pos) - 1; i >= 0; i--)
      if(g_pos[i].active && g_pos[i].dir == -dir)
         if(g_trade.PositionClose(g_pos[i].ticket))
            ferme++;
   if(ferme == 0)
     { why = "la fermeture du sens oppose a echoue"; return false; }

   g_dernierRetourn = TimeCurrent();
   PrintFormat("[FVGLE] RETOURNEMENT : %d position(s) %s fermee(s) | score %.0f contre %.0f",
               ferme, DirStr(-dir), e.score, adverse);
   return true;
  }

bool TryEnter(int dir, FVG &f, const Eval &e, string &why)
  {
   // Navette : avant tout garde, si une position opposee tient et que le
   // retournement est permis, on la ferme pour prendre celle-ci. Sinon
   // RiskGate la refuse en silence, ce que le proprietaire a vu le 15.
   if(InpRetourne && CountDir(-dir) > 0)
     {
      string pr = "";
      if(!Retourner(dir, e, pr))
        { why = "retournement refuse : " + pr; return false; }
     }
   if(!RiskGate(dir, why))
      return false;
   double bid = Bid(), ask = Ask(), spread = ask - bid;
   double entry = (InpEntryMode == LE_ENTRY_LIMIT) ? NormPrice((f.top + f.bot) / 2.0) : (dir > 0 ? ask : bid);
   double sl = 0, dist = 0;
   if(!ComputeStop(dir, entry, f.top, f.bot, spread, sl, dist, why))
      return false;
   if(spread > dist * InpMaxSpreadStopPct / 100.0)
     { why = StringFormat("spread = %.1f %% du stop", 100.0 * spread / dist); return false; }
   double lot = 0, risk = 0;
   if(!ComputeLot(dir, entry, sl, lot, risk, why))
      return false;
   string flags = Flags(e);
   string plan = StringFormat("%s %.2f lot @ %s stop %s (%.2f ATR LTF) | %d/5 [%s] | %s", DirStr(dir), lot, FP(entry), FP(sl),
                              dist / g_tf[LE_LTF].atr, e.count, flags, e.reason);
   if(!InpTradeEnabled)
     {
      f.used = true;
      g_dayTrades++;
      SaveDay();
      LogDec("SIGNAL", dir, f.tf, f.bot, f.top, e.score, e.count, flags, "MODE SIGNAUX : " + plan);
      if(InpDrawFVG && !MQLInfoInteger(MQL_OPTIMIZATION))
        {
         string nm = "FVGLE_sig_" + IntegerToString((long)TimeCurrent());
         ObjectCreate(0, nm, dir > 0 ? OBJ_ARROW_BUY : OBJ_ARROW_SELL, 0, TimeCurrent(), entry);
        }
      return true;
     }
   bool ok;
   if(InpEntryMode == LE_ENTRY_LIMIT)
     {
      ok = (dir > 0) ? g_trade.BuyLimit(lot, entry, g_sym, sl, 0, ORDER_TIME_GTC, 0, InpComment)
                     : g_trade.SellLimit(lot, entry, g_sym, sl, 0, ORDER_TIME_GTC, 0, InpComment);
      if(ok && g_trade.ResultOrder() > 0)
        {
         f.used = true;
         g_limitTicket = g_trade.ResultOrder();
         g_limitExpire = TimeCurrent() + InpLimitExpiryBars * TfSec(LE_LTF);
         g_limitDir = dir;
         g_limitDist = dist;
         g_limitScore = e.score;
         g_limitConf = e.count;
         g_limitFlags = flags;
         LogDec("LIMITE_POSEE", dir, f.tf, f.bot, f.top, e.score, e.count, flags, plan);
         return true;
        }
     }
   else
     {
      // Navette : la cible est la zone suivante. On la pose comme TP de
      // l ordre, donc le courtier la tient meme si le robot est coupe.
      double tp = 0;
      if(InpNavette)
        {
         string quoi = "";
         if(CibleZone(dir, entry, tp, quoi))
            PrintFormat("[FVGLE] NAVETTE : cible %s", quoi);
         else
           {
            if(InpNavetteExige)
              { why = "navette : aucune zone devant"; return false; }
            tp = 0;
            Print("[FVGLE] NAVETTE : aucune zone devant, retour aux TP en R");
           }
        }
      ok = (dir > 0) ? g_trade.Buy(lot, g_sym, 0, sl, tp, InpComment) : g_trade.Sell(lot, g_sym, 0, sl, tp, InpComment);
      uint rc = g_trade.ResultRetcode();
      if(ok && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_PLACED || rc == TRADE_RETCODE_DONE_PARTIAL))
        {
         f.used = true;
         g_dayTrades++;
         SaveDay();
         TrackPositions(dist, risk, e.score, e.count, flags);
         LogDec("ENTREE", dir, f.tf, f.bot, f.top, e.score, e.count, flags, plan);
         return true;
        }
     }
   why = StringFormat("ordre rejete (%u %s)", g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
   return false;
  }

//+------------------------------------------------------------------+
//| Mesure : distance de stop des trades fictifs                      |
//| MEME construction pour TOUCH, OK et HASARD (sinon la comparaison  |
//| est biaisee) : dernier swing LTF + buffer, borne [min ; max] ATR.  |
//| Same stop rule for every shadow code (fair comparison).           |
//+------------------------------------------------------------------+
double ShadowR(int dir, double entry)
  {
   double atr = g_tf[LE_LTF].atr, lvl = 0;
   double d = InpStopMinATR * atr;
   if(LastPivotLTF(dir, entry, lvl))
      d = MathAbs(entry - lvl) + InpStopBufferATR * atr;
   return Clamp(d, InpStopMinATR * atr, InpStopMaxATR * atr);
  }

//+------------------------------------------------------------------+
//| Decision sur un FVG MTF en contact / decision on a touched FVG    |
//+------------------------------------------------------------------+
void Decide(int idx, bool c4, string c4tag, const MqlRates &b)
  {
   int dir = g_fvg[idx].dir;
   datetime at = b.time + TfSec(LE_LTF);               // cloture de la bougie de decision
   Eval e;
   Evaluate(g_fvg[idx], at, c4, e);
   int req = RequiredConfluences(), rs = RequiredScore();
   string flags = Flags(e);
   string txt = StringFormat("%d/5 confluences (requis %d) [%s%s], %s, tendance HTF %d", e.count, req, flags,
                             c4 ? " ; C4 = " + c4tag : "", e.reason, g_htfTrend);
   if(e.count < req || e.score < rs || e.c1dur)
     {
      string pourquoi = e.c1dur ? "C1 obligatoire : tendance HTF non alignee"
                      : (e.count < req) ? StringFormat("confluences %d < %d", e.count, req)
                                        : StringFormat("score %.0f < %d", e.score, rs);
      LogDec("REJET", dir, LE_MTF, g_fvg[idx].bot, g_fvg[idx].top, e.score, e.count, flags, pourquoi + " | " + txt);
      return;
     }
   // setup valide : trade fictif OK, quelle que soit la fenetre horaire (l'analyse apparie par heure)
   AddShadow(b.time, dir, "OK", "setup valide", b.close, ShadowR(dir, b.close), e.score, e.count, flags);
   string why = "";
   if(!TradingWindow(ServerToNY(at), why))
     { LogDec("REJET", dir, LE_MTF, g_fvg[idx].bot, g_fvg[idx].top, e.score, e.count, flags, "setup valide mais " + why + " | " + txt); return; }
   if(InpEntryMode == LE_ENTRY_LIMIT)
     { LogDec("INFO", dir, LE_MTF, g_fvg[idx].bot, g_fvg[idx].top, e.score, e.count, flags, "mode limite : entree geree par l'ordre pose a l'approche | " + txt); return; }
   if(!TryEnter(dir, g_fvg[idx], e, why))
      LogDec("REJET", dir, LE_MTF, g_fvg[idx].bot, g_fvg[idx].top, e.score, e.count, flags, why + " | " + txt);
  }

// Nouveau contact d'un FVG MTF : trade fictif TOUCH (mesure brute) + candidat
void OnTouch(int idx, const MqlRates &b)
  {
   int dir = g_fvg[idx].dir;
   string tag = "";
   bool c4 = LTFConfirm(dir, g_fvg[idx], tag);
   Eval e;
   Evaluate(g_fvg[idx], b.time + TfSec(LE_LTF), c4, e);
   AddShadow(b.time, dir, "TOUCH", g_fvg[idx].touches == 0 ? "FVG frais" : "FVG de reaction", b.close,
             ShadowR(dir, b.close), e.score, e.count, Flags(e));
   LogDec("CONTACT", dir, LE_MTF, g_fvg[idx].bot, g_fvg[idx].top, e.score, e.count, Flags(e),
          (g_fvg[idx].touches == 0 ? "FVG frais" : StringFormat("FVG de reaction (%d rejet(s))", g_fvg[idx].touches)) +
          (g_fvg[idx].sweep ? ", ne d'un sweep oppose (PRIORITE)" : "") + " | " + e.reason);
   for(int c = 0; c < ArraySize(g_cand); c++)
      if(g_cand[c].active && g_cand[c].dir == dir && g_cand[c].fvgCreated == g_fvg[idx].created)
         return;                                       // deja en attente de confirmation
   int n = ArraySize(g_cand);
   ArrayResize(g_cand, n + 1);
   g_cand[n].active = true;
   g_cand[n].fvgIdx = idx;
   g_cand[n].fvgCreated = g_fvg[idx].created;
   g_cand[n].dir = dir;
   g_cand[n].firstTouch = b.time;
   g_cand[n].barsLeft = MathMax(1, InpConfirmBars);
   g_cand[n].conf4 = false;
   g_cand[n].conf4Tag = "";
  }

// A chaque bougie LTF fermee : C4 obtenue -> decision ; sinon decompte, decision sans C4 a la fin
void ProcessCandidates(const MqlRates &b)
  {
   for(int c = 0; c < ArraySize(g_cand); c++)
     {
      if(!g_cand[c].active)
         continue;
      int idx = FindFvg(LE_MTF, g_cand[c].dir, g_cand[c].fvgCreated);
      if(idx < 0 || g_fvg[idx].state == FS_DEAD || g_fvg[idx].used)
        {
         if(idx >= 0 && !g_fvg[idx].used)
            LogDec("REJET", g_cand[c].dir, LE_MTF, g_fvg[idx].bot, g_fvg[idx].top, -1, -1, "",
                   StringFormat("FVG invalide avant confirmation : %s",
                      g_fvg[idx].deadWhy == 2 ? "perime (plus de " + (string)InpFvgMaxAgeBars + " bougies)" :
                      g_fvg[idx].deadWhy == 3 ? "cloture AU-DELA de la zone" :
                      g_fvg[idx].deadWhy == 4 ? StringFormat("rempli a plus de %.0f%%", InpFvgMaxFillPct) :
                      "hauteur nulle"));
         g_cand[c].active = false;
         continue;
        }
      string tag = "";
      bool c4 = LTFConfirm(g_cand[c].dir, g_fvg[idx], tag);
      g_cand[c].barsLeft--;
      if(c4 || g_cand[c].barsLeft <= 0)
        {
         Decide(idx, c4, tag, b);
         g_cand[c].active = false;
        }
     }
   int w = 0;
   for(int c = 0; c < ArraySize(g_cand); c++)
      if(g_cand[c].active)
         g_cand[w++] = g_cand[c];
   ArrayResize(g_cand, w);
  }

// Mode limite : ordre au milieu (CE) du meilleur FVG MTF a l'approche (C4 impossible avant le contact)
void ScanLimit(const MqlRates &b)
  {
   if(g_limitTicket > 0)
      return;
   datetime at = b.time + TfSec(LE_LTF);
   string why = "";
   if(!TradingWindow(ServerToNY(at), why))
      return;
   double atr = g_tf[LE_MTF].atr;
   int best = -1;
   Eval eb;
   eb.score = -1;
   for(int j = 0; j < ArraySize(g_fvg); j++)
     {
      if(g_fvg[j].tf != LE_MTF || g_fvg[j].used || g_fvg[j].state == FS_DEAD || g_fvg[j].state == FS_TOUCHED)
         continue;
      if(g_fvg[j].state == FS_REACTION && !InpUseReactionFvg)
         continue;
      double d = (g_fvg[j].dir > 0) ? b.close - g_fvg[j].top : g_fvg[j].bot - b.close;
      if(d <= 0 || d > InpFvgMaxDistATR * atr)
         continue;
      Eval e;
      Evaluate(g_fvg[j], at, false, e);
      if(e.count >= RequiredConfluences() && e.score >= RequiredScore() && !e.c1dur && e.score > eb.score)
        { best = j; eb = e; }
     }
   if(best < 0)
      return;
   if(!TryEnter(g_fvg[best].dir, g_fvg[best], eb, why))
      LogDec("REJET", g_fvg[best].dir, LE_MTF, g_fvg[best].bot, g_fvg[best].top, eb.score, eb.count, Flags(eb), "limite : " + why);
  }

// Reference HASARD : 1 bougie LTF sur N, sens tire d'un hachage de l'heure (sans biais de sens)
void RandomShadow(const MqlRates &b)
  {
   if(InpShadowRandomEvery <= 0)
      return;
   long k = (long)b.time / TfSec(LE_LTF);
   if(k % InpShadowRandomEvery != 0)
      return;
   int dow = NYDow(ServerToNY(b.time));
   if(dow == 0 || dow == 6)
      return;
   int dir = (Fmix32((uint)(k & 0xFFFFFFFF) ^ 0x9E3779B9) & 1) ? 1 : -1;
   AddShadow(b.time, dir, "HASARD", "reference", b.close, ShadowR(dir, b.close), -1, -1, "");
  }

//+------------------------------------------------------------------+
//| Visuel / visuals                                                  |
//+------------------------------------------------------------------+
bool CanDraw()
  {
   if(MQLInfoInteger(MQL_OPTIMIZATION))
      return false;
   if(MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_VISUAL_MODE))
      return false;
   return g_sym == _Symbol;
  }

void Draw()
  {
   //--- 11 decembre, 19h : le proprietaire ne voit ni les zones ni le panneau
   // apres un rechargement. L analyse statique ne suffit plus : ce compteur dit
   // ce que Draw() a REELLEMENT pose, et pourquoi quand il ne pose rien.
   if(!CanDraw())
     {
      PrintFormat("[FVGLE] DESSIN REFUSE : g_sym=%s _Symbol=%s tester=%d optim=%d",
                  g_sym, _Symbol, (int)MQLInfoInteger(MQL_TESTER), (int)MQLInfoInteger(MQL_OPTIMIZATION));
      return;
     }
   ObjectsDeleteAll(0, "FVGLE_z_");
   int nFvg = 0, nMort = 0, nLtf = 0, nLoin = 0, nPose = 0;
   datetime now = TimeCurrent(), right = now + 6 * TfSec(LE_LTF);
   double atr = g_tf[LE_MTF].atr, px = Bid();
   if(InpDrawFVG)
      for(int j = 0; j < ArraySize(g_fvg); j++)
        {
         nFvg++;
         if(g_fvg[j].state == FS_DEAD) { nMort++; continue; }
         if(g_fvg[j].tf == LE_LTF)     { nLtf++;  continue; }
         if(MathMin(MathAbs(px - g_fvg[j].top), MathAbs(px - g_fvg[j].bot)) > 3 * InpFvgMaxDistATR * atr)
           { nLoin++; continue; }
         nPose++;
         string nm = StringFormat("FVGLE_z_fvg_%d_%d_%I64d", g_fvg[j].tf, g_fvg[j].dir, (long)g_fvg[j].created);
         color cl = g_fvg[j].dir > 0 ? (g_fvg[j].tf == LE_HTF ? clrDarkGreen : clrMediumSeaGreen)
                                     : (g_fvg[j].tf == LE_HTF ? clrMaroon : clrIndianRed);
         ObjectCreate(0, nm, OBJ_RECTANGLE, 0, g_fvg[j].c2time, g_fvg[j].top, right, g_fvg[j].bot);
         ObjectSetInteger(0, nm, OBJPROP_COLOR, cl);
         ObjectSetInteger(0, nm, OBJPROP_FILL, true);
         ObjectSetInteger(0, nm, OBJPROP_BACK, true);
         ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
         Eval e;
         Evaluate(g_fvg[j], now, false, e);
         ObjectSetString(0, nm, OBJPROP_TOOLTIP, StringFormat("FVG %s %s | etat %d | rempli %.0f %% | %s", TfStr(g_fvg[j].tf),
                         DirStr(g_fvg[j].dir), g_fvg[j].state, g_fvg[j].fill * 100.0, e.reason));
        }
   if(InpDrawLiquidity)
      for(int j = 0; j < ArraySize(g_pool); j++)
        {
         string nm = StringFormat("FVGLE_z_liq_%d_%d", j, g_pool[j].type);
         ObjectCreate(0, nm, OBJ_TREND, 0, g_pool[j].formed, g_pool[j].level, right, g_pool[j].level);
         ObjectSetInteger(0, nm, OBJPROP_COLOR, g_pool[j].swept ? clrDimGray : (g_pool[j].side > 0 ? clrDodgerBlue : clrOrange));
         ObjectSetInteger(0, nm, OBJPROP_STYLE, g_pool[j].swept ? STYLE_DOT : STYLE_DASH);
         ObjectSetInteger(0, nm, OBJPROP_RAY_RIGHT, false);
         ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
         ObjectSetString(0, nm, OBJPROP_TOOLTIP, PoolName(g_pool[j].type) + (g_pool[j].swept ? " (balaye)" : ""));
        }
   if(InpDrawBias)
     {
      string nm = "FVGLE_z_bias";
      ObjectCreate(0, nm, OBJ_LABEL, 0, 0, 0);
      ObjectSetInteger(0, nm, OBJPROP_CORNER, CORNER_RIGHT_UPPER);
      ObjectSetInteger(0, nm, OBJPROP_ANCHOR, ANCHOR_RIGHT_UPPER);
      ObjectSetInteger(0, nm, OBJPROP_XDISTANCE, 10);
      ObjectSetInteger(0, nm, OBJPROP_YDISTANCE, 20);
      ObjectSetInteger(0, nm, OBJPROP_FONTSIZE, 11);
      ObjectSetInteger(0, nm, OBJPROP_COLOR, g_htfTrend > 0 ? clrLime : (g_htfTrend < 0 ? clrRed : clrSilver));
      ObjectSetString(0, nm, OBJPROP_TEXT, StringFormat("Biais %s : %s%s", TfStr(LE_HTF),
                      g_htfTrend > 0 ? "HAUSSIER" : (g_htfTrend < 0 ? "BAISSIER" : "NEUTRE"),
                      g_htfHH > 0 ? " (HH/HL)" : (g_htfHH < 0 ? " (LH/LL)" : "")));
     }
   PrintFormat("[FVGLE] DESSIN : %d FVG dans le tableau -> %d poses (%d morts, %d en M5, %d trop loin) | %d niveau(x) de liquidite | biais %s | atr M15 %.2f",
               nFvg, nPose, nMort, nLtf, nLoin, ArraySize(g_pool),
               InpDrawBias ? "oui" : "non", atr);
   ChartRedraw(0);
  }

void Panel()
  {
   if(MQLInfoInteger(MQL_OPTIMIZATION) || (MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_VISUAL_MODE)))
      return;
   int live = 0;
   for(int j = 0; j < ArraySize(g_fvg); j++)
      if(g_fvg[j].tf == LE_MTF && g_fvg[j].state != FS_DEAD)
         live++;
   string prof = InpProfile == LE_CONSERVATIVE ? "Conservateur" : (InpProfile == LE_AGGRESSIVE ? "Agressif" : "Personnalise");
   Comment(StringFormat("%s  %s  %s\n%s | profil %s : %d/5 confluences, score >= %d\n"
                        "FVG %s vivants : %d | niveaux de liquidite : %d | OB : %d\n"
                        "Jour : %d trade(s), %d perte(s) consecutive(s)%s%s\nDernier : %s",
                        LE_VERSION, g_sym, InpTradeEnabled ? "TRADING ACTIF" : "SIGNAUX SEULEMENT",
                        InpToutesHeures ? "TOUTE heure" : (InpNYFirst2hOnly ? "NY 09:30-11:30 seulement" : "sessions choisies"), prof, RequiredConfluences(),
                        RequiredScore(), TfStr(LE_MTF), live, ArraySize(g_pool), ArraySize(g_ob), g_dayTrades, g_dayConsec,
                        g_dayStop ? " | BLOQUE : " + g_dayStopWhy : "", g_ddPause ? " | PAUSE DRAWDOWN" : "", g_last));
  }

//+------------------------------------------------------------------+
//| Nouvelle bougie LTF / new LTF bar                                 |
//+------------------------------------------------------------------+
bool OnNewBar()
  {
   datetime prev[LE_NTF];
   bool isNew[LE_NTF];
   for(int i = 0; i < LE_NTF; i++)
      prev[i] = g_tf[i].valid ? g_tf[i].lastBar : 0;
   for(int i = 0; i < LE_NTF; i++)
      if(!UpdateTF(i, isNew[i]))
         return false;                                 // donnees incompletes : nouvel essai au tick suivant
   if(isNew[LE_HTF])
     { ComputeHTFStructure(); BuildOBs(LE_HTF); }
   if(isNew[LE_MTF] || isNew[LE_LTF])                  // sessions : bougies LTF ; swings / sweeps : MTF
      BuildLiquidity();
   if(isNew[LE_MTF])
      BuildOBs(LE_MTF);
   for(int i = 0; i < LE_NTF; i++)
      if(isNew[i])
         DetectFVG(i, prev[i]);
   if(prev[LE_LTF] == 0)                               // premier passage : historique seulement
     { Draw(); return true; }
   MqlRates b = g_rb[LE_LTF].r[0];
   // la bougie LTF fermee met a jour TOUS les FVG (contact, reaction, remplissage, invalidation)
   int n = ArraySize(g_fvg);
   for(int j = 0; j < n; j++)
     {
      int tch = ApplyBar(g_fvg[j], b, TfSec(g_fvg[j].tf));
      if(tch == 1 && g_fvg[j].tf == LE_MTF && !g_fvg[j].used && (g_fvg[j].touches == 0 || InpUseReactionFvg))
         OnTouch(j, b);
      else if(tch == 2 && InpEntreeReSortie && g_fvg[j].tf == LE_MTF && !g_fvg[j].used)
         Decide(j, true, "re-sortie", b);   // la re-sortie VAUT la confirmation C4
     }
   if(InpEntryMode == LE_ENTRY_MARKET || InpShadowOn)
      ProcessCandidates(b);
   if(InpEntryMode == LE_ENTRY_LIMIT)
      ScanLimit(b);
   RandomShadow(b);
   UpdateShadows(b);
   // compacte : les candidats pointent par (sens, date de creation), pas par indice
   CompactFVG();
   Draw();
   return true;
  }

//+------------------------------------------------------------------+
//| Evenements / event handlers                                       |
// Marqueur de testeur (regle maison, comme les EA V MODEL) : en testeur ou en
// optimisation, les journaux du dossier COMMUN prennent le prefixe InpTestPrefix,
// pour ne jamais se melanger aux journaux du direct.
string PrefixeFichiers()
  {
   if(MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION))
      return InpTestPrefix + InpFilePrefix;
   return InpFilePrefix;
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   g_sym = (InpSymbol == "") ? _Symbol : InpSymbol;
   if(!SymbolSelect(g_sym, true))
     {
      PrintFormat("[FVGLE] symbole %s introuvable chez ce courtier (essayer NAS100, US100, USTEC...)", g_sym);
      return INIT_PARAMETERS_INCORRECT;
     }
   string up = g_sym;
   StringToUpper(up);
   if(StringFind(up, "NAS") < 0 && StringFind(up, "US100") < 0 && StringFind(up, "USTEC") < 0 && StringFind(up, "NDX") < 0)
      PrintFormat("[FVGLE] ATTENTION : %s n'est pas le NAS100. Les reglages par defaut sont prevus pour le NAS100.", g_sym);
   g_tfs[LE_HTF] = InpHTF;
   g_tfs[LE_MTF] = InpMTF;
   g_tfs[LE_LTF] = InpLTF;
   if(!(PeriodSeconds(InpHTF) > PeriodSeconds(InpMTF) && PeriodSeconds(InpMTF) > PeriodSeconds(InpLTF)))
     {
      Print("[FVGLE] il faut HTF > MTF > LTF (ex. H1 / M15 / M5)");
      return INIT_PARAMETERS_INCORRECT;
     }
   if(InpTP1_Pct + InpTP2_Pct >= 100.0 || InpTP1_R <= 0 || InpTP2_R <= InpTP1_R || InpStopMinATR <= 0 || InpStopMaxATR <= InpStopMinATR)
     {
      Print("[FVGLE] reglages de sortie incoherents (TP1 < TP2, % partiels < 100, stop min < max)");
      return INIT_PARAMETERS_INCORRECT;
     }
   g_piv[LE_HTF] = InpPivotHTF;
   g_piv[LE_MTF] = InpPivotMTF;
   g_piv[LE_LTF] = InpPivotLTF;
   for(int i = 0; i < LE_NTF; i++)
     {
      g_tf[i].valid = false;
      g_tf[i].lastBar = 0;
      g_tf[i].n = 0;
      g_tf[i].atr = 0;
      g_hAtr[i] = iATR(g_sym, g_tfs[i], InpATRPeriod);
      if(g_hAtr[i] == INVALID_HANDLE)
        {
         PrintFormat("[FVGLE] ATR %s indisponible", TfStr(i));
         return INIT_FAILED;
        }
     }
   ArrayResize(g_fvg, 0);
   ArrayResize(g_cand, 0);
   ArrayResize(g_sh, 0);
   ArrayResize(g_pos, 0);
   g_lastLTF = 0;
   g_hash = ParamHash();
   g_fileDec = PrefixeFichiers() + "_" + g_sym + "_decisions.csv";
   g_fileSh = PrefixeFichiers() + "_" + g_sym + "_shadow.csv";
   g_fileTr = PrefixeFichiers() + "_" + g_sym + "_trades.csv";
   RefreshServerOffset();
   LoadNews();
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(InpDeviationPts);
   g_trade.SetTypeFillingBySymbol(g_sym);
   g_trade.LogLevel(LOG_LEVEL_ERRORS);
   // etat persistant (redemarrage du terminal)
   g_dayKey = (int)GVG("day", 0);
   g_dayBal = GVG("dbal", AccountInfoDouble(ACCOUNT_BALANCE));
   g_dayStart = (datetime)(long)GVG("dstart", 0);
   g_dayTrades = (int)GVG("dtr", 0);
   g_dayConsec = (int)GVG("dcons", 0);
   g_dayStop = GVG("dstop", 0) > 0.5;
   g_dayStopWhy = g_dayStop ? "bloque avant le redemarrage" : "";
   g_peakEq = GVG("peak", AccountInfoDouble(ACCOUNT_EQUITY));
   g_ddPause = GVG("ddp", 0) > 0.5;
   if(InpResetDDPause)
     {
      g_ddPause = false;
      g_peakEq = AccountInfoDouble(ACCOUNT_EQUITY);
      Print("[FVGLE] pause drawdown levee, plus haut remis a l'equite actuelle. Remettre InpResetDDPause = false.");
     }
   //--- 11 decembre : le blocage de journee est PERSISTANT (variable globale
   // "dstop", relue a la ligne 2200) et il ne se leve qu au changement de journee
   // de bourse NY. Le 11 decembre, quatre pertes consecutives a 02:43 ont bloque
   // la journee ; porter InpMaxConsecLoss de 4 a 10 ensuite N A RIEN CHANGE, car
   // le drapeau etait deja pose. 13 rejets sur 27 pour ce seul motif, dont des
   // occasions a 5/5 confluences et 85 de score. Meme modele que la pause
   // drawdown ci-dessus : un interrupteur manuel, a remettre a false apres usage.
   if(InpResetDayStop)
     {
      g_dayStop = false;
      g_dayStopWhy = "";
      g_dayConsec = 0;
      Print("[FVGLE] blocage de journee leve, pertes consecutives remises a zero. Remettre InpResetDayStop = false.");
     }
   CheckDay();
   SaveDay();
   // ordre limite en attente laisse par une session precedente
   g_limitTicket = 0;
   for(int k = OrdersTotal() - 1; k >= 0; k--)
     {
      ulong t = OrderGetTicket(k);
      if(t == 0 || OrderGetString(ORDER_SYMBOL) != g_sym || (ulong)OrderGetInteger(ORDER_MAGIC) != InpMagic)
         continue;
      g_limitTicket = t;
      g_limitDir = (OrderGetInteger(ORDER_TYPE) == ORDER_TYPE_BUY_LIMIT) ? 1 : -1;
      g_limitExpire = (datetime)OrderGetInteger(ORDER_TIME_SETUP) + InpLimitExpiryBars * TfSec(LE_LTF);
      g_limitScore = -1;
      g_limitConf = -1;
      g_limitFlags = "";
     }
   TrackPositions();
   if(InpTradeEnabled && !MQLInfoInteger(MQL_TESTER))
      Alert("FVG Liquidity Engine : TRADING REEL ACTIF sur ", g_sym, ". Avantage NON prouve : demo d'abord.");
   PrintFormat("[FVGLE] %s demarre sur %s | %s/%s/%s | profil %d | %s | parametres %s", LE_VERSION, g_sym, TfStr(LE_HTF),
               TfStr(LE_MTF), TfStr(LE_LTF), (int)InpProfile, InpTradeEnabled ? "TRADING ACTIF" : "SIGNAUX SEULEMENT", g_hash);
   //--- 11 decembre : OnDeinit efface tous les objets FVGLE_z_, et Draw() n etait
   // appele que depuis OnNewBar(). Un changement d unite de temps du graphique
   // (arret code 3) laissait donc l ecran vide jusqu a la fermeture de la bougie
   // M5 suivante, soit jusqu a cinq minutes. Le proprietaire l a constate a 18:43.
   // Un seul appel ici suffit : les zones reviennent a l instant.
   Draw();
   Panel();
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   for(int i = 0; i < LE_NTF; i++)
      if(g_hAtr[i] != INVALID_HANDLE)
         IndicatorRelease(g_hAtr[i]);
   if(!MQLInfoInteger(MQL_TESTER))
     {
      ObjectsDeleteAll(0, "FVGLE_z_");
      Comment("");
     }
   // les trades fictifs encore ouverts ne sont pas ecrits : resultat inconnu (pas d'invention)
   PrintFormat("[FVGLE] arret (%d) ; %d trade(s) fictif(s) en cours non ecrit(s)", reason, ArraySize(g_sh));
  }

void OnTick()
  {
   static datetime lastOff = 0;
   if(TimeCurrent() - lastOff > 3600)
     { RefreshServerOffset(); lastOff = TimeCurrent(); }
   CheckDay();
   datetime t1 = iTime(g_sym, g_tfs[LE_LTF], 1);
   bool newBar = false;
   if(t1 > 0 && t1 != g_lastLTF)
     {
      if(OnNewBar())
        { g_lastLTF = t1; newBar = true; }
     }
   ManageAll(newBar);
   if(newBar)
      Panel();
  }
//+------------------------------------------------------------------+
