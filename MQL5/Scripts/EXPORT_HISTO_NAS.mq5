//+------------------------------------------------------------------+
//|  EXPORT_HISTO_NAS.mq5                                            |
//|                                                                  |
//|  LECTURE SEULE. Ce script ne passe AUCUN ordre, ne modifie aucune |
//|  position, aucun reglage, aucun graphique. Il lit l historique    |
//|  des transactions du compte et ecrit un CSV dans MQL5\Files.      |
//|                                                                  |
//|  Aucune fonction d envoi d ordre n est appelee ni meme incluse :  |
//|  pas de CTrade, pas d OrderSend, pas de PositionModify.           |
//+------------------------------------------------------------------+
#property script_show_inputs
#property strict

input string   InpSymbole = "NAS100.s";      // symbole a extraire
input long     InpMagic   = 20261210;        // numero magique
input datetime InpDu      = D'2026.12.11 00:00';  // depuis
input string   InpFichier = "nas_fvgle_semaine.csv"; // sort dans MQL5\Files

//+------------------------------------------------------------------+
void OnStart()
  {
   datetime au = TimeCurrent() + 86400;
   if(!HistorySelect(InpDu, au))
     {
      Print("EXPORT : HistorySelect a echoue");
      return;
     }

   int    total = HistoryDealsTotal();
   int    nPos  = 0, nPart = 0, nLignes = 0;
   double sProfit = 0.0;

   // --- 1er passage : recenser les positions touchees ---
   long   pos[];
   ArrayResize(pos, 0);
   for(int i = 0; i < total; i++)
     {
      ulong t = HistoryDealGetTicket(i);
      if(t == 0) continue;
      if(HistoryDealGetString(t, DEAL_SYMBOL) != InpSymbole) continue;
      if(HistoryDealGetInteger(t, DEAL_MAGIC) != InpMagic)   continue;
      long p = HistoryDealGetInteger(t, DEAL_POSITION_ID);
      bool vu = false;
      for(int k = 0; k < ArraySize(pos); k++)
         if(pos[k] == p) { vu = true; break; }
      if(!vu) { ArrayResize(pos, ArraySize(pos) + 1); pos[ArraySize(pos) - 1] = p; }
     }

   int h = FileOpen(InpFichier, FILE_WRITE | FILE_TXT | FILE_ANSI);
   if(h == INVALID_HANDLE)
     {
      PrintFormat("EXPORT : impossible d ecrire %s (erreur %d)", InpFichier, GetLastError());
      return;
     }
   FileWriteString(h, "ouverture;fermeture;sens;lot;prix_entree;stop_initial;prix_sortie;profit_usd\r\n");

   // --- 2e passage : une ligne par position FERMEE ---
   for(int k = 0; k < ArraySize(pos); k++)
     {
      datetime tIn = 0, tOut = 0;
      double   volIn = 0.0, pxIn = 0.0, slIn = 0.0;
      double   volOut = 0.0, pxOutPond = 0.0, profit = 0.0;
      string   sens = "";
      int      sorties = 0;

      for(int i = 0; i < total; i++)
        {
         ulong t = HistoryDealGetTicket(i);
         if(t == 0) continue;
         if(HistoryDealGetInteger(t, DEAL_POSITION_ID) != pos[k]) continue;
         if(HistoryDealGetString(t, DEAL_SYMBOL) != InpSymbole)   continue;

         long entree = HistoryDealGetInteger(t, DEAL_ENTRY);
         double v  = HistoryDealGetDouble(t, DEAL_VOLUME);
         double px = HistoryDealGetDouble(t, DEAL_PRICE);

         if(entree == DEAL_ENTRY_IN)
           {
            tIn   = (datetime)HistoryDealGetInteger(t, DEAL_TIME);
            volIn = v;
            pxIn  = px;
            slIn  = HistoryDealGetDouble(t, DEAL_SL);
            sens  = (HistoryDealGetInteger(t, DEAL_TYPE) == DEAL_TYPE_BUY) ? "achat" : "vente";
            // le stop du deal peut etre 0 : on retombe sur celui de l ORDRE
            if(slIn == 0.0)
              {
               ulong o = (ulong)HistoryDealGetInteger(t, DEAL_ORDER);
               if(HistoryOrderSelect(o)) slIn = HistoryOrderGetDouble(o, ORDER_SL);
              }
           }
         else if(entree == DEAL_ENTRY_OUT || entree == DEAL_ENTRY_OUT_BY)
           {
            tOut       = (datetime)HistoryDealGetInteger(t, DEAL_TIME);
            volOut    += v;
            pxOutPond += px * v;
            profit    += HistoryDealGetDouble(t, DEAL_PROFIT)
                       + HistoryDealGetDouble(t, DEAL_SWAP)
                       + HistoryDealGetDouble(t, DEAL_COMMISSION);
            sorties++;
           }
        }

      if(tIn == 0 || tOut == 0 || volOut <= 0.0) continue;   // encore ouverte
      nPos++;
      if(sorties > 1) nPart++;
      sProfit += profit;
      nLignes++;

      FileWriteString(h, StringFormat("%s;%s;%s;%.2f;%.2f;%.2f;%.2f;%.2f\r\n",
         TimeToString(tIn,  TIME_DATE | TIME_SECONDS),
         TimeToString(tOut, TIME_DATE | TIME_SECONDS),
         sens, volIn, pxIn, slIn, pxOutPond / volOut, profit));
     }

   FileClose(h);
   PrintFormat("EXPORT TERMINE : %d position(s) fermee(s), dont %d sortie(s) en plusieurs fois.",
               nPos, nPart);
   PrintFormat("EXPORT : profit total %.2f %s -- fichier MQL5\\Files\\%s (%d ligne(s))",
               sProfit, AccountInfoString(ACCOUNT_CURRENCY), InpFichier, nLignes);
  }
//+------------------------------------------------------------------+
