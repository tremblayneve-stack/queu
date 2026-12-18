# Chance d atteindre un objectif de retrait avant la ruine, sur les vrais trades du banc (ordre reel, departs glissants).
import sys, json
sys.path.insert(0, '/home/user/queu/tools')
import banc_canal_btc as b
m1 = b.charge('/home/user/queu/docs/donnees/BTCUSD_M1.csv.gz', b.jour('2025-01-01'), b.jour('2026-12-16'))
CELL = {'retour M15 c120 SL1 (CanalContact)': {'tf': 15, 'periode': 120, 'sl': 1.0},
        'cassure M30 c200 suiveur pente': {'mode': 'cassure', 'tf': 30, 'periode': 200, 'sl': 1.5, 'suivi': [1.0, 1.5], 'pente_max': 0.1},
        'retour M5 c120 SL2': {'tf': 5, 'periode': 120, 'sl': 2.0}}
for nom, cfg in CELL.items():
    T = b.simule(m1, cfg)
    rs = [x['r'] for x in T]
    m = b.mesures(T)
    print('\n%s : %d trades, PF %.2f, R moyen %+.3f' % (nom, len(rs), m['pf'], m['r_moyen']))
    for risque in (2, 5, 10):
        for cible in (1.5, 2.0, 3.0):
            ok = ruine = rien = 0; somme = 0.0
            starts = range(0, len(rs), max(1, len(rs) // 300))
            for s0 in starts:
                s = 1000.0
                fin = None
                for r in rs[s0:]:
                    s += s * risque / 100.0 * r
                    if s >= 1000 * cible: fin = 'ok'; break
                    if s <= 100: fin = 'ruine'; break
                if fin == 'ok': ok += 1; somme += s - 1000
                elif fin == 'ruine': ruine += 1; somme += s - 1000
                else: rien += 1; somme += s - 1000
            n = len(starts)
            print('  risque %2d %%/trade, retrait a x%.1f : objectif %3.0f %%, ruine %3.0f %%, ni l un ni l autre %3.0f %%, moyenne par essai %+5.0f $ sur 1000'
                  % (risque, cible, 100.*ok/n, 100.*ruine/n, 100.*rien/n, somme/n))
