//+------------------------------------------------------------------+
//|                                          ConfluenceEA_BTC.mq5     |
//|         Expert Advisor institutionnel multi-confluence - BITCOIN  |
//|     Trend + Volume(+OrderFlow proxy) + Volatilite  multi-TF       |
//|                                                                   |
//|  Instrument cible : BTCUSDT (real volume) ou BTCUSD (CFD)         |
//|  Marche 24/24 : gestion fine de la liquidite, pas de close classique|
//|  TF : H4 biais / H1 confirmation / M15 entree (M5 possible)       |
//|                                                                   |
//|  Priorite absolue : SURVIE face a la volatilite extreme,          |
//|  flash crashes et changements de regime. Robustesse > profit brut.|
//+------------------------------------------------------------------+
#property copyright "Jeremy"
#property version   "1.00"
#property strict
#property description "EA multi-confluence BITCOIN - 24/24, gestion liquidite, protection cascade, Volume Profile."

#include <Trade\Trade.mqh>
#include <Trade\PositionInfo.mqh>
#include <Trade\SymbolInfo.mqh>

//===================================================================//
//                           INPUTS                                  //
//===================================================================//

//--- 0. General -----------------------------------------------------
input group "=== GENERAL ==="
input long     InpMagic            = 770022;      // Magic number (unique par instance)
input string   InpTradeComment     = "ConfBTC";   // Commentaire des ordres
input bool     InpVerboseLog       = true;        // Journal detaille
input bool     InpShowDashboard    = true;        // Dashboard temps reel
input bool     InpDrawObjects      = true;        // Dessiner fleches / VWAP / POC
input bool     InpSemiAuto         = false;       // Mode semi-auto (signal + validation manuelle)

//--- 1. Timeframes multi-TF ----------------------------------------
input group "=== TIMEFRAMES (multi-TF) ==="
input ENUM_TIMEFRAMES InpTF_Bias   = PERIOD_H4;   // TF biais directionnel
input ENUM_TIMEFRAMES InpTF_Confirm= PERIOD_H1;   // TF confirmation
input ENUM_TIMEFRAMES InpTF_Entry  = PERIOD_M15;  // TF entree (M5 ok pour scalp plus rapide)

//--- 2A. Trend filter (seuil ADX dynamique BTC) --------------------
input group "=== 2A. BIAIS DIRECTIONNEL ==="
input int      InpEmaFast          = 9;           // EMA rapide
input int      InpEmaMid           = 21;          // EMA moyenne (21 = standard crypto)
input int      InpEmaSlow          = 50;          // EMA lente
input int      InpEmaTrend         = 200;         // EMA de fond
input int      InpAdxPeriod        = 14;          // Periode ADX
input double   InpAdxBase          = 20.0;        // Seuil ADX de base
input bool     InpAdxDynamic       = true;        // Seuil ADX adapte a la volatilite BTC
input double   InpAdxVolFactor     = 4.0;         // Ampleur d'adaptation dynamique
input bool     InpUseMarketStruct  = true;        // Structure HH/HL
input bool     InpStructUseVP      = true;        // Confirmer structure par Volume Profile

//--- 2B. Momentum + Volatilite (seuils crypto) ---------------------
input group "=== 2B. MOMENTUM + VOLATILITE ==="
input int      InpRsiPeriod        = 14;          // RSI
input double   InpRsiBullZone      = 50.0;        // Zone dynamique haussiere
input double   InpRsiBearZone      = 50.0;        // Zone dynamique baissiere
input bool     InpUseRsiDiv        = true;        // Divergences RSI (tres utile BTC)
input int      InpBbPeriod         = 20;          // Bollinger
input double   InpBbDev            = 2.0;         // Deviation Bollinger
input int      InpKeltnerPeriod    = 20;          // Keltner
input double   InpKeltnerMult      = 1.5;         // Multiplicateur Keltner (ATR)
input int      InpAtrPeriod        = 14;          // ATR
input double   InpAtrMinMult       = 0.5;         // ATR mini (x median) - trop calme
input double   InpAtrMaxMult       = 3.5;         // ATR maxi (x median) - chaos (plus large sur BTC)

//--- 2C. Volume / Order Flow (critique sur BTC) --------------------
input group "=== 2C. VOLUME / ORDER FLOW ==="
input bool     InpUseVolume        = true;        // Activer couche volume
input int      InpRelVolPeriod     = 20;          // Periode moyenne de volume
input double   InpRelVolThreshold  = 1.2;         // Volume relatif mini (x moyenne)
input bool     InpUseVWAP          = true;        // VWAP sessionnel (jour UTC)
input bool     InpUseAnchoredVWAP  = true;        // Anchored VWAP (ouverture de semaine)
input bool     InpUseCVD           = true;        // CVD proxy (delta tick volume)
input bool     InpUseVolProfile    = true;        // Volume Profile (POC / HVN / LVN)
input int      InpVP_Lookback      = 240;         // Barres pour le Volume Profile
input int      InpVP_Bins          = 30;          // Nombre de niveaux (bins) du profil

//--- 2D. Entrees (dont anti-FOMO) ----------------------------------
input group "=== ENTREES ==="
enum ENUM_MODE { MODE_CONSERV=0, MODE_DYNAMIC=1 };
input ENUM_MODE InpMode            = MODE_CONSERV;// Conservateur (survie) / dynamique (+ trades)
input int      InpMinConfluence    = 4;           // Confluences min (3-4 sur BTC)
input bool     InpAllowPullback    = true;        // Pullback vers VWAP/EMA
input bool     InpAllowBreakout    = true;        // Breakout confirme par volume
input bool     InpAllowContinuation= true;        // Continuation apres squeeze
input bool     InpAntiFomo         = true;        // Filtre anti-FOMO
input double   InpFomoMaxAtr       = 2.5;         // Distance max (x ATR) prix vs EMA21 pour entrer

//--- 2E. Sorties ----------------------------------------------------
input group "=== SORTIES ==="
input double   InpSL_ATR           = 1.8;         // SL = x ATR (plus large sur BTC)
input bool     InpSL_UseStructure  = true;        // SL sur swing structure
input double   InpTP_ATR           = 3.0;         // TP runner = x ATR
input bool     InpUsePartial       = true;        // Scaling out (obligatoire BTC)
input double   InpPartialAtR       = 1.0;         // Partiel a x R
input double   InpPartialPct       = 50.0;        // % ferme au partiel
input bool     InpUseBreakEven     = true;        // Break-even auto
input double   InpBE_AtR           = 1.0;         // BE a x R
input double   InpBE_LockAtR       = 0.1;         // Verrou BE
input bool     InpUseTrailing      = true;        // Trailing Chandelier
input double   InpTrailAtrMult     = 2.5;         // Trailing = x ATR
input bool     InpUseCascadeProt   = true;        // Protection liquidation cascade
input double   InpCascadeSpike     = 2.2;         // Sortie si ATR courant > x ATR median
input bool     InpUseTimeExit      = true;        // Sortie si stagnation
input int      InpMaxBarsInTrade   = 120;         // Sortie forcee apres N barres (TF entree)
input bool     InpStagnLowLiq      = true;        // Sortie stagnation renforcee si faible liquidite

//--- 3. Gestion du risque (encore plus stricte) --------------------
input group "=== 3. RISQUE ==="
input double   InpRiskPct          = 0.5;         // Risque par trade (% capital) 0.3-1.0
input double   InpMaxDailyLossPct  = 3.0;         // Perte max journaliere (%)
input double   InpMaxWeeklyLossPct = 6.0;         // Perte max hebdo (%)
input int      InpMaxPositions     = 1;           // Positions simultanees max (1-2 sur BTC)
input bool     InpReduceAfterLoss  = true;        // Reduire risque apres pertes
input int      InpLossStreakTrig   = 2;           // Pertes consecutives avant reduction
input double   InpRiskReduceFactor = 0.5;         // Facteur de reduction

//--- 4. Filtres marche crypto 24/24 --------------------------------
input group "=== 4. FILTRES CRYPTO 24/24 ==="
input double   InpMaxSpreadPts     = 200.0;       // Spread max (points) - critique BTC
input bool     InpUseLiquidityFilt = true;        // Filtre de liquidite (volume bas = pas de trade)
input double   InpMinLiqRatio      = 0.6;         // Volume courant mini (x moyenne) pour trader
input bool     InpAvoidWeekend     = true;        // Reduire/desactiver le week-end
input bool     InpWeekendDisable   = false;       // true=aucun trade WE, false=taille reduite
input double   InpWeekendRiskMult  = 0.5;         // Facteur de risque le week-end
input bool     InpAvoidDeadHours   = true;        // Eviter nuit asiatique profonde
input int      InpDeadStartHour    = 0;           // Debut plage morte (UTC serveur)
input int      InpDeadEndHour      = 5;           // Fin plage morte
input bool     InpUseVolExtremeFilt= true;        // Pause si volatilite extreme
input double   InpVolExtremeMult   = 3.0;         // ATR courant > x median => pause entrees
input bool     InpUseFunding       = false;       // Filtre funding rate (manuel / API externe)
input double   InpFundingManual    = 0.0;         // Funding rate manuel (%) si pas d'API
input double   InpFundingMax       = 0.05;        // Seuil funding au-dela duquel on evite le sens couteux
input bool     InpUseEventPause    = false;       // Pause avant evenements majeurs (calendrier manuel)
input string   InpEventTimes       = "";          // "YYYY.MM.DD HH:MM" separes par ; (UTC serveur)
input int      InpEventBufferMin   = 30;          // Minutes de pause autour de l'evenement
input bool     InpRiskOff          = false;       // Mode risk-off manuel

//--- 5. Alertes ----------------------------------------------------
input group "=== ALERTES ==="
input bool     InpAlertPush        = false;       // Push
input bool     InpAlertEmail       = false;       // Email
input bool     InpAlertTelegram    = false;       // Telegram (WebRequest a autoriser)
input string   InpTgToken          = "";          // Token bot Telegram
input string   InpTgChatId         = "";          // Chat ID Telegram

//===================================================================//
//                     VARIABLES GLOBALES                            //
//===================================================================//
CTrade         trade;
CPositionInfo  posinfo;
CSymbolInfo    syminfo;

int hEmaFast_E, hEmaMid_E, hEmaSlow_E, hEmaTrend_E;
int hEmaFast_C, hEmaSlow_C;
int hEmaTrend_B, hEmaSlow_B;
int hEmaKelt_E;                       // EMA persistante pour Keltner (perf)
int hAdx_B, hAdx_C;
int hRsi_E;
int hBb_E;
int hAtr_E, hAtr_C;

datetime lastBarTime = 0;
double   dayStartEquity = 0.0, weekStartEquity = 0.0;
int      curDay = -1, curWeek = -1;
int      lossStreak = 0;
bool     circuitBreakerDay = false, circuitBreakerWeek = false;
string   gPrefix = "ConfBTC_";
bool     pendingSignalDir = 0;        // pour mode semi-auto

// Volume Profile (resultats)
double   vpPOC = 0.0;                 // Point of Control
double   vpHVN_hi = 0.0, vpHVN_lo = 0.0; // bornes high-volume node principal
double   vpVA_hi = 0.0,  vpVA_lo = 0.0;  // value area approx (70%)

double emaFastE[], emaMidE[], emaSlowE[], emaTrendE[];
double emaFastC[], emaSlowC[];
double emaTrendB[], emaSlowB[];
double emaKeltE[];
double adxB[], adxDIplusB[], adxDIminusB[], adxC[];
double rsiE[];
double bbUp[], bbMid[], bbLo[];
double atrE[], atrC[];

//===================================================================//
//                          ONINIT                                   //
//===================================================================//
int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(50);   // slippage plus large sur BTC
   trade.SetTypeFillingBySymbol(_Symbol);

   if(!syminfo.Name(_Symbol))
   {
      Print("ERREUR init symbole ", _Symbol);
      return(INIT_FAILED);
   }

   hEmaFast_E  = iMA(_Symbol, InpTF_Entry,   InpEmaFast,  0, MODE_EMA, PRICE_CLOSE);
   hEmaMid_E   = iMA(_Symbol, InpTF_Entry,   InpEmaMid,   0, MODE_EMA, PRICE_CLOSE);
   hEmaSlow_E  = iMA(_Symbol, InpTF_Entry,   InpEmaSlow,  0, MODE_EMA, PRICE_CLOSE);
   hEmaTrend_E = iMA(_Symbol, InpTF_Entry,   InpEmaTrend, 0, MODE_EMA, PRICE_CLOSE);
   hEmaFast_C  = iMA(_Symbol, InpTF_Confirm, InpEmaFast,  0, MODE_EMA, PRICE_CLOSE);
   hEmaSlow_C  = iMA(_Symbol, InpTF_Confirm, InpEmaSlow,  0, MODE_EMA, PRICE_CLOSE);
   hEmaTrend_B = iMA(_Symbol, InpTF_Bias,    InpEmaTrend, 0, MODE_EMA, PRICE_CLOSE);
   hEmaSlow_B  = iMA(_Symbol, InpTF_Bias,    InpEmaSlow,  0, MODE_EMA, PRICE_CLOSE);
   hEmaKelt_E  = iMA(_Symbol, InpTF_Entry,   InpKeltnerPeriod, 0, MODE_EMA, PRICE_CLOSE);

   hAdx_B      = iADX(_Symbol, InpTF_Bias,    InpAdxPeriod);
   hAdx_C      = iADX(_Symbol, InpTF_Confirm, InpAdxPeriod);
   hRsi_E      = iRSI(_Symbol, InpTF_Entry, InpRsiPeriod, PRICE_CLOSE);
   hBb_E       = iBands(_Symbol, InpTF_Entry, InpBbPeriod, 0, InpBbDev, PRICE_CLOSE);
   hAtr_E      = iATR(_Symbol, InpTF_Entry,   InpAtrPeriod);
   hAtr_C      = iATR(_Symbol, InpTF_Confirm, InpAtrPeriod);

   if(hEmaFast_E==INVALID_HANDLE||hEmaMid_E==INVALID_HANDLE||hEmaSlow_E==INVALID_HANDLE||
      hEmaTrend_E==INVALID_HANDLE||hEmaFast_C==INVALID_HANDLE||hEmaSlow_C==INVALID_HANDLE||
      hEmaTrend_B==INVALID_HANDLE||hEmaSlow_B==INVALID_HANDLE||hEmaKelt_E==INVALID_HANDLE||
      hAdx_B==INVALID_HANDLE||hAdx_C==INVALID_HANDLE||hRsi_E==INVALID_HANDLE||
      hBb_E==INVALID_HANDLE||hAtr_E==INVALID_HANDLE||hAtr_C==INVALID_HANDLE)
   {
      Print("ERREUR: handle indicateur invalide.");
      return(INIT_FAILED);
   }

   ArraySetAsSeries(emaFastE,true); ArraySetAsSeries(emaMidE,true);
   ArraySetAsSeries(emaSlowE,true); ArraySetAsSeries(emaTrendE,true);
   ArraySetAsSeries(emaFastC,true); ArraySetAsSeries(emaSlowC,true);
   ArraySetAsSeries(emaTrendB,true);ArraySetAsSeries(emaSlowB,true);
   ArraySetAsSeries(emaKeltE,true);
   ArraySetAsSeries(adxB,true);     ArraySetAsSeries(adxDIplusB,true);
   ArraySetAsSeries(adxDIminusB,true);ArraySetAsSeries(adxC,true);
   ArraySetAsSeries(rsiE,true);
   ArraySetAsSeries(bbUp,true);     ArraySetAsSeries(bbMid,true); ArraySetAsSeries(bbLo,true);
   ArraySetAsSeries(atrE,true);     ArraySetAsSeries(atrC,true);

   dayStartEquity  = AccountInfoDouble(ACCOUNT_EQUITY);
   weekStartEquity = dayStartEquity;
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   curDay=dt.day; curWeek=ISOWeek(TimeCurrent());

   LogInfo(StringFormat("EA BTC initialise sur %s | mode=%s | risque=%.2f%% | maxPos=%d",
           _Symbol,(InpMode==MODE_CONSERV?"CONSERVATEUR":"DYNAMIQUE"),InpRiskPct,InpMaxPositions));
   return(INIT_SUCCEEDED);
}

//===================================================================//
//                         ONDEINIT                                  //
//===================================================================//
void OnDeinit(const int reason)
{
   IndicatorRelease(hEmaFast_E); IndicatorRelease(hEmaMid_E);
   IndicatorRelease(hEmaSlow_E); IndicatorRelease(hEmaTrend_E);
   IndicatorRelease(hEmaFast_C); IndicatorRelease(hEmaSlow_C);
   IndicatorRelease(hEmaTrend_B);IndicatorRelease(hEmaSlow_B);
   IndicatorRelease(hEmaKelt_E);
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
   ManageOpenPositions();   // gestion continue (cascade, trailing, BE, partiel, time)

   datetime t = iTime(_Symbol, InpTF_Entry, 0);
   if(t == lastBarTime) return;
   lastBarTime = t;

   HandleEquityCounters();

   if(!RefreshData()){ UpdateDashboard(0,0,"warmup"); return; }

   // Volume Profile recalcule une fois par barre
   if(InpUseVolProfile) ComputeVolumeProfile();

   string block="";
   if(!PassHardFilters(block)){ LogVerbose("Refuse (filtre): "+block); UpdateDashboard(0,0,block); return; }

   int bias = ComputeBias();
   if(bias==0){ LogVerbose("Biais neutre."); UpdateDashboard(0,0,"biais neutre"); return; }

   string reasons="";
   int score = ScoreConfluence(bias, reasons);
   int required = (InpMode==MODE_CONSERV ? InpMinConfluence : MathMax(3, InpMinConfluence-1));
   UpdateDashboard(bias, score, reasons);

   if(score < required){ LogVerbose(StringFormat("Confluence %d/%d [%s]",score,required,reasons)); return; }

   // Anti-FOMO : refuser si prix trop etendu de l'EMA21
   if(InpAntiFomo && IsOverExtended(bias)){ LogVerbose("Refuse anti-FOMO (mouvement trop etendu)."); return; }

   int entryType = DetectEntryTrigger(bias);
   if(entryType==0){ LogVerbose("Aucun declencheur (pullback/breakout/continuation)."); return; }

   if(CountMyPositions() >= InpMaxPositions){ LogVerbose("Max positions atteint."); return; }
   if(HasPositionSameDirection(bias)){ LogVerbose("Deja en position meme sens."); return; }

   string trig = (entryType==1?"PULLBACK":(entryType==2?"BREAKOUT":"CONTINUATION"));
   LogInfo(StringFormat(">>> SIGNAL %s | dir=%s | score=%d/%d | %s",
           trig,(bias>0?"LONG":"SHORT"),score,required,reasons));

   if(InpSemiAuto)
   {
      pendingSignalDir = bias;
      SendAlert(StringFormat("%s SIGNAL %s %s (score %d) - validation manuelle requise",
                _Symbol,(bias>0?"LONG":"SHORT"),trig,score));
      LogInfo("Mode semi-auto: signal en attente de validation manuelle.");
      return;
   }
   OpenTrade(bias, reasons+" | "+trig);
}

//===================================================================//
//                      CHARGEMENT DES DONNEES                       //
//===================================================================//
bool RefreshData()
{
   if(CopyBuffer(hEmaFast_E ,0,0,50,emaFastE )<50) return false;
   if(CopyBuffer(hEmaMid_E  ,0,0,50,emaMidE  )<50) return false;
   if(CopyBuffer(hEmaSlow_E ,0,0,50,emaSlowE )<50) return false;
   if(CopyBuffer(hEmaTrend_E,0,0,50,emaTrendE)<50) return false;
   if(CopyBuffer(hEmaFast_C ,0,0,10,emaFastC )<10) return false;
   if(CopyBuffer(hEmaSlow_C ,0,0,10,emaSlowC )<10) return false;
   if(CopyBuffer(hEmaTrend_B,0,0,10,emaTrendB)<10) return false;
   if(CopyBuffer(hEmaSlow_B ,0,0,10,emaSlowB )<10) return false;
   if(CopyBuffer(hEmaKelt_E ,0,0,5 ,emaKeltE )<5)  return false;
   if(CopyBuffer(hAdx_B ,0,0,5 ,adxB )<5)          return false;
   if(CopyBuffer(hAdx_B ,1,0,5 ,adxDIplusB )<5)    return false;
   if(CopyBuffer(hAdx_B ,2,0,5 ,adxDIminusB )<5)   return false;
   if(CopyBuffer(hAdx_C ,0,0,5 ,adxC )<5)          return false;
   if(CopyBuffer(hRsi_E ,0,0,60,rsiE )<60)         return false;
   if(CopyBuffer(hBb_E ,1,0,50,bbUp )<50)          return false;
   if(CopyBuffer(hBb_E ,0,0,50,bbMid )<50)         return false;
   if(CopyBuffer(hBb_E ,2,0,50,bbLo )<50)          return false;
   if(CopyBuffer(hAtr_E ,0,0,60,atrE )<60)         return false;
   if(CopyBuffer(hAtr_C ,0,0,10,atrC )<10)         return false;
   return true;
}

//===================================================================//
//                  BIAIS DIRECTIONNEL (multi-TF, BTC)               //
//===================================================================//
int ComputeBias()
{
   double closeB = iClose(_Symbol, InpTF_Bias, 0);
   double closeC = iClose(_Symbol, InpTF_Confirm, 0);

   bool biasUp_B   = (closeB > emaTrendB[0]) && (emaSlowB[0] > emaSlowB[1]);
   bool biasDown_B = (closeB < emaTrendB[0]) && (emaSlowB[0] < emaSlowB[1]);
   bool biasUp_C   = (emaFastC[0] > emaSlowC[0]) && (closeC > emaSlowC[0]);
   bool biasDown_C = (emaFastC[0] < emaSlowC[0]) && (closeC < emaSlowC[0]);

   //--- Seuil ADX dynamique : monte quand la volatilite explose -----
   double adxThresh = InpAdxBase;
   if(InpAdxDynamic)
   {
      double med = MedianAtr();
      double ratio = (med>0 ? atrE[0]/med : 1.0);
      // marche tres volatil => on exige une tendance plus nette
      adxThresh = InpAdxBase + MathMax(0.0,(ratio-1.0))*InpAdxVolFactor;
      adxThresh = MathMin(adxThresh, 40.0);
   }
   if(adxB[0] < adxThresh) return 0;

   bool diUp   = (adxDIplusB[0] > adxDIminusB[0]);
   bool diDown = (adxDIminusB[0] > adxDIplusB[0]);

   int bias=0;
   if(biasUp_B && biasUp_C && diUp)      bias=+1;
   if(biasDown_B && biasDown_C && diDown) bias=-1;

   //--- Structure HH/HL (+ confirmation Volume Profile optionnelle) --
   if(bias!=0 && InpUseMarketStruct)
   {
      int st = MarketStructure(InpTF_Confirm);
      if(bias>0 && st<0) return 0;
      if(bias<0 && st>0) return 0;

      if(InpStructUseVP && InpUseVolProfile && vpPOC>0)
      {
         double c = iClose(_Symbol,InpTF_Entry,0);
         // biais haussier plus fiable si prix accepte AU-DESSUS du POC
         if(bias>0 && c < vpPOC && st==0) return 0;
         if(bias<0 && c > vpPOC && st==0) return 0;
      }
   }
   return bias;
}

int MarketStructure(ENUM_TIMEFRAMES tf)
{
   int look=40; double hi[],lo[];
   ArraySetAsSeries(hi,true); ArraySetAsSeries(lo,true);
   if(CopyHigh(_Symbol,tf,0,look,hi)<look) return 0;
   if(CopyLow (_Symbol,tf,0,look,lo)<look) return 0;
   double lsh=0,psh=0,lsl=0,psl=0; int fH=0,fL=0;
   for(int i=2;i<look-2 && (fH<2||fL<2);i++)
   {
      if(hi[i]>hi[i-1]&&hi[i]>hi[i-2]&&hi[i]>hi[i+1]&&hi[i]>hi[i+2])
      { if(fH==0){lsh=hi[i];fH=1;} else if(fH==1){psh=hi[i];fH=2;} }
      if(lo[i]<lo[i-1]&&lo[i]<lo[i-2]&&lo[i]<lo[i+1]&&lo[i]<lo[i+2])
      { if(fL==0){lsl=lo[i];fL=1;} else if(fL==1){psl=lo[i];fL=2;} }
   }
   if(fH<2||fL<2) return 0;
   if(lsh>psh && lsl>psl) return +1;
   if(lsh<psh && lsl<psl) return -1;
   return 0;
}

//===================================================================//
//                   SCORING DE CONFLUENCE (BTC)                     //
//===================================================================//
int ScoreConfluence(int bias, string &reasons)
{
   int score=0; reasons="";
   double c = iClose(_Symbol, InpTF_Entry, 0);

   //--- 1) Alignement EMA -----------------------------------------
   bool up  =(emaFastE[0]>emaMidE[0] && emaMidE[0]>emaSlowE[0] && c>emaTrendE[0]);
   bool dn  =(emaFastE[0]<emaMidE[0] && emaMidE[0]<emaSlowE[0] && c<emaTrendE[0]);
   if((bias>0&&up)||(bias<0&&dn)){ score++; reasons+="EMA+"; }

   //--- 2) RSI zone + divergence ----------------------------------
   bool rsiOk=(bias>0 && rsiE[0]>InpRsiBullZone)||(bias<0 && rsiE[0]<InpRsiBearZone);
   if(rsiOk){ score++; reasons+="RSI+"; }
   if(InpUseRsiDiv){ int d=RsiDivergence(); if((bias>0&&d>0)||(bias<0&&d<0)){score++;reasons+="DIV+";} }

   //--- 3) Volatilite : ATR sain + squeeze ------------------------
   double atrMed=MedianAtr();
   bool atrHealthy=(atrE[0]>=atrMed*InpAtrMinMult && atrE[0]<=atrMed*InpAtrMaxMult);
   if(atrHealthy){ score++; reasons+="ATR+"; }
   if(IsSqueeze()){ score++; reasons+="SQZ+"; }

   //--- 4) Volume / Order Flow (pondere fort sur BTC) -------------
   if(InpUseVolume)
   {
      if(RelativeVolumeOk()){ score++; reasons+="VOL+"; }
      if(InpUseVWAP){ double v=SessionVWAP(); if(v>0 && ((bias>0&&c>v)||(bias<0&&c<v))){score++;reasons+="VWAP+";} }
      if(InpUseAnchoredVWAP){ double av=WeeklyAnchoredVWAP(); if(av>0 && ((bias>0&&c>av)||(bias<0&&c<av))){score++;reasons+="aVWAP+";} }
      if(InpUseCVD){ int cvd=CvdBias(); if((bias>0&&cvd>0)||(bias<0&&cvd<0)){score++;reasons+="CVD+";} }
   }

   //--- 5) Volume Profile : prix du bon cote du POC ---------------
   if(InpUseVolProfile && vpPOC>0)
   {
      if((bias>0&&c>vpPOC)||(bias<0&&c<vpPOC)){ score++; reasons+="POC+"; }
   }
   return score;
}

//===================================================================//
//                DETECTION DECLENCHEUR (3 modes BTC)                //
//===================================================================//
// 1=pullback VWAP/EMA, 2=breakout+volume, 3=continuation post-squeeze
int DetectEntryTrigger(int bias)
{
   double c0=iClose(_Symbol,InpTF_Entry,0), c1=iClose(_Symbol,InpTF_Entry,1);
   double l0=iLow(_Symbol,InpTF_Entry,0),  h0=iHigh(_Symbol,InpTF_Entry,0);
   double l1=iLow(_Symbol,InpTF_Entry,1),  h1=iHigh(_Symbol,InpTF_Entry,1);

   //--- Pullback ---------------------------------------------------
   if(InpAllowPullback)
   {
      double ref=emaMidE[1];
      double v=(InpUseVWAP?SessionVWAP():0);
      if(bias>0){ bool touch=(l1<=ref)||(v>0&&l1<=v); bool rej=(c0>c1&&c0>emaMidE[0]); if(touch&&rej) return 1; }
      else      { bool touch=(h1>=ref)||(v>0&&h1>=v); bool rej=(c0<c1&&c0<emaMidE[0]); if(touch&&rej) return 1; }
   }

   //--- Breakout confirme par volume ------------------------------
   if(InpAllowBreakout)
   {
      int win=10; double hh=-DBL_MAX,ll=DBL_MAX;
      for(int i=1;i<=win;i++){ hh=MathMax(hh,iHigh(_Symbol,InpTF_Entry,i)); ll=MathMin(ll,iLow(_Symbol,InpTF_Entry,i)); }
      bool volOk = RelativeVolumeOk();  // le breakout DOIT etre porte par du volume
      if(bias>0 && c0>hh && c0>=bbUp[0] && volOk) return 2;
      if(bias<0 && c0<ll && c0<=bbLo[0] && volOk) return 2;
   }

   //--- Continuation apres compression ----------------------------
   if(InpAllowContinuation)
   {
      // squeeze sur la barre precedente qui vient de se relacher dans le sens du biais
      bool wasSqueeze = WasSqueeze(1);
      if(wasSqueeze)
      {
         if(bias>0 && c0>bbMid[0] && c0>c1) return 3;
         if(bias<0 && c0<bbMid[0] && c0<c1) return 3;
      }
   }
   return 0;
}

//--- Anti-FOMO : prix trop loin de l'EMA21 en unites d'ATR ---------
bool IsOverExtended(int bias)
{
   double c=iClose(_Symbol,InpTF_Entry,0);
   double dist=MathAbs(c-emaMidE[0]);
   if(atrE[0]<=0) return false;
   return (dist > atrE[0]*InpFomoMaxAtr);
}

//===================================================================//
//              COUCHES ANALYTIQUES                                  //
//===================================================================//
int RsiDivergence()
{
   int look=30;
   double loP=DBL_MAX,loP2=DBL_MAX; int iLo=-1,iLo2=-1;
   double hiP=-DBL_MAX,hiP2=-DBL_MAX; int iHi=-1,iHi2=-1;
   for(int i=2;i<look;i++)
   {
      double lo=iLow(_Symbol,InpTF_Entry,i), hi=iHigh(_Symbol,InpTF_Entry,i);
      bool sLo=(lo<iLow(_Symbol,InpTF_Entry,i-1)&&lo<iLow(_Symbol,InpTF_Entry,i+1));
      bool sHi=(hi>iHigh(_Symbol,InpTF_Entry,i-1)&&hi>iHigh(_Symbol,InpTF_Entry,i+1));
      if(sLo){ if(iLo<0){loP=lo;iLo=i;} else if(iLo2<0){loP2=lo;iLo2=i;} }
      if(sHi){ if(iHi<0){hiP=hi;iHi=i;} else if(iHi2<0){hiP2=hi;iHi2=i;} }
   }
   if(iLo>=0&&iLo2>=0 && loP<loP2 && rsiE[iLo]>rsiE[iLo2]) return +1;
   if(iHi>=0&&iHi2>=0 && hiP>hiP2 && rsiE[iHi]<rsiE[iHi2]) return -1;
   return 0;
}

bool IsSqueeze()
{
   double kUp=emaKeltE[0]+InpKeltnerMult*atrE[0];
   double kLo=emaKeltE[0]-InpKeltnerMult*atrE[0];
   return (bbUp[0]<kUp && bbLo[0]>kLo);
}
bool WasSqueeze(int shift)
{
   if(shift>=ArraySize(bbUp)||shift>=ArraySize(emaKeltE)||shift>=ArraySize(atrE)) return false;
   double kUp=emaKeltE[shift]+InpKeltnerMult*atrE[shift];
   double kLo=emaKeltE[shift]-InpKeltnerMult*atrE[shift];
   return (bbUp[shift]<kUp && bbLo[shift]>kLo);
}

double MedianAtr()
{
   double tmp[]; ArrayResize(tmp,50);
   for(int i=0;i<50;i++) tmp[i]=atrE[i];
   ArraySort(tmp);
   return tmp[25];
}

bool RelativeVolumeOk()
{
   long vol[]; ArraySetAsSeries(vol,true);
   int n=InpRelVolPeriod+3;
   if(CopyTickVolume(_Symbol,InpTF_Entry,0,n,vol)<n) return false;
   // CORRECTIF : meme defaut que LiquidityRatio -- barre close.
   double sum=0; for(int i=2;i<=InpRelVolPeriod+1;i++) sum+=(double)vol[i];
   double avg=sum/InpRelVolPeriod; if(avg<=0) return false;
   return ((double)vol[1]/avg >= InpRelVolThreshold);
}

// Ratio de liquidite courant (pour filtre liquidite)
double LiquidityRatio()
{
   long vol[]; ArraySetAsSeries(vol,true);
   int n=InpRelVolPeriod+3;
   if(CopyTickVolume(_Symbol,InpTF_Entry,0,n,vol)<n) return 1.0;
   // CORRECTIF : vol[0] est la barre EN FORMATION, de volume nul a
   // l ouverture, donc le ratio valait toujours 0,00. On compare la
   // derniere barre CLOSE a la moyenne des barres closes precedentes.
   double sum=0; for(int i=2;i<=InpRelVolPeriod+1;i++) sum+=(double)vol[i];
   double avg=sum/InpRelVolPeriod; if(avg<=0) return 1.0;
   return (double)vol[1]/avg;
}

double SessionVWAP()
{
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   dt.hour=0; dt.min=0; dt.sec=0;
   datetime start=StructToTime(dt);
   int bars=iBarShift(_Symbol,InpTF_Entry,start,false); if(bars<=0)bars=1; bars=MathMin(bars,400);
   double pv=0,vv=0;
   for(int i=0;i<=bars;i++)
   {
      double h=iHigh(_Symbol,InpTF_Entry,i),l=iLow(_Symbol,InpTF_Entry,i),c=iClose(_Symbol,InpTF_Entry,i);
      double tp=(h+l+c)/3.0; long v=iTickVolume(_Symbol,InpTF_Entry,i);
      pv+=tp*(double)v; vv+=(double)v;
   }
   return (vv>0?pv/vv:0);
}

// Anchored VWAP ancre a l'ouverture de la semaine (lundi 00:00 serveur)
double WeeklyAnchoredVWAP()
{
   datetime now=TimeCurrent();
   MqlDateTime dt; TimeToStruct(now,dt);
   int dow=dt.day_of_week; if(dow==0) dow=7;   // dimanche -> 7
   datetime weekStart = now - ((dow-1)*86400 + dt.hour*3600 + dt.min*60 + dt.sec);
   int bars=iBarShift(_Symbol,InpTF_Entry,weekStart,false); if(bars<=0)bars=1; bars=MathMin(bars,1000);
   double pv=0,vv=0;
   for(int i=0;i<=bars;i++)
   {
      double h=iHigh(_Symbol,InpTF_Entry,i),l=iLow(_Symbol,InpTF_Entry,i),c=iClose(_Symbol,InpTF_Entry,i);
      double tp=(h+l+c)/3.0; long v=iTickVolume(_Symbol,InpTF_Entry,i);
      pv+=tp*(double)v; vv+=(double)v;
   }
   return (vv>0?pv/vv:0);
}

int CvdBias()
{
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   dt.hour=0; dt.min=0; dt.sec=0;
   datetime start=StructToTime(dt);
   int bars=iBarShift(_Symbol,InpTF_Entry,start,false); if(bars<=0)bars=1; bars=MathMin(bars,400);
   double cvd=0;
   for(int i=0;i<=bars;i++)
   {
      double o=iOpen(_Symbol,InpTF_Entry,i),c=iClose(_Symbol,InpTF_Entry,i);
      long v=iTickVolume(_Symbol,InpTF_Entry,i);
      if(c>o) cvd+=(double)v; else if(c<o) cvd-=(double)v;
   }
   if(cvd>0)return +1; if(cvd<0)return -1; return 0;
}

//===================================================================//
//          VOLUME PROFILE (POC / HVN / Value Area approx)           //
//  Histogramme du tick volume par niveau de prix sur InpVP_Lookback |//
//  Approximation (volume par barre reparti sur son range).          //
//===================================================================//
void ComputeVolumeProfile()
{
   int look=InpVP_Lookback, bins=InpVP_Bins;
   if(bins<5) bins=5;
   double hi[],lo[]; long vol[];
   ArraySetAsSeries(hi,true); ArraySetAsSeries(lo,true); ArraySetAsSeries(vol,true);
   if(CopyHigh(_Symbol,InpTF_Entry,0,look,hi)<look) return;
   if(CopyLow (_Symbol,InpTF_Entry,0,look,lo)<look) return;
   if(CopyTickVolume(_Symbol,InpTF_Entry,0,look,vol)<look) return;

   double top=-DBL_MAX, bot=DBL_MAX;
   for(int i=0;i<look;i++){ top=MathMax(top,hi[i]); bot=MathMin(bot,lo[i]); }
   if(top<=bot) return;
   double binSize=(top-bot)/bins;
   if(binSize<=0) return;

   double hist[]; ArrayResize(hist,bins); ArrayInitialize(hist,0.0);

   // repartir le volume de chaque barre sur les bins couverts par son range
   for(int i=0;i<look;i++)
   {
      int b1=(int)MathFloor((lo[i]-bot)/binSize);
      int b2=(int)MathFloor((hi[i]-bot)/binSize);
      b1=MathMax(0,MathMin(bins-1,b1));
      b2=MathMax(0,MathMin(bins-1,b2));
      int span=b2-b1+1; if(span<1) span=1;
      double share=(double)vol[i]/span;
      for(int b=b1;b<=b2;b++) hist[b]+=share;
   }

   // POC = bin de volume max
   int pocIdx=0; double pocVol=-1; double total=0;
   for(int b=0;b<bins;b++){ total+=hist[b]; if(hist[b]>pocVol){pocVol=hist[b];pocIdx=b;} }
   vpPOC = bot + (pocIdx+0.5)*binSize;

   // borne du HVN principal (bins contigus > 70% du POC autour du POC)
   int hiB=pocIdx, loB=pocIdx;
   double thr=pocVol*0.7;
   while(hiB<bins-1 && hist[hiB+1]>=thr) hiB++;
   while(loB>0      && hist[loB-1]>=thr) loB--;
   vpHVN_hi = bot+(hiB+1)*binSize;
   vpHVN_lo = bot+ loB*binSize;

   // Value Area ~70% du volume total, expansion autour du POC
   double acc=pocVol; int va_hi=pocIdx, va_lo=pocIdx;
   while(acc < total*0.7 && (va_hi<bins-1 || va_lo>0))
   {
      double upV=(va_hi<bins-1?hist[va_hi+1]:-1);
      double dnV=(va_lo>0    ?hist[va_lo-1]:-1);
      if(upV>=dnV && va_hi<bins-1){ va_hi++; acc+=upV; }
      else if(va_lo>0){ va_lo--; acc+=dnV; }
      else break;
   }
   vpVA_hi = bot+(va_hi+1)*binSize;
   vpVA_lo = bot+ va_lo*binSize;

   if(InpDrawObjects) DrawPOC();
}

//===================================================================//
//                FILTRES DE ROBUSTESSE (crypto 24/24)               //
//===================================================================//
bool PassHardFilters(string &why)
{
   if(circuitBreakerDay) { why="circuit breaker JOUR"; return false; }
   if(circuitBreakerWeek){ why="circuit breaker SEMAINE"; return false; }
   if(InpRiskOff)        { why="mode RISK-OFF"; return false; }

   //--- Spread -----------------------------------------------------
   double spread=(double)SymbolInfoInteger(_Symbol,SYMBOL_SPREAD);
   if(spread>InpMaxSpreadPts){ why=StringFormat("spread %.0f>max",spread); return false; }

   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);

   //--- Week-end : desactivation ou signalisation taille reduite ---
   bool isWeekend=(dt.day_of_week==0 || dt.day_of_week==6);
   if(isWeekend && InpAvoidWeekend && InpWeekendDisable){ why="week-end (desactive)"; return false; }

   //--- Plage morte (nuit asiatique profonde) ----------------------
   if(InpAvoidDeadHours)
   {
      int h=dt.hour; bool dead;
      if(InpDeadStartHour<=InpDeadEndHour) dead=(h>=InpDeadStartHour && h<InpDeadEndHour);
      else dead=(h>=InpDeadStartHour || h<InpDeadEndHour);
      if(dead){ why="plage morte (faible liquidite)"; return false; }
   }

   //--- Filtre de liquidite (volume trop bas) ----------------------
   if(InpUseLiquidityFilt)
   {
      double lr=LiquidityRatio();
      if(lr < InpMinLiqRatio){ why=StringFormat("liquidite faible (%.2f<%.2f)",lr,InpMinLiqRatio); return false; }
   }

   //--- Volatilite extreme => pause --------------------------------
   if(InpUseVolExtremeFilt)
   {
      double med=MedianAtr();
      if(med>0 && atrE[0] > med*InpVolExtremeMult){ why=StringFormat("volatilite extreme (ATR %.1fx median)",atrE[0]/med); return false; }
   }

   //--- Funding rate (manuel ou API externe) -----------------------
   if(InpUseFunding)
   {
      double fr=GetFundingRate();
      // funding tres positif = longs paient (evite d'ouvrir long couteux), et inverse
      if(MathAbs(fr) > InpFundingMax)
         LogVerbose(StringFormat("Funding eleve %.4f%% : prudence sur le sens couteux.",fr));
   }

   //--- Pause evenement majeur (calendrier manuel) -----------------
   if(InpUseEventPause && StringLen(InpEventTimes)>0 && InEventBlackout())
   { why="pause evenement majeur"; return false; }

   return true;
}

// Funding rate : stub. Retourne la valeur manuelle si pas d'API.
// (Le vrai funding vit hors MT5 : a alimenter via pont/API exchange.)
double GetFundingRate(){ return InpFundingManual; }

bool InEventBlackout()
{
   string parts[];
   int n=StringSplit(InpEventTimes,';',parts);
   if(n<=0) return false;
   datetime now=TimeCurrent();
   for(int i=0;i<n;i++)
   {
      string p=parts[i]; StringTrimLeft(p); StringTrimRight(p);
      if(StringLen(p)<10) continue;
      datetime ev=StringToTime(p);
      if(ev<=0) continue;
      if(MathAbs((long)(now-ev)) <= (long)InpEventBufferMin*60) return true;
   }
   return false;
}

//===================================================================//
//                   COMPTEURS EQUITY / CIRCUIT BREAKER              //
//===================================================================//
void HandleEquityCounters()
{
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(dt.day!=curDay){ curDay=dt.day; dayStartEquity=eq; circuitBreakerDay=false; LogInfo("Nouveau jour: reset CB journalier."); }
   int wk=ISOWeek(TimeCurrent());
   if(wk!=curWeek){ curWeek=wk; weekStartEquity=eq; circuitBreakerWeek=false; lossStreak=0; LogInfo("Nouvelle semaine: reset CB hebdo + streak."); }

   double ddDay=(dayStartEquity-eq)/dayStartEquity*100.0;
   double ddWeek=(weekStartEquity-eq)/weekStartEquity*100.0;
   if(ddDay>=InpMaxDailyLossPct && !circuitBreakerDay)
   { circuitBreakerDay=true; LogInfo(StringFormat("!!! CB JOUR : DD %.2f%%.",ddDay)); SendAlert(StringFormat("%s CB JOUR %.2f%%",_Symbol,ddDay)); }
   if(ddWeek>=InpMaxWeeklyLossPct && !circuitBreakerWeek)
   { circuitBreakerWeek=true; LogInfo(StringFormat("!!! CB SEMAINE : DD %.2f%%.",ddWeek)); SendAlert(StringFormat("%s CB SEMAINE %.2f%%",_Symbol,ddWeek)); }
}

//===================================================================//
//                  EXECUTION / OUVERTURE DE TRADE                   //
//===================================================================//
void OpenTrade(int bias, string reason)
{
   double atr=atrE[0];
   if(atr<=0){ LogInfo("ATR nul, annule."); return; }

   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   double entry=(bias>0?ask:bid);

   double slDist=atr*InpSL_ATR;
   double sl;
   if(bias>0){
      sl=entry-slDist;
      if(InpSL_UseStructure){ double sw=RecentSwingLow(InpTF_Entry,15); if(sw>0&&sw<sl) sl=sw-atr*0.15; }
   } else {
      sl=entry+slDist;
      if(InpSL_UseStructure){ double sw=RecentSwingHigh(InpTF_Entry,15); if(sw>0&&sw>sl) sl=sw+atr*0.15; }
   }
   double realSl=MathAbs(entry-sl);
   if(realSl<=0){ LogInfo("SL nul, annule."); return; }

   double tp=(bias>0?entry+atr*InpTP_ATR:entry-atr*InpTP_ATR);

   double lots=CalcLotSize(realSl);
   if(lots<=0){ LogInfo("Lot<=0, annule."); return; }

   sl=NormalizeDouble(sl,_Digits); tp=NormalizeDouble(tp,_Digits);
   bool ok=(bias>0?trade.Buy(lots,_Symbol,ask,sl,tp,BuildComment(reason))
                  :trade.Sell(lots,_Symbol,bid,sl,tp,BuildComment(reason)));
   if(ok){
      LogInfo(StringFormat("TRADE %s | lots=%.4f entry=%.2f SL=%.2f TP=%.2f",(bias>0?"BUY":"SELL"),lots,entry,sl,tp));
      SendAlert(StringFormat("%s %s @ %.2f | SL %.2f TP %.2f",_Symbol,(bias>0?"BUY":"SELL"),entry,sl,tp));
      if(InpDrawObjects) DrawEntryMarker(bias,entry);
   } else LogInfo(StringFormat("ECHEC: %d - %s",trade.ResultRetcode(),trade.ResultRetcodeDescription()));
}

double CalcLotSize(double slDistPrice)
{
   double equity=AccountInfoDouble(ACCOUNT_EQUITY);
   double riskPct=InpRiskPct;

   if(InpReduceAfterLoss && lossStreak>=InpLossStreakTrig){ riskPct*=InpRiskReduceFactor; LogVerbose(StringFormat("Risque reduit %.2f%% (streak %d).",riskPct,lossStreak)); }

   //--- Reduction week-end -----------------------------------------
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   bool isWeekend=(dt.day_of_week==0||dt.day_of_week==6);
   if(isWeekend && InpAvoidWeekend && !InpWeekendDisable){ riskPct*=InpWeekendRiskMult; LogVerbose("Risque reduit (week-end)."); }

   double riskMoney=equity*riskPct/100.0;
   double tickVal=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE);
   double tickSize=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tickSize<=0||tickVal<=0) return 0;
   double lossPerLot=(slDistPrice/tickSize)*tickVal;
   if(lossPerLot<=0) return 0;
   double lots=riskMoney/lossPerLot;

   double minLot=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double maxLot=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   if(step>0) lots=MathFloor(lots/step)*step;
   lots=MathMax(minLot,MathMin(maxLot,lots));

   int volDigits=2; if(step>0){ volDigits=(int)MathMax(0,-MathLog10(step)); }
   return NormalizeDouble(lots,volDigits);
}

//===================================================================//
//                 GESTION DES POSITIONS OUVERTES                    //
//===================================================================//
void ManageOpenPositions()
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket=PositionGetTicket(i);
      if(!posinfo.SelectByTicket(ticket)) continue;
      if(posinfo.Magic()!=InpMagic||posinfo.Symbol()!=_Symbol) continue;

      long type=posinfo.PositionType();
      double open=posinfo.PriceOpen(), sl=posinfo.StopLoss(), tp=posinfo.TakeProfit(), vol=posinfo.Volume();
      double price=(type==POSITION_TYPE_BUY?SymbolInfoDouble(_Symbol,SYMBOL_BID):SymbolInfoDouble(_Symbol,SYMBOL_ASK));
      double atr=(ArraySize(atrE)>0?atrE[0]:open*0.001); if(atr<=0) atr=open*0.001;
      double initRisk=MathAbs(open-sl); if(initRisk<=0) initRisk=atr*InpSL_ATR;
      double rMult=(type==POSITION_TYPE_BUY?(price-open):(open-price))/initRisk;

      //--- PROTECTION CASCADE : spike de volatilite => sortie -------
      if(InpUseCascadeProt)
      {
         double med=MedianAtr();
         if(med>0 && atr > med*InpCascadeSpike && rMult<0.5)
         {
            if(trade.PositionClose(ticket)){ LogInfo(StringFormat("SORTIE CASCADE (ATR %.1fx median) ticket %I64u",atr/med,ticket)); SendAlert(StringFormat("%s sortie cascade volatilite",_Symbol)); continue; }
         }
      }

      //--- Sortie partielle ---------------------------------------
      if(InpUsePartial && rMult>=InpPartialAtR && !PartialDone(ticket))
      {
         double cv=NormalizeDouble(vol*InpPartialPct/100.0,2);
         double minLot=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
         if(cv>=minLot && (vol-cv)>=minLot && trade.PositionClosePartial(ticket,cv)){ LogInfo(StringFormat("Partiel %.0f%% @ %.1fR",InpPartialPct,rMult)); MarkPartial(ticket); }
      }

      //--- Break-even ---------------------------------------------
      if(InpUseBreakEven && rMult>=InpBE_AtR)
      {
         double be=(type==POSITION_TYPE_BUY?open+initRisk*InpBE_LockAtR:open-initRisk*InpBE_LockAtR);
         be=NormalizeDouble(be,_Digits);
         bool imp=(type==POSITION_TYPE_BUY?(sl<be):(sl>be||sl==0));
         if(imp) trade.PositionModify(ticket,be,tp);
      }

      //--- Trailing Chandelier ------------------------------------
      if(InpUseTrailing && rMult>=InpBE_AtR)
      {
         if(type==POSITION_TYPE_BUY){ double ns=price-atr*InpTrailAtrMult; if(ns>sl) trade.PositionModify(ticket,NormalizeDouble(ns,_Digits),tp); }
         else { double ns=price+atr*InpTrailAtrMult; if(ns<sl||sl==0) trade.PositionModify(ticket,NormalizeDouble(ns,_Digits),tp); }
      }

      //--- Time exit / stagnation ---------------------------------
      if(InpUseTimeExit)
      {
         datetime ot=(datetime)posinfo.Time();
         int bars=iBarShift(_Symbol,InpTF_Entry,ot,false);
         int maxBars=InpMaxBarsInTrade;
         // stagnation renforcee si faible liquidite
         if(InpStagnLowLiq && LiquidityRatio()<InpMinLiqRatio) maxBars=(int)(maxBars*0.5);
         if(bars>=maxBars && rMult<0.5)
         { if(trade.PositionClose(ticket)) LogInfo(StringFormat("Time-exit stagnation (%d barres) ticket %I64u",bars,ticket)); }
      }
   }
}

double RecentSwingLow(ENUM_TIMEFRAMES tf,int look){ double ll=DBL_MAX; for(int i=1;i<=look;i++) ll=MathMin(ll,iLow(_Symbol,tf,i)); return (ll==DBL_MAX?0:ll); }
double RecentSwingHigh(ENUM_TIMEFRAMES tf,int look){ double hh=-DBL_MAX; for(int i=1;i<=look;i++) hh=MathMax(hh,iHigh(_Symbol,tf,i)); return (hh==-DBL_MAX?0:hh); }
bool PartialDone(ulong t){ return GlobalVariableCheck(PartialKey(t)); }
void MarkPartial(ulong t){ GlobalVariableSet(PartialKey(t),1.0); }
string PartialKey(ulong t){ return StringFormat("%sP_%I64u",gPrefix,t); }

//===================================================================//
//                 SUIVI DES DEALS FERMES (streak)                   //
//===================================================================//
void OnTradeTransaction(const MqlTradeTransaction &trans,const MqlTradeRequest &request,const MqlTradeResult &result)
{
   if(trans.type!=TRADE_TRANSACTION_DEAL_ADD) return;
   ulong d=trans.deal; if(d==0) return;
   if(!HistoryDealSelect(d)) return;
   if(HistoryDealGetInteger(d,DEAL_MAGIC)!=InpMagic) return;
   if(HistoryDealGetString(d,DEAL_SYMBOL)!=_Symbol) return;
   long entry=HistoryDealGetInteger(d,DEAL_ENTRY);
   if(entry!=DEAL_ENTRY_OUT && entry!=DEAL_ENTRY_OUT_BY) return;
   double pnl=HistoryDealGetDouble(d,DEAL_PROFIT)+HistoryDealGetDouble(d,DEAL_SWAP)+HistoryDealGetDouble(d,DEAL_COMMISSION);
   if(pnl<0) lossStreak++; else if(pnl>0) lossStreak=0;
   ulong posId=HistoryDealGetInteger(d,DEAL_POSITION_ID);
   string key=PartialKey(posId); if(GlobalVariableCheck(key)) GlobalVariableDel(key);
   LogVerbose(StringFormat("Deal ferme PnL=%.2f | streak=%d",pnl,lossStreak));
}

//===================================================================//
//                          DASHBOARD                                //
//===================================================================//
void UpdateDashboard(int bias,int score,string state)
{
   if(!InpShowDashboard) return;
   double eq=AccountInfoDouble(ACCOUNT_EQUITY), bal=AccountInfoDouble(ACCOUNT_BALANCE);
   double ddDay=(dayStartEquity>0?(dayStartEquity-eq)/dayStartEquity*100.0:0);
   double ddWk=(weekStartEquity>0?(weekStartEquity-eq)/weekStartEquity*100.0:0);
   double liq=LiquidityRatio();
   string biasTxt=(bias>0?"HAUSSIER":(bias<0?"BAISSIER":"neutre"));
   string cb=(circuitBreakerDay||circuitBreakerWeek?"  [CIRCUIT BREAKER]":"");
   string liqTxt=(liq>=1.0?"forte":(liq>=InpMinLiqRatio?"normale":"FAIBLE"));

   string s="\n";
   s+="======== ConfluenceEA BTC ("+_Symbol+") ========\n";
   s+=StringFormat(" Etat       : %s%s\n",state,cb);
   s+=StringFormat(" Biais MTF  : %s\n",biasTxt);
   s+=StringFormat(" Confluence : %d / %d\n",score,InpMinConfluence);
   s+=StringFormat(" Liquidite  : %s (%.2fx)\n",liqTxt,liq);
   s+=StringFormat(" Positions  : %d / %d   streak: %d\n",CountMyPositions(),InpMaxPositions,lossStreak);
   s+="---------------------------------------------\n";
   if(InpUseVolProfile && vpPOC>0)
      s+=StringFormat(" POC        : %.2f  (VA %.0f-%.0f)\n",vpPOC,vpVA_lo,vpVA_hi);
   s+=StringFormat(" Balance    : %.2f\n",bal);
   s+=StringFormat(" Equity     : %.2f  (flot %.2f)\n",eq,eq-bal);
   s+=StringFormat(" DD jour    : %.2f%% / %.2f%%\n",ddDay,InpMaxDailyLossPct);
   s+=StringFormat(" DD semaine : %.2f%% / %.2f%%\n",ddWk,InpMaxWeeklyLossPct);
   s+=StringFormat(" Risque     : %.2f%%%s\n",InpRiskPct,(InpSemiAuto?"  [SEMI-AUTO]":""));
   s+="=============================================";
   Comment(s);
}

//===================================================================//
//                     OBJETS GRAPHIQUES                             //
//===================================================================//
void DrawEntryMarker(int bias,double price)
{
   string name=StringFormat("%sArr_%d",gPrefix,(int)TimeCurrent());
   ObjectCreate(0,name,OBJ_ARROW,0,TimeCurrent(),price);
   ObjectSetInteger(0,name,OBJPROP_ARROWCODE,(bias>0?233:234));
   ObjectSetInteger(0,name,OBJPROP_COLOR,(bias>0?clrLime:clrRed));
   ObjectSetInteger(0,name,OBJPROP_WIDTH,2);
   if(InpUseVWAP){ double v=SessionVWAP(); if(v>0) DrawHLine(gPrefix+"VWAP",v,clrGold,STYLE_DOT); }
   if(InpUseAnchoredVWAP){ double av=WeeklyAnchoredVWAP(); if(av>0) DrawHLine(gPrefix+"aVWAP",av,clrOrange,STYLE_DASHDOT); }
}
void DrawPOC()
{
   if(vpPOC>0)   DrawHLine(gPrefix+"POC",vpPOC,clrDodgerBlue,STYLE_SOLID);
   if(vpVA_hi>0) DrawHLine(gPrefix+"VAH",vpVA_hi,clrSteelBlue,STYLE_DOT);
   if(vpVA_lo>0) DrawHLine(gPrefix+"VAL",vpVA_lo,clrSteelBlue,STYLE_DOT);
}
void DrawHLine(string name,double price,color col,int style)
{
   if(ObjectFind(0,name)<0) ObjectCreate(0,name,OBJ_HLINE,0,0,price);
   ObjectSetDouble(0,name,OBJPROP_PRICE,price);
   ObjectSetInteger(0,name,OBJPROP_COLOR,col);
   ObjectSetInteger(0,name,OBJPROP_STYLE,style);
}

//===================================================================//
//                    ALERTES & LOGS                                 //
//===================================================================//
void SendAlert(string msg)
{
   if(InpAlertPush)  SendNotification(msg);
   if(InpAlertEmail) SendMail("ConfluenceEA BTC - "+_Symbol,msg);
   if(InpAlertTelegram && StringLen(InpTgToken)>0 && StringLen(InpTgChatId)>0) SendTelegram(msg);
}
void SendTelegram(string text)
{
   string url="https://api.telegram.org/bot"+InpTgToken+"/sendMessage";
   string headers="Content-Type: application/x-www-form-urlencoded\r\n";
   string post="chat_id="+InpTgChatId+"&text="+UrlEncode(text);
   char data[],result[]; string rh;
   StringToCharArray(post,data,0,StringLen(post),CP_UTF8);
   ArrayResize(data,ArraySize(data)-1);
   int res=WebRequest("POST",url,headers,5000,data,result,rh);
   if(res==-1) LogVerbose("Telegram WebRequest echoue (autoriser l'URL). Err "+(string)GetLastError());
}
string UrlEncode(string s)
{
   string o="";
   for(int i=0;i<StringLen(s);i++)
   {
      ushort c=StringGetCharacter(s,i);
      if((c>='0'&&c<='9')||(c>='A'&&c<='Z')||(c>='a'&&c<='z')) o+=ShortToString(c);
      else if(c==' ') o+="%20"; else o+=StringFormat("%%%02X",c);
   }
   return o;
}
void LogInfo(string m){ Print("[ConfBTC] ",m); }
void LogVerbose(string m){ if(InpVerboseLog) Print("[ConfBTC][v] ",m); }

//===================================================================//
//                          HELPERS                                  //
//===================================================================//
int CountMyPositions()
{
   int c=0;
   for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(posinfo.SelectByTicket(tk)&&posinfo.Magic()==InpMagic&&posinfo.Symbol()==_Symbol) c++; }
   return c;
}
bool HasPositionSameDirection(int bias)
{
   for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(posinfo.SelectByTicket(tk)&&posinfo.Magic()==InpMagic&&posinfo.Symbol()==_Symbol){ long tp=posinfo.PositionType(); if(bias>0&&tp==POSITION_TYPE_BUY) return true; if(bias<0&&tp==POSITION_TYPE_SELL) return true; } }
   return false;
}
string BuildComment(string e){ return InpTradeComment+"|"+e; }
int ISOWeek(datetime t){ MqlDateTime dt; TimeToStruct(t,dt); return dt.year*100+(dt.day_of_year/7); }
//+------------------------------------------------------------------+
