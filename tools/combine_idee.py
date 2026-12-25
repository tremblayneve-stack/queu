#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Combine les deux actifs sur l'idee "FVG dans son sens, touche hors du canal".

Deux mesures independantes, chacune trop petite pour trancher seule. Les
combiner par ponderation inverse-variance donne un estimateur plus precis -- et
surtout un test d'HETEROGENEITE : si les deux actifs mesuraient un vrai effet
commun, leurs ecarts devraient etre compatibles entre eux. S'ils se
contredisent plus que le hasard ne l'explique, il n'y a pas d'effet commun a
estimer et la moyenne ponderee n'a pas de sens.

Les R sont des multiples de risque, donc sans unite : ils se combinent d'un
actif a l'autre. Les deux mesures viennent de fenetres differentes (23 mois sur
NAS100, 12 sur BTC), ce qui les rend d'autant plus independantes.
"""
import math

# (nom, ecart, borne basse de l IC, borne haute, occasions)
MESURES = [
    ('NAS100, 23 mois', +0.0159, -0.1350, +0.1682, 346),
    ('BTC, 12 mois',    -0.0481, -0.1654, +0.0720, 542),
]

print('=' * 96)
print("L IDEE, LECTURE 1 : long sur FVG haussier touche SOUS le canal (et inverse)")
print('=' * 96)
print('  %-20s %9s %10s %26s' % ('mesure', 'n', 'ecart', 'IC 95 %'))
poids = []
for nom, e, lo, hi, n in MESURES:
    se = (hi - lo) / (2 * 1.96)
    poids.append((e, se, n, nom))
    print('  %-20s %9d %+10.4f   [%+.4f ; %+.4f]   (erreur type %.4f)' % (nom, n, e, lo, hi, se))

W = sum(1 / se ** 2 for _, se, _, _ in poids)
moy = sum(e / se ** 2 for e, se, _, _ in poids) / W
se_c = 1 / math.sqrt(W)
print()
print('  COMBINE : %+.4f R   IC 95 %% [%+.4f ; %+.4f]   sur %d occasions'
      % (moy, moy - 1.96 * se_c, moy + 1.96 * se_c, sum(n for _, _, n, _ in poids)))
print('  demi-largeur %.4f R. Le test sur le retour au canal avait une demi-largeur' % (1.96 * se_c))
print('  de 0,047 et detectait -0,064 R : meme combine, ce test-ci reste DEUX FOIS')
print('  MOINS precis. Il ne peut donc pas exclure un avantage modeste.')

Q = sum((e - moy) ** 2 / se ** 2 for e, se, _, _ in poids)
print()
print("  HETEROGENEITE : Q = %.3f pour 1 degre de liberte." % Q)
print('  Les deux actifs sont-ils compatibles entre eux ?', 'OUI' if Q < 3.84 else 'NON (p < 0,05)')
print('  Signes : %s' % ', '.join('%s %+.4f' % (nom.split(',')[0], e) for e, _, _, nom in poids))
print()
if moy - 1.96 * se_c <= 0 <= moy + 1.96 * se_c:
    print('  VERDICT, en deux parties qu il ne faut pas confondre :')
    print('   1. AUCUN AVANTAGE MIS EN EVIDENCE. Zero est au centre de l intervalle,')
    print('      et les deux actifs sont statistiquement compatibles (Q faible) : leurs')
    print('      signes opposes sont du bruit, pas un effet qui depend de l actif.')
    print('   2. UN AVANTAGE MODESTE N EST PAS EXCLU. L intervalle laisse passer')
    print('      jusqu a +%.2f R. Pour trancher il faudrait environ quatre fois plus' % (moy + 1.96 * se_c))
    print('      d occasions -- donc plusieurs instruments, ou beaucoup plus d historique.')
else:
    print('  VERDICT : zero est hors de l intervalle combine.')
