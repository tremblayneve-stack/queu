#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE TEMOIN DE ConfluenceEA_NAS100 : entrees au hasard, tout le reste identique.

Ce que ce temoin repond. `ConfluenceEA_NAS100` corrige rend +1 845 $ sur
23 mois en ticks reels, avec 83,7 % de trades gagnants. Mais son profil est
+15,39 $ de gain moyen contre -64,86 $ de perte moyenne, soit **1 contre 4,2**.
Un tel profil -- objectif serre, stop large -- produit mecaniquement un taux de
reussite eleve, et peut rendre positif sur un marche qui tend **sans contenir
la moindre information**. La seule facon de le savoir est de remplacer la
decision d entree par un tirage au sort et de ne toucher a rien d autre.

Ce qui est remplace (et c est tout) :
  - `bias`, la direction, devient un tirage a pile ou face ;
  - la porte « confluence suffisante » et le declencheur pullback/breakout
    deviennent un unique tirage de probabilite `InpProbaTemoin`, calibree pour
    que le nombre de trades soit comparable a celui de l EA reel.

Ce qui reste strictement identique : les filtres durs (spread, session,
risk-off, coupe-circuits), la limite de positions, l interdiction d empiler,
le dimensionnement au risque (0,75 % du capital, reduit apres une serie de
pertes), et **toutes les sorties et la gestion de position**. La comparaison
porte donc sur la seule chose en litige : le signal d entree.

Le tirage est un hachage deterministe de (heure de la barre, graine), donc
reproductible et independant de l etat interne de MathRand. Une graine par
passe : on obtient une DISTRIBUTION, pas un tirage unique -- un seul temoin ne
dit rien, c est l erreur que ce depot a deja payee.
"""
import io
import os
import shutil
import sys
import time

SRC = r'C:\MT5_Demo3\MQL5\Experts\Crib'
BASE = 'ConfluenceEA_NAS100'
CIBLE = 'TEMOIN_ConfluenceEA_NAS100'

PRELUDE = u'''
//=== TEMOIN : entrees au hasard. Tout le reste est le code d origine. =======
input int    InpGraineTemoin  = 1;      // graine du tirage
input double InpProbaTemoin   = 1.0;    // probabilite d entrer sur une barre eligible
input double InpPartLongs     = 0.5;    // part d achats (0,5 = pile ou face ; 0,66 = apparie a l EA reel)

// Hachage deterministe : meme barre + meme graine => meme tirage, quelle que
// soit l histoire de la passe. Independant de MathRand.
uint TemoinHash(const datetime t, const int sel)
  {
   uint x = (uint)((long)t) ^ (uint)(InpGraineTemoin * 2654435761u) ^ (uint)(sel * 40503u);
   x ^= x >> 16; x *= 2246822519u;
   x ^= x >> 13; x *= 3266489917u;
   x ^= x >> 16;
   return x;
  }
double TemoinUnif(const datetime t, const int sel)
  { return (double)(TemoinHash(t, sel) & 0xFFFFFF) / 16777216.0; }
int TemoinSens(const datetime t)
  {
   // Part d achats reglable : a 0,5 c est pile ou face ; reglee sur la part
   // reelle de l EA (66 %), elle retire le biais directionnel de la
   // comparaison -- sur un indice qui monte, etre plus souvent acheteur est
   // un avantage qui ne doit rien au signal.
   return (TemoinUnif(t, 11) < InpPartLongs) ? 1 : -1;
  }
//===========================================================================
'''


def main():
    src = os.path.join(SRC, BASE + '.mq5')
    s = io.open(src, encoding='utf-8', errors='replace').read()
    fautes = []

    # 1. Le prelude, juste avant OnInit.
    anc = 'int OnInit()'
    if s.count(anc) != 1:
        fautes.append('ancre OnInit trouvee %d fois' % s.count(anc))
    else:
        s = s.replace(anc, PRELUDE + anc)

    # 2. La direction devient un tirage.
    a = ('   int bias = ComputeBias();   // +1 haussier, -1 baissier, 0 neutre\n'
         '   if (bias == 0)\n')
    a = a.replace('if (bias', 'if(bias')
    if s.count(a) != 1:
        fautes.append('ancre ComputeBias trouvee %d fois' % s.count(a))
    else:
        s = s.replace(a,
                      '   // TEMOIN : la direction est tiree au sort, pas calculee.\n'
                      '   int bias = TemoinSens(t);\n'
                      '   if(bias == 0)\n')

    # 3. La confluence et le declencheur deviennent un seul tirage.
    b = ('   string reasons = "";\n'
         '   int score = ScoreConfluence(bias, reasons);\n')
    if s.count(b) != 1:
        fautes.append('ancre ScoreConfluence trouvee %d fois' % s.count(b))
    else:
        s = s.replace(b,
                      '   // TEMOIN : la confluence n est plus consultee.\n'
                      '   string reasons = "TEMOIN";\n'
                      '   int score = 99;\n')

    c = ('   int entryType = DetectEntryTrigger(bias);   // 1=pullback, 2=breakout, 0=aucun\n')
    if s.count(c) != 1:
        fautes.append('ancre DetectEntryTrigger trouvee %d fois' % s.count(c))
    else:
        s = s.replace(c,
                      '   // TEMOIN : un seul tirage remplace pullback ET breakout.\n'
                      '   int entryType = (TemoinUnif(t, 3) < InpProbaTemoin) ? 1 : 0;\n')

    if fautes:
        print('REFUSE : le source ne correspond pas aux motifs attendus.')
        for f in fautes:
            print('  ' + f)
        print('Rien n a ete ecrit.')
        return 1

    cible = os.path.join(SRC, CIBLE + '.mq5')
    if os.path.exists(cible):
        shutil.copy2(cible, os.path.join(
            SRC, 'SAUVE_%s_avant_%s.mq5' % (CIBLE, time.strftime('%Y%m%d_%H%M%S'))))
    io.open(cible, 'w', encoding='utf-8', newline='\r\n').write(s)
    print('ecrit %s' % cible)
    print('  remplace : direction, confluence, declencheur.')
    print('  intact   : filtres durs, limite de positions, dimensionnement,')
    print('             et TOUTES les sorties et la gestion de position.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
