//+------------------------------------------------------------------+
//|                                               CanalContact.mq5   |
//|                                                             Queu |
//|                                                                  |
//|  CANAL CONTACT -- version simple du canal, SANS martingale       |
//|                                                                  |
//|  Meme canal que CANAL_SCALP_GRID_V2 (regression lineaire,        |
//|  bougie en cours incluse, 2 ecarts-types), mais :                |
//|   - VENTE quand le prix (bid) touche la ligne haute,             |
//|     ACHAT quand il touche la ligne basse ;                       |
//|   - TP = 100 % a la mediane du canal au moment de l'entree ;     |
//|   - SL = InpSlAtr x ATR depuis le prix d'entree ;                |
//|   - UNE seule position a la fois, AUCUN renfort ;                |
//|   - apres une sortie, pas de nouvelle entree avant la bougie     |
//|     suivante de la TF du canal ;                                 |
//|   - option : filtre RSI H4 (pas de vente si RSI 14 H4 > 70,      |
//|     pas d'achat si < 30), eteint par defaut.                     |
//|   - option : RSI 14 de la TF du canal (bougies fermees), lu      |
//|     "dans le sens du trade" (RSI a la vente, 100-RSI a l'achat) :|
//|     1 = taille 1/1/2/3 (<55, 55-65, 65-75, >=75), 2 = 3/2/1/1,   |
//|     3 = pas de trade si >= 75, 4 = taille 3/2/1 ET pas de trade  |
//|     si >= seuil 3. Eteint par defaut (sections 36 et 39).        |
//|   - option : stop suiveur. Une fois le prix a InpSuiviDeclAtr ATR|
//|     de l'entree, le SL suit le meilleur prix des bougies M1      |
//|     FERMEES a InpSuiviDistAtr ATR (il ne recule jamais). Comme   |
//|     le simulateur : mis a jour une fois par minute.              |
//|  Taille : perte au SL = InpRisquePct % du solde.                 |
//|                                                                  |
//|  Simulateur identique : tools/canal_contact_sim.py               |
//|  Mesures : registre, sections 33 a 35 (prix Binance, indicatif). |
//|  Par defaut : SIGNAUX SEULEMENT (InpTradeEnabled = false) :      |
//|  le robot suit alors une position VIRTUELLE et l'ecrit au journal|
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#property description "Canal contact : 1 position au contact de la ligne du canal, TP mediane, SL ATR, sans martingale"

#include <Trade/Trade.mqh>

input group "=== General ==="
input bool   InpTradeEnabled   = false;      // Trading (false = SIGNAUX SEULEMENT, position virtuelle)
input ulong  InpMagic          = 20261240;   // Numero magique (unique dans le depot)
input string InpComment        = "CCONTACT"; // Commentaire des ordres
input ulong  InpDeviationPts   = 200;        // Glissement accepte (points)

input group "=== Canal (valeurs mesurees : ne pas changer avant le test) ==="
input int    InpCanalTF        = 15;         // TF du canal, en MINUTES (15 = M15, 60 = H1)
input int    InpCanalPeriode   = 120;        // Periode du canal (bougies, en cours incluse)
input double InpCanalDev       = 2.0;        // Largeur (ecarts-types)
input int    InpAtrLen         = 14;         // Periode de l'ATR (TF du canal)
input double InpSlAtr          = 1.0;        // SL en ATR depuis l'entree

input group "=== Filtre ==="
input bool   InpRsiH4Filtre    = false;      // Filtre RSI H4 (pas de vente si > haut, pas d'achat si < bas)
input double InpRsiH4Haut      = 70.0;       // RSI 14 H4 au-dessus -> pas de vente
input double InpRsiH4Bas       = 30.0;       // RSI 14 H4 en dessous -> pas d'achat

input group "=== RSI de la TF du canal (section 36) ==="
input int    InpRsiTfMode      = 0;          // 0 rien, 1 taille 1/1/2/3, 2 taille 3/2/1/1, 3 pas de trade si >= seuil 3, 4 = 2 + 3
input double InpRsiTfSeuil1    = 55.0;       // Seuil 1 (RSI dans le sens du trade)
input double InpRsiTfSeuil2    = 65.0;       // Seuil 2
input double InpRsiTfSeuil3    = 75.0;       // Seuil 3

input group "=== Stop suiveur (section 39) ==="
input double InpSuiviDeclAtr   = 0.0;        // Declenchement : gain de X ATR (0 = pas de stop suiveur ; teste : 0.65)
input double InpSuiviDistAtr   = 0.5;        // Distance du stop au meilleur prix, en ATR

input group "=== Risque ==="
input double InpRisquePct      = 0.25;       // Risque par trade et par unite de taille (% du solde)
input bool   InpAchats         = true;       // Autoriser les achats
input bool   InpVentes         = true;       // Autoriser les ventes

input group "=== Journaux ==="
input bool   InpJournalCsv     = true;       // Ecrire les trades (Common\Files)
input string InpPrefixe        = "CCONTACT"; // Prefixe des fichiers
input string InpPrefixeTest    = "BT_";      // Ajoute DANS LE TESTEUR (jamais en direct)

CTrade   g_trade;
double   g_haut = 0, g_bas = 0, g_med = 0, g_atr = 0;
datetime g_barreSortie = 0;        // bougie (TF du canal) de la derniere sortie
datetime g_h4 = 0;                 // derniere bougie H4 lue pour le RSI
datetime g_barreRefus = 0;         // bougie du dernier refus du filtre (comptage)
double   g_rsiH4 = 50.0;
bool     g_rsiOk = false;
datetime g_rsiTfBarre = 0;         // bougie de la TF du canal deja lue pour le RSI
double   g_rsiTf = -1.0;           // -1 = pas encore disponible
// position virtuelle (mode signaux seulement) et suivi de la position reelle
int      g_vSens = 0;              // 0 = aucune, 1 = achat, -1 = vente
double   g_vEntree = 0, g_vTp = 0, g_vSl = 0;
datetime g_vTemps = 0;
int      g_vPoids = 1;
bool     g_vSuivi = false;         // le stop virtuel a-t-il deja suivi le prix ?
// stop suiveur : ATR et meilleur prix depuis l'entree (position reelle ou virtuelle)
double   g_sAtr = 0, g_sMeil = 0;
datetime g_sEntreeM1 = 0, g_sDerM1 = 0;
int      g_nbSuivi = 0;
bool     g_reelOuverte = false;
int      g_nbEntrees = 0, g_nbTp = 0, g_nbSl = 0, g_nbFiltre = 0;
double   g_totalR = 0;

//+------------------------------------------------------------------+
string Fichier(string quoi)
  {
   string p = (MQLInfoInteger(MQL_TESTER) ? InpPrefixeTest : "") + InpPrefixe;
   return(p + "_" + _Symbol + "_" + quoi + ".csv");
  }

void Ecrire(string quoi, string entete, string ligne)
  {
   if(!InpJournalCsv || MQLInfoInteger(MQL_OPTIMIZATION)) return;
   int h = FileOpen(Fichier(quoi), FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ);
   if(h == INVALID_HANDLE) return;
   if(FileSize(h) == 0) FileWriteString(h, entete + "\n");
   FileSeek(h, 0, SEEK_END);
   FileWriteString(h, ligne + "\n");
   FileClose(h);
  }

string T(datetime t) { return(TimeToString(t, TIME_DATE | TIME_MINUTES)); }
string P(double v)   { return(DoubleToString(v, _Digits)); }

ENUM_TIMEFRAMES Tf(int m)
  {
   switch(m)
     { case 1: return(PERIOD_M1);   case 5: return(PERIOD_M5);   case 15: return(PERIOD_M15);
       case 30: return(PERIOD_M30); case 60: return(PERIOD_H1);  case 240: return(PERIOD_H4); }
   return(PERIOD_CURRENT);
  }

//+------------------------------------------------------------------+
//| Canal de regression + ATR, bougie en cours incluse (comme la V2)  |
//+------------------------------------------------------------------+
bool MajCanal()
  {
   ENUM_TIMEFRAMES tf = Tf(InpCanalTF);
   int n = InpCanalPeriode;
   double c[];
   if(CopyClose(_Symbol, tf, 0, n, c) != n) return(false);
   double sx = 0, sy = 0, sxx = 0, sxy = 0;
   for(int i = 0; i < n; i++)
     { sx += i; sy += c[i]; sxx += (double)i * i; sxy += (double)i * c[i]; }
   double den = n * sxx - sx * sx;
   if(MathAbs(den) < 1e-12) return(false);
   double a = (n * sxy - sx * sy) / den;
   double b = (sy - a * sx) / n;
   double s2 = 0;
   for(int i = 0; i < n; i++) { double e = c[i] - (a * i + b); s2 += e * e; }
   double sd = MathSqrt(s2 / n);
   if(sd <= 0.0) return(false);
   g_med  = a * (n - 1) + b;
   g_haut = g_med + InpCanalDev * sd;
   g_bas  = g_med - InpCanalDev * sd;
   MqlRates r[];
   int m = CopyRates(_Symbol, tf, 0, InpAtrLen + 2, r);
   if(m < InpAtrLen + 2) return(false);
   double s = 0;
   for(int i = m - InpAtrLen; i < m; i++)
      s += MathMax(r[i].high - r[i].low,
           MathMax(MathAbs(r[i].high - r[i-1].close), MathAbs(r[i].low - r[i-1].close)));
   g_atr = s / InpAtrLen;
   return(g_atr > 0.0);
  }

//+------------------------------------------------------------------+
//| RSI 14 de Wilder des bougies H4 FERMEES (comme RsiSuiviH4)        |
//+------------------------------------------------------------------+
void MajRsiH4()
  {
   datetime b = iTime(_Symbol, PERIOD_H4, 0);
   if(b == 0 || b == g_h4) return;
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_H4, 1, 1000, r);
   if(n <= 15) return;
   double mg = 0, mp = 0;
   for(int i = 1; i <= 14; i++)
     { double d = r[i].close - r[i - 1].close; if(d > 0) mg += d; else mp -= d; }
   mg /= 14.0; mp /= 14.0;
   for(int i = 15; i < n; i++)
     {
      double d = r[i].close - r[i - 1].close;
      mg = (mg * 13.0 + (d > 0 ? d : 0.0)) / 14.0;
      mp = (mp * 13.0 + (d < 0 ? -d : 0.0)) / 14.0;
     }
   g_rsiH4 = (mp == 0.0) ? 100.0 : 100.0 - 100.0 / (1.0 + mg / mp);
   g_rsiOk = true;
   g_h4 = b;
  }

//+------------------------------------------------------------------+
//| RSI 14 de Wilder des bougies FERMEES de la TF du canal            |
//+------------------------------------------------------------------+
void MajRsiTf(datetime barre)
  {
   if(barre == g_rsiTfBarre) return;
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, Tf(InpCanalTF), 1, 1000, r);
   if(n <= 15) return;
   double mg = 0, mp = 0;
   for(int i = 1; i <= 14; i++)
     { double d = r[i].close - r[i - 1].close; if(d > 0) mg += d; else mp -= d; }
   mg /= 14.0; mp /= 14.0;
   for(int i = 15; i < n; i++)
     {
      double d = r[i].close - r[i - 1].close;
      mg = (mg * 13.0 + (d > 0 ? d : 0.0)) / 14.0;
      mp = (mp * 13.0 + (d < 0 ? -d : 0.0)) / 14.0;
     }
   g_rsiTf = (mp == 0.0) ? 100.0 : 100.0 - 100.0 / (1.0 + mg / mp);
   g_rsiTfBarre = barre;
  }

//--- taille en unites de risque selon le RSI dans le sens du trade (0 = pas de trade)
int PoidsRsi(int sens)
  {
   if(InpRsiTfMode == 0 || g_rsiTf < 0.0) return(1);
   double e = (sens < 0) ? g_rsiTf : 100.0 - g_rsiTf;
   int palier = (e >= InpRsiTfSeuil1 ? 1 : 0) + (e >= InpRsiTfSeuil2 ? 1 : 0) + (e >= InpRsiTfSeuil3 ? 1 : 0);
   if(InpRsiTfMode == 1) { int t1[4] = {1, 1, 2, 3}; return(t1[palier]); }
   if(InpRsiTfMode == 2) { int t2[4] = {3, 2, 1, 1}; return(t2[palier]); }
   if(InpRsiTfMode == 4) { int t4[4] = {3, 2, 1, 0}; return(t4[palier]); }
   return(palier == 3 ? 0 : 1);
  }

//+------------------------------------------------------------------+
double Lot(bool achat, double entree, double stop, int poids)
  {
   double perte1 = 0.0;
   if(!OrderCalcProfit(achat ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, entree, stop, perte1)) return(0.0);
   perte1 = MathAbs(perte1);
   if(perte1 <= 0.0) return(0.0);
   double risque = AccountInfoDouble(ACCOUNT_BALANCE) * InpRisquePct * poids / 100.0;
   double pas  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lot = MathFloor(risque / perte1 / pas) * pas;
   if(lot < vmin) return(0.0);                 // trop petit : on refuse plutot que risquer plus
   return(MathMin(lot, vmax));
  }

bool NotrePosition()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) == (long)InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol)
         return(true);
     }
   return(false);
  }

void FinVirtuelle(string motif, double sortie)
  {
   double r = g_vPoids * (g_vSens > 0 ? sortie - g_vEntree : g_vEntree - sortie) / (InpSlAtr * g_sAtr);
   g_totalR += r;
   if(motif == "TP") g_nbTp++; else g_nbSl++;          // SL et SUIVI comptes ensemble
   Ecrire("trades", "entree;sens;prix;tp;sl;taille;sortie;motif;prix_sortie;r",
          T(g_vTemps) + ";" + (g_vSens > 0 ? "ACHAT" : "VENTE") + ";" + P(g_vEntree) + ";" + P(g_vTp) + ";" +
          P(g_vSl) + ";" + (string)g_vPoids + ";" + T(TimeCurrent()) + ";" + motif + ";" + P(sortie) + ";" + DoubleToString(r, 4));
   g_vSens = 0;
   g_barreSortie = iTime(_Symbol, Tf(InpCanalTF), 0);
  }

//+------------------------------------------------------------------+
//| Stop suiveur : rend le nouveau stop (ou le stop actuel)           |
//| Une fois par bougie M1 fermee apres la minute d'entree, comme le  |
//| simulateur : meilleur prix = plus haut (achat) ou plus bas + ecart|
//| (vente) des bougies M1 fermees.                                   |
//+------------------------------------------------------------------+
double Suivi(int sens, double entree, double stop, double ecart)
  {
   if(InpSuiviDeclAtr <= 0.0 || g_sAtr <= 0.0) return(stop);
   datetime m1 = iTime(_Symbol, PERIOD_M1, 1);              // derniere bougie M1 fermee
   if(m1 == 0 || m1 <= g_sEntreeM1 || m1 == g_sDerM1) return(stop);
   g_sDerM1 = m1;
   if(sens > 0) g_sMeil = MathMax(g_sMeil, iHigh(_Symbol, PERIOD_M1, 1));
   else         g_sMeil = MathMin(g_sMeil, iLow(_Symbol, PERIOD_M1, 1) + ecart);
   double fav = (sens > 0) ? g_sMeil - entree : entree - g_sMeil;
   if(fav < InpSuiviDeclAtr * g_sAtr) return(stop);
   double nv = NormalizeDouble(g_sMeil - sens * InpSuiviDistAtr * g_sAtr, _Digits);
   if(sens > 0 ? nv > stop : nv < stop) return(nv);
   return(stop);
  }

void DebutSuivi(double entree, double atr)
  {
   g_sAtr = atr; g_sMeil = entree;
   g_sEntreeM1 = iTime(_Symbol, PERIOD_M1, 0); g_sDerM1 = 0;
   GlobalVariableSet("CCONTACT_" + (string)InpMagic + "_atr", atr);
  }

//--- position reelle : deplace le SL chez le courtier si le stop suiveur avance
void SuiviReel(double ecart)
  {
   if(InpSuiviDeclAtr <= 0.0) return;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != (long)InpMagic || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      int sens = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
      double ouv = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP);
      if(g_sAtr <= 0.0)          // apres un redemarrage : on reprend l'ATR memorise
        {
         string gv = "CCONTACT_" + (string)InpMagic + "_atr";
         if(!GlobalVariableCheck(gv)) return;
         g_sAtr = GlobalVariableGet(gv); g_sMeil = ouv;
         g_sEntreeM1 = (datetime)PositionGetInteger(POSITION_TIME); g_sDerM1 = 0;
        }
      double nv = Suivi(sens, ouv, sl, ecart);
      if(nv == sl) return;
      double niveau = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
      double prix = (sens > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      if(MathAbs(prix - nv) <= niveau) return;
      if(sens > 0 ? nv >= prix : nv <= prix) return;            // deja depasse : le courtier fermera au SL actuel
      if(g_trade.PositionModify(t, nv, tp)) g_nbSuivi++;
      return;
     }
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   if(Tf(InpCanalTF) == PERIOD_CURRENT)
     { Print("CCONTACT : InpCanalTF doit valoir 1, 5, 15, 30, 60 ou 240"); return(INIT_PARAMETERS_INCORRECT); }
   if(InpCanalPeriode < 20 || InpSlAtr <= 0 || InpRisquePct <= 0 || InpRsiTfMode < 0 || InpRsiTfMode > 4 || InpSuiviDeclAtr < 0 || InpSuiviDistAtr <= 0)
     { Print("CCONTACT : reglages incoherents"); return(INIT_PARAMETERS_INCORRECT); }
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(InpDeviationPts);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_reelOuverte = NotrePosition();
   PrintFormat("CCONTACT : %s, canal %d bougies M%d, SL %.2f ATR, TP mediane, risque %.2f %%%s",
               InpTradeEnabled ? "TRADING" : "SIGNAUX SEULEMENT", InpCanalPeriode, InpCanalTF, InpSlAtr,
               InpRisquePct, InpRsiH4Filtre ? ", filtre RSI H4" : "");
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   PrintFormat("CCONTACT : %d entrees, %d TP, %d SL ou stop suiveur, %d deplacements du stop suiveur, %d bougies refusees par un filtre RSI%s",
               g_nbEntrees, g_nbTp, g_nbSl, g_nbSuivi, g_nbFiltre,
               InpTradeEnabled ? "" : StringFormat(", total virtuel %+.1f R", g_totalR));
  }

//+------------------------------------------------------------------+
void OnTick()
  {
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0.0 || bid <= 0.0) return;
   datetime barre = iTime(_Symbol, Tf(InpCanalTF), 0);

   // 1. la position en cours (reelle ou virtuelle) : rien d'autre tant qu'elle vit
   if(InpTradeEnabled)
     {
      bool ouverte = NotrePosition();
      if(g_reelOuverte && !ouverte) { g_barreSortie = barre; g_sAtr = 0.0; }  // vient de sortir (TP ou SL du courtier)
      g_reelOuverte = ouverte;
      if(ouverte) { SuiviReel(ask - bid); return; }
     }
   else if(g_vSens != 0)
     {
      // memes declencheurs que le courtier : achat sur le bid, vente sur le ask ; SL avant TP
      if(g_vSens > 0)
        { if(bid <= g_vSl) FinVirtuelle(g_vSuivi ? "SUIVI" : "SL", bid); else if(bid >= g_vTp) FinVirtuelle("TP", bid); }
      else
        { if(ask >= g_vSl) FinVirtuelle(g_vSuivi ? "SUIVI" : "SL", ask); else if(ask <= g_vTp) FinVirtuelle("TP", ask); }
      if(g_vSens != 0)
        {
         double nv = Suivi(g_vSens, g_vEntree, g_vSl, ask - bid);
         if(nv != g_vSl) { g_vSl = nv; g_vSuivi = true; g_nbSuivi++; }
        }
      return;
     }

   // 2. entree : pas avant la bougie qui suit la derniere sortie
   if(barre == 0 || barre <= g_barreSortie) return;
   if(!MajCanal()) return;
   int sens = 0;
   if(bid >= g_haut && InpVentes) sens = -1;
   else if(bid <= g_bas && InpAchats) sens = 1;
   if(sens == 0) return;

   double ecart = ask - bid;
   double entree = (sens > 0) ? ask : bid;
   double tpDist = (sens > 0) ? (g_med - ask) : (bid - g_med);
   if(tpDist <= ecart) return;                                // mediane trop proche : rien a gagner

   if(InpRsiH4Filtre)
     {
      MajRsiH4();
      if(g_rsiOk && ((sens < 0 && g_rsiH4 > InpRsiH4Haut) || (sens > 0 && g_rsiH4 < InpRsiH4Bas)))
        {
         if(barre != g_barreRefus) { g_nbFiltre++; g_barreRefus = barre; }     // un refus compte par bougie
         return;
        }
     }

   int poids = 1;
   if(InpRsiTfMode != 0)
     {
      MajRsiTf(barre);
      poids = PoidsRsi(sens);
      if(poids == 0)
        {
         if(barre != g_barreRefus) { g_nbFiltre++; g_barreRefus = barre; }
         return;
        }
     }

   double tp = NormalizeDouble(g_med, _Digits);
   double sl = NormalizeDouble(entree - sens * InpSlAtr * g_atr, _Digits);

   if(!InpTradeEnabled)
     {
      g_nbEntrees++;
      g_vSens = sens; g_vEntree = entree; g_vTp = tp; g_vSl = sl; g_vTemps = TimeCurrent(); g_vPoids = poids;
      g_vSuivi = false;
      DebutSuivi(entree, g_atr);
      PrintFormat("CCONTACT SIGNAL %s  entree %s  TP %s  SL %s", sens > 0 ? "ACHAT" : "VENTE", P(entree), P(tp), P(sl));
      return;
     }

   double niveau = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(MathAbs(entree - sl) <= niveau || MathAbs(tp - entree) <= niveau) return;
   double lot = Lot(sens > 0, entree, sl, poids);
   string res;
   if(lot <= 0.0) res = "lot trop petit pour le risque";
   else if(sens > 0 ? g_trade.Buy(lot, _Symbol, 0.0, sl, tp, InpComment)
                    : g_trade.Sell(lot, _Symbol, 0.0, sl, tp, InpComment))
     { res = "ORDRE"; g_reelOuverte = true; g_nbEntrees++; DebutSuivi(entree, g_atr); }
   else res = "refus courtier " + (string)g_trade.ResultRetcode();
   if(res != "ORDRE") g_barreSortie = barre;     // echec : on ne reessaie pas a chaque tick, bougie suivante
   Ecrire("ordres", "temps;sens;prix;tp;sl;atr;rsi_tf;taille;lot;resultat",
          T(TimeCurrent()) + ";" + (sens > 0 ? "ACHAT" : "VENTE") + ";" + P(entree) + ";" + P(tp) + ";" +
          P(sl) + ";" + P(g_atr) + ";" + DoubleToString(g_rsiTf, 1) + ";" + (string)poids + ";" +
          DoubleToString(lot, 2) + ";" + res);
  }
//+------------------------------------------------------------------+
