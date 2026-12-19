#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MESURER LE CARNET REEL ET LE RETARD DES COTATIONS SUR LE SPOT.

Ce sont les deux seules choses qui peuvent trancher, et aucune ne se mesure sur
des donnees historiques : il n existe pas d historique du carnet, et
l historique des prix Polymarket est a la minute alors que le spot est a la
seconde (ce qui donnait au backtest 66 % de bonnes reponses gratuites, cf.
`markov_floor_valeur_60s.py`).

CE QUI EST ECHANTILLONNE, chaque `pas` secondes :

    le prix BTC spot (Binance, dernier prix) ;
    le meilleur achat et la meilleure vente du jeton Up ;
    la PROFONDEUR a ce meilleur prix, en jetons -- le code du backtest en
      suppose 100 a 400, alors que la taille minimale d un ordre est de 5 ;
    l heure exacte de chaque relevé.

CE QUI EST CALCULE ENSUITE :

  1. L ECART REEL du carnet : (meilleure vente Up + meilleure vente Down - 1).
     C est le vrai coût d un aller-retour, a comparer au demi-ecart suppose de
     1 cent du backtest.
  2. LA PROFONDEUR au meilleur prix, en jetons et en dollars.
  3. LE RETARD DES COTATIONS. On correle les variations du milieu du carnet
     avec celles du spot BTC, a differents decalages. Le decalage qui maximise
     la correlation EST le retard. Un retard positif net signifie que le carnet
     suit le spot : c est l avantage de latence des robots, et la seule source
     d avantage que les tests synthetiques ont montree.

AUCUN ORDRE N EST ENVOYE. Ce fichier ne fait que lire.
"""
import argparse
import csv
import io
import json
import os
import sys
import time
import urllib.request

GAMMA = 'https://gamma-api.polymarket.com'
CLOB = 'https://clob.polymarket.com'
BINANCE = 'https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT'
SLUG = 'btc-updown-5m-{ts}'


def lire(url, delai=8):
    rq = urllib.request.Request(url, headers={'User-Agent': 'quant-research-client'})
    with urllib.request.urlopen(rq, timeout=delai) as r:
        return json.loads(r.read().decode('utf-8'))


def jetons_de_la_fenetre(ts):
    """-> (jeton_up, jeton_down, question) ou None."""
    try:
        m = lire('%s/markets?slug=%s' % (GAMMA, SLUG.format(ts=ts)))
    except Exception:
        return None
    m = m[0] if isinstance(m, list) and m else None
    if not m:
        return None
    ids, outs = m.get('clobTokenIds'), m.get('outcomes')
    if isinstance(ids, str):
        ids = json.loads(ids)
    if isinstance(outs, str):
        outs = json.loads(outs)
    if not ids or not outs:
        return None
    par = dict((str(o).lower(), i) for o, i in zip(outs, ids))
    if 'up' not in par or 'down' not in par:
        return None
    return par['up'], par['down'], m.get('question', '')


def meilleur(token):
    """-> (meilleure_vente, taille, meilleur_achat, taille) ; None si illisible."""
    try:
        js = lire('%s/book?token_id=%s' % (CLOB, token))
    except Exception:
        return None
    def tri(cle, inverse):
        v = [(float(x['price']), float(x['size'])) for x in js.get(cle, [])]
        return sorted(v, reverse=inverse)
    ventes = tri('asks', False)          # on achete au plus bas des asks
    achats = tri('bids', True)           # on vend au plus haut des bids
    if not ventes or not achats:
        return None
    return ventes[0][0], ventes[0][1], achats[0][0], achats[0][1]


def spot():
    try:
        return float(lire(BINANCE)['price'])
    except Exception:
        return None


def echantillonne(minutes, pas, sortie):
    fin = time.time() + minutes * 60
    tok, ts_fen = None, None
    n = 0
    with io.open(sortie, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['t', 'btc', 'up_vente', 'up_taille', 'up_achat', 'up_achat_taille',
                    'dn_vente', 'dn_taille', 'fenetre'])
        while time.time() < fin:
            t0 = time.time()
            fen = int(t0) // 300 * 300
            if fen != ts_fen:
                j = jetons_de_la_fenetre(fen)
                if j:
                    tok, ts_fen = j, fen
                    print('  fenetre %s : %s' % (time.strftime('%H:%M', time.localtime(fen)), j[2]))
                else:
                    print('  fenetre %s : marche introuvable (slug ?)'
                          % time.strftime('%H:%M', time.localtime(fen)))
                    ts_fen = fen
                    tok = None
            if tok:
                b = spot()
                u = meilleur(tok[0])
                d = meilleur(tok[1])
                if b and u and d:
                    w.writerow(['%.3f' % t0, '%.2f' % b,
                                '%.4f' % u[0], '%.0f' % u[1], '%.4f' % u[2], '%.0f' % u[3],
                                '%.4f' % d[0], '%.0f' % d[1], fen])
                    n += 1
                    if n % 20 == 0:
                        f.flush()
                        print('    %d releves  |  ecart %.4f  |  profondeur Up %.0f jetons'
                              % (n, u[0] + d[0] - 1.0, u[1]))
            dort = pas - (time.time() - t0)
            if dort > 0:
                time.sleep(dort)
    return n


def analyse(chemin):
    t, btc, uv, ut, dv = [], [], [], [], []
    with io.open(chemin, encoding='utf-8') as f:
        rd = csv.DictReader(f)
        for r in rd:
            try:
                t.append(float(r['t'])); btc.append(float(r['btc']))
                uv.append(float(r['up_vente'])); ut.append(float(r['up_taille']))
                dv.append(float(r['dn_vente']))
            except (TypeError, ValueError):
                continue
    n = len(t)
    print()
    print('ANALYSE DE %d RELEVES' % n)
    print('=' * 92)
    if n < 30:
        print('  trop peu de releves pour conclure.')
        return
    ecarts = sorted(uv[i] + dv[i] - 1.0 for i in range(n))
    prof = sorted(ut)
    def centile(v, p):
        return v[min(len(v) - 1, int(p * len(v)))]
    print('  1. ECART REEL DU CARNET  (meilleure vente Up + meilleure vente Down - 1)')
    print('     median %.4f $  |  25e %.4f  |  75e %.4f  |  pire %.4f'
          % (centile(ecarts, .5), centile(ecarts, .25), centile(ecarts, .75), ecarts[-1]))
    print('     le backtest suppose un DEMI-ecart de 0,0100, donc un ecart de 0,0200.')
    print()
    print('  2. PROFONDEUR au meilleur prix du jeton Up, en jetons')
    print('     median %.0f  |  10e %.0f  |  90e %.0f'
          % (centile(prof, .5), centile(prof, .1), centile(prof, .9)))
    print('     le backtest suppose 100 jetons au premier niveau, puis 200 et 400.')
    print()
    print('  3. RETARD DES COTATIONS SUR LE SPOT')
    mid = [(uv[i] + (1 - dv[i])) / 2.0 for i in range(n)]
    dm = [mid[i + 1] - mid[i] for i in range(n - 1)]
    db = [btc[i + 1] - btc[i] for i in range(n - 1)]
    pas_med = sorted(t[i + 1] - t[i] for i in range(n - 1))[max(0, (n - 1) // 2)]
    print('     pas median entre releves : %.1f s' % pas_med)
    print('     %6s %12s' % ('decal.', 'correlation'))
    best, bestk = None, None
    for k in range(0, min(13, (n - 1) // 4)):
        a = db[:len(db) - k] if k else db
        b = dm[k:]
        m = min(len(a), len(b))
        a, b = a[:m], b[:m]
        ma = sum(a) / m; mb = sum(b) / m
        va = sum((x - ma) ** 2 for x in a); vb = sum((x - mb) ** 2 for x in b)
        if va <= 0 or vb <= 0:
            continue
        c = sum((a[i] - ma) * (b[i] - mb) for i in range(m)) / (va * vb) ** 0.5
        print('     %5.0f s %12.4f%s' % (k * pas_med, c, '   <= maximum' if best is None or c > best else ''))
        if best is None or c > best:
            best, bestk = c, k
    if bestk is not None:
        print()
        print('     Le maximum est a un decalage de %.0f s (correlation %.4f).'
              % (bestk * pas_med, best))
        if bestk == 0:
            print('     AUCUN retard detectable : le carnet suit le spot sans delai')
            print('     mesurable a cette finesse. Pas d avantage de latence a prendre.')
        else:
            print('     Le carnet suit donc le spot avec un retard : c est la source')
            print('     d avantage que les tests synthetiques avaient montree. Reste a')
            print('     verifier qu elle survit a l ecart et a la profondeur mesures.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--minutes', type=float, default=10.0)
    ap.add_argument('--pas', type=float, default=2.0, help='secondes entre deux releves')
    ap.add_argument('--out', default=r'C:\MT5_work\resultats\carnet.csv')
    ap.add_argument('--analyse-seule', action='store_true')
    a = ap.parse_args()
    if not a.analyse_seule:
        print('RELEVE DU CARNET REEL -- %g minutes, un releve toutes les %g s'
              % (a.minutes, a.pas))
        print('AUCUN ordre n est envoye : ce programme ne fait que lire.')
        n = echantillonne(a.minutes, a.pas, a.out)
        print('  %d releves ecrits dans %s' % (n, a.out))
    analyse(a.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
