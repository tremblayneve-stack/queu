# nas_fvgle_semaine.csv -- pourquoi le fichier n est pas encore la

Demande du 18 decembre : l historique des trades FERMES du compte demo
700140399, symbole NAS100.s, magique 20261210, du 11 decembre a aujourd hui,
en lecture seule, avec huit colonnes :

    ouverture ; fermeture ; sens ; lot ; prix_entree ; stop_initial ;
    prix_sortie ; profit_usd

## Ce que j ai pu lire, et ce que je n ai pas pu

Trois sources ont ete essayees, dans cet ordre.

**1. Le fichier d historique de MT5** --
`bases\PUPrime-Demo\trades\700140399\deals_2026.12.dat`, 1 408 632 octets. Il est
**compresse** : aucune occurrence de `NAS100.s`, ni en ASCII ni en UTF-16, ni de
`BTCUSD`. Le decoder reviendrait a deviner la disposition des champs, et une
erreur silencieuse de decalage rendrait des nombres plausibles mais faux.
**Refuse.**

**2. Les journaux du terminal** (`logs\2026121*.log`). Ils donnent bien six
colonnes sur huit : heure d ouverture, sens, lot, prix d entree, stop initial
(la ligne `market buy 9.83 NAS100.s sl: 26301.54`), heure et prix de sortie.
Mais :

- **le profit en dollars n y figure NULLE PART** -- verifie : aucune ligne
  `profit`, `balance` ou `equity` autre que « balance management has been
  disabled - demo account » ;
- **le numero magique n y figure pas non plus** ;
- et surtout, **22 deals sur 162 (14 %) sont des sorties au stop executees par
  le courtier, que le journal ne rattache a AUCUNE position**. Il en donne
  l heure, le volume et le prix, jamais le numero de la position fermee.
  Exemple verifie a la main : `deal #351808822 sell 4.59 NAS100.s at 26472.13`,
  qui est exactement le stop pose sur la position `#488566210` a 02:45:00. Les
  rattacher demanderait de deviner -- et ce sont justement les trades qui
  comptent le plus dans un post-mortem.

**Refuse aussi** : un fichier reconstruit aurait l air complet et serait faux
sur un septieme de ses lignes.

**3. L historique du compte, par un script de LECTURE SEULE.** C est la voie
juste, et elle est prete.

## Comment completer le fichier, en une action

`MQL5\Scripts\EXPORT_HISTO_NAS.mq5` est ecrit et **compile dans l installation du
399** (`EXPORT_HISTO_NAS.ex5`, 11 710 o). Il ne contient aucun appel d envoi
d ordre -- ni `OrderSend`, ni `PositionModify`, ni `PositionClose`, ni `CTrade`,
verifie hors commentaires. Il ne lit que `HistorySelect` / `HistoryDeal*` /
`HistoryOrder*` et ecrit un CSV.

1. Dans MT5, onglet **Navigateur** > **Scripts** > glisser `EXPORT_HISTO_NAS` sur
   n importe quel graphique.
2. Les quatre entrees sont deja aux bonnes valeurs (`NAS100.s`, `20261210`,
   `2026.12.11`).
3. Il ecrit `MQL5\Files\nas_fvgle_semaine.csv` et imprime dans le journal des
   Experts le nombre de positions fermees et le profit total.

Les deux EA en service n ont pas ete touches : `CANAL_SCALP_GRID_V2.ex5` est
toujours celui du 16 decembre 18:16, `FvgLiquidityEngine.ex5` celui du
9 decembre 15:34.

## Ce que le script donnera en plus

Le journal montre que **18 positions au moins sortent en plusieurs fois** (sorties
partielles). Le script les agrege en une ligne par position, avec un prix de
sortie pondere par le volume, et somme profit + swap + commission. Il imprime
aussi combien de positions sont concernees, pour que le chiffre soit lisible.
