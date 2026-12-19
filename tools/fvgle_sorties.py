#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""UNE MEILLEURE SORTIE AURAIT-ELLE PU SAUVER FvgLiquidityEngine ?

Pourquoi ce fichier existe. Le 2026-12-05, l EA a echoue sa confirmation hors
echantillon : PF 1.01 et +0.18 $ par trade sur janvier-juin, contre PF 1.20 sur
la fenetre de calibrage. La question posee ensuite : est-ce la FACON DE SORTIR
qui etait mauvaise ? Stop plus large, trailing plus agressif, plusieurs TP ?

On ne repond pas a ca en relancant des backtests : chaque variante serait une
cellule de plus, et le meilleur de N a toujours l air bon (registre, section 24).
On y repond par une BORNE SUPERIEURE.

L EA ecrit lui-meme, pour chaque contact, le mfe_r et le mae_r : l excursion
favorable et defavorable maximales, en R, mesurees sur ticks reels. Donc :

    la meilleure sortie concevable rapporte exactement mfe_r.

C est l ORACLE : il vend au sommet de chaque trajectoire, en trichant avec le
futur. Aucune regle reelle ne peut lui prendre plus de R.

ATTENTION, PIEGE CORRIGE LE 2026-12-05. L oracle borne le NIVEAU atteignable,
PAS l ECART contre le hasard. Mesure ce jour-la : l oracle donne un ecart de
+0.101 R, et plusieurs politiques affichent davantage. Ce n est pas une erreur
de calcul : une politique qui plafonne les gains coupe surtout la queue
favorable du HASARD, donc elle peut creuser l ecart tout en rapportant moins.
L ecart de l oracle ne ferme donc aucune question, et la version initiale de ce
fichier, qui en faisait un couperet, avait tort.

REGLE DE DECISION, POSEE AVANT DE REGARDER LES CHIFFRES
-------------------------------------------------------
Plancher de bruit du banc : 0.05 R (registre, section 22).

Une politique de sortie n est retenue que si les TROIS conditions tiennent :
  - son ecart contre le HASARD apparie depasse 0.05 R,
  - l intervalle de confiance a 95 % de cet ecart exclut 0,
  - et la MEME politique gagne aussi sur l AUTRE fenetre.
Le transfert est le seul test qui compte : ici 29 politiques sont essayees, et
le meilleur de 29 a toujours l air bon. Ce qui sort de la fenetre de calibrage
n est jamais un resultat, seulement une candidate.

Tout est evalue de facon OPTIMISTE pour la strategie : quand le MFE et le MAE
ne disent pas dans quel ORDRE ils sont arrives, on tranche en faveur du TP.
Le HASARD recoit exactement le meme traitement, donc la comparaison reste
honnete ; mais les niveaux affiches sont des plafonds, jamais des resultats.

Appariement : chaque politique est comparee au HASARD a MEME HEURE NY et MEME
SENS, avec les poids de la distribution reelle. Les IC reechantillonnent des
JOURS entiers, parce que les trades d un meme jour partagent le meme chemin.

    python tools/fvgle_sorties.py <shadow.csv> --hash 058DA143

Bibliotheque standard uniquement.
"""
import argparse
import collections
import csv
import io
import math
import random
import sys

PLANCHER = 0.05          # R : plancher de bruit du banc, registre section 22
TIRAGES = 2000           # reechantillonnages bootstrap


# ----------------------------------------------------------------- lecture
def lire(path, hachage=None):
    """Renvoie la liste des evenements, dedoublonnee.

    Le fichier est ecrit en AJOUT : deux passes aux memes parametres s y
    empilent. On dedoublonne sur (heure, sens, code, entree, hachage).
    """
    vus = set()
    out = []
    with io.open(path, encoding='utf-8', errors='replace', newline='') as f:
        rd = csv.DictReader(f, delimiter=';')
        for r in rd:
            h = (r.get('params') or '').strip()
            if hachage and h != hachage:
                continue
            cle = (r.get('touch_ny'), r.get('sens'), r.get('code'),
                   r.get('entree'), h)
            if cle in vus:
                continue
            vus.add(cle)
            try:
                mfe = float(r['mfe_r'])
                mae = float(r['mae_r'])
            except (TypeError, ValueError, KeyError):
                continue
            t = (r.get('touch_ny') or '').strip()
            if len(t) < 16:
                continue
            out.append(dict(
                jour=t[:10],
                heure=int(t[11:13]),
                sens=(r.get('sens') or '').strip(),
                code=(r.get('code') or '').strip(),
                mfe=mfe,
                mae=mae,
            ))
    return out


# ------------------------------------------------------- politiques de sortie
def pol_tp_sl(e, tp, sl):
    """TP a +tp R, stop a -sl R. Resultat exprime PAR UNITE DE RISQUE PRISE.

    Un stop plus large, c est plus de risque : on divise par sl, sinon on
    comparerait un pari de 1 $ a un pari de 3 $.
    Ordre inconnu quand les deux sont touches -> on tranche pour le TP
    (optimiste, donc plafond).
    """
    touche_tp = e['mfe'] >= tp
    touche_sl = e['mae'] <= -sl
    if touche_tp:
        brut = tp
    elif touche_sl:
        brut = -sl
    else:
        brut = 0.0          # ni l un ni l autre : on sort a plat a l horizon
    return brut / sl


def pol_deux_tp(e, t1, t2, sl):
    """Moitie a +t1, moitie a +t2, stop a -sl, sans retour au seuil."""
    return 0.5 * pol_tp_sl(e, t1, sl) + 0.5 * pol_tp_sl(e, t2, sl)


def pol_trailing(e, declencheur, rendu, sl):
    """Trailing : des que le MFE atteint le declencheur, on ne rend que `rendu`.

    Evaluation optimiste : on suppose que le trail n a pas ete touche avant le
    sommet. C est faux en general, donc c est un plafond.
    """
    if e['mfe'] >= declencheur:
        brut = e['mfe'] - rendu
    elif e['mae'] <= -sl:
        brut = -sl
    else:
        brut = 0.0
    return brut / sl


def pol_oracle(e):
    """La borne absolue : vendre au sommet. Aucune regle reelle ne fait mieux."""
    return e['mfe']


def politiques():
    """(nom, fonction). L oracle en premier : c est lui qui tranche."""
    P = [('ORACLE (vend au sommet)', pol_oracle)]
    for sl in (1.0, 1.5, 2.0, 3.0):
        for tp in (1.0, 2.0, 3.0, 4.0):
            P.append(('TP %.0fR / stop %.1fR' % (tp, sl),
                      lambda e, tp=tp, sl=sl: pol_tp_sl(e, tp, sl)))
    for sl in (1.0, 2.0):
        P.append(('2 TP 1R+3R / stop %.0fR' % sl,
                  lambda e, sl=sl: pol_deux_tp(e, 1.0, 3.0, sl)))
        P.append(('2 TP 2R+6R / stop %.0fR' % sl,
                  lambda e, sl=sl: pol_deux_tp(e, 2.0, 6.0, sl)))
    for sl in (1.0, 2.0):
        for decl, rendu in ((0.5, 0.25), (1.0, 0.25), (1.0, 0.5), (2.0, 0.5)):
            P.append(('trail des %.1fR, rend %.2fR / stop %.0fR' % (decl, rendu, sl),
                      lambda e, d=decl, g=rendu, sl=sl: pol_trailing(e, d, g, sl)))
    return P


# --------------------------------------------------------------- appariement
def moyenne_appariee(reels, hasard, f):
    """Moyenne du HASARD reponderee sur la distribution (heure NY, sens) des reels.

    Sans ca, on comparerait des entrees de 15 h a des entrees de 22 h.
    """
    poids = collections.Counter((e['heure'], e['sens']) for e in reels)
    total = sum(poids.values())
    if total == 0:
        return float('nan'), float('nan')

    seaux = collections.defaultdict(list)
    for e in hasard:
        seaux[(e['heure'], e['sens'])].append(f(e))

    num = den = 0.0
    for cle, p in poids.items():
        v = seaux.get(cle)
        if not v:
            continue                     # aucune reference a cette heure : on saute
        num += p * (sum(v) / len(v))
        den += p
    if den == 0:
        return float('nan'), float('nan')
    m_reel = sum(f(e) for e in reels) / len(reels)
    return m_reel, num / den


def bootstrap_jours(reels, hasard, f, tirages=TIRAGES, graine=20261205):
    """IC de l ecart, en retirant des JOURS entiers des deux cotes a la fois."""
    rnd = random.Random(graine)
    par_jour_r = collections.defaultdict(list)
    for e in reels:
        par_jour_r[e['jour']].append(e)
    par_jour_h = collections.defaultdict(list)
    for e in hasard:
        par_jour_h[e['jour']].append(e)
    jours = sorted(par_jour_r)
    if len(jours) < 5:
        return float('nan'), float('nan')

    ecarts = []
    for _ in range(tirages):
        tire = [jours[rnd.randrange(len(jours))] for _ in jours]
        r = [e for j in tire for e in par_jour_r[j]]
        h = [e for j in tire for e in par_jour_h.get(j, [])]
        if not r or not h:
            continue
        a, b = moyenne_appariee(r, h, f)
        if a == a and b == b:
            ecarts.append(a - b)
    if len(ecarts) < 100:
        return float('nan'), float('nan')
    ecarts.sort()
    return (ecarts[int(0.025 * len(ecarts))],
            ecarts[min(len(ecarts) - 1, int(0.975 * len(ecarts)))])


# ---------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('shadow')
    ap.add_argument('--hash', dest='hachage', default=None,
                    help='hachage de parametres, pour isoler UNE passe')
    ap.add_argument('--code', default='OK',
                    help="OK = setups valides (defaut), TOUCH = tous les contacts")
    a = ap.parse_args()

    ev = lire(a.shadow, a.hachage)
    reels = [e for e in ev if e['code'] == a.code]
    hasard = [e for e in ev if e['code'] == 'HASARD']
    if not reels or not hasard:
        print('pas assez de donnees : %d reels, %d hasard' % (len(reels), len(hasard)))
        return 1

    jours = sorted(set(e['jour'] for e in reels))
    print('UNE MEILLEURE SORTIE AURAIT-ELLE PU SAUVER FvgLiquidityEngine ?')
    print('=' * 100)
    print('  source      : %s' % a.shadow)
    print('  hachage     : %s' % (a.hachage or '(tous, melanges)'))
    print('  evenements  : %d "%s" contre %d HASARD, sur %d jours (%s -> %s)'
          % (len(reels), a.code, len(hasard), len(jours), jours[0], jours[-1]))
    print('  plancher de bruit du banc : %.2f R' % PLANCHER)
    print()
    print('  Regle posee AVANT les chiffres : une politique n est retenue que si son')
    print('  ecart depasse le plancher, que son IC a 95 %% exclut 0, et qu elle gagne')
    print('  AUSSI sur l autre fenetre. Tout est evalue de facon OPTIMISTE pour la')
    print('  strategie : ce sont des PLAFONDS, jamais des resultats.')
    print()

    lignes = []
    for nom, f in politiques():
        m_r, m_h = moyenne_appariee(reels, hasard, f)
        if m_r != m_r or m_h != m_h:
            continue
        lo, hi = bootstrap_jours(reels, hasard, f)
        lignes.append((nom, m_r, m_h, m_r - m_h, lo, hi))

    print('  %-34s %9s %9s %9s %19s' % ('politique de sortie', 'R moyen',
                                        'HASARD', 'ecart', 'IC 95 % de l ecart'))
    print('  ' + '-' * 96)
    for nom, m_r, m_h, ec, lo, hi in lignes:
        marque = ''
        if ec > PLANCHER and lo == lo and lo > 0:
            marque = '  <-- passe la regle'
        ic = '[%+.3f ; %+.3f]' % (lo, hi) if lo == lo else '        (n/d)'
        print('  %-34s %+9.3f %+9.3f %+9.3f %19s%s'
              % (nom[:34], m_r, m_h, ec, ic, marque))

    orac = lignes[0]
    gagnantes = [l for l in lignes[1:] if l[3] > PLANCHER and l[4] == l[4] and l[4] > 0]
    print()
    print('  VERDICT')
    print('  ' + '-' * 96)
    print('  Niveau plafond (ORACLE, vend au sommet) : %+.3f R contre %+.3f R'
          % (orac[1], orac[2]))
    print('  pour le HASARD, soit un ecart de %+.3f R, IC 95 %% [%+.3f ; %+.3f].'
          % (orac[3], orac[4], orac[5]))
    print('  Rappel : cet ecart ne borne PAS celui des autres politiques.')
    print()
    print('  %d politique(s) sur %d passent le plancher avec un IC qui exclut 0'
          % (len(gagnantes), len(lignes) - 1))
    print('  SUR CETTE FENETRE. Avec %d politiques essayees, c est attendu meme'
          % (len(lignes) - 1))
    print('  sans aucun avantage. Aucune n est retenue tant qu elle n a pas gagne')
    print('  sur l autre fenetre. Les candidates a verifier, par ecart decroissant :')
    for nom, m_r, m_h, ec, lo, hi in sorted(gagnantes, key=lambda x: -x[3])[:5]:
        print('    %-40s ecart %+.3f R' % (nom[:40], ec))
    return 0


if __name__ == '__main__':
    sys.exit(main())
