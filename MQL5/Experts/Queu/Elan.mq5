//+------------------------------------------------------------------+
//|                                                       Elan.mq5   |
//|                                                             Queu |
//|                                                                  |
//|  ELAN -- on SUIT un mouvement fort, une position, sans renfort   |
//|                                                                  |
//|  Le seul effet que tous les bancs du depot retrouvent, sur le    |
//|  BTC comme sur le NAS : apres un mouvement fort, le prix a       |
//|  tendance a continuer un peu dans le meme sens.                  |
//|                                                                  |
//|  Signal, a la FERMETURE d'une bougie de la TF (InpTF) :          |
//|   InpSignal = 1 (grosse bougie) : la bougie fermee fait plus de  |
//|     InpGrosseAtr x l'ATR de la bougie d'avant, et elle ferme     |
//|     dans ses 20 % du haut (ACHAT) ou du bas (VENTE) ;            |
//|   InpSignal = 2 (exces) : la fermeture a bouge de plus de        |
//|     InpExcesAtr x ATR en InpExcesBougies bougies : ACHAT si vers |
//|     le haut, VENTE si vers le bas.                               |
//|  Entree a l'ouverture de la bougie suivante (premier tick).      |
//|  Sorties : SL = InpSlAtr x ATR, TP = InpTpAtr x ATR (0 = aucun), |
//|  et sortie au temps apres InpBougiesMax bougies de la TF.        |
//|  UNE seule position, AUCUN renfort. Apres une sortie, pas        |
//|  d'entree avant la bougie suivante.                              |
//|  Option : objectif de retrait (comme CanalCassure).              |
//|  Taille : perte au SL = InpRisquePct % du solde.                 |
//|                                                                  |
//|  Logique identique au banc : tools/banc_methodes.py (BTC) et     |
//|  tools/banc_nas.py (NAS). Mesures et limites :                   |
//|  docs/BANC_METHODES_BTC.md, docs/BANC_NAS.md, docs/MODELES_DEMO.md|
//|  Aucun reglage n'a passe TOUS les criteres fixes d'avance.       |
//|  Par defaut : SIGNAUX SEULEMENT (InpTradeEnabled = false).       |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#property description "Elan : suit un mouvement fort (grosse bougie ou exces), une position, sortie au temps"

#include <Trade/Trade.mqh>
#include <Queu/QuantGuards.mqh>

input group "=== General ==="
input bool   InpTradeEnabled   = false;      // Trading (false = SIGNAUX SEULEMENT, position virtuelle)
input ulong  InpMagic          = 20261260;   // Numero magique (20261260 BTC, 20261270 NAS)
input string InpComment        = "ELAN";     // Commentaire des ordres
input ulong  InpDeviationPts   = 200;        // Glissement accepte (points)

input group "=== Signal (valeurs mesurees : ne pas changer avant le test) ==="
input int    InpTF             = 15;         // TF du signal, en MINUTES (15 = M15, 60 = H1)
input int    InpSignal         = 1;          // 1 = grosse bougie, 2 = exces
input double InpGrosseAtr      = 3.0;        // Grosse bougie : etendue > X ATR (ATR de la bougie d'avant)
input double InpGrosseExtreme  = 0.8;        // Grosse bougie : fermeture dans les (1 - X) de l'extreme
input int    InpExcesBougies   = 3;          // Exces : nombre de bougies du mouvement
input double InpExcesAtr       = 2.5;        // Exces : mouvement > X ATR
input int    InpAtrLen         = 14;         // ATR (moyenne simple des vrais ecarts, TF du signal)

input group "=== Sorties (valeurs mesurees) ==="
input double InpSlAtr          = 3.0;        // SL en ATR depuis l'entree
input double InpTpAtr          = 0.0;        // TP en ATR (0 = aucun)
input int    InpBougiesMax     = 12;         // Sortie au temps apres X bougies de la TF

input group "=== Risque et retrait ==="
input double InpRisquePct      = 0.5;        // Risque par trade (% du solde), perte au SL
input double InpObjectifPct    = 0.0;        // Objectif : +X % sur le depot de reference -> tout fermer et ARRETER (0 = jamais)
input double InpDepotRef       = 0.0;        // Depot de reference ($) ; 0 = solde au premier demarrage (memorise)
input bool   InpRepartir       = false;      // true = repartir apres un objectif atteint
input bool   InpAchats         = true;       // Autoriser les achats
input bool   InpVentes         = true;       // Autoriser les ventes
input double InpRuinePct       = 0.0;        // Arret si l'equite tombe de X % sous le depot de reference (0 = jamais)
input double InpMaxDailyLossPct= 0.0;        // Arret si la perte du jour atteint X % (0 = jamais)
input double InpMaxTotalDDPct  = 0.0;        // Arret si le drawdown depuis le sommet atteint X % (0 = jamais)
input double InpMaxSpreadPts   = 0.0;        // Refus d'entree si le spread depasse X points (0 = pas de plafond)
input bool   InpAllowOvernight = true;       // false = pas d'entree et fermeture a partir de InpFlattenHour
input int    InpFlattenHour    = 22;         // Heure serveur de fermeture si overnight interdit

input group "=== Journaux ==="
input bool   InpJournalCsv     = true;       // Ecrire les trades (Common\Files)
input string InpPrefixe        = "ELAN";     // Prefixe des fichiers
input string InpPrefixeTest    = "BT_";      // Ajoute DANS LE TESTEUR (jamais en direct)

CTrade   g_trade;
datetime g_derBarre = 0;           // derniere bougie de la TF deja traitee
datetime g_barreSortie = 0;        // bougie de la derniere sortie
datetime g_entreeBarre = 0;        // bougie d'entree de la position en cours (sortie au temps)
bool     g_reelOuverte = false;
// position virtuelle (mode signaux seulement)
int      g_vSens = 0;
double   g_vEntree = 0, g_vSl = 0, g_vTp = 0;
datetime g_vTemps = 0;
// objectif de retrait
double   g_ref = 0;
bool     g_arrete = false;
int      g_nbEntrees = 0, g_nbSl = 0, g_nbTp = 0, g_nbTemps = 0, g_nbSignaux = 0;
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
string Gv(string q)  { return("ELAN_" + (string)InpMagic + "_" + q); }

ENUM_TIMEFRAMES Tf(int m)
  {
   switch(m)
     { case 1: return(PERIOD_M1);   case 5: return(PERIOD_M5);   case 15: return(PERIOD_M15);
       case 30: return(PERIOD_M30); case 60: return(PERIOD_H1);  case 240: return(PERIOD_H4); }
   return(PERIOD_CURRENT);
  }

//+------------------------------------------------------------------+
//| ATR simple de la bougie r[i] : moyenne des InpAtrLen vrais ecarts |
//| jusqu'a i inclus (comme atr_sma du banc)                          |
//+------------------------------------------------------------------+
double Atr(const MqlRates &r[], int i)
  {
   if(i - InpAtrLen < 0) return(0.0);
   double s = 0;
   for(int j = i - InpAtrLen + 1; j <= i; j++)
      s += MathMax(r[j].high - r[j].low,
           MathMax(MathAbs(r[j].high - r[j-1].close), MathAbs(r[j].low - r[j-1].close)));
   return(s / InpAtrLen);
  }

//+------------------------------------------------------------------+
//| Signal sur la derniere bougie FERMEE : rend +1, -1 ou 0, et l'ATR |
//| de cette bougie (taille des stops)                                |
//+------------------------------------------------------------------+
int Signal(double &atr)
  {
   int besoin = InpAtrLen + InpExcesBougies + 4;
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, Tf(InpTF), 1, besoin, r);     // bougies fermees, la plus recente en dernier
   if(n < besoin) return(0);
   int i = n - 1;
   atr = Atr(r, i);
   if(atr <= 0.0) return(0);
   if(InpSignal == 1)
     {
      double a0 = Atr(r, i - 1);
      double et = r[i].high - r[i].low;
      if(a0 <= 0.0 || et <= 0.0 || et <= InpGrosseAtr * a0) return(0);
      if((r[i].close - r[i].low) / et >= InpGrosseExtreme) return(1);
      if((r[i].high - r[i].close) / et >= InpGrosseExtreme) return(-1);
      return(0);
     }
   double mv = r[i].close - r[i - InpExcesBougies].close;
   if(mv > InpExcesAtr * atr) return(1);
   if(mv < -InpExcesAtr * atr) return(-1);
   return(0);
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

void FinVirtuelle(double sortie, string motif)
  {
   double d = MathAbs(g_vEntree - g_vSl);
   double r = (d > 0) ? (g_vSens > 0 ? sortie - g_vEntree : g_vEntree - sortie) / d : 0.0;
   g_totalR += r;
   if(motif == "SL") g_nbSl++; else if(motif == "TP") g_nbTp++; else g_nbTemps++;
   Ecrire("trades", "entree;sens;prix;sl;tp;sortie;motif;prix_sortie;r",
          T(g_vTemps) + ";" + (g_vSens > 0 ? "ACHAT" : "VENTE") + ";" + P(g_vEntree) + ";" + P(g_vSl) + ";" + P(g_vTp) + ";" +
          T(TimeCurrent()) + ";" + motif + ";" + P(sortie) + ";" + DoubleToString(r, 4));
   g_vSens = 0;
   g_barreSortie = iTime(_Symbol, Tf(InpTF), 0);
  }

bool ObjectifAtteint()
  {
   if(!InpTradeEnabled || InpObjectifPct <= 0.0 || g_ref <= 0.0) return(false);
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq < g_ref * (1.0 + InpObjectifPct / 100.0)) return(false);
   ulong t = NotrePosition();
   if(t != 0 && !g_trade.PositionClose(t)) return(false);
   g_arrete = true;
   GlobalVariableSet(Gv("arrete"), 1.0);
   string m = StringFormat("ELAN : OBJECTIF ATTEINT. Equite %.2f >= %.2f (depot %.2f + %.0f %%). Robot ARRETE : retire tes profits. "
                           "Pour repartir : InpRepartir = true.", eq, g_ref * (1.0 + InpObjectifPct / 100.0), g_ref, InpObjectifPct);
   Print(m);
   if(!MQLInfoInteger(MQL_TESTER)) Alert(m);
   Ecrire("objectif", "temps;reference;equite", T(TimeCurrent()) + ";" + DoubleToString(g_ref, 2) + ";" + DoubleToString(eq, 2));
   return(true);
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   if(Tf(InpTF) == PERIOD_CURRENT)
     { Print("ELAN : InpTF doit valoir 1, 5, 15, 30, 60 ou 240"); return(INIT_PARAMETERS_INCORRECT); }
   if((InpSignal != 1 && InpSignal != 2) || InpSlAtr <= 0 || InpTpAtr < 0 || InpBougiesMax < 1 || InpAtrLen < 2 ||
      InpExcesBougies < 1 || InpRisquePct <= 0 || InpRisquePct > 50 || InpObjectifPct < 0 || InpDepotRef < 0)
     { Print("ELAN : reglages incoherents"); return(INIT_PARAMETERS_INCORRECT); }
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(InpDeviationPts);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_derBarre = iTime(_Symbol, Tf(InpTF), 0);       // pas d'entree sur une bougie deja commencee
   ulong t = NotrePosition();
   g_reelOuverte = (t != 0);
   if(t != 0 && PositionSelectByTicket(t))           // apres un redemarrage : la sortie au temps repart de l'heure d'entree
      g_entreeBarre = iTime(_Symbol, Tf(InpTF), iBarShift(_Symbol, Tf(InpTF), (datetime)PositionGetInteger(POSITION_TIME)));

   if(InpRepartir) { GlobalVariableDel(Gv("arrete")); GlobalVariableDel(Gv("ref")); }
   g_arrete = GlobalVariableCheck(Gv("arrete"));
   if(InpDepotRef > 0.0) g_ref = InpDepotRef;
   else
     {
      if(!GlobalVariableCheck(Gv("ref"))) GlobalVariableSet(Gv("ref"), AccountInfoDouble(ACCOUNT_BALANCE));
      g_ref = GlobalVariableGet(Gv("ref"));
     }
   PrintFormat("ELAN : %s, %s M%d, SL %.2f ATR, TP %.2f ATR, sortie apres %d bougies, risque %.2f %%, objectif %+.0f %% sur %.2f%s",
               InpTradeEnabled ? "TRADING" : "SIGNAUX SEULEMENT",
               InpSignal == 1 ? StringFormat("grosse bougie > %.1f ATR", InpGrosseAtr)
                              : StringFormat("exces %d bougies > %.1f ATR", InpExcesBougies, InpExcesAtr),
               InpTF, InpSlAtr, InpTpAtr, InpBougiesMax, InpRisquePct, InpObjectifPct, g_ref,
               g_arrete ? " -- ARRETE (objectif deja atteint ; InpRepartir = true pour repartir)" : "");
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   PrintFormat("ELAN : %d signaux, %d entrees, sorties : %d SL, %d TP, %d au temps%s",
               g_nbSignaux, g_nbEntrees, g_nbSl, g_nbTp, g_nbTemps,
               InpTradeEnabled ? "" : StringFormat(", total virtuel %+.1f R", g_totalR));
  }

//+------------------------------------------------------------------+
void OnTick()
  {
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0.0 || bid <= 0.0) return;
   if(g_arrete) return;
   if(QgCompteStop(InpTradeEnabled, g_ref, InpObjectifPct, InpRuinePct, InpMaxDailyLossPct, InpMaxTotalDDPct,
                   InpMagic, g_arrete, Gv(""))) return;
   if(ObjectifAtteint()) return;
   if(QgOvernightBlocked(InpAllowOvernight, InpFlattenHour))
     {
      if(InpTradeEnabled)
        {
         ulong tflat = NotrePosition();
         if(tflat != 0) g_trade.PositionClose(tflat);
        }
      return;
     }
   ENUM_TIMEFRAMES tf = Tf(InpTF);
   datetime barre = iTime(_Symbol, tf, 0);
   if(barre == 0) return;
   datetime limite = g_entreeBarre + (datetime)InpBougiesMax * PeriodSeconds(tf);

   // 1. la position en cours : SL / TP chez le courtier (ou virtuels), et sortie au temps
   if(InpTradeEnabled)
     {
      ulong t = NotrePosition();
      if(g_reelOuverte && t == 0) g_barreSortie = barre;          // vient de sortir (SL ou TP du courtier)
      g_reelOuverte = (t != 0);
      if(t != 0)
        {
         if(TimeCurrent() >= limite)
           {
            if(g_trade.PositionClose(t)) { g_nbTemps++; g_reelOuverte = false; g_barreSortie = barre; }
           }
         return;
        }
     }
   else if(g_vSens != 0)
     {
      // memes declencheurs que le courtier : achat sort sur le bid, vente sur le ask ; SL avant TP
      if(g_vSens > 0)
        {
         if(bid <= g_vSl) FinVirtuelle(bid, "SL");
         else if(g_vTp > 0 && bid >= g_vTp) FinVirtuelle(bid, "TP");
         else if(TimeCurrent() >= limite) FinVirtuelle(bid, "TEMPS");
        }
      else
        {
         if(ask >= g_vSl) FinVirtuelle(ask, "SL");
         else if(g_vTp > 0 && ask <= g_vTp) FinVirtuelle(ask, "TP");
         else if(TimeCurrent() >= limite) FinVirtuelle(ask, "TEMPS");
        }
      if(g_vSens != 0) return;
     }

   // 2. entree : une seule fois par bougie, a son ouverture, et pas sur la bougie d'une sortie
   if(barre == g_derBarre) return;
   g_derBarre = barre;
   if(barre <= g_barreSortie) return;
   double atr = 0.0;
   int sens = Signal(atr);
   if(sens == 0) return;
   g_nbSignaux++;
   if((sens > 0 && !InpAchats) || (sens < 0 && !InpVentes)) return;
   if(!QgSpreadOK(InpMaxSpreadPts)) return;

   double entree = (sens > 0) ? ask : bid;
   double sl = NormalizeDouble(entree - sens * InpSlAtr * atr, _Digits);
   double tp = (InpTpAtr > 0.0) ? NormalizeDouble(entree + sens * InpTpAtr * atr, _Digits) : 0.0;

   if(!InpTradeEnabled)
     {
      g_nbEntrees++;
      g_vSens = sens; g_vEntree = entree; g_vSl = sl; g_vTp = tp; g_vTemps = TimeCurrent(); g_entreeBarre = barre;
      PrintFormat("ELAN SIGNAL %s  entree %s  SL %s  TP %s", sens > 0 ? "ACHAT" : "VENTE", P(entree), P(sl), P(tp));
      return;
     }

   double niveau = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(MathAbs(entree - sl) <= niveau) return;
   double lot = Lot(sens > 0, entree, sl);
   string res;
   if(lot <= 0.0) res = "lot trop petit pour le risque";
   else if(sens > 0 ? g_trade.Buy(lot, _Symbol, 0.0, sl, tp, InpComment)
                    : g_trade.Sell(lot, _Symbol, 0.0, sl, tp, InpComment))
     { res = "ORDRE"; g_reelOuverte = true; g_nbEntrees++; g_entreeBarre = barre; }
   else res = "refus courtier " + (string)g_trade.ResultRetcode();
   Ecrire("ordres", "temps;sens;prix;sl;tp;atr;lot;resultat",
          T(TimeCurrent()) + ";" + (sens > 0 ? "ACHAT" : "VENTE") + ";" + P(entree) + ";" + P(sl) + ";" + P(tp) + ";" +
          P(atr) + ";" + DoubleToString(lot, 2) + ";" + res);
  }
//+------------------------------------------------------------------+
