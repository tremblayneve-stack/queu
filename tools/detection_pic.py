#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LA QUALITE DE DETECTION D UN MOUVEMENT TROP FORT, sans aucun robot.

Le proprietaire a demande le 11 decembre : "la maniere de detection ideal que
tu doit trouver en premier". C est la phase 1 de la methodologie : mesurer une
propriete du PRIX, pas le rendement d une configuration. Aucun backtest ici,
aucun lot, aucune sortie -- juste 811 638 bougies M1 et des detecteurs.

CE QU ON CHERCHE A DETECTER
---------------------------
Ce qui tue une grille qui ajoute des renforts, ce n est pas la volatilite en
soi : c est une COURSE SOUTENUE DANS UN SENS. La cible est donc, a la bougie t
et pour un horizon H :

    course(t, H) = max( plus_haut(t+1..t+H) - clo(t) ,
                        clo(t) - plus_bas(t+1..t+H) )

Un "mouvement trop fort" est une bougie dont la course a venir tombe dans les
5 %% les plus grandes. C est l evenement a flaguer AVANT qu il arrive.

COMMENT CHAQUE DETECTEUR EST JUGE
---------------------------------
Tous les detecteurs sont ramenes au MEME taux d alerte (5 %% des bougies), ce
qui les rend comparables : a taux d alerte egal, ils coutent le meme nombre
d occasions manquees. On mesure alors :

    precision = P(evenement | alerte)
    multiple  = precision / taux de base      <- le chiffre qui compte
    rappel    = part des evenements attrapes

Un multiple de 1.0 veut dire : le detecteur ne sait rien. Un multiple de 3.0
veut dire : quand il crie, l evenement est trois fois plus probable.

LES TROIS GARDES
----------------
1. AUCUNE FUITE DU FUTUR : chaque detecteur ne lit que les bougies <= t, et
   son seuil est calibre sur 2025 SEULEMENT puis applique a 2026 tel quel.
2. HORS ECHANTILLON : 2025 calibre, 2026 juge. Un detecteur n est retenu que
   si son multiple tient sur 2026.
3. TEMOIN PAR PERMUTATION : les valeurs du detecteur sont melangees dans le
   temps, ce qui detruit tout lien avec l avenir en gardant sa distribution.
   Le multiple attendu du temoin est 1.0. L ecart au temoin est le vrai signal.

Et un temoin BETE est dans la liste : l heure du jour. La volatilite du BTC a
une horloge, donc l heure seule doit deja battre 1.0. Un detecteur savant qui
ne fait pas mieux que l heure ne vaut rien.
"""

import csv
import os
import sys

import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CSV = r'C:\Users\pc\AppData\Roaming\MetaQuotes\Terminal\Common\Files\verse_m1.csv'
TAUX = 0.05          # 5 %% des bougies declenchent une alerte
HORIZONS = (30, 60)  # minutes, la fourchette que le proprietaire a donnee


def charge():
    with open(CSV, newline='', encoding='ascii', errors='replace') as fh:
        r = csv.reader(fh, delimiter=';')
        next(r)
        d = np.array([[float(x) for x in ln[:6]] for ln in r if len(ln) >= 6])
    return d[:, 0], d[:, 1], d[:, 2], d[:, 3], d[:, 4], d[:, 5]


def moy_glissante(v, n):
    """Moyenne des n valeurs PRECEDENTES, decalee : aucune fuite."""
    c = np.cumsum(np.insert(v, 0, 0.0))
    out = np.full(len(v), np.nan)
    out[n:] = (c[n:-1] - c[:-n - 1]) / n
    return out


def max_futur(v, h):
    """Maximum de v[t+1..t+h]. Fuite ASSUMEE : c est la cible, pas un detecteur."""
    n = len(v)
    out = np.full(n, np.nan)
    m = np.full(n, -np.inf)
    for k in range(1, h + 1):
        dec = np.full(n, -np.inf)
        dec[:n - k] = v[k:]
        m = np.maximum(m, dec)
    out[:] = m
    out[n - h:] = np.nan
    return out


def min_futur(v, h):
    n = len(v)
    m = np.full(n, np.inf)
    for k in range(1, h + 1):
        dec = np.full(n, np.inf)
        dec[:n - k] = v[k:]
        m = np.minimum(m, dec)
    m[n - h:] = np.nan
    return m


def detecteurs(t, o, hi, lo, cl, vol):
    """Chaque valeur a l indice t n utilise QUE des bougies <= t."""
    etendue = hi - lo
    m50 = moy_glissante(etendue, 50)
    m200 = moy_glissante(etendue, 200)
    rend = np.diff(cl, prepend=cl[0])
    D = {}
    D['etendue / moy50'] = etendue / m50
    D['etendue / moy200'] = etendue / m200
    # somme des 5 dernieres etendues contre 5 x la moyenne : l idee du
    # proprietaire ("5 bougies de 1m consecutive plus forte que la moyenne")
    s5 = np.convolve(etendue, np.ones(5), 'full')[:len(etendue)]
    D['somme 5 / 5 x moy50'] = s5 / (5.0 * m50)
    D['etendue max 5 / moy50'] = np.maximum.reduce(
        [np.roll(etendue, k) for k in range(5)]) / m50
    # volatilite courte contre longue
    ec10 = np.sqrt(moy_glissante(rend ** 2, 10))
    ec100 = np.sqrt(moy_glissante(rend ** 2, 100))
    D['ecart-type 10 / 100'] = ec10 / ec100
    D['volume / moy50'] = vol / moy_glissante(vol, 50)
    # directionnalite : combien des 5 dernieres vont dans le meme sens
    signe = np.sign(rend)
    D['suite de 5 memes sens'] = np.abs(
        np.convolve(signe, np.ones(5), 'full')[:len(signe)])
    # deplacement NET sur 5 bougies, en multiples d etendue typique
    net5 = np.abs(cl - np.roll(cl, 5))
    D['deplacement net 5 / moy50'] = net5 / m50
    # corps / etendue : les bougies decidees
    D['corps / etendue'] = np.abs(cl - o) / np.maximum(etendue, 1e-9)
    # TEMOIN BETE : l heure du jour, en UTC
    D['TEMOIN heure du jour'] = ((t / 3600.0) % 24)
    for k in D:
        D[k] = np.where(np.isfinite(D[k]), D[k], np.nan)
    return D


def juge(val, cible, seuil):
    """Precision, multiple et rappel pour un seuil donne."""
    ok = np.isfinite(val) & np.isfinite(cible)
    v, c = val[ok], cible[ok]
    if len(v) < 1000:
        return None
    base = c.mean()
    alerte = v >= seuil
    if alerte.sum() < 100:
        return None
    prec = c[alerte].mean()
    return {'base': base, 'prec': prec, 'mult': prec / base if base else 0.0,
            'rappel': c[alerte].sum() / max(1.0, c.sum()),
            'taux': alerte.mean(), 'n': int(alerte.sum())}


def main():
    if not os.path.exists(CSV):
        print('  ABANDON : %s absent' % CSV)
        return 2
    t, o, hi, lo, cl, vol = charge()
    print('  %d bougies M1, de %s a %s (UTC)' % (
        len(t), np.datetime64(int(t[0]), 's'), np.datetime64(int(t[-1]), 's')))
    D = detecteurs(t, o, hi, lo, cl, vol)
    # 2025 calibre, 2026 juge
    COUPE = np.datetime64('2026-01-01T00:00:00').astype('datetime64[s]').astype(int)
    cal = t < COUPE
    aveugle = t >= COUPE
    print('  calibrage 2025 : %d bougies | aveugle 2026 : %d bougies' % (
        cal.sum(), aveugle.sum()))
    print()

    rng = np.random.default_rng(20261211)
    for H in HORIZONS:
        course = np.maximum(max_futur(hi, H) - cl, cl - min_futur(lo, H))
        fini = np.isfinite(course)
        # l evenement : les 5 %% des courses les plus grandes, seuil fixe sur 2025
        seuil_ev = np.nanquantile(course[cal & fini], 1 - TAUX)
        cible = (course >= seuil_ev).astype(float)
        cible[~fini] = np.nan
        print('  === HORIZON %d MINUTES ===' % H)
        print('  evenement = course a venir >= %.0f $ (les %.0f %% du haut, seuil fixe sur 2025)'
              % (seuil_ev, 100 * TAUX))
        print()
        print('  %-26s %7s %7s %7s %7s  %s' % (
            'detecteur', 'mult25', 'mult26', 'temoin', 'rappel', 'verdict'))
        print('  ' + '-' * 78)
        lignes = []
        for nom, val in D.items():
            s = np.nanquantile(val[cal & np.isfinite(val)], 1 - TAUX)
            a = juge(val[cal], cible[cal], s)
            b = juge(val[aveugle], cible[aveugle], s)
            if not a or not b:
                continue
            # temoin : on melange les valeurs dans le temps sur la fenetre aveugle
            mix = val[aveugle].copy()
            fin = np.isfinite(mix)
            vv = mix[fin].copy()
            rng.shuffle(vv)
            mix[fin] = vv
            tem = juge(mix, cible[aveugle], s)
            lignes.append((nom, a['mult'], b['mult'],
                           tem['mult'] if tem else float('nan'), b['rappel']))
        lignes.sort(key=lambda x: -x[2])
        for nom, m25, m26, mt, rap in lignes:
            if m26 > 1.0 and m26 > mt * 1.15:
                verdict = 'tient hors echantillon'
            elif m26 > 1.0:
                verdict = 'ne bat pas son temoin'
            else:
                verdict = '-'
            marque = '  <--' if nom.startswith('TEMOIN') else ''
            print('  %-26s %7.2f %7.2f %7.2f %6.0f %%  %s%s' % (
                nom, m25, m26, mt, 100 * rap, verdict, marque))
        print()
        bete = next((l for l in lignes if l[0].startswith('TEMOIN')), None)
        if bete:
            mieux = [l[0] for l in lignes if l[2] > bete[2] and not l[0].startswith('TEMOIN')]
            print('  detecteurs qui battent le TEMOIN BETE (l heure du jour, %.2f) : %d'
                  % (bete[2], len(mieux)))
            if mieux:
                print('    ' + ', '.join(mieux[:5]))
        print()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
