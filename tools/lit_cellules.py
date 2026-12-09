#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lire un balayage : parametres relus DANS le rapport, pas deduits du numero.

    python tools/lit_cellules.py <racine> <EA> <param1> [param2 ...]

N annonce aucun gagnant. Le verdict s ecrit a la main, dans le registre.
"""
import io, os, re, sys, html

racine, ea = sys.argv[1], sys.argv[2]
params = sys.argv[3:]

def lire(p):
    b = io.open(p, "rb").read()
    for e in ("utf-16", "utf-8", "cp1252"):
        try: return b.decode(e)
        except Exception: pass
    return b.decode("cp1252", "replace")

def nombre(s):
    s = s.replace("\xa0", "").replace(" ", "").replace(",", "")
    try: return float(s)
    except Exception: return None

def extrait(p):
    t = html.unescape(re.sub(r"<[^>]+>", "\t", lire(p)))
    d = {}
    for mot in params:
        m = re.search(re.escape(mot) + r"\s*=\s*([-\d.]+)", t)
        if m: d[mot] = float(m.group(1))
    for cle, mots in (("net", ["Total Net Profit", "Profit net total"]),
                      ("pf",  ["Profit Factor", "Facteur de profit"]),
                      ("n",   ["Total Trades", "Transactions totales"])):
        for mot in mots:
            m = re.search(re.escape(mot) + r"[\t\s:]+(-?[\d  \xa0,.]+)", t)
            if m:
                v = nombre(m.group(1))
                if v is not None: d[cle] = v; break
    return d

for fen in ("calibrage", "confirmation", "t3"):
    rep = None
    for cand in (os.path.join(racine, fen), ):
        if os.path.isdir(cand): rep = cand
    if rep is None:
        print("%-13s : absent" % fen); continue
    # le dossier peut contenir un sous-dossier par bras
    cells = []
    for r, dd, ff in os.walk(rep):
        if ea + ".htm" in ff:
            cells.append(os.path.join(r, ea + ".htm"))
    print("\n=== %s  (%d cellules) ===" % (fen.upper(), len(cells)))
    lignes = []
    for h in sorted(cells):
        d = extrait(h); d["c"] = os.path.basename(os.path.dirname(h))
        lignes.append(d)
    if not lignes: continue
    print("  cell  " + "".join("%10s" % p.replace("Inp", "") for p in params)
          + "       net     PF   trades")
    for d in sorted(lignes, key=lambda x: tuple(x.get(p, 0) for p in params)):
        print("  %-5s " % d["c"]
              + "".join("%10.2f" % d.get(p, float("nan")) for p in params)
              + " %9.2f %6.2f %8.0f" % (d.get("net", float("nan")),
                                        d.get("pf", float("nan")),
                                        d.get("n", float("nan"))))
