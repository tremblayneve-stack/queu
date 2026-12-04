//+------------------------------------------------------------------+
//|  DIAG_SWAP_JOURS : QUELS jours le courtier facture-t-il le swap ?|
//|                                                                  |
//|  Le compte des nuits de portage decide du coût en R des sorties   |
//|  longues (H1, H4). Deux conventions existent :                   |
//|    A. une charge par minuit, triple le vendredi -> 9 par semaine  |
//|    B. le triple du vendredi couvre le week-end  -> 7 par semaine  |
//|  BTC trade 26,7 % de ses bougies le week-end : la question n est  |
//|  donc pas theorique.                                             |
//|                                                                  |
//|  Au lieu de choisir, on mesure : une seule position ouverte au    |
//|  debut, gardee dix jours, et on imprime le swap cumule a chaque   |
//|  changement de jour. La difference d un jour au suivant EST la    |
//|  charge de ce jour-la.                                           |
//+------------------------------------------------------------------+
#property strict
#include <Trade\Trade.mqh>

input double InpLot = 0.01;      // lot (petit : seul le signe et le rapport comptent)

CTrade   trade;
bool     ouvert   = false;
int      jourVu   = -1;
double   swapVu   = 0.0;
string   jours[]  = {"dimanche","lundi","mardi","mercredi","jeudi","vendredi","samedi"};

int OnInit()
  {
   trade.SetExpertMagicNumber(777001);
   Print("SWAPJ === quels jours le swap est-il facture ? ===");
   PrintFormat("SWAPJ symbole=%s  lot=%.2f  swap_long=%.4f  swap_court=%.4f  mode=%d  triple=%d",
               _Symbol, InpLot,
               SymbolInfoDouble(_Symbol, SYMBOL_SWAP_LONG),
               SymbolInfoDouble(_Symbol, SYMBOL_SWAP_SHORT),
               (int)SymbolInfoInteger(_Symbol, SYMBOL_SWAP_MODE),
               (int)SymbolInfoInteger(_Symbol, SYMBOL_SWAP_ROLLOVER3DAYS));
   return(INIT_SUCCEEDED);
  }

void OnTick()
  {
   if(!ouvert)
     {
      if(!trade.Buy(InpLot, _Symbol, 0.0, 0.0, 0.0, "diag swap"))
        {
         PrintFormat("SWAPJ ECHEC a l ouverture : %d %s",
                     trade.ResultRetcode(), trade.ResultRetcodeDescription());
         ExpertRemove();
         return;
        }
      ouvert = true;
      MqlDateTime t; TimeToStruct(TimeCurrent(), t);
      PrintFormat("SWAPJ ouverture le %s %s", jours[t.day_of_week],
                  TimeToString(TimeCurrent(), TIME_DATE|TIME_MINUTES));
      jourVu = t.day;
      return;
     }

   MqlDateTime t; TimeToStruct(TimeCurrent(), t);
   if(t.day == jourVu) return;
   jourVu = t.day;

   if(!PositionSelect(_Symbol)) { ExpertRemove(); return; }
   double sw = PositionGetDouble(POSITION_SWAP);
   PrintFormat("SWAPJ %-9s %s  swap cumule %10.4f  charge du jour %10.4f",
               jours[t.day_of_week],
               TimeToString(TimeCurrent(), TIME_DATE),
               sw, sw - swapVu);
   swapVu = sw;
  }

void OnDeinit(const int reason)
  {
   Print("SWAPJ === fin ===");
  }
