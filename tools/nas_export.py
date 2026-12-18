#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L HISTORIQUE DES TRADES FERMES DU NAS, EN LECTURE SEULE.

Source 1 : le CSV que le robot ecrit lui-meme,
  Common\\Files\\FVGLE_NAS100.s_trades.csv
Il porte sept des huit colonnes demandees, et son profit vient de
  DEAL_PROFIT + DEAL_COMMISSION + DEAL_SWAP + DEAL_FEE
sommes sur les deals de la position (FvgLiquidityEngine.mq5, lignes 1706-1712) :
ce sont les chiffres du COURTIER, pas une estimation.

Source 2 : les journaux du terminal, pour la huitieme colonne -- le prix de
sortie -- que le CSV du robot ne porte pas.

La taille de contrat de NAS100.s est mesuree, pas supposee : sur les trades ou
le journal donne le prix de sortie ET ou la position est sortie en une seule
fois, profit / ((sortie - entree) * lot) vaut 0.99999 et 1.00001. Donc 1 lot =
1 $ par point d indice.
"""
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CSV = r'C:/Users/pc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/FVGLE_NAS100.s_trades.csv'
LOGS = r'C:/MT5_Demo2/logs'
DEBUT = '2026.12.11'
CS = 1.0

RE_C = re.compile(r"close #(\d+) (?:buy|sell) [\d.]+ NAS100\.s")
RE_D = re.compile(r"deal #\d+ (?:buy|sell) ([\d.]+) NAS100\.s at ([\d.]+) done")


def trades():
    out = []
    t = open(CSV, encoding='utf-8', errors='replace').read().replace('\r', '')
    for i, l in enumerate(t.split('\n')):
        if i == 0 or not l.strip():
            continue
        c = l.split(';')
        if len(c) < 18 or c[0][:10] < DEBUT:
            continue
        out.append(dict(ouv=c[0], fer=c[1], sens=c[2], entree=float(c[6]), sl=float(c[7]),
                        lot=float(c[9]), pal=c[11], profit=float(c[14]), r=float(c[15]),
                        sortie=c[16], tk=c[17]))
    return out


def sorties_journal():
    """ticket -> [(prix, volume), ...] des fermetures demandees par le robot"""
    d = {}
    att = None
    for p in sorted(glob.glob(os.path.join(LOGS, '2026*.log'))):
        if os.path.basename(p)[:8] < '20261209':
            continue
        txt = open(p, 'rb').read().decode('utf-16-le', 'replace').replace('\r', '')
        for l in txt.split('\n'):
            c = l.split('\t')
            if len(c) < 5 or 'NAS100' not in c[-1]:
                continue
            x = c[-1]
            if x.startswith('accepted') or ' -> ' in x:
                continue
            m = RE_C.search(x)
            if m and 'deal #' not in x:
                att = m.group(1)
                continue
            m = RE_D.search(x)
            if m and att:
                d.setdefault(att, []).append((float(m.group(2)), float(m.group(1))))
                att = None
            elif m:
                att = None
    return d


def main():
    rows = trades()
    jr = sorties_journal()

    cas = {'journal complet': 0, 'journal + reste deduit': 0, 'entierement deduit': 0}
    ecarts = []
    out = []

    for r in rows:
        parts = jr.get(r['tk'], [])
        vlog = sum(v for _, v in parts)
        somme = sum(px * v for px, v in parts)
        dirn = 1.0 if r['sens'] == 'ACHAT' else -1.0

        if parts and abs(vlog - r['lot']) < 0.005:
            # tout est dans le journal : on MESURE, et on verifie contre le profit
            px = somme / vlog
            attendu = (px - r['entree']) * dirn * r['lot'] * CS
            ecarts.append(abs(attendu - r['profit']))
            cas['journal complet'] += 1
        elif parts:
            # une partie dans le journal, le reste ferme au stop par le courtier
            reste = r['lot'] - vlog
            pr = r['entree'] + (r['profit'] / CS - somme_dir(parts, r['entree'], dirn)) / (dirn * reste)
            px = (somme + pr * reste) / r['lot']
            cas['journal + reste deduit'] += 1
        else:
            # sortie au stop, en une seule fois : exact
            px = r['entree'] + r['profit'] / (dirn * r['lot'] * CS)
            cas['entierement deduit'] += 1

        out.append((r['ouv'], r['fer'], r['sens'].lower(), r['lot'], r['entree'],
                    r['sl'], px, r['profit']))

    print('  === D OU VIENT CHAQUE PRIX DE SORTIE ===')
    for k, v in cas.items():
        print('    %-24s %d' % (k, v))
    print()
    if ecarts:
        ecarts.sort()
        print('  === LE RECOUPEMENT, LA OU LES DEUX SOURCES EXISTENT ===')
        print('    %d trade(s) : le profit recalcule depuis le prix du journal' % len(ecarts))
        print('    contre le profit du courtier -- ecart median %.2f $, pire %.2f $'
              % (ecarts[len(ecarts) // 2], ecarts[-1]))
    print()
    tot = sum(x[7] for x in out)
    g = sum(1 for x in out if x[7] > 0)
    print('  === LE TOTAL ===')
    print('    %d trade(s) fermes | %d gagnants, %d perdants | net %+.2f $'
          % (len(out), g, len(out) - g, tot))
    return out


def somme_dir(parts, entree, dirn):
    return sum((px - entree) * dirn * v for px, v in parts)


if __name__ == '__main__':
    rows = main()
    import io
    p = r'C:\MT5_work\queu\docs\donnees\nas_fvgle_semaine.csv'
    with io.open(p, 'w', encoding='utf-8', newline='\r\n') as f:
        f.write('ouverture;fermeture;sens;lot;prix_entree;stop_initial;prix_sortie;profit_usd\n')
        for o, fe, s, lot, e, sl, px, pr in sorted(rows):
            f.write('%s;%s;%s;%.2f;%.2f;%.2f;%.2f;%.2f\n' % (o, fe, s, lot, e, sl, px, pr))
    print()
    print('  ecrit : %s (%d ligne(s) + en-tete)' % (p, len(rows)))
