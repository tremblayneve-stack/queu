#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Liste les EA presents dans le profil de graphiques d une installation MT5.

    python tools/profils_ea.py C:\MT5_Demo3 [C:\MT5_Demo2 ...]

POURQUOI CET OUTIL EXISTE

Le 2026.12.01 j ai lance C:\MT5_Demo4 en la croyant inoccupee, sur deux
indices tous les deux faux : aucun processus en cours, et un accounts.dat
present. Son profil contenait CINQ EA (CANAL_FIBO sur or et BTC,
ORB_Fakeout_Quant sur NAS100, NAS100ft et SP500ft), que le lancement a tous
demarres. Aucun degat -- le compte enregistre etait invalide et le terminal n a
jamais pu se connecter -- mais c est de la chance, pas de la methode.

"Aucun processus en cours" ne veut pas dire "inoccupee". On lit le profil AVANT
de lancer.

VALIDATION OBLIGATOIRE

Les noms d EA sont stockes en UTF-16 dans les .chr. Une premiere version de ce
script les cherchait en ASCII et annoncait "aucun EA" pour Demo4 -- un
detecteur qui ne detecte rien rend tous les contr0les verts. Le script se
VALIDE donc sur un cas positif connu : il doit retrouver CANAL_FIBO dans
Demo4. S il ne le retrouve pas, il le dit et sort en erreur.
"""
import glob
import os
import re
import sys

MOTIF = re.compile(r'([A-Za-z_][A-Za-z0-9_ .\-]{2,60})\.ex5')
TEMOIN_INSTALL = r'C:\MT5_Demo4'
TEMOIN_EA = 'CANAL_FIBO'


def ea_du_profil(install):
    """Noms d EA cites dans les fichiers de graphiques, par profil."""
    out = {}
    for f in sorted(glob.glob(os.path.join(install, 'MQL5', 'Profiles', 'Charts', '*', 'chart*.chr'))):
        b = open(f, 'rb').read()
        noms = set()
        # Les chaines sont en UTF-16 little endian ; on tente aussi le latin-1
        # au cas ou un fichier ancien serait reste en ANSI.
        for enc in ('utf-16-le', 'latin-1'):
            try:
                txt = b.decode(enc, errors='ignore')
            except Exception:
                continue
            noms |= {m.strip() for m in MOTIF.findall(txt)}
        profil = os.path.basename(os.path.dirname(f))
        out.setdefault(profil, {})[os.path.basename(f)] = sorted(noms)
    return out


def valide():
    """Le detecteur doit retrouver un EA qu on sait present."""
    r = ea_du_profil(TEMOIN_INSTALL)
    trouve = any(TEMOIN_EA in noms for p in r.values() for noms in p.values())
    print('VALIDATION du detecteur : %s attendu dans %s -> %s'
          % (TEMOIN_EA, TEMOIN_INSTALL, 'TROUVE' if trouve else '*** NON TROUVE ***'))
    return trouve


def main():
    if not valide():
        print('Le detecteur ne detecte pas un cas positif connu : resultats sans valeur.')
        return 1
    cibles = sys.argv[1:] or [r'C:\MT5_Demo2', r'C:\MT5_Demo3', r'C:\MT5_Demo4']
    for inst in cibles:
        print()
        print('=' * 80)
        print(inst)
        print('=' * 80)
        r = ea_du_profil(inst)
        if not r:
            print('  aucun profil de graphiques')
            continue
        total = 0
        for profil in sorted(r):
            avec = {f: n for f, n in r[profil].items() if n}
            if not avec:
                continue
            print('  profil "%s" :' % profil)
            for f in sorted(avec):
                print('    %-16s %s' % (f, ', '.join(avec[f])))
                total += len(avec[f])
        if total == 0:
            print('  aucun EA dans aucun profil')
        else:
            print('  -> %d references d EA. Lancer ce terminal les DEMARRERA.' % total)
    return 0


if __name__ == '__main__':
    sys.exit(main())
