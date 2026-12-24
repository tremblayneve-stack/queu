"""
Le rapport a-t-il vraiment tourne avec les reglages de sa cellule ?

Un rapport MT5 liste ses propres parametres d entree. On les compare a ceux du
.set qui etait cense etre en service. Ecrit apres l incident du 24 decembre
(section 131) : deux lanceurs sur un meme banc ecrivaient a tour de role dans
CRIB_<EA>.set, et une passe a tourne avec les reglages de l autre batterie sans
qu aucune garde ne le voie.

  python -I tools/verif_rapport_vs_set.py <rapport.htm> <cellule.set> <nom>

Limite a connaitre : seules les cles COMMUNES au rapport et au .set sont
comparees. Une cle absente des deux reste a son defaut compile et passe
inapercue -- ce controle ne remplace pas la verification des defauts compiles.
"""
import html, os, re, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def inputs_du_rapport(p):
    raw = open(p, 'rb').read()
    for enc in ('utf-16-le', 'utf-8', 'cp1252'):
        try:
            t = raw.decode(enc); break
        except Exception:
            continue
    t = re.sub(r'<[^>]*>', '\n', t)
    t = html.unescape(t).replace('\xa0', ' ')
    v = {}
    for m in re.finditer(r'(Inp\w+)=([^\s<]+)', t):
        v[m.group(1)] = m.group(2).strip()
    return v

def inputs_du_set(p):
    v = {}
    for l in open(p, 'rb').read().decode('utf-8', 'replace').replace('\r', '\n').split('\n'):
        m = re.match(r'^(Inp\w+)=([^|\s]*)', l.strip())
        if m:
            v[m.group(1)] = m.group(2).strip()
    return v

rap, jeu, nom = sys.argv[1], sys.argv[2], sys.argv[3]
a = inputs_du_rapport(rap)
b = inputs_du_set(jeu)
if not a:
    print('  %-22s le rapport ne liste AUCUN Inp -- impossible de verifier' % nom)
    raise SystemExit
communs = sorted(set(a) & set(b))
ecarts = []
for k in communs:
    x, y = a[k], b[k]
    try:
        if abs(float(x) - float(y)) < 1e-9:
            continue
    except ValueError:
        if x.lower() == y.lower():
            continue
    ecarts.append((k, y, x))
print('  %-22s %d cles comparees, %d ecart(s)' % (nom, len(communs), len(ecarts)))
for k, attendu, trouve in ecarts[:10]:
    print('      %-24s attendu %-14s trouve %s' % (k, attendu, trouve))
