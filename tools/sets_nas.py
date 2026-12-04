# -*- coding: utf-8 -*-
# Fabrique les deux fichiers de reglages de la comparaison NAS100 :
#   VM22_REF.set   -> VModel22Hardened, sortie a objectifs (reference)
#   VM22_TRAIL.set -> VModel22Trail,    sortie suiveuse pure
#
# Les deux partent du MEME preset du depot et recoivent les MEMES surcharges.
# La seule difference entre les deux passes doit etre la sortie : si un reglage
# d'entree differait, la comparaison ne mesurerait plus rien.
#
# Deux pieges deja payes, et evites ici :
#   - un commentaire en FIN de ligne : MT5 ne reconnait un commentaire qu'en
#     debut de ligne, le reste devient la valeur ;
#   - l'ecriture en mode texte sous Windows, qui retraduit \n et produit \r\r\n.
#     MT5 garde alors le \r de trop DANS la valeur : les nombres survivent, les
#     chaines non, et un nom de fichier contenant un \r ne s'ouvre pas.
#     On ecrit donc en BINAIRE, et on recompte les \r et les \n.
import io, os, sys

DEPOT  = r'C:\MT5_work\queu'
PRESET = os.path.join(DEPOT, 'MQL5', 'Presets', 'VModel22_NAS100_M5.set')
CIBLE  = r'C:\MT5_Demo3\MQL5\Profiles\Tester'

COMMUN = {
    'InpTradeEnabled': 'true',    # testeur uniquement
    'InpMode':         '0',       # retour au canal, le mode de la v2.3
    'InpNewsFilter':   'false',   # pas de fichier d'annonces sur 23 mois
    'InpShowDashboard': 'false',
    'InpVerbose':      'false',
    'InpTestPrefix':   'BT_',     # isolation des journaux du direct
}

# Les 4 reglages propres a la variante. Valeurs IDENTIQUES a la passe BTC du
# 2026.11.29 : 2 bougies, timeframe du graphique, toute progression compte.
TRAIL_EN_PLUS = [
    ('InpTrailOnly', 'true'),
    ('InpTrailBars', '2'),
    ('InpTrailTF', '0'),            # PERIOD_CURRENT
    ('InpTrailClotureMin', '0.0'),
]


def fabrique(nom_fichier, prefixe, ajouts):
    lignes = []
    vus = set()
    with io.open(PRESET, encoding='latin-1') as f:
        for ln in f:
            ln = ln.rstrip('\r\n')
            if not ln.strip() or ln.startswith(';'):
                continue
            cle = ln.split('=', 1)[0]
            vus.add(cle)
            if cle == 'InpFilePrefix':
                lignes.append('InpFilePrefix=' + prefixe)
            elif cle in COMMUN:
                lignes.append(cle + '=' + COMMUN[cle])
            else:
                lignes.append(ln)
    manquants = [k for k in COMMUN if k not in vus]
    if manquants:
        print('ATTENTION : surcharges absentes du preset, ajoutees :', manquants)
        lignes += [k + '=' + COMMUN[k] for k in manquants]
    for cle, val in ajouts:
        assert cle not in vus, cle
        lignes.append(cle + '=' + val)

    # Aucun commentaire du tout : le preset du depot en a, mais ils ne servent
    # a rien ici et chaque commentaire est une occasion de se tromper.
    for ln in lignes:
        assert ';' not in ln and '\r' not in ln and '\n' not in ln, ln

    octets = ('\r\n'.join(lignes) + '\r\n').encode('latin-1')
    chemin = os.path.join(CIBLE, nom_fichier)
    with open(chemin, 'wb') as f:
        f.write(octets)

    # Relecture et recomptage : un \r de trop et la passe ecrirait dans des
    # fichiers dont le nom contient un retour chariot.
    brut = open(chemin, 'rb').read()
    nr, nn, nl = brut.count(b'\r'), brut.count(b'\n'), len(lignes)
    ok = (nr == nn == nl)
    print('%-16s %3d reglages  %6d octets  CR=%d LF=%d  %s'
          % (nom_fichier, nl, len(brut), nr, nn, 'OK' if ok else '*** FINS DE LIGNE CASSEES ***'))
    return lignes, ok


ref, ok1 = fabrique('VM22_REF.set',   'VM22REF', [])
tr,  ok2 = fabrique('VM22_TRAIL.set', 'VM22TR',  TRAIL_EN_PLUS)

# Preuve que seule la sortie differe : les deux listes doivent etre identiques
# a l'exception du prefixe de fichiers et des 4 reglages de la variante.
dref = dict(l.split('=', 1) for l in ref)
dtr  = dict(l.split('=', 1) for l in tr)
attendu = {'InpFilePrefix'} | {k for k, _ in TRAIL_EN_PLUS}
ecarts = {k for k in set(dref) | set(dtr) if dref.get(k) != dtr.get(k)}
print('\nreglages qui different entre les deux passes :', sorted(ecarts))
conforme = ecarts == attendu
print('conforme (prefixe + les 4 reglages de la variante, rien d autre) :', conforme)

# Les regles de risque ne doivent PAS avoir bouge par rapport au depot.
origine = {}
with io.open(PRESET, encoding='latin-1') as f:
    for ln in f:
        if '=' in ln and not ln.startswith(';'):
            k, v = ln.rstrip('\r\n').split('=', 1)
            origine[k] = v
RISQUE = ('InpRiskPct', 'InpMaxTradesDay', 'InpMaxConsecLoss', 'InpDailyLossPct',
          'InpSLMin', 'InpSLMaxAbs', 'InpMaxSpread', 'InpMaxSpreadSLPct')
intactes = all(dref[k] == origine[k] == dtr[k] for k in RISQUE)
print('regles de risque inchangees :', intactes,
      '|', ', '.join('%s=%s' % (k, dref[k]) for k in RISQUE))

sys.exit(0 if (ok1 and ok2 and conforme and intactes) else 1)
