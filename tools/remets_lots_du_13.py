#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Remet dans chart01.chr l echelle de lots du 13 decembre, prouvee par les lots
   reellement passes ce jour-la : 0.05 / 0.15 / 0.25 / 0.35 / 0.45 / 0.55.

   A LANCER SEULEMENT QUAND MT5 EST FERME : MetaTrader ecrit ses .chr depuis sa
   MEMOIRE a la fermeture, donc une modification faite pendant qu il tourne est
   ecrasee. C est exactement ce qui a fait perdre les reglages du 13.
"""
import datetime
import os
import shutil
import subprocess
import sys

CHART = r'C:\MT5_Demo2\MQL5\Profiles\Charts\Default\chart01.chr'
VOULU = {'InpLotBase': '0.05', 'InpLotIncrement': '0.1', 'InpLotMult': '1.0'}


def mt5_ouvert():
    try:
        o = subprocess.run(
            ['powershell', '-NoProfile', '-Command',
             "if (Get-Process terminal64 -EA SilentlyContinue | "
             "Where-Object { $_.Path -like 'C:\\MT5_Demo2\\*' }) { 'oui' } else { 'non' }"],
            capture_output=True, text=True, timeout=60)
        return 'oui' in o.stdout
    except Exception:
        return True   # dans le doute, on refuse


def main():
    if mt5_ouvert():
        print('  REFUS : MT5 du 399 est encore ouvert. Il ecraserait la correction')
        print('  a sa fermeture. Ferme-le, puis relance ce script.')
        return 1

    h = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    garde = '%s.avant_lots13_%s' % (CHART, h)
    shutil.copy2(CHART, garde)
    print('  garde : %s' % os.path.basename(garde))

    raw = open(CHART, 'rb').read()
    enc = 'utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8'
    L = raw.decode(enc, errors='replace').replace('\r\n', '\n').split('\n')

    avant, out, vus = {}, [], set()
    for x in L:
        k = x.split('=')[0] if '=' in x else None
        if k in VOULU:
            avant[k] = x.split('=', 1)[1]
            out.append('%s=%s' % (k, VOULU[k]))
            vus.add(k)
        else:
            out.append(x)

    manque = [k for k in VOULU if k not in vus]
    if manque:
        print('  ATTENTION : cle(s) absente(s) du fichier : %s' % ', '.join(manque))
        print('  Le robot prendrait son defaut compile. On les ajoute.')
        for k in manque:
            out.append('%s=%s' % (k, VOULU[k]))

    open(CHART, 'wb').write('\r\n'.join(out).encode(enc.replace('utf-16', 'utf-16-le')
                                                    if enc == 'utf-16' else enc))
    if enc == 'utf-16':
        # reecrire avec la marque d ordre des octets, comme MT5 l ecrit
        d = '\r\n'.join(out)
        open(CHART, 'wb').write(b'\xff\xfe' + d.encode('utf-16-le'))

    print()
    print('  %-20s %-10s -> %s' % ('cle', 'avant', 'apres'))
    print('  ' + '-' * 42)
    for k in ('InpLotBase', 'InpLotIncrement', 'InpLotMult'):
        print('  %-20s %-10s -> %s' % (k, avant.get(k, 'ABSENTE'), VOULU[k]))
    print()
    ech = [0.05 + 0.1 * i for i in range(6)]
    print('  echelle : %s   total %.2f BTC'
          % (', '.join('%.2f' % x for x in ech), sum(ech)))
    print('  (la martingale faisait 20.05 BTC, soit 11 fois plus)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
