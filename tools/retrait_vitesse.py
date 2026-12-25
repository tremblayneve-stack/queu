import sys, json
from multiprocessing import Pool
sys.path.insert(0, '/home/user/queu/tools')
import banc_canal_btc as b
CELL = {'M1 retour c120 SL1': {'tf': 1, 'periode': 120, 'sl': 1.0},
        'M5 retour c120 SL1': {'tf': 5, 'periode': 120, 'sl': 1.0},
        'M15 retour c120 SL1': {'tf': 15, 'periode': 120, 'sl': 1.0},
        'H1 retour c120 SL1': {'tf': 60, 'periode': 120, 'sl': 1.0},
        'M30 cassure c200': {'mode': 'cassure', 'tf': 30, 'periode': 200, 'sl': 1.5, 'suivi': [1.0, 1.5], 'pente_max': 0.1}}
def run(k):
    m1 = b.charge('/home/user/queu/docs/donnees/BTCUSD_M1.csv.gz', b.jour('2025-01-01'), b.jour('2026-12-16'))
    T = b.simule(m1, dict(b.DEFAUT, **CELL[k]))
    return k, [(x['t'], x['r']) for x in T]
if __name__ == '__main__':
    with Pool(5) as p:
        res = dict(p.map(run, list(CELL)))
    json.dump(res, open(sys.argv[1], 'w'))
