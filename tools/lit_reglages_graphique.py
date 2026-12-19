#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LES REGLAGES REELLEMENT UTILISES, lus dans le graphique et non dans le code.

Pourquoi ce fichier existe. Le criblage de la section 13 a tourne AUX VALEURS
PAR DEFAUT, lues dans le source de chaque EA par `tools/sets_defaut.py`. C etait
un choix defendable contre le surajustement -- mais il mesure le mauvais objet
quand l utilisateur a lui-meme regle son robot : on juge alors un EA que
personne ne fait tourner.

Or MT5 enregistre les valeurs des `input` **dans le fichier de graphique**
(`MQL5/Profiles/Charts/<profil>/chartNN.chr`), dans le bloc `<expert>`. Ce sont
donc les vrais reglages, horodates, et on peut les lire sans rien supposer.

Ce script rend, pour chaque graphique portant un EA :
  - le symbole, la periode et le nom de l EA ;
  - chaque reglage enregistre, confronte au defaut du source ;
  - la liste des reglages QUI DIFFERENT, qui est la seule chose a reprendre.
"""
import glob
import io
import os
import re
import sys
import time

PERIODES = {1: 'M1', 5: 'M5', 15: 'M15', 30: 'M30', 60: 'H1', 240: 'H4',
            1440: 'D1', 10080: 'W1', 43200: 'MN1', 16385: 'H1', 16388: 'H4',
            16408: 'D1', 32769: 'W1', 49153: 'MN1'}


def lire_texte(p):
    """Lit un fichier MT5 : un .chr est en UTF-16, un .mq5 souvent en UTF-8.

    DEFAUT CORRIGE le 2026-12-03 : l ancienne version lisait d abord en
    UTF-16-LE et ne basculait en UTF-8 que si le resultat contenait beaucoup
    d octets nuls. Or un .mq5 en UTF-8 lu comme de l UTF-16 n en produit
    presque aucun : il passait donc pour du texte valide, et le source
    apparaissait comme n ayant AUCUN parametre -- ce qui faisait refuser la
    comparaison. On regarde maintenant la marque d octets, qui ne ment pas.
    """
    brut = io.open(p, 'rb').read()
    if brut[:3] == b'\xef\xbb\xbf':
        return brut[3:].decode('utf-8', 'replace')
    if brut[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return brut.decode('utf-16', 'replace')
    try:
        return brut.decode('utf-8')
    except UnicodeDecodeError:
        if brut.count(b'\x00') > len(brut) / 4:
            return brut.decode('utf-16-le', 'replace')
        return brut.decode('latin-1', 'replace')


def defauts_du_source(racine, nom_ea):
    """{input: valeur} tels qu ils sont ecrits dans le .mq5, s il est trouvable."""
    for motif in (os.path.join(racine, 'MQL5', 'Experts', '**', nom_ea + '.mq5'),
                  os.path.join(r'C:\MT5_work\queu\MQL5', 'Experts', '**', nom_ea + '.mq5'),
                  os.path.join(r'C:\MT5_Demo3\MQL5\Experts\Crib', nom_ea + '.mq5')):
        for p in glob.glob(motif, recursive=True):
            s = lire_texte(p)
            out = {}
            for m in re.finditer(r'^\s*input\s+\w+\s+(\w+)\s*=\s*([^;]+);', s, re.M):
                out[m.group(1)] = m.group(2).strip()
            if out:
                return out, p
    return {}, None


def reglages_du_graphique(txt):
    """{input: valeur} du bloc <expert> ... <inputs> du .chr."""
    m = re.search(r'<expert>(.*?)</expert>', txt, re.S)
    if not m:
        return None, {}
    bloc = m.group(1)
    nm = re.search(r'^name=(.+)$', bloc, re.M)
    nom = nm.group(1).strip() if nm else None
    mi = re.search(r'<inputs>(.*?)</inputs>', bloc, re.S)
    vals = {}
    if mi:
        for ligne in mi.group(1).splitlines():
            ligne = ligne.strip()
            if '=' in ligne and not ligne.startswith('<'):
                k, v = ligne.split('=', 1)
                vals[k.strip()] = v.strip()
    return nom, vals


def normalise(v):
    v = str(v).strip().strip('"')
    if v.lower() in ('true', 'false'):
        return v.lower()
    try:
        return '%.10g' % float(v)
    except ValueError:
        return v


def main():
    racine = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_Demo2'
    print('REGLAGES ENREGISTRES DANS LES GRAPHIQUES DE %s' % racine)
    print('=' * 112)
    trouve = False
    for d in sorted(glob.glob(os.path.join(racine, 'MQL5', 'Profiles', 'Charts', '*'))):
        for f in sorted(glob.glob(os.path.join(d, '*.chr'))):
            txt = lire_texte(f)
            nom, vals = reglages_du_graphique(txt)
            if not nom:
                continue
            trouve = True
            sym = re.search(r'^symbol=(.+)$', txt, re.M)
            per = re.search(r'^period=(\d+)$', txt, re.M)
            p = int(per.group(1)) if per else None
            print()
            print('  %s / %s   %s %s   EA : %s'
                  % (os.path.basename(d), os.path.basename(f),
                     sym.group(1).strip() if sym else '?',
                     PERIODES.get(p, str(p)), nom))
            print('  enregistre le %s, %d reglage(s) dans le graphique'
                  % (time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(f))), len(vals)))
            dft, src = defauts_du_source(racine, nom)
            if not dft:
                print('    source introuvable : impossible de comparer aux defauts.')
                for k in sorted(vals):
                    print('      %-26s %s' % (k, vals[k]))
                continue
            print('    source compare : %s' % src)
            diff = [(k, dft.get(k), vals[k]) for k in sorted(vals)
                    if k in dft and normalise(dft[k]) != normalise(vals[k])]
            inconnus = [k for k in sorted(vals) if k not in dft]
            if diff:
                print('    *** %d REGLAGE(S) MODIFIE(S) PAR RAPPORT AU DEFAUT ***' % len(diff))
                print('      %-28s %-22s %s' % ('reglage', 'defaut du code', 'TA VALEUR'))
                for k, a, b in diff:
                    print('      %-28s %-22s %s' % (k, a, b))
            else:
                print('    aucun reglage ne differe du defaut du code.')
            if inconnus:
                print('    %d reglage(s) presents dans le graphique mais pas dans ce source '
                      '(version differente ?) : %s' % (len(inconnus), ', '.join(inconnus[:8])))
    if not trouve:
        print('  aucun graphique avec EA attache.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
