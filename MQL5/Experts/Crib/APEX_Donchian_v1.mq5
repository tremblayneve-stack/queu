//+------------------------------------------------------------------+
//|                                             APEX_Donchian_v1.mq5 |
//|                                                                  |
//|  Suivi de tendance par cassure Donchian, avec porte de regime,    |
//|  sortie asymetrique (partiel + chandelier) et risque fractionnel. |
//|                                                                  |
//|  ORIGINE : reconception complete du moteur "QueuBreakoutEA"       |
//|  (mode cassure), seule configuration du parc a avoir survecu a    |
//|  la validation hors echantillon de la nuit du 25/08/2026 :        |
//|    - 3 fenetres positives sur 4 (2023.01 -> 2025.08)              |
//|    - net +539, DD max 6,65 %                                      |
//|    - voisinage +-20 % : 11 parametres stables sur 11              |
//|  Son defaut mesure : la fenetre V4 (2025.01 -> 2025.08) fait      |
//|  -585 avec PF 0,57. C'est un regime de range : le moteur y        |
//|  encaisse des faux signaux a plein SL sans jamais laisser courir  |
//|  un gagnant. TOUTE la reconception vise ce defaut precis.         |
//|                                                                  |
//|  Le source du QueuBreakoutEA n'existe plus sur le disque (seul le |
//|  .ex5 subsiste dans MQL5\Experts\Queu). Cet EA est donc reecrit   |
//|  de zero, en conservant la structure validee et en remplacant ce  |
//|  qui l'a fait echouer.                                            |
//+------------------------------------------------------------------+
#property copyright "APEX"
#property version   "1.00"
#property strict
#property description "Cassure Donchian filtree par regime, sortie asymetrique, risque fractionnel."

#include <Trade\Trade.mqh>
#include <Trade\PositionInfo.mqh>
#include <Trade\SymbolInfo.mqh>

//+------------------------------------------------------------------+
//| PARAMETRES                                                       |
//|                                                                  |
//| Discipline anti-surajustement appliquee ici :                    |
//|  1. Tous les seuils sont EXPRIMES EN UNITES SANS DIMENSION       |
//|     (multiples d'ATR, ratios, percentiles). Un reglage trouve    |
//|     sur BTC a donc une chance de tenir sur l'or ou le NAS ; un   |
//|     seuil en points, non.                                        |
//|  2. Les defauts sont des nombres RONDS, pas des valeurs a        |
//|     15 decimales sorties d'un optimiseur.                        |
//|  3. Seuls SIX parametres devraient jamais etre optimises (voir   |
//|     le bloc OPTIMISATION en bas de fichier). Les autres sont     |
//|     des choix de structure, pas des curseurs.                    |
//+------------------------------------------------------------------+

input group "=== 1. Signal : cassure Donchian ==="
input int    InpDonchianPeriod   = 40;      // Periode du canal (barres closes)
input double InpBreakoutATR      = 0.40;    // Depassement min. du bord, en ATR
input int    InpCooldownBars     = 6;       // Barres d'attente apres une sortie

input group "=== 2. Porte de regime (vote) ==="
input bool   InpUseRegimeVote    = true;    // Activer le vote de regime
input int    InpVoteRequired     = 2;       // Voix requises sur 3
input double InpERMin            = 0.30;    // Efficiency Ratio minimum
input double InpADXMin           = 20.0;    // ADX minimum
input int    InpADXPeriod        = 14;      // Periode ADX
input int    InpSlopeLookback    = 20;      // Recul pour la pente de l'EMA lente

input group "=== 3. Filtre de tendance superieure (DUR) ==="
input bool   InpUseHTFTrend      = true;    // N'acheter qu'au-dessus, ne vendre qu'en dessous
input ENUM_TIMEFRAMES InpHTF     = PERIOD_H4; // Timeframe de reference
input int    InpHTF_EMA          = 50;      // EMA de reference sur cette TF

input group "=== 4. Filtre de volatilite ==="
input int    InpATRPeriod        = 14;      // Periode ATR de travail
input int    InpATRMedianLen     = 100;     // Fenetre de la mediane d'ATR
input double InpATRRatioMin      = 0.60;    // ATR / mediane : plancher
input double InpATRRatioMax      = 2.50;    // ATR / mediane : plafond

input group "=== 5. Couts reels ==="
input double InpMaxSpreadATR     = 0.15;    // Spread max tolere, en ATR
input double InpExtraCostPoints  = 0;       // Commission+slippage estimes (points, A/R)

input group "=== 6. Sorties ==="
input double InpSL_ATR           = 2.00;    // Stop initial, en ATR
input double InpPartialR         = 1.50;    // Prise partielle a X R
input double InpPartialPct       = 50.0;    // Fraction soldee au partiel (%)
input double InpBE_R             = 1.00;    // Break-even arme a X R
input int    InpChandPeriod      = 22;      // Chandelier : recul du plus haut/bas
input double InpChandATR         = 3.00;    // Chandelier : distance en ATR
input int    InpTimeStopBars     = 24;      // Stop temporel : barres max
input double InpTimeStopMinR     = 0.50;    // ... si le trade n'a pas atteint ce R

input group "=== 7. Risque et money management ==="
input double InpRiskPct          = 0.50;    // Risque par trade (% equity)
input double InpMaxLotCap        = 0.0;     // Plafond de lot (0 = aucun)
input double InpThrottleDDPct    = 8.0;     // DD de la strategie declenchant le bridage
input double InpThrottleFactor   = 0.50;    // Facteur de risque une fois bride
input double InpMaxDailyLossPct  = 4.0;     // Coupe-circuit journalier (0 = DESACTIVE)
input double InpMaxTotalDDPct    = 20.0;    // Coupe-circuit global (0 = DESACTIVE)

input group "=== 8. Sessions ==="
input bool   InpUseSessionFilter = false;   // Filtre horaire (laisser off sur crypto)
input int    InpHourStart        = 7;       // Heure d'ouverture (heure serveur)
input int    InpHourEnd          = 21;      // Heure de fermeture
input bool   InpSkipRollover     = true;    // Ne pas entrer a l'heure du rollover
input int    InpRolloverHour     = 0;       // Heure du rollover (spread gonfle)

input group "=== 9. Divers ==="
input long   InpMagic            = 20260910;
input ulong  InpDeviation        = 50;      // Slippage autorise (points)
input bool   InpVerbose          = false;   // Journal detaille

//+------------------------------------------------------------------+
//| ETAT GLOBAL                                                      |
//+------------------------------------------------------------------+
CTrade         trade;
CPositionInfo  pos;
CSymbolInfo    sym;

int      hATR      = INVALID_HANDLE;   // ATR timeframe de travail
int      hADX      = INVALID_HANDLE;   // ADX timeframe de travail
int      hEMAhtf   = INVALID_HANDLE;   // EMA sur la timeframe superieure

datetime g_lastBar        = 0;         // derniere barre traitee
datetime g_lastExitBar    = 0;         // barre de la derniere sortie (cooldown)
double   g_peakEquity     = 0.0;       // plus haut d'equity, pour le bridage
double   g_dayStartEquity = 0.0;       // equity a l'ouverture du jour
int      g_dayStamp       = -1;        // jour courant (pour detecter le changement)
bool     g_halted         = false;     // coupe-circuit global arme

// Etat de la position en cours (une seule a la fois)
bool     g_hasState    = false;
double   g_entryPrice  = 0.0;
double   g_riskDist    = 0.0;   // distance SL initiale, en prix = 1 R
datetime g_entryBar    = 0;
bool     g_partialDone = false;
bool     g_beDone      = false;

//+------------------------------------------------------------------+
//| OUTILS                                                           |
//+------------------------------------------------------------------+

// Prix normalise au tick du symbole.
double NP(const double price)
  {
   double ts = sym.TickSize();
   if(ts <= 0.0) return(NormalizeDouble(price, sym.Digits()));
   return(NormalizeDouble(MathRound(price / ts) * ts, sym.Digits()));
  }

// Volume normalise au pas du symbole, borne min/max et par le plafond utilisateur.
double NormalizeLot(double lot)
  {
   double step = sym.LotsStep();
   double mn   = sym.LotsMin();
   double mx   = sym.LotsMax();
   if(InpMaxLotCap > 0.0) mx = MathMin(mx, InpMaxLotCap);
   if(step <= 0.0) step = 0.01;
   lot = MathFloor(lot / step) * step;
   if(lot < mn) lot = 0.0;              // sous le minimum : on ne trade pas, on ne force pas
   if(lot > mx) lot = mx;
   return(NormalizeDouble(lot, 2));
  }

// Distance minimale imposee par le courtier entre le prix et un stop.
double MinStopDistance()
  {
   long lvl = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   double d = (double)lvl * sym.Point();
   // Marge de securite : au moins 2 spreads. Certains courtiers annoncent 0
   // et refusent quand meme les stops colles au prix.
   double sp = sym.Ask() - sym.Bid();
   return(MathMax(d, 2.0 * sp));
  }

// Cout aller-retour estime, converti en prix. Sert a decaler le break-even
// pour qu'il soit reellement a l'equilibre, et non a l'equilibre AVANT couts.
double CostInPrice()
  {
   return(InpExtraCostPoints * sym.Point() + (sym.Ask() - sym.Bid()));
  }

void Log(const string msg)
  {
   if(InpVerbose) Print("[APEX] ", msg);
  }

//+------------------------------------------------------------------+
//| MESURES DE MARCHE                                                |
//+------------------------------------------------------------------+

// Efficiency Ratio de Kaufman sur les n dernieres barres CLOSES :
// deplacement net / longueur du chemin parcouru.
// 1 = ligne droite parfaite, 0 = bruit pur. Sans dimension, donc
// transposable d'un actif a l'autre sans reglage.
double EfficiencyRatio(const int n)
  {
   double c[];
   if(CopyClose(_Symbol, PERIOD_CURRENT, 1, n + 1, c) != n + 1) return(-1.0);
   ArraySetAsSeries(c, true);
   double net  = MathAbs(c[0] - c[n]);
   double path = 0.0;
   for(int i = 0; i < n; i++) path += MathAbs(c[i] - c[i + 1]);
   if(path <= 0.0) return(0.0);
   return(net / path);
  }

// Mediane des ATR sur les InpATRMedianLen dernieres barres.
// La MEDIANE, pas la moyenne : une seule bougie de panique (halving,
// FOMC, flash crash) deplace la moyenne et fausse le ratio pendant
// des semaines. La mediane l'ignore.
double ATRMedian(const int len)
  {
   double a[];
   if(CopyBuffer(hATR, 0, 1, len, a) != len) return(-1.0);
   ArraySort(a);   // ordre croissant
   if(len % 2 == 1) return(a[len / 2]);
   return(0.5 * (a[len / 2 - 1] + a[len / 2]));
  }

// Bords du canal Donchian, calcules sur les barres CLOSES uniquement
// (shift 1..n). Jamais la barre 0 : elle n'est pas finie, l'utiliser
// fabriquerait un backtest qui voit l'avenir.
bool Donchian(const int n, double &up, double &dn)
  {
   double h[], l[];
   // CORRECTIF : on lit le canal a partir de la barre 2. Lu depuis la
   // barre 1, le canal CONTENAIT la barre jugee, donc up >= high[1] >=
   // close1 et la cassure close1 > up + marge etait impossible.
   if(CopyHigh(_Symbol, PERIOD_CURRENT, 2, n, h) != n) return(false);
   if(CopyLow (_Symbol, PERIOD_CURRENT, 2, n, l) != n) return(false);
   up = h[ArrayMaximum(h)];
   dn = l[ArrayMinimum(l)];
   return(true);
  }

//+------------------------------------------------------------------+
//| PORTES D'ENTREE                                                  |
//+------------------------------------------------------------------+

// Filtre de tendance superieure. C'est un filtre DUR, pas un vote :
// une cassure a contre-tendance majeure est le signal le plus cher du
// parc. On ne prend que les cassures dans le sens de la pente H4.
// dir = +1 achat, -1 vente.
bool HTFTrendOK(const int dir)
  {
   if(!InpUseHTFTrend) return(true);

   double e[];
   if(CopyBuffer(hEMAhtf, 0, 0, InpSlopeLookback + 2, e) < InpSlopeLookback + 2) return(false);
   ArraySetAsSeries(e, true);

   double px = iClose(_Symbol, InpHTF, 0);
   if(px <= 0.0) return(false);

   double slope = e[0] - e[InpSlopeLookback];   // pente sur le recul demande

   if(dir > 0) return(px > e[0] && slope > 0.0);
   return(px < e[0] && slope < 0.0);
  }

// Vote de regime : 3 mesures INDEPENDANTES, il en faut InpVoteRequired.
//
// Pourquoi un VOTE et pas un ET logique ? Une chaine de filtres en ET
// est fragile : il suffit qu'un seul seuil soit pose au bord de sa
// falaise pour que tout le systeme bascule. C'est exactement le defaut
// mesure sur queu_reg_gold (4 parametres sur 10 avec un voisin negatif,
// dont un a -1 319 pour -20 %). Un vote 2/3 se degrade progressivement
// au lieu de s'effondrer.
//
// Les 3 mesures ne disent pas la meme chose :
//  - ER    : le prix va-t-il quelque part (geometrie du chemin) ?
//  - ADX   : la tendance a-t-elle de la force (mouvement directionnel) ?
//  - Pente : dans quel sens, et est-ce coherent avec le signal ?
int RegimeVotes(const int dir)
  {
   int votes = 0;

   double er = EfficiencyRatio(InpDonchianPeriod);
   if(er >= InpERMin) votes++;

   double adx[];
   if(CopyBuffer(hADX, 0, 1, 1, adx) == 1 && adx[0] >= InpADXMin) votes++;

   double e[];
   if(CopyBuffer(hEMAhtf, 0, 0, InpSlopeLookback + 2, e) >= InpSlopeLookback + 2)
     {
      ArraySetAsSeries(e, true);
      double slope = e[0] - e[InpSlopeLookback];
      if((dir > 0 && slope > 0.0) || (dir < 0 && slope < 0.0)) votes++;
     }

   return(votes);
  }

// Bande de volatilite. On refuse les deux extremes :
//  - trop calme  -> une cassure n'a pas de carburant, elle retombe ;
//  - trop agitee -> le spread explose, le slippage devient non
//                   modelisable, et le backtest ment.
bool VolatilityOK(const double atr)
  {
   double med = ATRMedian(InpATRMedianLen);
   if(med <= 0.0) return(false);
   double r = atr / med;
   return(r >= InpATRRatioMin && r <= InpATRRatioMax);
  }

// Porte de cout : le spread instantane doit rester petit devant l'ATR.
// Auto-adaptatif, donc pas de seuil en points a re-regler par symbole.
// (Rappel du parc : le spread BTCUSD mesure vaut 1710 points ; un filtre
// pose a 200 par defaut refusait 100 % des barres, en silence.)
bool SpreadOK(const double atr)
  {
   double sp = sym.Ask() - sym.Bid();
   if(atr <= 0.0) return(false);
   return(sp <= InpMaxSpreadATR * atr);
  }

bool SessionOK()
  {
   MqlDateTime t;
   TimeToStruct(TimeCurrent(), t);

   if(InpSkipRollover && t.hour == InpRolloverHour) return(false);

   if(!InpUseSessionFilter) return(true);

   if(InpHourStart <= InpHourEnd)
      return(t.hour >= InpHourStart && t.hour < InpHourEnd);
   // fenetre a cheval sur minuit
   return(t.hour >= InpHourStart || t.hour < InpHourEnd);
  }

//+------------------------------------------------------------------+
//| RISQUE                                                           |
//+------------------------------------------------------------------+

// Taille de position en fractionnel fixe : on risque toujours le meme
// POURCENTAGE d'equity, quelle que soit la volatilite. Comme le stop
// est lui-meme en ATR, le lot se contracte automatiquement quand le
// marche s'agite -- c'est du volatility targeting implicite, sans
// parametre supplementaire.
//
// Le calcul passe par TICK_VALUE / TICK_SIZE, donc il est correct sur
// n'importe quel symbole (crypto, metaux, indices) sans table codee en
// dur. C'est ce qui rend l'EA testable multi-actifs.
double ComputeLot(const double stopDistance)
  {
   if(stopDistance <= 0.0) return(0.0);

   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double risk   = equity * InpRiskPct / 100.0;

   // Bridage sur drawdown de la strategie : on n'arrete pas de trader,
   // on divise le risque. Une strategie qui traverse un creux avec un
   // risque reduit remonte plus lentement mais ne meurt pas.
   if(g_peakEquity > 0.0 && InpThrottleDDPct > 0.0)
     {
      double dd = (g_peakEquity - equity) / g_peakEquity * 100.0;
      if(dd >= InpThrottleDDPct)
        {
         risk *= InpThrottleFactor;
         Log(StringFormat("bridage risque : DD strategie %.2f%%", dd));
        }
     }

   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tickValue <= 0.0 || tickSize <= 0.0) return(0.0);

   double lossPerLot = (stopDistance / tickSize) * tickValue;
   if(lossPerLot <= 0.0) return(0.0);

   return(NormalizeLot(risk / lossPerLot));
  }

// Coupe-circuits. ATTENTION AU PIEGE HISTORIQUE : dans le parc, un
// ConfluenceEA testait "if(ddDay >= InpMaxDailyLossPct)" avec le
// parametre a 0, donc "0 >= 0" etait vrai des la premiere barre et
// l'EA ne tradait jamais -- sans le moindre message d'erreur.
// Ici, 0 signifie DESACTIVE, et c'est teste explicitement.
bool CircuitBreakerTripped()
  {
   if(g_halted) return(true);

   double equity = AccountInfoDouble(ACCOUNT_EQUITY);

   if(InpMaxDailyLossPct > 0.0 && g_dayStartEquity > 0.0)
     {
      double ddDay = (g_dayStartEquity - equity) / g_dayStartEquity * 100.0;
      if(ddDay >= InpMaxDailyLossPct)
        {
         Log(StringFormat("coupe-circuit journalier : -%.2f%%", ddDay));
         return(true);
        }
     }

   if(InpMaxTotalDDPct > 0.0 && g_peakEquity > 0.0)
     {
      double ddTot = (g_peakEquity - equity) / g_peakEquity * 100.0;
      if(ddTot >= InpMaxTotalDDPct)
        {
         g_halted = true;   // celui-la est definitif : il faut une intervention
         Print("[APEX] ARRET : drawdown global ", DoubleToString(ddTot, 2), "% atteint.");
         return(true);
        }
     }

   return(false);
  }

//+------------------------------------------------------------------+
//| GESTION DE POSITION                                              |
//+------------------------------------------------------------------+

bool HasPosition()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(pos.SelectByIndex(i))
         if(pos.Symbol() == _Symbol && pos.Magic() == InpMagic)
            return(true);
   return(false);
  }

// Sortie asymetrique -- c'est ici que se joue le profit factor.
//
// Le moteur d'origine sortait sur un TP fixe en ATR. Resultat mesure sur
// la fenetre V4 : PF 0,57. Un TP fixe coupe la queue de distribution,
// c'est-a-dire la SEULE source de gain d'un systeme de cassure : quelques
// mouvements tres larges paient toutes les fausses cassures. Le remplacer
// par un suiveur chandelier laisse cette queue exister.
//
// Sequence : partiel a 1,5 R -> break-even (couts inclus) a 1 R ->
// chandelier sur le reste -> stop temporel si rien ne se passe.
void ManagePosition(const double atr)
  {
   if(!pos.Select(_Symbol)) return;
   if(pos.Magic() != InpMagic) return;

   bool   isLong = (pos.PositionType() == POSITION_TYPE_BUY);
   double open   = pos.PriceOpen();
   double sl     = pos.StopLoss();
   double vol    = pos.Volume();
   double px     = isLong ? sym.Bid() : sym.Ask();

   if(!g_hasState || g_riskDist <= 0.0) return;   // etat perdu : on ne touche a rien

   double rNow = (isLong ? (px - open) : (open - px)) / g_riskDist;

   // --- 1. Stop temporel -------------------------------------------------
   // Une cassure valide travaille vite. Si apres N barres le trade n'a pas
   // atteint un demi-R, ce n'est pas une tendance qui demarre, c'est du
   // bruit qui nous a fait entrer. Cette regle est ce qui vide la
   // population "saignee lente" qui domine les regimes de range -- soit
   // exactement ce qui a coule la fenetre V4 du moteur d'origine.
   if(InpTimeStopBars > 0 && g_entryBar > 0)
     {
      int barsHeld = iBarShift(_Symbol, PERIOD_CURRENT, g_entryBar, false);
      if(barsHeld >= InpTimeStopBars && rNow < InpTimeStopMinR)
        {
         Log(StringFormat("stop temporel : %d barres, %.2f R", barsHeld, rNow));
         trade.PositionClose(_Symbol, InpDeviation);
         return;
        }
     }

   // --- 2. Prise partielle ----------------------------------------------
   if(!g_partialDone && InpPartialPct > 0.0 && rNow >= InpPartialR)
     {
      double closeVol = NormalizeLot(vol * InpPartialPct / 100.0);
      // On ne solde que si le RESTE est encore un volume valide, sinon on
      // se retrouve avec un residu sous le lot minimum, impossible a gerer.
      if(closeVol > 0.0 && NormalizeLot(vol - closeVol) > 0.0)
        {
         if(trade.PositionClosePartial(_Symbol, closeVol, InpDeviation))
           {
            g_partialDone = true;
            Log(StringFormat("partiel %.2f lot a %.2f R", closeVol, rNow));
           }
        }
      else
         g_partialDone = true;   // trop petit pour etre coupe : on passe la suite
     }

   // --- 3. Break-even, couts compris -------------------------------------
   // Un BE pose au prix d'entree exact n'est pas neutre : on sort en payant
   // le spread et la commission. On le decale du cout aller-retour.
   if(!g_beDone && rNow >= InpBE_R)
     {
      double cost = CostInPrice();
      double be   = isLong ? (open + cost) : (open - cost);
      double minD = MinStopDistance();
      bool   room = isLong ? (px - be >= minD) : (be - px >= minD);
      if(room)
        {
         bool better = isLong ? (be > sl || sl == 0.0) : (be < sl || sl == 0.0);
         if(better && trade.PositionModify(_Symbol, NP(be), pos.TakeProfit()))
           {
            g_beDone = true;
            sl = NP(be);
            Log("break-even arme");
           }
        }
     }

   // --- 4. Suiveur chandelier -------------------------------------------
   // SL = plus haut des N dernieres barres - k x ATR (et l'inverse en vente).
   // Il ne recule jamais. C'est la sortie canonique du suivi de tendance :
   // elle laisse respirer la volatilite normale tout en verrouillant le
   // chemin deja parcouru.
   if(InpChandATR > 0.0 && InpChandPeriod > 0)
     {
      double h[], l[];
      if(CopyHigh(_Symbol, PERIOD_CURRENT, 1, InpChandPeriod, h) == InpChandPeriod &&
         CopyLow (_Symbol, PERIOD_CURRENT, 1, InpChandPeriod, l) == InpChandPeriod)
        {
         double cand = isLong ? (h[ArrayMaximum(h)] - InpChandATR * atr)
                              : (l[ArrayMinimum(l)] + InpChandATR * atr);
         cand = NP(cand);

         double minD = MinStopDistance();
         bool   room = isLong ? (px - cand >= minD) : (cand - px >= minD);
         bool   up   = isLong ? (cand > sl) : (cand < sl || sl == 0.0);

         if(room && up)
            if(trade.PositionModify(_Symbol, cand, pos.TakeProfit()))
               Log(StringFormat("chandelier -> %.5f", cand));
        }
     }
  }

//+------------------------------------------------------------------+
//| ENTREE                                                           |
//+------------------------------------------------------------------+
void TryEntry(const double atr)
  {
   // Cooldown : apres une sortie, on laisse retomber la poussiere. Sans
   // cela, le meme niveau se fait casser trois fois de suite dans le bruit.
   if(g_lastExitBar > 0 && InpCooldownBars > 0)
     {
      int since = iBarShift(_Symbol, PERIOD_CURRENT, g_lastExitBar, false);
      if(since < InpCooldownBars) return;
     }

   if(!SessionOK())        return;
   if(!VolatilityOK(atr))  return;
   if(!SpreadOK(atr))      return;

   double up, dn;
   if(!Donchian(InpDonchianPeriod, up, dn)) return;

   // La cassure est jugee sur la CLOTURE de la derniere barre finie, et
   // doit depasser le bord d'une marge en ATR. Deux protections d'un coup :
   // pas de lecture intra-barre (donc pas de biais de backtest), et pas de
   // declenchement sur une meche qui a juste effleure le niveau.
   double close1 = iClose(_Symbol, PERIOD_CURRENT, 1);
   double margin = InpBreakoutATR * atr;

   int dir = 0;
   if(close1 > up + margin)      dir =  1;
   else if(close1 < dn - margin) dir = -1;
   if(dir == 0) return;

   if(!HTFTrendOK(dir)) return;

   if(InpUseRegimeVote && RegimeVotes(dir) < InpVoteRequired)
     {
      Log("signal rejete par le vote de regime");
      return;
     }

   // --- Stop initial -----------------------------------------------------
   // On prend la distance ATR, mais on autorise le stop a s'elargir jusqu'au
   // bord OPPOSE du canal (plafonne a 2x l'ATR pour ne pas se retrouver avec
   // un stop absurde). Le bord oppose est structurel : sous le plus bas des
   // 40 barres, la these de cassure haussiere est simplement morte.
   double price = (dir > 0) ? sym.Ask() : sym.Bid();
   double slDistATR    = InpSL_ATR * atr;
   double slDistStruct = (dir > 0) ? (price - dn) : (up - price);
   double slDist = MathMax(slDistATR, MathMin(slDistStruct, 2.0 * slDistATR));

   double minD = MinStopDistance();
   if(slDist < minD) slDist = minD;

   double sl = NP((dir > 0) ? (price - slDist) : (price + slDist));

   double lot = ComputeLot(slDist);
   if(lot <= 0.0)
     {
      Log("lot calcule nul : risque trop faible ou stop trop large");
      return;
     }

   // Pas de take-profit : la sortie est confiee au chandelier. Un TP fixe
   // ici ramenerait exactement le defaut qu'on cherche a corriger.
   bool ok = (dir > 0) ? trade.Buy (lot, _Symbol, 0.0, sl, 0.0, "APEX brk L")
                       : trade.Sell(lot, _Symbol, 0.0, sl, 0.0, "APEX brk S");

   if(ok)
     {
      g_hasState    = true;
      g_entryPrice  = price;
      g_riskDist    = slDist;
      g_entryBar    = iTime(_Symbol, PERIOD_CURRENT, 0);
      g_partialDone = false;
      g_beDone      = false;
      Log(StringFormat("entree %s lot=%.2f sl=%.5f (1R=%.5f)",
                       dir > 0 ? "LONG" : "SHORT", lot, sl, slDist));
     }
   else
      Print("[APEX] echec ordre : ", trade.ResultRetcode(), " ", trade.ResultRetcodeDescription());
  }

//+------------------------------------------------------------------+
//| CYCLE DE VIE                                                     |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(!sym.Name(_Symbol)) return(INIT_FAILED);
   sym.RefreshRates();

   if(InpDonchianPeriod < 10)
     { Print("[APEX] InpDonchianPeriod < 10 : canal instable."); return(INIT_PARAMETERS_INCORRECT); }
   if(InpATRMedianLen < 20)
     { Print("[APEX] InpATRMedianLen < 20 : mediane non significative."); return(INIT_PARAMETERS_INCORRECT); }
   if(InpVoteRequired < 1 || InpVoteRequired > 3)
     { Print("[APEX] InpVoteRequired doit valoir 1, 2 ou 3."); return(INIT_PARAMETERS_INCORRECT); }
   if(PeriodSeconds(InpHTF) <= PeriodSeconds(PERIOD_CURRENT))
     { Print("[APEX] InpHTF doit etre STRICTEMENT superieure a la TF du graphique."); return(INIT_PARAMETERS_INCORRECT); }

   hATR    = iATR(_Symbol, PERIOD_CURRENT, InpATRPeriod);
   hADX    = iADX(_Symbol, PERIOD_CURRENT, InpADXPeriod);
   hEMAhtf = iMA (_Symbol, InpHTF, InpHTF_EMA, 0, MODE_EMA, PRICE_CLOSE);

   if(hATR == INVALID_HANDLE || hADX == INVALID_HANDLE || hEMAhtf == INVALID_HANDLE)
     { Print("[APEX] creation d'un handle indicateur impossible."); return(INIT_FAILED); }

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpDeviation);
   trade.SetAsyncMode(false);

   // Mode de remplissage : cause n.1 des ordres refuses en silence sur les
   // CFD crypto. On lit ce que le symbole autorise reellement.
   long fill = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   if((fill & SYMBOL_FILLING_FOK) == SYMBOL_FILLING_FOK)      trade.SetTypeFilling(ORDER_FILLING_FOK);
   else if((fill & SYMBOL_FILLING_IOC) == SYMBOL_FILLING_IOC) trade.SetTypeFilling(ORDER_FILLING_IOC);
   else                                                       trade.SetTypeFilling(ORDER_FILLING_RETURN);

   g_peakEquity     = AccountInfoDouble(ACCOUNT_EQUITY);
   g_dayStartEquity = g_peakEquity;

   MqlDateTime t; TimeToStruct(TimeCurrent(), t);
   g_dayStamp = t.day;

   Print("[APEX] initialise sur ", _Symbol, " ", EnumToString((ENUM_TIMEFRAMES)Period()),
         " | risque ", DoubleToString(InpRiskPct, 2), "%/trade | magic ", InpMagic);
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   if(hATR    != INVALID_HANDLE) IndicatorRelease(hATR);
   if(hADX    != INVALID_HANDLE) IndicatorRelease(hADX);
   if(hEMAhtf != INVALID_HANDLE) IndicatorRelease(hEMAhtf);
  }

void OnTick()
  {
   // Tout le moteur travaille A LA CLOTURE DE BARRE. Aucun signal, aucune
   // modification de stop ne depend d'un prix intra-barre. C'est ce qui
   // rend le resultat du testeur comparable au live : un EA qui reagit au
   // tick affiche en "OHLC 1 minute" un resultat qu'il ne reproduira jamais.
   datetime cur = iTime(_Symbol, PERIOD_CURRENT, 0);
   if(cur == g_lastBar) return;
   g_lastBar = cur;

   if(!sym.RefreshRates()) return;

   // Bornes de journee et plus haut d'equity
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   if(equity > g_peakEquity) g_peakEquity = equity;

   MqlDateTime t; TimeToStruct(TimeCurrent(), t);
   if(t.day != g_dayStamp)
     {
      g_dayStamp       = t.day;
      g_dayStartEquity = equity;
     }

   double atrBuf[];
   if(CopyBuffer(hATR, 0, 1, 1, atrBuf) != 1) return;
   double atr = atrBuf[0];
   if(atr <= 0.0) return;

   if(HasPosition())
     {
      ManagePosition(atr);
      return;
     }

   // On vient de sortir : on note la barre pour le cooldown et on efface l'etat.
   if(g_hasState)
     {
      g_hasState    = false;
      g_lastExitBar = cur;
      g_partialDone = false;
      g_beDone      = false;
      g_riskDist    = 0.0;
     }

   if(CircuitBreakerTripped()) return;

   TryEntry(atr);
  }

//+------------------------------------------------------------------+
//| OPTIMISATION -- a lire avant de lancer le moindre balayage        |
//|                                                                   |
//| N'OPTIMISER QUE CES SIX PARAMETRES, dans ces plages larges :       |
//|                                                                   |
//|   InpDonchianPeriod   20 .. 80     pas 10                          |
//|   InpBreakoutATR      0.2 .. 0.8   pas 0.1                         |
//|   InpSL_ATR           1.5 .. 3.0   pas 0.5                         |
//|   InpChandATR         2.0 .. 4.0   pas 0.5                         |
//|   InpERMin            0.20 .. 0.40 pas 0.05                        |
//|   InpTimeStopBars     12 .. 48     pas 12                          |
//|                                                                   |
//| Tout le reste est un choix de structure. Les toucher, c'est        |
//| changer d'EA, pas le regler.                                       |
//|                                                                   |
//| REGLES DE VALIDATION (les memes qui ont elimine 3 cibles sur 5     |
//| lors de la campagne du 25/08) :                                    |
//|   - le jeu retenu doit etre POSITIF sur au moins 3 fenetres hors   |
//|     echantillon sur 4, ET net positif, ET sans fenetre au-dela de  |
//|     25 % de drawdown ;                                             |
//|   - test de voisinage +-20 % sur chaque parametre, un a la fois :  |
//|     aucun voisin ne doit basculer en perte. Un pic isole n'est pas |
//|     un reglage, c'est une coincidence ;                            |
//|   - ne jamais retenir le meilleur score en echantillon. Sur la     |
//|     campagne du 25/08, le classement en echantillon etait PRESQUE  |
//|     EXACTEMENT INVERSE du classement hors echantillon.             |
//+------------------------------------------------------------------+
