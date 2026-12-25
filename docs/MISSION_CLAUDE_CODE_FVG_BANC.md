# Mission pour Claude Code — Banc de mesure FVG (poste Windows avec MetaTrader 5)

Ce fichier est **autonome**. Il remplace la mission du robot
`FvgLiquidityEngine.mq5` : ce robot est **suspendu**. Ne le compile pas, ne le
teste pas. L'utilisateur a choisi de **mesurer d'abord** et de ne construire un
robot qu'avec les idées qui battent le hasard.

---

## 0. Règles non négociables

1. **Aucun ordre, aucun robot.** Cette mission ne fait que lire des bougies et
   calculer.
   - Le terminal à utiliser est `C:\MT5_Demo3` ;
   - **jamais** `C:\MT5_Demo2`, où un robot travaille en direct.
2. **La liste d'hypothèses et la règle de décision sont figées** dans
   `tools/fvg_banc.py`.
   - Ne change aucun paramètre ;
   - n'ajoute aucune hypothèse ;
   - ne relance pas avec d'autres réglages pour « voir ».
   - Une seule exécution compte. Si tu trouves un **bug**, corrige-le, explique-le,
     ajoute un test, puis relance ; c'est la seule raison valable de relancer.
3. Avant tout commit qui touche le banc :
   `python -m pytest tools/tests/test_fvg_banc.py -q`.
4. Branche : `claude/vmodel-v22-hardened-mql5-3mev69`. Commits en français.
5. Rends compte **en français simple**. L'utilisateur n'est pas développeur.

---

## 1. Ce que le banc mesure

Il suit chaque FVG M15 bougie par bougie (M5), sans regard vers le futur.
À chaque contact, il enregistre une entrée fictive avec ses caractéristiques.
Il compare 13 idées, plus un contrôle à contresens :

| | Idée |
|---|---|
| A | FVG M15 frais, premier contact |
| B | tout contact (frais + réaction) |
| C | A + FVG né juste après une chasse de stops opposée |
| D | A + liquidité non balayée à proximité |
| E | A + tendance H1 dans le sens |
| F | A + zone discount / premium H1 |
| G | A + 09:30–11:30 NY |
| H | A + chasse de stops opposée dans les 3 h |
| I | A + cascade avec un FVG H1 |
| J | A + confirmation M5 (rejet ou engulfing) |
| K | C + J |
| L | 4 confluences sur 5 |
| M | 3 confluences sur 5 |
| Z | contrôle : A à contresens |

Chaque idée est comparée au **HASARD à la même heure NY et dans le même sens**,
avec la même règle de sortie (+2 R / −1 R / 48 bougies).

**Règle de décision, écrite avant les données :** une idée est **RETENUE**
seulement si, sur **au moins 2 instruments**, toutes ces conditions sont vraies :

- son écart au hasard a un intervalle de confiance entièrement positif ;
- l'écart est positif sur les **deux moitiés** de la période ;
- le meilleur écart de l'instrument bat ce que le hasard produit seul
  (p < 0,05 par permutation).

---

## 2. Exporter les bougies M5

1. Trouve les noms exacts des indices chez PU Prime :

   ```
   python -c "import MetaTrader5 as m; m.initialize(path=r'C:\MT5_Demo3\terminal64.exe', portable=True); print([s.name for s in m.symbols_get() if any(k in s.name.upper() for k in ('NAS','US500','SPX','US30','DJ','GER','DAX','DE40'))])"
   ```

2. Exporte `NAS100.s` et **au moins trois autres indices** (US500, US30,
   GER40 ou leurs équivalents), du 2025-01-01 au 2026-12-01 :

   ```
   python tools/export_m5.py --du 2025-01-01 --au 2026-12-01 --sortie C:\MT5_work\bougies --symboles NAS100.s <US500> <US30> <GER40>
   ```

3. Vérifie la couverture affichée.
   - Si un historique commence plus tard que demandé, note-le.
   - Ne compense **pas** en changeant de période pour certains instruments
     seulement : prends la période commune.

## 3. Lancer le banc (une seule fois)

```
python tools/fvg_banc.py --csv C:\MT5_work\bougies\NAS100_s_M5.csv --csv C:\MT5_work\bougies\<US500>_M5.csv ^
    --csv C:\MT5_work\bougies\<US30>_M5.csv --csv C:\MT5_work\bougies\<GER40>_M5.csv ^
    --du 2025.01.08 --out docs/resultats/fvg_banc.md
```

(`--du` laisse une semaine de rodage aux indicateurs.) Compte quelques minutes
par instrument.

Avant les vraies données, lance le contrôle sur des données aléatoires. Il doit
dire « Aucune hypothèse retenue » :

```
python tools/fvg_banc.py --synthetique 3
```

## 4. Compte rendu

1. Ajoute une section « Banc FVG » à `docs/REGISTRE_VERIFICATIONS.md`, avec
   PROUVÉ / NON PROUVÉ / PROUVÉ QUE NON. Recopie :
   - le tableau du verdict ;
   - la p-value du meilleur pour chaque instrument.
2. Pour l'utilisateur, en français simple :
   - quelles idées sont retenues, s'il y en a ;
   - si **aucune** n'est retenue, dis-le clairement. Construire un robot FVG
     serait alors construire sur du hasard. Propose de passer à une autre
     famille d'idées plutôt que d'ajuster les réglages.
   - si une ou plusieurs sont retenues, la prochaine étape est un robot
     **minimal** qui ne contient qu'elles. Il aura son simulateur Python
     identique et sera testé sur une période nouvelle (décembre 2026 et après).
3. Commit (`docs/resultats/fvg_banc.md` + registre), push.
