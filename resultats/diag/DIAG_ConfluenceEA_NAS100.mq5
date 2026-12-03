//+------------------------------------------------------------------+
//|                                        ConfluenceEA_NAS100.mq5    |
//|            Expert Advisor institutionnel multi-confluence         |
//|      Trend + Momentum + Volatilite + Volume  (multi-timeframe)    |
//|                                                                   |
//|  Instrument cible par defaut : NAS100 (US Tech 100 CFD)           |
//|  Style : Day trading / Swing court  (M15 entree, H1 conf, H4 biais)|
//|                                                                   |
//|  Principes : robustesse > performance brute, risque strict,       |
//|              zero curve-fitting, code lisible et maintenable.      |
//+------------------------------------------------------------------+
#property copyright "Jeremy"
#property version   "1.00"
#property strict
#property description "EA multi-confluence institutionnel - NAS100 par defaut, parametrable multi-symboles."

#include <Trade\Trade.mqh>
#include <Trade\PositionInfo.mqh>
#include <Trade\SymbolInfo.mqh>

//===================================================================//
//                           INPUTS                                  //
//===================================================================//

//--- 0. General -----------------------------------------------------
input group "=== GENERAL ==="
input long     InpMagic            = 990011;      // Magic number (unique par instance)
input string   InpTradeComment     = "ConfEA";    // Commentaire des ordres
input bool     InpVerboseLog       = true;        // Journal detaille (raisons trade pris/refuse)
input bool     InpShowDashboard    = true;        // Afficher le dashboard temps reel
input bool     InpDrawObjects      = true;        // Dessiner fleches / niveaux SL-TP / VWAP

//--- 1. Timeframes multi-TF ----------------------------------------
input group "=== TIMEFRAMES (multi-TF) ==="
input ENUM_TIMEFRAMES InpTF_Bias   = PERIOD_H4;   // TF biais directionnel
input ENUM_TIMEFRAMES InpTF_Confirm= PERIOD_H1;   // TF confirmation
input ENUM_TIMEFRAMES InpTF_Entry  = PERIOD_M15;  // TF declenchement d'entree

//--- 2A. Trend filter ----------------------------------------------
input group "=== 2A. BIAIS DIRECTIONNEL (Trend) ==="
input int      InpEmaFast          = 9;           // EMA rapide
input int      InpEmaMid           = 20;          // EMA moyenne
input int      InpEmaSlow          = 50;          // EMA lente
input int      InpEmaTrend         = 200;         // EMA de fond
input int      InpAdxPeriod        = 14;          // Periode ADX
input double   InpAdxThreshold     = 22.0;        // Seuil ADX (pas de trade si en dessous)
input bool     InpUseMarketStruct  = true;        // Utiliser structure HH/HL

//--- 2B. Momentum + Volatilite -------------------------------------
input group "=== 2B. MOMENTUM + VOLATILITE ==="
input int      InpRsiPeriod        = 14;          // Periode RSI
input double   InpRsiBullZone      = 50.0;        // Zone dynamique haussiere (RSI au-dessus)
input double   InpRsiBearZone      = 50.0;        // Zone dynamique baissiere (RSI en dessous)
input bool     InpUseRsiDiv        = true;        // Detecter divergences RSI
input int      InpBbPeriod         = 20;          // Periode Bollinger
input double   InpBbDev            = 2.0;         // Deviation Bollinger
input int      InpKeltnerPeriod    = 20;          // Periode Keltner
input double   InpKeltnerMult      = 1.5;         // Multiplicateur Keltner (ATR)
input int      InpAtrPeriod        = 14;          // Periode ATR
input double   InpAtrMinMult       = 0.5;         // ATR mini (x median) - filtre marche trop calme
input double   InpAtrMaxMult       = 3.0;         // ATR maxi (x median) - filtre chaos

//--- 2C. Volume / participation ------------------------------------
input group "=== 2C. VOLUME / PARTICIPATION ==="
input bool     InpUseVolume        = true;        // Activer couche volume
input int      InpRelVolPeriod     = 20;          // Periode moyenne de volume
input double   InpRelVolThreshold  = 1.1;         // Volume relatif mini (x moyenne)
input bool     InpUseVWAP          = true;        // Utiliser VWAP de session
input bool     InpUseCVD           = true;        // Utiliser CVD proxy (tick volume delta)

//--- 2D/E. Entrees / Sorties ---------------------------------------
input group "=== ENTREES ==="
enum ENUM_MODE { MODE_STRICT=0, MODE_AGGRESSIVE=1 };
input ENUM_MODE InpMode            = MODE_STRICT; // Mode strict (3+ confluences) / agressif
input int      InpMinConfluence    = 3;           // Confluences minimum requises
input bool     InpAllowPullback    = true;        // Entree sur pullback EMA/VWAP
input bool     InpAllowBreakout    = true;        // Entree sur breakout confirme

input group "=== SORTIES ==="
input double   InpSL_ATR           = 1.5;         // Stop Loss = x ATR
input bool     InpSL_UseStructure  = true;        // SL sur swing structure si plus pertinent
input double   InpTP_ATR           = 3.0;         // Take Profit = x ATR (runner)
input bool     InpUsePartial       = true;        // Sortie partielle
input double   InpPartialAtR       = 1.0;         // Fermer partiel a x R
input double   InpPartialPct       = 50.0;        // % ferme au partiel
input bool     InpUseBreakEven     = true;        // Break-even auto
input double   InpBE_AtR           = 1.0;         // BE declenche a x R
input double   InpBE_LockAtR       = 0.1;         // Verrou BE (x R au-dessus entree)
input bool     InpUseTrailing      = true;        // Trailing stop
input double   InpTrailAtrMult     = 2.5;         // Chandelier trailing = x ATR
input bool     InpUseTimeExit      = true;        // Fermeture avant fin de session
input int      InpMaxBarsInTrade   = 96;          // Sortie forcee apres N barres (TF entree)

//--- 3. Gestion du risque ------------------------------------------
input group "=== 3. GESTION DU RISQUE ==="
input double   InpRiskPct          = 0.75;        // Risque par trade (% capital)
input double   InpMaxDailyLossPct  = 3.0;         // Perte max journaliere (%) -> circuit breaker
input double   InpMaxWeeklyLossPct = 6.0;         // Perte max hebdo (%) -> circuit breaker
input int      InpMaxPositions     = 2;           // Positions simultanees max (cet EA)
input bool     InpReduceAfterLoss  = true;        // Reduire risque apres serie de pertes
input int      InpLossStreakTrig   = 2;           // Nb pertes consecutives avant reduction
input double   InpRiskReduceFactor = 0.5;         // Facteur de reduction du risque

//--- 4. Filtres de robustesse --------------------------------------
input group "=== 4. FILTRES ==="
input double   InpMaxSpreadPts     = 60.0;        // Spread max (points)
input bool     InpUseSessionFilter = true;        // Filtre de session
input int      InpSessionStartHour = 13;          // Heure debut (serveur) - defaut open US
input int      InpSessionEndHour   = 21;          // Heure fin (serveur)
input bool     InpTradeMon         = true;        // Lundi
input bool     InpTradeTue         = true;        // Mardi
input bool     InpTradeWed         = true;        // Mercredi
input bool     InpTradeThu         = true;        // Jeudi
input bool     InpTradeFri         = true;        // Vendredi
input bool     InpUseNewsFilter    = true;        // Filtre news (fenetre de blackout manuelle)
input int      InpNewsBufferMin    = 15;          // Minutes avant/apres a eviter
input string   InpNewsTimes        = "";          // Heures news "HH:MM,HH:MM" (serveur), vide=off
input bool     InpRiskOff          = false;       // Mode risk-off manuel (aucune nouvelle entree)

//--- 5. Alertes ----------------------------------------------------
input group "=== ALERTES ==="
input bool     InpAlertPush        = false;       // Notifications push
input bool     InpAlertEmail       = false;       // Email
input bool     InpAlertTelegram    = false;       // Telegram (necessite WebRequest autorise)
input string   InpTgToken          = "";          // Token bot Telegram
input string   InpTgChatId         = "";          // Chat ID Telegram

//===================================================================//
//                     VARIABLES GLOBALES                            //
//===================================================================//
CTrade         trade;
CPositionInfo  posinfo;
CSymbolInfo    syminfo;

// Handles indicateurs (par TF)
int hEmaFast_E, hEmaMid_E, hEmaSlow_E, hEmaTrend_E;   // TF entree
int hEmaFast_C, hEmaSlow_C;                            // TF confirmation
int hEmaTrend_B, hEmaSlow_B;                           // TF biais
int hAdx_B, hAdx_C;                                    // ADX biais + confirmation
int hRsi_E;                                            // RSI entree
int hBb_E;                                             // Bollinger entree
int hAtr_E, hAtr_C;                                    // ATR

// Etat interne
datetime lastBarTime = 0;
double   dayStartEquity = 0.0;
double   weekStartEquity = 0.0;
int      curDay = -1;
int      curWeek = -1;
int      lossStreak = 0;
bool     circuitBreakerDay = false;
bool     circuitBreakerWeek = false;
string   gPrefix = "ConfEA_";   // prefixe objets graphiques

// Buffers reutilisables
double emaFastE[], emaMidE[], emaSlowE[], emaTrendE[];
double emaFastC[], emaSlowC[];
double emaTrendB[], emaSlowB[];
double adxB[], adxDIplusB[], adxDIminusB[], adxC[];
double rsiE[];
double bbUp[], bbMid[], bbLo[];
double atrE[], atrC[];

//===================================================================//
//                          ONINIT                                   //
//===================================================================//

long g_diag[24];
string g_diagNom[24];
void DiagInit(){ for(int i=0;i<24;i++) g_diag[i]=0;
   g_diagNom[0] = "hEmaFast_E buf0 (50 barres)";
   g_diagNom[1] = "hEmaMid_E buf0 (50 barres)";
   g_diagNom[2] = "hEmaSlow_E buf0 (50 barres)";
   g_diagNom[3] = "hEmaTrend_E buf0 (50 barres)";
   g_diagNom[4] = "hEmaFast_C buf0 (10 barres)";
   g_diagNom[5] = "hEmaSlow_C buf0 (10 barres)";
   g_diagNom[6] = "hEmaTrend_B buf0 (10 barres)";
   g_diagNom[7] = "hEmaSlow_B buf0 (10 barres)";
   g_diagNom[8] = "hAdx_B buf0 (5 barres)";
   g_diagNom[9] = "hAdx_B buf1 (5 barres)";
   g_diagNom[10] = "hAdx_B buf2 (5 barres)";
   g_diagNom[11] = "hAdx_C buf0 (5 barres)";
   g_diagNom[12] = "hRsi_E buf0 (60 barres)";
   g_diagNom[13] = "hBb_E buf1 (50 barres)";
   g_diagNom[14] = "hBb_E buf0 (50 barres)";
   g_diagNom[15] = "hBb_E buf2 (50 barres)";
   g_diagNom[16] = "hAtr_E buf0 (60 barres)";
   g_diagNom[17] = "hAtr_C buf0 (10 barres)";
   g_diagNom[18] = "RefreshData OK";
}
void DiagFin(){ Print("=== DIAG RefreshData : ConfluenceEA_NAS100 ===");
  for(int i=0;i<24;i++) if(g_diagNom[i]!="")
     PrintFormat("DIAG %-34s %10d", g_diagNom[i], (int)g_diag[i]); }
int OnInit()
{
   DiagInit();
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(30);
   trade.SetTypeFillingBySymbol(_Symbol);

   if(!syminfo.Name(_Symbol))
   {
      Print("ERREUR: impossible d'initialiser le symbole ", _Symbol);
      return(INIT_FAILED);
   }

   //--- Creation des handles indicateurs
   hEmaFast_E  = iMA(_Symbol, InpTF_Entry,   InpEmaFast,  0, MODE_EMA, PRICE_CLOSE);
   hEmaMid_E   = iMA(_Symbol, InpTF_Entry,   InpEmaMid,   0, MODE_EMA, PRICE_CLOSE);
   hEmaSlow_E  = iMA(_Symbol, InpTF_Entry,   InpEmaSlow,  0, MODE_EMA, PRICE_CLOSE);
   hEmaTrend_E = iMA(_Symbol, InpTF_Entry,   InpEmaTrend, 0, MODE_EMA, PRICE_CLOSE);
   hEmaFast_C  = iMA(_Symbol, InpTF_Confirm, InpEmaFast,  0, MODE_EMA, PRICE_CLOSE);
   hEmaSlow_C  = iMA(_Symbol, InpTF_Confirm, InpEmaSlow,  0, MODE_EMA, PRICE_CLOSE);
   hEmaTrend_B = iMA(_Symbol, InpTF_Bias,    InpEmaTrend, 0, MODE_EMA, PRICE_CLOSE);
   hEmaSlow_B  = iMA(_Symbol, InpTF_Bias,    InpEmaSlow,  0, MODE_EMA, PRICE_CLOSE);

   hAdx_B      = iADX(_Symbol, InpTF_Bias,    InpAdxPeriod);
   hAdx_C      = iADX(_Symbol, InpTF_Confirm, InpAdxPeriod);

   hRsi_E      = iRSI(_Symbol, InpTF_Entry, InpRsiPeriod, PRICE_CLOSE);
   hBb_E       = iBands(_Symbol, InpTF_Entry, InpBbPeriod, 0, InpBbDev, PRICE_CLOSE);
   hAtr_E      = iATR(_Symbol, InpTF_Entry,   InpAtrPeriod);
   hAtr_C      = iATR(_Symbol, InpTF_Confirm, InpAtrPeriod);

   if(hEmaFast_E==INVALID_HANDLE || hEmaMid_E==INVALID_HANDLE || hEmaSlow_E==INVALID_HANDLE ||
      hEmaTrend_E==INVALID_HANDLE|| hEmaFast_C==INVALID_HANDLE|| hEmaSlow_C==INVALID_HANDLE ||
      hEmaTrend_B==INVALID_HANDLE|| hEmaSlow_B==INVALID_HANDLE|| hAdx_B==INVALID_HANDLE ||
      hAdx_C==INVALID_HANDLE      || hRsi_E==INVALID_HANDLE   || hBb_E==INVALID_HANDLE ||
      hAtr_E==INVALID_HANDLE      || hAtr_C==INVALID_HANDLE)
   {
      Print("ERREUR: creation d'un handle indicateur a echoue.");
      return(INIT_FAILED);
   }

   //--- Series orientation
   ArraySetAsSeries(emaFastE,true);  ArraySetAsSeries(emaMidE,true);
   ArraySetAsSeries(emaSlowE,true);  ArraySetAsSeries(emaTrendE,true);
   ArraySetAsSeries(emaFastC,true);  ArraySetAsSeries(emaSlowC,true);
   ArraySetAsSeries(emaTrendB,true); ArraySetAsSeries(emaSlowB,true);
   ArraySetAsSeries(adxB,true);      ArraySetAsSeries(adxDIplusB,true);
   ArraySetAsSeries(adxDIminusB,true);ArraySetAsSeries(adxC,true);
   ArraySetAsSeries(rsiE,true);
   ArraySetAsSeries(bbUp,true);      ArraySetAsSeries(bbMid,true); ArraySetAsSeries(bbLo,true);
   ArraySetAsSeries(atrE,true);      ArraySetAsSeries(atrC,true);

   dayStartEquity  = AccountInfoDouble(ACCOUNT_EQUITY);
   weekStartEquity = dayStartEquity;
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   curDay  = dt.day;
   curWeek = ISOWeek(TimeCurrent());

   LogInfo(StringFormat("EA initialise sur %s | biais=%s conf=%s entree=%s | mode=%s",
           _Symbol, EnumToString(InpTF_Bias), EnumToString(InpTF_Confirm),
           EnumToString(InpTF_Entry), (InpMode==MODE_STRICT?"STRICT":"AGRESSIF")));

   return(INIT_SUCCEEDED);
}

//===================================================================//
//                         ONDEINIT                                  //
//===================================================================//
void OnDeinit(const int reason)
{
   DiagFin();
   IndicatorRelease(hEmaFast_E); IndicatorRelease(hEmaMid_E);
   IndicatorRelease(hEmaSlow_E); IndicatorRelease(hEmaTrend_E);
   IndicatorRelease(hEmaFast_C); IndicatorRelease(hEmaSlow_C);
   IndicatorRelease(hEmaTrend_B);IndicatorRelease(hEmaSlow_B);
   IndicatorRelease(hAdx_B);     IndicatorRelease(hAdx_C);
   IndicatorRelease(hRsi_E);     IndicatorRelease(hBb_E);
   IndicatorRelease(hAtr_E);     IndicatorRelease(hAtr_C);
   ObjectsDeleteAll(0, gPrefix);
   Comment("");
}

//===================================================================//
//                          ONTICK                                   //
//===================================================================//
void OnTick()
{
   //--- Gestion continue des positions ouvertes (a chaque tick) ----
   ManageOpenPositions();

   //--- Traiter le reste seulement a l'ouverture d'une nouvelle barre entree
   datetime t = iTime(_Symbol, InpTF_Entry, 0);
   if(t == lastBarTime) return;
   lastBarTime = t;

   //--- Reset compteurs jour / semaine + circuit breakers ----------
   HandleEquityCounters();

   //--- Charger toutes les donnees indicateurs -----------------------
   if(!RefreshData())
   {
      LogVerbose("Donnees indicateurs pas encore pretes, on saute la barre.");
      UpdateDashboard(0,0,"warmup");
      return;
   }

   //--- Filtres bloquants (retournent une raison si refus) ---------
   string block = "";
   if(!PassHardFilters(block))
   {
      LogVerbose("Trade refuse (filtre): " + block);
      UpdateDashboard(0,0,block);
      return;
   }

   //--- Calcul du biais directionnel multi-TF ----------------------
   int bias = ComputeBias();   // +1 haussier, -1 baissier, 0 neutre
   if(bias == 0)
   {
      LogVerbose("Biais neutre (H4/H1 non alignes ou ADX faible).");
      UpdateDashboard(0,0,"biais neutre");
      return;
   }

   //--- Scoring de confluence sur le TF d'entree -------------------
   string reasons = "";
   int score = ScoreConfluence(bias, reasons);
   int required = (InpMode==MODE_STRICT ? InpMinConfluence : MathMax(2, InpMinConfluence-1));

   UpdateDashboard(bias, score, reasons);

   if(score < required)
   {
      LogVerbose(StringFormat("Confluence insuffisante: %d/%d [%s]", score, required, reasons));
      return;
   }

   //--- Verifier qu'un signal d'entree existe (pullback/breakout) ---
   int entryType = DetectEntryTrigger(bias);   // 1=pullback, 2=breakout, 0=aucun
   if(entryType == 0)
   {
      LogVerbose("Confluence OK mais aucun declencheur d'entree (ni pullback ni breakout).");
      return;
   }

   //--- Limite de positions ----------------------------------------
   if(CountMyPositions() >= InpMaxPositions)
   {
      LogVerbose("Nombre max de positions atteint.");
      return;
   }
   if(HasPositionSameDirection(bias))
   {
      LogVerbose("Position deja ouverte dans cette direction, pas d'empilement.");
      return;
   }

   //--- Tout est aligne : on execute -------------------------------
   string trig = (entryType==1 ? "PULLBACK" : "BREAKOUT");
   LogInfo(StringFormat(">>> SIGNAL %s | dir=%s | score=%d/%d | %s",
           trig, (bias>0?"LONG":"SHORT"), score, required, reasons));
   OpenTrade(bias, reasons + " | " + trig);
}

//===================================================================//
//                      CHARGEMENT DES DONNEES                       //
//===================================================================//
bool RefreshData()
{
   int need = 260; // couvrir EMA200 + marge
   if(CopyBuffer(hEmaFast_E,0,0,50,emaFastE) < 50) { g_diag[0]++; return false; }
   if(CopyBuffer(hEmaMid_E,0,0,50,emaMidE) < 50)
     {
      g_diag[1]++;
      if(g_diag[1] <= 3)
         PrintFormat("DIAGH echec Mid | handles fast=%d mid=%d slow=%d trend=%d bb=%d"
                     " | BarsCalculated fast=%d mid=%d slow=%d trend=%d"
                     " | CopyBuffer=%d erreur=%d | barres dispo M15=%d",
                     hEmaFast_E, hEmaMid_E, hEmaSlow_E, hEmaTrend_E, hBb_E,
                     BarsCalculated(hEmaFast_E), BarsCalculated(hEmaMid_E),
                     BarsCalculated(hEmaSlow_E), BarsCalculated(hEmaTrend_E),
                     CopyBuffer(hEmaMid_E,0,0,50,emaMidE), GetLastError(),
                     Bars(_Symbol, InpTF_Entry));
      return false;
     }
   if(CopyBuffer(hEmaSlow_E,0,0,50,emaSlowE) < 50) { g_diag[2]++; return false; }
   if(CopyBuffer(hEmaTrend_E,0,0,50,emaTrendE) < 50) { g_diag[3]++; return false; }
   if(CopyBuffer(hEmaFast_C,0,0,10,emaFastC) < 10) { g_diag[4]++; return false; }
   if(CopyBuffer(hEmaSlow_C,0,0,10,emaSlowC) < 10) { g_diag[5]++; return false; }
   if(CopyBuffer(hEmaTrend_B,0,0,10,emaTrendB) < 10) { g_diag[6]++; return false; }
   if(CopyBuffer(hEmaSlow_B,0,0,10,emaSlowB) < 10) { g_diag[7]++; return false; }
   if(CopyBuffer(hAdx_B,0,0,5,adxB) < 5) { g_diag[8]++; return false; }
   if(CopyBuffer(hAdx_B,1,0,5,adxDIplusB) < 5) { g_diag[9]++; return false; }
   if(CopyBuffer(hAdx_B,2,0,5,adxDIminusB) < 5) { g_diag[10]++; return false; }
   if(CopyBuffer(hAdx_C,0,0,5,adxC) < 5) { g_diag[11]++; return false; }
   if(CopyBuffer(hRsi_E,0,0,60,rsiE) < 60) { g_diag[12]++; return false; }
   if(CopyBuffer(hBb_E,1,0,50,bbUp) < 50) { g_diag[13]++; return false; } // upper
   if(CopyBuffer(hBb_E,0,0,50,bbMid) < 50) { g_diag[14]++; return false; } // base
   if(CopyBuffer(hBb_E,2,0,50,bbLo) < 50) { g_diag[15]++; return false; } // lower
   if(CopyBuffer(hAtr_E,0,0,60,atrE) < 60) { g_diag[16]++; return false; }
   if(CopyBuffer(hAtr_C,0,0,10,atrC) < 10) { g_diag[17]++; return false; }
   g_diag[18]++;
   return true;
}

//===================================================================//
//                     BIAIS DIRECTIONNEL (multi-TF)                 //
//===================================================================//
// Combine H4 (fond) + H1 (confirmation) + structure optionnelle.
int ComputeBias()
{
   double closeB = iClose(_Symbol, InpTF_Bias, 0);
   double closeC = iClose(_Symbol, InpTF_Confirm, 0);

   //--- Fond H4 : prix vs EMA200 + pente EMA50
   bool biasUp_B   = (closeB > emaTrendB[0]) && (emaSlowB[0] > emaSlowB[1]);
   bool biasDown_B = (closeB < emaTrendB[0]) && (emaSlowB[0] < emaSlowB[1]);

   //--- Confirmation H1 : EMA rapide vs lente + ADX
   bool biasUp_C   = (emaFastC[0] > emaSlowC[0]) && (closeC > emaSlowC[0]);
   bool biasDown_C = (emaFastC[0] < emaSlowC[0]) && (closeC < emaSlowC[0]);

   //--- ADX de fond suffisant (marche en tendance)
   bool trending = (adxB[0] >= InpAdxThreshold);
   if(!trending) return 0;

   //--- Direction ADX (DI+ vs DI-)
   bool diUp   = (adxDIplusB[0] > adxDIminusB[0]);
   bool diDown = (adxDIminusB[0] > adxDIplusB[0]);

   int bias = 0;
   if(biasUp_B && biasUp_C && diUp)     bias = +1;
   if(biasDown_B && biasDown_C && diDown) bias = -1;

   //--- Structure de marche optionnelle (HH/HL) sur TF confirmation
   if(bias != 0 && InpUseMarketStruct)
   {
      int st = MarketStructure(InpTF_Confirm);
      if(bias>0 && st<0) return 0;   // contradiction: on annule
      if(bias<0 && st>0) return 0;
   }
   return bias;
}

// Retourne +1 si HH/HL, -1 si LH/LL, 0 si indetermine (swings fractals simples)
int MarketStructure(ENUM_TIMEFRAMES tf)
{
   int look = 40;
   double hi[], lo[];
   ArraySetAsSeries(hi,true); ArraySetAsSeries(lo,true);
   if(CopyHigh(_Symbol,tf,0,look,hi) < look) return 0;
   if(CopyLow (_Symbol,tf,0,look,lo) < look) return 0;

   double lastSwingHigh=0, prevSwingHigh=0, lastSwingLow=0, prevSwingLow=0;
   int foundH=0, foundL=0;
   for(int i=2; i<look-2 && (foundH<2 || foundL<2); i++)
   {
      if(hi[i]>hi[i-1] && hi[i]>hi[i-2] && hi[i]>hi[i+1] && hi[i]>hi[i+2])
      {
         if(foundH==0){ lastSwingHigh=hi[i]; foundH=1; }
         else if(foundH==1){ prevSwingHigh=hi[i]; foundH=2; }
      }
      if(lo[i]<lo[i-1] && lo[i]<lo[i-2] && lo[i]<lo[i+1] && lo[i]<lo[i+2])
      {
         if(foundL==0){ lastSwingLow=lo[i]; foundL=1; }
         else if(foundL==1){ prevSwingLow=lo[i]; foundL=2; }
      }
   }
   if(foundH<2 || foundL<2) return 0;
   bool hh = lastSwingHigh > prevSwingHigh;
   bool hl = lastSwingLow  > prevSwingLow;
   bool lh = lastSwingHigh < prevSwingHigh;
   bool ll = lastSwingLow  < prevSwingLow;
   if(hh && hl) return +1;
   if(lh && ll) return -1;
   return 0;
}

//===================================================================//
//                   SCORING DE CONFLUENCE                           //
//===================================================================//
// Chaque couche qui confirme le biais ajoute +1. reasons = trace lisible.
int ScoreConfluence(int bias, string &reasons)
{
   int score = 0;
   reasons = "";

   //--- 1) Alignement EMA sur TF entree ----------------------------
   double c = iClose(_Symbol, InpTF_Entry, 0);
   bool emaStackUp   = (emaFastE[0]>emaMidE[0] && emaMidE[0]>emaSlowE[0] && c>emaTrendE[0]);
   bool emaStackDown = (emaFastE[0]<emaMidE[0] && emaMidE[0]<emaSlowE[0] && c<emaTrendE[0]);
   if((bias>0 && emaStackUp) || (bias<0 && emaStackDown)) { score++; reasons+="EMA+"; }

   //--- 2) RSI zone dynamique + divergence -------------------------
   bool rsiOk=false;
   if(bias>0 && rsiE[0] > InpRsiBullZone) rsiOk=true;
   if(bias<0 && rsiE[0] < InpRsiBearZone) rsiOk=true;
   if(rsiOk){ score++; reasons+="RSI+"; }
   if(InpUseRsiDiv)
   {
      int div = RsiDivergence();  // +1 bull, -1 bear
      if((bias>0 && div>0) || (bias<0 && div<0)) { score++; reasons+="DIV+"; }
   }

   //--- 3) Volatilite : squeeze/expansion + ATR sain ---------------
   bool squeeze = IsSqueeze();          // compression = pretes a exploser
   double atrMed = MedianAtr();
   bool atrHealthy = (atrE[0] >= atrMed*InpAtrMinMult && atrE[0] <= atrMed*InpAtrMaxMult);
   if(atrHealthy){ score++; reasons+="ATR+"; }
   if(squeeze){ score++; reasons+="SQZ+"; }

   //--- 4) Volume / participation ----------------------------------
   if(InpUseVolume)
   {
      if(RelativeVolumeOk()) { score++; reasons+="VOL+"; }
      if(InpUseVWAP)
      {
         double vwap = SessionVWAP();
         if(vwap>0)
         {
            if((bias>0 && c>vwap) || (bias<0 && c<vwap)) { score++; reasons+="VWAP+"; }
         }
      }
      if(InpUseCVD)
      {
         int cvd = CvdBias();  // +1 acheteur, -1 vendeur
         if((bias>0 && cvd>0) || (bias<0 && cvd<0)) { score++; reasons+="CVD+"; }
      }
   }
   return score;
}

//===================================================================//
//                DETECTION DECLENCHEUR D'ENTREE                     //
//===================================================================//
// 1 = pullback vers EMA/VWAP puis rejet ; 2 = breakout confirme ; 0 = rien
int DetectEntryTrigger(int bias)
{
   double c0 = iClose(_Symbol, InpTF_Entry, 0);
   double c1 = iClose(_Symbol, InpTF_Entry, 1);
   double l0 = iLow(_Symbol, InpTF_Entry, 0);
   double h0 = iHigh(_Symbol, InpTF_Entry, 0);
   double l1 = iLow(_Symbol, InpTF_Entry, 1);
   double h1 = iHigh(_Symbol, InpTF_Entry, 1);

   //--- PULLBACK : la barre precedente a touche EMA20/VWAP, la barre
   //    courante rejette dans le sens du biais.
   if(InpAllowPullback)
   {
      double refPB = emaMidE[1];
      double vwap = (InpUseVWAP ? SessionVWAP() : 0);
      if(bias>0)
      {
         bool touched = (l1 <= refPB) || (vwap>0 && l1<=vwap);
         bool reject  = (c0 > c1) && (c0 > emaMidE[0]);
         if(touched && reject) return 1;
      }
      else
      {
         bool touched = (h1 >= refPB) || (vwap>0 && h1>=vwap);
         bool reject  = (c0 < c1) && (c0 < emaMidE[0]);
         if(touched && reject) return 1;
      }
   }

   //--- BREAKOUT : cassure du plus haut/bas des N dernieres barres
   //    avec cloture au-dela et bande Bollinger franchie.
   if(InpAllowBreakout)
   {
      int win = 10;
      double hh=-DBL_MAX, ll=DBL_MAX;
      for(int i=1;i<=win;i++)
      {
         hh = MathMax(hh, iHigh(_Symbol,InpTF_Entry,i));
         ll = MathMin(ll, iLow (_Symbol,InpTF_Entry,i));
      }
      if(bias>0 && c0>hh && c0>=bbUp[0]) return 2;
      if(bias<0 && c0<ll && c0<=bbLo[0]) return 2;
   }
   return 0;
}

//===================================================================//
//              COUCHES ANALYTIQUES (indicateurs derives)            //
//===================================================================//

// Divergence RSI simple sur TF entree : compare 2 derniers swings.
int RsiDivergence()
{
   int look = 30;
   double loP=DBL_MAX, loP2=DBL_MAX; int idxLo=-1, idxLo2=-1;
   double hiP=-DBL_MAX,hiP2=-DBL_MAX; int idxHi=-1, idxHi2=-1;

   for(int i=2;i<look;i++)
   {
      double lo = iLow(_Symbol,InpTF_Entry,i);
      double hi = iHigh(_Symbol,InpTF_Entry,i);
      bool swingLo = (lo<iLow(_Symbol,InpTF_Entry,i-1) && lo<iLow(_Symbol,InpTF_Entry,i+1));
      bool swingHi = (hi>iHigh(_Symbol,InpTF_Entry,i-1)&& hi>iHigh(_Symbol,InpTF_Entry,i+1));
      if(swingLo){ if(idxLo<0){loP=lo;idxLo=i;} else if(idxLo2<0){loP2=lo;idxLo2=i;} }
      if(swingHi){ if(idxHi<0){hiP=hi;idxHi=i;} else if(idxHi2<0){hiP2=hi;idxHi2=i;} }
   }
   // Bullish : prix LL mais RSI HL
   if(idxLo>=0 && idxLo2>=0)
   {
      if(loP<loP2 && rsiE[idxLo]>rsiE[idxLo2]) return +1;
   }
   // Bearish : prix HH mais RSI LH
   if(idxHi>=0 && idxHi2>=0)
   {
      if(hiP>hiP2 && rsiE[idxHi]<rsiE[idxHi2]) return -1;
   }
   return 0;
}

// Squeeze : Bollinger a l'interieur des Keltner (compression de vol).
bool IsSqueeze()
{
   double kMidBuf[]; ArraySetAsSeries(kMidBuf,true);
   // Keltner base = EMA(Keltner period) ; bornes = base +/- mult*ATR
   int hEmaK = iMA(_Symbol,InpTF_Entry,InpKeltnerPeriod,0,MODE_EMA,PRICE_CLOSE);
   static int vu = 0;
   if(vu < 2) { vu++;
      PrintFormat("DIAGK IsSqueeze : hEmaK=%d  hEmaMid_E=%d  identiques=%s"
                  "  (Keltner=%d, EmaMid=%d) -> IndicatorRelease va %s",
                  hEmaK, hEmaMid_E, (hEmaK==hEmaMid_E ? "OUI" : "non"),
                  InpKeltnerPeriod, InpEmaMid,
                  (hEmaK==hEmaMid_E ? "DETRUIRE hEmaMid_E" : "ne rien casser")); }
   if(hEmaK==INVALID_HANDLE) return false;
   double emaK[]; ArraySetAsSeries(emaK,true);
   if(CopyBuffer(hEmaK,0,0,3,emaK)<3){ IndicatorRelease(hEmaK); return false; }
   double kUp = emaK[0] + InpKeltnerMult*atrE[0];
   double kLo = emaK[0] - InpKeltnerMult*atrE[0];
   IndicatorRelease(hEmaK);
   return (bbUp[0]<kUp && bbLo[0]>kLo);
}

// ATR median sur 50 barres (reference "sante" de volatilite).
double MedianAtr()
{
   double tmp[]; ArrayResize(tmp,50);
   for(int i=0;i<50;i++) tmp[i]=atrE[i];
   ArraySort(tmp);
   return tmp[25];
}

// Volume relatif : volume barre courante vs moyenne.
bool RelativeVolumeOk()
{
   long vol[]; ArraySetAsSeries(vol,true);
   int n = InpRelVolPeriod+2;
   if(CopyTickVolume(_Symbol,InpTF_Entry,0,n,vol) < n) return false;
   double sum=0; for(int i=1;i<=InpRelVolPeriod;i++) sum+=(double)vol[i];
   double avg = sum/InpRelVolPeriod;
   if(avg<=0) return false;
   return ((double)vol[0]/avg >= InpRelVolThreshold);
}

// VWAP de session (ancre a l'ouverture du jour serveur).
double SessionVWAP()
{
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   dt.hour=0; dt.min=0; dt.sec=0;
   datetime sessionStart = StructToTime(dt);
   int bars = iBarShift(_Symbol,InpTF_Entry,sessionStart,false);
   if(bars<=0) bars=1;
   bars = MathMin(bars, 300);

   double pv=0, vv=0;
   for(int i=0;i<=bars;i++)
   {
      double h=iHigh(_Symbol,InpTF_Entry,i);
      double l=iLow(_Symbol,InpTF_Entry,i);
      double c=iClose(_Symbol,InpTF_Entry,i);
      double tp=(h+l+c)/3.0;
      long v=iTickVolume(_Symbol,InpTF_Entry,i);
      pv += tp*(double)v;
      vv += (double)v;
   }
   if(vv<=0) return 0;
   return pv/vv;
}

// CVD proxy : delta cumule sur la session via direction des barres.
// (approximation tick-volume, PAS du vrai order flow - documente).
int CvdBias()
{
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   dt.hour=0; dt.min=0; dt.sec=0;
   datetime sessionStart = StructToTime(dt);
   int bars = iBarShift(_Symbol,InpTF_Entry,sessionStart,false);
   if(bars<=0) bars=1; bars=MathMin(bars,300);

   double cvd=0;
   for(int i=0;i<=bars;i++)
   {
      double o=iOpen(_Symbol,InpTF_Entry,i);
      double c=iClose(_Symbol,InpTF_Entry,i);
      long v=iTickVolume(_Symbol,InpTF_Entry,i);
      if(c>o) cvd += (double)v;
      else if(c<o) cvd -= (double)v;
   }
   if(cvd>0) return +1;
   if(cvd<0) return -1;
   return 0;
}

//===================================================================//
//                     FILTRES DE ROBUSTESSE                         //
//===================================================================//
bool PassHardFilters(string &why)
{
   //--- Circuit breakers ------------------------------------------
   if(circuitBreakerDay)  { why="circuit breaker JOUR actif";  return false; }
   if(circuitBreakerWeek) { why="circuit breaker SEMAINE actif";return false; }
   if(InpRiskOff)         { why="mode RISK-OFF actif";          return false; }

   //--- Spread -----------------------------------------------------
   double spread = (double)SymbolInfoInteger(_Symbol,SYMBOL_SPREAD);
   if(spread > InpMaxSpreadPts) { why=StringFormat("spread %.0f > max %.0f",spread,InpMaxSpreadPts); return false; }

   //--- Jour de la semaine ----------------------------------------
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   bool dayOk=false;
   switch(dt.day_of_week)
   {
      case 1: dayOk=InpTradeMon; break;
      case 2: dayOk=InpTradeTue; break;
      case 3: dayOk=InpTradeWed; break;
      case 4: dayOk=InpTradeThu; break;
      case 5: dayOk=InpTradeFri; break;
      default: dayOk=false;      break; // weekend
   }
   if(!dayOk){ why="jour desactive"; return false; }

   //--- Session ----------------------------------------------------
   if(InpUseSessionFilter)
   {
      int h = dt.hour;
      bool inSess;
      if(InpSessionStartHour <= InpSessionEndHour)
         inSess = (h>=InpSessionStartHour && h<InpSessionEndHour);
      else // session qui chevauche minuit
         inSess = (h>=InpSessionStartHour || h<InpSessionEndHour);
      if(!inSess){ why="hors session"; return false; }
   }

   //--- News (fenetre de blackout manuelle) -----------------------
   if(InpUseNewsFilter && StringLen(InpNewsTimes)>0)
   {
      if(InNewsBlackout()){ why="fenetre news"; return false; }
   }
   return true;
}

// Parse "HH:MM,HH:MM" et verifie si on est dans +/- buffer d'un evenement.
bool InNewsBlackout()
{
   string parts[];
   int n = StringSplit(InpNewsTimes, ',', parts);
   if(n<=0) return false;
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   int nowMin = dt.hour*60 + dt.min;
   for(int i=0;i<n;i++)
   {
      string p = parts[i];
      StringTrimLeft(p); StringTrimRight(p);
      int colon = StringFind(p,":");
      if(colon<0) continue;
      int hh = (int)StringToInteger(StringSubstr(p,0,colon));
      int mm = (int)StringToInteger(StringSubstr(p,colon+1));
      int evMin = hh*60+mm;
      if(MathAbs(nowMin-evMin) <= InpNewsBufferMin) return true;
   }
   return false;
}

//===================================================================//
//                   COMPTEURS EQUITY / CIRCUIT BREAKER              //
//===================================================================//
void HandleEquityCounters()
{
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);

   //--- Nouveau jour
   if(dt.day != curDay)
   {
      curDay = dt.day;
      dayStartEquity = eq;
      circuitBreakerDay = false;
      LogInfo("Nouveau jour: reset circuit breaker journalier.");
   }
   //--- Nouvelle semaine (ISO)
   int wk = ISOWeek(TimeCurrent());
   if(wk != curWeek)
   {
      curWeek = wk;
      weekStartEquity = eq;
      circuitBreakerWeek = false;
      lossStreak = 0;
      LogInfo("Nouvelle semaine: reset circuit breaker hebdo + streak.");
   }

   //--- Verifier seuils
   double ddDay  = (dayStartEquity  - eq) / dayStartEquity  * 100.0;
   double ddWeek = (weekStartEquity - eq) / weekStartEquity * 100.0;
   if(ddDay >= InpMaxDailyLossPct && !circuitBreakerDay)
   {
      circuitBreakerDay = true;
      LogInfo(StringFormat("!!! CIRCUIT BREAKER JOUR : DD %.2f%% >= %.2f%%. Arret entrees.", ddDay, InpMaxDailyLossPct));
      SendAlert(StringFormat("%s: circuit breaker JOUR (%.2f%%)",_Symbol,ddDay));
   }
   if(ddWeek >= InpMaxWeeklyLossPct && !circuitBreakerWeek)
   {
      circuitBreakerWeek = true;
      LogInfo(StringFormat("!!! CIRCUIT BREAKER SEMAINE : DD %.2f%% >= %.2f%%.", ddWeek, InpMaxWeeklyLossPct));
      SendAlert(StringFormat("%s: circuit breaker SEMAINE (%.2f%%)",_Symbol,ddWeek));
   }
}

//===================================================================//
//                  EXECUTION / OUVERTURE DE TRADE                   //
//===================================================================//
void OpenTrade(int bias, string reason)
{
   double atr = atrE[0];
   if(atr<=0){ LogInfo("ATR nul, ouverture annulee."); return; }

   double ask = SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol,SYMBOL_BID);
   double entry = (bias>0 ? ask : bid);

   //--- Stop Loss : ATR ou structure (le plus eloigne = plus sur) --
   double slDist = atr * InpSL_ATR;
   double sl;
   if(bias>0)
   {
      sl = entry - slDist;
      if(InpSL_UseStructure)
      {
         double sw = RecentSwingLow(InpTF_Entry, 15);
         if(sw>0 && sw<sl) sl = sw - atr*0.1; // marge sous le swing
      }
   }
   else
   {
      sl = entry + slDist;
      if(InpSL_UseStructure)
      {
         double sw = RecentSwingHigh(InpTF_Entry, 15);
         if(sw>0 && sw>sl) sl = sw + atr*0.1;
      }
   }

   double realSlDist = MathAbs(entry - sl);
   if(realSlDist <= 0){ LogInfo("Distance SL nulle, annule."); return; }

   //--- Take Profit runner ----------------------------------------
   double tp = (bias>0 ? entry + atr*InpTP_ATR : entry - atr*InpTP_ATR);

   //--- Position sizing % capital ---------------------------------
   double lots = CalcLotSize(realSlDist);
   if(lots<=0){ LogInfo("Lot calcule <= 0, annule."); return; }

   //--- Normalisation -------------------------------------------------
   sl = NormalizeDouble(sl, _Digits);
   tp = NormalizeDouble(tp, _Digits);

   bool ok;
   if(bias>0) ok = trade.Buy(lots,_Symbol,ask,sl,tp,BuildComment(reason));
   else       ok = trade.Sell(lots,_Symbol,bid,sl,tp,BuildComment(reason));

   if(ok)
   {
      LogInfo(StringFormat("TRADE OUVERT %s | lots=%.2f entry=%.2f SL=%.2f TP=%.2f (R=%.1f pts)",
              (bias>0?"BUY":"SELL"), lots, entry, sl, tp, realSlDist/_Point));
      SendAlert(StringFormat("%s %s ouvert @ %.2f | SL %.2f TP %.2f",
                _Symbol,(bias>0?"BUY":"SELL"),entry,sl,tp));
      if(InpDrawObjects) DrawEntryMarker(bias, entry);
   }
   else
   {
      LogInfo(StringFormat("ECHEC ouverture: %d - %s", trade.ResultRetcode(), trade.ResultRetcodeDescription()));
   }
}

//--- Taille de lot : risque % capital / distance SL -----------------
double CalcLotSize(double slDistPrice)
{
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double riskPct = InpRiskPct;

   //--- Money management adaptatif : reduire apres serie de pertes -
   if(InpReduceAfterLoss && lossStreak >= InpLossStreakTrig)
   {
      riskPct *= InpRiskReduceFactor;
      LogVerbose(StringFormat("Risque reduit a %.2f%% (streak=%d).", riskPct, lossStreak));
   }

   double riskMoney = equity * riskPct/100.0;

   double tickVal = SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE);
   double tickSize= SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tickSize<=0 || tickVal<=0) return 0;

   double lossPerLot = (slDistPrice/tickSize)*tickVal;
   if(lossPerLot<=0) return 0;

   double lots = riskMoney / lossPerLot;

   //--- Contraintes broker
   double minLot = SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double maxLot = SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double step   = SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   if(step>0) lots = MathFloor(lots/step)*step;
   lots = MathMax(minLot, MathMin(maxLot, lots));
   return NormalizeDouble(lots, 2);
}

//===================================================================//
//                 GESTION DES POSITIONS OUVERTES                    //
//===================================================================//
void ManageOpenPositions()
{
   for(int i=PositionsTotal()-1; i>=0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(!posinfo.SelectByTicket(ticket)) continue;
      if(posinfo.Magic()!=InpMagic || posinfo.Symbol()!=_Symbol) continue;

      long   type   = posinfo.PositionType();
      double open   = posinfo.PriceOpen();
      double sl     = posinfo.StopLoss();
      double tp     = posinfo.TakeProfit();
      double vol    = posinfo.Volume();
      double price  = (type==POSITION_TYPE_BUY ? SymbolInfoDouble(_Symbol,SYMBOL_BID)
                                               : SymbolInfoDouble(_Symbol,SYMBOL_ASK));
      double atr    = (ArraySize(atrE)>0 ? atrE[0] : 0);
      if(atr<=0) atr = open*0.001;

      double initRisk = MathAbs(open - sl);
      if(initRisk<=0) initRisk = atr*InpSL_ATR;
      double rMultiple = (type==POSITION_TYPE_BUY ? (price-open) : (open-price)) / initRisk;

      //--- Sortie partielle a x R ----------------------------------
      if(InpUsePartial && rMultiple >= InpPartialAtR && !PartialDone(ticket))
      {
         double closeVol = NormalizeDouble(vol*InpPartialPct/100.0, 2);
         double minLot = SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
         if(closeVol>=minLot && (vol-closeVol)>=minLot)
         {
            if(trade.PositionClosePartial(ticket, closeVol))
            {
               LogInfo(StringFormat("Sortie partielle %.0f%% @ %.1fR (ticket %I64u)", InpPartialPct, rMultiple, ticket));
               MarkPartial(ticket);
            }
         }
      }

      //--- Break-even ---------------------------------------------
      if(InpUseBreakEven && rMultiple >= InpBE_AtR)
      {
         double bePrice = (type==POSITION_TYPE_BUY ? open + initRisk*InpBE_LockAtR
                                                   : open - initRisk*InpBE_LockAtR);
         bePrice = NormalizeDouble(bePrice,_Digits);
         bool improve = (type==POSITION_TYPE_BUY ? (sl<bePrice) : (sl>bePrice));
         if(improve) { trade.PositionModify(ticket, bePrice, tp); }
      }

      //--- Trailing Chandelier (x ATR) ----------------------------
      if(InpUseTrailing && rMultiple >= InpBE_AtR)
      {
         double newSl;
         if(type==POSITION_TYPE_BUY)
         {
            newSl = price - atr*InpTrailAtrMult;
            if(newSl>sl) trade.PositionModify(ticket, NormalizeDouble(newSl,_Digits), tp);
         }
         else
         {
            newSl = price + atr*InpTrailAtrMult;
            if(newSl<sl || sl==0) trade.PositionModify(ticket, NormalizeDouble(newSl,_Digits), tp);
         }
      }

      //--- Time-based exit ----------------------------------------
      if(InpUseTimeExit)
      {
         datetime openTime = (datetime)posinfo.Time();
         int barsHeld = iBarShift(_Symbol,InpTF_Entry,openTime,false);
         bool sessionEnding = SessionAboutToClose();
         if(barsHeld >= InpMaxBarsInTrade || sessionEnding)
         {
            string r = (sessionEnding ? "fin de session" : "duree max atteinte");
            if(trade.PositionClose(ticket))
               LogInfo(StringFormat("Fermeture time-exit (%s) ticket %I64u", r, ticket));
         }
      }
   }
}

//--- Fin de session imminente ? ------------------------------------
bool SessionAboutToClose()
{
   if(!InpUseSessionFilter || !InpUseTimeExit) return false;
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   return (dt.hour == InpSessionEndHour-1 && dt.min>=45);
}

//--- Suivi "partiel deja pris" via objet global -------------------
bool PartialDone(ulong ticket){ return GlobalVariableCheck(PartialKey(ticket)); }
void MarkPartial(ulong ticket){ GlobalVariableSet(PartialKey(ticket), 1.0); }
string PartialKey(ulong ticket){ return StringFormat("%sP_%I64u", gPrefix, ticket); }

//--- Swings recents ------------------------------------------------
double RecentSwingLow(ENUM_TIMEFRAMES tf, int look)
{
   double ll=DBL_MAX;
   for(int i=1;i<=look;i++) ll=MathMin(ll,iLow(_Symbol,tf,i));
   return (ll==DBL_MAX?0:ll);
}
double RecentSwingHigh(ENUM_TIMEFRAMES tf, int look)
{
   double hh=-DBL_MAX;
   for(int i=1;i<=look;i++) hh=MathMax(hh,iHigh(_Symbol,tf,i));
   return (hh==-DBL_MAX?0:hh);
}

//===================================================================//
//                   SUIVI DES TRADES FERMES (streak)               |//
//===================================================================//
void OnTradeTransaction(const MqlTradeTransaction &trans,
                        const MqlTradeRequest &request,
                        const MqlTradeResult &result)
{
   if(trans.type != TRADE_TRANSACTION_DEAL_ADD) return;
   ulong dealTicket = trans.deal;
   if(dealTicket==0) return;
   if(!HistoryDealSelect(dealTicket)) return;

   if(HistoryDealGetInteger(dealTicket,DEAL_MAGIC)!=InpMagic) return;
   if(HistoryDealGetString(dealTicket,DEAL_SYMBOL)!=_Symbol) return;
   long entry = HistoryDealGetInteger(dealTicket,DEAL_ENTRY);
   if(entry != DEAL_ENTRY_OUT && entry != DEAL_ENTRY_OUT_BY) return;

   double profit = HistoryDealGetDouble(dealTicket,DEAL_PROFIT)
                 + HistoryDealGetDouble(dealTicket,DEAL_SWAP)
                 + HistoryDealGetDouble(dealTicket,DEAL_COMMISSION);

   if(profit < 0) { lossStreak++; }
   else if(profit > 0) { lossStreak = 0; }

   // Nettoyage de la variable globale "partiel" liee a la position
   ulong posId = HistoryDealGetInteger(dealTicket,DEAL_POSITION_ID);
   string key = PartialKey(posId);
   if(GlobalVariableCheck(key)) GlobalVariableDel(key);

   LogVerbose(StringFormat("Deal ferme: PnL=%.2f | streak pertes=%d", profit, lossStreak));
}

//===================================================================//
//                          DASHBOARD                                //
//===================================================================//
void UpdateDashboard(int bias, int score, string state)
{
   if(!InpShowDashboard) return;
   double eq   = AccountInfoDouble(ACCOUNT_EQUITY);
   double bal  = AccountInfoDouble(ACCOUNT_BALANCE);
   double ddDay= (dayStartEquity>0 ? (dayStartEquity-eq)/dayStartEquity*100.0 : 0);
   double ddWk = (weekStartEquity>0? (weekStartEquity-eq)/weekStartEquity*100.0 : 0);
   double floatPnl = eq - bal;
   string biasTxt = (bias>0?"HAUSSIER":(bias<0?"BAISSIER":"neutre"));
   string cbTxt = (circuitBreakerDay||circuitBreakerWeek?"  [CIRCUIT BREAKER]":"");

   string s = "\n";
   s += "======== ConfluenceEA  ("+_Symbol+") ========\n";
   s += StringFormat(" Etat        : %s%s\n", state, cbTxt);
   s += StringFormat(" Biais MTF   : %s\n", biasTxt);
   s += StringFormat(" Confluence  : %d / %d\n", score, InpMinConfluence);
   s += StringFormat(" Positions   : %d / %d   streak-pertes: %d\n", CountMyPositions(), InpMaxPositions, lossStreak);
   s += "--------------------------------------------\n";
   s += StringFormat(" Balance     : %.2f\n", bal);
   s += StringFormat(" Equity      : %.2f  (flot: %.2f)\n", eq, floatPnl);
   s += StringFormat(" DD jour     : %.2f%%  / max %.2f%%\n", ddDay, InpMaxDailyLossPct);
   s += StringFormat(" DD semaine  : %.2f%%  / max %.2f%%\n", ddWk, InpMaxWeeklyLossPct);
   s += StringFormat(" Risque base : %.2f%%\n", InpRiskPct);
   s += "============================================";
   Comment(s);
}

//===================================================================//
//                     OBJETS GRAPHIQUES                             //
//===================================================================//
void DrawEntryMarker(int bias, double price)
{
   string name = StringFormat("%sArr_%d", gPrefix, (int)TimeCurrent());
   ObjectCreate(0,name,OBJ_ARROW, 0, TimeCurrent(), price);
   ObjectSetInteger(0,name,OBJPROP_ARROWCODE,(bias>0?233:234));
   ObjectSetInteger(0,name,OBJPROP_COLOR,(bias>0?clrLime:clrRed));
   ObjectSetInteger(0,name,OBJPROP_WIDTH,2);

   if(InpUseVWAP)
   {
      double vwap = SessionVWAP();
      if(vwap>0)
      {
         string vn = gPrefix+"VWAP";
         if(ObjectFind(0,vn)<0) ObjectCreate(0,vn,OBJ_HLINE,0,0,vwap);
         ObjectSetDouble(0,vn,OBJPROP_PRICE,vwap);
         ObjectSetInteger(0,vn,OBJPROP_COLOR,clrGold);
         ObjectSetInteger(0,vn,OBJPROP_STYLE,STYLE_DOT);
      }
   }
}

//===================================================================//
//                    ALERTES & LOGS                                 //
//===================================================================//
void SendAlert(string msg)
{
   if(InpAlertPush)  SendNotification(msg);
   if(InpAlertEmail) SendMail("ConfluenceEA - "+_Symbol, msg);
   if(InpAlertTelegram && StringLen(InpTgToken)>0 && StringLen(InpTgChatId)>0)
      SendTelegram(msg);
}

void SendTelegram(string text)
{
   string url = "https://api.telegram.org/bot"+InpTgToken+"/sendMessage";
   string headers = "Content-Type: application/x-www-form-urlencoded\r\n";
   string post = "chat_id="+InpTgChatId+"&text="+UrlEncode(text);
   char data[], result[]; string rheaders;
   StringToCharArray(post,data,0,StringLen(post),CP_UTF8);
   ArrayResize(data, ArraySize(data)-1);
   int res = WebRequest("POST", url, headers, 5000, data, result, rheaders);
   if(res==-1) LogVerbose("Telegram: WebRequest echoue (autoriser l'URL dans les options). Err "+(string)GetLastError());
}

string UrlEncode(string s)
{
   string out="";
   for(int i=0;i<StringLen(s);i++)
   {
      ushort c = StringGetCharacter(s,i);
      if((c>='0'&&c<='9')||(c>='A'&&c<='Z')||(c>='a'&&c<='z')) out+=ShortToString(c);
      else if(c==' ') out+="%20";
      else out+=StringFormat("%%%02X",c);
   }
   return out;
}

void LogInfo(string msg){ Print("[ConfEA] ", msg); }
void LogVerbose(string msg){ if(InpVerboseLog) Print("[ConfEA][v] ", msg); }

//===================================================================//
//                          HELPERS                                  //
//===================================================================//
int CountMyPositions()
{
   int c=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i);
      if(posinfo.SelectByTicket(tk) && posinfo.Magic()==InpMagic && posinfo.Symbol()==_Symbol) c++;
   }
   return c;
}

bool HasPositionSameDirection(int bias)
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i);
      if(posinfo.SelectByTicket(tk) && posinfo.Magic()==InpMagic && posinfo.Symbol()==_Symbol)
      {
         long tp = posinfo.PositionType();
         if(bias>0 && tp==POSITION_TYPE_BUY)  return true;
         if(bias<0 && tp==POSITION_TYPE_SELL) return true;
      }
   }
   return false;
}

string BuildComment(string extra){ return InpTradeComment+"|"+extra; }

int ISOWeek(datetime t)
{
   MqlDateTime dt; TimeToStruct(t,dt);
   return dt.year*100 + (dt.day_of_year/7);
}
//+------------------------------------------------------------------+
