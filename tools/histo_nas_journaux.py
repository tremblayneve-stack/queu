#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L HISTORIQUE DU NAS RECONSTRUIT PAR LES JOURNAUX DU TERMINAL.

LECTURE SEULE : ce programme ne fait qu ouvrir des .log en lecture.

Six des huit colonnes demandees se lisent dans le journal. Les deux autres n y
sont NULLE PART :
  - le profit en dollars : le journal du terminal ne l imprime jamais ;
  - le numero magique    : le journal ne le porte pas non plus.
Le magique est donc etabli autrement : le journal des Experts montre que SEUL
FvgLiquidityEngine tourne sur NAS100.s, et chart02.chr donne InpMagic=20261210.
C est une deduction, pas une lecture -- elle est dite comme telle.
"""
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

SYM = 'NAS100.s'
LOGS = r'C:\MT5_Demo2\logs'
DEBUT = '2026.12.11'

RE_OUV = re.compile(r"market (buy|sell) ([\d.]+) " + re.escape(SYM) + r"(?: sl: ([\d.]+))?(?: tp: ([\d.]+))?\s*$")
RE_CLO = re.compile(r"market (?:buy|sell) ([\d.]+) " + re.escape(SYM) + r", close #(\d+)")
RE_DEAL = re.compile(r"deal #(\d+) (buy|sell) ([\d.]+) " + re.escape(SYM) + r" at ([\d.]+) done \(based on order #(\d+)\)")


def lignes():
    """(date, heure, texte) de tous les journaux de la fenetre, dans l ordre"""
    for p in sorted(glob.glob(os.path.join(LOGS, '2026*.log'))):
        jour = os.path.basename(p)[:8]
        d = '%s.%s.%s' % (jour[:4], jour[4:6], jour[6:8])
        if d < DEBUT:
            continue
        try:
            t = open(p, encoding='utf-16-le', errors='replace').read().replace('\r', '')
        except Exception:
            continue
        for l in t.split('\n'):
            c = l.split('\t')
            if len(c) < 5 or SYM not in c[-1]:
                continue
            yield d, c[2][:8], c[-1]


def main():
    ouv = {}          # position -> dict
    attente = None    # la derniere demande vue, en attente de son deal
    clotures = []     # (position, date, heure, prix, volume)
    sautes = 0

    for d, h, txt in lignes():
        if txt.startswith('accepted') or ' -> ' in txt or 'failed' in txt.lower():
            continue

        m = RE_CLO.search(txt)
        if m and 'deal #' not in txt:
            attente = ('out', int(m.group(2)))
            continue
        m = RE_OUV.search(txt)
        if m and 'deal #' not in txt and 'close #' not in txt:
            attente = ('in', m.group(1), float(m.group(2)),
                       float(m.group(3)) if m.group(3) else 0.0)
            continue

        m = RE_DEAL.search(txt)
        if not m:
            continue
        _, sens, vol, px, ordre = m.groups()
        vol, px, ordre = float(vol), float(px), int(ordre)

        if attente and attente[0] == 'in':
            ouv[ordre] = dict(d=d, h=h, sens='achat' if sens == 'buy' else 'vente',
                              lot=vol, px=px, sl=attente[3])
        elif attente and attente[0] == 'out':
            clotures.append((attente[1], d, h, px, vol))
        else:
            sautes += 1
        attente = None

    # --- une ligne par position fermee ---
    rows = []
    sans_ouv = 0
    for pos in sorted({c[0] for c in clotures}):
        parts = [c for c in clotures if c[0] == pos]
        o = ouv.get(pos)
        if not o:
            sans_ouv += 1
            continue
        vtot = sum(p[4] for p in parts)
        pxm = sum(p[3] * p[4] for p in parts) / vtot if vtot else 0.0
        der = max(parts, key=lambda p: (p[1], p[2]))
        rows.append(dict(ouv='%s %s' % (o['d'], o['h']), fer='%s %s' % (der[1], der[2]),
                         sens=o['sens'], lot=o['lot'], pxin=o['px'], sl=o['sl'],
                         pxout=pxm, n=len(parts)))
    rows.sort(key=lambda r: r['ouv'])

    print('  === CE QUE LES JOURNAUX PROUVENT ===')
    print()
    print('  positions ouvertes vues        : %d' % len(ouv))
    print('  lignes de cloture vues         : %d' % len(clotures))
    print('  positions FERMEES reconstruites: %d' % len(rows))
    print('  fermetures sans ouverture (ouvertes avant le 11) : %d' % sans_ouv)
    print('  deals non rattaches a une demande : %d' % sautes)
    print('  dont sorties en plusieurs fois  : %d' % sum(1 for r in rows if r['n'] > 1))
    print('  encore ouvertes a la fin        : %d' % (len(ouv) - len(rows)))
    print()
    print('  --- les huit premieres lignes ---')
    print('  %-19s %-19s %-6s %5s %9s %9s %9s' %
          ('ouverture', 'fermeture', 'sens', 'lot', 'entree', 'stop', 'sortie'))
    for r in rows[:8]:
        print('  %-19s %-19s %-6s %5.2f %9.2f %9.2f %9.2f%s' %
              (r['ouv'], r['fer'], r['sens'], r['lot'], r['pxin'], r['sl'], r['pxout'],
               '   (%d sorties)' % r['n'] if r['n'] > 1 else ''))
    print()
    stops = sum(1 for r in rows if r['sl'] == 0.0)
    print('  positions SANS stop initial dans le journal : %d sur %d' % (stops, len(rows)))
    return rows


if __name__ == '__main__':
    main()
