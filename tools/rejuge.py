#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RE-JUGEMENT SUR LE GAIN RETIRABLE.

Le proprietaire, le 17 decembre : « je suis conscient que ces possible finir par
une ruine du compte, mais si plusieur profit sont fait en premier ces viable en
quelque sorte pour moi. »

Donc le critere n est ni le solde final, ni le sommet de l equity : c est le
SOMMET DU SOLDE, l argent ferme et encaisse, celui qu il aurait pu retirer.

Il se lit EXACTEMENT, sans supposition :
    Balance Drawdown Maximal:   D $ (P %)
    P % est le creux rapporte au sommet de ce repli, donc  sommet = D / (P/100).
Verifie au cent pres contre  10000 - BalanceDrawdownAbsolute + D  sur les
cellules ruinees, ou le creux final EST le creux global.
"""
import glob, html, os, re, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def champs(p):
    try:
        t = open(p, encoding='utf-16', errors='replace').read()
    except Exception:
        return {}
    c = [html.unescape(re.sub('<[^>]+>', '', x)).strip()
         for x in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', t, re.S)]
    d = {}
    for i, x in enumerate(c):
        if x.endswith(':') and i + 1 < len(c):
            d.setdefault(x.rstrip(':'), c[i + 1])
    return d


def nb(s):
    if not s:
        return None
    m = re.match(r'^-?[\d \u00a0]+(?:\.\d+)?', s.replace('\u202f', ' '))
    if not m:
        return None
    try:
        return float(m.group(0).replace(' ', '').replace('\u00a0', ''))
    except ValueError:
        return None


def pct(s):
    """le pourcentage entre parentheses"""
    if not s:
        return None
    m = re.search(r'\(([\d.]+)%\)', s)
    return float(m.group(1)) if m else None


def lis(p):
    c = champs(p)
    if not c:
        return None
    dep = nb(c.get('Initial Deposit')) or 10000.0
    net = nb(c.get('Total Net Profit'))
    if net is None:
        return None
    ddmax = nb(c.get('Balance Drawdown Maximal'))
    ddrel = pct(c.get('Balance Drawdown Maximal'))
    ddabs = nb(c.get('Balance Drawdown Absolute'))

    # le sommet du solde, exact
    sommet = None
    if ddmax is not None and ddrel:
        sommet = ddmax / (ddrel / 100.0)
    # controle independant, valable quand le creux final est le creux global
    ctrl = None
    if ddmax is not None and ddabs is not None:
        ctrl = dep - ddabs + ddmax

    return dict(
        dep=dep, net=net, solde=dep + net,
        sommet=sommet, ctrl=ctrl,
        gain=(sommet - dep) if sommet else None,
        ecart=(abs(sommet - ctrl) if (sommet and ctrl) else None),
        ddpct=ddrel, bars=nb(c.get('Bars')),
        trades=nb(c.get('Total Trades')), pf=nb(c.get('Profit Factor')),
    )


def passes(dossier):
    """toutes les passes d une batterie : (cellule, fenetre, mesures)"""
    out = []
    for d in sorted(glob.glob(os.path.join(dossier, '*'))):
        if not os.path.isdir(d):
            continue
        for h in glob.glob(os.path.join(d, '*.htm')):
            m = lis(h)
            if m:
                out.append((os.path.basename(d), m))
    return out


if __name__ == '__main__':
    base = r'C:\MT5_work\resultats'
    cibles = sys.argv[1:] or ['praff']
    for b in cibles:
        P = passes(os.path.join(base, b))
        if not P:
            print('  %s : aucune passe lisible' % b)
            continue
        print('=== %s : %d passes ===' % (b, len(P)))
        print('  %-30s %9s %8s %9s %8s %7s %7s' %
              ('cellule', 'sommet $', 'gain $', 'solde $', 'jours', 'trades', 'PF'))
        for nom, m in P:
            print('  %-30s %9.0f %+8.0f %9.0f %8.1f %7.0f %7.2f' % (
                nom, m['sommet'] or 0, m['gain'] or 0, m['solde'],
                (m['bars'] or 0) * 5 / 1440.0, m['trades'] or 0, m['pf'] or 0))
        ec = [m['ecart'] for _, m in P if m['ecart'] is not None]
        if ec:
            print('  controle des deux formules : ecart max %.2f $ sur %d passes'
                  % (max(ec), len(ec)))
        print()
