# Mission pour Claude Code -- Canal contact (BTC, 1 position, sans martingale)

Ce fichier est **autonome**. Il est destine a Claude Code sur le poste Windows de
l utilisateur (MetaTrader 5, PU Prime). **Rien n a ete compile** : le travail a ete
fait dans un conteneur Linux sans MetaTrader.

## Pourquoi ce robot

C est la version SIMPLE de la grille de l utilisateur (CANAL_SCALP_GRID_V2), sans martingale.
Mesures sur les prix Binance (registre, **sections 33 a 35**, INDICATIF) :
- entrer au **contact** de la ligne du canal, TP a la mediane, bat le hasard (meme heure, meme sens,
  memes TP/SL) sur M5, M15 et H1, en 2025 ET en 2026 ;
- entrer au **retour** dans le canal apres une sortie forte fait MOINS bien que le hasard ;
- TP unique a 100 % sur la mediane : meilleur que 2 TP (70/30, 50/50, 30/70, 0/100), avec ou sans SL
  remonte a l entree (section 34) ;
- filtre RSI H4 : nettement meilleur en H1 / SL 1 ATR (2025 : +44 -> +68 R ; 2026 : +82 -> +124 R,
  pire baisse divisee par 2), mitige ailleurs (section 35). Mesure ici, eteint par defaut.

Ce qui n est PAS prouve : que l avantage survive aux prix, a l ecart et a l execution de PU Prime.
**C est exactement ce que cette mission mesure.** Le dire tel quel a l utilisateur.

## La regle (figee : NE RIEN REGLER)

| | |
|---|---|
| Canal | regression lineaire de 120 bougies sur la TF du canal (bougie en cours incluse), 2 ecarts-types : le meme que la V2 |
| Entree | VENTE quand le bid touche la ligne haute, ACHAT quand il touche la ligne basse |
| TP | 100 % a la mediane du canal au moment de l entree (ordre TP chez le courtier) |
| SL | 1 ATR (moyenne simple de 14 vrais ranges de la TF du canal) depuis l entree |
| Gestion | une seule position, aucun renfort ; apres une sortie, pas d entree avant la bougie suivante |
| Taille | 0,25 % du solde risque par trade |

Fichiers :
- `MQL5/Experts/Queu/CanalContact.mq5` -- l EA, magic **20261240**, `InpTradeEnabled=false` par defaut
  (il suit alors une position VIRTUELLE et l ecrit dans `CCONTACT_<symbole>_trades.csv`) ;
- `MQL5/Presets/CanalContact_BTCUSD_M15.set` et `CanalContact_BTCUSD_H1.set` ;
- `tools/canal_contact_sim.py` -- simulateur de reference ;
- tests : `python -m pytest tools/tests/test_canal_contact.py -q`.

## Regle de l utilisateur : rien avant 2025

Aucune donnee anterieure au **1er janvier 2025**. **2025 pour choisir, 2026 pour confirmer** : ici rien
n est choisi, tout est fige ; les deux annees sont rapportees separement.

## Etape 1 : compiler

Copier `CanalContact.mq5` dans `C:\MT5_Demo3\MQL5\Experts\Queu\`, compiler dans MetaEditor : **0 erreur**.
(Jamais `C:\MT5_Demo2` : un robot y tourne en direct.)

## Etape 2 : le simulateur sur les bougies PU Prime

Utiliser les bougies M1 BTCUSD de PU Prime si l historique remonte au 2025.01.01, sinon les M5
(`C:\MT5_work\bougies\BTCUSD_M5_complet.csv`, meme format ; TP/SL alors juges a 5 minutes) :

```powershell
python tools\canal_contact_sim.py --m1 <bougies.csv> --du 2025-01-01 --au 2026-01-01 --tf 15 --sl 1 --csv C:\MT5_work\resultats\ccontact\sim_m15_2025.csv
python tools\canal_contact_sim.py --m1 <bougies.csv> --du 2026-01-01 --au 2026-12-01 --tf 15 --sl 1 --csv C:\MT5_work\resultats\ccontact\sim_m15_2026.csv
```

Puis la meme chose avec `--tf 60`, puis `--tf 60 --rsi-h4`, puis `--tf 15 --rsi-mode 1`, `2` et `3`. Rapporter les lignes de resume.
Reperes Binance M1 (section 35) : M15 ~1 700 trades/an, H1 ~400, H1 + RSI H4 ~340.

## Etape 3 : le testeur, ticks reels

- BTCUSD, **Model 4 (ticks reels)**, depot 10 000 $, commission reelle du compte.
  Deux periodes **separees** : 2025.01.01 -> 2026.01.01, puis 2026.01.01 -> 2026.12.01.
- Trois reglages, chacun sur les deux periodes (6 passes) :
  1. `CanalContact_BTCUSD_M15.set` ;
  2. `CanalContact_BTCUSD_H1.set` ;
  3. `CanalContact_BTCUSD_H1.set` avec `InpRsiH4Filtre=true`.
- Puis, avec le reglage 1 (M15) seulement, trois passes de plus sur les deux periodes (6 passes) :
  `InpRsiTfMode=1` (taille 1/1/2/3 quand le RSI de la TF monte : l idee de l utilisateur),
  `InpRsiTfMode=2` (taille 3/2/1/1 : l inverse), `InpRsiTfMode=3` (pas de trade si RSI >= 75).
  Pour comparer a risque moyen egal, diviser le net des modes 1 et 2 par la taille moyenne
  (colonne `taille` de `BT_CCONTACT_BTCUSD_ordres.csv`). Section 36 du registre : sur Binance, le
  mode 1 fait MOINS bien, les modes 2 et 3 mieux, les deux annees ; les modes 2 et 3 ont ete trouves
  en regardant ces donnees, donc le testeur PU Prime est leur seule vraie verification.
- **Section 39 (version amelioree)** : deux reglages de plus, sur les deux periodes (4 passes) :
  `CanalContact_BTCUSD_M15_suivi.set` et `CanalContact_BTCUSD_H1_suivi.set`
  (RSI de la TF : taille 3/2/1 et rien au-dela de 75 en M15, de 70 en H1 ; stop suiveur : une fois le
  prix a 0,65 ATR de l entree, le SL suit le meilleur prix a 0,5 ATR). Puis le H1_suivi avec
  `InpRsiH4Filtre=true` (2 passes). Comparer a la version de base : **PF et drawdown max**, pas seulement le net.
  ATTENTION : sur Binance ces reglages sont « trop beaux » (PF 2 a 2,8) ; le stop suiveur est mis a jour
  une fois par minute et le glissement n est pas modele : c est la passe la plus importante a faire aussi
  avec le delai d execution aleatoire.
- Partout `InpTradeEnabled=true` (testeur seulement). Puis refaire le meilleur avec un **delai d execution
  aleatoire** (glissement).

**Controle de parite** : `Common\Files\BT_CCONTACT_BTCUSD_ordres.csv` (une ligne par entree) contre le CSV
du simulateur. Le nombre de trades doit etre a +/- 10 % et les entrees de la meme journee doivent avoir
le meme sens dans 90 % des cas au moins (l EA voit chaque tick, le simulateur 4 prix par minute). Plus
d ecart = ne rien conclure, chercher la cause.

## Etape 4 : le verdict (criteres FIXES avant de voir les resultats)

Rapporter pour chaque passe : net, PF, drawdown max, nombre de trades, % de TP, part d achats.

| Verdict | Condition |
|---|---|
| **TIENT** | PF > 1,0 en 2025 **et** en 2026, ET drawdown max < 20 %, ET le glissement ne le fait pas passer sous PF 1 |
| **NE TIENT PAS** | sinon. On ne change AUCUN reglage pour le rattraper |

Si plusieurs reglages TIENNENT, preferer le plus simple (sans filtre) sauf si le filtre RSI H4 fait
mieux sur les DEUX annees.

## Etape 5 : demo (seulement si l etape 4 TIENT)

4 a 8 semaines sur le compte demo `C:\MT5_Demo3`, risque 0,25 %, `InpTradeEnabled=true`, avec le meme
`.set`. Comparer chaque semaine le journal au simulateur lance sur les memes bougies.

## Interdits

- `InpTradeEnabled=true` hors testeur ou hors compte demo designe par l utilisateur.
- Optimiser la periode, la largeur, le SL ou le risque pour faire passer un verdict.
- Toute donnee avant le 2025.01.01.
- Ecrire les resultats : dans `docs/REGISTRE_VERIFICATIONS.md`, nouvelle section, puis commit et push.
