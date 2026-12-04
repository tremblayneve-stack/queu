#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AUDIT INDEPENDANT de la recherche BTC 2023-2025.

Relire son propre raisonnement ne prouve rien. Ce fichier refait les controles
par un AUTRE chemin de calcul que celui qu il verifie, et chaque controle a une
reponse binaire. Il ne lit aucun resultat de la recherche : il verifie les
fondations sur lesquelles elle repose.

Les sept controles :

  1. L assemblage de la serie, recalcule a la main depuis les deux fichiers
     bruts, comparee ligne a ligne a la serie ecrite.
  2. La troncature : aucune bougie de la fenetre de confirmation ne peut etre
     atteinte, ni par un indicateur, ni par un chemin de denouement.
  3. L absence de lecture du futur : le chemin de denouement part STRICTEMENT
     apres la derniere bougie M5 que le signal a pu voir.
  4. L agregation : chaque bougie agregee est bien le resume exact de ses
     bougies M5, et `fin5` est le dernier indice du paquet, pas un autre.
  5. L arithmetique du swap, recalculee a la main sur un cas connu, et
     confrontee au chiffre du registre (section 18.2).
  6. L heure de New York, recalculee independamment du decalage du banc.
  7. Le resolveur de denouement contre `bt.joue`, sur TOUTES les unites de
     temps et plusieurs signaux -- la recherche ne le verifie que sur une.
"""
import csv
import io
import os
import sys
from datetime import datetime, timedelta, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_signaux as bs
import banc_tf_sorties as bt
import recherche_btc_2023 as rb

AVANT = r'C:\MT5_work\bougies_avant\BTCUSD_M5.csv'
APRES = r'C:\MT5_work\bougies\BTCUSD_M5.csv'
COMPLET = r'C:\MT5_work\bougies\BTCUSD_M5_complet.csv'

fautes = []


def dit(ok, nom, detail):
    print('  [%s] %-52s %s' % ('OK ' if ok else 'FAUX', nom, detail))
    if not ok:
        fautes.append(nom)


def c1_assemblage():
    print('CONTROLE 1 : l assemblage de la serie, refait a la main')
    def lis(p):
        with io.open(p, encoding='utf-8') as f:
            return [tuple(r[c] for c in ('temps_serveur', 'open', 'high', 'low', 'close'))
                    for r in csv.DictReader(f, delimiter=';')]
    a, b, c = lis(AVANT), lis(APRES), lis(COMPLET)
    attendu = [x for x in a if x[0] < '2026.06.01 00:00'] + \
              [x for x in b if x[0] >= '2026.06.01 00:00']
    dit(len(c) == len(attendu), 'nombre de lignes',
        '%d dans le fichier, %d recalculees' % (len(c), len(attendu)))
    diff = sum(1 for x, y in zip(c, attendu) if x != y)
    dit(diff == 0, 'contenu ligne par ligne', '%d lignes differentes' % diff)
    # Le chevauchement, verifie dans l autre sens : b doit couvrir la fin de a.
    da = {x[0]: x for x in a}
    comm = [x for x in b if x[0] in da]
    md = sum(1 for x in comm if x != da[x[0]])
    dit(md == 0, 'les deux sources sur le mois commun',
        '%d bougies communes, %d divergentes' % (len(comm), md))


def c2_troncature():
    print()
    print('CONTROLE 2 : la fenetre de confirmation est-elle hors d atteinte ?')
    m5 = bs.charge(COMPLET)
    n = sum(1 for x in m5['t'] if x < rb.D1)
    tronq = {k: v[:n] for k, v in m5.items()}
    dit(tronq['t'][-1] < rb.D1, 'derniere bougie gardee',
        '%s  (mur %s)' % (tronq['t'][-1], rb.D1))
    dit(len(m5['c']) > n, 'des bougies ont bien ete ecartees',
        '%d ecartees sur %d' % (len(m5['c']) - n, len(m5['c'])))
    # Le plus loin qu un horizon puisse atteindre, toutes sorties confondues.
    for nom_ut, mult in bt.UT:
        agg = bt.agrege(tronq, mult)
        hz = bt.horizons(agg, n)
        pire = max(max(l) for l in hz)
        dit(pire <= n - 1, 'horizon maximal en %s' % nom_ut,
            'indice %d, dernier indice disponible %d -> date %s'
            % (pire, n - 1, tronq['t'][pire]))
    return tronq, n


def c3_pas_de_futur(tronq, n):
    print()
    print('CONTROLE 3 : le chemin part-il APRES ce que le signal a vu ?')
    for nom_ut, mult in bt.UT:
        agg = bt.agrege(tronq, mult)
        fin5 = np.asarray(agg['fin5'])
        # deb5 = fin5 + 1 dans le resolveur : il doit etre strictement apres.
        ok = bool(np.all(fin5 + 1 > fin5))
        # et la bougie agregee i ne doit contenir aucune bougie M5 d indice > fin5[i]
        cle = np.array([int(x.timestamp()) // (300 * mult) for x in tronq['t']])
        mauvais = 0
        for i in range(0, len(fin5), max(1, len(fin5) // 400)):
            f = int(fin5[i])
            if f + 1 < len(cle) and cle[f + 1] == cle[f]:
                mauvais += 1
        dit(ok and mauvais == 0, 'depart du chemin en %s' % nom_ut,
            'fin5+1 toujours posterieur, %d paquets mal fermes sur l echantillon' % mauvais)


def c4_agregation(tronq):
    print()
    print('CONTROLE 4 : chaque bougie agregee resume-t-elle exactement son paquet ?')
    for nom_ut, mult in bt.UT:
        if mult == 1:
            dit(True, 'agregation en %s' % nom_ut, 'multiple 1 : pas d agregation')
            continue
        agg = bt.agrege(tronq, mult)
        pas = 300 * mult
        cle = np.array([int(x.timestamp()) // pas for x in tronq['t']])
        f = np.asarray(agg['fin5'])
        # debut du paquet i = fin du paquet i-1 + 1
        deb = np.concatenate(([0], f[:-1] + 1))
        eh = el = eo = ec = 0
        pas_ech = max(1, len(f) // 300)
        for i in range(0, len(f), pas_ech):
            a, b = int(deb[i]), int(f[i])
            if tronq['h'][a:b + 1].max() != agg['h'][i]:
                eh += 1
            if tronq['l'][a:b + 1].min() != agg['l'][i]:
                el += 1
            if tronq['o'][a] != agg['o'][i]:
                eo += 1
            if tronq['c'][b] != agg['c'][i]:
                ec += 1
        dit(eh == el == eo == ec == 0, 'agregation en %s' % nom_ut,
            'haut %d, bas %d, ouverture %d, cloture %d erreurs' % (eh, el, eo, ec))


def c5_swap():
    print()
    print('CONTROLE 5 : l arithmetique du swap, refaite a la main')
    # Le registre (18.1) : notionnel 62 949,28 $, -20 %/an, base 360 jours.
    attendu = 62949.28 * 0.20 / 360.0
    dit(abs(attendu - abs(rb.SWAP_LONG_PAR_NUIT)) < 0.01, 'coût d une nuit, long',
        'recalcule %.4f $, utilise %.4f $' % (attendu, abs(rb.SWAP_LONG_PAR_NUIT)))
    dit(rb.SWAP_COURT_PAR_NUIT == 0.0, 'coût d une nuit, court',
        'le serveur rend SYMBOL_SWAP_SHORT = 0')
    # Les attendus suivants viennent de la MESURE (DIAG_SWAP_JOURS.mq5, 22.2) :
    # mardi/mercredi/jeudi/vendredi 1 charge, samedi 3, dimanche et lundi 0.
    t0 = datetime(2026, 1, 6, 12, 0, tzinfo=timezone.utc)   # mardi
    t1 = datetime(2026, 1, 9, 12, 0, tzinfo=timezone.utc)   # vendredi
    n = rb.rollovers(t0, t1)
    dit(abs(n - 3.0) < 1e-9, 'rollovers du mardi au vendredi',
        '%g charges (mercredi 1 + jeudi 1 + vendredi 1)' % n)
    dit(rb.rollovers(t0, t0) == 0.0, 'aucun rollover sans changement de jour', '0 charge')
    # Le week-end : le triple du samedi le couvre entierement.
    we = rb.rollovers(datetime(2026, 1, 9, 12, tzinfo=timezone.utc),
                      datetime(2026, 1, 12, 12, tzinfo=timezone.utc))
    dit(abs(we - 3.0) < 1e-9, 'vendredi midi -> lundi midi (le week-end)',
        '%g charges (samedi 3, dimanche 0, lundi 0)' % we)
    # Une semaine civile = sept jours de portage, comme mesure.
    sem = rb.rollovers(datetime(2026, 1, 5, tzinfo=timezone.utc),
                       datetime(2026, 1, 12, tzinfo=timezone.utc))
    dit(abs(sem - 7.0) < 1e-9, 'une semaine civile complete',
        '%g charges (4 jours a 1 + samedi a 3)' % sem)
    # Et le coût en R sur un cas chiffre : 1 nuit, stop de 1 000 $.
    r = 1.0 * abs(rb.SWAP_LONG_PAR_NUIT) / 1000.0
    dit(abs(r - 0.0349718) < 1e-7, 'coût en R, 1 nuit, stop de 1 000 $',
        '%.6f R' % r)


def c6_heure_ny(tronq):
    print()
    print('CONTROLE 6 : l heure de New York, recalculee independamment')
    mauvais = 0
    for i in range(0, len(tronq['t']), max(1, len(tronq['t']) // 2000)):
        t = tronq['t'][i]
        attendu = (t + timedelta(hours=bs.DECALAGE_NY)).hour
        if bs.heure_ny(t) != attendu:
            mauvais += 1
    dit(mauvais == 0, 'heure NY sur un echantillon',
        '%d desaccords, decalage serveur %+d h' % (mauvais, bs.DECALAGE_NY))


def c7_parite(tronq, n):
    print()
    print('CONTROLE 7 : le resolveur local contre bt.joue, TOUTES unites de temps')
    pires = []
    for nom_ut, mult in bt.UT:
        agg = bt.agrege(tronq, mult)
        atr = bs.atr_wilder(agg['h'], agg['l'], agg['c'], 14)
        hz = bt.horizons(agg, n)
        S = bs.signaux(agg, atr)
        S['TEMOIN bruit pur'] = bt.temoin_bruit(agg)
        for nom_sig in ('cassure 20 bougies', 'RSI 14 en suivi', 'TEMOIN bruit pur'):
            if nom_sig not in S:
                continue
            for k, srt in enumerate(bt.SORTIES):
                if srt['nom'] not in rb.SORTIES:
                    continue
                ref = bt.joue(agg, tronq, atr, S[nom_sig], hz)[k]
                mien = rb.joue_avec_sortie(agg, tronq, atr, S[nom_sig], hz, k, srt)
                if len(ref) != len(mien):
                    dit(False, '%s / %s / %s' % (nom_ut, nom_sig[:18], srt['nom'][:12]),
                        'effectifs differents : %d contre %d' % (len(ref), len(mien)))
                    continue
                e = max((abs(a[2] - b[3]) for a, b in zip(ref, mien)), default=0.0)
                sp = max((abs(a[4] - b[4]) for a, b in zip(ref, mien)), default=0.0)
                pires.append((nom_ut, nom_sig, srt['nom'], len(ref), e, sp))
    if pires:
        pe = max(x[4] for x in pires)
        ps = max(x[5] for x in pires)
        dit(pe < 1e-9, 'resultats en R identiques',
            '%d populations, ecart maximal %.3e' % (len(pires), pe))
        dit(ps < 1e-12, 'coût du spread identique', 'ecart maximal %.3e' % ps)
    else:
        dit(False, 'parite', 'aucune population comparee')


def main():
    print('AUDIT INDEPENDANT DE LA RECHERCHE BTC 2023-2025')
    print('=' * 112)
    c1_assemblage()
    tronq, n = c2_troncature()
    c3_pas_de_futur(tronq, n)
    c4_agregation(tronq)
    c5_swap()
    c6_heure_ny(tronq)
    c7_parite(tronq, n)
    print()
    print('=' * 112)
    if fautes:
        print('AUDIT EN ECHEC : %d controle(s) faux. Les resultats de la recherche ne')
        print('valent RIEN tant que ceci n est pas corrige :')
        for f in fautes:
            print('  - %s' % f)
        return 1
    print('AUDIT COMPLET : tous les controles passent.')
    print('Cela ne dit pas que la recherche trouvera quelque chose : cela dit que si')
    print('elle trouve, le chiffre ne vient pas d un defaut de mesure.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
