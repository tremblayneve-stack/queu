# OPTIMISATION OPTUNA du seuil "part du FVG hors canal" et de l'echelle du canal,
# avec le controle qui rend le resultat interpretable.
#
# POURQUOI CE PROTOCOLE
#
# L'ecart brut mesure entre les retours dans le canal et la reference aleatoire
# vaut entre -0.076 et +0.009 R selon l'echelle, avec une erreur type d'environ
# 0.025 R. Autrement dit : il n'y a pas de signal franc. Dans ces conditions,
# balayer des centaines de configurations trouvera TOUJOURS des optima flatteurs
# -- ce sont les maxima d'un echantillon de bruit. Une optimisation nue ne
# prouverait donc rien.
#
# Trois garde-fous, appliques ici :
#
#  1. SELECTION SUR LA PREMIERE MOITIE SEULEMENT. La seconde moitie n'est jamais
#     vue par Optuna ; elle ne sert qu'a evaluer la configuration retenue.
#
#  2. CONTROLE PAR PERMUTATION. La meme recherche, avec le meme nombre d'essais
#     et le meme echantillonneur, est relancee sur des jeux ou les RESULTATS ont
#     ete melanges au hasard entre les retours. Les caracteristiques (part hors
#     canal, ATR, heure, spread) gardent leur distribution exacte, mais tout lien
#     avec le resultat est detruit. Chaque relance donne "le meilleur resultat
#     qu'une recherche de cette taille trouve dans du bruit pur", et surtout ce
#     que cet optimum vaut ensuite hors echantillon.
#     C'est la distribution de reference. Si l'optimum reel ne la depasse pas,
#     il n'y a rien.
#
#  3. L'OPTIMISATION TOURNE SUR LES TRADES FICTIFS, pas sur des relances du
#     testeur. Chaque retour dans le canal est deja mesure avec sa part hors
#     canal, son ATR, son spread, son heure et son resultat sous une regle fixe
#     et identique pour tous. Evaluer une configuration = selectionner un
#     sous-ensemble et en faire la moyenne. Des milliers d'essais en quelques
#     minutes, au lieu de huit minutes par configuration dans le testeur.
#
# CE QUE CETTE ETUDE NE PEUT PAS FAIRE : creer un avantage. Elle peut seulement
# dire si un sous-ensemble des retours se comporte mieux que le bruit ne
# l'expliquerait.
import csv, sys, math, random, json
import numpy as np
import optuna

optuna.logging.set_verbosity(optuna.logging.WARNING)
GRAINE = 20261129
N_ESSAIS = 1500
N_NULS   = 20
N_MIN    = 150          # un sous-ensemble plus petit n'est pas evaluable

FICHIERS = {
    'M5':  r'C:\MT5_work\resultats\btc_20261129_A\VMBTC_shadow.csv',
    'M10': r'C:\MT5_work\resultats\btc_20261129_D\VMBTC_shadow.csv',
    'M15': r'C:\MT5_work\resultats\btc_20261129_G\VMBTC_shadow.csv',
    'M30': r'C:\MT5_work\resultats\btc_20261129_H\VMBTC_shadow.csv',
}
CANAUX = list(FICHIERS)
TF_FVG = ['M5', 'M15', 'M30', 'H1']


def charge(chemin):
    """Retours dans le canal uniquement, en tableaux numpy."""
    lig = []
    with open(chemin, encoding='utf-8-sig') as f:
        for x in csv.DictReader(f, delimiter=';'):
            if x['code'] == 'HASARD':
                continue
            if x['reg_contre_pct'] in ('', None):
                continue
            rp = float(x['r_pts']); atr = float(x['atr_m5_pts'])
            if rp <= 0 or atr <= 0:
                continue
            sp = float(x['spread_pts'])
            lig.append((
                float(x['reg_contre_pct']),      # 0 part du FVG hors canal
                rp / atr,                         # 1 stop en ATR M5
                100.0 * sp / rp,                  # 2 spread en % de 1 R
                int(x['touch_ny'][11:13]),        # 3 heure NY
                __import__('datetime').date(*map(int, x['touch_ny'][:10].split('.'))).weekday(),
                float(x['r_final']) - sp / rp,    # 5 resultat NET en R
                TF_FVG.index(x['fvg_tf']) if x['fvg_tf'] in TF_FVG else -1,
                int(x['touch_ny'][:4] + x['touch_ny'][5:7] + x['touch_ny'][8:10]),  # 7 date
            ))
    a = np.array(lig, dtype=float)
    return {'contre': a[:, 0], 'sl': a[:, 1], 'sp': a[:, 2], 'h': a[:, 3].astype(int),
            'wd': a[:, 4].astype(int), 'R': a[:, 5], 'fvg': a[:, 6].astype(int),
            'date': a[:, 7].astype(int)}


DON = {k: charge(v) for k, v in FICHIERS.items()}

# Coupure chronologique commune aux quatre echelles.
toutes = np.concatenate([DON[k]['date'] for k in CANAUX])
COUPE = int(np.median(np.unique(toutes)))
print(f"coupure chronologique : {COUPE} "
      f"({sum((DON[k]['date'] < COUPE).sum() for k in CANAUX)} retours en apprentissage, "
      f"{sum((DON[k]['date'] >= COUPE).sum() for k in CANAUX)} en validation)")
for k in CANAUX:
    print(f"   {k:<4} {len(DON[k]['R']):>5} retours")


def masque(d, p):
    """Le sous-ensemble de retours que la configuration p retient."""
    m = d['contre'] >= p['seuil']
    m &= (d['sl'] >= p['sl_min']) & (d['sl'] <= p['sl_max'])
    m &= d['sp'] <= p['sp_max']
    if not p['weekend']:
        m &= d['wd'] < 5
    if p['fenetre']:
        m &= (d['h'] >= p['h_min']) & (d['h'] < p['h_max'])
    if p['fvg_min'] > 0:
        m &= d['fvg'] >= p['fvg_min']
    return m


def evalue(p, R_par_canal, bornes, plancher=True):
    """plancher=True : refuse les sous-ensembles trop petits. A n'utiliser QUE
    pendant la selection. En validation il faut mesurer ce que la configuration
    retenue donne reellement, meme sur peu de retours -- sinon les relances sur
    bruit, qui choisissent souvent des tranches tres etroites, renvoient toutes
    le code de refus et la distribution de reference devient inutilisable.
    C'est exactement le defaut qu'avait la premiere version de ce script."""
    d = DON[p['canal']]
    R = R_par_canal[p['canal']]
    m = masque(d, p) & bornes[p['canal']]
    n = int(m.sum())
    if plancher:
        # Pendant la selection, un sous-ensemble vide ou trop petit doit etre
        # une MAUVAISE valeur, pas un nan : un nan fait echouer l'essai au lieu
        # de le classer, et l'echantillonneur TPE n'apprend rien de cet echec.
        return (-9.0, n) if n < max(N_MIN, 1) else (float(R[m].mean()), n)
    return (float('nan'), 0) if n == 0 else (float(R[m].mean()), n)


def espace(tr):
    p = {
        'canal':   tr.suggest_categorical('canal', CANAUX),
        'seuil':   tr.suggest_int('seuil', 0, 100, step=5),
        'sl_min':  tr.suggest_float('sl_min', 1.0, 2.0, step=0.1),
        'sl_max':  tr.suggest_float('sl_max', 2.0, 3.0, step=0.1),
        'sp_max':  tr.suggest_float('sp_max', 4.0, 30.0, step=1.0),
        'weekend': tr.suggest_categorical('weekend', [True, False]),
        'fenetre': tr.suggest_categorical('fenetre', [True, False]),
        'fvg_min': tr.suggest_int('fvg_min', 0, 3),
    }
    if p['fenetre']:
        p['h_min'] = tr.suggest_int('h_min', 0, 20)
        p['h_max'] = tr.suggest_int('h_max', p['h_min'] + 2, 24)
    else:
        p['h_min'], p['h_max'] = 0, 24
    return p


def cherche(R_par_canal, graine, etiquette=''):
    """Selectionne sur la 1re moitie, rend la valeur hors echantillon de l'optimum."""
    app = {k: DON[k]['date'] < COUPE for k in CANAUX}
    val = {k: DON[k]['date'] >= COUPE for k in CANAUX}

    def objectif(tr):
        p = espace(tr)
        v, n = evalue(p, R_par_canal, app)
        tr.set_user_attr('n', n)
        return v

    et = optuna.create_study(direction='maximize',
                             sampler=optuna.samplers.TPESampler(seed=graine))
    et.optimize(objectif, n_trials=N_ESSAIS, show_progress_bar=False)

    p = espace(optuna.trial.FixedTrial(et.best_trial.params))
    v_app, n_app = evalue(p, R_par_canal, app)
    v_val, n_val = evalue(p, R_par_canal, val, plancher=False)
    if etiquette:
        print(f"  {etiquette}: apprentissage {v_app:+.4f} R (n={n_app})  ->  "
              f"validation {v_val:+.4f} R (n={n_val})")
    return {'params': et.best_trial.params, 'app': v_app, 'n_app': n_app,
            'val': v_val, 'n_val': n_val}


print()
print('=' * 92)
print(f'RECHERCHE REELLE  ({N_ESSAIS} essais, TPE, selection sur la 1re moitie)')
print('=' * 92)
R_reel = {k: DON[k]['R'] for k in CANAUX}
reel = cherche(R_reel, GRAINE)
print(f"  meilleure configuration : {json.dumps(reel['params'], sort_keys=True)}")
print(f"  apprentissage {reel['app']:+.4f} R sur {reel['n_app']} retours")
print(f"  VALIDATION    {reel['val']:+.4f} R sur {reel['n_val']} retours   <-- le seul chiffre honnete")

print()
print('=' * 92)
print(f'CONTROLE PAR PERMUTATION  ({N_NULS} relances identiques sur resultats melanges)')
print('=' * 92)
rng = np.random.default_rng(GRAINE)
nuls = []
for i in range(N_NULS):
    R_nul = {}
    for k in CANAUX:
        v = DON[k]['R'].copy()
        rng.shuffle(v)
        R_nul[k] = v
    o = cherche(R_nul, GRAINE + 1000 + i)
    nuls.append(o)
    print(f"  nul {i+1:>2} : apprentissage {o['app']:+.4f} (n={o['n_app']:>4})  ->  "
          f"validation {o['val']:+.4f} (n={o['n_val']:>4})  "
          f"(canal {o['params']['canal']}, seuil {o['params']['seuil']})")

app_n = np.array([o['app'] for o in nuls])
val_n = np.array([o['val'] for o in nuls])
bons  = ~np.isnan(val_n)
app_n, val_n = app_n[bons], val_n[bons]
if len(val_n) < N_NULS:
    print(f"  ({N_NULS - len(val_n)} relances ecartees : sous-ensemble vide en validation)")

print()
print('=' * 92)
print('VERDICT')
print('=' * 92)
print(f"  apprentissage : reel {reel['app']:+.4f} R  |  bruit pur : median {np.median(app_n):+.4f}, "
      f"max {app_n.max():+.4f}")
print(f"  validation    : reel {reel['val']:+.4f} R  |  bruit pur : median {np.median(val_n):+.4f}, "
      f"max {val_n.max():+.4f}")
battus = int((val_n >= reel['val']).sum())
p = (battus + 1) / (len(val_n) + 1)
print()
print(f"  {battus} des {len(val_n)} recherches sur du bruit font AUSSI BIEN OU MIEUX hors echantillon.")
print(f"  p approche = {p:.3f}")
print()
if p <= 0.05:
    print("  L'optimum reel sort de la distribution du bruit. Resultat a creuser,")
    print("  avec la reserve que 20 permutations ne donnent qu'une p-value grossiere.")
else:
    print("  L'optimum reel NE SORT PAS de la distribution du bruit : une recherche de")
    print("  cette taille trouve aussi bien dans des donnees ou le lien a ete detruit.")
    print("  Il n'y a donc rien a optimiser ici. Le probleme n'est pas le reglage,")
    print("  c'est l'absence de signal.")
print()
print(f"  Pour memoire, l'esperance nette de reference (tous les retours, toutes echelles) :")
for k in CANAUX:
    print(f"    {k:<4} {DON[k]['R'].mean():+.4f} R sur {len(DON[k]['R'])} retours")
