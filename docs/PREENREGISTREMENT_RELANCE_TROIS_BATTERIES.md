# Relance des trois batteries a fenetres trop courtes

Ecrit le 2026-12-24, AVANT le premier calcul. Rien de ce qui suit n a ete mesure.

## Pourquoi

La section 129 a montre que `csg_matrice`, `csg_tfper` et `csg_confirm` tournaient
sur des fenetres de 14 jours (mediane reelle : 426 bougies pour csg_confirm, un jour
et demi), alors que l horizon de ruine de ce robot est de 13 a 22 jours. Une cellule
qui « survit » 14 jours n a pas vecu assez longtemps pour mourir. Elles brulaient en
plus les fenetres de confirmation f20260101 et f20260901.

## Ce qui change, et rien d autre

- Les cellules sont **les memes**, fichier par fichier : 15 pour matrice, 30 pour
  tfper, 6 pour confirm. Copiees telles quelles dans `csg_matrice2`, `csg_tfper2`,
  `csg_confirm2`. Aucun reglage n est retouche.
- Seules **les fenetres** changent : les trois du criblage, 117 a 123 jours chacune.
  - f20250101 = 2025.01.01 - 2025.05.01
  - f20250901 = 2025.09.01 - 2026.01.01
  - f20260501 = 2026.05.01 - 2026.09.01
- `csg_confirm2` ne tourne que sur **f20250501** (2025.05.01 - 2025.09.01), la seule
  fenetre de confirmation encore intacte pour les modes de sortie.
- Model 4 (ticks reels), depot 10 000 $, commission reelle. Ticks verifies presents
  de 202501 a 202612 sur les deux bancs.

## Deux defauts corriges avant de lancer

1. **Deux `.set` de csg_confirm etaient casses** : `mx_C_pic200.set` et
   `mx_D_ecart.set` avaient CR = 2 x LF (chaque ligne finissait par `\r\r\n`).
   C est exactement le piege qui a fait lire 29 booleens « false » comme TRUE et
   coute 27 passes les 18-19 decembre. Reecrits en `\r\n` propre, 86 et 84 cles
   conservees. **Les resultats de ces deux cellules dans l ancienne batterie sont
   donc a jeter, independamment de la duree des fenetres.**
2. Binaires verifies : `.ex5` plus recent que son `.mq5` sur Demo3 et Demo4, et le
   `.mq5` des deux bancs a le meme md5 que celui du depot (`1c1f745398f7`).

## Ma prediction, avant de voir quoi que ce soit

**Aucune des 51 cellules ne passera les deux criteres sur les trois fenetres.**

Raison : la grille de 486 cellules (section 125) n a trouve aucun reglage profitable
sur ces memes trois fenetres, et 108 de ses cellules se sont ruinees a 99 % de
drawdown. Les cellules de matrice et de tfper sont des variantes du meme robot sur
les memes fenetres ; rien ne laisse attendre qu elles echappent a ce que la grille a
deja montre.

Je m attends precisement a :
- **plus de la moitie des cellules ruinees** (net sous -8 500 $ sur 10 000 $) ;
- **aucune cellule positive sur les trois fenetres a la fois** ;
- un classement qui **se deplace d une fenetre a l autre**, comme il l a fait sur
  4 fenetres sur 5 (section 55).

Si je me trompe et qu une cellule tient, elle devra passer les deux criteres
ensemble -- la tenue EN % DU MAXIMUM DE SA PROPRE FENETRE, et le gain retirable lu
par la division -- avant que j en dise quoi que ce soit au proprietaire.

## Ce que cette relance ne peut pas faire

Elle ne rend pas f20260101 et f20260901 a nouveau aveugles. Une fois une fenetre
exploree pour un facteur, elle l est pour toujours. Il ne reste qu une seule fenetre
de confirmation intacte pour les modes de sortie et pour le couple TF x periode :
**f20250501**, celle que `csg_confirm2` consomme ici. Apres cette relance, il n y
aura plus aucune fenetre aveugle pour ces deux facteurs.

---

## Addendum du 24 decembre, ecrit AVANT la confirmation aveugle

### Ma prediction principale est FAUSSE

J avais ecrit : « Aucune des 51 cellules ne passera les deux criteres sur les
trois fenetres. » Les 45 rapports de csg_matrice2 sont depouilles, et chacun a
ete confronte a sa cellule (45 sains, 0 ecart). Quatre cellules passent :

    cellule     gain retirable (3 fenetres)    tenue      net
    C_expo      +5862 / +4736 / +3563          100/100/100   POSITIF partout
    C_ddurg      +293 / +8659 / +3154          100/100/100   un negatif
    C_renvol   +16018 / +1321 / +5920          100/100/100   deux negatifs
    B_fixD      +1609 /  +903 / +1300          100/100/100   negatif partout

C_expo est la seule a etre positive en NET sur les trois, avec PF 1,55 / 1,35 /
2,04. Je ne predis pas qu elle passera la confirmation : je l ai dit trop de
fois pour dix idees mortes.

### Je change les cellules de la confirmation aveugle

csg_confirm2 allait tester A_e8020, A_emed, C_ichi, C_pic, C_pic200, D_ecart --
toutes des cellules qui ONT ECHOUE au criblage, et aucune des quatre qui ont
passe. Confirmer une perdante n apprend rien, et f20250501 est la DERNIERE
fenetre intacte pour le facteur « mode de sortie ». La depenser sur les
perdantes la brulait pour la gagnante.

Les six anciennes sont sauvegardees dans csg_confirm2\avant_20261224_161012\.
La confirmation tourne desormais sur les QUATRE qui ont passe : C_expo,
C_ddurg, C_renvol, B_fixD. Les quatre .set sont en CRLF propre (CR=LF=85,
84 cles chacune), verifie a la main parce que la garde de format du lanceur
avait deja tourne a 14:36.

### Prediction de la confirmation, nominative

C_expo passera la confirmation sur f20250501 si et seulement si elle y tient
>= 95 % de 34 500 bougies ET y sort un net positif. Je ne prevois pas le
resultat. Si elle echoue, c est la 14e idee tombee et je le consignerai ainsi.

### Ce que j ai casse en chemin, consigne ici pour ne pas l oublier

A_e8020 et B_x3_6 sont LE MEME REGLAGE : leurs .set ne different que par
« InpStopPanierUSD=3000.0 » contre « 3000.00 ». La matrice ne testait donc que
14 reglages distincts sur 15, et trois passes par fenetre etaient du doublon.
Leurs chiffres sont identiques au centime sur les trois fenetres -- c est ce
qui a mis la puce a l oreille, pas une relecture du plan.
