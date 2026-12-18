# Mission pour Claude Code -- Canal cassure (BTC M30, canal 200, on SUIT la sortie)

Ce fichier est **autonome**. Il est destine a Claude Code sur le poste Windows de
l utilisateur (MetaTrader 5, PU Prime). **Rien n a ete compile** : le travail a ete
fait dans un conteneur Linux sans MetaTrader.

## Pourquoi ce robot (le dire tel quel a l utilisateur)

Le banc `tools/banc_canal_btc.py` (prix PU Prime M1, calibre contre le testeur MT5 : section 68 du
registre, 7 cellules sur 8 dans la tolerance) a teste en decembre 2026 plus de 200 reglages de canal.
Le seul reglage proche d un avantage est celui-ci (`docs/BANC_CANAL_BTC.md`, famille 2) :

| | 2025 (choix) | 2026 (confirmation) | 2026, glissement 5 $ + spread x1,5 |
|---|---|---|---|
| trades | 594 | 693 | 695 |
| PF | 1,35 | **1,08** | **0,99** |
| bat le hasard (t) | 3,4 | 1,5 | -- |

**Il N A PAS passe les criteres fixes d avance** : en 2026 il ne bat pas clairement le hasard et passe
sous PF 1 avec des frais un peu plus hauts. Le banc est environ +0,04 de PF plus optimiste que MT5.
L utilisateur le veut quand meme, pour son plan « retirer les profits avant la ruine » (risque 5 % par
trade, arret a +50 %). Sur le banc 2026 : objectif +50 % atteint 2 fois sur 3, ruine 0 fois sur ~300
departs (departs qui se chevauchent : chiffres moins precis qu ils en ont l air). **Cette mission dit si
ca tient dans MetaTrader.**

## La regle (figee : NE RIEN REGLER)

| | |
|---|---|
| Canal | regression lineaire de 200 bougies M30 (bougie en cours incluse), 2 ecarts-types : le meme calcul que la V2 |
| Entree | ACHAT quand le bid touche la ligne HAUTE, VENTE quand il touche la ligne BASSE (on suit la sortie) |
| Filtre de pente | pas d achat si le canal descend plus vite que 0,1 ATR par bougie ; pas de vente s il monte plus vite |
| SL initial | 1,5 ATR (moyenne simple de 14 vrais ranges M30) depuis l entree. **Pas de TP.** |
| Stop suiveur | des que le gain atteint 1,0 ATR, le SL suit le meilleur prix des bougies M1 fermees a 1,5 ATR ; il ne recule jamais |
| Gestion | une seule position, aucun renfort ; apres une sortie, pas d entree avant la bougie M30 suivante |
| Taille | `InpRisquePct` % du solde perdu au SL initial |
| Retrait | `InpObjectifPct` : equite >= depot x (1 + X %) -> ferme et ARRETE le robot (alerte) |

Fichiers :
- `MQL5/Experts/Queu/CanalCassure.mq5` -- l EA, magic **20261250**, `InpTradeEnabled=false` par defaut
  (il suit alors une position VIRTUELLE et l ecrit dans `CCASSURE_<symbole>_trades.csv` ; l objectif
  de retrait ne joue qu en trading) ;
- `MQL5/Presets/CanalCassure_BTCUSD_M30.set` -- MESURE : risque 1 %, sans objectif ;
- `MQL5/Presets/CanalCassure_BTCUSD_M30_retrait.set` -- le plan de l utilisateur : 5 %, arret a +50 % ;
- banc de reference : `tools/banc_canal_btc.py` ; tests : `python -m pytest tools/tests/test_canal_cassure.py -q`.

## Regle de l utilisateur : rien avant 2025

Aucune donnee anterieure au **1er janvier 2025**. Ici rien n est choisi, tout est fige ; 2025 et 2026
sont rapportees **separement** (2025 a servi a choisir : seule 2026 confirme).

## Etape 1 : compiler

Copier `CanalCassure.mq5` dans `C:\MT5_Demo3\MQL5\Experts\Queu\`, compiler dans MetaEditor : **0 erreur**.
(Jamais `C:\MT5_Demo2`.)

## Etape 2 : le testeur, ticks reels, reglage de MESURE

- BTCUSD, **Model 4 (ticks reels)**, depot 10 000 $, commission reelle du compte, `InpTradeEnabled=true`
  (testeur seulement), preset `CanalCassure_BTCUSD_M30.set`.
- Deux periodes **separees** : 2025.01.01 -> 2026.01.01, puis 2026.01.01 -> 2026.12.16.
- Puis la passe 2026 avec un **delai d execution aleatoire** (glissement).

**Controle de parite** avec le banc (memes bougies PU Prime) :

```powershell
python tools\banc_canal_btc.py --m1 docs\donnees\BTCUSD_M1.csv.gz --du 2026-01-01 --au 2026-12-16 --une "{\"mode\":\"cassure\",\"tf\":30,\"periode\":200,\"sl\":1.5,\"suivi\":[1.0,1.5],\"pente_max\":0.1}"
```

Le nombre d entrees de `Common\Files\BT_CCASSURE_BTCUSD_ordres.csv` doit etre a +/- 15 % du banc
(reperes : 594 en 2025, 693 en 2026) et le PF a +/- 0,10. Plus d ecart = ne rien conclure, chercher la cause.

## Etape 3 : le plan de retrait de l utilisateur

Preset `CanalCassure_BTCUSD_M30_retrait.set`, depot **1 000 $**, `InpTradeEnabled=true`, ticks reels.
Lancer 6 departs sur 2026 : le 1er de janvier, mars, mai, juillet, septembre, novembre (fin : 2026.12.16).
Pour chaque depart : objectif atteint (date, nombre de trades) ou non, et le solde le plus bas avant.
Le robot s arrete seul a l objectif (ligne dans `BT_CCASSURE_BTCUSD_objectif.csv`).

## Etape 4 : le verdict (criteres FIXES avant de voir les resultats)

Rapporter pour chaque passe : net, PF, drawdown max, nombre de trades, part d achats.

| Verdict | Condition |
|---|---|
| **TIENT** | PF > 1,0 en 2026 avec ticks reels **et** avec le glissement, ET parite OK |
| **NE TIENT PAS** | sinon. On ne change AUCUN reglage pour le rattraper |

Le plan de retrait (etape 3) se lit seulement si le verdict TIENT : avec un PF sous 1, atteindre
l objectif quelques fois ne change pas que la moyenne est perdante.

## Etape 5 : demo (seulement si l etape 4 TIENT)

4 a 8 semaines sur `C:\MT5_Demo3`, preset de mesure (risque 1 %), `InpTradeEnabled=true`. Le risque de 5 %
seulement si l utilisateur le demande, et jamais sans son accord explicite sur un compte reel.

## Interdits

- `InpTradeEnabled=true` hors testeur ou hors compte demo designe par l utilisateur.
- Optimiser la periode, la largeur, le SL, le suiveur, la pente ou le risque pour faire passer un verdict.
- Toute donnee avant le 2025.01.01.
- Ecrire les resultats : dans `docs/REGISTRE_VERIFICATIONS.md`, nouvelle section, puis commit et push.
