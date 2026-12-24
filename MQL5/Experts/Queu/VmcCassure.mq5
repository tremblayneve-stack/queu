//+------------------------------------------------------------------+
//|                                                 VmcCassure.mq5   |
//|                                                             Queu |
//|                                                                  |
//|  VMC CASSURE -- l'indicateur "MTF LRC + VMC" de l'utilisateur,   |
//|  joue dans le sens INVERSE (on suit la sortie du canal)          |
//|                                                                  |
//|  Les points de l'indicateur, calcules a la fermeture de chaque   |
//|  bougie M30 sur les bougies FERMEES M5, M15 et M30 (sans         |
//|  repeinture) :                                                   |
//|   - canal = linreg(close, 200) +/- 2 x ecart-type du prix        |
//|   - WaveTrend VMC 9/12/3 sur hlc3 ; survente -60, zone chaude -45|
//|   - JAUNE : prix sous le canal sur 2 TF, zone chaude sur >= 2,   |
//|     aucune survente ; BLEU : sous le canal sur 3 TF, survente    |
//|     sur >= 2, pas de point vert ; VERT : sous le canal sur 3 TF, |
//|     survente sur 3, point vert sur une TF. Ventes : l'inverse.   |
//|  L'indicateur ACHETE au bas du canal. Le banc a mesure que       |
//|  c'est perdant ; ce robot fait l'INVERSE (InpSens = -1) : point  |
//|  d'achat -> VENTE, point de vente -> ACHAT.                      |
//|  Entree a l'ouverture de la bougie M30 suivante.                 |
//|  SL = meche de la bougie du point (cote oppose au trade),        |
//|  TP = InpTpDollars, sortie au temps apres InpBougiesMax bougies. |
//|  UNE position, AUCUN renfort.                                    |
//|  Lots : fixes par couleur (InpLotBleu / Jaune / Vert) ou risque %|
//|  Option : objectif de retrait (arret a +X % pour retirer).       |
//|                                                                  |
//|  Logique identique au banc : tools/banc_vmc.py, jeu de signaux   |
//|  "5/15/30 lrc200", entree directe, sens suivre, sortie X1.       |
//|  Mesures (docs/BANC_VMC.md) : PF 1,62 en 2025 (78 trades), 1,33  |
//|  en 2026 (88), 1,20 avec frais majores ; PF > 1 dans les mois    |
//|  haussiers ET baissiers des deux annees. N'A PAS passe tous les  |
//|  criteres (ne bat pas assez le hasard, peu de trades).           |
//|  Par defaut : SIGNAUX SEULEMENT (InpTradeEnabled = false).       |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#property description "VMC cassure : points MTF LRC + VMC (5/15/30, canal 200), sens inverse, SL meche, TP 200 $"

#include <Trade/Trade.mqh>
#include <Queu/QuantGuards.mqh>

input group "=== General ==="
input bool   InpTradeEnabled   = false;      // Trading (false = SIGNAUX SEULEMENT, position virtuelle)
input ulong  InpMagic          = 20261290;   // Numero magique (unique dans le depot)
input string InpComment        = "VMCC";     // Commentaire des ordres
input ulong  InpDeviationPts   = 200;        // Glissement accepte (points)

input group "=== Indicateur (valeurs mesurees : ne pas changer avant le test) ==="
input int    InpTf1            = 5;          // TF 1 (minutes)
input int    InpTf2            = 15;         // TF 2 (minutes)
input int    InpTf3            = 30;         // TF 3 = TF de decision (minutes, la plus grande)
input int    InpLrcLen         = 200;        // Longueur du canal
input double InpLrcMult        = 2.0;        // Largeur (ecarts-types du prix)
input int    InpWtCh           = 9;          // WT channel length
input int    InpWtAvg          = 12;         // WT average length
input int    InpWtMa           = 3;          // WT MA length
input double InpOs             = -60;        // Survente (wt2 <=) ; surachat = l'oppose
input double InpWarmOs         = -45;        // Zone chaude achat (entre -45 et -60) ; vente = l'oppose
input int    InpHisto          = 600;        // Bougies lues pour le WaveTrend (les moyennes ont oublie leur depart)
input int    InpSens           = -1;         // -1 = INVERSE de l'indicateur (mesure), +1 = comme l'indicateur

input group "=== Sorties (valeurs mesurees) ==="
input double InpTpDollars      = 200.0;      // TP en prix (200 = 200 $ sur le BTC)
input int    InpBougiesMax     = 96;         // Sortie au temps apres X bougies de la TF de decision
input double InpSlMinAtr       = 0.1;        // Pas de trade si la meche est a moins de X ATR (Wilder 14)

input group "=== Taille et retrait ==="
input int    InpModeLot        = 1;          // 1 = lots fixes par couleur, 2 = risque % du solde
input double InpLotBleu        = 0.2;        // Lot du point bleu (banc : lots egaux > 0,1 / 0,2 / 0,3)
input double InpLotJaune       = 0.2;        // Lot du point jaune
input double InpLotVert        = 0.2;        // Lot du point vert / rouge
input double InpRisquePct      = 0.5;        // Mode 2 : risque par trade (% du solde), perte au SL
input double InpObjectifPct    = 0.0;        // Objectif : +X % sur le depot de reference -> tout fermer et ARRETER (0 = jamais)
input double InpDepotRef       = 0.0;        // Depot de reference ($) ; 0 = solde au premier demarrage (memorise)
input bool   InpRepartir       = false;      // true = repartir apres un objectif atteint
input bool   InpAchats         = true;       // Autoriser les achats
input bool   InpVentes         = true;       // Autoriser les ventes
input double InpRuinePct       = 0.0;        // Arret si l'equite tombe de X % sous le depot de reference
input double InpMaxDailyLossPct= 0.0;        // Arret si la perte du jour atteint X %
input double InpMaxTotalDDPct  = 0.0;        // Arret si le drawdown depuis le sommet atteint X %
input double InpMaxSpreadPts   = 0.0;        // Refus d'entree si spread > X points
input bool   InpAllowOvernight = true;       // false = fermer a partir de InpFlattenHour
input int    InpFlattenHour    = 22;         // Heure serveur

input group "=== Journaux ==="
input bool   InpJournalCsv     = true;       // Ecrire les trades (Common\Files)
input string InpPrefixe        = "VMCC";     // Prefixe des fichiers
input string InpPrefixeTest    = "BT_";      // Ajoute DANS LE TESTEUR (jamais en direct)

CTrade   g_trade;
datetime g_derBarre = 0, g_barreSortie = 0, g_entreeBarre = 0;
bool     g_reelOuverte = false;
int      g_vSens = 0;
double   g_vEntree = 0, g_vSl = 0, g_vTp = 0;
datetime g_vTemps = 0;
string   g_vCouleur = "";
double   g_ref = 0;
bool     g_arrete = false;
int      g_nbEntrees = 0, g_nbSl = 0, g_nbTp = 0, g_nbTemps = 0, g_nbPoints = 0;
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
string Gv(string q)  { return("VMCC_" + (string)InpMagic + "_" + q); }

ENUM_TIMEFRAMES Tf(int m)
  {
   switch(m)
     { case 1: return(PERIOD_M1);   case 5: return(PERIOD_M5);   case 15: return(PERIOD_M15);
       case 30: return(PERIOD_M30); case 60: return(PERIOD_H1);  case 240: return(PERIOD_H4); }
   return(PERIOD_CURRENT);
  }

//+------------------------------------------------------------------+
//| Etat d'une TF sur sa derniere bougie FERMEE                       |
//+------------------------------------------------------------------+
struct EtatTf { bool ok, bot, top, os, ob, warmB, warmS, vert, rouge; };

double Ema(double prev, double v, int n, bool premier) { return(premier ? v : prev + 2.0 / (n + 1) * (v - prev)); }

bool Etat(int tfm, EtatTf &e)
  {
   e.ok = false;
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, Tf(tfm), 1, MathMax(InpHisto, InpLrcLen), r);   // fermees, la plus recente en dernier
   if(n < InpLrcLen || n < 50) return(false);
   int i = n - 1;
   // canal : linreg(close, L, 0) +/- mult x ecart-type de population du prix
   int L = InpLrcLen;
   double sx = 0, sy = 0, sxx = 0, sxy = 0;
   for(int k = 0; k < L; k++) { double y = r[i - L + 1 + k].close; sx += k; sy += y; sxx += (double)k * k; sxy += k * y; }
   double den = L * sxx - sx * sx;
   if(MathAbs(den) < 1e-12) return(false);
   double a = (L * sxy - sx * sy) / den, b = (sy - a * sx) / L, mid = a * (L - 1) + b, moy = sy / L, v = 0;
   for(int k = 0; k < L; k++) { double d = r[i - L + 1 + k].close - moy; v += d * d; }
   double sd = MathSqrt(v / L);
   e.bot = r[i].close <= mid - InpLrcMult * sd;
   e.top = r[i].close >= mid + InpLrcMult * sd;
   // WaveTrend sur hlc3, depuis le debut de la fenetre
   double esa = 0, de = 0, wt1 = 0, w1[];
   ArrayResize(w1, n);
   for(int k = 0; k < n; k++)
     {
      double src = (r[k].high + r[k].low + r[k].close) / 3.0;
      esa = Ema(esa, src, InpWtCh, k == 0);
      de  = Ema(de, MathAbs(src - esa), InpWtCh, k == 0);
      double ci = (de > 0) ? (src - esa) / (0.015 * de) : 0.0;
      wt1 = Ema(wt1, ci, InpWtAvg, k == 0);
      w1[k] = wt1;
     }
   double wt2 = 0, wt2p = 0;
   for(int k = 0; k < InpWtMa; k++) { wt2 += w1[i - k]; wt2p += w1[i - 1 - k]; }
   wt2 /= InpWtMa; wt2p /= InpWtMa;
   double a1 = w1[i], a0 = w1[i - 1];
   bool croise = (a1 > wt2 && a0 < wt2p) || (a1 < wt2 && a0 > wt2p);
   e.vert  = croise && wt2 - a1 <= 0 && wt2 <= InpOs;
   e.rouge = croise && wt2 - a1 >= 0 && wt2 >= -InpOs;
   e.os = wt2 <= InpOs;  e.ob = wt2 >= -InpOs;
   e.warmB = wt2 <= InpWarmOs && wt2 > InpOs;
   e.warmS = wt2 >= -InpWarmOs && wt2 < -InpOs;
   e.ok = true;
   return(true);
  }

//+------------------------------------------------------------------+
//| Point sur la derniere bougie de decision fermee : sens de         |
//| l'INDICATEUR (+1 achat au bas, -1 vente au haut) et couleur       |
//+------------------------------------------------------------------+
int Point(string &couleur)
  {
   EtatTf e[3];
   int tfs[3]; tfs[0] = InpTf1; tfs[1] = InpTf2; tfs[2] = InpTf3;
   int bot = 0, top = 0, osn = 0, obn = 0, wb = 0, ws = 0;
   bool g = false, rr = false;
   for(int k = 0; k < 3; k++)
     {
      if(!Etat(tfs[k], e[k])) return(0);
      bot += e[k].bot; top += e[k].top; osn += e[k].os; obn += e[k].ob; wb += e[k].warmB; ws += e[k].warmS;
      g = g || e[k].vert; rr = rr || e[k].rouge;
     }
   string cb = (bot == 3 && osn == 3 && g) ? "vert" : (bot == 3 && osn >= 2 && !g) ? "bleu" :
               (bot == 2 && wb >= 2 && osn == 0) ? "jaune" : "";
   string cs = (top == 3 && obn == 3 && rr) ? "vert" : (top == 3 && obn >= 2 && !rr) ? "bleu" :
               (top == 2 && ws >= 2 && obn == 0) ? "jaune" : "";
   if(cb != "" && cs != "") cb = "";
   if(cb != "") { couleur = cb; return(1); }
   if(cs != "") { couleur = cs; return(-1); }
   return(0);
  }

double AtrWilder(int tfm)
  {
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, Tf(tfm), 1, InpHisto, r);
   if(n < 20) return(0.0);
   double a = 0;
   for(int k = 0; k < n; k++)
     {
      double tr = (k == 0) ? r[0].high - r[0].low
                : MathMax(r[k].high - r[k].low, MathMax(MathAbs(r[k].high - r[k-1].close), MathAbs(r[k].low - r[k-1].close)));
      if(k < 14) { a += tr; if(k == 13) a /= 14; }
      else a = (a * 13 + tr) / 14;
     }
   return(a);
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

double LotCouleur(string c)
  {
   double l = (c == "vert") ? InpLotVert : (c == "jaune") ? InpLotJaune : InpLotBleu;
   double pas = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   l = MathFloor(l / pas) * pas;
   return(l < vmin ? 0.0 : l);
  }

void FinVirtuelle(double sortie, string motif)
  {
   double d = MathAbs(g_vEntree - g_vSl);
   double r = (d > 0) ? (g_vSens > 0 ? sortie - g_vEntree : g_vEntree - sortie) / d : 0.0;
   g_totalR += r;
   if(motif == "SL") g_nbSl++; else if(motif == "TP") g_nbTp++; else g_nbTemps++;
   Ecrire("trades", "entree;sens;couleur;prix;sl;tp;sortie;motif;prix_sortie;r",
          T(g_vTemps) + ";" + (g_vSens > 0 ? "ACHAT" : "VENTE") + ";" + g_vCouleur + ";" + P(g_vEntree) + ";" + P(g_vSl) + ";" +
          P(g_vTp) + ";" + T(TimeCurrent()) + ";" + motif + ";" + P(sortie) + ";" + DoubleToString(r, 4));
   g_vSens = 0;
   g_barreSortie = iTime(_Symbol, Tf(InpTf3), 0);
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
   string m = StringFormat("VMCC : OBJECTIF ATTEINT. Equite %.2f >= %.2f (depot %.2f + %.0f %%). Robot ARRETE : retire tes profits. "
                           "Pour repartir : InpRepartir = true.", eq, g_ref * (1.0 + InpObjectifPct / 100.0), g_ref, InpObjectifPct);
   Print(m);
   if(!MQLInfoInteger(MQL_TESTER)) Alert(m);
   Ecrire("objectif", "temps;reference;equite", T(TimeCurrent()) + ";" + DoubleToString(g_ref, 2) + ";" + DoubleToString(eq, 2));
   return(true);
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   if(Tf(InpTf1) == PERIOD_CURRENT || Tf(InpTf2) == PERIOD_CURRENT || Tf(InpTf3) == PERIOD_CURRENT ||
      InpTf3 % InpTf1 != 0 || InpTf3 % InpTf2 != 0 || InpTf3 < InpTf2 || InpTf2 < InpTf1)
     { Print("VMCC : les TF doivent etre 1/5/15/30/60/240, croissantes, et diviser la TF 3"); return(INIT_PARAMETERS_INCORRECT); }
   if(InpLrcLen < 20 || InpHisto < 200 || InpTpDollars <= 0 || InpBougiesMax < 1 || (InpSens != 1 && InpSens != -1) ||
      (InpModeLot != 1 && InpModeLot != 2) || InpRisquePct <= 0 || InpRisquePct > 50 || InpObjectifPct < 0 || InpDepotRef < 0)
     { Print("VMCC : reglages incoherents"); return(INIT_PARAMETERS_INCORRECT); }
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(InpDeviationPts);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_derBarre = iTime(_Symbol, Tf(InpTf3), 0);
   ulong t = NotrePosition();
   g_reelOuverte = (t != 0);
   if(t != 0 && PositionSelectByTicket(t))
      g_entreeBarre = iTime(_Symbol, Tf(InpTf3), iBarShift(_Symbol, Tf(InpTf3), (datetime)PositionGetInteger(POSITION_TIME)));
   if(InpRepartir) { GlobalVariableDel(Gv("arrete")); GlobalVariableDel(Gv("ref")); }
   g_arrete = GlobalVariableCheck(Gv("arrete"));
   if(InpDepotRef > 0.0) g_ref = InpDepotRef;
   else
     {
      if(!GlobalVariableCheck(Gv("ref"))) GlobalVariableSet(Gv("ref"), AccountInfoDouble(ACCOUNT_BALANCE));
      g_ref = GlobalVariableGet(Gv("ref"));
     }
   PrintFormat("VMCC : %s, TF %d/%d/%d, canal %d, sens %s, TP %.0f, sortie apres %d bougies, lots %s, objectif %+.0f %% sur %.2f%s",
               InpTradeEnabled ? "TRADING" : "SIGNAUX SEULEMENT", InpTf1, InpTf2, InpTf3, InpLrcLen,
               InpSens < 0 ? "INVERSE de l indicateur" : "comme l indicateur", InpTpDollars, InpBougiesMax,
               InpModeLot == 1 ? StringFormat("bleu %.2f jaune %.2f vert %.2f", InpLotBleu, InpLotJaune, InpLotVert)
                               : StringFormat("risque %.2f %%", InpRisquePct), InpObjectifPct, g_ref,
               g_arrete ? " -- ARRETE (objectif deja atteint ; InpRepartir = true pour repartir)" : "");
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   PrintFormat("VMCC : %d points, %d entrees, sorties : %d SL, %d TP, %d au temps%s",
               g_nbPoints, g_nbEntrees, g_nbSl, g_nbTp, g_nbTemps,
               InpTradeEnabled ? "" : StringFormat(", total virtuel %+.1f R", g_totalR));
  }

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
   ENUM_TIMEFRAMES tf = Tf(InpTf3);
   datetime barre = iTime(_Symbol, tf, 0);
   if(barre == 0) return;
   datetime limite = g_entreeBarre + (datetime)InpBougiesMax * PeriodSeconds(tf);

   if(InpTradeEnabled)
     {
      ulong t = NotrePosition();
      if(g_reelOuverte && t == 0) g_barreSortie = barre;
      g_reelOuverte = (t != 0);
      if(t != 0)
        {
         if(TimeCurrent() >= limite && g_trade.PositionClose(t)) { g_nbTemps++; g_reelOuverte = false; g_barreSortie = barre; }
         return;
        }
     }
   else if(g_vSens != 0)
     {
      if(g_vSens > 0)
        {
         if(bid <= g_vSl) FinVirtuelle(bid, "SL");
         else if(bid >= g_vTp) FinVirtuelle(bid, "TP");
         else if(TimeCurrent() >= limite) FinVirtuelle(bid, "TEMPS");
        }
      else
        {
         if(ask >= g_vSl) FinVirtuelle(ask, "SL");
         else if(ask <= g_vTp) FinVirtuelle(ask, "TP");
         else if(TimeCurrent() >= limite) FinVirtuelle(ask, "TEMPS");
        }
      if(g_vSens != 0) return;
     }

   if(barre == g_derBarre) return;
   g_derBarre = barre;
   if(barre <= g_barreSortie) return;
   string coul = "";
   int s = Point(coul);
   if(s == 0) return;
   g_nbPoints++;
   int sens = s * InpSens;
   if((sens > 0 && !InpAchats) || (sens < 0 && !InpVentes)) return;
   if(!QgSpreadOK(InpMaxSpreadPts)) return;
   // la bougie du point = la derniere bougie de decision fermee ; SL a sa meche, cote oppose au trade
   double hautP = iHigh(_Symbol, tf, 1), basP = iLow(_Symbol, tf, 1), fermP = iClose(_Symbol, tf, 1);
   double ext = (sens > 0) ? basP : hautP;
   double d = sens * (fermP - ext);
   double atr = AtrWilder(InpTf3);
   if(atr <= 0.0 || d <= InpSlMinAtr * atr) return;
   double entree = (sens > 0) ? ask : bid;
   double sl = NormalizeDouble(entree - sens * d, _Digits);
   double tp = NormalizeDouble(entree + sens * InpTpDollars, _Digits);

   if(!InpTradeEnabled)
     {
      g_nbEntrees++;
      g_vSens = sens; g_vEntree = entree; g_vSl = sl; g_vTp = tp; g_vTemps = TimeCurrent(); g_entreeBarre = barre; g_vCouleur = coul;
      PrintFormat("VMCC SIGNAL %s (point %s)  entree %s  SL %s  TP %s", sens > 0 ? "ACHAT" : "VENTE", coul, P(entree), P(sl), P(tp));
      return;
     }
   double niveau = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(MathAbs(entree - sl) <= niveau) return;
   double lot = (InpModeLot == 1) ? LotCouleur(coul) : Lot(sens > 0, entree, sl);
   string res;
   if(lot <= 0.0) res = "lot trop petit";
   else if(sens > 0 ? g_trade.Buy(lot, _Symbol, 0.0, sl, tp, InpComment + " " + coul)
                    : g_trade.Sell(lot, _Symbol, 0.0, sl, tp, InpComment + " " + coul))
     { res = "ORDRE"; g_reelOuverte = true; g_nbEntrees++; g_entreeBarre = barre; }
   else res = "refus courtier " + (string)g_trade.ResultRetcode();
   Ecrire("ordres", "temps;sens;couleur;prix;sl;tp;lot;resultat",
          T(TimeCurrent()) + ";" + (sens > 0 ? "ACHAT" : "VENTE") + ";" + coul + ";" + P(entree) + ";" + P(sl) + ";" + P(tp) + ";" +
          DoubleToString(lot, 2) + ";" + res);
  }
//+------------------------------------------------------------------+
