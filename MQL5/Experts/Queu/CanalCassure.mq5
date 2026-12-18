//+------------------------------------------------------------------+
//|                                               CanalCassure.mq5   |
//|                                                             Queu |
//|                                                                  |
//|  CANAL CASSURE -- on SUIT la sortie du canal (BTC, M30, p200)    |
//|                                                                  |
//|  Meme canal que CANAL_SCALP_GRID_V2 et CanalContact (regression  |
//|  lineaire, bougie en cours incluse, 2 ecarts-types), mais a      |
//|  l'envers de CanalContact :                                      |
//|   - ACHAT quand le prix (bid) touche la ligne HAUTE,             |
//|     VENTE quand il touche la ligne BASSE ;                       |
//|   - pas de TP : SL initial = InpSlAtr x ATR depuis l'entree ;    |
//|   - stop suiveur : une fois le gain a InpSuiviDeclAtr ATR, le SL |
//|     suit le meilleur prix des bougies M1 FERMEES a               |
//|     InpSuiviDistAtr ATR (il ne recule jamais) ;                  |
//|   - filtre de pente : pas d'achat si le canal descend plus vite  |
//|     que InpPenteMaxAtr ATR par bougie, pas de vente s'il monte   |
//|     plus vite ;                                                  |
//|   - UNE seule position a la fois, AUCUN renfort ;                |
//|   - apres une sortie, pas de nouvelle entree avant la bougie     |
//|     suivante de la TF du canal ;                                 |
//|   - option : objectif de retrait. Quand l'equite atteint         |
//|     depot de reference x (1 + InpObjectifPct %), le robot ferme  |
//|     sa position et S'ARRETE (alerte) pour que tu retires.        |
//|  Taille : perte au SL initial = InpRisquePct % du solde.         |
//|                                                                  |
//|  Logique identique au banc : tools/banc_canal_btc.py, cfg        |
//|  {"mode":"cassure","tf":30,"periode":200,"sl":1.5,               |
//|   "suivi":[1.0,1.5],"pente_max":0.1}                             |
//|  Mesures (docs/BANC_CANAL_BTC.md, famille 2, prix PU Prime) :    |
//|  PF 1,35 en 2025, 1,08 en 2026, 0,99 en 2026 avec frais majores. |
//|  N'A PAS passe les criteres fixes d'avance : a verifier dans le  |
//|  testeur MetaTrader avant tout depot reel.                       |
//|  Par defaut : SIGNAUX SEULEMENT (InpTradeEnabled = false) :      |
//|  le robot suit alors une position VIRTUELLE et l'ecrit au journal|
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#property description "Canal cassure : suit la sortie du canal M30 p200, SL 1,5 ATR, stop suiveur, sans martingale"

#include <Trade/Trade.mqh>

input group "=== General ==="
input bool   InpTradeEnabled   = false;      // Trading (false = SIGNAUX SEULEMENT, position virtuelle)
input ulong  InpMagic          = 20261250;   // Numero magique (unique dans le depot)
input string InpComment        = "CCASSURE"; // Commentaire des ordres
input ulong  InpDeviationPts   = 200;        // Glissement accepte (points)

input group "=== Canal (valeurs mesurees : ne pas changer avant le test) ==="
input int    InpCanalTF        = 30;         // TF du canal, en MINUTES (30 = M30)
input int    InpCanalPeriode   = 200;        // Periode du canal (bougies, en cours incluse)
input double InpCanalDev       = 2.0;        // Largeur (ecarts-types)
input int    InpAtrLen         = 14;         // Periode de l'ATR (TF du canal)
input double InpSlAtr          = 1.5;        // SL initial en ATR depuis l'entree
input double InpSuiviDeclAtr   = 1.0;        // Stop suiveur : declenchement a un gain de X ATR
input double InpSuiviDistAtr   = 1.5;        // Stop suiveur : distance au meilleur prix, en ATR
input double InpPenteMaxAtr    = 0.1;        // Pas de trade contre une pente plus forte (ATR par bougie ; 0 = sans filtre)

input group "=== Risque et retrait ==="
input double InpRisquePct      = 5.0;        // Risque par trade (% du solde) : TON choix, perte au SL initial
input double InpObjectifPct    = 50.0;       // Objectif : +X % sur le depot de reference -> tout fermer et ARRETER (0 = jamais)
input double InpDepotRef       = 0.0;        // Depot de reference ($) ; 0 = solde au premier demarrage (memorise)
input bool   InpRepartir       = false;      // true = repartir apres un objectif atteint (nouveau depot = solde actuel)
input bool   InpAchats         = true;       // Autoriser les achats
input bool   InpVentes         = true;       // Autoriser les ventes

input group "=== Journaux ==="
input bool   InpJournalCsv     = true;       // Ecrire les trades (Common\Files)
input string InpPrefixe        = "CCASSURE"; // Prefixe des fichiers
input string InpPrefixeTest    = "BT_";      // Ajoute DANS LE TESTEUR (jamais en direct)

CTrade   g_trade;
double   g_haut = 0, g_bas = 0, g_med = 0, g_atr = 0, g_pente = 0;
datetime g_barreSortie = 0;        // bougie (TF du canal) de la derniere sortie
datetime g_barreRefus = 0;         // bougie du dernier refus du filtre de pente (comptage)
// position virtuelle (mode signaux seulement)
int      g_vSens = 0;              // 0 = aucune, 1 = achat, -1 = vente
double   g_vEntree = 0, g_vSl = 0, g_vSl0 = 0;
datetime g_vTemps = 0;
bool     g_vSuivi = false;         // le stop virtuel a-t-il deja suivi le prix ?
// stop suiveur : ATR et meilleur prix depuis l'entree (position reelle ou virtuelle)
double   g_sAtr = 0, g_sMeil = 0;
datetime g_sEntreeM1 = 0, g_sDerM1 = 0;
int      g_nbSuivi = 0;
bool     g_reelOuverte = false;
// objectif de retrait
double   g_ref = 0;
bool     g_arrete = false;
int      g_nbEntrees = 0, g_nbSl = 0, g_nbSuiviSortie = 0, g_nbFiltre = 0;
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
string Gv(string q)  { return("CCASSURE_" + (string)InpMagic + "_" + q); }

ENUM_TIMEFRAMES Tf(int m)
  {
   switch(m)
     { case 1: return(PERIOD_M1);   case 5: return(PERIOD_M5);   case 15: return(PERIOD_M15);
       case 30: return(PERIOD_M30); case 60: return(PERIOD_H1);  case 240: return(PERIOD_H4); }
   return(PERIOD_CURRENT);
  }

//+------------------------------------------------------------------+
//| Canal de regression + pente + ATR, bougie en cours incluse        |
//| (comme la V2 et le banc : le prix actuel = cloture de la bougie)  |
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
   g_pente = a;                                   // pente par bougie (prix actuel inclus)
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
double Lot(bool achat, double entree, double stop)
  {
   double perte1 = 0.0;
   if(!OrderCalcProfit(achat ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, entree, stop, perte1)) return(0.0);
   perte1 = MathAbs(perte1);
   if(perte1 <= 0.0) return(0.0);
   double risque = AccountInfoDouble(ACCOUNT_BALANCE) * InpRisquePct / 100.0;
   double pas  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lot = MathFloor(risque / perte1 / pas) * pas;
   if(lot < vmin) return(0.0);                 // trop petit : on refuse plutot que risquer plus
   return(MathMin(lot, vmax));
  }

ulong NotrePosition()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) == (long)InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol)
         return(t);
     }
   return(0);
  }

void FinVirtuelle(double sortie)
  {
   double r = (g_vSens > 0 ? sortie - g_vEntree : g_vEntree - sortie) / MathAbs(g_vEntree - g_vSl0);
   g_totalR += r;
   string motif = g_vSuivi ? "SUIVI" : "SL";
   if(g_vSuivi) g_nbSuiviSortie++; else g_nbSl++;
   Ecrire("trades", "entree;sens;prix;sl_initial;sortie;motif;prix_sortie;r",
          T(g_vTemps) + ";" + (g_vSens > 0 ? "ACHAT" : "VENTE") + ";" + P(g_vEntree) + ";" + P(g_vSl0) + ";" +
          T(TimeCurrent()) + ";" + motif + ";" + P(sortie) + ";" + DoubleToString(r, 4));
   g_vSens = 0;
   g_barreSortie = iTime(_Symbol, Tf(InpCanalTF), 0);
  }

//+------------------------------------------------------------------+
//| Stop suiveur : rend le nouveau stop (ou le stop actuel)           |
//| Une fois par bougie M1 fermee apres la minute d'entree, comme le  |
//| banc : meilleur prix = plus haut (achat) ou plus bas + ecart      |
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
   GlobalVariableSet(Gv("atr"), atr);
  }

//--- position reelle : deplace le SL chez le courtier si le stop suiveur avance
void SuiviReel(ulong t, double ecart)
  {
   if(!PositionSelectByTicket(t)) return;
   int sens = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
   double ouv = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL);
   if(g_sAtr <= 0.0)          // apres un redemarrage : on reprend l'ATR memorise
     {
      if(!GlobalVariableCheck(Gv("atr"))) return;
      g_sAtr = GlobalVariableGet(Gv("atr")); g_sMeil = ouv;
      g_sEntreeM1 = (datetime)PositionGetInteger(POSITION_TIME); g_sDerM1 = 0;
     }
   double nv = Suivi(sens, ouv, sl, ecart);
   if(nv == sl) return;
   double niveau = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   double prix = (sens > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(MathAbs(prix - nv) <= niveau) return;
   if(sens > 0 ? nv >= prix : nv <= prix) return;            // deja depasse : le courtier fermera au SL actuel
   if(g_trade.PositionModify(t, nv, 0.0)) g_nbSuivi++;
  }

//+------------------------------------------------------------------+
//| Objectif de retrait : equite >= reference x (1 + objectif)        |
//+------------------------------------------------------------------+
bool ObjectifAtteint()
  {
   if(!InpTradeEnabled || InpObjectifPct <= 0.0 || g_ref <= 0.0) return(false);
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq < g_ref * (1.0 + InpObjectifPct / 100.0)) return(false);
   ulong t = NotrePosition();
   if(t != 0 && !g_trade.PositionClose(t)) return(false);      // on reessaie au tick suivant
   g_arrete = true;
   GlobalVariableSet(Gv("arrete"), 1.0);
   string m = StringFormat("CCASSURE : OBJECTIF ATTEINT. Equite %.2f >= %.2f (depot %.2f + %.0f %%). Robot ARRETE : retire tes profits. "
                           "Pour repartir : InpRepartir = true.", eq, g_ref * (1.0 + InpObjectifPct / 100.0), g_ref, InpObjectifPct);
   Print(m);
   if(!MQLInfoInteger(MQL_TESTER)) Alert(m);
   Ecrire("objectif", "temps;reference;equite", T(TimeCurrent()) + ";" + DoubleToString(g_ref, 2) + ";" + DoubleToString(eq, 2));
   return(true);
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   if(Tf(InpCanalTF) == PERIOD_CURRENT)
     { Print("CCASSURE : InpCanalTF doit valoir 1, 5, 15, 30, 60 ou 240"); return(INIT_PARAMETERS_INCORRECT); }
   if(InpCanalPeriode < 20 || InpSlAtr <= 0 || InpRisquePct <= 0 || InpRisquePct > 50 || InpSuiviDeclAtr < 0 ||
      InpSuiviDistAtr <= 0 || InpPenteMaxAtr < 0 || InpObjectifPct < 0 || InpDepotRef < 0)
     { Print("CCASSURE : reglages incoherents"); return(INIT_PARAMETERS_INCORRECT); }
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(InpDeviationPts);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_reelOuverte = (NotrePosition() != 0);

   // depot de reference et arret apres objectif (memorises : survivent a un redemarrage)
   if(InpRepartir)
     { GlobalVariableDel(Gv("arrete")); GlobalVariableDel(Gv("ref")); }
   g_arrete = GlobalVariableCheck(Gv("arrete"));
   if(InpDepotRef > 0.0) g_ref = InpDepotRef;
   else
     {
      if(!GlobalVariableCheck(Gv("ref"))) GlobalVariableSet(Gv("ref"), AccountInfoDouble(ACCOUNT_BALANCE));
      g_ref = GlobalVariableGet(Gv("ref"));
     }

   PrintFormat("CCASSURE : %s, canal %d bougies M%d, SL %.2f ATR, suiveur %.2f/%.2f ATR, pente max %.2f ATR, risque %.2f %%, "
               "objectif %+.0f %% sur %.2f%s",
               InpTradeEnabled ? "TRADING" : "SIGNAUX SEULEMENT", InpCanalPeriode, InpCanalTF, InpSlAtr,
               InpSuiviDeclAtr, InpSuiviDistAtr, InpPenteMaxAtr, InpRisquePct, InpObjectifPct, g_ref,
               g_arrete ? " -- ARRETE (objectif deja atteint ; InpRepartir = true pour repartir)" : "");
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   PrintFormat("CCASSURE : %d entrees, %d sorties au SL initial, %d sorties au stop suiveur, %d deplacements du stop, "
               "%d bougies refusees par la pente%s",
               g_nbEntrees, g_nbSl, g_nbSuiviSortie, g_nbSuivi, g_nbFiltre,
               InpTradeEnabled ? "" : StringFormat(", total virtuel %+.1f R", g_totalR));
  }

//+------------------------------------------------------------------+
void OnTick()
  {
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0.0 || bid <= 0.0) return;
   if(g_arrete) return;
   if(ObjectifAtteint()) return;
   datetime barre = iTime(_Symbol, Tf(InpCanalTF), 0);

   // 1. la position en cours (reelle ou virtuelle) : rien d'autre tant qu'elle vit
   if(InpTradeEnabled)
     {
      ulong t = NotrePosition();
      if(g_reelOuverte && t == 0) { g_barreSortie = barre; g_sAtr = 0.0; }  // vient de sortir (SL du courtier)
      g_reelOuverte = (t != 0);
      if(t != 0) { SuiviReel(t, ask - bid); return; }
     }
   else if(g_vSens != 0)
     {
      // memes declencheurs que le courtier : achat sort sur le bid, vente sur le ask
      if(g_vSens > 0) { if(bid <= g_vSl) FinVirtuelle(bid); }
      else            { if(ask >= g_vSl) FinVirtuelle(ask); }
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
   if(bid >= g_haut && InpAchats) sens = 1;            // sortie par le haut : on SUIT, achat
   else if(bid <= g_bas && InpVentes) sens = -1;       // sortie par le bas : vente
   if(sens == 0) return;

   if(InpPenteMaxAtr > 0.0 &&
      ((sens > 0 && g_pente < -InpPenteMaxAtr * g_atr) || (sens < 0 && g_pente > InpPenteMaxAtr * g_atr)))
     {
      if(barre != g_barreRefus) { g_nbFiltre++; g_barreRefus = barre; }     // un refus compte par bougie
      return;
     }

   double entree = (sens > 0) ? ask : bid;
   double sl = NormalizeDouble(entree - sens * InpSlAtr * g_atr, _Digits);

   if(!InpTradeEnabled)
     {
      g_nbEntrees++;
      g_vSens = sens; g_vEntree = entree; g_vSl = sl; g_vSl0 = sl; g_vTemps = TimeCurrent();
      g_vSuivi = false;
      DebutSuivi(entree, g_atr);
      PrintFormat("CCASSURE SIGNAL %s  entree %s  SL %s", sens > 0 ? "ACHAT" : "VENTE", P(entree), P(sl));
      return;
     }

   double niveau = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(MathAbs(entree - sl) <= niveau) return;
   double lot = Lot(sens > 0, entree, sl);
   string res;
   if(lot <= 0.0) res = "lot trop petit pour le risque";
   else if(sens > 0 ? g_trade.Buy(lot, _Symbol, 0.0, sl, 0.0, InpComment)
                    : g_trade.Sell(lot, _Symbol, 0.0, sl, 0.0, InpComment))
     { res = "ORDRE"; g_reelOuverte = true; g_nbEntrees++; DebutSuivi(entree, g_atr); }
   else res = "refus courtier " + (string)g_trade.ResultRetcode();
   if(res != "ORDRE") g_barreSortie = barre;     // echec : on ne reessaie pas a chaque tick, bougie suivante
   Ecrire("ordres", "temps;sens;prix;sl;atr;pente;lot;resultat",
          T(TimeCurrent()) + ";" + (sens > 0 ? "ACHAT" : "VENTE") + ";" + P(entree) + ";" + P(sl) + ";" +
          P(g_atr) + ";" + DoubleToString(g_pente, 3) + ";" + DoubleToString(lot, 2) + ";" + res);
  }
//+------------------------------------------------------------------+
