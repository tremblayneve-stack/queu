# CONSERVATEUR CONTRE AGRESSIF, SUR L EA LUI-MEME

Pre-enregistre le 2026-12-08, AVANT la premiere passe.

## D ou vient la question

L utilisateur veut que le FvgLiquidityEngine du compte 399 prenne **plus de
trades**. Le levier est `InpProfile`, qui **ecrase** les valeurs du fichier de
reglages :

    LE_CONSERVATIVE = 0  ->  4 confluences sur 5, score >= InpMinScore + 10
    LE_AGGRESSIVE   = 1  ->  3 confluences sur 5, score >= InpMinScore
    LE_CUSTOM       = 2  ->  InpMinConfluences, InpMinScore tels quels

Le 399 est en profil 0. Mon banc Python donne, sur NAS100.s et 495 jours,
+0,046 R d ecart au hasard et **-0,010 R net** a 4 confluences contre +0,025 R
et **-0,033 R net** a 3 confluences, pour 2,2 fois plus d occurrences. Mais ce
banc **approxime** le score de l EA au lieu de le calculer. Cette mesure-ci
fait tourner l EA reel, en ticks reels, a partir des reglages du 399.

Le fichier de reglages du banc a ete compare au preset en service : ils sont
identiques a l exception de `InpDrawFVG`, `InpDrawBias`, `InpDrawLiquidity` et
`InpVerbose`, qui ne touchent pas la decision de trader. La regle de la
section 24.1 est donc respectee : on part de SES reglages.

## Le plan, et pourquoi il separe deux choses

`InpProfile` = 0 / 1 croise avec `InpMinScore` = 45 / 55 / 65. Six cellules par
fenetre. Le croisement n est pas decoratif : comme le profil 0 ajoute 10 au
score, les deux axes se recouvrent et permettent d isoler l exigence de
CONFLUENCES a score constant.

| cellule | profil | InpMinScore | confluences | score effectif |
|---|---|---|---|---|
| c001 | 0 | 45 | 4 | 55 |
| c002 | 0 | 55 | 4 | **65 -- le reglage en service** |
| c003 | 0 | 65 | 4 | 75 |
| c004 | 1 | 45 | 3 | 45 |
| c005 | 1 | 55 | 3 | 55 |
| c006 | 1 | 65 | 3 | 65 |

**Les deux comparaisons propres** : `c001` contre `c005` (score 55 des deux
cotes, 4 confluences contre 3) et `c002` contre `c006` (score 65 des deux
cotes, 4 contre 3). Elles disent ce que coute ou rapporte la confluence
supplementaire, sans melanger le score. Et trois valeurs du parametre le plus
proche satisfont la regle de la section 35.3.

## Les trois fenetres

| role | periode |
|---|---|
| calibrage | 2026.06.01 -> 2026.12.01 |
| confirmation | 2026.01.01 -> 2026.06.01 |
| t3 (anterieure) | 2025.06.01 -> 2026.01.01 |

NAS100.s en M5, ticks reels. Les deux premieres sont celles deja utilisees
pour cet EA (`tools/multi_actifs.ps1`) ; la troisieme est neuve.

## LA REGLE DE DECISION

Le profil **Agressif est RETENU** si et seulement si, **sur chacune des deux
fenetres de controle prises separement** :

1. `c005` fait mieux que `c001` **et** `c006` fait mieux que `c002` en net ;
2. son facteur de profit est **>= 1,0** ;
3. et le classement des six cellules est le meme sur les trois fenetres pour
   les deux paires comparees.

Si une seule condition manque, Agressif n est pas retenu.

## Ce qui est ecrit d avance, et ne sera pas renegocie

- **Le nombre de trades de chaque cellule sera rapporte en premier.** Si
  Agressif echange plus et gagne moins, ce sera dit « plus d action, moins d
  argent », sans adoucissement. C est exactement ce que l utilisateur demande
  et il a droit au chiffre.
- **Si AUCUNE cellule n a un facteur de profit >= 1,0**, la conclusion ecrite
  d avance est que le choix du profil ne change rien parce que l EA n a pas d
  avantage a doser, et le registre renverra a la refutation deja enregistree du
  FvgLiquidityEngine. Ce resultat ne sera pas presente comme « il faut encore
  regler autre chose ».
- **Rien ne sera applique au 399 sans que l utilisateur le demande.** Le preset
  `FVGLE_DEMO399_NAS100_M5_agressif.set` existe deja dans ses presets ; il n a
  pas ete charge, et ne le sera pas par moi -- MT5 m est accorde en lecture et
  clic, sans saisie clavier.
- **Un backtest sur un EA refute reste un backtest sur un EA refute.** Cette
  mesure compare deux reglages ; elle ne ressuscite pas la strategie.
