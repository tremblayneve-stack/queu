#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Une violence du prix annonce-t-elle une grande course, ou juste du bruit ?

Question du proprietaire, 11 decembre : peut-on detecter que le prix bouge
trop fort -- par exemple cinq bougies M1 d affilee plus fortes que la moyenne
des cinquante precedentes -- pour s abstenir de renforcer ? Et il a ajoute
qu il sait que l effet vient probablement de la volatilite, et que c est
justement la qualite du BTC qu il veut exploiter.

DEUX RESULTATS, parce que les deux explications ne s exploitent pas pareil

  Z  la plus grande course a venir, DIVISEE par la volatilite passee.
     Z est donc l EXCES par rapport a ce que la volatilite predisait deja.
     Un drapeau qui predit Z apporte une information EN PLUS de la
     volatilite : "ca va partir plus loin qu on ne le croyait". C est le
     seul cas qui justifie de s abstenir de renforcer.

  V  la volatilite a venir, divisee par la volatilite passee.
     Un drapeau qui predit V dit seulement "ca va bouger", sans dire ou.
     Ca s exploite par la TAILLE des lots et par l abstention, jamais par
     la direction.

TEMOIN : decalage circulaire. On fait glisser le drapeau contre le resultat.
Les deux series gardent leur autocorrelation -- une permutation simple la
detruirait et donnerait des p absurdement petits -- et seul leur alignement
est detruit. C est le bon temoin pour une serie temporelle.

CORRECTION : Bonferroni sur le nombre total de tests, et jugement separe sur
les deux moities. Un drapeau qui ne tient que sur une moitie est du bruit.
"""
import argparse
import numpy as np

HORIZONS = (20, 60)
SEUIL = 2.5
NDEC = 2000
ALPHA = 0.05


def roll_mean(v, n):
    c = np.concatenate(([0.0], np.cumsum(v)))
    out = np.full(len(v), np.nan)
    out[n:] = (c[n:-1] - c[:-n - 1]) / n
    return out


def roll_std(v, n):
    c1 = np.concatenate(([0.0], np.cumsum(v)))
    c2 = np.concatenate(([0.0], np.cumsum(v * v)))
    out = np.full(len(v), np.nan)
    s1 = c1[n:-1] - c1[:-n - 1]
    s2 = c2[n:-1] - c2[:-n - 1]
    var = s2 / n - (s1 / n) ** 2
    out[n:] = np.sqrt(np.maximum(var, 0.0))
    return out


def charge(p):
    d = np.genfromtxt(p, delimiter=';', skip_header=1,
                      usecols=(0, 2, 3, 4), dtype=float)
    d = d[np.isfinite(d).all(axis=1)]
    return d[:, 0], d[:, 1], d[:, 2], d[:, 3]


def drapeaux(h, b, c, n=50):
    N = len(c)
    et = h - b
    ret = np.concatenate(([0.0], np.diff(c)))
    corps = np.abs(ret)
    me, mc, sd = roll_mean(et, n), roll_mean(corps, n), roll_std(ret, n)
    me5 = roll_mean(et, 5)
    sgn = np.sign(ret)

    def dec(v, k):
        """v decale de k bougies vers le passe."""
        o = np.full(len(v), np.nan)
        if k == 0: return v.copy()
        o[k:] = v[:-k]
        return o

    D = {}
    # A : l exemple du proprietaire -- cinq etendues d affilee au-dessus de la moyenne des 50
    A = np.ones(N, bool)
    for j in range(5): A &= (dec(et, j) > me)
    D['A_5etendues'] = A
    # B : trois corps d affilee dans LE MEME SENS, chacun au-dessus de la moyenne
    B = (corps > mc)
    for j in range(1, 3): B &= (dec(corps, j) > mc) & (dec(sgn, j) == sgn)
    D['B_3memesens'] = B
    # C : un pic isole, etendue au-dessus de 3 fois la moyenne
    D['C_pic3x'] = et > 3.0 * me
    # D : la somme des cinq derniers mouvements au-dessus du double de l attendu
    s5 = sum(np.nan_to_num(dec(corps, j)) for j in range(5))
    D['D_somme5'] = s5 > 2.0 * 5 * mc
    # E : le DEPLACEMENT NET sur cinq bougies au-dela de deux ecarts-type de marche au hasard
    D['E_depl5'] = np.abs(c - dec(c, 5)) > 2.0 * sd * np.sqrt(5)
    # F : expansion de volatilite, etendue moyenne des 5 contre celle des 50
    D['F_atr5sur50'] = me5 > 2.0 * me
    # G : la derniere etendue au-dessus du double de la moyenne
    D['G_etendue2x'] = et > 2.0 * me
    bon = np.isfinite(me) & np.isfinite(mc) & np.isfinite(sd) & (me > 0) & (sd > 0)
    for k in D: D[k] = np.where(bon, np.nan_to_num(D[k]).astype(bool), False)
    return D, sd, ret


def res_Z(c, sd, H):
    from numpy.lib.stride_tricks import sliding_window_view
    N = len(c)
    f = sliding_window_view(c, H)          # fenetres de H, demarrant a chaque i
    hi = np.full(N, np.nan); lo = np.full(N, np.nan)
    m = len(f)
    hi[:m - 1] = f.max(axis=1)[1:]         # fenetre qui commence a i+1
    lo[:m - 1] = f.min(axis=1)[1:]
    course = np.maximum(hi - c, c - lo)
    with np.errstate(invalid='ignore', divide='ignore'):
        return course / (sd * np.sqrt(H))


def res_V(ret, sd, H):
    N = len(ret)
    fut = roll_std(ret, H)                 # ecart-type des H bougies PRECEDENTES
    out = np.full(N, np.nan)
    out[:N - H] = fut[H:]                  # donc decale : celui des H SUIVANTES
    with np.errstate(invalid='ignore', divide='ignore'):
        return out / sd


def ecart(F, Z, idx):
    f = F[idx]; z = Z[idx]
    on, off = z[f], z[~f]
    if len(on) < 30 or len(off) < 30: return None
    return dict(n_on=len(on), n_off=len(off), m_on=on.mean(), m_off=off.mean(),
                diff=on.mean() - off.mean(),
                p_on=(on > SEUIL).mean(), p_off=(off > SEUIL).mean())


def p_decal(F, Z, idx, dobs, rng):
    f = F[idx].astype(np.float64); z = Z[idx]
    m = len(f)
    if m < 500: return None
    no = f.sum()
    if no < 10 or m - no < 10: return None
    tot = z.sum()
    pires = 0
    for d in rng.integers(1, m, NDEC):
        fr = np.roll(f, d)
        son = fr @ z
        if abs(son / no - (tot - son) / (m - no)) >= abs(dobs): pires += 1
    return (pires + 1) / (NDEC + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', required=True)
    ap.add_argument('--pas', type=int, default=10, help='une bougie sur N, pour decorreler')
    ap.add_argument('--graine', type=int, default=20261211)
    a = ap.parse_args()
    t, h, b, c = charge(a.csv)
    print('  %d bougies M1 chargees' % len(c))
    D, sd, ret = drapeaux(h, b, c)
    rng = np.random.default_rng(a.graine)
    nt = len(D) * len(HORIZONS) * 2
    seuil = ALPHA / nt
    print('  %d drapeaux x %d horizons x 2 resultats = %d tests -> Bonferroni %.6f'
          % (len(D), len(HORIZONS), nt, seuil))
    print()
    print('  === la volatilite est-elle previsible ? (contexte, pas un test) ===')
    for H in HORIZONS:
        V = res_V(ret, sd, H)
        ok = np.isfinite(V) & (V > 0) & np.isfinite(sd) & (sd > 0)
        x, y = np.log(sd[ok]), np.log(V[ok] * sd[ok])
        r = np.corrcoef(x, y)[0, 1]
        print('      sur %3d bougies : correlation log-sigma passe/avenir %+.3f  (n = %d)' % (H, r, ok.sum()))
    print('      forte = grappes de volatilite = exploitable par la TAILLE et')
    print('      l ABSTENTION, jamais par la direction.')
    print()
    verd = []
    for H in HORIZONS:
        for rn, R in (('Z course', res_Z(c, sd, H)), ('V volatilite', res_V(ret, sd, H))):
            val = np.where(np.isfinite(R))[0]
            val = val[val % a.pas == 0]
            mi = len(val) // 2
            moities = (val[:mi], val[mi:])
            print('  ===== horizon %d | %s | %d points =====' % (H, rn, len(val)))
            print('  %-14s %8s %7s %8s %8s %9s %8s %7s %9s'
                  % ('drapeau', 'n leve', '% leve', 'moy on', 'moy off', 'ecart', 'P(>2.5)', 'rapport', 'p decal.'))
            print('  ' + '-' * 92)
            for nom in sorted(D):
                o = ecart(D[nom], R, val)
                if not o: print('  %-14s trop peu' % nom); continue
                p = p_decal(D[nom], R, val, o['diff'], rng)
                rap = o['p_on'] / o['p_off'] if o['p_off'] > 0 else float('inf')
                print('  %-14s %8d %6.2f%% %8.2f %8.2f %+9.3f %7.1f%% %7.2f %9s'
                      % (nom, o['n_on'], 100 * o['n_on'] / len(val), o['m_on'], o['m_off'],
                         o['diff'], 100 * o['p_on'], rap, '%.4f' % p if p else 'n/a'))
                dm = [ecart(D[nom], R, mo) for mo in moities]
                dd = [x['diff'] if x else None for x in dm]
                meme = all(x is not None and x > 0 for x in dd) or all(x is not None and x < 0 for x in dd)
                verd.append(dict(nom=nom, H=H, res=rn, diff=o['diff'], p=p, rap=rap,
                                 moities=dd, retenu=bool(p and p < seuil and meme)))
            print()
    print('  ===== verdict : p < %.6f (Bonferroni) ET meme signe sur les deux moities =====' % seuil)
    print('  %-14s %3s %-13s %9s %9s %7s %20s %s'
          % ('drapeau', 'H', 'resultat', 'ecart', 'p decal.', 'rapport', 'moities', 'verdict'))
    print('  ' + '-' * 96)
    for v in sorted(verd, key=lambda x: (not x['retenu'], x['p'] or 1)):
        mo = ' / '.join('%+.3f' % x if x is not None else '  n/a' for x in v['moities'])
        print('  %-14s %3d %-13s %+9.3f %9s %7.2f %20s %s'
              % (v['nom'], v['H'], v['res'], v['diff'], '%.4f' % v['p'] if v['p'] else 'n/a',
                 v['rap'], mo, 'RETENU' if v['retenu'] else
                 ('une seule moitie' if v['p'] and v['p'] < seuil else 'non')))
    ret_ = [v for v in verd if v['retenu']]
    rz = [v for v in ret_ if v['res'].startswith('Z')]
    rv = [v for v in ret_ if v['res'].startswith('V')]
    print()
    print('  %d retenu(s) sur %d : %d sur la COURSE (Z), %d sur la VOLATILITE (V).'
          % (len(ret_), len(verd), len(rz), len(rv)))
    if not rz:
        print('  AUCUN sur Z : la violence ne dit rien de la course au-dela de ce que')
        print('  la volatilite passee disait deja. S abstenir de renforcer sur ce')
        print('  critere n a donc pas de base dans la DIRECTION.')
    if rv:
        print('  Sur V, en revanche, le regime de volatilite est annonce : ca justifie')
        print('  de reduire les LOTS, pas de prevoir ou va le prix.')
    print()
    print('  Et dans les deux cas : un drapeau retenu dit que la suite est plus')
    print('  grande, PAS qu un panier ouvert la aurait perdu. Le lien aux 14')
    print('  coupe-circuits reste a etablir sur les evenements reels.')


if __name__ == '__main__':
    main()
