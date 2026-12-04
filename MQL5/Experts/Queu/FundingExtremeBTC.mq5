//+------------------------------------------------------------------+
//|                                           FundingExtremeBTC.mq5  |
//|                                                             Queu |
//|                                                                  |
//|  FUNDING EXTREME -- trader les desequilibres de levier sur le BTC|
//|                                                                  |
//|  Idee : le "funding" des contrats perpetuels (Binance BTCUSDT)   |
//|  mesure qui paie qui pour garder sa position. Un funding         |
//|  EXTREMEMENT positif = la foule est trop longue a levier ; un    |
//|  funding extremement negatif = trop courte. Ces desequilibres se |
//|  resorbent souvent par un mouvement contraire (liquidations).    |
//|                                                                  |
//|  Logique, a chaque bougie InpTF (H1) fermee :                    |
//|   1. Nouveau reglement du funding (toutes les 8 h, 00/08/16 UTC) |
//|      -> z-score du taux par rapport aux InpZLookback reglements  |
//|      precedents (90 = 30 jours).                                 |
//|   2. Extreme (z >= +2 : trop long -> VENTE ; z <= -2 : trop      |
//|      court -> ACHAT ; ou seuils absolus) -> setup en attente.    |
//|   3. Confirmation par le prix dans les InpEntryHours suivantes : |
//|      croisement de l'EMA H1 dans le sens du trade (reglable).    |
//|   4. Entree au marche. Stop = InpSlAtr x ATR H1, objectif =      |
//|      InpRR x stop, break-even a InpBreakEvenR, sortie apres      |
//|      InpMaxHoldHours ou quand le funding se normalise.           |
//|   Un seul trade par reglement, une seule position a la fois.     |
//|                                                                  |
//|  Donnees du funding :                                            |
//|   - testeur : CSV dans Common\Files (tools/funding_download.py), |
//|     car WebRequest ne fonctionne pas dans le testeur ;           |
//|   - direct  : Binance via WebRequest (ajouter                    |
//|     https://fapi.binance.com dans Outils > Options > Expert      |
//|     Advisors > URL autorisees), repli sur le CSV sinon.          |
//|                                                                  |
//|  Un reglement n'est utilise qu'a partir de son heure : aucun     |
//|  regard vers le futur. Conversion UTC -> heure serveur avec      |
//|  l'heure d'ete US (PU Prime : serveur = New York + 7 h).         |
//|                                                                  |
//|  Mesure : chaque reglement donne un trade fictif (EXTREME ou     |
//|  NORMAL), chaque confirmation aussi (OK), plus une reference     |
//|  HASARD. Analyse : tools/funding_analyze.py.                     |
//|                                                                  |
//|  Par defaut : SIGNAUX SEULEMENT (InpTradeEnabled = false).       |
//|  Simulateur equivalent : tools/funding_sim.py                    |
//+------------------------------------------------------------------+
#property copyright "Queu"
#property version   "1.00"
#property description "Funding extreme BTC : contre-pied des desequilibres de levier (Binance), confirmation EMA, stop ATR"

#include <Trade/Trade.mqh>

#define FX_VERSION "FUND-1.00"

enum ENUM_FX_TIMEMODE
  {
   FX_TIME_NY_ALIGNED = 0, // Serveur aligne sur la cloture NY (serveur = NY + N h, ex. PU Prime)
   FX_TIME_AUTO       = 1, // Auto : decalage mesure en direct (repli aligne en testeur)
   FX_TIME_MANUAL     = 2  // Manuel : decalage GMT fixe (+1 h l'ete US si coche)
  };

enum ENUM_FX_SIGNAL
  {
   FX_SIG_ZSCORE    = 0, // z-score du funding (relatif a son historique recent)
   FX_SIG_THRESHOLD = 1, // seuils absolus du taux
   FX_SIG_BOTH      = 2  // les deux en meme temps
  };

enum ENUM_FX_CONFIRM
  {
   FX_CONF_NONE      = 0, // aucune : entree a la premiere bougie apres le reglement
   FX_CONF_CLOSE_EMA = 1, // cloture du bon cote de l'EMA
   FX_CONF_CROSS_EMA = 2  // croisement de l'EMA dans le sens du trade
  };

//+------------------------------------------------------------------+
//| Parametres                                                        |
//+------------------------------------------------------------------+
input group "=== General ==="
input bool   InpTradeEnabled      = false;     // Trading reel (false = SIGNAUX SEULEMENT)
input ulong  InpMagic             = 20261220;  // Magic number (unique : 20261180 est pris par VModelBTC_Cont)
input string InpComment           = "FUNDBTC"; // Commentaire des ordres
input ulong  InpDeviationPts      = 200;       // Deviation max a l'execution (en _Point broker)

input group "=== Source du funding ==="
input string InpBinanceSymbol     = "BTCUSDT"; // Contrat perpetuel Binance
input string InpCsvFile           = "funding_BTCUSDT.csv"; // Common\Files : fundingTime(ms UTC),fundingRate
input bool   InpUseWebLive        = true;      // En direct : lire Binance par WebRequest (repli CSV)
input int    InpRefreshMinutes    = 15;        // En direct : rafraichissement
input int    InpStaleHours        = 12;        // Reglement trop ancien au-dela (heures) : ignore

input group "=== Heure ==="
input ENUM_FX_TIMEMODE InpTimeMode = FX_TIME_NY_ALIGNED; // Conversion UTC -> heure serveur
input int    InpAlignedShiftH     = 7;         // Mode aligne : serveur - NY (PU Prime = 7)
input int    InpManualGMTOffset   = 2;         // Mode manuel : decalage GMT du serveur (hiver)
input bool   InpManualServerUsDst = true;      // Mode manuel : le serveur suit l'heure d'ete US

input group "=== Signal du funding ==="
input ENUM_FX_SIGNAL InpSignal    = FX_SIG_ZSCORE; // Definition d'un funding extreme
input int    InpZLookback         = 90;        // z-score : reglements de reference (90 = 30 jours)
input double InpZEntry            = 2.0;       // z-score : |z| minimum pour un extreme
input double InpZExit             = 0.5;       // z-score : funding "normalise" si |z| <= X
input double InpHighRate          = 0.0005;    // Seuil : taux >= X -> foule trop longue (0.05 % / 8 h)
input double InpLowRate           = -0.0002;   // Seuil : taux <= X -> foule trop courte
input bool   InpAllowLong         = true;      // Autoriser les achats (foule trop courte)
input bool   InpAllowShort        = true;      // Autoriser les ventes (foule trop longue)

input group "=== Confirmation par le prix ==="
input ENUM_TIMEFRAMES InpTF       = PERIOD_H1; // Timeframe de travail
input ENUM_FX_CONFIRM InpConfirm  = FX_CONF_CROSS_EMA; // Confirmation
input int    InpEmaPeriod         = 20;        // Periode de l'EMA
input int    InpEntryHours        = 8;         // Fenetre de confirmation apres le reglement (heures)

input group "=== Risque et sorties ==="
input double InpRiskPct           = 0.16;      // Risque par trade (% du balance)
input int    InpAtrPeriod         = 14;        // Periode ATR (sur InpTF)
input double InpSlAtr             = 2.0;       // Stop = X x ATR
input double InpRR                = 2.0;       // Objectif = X x stop
input double InpBreakEvenR        = 1.0;       // Stop au break-even a +X R (0 = jamais)
input int    InpMaxHoldHours      = 48;        // Sortie apres X heures (0 = jamais)
input bool   InpExitOnNormalize   = true;      // Sortir quand le funding se normalise
input double InpMaxSpreadSlPct    = 10.0;      // Refus si spread > X % du stop
input double InpCommissionPerLot  = 0.0;       // Commission aller-retour par lot (devise du compte)

input group "=== Mesure (trades fictifs) ==="
input bool   InpShadowOn          = true;      // Trade fictif a chaque reglement et confirmation
input int    InpShadowHours       = 48;        // Horizon des trades fictifs (heures)
input int    InpShadowRandomEvery = 4;         // Reference HASARD : 1 bougie sur N (0 = off)

input group "=== Journaux ==="
input bool   InpWriteLogs         = true;      // Ecrire les CSV (Common\Files)
input string InpFilePrefix        = "FUNDBTC"; // Prefixe des fichiers
input string InpTestPrefix        = "BT_";     // Marqueur ajoute aux journaux DANS LE TESTEUR (jamais en direct)
input bool   InpVerbose           = true;      // Messages detailles dans le journal Experts

//+------------------------------------------------------------------+
//| Structures et variables globales                                  |
//+------------------------------------------------------------------+
struct SetupState
  {
   bool     active;
   int      dir;
   int      idx;          // index du reglement
   datetime settle;      // heure serveur du reglement
   datetime expire;
   double   z;
   double   rate;
  };

struct PosMeta
  {
   bool     active;
   ulong    ticket;
   ulong    ident;
   int      dir;
   double   entry;
   double   dist;         // 1 R en prix
   double   riskMoney;
   datetime openTime;
   int      idx;          // reglement a l'origine du trade
   double   z;
   double   rate;
   double   mfe, mae;
   bool     beDone;
   string   closeReason;
   int      tries;
  };

struct Shadow
  {
   datetime t;            // ouverture de la bougie d'entree
   int      dir;
   string   code;
   string   reason;
   double   entry;
   double   R;
   double   spread;
   double   atr;
   double   rate;
   double   z;
   datetime settleUtc;
   int      bars;
   double   mfe, mae;
   string   res;
   int      btr;
   double   rf;
  };

CTrade     g_trade;
datetime   g_ft[];          // heure SERVEUR de chaque reglement
datetime   g_futc[];        // heure UTC de chaque reglement
double     g_fr[];          // taux
int        g_fn = 0;
datetime   g_lastRefresh = 0;
datetime   g_lastBar = 0;
int        g_lastIdx = -1;
SetupState g_setup;
PosMeta    g_pos;
Shadow     g_sh[];
int        g_hEma = INVALID_HANDLE, g_hAtr = INVALID_HANDLE;
int        g_autoOffset = 0;
string     g_fileDec, g_fileSh, g_fileTr, g_hash;
string     g_last = "-";

//+------------------------------------------------------------------+
//| Utilitaires                                                       |
//+------------------------------------------------------------------+
string FP(double v)        { return DoubleToString(v, _Digits); }
string F2(double v)        { return DoubleToString(v, 2); }
string DirStr(int d)       { return d > 0 ? "ACHAT" : (d < 0 ? "VENTE" : "-"); }
double Bid()               { return SymbolInfoDouble(_Symbol, SYMBOL_BID); }
double Ask()               { return SymbolInfoDouble(_Symbol, SYMBOL_ASK); }
bool   LogsOn()            { return InpWriteLogs && !MQLInfoInteger(MQL_OPTIMIZATION); }

double NormPrice(double p)
  {
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(ts <= 0)
      return NormalizeDouble(p, _Digits);
   return NormalizeDouble(MathRound(p / ts) * ts, _Digits);
  }

string CsvSafe(string s)
  {
   StringReplace(s, ";", ",");
   StringReplace(s, "\r", " ");
   StringReplace(s, "\n", " ");
   return s;
  }

void AppendCSV(string file, string header, string line)
  {
   if(!LogsOn())
      return;
   int h = FileOpen(file, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON |
                    FILE_SHARE_READ | FILE_SHARE_WRITE);
   if(h == INVALID_HANDLE)
      return;
   if(FileSize(h) == 0)
      FileWriteString(h, header + ";version;params\r\n");
   FileSeek(h, 0, SEEK_END);
   FileWriteString(h, line + ";" + FX_VERSION + ";" + g_hash + "\r\n");
   FileClose(h);
  }

// Melangeur fmix32 (MurmurHash3), identique a tools/funding_sim.py
uint Fmix32(uint h)
  {
   h ^= h >> 16;
   h *= 0x85EBCA6B;
   h ^= h >> 13;
   h *= 0xC2B2AE35;
   h ^= h >> 16;
   return h;
  }

string ParamHash()
  {
   string k = StringFormat("%d|%d|%.4f|%.4f|%.6f|%.6f|%d|%d|%d|%d|%d|%.3f|%d|%.3f|%.3f|%.3f|%d|%d|%.2f|%d|%d|%d",
                           (int)InpSignal, InpZLookback, InpZEntry, InpZExit, InpHighRate, InpLowRate,
                           (int)InpAllowLong, (int)InpAllowShort, (int)InpTF, (int)InpConfirm, InpEmaPeriod,
                           InpRiskPct, InpAtrPeriod, InpSlAtr, InpRR, InpBreakEvenR, InpMaxHoldHours,
                           (int)InpExitOnNormalize, InpMaxSpreadSlPct, InpEntryHours, InpShadowHours,
                           InpShadowRandomEvery);
   uint h = 2166136261;
   for(int i = 0; i < StringLen(k); i++)
     {
      h ^= (uint)StringGetCharacter(k, i);
      h *= 16777619;
     }
   return StringFormat("%08X", h);
  }

//+------------------------------------------------------------------+
//| Heure : UTC -> serveur (heure d'ete US), serveur -> New York      |
//+------------------------------------------------------------------+
datetime NthSunday(int year, int month, int n)
  {
   MqlDateTime s;
   ZeroMemory(s);
   s.year = year;
   s.mon = month;
   s.day = 1;
   datetime t = StructToTime(s);
   TimeToStruct(t, s);
   int first = 1 + (7 - s.day_of_week) % 7;
   return t + (datetime)((first - 1 + 7 * (n - 1)) * 86400);
  }

bool IsUsDst(datetime utc)
  {
   MqlDateTime d;
   TimeToStruct(utc, d);
   return (utc >= NthSunday(d.year, 3, 2) + 7 * 3600 && utc < NthSunday(d.year, 11, 1) + 6 * 3600);
  }

datetime UtcToNY(datetime utc) { return utc - (datetime)((IsUsDst(utc) ? 4 : 5) * 3600); }

int EffectiveTimeMode()
  {
   if(InpTimeMode == FX_TIME_AUTO && MQLInfoInteger(MQL_TESTER))
      return FX_TIME_NY_ALIGNED;
   return (int)InpTimeMode;
  }

void RefreshServerOffset()
  {
   if(InpTimeMode != FX_TIME_AUTO || MQLInfoInteger(MQL_TESTER))
      return;
   long off = (long)(TimeTradeServer() - TimeGMT());
   g_autoOffset = (int)(MathRound(off / 900.0) * 900);
  }

datetime UtcToServer(datetime utc)
  {
   int mode = EffectiveTimeMode();
   if(mode == FX_TIME_NY_ALIGNED)
      return UtcToNY(utc) + (datetime)(InpAlignedShiftH * 3600);
   if(mode == FX_TIME_AUTO)
      return utc + (datetime)g_autoOffset;
   datetime s = utc + (datetime)(InpManualGMTOffset * 3600);
   if(InpManualServerUsDst && IsUsDst(utc))
      s += 3600;
   return s;
  }

datetime ServerToNY(datetime srv)
  {
   int mode = EffectiveTimeMode();
   if(mode == FX_TIME_NY_ALIGNED)
      return srv - (datetime)(InpAlignedShiftH * 3600);
   datetime utc;
   if(mode == FX_TIME_AUTO)
      utc = srv - (datetime)g_autoOffset;
   else
     {
      utc = srv - (datetime)(InpManualGMTOffset * 3600);
      if(InpManualServerUsDst && IsUsDst(utc))
         utc -= 3600;
     }
   return UtcToNY(utc);
  }

//+------------------------------------------------------------------+
//| Donnees du funding                                                |
//+------------------------------------------------------------------+
void ClearFunding()
  {
   ArrayResize(g_ft, 0);
   ArrayResize(g_futc, 0);
   ArrayResize(g_fr, 0);
   g_fn = 0;
  }

// Ajoute un reglement (ms UTC). Les donnees doivent arriver dans l'ordre chronologique.
void AddFunding(long ms, double rate)
  {
   if(ms <= 0)
      return;
   datetime utc = (datetime)(ms / 1000);
   if(g_fn > 0 && utc <= g_futc[g_fn - 1])
      return;                                   // doublon ou desordre : ignore
   ArrayResize(g_ft, g_fn + 1, 1000);
   ArrayResize(g_futc, g_fn + 1, 1000);
   ArrayResize(g_fr, g_fn + 1, 1000);
   g_futc[g_fn] = utc;
   g_ft[g_fn] = UtcToServer(utc);
   g_fr[g_fn] = rate;
   g_fn++;
  }

// CSV : une ligne "fundingTime,fundingRate" (ms UTC, taux decimal) ; l'en-tete est ignore
bool LoadCsv()
  {
   if(!FileIsExist(InpCsvFile, FILE_COMMON))
     {
      PrintFormat("[FUND] CSV introuvable : Common\\Files\\%s (tools/funding_download.py le cree)", InpCsvFile);
      return false;
     }
   int h = FileOpen(InpCsvFile, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ);
   if(h == INVALID_HANDLE)
      return false;
   ClearFunding();
   while(!FileIsEnding(h))
     {
      string ln = FileReadString(h);
      string f[];
      if(StringSplit(ln, ',', f) < 2)
         continue;
      long ms = StringToInteger(f[0]);
      if(ms > 0)
         AddFunding(ms, StringToDouble(f[1]));
     }
   FileClose(h);
   PrintFormat("[FUND] %d reglements charges depuis %s", g_fn, InpCsvFile);
   return g_fn > 0;
  }

// En direct : historique des reglements sur Binance
bool FetchLive()
  {
   int limit = MathMin(InpZLookback + 10, 1000);
   string url = "https://fapi.binance.com/fapi/v1/fundingRate?symbol=" + InpBinanceSymbol +
                "&limit=" + IntegerToString(limit);
   char post[], res[];
   string hdr;
   ResetLastError();
   int code = WebRequest("GET", url, "", 5000, post, res, hdr);
   if(code != 200)
     {
      PrintFormat("[FUND] WebRequest echoue (code %d, erreur %d) : URL https://fapi.binance.com autorisee ?", code, GetLastError());
      return false;
     }
   string js = CharArrayToString(res, 0, WHOLE_ARRAY, CP_UTF8);
   ClearFunding();
   int pos = 0;
   while(true)
     {
      int t = StringFind(js, "\"fundingTime\":", pos);
      if(t < 0)
         break;
      t += 14;
      int tEnd = t;
      while(tEnd < StringLen(js) && StringGetCharacter(js, tEnd) >= '0' && StringGetCharacter(js, tEnd) <= '9')
         tEnd++;
      long ms = StringToInteger(StringSubstr(js, t, tEnd - t));
      // le taux est dans le meme objet : chercher avant la fin de l'objet
      int objEnd = StringFind(js, "}", t);
      int objStart = t;
      while(objStart > 0 && StringGetCharacter(js, objStart) != '{')
         objStart--;
      int r = StringFind(js, "\"fundingRate\":\"", objStart);
      if(r < 0 || (objEnd >= 0 && r > objEnd))
        {
         pos = tEnd;
         continue;
        }
      r += 15;
      int rEnd = StringFind(js, "\"", r);
      if(rEnd < 0)
         break;
      AddFunding(ms, StringToDouble(StringSubstr(js, r, rEnd - r)));
      pos = (objEnd > 0) ? objEnd : rEnd;
     }
   g_lastRefresh = TimeCurrent();
   return g_fn > 0;
  }

void RefreshFunding(bool force)
  {
   if(MQLInfoInteger(MQL_TESTER))
     {
      if(g_fn == 0)
         LoadCsv();
      return;
     }
   if(!force && TimeCurrent() - g_lastRefresh < InpRefreshMinutes * 60)
      return;
   g_lastRefresh = TimeCurrent();
   if(!(InpUseWebLive && FetchLive()))
      LoadCsv();
  }

// Dernier reglement dont l'heure serveur <= t (recherche dichotomique)
int IndexAt(datetime t)
  {
   int lo = 0, hi = g_fn - 1, ans = -1;
   while(lo <= hi)
     {
      int m = (lo + hi) / 2;
      if(g_ft[m] <= t)
        {
         ans = m;
         lo = m + 1;
        }
      else
         hi = m - 1;
     }
   return ans;
  }

// z-score du reglement idx par rapport aux InpZLookback precedents (idx exclu)
bool ZScore(int idx, double &z)
  {
   z = 0;
   int n = InpZLookback;
   if(idx < n || n < 2)
      return false;
   double s = 0, s2 = 0;
   for(int k = idx - n; k < idx; k++)
     {
      s += g_fr[k];
      s2 += g_fr[k] * g_fr[k];
     }
   double mean = s / n;
   double var = s2 / n - mean * mean;
   if(var <= 0)
      return false;
   z = (g_fr[idx] - mean) / MathSqrt(var);
   return true;
  }

// Biais contrarian : -1 = foule trop longue (vendre), +1 = trop courte (acheter), 0 = rien
int Bias(double rate, double z, bool zok)
  {
   int bz = 0, bt = 0;
   if(zok)
      bz = (z >= InpZEntry) ? -1 : ((z <= -InpZEntry) ? 1 : 0);
   bt = (rate >= InpHighRate) ? -1 : ((rate <= InpLowRate) ? 1 : 0);
   int b = 0;
   if(InpSignal == FX_SIG_ZSCORE)
      b = bz;
   else if(InpSignal == FX_SIG_THRESHOLD)
      b = bt;
   else
      b = (bz == bt) ? bz : 0;
   if(b > 0 && !InpAllowLong)
      return 0;
   if(b < 0 && !InpAllowShort)
      return 0;
   return b;
  }

bool IsNormalized(int dir, double rate, double z, bool zok)
  {
   if(InpSignal == FX_SIG_THRESHOLD)
      return (dir < 0) ? (rate < InpHighRate * 0.5) : (rate > InpLowRate * 0.5);
   return zok && MathAbs(z) <= InpZExit;
  }

//+------------------------------------------------------------------+
//| Journaux                                                          |
//+------------------------------------------------------------------+
string DecHeader()
  {
   return "heure_serveur;heure_ny;evenement;sens;reglement_utc;taux;z;cloture;ema;atr;spread;raison";
  }

void LogDec(string ev, int dir, int idx, double z, string reason, double close = 0, double ema = 0, double atr = 0)
  {
   g_last = ev + (dir != 0 ? " " + DirStr(dir) : "") + " : " + reason;
   if(InpVerbose)
      PrintFormat("[FUND] %s %s | %s", ev, DirStr(dir), reason);
   datetime srv = TimeCurrent();
   string line = TimeToString(srv, TIME_DATE | TIME_SECONDS) + ";" + TimeToString(ServerToNY(srv), TIME_DATE | TIME_SECONDS) +
                 ";" + ev + ";" + DirStr(dir) + ";" +
                 (idx >= 0 ? TimeToString(g_futc[idx], TIME_DATE | TIME_MINUTES) : "") + ";" +
                 (idx >= 0 ? DoubleToString(g_fr[idx], 6) : "") + ";" + DoubleToString(z, 2) + ";" +
                 (close > 0 ? FP(close) : "") + ";" + (ema > 0 ? FP(ema) : "") + ";" + (atr > 0 ? FP(atr) : "") + ";" +
                 FP(Ask() - Bid()) + ";" + CsvSafe(reason);
   AppendCSV(g_fileDec, DecHeader(), line);
  }

string ShHeader()
  {
   return "touch_ny;sens;code;raison;entree;r_pts;r_brut_pts;spread_pts;atr_pts;resultat;bougies_resultat;r_final;"
          "mfe_r;mae_r;funding_rate;funding_z;reglement_utc";
  }

string TrHeader()
  {
   return "ouverture_ny;fermeture_ny;sens;reglement_utc;funding_rate;funding_z;entree;sl;tp;sl_dist;lot;risque;"
          "mfe_r;mae_r;profit;profit_r;sortie;ticket";
  }

//+------------------------------------------------------------------+
//| Trades fictifs                                                    |
//+------------------------------------------------------------------+
void AddShadow(const MqlRates &b, int dir, string code, string reason, double atr, double rate, double z, datetime settleUtc)
  {
   if(!InpShadowOn || MQLInfoInteger(MQL_OPTIMIZATION) || dir == 0 || atr <= 0)
      return;
   int n = ArraySize(g_sh);
   ArrayResize(g_sh, n + 1, 64);
   g_sh[n].t = b.time;
   g_sh[n].dir = dir;
   g_sh[n].code = code;
   g_sh[n].reason = reason;
   g_sh[n].entry = b.close;
   g_sh[n].R = InpSlAtr * atr;
   g_sh[n].spread = Ask() - Bid();
   g_sh[n].atr = atr;
   g_sh[n].rate = rate;
   g_sh[n].z = z;
   g_sh[n].settleUtc = settleUtc;
   g_sh[n].bars = 0;
   g_sh[n].mfe = 0;
   g_sh[n].mae = 0;
   g_sh[n].res = "";
   g_sh[n].btr = 0;
   g_sh[n].rf = 0;
  }

void WriteShadow(int k)
  {
   string line = TimeToString(ServerToNY(g_sh[k].t), TIME_DATE | TIME_MINUTES) + ";" + DirStr(g_sh[k].dir) + ";" +
                 g_sh[k].code + ";" + CsvSafe(g_sh[k].reason) + ";" + FP(g_sh[k].entry) + ";" + F2(g_sh[k].R) + ";" +
                 F2(g_sh[k].R) + ";" + F2(g_sh[k].spread) + ";" + F2(g_sh[k].atr) + ";" + g_sh[k].res + ";" +
                 IntegerToString(g_sh[k].btr) + ";" + DoubleToString(g_sh[k].rf, 3) + ";" +
                 DoubleToString(g_sh[k].mfe, 3) + ";" + DoubleToString(g_sh[k].mae, 3) + ";" +
                 DoubleToString(g_sh[k].rate, 6) + ";" + DoubleToString(g_sh[k].z, 2) + ";" +
                 (g_sh[k].settleUtc > 0 ? TimeToString(g_sh[k].settleUtc, TIME_DATE | TIME_MINUTES) : "");
   AppendCSV(g_fileSh, ShHeader(), line);
  }

// Meme regle que les vrais trades : +InpRR R ou -1 R (les deux dans la meme bougie = perte),
// sinon valorisation a la cloture apres InpShadowHours.
void UpdateShadows(const MqlRates &b)
  {
   int n = ArraySize(g_sh);
   int horizon = (int)MathMax(1, MathRound(InpShadowHours * 3600.0 / PeriodSeconds(InpTF)));
   int w = 0;
   for(int k = 0; k < n; k++)
     {
      if(b.time > g_sh[k].t && g_sh[k].res == "")
        {
         double R = g_sh[k].R;
         int d = g_sh[k].dir;
         double fav = (d > 0) ? (b.high - g_sh[k].entry) / R : (g_sh[k].entry - b.low) / R;
         double adv = (d > 0) ? (b.low - g_sh[k].entry) / R : (g_sh[k].entry - b.high) / R;
         g_sh[k].bars++;
         g_sh[k].mfe = MathMax(g_sh[k].mfe, fav);
         g_sh[k].mae = MathMin(g_sh[k].mae, adv);
         if(adv <= -1.0)
           {
            g_sh[k].res = "SL";
            g_sh[k].rf = -1.0;
           }
         else if(fav >= InpRR)
           {
            g_sh[k].res = "TP";
            g_sh[k].rf = InpRR;
           }
         else if(g_sh[k].bars >= horizon)
           {
            g_sh[k].res = "TEMPS";
            g_sh[k].rf = d * (b.close - g_sh[k].entry) / R;
           }
         if(g_sh[k].res != "")
           {
            g_sh[k].btr = g_sh[k].bars;
            WriteShadow(k);
            continue;
           }
        }
      if(w != k)
         g_sh[w] = g_sh[k];
      w++;
     }
   if(w != n)
      ArrayResize(g_sh, w, 64);
  }

//+------------------------------------------------------------------+
//| Position                                                          |
//+------------------------------------------------------------------+
string GVN(string k) { return "FUNDBTC_" + IntegerToString((long)InpMagic) + "_" + k; }

void SavePos()
  {
   if(!g_pos.active)
      return;
   GlobalVariableSet(GVN("ticket"), (double)g_pos.ticket);
   GlobalVariableSet(GVN("ident"), (double)g_pos.ident);
   GlobalVariableSet(GVN("dir"), g_pos.dir);
   GlobalVariableSet(GVN("entry"), g_pos.entry);
   GlobalVariableSet(GVN("dist"), g_pos.dist);
   GlobalVariableSet(GVN("risk"), g_pos.riskMoney);
   GlobalVariableSet(GVN("open"), (double)g_pos.openTime);
   GlobalVariableSet(GVN("idx_utc"), (double)(g_pos.idx >= 0 ? g_futc[g_pos.idx] : 0));
   GlobalVariableSet(GVN("z"), g_pos.z);
   GlobalVariableSet(GVN("rate"), g_pos.rate);
   GlobalVariableSet(GVN("mfe"), g_pos.mfe);
   GlobalVariableSet(GVN("mae"), g_pos.mae);
   GlobalVariableSet(GVN("be"), g_pos.beDone ? 1 : 0);
  }

void ResetPos()
  {
   g_pos.active = false;
   g_pos.ticket = 0;
   g_pos.ident = 0;
   g_pos.dir = 0;
   g_pos.entry = 0;
   g_pos.dist = 0;
   g_pos.riskMoney = 0;
   g_pos.openTime = 0;
   g_pos.idx = -1;
   g_pos.z = 0;
   g_pos.rate = 0;
   g_pos.mfe = 0;
   g_pos.mae = 0;
   g_pos.beDone = false;
   g_pos.closeReason = "";
   g_pos.tries = 0;
  }

int IndexOfUtc(datetime utc)
  {
   for(int i = g_fn - 1; i >= 0; i--)
      if(g_futc[i] == utc)
         return i;
   return -1;
  }

void RestorePos()
  {
   ResetPos();
   if(!GlobalVariableCheck(GVN("ticket")))
      return;
   g_pos.active = true;
   g_pos.ticket = (ulong)GlobalVariableGet(GVN("ticket"));
   g_pos.ident = (ulong)GlobalVariableGet(GVN("ident"));
   g_pos.dir = (int)GlobalVariableGet(GVN("dir"));
   g_pos.entry = GlobalVariableGet(GVN("entry"));
   g_pos.dist = GlobalVariableGet(GVN("dist"));
   g_pos.riskMoney = GlobalVariableGet(GVN("risk"));
   g_pos.openTime = (datetime)GlobalVariableGet(GVN("open"));
   g_pos.idx = IndexOfUtc((datetime)GlobalVariableGet(GVN("idx_utc")));
   g_pos.z = GlobalVariableGet(GVN("z"));
   g_pos.rate = GlobalVariableGet(GVN("rate"));
   g_pos.mfe = GlobalVariableGet(GVN("mfe"));
   g_pos.mae = GlobalVariableGet(GVN("mae"));
   g_pos.beDone = GlobalVariableGet(GVN("be")) > 0.5;
   PrintFormat("[FUND] position restauree : ticket %I64u %s", g_pos.ticket, DirStr(g_pos.dir));
  }

bool HasOurPosition()
  {
   for(int k = PositionsTotal() - 1; k >= 0; k--)
     {
      ulong t = PositionGetTicket(k);
      if(t > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic)
         return true;
     }
   return false;
  }

double CurrentR()
  {
   if(!g_pos.active || g_pos.dist <= 0)
      return 0;
   return (g_pos.dir > 0) ? (Bid() - g_pos.entry) / g_pos.dist : (g_pos.entry - Ask()) / g_pos.dist;
  }

void ClosePos(string reason)
  {
   if(!g_pos.active || !PositionSelectByTicket(g_pos.ticket))
      return;
   g_pos.closeReason = reason;
   if(g_trade.PositionClose(g_pos.ticket))
      LogDec("SORTIE", g_pos.dir, g_pos.idx, g_pos.z, reason + " a " + F2(CurrentR()) + " R");
  }

void Finalize()
  {
   if(!HistorySelectByPosition(g_pos.ident))
     {
      if(++g_pos.tries < 50)
         return;
     }
   double profit = 0;
   datetime ct = 0;
   long reason = -1;
   bool found = false;
   for(int k = 0; k < HistoryDealsTotal(); k++)
     {
      ulong d = HistoryDealGetTicket(k);
      if(d == 0 || (ulong)HistoryDealGetInteger(d, DEAL_POSITION_ID) != g_pos.ident)
         continue;
      profit += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_COMMISSION) +
                HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_FEE);
      long en = HistoryDealGetInteger(d, DEAL_ENTRY);
      if(en == DEAL_ENTRY_OUT || en == DEAL_ENTRY_OUT_BY || en == DEAL_ENTRY_INOUT)
        {
         datetime t = (datetime)HistoryDealGetInteger(d, DEAL_TIME);
         if(t >= ct)
           {
            ct = t;
            reason = HistoryDealGetInteger(d, DEAL_REASON);
            found = true;
           }
        }
     }
   if(!found && ++g_pos.tries < 50)
      return;
   string exitR = g_pos.closeReason;
   if(exitR == "")
      exitR = (reason == DEAL_REASON_SL) ? (g_pos.beDone ? "BE" : "SL") : ((reason == DEAL_REASON_TP) ? "TP" : "AUTRE");
   double r = (g_pos.riskMoney > 0) ? profit / g_pos.riskMoney : 0;
   double sl = (g_pos.dir > 0) ? g_pos.entry - g_pos.dist : g_pos.entry + g_pos.dist;
   double tp = (g_pos.dir > 0) ? g_pos.entry + InpRR * g_pos.dist : g_pos.entry - InpRR * g_pos.dist;
   string line = TimeToString(ServerToNY(g_pos.openTime), TIME_DATE | TIME_MINUTES) + ";" +
                 TimeToString(ServerToNY(ct > 0 ? ct : TimeCurrent()), TIME_DATE | TIME_MINUTES) + ";" +
                 DirStr(g_pos.dir) + ";" + (g_pos.idx >= 0 ? TimeToString(g_futc[g_pos.idx], TIME_DATE | TIME_MINUTES) : "") + ";" +
                 DoubleToString(g_pos.rate, 6) + ";" + DoubleToString(g_pos.z, 2) + ";" + FP(g_pos.entry) + ";" + FP(sl) + ";" +
                 FP(tp) + ";" + F2(g_pos.dist) + ";;" + F2(g_pos.riskMoney) + ";" + F2(g_pos.mfe) + ";" + F2(g_pos.mae) + ";" +
                 F2(profit) + ";" + F2(r) + ";" + exitR + ";" + IntegerToString((long)g_pos.ticket);
   AppendCSV(g_fileTr, TrHeader(), line);
   LogDec("BILAN", g_pos.dir, g_pos.idx, g_pos.z, StringFormat("%s : %.2f (%.2f R)", exitR, profit, r));
   ResetPos();
   GlobalVariablesDeleteAll(GVN(""));
  }

// A chaque tick : MFE/MAE, break-even (jamais de recul du stop), detection de la fermeture
void ManageTick()
  {
   if(!g_pos.active)
      return;
   if(!PositionSelectByTicket(g_pos.ticket))
     {
      Finalize();
      return;
     }
   double r = CurrentR();
   g_pos.mfe = MathMax(g_pos.mfe, r);
   g_pos.mae = MathMin(g_pos.mae, r);
   if(!g_pos.beDone && InpBreakEvenR > 0 && r >= InpBreakEvenR)
     {
      double be = NormPrice(g_pos.entry);
      double cur = PositionGetDouble(POSITION_SL);
      bool tighter = (cur <= 0) || (g_pos.dir > 0 ? be > cur : be < cur);
      long lvl = MathMax(SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL), SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL));
      bool room = (g_pos.dir > 0) ? (Bid() - be > lvl * _Point) : (be - Ask() > lvl * _Point);
      if(tighter && room && g_trade.PositionModify(g_pos.ticket, be, PositionGetDouble(POSITION_TP)))
        {
         g_pos.beDone = true;
         LogDec("BE", g_pos.dir, g_pos.idx, g_pos.z, "stop au prix d'entree " + FP(be));
        }
     }
   SavePos();
  }

//+------------------------------------------------------------------+
//| Entree                                                            |
//+------------------------------------------------------------------+
bool ReadInd(int h, int count, double &buf[])
  {
   ArraySetAsSeries(buf, true);
   return (h != INVALID_HANDLE && CopyBuffer(h, 0, 1, count, buf) == count);
  }

void TryEntry(int dir, int idx, double z, double rate, double atr)
  {
   if(g_pos.active || HasOurPosition())
     {
      LogDec("REFUS_ENTREE", dir, idx, z, "position deja ouverte");
      return;
     }
   double bid = Bid(), ask = Ask(), spread = ask - bid;
   double dist = InpSlAtr * atr;
   if(dist <= 0)
     {
      LogDec("REFUS_ENTREE", dir, idx, z, "ATR indisponible");
      return;
     }
   if(spread > dist * InpMaxSpreadSlPct / 100.0)
     {
      LogDec("REFUS_ENTREE", dir, idx, z, StringFormat("spread %.2f = %.1f%% du stop (max %.1f%%)", spread, 100 * spread / dist, InpMaxSpreadSlPct));
      return;
     }
   double entry = (dir > 0) ? ask : bid;
   // Ventes : stop et objectif se declenchent au Ask -> decales du spread
   double sl = NormPrice((dir > 0) ? entry - dist : entry + dist + spread);
   double tp = NormPrice((dir > 0) ? entry + InpRR * dist : entry - InpRR * dist + spread);
   // Lot exact : perte au stop = risque choisi (conversion de devise via OrderCalcProfit)
   double budget = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPct / 100.0;
   double pr = 0, lossPerLot = 0;
   if(OrderCalcProfit(dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, entry, sl, pr) && pr < 0)
      lossPerLot = -pr;
   lossPerLot += MathMax(0.0, InpCommissionPerLot);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(lossPerLot <= 0 || step <= 0)
     {
      LogDec("REFUS_ENTREE", dir, idx, z, "perte par lot incalculable");
      return;
     }
   double lot = MathFloor(budget / lossPerLot / step + 1e-9) * step;
   lot = NormalizeDouble(lot, (int)MathMax(0, MathCeil(-MathLog10(step) - 1e-9)));
   if(lot < vmin - 1e-9)
     {
      LogDec("REFUS_ENTREE", dir, idx, z, StringFormat("lot minimum %.2f depasse le risque (risque min %.2f > %.2f)", vmin, vmin * lossPerLot, budget));
      return;
     }
   if(vmax > 0 && lot > vmax)
      lot = vmax;
   string plan = StringFormat("%s %.2f lot @ %s, stop %s (%.2f ATR), objectif %s, funding %.4f%% z %.2f",
                              DirStr(dir), lot, FP(entry), FP(sl), InpSlAtr, FP(tp), 100 * rate, z);
   if(!InpTradeEnabled)
     {
      LogDec("SIGNAL", dir, idx, z, "MODE SIGNAUX : " + plan);
      string nm = "FUND_" + IntegerToString((long)TimeCurrent());
      ObjectCreate(0, nm, dir > 0 ? OBJ_ARROW_BUY : OBJ_ARROW_SELL, 0, TimeCurrent(), entry);
      return;
     }
   bool ok = (dir > 0) ? g_trade.Buy(lot, _Symbol, 0, sl, tp, InpComment) : g_trade.Sell(lot, _Symbol, 0, sl, tp, InpComment);
   uint rc = g_trade.ResultRetcode();
   if(!ok || (rc != TRADE_RETCODE_DONE && rc != TRADE_RETCODE_PLACED && rc != TRADE_RETCODE_DONE_PARTIAL))
     {
      LogDec("REFUS_ENTREE", dir, idx, z, StringFormat("ordre rejete (%u %s)", rc, g_trade.ResultRetcodeDescription()));
      return;
     }
   ResetPos();
   for(int k = PositionsTotal() - 1; k >= 0; k--)
     {
      ulong t = PositionGetTicket(k);
      if(t == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      g_pos.active = true;
      g_pos.ticket = t;
      g_pos.ident = (ulong)PositionGetInteger(POSITION_IDENTIFIER);
      g_pos.entry = PositionGetDouble(POSITION_PRICE_OPEN);
      g_pos.openTime = (datetime)PositionGetInteger(POSITION_TIME);
      break;
     }
   g_pos.dir = dir;
   g_pos.dist = MathAbs(g_pos.entry - sl);
   g_pos.riskMoney = lot * lossPerLot;
   g_pos.idx = idx;
   g_pos.z = z;
   g_pos.rate = rate;
   SavePos();
   LogDec("ENTREE", dir, idx, z, plan);
  }

//+------------------------------------------------------------------+
//| Traitement d'une bougie fermee                                    |
//+------------------------------------------------------------------+
void OnNewBar()
  {
   MqlRates rr[];
   ArraySetAsSeries(rr, true);
   if(CopyRates(_Symbol, InpTF, 1, 2, rr) != 2)
      return;
   MqlRates b = rr[0];
   datetime barClose = b.time + PeriodSeconds(InpTF);
   double ema[], atrb[];
   if(!ReadInd(g_hEma, 2, ema) || !ReadInd(g_hAtr, 1, atrb))
      return;
   double atr = atrb[0];

   // 1. trades fictifs ouverts
   UpdateShadows(b);

   // 2. sorties a la cloture : duree max, funding normalise
   if(g_pos.active && PositionSelectByTicket(g_pos.ticket))
     {
      if(InpMaxHoldHours > 0 && barClose - g_pos.openTime >= InpMaxHoldHours * 3600)
         ClosePos("TEMPS");
      else if(InpExitOnNormalize)
        {
         int ci = IndexAt(barClose);
         if(ci > g_pos.idx && ci >= 0)
           {
            double cz = 0;
            bool czok = ZScore(ci, cz);
            if(IsNormalized(g_pos.dir, g_fr[ci], cz, czok))
               ClosePos(StringFormat("NORMALISE (z %.2f)", cz));
           }
        }
     }

   // 3. nouveau reglement du funding
   int idx = IndexAt(barClose);
   if(idx >= 0 && idx != g_lastIdx)
     {
      g_lastIdx = idx;
      if(barClose - g_ft[idx] <= InpStaleHours * 3600)
        {
         double z = 0;
         bool zok = ZScore(idx, z);
         int bias = Bias(g_fr[idx], z, zok);
         if(InpSignal != FX_SIG_THRESHOLD && !zok)
            LogDec("DONNEES", 0, idx, 0, StringFormat("historique du funding insuffisant (%d/%d reglements)", idx, InpZLookback));
         else
           {
            // trade fictif de reglement : contre-pied du signe du desequilibre, extreme ou non
            int sdir = (bias != 0) ? bias : ((zok ? z : g_fr[idx]) > 0 ? -1 : 1);
            AddShadow(b, sdir, bias != 0 ? "EXTREME" : "NORMAL", StringFormat("reglement, z %.2f", z), atr, g_fr[idx], z, g_futc[idx]);
            if(bias != 0)
              {
               if(g_setup.active)
                  LogDec("REMPLACE", g_setup.dir, g_setup.idx, g_setup.z, "nouveau reglement extreme");
               g_setup.active = true;
               g_setup.dir = bias;
               g_setup.idx = idx;
               g_setup.settle = g_ft[idx];
               g_setup.expire = g_ft[idx] + InpEntryHours * 3600;
               g_setup.z = z;
               g_setup.rate = g_fr[idx];
               LogDec("FUNDING_EXTREME", bias, idx, z, StringFormat("taux %.4f%%, z %.2f : foule trop %s -> attente de confirmation jusqu'a %s",
                      100 * g_fr[idx], z, bias < 0 ? "longue" : "courte", TimeToString(g_setup.expire, TIME_DATE | TIME_MINUTES)));
              }
           }
        }
     }

   // 4. confirmation du setup
   if(g_setup.active)
     {
      if(barClose > g_setup.expire)
        {
         LogDec("EXPIRE", g_setup.dir, g_setup.idx, g_setup.z, "pas de confirmation dans la fenetre");
         g_setup.active = false;
        }
      else
        {
         bool conf = false;
         if(InpConfirm == FX_CONF_NONE)
            conf = true;
         else if(InpConfirm == FX_CONF_CLOSE_EMA)
            conf = (g_setup.dir < 0) ? (b.close < ema[0]) : (b.close > ema[0]);
         else
            conf = (g_setup.dir < 0) ? (rr[1].close >= ema[1] && b.close < ema[0])
                                     : (rr[1].close <= ema[1] && b.close > ema[0]);
         if(conf)
           {
            AddShadow(b, g_setup.dir, "OK", "confirmation prix", atr, g_setup.rate, g_setup.z, g_futc[g_setup.idx]);
            LogDec("CONFIRMATION", g_setup.dir, g_setup.idx, g_setup.z, "prix confirme le contre-pied", b.close, ema[0], atr);
            TryEntry(g_setup.dir, g_setup.idx, g_setup.z, g_setup.rate, atr);
            g_setup.active = false;
           }
        }
     }

   // 5. reference HASARD (meme hachage que le simulateur)
   if(InpShadowRandomEvery > 0)
     {
      uint h = Fmix32((uint)((ulong)(b.time / 3600) & 0xFFFFFFFF));
      if(h % (uint)InpShadowRandomEvery == 0)
         AddShadow(b, ((h >> 8) & 1) ? 1 : -1, "HASARD", "reference aleatoire", atr, 0, 0, 0);
     }
  }

//+------------------------------------------------------------------+
//| Tableau de bord (commentaire du graphique)                        |
//+------------------------------------------------------------------+
void Dashboard()
  {
   if(MQLInfoInteger(MQL_OPTIMIZATION) || (MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_VISUAL_MODE)))
      return;
   string s = "FUNDING EXTREME BTC  [" + (InpTradeEnabled ? "TRADING ACTIF" : "SIGNAUX SEULEMENT") + "]  " + _Symbol + "\n";
   s += "Heure NY : " + TimeToString(ServerToNY(TimeCurrent()), TIME_DATE | TIME_SECONDS) + "\n";
   int i = IndexAt(TimeCurrent());
   if(i >= 0)
     {
      double z = 0;
      bool zok = ZScore(i, z);
      s += StringFormat("Dernier funding : %.4f %% (reglement %s UTC)  z %s  -> %s\n", 100 * g_fr[i],
                        TimeToString(g_futc[i], TIME_DATE | TIME_MINUTES), zok ? DoubleToString(z, 2) : "n/d",
                        Bias(g_fr[i], z, zok) < 0 ? "foule trop LONGUE" : (Bias(g_fr[i], z, zok) > 0 ? "foule trop COURTE" : "normal"));
     }
   else
      s += "Funding : aucune donnee (CSV ou WebRequest)\n";
   s += g_setup.active ? StringFormat("Setup %s en attente de confirmation jusqu'a %s\n", DirStr(g_setup.dir),
                                      TimeToString(g_setup.expire, TIME_DATE | TIME_MINUTES)) : "Aucun setup\n";
   s += g_pos.active ? StringFormat("Position %s  R %.2f  MFE %.2f  MAE %.2f\n", DirStr(g_pos.dir), CurrentR(), g_pos.mfe, g_pos.mae)
                     : "Aucune position\n";
   s += "Derniere decision : " + g_last;
   Comment(s);
  }

//+------------------------------------------------------------------+
//| Evenements                                                        |
// Marqueur de testeur (regle maison, comme les EA V MODEL) : en testeur ou en
// optimisation, les journaux du dossier COMMUN prennent le prefixe InpTestPrefix,
// pour ne jamais se melanger aux journaux du direct.
string PrefixeFichiers()
  {
   if(MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION))
      return InpTestPrefix + InpFilePrefix;
   return InpFilePrefix;
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   g_fileDec = PrefixeFichiers() + "_decisions.csv";
   g_fileSh  = PrefixeFichiers() + "_shadow.csv";
   g_fileTr  = PrefixeFichiers() + "_trades.csv";
   g_hash    = ParamHash();
   g_setup.active = false;
   g_lastIdx = -1;
   g_lastBar = 0;
   ArrayResize(g_sh, 0);
   g_hEma = iMA(_Symbol, InpTF, InpEmaPeriod, 0, MODE_EMA, PRICE_CLOSE);
   g_hAtr = iATR(_Symbol, InpTF, InpAtrPeriod);
   if(g_hEma == INVALID_HANDLE || g_hAtr == INVALID_HANDLE)
      return INIT_FAILED;
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(InpDeviationPts);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   if(MQLInfoInteger(MQL_TESTER))
      GlobalVariablesDeleteAll(GVN(""));
   RefreshServerOffset();
   ClearFunding();
   RefreshFunding(true);
   RestorePos();
   if(StringFind(_Symbol, "BTC") < 0 && StringFind(_Symbol, "XBT") < 0)
      PrintFormat("[FUND] ATTENTION : concu pour le BTC, symbole courant %s", _Symbol);
   PrintFormat("[FUND] Funding extreme BTC %s demarre | params %s | %s | %d reglements de funding",
               FX_VERSION, g_hash, InpTradeEnabled ? "TRADING ACTIF" : "SIGNAUX SEULEMENT", g_fn);
   EventSetTimer(5);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   SavePos();
   if(g_hEma != INVALID_HANDLE) IndicatorRelease(g_hEma);
   if(g_hAtr != INVALID_HANDLE) IndicatorRelease(g_hAtr);
   Comment("");
  }

void OnTick()
  {
   RefreshServerOffset();
   RefreshFunding(false);
   ManageTick();
   datetime t0 = iTime(_Symbol, InpTF, 0);
   if(t0 > 0 && t0 != g_lastBar)
     {
      g_lastBar = t0;
      OnNewBar();
      Dashboard();
     }
  }

void OnTimer()
  {
   Dashboard();
  }
//+------------------------------------------------------------------+
