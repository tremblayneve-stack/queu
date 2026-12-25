//+------------------------------------------------------------------+
//| FVG_ENTREE_DIRECTE.mq5                                           |
//|                                                                  |
//| CE QUE CET EA FAIT, ET RIEN D AUTRE.                             |
//|   Il repere les FVG (imbalances a trois bougies) sur une unite   |
//|   de temps choisie, et il ENTRE DES QUE LE PRIX EST DEDANS.      |
//|   Pas de score, pas de confluences, pas de filtre de session,    |
//|   pas de confirmation sur meche. C est la demande, telle quelle. |
//|                                                                  |
//| CE QU IL FAUT SAVOIR AVANT DE L UTILISER.                        |
//|   Cette regle est deja mesuree dans ce depot. Banc fige          |
//|   tools/fvg_banc.py, hypothese A « FVG M15 frais, premier        |
//|   contact », sur NAS100.s et 495 jours : 3 567 occurrences,      |
//|   +0,020 R d ecart au hasard, IC 95 % [-0,023 ; +0,066], et      |
//|   esperance NETTE -0,028 R. Verdict du banc : « = hasard ».      |
//|   L EA ci-dessous execute donc fidelement une regle qui, mesuree, |
//|   ne bat pas le hasard et perd le spread. Il est ecrit pour      |
//|   qu on puisse la VOIR tourner et la mesurer sur l EA reel, pas  |
//|   parce qu elle est bonne.                                       |
//|                                                                  |
//| InpTradeEnabled est a FALSE par defaut. Rien ne part tant qu on  |
//| ne le met pas a true soi-meme.                                   |
//+------------------------------------------------------------------+
#property copyright "queu"
#property version   "1.00"
#property strict

#include <Trade\Trade.mqh>

//--- Detection
input int    InpFvgTF         = 15;     // Unite de temps du FVG, en MINUTES
input int    InpSens          = 0;      // 0 = les deux, 1 = VENTE seulement, 2 = ACHAT seulement
input double InpTailleMinAtr  = 0.0;    // taille mini du FVG en ATR (0 = aucun filtre)
input double InpTailleMaxAtr  = 0.0;    // taille maxi en ATR (0 = aucun filtre)
input int    InpVieBougies    = 96;     // duree de vie d un FVG, en bougies de sa TF
input int    InpAtrLen        = 14;     // ATR sur la TF du FVG

//--- Entree
input bool   InpTradeEnabled  = false;  // ARMER LE TRADING (false = observation seule)
input double InpLot           = 0.01;   // lot fixe
input int    InpMaxPositions  = 1;      // positions simultanees, tous sens confondus
input bool   InpUneParFvg     = true;   // un seul trade par zone

//--- Sortie
input double InpSLbufferAtr   = 0.20;   // marge du stop au-dela du bord oppose, en ATR
input double InpRR            = 2.0;    // objectif, en multiples du risque
input int    InpMaxHoldBars   = 48;     // fermeture d office apres N bougies de la TF du FVG

//--- Divers
input long   InpMagic         = 20261208;
input int    InpSlippage      = 30;
input bool   InpJournal       = true;   // ecrire chaque decision dans le journal
input bool   InpDessiner      = true;   // dessiner les zones

CTrade trade;

struct Fvg
  {
   datetime t;        // debut de la 3e bougie (celle qui cree l ecart)
   double   bas;      // bord bas de la zone
   double   haut;     // bord haut de la zone
   int      sens;     // -1 = baissier (on vend dedans), +1 = haussier
   bool     mort;
   bool     utilise;
  };

Fvg      g_fvg[];
datetime g_derniereBougie = 0;
int      g_atrH = INVALID_HANDLE;

//+------------------------------------------------------------------+
ENUM_TIMEFRAMES Tf(int minutes)
  {
   switch(minutes)
     {
      case  1: return(PERIOD_M1);
      case  2: return(PERIOD_M2);
      case  3: return(PERIOD_M3);
      case  5: return(PERIOD_M5);
      case 10: return(PERIOD_M10);
      case 15: return(PERIOD_M15);
      case 30: return(PERIOD_M30);
      case 60: return(PERIOD_H1);
      case 240: return(PERIOD_H4);
     }
   return(PERIOD_M15);
  }

double Atr()
  {
   double b[];
   if(g_atrH == INVALID_HANDLE) return(0.0);
   if(CopyBuffer(g_atrH, 0, 0, 1, b) != 1) return(0.0);
   return(b[0]);
  }

int NbPositions()
  {
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) == InpMagic
         && PositionGetString(POSITION_SYMBOL) == _Symbol) n++;
     }
   return(n);
  }

//+------------------------------------------------------------------+
//| Detection d un FVG sur les trois dernieres bougies CLOSES.       |
//| Baissier : le haut de la bougie 1 (la plus recente close) est    |
//| SOUS le bas de la bougie 3 (la plus ancienne). L ecart entre les |
//| deux n a jamais ete negocie -> c est la zone.                    |
//+------------------------------------------------------------------+
void ChercherFvg()
  {
   ENUM_TIMEFRAMES tf = Tf(InpFvgTF);
   MqlRates r[];
   if(CopyRates(_Symbol, tf, 1, 3, r) != 3) return;   // r[0] le plus ancien
   double atr = Atr();

   int sens = 0;
   double bas = 0.0, haut = 0.0;
   if(r[2].high < r[0].low)        { sens = -1; bas = r[2].high; haut = r[0].low; }
   else if(r[2].low > r[0].high)   { sens = +1; bas = r[0].high; haut = r[2].low; }
   if(sens == 0) return;
   if(InpSens == 1 && sens != -1) return;
   if(InpSens == 2 && sens != +1) return;

   double taille = haut - bas;
   if(taille <= 0.0) return;
   if(atr > 0.0)
     {
      double en_atr = taille / atr;
      if(InpTailleMinAtr > 0.0 && en_atr < InpTailleMinAtr)
        { if(InpJournal) PrintFormat("[FVG] %s rejete : taille %.2f ATR < %.2f",
                                     sens < 0 ? "VENTE" : "ACHAT", en_atr, InpTailleMinAtr); return; }
      if(InpTailleMaxAtr > 0.0 && en_atr > InpTailleMaxAtr)
        { if(InpJournal) PrintFormat("[FVG] %s rejete : taille %.2f ATR > %.2f",
                                     sens < 0 ? "VENTE" : "ACHAT", en_atr, InpTailleMaxAtr); return; }
     }

   int n = ArraySize(g_fvg);
   for(int i = 0; i < n; i++)
      if(g_fvg[i].t == r[2].time) return;             // deja enregistre

   ArrayResize(g_fvg, n + 1);
   g_fvg[n].t = r[2].time;
   g_fvg[n].bas = bas;
   g_fvg[n].haut = haut;
   g_fvg[n].sens = sens;
   g_fvg[n].mort = false;
   g_fvg[n].utilise = false;
   if(InpJournal)
      PrintFormat("[FVG] %s ne : %.*f - %.*f  (%.2f ATR)",
                  sens < 0 ? "VENTE" : "ACHAT", _Digits, bas, _Digits, haut,
                  atr > 0.0 ? (haut - bas) / atr : 0.0);
  }

//+------------------------------------------------------------------+
void VieillirFvg()
  {
   ENUM_TIMEFRAMES tf = Tf(InpFvgTF);
   int sec = PeriodSeconds(tf);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   datetime now = TimeCurrent();
   for(int i = ArraySize(g_fvg) - 1; i >= 0; i--)
     {
      if(g_fvg[i].mort) continue;
      if(InpVieBougies > 0 && sec > 0 && (now - g_fvg[i].t) / sec > InpVieBougies)
        { g_fvg[i].mort = true; continue; }
      // invalidee quand le prix la traverse completement
      if(g_fvg[i].sens < 0 && bid > g_fvg[i].haut) g_fvg[i].mort = true;
      if(g_fvg[i].sens > 0 && bid < g_fvg[i].bas)  g_fvg[i].mort = true;
     }
  }

//+------------------------------------------------------------------+
//| LE COEUR : le prix est DEDANS -> on entre.                       |
//+------------------------------------------------------------------+
void Entrer()
  {
   if(!InpTradeEnabled) return;
   if(NbPositions() >= InpMaxPositions) return;

   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double atr = Atr();
   if(atr <= 0.0) return;

   for(int i = 0; i < ArraySize(g_fvg); i++)
     {
      if(g_fvg[i].mort) continue;
      if(InpUneParFvg && g_fvg[i].utilise) continue;
      bool dedans = (bid >= g_fvg[i].bas && bid <= g_fvg[i].haut);
      if(!dedans) continue;

      bool vendre = (g_fvg[i].sens < 0);
      double entree = vendre ? bid : ask;
      double sl = vendre ? g_fvg[i].haut + InpSLbufferAtr * atr
                         : g_fvg[i].bas  - InpSLbufferAtr * atr;
      double risque = MathAbs(entree - sl);
      if(risque <= 0.0) continue;
      double tp = vendre ? entree - InpRR * risque : entree + InpRR * risque;

      sl = NormalizeDouble(sl, _Digits);
      tp = NormalizeDouble(tp, _Digits);
      bool ok = vendre ? trade.Sell(InpLot, _Symbol, 0.0, sl, tp, "FVG_DIRECT")
                       : trade.Buy(InpLot, _Symbol, 0.0, sl, tp, "FVG_DIRECT");
      if(ok)
        {
         g_fvg[i].utilise = true;
         if(InpJournal)
            PrintFormat("[FVG] ENTREE %s dans la zone %.*f - %.*f | entree %.*f sl %.*f tp %.*f",
                        vendre ? "VENTE" : "ACHAT", _Digits, g_fvg[i].bas, _Digits, g_fvg[i].haut,
                        _Digits, entree, _Digits, sl, _Digits, tp);
        }
      else if(InpJournal)
         PrintFormat("[FVG] ordre refuse : %d %s", trade.ResultRetcode(), trade.ResultRetcodeDescription());
      return;
     }
  }

//+------------------------------------------------------------------+
void FermerTropVieilles()
  {
   if(InpMaxHoldBars <= 0) return;
   int sec = PeriodSeconds(Tf(InpFvgTF));
   if(sec <= 0) return;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      datetime ouv = (datetime)PositionGetInteger(POSITION_TIME);
      if((TimeCurrent() - ouv) / sec >= InpMaxHoldBars)
        {
         trade.PositionClose(t, InpSlippage);
         if(InpJournal) PrintFormat("[FVG] fermeture d office apres %d bougies", InpMaxHoldBars);
        }
     }
  }

//+------------------------------------------------------------------+
void Dessiner()
  {
   if(!InpDessiner) return;
   ObjectsDeleteAll(0, "FVGD_");
   datetime fin = TimeCurrent();     // la boite s arrete A MAINTENANT, pas dans le futur
   for(int i = 0; i < ArraySize(g_fvg); i++)
     {
      if(g_fvg[i].mort) continue;
      string nm = "FVGD_" + IntegerToString((long)g_fvg[i].t);
      ObjectCreate(0, nm, OBJ_RECTANGLE, 0, g_fvg[i].t, g_fvg[i].haut, fin, g_fvg[i].bas);
      ObjectSetInteger(0, nm, OBJPROP_COLOR, g_fvg[i].sens < 0 ? clrIndianRed : clrMediumSeaGreen);
      ObjectSetInteger(0, nm, OBJPROP_FILL, true);
      ObjectSetInteger(0, nm, OBJPROP_BACK, true);
      ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
     }
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   g_atrH = iATR(_Symbol, Tf(InpFvgTF), InpAtrLen);
   if(g_atrH == INVALID_HANDLE)
     { Print("[FVG] ATR indisponible"); return(INIT_FAILED); }
   PrintFormat("[FVG] FVG_ENTREE_DIRECTE sur %s | zones %s | sens %d | %s",
               _Symbol, EnumToString(Tf(InpFvgTF)), InpSens,
               InpTradeEnabled ? "TRADING ARME" : "OBSERVATION SEULE");
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   ObjectsDeleteAll(0, "FVGD_");
   if(g_atrH != INVALID_HANDLE) IndicatorRelease(g_atrH);
  }

void OnTick()
  {
   datetime b = iTime(_Symbol, Tf(InpFvgTF), 0);
   if(b != g_derniereBougie)
     {
      g_derniereBougie = b;
      ChercherFvg();
      Dessiner();
     }
   VieillirFvg();
   FermerTropVieilles();
   Entrer();
  }
//+------------------------------------------------------------------+
