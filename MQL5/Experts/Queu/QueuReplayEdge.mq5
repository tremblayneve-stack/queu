//+------------------------------------------------------------------+
//| QueuReplayEdge.mq5                                               |
//| Regles figees des familles mesurees le 30 decembre 2026.         |
//| InpTradeEnabled=false par defaut. Arret si equite <= InpEquityStopUSD. |
//| Aucune performance n'est garantie. Demo d'abord.                 |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#property strict

#include <Trade/Trade.mqh>

enum ENUM_QRE_MODE
  {
   QRE_LONDON   = 0,  // Range asiatique 00:00-07:00, cassure apres 08:00
   QRE_DAILY    = 1,  // Donchian quotidien, detention d'une seance
   QRE_SQUEEZE  = 2,  // Bollinger dans Keltner, detention d'une barre
   QRE_OPENBRK  = 3,  // Cassure de la bougie d'ouverture, reintegration
   QRE_OPENCOL  = 4   // Couleur de la premiere bougie de seance
  };

input group "=== General ==="
input bool         InpTradeEnabled   = false;     // Trading reel (false = signaux seulement)
input ulong        InpMagic          = 20261301;  // Magic unique
input double       InpLots           = 0.01;      // Lot fixe
input double       InpEquityStopUSD  = 400.0;     // Ferme et arrete si equite <= ce seuil (0 = off)
input ENUM_QRE_MODE InpMode          = QRE_LONDON; // Famille
input int          InpSlippagePoints = 30;        // Deviation

input group "=== Horloge serveur ==="
input int          InpRangeStartHour = 2;         // Debut du range, heure serveur
input int          InpRangeEndHour   = 9;         // Fin du range, heure serveur
input int          InpTradeStartHour = 10;        // Debut des cassures, heure serveur
input int          InpFlatHour       = 18;        // Sortie, heure serveur
input int          InpOpenHour       = 16;        // Ouverture de seance, heure serveur
input int          InpOpenMinute     = 30;        // Ouverture de seance, minute
input int          InpOpenTfMin      = 1;         // Duree de la bougie d'ouverture, minutes
input bool         InpUseWicks       = false;     // true = meches, false = corps seulement

input group "=== Sortie ==="
input int          InpExitMode       = 2;         // London: 0 oppose/temps, 1 = 1R, 2 = 2R, 3 = 16:00 NY approx
input int          InpDonchian       = 20;        // Periode Donchian quotidienne
input int          InpSqueezeTfMin   = 240;       // TF squeeze en minutes
input double       InpTargetR        = 1.0;       // Cible en R pour open breakout (0 = sortie a InpFlatHour)
input int          InpStopMode       = 0;         // 0 oppose, 1 milieu, 2 une largeur

CTrade trade;
bool   g_stopped = false;
datetime g_dayDone = 0;
datetime g_entryBar = 0;
int    g_side = 0;

double LotsNorm(double lots)
  {
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0.0) step = 0.01;
   lots = MathFloor(lots / step + 1e-8) * step;
   if(lots < vmin) lots = vmin;
   if(lots > vmax) lots = vmax;
   return lots;
  }

bool Ours()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic)
         return true;
     }
   return false;
  }

void CloseOurs()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic)
         trade.PositionClose(ticket);
     }
  }

bool EquityStop()
  {
   if(InpEquityStopUSD <= 0.0) return false;
   if(AccountInfoDouble(ACCOUNT_EQUITY) > InpEquityStopUSD) return false;
   if(InpTradeEnabled) CloseOurs();
   if(!g_stopped)
      PrintFormat("QueuReplayEdge : arret equite %.2f <= %.2f", AccountInfoDouble(ACCOUNT_EQUITY), InpEquityStopUSD);
   g_stopped = true;
   return true;
  }

int ServerHour()
  {
   MqlDateTime st;
   TimeToStruct(TimeCurrent(), st);
   return st.hour;
  }

datetime SundayOnOrAfter(int year, int month, int day)
  {
   MqlDateTime st;
   st.year = year; st.mon = month; st.day = day; st.hour = 0; st.min = 0; st.sec = 0;
   datetime t = StructToTime(st);
   MqlDateTime u;
   TimeToStruct(t, u);
   while(u.day_of_week != 0)
     {
      t += 86400;
      TimeToStruct(t, u);
     }
   return t;
  }

datetime LastSunday(int year, int month)
  {
   int last = 31;
   if(month == 4 || month == 6 || month == 9 || month == 11) last = 30;
   datetime t = SundayOnOrAfter(year, month, last - 6);
   MqlDateTime u;
   TimeToStruct(t, u);
   if(u.mon != month) t -= 7 * 86400;
   return t;
  }

bool UkDst(datetime gmt)
  {
   MqlDateTime st; TimeToStruct(gmt, st);
   datetime start = LastSunday(st.year, 3) + 3600;
   datetime end = LastSunday(st.year, 10) + 3600;
   return gmt >= start && gmt < end;
  }

bool UsDst(datetime gmt)
  {
   MqlDateTime st; TimeToStruct(gmt, st);
   // 2e dimanche de mars 07:00 UTC, 1er dimanche de novembre 06:00 UTC
   datetime mar = LastSunday(st.year, 3);
   // LastSunday donne le dernier ; reculer de 7 jours donne l'avant-dernier si le dernier n'est pas le seul
   MqlDateTime u; TimeToStruct(mar, u);
   datetime second = mar;
   // trouver le 2e dimanche : partir du 8 mars
   MqlDateTime a; a.year = st.year; a.mon = 3; a.day = 8; a.hour = 0; a.min = 0; a.sec = 0;
   datetime t = StructToTime(a);
   TimeToStruct(t, u);
   while(u.day_of_week != 0) { t += 86400; TimeToStruct(t, u); }
   second = t;
   MqlDateTime b; b.year = st.year; b.mon = 11; b.day = 1; b.hour = 0; b.min = 0; b.sec = 0;
   datetime n = StructToTime(b);
   TimeToStruct(n, u);
   while(u.day_of_week != 0) { n += 86400; TimeToStruct(n, u); }
   return gmt >= second + 7 * 3600 && gmt < n + 6 * 3600;
  }

int LondonHour()
  {
   datetime gmt = TimeGMT();
   datetime loc = gmt + (UkDst(gmt) ? 3600 : 0);
   MqlDateTime st; TimeToStruct(loc, st);
   return st.hour;
  }

int NyHour()
  {
   datetime gmt = TimeGMT();
   datetime loc = gmt - (UsDst(gmt) ? 4 : 5) * 3600;
   MqlDateTime st; TimeToStruct(loc, st);
   return st.hour;
  }

int NyMinute()
  {
   datetime gmt = TimeGMT();
   datetime loc = gmt - (UsDst(gmt) ? 4 : 5) * 3600;
   MqlDateTime st; TimeToStruct(loc, st);
   return st.min;
  }

datetime DayStamp()
  {
   MqlDateTime st;
   TimeToStruct(TimeCurrent(), st);
   st.hour = 0; st.min = 0; st.sec = 0;
   return StructToTime(st);
  }

bool SendSide(int side, double sl, double tp)
  {
   if(!InpTradeEnabled || g_stopped || Ours()) return false;
   double lots = LotsNorm(InpLots);
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePoints);
   bool ok = false;
   if(side > 0) ok = trade.Buy(lots, _Symbol, 0.0, sl, tp, "QRE");
   else ok = trade.Sell(lots, _Symbol, 0.0, sl, tp, "QRE");
   if(!ok) Print("QueuReplayEdge ordre refuse ", trade.ResultRetcode(), " ", trade.ResultComment());
   return ok;
  }

void ManageFlatHour()
  {
   if(!Ours()) return;
   bool flat = false;
   if(InpMode == QRE_LONDON && InpExitMode == 3) flat = NyHour() >= 16;
   else if(InpMode == QRE_LONDON) flat = LondonHour() >= 16;
   else flat = NyHour() >= 16;
   if(flat && InpTradeEnabled) CloseOurs();
  }

// Range asiatique puis premiere cassure.
void RunLondon()
  {
   ManageFlatHour();
   if(g_dayDone == DayStamp() || Ours() || g_stopped) return;
   int h = LondonHour();
   if(h < 8 || h >= 16) return;

   datetime gmt = TimeGMT();
   int shift = UkDst(gmt) ? 3600 : 0;
   datetime londonNow = gmt + shift;
   MqlDateTime ld; TimeToStruct(londonNow, ld);
   ld.hour = 0; ld.min = 0; ld.sec = 0;
   datetime londonMidnightGmt = StructToTime(ld) - shift;
   datetime t0 = londonMidnightGmt;            // 00:00 Londres, en GMT
   datetime t1 = londonMidnightGmt + 7 * 3600; // 07:00 Londres
   // iBarShift attend l'heure serveur
   int serverOff = (int)(TimeCurrent() - TimeGMT());
   t0 += serverOff;
   t1 += serverOff;
   int i0 = iBarShift(_Symbol, PERIOD_M1, t0, false);
   int i1 = iBarShift(_Symbol, PERIOD_M1, t1, false);
   if(i0 < 0 || i1 < 0 || i0 <= i1) return;
   double hi = -1.0e100, lo = 1.0e100;
   for(int i = i1 + 1; i <= i0; i++)
     {
      hi = MathMax(hi, iHigh(_Symbol, PERIOD_M1, i));
      lo = MathMin(lo, iLow(_Symbol, PERIOD_M1, i));
     }
   if(hi <= lo) return;
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   int side = 0;
   if(ask > hi) side = 1;
   else if(bid < lo) side = -1;
   if(side == 0) return;

   double entry = (side > 0) ? ask : bid;
   double sl = (side > 0) ? lo : hi;
   double risk = MathAbs(entry - sl);
   double tp = 0.0;
   if(InpExitMode == 1) tp = entry + side * risk;
   if(InpExitMode == 2) tp = entry + side * 2.0 * risk;
   if(SendSide(side, sl, tp)) g_dayDone = day;
   else if(!InpTradeEnabled) g_dayDone = day;
  }

void RunDaily()
  {
   if(g_stopped) return;
   datetime bar = iTime(_Symbol, PERIOD_D1, 0);
   if(bar == 0 || bar == g_entryBar) return;
   // nouvelle journee : fermer la detention de la veille, puis lire la cloture d'hier
   if(Ours() && InpTradeEnabled) CloseOurs();
   g_entryBar = bar;
   double c = iClose(_Symbol, PERIOD_D1, 1);
   double hh = -1.0e100, ll = 1.0e100;
   for(int i = 2; i <= InpDonchian + 1; i++)
     {
      hh = MathMax(hh, iHigh(_Symbol, PERIOD_D1, i));
      ll = MathMin(ll, iLow(_Symbol, PERIOD_D1, i));
     }
   int side = 0;
   if(c > hh) side = 1;
   else if(c < ll) side = -1;
   if(side == 0) return;
   SendSide(side, 0.0, 0.0);
  }

ENUM_TIMEFRAMES TfFromMin(int m)
  {
   if(m == 60) return PERIOD_H1;
   if(m == 240) return PERIOD_H4;
   if(m == 15) return PERIOD_M15;
   if(m == 30) return PERIOD_M30;
   if(m == 5) return PERIOD_M5;
   return PERIOD_H4;
  }

void RunSqueeze()
  {
   if(g_stopped) return;
   ENUM_TIMEFRAMES tf = TfFromMin(InpSqueezeTfMin);
   datetime bar = iTime(_Symbol, tf, 0);
   if(bar == 0 || bar == g_entryBar) return;
   if(Ours() && InpTradeEnabled) CloseOurs();
   g_entryBar = bar;
   int n = 20;
   double sum = 0.0, sum2 = 0.0, atr = 0.0;
   for(int i = 2; i <= n + 1; i++)
     {
      double c = iClose(_Symbol, tf, i);
      sum += c; sum2 += c * c;
      atr += iHigh(_Symbol, tf, i) - iLow(_Symbol, tf, i);
     }
   double mid = sum / n;
   double var = sum2 / n - mid * mid;
   double sd = (var > 0.0) ? MathSqrt(var) : 0.0;
   atr /= n;
   if(sd <= 0.0 || atr <= 0.0) return;
   if(!(2.0 * sd < 1.5 * atr)) return;
   double c1 = iClose(_Symbol, tf, 1);
   int side = 0;
   if(c1 > mid + 2.0 * sd) side = 1;
   else if(c1 < mid - 2.0 * sd) side = -1;
   if(side == 0) return;
   SendSide(side, 0.0, 0.0);
  }

bool OpeningRange(double &hi, double &lo, double &op, double &cl, datetime &tEnd)
  {
   datetime gmt = TimeGMT();
   int nyOff = UsDst(gmt) ? 4 : 5;
   datetime nyNow = gmt - nyOff * 3600;
   MqlDateTime nd; TimeToStruct(nyNow, nd);
   nd.hour = 9; nd.min = 30; nd.sec = 0;
   datetime t0gmt = StructToTime(nd) + nyOff * 3600;
   int serverOff = (int)(TimeCurrent() - TimeGMT());
   datetime t0 = t0gmt + serverOff;
   tEnd = t0 + InpOpenTfMin * 60;
   if(TimeCurrent() < tEnd) return false;
   int first = iBarShift(_Symbol, PERIOD_M1, t0, false);
   int last = iBarShift(_Symbol, PERIOD_M1, tEnd - 60, false);
   if(first < 0 || last < 0 || first < last) return false;
   hi = -1.0e100; lo = 1.0e100;
   op = iOpen(_Symbol, PERIOD_M1, first);
   cl = iClose(_Symbol, PERIOD_M1, last);
   for(int i = last; i <= first; i++)
     {
      hi = MathMax(hi, iHigh(_Symbol, PERIOD_M1, i));
      lo = MathMin(lo, iLow(_Symbol, PERIOD_M1, i));
     }
   if(!InpUseWicks)
     {
      hi = MathMax(op, cl);
      lo = MathMin(op, cl);
     }
   return hi > lo;
  }

void StopsFromRange(int side, double hi, double lo, double entry, double &sl, double &tp)
  {
   double width = hi - lo;
   if(InpStopMode == 1) sl = 0.5 * (hi + lo);
   else if(InpStopMode == 2) sl = entry - side * width;
   else sl = (side > 0) ? lo : hi;
   tp = 0.0;
   if(InpTargetR > 0.0) tp = entry + side * InpTargetR * MathAbs(entry - sl);
  }

void RunOpenBreak()
  {
   ManageFlatHour();
   if(g_dayDone == DayStamp() || Ours() || g_stopped) return;
   double hi, lo, op, cl;
   datetime tEnd;
   if(!OpeningRange(hi, lo, op, cl, tEnd)) return;
   if(NyHour() > 16 || (NyHour() == 16 && NyMinute() >= 0)) return;

   // etat du jour reconstruit sur M1 depuis la fin de la bougie d'ouverture
   int broke = 0;
   bool reint = false;
   int first = iBarShift(_Symbol, PERIOD_M1, tEnd, false);
   if(first < 1) return;
   for(int i = first; i >= 1; i--)
     {
      double h = iHigh(_Symbol, PERIOD_M1, i);
      double l = iLow(_Symbol, PERIOD_M1, i);
      double c = iClose(_Symbol, PERIOD_M1, i);
      bool up = h > hi;
      bool dn = l < lo;
      if(broke == 0)
        {
         if(up && !dn) broke = 1;
         else if(dn && !up) broke = -1;
         continue;
        }
      if(!reint)
        {
         if(h <= hi && l >= lo) reint = true;
         else if(broke > 0 && c < hi && c > lo) reint = true;
         else if(broke < 0 && c > lo && c < hi) reint = true;
         continue;
        }
      if((broke > 0 && h > hi) || (broke < 0 && l < lo))
        {
         int side = (h > hi) ? 1 : -1;
         double entry = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
         double sl, tp;
         StopsFromRange(side, hi, lo, entry, sl, tp);
         if(SendSide(side, sl, tp) || !InpTradeEnabled) g_dayDone = DayStamp();
         return;
        }
     }
  }

void RunOpenColor()
  {
   ManageFlatHour();
   if(g_dayDone == DayStamp() || Ours() || g_stopped) return;
   double hi, lo, op, cl;
   datetime tEnd;
   if(!OpeningRange(hi, lo, op, cl, tEnd)) return;
   if(NyHour() >= 16) return;
   if(cl == op) { g_dayDone = DayStamp(); return; }
   int side = (cl > op) ? 1 : -1;
   double entry = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double sl = (side > 0) ? lo : hi;
   double tp = 0.0;
   if(InpTargetR > 0.0) tp = entry + side * InpTargetR * MathAbs(entry - sl);
   if(SendSide(side, sl, tp) || !InpTradeEnabled) g_dayDone = DayStamp();
  }

int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(_Symbol);
   PrintFormat("QueuReplayEdge mode %d magic %d lots %.2f trading %s stop equite %.2f",
               InpMode, InpMagic, InpLots, InpTradeEnabled ? "oui" : "non", InpEquityStopUSD);
   return INIT_SUCCEEDED;
  }

void OnTick()
  {
   if(EquityStop()) return;
   if(InpMode == QRE_LONDON) RunLondon();
   else if(InpMode == QRE_DAILY) RunDaily();
   else if(InpMode == QRE_SQUEEZE) RunSqueeze();
   else if(InpMode == QRE_OPENBRK) RunOpenBreak();
   else if(InpMode == QRE_OPENCOL) RunOpenColor();
  }
