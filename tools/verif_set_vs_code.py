# -*- coding: utf-8 -*-
# AVANT DE REDEMARRER LE ROBOT EN PRODUCTION : prouver que le .set explicite ne
# change AUCUNE valeur par rapport a ce qui tourne aujourd hui.
#
# Ce qui tourne aujourd hui = les valeurs par defaut du CODE, plus la seule
# surcharge que le terminal a lue au demarrage du 29 ("1 inputs read") :
# InpTradeEnabled=true.
#
# Si le .set differait sur autre chose, le redemarrage changerait le
# comportement du robot alors que je l annonce comme neutre.
import io, re

EA  = r'C:\MT5_Demo2\MQL5\Experts\VModel22Hardened.mq5'
SET = r'C:\MT5_Demo2\MQL5\Presets\VM22_live.set'

src = io.open(EA, encoding='latin-1').read()

# Les enumerations : un .set ecrit des NOMBRES, le code des NOMS. Sans cette
# table, le comparateur signale un faux ecart -- il l a fait sur InpTimeMode,
# ou VM_TIME_NY_ALIGNED vaut 0 et le .set portait bien 0.
enums = {}
for bloc in re.finditer(r'enum\s+\w+\s*\{(.*?)\};', src, re.S):
    val = 0
    for ligne in bloc.group(1).splitlines():
        m = re.match(r'\s*(\w+)\s*(?:=\s*(-?\d+))?\s*,?', ligne)
        if not m or not m.group(1):
            continue
        if m.group(2) is not None:
            val = int(m.group(2))
        enums[m.group(1)] = str(val)
        val += 1
# Les timeframes de MT5 sont aussi des constantes nommees.
enums.update({'PERIOD_CURRENT': '0', 'PERIOD_M1': '1', 'PERIOD_M5': '5',
              'PERIOD_M15': '15', 'PERIOD_M30': '30', 'PERIOD_H1': '16385',
              'PERIOD_H4': '16388', 'PERIOD_D1': '16408'})

defauts = {}
for m in re.finditer(r'^input\s+\w+\s+(Inp\w+)\s*=\s*([^;]+);', src, re.M):
    v = m.group(2).strip()
    v = v[1:-1] if v.startswith('"') else v
    defauts[m.group(1)] = enums.get(v, v)

lu = {}
with io.open(SET, encoding='latin-1') as f:
    for ln in f:
        ln = ln.rstrip('\r\n')
        if not ln.strip() or ln.startswith(';'):
            continue
        k, _, v = ln.partition('=')
        lu[k.strip()] = v

print('entrees declarees dans le code : %d' % len(defauts))
print('reglages ecrits dans le .set   : %d' % len(lu))
print()

manquants = sorted(set(defauts) - set(lu))
intrus    = sorted(set(lu) - set(defauts))
if manquants:
    print('ABSENTS du .set (le robot prendra le defaut du code) :', manquants)
if intrus:
    print('PRESENTS dans le .set mais pas dans le code (MT5 les ignorera) :', intrus)
if not manquants and not intrus:
    print('Couverture exacte : chaque entree du code a sa ligne dans le .set.')

print()
def norme(x):
    x = x.strip()
    try:
        return '%.6f' % float(x)
    except ValueError:
        return x.lower()

ecarts = [(k, defauts[k], lu[k]) for k in sorted(set(defauts) & set(lu))
          if norme(defauts[k]) != norme(lu[k])]
print('REGLAGES OU LE .SET DIFFERE DU DEFAUT DU CODE : %d' % len(ecarts))
for k, d, l in ecarts:
    marque = '  <-- surcharge DEJA EN VIGUEUR (lue au demarrage du 29)' if k == 'InpTradeEnabled' else '  <-- *** CHANGERAIT LE COMPORTEMENT ***'
    print('   %-24s code=%-12s set=%-12s%s' % (k, d, l, marque))

attendus = {'InpTradeEnabled'}
reels = {k for k, _, _ in ecarts}
print()
if reels == attendus:
    print('VERDICT : le redemarrage est NEUTRE. Le seul ecart est InpTradeEnabled,')
    print('qui est deja la surcharge en vigueur. Aucune autre valeur ne bouge.')
else:
    print('VERDICT : NE PAS REDEMARRER en l etat. Ecarts inattendus : %s'
          % sorted(reels - attendus))

# Fins de ligne : le defaut qui avait deja casse ce fichier une fois.
brut = open(SET, 'rb').read()
nl = sum(1 for ln in io.open(SET, encoding='latin-1'))
print()
print('fins de ligne : CR=%d LF=%d pour %d lignes  ->  %s'
      % (brut.count(b'\r'), brut.count(b'\n'), nl,
         'OK' if brut.count(b'\r') == brut.count(b'\n') else '*** \r EN TROP, NE PAS CHARGER ***'))
