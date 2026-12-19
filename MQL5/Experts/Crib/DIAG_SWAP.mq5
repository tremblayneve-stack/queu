//+------------------------------------------------------------------+
//|  DIAG_SWAP : lire les parametres de swap du courtier, et rien    |
//|  d autre. Aucun ordre n est envoye : OnTick est vide.            |
//|                                                                  |
//|  Le swap est le seul poste de coût du depot qui n a jamais ete    |
//|  mesure. Il ne compte pas en M5 (les positions durent 2 heures)   |
//|  mais devient reel en H1 et H4, ou elles passent la nuit.         |
//|  On lit donc les valeurs du serveur au lieu de les estimer.       |
//+------------------------------------------------------------------+
#property strict

string MODE_SWAP(long m)
  {
   switch((int)m)
     {
      case 0: return "DESACTIVE";
      case 1: return "POINTS";
      case 2: return "devise du symbole";
      case 3: return "devise de marge";
      case 4: return "devise du depot";
      case 5: return "interet annuel, prix courant (%)";
      case 6: return "interet annuel, prix d ouverture (%)";
      case 7: return "reouverture au prix courant";
      case 8: return "reouverture au bid";
     }
   return "inconnu(" + IntegerToString(m) + ")";
  }

void Lire(const string s)
  {
   if(!SymbolSelect(s, true))
     {
      PrintFormat("SWAP %-12s INDISPONIBLE (pas dans la liste des symboles)", s);
      return;
     }
   double sl    = SymbolInfoDouble(s, SYMBOL_SWAP_LONG);
   double ss    = SymbolInfoDouble(s, SYMBOL_SWAP_SHORT);
   long   mode  = SymbolInfoInteger(s, SYMBOL_SWAP_MODE);
   long   j3    = SymbolInfoInteger(s, SYMBOL_SWAP_ROLLOVER3DAYS);
   double point = SymbolInfoDouble(s, SYMBOL_POINT);
   double taille= SymbolInfoDouble(s, SYMBOL_TRADE_CONTRACT_SIZE);
   double tv    = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE);
   double ts    = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
   double bid   = SymbolInfoDouble(s, SYMBOL_BID);
   double spread= (double)SymbolInfoInteger(s, SYMBOL_SPREAD);
   string jours[] = {"dimanche","lundi","mardi","mercredi","jeudi","vendredi","samedi"};
   string j3nom = (j3 >= 0 && j3 <= 6) ? jours[j3] : IntegerToString(j3);

   PrintFormat("SWAP %-12s long=%.4f  court=%.4f  mode=%s  triple=%s",
               s, sl, ss, MODE_SWAP(mode), j3nom);
   PrintFormat("SWAP %-12s point=%.5f  contrat=%.2f  tick_value=%.5f  tick_size=%.5f"
               "  bid=%.2f  spread=%.0f pts",
               s, point, taille, tv, ts, bid, spread);

   // Coût d un rollover pour 1 lot, exprime en devise du depot, pour les
   // modes que ce courtier peut utiliser. Les autres modes sont signales.
   double parLotLong = 0.0, parLotCourt = 0.0; string note = "";
   if(mode == 1)            // POINTS
     {
      double vp = (ts > 0.0) ? tv * (point / ts) : 0.0;   // valeur d un point, 1 lot
      parLotLong  = sl * vp;
      parLotCourt = ss * vp;
      note = StringFormat("valeur du point pour 1 lot = %.5f", vp);
     }
   else if(mode == 5 || mode == 6)   // interet annuel en %
     {
      double notionnel = bid * taille;
      parLotLong  = notionnel * sl / 100.0 / 360.0;
      parLotCourt = notionnel * ss / 100.0 / 360.0;
      note = StringFormat("notionnel 1 lot = %.2f, base 360 jours", notionnel);
     }
   else if(mode == 4)
     {
      parLotLong = sl; parLotCourt = ss;
      note = "deja en devise du depot";
     }
   else
     {
      note = "mode non converti ici : conversion a faire a la main";
     }
   PrintFormat("SWAP %-12s par rollover et par lot : long=%.4f  court=%.4f   (%s)",
               s, parLotLong, parLotCourt, note);
  }

int OnInit()
  {
   Print("SWAP === parametres de swap du serveur ===");
   PrintFormat("SWAP serveur=%s  heure serveur=%s", AccountInfoString(ACCOUNT_SERVER),
               TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS));
   Lire("BTCUSD");
   Lire("NAS100.s");
   Lire("XAUUSD.s");
   Print("SWAP === fin ===");
   return(INIT_SUCCEEDED);
  }

void OnTick() { }
void OnDeinit(const int reason) { }
