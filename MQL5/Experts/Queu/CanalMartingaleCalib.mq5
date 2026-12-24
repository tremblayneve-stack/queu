//+------------------------------------------------------------------+
//| CanalMartingaleCalib.mq5                                         |
//| Canal calcule sur bougies FERMEES seulement.                     |
//| Renforts plafonnes, ecart mini > spread, arret a l'objectif      |
//| ou a la ruine. Signaux seulement par defaut.                     |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#include <Trade/Trade.mqh>

input bool   InpTradeEnabled   = false;
input ulong  InpMagic          = 20261330;
input int    InpCanalTF        = 30;     // minutes
input int    InpCanalPeriode   = 34;
input int    InpCanalType      = 1;      // 0 linreg, 1 donchian, 2 keltner
input int    InpEntree         = 0;      // 0 touche, 1 reclaim, 2 cassure
input int    InpSortie         = 0;      // 0 mediane, 1 bande opposee
input double InpLotBase        = 0.01;
input double InpLotMult        = 1.0;
input int    InpMaxLayers      = 1;
input double InpSpacingAtr     = 1.0;
input double InpSpacingDollar  = 0.0;    // >0 : ecart fixe en prix, prioritaire sur l'ATR
input double InpStepMult       = 1.0;    // 1 = ecart constant ; 1.5 ou 2 = ecart qui grandit a chaque couche
input double InpMaxSpreadPts   = 2200;
input double InpDepotRef       = 500.0;
input double InpObjectifPct    = 50.0;
input double InpRuinePct       = 50.0;
input bool   InpRegimeGate     = false;

CTrade g_trade;
bool   g_stop = false;
double g_ref = 0;

int OnInit()
  {
   g_trade.SetExpertMagicNumber(InpMagic);
   g_ref = (InpDepotRef > 0.0) ? InpDepotRef : AccountInfoDouble(ACCOUNT_BALANCE);
   return(INIT_SUCCEEDED);
  }

int CountSide(int side)
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      long typ = PositionGetInteger(POSITION_TYPE);
      if(side > 0 && typ == POSITION_TYPE_BUY) n++;
      if(side < 0 && typ == POSITION_TYPE_SELL) n++;
     }
   return(n);
  }

void CloseAll()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic)
         g_trade.PositionClose(t);
     }
  }

bool Guard()
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(g_ref > 0.0 && InpObjectifPct > 0.0 && eq >= g_ref * (1.0 + InpObjectifPct / 100.0))
     { if(InpTradeEnabled) CloseAll(); g_stop = true; Print("Objectif atteint, robot arrete"); return(true); }
   if(g_ref > 0.0 && InpRuinePct > 0.0 && eq <= g_ref * (1.0 - InpRuinePct / 100.0))
     { if(InpTradeEnabled) CloseAll(); g_stop = true; Print("Limite de ruine atteinte, robot arrete"); return(true); }
   return(false);
  }

bool Channel(double &mid, double &up, double &dn, double &atr)
  {
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int need = InpCanalPeriode + 20;
   ENUM_TIMEFRAMES tf = PERIOD_M30;
   if(InpCanalTF == 5) tf = PERIOD_M5;
   if(InpCanalTF == 15) tf = PERIOD_M15;
   if(InpCanalTF == 60) tf = PERIOD_H1;
   if(InpCanalTF == 240) tf = PERIOD_H4;
   int n = CopyRates(_Symbol, tf, 1, need, r); // bougies fermees seulement
   if(n < InpCanalPeriode + 2) return(false);
   int i0 = n - InpCanalPeriode;
   double hh = r[i0].high, ll = r[i0].low, sum = 0;
   for(int i = i0; i < n; i++) { hh = MathMax(hh, r[i].high); ll = MathMin(ll, r[i].low); sum += r[i].close; }
   atr = 0;
   for(int i = n - 14; i < n; i++)
      atr += MathMax(r[i].high - r[i].low, MathAbs(r[i].close - r[i - 1].close));
   atr /= 14.0;
   if(InpCanalType == 1)
     { up = hh; dn = ll; mid = 0.5 * (hh + ll); return(true); }
   mid = sum / InpCanalPeriode;
   double var = 0;
   for(int i = i0; i < n; i++) var += (r[i].close - mid) * (r[i].close - mid);
   double sd = MathSqrt(var / InpCanalPeriode);
   up = mid + 2.0 * sd;
   dn = mid - 2.0 * sd;
   return(atr > 0.0);
  }

void OnTick()
  {
   if(g_stop) return;
   if(Guard()) return;
   double pt = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   double spr = (SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID)) / pt;
   if(spr > InpMaxSpreadPts) return;
   double mid, up, dn, atr;
   if(!Channel(mid, up, dn, atr)) return;
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   int nb = CountSide(1), ns = CountSide(-1);
   if(nb + ns > 0)
     {
      int layers = nb + ns;
      double base = (InpSpacingDollar > 0.0) ? InpSpacingDollar : InpSpacingAtr * atr;
      double gap = base * MathPow(InpStepMult, MathMax(0, layers - 1));
      double sprice = ask - bid;
      if(gap < 2.0 * sprice) gap = 2.0 * sprice;
      if(InpTradeEnabled && layers < InpMaxLayers)
        {
         double last = 0;
         datetime last_t = 0;
         for(int i = PositionsTotal() - 1; i >= 0; i--)
           {
            ulong tk = PositionGetTicket(i);
            if(tk == 0 || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
            datetime ot = (datetime)PositionGetInteger(POSITION_TIME);
            if(ot >= last_t) { last_t = ot; last = PositionGetDouble(POSITION_PRICE_OPEN); }
           }
         double lot = InpLotBase * MathPow(InpLotMult, layers);
         lot = MathFloor(lot / 0.01 + 1e-9) * 0.01;
         if(lot < 0.01) lot = 0.01;
         if(nb > 0 && bid <= last - gap) g_trade.Buy(lot, _Symbol, ask, 0, 0, "CMC");
         if(ns > 0 && ask >= last + gap) g_trade.Sell(lot, _Symbol, bid, 0, 0, "CMC");
        }
      double target_buy = (InpSortie == 0) ? mid : up;
      double target_sell = (InpSortie == 0) ? mid : dn;
      if(nb > 0 && bid >= target_buy && InpTradeEnabled) CloseAll();
      if(ns > 0 && ask <= target_sell && InpTradeEnabled) CloseAll();
      return;
     }
   int side = 0;
   if(InpEntree == 2)
     {
      if(bid > up) side = 1;
      if(bid < dn) side = -1;
     }
   else
     {
      if(bid <= dn) side = 1;
      if(ask >= up) side = -1;
     }
   if(side == 0) return;
   if(!InpTradeEnabled) { Print("CanalMartingaleCalib SIGNAL ", side); return; }
   double lot = InpLotBase;
   if(side > 0) g_trade.Buy(lot, _Symbol, ask, 0, 0, "CMC");
   else         g_trade.Sell(lot, _Symbol, bid, 0, 0, "CMC");
  }
