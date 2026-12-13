//+------------------------------------------------------------------+
//|  CANAL_SCALP_GRID_V2_EPURE.mq5                                   |
//|  Scalp du canal de regression, methode manuelle de Jeremy.       |
//|  Version EPUREE de CANAL_SCALP_GRID_V2 : seule la methode de     |
//|  base est gardee, toutes les options de test ont ete retirees.   |
//|                                                                  |
//|  LA METHODE                                                      |
//|    - canal de regression lineaire sur InpCanalPeriode bougies de |
//|      InpCanalTF minutes, largeur InpCanalDev ecarts-types        |
//|    - VENTE quand le prix touche la ligne HAUTE, ACHAT sur la     |
//|      ligne BASSE                                                 |
//|    - si le prix continue contre soi : on AJOUTE dans le meme     |
//|      sens (renfort) a chaque nouvelle touche, a condition d'etre |
//|      au moins InpEcartMinAtr ATR plus loin que le dernier ajout  |
//|    - lot du cran k (k = 0 pour la 1re position) :                |
//|        (InpLotBase + InpLotIncrement x k) x InpLotMult ^ k       |
//|    - retour a la MEDIANE : on ferme InpPartMediane % (80 %) du   |
//|      cote, et le stop du reste passe au prix d'entree moyen      |
//|    - le reste (20 %) se ferme sur la ligne OPPOSEE du canal      |
//|    - SL panier : si le net de toutes les positions atteint       |
//|      -InpStopPanierUSD, on ferme tout et on fait une pause de    |
//|      InpCooldownH heures                                         |
//|                                                                  |
//|  AVERTISSEMENT : en backtest (ticks reels, BTCUSD, 2026) cette   |
//|  methode est PERDANTE avec un multiplicateur de 3 (jusqu'a 61 %  |
//|  de drawdown). A tester en DEMO avant tout argent reel.          |
//+------------------------------------------------------------------+
#property copyright "recherche EA"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

input group "General"
input long   InpMagic          = 970620;   // numero magique (distinct de la V2 : 970600)
input int    InpSlippage       = 100;      // glissement accepte, en points

input group "Canal de regression"
input int    InpCanalTF        = 1;        // TF du canal, en MINUTES (1 = M1)
input int    InpCanalPeriode   = 120;      // bougies de la regression
input double InpCanalDev       = 2.0;      // demi-largeur, en ecarts-types
input double InpTolAtr         = 0.15;     // tolerance de "touche", en ATR de la TF du canal

input group "Grille (renforts dans le sens perdant)"
input double InpLotBase        = 0.01;     // lot de la premiere position
input double InpLotIncrement   = 0.01;     // ajout FIXE de lot a chaque cran
input double InpLotMult        = 1.0;      // multiplicateur a chaque cran (1.0 = aucun)
input int    InpMaxParSens     = 20;       // positions max d'un meme sens
input double InpEcartMinAtr    = 0.5;      // ecart mini depuis le dernier ajout, en ATR
input int    InpEntreesParBougie = 1;      // ouvertures max dans une meme bougie du canal

input group "Sortie 80/20"
input double InpPartMediane    = 80.0;     // % du cote ferme au retour a la mediane
input bool   InpBEapresPartiel = true;     // ensuite, stop du reste au prix d'entree moyen
input double InpBEmargeAtr     = 0.05;     // marge de ce stop, en ATR

input group "SL panier"
input double InpStopPanierUSD  = 20.0;     // perte totale qui ferme tout, en $ (0 = aucun)
input double InpCooldownH      = 24.0;     // pause apres un SL panier, en heures

input group "Divers"
input int    InpAtrLen         = 14;       // periode de l'ATR (TF du canal)
input bool   InpJournal        = false;    // ecrire les evenements dans le journal

CTrade   trade;
double   g_haut = 0, g_bas = 0, g_med = 0, g_atr = 0;
datetime g_bougie = 0;          // bougie du canal en cours (quota d'ouvertures)
int      g_entrees = 0;         // ouvertures deja faites dans cette bougie
double   g_dernierAjout[2];     // 0 = achat, 1 = vente : prix du dernier ajout
bool     g_partielPris[2];      // les 80 % de ce sens sont-ils deja pris ?
datetime g_repriseApres = 0;    // fin de la pause apres un SL panier

int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   ArrayInitialize(g_dernierAjout, 0.0);
   g_partielPris[0] = false; g_partielPris[1] = false;
   if(InpCanalPeriode < 20) { Print("InpCanalPeriode doit valoir au moins 20"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
  }

//--- minutes -> unite de temps MT5
ENUM_TIMEFRAMES Tf(int m)
  {
   switch(m)
     { case 1: return(PERIOD_M1);   case 2: return(PERIOD_M2);   case 3: return(PERIOD_M3);
       case 4: return(PERIOD_M4);   case 5: return(PERIOD_M5);   case 6: return(PERIOD_M6);
       case 10: return(PERIOD_M10); case 12: return(PERIOD_M12); case 15: return(PERIOD_M15);
       case 20: return(PERIOD_M20); case 30: return(PERIOD_M30); case 60: return(PERIOD_H1);
       case 120: return(PERIOD_H2); case 240: return(PERIOD_H4); }
   return(PERIOD_M1);
  }

//--- canal de regression + ATR, sur la TF du canal (bougie en cours incluse)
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

//--- etat d'un sens : nombre de positions, volume, prix moyen, net en $
void Cote(bool achat, int &n, double &vol, double &moy, double &net)
  {
   n = 0; vol = 0; moy = 0; net = 0;
   double pv = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      bool a = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      if(a != achat) continue;
      double v = PositionGetDouble(POSITION_VOLUME);
      n++; vol += v; pv += v * PositionGetDouble(POSITION_PRICE_OPEN);
      net += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
     }
   if(vol > 0) moy = pv / vol;
  }

//--- lot arrondi au pas du courtier, borne au mini et au maxi
double LotNorme(double lot)
  {
   double mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(st <= 0.0) st = mn;
   lot = MathFloor(lot / st + 0.0000001) * st;
   if(lot < mn) lot = mn;
   if(lot > mx) lot = mx;
   return(lot);
  }

//--- lot du cran k (k = 0 pour la 1re position)
double LotCran(int k)
  {
   return(LotNorme((InpLotBase + InpLotIncrement * k) * MathPow(InpLotMult, (double)k)));
  }

//--- ferme TOUTES les positions de ce robot sur ce symbole
void ToutFermer(string raison)
  {
   for(int passe = 0; passe < 10; passe++)
     {
      int reste = 0;
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong t = PositionGetTicket(i);
         if(t == 0) continue;
         if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
         if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
         if(!trade.PositionClose(t, InpSlippage)) reste++;
        }
      if(reste == 0) break;
     }
   g_partielPris[0] = false; g_partielPris[1] = false;
   g_dernierAjout[0] = 0.0;  g_dernierAjout[1] = 0.0;
   if(InpJournal) Print("tout ferme : ", raison);
  }

//--- ferme une FRACTION du volume d'un sens : positions entieres d'abord,
//    puis fermeture partielle de la derniere
void FermerFraction(bool achat, double pct)
  {
   int n; double vol, moy, net;
   Cote(achat, n, vol, moy, net);
   if(vol <= 0.0) return;
   double cible = vol * pct / 100.0;
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   if(st <= 0.0) st = mn;
   double faits = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0 && faits < cible - st / 2.0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      bool a = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      if(a != achat) continue;
      double v = PositionGetDouble(POSITION_VOLUME);
      double reste = cible - faits;
      if(v <= reste + st / 2.0)
        { if(trade.PositionClose(t, InpSlippage)) faits += v; }
      else
        {
         double part = MathFloor(reste / st) * st;
         if(part >= mn && part < v && trade.PositionClosePartial(t, part, InpSlippage))
            faits += part;
         break;
        }
     }
  }

//--- stop au prix d'entree moyen (+ marge) sur ce qui reste d'un sens
void BreakEven(bool achat)
  {
   int n; double vol, moy, net;
   Cote(achat, n, vol, moy, net);
   if(n == 0 || moy <= 0.0) return;
   double be = achat ? moy + InpBEmargeAtr * g_atr : moy - InpBEmargeAtr * g_atr;
   be = NormalizeDouble(be, _Digits);
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      bool a = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      if(a != achat) continue;
      double sl = PositionGetDouble(POSITION_SL);
      if((a && (sl == 0.0 || be > sl)) || (!a && (sl == 0.0 || be < sl)))
         trade.PositionModify(t, be, PositionGetDouble(POSITION_TP));
     }
  }

void OnTick()
  {
   if(!MajCanal()) return;

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0.0 || bid <= 0.0) return;
   double tol = InpTolAtr * g_atr;

   int nA, nV; double volA, volV, moyA, moyV, netA, netV;
   Cote(true,  nA, volA, moyA, netA);
   Cote(false, nV, volV, moyV, netV);

   // 1. SL PANIER : le net de toutes les positions atteint -InpStopPanierUSD
   //    -> on ferme tout, puis pause de InpCooldownH heures
   if(InpStopPanierUSD > 0.0 && (nA + nV) > 0)
     {
      double netTotal = netA + netV;
      if(netTotal <= -InpStopPanierUSD)
        {
         ToutFermer(StringFormat("SL panier, net %.2f $", netTotal));
         if(InpCooldownH > 0.0)
           {
            g_repriseApres = TimeCurrent() + (datetime)(InpCooldownH * 3600.0);
            if(InpJournal)
               PrintFormat("SL PANIER  net=%.2f  achats=%d ventes=%d  pause jusqu'a %s",
                           netTotal, nA, nV, TimeToString(g_repriseApres));
           }
         return;
        }
     }

   // 2. SORTIE 80/20, pour chaque sens
   for(int s = 0; s < 2; s++)
     {
      bool achat = (s == 0);
      int  nc = achat ? nA : nV;
      if(nc <= 0) continue;
      bool mediane = achat ? (bid >= g_med) : (ask <= g_med);              // retour a la mediane
      bool oppose  = achat ? (bid >= g_haut - tol) : (ask <= g_bas + tol); // ligne opposee
      if(!g_partielPris[s] && mediane)
        {
         FermerFraction(achat, InpPartMediane);                            // les 80 %
         g_partielPris[s] = true;
         if(InpBEapresPartiel) BreakEven(achat);
         if(InpJournal) PrintFormat("%s : %.0f %% fermes a la mediane", achat ? "achats" : "ventes", InpPartMediane);
        }
      else if(g_partielPris[s] && oppose)
        {
         FermerFraction(achat, 100.0);                                     // les 20 % restants
         if(InpJournal) PrintFormat("%s : reste ferme sur la ligne opposee", achat ? "achats" : "ventes");
        }
     }

   // 3. ENTREES : rien pendant la pause d'apres SL panier
   if(g_repriseApres > 0 && TimeCurrent() < g_repriseApres) return;
   // quota d'ouvertures par bougie du canal
   datetime bt = iTime(_Symbol, Tf(InpCanalTF), 0);
   if(bt != g_bougie) { g_bougie = bt; g_entrees = 0; }
   if(g_entrees >= (InpEntreesParBougie > 0 ? InpEntreesParBougie : 1)) return;

   bool toucheHaut = (bid >= g_haut - tol);
   bool toucheBas  = (ask <= g_bas  + tol);

   // vente sur la ligne haute (1re position ou renfort)
   if(toucheHaut && nV < InpMaxParSens)
     {
      if(g_dernierAjout[1] == 0.0 || (bid - g_dernierAjout[1]) >= InpEcartMinAtr * g_atr)
        {
         if(trade.Sell(LotCran(nV), _Symbol, 0.0, 0.0, 0.0, "CSG V" + IntegerToString(nV + 1)))
           { g_dernierAjout[1] = bid; g_partielPris[1] = false; g_entrees++; }
        }
     }
   // achat sur la ligne basse (1re position ou renfort)
   if(toucheBas && nA < InpMaxParSens)
     {
      if(g_dernierAjout[0] == 0.0 || (g_dernierAjout[0] - ask) >= InpEcartMinAtr * g_atr)
        {
         if(trade.Buy(LotCran(nA), _Symbol, 0.0, 0.0, 0.0, "CSG A" + IntegerToString(nA + 1)))
           { g_dernierAjout[0] = ask; g_partielPris[0] = false; g_entrees++; }
        }
     }
  }
//+------------------------------------------------------------------+
