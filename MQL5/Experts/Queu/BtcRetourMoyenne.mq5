//+------------------------------------------------------------------+
//|                                          BtcRetourMoyenne.mq5    |
//|                                                                  |
//|  BTC : RETOUR A LA MOYENNE APRES CASSURE                         |
//|                                                                  |
//|  Regle, telle qu elle a ete MESUREE (tools/banc_signaux.py,      |
//|  signal "cassure 20 inversee") et non telle qu on l imagine :    |
//|                                                                  |
//|   - a la cloture d une bougie M5, si cette cloture depasse le    |
//|     PLUS HAUT des 20 bougies precedentes -> VENTE ;              |
//|     si elle casse le PLUS BAS des 20 precedentes -> ACHAT ;      |
//|   - stop : extreme de la bougie du signal plus un buffer, borne  |
//|     entre 4,0 et 10,0 fois l ATR M5(14). La structure ne reclame |
//|     que 0,33 ATR de mediane, donc le PLANCHER fait le stop dans  |
//|     la quasi-totalite des cas : en pratique stop = 4,0 x ATR ;   |
//|     ces bornes ne sont pas un choix libre, voir plus bas ;                 |
//|   - objectif unique : 2,2 R. Aucun partiel, aucun break-even,    |
//|     aucun trailing -- la mesure n en comportait pas ;            |
//|   - duree de vie : 24 bougies M5 (2 h), puis sortie au marche.   |
//|                                                                  |
//|  CE QUE CET EA EST, ET CE QU IL N EST PAS                        |
//|                                                                  |
//|  L avantage BRUT du signal est etabli et confirme TROIS fois sur |
//|  des fenetres independantes : +0,0431 R sur 3,5 ans hors         |
//|  echantillon (p = 0,0002, 6 semestres sur 7 positifs), puis      |
//|  +0,0762 R (p = 0,0003) sur une moitie qui n a servi a rien      |
//|  choisir. Le chiffre de +0,1048 que j avais annonce venait de la |
//|  fenetre ayant servi a SELECTIONNER le signal parmi 33 : il      |
//|  etait gonfle, et ne doit plus etre cite.                        |
//|                                                                  |
//|  POURQUOI 4,0 ET 10,0 ATR, ET PAS 1,0 ET 2,5                     |
//|                                                                  |
//|  Le cout est une fraction, spread / 1 R. Elargir le stop augmente|
//|  1 R, donc divise cette fraction -- mais dilue l avantage au     |
//|  meme rythme, l objectif restant a 2,2 R et s eloignant d autant.|
//|  Mesure sur 11 762 entrees : le cout passe de 0,163 R a 0,014 R  |
//|  et le brut de +0,0883 a +0,0072. La courbe a pourtant un        |
//|  OPTIMUM INTERIEUR vers 4 ATR, ou le net vaut -0,0030 R,         |
//|  IC [-0,0182 ; +0,0128] : indistinguable de zero. A 1,0 ATR il   |
//|  valait -0,0745. 4,0 est donc le seul reglage qui amene ce       |
//|  signal au seuil ; 1,0 etait le pire de la liste.                |
//|                                                                  |
//|  Il n est PAS pour autant une tentative de gain : rien n est     |
//|  demontre rentable, le meilleur net reste indistinguable de zero,|
//|  et il manque environ 7 % du spread pour franchir le seuil.      |
//|                                                                  |
//|  Il est un INSTRUMENT DE MESURE. Ce que le backtest ne peut pas  |
//|  donner et que cet EA mesure : le spread reellement paye tick    |
//|  par tick, et le GLISSEMENT entre le prix voulu et le prix       |
//|  obtenu. C est exactement l inconnue qui decide si ce signal est |
//|  un jour exploitable. Chaque trade journalise les deux.          |
//|                                                                  |
//|  DEUX ECARTS ASSUMES AVEC LA MESURE, A GARDER EN TETE            |
//|                                                                  |
//|  1. La mesure prenait 4 865 entrees qui SE CHEVAUCHAIENT. Cet EA |
//|     ne tient qu une position a la fois et respecte les plafonds  |
//|     de risque de la maison. Il ne prendra donc qu une FRACTION   |
//|     des signaux, choisie par l ordre d arrivee -- ce qui n est   |
//|     pas un tirage au hasard. Le resultat en direct ne mesure     |
//|     donc PAS l avantage du signal : il mesure l execution et le  |
//|     cout. Les refus sont journalises pour chiffrer cette         |
//|     fraction.                                                    |
//|  2. La mesure entrait a la cloture exacte de la bougie. En reel  |
//|     l entree part au premier tick suivant, d ou le glissement    |
//|     que l on mesure precisement pour cette raison.               |
//|                                                                  |
//|  Par defaut : AUCUN ORDRE (InpTradeEnabled = false). Le plan est |
//|  journalise, rien n est envoye. Le trading ne doit etre active   |
//|  que sur un COMPTE DEMO, et seulement si l utilisateur le        |
//|  demande explicitement.                                          |
//+------------------------------------------------------------------+
#property copyright "Claude"
#property link      ""
#property version   "1.02"
#property description "BTC retour a la moyenne apres cassure 20 bougies M5 - instrument de mesure, pas de gain"
#property strict

#include <Trade\Trade.mqh>

#define BRM_VERSION "BRM-1.02"

//--- Entrees
input group "=== Securite ==="
input bool   InpTradeEnabled   = false;     // Envoyer de vrais ordres (DEMO UNIQUEMENT)
input bool   InpDemoSeulement  = true;      // Refuser de demarrer sur un compte reel
input ulong  InpMagic          = 20261200;  // Magic (distinct de tous les autres EA)
input string InpComment        = "BRM";     // Commentaire des ordres

input group "=== Le signal (valeurs MESUREES, ne pas regler a l aveugle) ==="
input int    InpLookback       = 20;        // Bougies du plus haut / plus bas
input double InpSLBuffer       = 0.15;      // Buffer au-dela de l extreme (x ATR)
input double InpSLMin          = 4.0;       // Stop minimum (x ATR) -- le plancher FAIT le stop
input double InpSLMax          = 10.0;      // Stop maximum (x ATR) -- couple avec le plancher
input double InpTP_RR          = 2.2;       // Objectif, en R
input int    InpMaxBars        = 24;        // Duree de vie en bougies M5
input int    InpAtrPeriode     = 14;        // Periode de l ATR

input group "=== Risque (regles de la maison, ne pas modifier) ==="
input double InpRiskPct        = 0.16;      // Risque par trade, % du capital
input int    InpMaxTradesDay   = 7;         // Trades par jour
input int    InpMaxConsecLoss  = 4;         // Pertes consecutives avant blocage
input double InpDailyLossPct   = 2.8;       // Perte journaliere max, %
input double InpMaxSpreadSLPct = 12.0;      // Refus si spread > X % du stop

input group "=== Journaux ==="
input string InpFilePrefix     = "BRM";     // Prefixe des fichiers CSV
input string InpTestPrefix     = "BT_";     // Marqueur ajoute DANS LE TESTEUR
input bool   InpVerbose        = true;      // Messages dans le journal du terminal

//--- Etat
CTrade  g_trade;
int     g_atr = INVALID_HANDLE;
string  g_fTrades, g_fRefus;
datetime g_derniereBarre = 0;

struct Position_t
  {
   bool     active;
   ulong    ticket;
   int      sens;          // +1 achat, -1 vente
   double   voulu;         // prix de cloture du signal : ce que la mesure supposait
   double   entree;        // prix reellement obtenu
   double   sl, tp, dist;
   double   atr;
   double   spreadEntree;
   datetime barreSignal;
   int      barres;
   double   risque;
  };
Position_t g_pos;

struct Jour_t
  {
   int      cle;
   int      trades;
   int      pertes;
   double   balanceDepart;
   bool     bloque;
  };
Jour_t g_jour;

//+------------------------------------------------------------------+
//| Outils                                                           |
//+------------------------------------------------------------------+
bool EstTesteur() { return MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION); }

string Prefixe()
  {
   // Le testeur n ecrit JAMAIS dans les fichiers du direct : lecon du
   // 2026.11.29, ou une passe avait pollue les journaux du robot en service.
   return EstTesteur() ? InpTestPrefix + InpFilePrefix : InpFilePrefix;
  }

string GVN(string k) { return "BRM_" + IntegerToString((long)InpMagic) + "_" + k; }

double Bid() { return SymbolInfoDouble(_Symbol, SYMBOL_BID); }
double Ask() { return SymbolInfoDouble(_Symbol, SYMBOL_ASK); }
double SpreadPrix() { return Ask() - Bid(); }
string F2(double v) { return DoubleToString(v, 2); }
string FP(double v) { return DoubleToString(v, _Digits); }

double NormPrix(double p)
  {
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(ts <= 0)
      return NormalizeDouble(p, _Digits);
   return NormalizeDouble(MathRound(p / ts) * ts, _Digits);
  }

void Trace(string s)
  {
   if(InpVerbose)
      Print("[BRM] ", s);
  }

void AjouteCSV(string fichier, string entete, string ligne)
  {
   bool neuf = !FileIsExist(fichier, FILE_COMMON);
   int f = FileOpen(fichier, FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON, ';');
   if(f == INVALID_HANDLE)
     {
      PrintFormat("[BRM] impossible d ouvrir %s (erreur %d)", fichier, GetLastError());
      return;
     }
   FileSeek(f, 0, SEEK_END);
   if(neuf)
      FileWrite(f, entete);
   FileWrite(f, ligne);
   FileClose(f);
  }

string EnteteTrades()
  {
   // "voulu" et "obtenu" sont la raison d etre de cet EA : leur difference est
   // le glissement, que le backtest ne peut pas connaitre.
   // ecart_brut = obtenu - voulu (contient le spread) ; glissement = ecart_brut
   // moins le spread, c est-a-dire le surcout REEL d execution. glissement_pct
   // est ce surcout en part de 1 R : c est lui qui s ajoute au cout mesure.
   return "ouverture;fermeture;sens;prix_voulu;prix_obtenu;ecart_brut;glissement;"
          "glissement_pct;spread_entree;spread_pct_sl;atr;sl;tp;dist;lot;risque;"
          "sortie;profit;profit_r;barres;version";
  }

string EnteteRefus()
  {
   return "heure;sens;code;raison;spread;atr;version";
  }

void Refus(int sens, string code, string raison)
  {
   double a = Atr();
   AjouteCSV(g_fRefus, EnteteRefus(),
             TimeToString(TimeCurrent(), TIME_DATE | TIME_MINUTES) + ";" +
             (sens > 0 ? "ACHAT" : "VENTE") + ";" + code + ";" + raison + ";" +
             F2(SpreadPrix()) + ";" + F2(a) + ";" + BRM_VERSION);
   Trace("REFUS " + code + " : " + raison);
  }

//+------------------------------------------------------------------+
//| Donnees de marche, lues depuis l indice 1 uniquement              |
//+------------------------------------------------------------------+
double Atr()
  {
   double b[];
   if(CopyBuffer(g_atr, 0, 1, 1, b) != 1)
      return 0.0;
   return b[0];
  }

// Plus haut des InpLookback bougies PRECEDANT la bougie de signal.
// La bougie de signal est l indice 1 ; les 20 precedentes sont 2..21.
bool Extremes(double &ph, double &pb)
  {
   MqlRates r[];
   int besoin = InpLookback + 2;
   if(CopyRates(_Symbol, PERIOD_M5, 1, besoin, r) < besoin)
      return false;
   ArraySetAsSeries(r, true);        // r[0] = bougie 1 = bougie de signal
   ph = -DBL_MAX;
   pb = DBL_MAX;
   for(int i = 1; i <= InpLookback; i++)
     {
      if(r[i].high > ph) ph = r[i].high;
      if(r[i].low  < pb) pb = r[i].low;
     }
   return (ph > -DBL_MAX && pb < DBL_MAX);
  }

bool BarreSignal(MqlRates &b)
  {
   MqlRates r[];
   if(CopyRates(_Symbol, PERIOD_M5, 1, 1, r) != 1)
      return false;
   b = r[0];
   return true;
  }

//+------------------------------------------------------------------+
//| Journee et garde-fous de risque                                   |
//+------------------------------------------------------------------+
int CleJour()
  {
   MqlDateTime t;
   TimeToStruct(TimeCurrent(), t);
   return t.year * 10000 + t.mon * 100 + t.day;
  }

void MajJour()
  {
   int k = CleJour();
   if(g_jour.cle == k)
      return;
   g_jour.cle = k;
   g_jour.trades = 0;
   g_jour.pertes = 0;
   g_jour.bloque = false;
   g_jour.balanceDepart = AccountInfoDouble(ACCOUNT_BALANCE);
   Trace(StringFormat("nouvelle journee %d, balance de depart %.2f", k, g_jour.balanceDepart));
  }

bool RisqueOk(string &pourquoi, string &code)
  {
   if(g_jour.bloque)
     { pourquoi = "journee bloquee"; code = "JOUR_BLOQUE"; return false; }
   if(g_jour.trades >= InpMaxTradesDay)
     { pourquoi = StringFormat("plafond de %d trades atteint", InpMaxTradesDay); code = "MAX_JOUR"; return false; }
   if(g_jour.pertes >= InpMaxConsecLoss)
     { pourquoi = StringFormat("%d pertes consecutives", g_jour.pertes); code = "CONSEC"; return false; }
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(g_jour.balanceDepart > 0)
     {
      double perte = 100.0 * (g_jour.balanceDepart - eq) / g_jour.balanceDepart;
      if(perte >= InpDailyLossPct)
        {
         g_jour.bloque = true;
         pourquoi = StringFormat("perte journaliere %.2f %% >= %.2f %%", perte, InpDailyLossPct);
         code = "PERTE_JOUR";
         return false;
        }
     }
   return true;
  }

int NosPositions()
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      if(!PositionSelectByTicket(PositionGetTicket(i)))
         continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol &&
         PositionGetInteger(POSITION_MAGIC) == (long)InpMagic)
         n++;
     }
   return n;
  }

double CalculeLot(double dist, double &risqueReel)
  {
   risqueReel = 0;
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   double cible = eq * InpRiskPct / 100.0;
   double pas = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double mini = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxi = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(pas <= 0 || dist <= 0)
      return 0.0;
   double perteUnLot = 0;
   if(!OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 1.0, Ask(), Ask() - dist, perteUnLot) || perteUnLot >= 0)
      return 0.0;
   perteUnLot = -perteUnLot;
   double lot = cible / perteUnLot;
   lot = MathFloor(lot / pas) * pas;
   if(lot < mini)
      return 0.0;                      // on ne force JAMAIS a la hausse
   if(lot > maxi)
      lot = maxi;
   risqueReel = lot * perteUnLot;
   return NormalizeDouble(lot, 2);
  }

//+------------------------------------------------------------------+
//| Cycle de vie                                                      |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpDemoSeulement && !EstTesteur())
     {
      ENUM_ACCOUNT_TRADE_MODE m = (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE);
      if(m == ACCOUNT_TRADE_MODE_REAL)
        {
         Print("[BRM] ARRET : compte REEL detecte et InpDemoSeulement = true. ",
               "Cet EA est un instrument de mesure dont le resultat net mesure est NEGATIF.");
         return INIT_FAILED;
        }
     }
   if(InpLookback < 2 || InpSLMin <= 0 || InpSLMax < InpSLMin || InpTP_RR <= 0 || InpMaxBars < 1)
     {
      Print("[BRM] parametres incoherents");
      return INIT_PARAMETERS_INCORRECT;
     }

   g_atr = iATR(_Symbol, PERIOD_M5, InpAtrPeriode);
   if(g_atr == INVALID_HANDLE)
     {
      Print("[BRM] echec de creation de l ATR");
      return INIT_FAILED;
     }

   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetMarginMode();
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_trade.SetDeviationInPoints(50);

   g_fTrades = Prefixe() + "_trades.csv";
   g_fRefus  = Prefixe() + "_refus.csv";

   ZeroMemory(g_pos);
   ZeroMemory(g_jour);
   g_jour.cle = -1;
   MajJour();
   Reprend();

   if(StringFind(_Symbol, "BTC") < 0 && StringFind(_Symbol, "XBT") < 0)
      PrintFormat("[BRM] ATTENTION : mesure faite sur BTCUSD, symbole courant %s", _Symbol);
   if(_Period != PERIOD_M5)
      Print("[BRM] le signal est defini sur M5 ; l analyse reste faite sur les bougies M5 fermees");

   PrintFormat("[BRM] %s demarre | %s | magic %I64u | ordres %s | compte %s | journaux %s et %s",
               BRM_VERSION, _Symbol, InpMagic,
               (InpTradeEnabled ? "ACTIFS" : "desactives (signaux seulement)"),
               (AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO ? "DEMO" : "autre"),
               g_fTrades, g_fRefus);
   PrintFormat("[BRM] RAPPEL : au stop de %.1f ATR le net mesure vaut -0,0030 R, "
               "IC [-0,0182 ; +0,0128] -- indistinguable de ZERO, pas positif. "
               "Cet EA mesure le cout et le glissement reels.", InpSLMin);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   if(g_atr != INVALID_HANDLE)
      IndicatorRelease(g_atr);
  }

void Sauve()
  {
   if(EstTesteur())
      return;      // la memoire partagee n a pas de sens dans le testeur
   GlobalVariableSet(GVN("actif"), g_pos.active ? 1 : 0);
   GlobalVariableSet(GVN("ticket"), (double)g_pos.ticket);
   GlobalVariableSet(GVN("sens"), g_pos.sens);
   GlobalVariableSet(GVN("voulu"), g_pos.voulu);
   GlobalVariableSet(GVN("entree"), g_pos.entree);
   GlobalVariableSet(GVN("sl"), g_pos.sl);
   GlobalVariableSet(GVN("tp"), g_pos.tp);
   GlobalVariableSet(GVN("dist"), g_pos.dist);
   GlobalVariableSet(GVN("atr"), g_pos.atr);
   GlobalVariableSet(GVN("spread"), g_pos.spreadEntree);
   GlobalVariableSet(GVN("barre"), (double)g_pos.barreSignal);
   GlobalVariableSet(GVN("risque"), g_pos.risque);
  }

void Reprend()
  {
   if(EstTesteur())
      return;
   if(!GlobalVariableCheck(GVN("actif")) || GlobalVariableGet(GVN("actif")) < 0.5)
      return;
   ulong t = (ulong)GlobalVariableGet(GVN("ticket"));
   if(!PositionSelectByTicket(t))
     {
      GlobalVariableSet(GVN("actif"), 0);
      return;
     }
   g_pos.active = true;
   g_pos.ticket = t;
   g_pos.sens = (int)GlobalVariableGet(GVN("sens"));
   g_pos.voulu = GlobalVariableGet(GVN("voulu"));
   g_pos.entree = GlobalVariableGet(GVN("entree"));
   g_pos.sl = GlobalVariableGet(GVN("sl"));
   g_pos.tp = GlobalVariableGet(GVN("tp"));
   g_pos.dist = GlobalVariableGet(GVN("dist"));
   g_pos.atr = GlobalVariableGet(GVN("atr"));
   g_pos.spreadEntree = GlobalVariableGet(GVN("spread"));
   g_pos.barreSignal = (datetime)GlobalVariableGet(GVN("barre"));
   g_pos.risque = GlobalVariableGet(GVN("risque"));
   PrintFormat("[BRM] position reprise : ticket %I64u %s", t, g_pos.sens > 0 ? "ACHAT" : "VENTE");
  }

//+------------------------------------------------------------------+
//| Sortie et comptabilite                                            |
//+------------------------------------------------------------------+
void Ferme(string motif)
  {
   if(!g_pos.active)
      return;
   if(!PositionSelectByTicket(g_pos.ticket))
     {
      Solde(MotifServeur());
      return;
     }
   if(!g_trade.PositionClose(g_pos.ticket))
      PrintFormat("[BRM] fermeture %s refusee (%u %s)", motif, g_trade.ResultRetcode(),
                  g_trade.ResultRetcodeDescription());
   Solde(motif);
  }

void Solde(string motif)
  {
   if(!g_pos.active)
      return;
   double profit = 0;
   datetime fin = TimeCurrent();
   if(HistorySelectByPosition(g_pos.ticket))
     {
      int n = HistoryDealsTotal();
      for(int i = 0; i < n; i++)
        {
         ulong d = HistoryDealGetTicket(i);
         if(d == 0)
            continue;
         profit += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_COMMISSION)
                   + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_FEE);
         if(HistoryDealGetInteger(d, DEAL_ENTRY) == DEAL_ENTRY_OUT)
            fin = (datetime)HistoryDealGetInteger(d, DEAL_TIME);
        }
     }
   double r = (g_pos.risque > 0) ? profit / g_pos.risque : 0.0;
   // Ecart brut entre le prix voulu et le prix obtenu. Pour un achat il
   // contient le spread, puisque "voulu" est une cloture BID et "obtenu" un ASK.
   double ecartBrut = (g_pos.sens > 0) ? (g_pos.entree - g_pos.voulu)
                                       : (g_pos.voulu - g_pos.entree);
   // Le GLISSEMENT seul : l ecart brut moins le spread, qui est deja compte
   // ailleurs dans le cout. C est ce chiffre qui s ajoute au cout, pas l autre.
   double gliss = ecartBrut - g_pos.spreadEntree;
   double pctSL = (g_pos.dist > 0) ? 100.0 * g_pos.spreadEntree / g_pos.dist : 0.0;
   double glissPct = (g_pos.dist > 0) ? 100.0 * gliss / g_pos.dist : 0.0;

   AjouteCSV(g_fTrades, EnteteTrades(),
             TimeToString(g_pos.barreSignal, TIME_DATE | TIME_MINUTES) + ";" +
             TimeToString(fin, TIME_DATE | TIME_MINUTES) + ";" +
             (g_pos.sens > 0 ? "ACHAT" : "VENTE") + ";" +
             FP(g_pos.voulu) + ";" + FP(g_pos.entree) + ";" + F2(ecartBrut) + ";" +
             F2(gliss) + ";" + F2(glissPct) + ";" +
             F2(g_pos.spreadEntree) + ";" + F2(pctSL) + ";" + F2(g_pos.atr) + ";" +
             FP(g_pos.sl) + ";" + FP(g_pos.tp) + ";" + F2(g_pos.dist) + ";" +
             F2(g_pos.risque > 0 ? g_pos.risque : 0) + ";" + F2(g_pos.risque) + ";" +
             motif + ";" + F2(profit) + ";" + DoubleToString(r, 3) + ";" +
             IntegerToString(g_pos.barres) + ";" + BRM_VERSION);

   if(profit < 0)
      g_jour.pertes++;
   else
      g_jour.pertes = 0;

   PrintFormat("[BRM] SORTIE %s | %s | profit %.2f (%.3f R) | glissement %.2f (%.2f %% de 1 R) | spread %.2f (%.1f %% du SL)",
               motif, g_pos.sens > 0 ? "ACHAT" : "VENTE", profit, r, gliss, glissPct,
               g_pos.spreadEntree, pctSL);
   ZeroMemory(g_pos);
   Sauve();
  }

// Retrouve POURQUOI une position fermee par le serveur l a ete, en comparant le
// prix de sortie au stop et a l objectif qui etaient attaches a l ordre.
string MotifServeur()
  {
   if(!HistorySelectByPosition(g_pos.ticket))
      return "FERMEE_INCONNUE";
   double sortie = 0;
   int n = HistoryDealsTotal();
   for(int i = 0; i < n; i++)
     {
      ulong d = HistoryDealGetTicket(i);
      if(d != 0 && HistoryDealGetInteger(d, DEAL_ENTRY) == DEAL_ENTRY_OUT)
         sortie = HistoryDealGetDouble(d, DEAL_PRICE);
     }
   if(sortie <= 0 || g_pos.dist <= 0)
      return "FERMEE_INCONNUE";
   // Tolerance d un dixieme de stop : un fill n est jamais exactement au niveau.
   double tol = 0.10 * g_pos.dist;
   if(MathAbs(sortie - g_pos.sl) <= tol)
      return "SL";
   if(MathAbs(sortie - g_pos.tp) <= tol)
      return "TP";
   return "FERMEE_HORS_EA";
  }

void Gere()
  {
   if(!g_pos.active)
      return;
   if(!PositionSelectByTicket(g_pos.ticket))
     {
      Solde(MotifServeur());
      return;
     }
   // Duree de vie : on compte les bougies M5 FERMEES depuis celle du signal.
   int ecoulees = (int)((TimeCurrent() - g_pos.barreSignal) / (5 * 60)) - 1;
   g_pos.barres = ecoulees;
   if(ecoulees >= InpMaxBars)
     {
      Ferme("DUREE");
      return;
     }
   Sauve();
  }

//+------------------------------------------------------------------+
//| Entree                                                            |
//+------------------------------------------------------------------+
void Tente(int sens, const MqlRates &b, double atr)
  {
   string pourquoi = "", code = "";

   if(NosPositions() > 0 || g_pos.active)
     { Refus(sens, "POSITION", "une position est deja ouverte"); return; }
   if(!RisqueOk(pourquoi, code))
     { Refus(sens, code, pourquoi); return; }

   double brut = (sens > 0) ? (b.close - (b.low - InpSLBuffer * atr))
                            : ((b.high + InpSLBuffer * atr) - b.close);
   double dist = MathMin(MathMax(brut, InpSLMin * atr), InpSLMax * atr);
   if(dist <= 0)
     { Refus(sens, "DIST", "distance de stop nulle"); return; }

   double spread = SpreadPrix();
   double pctSL = 100.0 * spread / dist;
   if(pctSL > InpMaxSpreadSLPct)
     {
      Refus(sens, "SPREAD_SL",
            StringFormat("spread %.2f = %.1f %% du stop (max %.1f %%)", spread, pctSL, InpMaxSpreadSLPct));
      return;
     }

   double risqueReel = 0;
   double lot = CalculeLot(dist, risqueReel);
   if(lot <= 0)
     { Refus(sens, "LOT", "lot calcule sous le minimum du symbole"); return; }

   double prix = (sens > 0) ? Ask() : Bid();
   double sl = NormPrix((sens > 0) ? prix - dist : prix + dist);
   double tp = NormPrix((sens > 0) ? prix + InpTP_RR * dist : prix - InpTP_RR * dist);

   if(!InpTradeEnabled)
     {
      Refus(sens, "SIGNAL_SEUL",
            StringFormat("plan : %s %.2f lot, entree %s, SL %s, TP %s (dist %.2f = %.2f ATR)",
                         sens > 0 ? "ACHAT" : "VENTE", lot, FP(prix), FP(sl), FP(tp), dist, dist / atr));
      return;
     }

   bool ok = (sens > 0) ? g_trade.Buy(lot, _Symbol, 0.0, sl, tp, InpComment)
                        : g_trade.Sell(lot, _Symbol, 0.0, sl, tp, InpComment);
   if(!ok)
     {
      Refus(sens, "ORDRE", StringFormat("ordre refuse (%u %s)", g_trade.ResultRetcode(),
                                        g_trade.ResultRetcodeDescription()));
      return;
     }

   g_pos.active = true;
   g_pos.ticket = g_trade.ResultOrder();
   if(PositionSelectByTicket(g_pos.ticket))
      g_pos.entree = PositionGetDouble(POSITION_PRICE_OPEN);
   else
      g_pos.entree = g_trade.ResultPrice();
   g_pos.sens = sens;
   g_pos.voulu = b.close;          // ce que la mesure supposait obtenir
   g_pos.sl = sl;
   g_pos.tp = tp;
   g_pos.dist = dist;
   g_pos.atr = atr;
   g_pos.spreadEntree = spread;
   g_pos.barreSignal = b.time;
   g_pos.barres = 0;
   g_pos.risque = risqueReel;
   g_jour.trades++;
   Sauve();

   double gliss = (sens > 0) ? (g_pos.entree - g_pos.voulu) : (g_pos.voulu - g_pos.entree);
   PrintFormat("[BRM] ENTREE %s %.2f lot | voulu %s obtenu %s (glissement %.2f) | SL %s TP %s | spread %.2f = %.1f %% du SL",
               sens > 0 ? "ACHAT" : "VENTE", lot, FP(g_pos.voulu), FP(g_pos.entree), gliss,
               FP(sl), FP(tp), spread, pctSL);
  }

//+------------------------------------------------------------------+
//| Tick                                                              |
//+------------------------------------------------------------------+
void OnTick()
  {
   MajJour();
   Gere();

   // On ne decide qu une fois par bougie M5 fermee : aucune decision ne depend
   // d une bougie en cours de formation, donc aucun repaint possible.
   datetime t0 = iTime(_Symbol, PERIOD_M5, 0);
   if(t0 == 0 || t0 == g_derniereBarre)
      return;
   g_derniereBarre = t0;

   double atr = Atr();
   if(atr <= 0)
      return;
   MqlRates b;
   if(!BarreSignal(b))
      return;
   double ph = 0, pb = 0;
   if(!Extremes(ph, pb))
      return;

   // LA REGLE, A L ENVERS : une cloture qui casse le plus haut declenche une
   // VENTE, une cloture qui casse le plus bas declenche un ACHAT.
   if(b.close > ph)
      Tente(-1, b, atr);
   else if(b.close < pb)
      Tente(+1, b, atr);
  }
//+------------------------------------------------------------------+
