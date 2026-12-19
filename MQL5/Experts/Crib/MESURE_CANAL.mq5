//+------------------------------------------------------------------+
//| MESURE_CANAL : quel TF x periode colle le mieux au BTC ?         |
//|                                                                  |
//| Le proprietaire a pose la bonne question le 11 decembre : il ne   |
//| demande pas quel reglage GAGNE le plus, il demande lequel         |
//| RESPECTE le mieux les deplacements du prix. Ce n est pas la meme  |
//| chose, et c est une chance : la geometrie d un canal se mesure    |
//| sur le prix seul, sans trader, donc sans rien a surajuster.       |
//|                                                                  |
//| Les sections 36 et 39 du registre avaient balaye ces deux axes    |
//| en PROFIT. Resultat : InpCanalTF s inverse d une fenetre a        |
//| l autre, InpCanalPeriode s inverse plus violemment encore, et la  |
//| part de cellules positives tombe de 100 % a 0 % entre la fenetre  |
//| de choix et la fenetre neuve. Mesurer le profit sur cette surface |
//| ne mene nulle part. Mesurer la geometrie, si.                     |
//|                                                                  |
//| Le canal est recopie a l identique de CANAL_SCALP_GRID_V2 :       |
//| regression lineaire sur les N dernieres cloture, med = valeur de  |
//| la droite a la derniere bougie, bords a +/- dev x ecart-type des  |
//| residus (population). Toute difference ici invaliderait tout.     |
//|                                                                  |
//| Ce qui est mesure, FIGE avant d avoir vu un resultat :            |
//|   1. dedans    : % de cloture a l interieur du canal              |
//|   2. touches   : % de bougies qui touchent un bord                |
//|   3. retour5   : retour median vers la mediane 5 bougies apres    |
//|                  une touche, en ecarts-type (positif = revient)   |
//|   4. retour20  : le meme a 20 bougies                             |
//|   5. largeur   : largeur mediane du canal, en dollars             |
//|   6. larg/spr  : la meme, en multiples du spread courant          |
//|                                                                  |
//| Le 3 est le coeur : la grille PARIE sur le retour a la moyenne    |
//| apres une touche de bord. Un canal "qui respecte le prix" mais    |
//| d ou le prix ne revient pas ne sert a rien pour ce robot.         |
//| Et le 6 decide si ce retour paie : le registre a deja montre      |
//| qu un avantage brut de retour a la moyenne sur BTC M5 etait       |
//| entierement mange par le spread.                                 |
//+------------------------------------------------------------------+
#property copyright "queu"
#property version   "1.00"
#property strict

input string InpTFs      = "1,2,3,5,10,15";      // unites de temps a balayer, en minutes
input string InpPeriodes = "50,80,100,150,200";  // periodes a balayer
input double InpDev      = 2.0;                  // ecarts-type des bords (comme InpCanalDev)
input int    InpEval     = 500;                  // bougies d evaluation par combinaison

bool g_fait = false;

ENUM_TIMEFRAMES Tf(int m)
  {
   switch(m)
     {
      case 1:  return(PERIOD_M1);
      case 2:  return(PERIOD_M2);
      case 3:  return(PERIOD_M3);
      case 4:  return(PERIOD_M4);
      case 5:  return(PERIOD_M5);
      case 6:  return(PERIOD_M6);
      case 10: return(PERIOD_M10);
      case 12: return(PERIOD_M12);
      case 15: return(PERIOD_M15);
      case 20: return(PERIOD_M20);
      case 30: return(PERIOD_M30);
      case 60: return(PERIOD_H1);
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
      StringTrimLeft(p[i]);
      StringTrimRight(p[i]);
      int v = (int)StringToInteger(p[i]);
      if(v > 0) { int z = ArraySize(out); ArrayResize(out, z + 1); out[z] = v; }
     }
   return(ArraySize(out));
  }

double Mediane(double &v[], int n)
  {
   if(n <= 0) return(0.0);
   double t[];
   ArrayResize(t, n);
   ArrayCopy(t, v, 0, 0, n);
   ArraySort(t);
   return(((n % 2) != 0) ? t[n / 2] : 0.5 * (t[n / 2 - 1] + t[n / 2]));
  }

//--- le canal de CANAL_SCALP_GRID_V2, recopie a l identique
bool Canal(const double &c[], int fin, int per, double &med, double &haut, double &bas, double &sd)
  {
   int deb = fin - per + 1;
   if(deb < 0) return(false);
   double sx = 0, sy = 0, sxx = 0, sxy = 0;
   for(int i = 0; i < per; i++)
     {
      double y = c[deb + i];
      sx += i; sy += y; sxx += (double)i * i; sxy += (double)i * y;
     }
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

void Mesure()
  {
   int tfs[], pers[];
   int nt = Entiers(InpTFs, tfs);
   int np = Entiers(InpPeriodes, pers);
   double spr = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) * _Point;
   PrintFormat("MESURE_CANAL : %s | dev %.1f | %d bougies evaluees | spread courant %.2f $",
               _Symbol, InpDev, InpEval, spr);
   Print("MESURE_CANAL : TF per  dedans touches retour5 retour20  largeur larg/spr  n");
   for(int a = 0; a < nt; a++)
     {
      ENUM_TIMEFRAMES tf = Tf(tfs[a]);
      if(tf == PERIOD_CURRENT) { PrintFormat("MESURE_CANAL : M%d non supporte", tfs[a]); continue; }
      for(int b = 0; b < np; b++)
        {
         int per = pers[b];
         int besoin = per + InpEval + 25;
         double c[];
         int got = CopyClose(_Symbol, tf, 0, besoin, c);
         if(got < per + 60)
           {
            PrintFormat("MESURE_CANAL : M%-3d %-4d PAS ASSEZ D HISTORIQUE (%d bougies sur %d)",
                        tfs[a], per, got, besoin);
            continue;
           }
         int dedans = 0, touches = 0, n = 0;
         double r5[], r20[], larg[];
         ArrayResize(r5, 0); ArrayResize(r20, 0); ArrayResize(larg, 0);
         bool dedansAvant = true;
         for(int k = per - 1; k < got - 21; k++)
           {
            double med, haut, bas, sd;
            if(!Canal(c, k, per, med, haut, bas, sd)) continue;
            double px = c[k];
            n++;
            int z = ArraySize(larg); ArrayResize(larg, z + 1); larg[z] = haut - bas;
            bool dd = (px <= haut && px >= bas);
            if(dd) dedans++;
            //--- une touche : on etait dedans, on n y est plus
            if(!dd && dedansAvant)
              {
               touches++;
               double sens = (px > haut ? -1.0 : 1.0);   // vers la mediane
               z = ArraySize(r5);  ArrayResize(r5,  z + 1); r5[z]  = sens * (c[k + 5]  - px) / sd;
               z = ArraySize(r20); ArrayResize(r20, z + 1); r20[z] = sens * (c[k + 20] - px) / sd;
              }
            dedansAvant = dd;
           }
         if(n <= 0) continue;
         double lm = Mediane(larg, ArraySize(larg));
         PrintFormat("MESURE_CANAL : M%-3d %-4d %6.1f%% %6.1f%% %+8.3f %+8.3f %8.1f %8.1f %6d",
                     tfs[a], per, 100.0 * dedans / n, 100.0 * touches / n,
                     Mediane(r5, ArraySize(r5)), Mediane(r20, ArraySize(r20)),
                     lm, (spr > 0 ? lm / spr : 0.0), n);
        }
     }
   Print("MESURE_CANAL : FIN");
  }

int OnInit() { return(INIT_SUCCEEDED); }

void OnTick()
  {
   if(g_fait) return;
   //--- on attend d avoir de quoi evaluer la plus grosse combinaison
   if(Bars(_Symbol, PERIOD_M15) < 200 + InpEval + 25) return;
   g_fait = true;
   Mesure();
  }

void OnDeinit(const int reason)
  {
   if(!g_fait) { g_fait = true; Mesure(); }
  }
