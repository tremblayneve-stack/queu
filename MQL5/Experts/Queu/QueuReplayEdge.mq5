//+------------------------------------------------------------------+
//| QueuReplayEdge.mq5                                               |
//| Regles alignees sur tools/serie_strategies.py et                 |
//| tools/opening_candle_breakout.py.                                |
//| InpTradeEnabled=false par defaut. Arret si equite <= InpEquityStopUSD. |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.20"
#property strict

#include <Trade/Trade.mqh>

enum ENUM_QRE_MODE
  {
   QRE_LONDON   = 0,  // Range 00:00-07:00 Londres, cassure des 08:00
   QRE_DAILY    = 1,  // Donchian, detention d'une bougie quotidienne
   QRE_SQUEEZE  = 2,  // Bollinger dans Keltner, detention d'une barre
   QRE_OPENBRK  = 3,  // Cassure de la bougie d'ouverture apres reintegration
   QRE_OPENCOL  = 4,  // Couleur de la premiere bougie, entree a l'open suivant
   QRE_WEEKBRK  = 5,  // Cassure du plus haut / plus bas des 5 jours precedents
   QRE_NRBRK      = 6,  // Cassure NR4/NR7, detention d'une barre
   QRE_ASIA_BRK   = 7,  // BTC : cassure range asiatique (00:00-06:00 serveur), sortie 22:00
   QRE_SUPERTREND = 8,  // BTC : Supertrend D1 avec stop suiveur ATR
   QRE_NR_TRAIL   = 9   // BTC : cassure NR4 H4 avec stop initial et suiveur ATR
  };

input group "=== General ==="
input bool          InpTradeEnabled   = false;    // Trading reel (false = aucun ordre)
input ulong         InpMagic          = 20261301; // Magic unique
input double        InpLots           = 0.01;     // Lot fixe
input double        InpEquityStopUSD  = 400.0;    // Ferme et arrete si equite <= seuil (0 = off)
input ENUM_QRE_MODE InpMode           = QRE_LONDON; // Famille
input int           InpSlippagePoints = 30;       // Deviation
input bool          InpUtcBars        = false;    // true = bougies D1/H4 en UTC, comme Dukascopy
input bool          InpSkipHolidays   = true;     // Sauter week-end et feries US
input bool          InpAlignServerNy  = true;     // PU Prime : serveur = New York + 7 h, live et testeur
input double        InpProtectAtrMult = 2.0;      // Stop de protection Donchian/squeeze, en ATR
input bool          InpCloseAllOnStop = true;     // A 400, fermer toutes les positions du compte, pas seulement ce magic
input int           InpNrTfMin        = 240;      // NR : duree de barre, minutes
input int           InpNrLen          = 7;        // NR : 4 ou 7

input group "=== Ouverture ==="
input int           InpOpenTfMin      = 1;        // Duree de la bougie d'ouverture, minutes
input bool          InpUseWicks       = false;    // true = meches, false = corps
input bool          InpReintEither    = true;     // true = reint_either, false = reint_same
input int           InpEntryWindowMin = 120;      // Fenetre apres la derniere barre d'ouverture

input group "=== Sortie ==="
input int           InpExitMode       = 2;        // Londres : 0 temps 16:00, 1 = 1R, 2 = 2R, 3 = 16:00 NY
input int           InpDonchian       = 20;       // Periode Donchian
input int           InpSqueezeTfMin   = 240;      // TF squeeze, minutes
input double        InpTargetR        = 0.0;      // Cible en R (0 = sortie de seance)
input int           InpStopMode       = 0;        // 0 oppose, 1 milieu, 2 une largeur

input group "=== Agressif BTC ==="
input double        InpRiskPct        = 0.0;      // Risque % equite par trade (0 = lot fixe InpLots)
input double        InpMaxLots        = 1.50;     // Plafond de lot en mode risque %
input int           InpAsiaStartH     = 0;        // Asia : heure serveur debut du range
input int           InpAsiaEndH       = 6;        // Asia : heure serveur fin du range
input int           InpAsiaEntryEndH  = 15;       // Asia : heure serveur fin fenetre entree
input int           InpAsiaExitH      = 22;       // Asia : heure serveur fermeture a plat
input int           InpStAtrPeriod    = 10;       // Supertrend : periode ATR D1
input double        InpStMult         = 3.0;      // Supertrend : multiplicateur
input double        InpSlAtrMult      = 2.0;      // Stop initial en multiples d'ATR (modes 8 et 9)
input double        InpTrailAtrMult   = 3.0;      // Stop suiveur en multiples d'ATR (modes 8 et 9)

CTrade   trade;
bool     g_stopped = false;
datetime g_dayDone = 0;
datetime g_holdEnd = 0;
int      g_holdSide = 0;

string Gv(string key)
  {
   return "QRE_" + IntegerToString((long)InpMagic) + "_" + key;
  }

string AccountStopKey()
  {
   // Terminal-wide, donc le numero de compte separe demo et live.
   return "QRE_ACCT_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_stop";
  }

bool AccountStopped()
  {
   return GlobalVariableCheck(AccountStopKey());
  }

datetime NthSunday(int year, int month, int n)
  {
   MqlDateTime st;
   st.year = year; st.mon = month; st.day = 1; st.hour = 0; st.min = 0; st.sec = 0;
   datetime t = StructToTime(st);
   MqlDateTime u;
   TimeToStruct(t, u);
   int first = 1 + (7 - u.day_of_week) % 7;
   return t + (datetime)((first - 1 + 7 * (n - 1)) * 86400);
  }

datetime NthWeekday(int year, int month, int weekday, int n)
  {
   MqlDateTime st;
   st.year = year; st.mon = month; st.day = 1; st.hour = 0; st.min = 0; st.sec = 0;
   datetime t = StructToTime(st);
   MqlDateTime u;
   TimeToStruct(t, u);
   int first = 1 + (weekday - u.day_of_week + 7) % 7;
   return t + (datetime)((first - 1 + 7 * (n - 1)) * 86400);
  }

datetime LastMonday(int year, int month)
  {
   int last = 31;
   if(month == 4 || month == 6 || month == 9 || month == 11) last = 30;
   MqlDateTime st;
   st.year = year; st.mon = month; st.day = last; st.hour = 0; st.min = 0; st.sec = 0;
   datetime t = StructToTime(st);
   MqlDateTime u;
   TimeToStruct(t, u);
   while(u.day_of_week != 1)
     {
      t -= 86400;
      TimeToStruct(t, u);
     }
   return t;
  }

datetime ObservedFixed(int year, int month, int day)
  {
   MqlDateTime st;
   st.year = year; st.mon = month; st.day = day; st.hour = 0; st.min = 0; st.sec = 0;
   datetime t = StructToTime(st);
   MqlDateTime u;
   TimeToStruct(t, u);
   if(u.day_of_week == 6) t -= 86400;
   if(u.day_of_week == 0) t += 86400;
   return t;
  }

datetime GoodFriday(int year)
  {
   int a = year % 19;
   int b = year / 100;
   int c = year % 100;
   int d = b / 4;
   int e = b % 4;
   int f = (b + 8) / 25;
   int g = (b - f + 1) / 3;
   int h = (19 * a + b - d - g + 15) % 30;
   int i = c / 4;
   int k = c % 4;
   int l = (32 + 2 * e + 2 * i - h - k) % 7;
   int m = (a + 11 * h + 22 * l) / 451;
   int month = (h + l - 7 * m + 114) / 31;
   int day = (h + l - 7 * m + 114) % 31 + 1;
   MqlDateTime st;
   st.year = year; st.mon = month; st.day = day; st.hour = 0; st.min = 0; st.sec = 0;
   return StructToTime(st) - 2 * 86400;
  }

bool SameDay(datetime a, datetime b)
  {
   MqlDateTime x, y;
   TimeToStruct(a, x);
   TimeToStruct(b, y);
   return x.year == y.year && x.mon == y.mon && x.day == y.day;
  }

bool IsUsHoliday(datetime locMidnight)
  {
   MqlDateTime st;
   TimeToStruct(locMidnight, st);
   int y = st.year;
   if(SameDay(locMidnight, ObservedFixed(y, 1, 1))) return true;
   if(SameDay(locMidnight, NthWeekday(y, 1, 1, 3))) return true; // MLK, 3e lundi
   if(SameDay(locMidnight, NthWeekday(y, 2, 1, 3))) return true;
   if(SameDay(locMidnight, GoodFriday(y))) return true;
   if(SameDay(locMidnight, LastMonday(y, 5))) return true;
   if(SameDay(locMidnight, ObservedFixed(y, 6, 19))) return true;
   if(SameDay(locMidnight, ObservedFixed(y, 7, 4))) return true;
   if(SameDay(locMidnight, NthWeekday(y, 9, 1, 1))) return true;
   if(SameDay(locMidnight, NthWeekday(y, 11, 4, 4))) return true; // Thanksgiving, 4e jeudi
   if(y == 2025 && SameDay(locMidnight, ObservedFixed(2025, 1, 9))) return true; // fermeture exceptionnelle
   if(SameDay(locMidnight, ObservedFixed(y, 12, 25))) return true;
   // Jour de l'an observe le 31 decembre si le 1er janvier suivant est un samedi.
   if(SameDay(locMidnight, ObservedFixed(y + 1, 1, 1))) return true;
   return false;
  }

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

bool UsDstNyWall(datetime ny)
  {
   MqlDateTime st;
   TimeToStruct(ny, st);
   datetime start = SundayOnOrAfter(st.year, 3, 8) + 2 * 3600;
   datetime end = SundayOnOrAfter(st.year, 11, 1) + 2 * 3600;
   return (ny >= start && ny < end);
  }

datetime ServerToGmt(datetime server)
  {
   // PU Prime : minuit serveur = 17:00 New York, donc serveur = NY + 7 h.
   datetime ny = server - 7 * 3600;
   datetime gmtDst = ny + 4 * 3600;
   datetime gmtStd = ny + 5 * 3600;
   // L'heure murale est ambigue seulement au retour a l'heure d'hiver.
   // On tranche avec la regle GMT, qui n'a pas d'heure repetee.
   if(UsDst(gmtDst) && !UsDst(gmtStd))
     {
      // 01:00-02:00 le dimanche de bascule : les deux lectures sont possibles.
      // Apres 06:00 GMT, l'heure standard est la bonne.
      MqlDateTime st;
      TimeToStruct(ny, st);
      if(st.mon == 11 && st.hour < 2) return gmtStd;
      return gmtDst;
     }
   if(UsDst(gmtDst)) return gmtDst;
   return gmtStd;
  }

datetime GmtNow()
  {
   // En testeur, TimeGMT() suit souvent l'heure du PC, pas le serveur.
   // L'alignement serveur = NY+7 est celui verifie sur PU Prime, live et testeur.
   if(InpAlignServerNy || MQLInfoInteger(MQL_TESTER))
      return ServerToGmt(TimeCurrent());
   datetime gmt = TimeGMT();
   if(gmt <= 0) return ServerToGmt(TimeCurrent());
   return gmt;
  }

int ServerShift()
  {
   return (int)(TimeCurrent() - GmtNow());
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
   MqlDateTime st;
   TimeToStruct(gmt, st);
   datetime start = LastSunday(st.year, 3) + 3600;
   datetime end = LastSunday(st.year, 10) + 3600;
   return (gmt >= start && gmt < end);
  }

bool UsDst(datetime gmt)
  {
   MqlDateTime st;
   TimeToStruct(gmt, st);
   datetime second = SundayOnOrAfter(st.year, 3, 8);
   datetime firstNov = SundayOnOrAfter(st.year, 11, 1);
   return (gmt >= second + 7 * 3600 && gmt < firstNov + 6 * 3600);
  }

int LondonOffset(datetime gmt)
  {
   return UkDst(gmt) ? 3600 : 0;
  }

int NyOffset(datetime gmt)
  {
   // New York est en retard sur GMT : UTC-4 l'ete, UTC-5 l'hiver.
   return UsDst(gmt) ? -4 * 3600 : -5 * 3600;
  }

datetime LocalMidnightGmt(datetime gmt, int offset)
  {
   datetime loc = gmt + offset;
   MqlDateTime st;
   TimeToStruct(loc, st);
   st.hour = 0; st.min = 0; st.sec = 0;
   return StructToTime(st) - offset;
  }

string DayKey(datetime gmt, int offset)
  {
   datetime loc = gmt + offset;
   MqlDateTime st;
   TimeToStruct(loc, st);
   return StringFormat("%04d-%02d-%02d", st.year, st.mon, st.day);
  }

bool HolidayOrWeekend(datetime gmt, int offset)
  {
   if(!InpSkipHolidays) return false;
   datetime loc = gmt + offset;
   MqlDateTime st;
   TimeToStruct(loc, st);
   if(st.day_of_week == 0 || st.day_of_week == 6) return true;
   st.hour = 0; st.min = 0; st.sec = 0;
   return IsUsHoliday(StructToTime(st));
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

void DeletePendings()
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong ticket = OrderGetTicket(i);
      if(ticket == 0) continue;
      if(OrderGetString(ORDER_SYMBOL) == _Symbol && (ulong)OrderGetInteger(ORDER_MAGIC) == InpMagic)
         trade.OrderDelete(ticket);
     }
  }

void CloseOurs()
  {
   DeletePendings();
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
   if(AccountStopped()) g_stopped = true;
   if(AccountInfoDouble(ACCOUNT_EQUITY) > InpEquityStopUSD && !g_stopped) return false;
   if(InpTradeEnabled)
     {
      if(InpCloseAllOnStop)
        {
         for(int i = OrdersTotal() - 1; i >= 0; i--)
           {
            ulong ticket = OrderGetTicket(i);
            if(ticket != 0) trade.OrderDelete(ticket);
           }
         for(int i = PositionsTotal() - 1; i >= 0; i--)
           {
            ulong ticket = PositionGetTicket(i);
            if(ticket != 0) trade.PositionClose(ticket);
           }
        }
      else if(Ours() || HasPending()) CloseOurs();
     }
   if(!g_stopped)
      PrintFormat("QueuReplayEdge : arret equite %.2f <= %.2f", AccountInfoDouble(ACCOUNT_EQUITY), InpEquityStopUSD);
   g_stopped = true;
   GlobalVariableSet(Gv("stop"), 1.0);
   GlobalVariableSet(AccountStopKey(), 1.0);
   return true;
  }

double NormPrice(double px)
  {
   return NormalizeDouble(px, (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS));
  }

datetime g_runStartBar = 0;   // bougie M1 du demarrage de cette instance

// Demarrage tardif : une cassure faite sur une bougie M1 close avant le demarrage
// de cette instance, alors qu'aucun ordre de ce magic n'etait en place, n'est pas
// rejouee. En marche continue, les stops sont poses avant la cassure, ou la
// cassure arrive sur la bougie en cours : rien ne change.
bool LateClosedBar(datetime barServer)
  {
   datetime cur = TimeCurrent() - (datetime)(TimeCurrent() % 60);
   return barServer < cur && barServer < g_runStartBar;
  }

bool ClosedBreakSince(datetime fromServer, double hi, double lo)
  {
   MqlRates td[];
   int nt = CopyRates(_Symbol, PERIOD_M1, fromServer, TimeCurrent(), td);
   for(int i = 0; i < nt; i++)
      if(LateClosedBar(td[i].time) && (td[i].high > hi || td[i].low < lo)) return true;
   return false;
  }

bool SendMarket(int side, double sl, double tp)
  {
   if(!InpTradeEnabled || g_stopped || Ours()) return false;
   double lots = LotsNorm(InpLots);
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePoints);
   double sln = (sl > 0.0) ? NormPrice(sl) : 0.0;
   double tpn = (tp > 0.0) ? NormPrice(tp) : 0.0;
   bool ok = false;
   if(side > 0) ok = trade.Buy(lots, _Symbol, 0.0, sln, tpn, "QRE");
   else ok = trade.Sell(lots, _Symbol, 0.0, sln, tpn, "QRE");
   if(!ok) Print("QueuReplayEdge ordre refuse ", trade.ResultRetcode(), " ", trade.ResultComment());
   return ok;
  }

datetime BarClock(datetime serverTime)
  {
   if(!InpUtcBars) return serverTime;
   if(InpAlignServerNy || MQLInfoInteger(MQL_TESTER))
      return ServerToGmt(serverTime);
   return serverTime - ServerShift();
  }

bool ExpectedClosure(datetime bucketOpen, int minutes)
  {
   // Fermetures normales de l'or. MT5 ne cree pas de bougie sans tick.
   // Samedi, dimanche avant 22:00 UTC, 1er janvier, 25 decembre, Vendredi saint,
   // et les fins de seance avancees a partir de 20:00 UTC.
   MqlDateTime st;
   TimeToStruct(bucketOpen, st);
   if(st.day_of_week == 6) return true;
   if(st.day_of_week == 0 && st.hour < 22) return true;
   if(st.mon == 1 && st.day == 1) return true;
   if(st.mon == 12 && st.day == 25) return true;
   datetime gf = GoodFriday(st.year);
   MqlDateTime g;
   TimeToStruct(gf, g);
   if(st.mon == g.mon && st.day == g.day) return true;
   if(st.hour >= 20)
     {
      if(st.mon == 12 && (st.day == 24 || st.day == 31)) return true;
      if(st.mon == 6 && st.day == 19) return true;
      if(st.mon == 7 && (st.day == 3 || st.day == 4)) return true;
      // Vendredi apres Thanksgiving : 4e jeudi de novembre + 1.
      if(st.mon == 11 && st.day_of_week == 5)
        {
         datetime thu = NthWeekday(st.year, 11, 4, 4);
         if(bucketOpen >= thu + 86400 && bucketOpen < thu + 2 * 86400) return true;
        }
     }
   return false;
  }

bool LoadClosedBuckets(int minutes, int need, datetime &opens[], double &highs[], double &lows[], double &closes[])
  {
   // Meme regle que resample() : les intervalles sans barre sont omis.
   // 21 jours de bougies disponibles demandent environ 30 jours civils, soit ~45 000 M1.
   int want = 60000;
   MqlRates rates[];
   int n = CopyRates(_Symbol, PERIOD_M1, 0, want, rates);
   if(n <= 0)
     {
      Print("QueuReplayEdge : historique M1 absent");
      return false;
     }
   int step = minutes * 60;
   datetime nowClock = InpUtcBars ? GmtNow() : TimeCurrent();
   datetime forming = (nowClock / step) * step;
   ArrayResize(opens, 0);
   ArrayResize(highs, 0);
   ArrayResize(lows, 0);
   ArrayResize(closes, 0);
   datetime cur = 0;
   double h = 0, l = 0, c = 0;
   bool have = false;
   for(int i = 0; i < n; i++)
     {
      datetime clk = BarClock(rates[i].time);
      datetime bucket = (clk / step) * step;
      if(bucket >= forming) break;
      if(!have || bucket != cur)
        {
         if(have)
           {
            int z = ArraySize(opens);
            ArrayResize(opens, z + 1);
            ArrayResize(highs, z + 1);
            ArrayResize(lows, z + 1);
            ArrayResize(closes, z + 1);
            opens[z] = cur; highs[z] = h; lows[z] = l; closes[z] = c;
           }
         cur = bucket;
         h = rates[i].high;
         l = rates[i].low;
         c = rates[i].close;
         have = true;
        }
      else
        {
         if(rates[i].high > h) h = rates[i].high;
         if(rates[i].low < l) l = rates[i].low;
         c = rates[i].close;
        }
     }
   if(have)
     {
      int z = ArraySize(opens);
      ArrayResize(opens, z + 1);
      ArrayResize(highs, z + 1);
      ArrayResize(lows, z + 1);
      ArrayResize(closes, z + 1);
      opens[z] = cur; highs[z] = h; lows[z] = l; closes[z] = c;
     }
   int m = ArraySize(opens);
   if(m < need)
     {
      PrintFormat("QueuReplayEdge : historique insuffisant, %d bougies disponibles, %d requises, %d barres M1 lues", m, need, n);
      return false;
     }
   // Un trou en semaine, hors fermeture normale, est un historique manquant.
   int from = m - need;
   for(int i = from + 1; i < m; i++)
     {
      datetime expect = opens[i - 1] + step;
      while(expect < opens[i])
        {
         if(!ExpectedClosure(expect, minutes))
           {
            PrintFormat("QueuReplayEdge : trou d'historique au seau %s", TimeToString(expect));
            return false;
           }
         expect += step;
        }
     }
   return true;
  }

double BucketAtr(int minutes, int n)
  {
   datetime opens[];
   double highs[], lows[], closes[];
   if(!LoadClosedBuckets(minutes, n, opens, highs, lows, closes)) return 0.0;
   int m = ArraySize(opens);
   double sum = 0.0;
   for(int i = m - n; i < m; i++) sum += highs[i] - lows[i];
   return sum / n;
  }

void RememberHold(datetime holdEnd, int side)
  {
   g_holdEnd = holdEnd;
   g_holdSide = side;
   GlobalVariableSet(Gv("hold"), (double)holdEnd);
   GlobalVariableSet(Gv("side"), (double)side);
  }

void ClearHold()
  {
   g_holdEnd = 0;
   g_holdSide = 0;
   GlobalVariableDel(Gv("hold"));
   GlobalVariableDel(Gv("side"));
  }

datetime OurOpenTime()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic)
         return (datetime)PositionGetInteger(POSITION_TIME);
     }
   return 0;
  }

void RestoreHold()
  {
   if(!Ours())
     {
      if(g_holdEnd != 0) ClearHold();
      return;
     }
   if(g_holdEnd != 0) return;
   if(GlobalVariableCheck(Gv("hold")))
     {
      g_holdEnd = (datetime)GlobalVariableGet(Gv("hold"));
      g_holdSide = (int)GlobalVariableGet(Gv("side"));
      return;
     }
   datetime opened = OurOpenTime();
   if(opened <= 0) return;
   datetime clock = BarClock(opened);
   if(InpMode == QRE_DAILY || InpMode == QRE_WEEKBRK)
     {
      datetime dayOpen = (clock / 86400) * 86400;
      RememberHold(dayOpen + 86400 - 60, 0);
     }
   else if(InpMode == QRE_SQUEEZE || InpMode == QRE_NRBRK)
     {
      int minutes = (InpMode == QRE_NRBRK) ? InpNrTfMin : InpSqueezeTfMin;
      if(minutes <= 0) minutes = 240;
      int step = minutes * 60;
      datetime barOpen = (clock / step) * step;
      RememberHold(barOpen + step - 60, 0);
     }
  }

bool SendStop(int side, double level, double sl, double tp)
  {
   if(!InpTradeEnabled || g_stopped || Ours()) return false;
   double lots = LotsNorm(InpLots);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePoints);
   // Deja au-dela du niveau : le backtest remplit quand meme au niveau.
   // En live, un stop ne peut plus etre pose : entree au marche.
   if(side > 0 && ask >= level)
      return SendMarket(side, sl, tp);
   if(side < 0 && bid <= level)
      return SendMarket(side, sl, tp);
   bool ok = false;
   if(side > 0)
      ok = trade.BuyStop(lots, NormPrice(level), _Symbol, NormPrice(sl), tp > 0.0 ? NormPrice(tp) : 0.0, ORDER_TIME_GTC, 0, "QRE");
   else
      ok = trade.SellStop(lots, NormPrice(level), _Symbol, NormPrice(sl), tp > 0.0 ? NormPrice(tp) : 0.0, ORDER_TIME_GTC, 0, "QRE");
   if(!ok) Print("QueuReplayEdge stop refuse ", trade.ResultRetcode(), " ", trade.ResultComment());
   return ok;
  }

bool HasPending()
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong ticket = OrderGetTicket(i);
      if(ticket == 0) continue;
      if(OrderGetString(ORDER_SYMBOL) == _Symbol && (ulong)OrderGetInteger(ORDER_MAGIC) == InpMagic)
         return true;
     }
   return false;
  }

bool RangeHL(datetime gmtFrom, datetime gmtTo, double &hi, double &lo)
  {
   int shift = ServerShift();
   datetime fromSrv = gmtFrom + shift;
   datetime toSrv = gmtTo + shift;
   MqlRates rates[];
   int n = CopyRates(_Symbol, PERIOD_M1, fromSrv, toSrv - 60, rates);
   if(n <= 0) return false;
   hi = rates[0].high;
   lo = rates[0].low;
   for(int i = 1; i < n; i++)
     {
      if(rates[i].high > hi) hi = rates[i].high;
      if(rates[i].low < lo) lo = rates[i].low;
     }
   return hi > lo;
  }

void RememberExit(datetime gmtEnd)
  {
   GlobalVariableSet(Gv("exit"), (double)gmtEnd);
  }

datetime SessionEndForOpen(datetime openedServer)
  {
   datetime gmt = (InpAlignServerNy || MQLInfoInteger(MQL_TESTER)) ? ServerToGmt(openedServer) : openedServer - (TimeCurrent() - TimeGMT());
   if(InpMode == QRE_LONDON)
     {
      if(InpExitMode == 3)
         return LocalMidnightGmt(gmt, NyOffset(gmt)) + 16 * 3600;
      return LocalMidnightGmt(gmt, LondonOffset(gmt)) + 16 * 3600;
     }
   if(InpMode == QRE_WEEKBRK)
     {
      datetime clock = InpUtcBars ? gmt : openedServer;
      return (clock / 86400) * 86400 + 86400 - 60;
     }
   if(InpMode == QRE_NRBRK)
     {
      int minutes = InpNrTfMin > 0 ? InpNrTfMin : 240;
      int step = minutes * 60;
      datetime clock = InpUtcBars ? gmt : openedServer;
      return (clock / step) * step + step - 60;
     }
   return LocalMidnightGmt(gmt, NyOffset(gmt)) + 16 * 3600;
  }

void FlattenIfDue(datetime gmtEnd)
  {
   // Si le terminal etait eteint a l'heure de sortie, la position d'hier
   // doit etre fermee des le redemarrage, meme avant la sortie du jour.
   datetime due = gmtEnd;
   if(GlobalVariableCheck(Gv("exit")))
     {
      datetime saved = (datetime)GlobalVariableGet(Gv("exit"));
      if(saved > 0 && saved < due) due = saved;
     }
   else if(Ours())
     {
      datetime opened = OurOpenTime();
      if(opened > 0)
        {
         datetime reconstructed = SessionEndForOpen(opened);
         if(reconstructed < due) due = reconstructed;
        }
     }
   if(GmtNow() < due) return;
   if(!InpTradeEnabled) return;
   if(Ours() || HasPending()) CloseOurs();
   if(!Ours() && !HasPending()) GlobalVariableDel(Gv("exit"));
  }

//+------------------------------------------------------------------+
//| Londres : range [00:00, 07:00), premiere cassure des 08:00.       |
//| Meme barre des deux cotes : le haut est teste en premier.         |
//| Entree stop au niveau. Sortie 16:00 Londres, ou 16:00 NY si mode 3.|
//+------------------------------------------------------------------+
void RunLondon()
  {
   datetime gmt = GmtNow();
   int lonOff = LondonOffset(gmt);
   datetime lonMid = LocalMidnightGmt(gmt, lonOff);
   datetime tEnd = (InpExitMode == 3)
                   ? LocalMidnightGmt(gmt, NyOffset(gmt)) + 16 * 3600
                   : lonMid + 16 * 3600;
   FlattenIfDue(tEnd);
   if(g_stopped || Ours() || HasPending()) return;
   if(HolidayOrWeekend(gmt, lonOff)) return;
   string day = DayKey(gmt, lonOff);
   if(g_dayDone != 0 && DayKey(g_dayDone, lonOff) == day) return;
   if(GlobalVariableCheck(Gv("day")))
     {
      datetime saved = (datetime)GlobalVariableGet(Gv("day"));
      if(saved > 0 && DayKey(saved, lonOff) == day) return;
     }
   if(gmt < lonMid + 8 * 3600 || gmt >= tEnd) return;

   double hi, lo;
   if(!RangeHL(lonMid, lonMid + 7 * 3600, hi, lo)) return;

   // Premiere cassure depuis 08:00 Londres, barre par barre, haut avant bas.
   int shift = ServerShift();
   datetime t8 = lonMid + 8 * 3600;
   MqlRates bars[];
   int nb = CopyRates(_Symbol, PERIOD_M1, t8 + shift, TimeCurrent(), bars);
   if(nb <= 0) return;
   int side = 0;
   datetime breakBar = 0;
   for(int i = 0; i < nb; i++)
     {
      if(bars[i].high > hi) { side = 1; breakBar = bars[i].time; break; }
      if(bars[i].low < lo) { side = -1; breakBar = bars[i].time; break; }
     }
   if(side == 0) return;
   if(LateClosedBar(breakBar))
     {
      PrintFormat("QueuReplayEdge : cassure Londres deja passee a %s avant le demarrage, pas d'entree tardive", TimeToString(breakBar));
      g_dayDone = gmt;
      GlobalVariableSet(Gv("day"), (double)gmt);
      return;
     }
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);

   double level = (side > 0) ? hi : lo;
   double sl = (side > 0) ? lo : hi;
   double spread = ask - bid;
   double entry = (side > 0) ? level + spread : level;
   double risk = MathAbs(entry - sl);
   double tp = 0.0;
   if(InpExitMode == 1) tp = entry + side * risk;
   if(InpExitMode == 2) tp = entry + side * 2.0 * risk;
   if(SendStop(side, level, sl, tp) || !InpTradeEnabled)
     {
      g_dayDone = gmt;
      GlobalVariableSet(Gv("day"), (double)gmt);
      RememberExit(tEnd);
     }
  }

bool BuildBucket(int minutes, int back, double &o, double &h, double &l, double &c, datetime &tOpen)
  {
   // back=1 : derniere bougie close. Horloge UTC si InpUtcBars, sinon serveur.
   datetime now = InpUtcBars ? GmtNow() : TimeCurrent();
   int step = minutes * 60;
   datetime cur = (now / step) * step;
   tOpen = cur - back * step;
   datetime tClose = tOpen + step;
   int shift = InpUtcBars ? ServerShift() : 0;
   MqlRates rates[];
   int n = CopyRates(_Symbol, PERIOD_M1, tOpen + shift, tClose + shift - 60, rates);
   if(n <= 0) return false;
   o = rates[0].open;
   h = rates[0].high;
   l = rates[0].low;
   c = rates[n - 1].close;
   for(int i = 1; i < n; i++)
     {
      if(rates[i].high > h) h = rates[i].high;
      if(rates[i].low < l) l = rates[i].low;
     }
   return true;
  }

void ManageHold()
  {
   RestoreHold();
   if(!Ours())
     {
      if(g_holdEnd != 0) ClearHold();
      return;
     }
   if(g_holdEnd == 0) return;
   datetime now = InpUtcBars ? GmtNow() : TimeCurrent();
   if(now < g_holdEnd) return;
   if(!InpTradeEnabled) return;
   CloseOurs();
   // Ne pas oublier l'heure de sortie tant que la position est encore la.
   if(!Ours()) ClearHold();
  }

void RunDaily()
  {
   ManageHold();
   if(g_stopped || Ours()) return;
   datetime now = InpUtcBars ? GmtNow() : TimeCurrent();
   datetime dayOpen = (now / 86400) * 86400;
   if(g_dayDone == dayOpen) return;
   if(GlobalVariableCheck(Gv("day")) && (datetime)GlobalVariableGet(Gv("day")) == dayOpen) return;
   // Signal sur la derniere bougie quotidienne disponible, pas sur le jour civil precedent.
   // Le samedi n'a pas de barre : resample() l'omet, l'EA aussi.
   int need = InpDonchian + 1;
   if(need < 15) need = 15;
   datetime opens[];
   double highs[], lows[], closes[];
   if(!LoadClosedBuckets(1440, need, opens, highs, lows, closes)) return;
   int m = ArraySize(opens);
   datetime signalOpen = opens[m - 1];
   if(GlobalVariableCheck(Gv("sig")) && (datetime)GlobalVariableGet(Gv("sig")) == signalOpen) return;
   // Entrer seulement dans le premier seau disponible apres le signal.
   // Si ce seau est deja termine, le signal est perime.
   if(dayOpen <= signalOpen) return;
   double hh = -1.0e100, ll = 1.0e100;
   for(int i = m - 1 - InpDonchian; i < m - 1; i++)
     {
      if(highs[i] > hh) hh = highs[i];
      if(lows[i] < ll) ll = lows[i];
     }
   int side = 0;
   if(closes[m - 1] > hh) side = 1;
   else if(closes[m - 1] < ll) side = -1;
   if(side == 0)
     {
      GlobalVariableSet(Gv("sig"), (double)signalOpen);
      return;
     }
   // Le backtest entre a l'ouverture du jour. Un demarrage plus de 15 min apres
   // l'ouverture du jour n'entre pas en retard.
   if(now > dayOpen + 15 * 60)
     {
      PrintFormat("QueuReplayEdge : Donchian, demarrage tardif (%s apres l'ouverture du jour), pas d'entree", TimeToString(now - dayOpen, TIME_MINUTES));
      GlobalVariableSet(Gv("sig"), (double)signalOpen);
      return;
     }
   double atr = BucketAtr(1440, 14);
   if(atr <= 0.0 || InpProtectAtrMult <= 0.0) return;
   double px = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double sl = px - side * InpProtectAtrMult * atr;
   if(SendMarket(side, sl, 0.0) || !InpTradeEnabled)
     {
      GlobalVariableSet(Gv("sig"), (double)signalOpen);
      RememberHold(dayOpen + 86400 - 60, side);
     }
  }

void RunSqueeze()
  {
   ManageHold();
   if(g_stopped || Ours()) return;
   int minutes = InpSqueezeTfMin;
   if(minutes <= 0) minutes = 240;
   datetime now = InpUtcBars ? GmtNow() : TimeCurrent();
   int step = minutes * 60;
   datetime barOpen = (now / step) * step;
   if(g_dayDone == barOpen) return;
   if(GlobalVariableCheck(Gv("day")) && (datetime)GlobalVariableGet(Gv("day")) == barOpen) return;

   int n = 20;
   datetime opens[];
   double highs[], lows[], closesAll[];
   if(!LoadClosedBuckets(minutes, n + 1, opens, highs, lows, closesAll)) return;
   int m = ArraySize(opens);
   datetime signalOpen = opens[m - 1];
   if(GlobalVariableCheck(Gv("sig")) && (datetime)GlobalVariableGet(Gv("sig")) == signalOpen) return;
   if(barOpen <= signalOpen) return;
   double atr = 0.0;
   double sum = 0.0, sum2 = 0.0;
   // 20 bougies disponibles AVANT la bougie signal, comme c[i-n:i].
   for(int i = m - 1 - n; i < m - 1; i++)
     {
      sum += closesAll[i];
      sum2 += closesAll[i] * closesAll[i];
      atr += highs[i] - lows[i];
     }
   double mid = sum / n;
   double var = sum2 / n - mid * mid;
   double sd = (var > 0.0) ? MathSqrt(var) : 0.0;
   atr /= n;
   if(sd <= 0.0 || atr <= 0.0 || !(2.0 * sd < 1.5 * atr))
     {
      GlobalVariableSet(Gv("sig"), (double)signalOpen);
      return;
     }
   int side = 0;
   if(closesAll[m - 1] > mid + 2.0 * sd) side = 1;
   else if(closesAll[m - 1] < mid - 2.0 * sd) side = -1;
   if(side == 0)
     {
      GlobalVariableSet(Gv("sig"), (double)signalOpen);
      return;
     }
   double prot = BucketAtr(minutes, 14);
   if(prot <= 0.0 || InpProtectAtrMult <= 0.0) return;
   double px = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double sl = px - side * InpProtectAtrMult * prot;
   if(SendMarket(side, sl, 0.0) || !InpTradeEnabled)
     {
      GlobalVariableSet(Gv("sig"), (double)signalOpen);
      RememberHold(barOpen + step - 60, side);
     }
  }

bool OpeningRange(datetime &t0gmt, datetime &tEndCandle, double &hi, double &lo, double &op, double &cl)
  {
   datetime gmt = GmtNow();
   int nyOff = NyOffset(gmt);
   datetime nyMid = LocalMidnightGmt(gmt, nyOff);
   t0gmt = nyMid + 9 * 3600 + 30 * 60;
   tEndCandle = t0gmt + InpOpenTfMin * 60;
   if(gmt < tEndCandle) return false;
   int shift = ServerShift();
   MqlRates rates[];
   int n = CopyRates(_Symbol, PERIOD_M1, t0gmt + shift, tEndCandle + shift - 60, rates);
   if(n <= 0) return false;
   op = rates[0].open;
   cl = rates[n - 1].close;
   hi = rates[0].high;
   lo = rates[0].low;
   for(int i = 1; i < n; i++)
     {
      if(rates[i].high > hi) hi = rates[i].high;
      if(rates[i].low < lo) lo = rates[i].low;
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

// Reintegration : le backtest marque le retour si le haut de la barre
// est dans [lo, hi], ou si la cloture est strictement dans le range.
bool Reintegrated(double h, double l, double c, double hi, double lo, int broke)
  {
   if(h >= lo && h <= hi) return true;
   if(broke > 0 && c < hi && c > lo) return true;
   if(broke < 0 && c > lo && c < hi) return true;
   return false;
  }

void RunOpenBreak()
  {
   datetime gmt = GmtNow();
   int nyOff = NyOffset(gmt);
   datetime sessionEnd = LocalMidnightGmt(gmt, nyOff) + 16 * 3600;
   FlattenIfDue(sessionEnd);
   if(g_stopped || Ours() || HasPending()) return;
   if(HolidayOrWeekend(gmt, nyOff)) return;
   string day = DayKey(gmt, nyOff);
   if(g_dayDone != 0 && DayKey(g_dayDone, nyOff) == day) return;
   if(GlobalVariableCheck(Gv("day")))
     {
      datetime saved = (datetime)GlobalVariableGet(Gv("day"));
      if(saved > 0 && DayKey(saved, nyOff) == day) return;
     }

   datetime t0, tCandleEnd;
   double hi, lo, op, cl;
   if(!OpeningRange(t0, tCandleEnd, hi, lo, op, cl)) return;

   // Fenetre : de la fin de la bougie jusqu'a derniere barre d'ouverture + 120 min,
   // et avant 16:00 NY. Pour 1 minute, derniere barre = 09:30, fin = 11:30.
   datetime lastOpenBar = tCandleEnd - 60;
   datetime deadline = lastOpenBar + InpEntryWindowMin * 60;
   if(gmt > deadline || gmt >= sessionEnd)
     {
      g_dayDone = gmt;
      GlobalVariableSet(Gv("day"), (double)gmt);
      return;
     }

   int shift = ServerShift();
   MqlRates rates[];
   int n = CopyRates(_Symbol, PERIOD_M1, tCandleEnd + shift, TimeCurrent(), rates);
   if(n <= 0) return;

   int broke = 0;
   int firstSide = 0;
   bool reint = false;
   int side = 0;
   datetime sigBar = 0;
   for(int i = 0; i < n; i++)
     {
      datetime barGmt = rates[i].time - shift;
      if(barGmt > deadline || barGmt >= sessionEnd) break;
      double h = rates[i].high;
      double l = rates[i].low;
      double c = rates[i].close;
      bool up = h > hi;
      bool dn = l < lo;
      if(broke == 0)
        {
         if(up && !dn) { broke = 1; firstSide = 1; }
         else if(dn && !up) { broke = -1; firstSide = -1; }
         continue;
        }
      if(!reint)
        {
         if(Reintegrated(h, l, c, hi, lo, broke)) reint = true;
         continue;
        }
      if(up && dn) continue;
      if(InpReintEither)
        {
         if(up) side = 1;
         else if(dn) side = -1;
        }
      else
        {
         if(firstSide > 0 && up) side = 1;
         if(firstSide < 0 && dn) side = -1;
        }
      if(side != 0) { sigBar = rates[i].time; break; }
     }
   if(side == 0) return;
   if(LateClosedBar(sigBar))
     {
      PrintFormat("QueuReplayEdge : signal d'ouverture deja passe a %s avant le demarrage, pas d'entree tardive", TimeToString(sigBar));
      g_dayDone = gmt;
      GlobalVariableSet(Gv("day"), (double)gmt);
      return;
     }

   double level = (side > 0) ? hi : lo;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double spread = ask - bid;
   double entry = (side > 0) ? level + spread : level;
   double sl, tp;
   StopsFromRange(side, hi, lo, entry, sl, tp);
   if(side > 0 && sl >= entry) return;
   if(side < 0 && sl <= entry) return;
   if(SendStop(side, level, sl, tp) || !InpTradeEnabled)
     {
      g_dayDone = gmt;
      GlobalVariableSet(Gv("day"), (double)gmt);
      RememberExit(sessionEnd);
     }
  }

void RunOpenColor()
  {
   datetime gmt = GmtNow();
   int nyOff = NyOffset(gmt);
   datetime sessionEnd = LocalMidnightGmt(gmt, nyOff) + 16 * 3600;
   FlattenIfDue(sessionEnd);
   if(g_stopped || Ours()) return;
   if(HolidayOrWeekend(gmt, nyOff)) return;
   string day = DayKey(gmt, nyOff);
   if(g_dayDone != 0 && DayKey(g_dayDone, nyOff) == day) return;
   if(GlobalVariableCheck(Gv("day")))
     {
      datetime saved = (datetime)GlobalVariableGet(Gv("day"));
      if(saved > 0 && DayKey(saved, nyOff) == day) return;
     }
   datetime t0, tCandleEnd;
   double hi, lo, op, cl;
   if(!OpeningRange(t0, tCandleEnd, hi, lo, op, cl)) return;
   if(gmt >= sessionEnd) return;
   // Doji : pas de trade. Entree a l'open suivant, donc des la fin de la bougie.
   if(cl == op) { g_dayDone = gmt; GlobalVariableSet(Gv("day"), (double)gmt); return; }
   int side = (cl > op) ? 1 : -1;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double entry = (side > 0) ? ask : bid;
   double sl = (side > 0) ? lo : hi;
   double tp = 0.0;
   if(InpTargetR > 0.0) tp = entry + side * InpTargetR * MathAbs(entry - sl);
   if(SendMarket(side, sl, tp) || !InpTradeEnabled)
     {
      g_dayDone = gmt;
      GlobalVariableSet(Gv("day"), (double)gmt);
      RememberExit(sessionEnd);
     }
  }

bool PlaceBreakStop(int side, double level)
  {
   if(!InpTradeEnabled || g_stopped || Ours()) return false;
   double lots = LotsNorm(InpLots);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePoints);
   if(side > 0 && ask >= level) return SendMarket(side, 0.0, 0.0);
   if(side < 0 && bid <= level) return SendMarket(side, 0.0, 0.0);
   bool ok = false;
   if(side > 0)
      ok = trade.BuyStop(lots, NormPrice(level), _Symbol, 0.0, 0.0, ORDER_TIME_GTC, 0, "QRE");
   else
      ok = trade.SellStop(lots, NormPrice(level), _Symbol, 0.0, 0.0, ORDER_TIME_GTC, 0, "QRE");
   if(!ok) Print("QueuReplayEdge stop refuse ", trade.ResultRetcode(), " ", trade.ResultComment());
   return ok;
  }

void ArmDayDone(datetime key)
  {
   g_dayDone = key;
   GlobalVariableSet(Gv("day"), (double)key);
  }

bool DayAlreadyDone(datetime key)
  {
   if(g_dayDone == key) return true;
   if(GlobalVariableCheck(Gv("day")) && (datetime)GlobalVariableGet(Gv("day")) == key) return true;
   return false;
  }

//+------------------------------------------------------------------+
//| Cassure du range des 5 jours disponibles precedents.             |
//| Stops des deux cotes. La premiere execution annule l'autre.      |
//| Sortie a la fin du jour. Pas de stop ajoute : le backtest n'en a pas.|
//+------------------------------------------------------------------+
void RunWeekBreak()
  {
   ManageHold();
   datetime now = InpUtcBars ? GmtNow() : TimeCurrent();
   datetime dayOpen = (now / 86400) * 86400;
   datetime dayEnd = dayOpen + 86400 - 60;
   if(HasPending() && GlobalVariableCheck(Gv("exit")))
     {
      datetime due = (datetime)GlobalVariableGet(Gv("exit"));
      if(due > 0 && now >= due && InpTradeEnabled) CloseOurs();
     }
   if(Ours())
     {
      DeletePendings();
      if(g_holdEnd == 0) RememberHold(dayEnd, 0);
      return;
     }
   if(now >= dayEnd)
     {
      if(HasPending() && InpTradeEnabled) CloseOurs();
      return;
     }
   if(g_stopped || HasPending() || DayAlreadyDone(dayOpen)) return;
   datetime opens[];
   double highs[], lows[], closes[];
   if(!LoadClosedBuckets(1440, 5, opens, highs, lows, closes)) return;
   int m = ArraySize(opens);
   // Le dernier seau clos doit etre avant le jour en cours. Sinon le signal est perime.
   if(opens[m - 1] >= dayOpen) return;
   double hi = highs[m - 5], lo = lows[m - 5];
   for(int i = m - 4; i < m; i++)
     {
      if(highs[i] > hi) hi = highs[i];
      if(lows[i] < lo) lo = lows[i];
     }
   if(hi <= lo) return;
   if(ClosedBreakSince(dayOpen + (InpUtcBars ? ServerShift() : 0), hi, lo))
     {
      Print("QueuReplayEdge : niveau de la semaine deja touche avant le demarrage, pas d'ordre tardif");
      ArmDayDone(dayOpen);
      return;
     }
   bool buy = PlaceBreakStop(1, hi);
   bool sell = false;
   if(!Ours()) sell = PlaceBreakStop(-1, lo);
   if(buy || sell || !InpTradeEnabled)
     {
      ArmDayDone(dayOpen);
      RememberHold(dayEnd, 0);
      RememberExit(dayEnd);
     }
  }

//+------------------------------------------------------------------+
//| NR : la barre close est la plus etroite des N precedentes.       |
//| Cassure pendant la barre suivante, sortie a la fin de cette barre.|
//+------------------------------------------------------------------+
void RunNrBreak()
  {
   ManageHold();
   int minutes = InpNrTfMin > 0 ? InpNrTfMin : 240;
   int nlen = InpNrLen >= 7 ? 7 : 4;
   datetime now = InpUtcBars ? GmtNow() : TimeCurrent();
   int step = minutes * 60;
   datetime barOpen = (now / step) * step;
   datetime barEnd = barOpen + step - 60;
   if(HasPending() && GlobalVariableCheck(Gv("exit")))
     {
      datetime due = (datetime)GlobalVariableGet(Gv("exit"));
      if(due > 0 && now >= due && InpTradeEnabled) CloseOurs();
     }
   if(Ours())
     {
      DeletePendings();
      if(g_holdEnd == 0) RememberHold(barEnd, 0);
      return;
     }
   if(now >= barEnd)
     {
      if(HasPending() && InpTradeEnabled) CloseOurs();
      return;
     }
   if(g_stopped || HasPending() || DayAlreadyDone(barOpen)) return;
   datetime opens[];
   double highs[], lows[], closes[];
   if(!LoadClosedBuckets(minutes, nlen + 1, opens, highs, lows, closes)) return;
   int m = ArraySize(opens);
   if(opens[m - 1] >= barOpen) return;
   double sig = highs[m - 1] - lows[m - 1];
   bool narrow = true;
   for(int i = m - 1 - nlen; i < m - 1; i++)
     {
      if(highs[i] - lows[i] < sig) narrow = false;
     }
   if(!narrow)
     {
      ArmDayDone(barOpen);
      return;
     }
   if(ClosedBreakSince(barOpen + (InpUtcBars ? ServerShift() : 0), highs[m - 1], lows[m - 1]))
     {
      Print("QueuReplayEdge : NR deja casse avant le demarrage, pas d'ordre tardif");
      ArmDayDone(barOpen);
      return;
     }
   bool buy = PlaceBreakStop(1, highs[m - 1]);
   bool sell = false;
   if(!Ours()) sell = PlaceBreakStop(-1, lows[m - 1]);
   if(buy || sell || !InpTradeEnabled)
     {
      ArmDayDone(barOpen);
      RememberHold(barEnd, 0);
      RememberExit(barEnd);
     }
  }


//+------------------------------------------------------------------+
//| Calcul du lot : fixe (InpRiskPct<=0) ou risque % de l'equite.    |
//+------------------------------------------------------------------+
double CalcOrderLots(double slDist)
  {
   if(InpRiskPct <= 0.0 || slDist <= 0.0) return LotsNorm(InpLots);
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq <= 0.0) return LotsNorm(InpLots);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double sp = MathMax(ask - bid, 0.0);
   double tickSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tickVal  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double usdPerUnit = (tickSize > 0.0 && tickVal > 0.0) ? (tickVal / tickSize) : 1.0;
   double denom = (slDist + sp) * usdPerUnit;
   if(denom <= 0.0) return LotsNorm(InpLots);
   double raw = (eq * (InpRiskPct / 100.0)) / denom;
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double cap = (InpMaxLots > 0.0) ? MathMin(InpMaxLots, vmax) : vmax;
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(step <= 0.0) step = 0.01;
   if(raw > cap) raw = cap;
   if(raw < vmin) raw = vmin;
   double n = MathFloor((raw + 1e-9) / step) * step;
   if(n < vmin) n = vmin;
   return NormalizeDouble(n, 2);
  }

bool SendMarketSized(int side, double lots, double sl, double tp)
  {
   if(!InpTradeEnabled)
     {
      PrintFormat("QueuReplayEdge [simulation] market side=%d lots=%.2f sl=%.2f tp=%.2f", side, lots, sl, tp);
      return true;
     }
   trade.SetDeviationInPoints(InpSlippagePoints);
   bool ok = (side > 0)
             ? trade.Buy(lots, _Symbol, 0.0, sl > 0.0 ? NormPrice(sl) : 0.0, tp > 0.0 ? NormPrice(tp) : 0.0, "QRE")
             : trade.Sell(lots, _Symbol, 0.0, sl > 0.0 ? NormPrice(sl) : 0.0, tp > 0.0 ? NormPrice(tp) : 0.0, "QRE");
   if(!ok) Print("QueuReplayEdge ordre market refuse ", trade.ResultRetcode(), " ", trade.ResultComment());
   return ok;
  }

bool SendStopSized(int side, double lots, double level, double sl, double tp)
  {
   if(!InpTradeEnabled)
     {
      PrintFormat("QueuReplayEdge [simulation] stop side=%d lots=%.2f lvl=%.2f sl=%.2f", side, lots, level, sl);
      return true;
     }
   trade.SetDeviationInPoints(InpSlippagePoints);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double lvl = NormPrice(level);
   double nsl = sl > 0.0 ? NormPrice(sl) : 0.0;
   double ntp = tp > 0.0 ? NormPrice(tp) : 0.0;
   bool ok = false;
   if(side > 0)
     {
      if(ask >= lvl) ok = trade.Buy(lots, _Symbol, 0.0, nsl, ntp, "QRE");
      else ok = trade.BuyStop(lots, lvl, _Symbol, nsl, ntp, ORDER_TIME_GTC, 0, "QRE");
     }
   else
     {
      if(bid <= lvl) ok = trade.Sell(lots, _Symbol, 0.0, nsl, ntp, "QRE");
      else ok = trade.SellStop(lots, lvl, _Symbol, nsl, ntp, ORDER_TIME_GTC, 0, "QRE");
     }
   if(!ok) Print("QueuReplayEdge stop refuse ", trade.ResultRetcode(), " ", trade.ResultComment());
   return ok;
  }

void RememberTrail(double trailDist)
  {
   GlobalVariableSet(Gv("trail"), trailDist);
  }

double LoadTrail()
  {
   if(GlobalVariableCheck(Gv("trail"))) return GlobalVariableGet(Gv("trail"));
   return 0.0;
  }

//+------------------------------------------------------------------+
//| Mise a jour du stop suiveur ATR a la cloture de chaque barre tf. |
//+------------------------------------------------------------------+
void UpdateAtrTrail(ENUM_TIMEFRAMES tf)
  {
   if(!InpTradeEnabled || !Ours()) return;
   double trailDist = LoadTrail();
   if(trailDist <= 0.0) return;
   datetime barT = iTime(_Symbol, tf, 1);
   if(barT <= 0) return;
   if(GlobalVariableCheck(Gv("trailbar")) && (datetime)GlobalVariableGet(Gv("trailbar")) == barT) return;
   double h1 = iHigh(_Symbol, tf, 1);
   double l1 = iLow(_Symbol, tf, 1);
   if(h1 <= 0.0 || l1 <= 0.0) return;
   double pt = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      long ptype = PositionGetInteger(POSITION_TYPE);
      double curSl = PositionGetDouble(POSITION_SL);
      double curTp = PositionGetDouble(POSITION_TP);
      if(ptype == POSITION_TYPE_BUY)
        {
         double nsl = NormPrice(h1 - trailDist);
         if(nsl < bid - pt && (curSl <= 0.0 || nsl > curSl + pt))
            trade.PositionModify(ticket, nsl, curTp);
        }
      else if(ptype == POSITION_TYPE_SELL)
        {
         double nsl = NormPrice(l1 + trailDist);
         if(nsl > ask + pt && (curSl <= 0.0 || nsl < curSl - pt))
            trade.PositionModify(ticket, nsl, curTp);
        }
     }
   GlobalVariableSet(Gv("trailbar"), (double)barT);
  }

//+------------------------------------------------------------------+
//| Mode 7 : Cassure du range asiatique BTC (heures serveur PU Prime)|
//| Range InpAsiaStartH..InpAsiaEndH, entree jusqu'a InpAsiaEntryEndH|
//| SL = cote oppose du range, sortie a plat a InpAsiaExitH.         |
//+------------------------------------------------------------------+
void RunAsiaBreak()
  {
   datetime now = TimeCurrent();
   datetime dayOpen = (now / 86400) * 86400;
   MqlDateTime st;
   TimeToStruct(now, st);

   // Sortie a plat des InpAsiaExitH (evite tout swap nocturne)
   if(st.hour >= InpAsiaExitH)
     {
      if((Ours() || HasPending()) && InpTradeEnabled) CloseOurs();
      return;
     }

   if(Ours())
     {
      DeletePendings();
      return;
     }

   // Annuler les ordres en attente apres la fenetre d'entree
   if(st.hour >= InpAsiaEntryEndH)
     {
      if(HasPending() && InpTradeEnabled) DeletePendings();
      return;
     }

   // Jours de semaine seulement (lundi=1 .. vendredi=5)
   if(st.day_of_week == 0 || st.day_of_week == 6) return;
   if(st.hour < InpAsiaEndH) return;
   if(g_stopped || HasPending() || DayAlreadyDone(dayOpen)) return;

   datetime fromSrv = dayOpen + InpAsiaStartH * 3600;
   datetime toSrv   = dayOpen + InpAsiaEndH * 3600 - 1;
   MqlRates rates[];
   int n = CopyRates(_Symbol, PERIOD_M15, fromSrv, toSrv, rates);
   if(n <= 0) return;
   double rHi = rates[0].high, rLo = rates[0].low;
   for(int i = 1; i < n; i++)
     {
      if(rates[i].high > rHi) rHi = rates[i].high;
      if(rates[i].low  < rLo) rLo = rates[i].low;
     }
   double width = rHi - rLo;
   if(width <= 50.0) return;

   // Protection demarrage tardif : si deja casse sur une bougie close, sauter la journee
   if(ClosedBreakSince(dayOpen + InpAsiaEndH * 3600, rHi, rLo))
     {
      Print("QueuReplayEdge [Asia] : range deja casse avant le demarrage, pas d'ordre tardif");
      ArmDayDone(dayOpen);
      return;
     }

   double lots = CalcOrderLots(width);
   bool buy  = SendStopSized(1,  lots, rHi, rLo, 0.0);
   bool sell = false;
   if(!Ours()) sell = SendStopSized(-1, lots, rLo, rHi, 0.0);
   if(buy || sell || !InpTradeEnabled)
      ArmDayDone(dayOpen);
  }

//+------------------------------------------------------------------+
//| Mode 8 : Supertrend D1 BTC avec stop initial et suiveur ATR.     |
//+------------------------------------------------------------------+
void RunSupertrendD1()
  {
   UpdateAtrTrail(PERIOD_D1);

   datetime now = TimeCurrent();
   datetime dayOpen = (now / 86400) * 86400;
   if(g_stopped || DayAlreadyDone(dayOpen)) return;

   // Protection demarrage tardif : entree seulement dans les 15 min suivant l'ouverture D1
   if(now - dayOpen > 900)
     {
      ArmDayDone(dayOpen);
      return;
     }

   int atrN = MathMax(InpStAtrPeriod, 2);
   int need = atrN + 60;
   MqlRates rates[];
   ArraySetAsSeries(rates, false);
   int copied = CopyRates(_Symbol, PERIOD_D1, 1, need, rates); // barres closes uniquement (shift >= 1)
   if(copied < atrN + 5) return;

   double tr[], atr[], fUb[], fLb[];
   int stDir[];
   ArrayResize(tr, copied);
   ArrayResize(atr, copied);
   ArrayResize(fUb, copied);
   ArrayResize(fLb, copied);
   ArrayResize(stDir, copied);

   for(int i = 0; i < copied; i++)
     {
      double prevC = (i > 0) ? rates[i - 1].close : rates[i].close;
      double r1 = rates[i].high - rates[i].low;
      double r2 = MathAbs(rates[i].high - prevC);
      double r3 = MathAbs(rates[i].low  - prevC);
      tr[i] = MathMax(r1, MathMax(r2, r3));
      atr[i] = 0.0;
      fUb[i] = 0.0;
      fLb[i] = 0.0;
      stDir[i] = 0;
     }

   for(int i = atrN - 1; i < copied; i++)
     {
      double sum = 0.0;
      for(int k = i - atrN + 1; k <= i; k++) sum += tr[k];
      atr[i] = sum / (double)atrN;
     }

   for(int i = atrN; i < copied; i++)
     {
      double hl2 = 0.5 * (rates[i].high + rates[i].low);
      double ub = hl2 + InpStMult * atr[i];
      double lb = hl2 - InpStMult * atr[i];
      if(i == atrN)
        {
         fUb[i] = ub;
         fLb[i] = lb;
         stDir[i] = (rates[i].close > ub) ? 1 : -1;
        }
      else
        {
         fUb[i] = (ub < fUb[i - 1] || rates[i - 1].close > fUb[i - 1]) ? ub : fUb[i - 1];
         fLb[i] = (lb > fLb[i - 1] || rates[i - 1].close < fLb[i - 1]) ? lb : fLb[i - 1];
         if(stDir[i - 1] <= 0) stDir[i] = (rates[i].close > fUb[i]) ? 1 : -1;
         else                  stDir[i] = (rates[i].close < fLb[i]) ? -1 : 1;
        }
     }

   int curDir  = stDir[copied - 1];
   int prevDir = stDir[copied - 2];
   double curAtr = atr[copied - 1];

   ArmDayDone(dayOpen);

   if(curDir != prevDir && curDir != 0 && curAtr > 0.0)
     {
      if(Ours() && InpTradeEnabled) CloseOurs();
      double slDist = InpSlAtrMult * curAtr;
      double trailDist = InpTrailAtrMult * curAtr;
      double lots = CalcOrderLots(slDist);
      double refPx = (curDir > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double sl = (curDir > 0) ? (refPx - slDist) : (refPx + slDist);
      if(SendMarketSized(curDir, lots, sl, 0.0))
         RememberTrail(trailDist);
     }
  }

//+------------------------------------------------------------------+
//| Mode 9 : Cassure NR4/NR7 H4 avec stop initial et suiveur ATR.    |
//+------------------------------------------------------------------+
void RunNrTrail()
  {
   UpdateAtrTrail(PERIOD_M15);

   int minutes = (InpNrTfMin > 0) ? InpNrTfMin : 240;
   int nlen = (InpNrLen >= 2) ? InpNrLen : 4;
   datetime now = TimeCurrent();
   int step = minutes * 60;
   datetime barOpen = (now / step) * step;
   datetime barEnd  = barOpen + step - 60;

   // Si en position, annuler l'ordre oppose et laisser le stop suiveur gerer
   if(Ours())
     {
      DeletePendings();
      return;
     }

   // En fin de barre H4, nettoyer les ordres en attente non declenches
   if(now >= barEnd)
     {
      if(HasPending() && InpTradeEnabled) DeletePendings();
      return;
     }

   if(g_stopped || HasPending() || DayAlreadyDone(barOpen)) return;

   ENUM_TIMEFRAMES tf = (minutes == 240) ? PERIOD_H4 : (minutes == 1440 ? PERIOD_D1 : PERIOD_H1);
   int atrN = 14;
   int need = MathMax(nlen, atrN) + 2;
   MqlRates rates[];
   ArraySetAsSeries(rates, false);
   int copied = CopyRates(_Symbol, tf, 1, need, rates); // barres closes uniquement
   if(copied < atrN + 1) return;

   // Verifier que la derniere barre close precede bien la barre courante
   if(rates[copied - 1].time >= barOpen) return;

   double sigRng = rates[copied - 1].high - rates[copied - 1].low;
   if(sigRng <= 0.0)
     {
      ArmDayDone(barOpen);
      return;
     }

   bool narrow = true;
   for(int i = copied - nlen; i < copied - 1; i++)
     {
      if(rates[i].high - rates[i].low < sigRng) narrow = false;
     }
   if(!narrow)
     {
      ArmDayDone(barOpen);
      return;
     }

   // ATR(14) simple des 14 dernieres barres closes
   double trSum = 0.0;
   for(int i = copied - atrN; i < copied; i++)
     {
      double prevC = rates[i - 1].close;
      double r1 = rates[i].high - rates[i].low;
      double r2 = MathAbs(rates[i].high - prevC);
      double r3 = MathAbs(rates[i].low  - prevC);
      trSum += MathMax(r1, MathMax(r2, r3));
     }
   double curAtr = trSum / (double)atrN;
   if(curAtr <= 0.0)
     {
      ArmDayDone(barOpen);
      return;
     }

   double hi = rates[copied - 1].high;
   double lo = rates[copied - 1].low;

   if(ClosedBreakSince(barOpen, hi, lo))
     {
      Print("QueuReplayEdge [NR Trail] : niveau deja casse avant le demarrage, pas d'ordre tardif");
      ArmDayDone(barOpen);
      return;
     }

   double slDist = InpSlAtrMult * curAtr;
   double trailDist = InpTrailAtrMult * curAtr;
   double lots = CalcOrderLots(slDist);

   bool buy  = SendStopSized(1,  lots, hi, hi - slDist, 0.0);
   bool sell = false;
   if(!Ours()) sell = SendStopSized(-1, lots, lo, lo + slDist, 0.0);
   if(buy || sell || !InpTradeEnabled)
     {
      ArmDayDone(barOpen);
      RememberTrail(trailDist);
     }
  }

int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(_Symbol);
   if(GlobalVariableCheck(Gv("stop")) || AccountStopped()) g_stopped = true;
   if(GlobalVariableCheck(Gv("day"))) g_dayDone = (datetime)GlobalVariableGet(Gv("day"));
   RestoreHold();
   g_runStartBar = TimeCurrent() - (datetime)(TimeCurrent() % 60);
   PrintFormat("QueuReplayEdge mode %d magic %d lots %.2f trading %s stop equite %.2f",
               InpMode, (int)InpMagic, InpLots, InpTradeEnabled ? "oui" : "non", InpEquityStopUSD);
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
   else if(InpMode == QRE_WEEKBRK) RunWeekBreak();
   else if(InpMode == QRE_NRBRK) RunNrBreak();
   else if(InpMode == QRE_ASIA_BRK) RunAsiaBreak();
   else if(InpMode == QRE_SUPERTREND) RunSupertrendD1();
   else if(InpMode == QRE_NR_TRAIL) RunNrTrail();
  }
