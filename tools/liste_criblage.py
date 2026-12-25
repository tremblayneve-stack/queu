#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Construit la liste des EA a cribler, avec leur instrument et leur timeframe.

    python tools/liste_criblage.py

COMMENT L INSTRUMENT EST DECIDE, PAR ORDRE DE FORCE DE LA PREUVE

1. PREUVE DURE -- les profils de graphiques. Un .chr enregistre le symbole, la
   periode et l EA attache : c est ce sur quoi l utilisateur a REELLEMENT fait
   tourner le robot. 19 EA sont dans ce cas.
2. PREUVE DE NOM -- quand le nom du fichier ne laisse aucun doute (APFG_BTC,
   ConfluenceEA_NAS100, GoldEmaCrossRsi). Marque comme telle, pas melangee
   avec la precedente.
3. AUCUNE PREUVE -- l EA est ECARTE. Le tester sur un symbole devine ne
   mesurerait rien, et un classement rempli de cellules sans sens est pire
   qu un classement court.

UNE SEULE VERSION PAR FAMILLE

Le disque porte ORB_Fakeout_Quant de v2 a v14, cinq Pacman_Straddle, une
douzaine de SAUVE_..._avant_... On garde la version la plus avancee de chaque
famille. Cribler les 126 fichiers reviendrait a tester 18 fois la meme idee et
a multiplier par 18 les chances qu une d elles paraisse bonne par hasard.

DES TEMOINS, VOLONTAIREMENT

Quatre robots du pack "figures de chandeliers" livre avec MetaTrader sont
inclus. Ce sont des exemples generiques qui ne doivent PAS battre le marche. S
ils ressortent en tete du classement, c est mon classement qui est faux, pas
eux qui sont bons -- le meme piege que le signal "achat a 10:00 NY" du banc, et
il m avait deja servi.
"""
import csv
import io
import os
import re
import shutil
import sys
from collections import defaultdict

INV = r'C:\MT5_work\resultats\inventaire_ea.csv'
OU = r'C:\MT5_work\resultats\ou_tournent_les_ea.csv'
SORTIE = r'C:\MT5_work\resultats\criblage_liste.csv'
INSTALL = r'C:\MT5_Demo3'

# Preuve de nom : l instrument est dans le nom du fichier, sans ambiguite.
PAR_NOM = {
    'APFG_BTC': ('BTCUSD', 'M5'),
    'APFG_Aggressive': ('BTCUSD', 'M5'),
    'ConfluenceEA_BTC': ('BTCUSD', 'M15'),
    'ConfluenceEA_NAS100': ('NAS100.s', 'M15'),
    'GoldEmaCrossRsi': ('XAUUSD.s', 'M5'),
    'BtcMaReversion': ('BTCUSD', 'M5'),
    'BtcMeanReversionLR': ('BTCUSD', 'M5'),
    'BtcRetourMoyenne': ('BTCUSD', 'M5'),
    'GRBTC': ('BTCUSD', 'M5'),
    'GRBTC_GoldenRatio_Quant_v2': ('BTCUSD', 'M5'),
    'GRBTC_GoldenRatio_1dollar': ('BTCUSD', 'M5'),
    'BullScalp_BTC_v21': ('BTCUSD', 'M1'),
    'OpenDriveNY': ('XAUUSD.s', 'M5'),
    'VModelBTC': ('BTCUSD', 'M5'),
    'VModelGold': ('XAUUSD.s', 'M5'),
    'VModel22Hardened': ('NAS100.s', 'M5'),
}

# Temoins : generiques, ne doivent pas gagner.
TEMOINS = {
    'BlackCrows WhiteSoldiers RSI': ('XAUUSD.s', 'M15'),
    'BullishBearish Engulfing RSI': ('XAUUSD.s', 'M15'),
    'DarkCloud PiercingLine RSI': ('NAS100.s', 'M15'),
    'HangingMan Hammer RSI': ('BTCUSD', 'M15'),
}

# Ni des strategies, ni testables : outils, gardes, dumps, martingales assumees.
ECARTES = re.compile(
    r'^(VM22_Screen|VM22_SpecDump|VM22_live_verif|PortfolioGuard|DemoBurner|'
    r'GAMBLER_RECUP|TrailingScalper_martburn.*|DegenGridScalper|VModel22_TPfixe|'
    r'VModel22Trail|VModelBTC_Trail|VModelBTC_Cont|ORB_Essai2)$')


def famille(nom):
    n = nom[:-4] if nom.lower().endswith('.mq5') else nom
    n = re.sub(r'^SAUVE_', '', n)
    n = re.sub(r'_avant_.*$', '', n)
    n = re.sub(r'_?(v\d+[a-z]?|V\d+R?)$', '', n)
    n = re.sub(r'_(\d{8}|\d{6})$', '', n)
    return n


def main():
    inv = [x for x in csv.DictReader(io.open(INV, encoding='utf-8'), delimiter=';')
           if x['est_ea'] == 'True' and x['peut_trader'] == 'True']
    ou = {x['ea']: (x['symbole'], x['timeframe'])
          for x in csv.DictReader(io.open(OU, encoding='utf-8'), delimiter=';')}

    # La version la plus avancee de chaque famille.
    fam = defaultdict(list)
    for x in inv:
        fam[famille(x['fichier'])].append(x)
    meilleurs = {k: sorted(v, key=lambda x: (int(x['lignes']), int(x['n_inputs'])))[-1]
                 for k, v in fam.items()}

    lignes, ecartes = [], []
    for f, x in sorted(meilleurs.items()):
        base = x['fichier'][:-4]
        if ECARTES.match(base) or ECARTES.match(f):
            ecartes.append((base, 'outil ou variante deja mesuree'))
            continue
        # 1. preuve dure : le fichier exact, ou n importe quelle version de la famille
        sym = tf = origine = None
        for cle in (base, f):
            if cle in ou and ou[cle][0] != '?' and ou[cle][1] != '?':
                sym, tf = ou[cle]
                origine = 'profil de graphiques'
                break
        if sym is None:
            for autre in fam[f]:
                k = autre['fichier'][:-4]
                if k in ou and ou[k][0] != '?':
                    sym, tf = ou[k]
                    origine = 'profil (autre version de la famille)'
                    break
        if sym is None and base in PAR_NOM:
            sym, tf = PAR_NOM[base]
            origine = 'nom du fichier'
        if sym is None and base in TEMOINS:
            sym, tf = TEMOINS[base]
            origine = 'TEMOIN (ne doit pas gagner)'
        if sym is None:
            ecartes.append((base, 'aucune preuve de son instrument'))
            continue
        lignes.append({'ea': base, 'relatif': '', 'source': x['chemin'],
                       'symbole': sym, 'timeframe': tf, 'origine': origine,
                       'inputs': x['n_inputs'], 'lignes_code': x['lignes']})

    # Copie des sources dans l installation de criblage, a plat sous Crib\.
    dest = os.path.join(INSTALL, 'MQL5', 'Experts', 'Crib')
    os.makedirs(dest, exist_ok=True)
    for r in lignes:
        cible = os.path.join(dest, os.path.basename(r['source']))
        try:
            shutil.copy2(r['source'], cible)
            r['relatif'] = 'Crib\\' + os.path.basename(r['source'])
        except OSError as e:
            r['relatif'] = ''
            print('copie impossible :', r['ea'], e)

    lignes = [r for r in lignes if r['relatif']]
    with open(SORTIE, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['ea', 'relatif', 'symbole', 'timeframe',
                                          'origine', 'inputs', 'lignes_code', 'source'],
                           delimiter=';')
        w.writeheader()
        for r in sorted(lignes, key=lambda r: r['ea']):
            w.writerow(r)

    print('=' * 108)
    print('LISTE DE CRIBLAGE : %d EA' % len(lignes))
    print('=' * 108)
    print('  %-32s %-12s %-6s %6s  %s' % ('EA', 'symbole', 'tf', 'inputs', 'preuve de l instrument'))
    for r in sorted(lignes, key=lambda r: (r['origine'], r['ea'])):
        print('  %-32s %-12s %-6s %6s  %s'
              % (r['ea'][:32], r['symbole'], r['timeframe'], r['inputs'], r['origine']))
    print()
    print('ECARTES : %d' % len(ecartes))
    for n, pq in sorted(ecartes):
        print('  %-40s %s' % (n[:40], pq))
    print()
    print('ecrit dans %s' % SORTIE)
    return 0


if __name__ == '__main__':
    sys.exit(main())
