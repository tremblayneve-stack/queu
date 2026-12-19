#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LE REJET SUR MECHE DANS LES PETITS FVG.

Protocole : docs/PREENREGISTREMENT_FVG_PETITS_ECARTS.md, commit de39... .
Ce fichier n invente rien : il reutilise le banc fige `fvg_banc.py`, abaisse le
SEUL parametre que le pre-enregistrement autorise a bouger (fvg_min_atr, de
0,25 a 0,05) et remplace la liste d hypotheses par les six declarees d avance.

    python tools/fvg_petits.py --out docs/resultats/fvg_petits.md
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fvg_banc as B

SEUIL = 0.25   # la frontiere de l EA en service (InpFvgMinATR)
PLANCHER = 0.05

# Les six hypotheses du pre-enregistrement, ni une de plus.
B.HYPOTHESES = [
    ("A_petit", "contact d un FVG frais de taille < 0,25 ATR", "touch",
     lambda e: e["fresh"] and e["size_atr"] < SEUIL),
    ("A_grand", "contact d un FVG frais de taille >= 0,25 ATR (bande actuelle)", "touch",
     lambda e: e["fresh"] and e["size_atr"] >= SEUIL),
    ("J_petit", "LE CAS DE L UTILISATEUR : rejet sur meche dans un FVG < 0,25 ATR", "conf",
     lambda e: e["fresh"] and e["size_atr"] < SEUIL),
    ("J_grand", "rejet sur meche dans un FVG >= 0,25 ATR", "conf",
     lambda e: e["fresh"] and e["size_atr"] >= SEUIL),
    ("J_tout", "rejet sur meche, toutes tailles", "conf",
     lambda e: e["fresh"]),
    ("Z", "controle : A_petit a CONTRESENS", "rev",
     lambda e: e["fresh"] and e["size_atr"] < SEUIL),
]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dossier", default=r"C:\MT5_work\bougies")
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--perm", type=int, default=300)
    ap.add_argument("--min-n", type=int, default=60)
    ap.add_argument("--out")
    a = ap.parse_args(argv)

    B.PARAMS["fvg_min_atr"] = PLANCHER
    csvs = [os.path.join(a.dossier, n) for n in
            ("NAS100_s_M5.csv", "SP500_s_M5.csv", "DJ30_s_M5.csv", "GER40_s_M5.csv")]
    csvs = [c for c in csvs if os.path.exists(c)]
    args = []
    for c in csvs:
        args += ["--csv", c]
    args += ["--boot", str(a.boot), "--perm", str(a.perm), "--min-n", str(a.min_n)]
    if a.out:
        args += ["--out", a.out]
    print("SEUIL DE NAISSANCE ABAISSE : fvg_min_atr %.2f -> %.2f" % (0.25, PLANCHER))
    print("six hypotheses pre-enregistrees, %d instrument(s)" % len(csvs))
    print()
    return B.main(args)


if __name__ == "__main__":
    sys.exit(main())
