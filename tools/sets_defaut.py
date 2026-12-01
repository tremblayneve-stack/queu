#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Genere, pour chaque EA a cribler, un .set tire de SES valeurs par defaut.

    python tools/sets_defaut.py --liste <csv> --install C:\\MT5_Demo3

LE PIEGE QUI REND CE SCRIPT INDISPENSABLE

Un `[Tester]` sans `ExpertParameters` ne fait PAS tourner l EA avec les valeurs
par defaut de son code : MetaTrader reutilise les derniers reglages memorises
pour cet expert dans son testeur. Verifie le 2026.12.01 sur VModel22Hardened,
dont le defaut `InpTradeEnabled = false` interdit tout ordre -- et qui a pourtant
passe 302 operations dans la passe. Sans .set explicite, on ne sait pas avec
quoi chaque robot a tourne, et le classement ne compare rien.

On ecrit donc un .set par EA, lu dans son source.

LE SECOND PIEGE : LES INTERRUPTEURS DE TRADING

Certains EA naissent en mode "signaux seulement" (InpTradeEnabled = false chez
VModel). Les cribler ainsi donnerait zero trade et un classement vide. Le script
repere les entrees booleennes dont le NOM designe un interrupteur de trading et
les force a true -- en les listant, pour que ce ne soit pas une modification
silencieuse. Les regles de risque, elles, ne sont jamais touchees.
"""
import argparse
import csv
import io
import os
import re
import sys

# Un interrupteur de trading : le nom le dit, et le defaut est false.
RE_INTERRUPTEUR = re.compile(
    r'^Inp(?:TradeEnabled|Trading|EnableTrading|AllowTrade|AllowTrading|LiveTrading|'
    r'TradeOn|ActiveTrading|EnvoiOrdres)$|^(?:TradeEnabled|EnableTrading|AllowTrading)$',
    re.I)

RE_INPUT = re.compile(r'^\s*(?:input|sinput)\s+(\w[\w:<> ]*?)\s+(\w+)\s*=\s*([^;]+);', re.M)


def enums_du_source(src):
    """Les noms d enumeration vers leur valeur : un .set veut des nombres."""
    table = {'PERIOD_CURRENT': '0', 'PERIOD_M1': '1', 'PERIOD_M2': '2', 'PERIOD_M3': '3',
             'PERIOD_M5': '5', 'PERIOD_M10': '10', 'PERIOD_M15': '15', 'PERIOD_M30': '30',
             'PERIOD_H1': '16385', 'PERIOD_H2': '16386', 'PERIOD_H4': '16388',
             'PERIOD_D1': '16408', 'PERIOD_W1': '32769', 'PERIOD_MN1': '49153',
             'MODE_SMA': '0', 'MODE_EMA': '1', 'MODE_SMMA': '2', 'MODE_LWMA': '3',
             'PRICE_CLOSE': '0', 'PRICE_OPEN': '1', 'PRICE_HIGH': '2', 'PRICE_LOW': '3',
             'PRICE_MEDIAN': '4', 'PRICE_TYPICAL': '5', 'PRICE_WEIGHTED': '6',
             'clrNONE': '-1'}
    for bloc in re.finditer(r'enum\s+\w+\s*\{(.*?)\};', src, re.S):
        val = 0
        for ligne in bloc.group(1).splitlines():
            m = re.match(r'\s*(\w+)\s*(?:=\s*(-?\d+))?\s*,?', ligne)
            if not m or not m.group(1):
                continue
            if m.group(2) is not None:
                val = int(m.group(2))
            table[m.group(1)] = str(val)
            val += 1
    return table


def fabrique(chemin_source, chemin_set):
    src = io.open(chemin_source, encoding='latin-1').read()
    enums = enums_du_source(src)
    lignes, forces = [], []
    for typ, nom, val in RE_INPUT.findall(src):
        v = val.strip()
        if v.startswith('"'):
            v = v[1:-1]
        v = enums.get(v, v)
        # Une expression (calcul, appel) n est pas une valeur : on la laisse au
        # defaut du code en n ecrivant pas la ligne, plutot que d ecrire faux.
        if re.search(r'[()+\-*/]', v) and not re.match(r'^-?[\d.]+$', v):
            continue
        if RE_INTERRUPTEUR.match(nom) and v.lower() == 'false':
            v = 'true'
            forces.append(nom)
        lignes.append('%s=%s' % (nom, v))
    if not lignes:
        return None, []
    octets = ('\r\n'.join(lignes) + '\r\n').encode('latin-1', errors='replace')
    with open(chemin_set, 'wb') as f:
        f.write(octets)
    relu = open(chemin_set, 'rb').read()
    assert relu.count(b'\r') == relu.count(b'\n') == len(lignes), chemin_set
    return len(lignes), forces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--liste', default=r'C:\MT5_work\resultats\criblage_liste.csv')
    ap.add_argument('--install', default=r'C:\MT5_Demo3')
    a = ap.parse_args()

    dest = os.path.join(a.install, 'MQL5', 'Profiles', 'Tester')
    os.makedirs(dest, exist_ok=True)
    print('%-34s %7s  %s' % ('EA', 'reglages', 'interrupteurs forces a true'))
    print('-' * 100)
    ok = 0
    with io.open(a.liste, encoding='utf-8') as f:
        for r in csv.DictReader(f, delimiter=';'):
            src = os.path.join(a.install, 'MQL5', 'Experts', r['relatif'])
            if not os.path.exists(src):
                print('%-34s %7s  SOURCE ABSENT' % (r['ea'], '-'))
                continue
            n, forces = fabrique(src, os.path.join(dest, 'CRIB_%s.set' % r['ea']))
            if n is None:
                print('%-34s %7s  AUCUNE ENTREE -- rien a ecrire' % (r['ea'], '0'))
                continue
            ok += 1
            print('%-34s %7d  %s' % (r['ea'], n, ', '.join(forces) if forces else '-'))
    print('-' * 100)
    print('%d fichiers de reglages ecrits dans %s' % (ok, dest))
    return 0


if __name__ == '__main__':
    sys.exit(main())
