//+------------------------------------------------------------------+
//| NasOrbRegime.mq5                                                 |
//| Cassure du range 16:30-17:00 serveur, filtre de largeur / ATR.    |
//| Une entree par jour, sortie a 23:00 serveur.                     |
//| Mesure : PF 1,56 en 2025 (20 trades), 0,63 en 2026. NON RETENU.  |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#include <Queu/QuantCore.mqh>

input bool   InpTradeEnabled = false;
input ulong  InpMagic        = 20261301;
input double InpRiskPct      = 0.40;
input int    InpOrMinutes    = 30;
input double InpTpR          = 1.8;
input double InpMinOrAtr     = 0.25;
input double InpMaxOrAtr     = 1.15;
input double InpMaxSpreadPts = 400;

datetime g_day = 0;
double   g_orh = 0, g_orl = 0;
bool     g_traded = false;

int OnInit() { QuantTrade.SetExpertMagicNumber(InpMagic); return(INIT_SUCCEEDED); }

void OnTick()
  {
   MqlRates r[];
   ArraySetAsSeries(r, false);
   if(CopyRates(_Symbol, PERIOD_M5, 0, 4, r) < 4) return;
   MqlDateTime st;
   TimeToStruct(r[1].time, st);
   datetime day = r[1].time - (r[1].time % 86400);
   if(day != g_day) { g_day = day; g_orh = 0; g_orl = 0; g_traded = false; }

   int tod = st.hour * 60 + st.min;
   if(tod >= 16 * 60 + 30 && tod < 16 * 60 + 30 + InpOrMinutes)
     {
      if(g_orh == 0) { g_orh = r[1].high; g_orl = r[1].low; }
      else { g_orh = MathMax(g_orh, r[1].high); g_orl = MathMin(g_orl, r[1].low); }
      return;
     }
   if(st.hour >= 23 && QuantHasPosition(InpMagic) && InpTradeEnabled)
     {
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong ticket = PositionGetTicket(i);
         if(PositionGetInteger(POSITION_MAGIC) == (long)InpMagic) QuantTrade.PositionClose(ticket);
        }
     }
   if(g_traded || g_orh <= 0 || tod < 16 * 60 + 30 + InpOrMinutes || tod >= 21 * 60 + 30) return;
   if(QuantHasPosition(InpMagic)) return;
   if(!QuantSpreadOK(InpMaxSpreadPts)) return;

   MqlRates h1[];
   ArraySetAsSeries(h1, false);
   int n = CopyRates(_Symbol, PERIOD_H1, 1, 20, h1);
   if(n < 16) return;
   double atr = QuantATR(h1, n - 1, 14);
   double width = g_orh - g_orl;
   if(atr <= 0 || width < InpMinOrAtr * atr || width > InpMaxOrAtr * atr) return;

   int side = 0;
   if(r[1].close > g_orh) side = 1;
   else if(r[1].close < g_orl) side = -1;
   if(side == 0) return;
   g_traded = true;
   double entry = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double sl = (side > 0) ? g_orl : g_orh;
   double tp = entry + side * InpTpR * MathAbs(entry - sl);
   double lots = QuantLots(InpRiskPct, entry, sl);
   if(!InpTradeEnabled) { Print("NasOrbRegime SIGNAL ", side); return; }
   if(lots <= 0) return;
   if(side > 0) QuantTrade.Buy(lots, _Symbol, entry, sl, tp, "NAS_ORB");
   else         QuantTrade.Sell(lots, _Symbol, entry, sl, tp, "NAS_ORB");
  }
