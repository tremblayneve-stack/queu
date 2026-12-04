#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inventaire des Expert Advisors reellement presents sur la machine.

    python tools/inventaire_ea.py [--csv sortie.csv]

POURQUOI UN INVENTAIRE AVANT TOUT CRIBLAGE

La machine porte 3 022 fichiers .mq5, mais chaque installation MetaTrader est
livree avec les memes ~150 exemples : les compter tous donnerait un inventaire
faux de deux ordres de grandeur. On deduplique donc par EMPREINTE DE CONTENU,
et on ecarte :
  - les fichiers livres par MetaQuotes (Examples, Include, Indicators partages) ;
  - ce qui n'est pas un EA : un indicateur declare OnCalculate, un script
    OnStart ; seul un EA declare OnTick ;
  - les doublons exacts, en gardant un seul chemin et en comptant les copies.

CE QUE LE SCRIPT EXTRAIT DE CHAQUE EA, ET POURQUOI

  symboles cites   : un EA qui teste StringFind(_Symbol, "BTC") dit sur quoi il
                     est cense tourner. Le backtester sur autre chose ne
                     mesurerait rien.
  timeframe citee  : meme raison, via PERIOD_* ou _Period.
  nb d entrees     : le nombre de parametres reglables donne la surface d
                     ajustement -- donc le risque de surajustement a
                     l optimisation.
  OnTester         : un EA qui definit son propre critere d optimisation a ete
                     optimise au moins une fois par son auteur.
  trading en dur   : la presence de OrderSend / CTrade dit s il peut trader.

Rien ici n est une mesure de performance : c est un recensement. Il sert a
decider QUOI tester, et sur quoi.
"""
import argparse
import csv
import hashlib
import os
import re
import sys
from collections import defaultdict

RACINES = [r'C:\MT5_Demo', r'C:\MT5_Demo2', r'C:\MT5_Demo3', r'C:\MT5_Demo4',
           r'C:\MT5_Demo5', r'C:\MT5_Demo6', r'C:\MT5_Demo7', r'C:\MT5_Demo8',
           r'C:\MT5_Demo9', r'C:\MT5_Demo10', r'C:\MT5_Demo11', r'C:\MT5_Demo12',
           r'C:\MT5_Demo13', r'C:\MT5_Demo14', r'C:\MT5_Demo15', r'C:\MT5_Demo16',
           r'C:\MT5_Demo102', r'C:\MT5_Demo112', r'C:\MT5_Demo122', r'C:\MT5_Demo132',
           r'C:\MT5_MambaFX', r'C:\MT5_work', r'C:\MT5_BRM']

# Dossiers livres par MetaQuotes : ce ne sont pas les robots de l utilisateur.
EXCLUS = ('\\include\\', '\\examples\\', '\\indicators\\', '\\libraries\\',
          '\\services\\', '\\shared projects\\', '\\logs\\')

RE_SYM = re.compile(r'"([A-Z]{3,10}(?:\.[a-z])?)"')
SYM_PLAUSIBLES = re.compile(r'^(?:BTC|XBT|ETH|XAU|XAG|NAS|US|SPX|SP|DJ|UK|GER|DE|EUR|GBP|USD|JPY|AUD|CAD|CHF|NZD|WTI|OIL)')


def empreinte(chemin):
    h = hashlib.sha256()
    with open(chemin, 'rb') as f:
        for bloc in iter(lambda: f.read(65536), b''):
            h.update(bloc)
    return h.hexdigest()


def analyse(src):
    """Ce que le source dit de lui-meme."""
    inputs = re.findall(r'^\s*(?:input|sinput)\s+\w+\s+(\w+)', src, re.M)
    syms = sorted({s for s in RE_SYM.findall(src) if SYM_PLAUSIBLES.match(s)})
    tfs = sorted(set(re.findall(r'\bPERIOD_(M1|M2|M3|M5|M10|M15|M30|H1|H2|H4|D1|W1|MN1)\b', src)))
    ver = re.search(r'#property\s+version\s+"([^"]+)"', src)
    desc = re.search(r'#property\s+description\s+"([^"]+)"', src)
    return {
        'est_ea': bool(re.search(r'\bvoid\s+OnTick\s*\(', src)),
        'est_indicateur': bool(re.search(r'\bint\s+OnCalculate\s*\(', src)),
        'est_script': bool(re.search(r'\bvoid\s+OnStart\s*\(', src)),
        'n_inputs': len(inputs),
        'symboles': ','.join(syms[:6]),
        'timeframes': ','.join(tfs[:6]),
        'a_ontester': bool(re.search(r'\bdouble\s+OnTester\s*\(', src)),
        'peut_trader': bool(re.search(r'\b(?:OrderSend|CTrade|PositionOpen|\.Buy\s*\(|\.Sell\s*\()', src)),
        'version': ver.group(1) if ver else '',
        'description': (desc.group(1)[:70] if desc else ''),
        'lignes': src.count('\n') + 1,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', default=r'C:\MT5_work\resultats\inventaire_ea.csv')
    a = ap.parse_args()

    par_hash = defaultdict(list)
    total = 0
    for racine in RACINES:
        if not os.path.isdir(racine):
            continue
        for dossier, _, fichiers in os.walk(racine):
            bas = dossier.lower() + '\\'
            if any(x in bas for x in EXCLUS):
                continue
            for f in fichiers:
                if not f.lower().endswith('.mq5'):
                    continue
                total += 1
                p = os.path.join(dossier, f)
                try:
                    par_hash[empreinte(p)].append(p)
                except OSError:
                    pass

    print('=' * 112)
    print('INVENTAIRE DES EXPERT ADVISORS')
    print('=' * 112)
    print('  fichiers .mq5 hors dossiers MetaQuotes : %d' % total)
    print('  contenus DISTINCTS : %d' % len(par_hash))

    lignes = []
    for h, chemins in par_hash.items():
        p = sorted(chemins, key=len)[0]
        try:
            src = open(p, encoding='latin-1').read()
        except OSError:
            continue
        info = analyse(src)
        info['fichier'] = os.path.basename(p)
        info['chemin'] = p
        info['copies'] = len(chemins)
        info['hash'] = h[:12]
        lignes.append(info)

    ea = [x for x in lignes if x['est_ea'] and x['peut_trader']]
    ea_sans_trade = [x for x in lignes if x['est_ea'] and not x['peut_trader']]
    autres = [x for x in lignes if not x['est_ea']]
    print('  dont EA capables de trader (OnTick + envoi d ordre) : %d' % len(ea))
    print('  EA sans code d envoi d ordre (signaux seuls)        : %d' % len(ea_sans_trade))
    print('  indicateurs / scripts / autres                      : %d' % len(autres))

    print()
    print('=' * 112)
    print('LES %d EA A CRIBLER' % len(ea))
    print('=' * 112)
    print('  %-34s %5s %6s %5s %-16s %-12s %s'
          % ('fichier', 'lig.', 'input', 'cop.', 'symboles cites', 'timeframes', 'version'))
    for x in sorted(ea, key=lambda x: -x['n_inputs']):
        print('  %-34s %5d %6d %5d %-16s %-12s %s'
              % (x['fichier'][:34], x['lignes'], x['n_inputs'], x['copies'],
                 x['symboles'][:16], x['timeframes'][:12], x['version']))

    if autres:
        print()
        print('  Ecartes (ni EA, ni capables de trader) : %s'
              % ', '.join(sorted(x['fichier'] for x in autres)[:14]))

    os.makedirs(os.path.dirname(a.csv), exist_ok=True)
    champs = ['fichier', 'chemin', 'lignes', 'n_inputs', 'copies', 'symboles',
              'timeframes', 'version', 'description', 'a_ontester', 'peut_trader',
              'est_ea', 'est_indicateur', 'est_script', 'hash']
    with open(a.csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=';', extrasaction='ignore')
        w.writeheader()
        for x in sorted(lignes, key=lambda x: x['fichier']):
            w.writerow(x)
    print()
    print('  inventaire complet ecrit dans %s' % a.csv)
    return 0


if __name__ == '__main__':
    sys.exit(main())
