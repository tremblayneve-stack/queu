"""
Donnees reelles (LECTURE SEULE) et mode papier.

AUCUN ordre reel n'est envoye par ce module. Passer des ordres sur Polymarket
demande de signer avec la cle privee d'un portefeuille (CLOB, EIP-712) : c'est un
choix de l'utilisateur, a faire en connaissance de cause et apres avoir verifie
que Polymarket lui est accessible et legal la ou il vit.

Points d'acces publics utilises (sans cle) -- A VERIFIER sur le poste, ils n'ont pas
pu etre testes depuis l'environnement de developpement (reseau ferme) :
  BTC (seconde)  https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1s
  BTC (minute)   https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=60
  BTC (direct)   https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT
                 https://api.coinbase.com/v2/prices/BTC-USD/spot
  Marches        https://gamma-api.polymarket.com/markets?slug=<slug>
                 slug suppose : btc-updown-5m-<debut de la fenetre, secondes Unix>
  Carnet         https://clob.polymarket.com/book?token_id=<jeton>
  Historique     https://clob.polymarket.com/prices-history?market=<jeton>&startTs=&endTs=&fidelity=1

Attention : Polymarket regle ces marches sur le flux Chainlink BTC/USD, pas sur Binance.
Le prix Binance n'est qu'une approximation du prix de reglement.
"""

import bisect
import csv
import http.server
import json
import math
import os
import shutil
import socketserver
import threading
import time
import urllib.request

from .backtest import book_levels
from .model import Buckets, EwmaVol, GaussianModel, MarkovModel
from .strategy import Params, Trader

UA = {"User-Agent": "quant-markov-floor/1.0"}
GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
SLUG = "btc-updown-5m-{ts}"


def get_json(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


# ======================================================================== analyse des reponses
def parse_binance_klines(rows):
    """[(t_sec, close)] depuis /api/v3/klines."""
    return [(int(r[0]) // 1000, float(r[4])) for r in rows]


def parse_coinbase_candles(rows):
    """[(t_sec, close)] depuis /products/BTC-USD/candles ([time, low, high, open, close, volume], du plus recent)."""
    return sorted((int(r[0]), float(r[4])) for r in rows)


def parse_market(m):
    """Jetons Up / Down d'un marche gamma. -> {"up": id, "down": id, "question": ...} ou None."""
    if isinstance(m, list):
        m = m[0] if m else None
    if not m:
        return None
    ids = m.get("clobTokenIds")
    outs = m.get("outcomes")
    ids = json.loads(ids) if isinstance(ids, str) else ids
    outs = json.loads(outs) if isinstance(outs, str) else outs
    if not ids or not outs or len(ids) != len(outs):
        return None
    tok = {}
    for o, i in zip(outs, ids):
        lo = str(o).lower()
        if lo in ("up", "yes"):
            tok["up"] = i
        elif lo in ("down", "no"):
            tok["down"] = i
    if "up" not in tok or "down" not in tok:
        return None
    tok["question"] = m.get("question", "")
    # Bareme des frais : la documentation officielle demande de le LIRE ici
    # plutot que de le coder en dur. Verifie le 2026-12-03 sur un vrai marche :
    # feeSchedule = {'exponent': 1, 'rate': 0.05, 'takerOnly': True,
    # 'rebateRate': 0.2}, feeType = 'crypto_btc_5m_15m_fees'.
    bar = m.get("feeSchedule") or {}
    if isinstance(bar, str):
        try:
            bar = json.loads(bar)
        except ValueError:
            bar = {}
    if m.get("feesEnabled") is False:
        tok["fee_rate"] = 0.0
    elif "rate" in bar:
        tok["fee_rate"] = float(bar["rate"])
    tok["fee_exponent"] = float(bar.get("exponent", 1.0))
    tok["fee_taker_only"] = bool(bar.get("takerOnly", True))
    # Contraintes du carnet : pas de prix et taille minimale d un ordre.
    if m.get("orderPriceMinTickSize") is not None:
        tok["tick"] = float(m["orderPriceMinTickSize"])
    if m.get("orderMinSize") is not None:
        tok["min_size"] = float(m["orderMinSize"])
    # La source de reglement n est PAS un prix spot : c est une moyenne
    # ponderee par le temps sur 60 s, publiee par Chainlink.
    tok["resolution_source"] = m.get("resolutionSource", "")
    # ISSUE OFFICIELLE. Pour un marche resolu, gamma rend outcomePrices :
    # ["1","0"] = Up, ["0","1"] = Down. On n a donc PAS besoin d approximer le
    # reglement par le prix Binance -- on a la verite, et on peut mesurer
    # l ecart entre les deux (priorite 3 de la mission).
    pr = m.get("outcomePrices")
    if isinstance(pr, str):
        try:
            pr = json.loads(pr)
        except ValueError:
            pr = None
    tok["closed"] = bool(m.get("closed"))
    if pr and len(pr) == len(outs):
        par_issue = {}
        for o, v in zip(outs, pr):
            try:
                par_issue[str(o).lower()] = float(v)
            except (TypeError, ValueError):
                pass
        if "up" in par_issue and par_issue["up"] in (0.0, 1.0):
            tok["outcome_up"] = int(par_issue["up"])
    return tok


def parse_book(js):
    """Niveaux d'achat [(prix, taille)] tries par prix croissant, depuis /book."""
    return sorted((float(a["price"]), float(a["size"])) for a in js.get("asks", []))


def parse_history(js):
    return sorted((int(h["t"]), float(h["p"])) for h in js.get("history", []))


# ======================================================================== telechargements
def download_btc(start, end, out, source="binance", pause=0.2, log=print):
    """Prix BTC (cloture par seconde avec Binance 1s, par minute avec Coinbase) -> CSV t,price."""
    rows = []
    if source == "binance":
        cur = start * 1000
        while cur < end * 1000:
            js = get_json("https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1s&startTime=%d&endTime=%d"
                          "&limit=1000" % (cur, end * 1000))
            page = parse_binance_klines(js)
            if not page:
                break
            rows += page
            cur = (page[-1][0] + 1) * 1000
            if len(rows) % 86400 < 1000:
                log("  BTC : %d secondes" % len(rows))
            time.sleep(pause)
    else:
        cur = start
        while cur < end:
            stop = min(end, cur + 300 * 60)
            js = get_json("https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=60&start=%s&end=%s" % (
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(cur)), time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(stop))))
            rows += parse_coinbase_candles(js)
            cur = stop
            time.sleep(pause)
    rows = sorted(dict(rows).items())
    with open(out, "w", newline="") as f:
        f.write("t,price\n")
        for t, p in rows:
            f.write("%d,%.2f\n" % (t, p))
    return len(rows)


def load_btc(path):
    with open(path) as f:
        rd = csv.reader(f)
        next(rd, None)
        return [(int(r[0]), float(r[1])) for r in rd if r]


def find_market(ts, slug=SLUG, closed=None):
    """Marche d une fenetre. -> dict de parse_market, ou None.

    ATTENTION, defaut trouve le 2026-12-03 : gamma ne rend que les marches
    OUVERTS quand on ne precise rien. Sans `closed=true`, aucune fenetre passee
    n est trouvee -- `download_polymarket` rendait donc zero point sur tout
    historique. Verifie : la fenetre de la veille rend 0 marche sans le drapeau
    et 1 avec.

    closed=None  : on essaie ouvert, puis clos. Correct dans tous les cas, deux
                   appels quand la fenetre est passee.
    closed=True  : directement les marches clos (telechargement d historique).
    closed=False : uniquement les marches ouverts (mode papier, un seul appel).
    """
    base = "%s/markets?slug=%s" % (GAMMA, slug.format(ts=ts))
    essais = [base] if closed is False else (
        [base + "&closed=true"] if closed is True else [base, base + "&closed=true"])
    for url in essais:
        try:
            m = parse_market(get_json(url))
        except Exception:
            m = None
        if m:
            return m
    return None


def download_polymarket(start, end, out, window_sec=300, slug=SLUG, pause=0.15, log=print):
    """Historique minute du jeton Up de chaque fenetre -> CSV start,t,p_up."""
    n = 0
    with open(out, "w", newline="") as f:
        f.write("start,t,p_up\n")
        issues = open(out.rsplit(".", 1)[0] + "_issues.csv", "w", newline="")
        issues.write("start,outcome_up\n")
        ts = (start // window_sec) * window_sec
        while ts < end:
            m = find_market(ts, slug, closed=True)
            if m and "outcome_up" in m:
                issues.write("%d,%d\n" % (ts, m["outcome_up"]))
            if m:
                try:
                    hist = parse_history(get_json("%s/prices-history?market=%s&startTs=%d&endTs=%d&fidelity=1" % (
                        CLOB, m["up"], ts - 60, ts + window_sec + 60)))
                except Exception:
                    hist = []
                # DEFAUT TROUVE le 2026-12-03 : ce filtre etait `ts <= t`, donc
                # il jetait le dernier prix connu AVANT le debut de la fenetre.
                # Or `real_windows` exige au pas 0 une cotation deja connue
                # (`tt <= t`) : sur 288 fenetres telechargees, UNE SEULE etait
                # reconstituee. L historique Polymarket est a la minute et son
                # premier point tombe quelques secondes avant ou apres le debut,
                # d ou la marge de 60 s -- la meme que celle deja demandee a
                # l API juste au-dessus (`startTs = ts - 60`).
                for t, p in hist:
                    if ts - window_sec // 5 <= t < ts + window_sec:
                        f.write("%d,%d,%.4f\n" % (ts, t, p))
                        n += 1
            if (ts // window_sec) % 288 == 0:
                log("  Polymarket : %s, %d points" % (time.strftime("%Y-%m-%d", time.gmtime(ts)), n))
            ts += window_sec
            time.sleep(pause)
        issues.close()
    return n


def load_polymarket(path):
    by = {}
    with open(path) as f:
        rd = csv.reader(f)
        next(rd, None)
        for r in rd:
            if r:
                by.setdefault(int(r[0]), []).append((int(r[1]), float(r[2])))
    return {k: sorted(v) for k, v in by.items()}


def real_windows(btc, pm, window_sec=300, step_sec=60, half_spread=0.01,
                 depth=(100, 200, 400), issues=None, twap_sec=60):
    """
    Fenetres de backtest a partir des VRAIES donnees : prix BTC aux pas de la fenetre,
    probabilite du marche = dernier prix du jeton Up connu a chaque pas (historique minute).
    Le carnet historique n'existe pas : prix d'achat = prix + demi-ecart suppose, profondeur supposee.
    Hypotheses a garder en tete : resultat optimiste si l'ecart reel etait plus large.
    """
    ts = [t for t, _ in btc]
    px = [p for _, p in btc]
    cum = [0.0]
    for v in px:
        cum.append(cum[-1] + v)

    def price_at(t):
        i = bisect.bisect_right(ts, t) - 1
        return px[i] if i >= 0 and t - ts[i] <= 120 else None

    def twap(t, duree):
        """Moyenne des prix sur [t - duree, t] : la forme que Chainlink annonce."""
        a = bisect.bisect_right(ts, t - duree) - 1
        b = bisect.bisect_right(ts, t) - 1
        if a < 0 or b < 0 or b <= a or (b - a) < duree * 0.6:
            return None
        return (cum[b + 1] - cum[a + 1]) / float(b - a)

    def issue(start, ref, fin):
        """Issue de la fenetre, par ordre de fiabilite MESUREE le 2026-12-03 :

        1. l issue OFFICIELLE du marche resolu (outcomePrices), quand on l a ;
        2. sinon la moyenne 60 s aux deux bouts : 1,05 % de desaccord avec
           l officielle sur 287 fenetres ;
        3. sinon le dernier prix : 12,15 % de desaccord, soit une fenetre sur
           huit reglee a l envers. A ne pas utiliser si on peut l eviter.

        Les desaccords se concentrent sur les petits mouvements : 73 % de
        fautes quand le prix bouge de 2 a 5 $ en cinq minutes, contre 4,9 %
        au-dela de 25 $.
        """
        if issues and start in issues:
            return bool(issues[start]), 'officielle'
        a, b = twap(start, twap_sec), twap(start + window_sec, twap_sec)
        if a is not None and b is not None:
            return (b >= a), 'moyenne %ds' % twap_sec
        return (fin >= ref), 'dernier prix'

    out = []
    n_steps = window_sec // step_sec
    for start in sorted(pm):
        hist = pm[start]
        ref = price_at(start)
        end_p = price_at(start + window_sec)
        if ref is None or end_p is None:
            continue
        prices, asks, pmk = [], [], []
        ok = True
        for k in range(n_steps + 1):
            t = start + k * step_sec
            p = price_at(t) if k < n_steps else end_p
            if p is None:
                ok = False
                break
            prices.append(p)
            if k == n_steps:
                break
            known = [q for (tt, q) in hist if tt <= t]
            if not known:
                ok = False
                break
            q = min(0.99, max(0.01, known[-1]))
            pmk.append(q)
            asks.append({"up": book_levels(q, half_spread, depth), "down": book_levels(1 - q, half_spread, depth)})
        if ok:
            up, src = issue(start, ref, end_p)
            out.append(dict(start=start, ref=ref, prices=prices, asks=asks, p_mkt=pmk,
                            p_true=pmk, up=up, reglement=src))
    return out


# ======================================================================== mode papier
def spot_price():
    for url, f in (("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT", lambda j: float(j["price"])),
                   ("https://api.coinbase.com/v2/prices/BTC-USD/spot", lambda j: float(j["data"]["amount"]))):
        try:
            return f(get_json(url, timeout=5))
        except Exception:
            continue
    return None


def serve(directory, port):
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=directory, **k)  # noqa: E731
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def paper(out, minutes=60, params=None, train_btc=None, port=8765, bankroll=1000.0, slug=SLUG, log=print):
    """
    Mode papier : vrais prix BTC et vrais carnets Polymarket, ordres SIMULES.
    Ecrit out/state.json a chaque pas ; out/dashboard.html le lit (http://127.0.0.1:port).
    """
    from .report import _clean, matrix_payload
    p = params or Params()
    os.makedirs(out, exist_ok=True)
    shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.html"),
                os.path.join(out, "dashboard.html"))
    model = MarkovModel(Buckets(), alpha=p.alpha, decay=p.decay)
    vol = EwmaVol(p.vol_halflife_steps)
    if train_btc:
        series = load_btc(train_btc)
        step_px = {}
        for t, px in series:
            step_px[(t // p.step_sec) * p.step_sec] = px
        keys = sorted(step_px)
        for a, b in zip(keys, keys[1:]):
            vol.update(math.log(step_px[b] / step_px[a]))
        n = p.window_sec // p.step_sec
        for w0 in range((keys[0] // p.window_sec + 1) * p.window_sec, keys[-1] - p.window_sec, p.window_sec):
            pts = [step_px.get(w0 + k * p.step_sec) for k in range(n + 1)]
            if None in pts or vol.sigma() <= 0:
                continue
            model.observe_path([math.log(x / pts[0]) / vol.sigma() for x in pts])
        log("Entrainement : %d transitions, sigma pas %.2e" % (model.n_obs(), vol.sigma()))
    srv = serve(out, port)
    log("Tableau de bord : http://127.0.0.1:%d/dashboard.html  (Ctrl+C pour arreter)" % port)
    trader = Trader(p, bankroll)
    gauss = GaussianModel()
    windows, examples = [], []
    t_end = time.time() + minutes * 60
    last_px = None
    last_step_px = None
    cur = None
    try:
        while time.time() < t_end:
            now = int(time.time())
            w0 = (now // p.window_sec) * p.window_sec
            k = (now - w0) // p.step_sec
            px = spot_price()
            if px is None:
                time.sleep(1)
                continue
            if cur is None or cur["start"] != w0:
                if cur is not None and cur["series"]:
                    up = (last_px or cur["ref"]) >= cur["ref"]
                    pnl = trader.settle(up)
                    windows.append(dict(i=len(windows), day=cur["start"] // 86400, pnl=pnl, cost=trader.w.book.cost,
                                        entries=sum(1 for a in trader.w.log if a["type"] == "ENTREE"),
                                        hedges=sum(1 for a in trader.w.log if a["type"] == "COUVERTURE"),
                                        worst=trader.w.book.worst_loss(), up=up, bankroll=trader.bankroll,
                                        traded=trader.w.book.cost > 0))
                    cur.update(up=up, pnl=pnl, final=last_px)
                    model.observe_path(cur["ds"])
                    model.end_window()
                trader.new_window()
                cur = dict(start=w0, ref=px, market=find_market(w0, slug), series=[], ds=[], done=set(), up=None,
                           pnl=0.0, final=px, i=len(windows))
                examples = (examples + [cur])[-6:]
                log("Fenetre %s : marche %s" % (time.strftime("%H:%M", time.gmtime(w0)),
                                                 cur["market"]["question"] if cur["market"] else "INTROUVABLE"))
            last_px = px
            n_steps = p.window_sec // p.step_sec
            if k not in cur["done"] and k < n_steps and vol.sigma() <= 0:   # demarrage a froid
                cur["done"].add(k)
                if last_step_px is not None:
                    vol.update(math.log(px / last_step_px))
                last_step_px = px
            if k not in cur["done"] and k < n_steps and vol.sigma() > 0 and cur["market"]:
                cur["done"].add(k)
                if last_step_px is not None:                       # volatilite : rendements d'UN pas
                    vol.update(math.log(px / last_step_px))
                last_step_px = px
                d = math.log(px / cur["ref"]) / vol.sigma()
                cur["ds"].append(d)
                try:
                    asks = {"up": parse_book(get_json("%s/book?token_id=%s" % (CLOB, cur["market"]["up"]))),
                            "down": parse_book(get_json("%s/book?token_id=%s" % (CLOB, cur["market"]["down"])))}
                except Exception:
                    asks = {"up": [], "down": []}
                pm = model.p_up(d, n_steps - k)
                pg = gauss.p_up(d, n_steps - k)
                acts = trader.step(now, n_steps - k, pm if p.use_markov else pg, asks)
                # probabilite implicite du marche : milieu entre l'achat de Up et 1 - achat de Down
                mid = ((asks["up"][0][0] + 1 - asks["down"][0][0]) / 2) if asks["up"] and asks["down"] else None
                cur["series"].append(dict(k=k, t=k * p.step_sec, price=px, d=d, p=pm, pg=pg, pmkt=mid,
                                          ask_up=asks["up"][0][0] if asks["up"] else None,
                                          ask_dn=asks["down"][0][0] if asks["down"] else None,
                                          worst=trader.w.book.worst_loss(),
                                          lmax=None if math.isinf(trader.w.l_max) else trader.w.l_max,
                                          dist=model.end_distribution(d, n_steps - k), acts=acts))
                for a in acts:
                    log("  %s %s %d jetons, $%.2f" % (a["type"], a["side"].upper(), a["qty"], a["cost"]))
            state = dict(mode="PAPIER", title="Mode papier (ordres simules)", scenario="Polymarket en direct",
                         params=p.__dict__, matrix=matrix_payload(model),
                         summary=_live_summary(windows, bankroll, trader.bankroll), summary_off=None,
                         examples=[dict(i=e["i"], ref=e["ref"], up=e["up"], pnl=e["pnl"], final=e["final"], book={},
                                        series=e["series"]) for e in examples if e["series"]])
            tmp = os.path.join(out, "state.json.tmp")
            with open(tmp, "w") as f:
                json.dump(_clean(state), f)
            # Sous Windows, os.replace echoue si le serveur HTTP est en train de
            # servir state.json a la page (PermissionError, WinError 5) : le mode
            # papier s arretait donc des qu on REGARDAIT son tableau de bord. On
            # reessaie brievement, puis on saute ce tic plutot que de mourir --
            # le suivant ecrira une seconde plus tard.
            for essai in range(5):
                try:
                    os.replace(tmp, os.path.join(out, "state.json"))
                    break
                except OSError:
                    if essai == 4:
                        log("  (image du tableau de bord sautee : fichier occupe)")
                    else:
                        time.sleep(0.05)
            time.sleep(1)
    finally:
        srv.shutdown()
    return windows


def _live_summary(windows, start, end):
    pnls = [w["pnl"] for w in windows]
    eq, curve = 0.0, []
    for x in pnls:
        eq += x
        curve.append(round(eq, 2))
    traded = [w for w in windows if w["traded"]]
    return dict(windows=len(windows), traded=len(traded), entries=sum(w["entries"] for w in windows),
                hedges=sum(w["hedges"] for w in windows), pnl_total=round(sum(pnls), 2),
                pnl_mean=sum(pnls) / len(pnls) if pnls else 0.0, ci=[None, None],
                hit=sum(1 for w in traded if w["pnl"] > 0) / len(traded) if traded else None,
                roi=sum(pnls) / max(1e-9, sum(w["cost"] for w in windows)), max_dd=min([0.0] + [c - max(curve[:i + 1]) for i, c in enumerate(curve)]),
                sd=None, worst_window=min(pnls) if pnls else 0.0, n_required=None, curve=curve,
                pnl_hist=[w["pnl"] for w in traded], bankroll_start=start, bankroll_end=end,
                calibration={n: dict(brier=None, logloss=None, rel=[]) for n in ("markov", "gauss", "marche")})
