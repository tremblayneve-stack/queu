#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RECRIBLER LES CINQ EA JAMAIS MESURES : un seul reglage change, et on le prouve.

Cinq EA du criblage n ont pris aucun trade parce que leur plafond de spread,
calibre pour un autre courtier, refusait 100 % des barres avant toute
evaluation de signal (registre, section 16.1). Leur verdict etait donc « non
teste », pas « perdant ».

CE QUE FAIT CE FICHIER. Il part des reglages d ORIGINE de chaque EA -- ceux que
`tools/sets_defaut.py` lit dans le source -- et change **une seule ligne** :
le plafond de spread. Puis il affiche la difference ligne par ligne entre
l ancien et le nouveau fichier de reglages, et **refuse de continuer** si plus
d une ligne a bouge. Sans cette verification, « j ai juste releve le plafond »
est une affirmation, pas un fait : c est precisement le genre de glissement qui
transforme un recriblage en optimisation deguisee.

CE QUE LE NOUVEAU PLAFOND VEUT DIRE, HONNETEMENT. Le spread de ce flux est
quasi constant : 1 694 points sur BTCUSD (5e centile = 95e centile, mesure sur
52 694 barres) et 230 points sur NAS100.s. Il n existe donc AUCUNE valeur de
plafond qui laisse passer le spread normal tout en filtrant quoi que ce soit.
Relever le plafond revient a **retirer le filtre** pour cette fenetre, et c est
la seule facon de voir ce que le signal fait. A garder en tete : en live, un
elargissement brutal du spread passerait desormais sans frein. Sur ce flux la
question ne se pose pas (il ne s elargit pas), mais sur un autre, si.

CE QU IL NE FAUT PAS EN ATTENDRE. Relever un plafond fait **trader plus** un
signal ; ca ne cree aucun avantage. Le registre a deja paye cette lecon avec
les bornes de stop perimees (section 12). Le resultat attendu est un verdict,
pas un gain.
"""
import io
import os
import subprocess
import sys

INSTALL = r'C:\MT5_Demo3'
TESTER = os.path.join(INSTALL, 'MQL5', 'Profiles', 'Tester')
LISTE_ORIGINE = r'C:\MT5_work\resultats\criblage_liste.csv'
LISTE_SORTIE = r'C:\MT5_work\resultats\recrible_liste.csv'

# EA -> (parametre, valeur d origine, nouvelle valeur, pourquoi)
CORRECTIONS = {
    'APFG_Aggressive':     ('InpMaxSpreadPts',    '30',  '2000', 'spread BTC reel 1694 pts'),
    'ConfluenceEA_BTC':    ('InpMaxSpreadPts',    '200', '2000', 'spread BTC reel 1694 pts'),
    'BtcMeanReversionLR':  ('InpMaxSpreadPoints', '300', '0',    'le source dit « 0 = filtre off »'),
    'ConfluenceEA_NAS100': ('InpMaxSpreadPts',    '60',  '400',  'spread NAS100.s reel 230 pts'),
    'APEX_Donchian_v1':    ('InpMaxSpreadATR',    '0.15', '2.0', 'spread / ATR mesure a 0,18 en M5, plus haut en M1'),
}


def regenere():
    """Reecrit les .set depuis les defauts compiles dans chaque source."""
    r = subprocess.run([sys.executable,
                        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sets_defaut.py'),
                        '--liste', LISTE_ORIGINE, '--install', INSTALL],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout); print(r.stderr)
        return False
    return True


def corrige(ea):
    """Change la seule ligne du plafond et rend la liste des lignes modifiees."""
    param, attendu, neuf, _ = CORRECTIONS[ea]
    chemin = os.path.join(TESTER, 'CRIB_%s.set' % ea)
    if not os.path.exists(chemin):
        return None, ['fichier de reglages absent : %s' % chemin]
    avant = io.open(chemin, encoding='utf-8', errors='replace').read().splitlines()
    apres, vus, fautes = [], 0, []
    for ligne in avant:
        if ligne.split('=')[0].strip() == param:
            vus += 1
            val = ligne.split('=', 1)[1].strip()
            if float(val) != float(attendu):
                fautes.append('%s valait %s, on attendait %s : le source a change'
                              % (param, val, attendu))
            apres.append('%s=%s' % (param, neuf))
        else:
            apres.append(ligne)
    if vus != 1:
        fautes.append('%s trouve %d fois dans le .set (il en faut 1)' % (param, vus))
    bouges = [(a, b) for a, b in zip(avant, apres) if a != b]
    if len(bouges) != 1:
        fautes.append('%d lignes ont bouge (il en faut exactement 1)' % len(bouges))
    if fautes:
        return None, fautes
    io.open(chemin, 'w', encoding='utf-8', newline='\r\n').write('\n'.join(apres) + '\n')
    return bouges[0], []


def main():
    print('RECRIBLAGE DES CINQ EA JAMAIS MESURES')
    print('=' * 100)
    print('Un seul reglage change par EA. La difference est affichee et verifiee.')
    print()
    if not regenere():
        print('ABANDON : impossible de regenerer les reglages d origine.')
        return 1

    lignes_csv, fautes_totales = [], 0
    rows = {}
    with io.open(LISTE_ORIGINE, encoding='utf-8') as f:
        import csv
        for r in csv.DictReader(f, delimiter=';'):
            rows[r['ea']] = r

    print('  %-22s %-20s %-22s %s' % ('EA', 'parametre', 'avant  ->  apres', 'pourquoi'))
    print('  ' + '-' * 96)
    for ea, (param, av, ap, pourquoi) in CORRECTIONS.items():
        bouge, fautes = corrige(ea)
        if fautes:
            fautes_totales += 1
            print('  %-22s REFUSE' % ea)
            for x in fautes:
                print('      %s' % x)
            continue
        a, b = bouge
        print('  %-22s %-20s %-22s %s' % (ea, param, '%s  ->  %s' % (a.split('=')[1], b.split('=')[1]), pourquoi))
        r = rows[ea]
        lignes_csv.append('%s;%s;%s;%s' % (r['ea'], r['relatif'], r['symbole'], r['timeframe']))

    if fautes_totales:
        print()
        print('%d EA refuses : on n ecrit PAS la liste et on ne lance rien.' % fautes_totales)
        return 1

    io.open(LISTE_SORTIE, 'w', encoding='utf-8', newline='\n').write(
        'ea;relatif;symbole;timeframe\n' + '\n'.join(lignes_csv) + '\n')
    print()
    print('  Verifie : exactement une ligne modifiee par EA, et la valeur d origine')
    print('  etait bien celle attendue. Liste de passes ecrite dans %s' % LISTE_SORTIE)
    print()
    print('  Lancer ensuite :')
    print('    tools\\criblage.ps1 -Liste %s -Sortie C:\\MT5_work\\resultats\\recrible' % LISTE_SORTIE)
    return 0


if __name__ == '__main__':
    sys.exit(main())
