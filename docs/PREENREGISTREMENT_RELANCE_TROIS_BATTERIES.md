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
