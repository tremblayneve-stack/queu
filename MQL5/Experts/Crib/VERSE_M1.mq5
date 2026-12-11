//+------------------------------------------------------------------+
//| VERSE_M1 : deverse les bougies M1 dans un CSV, et rien d autre.   |
//|                                                                  |
//| Le proprietaire demande si une violence du prix annonce un        |
//| coupe-circuit de panier -- par exemple cinq bougies M1 d affilee  |
//| plus fortes que la moyenne des cinquante precedentes.             |
//|                                                                  |
//| Cette question se mesure SANS backtest : c est une propriete du   |
//| prix, pas un reglage a optimiser. Donc aucun profit n intervient, |
//| donc rien a surajuster. Il suffit du prix, et les statistiques se |
//| font ensuite en Python, ou un test de permutation est faisable.   |
//|                                                                  |
//| Cet EA ne trade pas, ne calcule rien, ne decide rien. Il verse.   |
//+------------------------------------------------------------------+
#property copyright "queu"
#property version   "1.00"
#property strict

input string InpFichier = "verse_m1.csv";   // dans le dossier Files COMMUN
input int    InpMax     = 2000000;          // bougies au plus

bool g_fait = false;

void Verse()
  {
   MqlRates r[];
   int got = CopyRates(_Symbol, PERIOD_M1, 0, InpMax, r);
   if(got <= 0) { PrintFormat("VERSE : CopyRates a echoue (%d)", GetLastError()); return; }
   int h = FileOpen(InpFichier, FILE_WRITE | FILE_CSV | FILE_ANSI | FILE_COMMON, ';');
   if(h == INVALID_HANDLE)
     { PrintFormat("VERSE : FileOpen a echoue (%d)", GetLastError()); return; }
   FileWrite(h, "temps", "ouv", "haut", "bas", "clo", "vol");
   for(int i = 0; i < got; i++)
      FileWrite(h, (long)r[i].time,
                DoubleToString(r[i].open, _Digits), DoubleToString(r[i].high, _Digits),
                DoubleToString(r[i].low, _Digits),  DoubleToString(r[i].close, _Digits),
                (long)r[i].tick_volume);
   FileClose(h);
   PrintFormat("VERSE : %d bougies M1 versees dans %s (dossier COMMUN)", got, InpFichier);
   PrintFormat("VERSE : de %s a %s",
               TimeToString(r[0].time, TIME_DATE | TIME_MINUTES),
               TimeToString(r[got - 1].time, TIME_DATE | TIME_MINUTES));
  }

int OnInit() { return(INIT_SUCCEEDED); }

void OnTick()
  {
   if(g_fait) return;
   if(Bars(_Symbol, PERIOD_M1) < 1000) return;
   g_fait = true;
   Verse();
  }

void OnDeinit(const int reason) { if(!g_fait) { g_fait = true; Verse(); } }
