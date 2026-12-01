# Mise en demo de `BtcRetourMoyenne` — etat et marche a suivre

## Ce que cet EA est

Un **instrument de mesure**, pas une tentative de gain. Son avantage brut est
confirme sur 3,5 ans hors echantillon (+0,0431 R, p = 0,0002, 6 semestres sur 7
positifs), et son resultat **net est negatif** : −0,1798 R, IC [−0,195 ; −0,164].
L'avantage est **5,7 fois plus petit que le cout**.

Il existe pour mesurer la seule chose que l'historique ne peut pas donner : le
**glissement** entre le prix voulu (la cloture que la mesure supposait obtenir)
et le prix reellement obtenu. Chaque trade journalise les deux, plus le spread
paye et sa part du stop.

Attendu en demo : il perd lentement. C'est le prix de la mesure.

## Pourquoi une installation dediee `C:\MT5_BRM`

Le 2026.12.01 j'ai lance `C:\MT5_Demo4` en la croyant inoccupee : son profil
contenait **cinq EA** de l'utilisateur, que le lancement a tous demarres. Aucun
degat (compte invalide, jamais connecte), mais c'etait de la chance.

`C:\MT5_Demo3` a le meme defaut : **cinq EA** dans son profil actif, qui ont
passe 13 ordres sur le compte 700140410 pendant mes 10 demarrages de terminal du
jour.

`C:\MT5_BRM` rend le probleme **structurellement impossible** : son dossier
`Profiles\Charts\Default` est **vide**, donc aucun graphique ne se charge au
demarrage. Verifie et non suppose : au lancement, **1 EA charge, 0 EA etranger**.

- 265 Mo (binaires + `MQL5\Include` + l'EA). Pas de `bases\` : le terminal
  retelechargera l'historique dont il a besoin.
- **Aucun `accounts.dat`** : les acces ne sont pas copies, la connexion est a
  faire a la main.
- `MQL5\Presets\BRM_demo.set` : 19 reglages. Les quatre regles de risque de la
  maison sont intactes (0,16 %, 7 trades/jour, 4 pertes, 2,8 %/jour).
- `InpMaxSpreadSLPct = 100` : le filtre de spread est **neutralise ici**, et
  seulement ici. On ne filtre pas sur la chose que l'on mesure. (A 12 % il
  ecarte 80 % des declenchements et detruit l'avantage brut : p 0,0002 → 0,166.)
- `InpTradeEnabled = false` : **aucun ordre**. Chaque signal est journalise avec
  le spread reel.
- `InpDemoSeulement = true` : l'EA **refuse de demarrer** sur un compte reel.

## Le compte : ce qui bloque, et ce qui ne debloquera rien

Mesure du 2026.12.01 sur le compte 700140410 : **22 682 ordres refuses
`[No money]` alors que ZERO position etait ouverte**, sur des lots de 0,01.

Ce n'est donc **pas de la marge bloquee par des positions**. C'est le **solde**
qui est epuise. Fermer des positions ou arreter les EA n'y changera **rien**.

Il faut donc, au choix :
1. **reinitialiser le solde** de 700140410 chez le courtier ; ou
2. **creer un nouveau compte demo**.

Les trois comptes connus : 700140960 (Demo4) **invalide** · 700140410 (Demo3)
**a sec** · 700140399 (Demo2) **occupe par la production**.

## Marche a suivre

1. Obtenir un compte demo avec du solde (reset ou nouveau compte).
2. Dans la fenetre `C:\MT5_BRM` deja ouverte : Fichier → Connexion au compte,
   saisir les acces. (Je ne manipule pas d'identifiants.)
3. Verifier que `BTCUSD` est dans l'Observation du marche et que le graphique
   `BTCUSD,M5` affiche des bougies.
4. A ce stade l'EA journalise deja chaque signal avec le spread reel, **sans
   envoyer d'ordre**. C'est la moitie de la mesure, sans aucun risque.
5. Pour la seconde moitie — le glissement — il faut des fills reels, donc passer
   `InpTradeEnabled` a `true` : clic droit sur le graphique → Liste des Experts
   → Proprietes → onglet Parametres. **Cette etape est a faire par
   l'utilisateur** : je ne declenche pas de prises de position.

## Journaux produits

Dans `%APPDATA%\MetaQuotes\Terminal\Common\Files\` :

- `BRM_trades.csv` — une ligne par trade : `prix_voulu`, `prix_obtenu`,
  **`glissement`**, `spread_entree`, `spread_pct_sl`, `atr`, `profit_r`...
- `BRM_refus.csv` — une ligne par signal non pris, avec son motif. Sert a
  chiffrer la **fraction** des signaux effectivement prise.

Pourquoi cette fraction compte : la mesure portait sur 4 865 entrees qui **se
chevauchaient**. L'EA ne tient qu'une position a la fois et plafonne a 7 trades
par jour. Il n'en prendra qu'une petite part, choisie par ordre d'arrivee — ce
qui n'est pas un tirage au hasard. **Le resultat en direct ne mesure donc pas
l'avantage du signal, il mesure l'execution et le cout.**
