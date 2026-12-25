#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""POURQUOI CES DEUX EA NE TRADENT PAS : compter les portes, pas les deviner.

Sept des neuf EA muets du criblage ont une cause etablie par leur propre
journal ou par arithmetique sur le spread. Deux resistent : `APEX_Donchian_v1`
et `BullScalp_BTC_v21`. Tous deux decident en **M1**, et le depot n a pas de
bougies M1 exportees : on ne peut donc pas rejouer leur condition en Python
comme on l a fait pour `BlackCrows_WhiteSoldiers_RSI`.

Plutot que de supposer, on fait compter le testeur. Ce fichier fabrique une
copie instrumentee de chaque EA -- **l original n est jamais touche** -- ou
chaque sortie prematuree incremente un compteur, et ou `OnDeinit` imprime le
tableau. La porte qui ferme est alors celle dont le compteur vaut le nombre de
barres.

Le code de decision n est pas modifie : on n ajoute que des `++` et un
`Print`. Chaque remplacement est verifie unique, et le fichier est refuse si
un seul motif ne se retrouve pas exactement une fois -- sans quoi on
instrumenterait un EA different de celui qui a ete crible.
"""
import io
import os
import sys

SRC = r'C:\MT5_Demo3\MQL5\Experts\Crib'

PRELUDE = u'''
// ------------------- INSTRUMENTATION (ajout, aucun calcul modifie) --------
long  g_diag[16];
string g_diagNom[16];
void DiagInit()
  {
   for(int i = 0; i < 16; i++) g_diag[i] = 0;
%s
  }
void DiagFin()
  {
   Print("=== DIAG PORTES : %s ===");
   for(int i = 0; i < 16; i++)
      if(g_diagNom[i] != "")
         PrintFormat("DIAG %%-38s %%10d", g_diagNom[i], (int)g_diag[i]);
  }
// -------------------------------------------------------------------------
'''


def patch(nom, noms_portes, remplacements, apres_oninit, dans_ondeinit):
    chemin = os.path.join(SRC, nom + '.mq5')
    s = io.open(chemin, encoding='utf-8', errors='replace').read()
    fautes = []
    for vieux, neuf in remplacements:
        c = s.count(vieux)
        if c != 1:
            fautes.append('motif trouve %d fois (il en faut 1) : %r' % (c, vieux[:70]))
            continue
        s = s.replace(vieux, neuf)
    for vieux, neuf in (apres_oninit, dans_ondeinit):
        c = s.count(vieux)
        if c != 1:
            fautes.append('ancre trouvee %d fois : %r' % (c, vieux[:70]))
            continue
        s = s.replace(vieux, neuf)
    if fautes:
        print('  REFUSE %s :' % nom)
        for f in fautes:
            print('    ' + f)
        return False
    decl = '\n'.join('   g_diagNom[%d] = "%s";' % (i, t) for i, t in enumerate(noms_portes))
    s = PRELUDE % (decl, nom) + s
    sortie = os.path.join(SRC, 'DIAG_' + nom + '.mq5')
    io.open(sortie, 'w', encoding='utf-8', newline='\r\n').write(s)
    print('  ecrit %s  (%d portes instrumentees)' % (sortie, len(noms_portes)))
    return True


def apex():
    portes = ['barres vues (TryEntry appele)', 'cooldown apres sortie',
              'hors session', 'volatilite hors bornes',
              'SPREAD > 0,15 x ATR', 'canal de Donchian indisponible',
              'pas de cassure (marge en ATR)', 'tendance HTF contraire',
              'vote de regime insuffisant', 'lot calcule nul',
              'coupe-circuit', 'ATR indisponible']
    r = [
        ('      if(since < InpCooldownBars) return;\n',
         '      if(since < InpCooldownBars) { g_diag[1]++; return; }\n'),
        ('   if(!SessionOK())        return;\n',
         '   if(!SessionOK())        { g_diag[2]++; return; }\n'),
        ('   if(!VolatilityOK(atr))  return;\n',
         '   if(!VolatilityOK(atr))  { g_diag[3]++; return; }\n'),
        ('   if(!SpreadOK(atr))      return;\n',
         '   if(!SpreadOK(atr))      { g_diag[4]++; return; }\n'),
        ('   if(!Donchian(InpDonchianPeriod, up, dn)) return;\n',
         '   if(!Donchian(InpDonchianPeriod, up, dn)) { g_diag[5]++; return; }\n'),
        ('   if(dir == 0) return;\n',
         '   if(dir == 0) { g_diag[6]++; return; }\n'),
        ('   if(!HTFTrendOK(dir)) return;\n',
         '   if(!HTFTrendOK(dir)) { g_diag[7]++; return; }\n'),
        ('      Log("signal rejete par le vote de regime");\n',
         '      g_diag[8]++; Log("signal rejete par le vote de regime");\n'),
        ('      Log("lot calcule nul : risque trop faible ou stop trop large");\n',
         '      g_diag[9]++; Log("lot calcule nul : risque trop faible ou stop trop large");\n'),
        ('   if(CircuitBreakerTripped()) return;\n',
         '   if(CircuitBreakerTripped()) { g_diag[10]++; return; }\n'),
        ('   double atr = atrBuf[0];\n   if(atr <= 0.0) return;\n',
         '   double atr = atrBuf[0];\n   if(atr <= 0.0) { g_diag[11]++; return; }\n'),
        ('void TryEntry(const double atr)\n  {\n',
         'void TryEntry(const double atr)\n  {\n   g_diag[0]++;\n'),
    ]
    return patch('APEX_Donchian_v1', portes, r,
                 ('   hATR    = iATR(_Symbol, PERIOD_CURRENT, InpATRPeriod);',
                  '   DiagInit();\n   hATR    = iATR(_Symbol, PERIOD_CURRENT, InpATRPeriod);'),
                 ('void OnDeinit(const int reason)\n  {\n',
                  'void OnDeinit(const int reason)\n  {\n   DiagFin();\n'))


def bull():
    portes = ['barres vues (nouvelle barre M1)', 'SPREAD > 3000 pts',
              'coupe-circuit journalier / trades max', 'position deja ouverte',
              'marche pas bull (H1)', 'pas de structure bull (M1)',
              'pas de pullback EMA21', 'pas de barre de reprise',
              'RSI faible', 'MACD mou', 'volume insuffisant',
              'ATR nul', 'lot nul', 'SIGNAL COMPLET -> ordre envoye']
    r = [
        ('   if(!IsNewBar()) return;\n   if(!SpreadOK() || !GuardsOK()) return;\n',
         '   if(!IsNewBar()) return;\n   g_diag[0]++;\n'
         '   if(!SpreadOK()) { g_diag[1]++; return; }\n'
         '   if(!GuardsOK()) { g_diag[2]++; return; }\n'),
        ('   if(CountPositions() >= InpMaxPositions) return;\n',
         '   if(CountPositions() >= InpMaxPositions) { g_diag[3]++; return; }\n'),
        ('   if(!bullMarket) { lastSkipReason = "marche pas bull (HTF)"; return; }\n',
         '   if(!bullMarket) { g_diag[4]++; lastSkipReason = "marche pas bull (HTF)"; return; }\n'),
        ('   if(!trendUp) { lastSkipReason = "pas de structure bull"; return false; }\n',
         '   if(!trendUp) { g_diag[5]++; lastSkipReason = "pas de structure bull"; return false; }\n'),
        ('   if(!pullbackTouched) { lastSkipReason = "pas de pullback EMA21"; return false; }\n',
         '   if(!pullbackTouched) { g_diag[6]++; lastSkipReason = "pas de pullback EMA21"; return false; }\n'),
        ('   if(!resumption) { lastSkipReason = "pas de barre de reprise"; return false; }\n',
         '   if(!resumption) { g_diag[7]++; lastSkipReason = "pas de barre de reprise"; return false; }\n'),
        ('   if(!rsiGood) { lastSkipReason = "RSI faible"; return false; }\n',
         '   if(!rsiGood) { g_diag[8]++; lastSkipReason = "RSI faible"; return false; }\n'),
        ('   if(!macdBull) { lastSkipReason = "MACD mou"; return false; }\n',
         '   if(!macdBull) { g_diag[9]++; lastSkipReason = "MACD mou"; return false; }\n'),
        ('         lastSkipReason = "volume insuffisant";\n',
         '         g_diag[10]++; lastSkipReason = "volume insuffisant";\n'),
        ('   double atr = GetBuf(hATR, 0, 1);\n   if(atr <= 0.0) return;\n\n'
         '   double slDist = atr * InpSLMult;\n',
         '   double atr = GetBuf(hATR, 0, 1);\n   if(atr <= 0.0) { g_diag[11]++; return; }\n\n'
         '   double slDist = atr * InpSLMult;\n'),
        ('   double lot = CalcLot(slDist);\n   if(lot <= 0.0) return;\n',
         '   double lot = CalcLot(slDist);\n   if(lot <= 0.0) { g_diag[12]++; return; }\n'),
        ('   if(trade.Buy(lot, _Symbol, 0.0, sl, tp, "BullScalp v2"))\n',
         '   g_diag[13]++;\n   if(trade.Buy(lot, _Symbol, 0.0, sl, tp, "BullScalp v2"))\n'),
    ]
    return patch('BullScalp_BTC_v21', portes, r,
                 ('   hADXHigher    = iADX(_Symbol, InpHigherTF, InpADXLen);',
                  '   DiagInit();\n   hADXHigher    = iADX(_Symbol, InpHigherTF, InpADXLen);'),
                 ('void OnDeinit(const int reason)\n{\n',
                  'void OnDeinit(const int reason)\n{\n   DiagFin();\n'))


def main():
    print('Copies instrumentees (les originaux ne sont pas modifies) :')
    ok = apex() and bull()
    if not ok:
        print('\nAu moins un EA a ete refuse : son source ne correspond pas aux motifs')
        print('attendus. On ne compile RIEN plutot que d instrumenter a cote.')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
