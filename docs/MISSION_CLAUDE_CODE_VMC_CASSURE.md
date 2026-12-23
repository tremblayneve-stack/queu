# Mission pour Claude Code -- VmcCassure (indicateur MTF LRC + VMC de l'utilisateur, sens inverse)

Robot : `MQL5/Experts/Queu/VmcCassure.mq5` (magic 20261290). Reglages : `MQL5/Presets/VmcCassure_BTCUSD_M30.set`.
Logique identique au banc `tools/banc_vmc.py` (jeu « 5/15/30 lrc200 », entree directe, sens suivre, sortie X1).
**Ne jamais mettre `InpTradeEnabled=true` hors du testeur.** Aucune donnee avant le 1er janvier 2025.
Travailler dans `C:\MT5_Demo3` (jamais `C:\MT5_Demo2`).

## Ce que fait le robot

A la fermeture de chaque bougie M30, il calcule les points de l'indicateur sur les bougies FERMEES M5, M15
et M30 (canal 200, WaveTrend 9/12/3). Point d'ACHAT de l'indicateur (bas du canal) -> il VEND ; point de
VENTE -> il ACHETE (le banc a mesure que suivre la sortie du canal fait mieux). SL a la meche de la bougie
du point, TP 200 $, sortie au temps apres 96 bougies M30. Une seule position.

## Etapes

1. Compiler (0 erreur, 0 avertissement). Sinon corriger et pousser.
2. Testeur : BTCUSD, M30, « chaque tick base sur des ticks reels », depot 10 000 $, `InpTradeEnabled=true`
   (testeur seulement), lots egaux 0,2.
   - passe A : 2025.01.01 -> 2026.01.01 ; passe B : 2026.01.01 -> date du jour ;
   - passe C : comme B avec glissement aleatoire (delai d'execution aleatoire).
3. Parite avec le banc : `python tools/banc_vmc.py` ne s'utilise pas seul ; lancer
   `python -c "import sys; sys.path.insert(0,'tools'); import banc_vmc as bv, banc_canal_btc as bc; m1=bc.charge(bv.DONNEES, bc.jour('2026-01-01'), bc.jour('2026-12-17')); i=[k for k,s in enumerate(bv.SIGNAUX) if s['nom']=='5/15/30 lrc200'][0]; T=bv.simule(m1, bv.SIGNAUX[i], {'sig':i,'entree':'direct','sens':'suivre','sortie':'X1'}); print(len(T), bv.mesure(T)['pf'])"`
   Attendu : environ 88 trades et PF 1,33 en 2026. Ecart accepte : +/- 15 % de trades, +/- 0,15 de PF.
4. Plan de retrait de l'utilisateur : `InpModeLot=2`, `InpRisquePct=5`, `InpObjectifPct=50`, depot 1 000 $,
   6 departs (le 1er de janvier, mars, mai, juillet, septembre, novembre 2026). Noter pour chacun : objectif
   atteint (date) ou perte maximale.

## Verdict (ecrit avant le test)

- **TIENT** si PF > 1 en passe B ET en passe C, et parite OK.
- Sinon : **NE TIENT PAS**. Ne pas ajuster les reglages pour le rattraper.

## Rapport

Ajouter une section au registre (`docs/REGISTRE_VERIFICATIONS.md`) : trades, PF, perte maximale, mois
gagnants par passe, parite, plan de retrait, verdict. Pousser sur la branche.
