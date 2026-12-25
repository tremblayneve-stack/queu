#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Quatre passes, chacune UN seul changement annonce d'avance.

    python tools/sets_lot2.py

1 et 2 -- LA CONTINUATION, CETTE FOIS REELLEMENT TESTEE

La premiere tentative a produit 23 armements en 23 mois et ZERO entree. Cause
trouvee dans les journaux : `InpRegFilterOn=true`. Ce filtre est une addition
de la v2.3, pensee pour le retour au canal -- il exige qu'au moins 50 % du FVG
soit HORS du canal de regression. En mode continuation il reste actif et
etrangle tout. Mon "changement d'un seul reglage" n'en etait pas un : je
flippais InpMode en laissant en place un filtre concu pour l'autre strategie.

La specification v2.2 d'origine, telle que l'en-tete de l'EA la decrit, n'a pas
ce filtre. On le coupe donc : InpRegFilterOn=false. C'est la configuration
documentee de la continuation, pas un reglage choisi pour ses resultats.

3 et 4 -- LES BORNES DU STOP, A LA VOLATILITE DU MOMENT

tools/bornes_sl.py les deduit du marche sans regarder une seule performance :
la structure reclame 1,65 x ATR M5 de stop, de facon stable d'une annee a
l'autre ; les bornes 20-42 valaient 1,28-2,68 x ATR en 2025 et ne valent plus
que 0,81-1,70 en 2026. Memes multiples, volatilite de 2026 -> 32 et 66 points.

Ces deux passes portent sur 2026 SEULEMENT. L'ATR du NAS100 passe de 15,7 a
24,8 entre les deux annees : aucun couple de bornes FIXES ne peut servir les
deux, et melanger les deux annees rendrait la comparaison illisible. La passe
de reference est donc refaite sur 2026 seul plutot que decoupee dans la passe
de 23 mois, pour que les compteurs de risque et l'etat de position partent du
meme point des deux cotes.
"""
import io
import os
import sys

DEPOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIBLE = r'C:\MT5_Demo3\MQL5\Profiles\Tester'

COMMUN = {
    'InpTradeEnabled': 'true',
    'InpNewsFilter': 'false',
    'InpShowDashboard': 'false',
    'InpVerbose': 'false',
    'InpTestPrefix': 'BT_',
}

PASSES = [
    ('NAS_CONT2.set', 'VModel22_NAS100_M5.set', 'VM22CT2',
     {'InpMode': '1', 'InpRegFilterOn': 'false'}),
    # Mode ET filtre du canal sont des constantes dans VModelBTC : les deux
    # bascules sont dans VModelBTC_Cont.mq5, le preset reste inchange.
    ('BTC_CONT2.set', 'VModelBTC_M5.set', 'VMBTCCT2', {}),
    ('NAS_SL_REF.set', 'VModel22_NAS100_M5.set', 'VM22SL0',
     {}),                                                   # bornes d origine 20-42
    ('NAS_SL_NEUF.set', 'VModel22_NAS100_M5.set', 'VM22SL1',
     {'InpSLMin': '32.0', 'InpSLMaxAbs': '66.0'}),
]

# Ces reglages ne doivent JAMAIS etre touches (consigne de la mission).
# Reglages qui sont des CONSTANTES du code dans ces EA : la bascule passe par
# une variante du fichier source, jamais par un .set.
CONST_ASSUMEES = {'VModelBTC_M5.set': ('InpMode', 'InpRegFilterOn')}

RISQUE = ('InpRiskPct', 'InpMaxTradesDay', 'InpMaxConsecLoss', 'InpDailyLossPct')


def fabrique(nom, preset, prefixe, propres):
    chemin = os.path.join(DEPOT, 'MQL5', 'Presets', preset)
    origine = {}
    with io.open(chemin, encoding='latin-1') as f:
        brut = [ln.rstrip('\r\n') for ln in f]
    for ln in brut:
        if '=' in ln and not ln.startswith(';'):
            k, v = ln.split('=', 1)
            origine[k] = v

    surch = dict(COMMUN)
    surch.update(propres)
    for k in RISQUE:
        assert k not in surch, 'regle de risque touchee : ' + k

    lignes = []
    for ln in brut:
        if not ln.strip() or ln.startswith(';'):
            continue
        cle = ln.split('=', 1)[0]
        if cle == 'InpFilePrefix':
            lignes.append('InpFilePrefix=' + prefixe)
        elif cle in surch:
            lignes.append(cle + '=' + surch[cle])
        else:
            lignes.append(ln)

    # PIEGE : un reglage absent du preset est une CONSTANTE du code, et MT5
    # ignore silencieusement la ligne correspondante dans un .set. L'ecrire
    # donnerait une passe qui tourne avec l'ancienne valeur alors que le
    # fichier affiche la nouvelle. On refuse donc, et on dit quoi faire.
    absents = [k for k in surch if k not in origine]
    for k in absents:
        if k in CONST_ASSUMEES.get(preset, ()):
            print('    %s absent du preset %s : constante du code, bascule faite dans la variante' % (k, preset))
            continue
        raise SystemExit('ABANDON : %s est absent de %s. MT5 ignorerait la ligne. '
                         'Il faut une variante du code, pas un reglage.' % (k, preset))

    for ln in lignes:
        assert ';' not in ln and '\r' not in ln and '\n' not in ln, ln
    octets = ('\r\n'.join(lignes) + '\r\n').encode('latin-1')
    with open(os.path.join(CIBLE, nom), 'wb') as f:
        f.write(octets)

    relu = open(os.path.join(CIBLE, nom), 'rb').read()
    nr, nn, nl = relu.count(b'\r'), relu.count(b'\n'), len(lignes)
    d = dict(l.split('=', 1) for l in lignes)

    # Ce qui a vraiment change par rapport au preset du depot, surcharges
    # communes exclues : doit etre exactement ce qui etait annonce.
    change = sorted(k for k in d
                    if k in origine and d[k] != origine[k] and k not in COMMUN and k != 'InpFilePrefix')
    attendu = sorted(k for k in propres if k in origine)
    ok = (nr == nn == nl) and change == attendu and all(d[k] == origine[k] for k in RISQUE)
    print('  %-16s %3d reglages  CR=%d LF=%d  change: %-34s %s'
          % (nom, nl, nr, nn, ','.join(change) if change else '(rien)',
             'OK' if ok else '*** ECART AVEC CE QUI EST ANNONCE ***'))
    return ok


print('LOT 2 : CONTINUATION CORRIGEE, ET BORNES DU STOP')
tout = all(fabrique(*a) for a in PASSES)
sys.exit(0 if tout else 1)
