#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LA SEMAINE DU NAS REJOUEE SUR UN COMPTE DE 1000 $ A 5 %% PAR TRADE.

On ne rejoue PAS les prix : on rejoue les R. Chaque trade a un resultat en
multiples du risque (profit / risque), verifie contre le CSV du robot a 0,005
pres. Ce R ne depend pas de la taille de la position, donc il se transpose a un
autre compte -- c est la seule chose qui se transpose.

Deux lectures de « 5 %% par trade », et elles ne donnent pas la meme chose :
  A) 5 %% du solde A L OUVERTURE de chaque trade. Comme 3 positions tournent
     parfois ensemble, le compte peut porter 15 %% de risque a la fois.
  B) 5 %% du solde, trades pris l un apres l autre (le cas d ecole).
Plus un temoin sans composition : 50 $ fixes a chaque trade.
"""
import datetime as dt
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CSV = r'C:/Users/pc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/FVGLE_NAS100.s_trades.csv'
DEPOT = 1000.0
RISQUE = 0.05
LEVIER = 100.0


def trades():
    out = []
    t = open(CSV, encoding='utf-8', errors='replace').read().replace('\r', '')
    for i, l in enumerate(t.split('\n')):
        if i == 0 or not l.strip():
            continue
        c = l.split(';')
        if len(c) < 18 or c[0][:10] < '2026.12.11':
            continue
        T = lambda s: dt.datetime.strptime(s, '%Y.%m.%d %H:%M')
        out.append(dict(o=T(c[0]), f=T(c[1]), entree=float(c[6]), dist=float(c[8]),
                        r=float(c[15]), sortie=c[16]))
    out.sort(key=lambda x: x['o'])
    return out


def simule_A(rows):
    """5 % du solde a l ouverture ; les positions se chevauchent vraiment"""
    ev = []
    for i, r in enumerate(rows):
        ev.append((r['o'], 0, i))   # 0 = ouverture, avant les fermetures a egalite
        ev.append((r['f'], 1, i))
    ev.sort(key=lambda x: (x[0], x[1]))

    solde = DEPOT
    mise = {}
    ouvertes = {}
    courbe = [(rows[0]['o'], solde)]
    sommet = solde
    creux_rel = 0.0
    marge_max = 0.0
    ruine = None
    for t, typ, i in ev:
        if typ == 0:
            m = RISQUE * solde
            mise[i] = m
            lot = m / rows[i]['dist']
            ouvertes[i] = lot * rows[i]['entree'] / LEVIER   # marge immobilisee
            marge_max = max(marge_max, sum(ouvertes.values()))
        else:
            solde += rows[i]['r'] * mise[i]
            ouvertes.pop(i, None)
            courbe.append((t, solde))
            sommet = max(sommet, solde)
            creux_rel = max(creux_rel, (sommet - solde) / sommet)
            if solde <= 0 and ruine is None:
                ruine = t
    return solde, sommet, creux_rel, marge_max, courbe, ruine


def simule_sequentiel(rows, fixe=None):
    """trades pris l un apres l autre, dans l ordre des FERMETURES"""
    solde = DEPOT
    sommet = solde
    creux_rel = 0.0
    serie = 0
    pire_serie = 0
    for r in sorted(rows, key=lambda x: x['f']):
        m = fixe if fixe else RISQUE * solde
        solde += r['r'] * m
        sommet = max(sommet, solde)
        creux_rel = max(creux_rel, (sommet - solde) / sommet)
        if r['r'] < 0:
            serie += 1; pire_serie = max(pire_serie, serie)
        else:
            serie = 0
        if solde <= 0:
            return 0.0, sommet, 1.0, pire_serie
    return solde, sommet, creux_rel, pire_serie


def main():
    rows = trades()
    print('  %d trades, du %s au %s (heure de New York)'
          % (len(rows), rows[0]['o'].strftime('%d %B'), rows[-1]['f'].strftime('%d %B')))
    print('  somme des R : %+.2f | moyenne %+.3f R | %d gagnants sur %d'
          % (sum(r['r'] for r in rows), sum(r['r'] for r in rows) / len(rows),
             sum(1 for r in rows if r['r'] > 0), len(rows)))
    print()

    sA, pA, dA, mA, courbe, ruine = simule_A(rows)
    sB, pB, dB, serie = simule_sequentiel(rows)
    sC, pC, dC, _ = simule_sequentiel(rows, fixe=DEPOT * RISQUE)

    print('  === LES TROIS LECTURES, DEPART 1000 $ ===')
    print('  %-42s %10s %10s %9s' % ('', 'solde final', 'sommet', 'repli max'))
    print('  %-42s %10.2f %10.2f %8.1f %%'
          % ('A. 5 %% a l ouverture (chevauchements reels)', sA, pA, 100 * dA))
    print('  %-42s %10.2f %10.2f %8.1f %%'
          % ('B. 5 %% l un apres l autre', sB, pB, 100 * dB))
    print('  %-42s %10.2f %10.2f %8.1f %%'
          % ('C. 50 $ fixes, sans composition', sC, pC, 100 * dC))
    print()
    print('  gain retirable (sommet du solde moins le depot) :')
    print('    A %+.2f $   B %+.2f $   C %+.2f $' % (pA - DEPOT, pB - DEPOT, pC - DEPOT))
    print()
    print('  === LA CONTRAINTE QUI DECIDE : LA MARGE ===')
    print('    marge maximale immobilisee en mode A : %.2f $ sur un compte de %.0f $'
          % (mA, DEPOT))
    print('    soit %.0f %% du compte  ->  %s'
          % (100 * mA / DEPOT,
             'TENABLE' if mA < DEPOT * 0.5 else ('JUSTE' if mA < DEPOT else 'APPEL DE MARGE')))
    print()
    print('    pire serie perdante : %d trades d affilee' % serie)
    print('    ruine : %s' % ('NON' if ruine is None else ruine.strftime('%d %B %H:%M')))
    return rows, courbe


if __name__ == '__main__':
    main()
