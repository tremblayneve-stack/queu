"""
Donnees du tableau de bord : un dict JSON commun au backtest et au mode papier.

    build(res_on, res_off, title)  -> dict pret pour dashboard.html
    write_html(data, path)         -> fichier HTML autonome (donnees integrees)
"""

import json
import math
import os

from .backtest import summarize

HERE = os.path.dirname(os.path.abspath(__file__))


def _clean(x):
    """Remplace NaN / infini par None (JSON valide)."""
    if isinstance(x, float):
        return None if (math.isnan(x) or math.isinf(x)) else round(x, 6)
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    return x


def matrix_payload(model):
    b = model.b
    return dict(edges=b.edges, first_up=b.first_up, centers=b.centers, P=model.matrix(),
                n_obs=model.n_obs(), alpha=model.alpha)


def example_payload(ex, model, step_sec):
    """Fenetre rejouable : serie par pas + loi de la tranche finale a chaque pas."""
    series = []
    n_steps = len(ex["series"])
    for s in ex["series"]:
        n_left = n_steps - s["k"]
        series.append(dict(k=s["k"], t=s["k"] * step_sec, price=s["price"], d=s["d"], p=s["p"], pg=s["pg"],
                           pmkt=s["pmkt"], ask_up=s["ask_up"], ask_dn=s["ask_dn"], worst=s["worst"],
                           lmax=s["lmax"], dist=model.end_distribution(s["d"], n_left),
                           acts=[{k: v for k, v in a.items()} for a in s["acts"]]))
    return dict(i=ex["i"], ref=ex["ref"], up=ex["up"], pnl=ex["pnl"], final=ex["final"], book=ex["book"],
                series=series)


def build(res_on, res_off, title="Backtest", scenario=""):
    s_on, s_off = summarize(res_on), summarize(res_off)
    for s in (s_on, s_off):
        s.pop("pnl_hist_full", None)
    p = res_on["params"]
    data = dict(mode="BACKTEST", title=title, scenario=scenario, params=p,
                summary=s_on, summary_off=s_off, matrix=matrix_payload(res_on["model"]),
                examples=[example_payload(e, res_on["model"], p["step_sec"]) for e in res_on["examples"]])
    return _clean(data)


def write_html(data, path):
    with open(os.path.join(HERE, "dashboard.html"), encoding="utf-8") as f:
        tpl = f.read()
    payload = json.dumps(data, separators=(",", ":"))
    html = tpl.replace("/*__DATA__*/null", payload)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path
