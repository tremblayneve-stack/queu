# Preuve que le test d'egalite attrape de vraies divergences : on modifie
# REELLEMENT les fichiers sur le disque, un a la fois, on relance la suite, et
# on verifie qu'elle echoue -- puis on remet le fichier d'aplomb.
#
# Un test qui n'a jamais echoue ne prouve rien. Celui-ci doit echouer sur une
# divergence de logique, sur une fonction ajoutee d'un seul cote, sur un champ
# de structure, et meme sur un commentaire qui n'a pas suivi. Il doit en
# revanche RESTER VERT quand seule l'etiquette des journaux change, sinon la
# normalisation annoncee serait fausse.
import subprocess, io, os, sys, shutil, tempfile

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EA = os.path.join(RACINE, 'MQL5', 'Experts', 'Queu')
F = {'NAS': 'VModel22Hardened.mq5', 'BTC': 'VModelBTC.mq5', 'GOLD': 'VModelGold.mq5'}


def lire(k):
    with io.open(os.path.join(EA, F[k]), encoding='latin-1') as f:
        return f.read()


def ecrire(k, s):
    with io.open(os.path.join(EA, F[k]), 'w', encoding='latin-1', newline='') as f:
        f.write(s)


def suite():
    r = subprocess.run([sys.executable, '-m', 'pytest', 'tools/tests/test_vmodel22.py',
                        '-q', '-k', 'EgaliteDesTrois'], cwd=RACINE,
                       capture_output=True, text=True)
    echecs = [l.split('::')[-1] for l in r.stdout.splitlines() if l.startswith('FAILED')]
    return r.returncode == 0, echecs


# Ce script ECRIT dans les EA avant de les restaurer. Si l'un d'eux a deja des
# modifications non validees, on refuse de tourner : une restauration ratee
# detruirait du travail en cours.
sale = subprocess.run(['git', 'status', '--porcelain', '--'] + [os.path.join(EA, v) for v in F.values()],
                      cwd=RACINE, capture_output=True, text=True).stdout.strip()
if sale:
    print('ABANDON : modifications non validees dans les EA :')
    print(sale)
    sys.exit(3)

# Sauvegarde integrale avant de toucher a quoi que ce soit
tmp = tempfile.mkdtemp(prefix='vm_mutation_')
for k in F:
    shutil.copy2(os.path.join(EA, F[k]), os.path.join(tmp, F[k]))
print('sauvegarde dans', tmp)

MUTATIONS = [
    # (nom lisible, fichier, texte cherche, remplacement, doit echouer)
    ('logique d entree changee dans le BTC seulement', 'BTC',
     'if(!CheckRiskGate(why, code))', 'if(false && !CheckRiskGate(why, code))', True),
    ('fonction ajoutee dans le BTC seulement', 'BTC',
     'double NormPrice(double p)\n  {',
     'bool FonctionIntruse()\n  {\n   return true;\n  }\n\ndouble NormPrice(double p)\n  {', True),
    ('champ de structure change dans l or', 'GOLD',
     'struct FVGZone', 'struct FVGZone\n  {\n   int               champ_intrus;', True),
    ('commentaire non reporte dans le NAS100', 'NAS',
     '   // Trailing apres le 2e palier', '   // commentaire modifie d un seul cote', True),
    # L'etiquette est la SEULE chose neutralisee : remplacer [VMBTC] par [VM22]
    # ne doit rien casser, puisque les deux deviennent [TAG] a la comparaison.
    ('etiquette de journal seule (doit RESTER vert)', 'BTC',
     '[VMBTC] %s : SL %s -> %s', '[VM22] %s : SL %s -> %s', False),
]

ok0, _ = suite()
print('etat de depart :', 'vert' if ok0 else 'ROUGE -- arret', '\n')
if not ok0:
    sys.exit(1)

bilan = []
for nom, cible, cherche, remplace, doit_echouer in MUTATIONS:
    src = lire(cible)
    if src.count(cherche) < 1:
        bilan.append((nom, 'MOTIF ABSENT', False))
        print('%-52s MOTIF ABSENT dans %s' % (nom, cible))
        continue
    ecrire(cible, src.replace(cherche, remplace, 1))
    vert, echecs = suite()
    shutil.copy2(os.path.join(tmp, F[cible]), os.path.join(EA, F[cible]))
    attendu = (not vert) if doit_echouer else vert
    bilan.append((nom, 'detectee' if not vert else 'non detectee', attendu))
    print('%-52s %-16s %s  %s' % (nom,
                                  'ROUGE' if not vert else 'vert',
                                  'CONFORME' if attendu else '*** NON CONFORME ***',
                                  ','.join(e.replace('test_', '') for e in echecs)))

# Les fichiers doivent etre revenus exactement a leur etat initial
intacts = all(lire(k) == io.open(os.path.join(tmp, F[k]), encoding='latin-1').read() for k in F)
okf, _ = suite()
print('\nfichiers restaures a l identique :', intacts, '| suite de nouveau verte :', okf)
print('mutations conformes : %d / %d' % (sum(1 for _, _, a in bilan if a), len(bilan)))
sys.exit(0 if intacts and okf and all(a for _, _, a in bilan) else 1)
