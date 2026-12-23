# Les modeles pour les nouveaux comptes demo (23 decembre 2026)

Demande : 2 modeles BTC et 2 modeles NAS, differents de ce qui tourne deja
(grille V2 sur le BTC, FvgLiquidityEngine sur le NAS, compte 700140399).
NAS : stable et viable a long terme. BTC : viable si possible, sinon faire croitre
le compte vite pour retirer avant la ruine (risque accepte par l'utilisateur).

## Ce que disent tous les bancs du depot

Sur le BTC (plus de 400 reglages depuis le 17 decembre) comme sur le NAS (210 reglages),
**aucun reglage n'a passe tous les criteres fixes d'avance**. Un seul effet revient partout :
**apres un mouvement fort, le prix continue un peu dans le meme sens** (quelques heures).
Tout ce qui parie sur le retour du prix perd (canal, grille, contre-tendance, chiffres ronds).
Les quatre modeles sont donc construits sur cet effet, plus un repli dans la tendance pour le NAS.

## Les quatre modeles

| compte | robot | symbole / TF | magique | idee | risque | 2025 (choix) | 2026 (confirmation) | 2026 frais majores |
|---|---|---|---|---|---|---|---|---|
| BTC 1 « viable » | **Elan** (`Elan_BTCUSD_M15.set`) | BTCUSD M15 | 20261260 | grosse bougie > 3 ATR fermee dans son extreme : on suit, sortie apres 3 h | 0,5 % | 269 trades PF 1,26 | 277 trades PF 1,21 | 1,08 |
| BTC 2 « croissance » | **CanalCassure** (`CanalCassure_BTCUSD_M30_retrait.set`) | BTCUSD M30 | 20261250 | sortie du canal 200 : on suit, stop suiveur ; arret a +50 % pour retirer | 5 % | 594 PF 1,35 | 693 PF 1,08 | 0,99 |
| NAS 1 « stable » | **Elan** (`Elan_NAS100_H1.set`) | NAS100.s H1 | 20261270 | exces : +/- 2,5 ATR en 3 bougies, on suit, SL 1 ATR, TP 2 ATR | 0,5 % | 252 PF 1,23 | 234 PF 1,22 | 1,14 |
| NAS 2 « stable » | **ReplisNAS** (`ReplisNAS_NAS100_H1.set`) | NAS100.s H1 | 20261280 | RSI(2) < 5 au-dessus de l'EMA 200 : achat, sortie apres 12 h | 0,5 % | 91 PF 1,39 | 65 PF 1,36 | 1,32 |

PF = argent gagne / argent perdu. Prix PU Prime, banc minute par minute (BTC) ou M5 (NAS).
Le banc BTC est environ +0,04 de PF plus optimiste que MetaTrader (calibre, section 68).

**Ce que ca donne en argent** (banc, sans les interets composes) :

| modele | gain par an | pire baisse | pertes de suite (max) |
|---|---|---|---|
| Elan BTC a 0,5 % | +12 a +13 % | 5 a 8,5 % | 12 |
| Elan NAS a 0,5 % | +16 a +18 % | 7,5 a 8 % | 10 |
| ReplisNAS a 0,5 % | +3,5 a +6 % | 2 a 3 % | 5 |
| CanalCassure a 5 %, arret a +50 % | objectif atteint dans 67 % des departs de 2026, 0 ruine, en ~2 mois (mediane 59 trades) | | |

## Les limites, honnetement

1. **Aucun n'a passe les six criteres.** Le plus proche : Elan NAS (bat le hasard en 2025 a t +2,0,
   seulement t +1,2 en 2026). Ce sont les meilleures pistes trouvees, pas des preuves.
2. **ReplisNAS gagne surtout avec la hausse du NAS.** Il n'achete jamais a la baisse ; si le NAS entre
   dans un vrai marche baissier (sous l'EMA 200 en H1), il s'arrete simplement de trader. Il ne bat pas
   des achats au hasard (t +1,1). C'est le plus calme des quatre, pas le plus intelligent.
3. **Elan BTC et Elan NAS sont deux applications du meme effet.** Si l'effet disparait, les deux
   s'arretent de gagner en meme temps. Leurs voisins (autres seuils) sont positifs les deux annees,
   ce qui rassure un peu sur le hasard.
4. **CanalCassure a 5 % peut tout perdre.** A 10 % par trade, 27 % des departs de 2026 finissaient
   ruines. A 5 %, aucun ; mais 2026 n'est qu'une annee.
5. **Rien n'a encore tourne dans MetaTrader.** La mission `docs/MISSION_CLAUDE_CODE_MODELES_DEMO.md`
   compile et teste chaque modele en ticks reels AVANT de les poser sur les comptes demo.

## Le 5e compte

Proposition : **RsiSuiviH4** (BTC H4, magique 20261230), deja prevu au tableau de `docs/COMPTES_DEMO.md`.
C'est la seule idee du depot qui ait passe un test pre-enregistre (section 23 du registre, prix Binance).
Elle n'a jamais tourne en demo.
