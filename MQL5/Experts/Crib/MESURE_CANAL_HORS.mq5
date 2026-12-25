//+------------------------------------------------------------------+
//| MESURE_CANAL_HORS : le canal predit-il quelque chose ?            |
//|                                                                  |
//| MESURE_CANAL mesurait "le prix est-il dans le canal" en testant   |
//| une bougie QUI AVAIT SERVI A CONSTRUIRE LE CANAL. En echantillon, |
//| donc. Et le resultat etait arithmetiquement garanti : une bande a |
//| +/- 2 ecarts-type des residus d un ajustement contient ~95 % des  |
//| points ajustes sous une loi normale, moins si les queues sont     |
//| epaisses. Les 84 a 91 % mesuraient l epaisseur des queues du BTC, |
//| pas une information sur la minute suivante. C etait mon erreur.   |
//|                                                                  |
//| Ici le canal est GELE a la bougie k, puis on regarde ou le prix   |
//| est a k+1, k+5 et k+20. C est une vraie prevision.                |
//|                                                                  |
//| Et un chiffre hors echantillon ne suffit pas non plus, car une    |
//| marche au hasard reste elle aussi dans une bande pendant un       |
//| moment, par simple diffusion. Il faut donc un TEMOIN. On en       |
//| fabrique un par PERMUTATION : les variations d une bougie a l      |
//| autre sont melangees au hasard, ce qui detruit tout retour a la   |
//| moyenne tout en gardant exactement la meme distribution de        |
//| volatilite. Si le prix reel reste dans le canal plus souvent que  |
//| sa version melangee, alors le canal porte une information. Sinon  |
//| il n en porte aucune, quel que soit le pourcentage brut.          |
//|                                                                  |
//| L ecart reel - temoin est la seule colonne qui compte.            |
//+------------------------------------------------------------------+
#property copyright "queu"
#property version   "1.00"
#property strict

input string InpTFs      = "1,2,3,5,10,15";      // unites de temps, en minutes
input string InpPeriodes = "50,80,100,150,200";  // periodes
input double InpDev      = 2.0;                  // ecarts-type des bords
input int    InpEval     = 500;                  // bougies evaluees
input int    InpPerm     = 5;                    // melanges par combinaison

bool g_fait = false;

ENUM_TIMEFRAMES Tf(int m)
  {
   switch(m)
     {
      case 1:  return(PERIOD_M1);
      case 2:  return(PERIOD_M2);
      case 3:  return(PERIOD_M3);
      case 5:  return(PERIOD_M5);
      case 10: return(PERIOD_M10);
      case 15: return(PERIOD_M15);
      case 30: return(PERIOD_M30);
     }
   return(PERIOD_CURRENT);
  }

int Entiers(string s, int &out[])
  {
   string p[];
   int n = StringSplit(s, ',', p);
   ArrayResize(out, 0);
   for(int i = 0; i < n; i++)
     {
      StringTrimLeft(p[i]); StringTrimRight(p[i]);
      int v = (int)StringToInteger(p[i]);
      if(v > 0) { int z = ArraySize(out); ArrayResize(out, z + 1); out[z] = v; }
     }
   return(ArraySize(out));
  }

//--- le canal de CANAL_SCALP_GRID_V2, a l identique, GELE a la bougie fin
bool Canal(const double &c[], int fin, int per, double &med, double &haut, double &bas, double &sd)
  {
   int deb = fin - per + 1;
   if(deb < 0) return(false);
   double sx = 0, sy = 0, sxx = 0, sxy = 0;
   for(int i = 0; i < per; i++)
     { double y = c[deb + i]; sx += i; sy += y; sxx += (double)i * i; sxy += (double)i * y; }
   double den = per * sxx - sx * sx;
   if(MathAbs(den) < 1e-12) return(false);
   double a = (per * sxy - sx * sy) / den;
   double b = (sy - a * sx) / per;
   double s2 = 0;
   for(int i = 0; i < per; i++) { double e = c[deb + i] - (a * i + b); s2 += e * e; }
   sd = MathSqrt(s2 / per);
   if(sd <= 0.0) return(false);
   med  = a * (per - 1) + b;
   haut = med + InpDev * sd;
   bas  = med - InpDev * sd;
   return(true);
  }

//--- % de bougies encore dans le canal gele, a h bougies d avance
bool HorsEch(const double &c[], int n, int per, int h1, int h2, int h3,
             double &p1, double &p2, double &p3)
  {
   int d1 = 0, d2 = 0, d3 = 0, m = 0;
   for(int k = per - 1; k < n - h3 - 1; k++)
     {
      double med, haut, bas, sd;
      if(!Canal(c, k, per, med, haut, bas, sd)) continue;
      m++;
      if(c[k + h1] <= haut && c[k + h1] >= bas) d1++;
      if(c[k + h2] <= haut && c[k + h2] >= bas) d2++;
      if(c[k + h3] <= haut && c[k + h3] >= bas) d3++;
     }
   if(m <= 0) return(false);
   p1 = 100.0 * d1 / m; p2 = 100.0 * d2 / m; p3 = 100.0 * d3 / m;
   return(true);
  }

//--- temoin : memes variations, ordre melange. Detruit le retour a la moyenne,
//--- garde la distribution de volatilite.
void Melange(const double &src[], int n, double &dst[])
  {
   double v[];
   ArrayResize(v, n - 1);
   for(int i = 0; i < n - 1; i++) v[i] = src[i + 1] - src[i];
   for(int i = n - 2; i > 0; i--)
     {
      int j = (int)(MathRand() / 32767.0 * (i + 1));
      if(j > i) j = i;
      double t = v[i]; v[i] = v[j]; v[j] = t;
     }
   ArrayResize(dst, n);
   dst[0] = src[0];
   for(int i = 1; i < n; i++) dst[i] = dst[i - 1] + v[i - 1];
  }

void Mesure()
  {
   int tfs[], pers[];
   int nt = Entiers(InpTFs, tfs);
   int np = Entiers(InpPeriodes, pers);
   MathSrand(20261211);
   PrintFormat("HORS : %s | dev %.1f | %d bougies | %d melanges par cellule",
               _Symbol, InpDev, InpEval, InpPerm);
   Print("HORS : TF per | reel h1 h5 h20 | temoin h1 h5 h20 | ECART h1 h5 h20 | n");
   for(int a = 0; a < nt; a++)
     {
      ENUM_TIMEFRAMES tf = Tf(tfs[a]);
      if(tf == PERIOD_CURRENT) continue;
      for(int b = 0; b < np; b++)
        {
         int per = pers[b];
         int besoin = per + InpEval + 25;
         double c[];
         int got = CopyClose(_Symbol, tf, 0, besoin, c);
         if(got < per + 80)
           { PrintFormat("HORS : M%-3d %-4d PAS ASSEZ D HISTORIQUE (%d)", tfs[a], per, got); continue; }
         double r1, r5, r20;
         if(!HorsEch(c, got, per, 1, 5, 20, r1, r5, r20)) continue;
         double t1 = 0, t5 = 0, t20 = 0;
         int ok = 0;
         for(int s = 0; s < InpPerm; s++)
           {
            double m[];
            Melange(c, got, m);
            double q1, q5, q20;
            if(HorsEch(m, got, per, 1, 5, 20, q1, q5, q20))
              { t1 += q1; t5 += q5; t20 += q20; ok++; }
           }
         if(ok <= 0) continue;
         t1 /= ok; t5 /= ok; t20 /= ok;
         PrintFormat("HORS : M%-3d %-4d | %5.1f %5.1f %5.1f | %5.1f %5.1f %5.1f | %+5.1f %+5.1f %+5.1f | %d",
                     tfs[a], per, r1, r5, r20, t1, t5, t20,
                     r1 - t1, r5 - t5, r20 - t20, got);
        }
     }
   Print("HORS : FIN");
  }

int OnInit() { return(INIT_SUCCEEDED); }

void OnTick()
  {
   if(g_fait) return;
   if(Bars(_Symbol, PERIOD_M15) < 200 + InpEval + 25) return;
   g_fait = true;
   Mesure();
  }

void OnDeinit(const int reason) { if(!g_fait) { g_fait = true; Mesure(); } }
