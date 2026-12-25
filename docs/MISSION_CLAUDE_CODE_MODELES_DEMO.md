# Mission pour Claude Code -- les 4 modeles des nouveaux comptes demo (BTC x2, NAS x2)

Ce fichier est **autonome**. Il est destine a Claude Code sur le poste Windows de l utilisateur
(MetaTrader 5, PU Prime). **Rien n a ete compile** : le travail a ete fait dans un conteneur Linux
sans MetaTrader. Le pourquoi, les chiffres et les limites : `docs/MODELES_DEMO.md` (a lire d abord).

## Les modeles (figes : NE RIEN REGLER)

| compte | EA | preset | symbole / graphique | magique |
|---|---|---|---|---|
| BTC 1 « viable » | `MQL5/Experts/Queu/Elan.mq5` | `MQL5/Presets/Elan_BTCUSD_M15.set` | BTCUSD M15 | 20261260 |
| BTC 2 « croissance » | `MQL5/Experts/Queu/CanalCassure.mq5` | `MQL5/Presets/CanalCassure_BTCUSD_M30_retrait.set` | BTCUSD M30 | 20261250 |
| NAS 1 « stable » | `MQL5/Experts/Queu/Elan.mq5` | `MQL5/Presets/Elan_NAS100_H1.set` | NAS100.s H1 | 20261270 |
| NAS 2 « stable » | `MQL5/Experts/Queu/ReplisNAS.mq5` | `MQL5/Presets/ReplisNAS_NAS100_H1.set` | NAS100.s H1 | 20261280 |
| 5e (option) | `MQL5/Experts/Queu/RsiSuiviH4.mq5` | voir `docs/MISSION_CLAUDE_CODE_RSI_SUIVI_H4.md` | BTCUSD H4 | 20261230 |

Tous ont `InpTradeEnabled=false` par defaut (signaux seulement, position virtuelle dans le journal).
CanalCassure a deja sa propre mission (`docs/MISSION_CLAUDE_CODE_CANAL_CASSURE.md`) : la suivre pour lui.
Tests Python : `python -m pytest tools/tests/test_modeles_demo.py tools/tests/test_canal_cassure.py -q`.

## Regle de l utilisateur : rien avant 2025

Aucune donnee anterieure au **1er janvier 2025**. Tout est fige ; 2025 (choix) et 2026 (confirmation)
sont rapportees **separement**.

## Etape 1 : compiler

Copier `Elan.mq5` et `ReplisNAS.mq5` dans `C:\MT5_Demo3\MQL5\Experts\Queu\` (jamais `C:\MT5_Demo2`),
compiler dans MetaEditor : **0 erreur, 0 avertissement**. Les fichiers sont en ASCII avec BOM.

## Etape 2 : le testeur, ticks reels

Pour chacun des trois presets Elan BTC, Elan NAS, ReplisNAS :
- **Model 4 (ticks reels)**, depot 10 000 $, commission reelle, `InpTradeEnabled=true` (testeur seulement) ;
- deux periodes **separees** : 2025.01.01 -> 2026.01.01, puis 2026.01.01 -> 2026.12.16 ;
- puis la passe 2026 avec un **delai d execution aleatoire**.

**Controle de parite** avec le banc (memes bougies PU Prime) :

```powershell
python tools\modeles_demo_banc.py --modele elan_btc   --du 2025-01-01 --au 2026-01-01
python tools\modeles_demo_banc.py --modele elan_btc   --du 2026-01-01 --au 2026-12-17
python tools\modeles_demo_banc.py --modele elan_nas   --du 2026-01-01 --au 2026-12-17
python tools\modeles_demo_banc.py --modele replis_nas --du 2026-01-01 --au 2026-12-17
```

Reperes du banc :

| modele | 2025 | 2026 |
|---|---|---|
| elan_btc | 269 trades, PF 1,26 | 277 trades, PF 1,21 |
| elan_nas | 252 trades, PF 1,23 | 234 trades, PF 1,22 |
| replis_nas | 91 trades, PF 1,39 | 65 trades, PF 1,36 |

Le nombre d entrees de `Common\Files\BT_<prefixe>_<symbole>_ordres.csv` doit etre a +/- 15 % du banc,
le PF a +/- 0,15 (NAS : le banc ne voit que des bougies M5, l ecart peut etre plus grand qu au BTC).
Plus d ecart = **ne rien conclure**, chercher la cause (heure serveur, sortie au temps, ATR) et l ecrire.

## Etape 3 : le verdict (criteres FIXES avant de voir les resultats)

Rapporter pour chaque passe : net, PF, drawdown max, nombre de trades, part d achats, mois positifs.

| Verdict | Condition |
|---|---|
| **TIENT** | PF > 1,0 en 2026 avec ticks reels **et** avec le glissement, ET parite OK |
| **NE TIENT PAS** | sinon. On ne change AUCUN reglage pour le rattraper |

## Etape 4 : poser sur les comptes demo (seulement les modeles qui TIENNENT)

L utilisateur ouvre les comptes (tu ne saisis aucun mot de passe). Pour chaque compte, comme dans
`docs/COMPTES_DEMO.md` : une install portable vierge par compte, **un robot par compte**, le graphique
du tableau, le preset, `InpTradeEnabled=true` **seulement sur ces comptes demo designes par l utilisateur**.
Noter dans `docs/COMPTES_DEMO.md` : numero de compte, install, robot, preset, date.

Risques des presets : 0,5 % par trade (Elan BTC, Elan NAS, ReplisNAS), 5 % avec arret a +50 %
(CanalCassure, choix de l utilisateur pour le BTC « croissance »). Ne pas les changer sans son accord.

## Interdits

- `InpTradeEnabled=true` hors testeur ou hors compte demo designe par l utilisateur ; jamais en reel.
- Optimiser un seuil, une sortie ou un risque pour faire passer un verdict.
- Toute donnee avant le 2025.01.01.
- Ecrire les resultats : dans `docs/REGISTRE_VERIFICATIONS.md`, nouvelle section, puis commit et push.
