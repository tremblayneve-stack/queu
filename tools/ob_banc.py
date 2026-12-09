#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L ORDER BLOCK CONTRE LE FVG, sur le banc fige.

Protocole : docs/PREENREGISTREMENT_OB_CONTRE_FVG.md.

Ce fichier n invente pas de definition. La detection d order block est le
portage exact de la boucle BuildOB de MQL5/Experts/Queu/FvgLiquidityEngine.mq5 :
cassure de structure sur un swing M15, puis premiere bougie de couleur opposee
dans les dix bougies qui la precedent, zone = son haut et son bas.

Les order blocks sont deposes dans LA MEME liste que les FVG, donc ils passent
par le meme apply(), le meme confirm(), les memes sorties, le meme bootstrap
par journees et la meme reference HASARD. La seule chose qui change entre les
deux familles est la definition de la zone. C est tout l interet.

    python tools/ob_banc.py --out docs/resultats/ob_contre_fvg.md
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fvg_banc as B                                                  # noqa: E402

BOUGIES = r"C:\MT5_work\bougies"
INSTRUMENTS = ["NAS100_s_M5", "SP500_s_M5", "DJ30_s_M5", "GER40_s_M5"]


class EngineOB(B.Engine):
    """Le moteur du banc, plus la detection d order block de l EA."""

    def __init__(self, bars, point, p=None):
        super().__init__(bars, point, p)
        self.ob_sh = 0.0          # dernier swing haut M15
        self.ob_sl = 0.0          # dernier swing bas M15
        self.ob_shb = True        # deja casse ?
        self.ob_slb = True
        self.n_ob = 0

    def features(self, f, i):
        d = super().features(f, i)
        d["zone"] = f.get("zone", "fvg")
        return d

    def on_m15(self, k):
        super().on_m15(k)                        # FVG, pivots, sweeps, pools
        bars, p = self.m15.bars, self.p
        L = p["piv_m15"]
        a15 = self.atr15.v
        if not self.atr15.ready() or a15 <= 0:
            return

        # 1) un pivot se confirme L bougies apres coup : il devient le swing courant
        q = k - L
        if q - L >= 0:
            if B.pivot_at(bars, q, L, True):
                self.ob_sh, self.ob_shb = bars[q][2], False
            if B.pivot_at(bars, q, L, False):
                self.ob_sl, self.ob_slb = bars[q][3], False

        # 2) cassure de structure a la bougie k, chaque swing une seule fois
        b = bars[k]
        close_t = b[0] + 900
        for d in (1, -1):
            if d > 0:
                brk = (not self.ob_shb) and self.ob_sh > 0 and b[4] > self.ob_sh
            else:
                brk = (not self.ob_slb) and self.ob_sl > 0 and b[4] < self.ob_sl
            if not brk:
                continue
            if d > 0:
                self.ob_shb = True
            else:
                self.ob_slb = True

            # 3) premiere bougie de couleur OPPOSEE dans les 10 qui precedent
            for q2 in range(k - 1, max(k - 11, -1), -1):
                c = bars[q2]
                opp = (c[4] < c[1]) if d > 0 else (c[4] > c[1])
                if not opp:
                    continue
                top, bot = c[2], c[3]
                if top <= bot:
                    break
                # meme bande de taille que les FVG : declare d avance
                if not (p["fvg_min_atr"] * a15 <= top - bot <= p["fvg_max_atr"] * a15):
                    break
                span = p["sweep_lookback"] * 900
                self.fvg15.append(dict(
                    d=d, top=top, bot=bot, created=close_t, sec=900,
                    state=0, fill=0.0, touches=0, size_atr=(top - bot) / a15,
                    zone="ob",
                    sweep=any(s[1] == -d and s[0] <= close_t and close_t - s[0] <= span
                              for s in self.sweeps),
                ))
                self.n_ob += 1
                break


def est(z):
    """Predicat de famille : les evenements FVG n ont pas toujours la cle."""
    return lambda e: e.get("zone", "fvg") == z


B.HYPOTHESES = [
    ("A_fvg", "FVG M15 frais, premier contact", "touch",
     lambda e: e["fresh"] and e.get("zone", "fvg") == "fvg"),
    ("A_ob", "ORDER BLOCK M15 frais, premier contact", "touch",
     lambda e: e["fresh"] and e.get("zone") == "ob"),
    ("J_fvg", "FVG frais + confirmation M5", "conf",
     lambda e: e["fresh"] and e.get("zone", "fvg") == "fvg"),
    ("J_ob", "ORDER BLOCK frais + confirmation M5", "conf",
     lambda e: e["fresh"] and e.get("zone") == "ob"),
    ("E_ob", "OB frais + tendance H1 dans le sens", "touch",
     lambda e: e["fresh"] and e.get("zone") == "ob" and e["trend"]),
    ("H_ob", "OB frais + chasse opposee dans les 3 h", "touch",
     lambda e: e["fresh"] and e.get("zone") == "ob" and e["recent"]),
    ("Z_ob", "controle : OB frais a CONTRESENS", "rev",
     lambda e: e["fresh"] and e.get("zone") == "ob"),
    ("Z", "controle : FVG frais a CONTRESENS", "rev",
     lambda e: e["fresh"] and e.get("zone", "fvg") == "fvg"),
]
B.Engine = EngineOB


def main():
    args = sys.argv[1:]
    if not any(a == "--csv" for a in args):
        for n in INSTRUMENTS:
            p = os.path.join(BOUGIES, n + ".csv")
            if os.path.exists(p):
                args += ["--csv", p]
    return B.main(args)


if __name__ == "__main__":
    sys.exit(main())
