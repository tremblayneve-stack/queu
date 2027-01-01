//+------------------------------------------------------------------+
//| BtcRegimeEA.mq5                                                  |
//| Un seul EA, quatre modes exclusifs :                             |
//|  1 bull durable  2 bull harvest  3 bear  4 range  5 routeur      |
//| Le detecteur D1 decide quel mode a le droit d entrer.            |
//| Aucun de ces modes n a passe la confirmation 2026. NON RETENU.   |
//| Defaut : signaux seulement.                                      |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#include <Queu/QuantCore.mqh>

input bool   InpTradeEnabled = false;
input ulong  InpMagic        = 20261310;
input int    InpMode         = 5;      // 1 bull, 2 bull harvest, 3 bear, 4 range, 5 routeur
input double InpRiskPct      = 0.40;   // harvest : monter seulement en connaissance de cause
input double InpTrailAtr     = 3.0;
input double InpMaxSpreadPts = 2500;   // BTC : spread ~1700 points
input double InpObjectifPct  = 0.0;    // >0 : fermer et arreter a +X % (retrait)
input double InpDepotRef     = 0.0;

datetime g_last = 0;
double   g_ref = 0;
bool     g_stop = false;

int OnInit()
  {
   QuantTrade.SetExpertMagicNumber(InpMagic);
   g_ref = (InpDepotRef > 0.0) ? InpDepotRef : AccountInfoDouble(ACCOUNT_BALANCE);
   return(INIT_SUCCEEDED);
  }

void CloseAll()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(PositionGetInteger(POSITION_MAGIC) == (long)InpMagic) QuantTrade.PositionClose(ticket);
     }
  }

void OnTick()
  {
   if(g_stop) return;
   // stop suiveur : ne recule jamais, sur les positions de cet EA
   if(InpTradeEnabled && InpMode != 4)
     {
      for(int p = PositionsTotal() - 1; p >= 0; p--)
        {
         ulong ticket = PositionGetTicket(p);
         if(ticket == 0) continue;
         if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
         if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
         MqlRates rr[];
         ArraySetAsSeries(rr, false);
         if(CopyRates(_Symbol, PERIOD_H4, 1, 20, rr) < 16) continue;
         double atr = QuantATR(rr, ArraySize(rr) - 1, 14);
         if(atr <= 0) continue;
         long type = PositionGetInteger(POSITION_TYPE);
         double sl = PositionGetDouble(POSITION_SL);
         double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
         double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
         if(type == POSITION_TYPE_BUY)
           {
            double nsl = bid - InpTrailAtr * atr;
            if(nsl > sl) QuantTrade.PositionModify(ticket, nsl, PositionGetDouble(POSITION_TP));
           }
         else
           {
            double nsl = ask + InpTrailAtr * atr;
            if(sl == 0.0 || nsl < sl) QuantTrade.PositionModify(ticket, nsl, PositionGetDouble(POSITION_TP));
           }
        }
     }
   if(InpObjectifPct > 0.0 && g_ref > 0.0)
     {
      double eq = AccountInfoDouble(ACCOUNT_EQUITY);
      if(eq >= g_ref * (1.0 + InpObjectifPct / 100.0))
        {
         if(InpTradeEnabled) CloseAll();
         g_stop = true;
         Print("Objectif de retrait atteint. Retirer, puis relancer avec un nouveau depot de reference.");
         return;
        }
     }

   int regime = QuantRegimeBTC();
   int mode = InpMode;
   if(mode == 5)
     {
      if(regime > 0) mode = 1;
      else if(regime < 0) mode = 3;
      else mode = 4;
     }
   if(mode == 1 || mode == 2) { if(regime <= 0) return; }
   if(mode == 3 && regime >= 0) return;
   if(mode == 4 && regime != 0) return;

   ENUM_TIMEFRAMES tf = (mode == 4) ? PERIOD_H1 : PERIOD_H4;
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int need = (mode == 4) ? 40 : 80;
   int n = CopyRates(_Symbol, tf, 1, need, r);
   if(n < need) return;
   if(r[n - 1].time == g_last) return;
   g_last = r[n - 1].time;
   if(QuantHasPosition(InpMagic) || !QuantSpreadOK(InpMaxSpreadPts)) return;

   double c[];
   ArrayResize(c, n);
   for(int i = 0; i < n; i++) c[i] = r[i].close;
   double atr = QuantATR(r, n - 1, 14);
   if(atr <= 0) return;
   int i = n - 1;
   int side = 0;
   double sl = 0;

   if(mode == 1 || mode == 2)
     {
      double e21 = QuantEMA_OnArray(c, n, 21);
      double e55 = QuantEMA_OnArray(c, n, 55);
      double hh = r[i - 20].high;
      for(int k = i - 20; k < i; k++) hh = MathMax(hh, r[k].high);
      bool brk = r[i].close > hh;
      bool pull = r[i].low <= e21 && r[i].close >= e21 && r[i].close > r[i].open;
      if(e21 > e55 && (brk || pull))
        {
         side = 1;
         sl = MathMin(r[i].low, e55) - 0.2 * atr;
         if(r[i].close - sl < 0.6 * atr) sl = r[i].close - 1.6 * atr;
        }
     }
   else if(mode == 3)
     {
      double e21 = QuantEMA_OnArray(c, n, 21);
      double e55 = QuantEMA_OnArray(c, n, 55);
      double ll = r[i - 20].low;
      for(int k = i - 20; k < i; k++) ll = MathMin(ll, r[k].low);
      bool brk = r[i].close < ll;
      bool fail = r[i].high >= e21 && r[i].close <= e21 && r[i].close < r[i].open;
      if(e21 < e55 && (brk || fail))
        {
         side = -1;
         sl = MathMax(r[i].high, e55) + 0.2 * atr;
         if(sl - r[i].close < 0.6 * atr) sl = r[i].close + 1.6 * atr;
        }
     }
   else
     {
      double mean = 0, var = 0;
      for(int k = n - 20; k < n; k++) mean += r[k].close;
      mean /= 20.0;
      for(int k = n - 20; k < n; k++) var += (r[k].close - mean) * (r[k].close - mean);
      double sd = MathSqrt(var / 20.0);
      if(r[i].close < mean - 2.0 * sd && r[i].close > r[i].open) { side = 1; sl = r[i].low - 0.5 * atr; }
      if(r[i].close > mean + 2.0 * sd && r[i].close < r[i].open) { side = -1; sl = r[i].high + 0.5 * atr; }
     }
   if(side == 0) return;
   double risk = InpRiskPct;
   if(mode == 2) risk = MathMax(risk, 2.50);
   double entry = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double lots = QuantLots(risk, entry, sl);
   if(!InpTradeEnabled) { Print("BtcRegimeEA SIGNAL mode=", mode, " side=", side, " regime=", regime); return; }
   if(lots <= 0) return;
   if(side > 0) QuantTrade.Buy(lots, _Symbol, entry, sl, 0.0, "BTC_REG");
   else         QuantTrade.Sell(lots, _Symbol, entry, sl, 0.0, "BTC_REG");
  }
