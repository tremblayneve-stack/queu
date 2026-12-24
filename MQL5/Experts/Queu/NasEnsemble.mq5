//+------------------------------------------------------------------+
//| NasEnsemble.mq5                                                  |
//| Routeur : repli si tendance, fade Bollinger en session sinon.    |
//| Coupe-circuit : perte du jour et drawdown geres par le risque.   |
//| Mesure : PF 0,45 en 2025, 1,49 en 2026. NON RETENU (instable).   |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#include <Queu/QuantCore.mqh>

input bool   InpTradeEnabled = false;
input ulong  InpMagic        = 20261303;
input double InpRiskPct      = 0.35;
input double InpMaxSpreadPts = 400;
input double InpMaxDailyLossPct = 1.2;

datetime g_last = 0;
double   g_day_start_balance = 0;
int      g_day = -1;

int OnInit() { QuantTrade.SetExpertMagicNumber(InpMagic); return(INIT_SUCCEEDED); }

void OnTick()
  {
   MqlDateTime now;
   TimeToStruct(TimeCurrent(), now);
   if(now.day != g_day) { g_day = now.day; g_day_start_balance = AccountInfoDouble(ACCOUNT_BALANCE); }
   double dd_day = 0.0;
   if(g_day_start_balance > 0)
      dd_day = 100.0 * (g_day_start_balance - AccountInfoDouble(ACCOUNT_EQUITY)) / g_day_start_balance;
   if(dd_day >= InpMaxDailyLossPct) return;

   MqlRates h1[];
   ArraySetAsSeries(h1, false);
   int n = CopyRates(_Symbol, PERIOD_H1, 1, 260, h1);
   if(n < 220) return;
   if(h1[n - 1].time == g_last) return;
   g_last = h1[n - 1].time;
   if(QuantHasPosition(InpMagic) || !QuantSpreadOK(InpMaxSpreadPts)) return;

   // Le banc Python porte la logique complete (ADX, efficience, fade).
   // Cet EA reprend le meme routeur de facon lisible : EMA50/EMA200 pour le sens,
   // et fade des bandes seulement entre 16:30 et 23:00 serveur.
   double c[];
   ArrayResize(c, n);
   for(int i = 0; i < n; i++) c[i] = h1[i].close;
   double e20 = QuantEMA_OnArray(c, n, 20);
   double e50 = QuantEMA_OnArray(c, n, 50);
   double e200 = QuantEMA_OnArray(c, n, 200);
   double atr = QuantATR(h1, n - 1, 14);
   int i = n - 1;
   int side = 0;
   double sl = 0, tp = 0;
   bool trend = MathAbs(e50 - e200) > 0.15 * atr;
   if(trend)
     {
      if(e50 > e200 && h1[i].low <= e20 && h1[i].close > e20 && h1[i].close > h1[i].open) side = 1;
      if(e50 < e200 && h1[i].high >= e20 && h1[i].close < e20 && h1[i].close < h1[i].open) side = -1;
      if(side != 0)
        {
         sl = (side > 0) ? h1[i].low - 0.2 * atr : h1[i].high + 0.2 * atr;
         tp = h1[i].close + side * 2.2 * MathAbs(h1[i].close - sl);
        }
     }
   else if(now.hour >= 16 && now.hour < 23)
     {
      double mean = 0, var = 0;
      for(int k = n - 20; k < n; k++) mean += h1[k].close;
      mean /= 20.0;
      for(int k = n - 20; k < n; k++) var += (h1[k].close - mean) * (h1[k].close - mean);
      double sd = MathSqrt(var / 20.0);
      if(h1[i].close < mean - 2.0 * sd && h1[i].close > h1[i].open) { side = 1; sl = h1[i].low - 0.4 * atr; tp = mean; }
      if(h1[i].close > mean + 2.0 * sd && h1[i].close < h1[i].open) { side = -1; sl = h1[i].high + 0.4 * atr; tp = mean; }
     }
   if(side == 0) return;
   double entry = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double lots = QuantLots(InpRiskPct, entry, sl);
   if(!InpTradeEnabled) { Print("NasEnsemble SIGNAL ", side); return; }
   if(lots <= 0) return;
   if(side > 0) QuantTrade.Buy(lots, _Symbol, entry, sl, tp, "NAS_ENS");
   else         QuantTrade.Sell(lots, _Symbol, entry, sl, tp, "NAS_ENS");
  }
