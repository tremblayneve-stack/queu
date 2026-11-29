# L'avantage du canal croit-il avec son echelle ?
#
# Pose le probleme correctement, parce qu'il y a un piege.
#
# Quand le canal s'elargit, le prix s'en ecarte davantage avant de revenir,
# donc le stop est plus large, donc 1 R vaut plus de dollars, donc le spread
# FIXE de 17 $ represente une fraction plus petite de l'enjeu. Une partie de
# toute "amelioration" vue en NET n'est donc pas un meilleur signal : c'est de
# la dilution du spread. Exemple mesure : de M5 a M10, l'ecart net gagne
# +0.038 R mais l'ecart brut n'en gagne que +0.023.
#
# D'ou deux colonnes qui repondent a deux questions differentes :
#   BRUT -> le retour dans le canal porte-t-il plus d'information a grande
#           echelle ? (question de structure)
#   NET  -> cette echelle est-elle tradable chez ce courtier ?
#           (question de rentabilite)
#
# Une structure reelle doit se voir en BRUT. Et elle doit etre ORDONNEE :
# un avantage qui monte, descend, remonte au fil des echelles est du bruit,
# meme si une echelle isolee a l'air bonne.
#
# Les quatre comparaisons ne sont PAS independantes : elles partagent la meme
# population de reference HASARD (17218 entrees, identiques d'une passe a
# l'autre). Leurs intervalles de confiance se recouvrent donc par construction,
# et on ne peut pas multiplier les p-values comme si c'etaient quatre tests
# separes.
import csv, sys, math, random, collections, statistics as st

random.seed(20261129)

def charge(p):
    r = list(csv.DictReader(open(p, encoding='utf-8-sig'), delimiter=';'))
    for x in r:
        x['R']  = float(x['r_final'])
        x['h']  = int(x['touch_ny'][11:13])
        x['j']  = x['touch_ny'][:10]
        rp      = float(x['r_pts']); sp = float(x['spread_pts'])
        x['rp'] = rp
        x['Rn'] = x['R'] - (sp/rp if rp > 0 else 0.0)
    return r

def ecart(a, b, n=3000):
    """Ecart de moyenne appariee par heure NY, avec IC bootstrap intra-strate."""
    ga = collections.defaultdict(list); gb = collections.defaultdict(list)
    for k, v in a: ga[k].append(v)
    for k, v in b: gb[k].append(v)
    com = [k for k in ga if k in gb and len(ga[k]) >= 3 and len(gb[k]) >= 3]
    na  = sum(len(ga[k]) for k in com)
    d   = sum(len(ga[k])/na * (st.mean(ga[k]) - st.mean(gb[k])) for k in com)
    ech = []
    for _ in range(n):
        s = 0.0
        for k in com:
            A, B = ga[k], gb[k]
            s += len(A)/na * (sum(A[random.randrange(len(A))] for _ in range(len(A)))/len(A)
                            - sum(B[random.randrange(len(B))] for _ in range(len(B)))/len(B))
        ech.append(s)
    ech.sort()
    return d, ech[int(.025*n)], ech[int(.975*n)], na

lignes = []
for arg in sys.argv[1:]:
    lab, chemin = arg.split('=', 1)
    r   = charge(chemin)
    ret = [x for x in r if x['code'] != 'HASARD']
    haz = [x for x in r if x['code'] == 'HASARD']
    jours = sorted(set(x['j'] for x in r)); coupe = jours[len(jours)//2]
    o = {'lab': lab, 'n': len(ret),
         'rp': st.median(x['rp'] for x in ret if x['rp'] > 0),
         'spR': st.median((float(x['spread_pts'])/x['rp']) for x in ret if x['rp'] > 0),
         'brutRet': st.mean(x['R'] for x in ret),
         'netRet':  st.mean(x['Rn'] for x in ret)}
    o['eb'] = ecart([(x['h'], x['R'])  for x in ret], [(x['h'], x['R'])  for x in haz])
    o['en'] = ecart([(x['h'], x['Rn']) for x in ret], [(x['h'], x['Rn']) for x in haz])
    o['e1'] = ecart([(x['h'], x['R'])  for x in ret if x['j'] <  coupe],
                    [(x['h'], x['R'])  for x in haz if x['j'] <  coupe])
    o['e2'] = ecart([(x['h'], x['R'])  for x in ret if x['j'] >= coupe],
                    [(x['h'], x['R'])  for x in haz if x['j'] >= coupe])
    lignes.append(o)

print('=' * 104)
print("L'AVANTAGE DU CANAL CROIT-IL AVEC SON ECHELLE ?   (ecart retours - HASARD, apparie par heure NY)")
print('=' * 104)
print(f"{'canal':<7}{'retours':>8}{'1 R ($)':>9}{'spread/R':>10}   "
      f"{'ECART BRUT (structure)':<30}{'ECART NET (rentabilite)':<30}")
for o in lignes:
    db, lb, hb, _ = o['eb']; dn, ln, hn, _ = o['en']
    print(f"{o['lab']:<7}{o['n']:>8}{o['rp']:>9.0f}{100*o['spR']:>9.1f}%   "
          f"{db:+.4f} [{lb:+.4f},{hb:+.4f}]   {dn:+.4f} [{ln:+.4f},{hn:+.4f}]")

print()
print('--- Le brut est-il ORDONNE ? (une structure monte sans redescendre) ---')
suite = [o['eb'][0] for o in lignes]
noms  = [o['lab'] for o in lignes]
print('   ', '  ->  '.join(f'{n} {v:+.4f}' for n, v in zip(noms, suite)))
croiss = all(suite[i] < suite[i+1] for i in range(len(suite)-1))
if croiss:
    print('    ORDONNE : l avantage brut croit a chaque echelle. Compatible avec une structure.')
else:
    pires = [f'{noms[i]}->{noms[i+1]}' for i in range(len(suite)-1) if suite[i] >= suite[i+1]]
    print(f'    NON ORDONNE : il redescend a {", ".join(pires)}.')
    print('    Un avantage qui ne progresse pas de facon ordonnee avec l echelle est du bruit.')

print()
print('--- Chaque echelle tient-elle sur les deux moities ? (brut) ---')
for o in lignes:
    d1 = o['e1'][0]; d2 = o['e2'][0]
    meme = (d1 > 0) == (d2 > 0)
    print(f"    {o['lab']:<5} 1re moitie {d1:+.4f}  |  2e moitie {d2:+.4f}   "
          f"{'signe stable' if meme else 'SIGNE QUI CHANGE'}")

print()
print('--- Une echelle atteint-elle la rentabilite ? ---')
for o in lignes:
    besoin = o['brutRet'] * o['rp']
    print(f"    {o['lab']:<5} brut {o['brutRet']:+.4f} R = {besoin:+7.2f} $ par trade  contre 17.03 $ de spread  ->  "
          f"{'RENTABLE' if besoin > 17.03 else 'insuffisant'}")
print()
print('Rappel : les comparaisons partagent la meme reference HASARD, donc leurs IC')
print('se recouvrent par construction et ne constituent pas des tests independants.')
