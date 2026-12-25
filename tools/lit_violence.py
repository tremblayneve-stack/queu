#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Une violence du prix annonce-t-elle une grande course adverse ?

Le proprietaire demande, le 11 decembre : peut-on detecter que le prix bouge
trop fort -- par exemple cinq bougies M1 d affilee plus fortes que la moyenne
des cinquante precedentes -- et le fait-il presque toujours avant un
coupe-circuit de panier ? Si oui, on s abstiendrait de renforcer.

C est une question de PHASE 1 : une propriete du prix mesuree contre un
resultat. Elle se repond sans backtest, donc sans profit a maximiser, donc
sans rien a surajuster. C est la seule couche ou l on puisse encore apprendre
quelque chose sur ce robot.

CE QUI EST MESURE
  Un panier de grille meurt d une COURSE : le prix part dans un sens et ne
  revient pas avant le plafond de 3000 $. On mesure donc, pour chaque bougie,
  la plus grande course a venir :

    course(k, H) = max sur j de 1..H de |close[k+j] - close[k]|

  normalisee par ce qu une marche au hasard donnerait :

    Z(k, H) = course(k, H) / (sigma50(k) * racine(H))

  Z est sans echelle et sans horizon : un Z de 1.3 est le comportement normal
  d une marche au hasard, un Z de 3 est une course violente.

LA QUESTION
  Z est-il plus grand quand le drapeau est leve que quand il ne l est pas ?
  Et surtout : la probabilite d une GRANDE course est-elle multipliee ?

LES TESTS
  1. Decalage circulaire (2000 fois). On fait glisser la serie des drapeaux
     par rapport a celle des resultats. Cela garde l autocorrelation des deux
     -- une permutation simple la detruirait et donnerait des p trop petits --
     et ne detruit que leur alignement. C est le bon temoin pour une serie
     temporelle.
  2. Correction de Bonferroni. Plusieurs drapeaux x plusieurs horizons sur les
     memes donnees : un seuil a 0.05 donnerait un faux positif presque a coup
     sur. Le seuil retenu est 0.05 / nombre de tests.
  3. Les deux moities, jugees a part. Un drapeau qui ne tient que sur une
     moitie est du bruit, pas un demi-succes.

Rien n est retenu qui ne passe les trois.
"""
import argparse
import math
import os
import random
import sys

HORIZONS = (20, 60)
SEUIL_Z = 2.5          # au-dela : course violente
N_DECALAGES = 2000
ALPHA = 0.05


def lis_csv(p):
    t, h, b, c = [], [], [], []
    with open(p, encoding='ascii', errors='replace') as f:
        f.readline()
        for l in f:
            x = l.rstrip('\n').split(';')
            if len(x) < 5:
                continue
            try:
                t.append(int(x[0])); h.append(float(x[2]))
                b.append(float(x[3])); c.append(float(x[4]))
            except ValueError:
                continue
    return t, h, b, c


def moyennes_glissantes(v, n):
    """Moyenne des n valeurs qui PRECEDENT i, jamais i elle-meme."""
    out = [None] * len(v)
    s = 0.0
    for i in range(len(v)):
        if i >= n:
            s += v[i - 1] - v[i - n - 1]
            out[i] = s / n
        elif i >= 1:
            s += v[i - 1]
            if i == n - 1:
                pass
    # recalcul simple et sur, la version incrementale ci-dessus est fragile
    out = [None] * len(v)
    for i in range(n, len(v)):
        out[i] = sum(v[i - n:i]) / n
    return out


def ecarts_types(r, n):
    out = [None] * len(r)
    for i in range(n, len(r)):
        f = r[i - n:i]
        m = sum(f) / n
        out[i] = math.sqrt(sum((x - m) ** 2 for x in f) / n)
    return out


def drapeaux(h, b, c, n=50):
    """Les sept drapeaux, figes avant d avoir vu un resultat."""
    N = len(c)
    etendue = [h[i] - b[i] for i in range(N)]
    corps = [abs(c[i] - c[i - 1]) if i else 0.0 for i in range(N)]
    ret = [(c[i] - c[i - 1]) if i else 0.0 for i in range(N)]
    me = moyennes_glissantes(etendue, n)
    mc = moyennes_glissantes(corps, n)
    sd = ecarts_types(ret, n)
    me5 = moyennes_glissantes(etendue, 5)

    D = {k: [False] * N for k in
         ('A_5etendues', 'B_3memesens', 'C_pic3x', 'D_somme5', 'E_depl5', 'F_atr5sur50', 'G_etendue2x')}
    for i in range(n + 6, N):
        if me[i] is None or me[i] <= 0 or sd[i] is None or sd[i] <= 0:
            continue
        # A : l exemple du proprietaire, cinq etendues d affilee au-dessus de la moyenne des 50
        D['A_5etendues'][i] = all(etendue[i - j] > me[i] for j in range(5))
        # B : trois corps d affilee dans LE MEME SENS, chacun au-dessus de la moyenne
        s0 = 1 if ret[i] > 0 else -1
        D['B_3memesens'][i] = all((1 if ret[i - j] > 0 else -1) == s0 and corps[i - j] > mc[i]
                                  for j in range(3)) if mc[i] else False
        # C : un seul pic, etendue de la derniere bougie au-dessus de 3 fois la moyenne
        D['C_pic3x'][i] = etendue[i] > 3.0 * me[i]
        # D : la somme des cinq derniers mouvements depasse le double de l attendu
        D['D_somme5'][i] = sum(corps[i - j] for j in range(5)) > 2.0 * 5 * mc[i] if mc[i] else False
        # E : le DEPLACEMENT NET sur cinq bougies depasse deux ecarts-type de marche au hasard
        D['E_depl5'][i] = abs(c[i] - c[i - 5]) > 2.0 * sd[i] * math.sqrt(5)
        # F : expansion de volatilite, etendue moyenne des 5 contre celle des 50
        D['F_atr5sur50'][i] = (me5[i] / me[i]) > 2.0 if me5[i] else False
        # G : la derniere etendue au-dessus du double de la moyenne
        D['G_etendue2x'][i] = etendue[i] > 2.0 * me[i]
    return D, sd


def resultats(c, sd, H, n=50):
    """Z(k, H) : la plus grande course a venir, en unites de marche au hasard."""
    N = len(c)
    Z = [None] * N
    for i in range(n, N - H - 1):
        if sd[i] is None or sd[i] <= 0:
            continue
        haut = bas = 0.0
        for j in range(1, H + 1):
            d = c[i + j] - c[i]
            if d > haut: haut = d
            if -d > bas: bas = -d
        Z[i] = max(haut, bas) / (sd[i] * math.sqrt(H))
    return Z


def resultats_vol(c, sd, H, n=50):
    """V(k, H) : la volatilite A VENIR, divisee par celle du passe.

    Z et V separent les deux explications, et c est tout l enjeu de la
    remarque du proprietaire le 11 decembre : il sait que l effet vient
    probablement de la volatilite, et il veut l exploiter.

      V > 1  la volatilite s etend. C est une GRAPPE de volatilite, et elle
             s exploite par la TAILLE (reduire les lots) et par l ABSTENTION
             (ne pas renforcer), jamais par la direction.

      Z > normal  la course a venir depasse ce que la volatilite PASSEE
             predisait. C est une information en PLUS de la volatilite,
             puisque Z est deja divise par sigma du passe.

    Un drapeau qui ne predit que V dit "ca va bouger", sans dire ou. Un
    drapeau qui predit Z dit "ca va partir plus loin que la volatilite ne
    le laissait croire" -- et c est seulement celui-la qui justifierait de
    s abstenir de renforcer.
    """
    N = len(c)
    V = [None] * N
    for i in range(n, N - H - 1):
        if sd[i] is None or sd[i] <= 0:
            continue
        r = [c[i + j] - c[i + j - 1] for j in range(1, H + 1)]
        m = sum(r) / H
        s = math.sqrt(sum((x - m) ** 2 for x in r) / H)
        V[i] = s / sd[i]
    return V


def persistance(sd, H, n=50):
    """La volatilite est-elle previsible ? Correlation passe / avenir."""
    xs, ys = [], []
    N = len(sd)
    for i in range(n, N - H - 1, max(1, H // 2)):
        if sd[i] is None or sd[i] <= 0 or sd[i + H] is None or sd[i + H] <= 0:
            continue
        xs.append(math.log(sd[i])); ys.append(math.log(sd[i + H]))
    if len(xs) < 50:
        return None, 0
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    dx = math.sqrt(sum((a - mx) ** 2 for a in xs))
    dy = math.sqrt(sum((b - my) ** 2 for b in ys))
    return (num / (dx * dy) if dx and dy else None), len(xs)


def moy(v):
    return sum(v) / len(v) if v else float('nan')


def ecart_observe(F, Z, idx):
    on = [Z[i] for i in idx if F[i]]
    off = [Z[i] for i in idx if not F[i]]
    if len(on) < 30 or len(off) < 30:
        return None
    return {'n_on': len(on), 'n_off': len(off),
            'z_on': moy(on), 'z_off': moy(off), 'diff': moy(on) - moy(off),
            'p_on': sum(1 for x in on if x > SEUIL_Z) / len(on),
            'p_off': sum(1 for x in off if x > SEUIL_Z) / len(off)}


def p_decalage(F, Z, idx, diff_obs, rng):
    """Decalage circulaire du drapeau contre le resultat, autocorrelations gardees."""
    f = [F[i] for i in idx]
    z = [Z[i] for i in idx]
    m = len(f)
    if m < 200:
        return None
    pires = 0
    for _ in range(N_DECALAGES):
        d = rng.randrange(1, m)
        on = off = 0.0
        no = nf = 0
        for j in range(m):
            if f[(j + d) % m]:
                on += z[j]; no += 1
            else:
                off += z[j]; nf += 1
        if no < 10 or nf < 10:
            continue
        if abs(on / no - off / nf) >= abs(diff_obs):
            pires += 1
    return (pires + 1) / (N_DECALAGES + 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--csv', required=True)
    ap.add_argument('--graine', type=int, default=20261211)
    a = ap.parse_args(argv)
    if not os.path.isfile(a.csv):
        print('  CSV absent : %s' % a.csv); return 2
    t, h, b, c = lis_csv(a.csv)
    print('  %d bougies M1, de %s a %s' % (len(c), t[0] if t else '?', t[-1] if t else '?'))
    if len(c) < 5000:
        print('  pas assez de bougies'); return 3
    D, sd = drapeaux(h, b, c)
    rng = random.Random(a.graine)
    n_tests = len(D) * len(HORIZONS) * 2   # deux resultats : Z et V
    seuil = ALPHA / n_tests
    print('  %d drapeaux x %d horizons x 2 resultats = %d tests  ->  Bonferroni %.6f'
          % (len(D), len(HORIZONS), n_tests, seuil))
    print()
    print('  === la volatilite est-elle previsible ? (contexte, pas un test) ===')
    for H in HORIZONS:
        r, nn = persistance(sd, H)
        print('      sur %3d bougies : correlation log-sigma passe/avenir %s  (n = %d)'
              % (H, ('%+.3f' % r) if r is not None else 'n/a', nn))
    print('      une correlation forte = grappes de volatilite = exploitable par la')
    print('      TAILLE et par l ABSTENTION, jamais par la direction.')
    print()
    verdicts = []
    for H in HORIZONS:
      for res_nom, res_fn in (('Z course', resultats), ('V volatilite', resultats_vol)):
        Z = res_fn(c, sd, H)
        valides = [i for i in range(len(Z)) if Z[i] is not None]
        mi = len(valides) // 2
        moities = (valides[:mi], valides[mi:])
        print('  ===== horizon %d bougies M1 | resultat %s =====' % (H, res_nom))
        print('  %-14s %8s %8s %8s %8s %9s %9s %7s %9s'
              % ('drapeau', 'n leve', '% leve', 'moy leve', 'moy non', 'ecart', 'P(>2.5)', 'rapport', 'p decal.'))
        print('  ' + '-' * 92)
        for nom in sorted(D):
            F = D[nom]
            o = ecart_observe(F, Z, valides)
            if not o:
                print('  %-14s trop peu d observations' % nom); continue
            p = p_decalage(F, Z, valides, o['diff'], rng)
            rap = (o['p_on'] / o['p_off']) if o['p_off'] > 0 else float('inf')
            print('  %-14s %8d %7.2f%% %8.2f %8.2f %+9.3f %8.1f%% %7.2f %9s'
                  % (nom, o['n_on'], 100.0 * o['n_on'] / len(valides), o['z_on'], o['z_off'],
                     o['diff'], 100.0 * o['p_on'], rap, ('%.4f' % p) if p else 'n/a'))
            # les deux moities, jugees a part
            dm = []
            for mo in moities:
                om = ecart_observe(F, Z, mo)
                dm.append(om['diff'] if om else None)
            tient = all(x is not None and x > 0 for x in dm) or all(x is not None and x < 0 for x in dm)
            verdicts.append({'nom': nom, 'H': H, 'res': res_nom, 'diff': o['diff'], 'p': p, 'rap': rap,
                             'moities': dm, 'meme_signe': tient,
                             'retenu': bool(p and p < seuil and tient)})
        print()
    print('  ===== verdict, regle figee d avance =====')
    print('  retenu = p < %.5f (Bonferroni) ET meme signe sur les deux moities' % seuil)
    print()
    print('  %-14s %3s %-13s %+9s %9s %7s %20s %s' % ('drapeau', 'H', 'resultat', 'ecart', 'p decal.', 'rapport', 'moities', 'verdict'))
    print('  ' + '-' * 92)
    for v in sorted(verdicts, key=lambda x: (not x['retenu'], x['p'] or 1)):
        mo = ' / '.join(('%+.3f' % x) if x is not None else '  n/a' for x in v['moities'])
        print('  %-14s %3d %-13s %+9.3f %9s %7.2f %20s %s'
              % (v['nom'], v['H'], v['res'], v['diff'], ('%.4f' % v['p']) if v['p'] else 'n/a', v['rap'], mo,
                 'RETENU' if v['retenu'] else ('une seule moitie' if v['p'] and v['p'] < seuil else 'non')))
    ret = [v for v in verdicts if v['retenu']]
    print()
    print('  %d drapeau(x) retenu(s) sur %d.' % (len(ret), len(verdicts)))
    if not ret:
        print('  Aucun : la violence du prix ne dit rien de la suite, ni en course')
        print('  ni en volatilite, et s abstenir de renforcer sur ce critere n a')
        print('  aucune base mesuree.')
    else:
        rz = [v for v in ret if v['res'].startswith('Z')]
        rv = [v for v in ret if v['res'].startswith('V')]
        print('      %d sur la COURSE (Z) : une information EN PLUS de la volatilite.' % len(rz))
        print('      %d sur la VOLATILITE (V) : une grappe, donc "ca va bouger",' % len(rv))
        print('      sans dire ou. S exploite par la taille et l abstention.')
        print()
        print('  Et dans les deux cas : un drapeau retenu dit que la suite est plus')
        print('  grande, PAS qu un panier ouvert la aurait perdu. Le lien au')
        print('  coupe-circuit reste a etablir sur les evenements reels de Demo5.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
