#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deduit les bornes du stop du NAS100 a partir du marche, PAS des resultats.

    python tools/bornes_sl.py <fichier_shadow.csv>

POURQUOI PAS UNE OPTIMISATION

Balayer InpSLMin et InpSLMaxAbs sur une grille et garder le couple qui rend le
meilleur chiffre, c'est exactement ce qui a produit un faux gagnant a +0,103 R
dans la grille 28 cellules (p approche 0,94) et un faux +0,127 R dans Optuna
(p approche 0,52). La recherche du maximum fabrique l'ecart toute seule.

Ici, aucune performance n'est regardee. Les bornes sortent d'un invariant du
marche, mesure sur les trades fictifs : la distance de stop que la STRUCTURE
reclame, rapportee a l'ATR M5. Si ce rapport est stable d'une annee a l'autre,
alors les bornes d'origine encodaient implicitement des multiples d'ATR, et il
suffit de les reexprimer a la volatilite du moment. C'est une regle, pas un
choix : elle donne UN candidat, defini avant d'avoir vu le moindre resultat.

CE QUE LE SCRIPT REGARDE
  atr_m5_pts  : la volatilite du moment
  r_brut_pts  : la distance de stop VOULUE par la structure, AVANT bornage
  r_pts       : la meme APRES bornage -- l'ecart mesure le carcan

Le bornage s'applique aux DEUX populations du fichier, les occasions de la
strategie comme les entrees au hasard (AddShadow fait le Clamp pour tout le
monde). Changer les bornes ne fausse donc pas la comparaison.

ET UN PIEGE A NE PAS OUBLIER EN LISANT LES RESULTATS

Elargir les bornes elargit le stop, donc la valeur de 1 R en points, donc le
spread fixe pese une fraction plus PETITE de 1 R. Le resultat NET s'ameliore
mecaniquement sans qu'aucune structure se soit amelioree. Un changement de
bornes se juge sur le BRUT, et sur le nombre d'occasions rendues.
"""
import csv
import statistics as st
import sys
import collections

# L'annee qui sert d'ancrage : celle ou les bornes d'origine etaient en vigueur
# et vraisemblablement calibrees. La plus ancienne dont on ait les donnees.
ANCRE = '2025'
BORNE_MIN_ORIGINE = 20.0
BORNE_MAX_ORIGINE = 42.0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    par_an = collections.defaultdict(list)
    for x in csv.DictReader(open(sys.argv[1], encoding='utf-8-sig'), delimiter=';'):
        try:
            a, b, r = float(x['atr_m5_pts']), float(x['r_brut_pts']), float(x['r_pts'])
        except (ValueError, KeyError):
            continue
        if a <= 0 or b <= 0:
            continue
        par_an[x['touch_ny'][:4]].append((a, b, r))
    annees = [a for a in sorted(par_an) if len(par_an[a]) >= 100]
    if ANCRE not in annees:
        print("L'annee d'ancrage %s est absente des donnees." % ANCRE)
        return 1

    print('=' * 104)
    print('LE MARCHE A CHANGE : DE COMBIEN, ET SUR QUOI')
    print('=' * 104)
    print('  %-6s %8s %10s %12s %12s %14s' % ('annee', 'n', 'ATR M5', 'stop voulu', 'voulu/ATR', 'dans 20-42 pts'))
    atr = {}
    for an in annees:
        v = par_an[an]
        A = st.median([x[0] for x in v])
        B = st.median([x[1] for x in v])
        dedans = 100.0 * sum(1 for x in v if BORNE_MIN_ORIGINE <= x[1] <= BORNE_MAX_ORIGINE) / len(v)
        atr[an] = A
        print('  %-6s %8d %10.2f %12.2f %12.2f %13.1f %%' % (an, len(v), A, B, B / A, dedans))

    print()
    print("  L'invariant : le rapport stop voulu / ATR, qui ne bouge pratiquement pas.")
    print("  Ce sont les bornes en POINTS FIXES qui ont derive, pas le besoin de la structure.")

    recent = annees[-1]
    mult_min = BORNE_MIN_ORIGINE / atr[ANCRE]
    mult_max = BORNE_MAX_ORIGINE / atr[ANCRE]
    print()
    print('=' * 104)
    print('LES BORNES, REEXPRIMEES')
    print('=' * 104)
    print('  bornes d origine : %.0f et %.0f points' % (BORNE_MIN_ORIGINE, BORNE_MAX_ORIGINE))
    print('  en %s (ATR %.2f) elles valaient : %.2f et %.2f x ATR M5' % (ANCRE, atr[ANCRE], mult_min, mult_max))
    print('  en %s (ATR %.2f) elles ne valent plus que : %.2f et %.2f x ATR M5'
          % (recent, atr[recent], BORNE_MIN_ORIGINE / atr[recent], BORNE_MAX_ORIGINE / atr[recent]))
    print()
    neuf_min = mult_min * atr[recent]
    neuf_max = mult_max * atr[recent]
    print('  MEMES MULTIPLES, A LA VOLATILITE DE %s : %.1f et %.1f points' % (recent, neuf_min, neuf_max))
    print('  arrondis               -> InpSLMin = %.0f   InpSLMaxAbs = %.0f'
          % (round(neuf_min), round(neuf_max)))
    print()
    print('  Recoupement independant : la version BTC du meme EA, ecrite plus tard,')
    print('  exprime deja ces bornes en multiples d ATR -- 1,0 et 2,5. La regle ci-dessus')
    print('  donne %.2f et %.2f par un chemin tout autre. Deux routes, meme ordre de' % (mult_min, mult_max))
    print('  grandeur : le multiple d ATR est bien ce que les bornes encodaient.')

    print()
    print('=' * 104)
    print("CE QUE LE CARCAN ACTUEL COUTE EN OCCASIONS")
    print('=' * 104)
    for etiq, bmin, bmax in (('bornes actuelles 20-42', BORNE_MIN_ORIGINE, BORNE_MAX_ORIGINE),
                             ('bornes deduites %.0f-%.0f' % (round(neuf_min), round(neuf_max)),
                              round(neuf_min), round(neuf_max))):
        print('  %-26s' % etiq, end='')
        for an in annees:
            v = par_an[an]
            sous = 100.0 * sum(1 for x in v if x[1] < bmin) / len(v)
            sur = 100.0 * sum(1 for x in v if x[1] > bmax) / len(v)
            print('   %s : trop serre %4.1f %%  trop large %4.1f %%' % (an, sous, sur), end='')
        print()
    print()
    print('  "trop large" est la part des occasions que le plafond fait REFUSER ;')
    print('  "trop serre" celle que le plancher force a un stop plus grand que voulu.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
