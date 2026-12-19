# -*- coding: utf-8 -*-
# Reporte sur le NAS100 EXACTEMENT le patch de sortie suiveuse deja mesure sur
# le BTC. Le corps de TrailParCloture et la greffe dans ManagePosition sont
# COPIES depuis VModelBTC_Trail.mq5, pas reecrits : une reecriture introduirait
# une difference que la comparaison attribuerait ensuite a l'actif.
#
# Seules adaptations, et elles sont forcees :
#   - la version affichee ;
#   - le commentaire d'unite : sur NAS100, IP() rend des points d'indice, pas
#     des multiples de l'ATR M5 ;
#   - le libelle de InpTrailClotureMin, pour la meme raison.
import io, os, re, sys

EA = r'C:\MT5_work\queu\MQL5\Experts\Queu'
btc   = io.open(os.path.join(EA, 'VModelBTC.mq5'), encoding='latin-1').read()
trail = io.open(os.path.join(EA, 'VModelBTC_Trail.mq5'), encoding='latin-1').read()
nas   = io.open(os.path.join(EA, 'VModel22Hardened.mq5'), encoding='latin-1').read()


def bloc_entre(src, debut, fin):
    i = src.index(debut)
    j = src.index(fin, i)
    return src[i:j]


# 1. Le bloc d'inputs ajoute par la variante
ANCRE_IN = '\ninput group "=== Canal de la chaine de regressions ==="'
bloc_inputs = bloc_entre(trail, '// ---------------------------------------------------------------------------\n'
                                '// VARIANTE SORTIE SUIVEUSE PURE', ANCRE_IN)
assert 'InpTrailOnly' in bloc_inputs and bloc_inputs not in btc

# 2. La fonction TrailParCloture
ANCRE_FN = '\nvoid ManagePosition()\n  {\n'
bloc_fn = bloc_entre(trail, '// Stop suiveur pilote par la CLOTURE des bougies.', ANCRE_FN)
assert 'bool TrailParCloture()' in bloc_fn

# 3. La greffe dans ManagePosition, reprise mot pour mot
GREFFE_AVANT = '''      ClosePositionNow("FERMETURE_1625");
      return;
     }

'''
GREFFE_APRES = '''      ClosePositionNow("FERMETURE_1625");
      return;
     }

   if(InpTrailOnly)
     {
      // Aucun objectif, aucun break-even : le stop suiveur fait tout le travail.
      if(TrailParCloture())
         dirty = true;
      if(dirty)
         SavePos();
      return;
     }

'''
assert trail.count(GREFFE_APRES) == 1, 'la greffe du BTC a change de forme'
assert nas.count(GREFFE_AVANT) == 1, 'point de greffe introuvable ou ambigu dans le NAS100'

out = nas
out = out.replace('#define VM_VERSION "2.31"', '#define VM_VERSION "2.31-TRAIL"', 1)
out = out.replace('#property version   "2.31"', '#property version   "2.31"', 1)
out = out.replace('#property description "V MODEL v2.3 Hardened',
                  '#property description "V MODEL v2.3 TRAIL (sortie suiveuse pure)', 1)
out = out.replace(ANCRE_IN, '\n' + bloc_inputs + ANCRE_IN, 1)
out = out.replace(ANCRE_FN, '\n' + bloc_fn + ANCRE_FN, 1)
out = out.replace(GREFFE_AVANT, GREFFE_APRES, 1)

# Adaptations d'unite : sur NAS100 les distances sont des points d'indice
out = out.replace('input double InpTrailClotureMin   = 0.0;       '
                  '// Progres minimal de cloture exige (x ATR M5 ; 0 = toute progression)',
                  'input double InpTrailClotureMin   = 0.0;       '
                  '// Progres minimal de cloture exige (points d\'indice ; 0 = toute progression)', 1)
out = out.replace("// \"A la place de mettre des TP je veux une version avec un trailing SL qui suit",
                  "// Report mot pour mot de la variante mesuree sur le BTC (VModelBTC_Trail).\n"
                  "// \"A la place de mettre des TP je veux une version avec un trailing SL qui suit", 1)
out = out.replace('// Les ENTREES ne changent pas d\'un iota par rapport a VModelBTC',
                  '// Les ENTREES ne changent pas d\'un iota par rapport a VModel22Hardened', 1)

# Identite propre : magic, prefixe de fichiers et memoire distincts, sinon la
# variante ecrirait dans les journaux et la memoire de la version de production.
out = out.replace('input ulong  InpMagic             = 20261150;  // Magic number',
                  'input ulong  InpMagic             = 20261170;  // Magic number (variante trailing, distinct)', 1)
out = re.sub(r'(input string InpFilePrefix\s*=\s*)"VMODEL22"', r'\1"VM22TRAIL"', out, count=1)
out = out.replace('string GVN(string k)                      { return "VM22_"',
                  'string GVN(string k)                      { return "VM22TRAIL_"', 1)
out = out.replace('[VM22]', '[VM22TRAIL]')

cible = os.path.join(EA, 'VModel22Trail.mq5')
io.open(cible, 'w', encoding='latin-1', newline='').write(out)
print('ecrit', cible)
print('lignes', len(out.splitlines()), 'contre', len(nas.splitlines()), 'pour le NAS100 de production')
for cle in ('InpTrailOnly', 'bool TrailParCloture()', 'if(InpTrailOnly)', 'VM22TRAIL_', 'VM22TRAIL"'):
    print('  %-26s %d' % (cle, out.count(cle)))
