# LE REJET SUR MECHE DANS LES PETITS FVG

Pre-enregistre le 2026-12-08, AVANT la premiere passe.

## Ce que l observation de l utilisateur montre vraiment

Observation : sur le NAS100.s du compte 399, un FVG s affiche, les deux
bougies M5 suivantes jouent dedans avec des meches de rejet, et aucune position
n est prise.

Le journal de l EA du jour, lu en entier, donne la cause et elle n est pas la
meche. **Les douze FVG de la journee ont ete rejetes A LA NAISSANCE**, tous
pour leur taille :

    15:23:42  ACHAT 0.13 ATR     15:23:42  ACHAT 0.09 ATR
    15:23:42  ACHAT 0.10 ATR     15:23:42  ACHAT 0.07 ATR
    15:23:42  VENTE 0.10 ATR     15:23:42  ACHAT 0.23 ATR
    15:23:42  ACHAT 0.01 ATR     15:23:42  ACHAT 0.10 ATR
    15:23:42  ACHAT 0.11 ATR     15:30:00  ACHAT 0.02 ATR
    16:15:00  VENTE 0.15 ATR     16:30:00  VENTE 0.13 ATR

`InpFvgMinATR = 0,25`. Le plus gros de la journee valait **0,23 ATR** : il a
manque 0,02. Aucun FVG n a donc jamais existe dans la memoire de l EA, et les
meches n avaient aucune zone a laquelle s accrocher.

**Et la regle de rejet sur meche existe deja.** Elle est dans le code
(`confirm()` : meche >= `InpPinWickPct` = 55 % de la bougie, dans la zone,
cloture dans la bonne moitie, ou engulfing), avec `InpConfirmBars = 3` bougies
M5 d attente. Elle est deja mesuree : hypotheses J et K du banc fige
`tools/fvg_banc.py`, resultats dans `docs/resultats/fvg_banc.md`. Sur
NAS100.s, J vaut **+0,011 R** d ecart au hasard sur 1 483 occurrences,
IC 95 % [-0,061 ; +0,075], et son esperance NETTE est **-0,044 R**. Coder la
regle une deuxieme fois ne changerait rien.

La seule question neuve que l observation ouvre est donc celle du **filtre de
taille**, pas celle de la meche.

## LA QUESTION

Si l EA acceptait les petits FVG, le rejet sur meche y serait-il rentable ?

## Le plan

Banc `tools/fvg_banc.py` inchange, avec `fvg_min_atr` abaisse de 0,25 a
**0,05**, sur les quatre instruments M5 deja exportes (NAS100.s, SP500.s,
DJ30.s, GER40.s). Six hypotheses, fixees ici :

| code | definition |
|---|---|
| `A_petit` | contact d un FVG frais de **taille < 0,25 ATR** |
| `A_grand` | contact d un FVG frais de taille >= 0,25 ATR (la bande actuelle) |
| `J_petit` | **le cas de l utilisateur** : rejet sur meche dans un FVG < 0,25 ATR |
| `J_grand` | rejet sur meche dans un FVG >= 0,25 ATR |
| `J_tout` | rejet sur meche, toutes tailles |
| `Z` | controle : `A_petit` a CONTRESENS |

Regle de sortie identique pour toutes, HASARD compris : cloture M5, stop au
dernier swing M5 + 0,2 ATR borne 1 a 2,5 ATR, +2 R / -1 R, 48 bougies au plus.
Ecart mesure contre le hasard **apparie par heure NY et par sens**, IC 95 % par
bootstrap de JOURNEES entieres, et p-value du MEILLEUR par permutation -- six
hypotheses, donc la correction est obligatoire.

## LA REGLE DE DECISION

`J_petit` est **RETENUE** si et seulement si :

1. son IC 95 % d ecart au hasard **exclut zero** ;
2. son esperance **NETTE** (apres cout) est positive ;
3. la p-value du meilleur par permutation est **< 0,05** ;
4. l ecart est de meme signe sur les **deux moities** de la periode ;
5. et sur au moins **trois des quatre instruments**.

Les cinq conditions, ou rien. C est la 11e idee de ce depot a passer par ce
banc ; dix sont tombees, et le FvgLiquidityEngine lui-meme est refute.

## Ce qui ne sera PAS conclu

- **Aucun chiffre de cette mesure ne justifiera de baisser `InpFvgMinATR` sur
  le 399.** L EA y est en service sur demande explicite de l utilisateur
  (« Laisse tourner ») ; rien ne sera modifie sans qu il le demande.
- Les bougies exactes de la journee du 2026-12-08 **ne sont pas
  reconstituables** : MT5 verrouille ses fichiers d historique sans partage
  pendant que les terminaux tournent. L episode est donc diagnostique par le
  journal, qui suffit, mais les deux meches dont parle l utilisateur ne seront
  pas chiffrees une par une. Si elles comptent, il faut exporter NAS100.s
  depuis un terminal ferme, et ce sera dit comme une mesure separee.
- Un `J_petit` qui gagne ne dirait PAS que la meche marche : il dirait que les
  petits FVG se comportent autrement que les grands. Departager demanderait de
  comparer `J_petit` a `A_petit`, ce que le banc imprime, et cette comparaison
  sera lue avant toute conclusion sur la meche.

---

## CORRECTION DU 2026-12-08, LE JOUR MEME

**La premisse « aucun FVG n a jamais existe dans la memoire de l EA » est
FAUSSE.** L utilisateur a insiste, j ai regarde le graphique du 399, et le
bandeau de l EA affiche :

    FVGLE-1.00, NAS100.s  TRADING ACTIF
    sessions choisies | profil Conservateur : 4/5 confluences, score >= 65
    FVG M15 vivants : 1 | niveaux de liquidite : 10 | OB : 10
    Jour : 0 trade(s), 0 perte(s) consecutive(s)

**`FVG M15 vivants : 1`.** Un FVG VENTE est bien enregistre, vivant, et dessine
en rouge. Mon erreur vient d avoir lu le journal seul : il imprime les REJETS a
la naissance, **jamais les acceptations**. Douze rejets ne veulent donc pas dire
zero acceptation.

Ce qui tient, verifie dans le code : `InpVerbose = true` sur l instance en
service, donc `LogDec` imprime CHAQUE contact (`CONTACT`) et CHAQUE refus
(`REJET`) avec sa raison. Le journal du jour n en contient **aucun**. Le prix n
a donc pas atteint la zone : au moment du constat, son plancher est vers
26 629, le prix est a 26 584 et les plus hauts recents plafonnent vers
26 607-26 620.

**Pourquoi le prix a l air d etre dedans.** `Draw()` trace le rectangle de l
origine du FVG jusqu a `now + 6 * TfSec(LE_LTF)`, soit **trente minutes dans le
futur**. La boite depasse donc toujours la bougie courante vers la droite : a l
ecran les dernieres bougies sont DANS la boite horizontalement tout en etant
EN DESSOUS verticalement.

**Et une seconde porte attend derriere.** `InpProfile = 0` vaut
`LE_CONSERVATIVE`, qui **ecrase** les valeurs du fichier de reglages :
`RequiredConfluences()` renvoie 4 et non `InpMinConfluences = 3`, et
`RequiredScore()` renvoie `InpMinScore + 10` = 65 et non 55. Les deux valeurs du
preset sont mortes. Meme au contact, il faut 4 confluences sur 5 et un score de
65.

**Ce que la mesure en cours garde et ce qu elle perd.** La question mesuree --
le rejet sur meche dans les FVG de moins de 0,25 ATR -- reste valide et les
chiffres restent bons : elle ne dependait pas de la premisse fausse. Ce qui
tombe, c est son MOTIF : elle n explique pas l episode du jour, puisque le FVG
en cause a ete accepte, pas rejete pour sa taille. Elle sera rapportee comme ce
qu elle est, une mesure du filtre de taille, et pas comme la reponse a l
observation de l utilisateur.

**Lecon de methode.** Un journal qui ne trace que les refus ne prouve rien sur
les acceptations. J ai presente trois « preuves concordantes » qui partageaient
toutes le meme angle mort. Verifier l etat affiche par le programme lui-meme
avant de conclure sur ce qu il contient.
