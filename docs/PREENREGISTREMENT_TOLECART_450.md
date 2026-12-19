# Pre-enregistrement : l ecart absorbe, et le SL panier a 450 $

Ecrit AVANT de lire la moindre passe, le 19 decembre 2026.

## Ce que le proprietaire demande

1. « rejoue donc la derniere semaine sur le btc avec le dernier ajout de SL et
   a la place du 300 $ SL panier je veux un SL panier 450 $ »
2. « souvent le prix frolle la ligne centrale du canal mais a cause du spread
   sa ne close pas, je veux que tu calcule la difference et qu on trade comme
   si il n avais pas de spread. je vais encaisser moi meme l ecart »

## Ce qui est DEJA mesure, avant toute passe

Sur les 1 008 397 bougies M1 de 2025-2026, cote VENTE :

```
ecart median                                      16,94 $
la mediane touchee au prix affiche              548 067 bougies
la mediane touchee apres l ecart                501 537 bougies
MANQUEES a cause de l ecart                      46 530 bougies, 8,49 %
```

La correction est ASYMETRIQUE. Le test d un achat est deja `bid >= niveau`,
donc il porte sur le prix que le graphique affiche. Seules les VENTES
attendent un ecart de plus. C est pour ca qu il voit « frôler sans fermer ».

## Les six cellules

| | SL panier | securite | ecart absorbe |
|---|---|---|---|
| `t0` | 300 $ | non | non | <- ce qui roule
| `s450` | 450 $ | non | non |
| `safe` | 300 $ | 4 pos / -50 $ | non |
| `tol` | 300 $ | non | OUI |
| `s450safe` | 450 $ | 4 pos / -50 $ | non |
| `tout` | 450 $ | 4 pos / -50 $ | OUI |

Trois semaines : 2026.12.11-18 (« la derniere »), 12.04-11, 11.27-12.04.
Depot 10 000 $, son echelle 0,05 / +0,1 / 6 crans, 80 % a la mediane.

## Mes predictions, chiffrees

1. **`tol` ferme plus de paniers a la mediane que `t0`, sur les trois
   semaines.** C est mecanique : 8,49 % des touches lui sont rendues.
   Confiance : 85 %.
2. **`tol` ne gagne PAS plus pour autant.** Fermer plus tot a la mediane,
   c est aussi couper des paniers qui seraient revenus plus loin. Le gain
   retirable de `tol` sera a moins de 10 % de celui de `t0` sur au moins
   deux semaines sur trois. Confiance : 60 %.
3. **`s450` tient plus longtemps que `t0`** -- un plancher plus large se
   declenche moins souvent. Confiance : 80 %. **Et c est precisement le piege
   de la tenue sans sommet, rencontre six fois cette semaine** : une tenue
   plus longue ne vaut rien si le sommet est plus bas. Les deux se jugent
   ENSEMBLE.
4. **`safe` baisse le gain retirable de `t0`.** Couper a -50 $ un panier qui
   a ete vert, c est renoncer au retour a la mediane. Confiance : 55 %.
   C est la prediction la moins sure des quatre, et c est la fonctionnalite
   qu il a demandee : si elle tombe, je le dirai sans l habiller.
5. **Aucune des six ne survit aux trois semaines sans ruine.** Confiance :
   30 % -- trois semaines, c est court, et le compte ruine en 13 a 19 jours
   sur les mesures de decembre.

## La regle de lecture, posee d avance

Le critere est le GAIN RETIRABLE : `max(pic du repli, depot + net) - depot`,
borne basse (section 100). Il se lit AVEC la tenue en jours, jamais seul.

Une cellule n est retenue que si elle bat `t0` sur les TROIS semaines. Trois
semaines consecutives ne sont pas trois fenetres independantes : si une
cellule gagne, il faudra la rejouer sur les fenetres mecaniques avant d en
dire quoi que ce soit.

## Ce que je ne saurai PAS apres ces 18 passes

- Si le gain vient de l ecart absorbe ou du hasard de trois semaines.
- Le reglage du plancher de securite : 4 positions et -50 $ sont SES
  chiffres, pas un optimum mesure.
- Si `InpSafetyNbMin` doit compter les positions PAR SENS ou AU TOTAL. Le
  code compte `nA + nV`, donc AU TOTAL : deux achats et deux ventes l arment.
  Question posee au proprietaire ; si sa reponse est « par sens », les six
  cellules sont a refaire.
