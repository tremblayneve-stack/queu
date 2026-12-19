#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CORRIGER LES TROIS BUGS DE LA SECTION 17.3, ET RIEN D AUTRE.

Chaque correctif est le plus petit possible, et chaque remplacement est verifie
unique : si un seul motif ne se retrouve pas exactement le nombre de fois
attendu, le fichier n est pas ecrit. On ne touche a aucun parametre, a aucun
seuil, a aucune logique de signal -- uniquement aux trois defauts prouves.

1. `APEX_Donchian_v1` -- le canal de Donchian inclut la barre qu il doit juger.
   `CopyHigh(sym, TF, 1, 40, h)` lit les barres 1 a 40, barre 1 incluse, donc
   `up >= high[1] >= close1` et la cassure `close1 > up + marge` est
   impossible. Correctif : lire a partir de la barre **2**.

2. `ConfluenceEA_BTC` -- le volume de la barre en formation. `LiquidityRatio()`
   et `RelativeVolumeOk()` divisent `vol[0]` par la moyenne de `vol[1..20]`.
   L EA n agit qu a l ouverture d une nouvelle barre : `vol[0]` vient de naitre
   et vaut zero. Correctif : numerateur `vol[1]`, moyenne sur `vol[2..21]`,
   donc comparer une barre CLOSE a des barres closes.

3. `ConfluenceEA_NAS100` -- un handle d indicateur partage, puis libere.
   `IsSqueeze()` cree `iMA(TF_Entry, Keltner=20, EMA, CLOSE)`, mot pour mot la
   meme demande que le `hEmaMid_E` permanent (`EmaMid = 20`). MQL5 rend LE MEME
   handle, puis `IndicatorRelease` le detruit. Correctif : creer ce handle une
   seule fois dans `OnInit` et ne jamais le liberer ailleurs qu au `OnDeinit`.

Les originaux sont sauvegardes a cote, horodates, avant toute ecriture.
"""
import io
import os
import shutil
import sys
import time

SRC = r'C:\MT5_Demo3\MQL5\Experts\Crib'


def applique(nom, remplacements):
    """remplacements : liste de (vieux, neuf, combien_de_fois_attendu)."""
    chemin = os.path.join(SRC, nom + '.mq5')
    s = io.open(chemin, encoding='utf-8', errors='replace').read()
    fautes = []
    for vieux, neuf, n in remplacements:
        c = s.count(vieux)
        if c != n:
            fautes.append('motif trouve %d fois (%d attendues) : %r' % (c, n, vieux[:66]))
            continue
        s = s.replace(vieux, neuf)
    if fautes:
        print('  REFUSE %s :' % nom)
        for f in fautes:
            print('    ' + f)
        return False
    sauve = os.path.join(SRC, 'SAUVE_%s_avant_%s.mq5'
                         % (nom, time.strftime('%Y%m%d_%H%M%S')))
    shutil.copy2(chemin, sauve)
    io.open(chemin, 'w', encoding='utf-8', newline='\r\n').write(s)
    print('  corrige %-22s (%d remplacements, sauvegarde %s)'
          % (nom, sum(n for _, _, n in remplacements), os.path.basename(sauve)))
    return True


def apex():
    return applique('APEX_Donchian_v1', [
        # Le canal doit etre lu SANS la barre dont on juge la cloture.
        ('   if(CopyHigh(_Symbol, PERIOD_CURRENT, 1, n, h) != n) return(false);\n'
         '   if(CopyLow (_Symbol, PERIOD_CURRENT, 1, n, l) != n) return(false);\n',
         '   // CORRECTIF : on lit le canal a partir de la barre 2. Lu depuis la\n'
         '   // barre 1, le canal CONTENAIT la barre jugee, donc up >= high[1] >=\n'
         '   // close1 et la cassure close1 > up + marge etait impossible.\n'
         '   if(CopyHigh(_Symbol, PERIOD_CURRENT, 2, n, h) != n) return(false);\n'
         '   if(CopyLow (_Symbol, PERIOD_CURRENT, 2, n, l) != n) return(false);\n', 1),
    ])


def conf_btc():
    return applique('ConfluenceEA_BTC', [
        # LiquidityRatio : barre close au numerateur, barres closes au denominateur.
        ('   if(CopyTickVolume(_Symbol,InpTF_Entry,0,n,vol)<n) return 1.0;\n'
         '   double sum=0; for(int i=1;i<=InpRelVolPeriod;i++) sum+=(double)vol[i];\n'
         '   double avg=sum/InpRelVolPeriod; if(avg<=0) return 1.0;\n'
         '   return (double)vol[0]/avg;\n',
         '   if(CopyTickVolume(_Symbol,InpTF_Entry,0,n,vol)<n) return 1.0;\n'
         '   // CORRECTIF : vol[0] est la barre EN FORMATION, de volume nul a\n'
         '   // l ouverture, donc le ratio valait toujours 0,00. On compare la\n'
         '   // derniere barre CLOSE a la moyenne des barres closes precedentes.\n'
         '   double sum=0; for(int i=2;i<=InpRelVolPeriod+1;i++) sum+=(double)vol[i];\n'
         '   double avg=sum/InpRelVolPeriod; if(avg<=0) return 1.0;\n'
         '   return (double)vol[1]/avg;\n', 1),
        # RelativeVolumeOk : le meme defaut, le meme correctif.
        ('   if(CopyTickVolume(_Symbol,InpTF_Entry,0,n,vol)<n) return false;\n'
         '   double sum=0; for(int i=1;i<=InpRelVolPeriod;i++) sum+=(double)vol[i];\n'
         '   double avg=sum/InpRelVolPeriod; if(avg<=0) return false;\n'
         '   return ((double)vol[0]/avg >= InpRelVolThreshold);\n',
         '   if(CopyTickVolume(_Symbol,InpTF_Entry,0,n,vol)<n) return false;\n'
         '   // CORRECTIF : meme defaut que LiquidityRatio -- barre close.\n'
         '   double sum=0; for(int i=2;i<=InpRelVolPeriod+1;i++) sum+=(double)vol[i];\n'
         '   double avg=sum/InpRelVolPeriod; if(avg<=0) return false;\n'
         '   return ((double)vol[1]/avg >= InpRelVolThreshold);\n', 1),
        # Les deux fonctions lisent n = periode + 2 ; il faut l index periode+1.
        ('   int n=InpRelVolPeriod+2;\n', '   int n=InpRelVolPeriod+3;\n', 2),
    ])


def conf_nas():
    return applique('ConfluenceEA_NAS100', [
        # Un handle permanent pour le Keltner, cree une seule fois.
        ('int hRsi_E;                                            // RSI entree\n',
         'int hRsi_E;                                            // RSI entree\n'
         'int hEmaKelt = INVALID_HANDLE;   // CORRECTIF : base Keltner, handle\n'
         '                                 // PERMANENT. Cree localement puis\n'
         '                                 // libere, il partageait le handle de\n'
         '                                 // hEmaMid_E (memes parametres) et le\n'
         '                                 // detruisait : l EA mourait apres\n'
         '                                 // 141 barres.\n', 1),
        ('   hRsi_E      = iRSI(_Symbol, InpTF_Entry, InpRsiPeriod, PRICE_CLOSE);\n',
         '   hRsi_E      = iRSI(_Symbol, InpTF_Entry, InpRsiPeriod, PRICE_CLOSE);\n'
         '   hEmaKelt    = iMA(_Symbol, InpTF_Entry, InpKeltnerPeriod, 0, MODE_EMA, PRICE_CLOSE);\n', 1),
        # IsSqueeze : plus de creation ni de liberation locale.
        ('   int hEmaK = iMA(_Symbol,InpTF_Entry,InpKeltnerPeriod,0,MODE_EMA,PRICE_CLOSE);\n'
         '   if(hEmaK==INVALID_HANDLE) return false;\n'
         '   double emaK[]; ArraySetAsSeries(emaK,true);\n'
         '   if(CopyBuffer(hEmaK,0,0,3,emaK)<3){ IndicatorRelease(hEmaK); return false; }\n',
         '   if(hEmaKelt==INVALID_HANDLE) return false;\n'
         '   double emaK[]; ArraySetAsSeries(emaK,true);\n'
         '   if(CopyBuffer(hEmaKelt,0,0,3,emaK)<3) return false;\n', 1),
        ('   IndicatorRelease(hEmaK);\n   return (bbUp[0]<kUp && bbLo[0]>kLo);\n',
         '   return (bbUp[0]<kUp && bbLo[0]>kLo);\n', 1),
        # Liberation propre, une seule fois, au OnDeinit.
        ('   IndicatorRelease(hAtr_E);     IndicatorRelease(hAtr_C);\n',
         '   IndicatorRelease(hAtr_E);     IndicatorRelease(hAtr_C);\n'
         '   IndicatorRelease(hEmaKelt);\n', 1),
    ])


def main():
    print('CORRECTIF DES TROIS BUGS PROUVES (section 17.3)')
    print('=' * 92)
    ok = True
    for f in (apex, conf_btc, conf_nas):
        ok = f() and ok
    if not ok:
        print()
        print('Au moins un EA refuse : son source ne correspond pas aux motifs')
        print('attendus. Rien n a ete ecrit pour celui-la.')
        return 1
    print()
    print('  Aucun parametre, aucun seuil, aucune logique de signal n a ete touche.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
