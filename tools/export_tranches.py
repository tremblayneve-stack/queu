# Export des bougies M1 par TRANCHES, avec attente et reessais.
#
# Pourquoi ne pas utiliser tools/vmodel22_export_mt5.py tel quel : le paquet
# MetaTrader5 ne renvoie que ce que le terminal a deja charge en memoire. Sur un
# terminal qui vient d'ouvrir, une demande d'un an renvoie quelques semaines sans
# erreur -- un export tronque qui passe inapercu (premiere tentative : 100 492
# bougies, deuxieme : 58 633, pour la meme demande d'un an). La demande par
# tranches d'un mois, repetee jusqu'a ce que le compte se stabilise, force le
# terminal a charger chaque segment depuis ses fichiers .hcc.
#
# Le format de sortie est celui attendu par tools/vmodel22_sim.py.
import MetaTrader5 as mt5, datetime as dt, sys, time
from datetime import timezone as tz

SYM   = "BTCUSD"
DEBUT = dt.datetime(2025, 11, 1, tzinfo=tz.utc)
FIN   = dt.datetime(2026, 11, 1, tzinfo=tz.utc)
SORTIE = r"C:\MT5_work\resultats\parite\BTC_M1.csv"

if not mt5.initialize(path=r"C:\MT5_Demo3\terminal64.exe", portable=True):
    print("ECHEC initialize:", mt5.last_error()); sys.exit(1)
mt5.symbol_select(SYM, True)
info = mt5.symbol_info(SYM)
print(f"_Point = {info.point}")

# Amorce : forcer le terminal a ouvrir la serie et a remonter dans l'historique.
for _ in range(3):
    mt5.copy_rates_from(SYM, mt5.TIMEFRAME_M1, DEBUT, 1)
    time.sleep(1)

barres = {}
borne = DEBUT
while borne < FIN:
    suite = min(borne + dt.timedelta(days=31), FIN)
    precedent = -1
    for essai in range(12):
        r = mt5.copy_rates_range(SYM, mt5.TIMEFRAME_M1, borne, suite)
        n = 0 if r is None else len(r)
        if n and n == precedent:      # le compte s'est stabilise
            break
        precedent = n
        if n == 0 or essai < 2:
            time.sleep(2)
    if r is not None:
        for x in r:
            barres[int(x[0])] = x
    print(f"  {borne:%Y-%m-%d} -> {suite:%Y-%m-%d} : {0 if r is None else len(r):>6} bougies "
          f"(cumul {len(barres)})  err={mt5.last_error()[1]}")
    borne = suite

if not barres:
    print("AUCUNE bougie : export impossible."); mt5.shutdown(); sys.exit(2)

cles = sorted(barres)
with open(SORTIE, "w", encoding="utf-8", newline="") as f:
    f.write("<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n")
    for k in cles:
        x = barres[k]
        d = dt.datetime.fromtimestamp(k, tz.utc)
        f.write(f"{d:%Y.%m.%d}\t{d:%H:%M:%S}\t{x[1]:.2f}\t{x[2]:.2f}\t{x[3]:.2f}\t{x[4]:.2f}\t"
                f"{int(x[5])}\t{int(x[7]) if len(x) > 7 else 0}\t{int(x[6])}\n")

a = dt.datetime.fromtimestamp(cles[0], tz.utc); b = dt.datetime.fromtimestamp(cles[-1], tz.utc)
attendu = int((FIN - DEBUT).total_seconds() // 60)
print(f"\n{len(cles)} bougies M1 ecrites dans {SORTIE}")
print(f"  du {a} au {b}")
print(f"  couverture : {100.0*len(cles)/attendu:.1f} % des {attendu} minutes de la periode")
if len(cles) < 0.8 * attendu:
    print("  ATTENTION : export incomplet, la parite portera sur la periode reellement couverte.")
mt5.shutdown()
