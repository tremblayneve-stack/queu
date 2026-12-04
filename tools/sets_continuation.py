#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fabrique les reglages des deux passes de CONTINUATION.

    python tools/sets_continuation.py

POURQUOI CE TEST, ET CE QU IL N EST PAS

Sur NAS100, le retour au canal fait significativement MOINS BIEN que le hasard
(ecart -0,0637 R, IC [-0,110 ; -0,016]). Il y a donc de l'information dans ce
signal, avec le mauvais signe. Le mode CONTINUATION, deja code dans l'EA, est
le candidat naturel.

MAIS CE N EST PAS "LA LOGIQUE INVERSE", et il faut le dire avant de lire les
chiffres. Le mode continuation n'est pas le meme trade a l'envers : il entre
sur le retour dans un FVG NEUF dans le sens de la tendance multi-timeframe,
avec des objectifs a 2,2 R et 3,5 R, un filtre de scores (CheckScoreGate) et
deux confirmations M5. C'est une AUTRE strategie, deja ecrite, que le resultat
ci-dessus rend digne d'etre mesuree. Il peut tres bien perdre aussi : avec un
objectif et un stop asymetriques et un cout a payer dans les deux sens,
"A perd" n'entraine pas "non-A gagne".

CE QUI RESTE COMPARABLE, ET CE QUI NE L EST PAS

Dans chaque passe, la population HASARD du fichier des trades fictifs est la
seule reference valable. Attention : elle n'est PAS la meme d'un mode a
l'autre. En mode retour au canal l'EA construit le stop du hasard avec
RevertShadowRaw ; en mode continuation il le construit comme celui des touches
de FVG. C'est voulu -- dans chaque mode, la strategie et le hasard partagent la
meme regle -- mais cela interdit de comparer la continuation au HASARD de la
passe de retour au canal. Chaque passe porte son propre etalon.
"""
import io
import os
import sys

DEPOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIBLE = r'C:\MT5_Demo3\MQL5\Profiles\Tester'

# Surcharges communes aux deux passes. Aucune regle de risque n'est touchee.
COMMUN = {
    'InpTradeEnabled': 'true',
    'InpNewsFilter': 'false',
    'InpShowDashboard': 'false',
    'InpVerbose': 'false',
    'InpTestPrefix': 'BT_',
}

PASSES = [
    # (fichier, preset d'origine, prefixe de journaux, surcharges propres)
    ('NAS_CONT.set', 'VModel22_NAS100_M5.set', 'VM22CONT', {'InpMode': '1'}),
    # Sur BTC, InpMode est une constante du code : la bascule passe par la
    # variante VModelBTC_Cont.mq5, pas par un reglage. Le preset est donc celui
    # du BTC, inchange a part les surcharges communes.
    ('BTC_CONT.set', 'VModelBTC_M5.set', 'VMBTCCONT', {}),
]


def fabrique(nom, preset, prefixe, propres):
    chemin_preset = os.path.join(DEPOT, 'MQL5', 'Presets', preset)
    lignes, vus = [], set()
    surcharges = dict(COMMUN)
    surcharges.update(propres)
    with io.open(chemin_preset, encoding='latin-1') as f:
        for ln in f:
            ln = ln.rstrip('\r\n')
            if not ln.strip() or ln.startswith(';'):
                continue
            cle = ln.split('=', 1)[0]
            vus.add(cle)
            if cle == 'InpFilePrefix':
                lignes.append('InpFilePrefix=' + prefixe)
            elif cle in surcharges:
                lignes.append(cle + '=' + surcharges[cle])
            else:
                lignes.append(ln)

    absents = [k for k in surcharges if k not in vus]
    if absents:
        # InpMode n'existe pas dans le preset du BTC : c'est attendu, la bascule
        # y est faite par le code. Mais on le dit, au lieu de le subir.
        print('  surcharges absentes du preset %s : %s' % (preset, absents))
        for k in absents:
            if k == 'InpMode':
                print('    -> normal pour le BTC : le mode est une constante du code')
            else:
                lignes.append(k + '=' + surcharges[k])

    for ln in lignes:
        assert ';' not in ln and '\r' not in ln and '\n' not in ln, ln

    octets = ('\r\n'.join(lignes) + '\r\n').encode('latin-1')
    dest = os.path.join(CIBLE, nom)
    with open(dest, 'wb') as f:
        f.write(octets)

    brut = open(dest, 'rb').read()
    nr, nn, nl = brut.count(b'\r'), brut.count(b'\n'), len(lignes)
    ok = (nr == nn == nl)
    print('  %-14s %3d reglages  %6d octets  CR=%d LF=%d  %s'
          % (nom, nl, len(brut), nr, nn, 'OK' if ok else '*** FINS DE LIGNE CASSEES ***'))

    d = dict(l.split('=', 1) for l in lignes)
    RISQUE = ('InpRiskPct', 'InpMaxTradesDay', 'InpMaxConsecLoss', 'InpDailyLossPct')
    origine = {}
    with io.open(chemin_preset, encoding='latin-1') as f:
        for ln in f:
            if '=' in ln and not ln.startswith(';'):
                k, v = ln.rstrip('\r\n').split('=', 1)
                origine[k] = v
    intact = all(d[k] == origine[k] for k in RISQUE)
    print('    regles de risque inchangees : %s  (%s)'
          % (intact, ', '.join('%s=%s' % (k, d[k]) for k in RISQUE)))
    return ok and intact


tout = True
print('REGLAGES DES PASSES DE CONTINUATION')
for args in PASSES:
    tout = fabrique(*args) and tout
sys.exit(0 if tout else 1)
