//+------------------------------------------------------------------+
//| QuantCore.mqh - primitives communes des EA de la refonte 2026    |
//| Commentaires sans accents. Aucun ordre si InpTradeEnabled=false. |
//+------------------------------------------------------------------+
#ifndef QUEU_QUANT_CORE_MQH
#define QUEU_QUANT_CORE_MQH

#include <Trade/Trade.mqh>

CTrade QuantTrade;

double QuantEMA_OnArray(const double &close[], int n, int period)
  {
   if(n < period || period <= 1) return(0.0);
   double k = 2.0 / (period + 1.0);
   double e = close[0];
   for(int i = 1; i < n; i++)
      e = e + k * (close[i] - e);
   return(e);
  }

double QuantATR(const MqlRates &r[], int i, int len)
  {
   if(i - len < 0) return(0.0);
   double s = 0.0;
   for(int j = i - len + 1; j <= i; j++)
     {
      double pc = r[j - 1].close;
      double tr = MathMax(r[j].high - r[j].low,
                   MathMax(MathAbs(r[j].high - pc), MathAbs(r[j].low - pc)));
      s += tr;
     }
   return(s / len);
  }

// Regime BTC sur D1 FERME : +1 haussier, -1 baissier, 0 range.
// Haussier : close > EMA200, EMA50 > EMA200, rendement 60 jours > +8 %.
// Baissier : l'inverse avec rendement 60 jours < -8 %.
int QuantRegimeBTC()
  {
   MqlRates d[];
   ArraySetAsSeries(d, false);
   int n = CopyRates(_Symbol, PERIOD_D1, 1, 260, d);
   if(n < 210) return(0);
   double c[];
   ArrayResize(c, n);
   for(int i = 0; i < n; i++) c[i] = d[i].close;
   double e50 = QuantEMA_OnArray(c, n, 50);
   double e200 = QuantEMA_OnArray(c, n, 200);
   double ret60 = c[n - 1] / c[n - 61] - 1.0;
   if(c[n - 1] > e200 && e50 > e200 && ret60 > 0.08) return(1);
   if(c[n - 1] < e200 && e50 < e200 && ret60 < -0.08) return(-1);
   return(0);
  }

bool QuantSpreadOK(double max_points)
  {
   double pt = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   if(pt <= 0.0) return(false);
   double spr = (SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID)) / pt;
   return(spr <= max_points);
  }

double QuantLots(double risk_pct, double entry, double sl)
  {
   double dist = MathAbs(entry - sl);
   if(dist <= 0.0) return(0.0);
   double tick_val = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tick_size = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tick_val <= 0.0 || tick_size <= 0.0) return(0.0);
   double risk_money = AccountInfoDouble(ACCOUNT_BALANCE) * risk_pct / 100.0;
   double loss_per_lot = dist / tick_size * tick_val;
   if(loss_per_lot <= 0.0) return(0.0);
   double lots = risk_money / loss_per_lot;
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0.0) step = 0.01;
   lots = MathFloor(lots / step) * step;
   if(lots < vmin) return(0.0); // refus plutot que depasser le risque
   if(lots > vmax) lots = vmax;
   return(lots);
  }

bool QuantHasPosition(ulong magic)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == magic)
         return(true);
     }
   return(false);
  }

#endif
