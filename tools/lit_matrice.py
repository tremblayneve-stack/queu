#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lit la matrice en mettant le SOMMET en premier.

Le proprietaire ne cherche pas la survie, il l a dit deux fois. Il cherche
jusqu ou le compte monte, et combien de temps il tient. Le net final et le
facteur de profit viennent apres, pas avant.

Le sommet est DERIVE : perte maximale / (pourcentage / 100), les deux publies
par MT5 pour le drawdown de solde. Ce n est pas un nombre lu directement, et
c est un PASSAGE, pas un moment ou l on aurait pu retirer sans risque.
"""

import glob
import html
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def toks(p):
    t = open(p, encoding='utf-16', errors='replace').read()
    t = html.unescape(re.sub(r'<[^>]+>', '\n', t))
    return [x.strip().rstrip(':') for x in t.split('\n') if x.strip()]


def champ(T, cle, pct=False):
    for i, x in enumerate(T):
        if x != cle:
            continue
        for j in range(i + 1, min(i + 4, len(T))):
            s = T[j].replace('\u00a0', '').replace(' ', '')
            if not any(c.isdigit() for c in s):
                continue
            if pct:
                m = re.search(r'\(([\d.]+)%\)', s)
                if m:
                    return float(m.group(1))
                continue
            m = re.match(r'^(-?[\d.]+)', s)
            if m:
                return float(m.group(1))
    return None


def lis(racine, ea='CANAL_SCALP_GRID_V2G'):
    out = {}
    for d in sorted(glob.glob(os.path.join(racine, 'f2026*'))):
        f = os.path.join(d, ea + '.htm')
        if not os.path.exists(f):
            continue
        b = os.path.basename(d)
        m = re.match(r'^f(\d{8})_(.+)$', b)
        if not m:
            continue
        q, cell = m.group(1), m.group(2)
        T = toks(f)
        dda = champ(T, 'Balance Drawdown Maximal')
        ddp = champ(T, 'Balance Drawdown Maximal', pct=True)
        net = champ(T, 'Total Net Profit')
        # La formule perte_max / (pourcentage / 100) ne donne PAS le plus haut
        # du compte : elle donne le solde juste AVANT la plus grosse baisse.
        # Sur un compte ruine les deux coincident, la plus grosse baisse etant
        # celle qui va a zero. Sur un compte qui survit et finit en gain, la
        # plus grosse baisse a pu arriver tot, et le compte est monte bien plus
        # haut ensuite -- 2026.03.12 donnait un "sommet" de 21 935 $ pour un
        # solde final de 32 027 $, ce qui est impossible.
        # On rapporte donc un PLANCHER du sommet : le plus grand des deux.
        avant = (dda / (ddp / 100.0)) if (dda and ddp) else None
        fin = (10000.0 + net) if net is not None else None
        cands = [x for x in (avant, fin) if x is not None]
        sommet = max(cands) if cands else None
        borne = (fin is not None and avant is not None and fin > avant)
        out.setdefault(cell, {})[q] = {
            'net': champ(T, 'Total Net Profit'),
            'pf': champ(T, 'Profit Factor'),
            'dd': champ(T, 'Equity Drawdown Maximal', pct=True),
            'tr': champ(T, 'Total Trades'),
            'bars': champ(T, 'Bars'),
            'sommet': sommet,
            'borne': borne,
        }
    return out


def med(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return None
    n = len(v)
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def main():
    racine = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\resultats\csg_matrice'
    par = lis(racine)
    if not par:
        print('  aucun rapport dans %s' % racine)
        return 1
    TEM = 'A_e8020'
    print('  === LE SOMMET ET LA TENUE, 7 quinzaines, depart 10 000 $ ===')
    print('  critere fige d avance : sommet median PLUS HAUT et tenue mediane PAS PLUS COURTE')
    print()
    print('  %-11s %3s %10s %9s %8s %9s %7s  %s' % (
        'cellule', 'n', 'sommet m.', 'gain max', 'tenue m.', 'net med.', 'PF med.', 'verdict'))
    print('  ' + '-' * 86)
    ref = par.get(TEM)
    rs = med([v['sommet'] for v in ref.values()]) if ref else None
    rt = med([v['bars'] for v in ref.values()]) if ref else None
    lignes = []
    for cell in sorted(par):
        v = par[cell]
        s = med([x['sommet'] for x in v.values()])
        t = med([x['bars'] for x in v.values()])
        n = med([x['net'] for x in v.values()])
        f = med([x['pf'] for x in v.values()])
        if s is None:
            continue
        if cell == TEM:
            verdict = 'TEMOIN'
        elif rs is None or rt is None:
            verdict = '?'
        elif s > rs and t >= rt:
            verdict = 'BAT le temoin'
        elif s > rs:
            verdict = 'monte plus, meurt plus vite'
        else:
            verdict = '-'
        lignes.append((cell, len(v), s, t, n, f, verdict))
    etage = None
    for cell, nn, s, t, n, f, verdict in lignes:
        if cell[0] != etage:
            if etage:
                print()
            etage = cell[0]
        print('  %-11s %3d %10.0f %+8.1f %% %6.1f j %+9.0f %7s  %s' % (
            cell, nn, s, 100.0 * (s - 10000) / 10000, (t or 0) * 5 / 1440.0,
            n or 0, ('%.2f' % f) if f else '?', verdict))
    print()
    print('  tenue = bougies M5 x 5 min ; 14.0 j = la quinzaine entiere')
    print('  sommet = un PLANCHER : le plus grand du solde avant la plus grosse')
    print('    baisse et du solde final. C est un passage, pas un moment ou l on')
    print('    aurait pu retirer sans risque. Une quinzaine qui survit en gain a')
    print('    pu monter plus haut que le chiffre affiche.')
    print()
    bat = [c for c, _, _, _, _, _, v in lignes if v == 'BAT le temoin']
    print('  cellules qui BATTENT le temoin sur le critere fige : %d' % len(bat))
    if bat:
        print('    ' + ', '.join(bat))
    print('  ces 7 quinzaines sont BRULEES (section 56) : rien ici ne vaut avant')
    print('  rejeu sur un trimestre jamais regarde.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
