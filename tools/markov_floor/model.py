"""
Modele de transition de Markov pour les marches "BTC monte / baisse en N minutes".

Etat : la DISTANCE du BTC a son prix de reference (prix au debut de la fenetre),
exprimee en ecarts-types d'UN pas (sigma_pas, mesure au debut de la fenetre),
puis decoupee en tranches. Exprimer la distance en ecarts-types plutot qu'en
dollars ou en points de base rend la chaine stable : une meme tranche signifie
la meme chose par marche calme ou agite.

Estimation :
    P_ij = (N_ij + alpha * Q_ij) / (sum_k N_ik + alpha)
    N_ij  transitions observees de la tranche i a la tranche j (un pas plus tard)
    Q_ij  loi a priori : marche aleatoire gaussienne (un pas = N(0, 1) en unites
          de sigma_pas). Une tranche peu visitee retombe sur la theorie au lieu
          de produire des probabilites aberrantes (0 ou 1 sur 3 observations).
    alpha poids de l'a priori, en "nombre de transitions fictives".
Les comptes peuvent decroitre (oubli exponentiel) pour suivre le regime recent.

Prediction :
    p_Up = [P^n u]_i    n = pas restants, u = indicatrice des tranches >= 0
                        (marche "Up" gagnant si prix final >= reference).
Raffinement : P^n u est calcule pour chaque tranche puis INTERPOLE entre les
centres des tranches selon la distance exacte, au lieu de donner la meme
probabilite a tout le contenu d'une tranche.

Bibliotheque standard uniquement.
"""

import bisect
import math

SQRT2 = math.sqrt(2.0)

# Bornes des tranches, en ecarts-types d'un pas. 0 doit etre une borne : une tranche est
# alors entierement "Up" (>= 0) ou entierement "Down" (< 0).
DEFAULT_EDGES = (-6.0, -4.0, -3.0, -2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)


def phi(x):
    """Fonction de repartition de la loi normale centree reduite."""
    return 0.5 * (1.0 + math.erf(x / SQRT2))


class Buckets:
    """Tranches : la tranche b couvre [edges[b-1], edges[b]) ; 0 = (-inf, edges[0])."""

    def __init__(self, edges=DEFAULT_EDGES):
        edges = [float(e) for e in edges]
        if 0.0 not in edges:
            raise ValueError("0 doit etre une borne des tranches")
        if edges != sorted(edges) or len(set(edges)) != len(edges):
            raise ValueError("bornes non strictement croissantes")
        self.edges = edges
        self.k = len(edges) + 1
        self.first_up = edges.index(0.0) + 1
        self.up = [1.0 if b >= self.first_up else 0.0 for b in range(self.k)]
        c = [edges[0] - 1.0]
        c += [(edges[b - 1] + edges[b]) / 2.0 for b in range(1, self.k - 1)]
        c += [edges[-1] + 1.0]
        self.centers = c

    def index(self, d):
        """Tranche de la distance d (d == 0 tombe dans la premiere tranche Up)."""
        return bisect.bisect_right(self.edges, d)

    def bounds(self, b):
        lo = -math.inf if b == 0 else self.edges[b - 1]
        hi = math.inf if b == self.k - 1 else self.edges[b]
        return lo, hi


def gaussian_prior(buckets):
    """Q_ij : depuis le centre de la tranche i, un pas N(0, 1) mene dans la tranche j."""
    q = []
    for i in range(buckets.k):
        c = buckets.centers[i]
        row = []
        for j in range(buckets.k):
            lo, hi = buckets.bounds(j)
            row.append((1.0 if hi == math.inf else phi(hi - c)) - (0.0 if lo == -math.inf else phi(lo - c)))
        s = sum(row)
        q.append([x / s for x in row])
    return q


class MarkovModel:
    def __init__(self, buckets=None, alpha=20.0, decay=1.0):
        self.b = buckets or Buckets()
        self.alpha = float(alpha)
        self.decay = float(decay)
        k = self.b.k
        self.counts = [[0.0] * k for _ in range(k)]
        self.prior = gaussian_prior(self.b)
        self._cache = None

    # ------------------------------------------------------------- apprentissage
    def observe(self, d_from, d_to, w=1.0):
        """Une transition observee entre deux pas consecutifs d'une meme fenetre."""
        self.counts[self.b.index(d_from)][self.b.index(d_to)] += w
        self._cache = None

    def observe_path(self, ds):
        """Toutes les transitions d'une fenetre TERMINEE (distances a chaque pas)."""
        for a, c in zip(ds, ds[1:]):
            self.observe(a, c)

    def end_window(self):
        """Oubli exponentiel, applique une fois par fenetre."""
        if self.decay < 1.0:
            for row in self.counts:
                for j in range(len(row)):
                    row[j] *= self.decay
            self._cache = None

    def n_obs(self):
        return sum(sum(r) for r in self.counts)

    # ------------------------------------------------------------- matrice
    def matrix(self):
        k = self.b.k
        p = []
        for i in range(k):
            n_i = sum(self.counts[i])
            den = n_i + self.alpha
            p.append([(self.counts[i][j] + self.alpha * self.prior[i][j]) / den for j in range(k)])
        return p

    def _vectors(self, n_max):
        """v[n][i] = [P^n u]_i pour n = 0..n_max (mis en cache jusqu'a la prochaine observation)."""
        if self._cache is not None and len(self._cache) > n_max:
            return self._cache
        p = self.matrix()
        k = self.b.k
        vs = [list(self.b.up)]
        for _ in range(n_max):
            prev = vs[-1]
            vs.append([sum(p[i][j] * prev[j] for j in range(k)) for i in range(k)])
        self._cache = vs
        return vs

    def p_up_bucket(self, i, n):
        return self._vectors(n)[n][i]

    def end_distribution(self, d, n):
        """Loi de la tranche finale sachant la tranche actuelle : ligne i de P^n."""
        p = self.matrix()
        k = self.b.k
        row = [0.0] * k
        row[self.b.index(d)] = 1.0
        for _ in range(n):
            row = [sum(row[i] * p[i][j] for i in range(k)) for j in range(k)]
        return row

    def p_up(self, d, n):
        """Probabilite que le prix final soit >= reference, sachant la distance d et n pas restants."""
        if n <= 0:
            return 1.0 if d >= 0 else 0.0
        v = self._vectors(n)[n]
        c = self.b.centers
        if d <= c[0]:
            return v[0]
        if d >= c[-1]:
            return v[-1]
        j = bisect.bisect_right(c, d)
        w = (d - c[j - 1]) / (c[j] - c[j - 1])
        return v[j - 1] * (1.0 - w) + v[j] * w


class GaussianModel:
    """Reference theorique : marche aleatoire sans derive, p = Phi(d / sqrt(n))."""

    @staticmethod
    def p_up(d, n):
        if n <= 0:
            return 1.0 if d >= 0 else 0.0
        return phi(d / math.sqrt(n))


class EwmaVol:
    """Ecart-type des rendements logarithmiques d'un pas, moyenne exponentielle (demi-vie en pas)."""

    def __init__(self, halflife_steps=240, init=None):
        self.lam = 0.5 ** (1.0 / max(1, halflife_steps))
        self.var = None if init is None else init * init
        self.n = 0

    def update(self, r):
        self.var = r * r if self.var is None else self.lam * self.var + (1.0 - self.lam) * r * r
        self.n += 1

    def sigma(self):
        return math.sqrt(self.var) if self.var else 0.0


# ----------------------------------------------------------------- mesures de qualite
def brier(ps, ys):
    return sum((p - y) ** 2 for p, y in zip(ps, ys)) / len(ps) if ps else float("nan")


def log_loss(ps, ys, eps=1e-6):
    if not ps:
        return float("nan")
    s = 0.0
    for p, y in zip(ps, ys):
        p = min(1 - eps, max(eps, p))
        s -= y * math.log(p) + (1 - y) * math.log(1 - p)
    return s / len(ps)


def reliability(ps, ys, bins=10):
    """[(p moyen predit, frequence observee, n)] par tranche de probabilite."""
    acc = [[0.0, 0.0, 0] for _ in range(bins)]
    for p, y in zip(ps, ys):
        b = min(bins - 1, int(p * bins))
        acc[b][0] += p
        acc[b][1] += y
        acc[b][2] += 1
    return [(a / n, o / n, n) for a, o, n in acc if n]
