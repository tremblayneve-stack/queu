//+------------------------------------------------------------------+
//| NasTrendPullback.mq5                                             |
//| Repli H1 vers EMA20 dans le sens EMA50/EMA200, les deux sens.    |
//| Mesure : PF 0,83 en 2025, 0,80 en 2026. NON RETENU.              |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#include <Queu/QuantCore.mqh>

input bool   InpTradeEnabled = false;
input ulong  InpMagic        = 20261302;
input double InpRiskPct      = 0.40;
input double InpRR           = 2.2;
input double InpMaxSpreadPts = 400;

datetime g_last = 0;

int OnInit() { QuantTrade.SetExpertMagicNumber(InpMagic); return(INIT_SUCCEEDED); }

double EmaAt(const MqlRates &r[], int n, int period)
  {
   double c[];
   ArrayResize(c, n);
   for(int i = 0; i < n; i++) c[i] = r[i].close;
   return(QuantEMA_OnArray(c, n, period));
  }

void OnTick()
  {
   MqlRates h1[];
   ArraySetAsSeries(h1, false);
   int n = CopyRates(_Symbol, PERIOD_H1, 1, 260, h1);
   if(n < 220) return;
   if(h1[n - 1].time == g_last) return;
   g_last = h1[n - 1].time;
   if(QuantHasPosition(InpMagic)) return;
   if(!QuantSpreadOK(InpMaxSpreadPts)) return;

   double e20 = EmaAt(h1, n, 20);
   double e50 = EmaAt(h1, n, 50);
   double e200 = EmaAt(h1, n, 200);
   double atr = QuantATR(h1, n - 1, 14);
   int i = n - 1;
   int side = 0;
   if(e50 > e200 && h1[i].close > e200 && h1[i].low <= e20 && h1[i].close >= e20 && h1[i].close > h1[i].open)
      side = 1;
   if(e50 < e200 && h1[i].close < e200 && h1[i].high >= e20 && h1[i].close <= e20 && h1[i].close < h1[i].open)
      side = -1;
   if(side == 0) return;
   double sl;
   if(side > 0)
     {
      sl = h1[i].low;
      for(int k = i - 4; k <= i; k++) sl = MathMin(sl, h1[k].low);
      sl -= 0.15 * atr;
     }
   else
     {
      sl = h1[i].high;
      for(int k = i - 4; k <= i; k++) sl = MathMax(sl, h1[k].high);
      sl += 0.15 * atr;
     }
   double entry = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double tp = entry + side * InpRR * MathAbs(entry - sl);
   double lots = QuantLots(InpRiskPct, entry, sl);
   if(!InpTradeEnabled) { Print("NasTrendPullback SIGNAL ", side); return; }
   if(lots <= 0) return;
   if(side > 0) QuantTrade.Buy(lots, _Symbol, entry, sl, tp, "NAS_PB");
   else         QuantTrade.Sell(lots, _Symbol, entry, sl, tp, "NAS_PB");
  }
