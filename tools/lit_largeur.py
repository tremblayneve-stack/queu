#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lire le balayage InpCanalDev x InpCanalPeriode.

Protocole : docs/PREENREGISTREMENT_CSG_LARGEUR_DU_CANAL.md.
Les parametres sont relus DANS le rapport du testeur, pas deduits du numero
de cellule : on ne devine pas l ordre du balayage.
Aucun gagnant n est annonce ici. Le verdict s ecrit a la main.
"""
import io, os, re, sys, html

RACINE = sys.argv[1] if len(sys.argv) > 1 else r"C:\MT5_work\resultats\csg_largeur"
FEN = [("calibrage", "dev_D_largeur"),
       ("confirmation", "dev_conf_D_largeur"),
       ("t3", "dev_t3_D_largeur")]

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
    for cle, mot in (("dev", "InpCanalDev"), ("per", "InpCanalPeriode")):
        m = re.search(mot + r"\s*=\s*([\d.]+)", t)
        if m: d[cle] = float(m.group(1))
    for cle, mots in (("net", ["Total Net Profit", "Profit net total"]),
                      ("pf",  ["Profit Factor", "Facteur de profit"]),
                      ("dd",  ["Equity Drawdown Maximal", "Drawdown maximal"]),
                      ("n",   ["Total Trades", "Transactions totales"])):
        for mot in mots:
            m = re.search(re.escape(mot) + r"[\t\s:]+(-?[\d  \xa0,.]+)", t)
            if m:
                v = nombre(m.group(1))
                if v is not None: d[cle] = v; break
    return d

for nom, dos in FEN:
    rep = os.path.join(RACINE, dos)
    if not os.path.isdir(rep):
        print("%-13s : dossier absent" % nom); continue
    lignes = []
    for c in sorted(os.listdir(rep)):
        h = os.path.join(rep, c, "CANAL_SCALP_GRID_V2.htm")
        if not os.path.exists(h): continue
        d = extrait(h); d["c"] = c
        lignes.append(d)
    print("\n=== %s  (%d cellules) ===" % (nom.upper(), len(lignes)))
    print("  cell   dev  periode        net     PF   trades")
    for d in sorted(lignes, key=lambda x: (x.get("dev", 0), x.get("per", 0))):
        print("  %-5s %5.1f %8.0f %10.2f %6.2f %8.0f" % (
            d["c"], d.get("dev", 0), d.get("per", 0),
            d.get("net", float("nan")), d.get("pf", float("nan")),
            d.get("n", float("nan"))))
print("\nLe calibrage sert a CHOISIR. Seule la confirmation decide.")
