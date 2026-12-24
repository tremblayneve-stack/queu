//+------------------------------------------------------------------+
//| NasOvernightTrend.mq5                                            |
//| Achat a 23:00 serveur si la veille cloture au-dessus de l EMA50. |
//| Sortie a 16:30 serveur le jour suivant. Stop de catastrophe.     |
//| Mesure PU Prime : PF 1,09 en 2025, 0,81 en 2026. NON RETENU.     |
//| Defaut : signaux seulement.                                      |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#include <Queu/QuantCore.mqh>

input bool   InpTradeEnabled = false;
input ulong  InpMagic        = 20261304;
input double InpRiskPct      = 0.40;
input int    InpEmaLen       = 50;
input double InpStopAtr      = 2.2;
input double InpMaxSpreadPts = 400;

datetime g_last = 0;

int OnInit()
  {
   QuantTrade.SetExpertMagicNumber(InpMagic);
   return(INIT_SUCCEEDED);
  }

void OnTick()
  {
   MqlRates m5[];
   ArraySetAsSeries(m5, false);
   if(CopyRates(_Symbol, PERIOD_M5, 0, 3, m5) < 3) return;
   datetime bar = m5[1].time; // derniere bougie fermee
   if(bar == g_last) return;
   MqlDateTime st;
   TimeToStruct(bar, st);
   // sortie 16:30 serveur
   if(st.hour == 16 && st.min == 30 && QuantHasPosition(InpMagic) && InpTradeEnabled)
     {
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong ticket = PositionGetTicket(i);
         if(PositionGetInteger(POSITION_MAGIC) == (long)InpMagic)
            QuantTrade.PositionClose(ticket);
        }
     }
   // signal sur la bougie 22:55, entree a 23:00
   if(!(st.hour == 22 && st.min == 55)) return;
   g_last = bar;
   if(QuantHasPosition(InpMagic)) return;
   if(!QuantSpreadOK(InpMaxSpreadPts)) return;

   MqlRates d1[];
   ArraySetAsSeries(d1, false);
   int n = CopyRates(_Symbol, PERIOD_D1, 1, InpEmaLen + 5, d1);
   if(n < InpEmaLen + 2) return;
   double c[];
   ArrayResize(c, n);
   for(int i = 0; i < n; i++) c[i] = d1[i].close;
   double e = QuantEMA_OnArray(c, n, InpEmaLen);
   if(d1[n - 1].close < e) return;
   double atr = QuantATR(d1, n - 1, 14);
   if(atr <= 0.0) return;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double sl = ask - InpStopAtr * atr;
   double lots = QuantLots(InpRiskPct, ask, sl);
   if(!InpTradeEnabled)
     {
      Print("NasOvernightTrend SIGNAL ACHAT sl=", sl, " lots_theoriques=", lots);
      return;
     }
   if(lots <= 0.0) return;
   QuantTrade.Buy(lots, _Symbol, ask, sl, 0.0, "NAS_ON");
  }
