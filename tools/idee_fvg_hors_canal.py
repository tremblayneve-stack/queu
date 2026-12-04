#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L'idee de l'utilisateur du 2026.12.01, mesuree sur des donnees deja au disque.

    python tools/idee_fvg_hors_canal.py <shadow_continuation.csv> [nom]

L'IDEE, DANS SES MOTS

"Si on entre juste long sur des FVG haussiers et inversement short sur des FVG
baissiers, qui encore une fois sont bons juste quand ils sont touches hors du
canal, baissier ou haussier."

POURQUOI ELLE EST DIFFERENTE DES DEUX AUTRES

Les trois regles ne choisissent pas le sens du trade de la meme facon :
  - RETOUR AU CANAL  : le sens vient de la POSITION du FVG par rapport au canal
                       (FVG sous le canal -> ACHAT), quel que soit le sens du
                       FVG lui-meme ;
  - CONTINUATION     : le sens vient de la TENDANCE multi-timeframe ;
  - L'IDEE ICI       : le sens vient du FVG LUI-MEME (haussier -> ACHAT), avec
                       en plus la condition qu'il soit touche HORS du canal.
Elles coincident sur un FVG haussier sous le canal, et se contredisent sur un
FVG baissier sous le canal : le retour au canal achete, cette idee vend.

POURQUOI AUCUNE PASSE N'EST NECESSAIRE

Le fichier des trades fictifs du mode continuation contient deja exactement ce
qu'il faut, pour chaque touche de FVG :
  sens            = le sens du FVG lui-meme (verifie dans DetectFVG : un gap
                    vers le haut donne dir = +1) ;
  r_final         = le resultat d'un trade DANS CE SENS, sous la regle fixe
                    (+2,2 R / -1 R / 24 bougies) ;
  reg_contre_pct  = la part du FVG du bon cote du canal -- sous le canal pour un
                    FVG haussier, au-dessus pour un baissier (voir WriteShadow :
                    ctr = regBelow si dir > 0, regAbove sinon).
C'est mot pour mot la condition demandee. Et surtout : cette population n'a
jamais ete filtree par les reglages operationnels de la passe, donc le fait que
la passe n'ait pris presque aucune position ne gene en rien la mesure.

LE SEUIL EST FIXE D'AVANCE

Le seuil retenu est 50 %, qui est la valeur par defaut de InpRegMinOutPct dans
l'EA -- pas une valeur choisie pour ses resultats. La courbe complete est
affichee ensuite, mais pour DECRIRE, pas pour choisir : balayer les seuils et
garder le meilleur, c'est ce qui a fabrique un faux +0,103 R dans la grille
28 cellules (p approche 0,94). Un controle par permutation donne donc aussi la
distribution du MEILLEUR seuil quand il n'y a aucun signal.
"""
import csv
import sys
import collections
import numpy as np

ALEA = np.random.default_rng(20261201)
N_BOOT = 20000
N_PERM = 200
SEUIL_ANNONCE = 50.0
SEUILS = [0, 10, 25, 50, 75, 90, 100]
N_MIN = 200


def charge(chemin):
    strat, hasard = [], []
    for x in csv.DictReader(open(chemin, encoding='utf-8-sig'), delimiter=';'):
        try:
            rp = float(x['r_pts'])
            if rp <= 0:
                continue
            o = {'h': int(x['touch_ny'][11:13]),
                 'an': x['touch_ny'][:4],
                 'R': float(x['r_final']),
                 'Rn': float(x['r_final']) - float(x['spread_pts']) / rp,
                 'contre': float(x['reg_contre_pct']) if x['reg_contre_pct'] else -1.0,
                 'hors': float(x['reg_hors_pct']) if x['reg_hors_pct'] else -1.0,
                 # reg_sens_pct : la part du FVG de l AUTRE cote -- au-dessus du
                 # canal pour un FVG haussier. C est la lecture "cassure".
                 'sens': float(x['reg_sens_pct']) if x['reg_sens_pct'] else -1.0}
        except (ValueError, KeyError):
            continue
        (hasard if x['code'] == 'HASARD' else strat).append(o)
    return strat, hasard


def ecart(a, b, cle='R'):
    ga, gb = collections.defaultdict(list), collections.defaultdict(list)
    for x in a:
        ga[x['h']].append(x[cle])
    for x in b:
        gb[x['h']].append(x[cle])
    com = [h for h in ga if h in gb and len(ga[h]) >= 2 and len(gb[h]) >= 2]
    if not com:
        return float('nan')
    na = sum(len(ga[h]) for h in com)
    return sum(len(ga[h]) / na * (np.mean(ga[h]) - np.mean(gb[h])) for h in com)


def ic_ecart(a, b, cle='R'):
    ga, gb = collections.defaultdict(list), collections.defaultdict(list)
    for x in a:
        ga[x['h']].append(x[cle])
    for x in b:
        gb[x['h']].append(x[cle])
    com = [h for h in ga if h in gb and len(ga[h]) >= 2 and len(gb[h]) >= 2]
    if not com:
        return (float('nan'), float('nan'))
    na = sum(len(ga[h]) for h in com)
    out = np.zeros(N_BOOT)
    for h in com:
        A = np.asarray(ga[h], float)
        B = np.asarray(gb[h], float)
        out += (len(ga[h]) / na) * (A[ALEA.integers(0, A.size, (N_BOOT, A.size))].mean(axis=1)
                                    - B[ALEA.integers(0, B.size, (N_BOOT, B.size))].mean(axis=1))
    return (float(np.quantile(out, .025)), float(np.quantile(out, .975)))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    strat, hasard = charge(sys.argv[1])
    nom = sys.argv[2] if len(sys.argv) > 2 else 'actif'
    if not strat or not hasard:
        print('population manquante')
        return 1

    print('=' * 112)
    print("L IDEE : long sur FVG haussier, short sur FVG baissier, SEULEMENT touche hors du canal  [%s]" % nom)
    print('=' * 112)
    print('  touches de FVG au total : %d | entrees au hasard : %d' % (len(strat), len(hasard)))
    avec = [x for x in strat if x['contre'] >= 0]
    print('  touches avec canal disponible : %d (%.1f %%)' % (len(avec), 100.0 * len(avec) / len(strat)))

    sel = [x for x in avec if x['contre'] >= SEUIL_ANNONCE]
    print()
    print('  --- LE RESULTAT, AU SEUIL ANNONCE D AVANCE (%.0f %%, defaut de l EA) ---' % SEUIL_ANNONCE)
    print('  occasions retenues : %d sur %d (%.1f %%)' % (len(sel), len(avec), 100.0 * len(sel) / max(len(avec), 1)))
    if len(sel) < N_MIN:
        print('  moins de %d occasions : non evaluable.' % N_MIN)
        return 1
    for etiq, cle in (('BRUT (structure)', 'R'), ('NET, spread retire', 'Rn')):
        e = ecart(sel, hasard, cle)
        lo, hi = ic_ecart(sel, hasard, cle)
        v = 'AVANTAGE' if lo > 0 else ('DESAVANTAGE' if hi < 0 else 'AUCUN AVANTAGE MESURABLE')
        print('    %-20s moyenne retenue %+7.4f R | hasard %+7.4f | ecart %+7.4f  IC [%+.4f ; %+.4f]  -> %s'
              % (etiq, float(np.mean([x[cle] for x in sel])),
                 float(np.mean([x[cle] for x in hasard])), e, lo, hi, v))

    print()
    print('  --- POUR DECRIRE, PAS POUR CHOISIR : la courbe des seuils ---')
    print('  %8s %9s %12s %26s' % ('seuil', 'n', 'ecart brut', 'IC 95 %'))
    courbe = []
    for s in SEUILS:
        sous = [x for x in avec if x['contre'] >= s]
        if len(sous) < N_MIN:
            print('  %7.0f %% %9d   (moins de %d occasions)' % (s, len(sous), N_MIN))
            continue
        e = ecart(sous, hasard)
        lo, hi = ic_ecart(sous, hasard)
        courbe.append((s, e))
        marque = '   <-- seuil annonce' if s == SEUIL_ANNONCE else ''
        print('  %7.0f %% %9d %12.4f   [%+.4f ; %+.4f]%s' % (s, len(sous), e, lo, hi, marque))

    # Controle : que vaut le MEILLEUR seuil de la courbe quand il n'y a aucun signal ?
    print()
    print('  --- CONTROLE : %d permutations, meilleur seuil de la courbe sous le hasard ---' % N_PERM)
    tous = np.asarray([x['R'] for x in avec] + [x['R'] for x in hasard], float)
    hh = [x['h'] for x in avec] + [x['h'] for x in hasard]
    cc = [x['contre'] for x in avec] + [999.0] * len(hasard)   # 999 = marqueur hasard
    maxima = []
    for _ in range(N_PERM):
        melange = tous[ALEA.permutation(tous.size)]
        a2 = [{'h': h, 'R': r, 'contre': c} for h, r, c in zip(hh, melange, cc) if c != 999.0]
        b2 = [{'h': h, 'R': r} for h, r, c in zip(hh, melange, cc) if c == 999.0]
        best = -9.0
        for s in SEUILS:
            sous = [x for x in a2 if x['contre'] >= s]
            if len(sous) < N_MIN:
                continue
            e = ecart(sous, b2)
            if e == e and e > best:
                best = e
        maxima.append(best)
    maxima.sort()
    reel = max((e for _, e in courbe), default=float('nan'))
    battus = sum(1 for m in maxima if m >= reel)
    print('    meilleur seuil reel : %+.4f' % reel)
    print('    sous le hasard : median %+.4f, 95e centile %+.4f, max %+.4f'
          % (maxima[len(maxima) // 2], maxima[int(.95 * (len(maxima) - 1))], maxima[-1]))
    print('    %d des %d permutations font aussi bien ou mieux -> p approche %.3f'
          % (battus, len(maxima), (battus + 1) / (len(maxima) + 1)))

    print()
    print('  --- ANNEE PAR ANNEE, au seuil annonce ---')
    for an in sorted({x['an'] for x in sel}):
        s2 = [x for x in sel if x['an'] == an]
        h2 = [x for x in hasard if x['an'] == an]
        if len(s2) < 100 or len(h2) < 100:
            print('    %s : %d occasions, effectif trop faible' % (an, len(s2)))
            continue
        e = ecart(s2, h2)
        lo, hi = ic_ecart(s2, h2)
        print('    %s : %5d occasions  ecart %+7.4f  IC [%+.4f ; %+.4f]' % (an, len(s2), e, lo, hi))

    # La phrase se lit de trois facons, et la geometrie des trois est differente.
    # On les donne toutes, etiquetees, plutot que de choisir pour l'utilisateur.
    print()
    print("  --- LES AUTRES LECTURES DE LA PHRASE, au meme seuil de %.0f %% ---" % SEUIL_ANNONCE)
    lectures = [
        ("2. hors du canal d un cote OU de l autre", 'hors'),
        ("3. FVG haussier AU-DESSUS du canal (et inverse) : cassure", 'sens'),
    ]
    for etiq, cle in lectures:
        sel2 = [x for x in avec if x[cle] >= SEUIL_ANNONCE]
        if len(sel2) < N_MIN:
            print('    %-58s %d occasions : non evaluable' % (etiq, len(sel2)))
            continue
        e = ecart(sel2, hasard)
        lo, hi = ic_ecart(sel2, hasard)
        v = 'AVANTAGE' if lo > 0 else ('DESAVANTAGE' if hi < 0 else 'zero dans l IC')
        print('    %-58s %5d occasions  ecart %+7.4f  IC [%+.4f ; %+.4f]  %s'
              % (etiq, len(sel2), e, lo, hi, v))

    # PUISSANCE : avec un echantillon de cette taille, quel ecart serait
    # detectable ? Un IC large ne veut pas dire "pas d avantage", il veut dire
    # "on ne sait pas". La distinction est essentielle.
    print()
    print('  --- PUISSANCE DU TEST AU SEUIL ANNONCE ---')
    lo, hi = ic_ecart(sel, hasard)
    print('    %d occasions, demi-largeur de l IC = %.3f R.' % (len(sel), (hi - lo) / 2))
    print('    Un avantage reel plus petit que cela ne serait PAS detecte ici.')
    print('    A titre de comparaison, le desavantage du retour au canal etait de')
    print('    -0,064 R avec un IC de demi-largeur 0,047 sur 3 968 occasions.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
