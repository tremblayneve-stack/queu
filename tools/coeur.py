# Repond a la question principale de la mission BTC : le retour du prix dans son
# canal de regression donne-t-il un avantage mesurable, au-dela du hasard ?
#
# Methode : le fichier shadow contient deux populations suivies par la MEME regle
# fixe (+2.2 R / -1 R / 24 bougies) et avec le MEME calcul de stop :
#   - les RETOURS dans le canal (tous les codes sauf HASARD), pris ou refuses ;
#   - les entrees au HASARD, une bougie sur six, direction tiree du hachage.
# L'ecart entre les deux est l'avantage. On l'apparie par heure NY, parce que les
# deux populations ne se repartissent pas de la meme facon dans la journee et que
# le BTC n'a pas la meme volatilite a 03:00 et a 10:00.
import csv, sys, math, random, collections, statistics as st

random.seed(20261129)   # resultat reproductible

def charge(p):
    return list(csv.DictReader(open(p, encoding='utf-8-sig'), delimiter=';'))

def boot(v, n=4000):
    """IC 95 % de la moyenne par bootstrap percentile."""
    if len(v) < 3: return (float('nan'), float('nan'))
    m = []
    N = len(v)
    for _ in range(n):
        m.append(sum(v[random.randrange(N)] for _ in range(N)) / N)
    m.sort()
    return m[int(.025*n)], m[int(.975*n)]

def resume(nom, v, indent='  '):
    if not v:
        print(f'{indent}{nom:<34} aucun'); return None
    m = st.mean(v); lo, hi = boot(v)
    se = st.stdev(v)/math.sqrt(len(v)) if len(v) > 2 else float('nan')
    print(f'{indent}{nom:<34} n={len(v):>6}  moyenne {m:+.4f} R  IC95 [{lo:+.4f} , {hi:+.4f}]  t={m/se:+.2f}')
    return m

def ecart_apparie(a, b, cle, nom):
    """Difference de moyenne entre deux groupes, ponderee pour que la
    repartition de b suive celle de a sur la cle donnee (ici l'heure NY).
    Un avantage qui disparait apres appariement n'etait qu'un effet d'horaire."""
    ga = collections.defaultdict(list); gb = collections.defaultdict(list)
    for k, x in a: ga[k].append(x)
    for k, x in b: gb[k].append(x)
    communs = [k for k in ga if k in gb and len(ga[k]) >= 3 and len(gb[k]) >= 3]
    if not communs:
        print(f'  {nom}: pas assez de strates communes'); return
    na = sum(len(ga[k]) for k in communs)
    diff = sum(len(ga[k])/na * (st.mean(ga[k]) - st.mean(gb[k])) for k in communs)
    # IC par bootstrap a l'interieur de chaque strate
    ech = []
    for _ in range(3000):
        d = 0.0
        for k in communs:
            A = ga[k]; B = gb[k]
            ma = sum(A[random.randrange(len(A))] for _ in range(len(A)))/len(A)
            mb = sum(B[random.randrange(len(B))] for _ in range(len(B)))/len(B)
            d += len(A)/na * (ma - mb)
        ech.append(d)
    ech.sort()
    lo, hi = ech[75], ech[2924]
    verdict = 'AVANTAGE REEL' if lo > 0 else ('DESAVANTAGE' if hi < 0 else 'NON TRANCHE')
    print(f'  {nom:<34} ecart {diff:+.4f} R  IC95 [{lo:+.4f} , {hi:+.4f}]  -> {verdict}')
    print(f'    ({len(communs)} strates horaires communes, {na} retours apparies)')

def main(chemin, etiquette):
    r = charge(chemin)
    for x in r:
        x['R']    = float(x['r_final'])
        x['h']    = int(x['touch_ny'][11:13])
        x['jour'] = x['touch_ny'][:10]
        x['sem']  = __import__('datetime').date(*map(int, x['touch_ny'][:10].split('.'))).weekday()
        x['sp']   = float(x['spread_pts']); x['rp'] = float(x['r_pts'])
        # cout du spread exprime en R : il est preleve a l'entree ET a la sortie
        x['spR']  = (x['sp']/x['rp']) if x['rp'] > 0 else 0.0
        x['Rnet'] = x['R'] - x['spR']
        x['contre'] = float(x['reg_contre_pct']) if x['reg_contre_pct'] not in ('', None) else float('nan')

    ret = [x for x in r if x['code'] != 'HASARD']
    haz = [x for x in r if x['code'] == 'HASARD']

    print('=' * 100)
    print(f'{etiquette} - {len(r)} lignes : {len(ret)} retours dans le canal, {len(haz)} entrees au hasard')
    print('=' * 100)
    print(f"periode : {min(x['jour'] for x in r)} -> {max(x['jour'] for x in r)}")
    print(f"cout du spread : {st.median(x['spR'] for x in ret):.4f} R de median sur les retours "
          f"(spread {st.median(x['sp'] for x in ret):.2f} $, 1 R = {st.median(x['rp'] for x in ret):.1f} $)")
    print()

    print('--- 1. BRUT (avant spread) ---')
    resume('retours dans le canal', [x['R'] for x in ret])
    resume('entrees au hasard', [x['R'] for x in haz])
    print('--- 1 bis. NET (apres spread) ---')
    resume('retours dans le canal', [x['Rnet'] for x in ret])
    resume('entrees au hasard', [x['Rnet'] for x in haz])
    print()
    print("--- 2. ECART RETOURS - HASARD, apparie par heure NY (la ligne qui tranche) ---")
    ecart_apparie([(x['h'], x['R'])    for x in ret], [(x['h'], x['R'])    for x in haz], 'h', 'brut')
    ecart_apparie([(x['h'], x['Rnet']) for x in ret], [(x['h'], x['Rnet']) for x in haz], 'h', 'net de spread')
    print()

    print('--- 3. SEUIL : 50 % ou 100 % du FVG hors canal ? (sur les retours seuls) ---')
    pris = [x for x in ret if not math.isnan(x['contre'])]
    for lab, sel in (('part hors canal >= 50 %',  [x for x in pris if x['contre'] >= 50]),
                     ('part hors canal >= 75 %',  [x for x in pris if x['contre'] >= 75]),
                     ('part hors canal >= 100 %', [x for x in pris if x['contre'] >= 99.99]),
                     ('part hors canal < 50 %',   [x for x in pris if x['contre'] < 50])):
        resume(lab, [x['Rnet'] for x in sel])
    print()

    print('--- 4. LA CONDITION FVG SERT-ELLE ? ---')
    for lab, sel in (('retours SANS FVG',        [x for x in ret if x['code'] == 'SANS_FVG']),
                     ('retours avec FVG (reste)', [x for x in ret if x['code'] != 'SANS_FVG'])):
        resume(lab, [x['Rnet'] for x in sel])
    print()

    print('--- 5. CE QUE LES FILTRES REFUSENT (auraient-ils fait mieux que les trades pris ?) ---')
    for code in sorted(set(x['code'] for x in ret)):
        resume(f'code {code}', [x['Rnet'] for x in ret if x['code'] == code])
    print()

    print('--- 6. PAR HEURE NY (retours seuls, net) ---')
    for h in range(24):
        v = [x['Rnet'] for x in ret if x['h'] == h]
        if len(v) >= 20:
            m = st.mean(v); lo, hi = boot(v, 1500)
            print(f'    {h:02d}h  n={len(v):>4}  {m:+.4f} R  IC95 [{lo:+.4f} , {hi:+.4f}]')
    print()
    print('--- 7. PAR JOUR DE SEMAINE (0=lundi .. 6=dimanche, net) ---')
    for d in range(7):
        v = [x['Rnet'] for x in ret if x['sem'] == d]
        if len(v) >= 20:
            m = st.mean(v); lo, hi = boot(v, 1500)
            print(f'    jour {d}  n={len(v):>4}  {m:+.4f} R  IC95 [{lo:+.4f} , {hi:+.4f}]')
    print()
    print('--- 8. HORS-ECHANTILLON : premiere moitie / seconde moitie ---')
    jours = sorted(set(x['jour'] for x in r)); coupe = jours[len(jours)//2]
    print(f'    coupure au {coupe}')
    for lab, sel in (('1re moitie, retours', [x for x in ret if x['jour'] < coupe]),
                     ('2e moitie, retours',  [x for x in ret if x['jour'] >= coupe]),
                     ('1re moitie, hasard',  [x for x in haz if x['jour'] < coupe]),
                     ('2e moitie, hasard',   [x for x in haz if x['jour'] >= coupe])):
        resume(lab, [x['Rnet'] for x in sel], indent='    ')
    for lab, j in (('1re moitie', lambda x: x['jour'] < coupe), ('2e moitie', lambda x: x['jour'] >= coupe)):
        ecart_apparie([(x['h'], x['Rnet']) for x in ret if j(x)],
                      [(x['h'], x['Rnet']) for x in haz if j(x)], 'h', f'{lab} : ecart net')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else sys.argv[1])
