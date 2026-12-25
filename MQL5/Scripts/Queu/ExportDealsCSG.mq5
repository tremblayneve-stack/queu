//+------------------------------------------------------------------+
//|                                              ExportDealsCSG.mq5  |
//|  Exporte l'historique REEL des transactions du compte en CSV,    |
//|  pour retrouver les SL panier de la grille (tools/csg_sl_reels.py)|
//|                                                                  |
//|  LECTURE SEULE : ce script ne trade pas et ne modifie rien.      |
//|  Fichier ecrit : MQL5\Files\deals_csg.csv (dossier du terminal). |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#property script_show_inputs

input int    InpJours   = 180;          // profondeur d'historique, en jours
input string InpFichier = "deals_csg.csv";

void OnStart()
  {
   datetime fin = TimeCurrent() + 86400, debut = fin - (datetime)InpJours * 86400;
   if(!HistorySelect(debut, fin)) { Print("HistorySelect impossible"); return; }
   int h = FileOpen(InpFichier, FILE_WRITE | FILE_CSV | FILE_ANSI, ';');
   if(h == INVALID_HANDLE) { Print("ouverture impossible : ", InpFichier); return; }
   FileWrite(h, "time", "ticket", "position", "magic", "symbol", "type", "entry",
             "volume", "price", "profit", "commission", "swap", "comment");
   int n = HistoryDealsTotal(), ecrits = 0;
   for(int i = 0; i < n; i++)
     {
      ulong t = HistoryDealGetTicket(i);
      if(t == 0) continue;
      long typ = HistoryDealGetInteger(t, DEAL_TYPE);
      if(typ != DEAL_TYPE_BUY && typ != DEAL_TYPE_SELL) continue;   // pas les depots
      FileWrite(h,
                TimeToString((datetime)HistoryDealGetInteger(t, DEAL_TIME), TIME_DATE | TIME_SECONDS),
                (long)t,
                HistoryDealGetInteger(t, DEAL_POSITION_ID),
                HistoryDealGetInteger(t, DEAL_MAGIC),
                HistoryDealGetString(t, DEAL_SYMBOL),
                typ == DEAL_TYPE_BUY ? "buy" : "sell",
                HistoryDealGetInteger(t, DEAL_ENTRY) == DEAL_ENTRY_IN ? "in" : "out",
                DoubleToString(HistoryDealGetDouble(t, DEAL_VOLUME), 2),
                DoubleToString(HistoryDealGetDouble(t, DEAL_PRICE), 5),
                DoubleToString(HistoryDealGetDouble(t, DEAL_PROFIT), 2),
                DoubleToString(HistoryDealGetDouble(t, DEAL_COMMISSION), 2),
                DoubleToString(HistoryDealGetDouble(t, DEAL_SWAP), 2),
                HistoryDealGetString(t, DEAL_COMMENT));
      ecrits++;
     }
   FileClose(h);
   PrintFormat("ExportDealsCSG : %d transactions ecrites dans MQL5\\Files\\%s", ecrits, InpFichier);
  }
