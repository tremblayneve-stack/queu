# Les donnees de PU Prime, et ce qu il faut en faire

Publie le 16 decembre 2026 depuis le PC Windows de l utilisateur. Le Claude du
cloud n a ni MetaTrader ni les prix du courtier : tout ce qui suit est la, pour
qu il puisse travailler quand le PC est ferme.

## Ce qui est dans `docs/donnees/`

| fichier | contenu | periode | taille |
|---|---|---|---|
| `BTCUSD_M1.csv.gz` | 1 008 397 bougies M1 | 2025.01.01 -> 2026.12.16 | 16,5 Mo |
| `BTCUSD_M5.csv.gz` | 201 746 bougies M5 | 2025.01.01 -> 2026.12.16 | 3,7 Mo |
| `NAS100_s_M5.csv.gz` | 138 485 bougies M5 | 2025.01.02 -> 2026.12.15 | 1,9 Mo |
| `csg_v2_demo.set` | les 80 reglages EXACTS de la grille en service | en place depuis le 13 dec. | 2 Ko |

Couverture des creneaux : 98,1 % pour le BTC (il tourne 7 jours sur 7), 67,4 %
pour le NAS (marche fermee la nuit et le week-end -- c est normal, pas un trou).

### Le format, et la colonne qui change tout

```
temps_serveur;open;high;low;close;volume;spread
2025.01.01 00:00;93888.3;93889.62;93809.39;93809.39;70;1595
```

- `temps_serveur` : heure du serveur du courtier, pas UTC.
- `spread` : **en POINTS**, et le point du BTCUSD vaut 0,01 $. Donc 1595 points
  = **15,95 $**. C est la piece qui manquait a toutes les simulations faites sur
  les prix de Binance : le spread reel, bougie par bougie, tel que l utilisateur
  le paie.

Avec cette colonne, un achat se fait a `close + spread/2 * point` et une vente a
`close - spread/2 * point`, ou -- plus proche de ce que le robot fait vraiment --
on prend le bid comme reference et on ajoute le spread entier pour un achat.

## Ce que ces donnees doivent servir a refaire

Les chiffres des sections S29 a S39 de l annexe du registre viennent tous de
Binance **sans spread**. Ils annoncent par exemple un PF de 2,1 a 2,8 pour
CanalContact avec le stop suiveur et le mode RSI 4. La premiere passe sur les
ticks reels de PU Prime donne, pour la version de base en M15 sur avril-aout
2025 : **-1 786 $, PF 0,86, 700 trades**, depot 10 000 $.

Premiere chose a faire : **rejouer le simulateur `tools/canal_contact_sim.py`
sur `BTCUSD_M5.csv.gz` en appliquant la colonne spread**, et comparer a ce que
le meme simulateur donnait sur Binance. L ecart entre les deux est le cout du
courtier, et c est le seul chiffre qui dise si une idee survit au reel.

## Deux choses a savoir avant de toucher a CanalContact

Lues dans le code le 16 decembre, section 65 du registre :

1. **`InpRsiTfMode` ne filtre pas, il multiplie la mise.** `PoidsRsi()` rend
   3, 2, 1 ou 0, et `Lot()` fait `risque = solde * InpRisquePct * poids / 100`.
   Le mode 4 porte donc le risque de 0,25 % a 0,75 % sur certains trades.
   Comparer son net a celui de la base compare deux tailles de position, pas un
   filtre a son absence. Toute mesure du mode 4 doit soit neutraliser le poids,
   soit le dire.
2. **Les achats paient un spread de plus que les ventes.** Les deux contacts
   sont testes sur le bid (`bid >= g_haut` et `bid <= g_bas`), donc une vente se
   fait sur la ligne et un achat un spread au-dessus. Si une mesure montre les
   ventes meilleures, la cause est peut-etre la.

## Ce qui est deja refute, et qu il ne faut pas reproposer

Chaque entree renvoie a sa section du registre.

- L entree canal + FVG n a aucun avantage : 7 recherches negatives.
- Le FvgLiquidityEngine sur NAS100 : 20 cellules, 2 fenetres, 0 positive (46),
  puis la navette de zone en zone, 14 passes, classement aleatoire (64).
- Le RSI 14 en suivi : refute hors echantillon (section du registre sur le sujet).
- Le canal gardien : il multiplie la tenue sur 2026 et **pas du tout sur 2025**
  (66 retiree par 67). Ma prediction etait fausse dans les deux sens.
- Les lots fixes sans martingale ruinent aussi, en 13 a 19 jours sur 10 000 $.
- Un seuil de SL panier en dollars absolus n est pas un reglage (49).

Le seul avantage brut jamais etabli dans ce depot : **le BTC revient a sa
moyenne en petite unite de temps**, et le spread le mange en M1.

## La regle, qui ne se negocie pas

Une idee n est retenue que si elle remplit **les quatre** conditions :

1. mieux que son temoin sur **chaque** fenetre separement, jamais en moyenne ;
2. mieux que ses **voisines** de la grille, sur chaque fenetre ;
3. le **meme classement** des cellules sur toutes les fenetres ;
4. le pic ne se deplace pas quand on raffine la grille.

Et la prediction s ecrit **avant** de lancer, dans un fichier
`docs/PREENREGISTREMENT_*.md` commite avant la premiere passe. Quatre resultats
« solides » de ce depot sont morts sur une fenetre neuve (35, 51, 53, 67) : c est
la seule defense qui ait jamais fonctionne.

## Ce qui n est pas publie, et pourquoi

L historique des trades du compte demo (`deals_csg.csv`, point 3 de
`MISSION_CLAUDE_CODE_PUBLIER_DONNEES.md`) n est **pas** dans ce commit. Ce depot
est **public** : l historique d activite d un compte, meme demo, n y va pas sans
que l utilisateur le demande explicitement. Il contient aussi deux choses que le
cloud ne peut pas utiliser sans MetaTrader : les tickets et les numeros d ordre.

Si l utilisateur le veut quand meme, il le dira, et il faudra d abord poser le
script `MQL5/Scripts/Queu/ExportDealsCSG.mq5` sur son terminal -- ce qui demande
une fermeture de MT5, donc son accord.
