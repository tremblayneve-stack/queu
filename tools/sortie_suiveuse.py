#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare une sortie a objectifs et une sortie suiveuse pure, sur le MEME EA
et la MEME periode, ou seule la sortie differe.

    python tools/sortie_suiveuse.py <dossier> <prefixe_ref> <prefixe_trail>

POURQUOI UNE COMPARAISON APPARIEE

Deux passes completes ne sont pas comparables terme a terme : la sortie change
la duree de detention, donc le moment ou la position se libere, donc les
occasions suivantes -- et les compteurs de risque (pertes consecutives, perte
journaliere, trades par jour) ne s'enclenchent pas aux memes moments. Comparer
les deux moyennes globales melange l'effet de la sortie et l'effet du
calendrier.

On apparie donc sur les entrees COMMUNES (meme heure d'ouverture, meme sens).
Sur celles-la, et seulement celles-la, la seule chose qui a change est la
sortie. L'ecart apparie est la mesure propre ; la passe complete est donnee a
cote, pour ce qu'elle vaut.

CE QUE LE SCRIPT VERIFIE AVANT DE CONCLURE

Le mecanisme lui-meme : chaque evenement TRAIL du journal doit correspondre a
une bougie qui a CLOTURE PLUS LOIN que la precedente, dans le sens du trade.
Tant que ce compte n'est pas de 100 %, les chiffres de performance mesurent
autre chose que ce qu'on croit, et le script refuse de conclure.

L'ANNEE COMPTE

Le marche ne se comporte pas pareil d'une annee a l'autre. Les resultats sont
donc aussi donnes annee par annee, avec leur intervalle de confiance et leur
effectif -- une annee a 80 trades ne dit a peu pres rien, et il faut le voir.
"""
import csv
import math
import os
import random
import re
import numpy as np
import statistics as st
import sys
from collections import Counter, defaultdict

ALEA = np.random.default_rng(20261201)
N_BOOT = 20000
DEPOT_INITIAL = 10000.0


# ---------------------------------------------------------------------------
# Lecture
# ---------------------------------------------------------------------------
def lire(chemin):
    with open(chemin, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f, delimiter=';'))


def trades(dossier, prefixe):
    chemin = os.path.join(dossier, 'BT_%s_trades.csv' % prefixe)
    out = []
    for x in lire(chemin):
        try:
            r = float(x['profit_r'])
        except (ValueError, KeyError):
            continue
        if not x['fermeture_ny']:        # position encore ouverte en fin de passe
            continue
        out.append({
            'cle':    x['ouverture_ny'] + '|' + x['sens'],
            'ouv':    x['ouverture_ny'],
            'sens':   x['sens'],
            'annee':  x['ouverture_ny'][:4],
            'R':      r,
            'profit': float(x['profit']),
            'heures': duree_h(x['ouverture_ny'], x['fermeture_ny']),
            'sortie': x['sortie'],
        })
    return out


def duree_h(a, b):
    def mn(s):
        # format "AAAA.MM.JJ HH:MM:SS"
        j = int(s[8:10]); h = int(s[11:13]); m = int(s[14:16])
        return ((int(s[5:7]) * 31 + j) * 24 + h) * 60 + m
    return (mn(b) - mn(a)) / 60.0


# ---------------------------------------------------------------------------
# Verification du mecanisme
# ---------------------------------------------------------------------------
RE_CLOTURE = re.compile(r'cloture ([\d.]+) ([<>]) ([\d.]+)')


def verifie_mecanisme(dossier, prefixe):
    chemin = os.path.join(dossier, 'BT_%s_decisions.csv' % prefixe)
    evts = Counter()
    conformes = non_conformes = non_lus = signes_faux = 0
    contre_exemples = []
    for x in lire(chemin):
        evts[x['evenement']] += 1
        if x['evenement'] != 'TRAIL':
            continue
        m = RE_CLOTURE.search(x['raison'])
        if not m:
            non_lus += 1
            continue
        c0, signe, c1 = float(m.group(1)), m.group(2), float(m.group(3))
        achat = (x['sens'] == 'ACHAT')
        # LE MECANISME, c'est le sens dans lequel la cloture a bouge par rapport
        # au sens du trade : plus HAUT pour un achat, plus BAS pour une vente.
        bon = (c0 > c1) if achat else (c0 < c1)
        # LE SIGNE IMPRIME n'est qu'une etiquette. Les journaux produits avant la
        # correction du 2026.11.29 affichaient ">" meme pour une vente -- logique
        # juste, message trompeur. On le compte a part : confondre les deux
        # ferait conclure a une panne de mecanisme sur un defaut d'affichage.
        attendu = '>' if achat else '<'
        if signe != attendu:
            signes_faux += 1
        if bon:
            conformes += 1
        else:
            non_conformes += 1
            if len(contre_exemples) < 5:
                contre_exemples.append((x['heure_ny'], x['sens'], x['raison'][:90]))
    return evts, conformes, non_conformes, non_lus, contre_exemples, signes_faux


# ---------------------------------------------------------------------------
# Statistiques
# ---------------------------------------------------------------------------
def ic_moyenne(xs):
    """Intervalle de confiance a 95 % de la moyenne, par bootstrap.

    Vectorise : le meme calcul en Python pur sur 20 000 relances et une
    douzaine d'echantillons prend plusieurs minutes et ne change rien au
    resultat."""
    if len(xs) < 3:
        return (float('nan'), float('nan'))
    a = np.asarray(xs, dtype=float)
    tirages = ALEA.integers(0, a.size, size=(N_BOOT, a.size))
    moy = a[tirages].mean(axis=1)
    return (float(np.quantile(moy, 0.025)), float(np.quantile(moy, 0.975)))


def profil(ts):
    R = [t['R'] for t in ts]
    g = [r for r in R if r > 0]
    p = [r for r in R if r <= 0]
    gains = sum(t['profit'] for t in ts if t['profit'] > 0)
    pertes = -sum(t['profit'] for t in ts if t['profit'] < 0)
    return {
        'n': len(ts),
        'moy': st.mean(R) if R else float('nan'),
        'ic': ic_moyenne(R),
        'taux': 100.0 * len(g) / len(R) if R else float('nan'),
        'gagnant': st.mean(g) if g else float('nan'),
        'perdant': st.mean(p) if p else float('nan'),
        'pire': min(R) if R else float('nan'),
        'meilleur': max(R) if R else float('nan'),
        'pf': gains / pertes if pertes > 0 else float('inf'),
        'dollars': sum(t['profit'] for t in ts),
        'dd': drawdown(ts),
        'heures': st.median([t['heures'] for t in ts]) if ts else float('nan'),
    }


def drawdown(ts):
    """Drawdown maximal en % du sommet d'equite, trades pris dans l'ordre."""
    eq = DEPOT_INITIAL
    sommet = eq
    pire = 0.0
    for t in sorted(ts, key=lambda t: t['ouv']):
        eq += t['profit']
        sommet = max(sommet, eq)
        pire = max(pire, (sommet - eq) / sommet * 100.0)
    return pire


def ligne_profil(nom, p):
    return ('  %-22s %5d  %+7.4f R  [%+.3f ; %+.3f]  %5.1f %%  %+6.3f / %+6.3f  '
            'pire %+6.2f  PF %5.3f  %+9.2f $  DD %5.1f %%  %5.2f h'
            % (nom, p['n'], p['moy'], p['ic'][0], p['ic'][1], p['taux'],
               p['gagnant'], p['perdant'], p['pire'], p['pf'], p['dollars'],
               p['dd'], p['heures']))


# ---------------------------------------------------------------------------
def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    dossier, pref_ref, pref_tr = sys.argv[1], sys.argv[2], sys.argv[3]

    print('=' * 124)
    print('ETAPE 1 -- LE MECANISME FAIT-IL CE QUI EST DEMANDE ?')
    print('=' * 124)
    evts, ok, ko, nl, contre, signes = verifie_mecanisme(dossier, pref_tr)
    print('  evenements du journal :', ', '.join('%s %d' % kv for kv in evts.most_common(12)))
    print('  mouvements de stop conformes : %d | NON conformes : %d | non lus : %d' % (ok, ko, nl))
    for c in contre:
        print('    contre-exemple :', c)
    if signes:
        print('  %d lignes impriment le mauvais signe de comparaison : defaut d AFFICHAGE' % signes)
        print('    seulement (journal anterieur a la correction du 2026.11.29), la logique est juste.')
    # Le controle ne s'applique qu'a la variante a stop suiveur par CLOTURE,
    # reconnaissable a la forme de sa raison. L'EA de production a aussi un
    # trailing, mais pilote par les pivots M5 : ses lignes TRAIL ne portent pas
    # de clotures comparees, d'ou "non lus". Ce n'est pas une panne, c'est un
    # autre mecanisme -- et l'outil sert aussi a comparer deux passes qui ne
    # different pas du tout par la sortie (les bornes du stop, par exemple).
    suiveuse = (ok + ko) > 0
    if not suiveuse:
        print('  aucune ligne TRAIL de la forme "cloture X > Y" : ces passes n utilisent')
        print('  pas le stop suiveur par cloture (%d lignes TRAIL du trailing par pivots).' % nl)
        print('  Le controle du mecanisme est donc sans objet ; on passe a la comparaison.')
    elif ko:
        print('\n  Le mecanisme n est pas conforme a 100 %. Les chiffres qui suivent ne')
        print('  mesurent pas ce qu on croit : on s arrete ici.')
        return 1
    else:
        print('  -> conforme sur %d mouvements, zero contre-exemple.' % ok)

    ref, tr = trades(dossier, pref_ref), trades(dossier, pref_tr)

    print()
    print('=' * 124)
    print('ETAPE 2 -- LES DEUX PASSES COMPLETES (effet de la sortie ET du calendrier melanges)')
    print('=' * 124)
    print('  %-22s %5s  %9s  %-18s %7s  %-15s %11s  %9s  %11s  %8s  %6s'
          % ('', 'n', 'moyenne', 'IC 95 %', 'gagn.', 'gagnant/perdant',
             'pire', 'PF', 'resultat', 'DD', 'duree'))
    pref, ptr = profil(ref), profil(tr)
    print(ligne_profil('objectifs (reference)', pref))
    print(ligne_profil('stop suiveur', ptr))

    print()
    print('=' * 124)
    print('ETAPE 3 -- COMPARAISON APPARIEE : memes entrees, seule la sortie differe')
    print('=' * 124)
    dref = {t['cle']: t for t in ref}
    dtr = {t['cle']: t for t in tr}
    communes = sorted(set(dref) & set(dtr))
    print('  entrees de la reference : %d | de la variante : %d | COMMUNES : %d'
          % (len(dref), len(dtr), len(communes)))
    if len(communes) < 30:
        print('  Trop peu d entrees communes pour apparier : on ne conclut pas.')
        return 1

    ecarts = [dtr[c]['R'] - dref[c]['R'] for c in communes]
    lo, hi = ic_moyenne(ecarts)
    moy = st.mean(ecarts)
    et = st.stdev(ecarts) / math.sqrt(len(ecarts)) if len(ecarts) > 1 else float('nan')
    mieux = sum(1 for e in ecarts if e > 1e-9)
    pire_ = sum(1 for e in ecarts if e < -1e-9)
    egal = len(ecarts) - mieux - pire_

    pa = profil([dref[c] for c in communes])
    pb = profil([dtr[c] for c in communes])
    print(ligne_profil('objectifs (appariee)', pa))
    print(ligne_profil('stop suiveur (appariee)', pb))
    print()
    print('  ECART APPARIE : %+.4f R   IC 95 %% [%+.4f ; %+.4f]   t = %+.2f'
          % (moy, lo, hi, moy / et if et and not math.isnan(et) else float('nan')))
    print('  duels : le stop suiveur fait MIEUX sur %d, PIRE sur %d, egal sur %d'
          % (mieux, pire_, egal))
    if lo <= 0 <= hi:
        print('  -> zero est dans l intervalle : la sortie ne change pas l esperance.')
    elif moy > 0:
        print('  -> la sortie suiveuse ameliore l esperance de facon mesurable.')
    else:
        print('  -> la sortie suiveuse degrade l esperance de facon mesurable.')

    print()
    print('=' * 124)
    print('ETAPE 4 -- ANNEE PAR ANNEE (le marche ne se comporte pas pareil d une annee a l autre)')
    print('=' * 124)
    par_an = defaultdict(list)
    for c in communes:
        par_an[dref[c]['annee']].append(c)
    print('  %-6s %6s  %-26s  %-26s  %-26s' % ('annee', 'n', 'objectifs', 'stop suiveur', 'ecart apparie'))
    for an in sorted(par_an):
        cs = par_an[an]
        a = [dref[c]['R'] for c in cs]
        b = [dtr[c]['R'] for c in cs]
        e = [dtr[c]['R'] - dref[c]['R'] for c in cs]
        la, ha = ic_moyenne(a)
        lb, hb = ic_moyenne(b)
        le, he = ic_moyenne(e)
        note = '' if len(cs) >= 150 else '   (effectif faible)'
        print('  %-6s %6d  %+7.4f [%+.3f;%+.3f]  %+7.4f [%+.3f;%+.3f]  %+7.4f [%+.3f;%+.3f]%s'
              % (an, len(cs), st.mean(a), la, ha, st.mean(b), lb, hb, st.mean(e), le, he, note))
    print()
    print('  Les deux colonnes de gauche partagent EXACTEMENT les memes entrees chaque')
    print('  annee : une annee ou les deux sont negatives est une annee ou l entree ne')
    print('  valait rien, quelle que soit la sortie.')

    print()
    print('=' * 124)
    print('ETAPE 5 -- OU PASSE LA DIFFERENCE')
    print('=' * 124)
    pires = sorted(communes, key=lambda c: dtr[c]['R'] - dref[c]['R'])[:8]
    print('  Les 8 entrees ou le stop suiveur perd le plus (gagnants coupes trop tot) :')
    for c in pires:
        print('    %s %-5s  objectifs %+6.2f R  ->  suiveur %+6.2f R  (%+6.2f)'
              % (dref[c]['ouv'], dref[c]['sens'], dref[c]['R'], dtr[c]['R'],
                 dtr[c]['R'] - dref[c]['R']))
    print()
    cs = Counter(dtr[c]['sortie'] for c in communes)
    print('  Motifs de sortie de la variante :', ', '.join('%s %d' % kv for kv in cs.most_common(8)))
    cs = Counter(dref[c]['sortie'] for c in communes)
    print('  Motifs de sortie de la reference :', ', '.join('%s %d' % kv for kv in cs.most_common(8)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
