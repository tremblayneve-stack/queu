# Analyse de la grille canal x palier de FVG, recalculee depuis les CSV.
#
# POURQUOI UN SCRIPT SEPARE DU COLLECTEUR
#
# Le comptage inline de grille_btc.ps1 est FAUX et il faut le dire : il fait la
# moyenne sur TOUS les retours dans le canal du fichier de trades fictifs. Or ce
# fichier enregistre chaque retour du prix dans le canal INDEPENDAMMENT du palier
# de FVG retenu -- le palier ne decide que de ce qui s'ARME. Resultat : les
# cellules "canal M1 x FVG M5", "x FVG M15" et "x FVG M30" affichaient la MEME
# moyenne de 0.0398 et le meme ecart de 0.023, seuls les compteurs d'armements
# bougeaient. La mesure ne portait pas sur ce qu'on croyait mesurer.
#
# Ici, la population est restreinte aux retours effectivement ARMES ET PRIS,
# c'est-a-dire code == 'OK'. C'est la seule sous-population que le palier de FVG
# selectionne reellement. La reference reste la population HASARD du meme
# fichier, appariee par heure de New York.
#
# A LIRE AVANT TOUTE CONCLUSION : 28 cellules. Avec une erreur type d'environ
# 0.05 R par cellule a ce nombre de trades, la meilleure des 28 ressort autour
# de +0.10 R par le seul effet du maximum, meme si aucune n'a d'avantage. Le
# script calcule donc, par permutation, la distribution du MEILLEUR ecart
# trouvable quand le lien entre caracteristiques et resultat a ete detruit.
# C'est cette distribution, et non zero, qui est le point de comparaison.
import csv, sys, glob, os, re, math, random, collections, statistics as st

random.seed(20261129)
N_PERM  = 200     # permutations pour la distribution du meilleur ecart
N_MIN   = 40      # une cellule sous ce nombre de trades n'est pas evaluable


def charge(chemin):
    ret, haz = [], []
    with open(chemin, encoding='utf-8-sig') as f:
        for x in csv.DictReader(f, delimiter=';'):
            try:
                rp = float(x['r_pts'])
            except (ValueError, KeyError):
                continue
            if rp <= 0:
                continue
            o = {'h': int(x['touch_ny'][11:13]),
                 'R': float(x['r_final']),
                 'Rn': float(x['r_final']) - float(x['spread_pts']) / rp}
            if x['code'] == 'HASARD':
                haz.append(o)
            elif x['code'] == 'OK':      # arme ET pris : la seule population que le palier selectionne
                ret.append(o)
    return ret, haz


def ecart_apparie(a, b):
    """Ecart de moyenne brute, pondere pour que la repartition horaire de b
    suive celle de a. Le BTC ne bouge pas pareil a 03:00 et a 10:00, et les deux
    populations ne se repartissent pas de la meme facon dans la journee."""
    ga, gb = collections.defaultdict(list), collections.defaultdict(list)
    for x in a: ga[x['h']].append(x['R'])
    for x in b: gb[x['h']].append(x['R'])
    com = [k for k in ga if k in gb and len(ga[k]) >= 2 and len(gb[k]) >= 2]
    if not com:
        return None
    na = sum(len(ga[k]) for k in com)
    return sum(len(ga[k]) / na * (st.mean(ga[k]) - st.mean(gb[k])) for k in com)


dossier = sys.argv[1] if len(sys.argv) > 1 else r'C:\MT5_work\grille'
motif   = re.compile(r'(?:BT_)?GR_C(\d+)F(M5|M15|M30|H1)_shadow\.csv$', re.I)

cellules = []
for f in sorted(glob.glob(os.path.join(dossier, '*_shadow.csv'))):
    m = motif.search(os.path.basename(f))
    if not m:
        continue
    cm, ft = int(m.group(1)), m.group(2).upper()
    ret, haz = charge(f)
    if len(ret) < N_MIN:
        cellules.append({'canal': cm, 'fvg': ft, 'n': len(ret), 'ecart': None,
                         'brut': None, 'net': None})
        continue
    cellules.append({
        'canal': cm, 'fvg': ft, 'n': len(ret),
        'brut': st.mean(x['R'] for x in ret),
        'net':  st.mean(x['Rn'] for x in ret),
        'ecart': ecart_apparie(ret, haz),
        'ret': ret, 'haz': haz,
    })

if not cellules:
    print('Aucun fichier de grille exploitable dans', dossier)
    sys.exit(1)

bons = [c for c in cellules if c['ecart'] is not None]

print('=' * 96)
print('GRILLE CANAL x PALIER DE FVG -- population restreinte aux retours ARMES ET PRIS (code OK)')
print('=' * 96)
print(f"{'canal':<7}{'FVG':<6}{'trades':>8}{'brut':>10}{'net':>10}{'ecart/hasard':>15}")
for c in sorted(cellules, key=lambda c: (c['canal'], ['M5', 'M15', 'M30', 'H1'].index(c['fvg']))):
    if c['ecart'] is None:
        print(f"  M{c['canal']:<5}{c['fvg']:<6}{c['n']:>8}   (moins de {N_MIN} trades : non evaluable)")
    else:
        print(f"  M{c['canal']:<5}{c['fvg']:<6}{c['n']:>8}{c['brut']:>+10.4f}{c['net']:>+10.4f}{c['ecart']:>+15.4f}")

print()
print('=' * 96)
print('CLASSEMENT par ecart brut contre le hasard')
print('=' * 96)
for i, c in enumerate(sorted(bons, key=lambda c: -c['ecart']), 1):
    print(f"  {i:>2}. canal M{c['canal']:<3} FVG {c['fvg']:<4} {c['n']:>5} trades  "
          f"ecart {c['ecart']:+.4f}  net {c['net']:+.4f}")

if not bons:
    sys.exit(0)

meilleur = max(bons, key=lambda c: c['ecart'])
print()
print('=' * 96)
print(f'CONTROLE : {N_PERM} permutations, distribution du MEILLEUR ecart de la grille sous le hasard')
print('=' * 96)
print("Dans chaque permutation, les resultats sont melanges a l'interieur de chaque")
print("cellule : les effectifs et la repartition horaire sont preserves, le lien avec")
print("le resultat est detruit. On releve le meilleur ecart des 28 cellules.")

maxima = []
for _ in range(N_PERM):
    best = -9.0
    for c in bons:
        tous = [x['R'] for x in c['ret']] + [x['R'] for x in c['haz']]
        random.shuffle(tous)
        nr = len(c['ret'])
        a = [{'h': x['h'], 'R': r} for x, r in zip(c['ret'], tous[:nr])]
        b = [{'h': x['h'], 'R': r} for x, r in zip(c['haz'], tous[nr:])]
        e = ecart_apparie(a, b)
        if e is not None and e > best:
            best = e
    maxima.append(best)
maxima.sort()

med = maxima[len(maxima) // 2]
p95 = maxima[int(0.95 * (len(maxima) - 1))]
battus = sum(1 for m in maxima if m >= meilleur['ecart'])
p = (battus + 1) / (len(maxima) + 1)

print()
print(f"  meilleure cellule reelle : canal M{meilleur['canal']} x FVG {meilleur['fvg']}, "
      f"ecart {meilleur['ecart']:+.4f} sur {meilleur['n']} trades")
print(f"  meilleur ecart sous le hasard : median {med:+.4f}, 95e centile {p95:+.4f}, "
      f"max {maxima[-1]:+.4f}")
print(f"  {battus} des {len(maxima)} permutations font aussi bien ou mieux  ->  p approche = {p:.3f}")
print()
if p <= 0.05:
    print("  La meilleure cellule sort de la distribution du bruit. A confirmer sur une")
    print("  periode qui n'a pas servi a la selectionner avant d'en faire quoi que ce soit.")
else:
    print("  La meilleure cellule NE SORT PAS de la distribution du bruit : chercher le")
    print("  maximum de 28 cellules produit cet ecart tout seul. Aucun couple")
    print("  canal x palier ne se distingue.")
