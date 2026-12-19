# -*- coding: utf-8 -*-
# Lit les chiffres que MT5 calcule LUI-MEME, bien plus fiables que ma
# reconstruction depuis le journal, qui rendait 0 % de drawdown presque partout.
import glob, io, os, re, csv
D = r'C:\MT5_work\resultats\criblage'
META = {r['ea']: r for r in csv.DictReader(io.open(r'C:\MT5_work\resultats\criblage_liste.csv', encoding='utf-8'), delimiter=';')}

def nombre(s):
    s = re.sub(r'[^\d.\-]', '', s.split('(')[0])
    try: return float(s)
    except ValueError: return float('nan')

def pct(s):
    m = re.search(r'\(([\d.]+)%\)', s)
    return float(m.group(1)) if m else float('nan')

lignes = []
for f in sorted(glob.glob(os.path.join(D, '*.htm'))):
    nom = os.path.basename(f)[:-4]
    t = None
    for enc in ('utf-16', 'utf-8', 'latin-1'):
        try:
            t = io.open(f, encoding=enc, errors='replace').read()
            if '<' in t and 'Profit' in t: break
        except Exception: continue
    if not t: continue
    cl = [re.sub(r'<[^>]+>', '', c).replace('&nbsp;', ' ').strip()
          for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', t, re.S | re.I)]
    cl = [c for c in cl if c]
    d = {}
    for i, c in enumerate(cl):
        if i + 1 < len(cl): d.setdefault(c.rstrip(':'), cl[i + 1])
    g = lambda k: d.get(k, '')
    lignes.append({
        'ea': nom,
        'symbole': META.get(nom, {}).get('symbole', '?'),
        'tf': META.get(nom, {}).get('timeframe', '?'),
        'trades': int(nombre(g('Total Trades')) or 0),
        'net': nombre(g('Total Net Profit')),
        'pf': nombre(g('Profit Factor')),
        'dd_pct': pct(g('Equity Drawdown Maximal')) if g('Equity Drawdown Maximal') else pct(g('Balance Drawdown Maximal')),
        'dd_abs': nombre(g('Equity Drawdown Maximal')),
        'esper': nombre(g('Expected Payoff')),
        'sharpe': nombre(g('Sharpe Ratio')),
        'recup': nombre(g('Recovery Factor')),
        'pire': nombre(g('Largest loss trade')),
    })

print('%-30s %-11s %-4s %7s %10s %6s %8s %8s %8s' % ('EA','symbole','tf','trades','net $','PF','drawdown','Sharpe','recup'))
print('-'*106)
for x in sorted(lignes, key=lambda x: -(x['net'] if x['net']==x['net'] else -9e9)):
    print('%-30s %-11s %-4s %7d %+10.0f %6.2f %7.1f %% %8.2f %8.2f'
          % (x['ea'][:30], x['symbole'], x['tf'], x['trades'], x['net'], x['pf'],
             x['dd_pct'], x['sharpe'], x['recup']))
with open(r'C:\MT5_work\resultats\criblage_mt5.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f, fieldnames=list(lignes[0].keys()), delimiter=';'); w.writeheader()
    for x in lignes: w.writerow(x)
print()
print('%d rapports lus -> criblage_mt5.csv' % len(lignes))
