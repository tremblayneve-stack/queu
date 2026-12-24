//+------------------------------------------------------------------+
//| QuantGuards.mqh - gardes compte, sans changer le signal           |
//| Tous les seuils a 0 = garde eteinte, comportement d'origine.      |
//+------------------------------------------------------------------+
#ifndef QUEU_QUANT_GUARDS_MQH
#define QUEU_QUANT_GUARDS_MQH

double QgDayStartEquity = 0.0;
int    QgDay = -1;
double QgPeakEquity = 0.0;

void QgResetIfRequested(bool repartir, string pref)
  {
   if(!repartir) return;
   GlobalVariableDel(pref + "arrete");
   GlobalVariableDel(pref + "ref");
  }

bool QgSpreadOK(double max_points)
  {
   if(max_points <= 0.0) return(true);
   double pt = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   if(pt <= 0.0) return(false);
   double spr = (SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID)) / pt;
   return(spr <= max_points);
  }

bool QgOvernightBlocked(bool allow_overnight, int flatten_hour)
  {
   if(allow_overnight) return(false);
   MqlDateTime st;
   TimeToStruct(TimeCurrent(), st);
   return(st.hour >= flatten_hour);
  }

// Rend true si le robot doit s'arreter. Ferme la position si trading actif.
bool QgCompteStop(bool trade_on, double ref, double objectif_pct, double ruine_pct,
                  double daily_pct, double total_pct, ulong magic, bool &arrete, string pref)
  {
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(QgPeakEquity <= 0.0) QgPeakEquity = eq;
   if(eq > QgPeakEquity) QgPeakEquity = eq;
   MqlDateTime st;
   TimeToStruct(TimeCurrent(), st);
   if(st.day != QgDay)
     {
      QgDay = st.day;
      QgDayStartEquity = eq;
     }
   bool stop = false;
   string why = "";
   if(ref > 0.0 && objectif_pct > 0.0 && eq >= ref * (1.0 + objectif_pct / 100.0))
     { stop = true; why = "objectif"; }
   if(ref > 0.0 && ruine_pct > 0.0 && eq <= ref * (1.0 - ruine_pct / 100.0))
     { stop = true; why = "ruine"; }
   if(daily_pct > 0.0 && QgDayStartEquity > 0.0 &&
      100.0 * (QgDayStartEquity - eq) / QgDayStartEquity >= daily_pct)
     { stop = true; why = "perte du jour"; }
   if(total_pct > 0.0 && QgPeakEquity > 0.0 &&
      100.0 * (QgPeakEquity - eq) / QgPeakEquity >= total_pct)
     { stop = true; why = "drawdown total"; }
   if(!stop) return(false);
   if(trade_on)
     {
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong ticket = PositionGetTicket(i);
         if(ticket == 0) continue;
         if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == magic)
           {
            CTrade tr;
            tr.PositionClose(ticket);
           }
        }
     }
   arrete = true;
   GlobalVariableSet(pref + "arrete", 1.0);
   PrintFormat("GARDE COMPTE : arret (%s). Equite %.2f. Retirer ou remettre a plat, puis InpRepartir=true.", why, eq);
   return(true);
  }

#endif
