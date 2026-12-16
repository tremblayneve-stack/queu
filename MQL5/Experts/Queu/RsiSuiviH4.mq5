//+------------------------------------------------------------------+
//|                                                 RsiSuiviH4.mq5   |
//|                                                             Queu |
//|                                                                  |
//|  RSI SUIVI H4 -- suivre la force sur le BTC                      |
//|                                                                  |
//|  La seule idee du depot qui a passe un test decide a l'avance,   |
//|  sur une periode jamais vue (registre, section 23) :             |
//|                                                                  |
//|   A la cloture de chaque bougie H4 :                             |
//|    - RSI 14 > 70 -> ACHAT ; RSI 14 < 30 -> VENTE.                |
//|      Une entree a CHAQUE bougie qui remplit la condition : les   |
//|      positions peuvent se chevaucher (c'est ce qui a ete mesure).|
//|    - stop : sous le plus bas de la bougie - 0,15 ATR (au-dessus  |
//|      du plus haut a la vente), borne entre 1,0 et 2,5 ATR 14.    |
//|    - AUCUN objectif. Sortie au stop, ou apres 24 bougies H4      |
//|      (96 heures).                                                |
//|                                                                  |
//|  RSI et ATR sont calcules ICI (lissage de Wilder), comme dans le |
//|  test : l'iATR de MT5 est une moyenne simple, pas du Wilder.     |
//|                                                                  |
//|  Simulateur identique : tools/rsi_suivi_sim.py                   |
//|  Par defaut : SIGNAUX SEULEMENT (InpTradeEnabled = false).       |
//|                                                                  |
//|  ATTENTION : un ecart contre le hasard a ete mesure en Python.   |
//|  Il n'est PAS prouve qu'il survive aux frais reels dans le       |
//|  testeur MT5. A mesurer avant tout argent reel.                  |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#property description "RSI suivi H4 (BTC) : RSI 14 > 70 achat, < 30 vente, stop ATR, sortie a 24 bougies"

#include <Trade/Trade.mqh>

input group "=== General ==="
input bool   InpTradeEnabled   = false;      // Trading (false = SIGNAUX SEULEMENT)
input ulong  InpMagic          = 20261230;   // Numero magique (unique dans le depot)
input string InpComment        = "RSIH4";    // Commentaire des ordres
input ulong  InpDeviationPts   = 200;        // Glissement accepte (points)

input group "=== Regle (valeurs du test : NE PAS CHANGER) ==="
input int    InpRsiLen         = 14;         // Periode du RSI
input double InpRsiHaut        = 70.0;       // RSI au-dessus -> achat
input double InpRsiBas         = 30.0;       // RSI en dessous -> vente
input int    InpAtrLen         = 14;         // Periode de l'ATR
input double InpSlBufferAtr    = 0.15;       // Marge du stop au-dela de la bougie (ATR)
input double InpSlMinAtr       = 1.0;        // Distance de stop minimum (ATR)
input double InpSlMaxAtr       = 2.5;        // Distance de stop maximum (ATR)
input int    InpBarresMax      = 24;         // Sortie apres N bougies H4

input group "=== Risque ==="
input double InpRisquePct      = 0.25;       // Risque par trade (% du solde)
input int    InpMaxPositions   = 0;          // Positions ouvertes max (0 = sans limite, comme le test)
input bool   InpAchats         = true;       // Autoriser les achats
input bool   InpVentes         = true;       // Autoriser les ventes

input group "=== Journaux ==="
input bool   InpJournalCsv     = true;       // Ecrire signaux et trades (Common\Files)
input string InpPrefixe        = "RSIH4";    // Prefixe des fichiers
input string InpPrefixeTest    = "BT_";      // Ajoute DANS LE TESTEUR (jamais en direct)
input int    InpHistBarres     = 1000;       // Bougies H4 pour amorcer RSI et ATR

#define TF_TRAVAIL PERIOD_H4

CTrade   g_trade;
datetime g_derniereBougie = 0;
int      g_nbSignaux = 0, g_nbOrdres = 0, g_nbTemps = 0;

//+------------------------------------------------------------------+
//| Outils                                                            |
//+------------------------------------------------------------------+
string Fichier(string quoi)
  {
   string p = (MQLInfoInteger(MQL_TESTER) ? InpPrefixeTest : "") + InpPrefixe;
   return(p + "_" + _Symbol + "_" + quoi + ".csv");
  }

void Ecrire(string quoi, string entete, string ligne)
  {
   if(!InpJournalCsv || MQLInfoInteger(MQL_OPTIMIZATION)) return;
   string f = Fichier(quoi);
   int h = FileOpen(f, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ);
   if(h == INVALID_HANDLE) return;
   if(FileSize(h) == 0) FileWriteString(h, entete + "\n");
   FileSeek(h, 0, SEEK_END);
   FileWriteString(h, ligne + "\n");
   FileClose(h);
  }

string T(datetime t) { return(TimeToString(t, TIME_DATE | TIME_MINUTES)); }
string P(double v)   { return(DoubleToString(v, _Digits)); }

//--- vrai range de la bougie i
double Tr(const MqlRates &r[], int i)
  {
   return(MathMax(r[i].high - r[i].low,
                  MathMax(MathAbs(r[i].high - r[i - 1].close), MathAbs(r[i].low - r[i - 1].close))));
  }

//+------------------------------------------------------------------+
//| RSI et ATR de Wilder sur les bougies H4 FERMEES.                  |
//| Les tableaux sont dans l'ordre du temps : [0] = la plus ancienne, |
//| [n-1] = la derniere bougie fermee. Rend les valeurs de [n-1].     |
//+------------------------------------------------------------------+
bool Indicateurs(double &rsi, double &atr, double &haut, double &bas, double &clot)
  {
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, TF_TRAVAIL, 1, InpHistBarres, r);   // a partir de la bougie fermee
   if(n <= MathMax(InpRsiLen, InpAtrLen) + 1) return(false);

   // RSI : moyennes de hausses et de baisses, amorcees par une moyenne simple
   double mg = 0, mp = 0;
   for(int i = 1; i <= InpRsiLen; i++)
     {
      double d = r[i].close - r[i - 1].close;
      if(d > 0) mg += d; else mp -= d;
     }
   mg /= InpRsiLen; mp /= InpRsiLen;
   for(int i = InpRsiLen + 1; i < n; i++)
     {
      double d = r[i].close - r[i - 1].close;
      mg = (mg * (InpRsiLen - 1) + (d > 0 ? d : 0.0)) / InpRsiLen;
      mp = (mp * (InpRsiLen - 1) + (d < 0 ? -d : 0.0)) / InpRsiLen;
     }
   rsi = (mp == 0.0) ? 100.0 : 100.0 - 100.0 / (1.0 + mg / mp);

   // ATR : vrai range, amorce par une moyenne simple des InpAtrLen premiers
   double a = 0;
   for(int i = 1; i <= InpAtrLen; i++) a += Tr(r, i);
   a /= InpAtrLen;
   for(int i = InpAtrLen + 1; i < n; i++) a = (a * (InpAtrLen - 1) + Tr(r, i)) / InpAtrLen;
   atr = a;

   haut = r[n - 1].high; bas = r[n - 1].low; clot = r[n - 1].close;
   return(true);
  }

//+------------------------------------------------------------------+
//| Taille : perte au stop = InpRisquePct % du solde                  |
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

int NosPositions()
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) == (long)InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol) n++;
     }
   return(n);
  }

//+------------------------------------------------------------------+
//| Sortie au temps : la bougie d'ouverture a N bougies d'anciennete  |
//+------------------------------------------------------------------+
void SortiesAuTemps()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != (long)InpMagic || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      datetime ouv = (datetime)PositionGetInteger(POSITION_TIME);
      int age = iBarShift(_Symbol, TF_TRAVAIL, ouv, false);
      if(age < InpBarresMax) continue;
      if(g_trade.PositionClose(t))
        {
         g_nbTemps++;
         Ecrire("trades", "temps;ticket;evenement;detail", T(TimeCurrent()) + ";" + (string)t + ";SORTIE_TEMPS;" + (string)age + " bougies");
        }
     }
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   if(_Period != PERIOD_H4)
      Print("RSIH4 : le graphique n'est pas en H4. Sans importance : le robot lit toujours le H4.");
   if(InpSlMinAtr <= 0 || InpSlMaxAtr < InpSlMinAtr || InpBarresMax < 1 || InpRisquePct <= 0)
     { Print("RSIH4 : reglages incoherents"); return(INIT_PARAMETERS_INCORRECT); }
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(InpDeviationPts);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   PrintFormat("RSIH4 : %s, RSI %d > %.0f achat / < %.0f vente, stop %.2f..%.2f ATR, sortie %d bougies H4, risque %.2f %%",
               InpTradeEnabled ? "TRADING" : "SIGNAUX SEULEMENT", InpRsiLen, InpRsiHaut, InpRsiBas,
               InpSlMinAtr, InpSlMaxAtr, InpBarresMax, InpRisquePct);
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   PrintFormat("RSIH4 : %d signaux, %d ordres, %d sorties au temps", g_nbSignaux, g_nbOrdres, g_nbTemps);
  }

//+------------------------------------------------------------------+
void OnTick()
  {
   datetime b = iTime(_Symbol, TF_TRAVAIL, 0);
   if(b == 0 || b == g_derniereBougie) return;         // une fois par nouvelle bougie H4
   g_derniereBougie = b;

   if(InpTradeEnabled) SortiesAuTemps();               // d'abord les sorties, comme le simulateur

   double rsi, atr, haut, bas, clot;
   if(!Indicateurs(rsi, atr, haut, bas, clot) || atr <= 0.0) return;
   int sens = (rsi > InpRsiHaut) ? 1 : ((rsi < InpRsiBas) ? -1 : 0);
   if(sens == 0) return;
   if((sens > 0 && !InpAchats) || (sens < 0 && !InpVentes)) return;

   double brut = (sens > 0) ? (clot - (bas - InpSlBufferAtr * atr)) : ((haut + InpSlBufferAtr * atr) - clot);
   double dist = MathMin(MathMax(brut, InpSlMinAtr * atr), InpSlMaxAtr * atr);
   g_nbSignaux++;

   string motif = "";
   if(!InpTradeEnabled) motif = "signal seulement";
   else if(InpMaxPositions > 0 && NosPositions() >= InpMaxPositions) motif = "plafond de positions";

   double prix = 0, sl = 0, lot = 0;
   if(motif == "")
     {
      bool achat = (sens > 0);
      prix = achat ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
      // la distance est mesuree depuis la cloture, comme dans le test
      sl = NormalizeDouble(clot - sens * dist, _Digits);
      if((achat && sl >= prix) || (!achat && sl <= prix)) motif = "stop deja depasse";
      else
        {
         lot = Lot(achat, prix, sl);
         if(lot <= 0.0) motif = "lot trop petit pour le risque";
         else if(achat ? g_trade.Buy(lot, _Symbol, 0.0, sl, 0.0, InpComment)
                       : g_trade.Sell(lot, _Symbol, 0.0, sl, 0.0, InpComment))
           { g_nbOrdres++; motif = "ORDRE"; }
         else motif = "refus courtier " + (string)g_trade.ResultRetcode();
        }
     }
   Ecrire("signaux", "bougie;sens;rsi;atr;cloture;stop;distance;lot;resultat",
          T(b - PeriodSeconds(TF_TRAVAIL)) + ";" + (sens > 0 ? "ACHAT" : "VENTE") + ";" + DoubleToString(rsi, 2) + ";" +
          P(atr) + ";" + P(clot) + ";" + P(clot - sens * dist) + ";" + P(dist) + ";" + DoubleToString(lot, 2) + ";" + motif);
   if(!InpTradeEnabled)
      PrintFormat("RSIH4 SIGNAL %s  RSI %.1f  cloture %s  stop %s", sens > 0 ? "ACHAT" : "VENTE", rsi, P(clot), P(clot - sens * dist));
  }
//+------------------------------------------------------------------+
