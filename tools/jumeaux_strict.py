# -*- coding: utf-8 -*-
"""Famille 6 bis du banc canal BTC : deux canaux strictement superposes (accord 2 / 3 / 5 %)."""
import json
import sys
from multiprocessing import Pool
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banc_canal_btc as b  # noqa: E402

M1 = sys.argv[1]
ANS = {'2025': ('2025-01-01', '2026-01-01'), '2026': ('2026-01-01', '2026-12-16')}
CELL = [{'tf': tf, 'periode': p1, 'jumeau': p2, 'accord': acc, 'sl': sl}
        for tf in (1, 5, 15, 60) for (p1, p2) in ((80, 200), (60, 120), (120, 240))
        for acc in (None, 0.02, 0.03, 0.05) for sl in (1.0, 2.0)]
for c in CELL:
    if c['accord'] is None:
        c['jumeau'] = None
_D = {}


def une(args):
    an, cfg = args
    if an not in _D:
        _D[an] = b.charge(M1, b.jour(ANS[an][0]), b.jour(ANS[an][1]))
    return an, cfg, b.mesures(b.simule(_D[an], cfg))


if __name__ == '__main__':
    with Pool(4) as p:
        R = p.map(une, [(an, c) for an in ANS for c in CELL], chunksize=4)
    json.dump([{'an': an, 'cfg': c, 'm': m} for an, c, m in R], open(sys.argv[2], 'w'), indent=1)
