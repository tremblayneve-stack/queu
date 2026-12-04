# -*- coding: utf-8 -*-
"""Instrumente RefreshData() de ConfluenceEA_NAS100 : quel CopyBuffer echoue ?"""
import io, os, re
SRC = r'C:\MT5_Demo3\MQL5\Experts\Crib'
nom = 'ConfluenceEA_NAS100'
s = io.open(os.path.join(SRC, nom + '.mq5'), encoding='utf-8', errors='replace').read()

deb = s.index('bool RefreshData()')
fin = s.index('\n}', deb) + 2
corps = s[deb:fin]
lignes = corps.splitlines(True)
noms, out, k = [], [], 0
for L in lignes:
    m = re.match(r'(\s*)if\(CopyBuffer\(\s*(\w+)\s*,\s*(\d+)\s*,0,\s*(\d+)\s*,\s*(\w+)\s*\)\s*<\s*(\d+)\)(\s*)return false;(.*)$',
                 L.rstrip('\n'))
    if m:
        i, h, b, n, dst, seuil, _, reste = m.groups()
        noms.append('%s buf%s (%s barres)' % (h, b, n))
        out.append('%sif(CopyBuffer(%s,%s,0,%s,%s) < %s) { g_diag[%d]++; return false; }%s\n'
                   % (i, h, b, n, dst, seuil, k, reste))
        k += 1
    else:
        out.append(L)
assert k == 18, "remplacements : %d (18 attendus)" % k
noms.append('RefreshData OK')
corps2 = ''.join(out).replace('   return true;\n', '   g_diag[18]++;\n   return true;\n')
assert corps2 != ''.join(out), 'ancre return true introuvable'
s = s[:deb] + corps2 + s[fin:]

decl = '\n'.join('   g_diagNom[%d] = "%s";' % (i, t) for i, t in enumerate(noms))
prelude = ('\nlong g_diag[24];\nstring g_diagNom[24];\n'
           'void DiagInit(){ for(int i=0;i<24;i++) g_diag[i]=0;\n%s\n}\n'
           'void DiagFin(){ Print("=== DIAG RefreshData : %s ===");\n'
           '  for(int i=0;i<24;i++) if(g_diagNom[i]!="")\n'
           '     PrintFormat("DIAG %%-34s %%10d", g_diagNom[i], (int)g_diag[i]); }\n') % (decl, nom)

anc = 'int OnInit()'
assert s.count(anc) == 1
s = s.replace(anc, prelude + anc)
for a, b in (('int OnInit()\n{\n', 'int OnInit()\n{\n   DiagInit();\n'),
             ('void OnDeinit(const int reason)\n{\n', 'void OnDeinit(const int reason)\n{\n   DiagFin();\n')):
    assert s.count(a) == 1, 'ancre %r trouvee %d fois' % (a[:30], s.count(a))
    s = s.replace(a, b)

cible = os.path.join(SRC, 'DIAG_' + nom + '.mq5')
io.open(cible, 'w', encoding='utf-8', newline='\r\n').write(s)
print('ecrit %s : %d CopyBuffer instrumentes' % (cible, k))
