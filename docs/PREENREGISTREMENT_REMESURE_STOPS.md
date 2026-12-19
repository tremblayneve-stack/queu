# Re-mesure des familles deja jugees, avec les runners enfin proteges

Ecrit le 18 decembre 2026, AVANT de lancer. Section 85 a montre que toutes les
passes de banc de ce depot ont tourne **sans aucun stop sur les runners** : le
garde anti-spam de `BreakEven()` tenait sur `sl == 0.0`, donc chaque refus du
courtier etait renvoye au tick suivant, sans fin, et aucun stop n a jamais ete
pose. Le proprietaire demande la re-mesure.

## Ce que je refais, et pourquoi ces deux-la

- **`praff`** : le seuil du biais du gardien, 6 cellules (temoin, 20, 30, 50,
  70, 80) x 3 fenetres = **18 passes**, sur Demo3 (seul banc qui a l historique
  2021-2024, et la fenetre 2025.04 en a besoin).
- **`p2gard`** : les periodes du gardien, 6 cellules (sans, x1.5, x2, 140, 180,
  200) x 2 fenetres = **12 passes**, sur Demo4.

Ce sont les deux familles que la section 81 a jugees sur le gain retirable.
Toutes les autres sections s appuient sur l une ou l autre.

## Le critere reste le sien

Le **gain retirable** = sommet du SOLDE moins le depot, lu par
`Balance Drawdown Maximal` en dollars divise par son pourcentage. Pas le solde
final, pas le sommet de l equity.

## Mes predictions, chiffrees

1. **Le gain retirable du temoin MONTE sur au moins 2 fenetres sur 3.** Le stop
   protege le temoin comme les autres : les pertes etaient accumulees en flottant
   puis encaissees d un coup par le SL panier. ~70 %.
2. **La famille du gardien reste a 0 sur 12 contre le temoin.** Le defaut etait
   symetrique -- temoin et cellules couraient sans stop -- donc je m attends a ce
   que le verdict de la section 81 tienne. ~65 %.
3. **Le classement de `praff` change d ordre sur au moins une fenetre** : la
   cellule en tete n est plus la meme qu avant sur >= 1 des 3. ~75 %, parce
   qu aucun classement de ce depot n a jamais survecu a un changement.
4. **Le seuil 50 reste dernier ou avant-dernier sur au moins 2 fenetres sur 3.**
   ~60 %.
5. **La tenue (`Bars`) monte pour la majorite des cellules.** ~80 %.
6. **Aucune cellule ne finit en profit.** ~85 %.
7. **Le nombre de trades monte la ou la tenue monte**, et nulle part ailleurs --
   la section 82 m a appris que le nombre de trades est gouverne par la survie,
   pas par le filtre. ~70 %.

## Ma regle de decision, ecrite d avance

- Si **une cellule du gardien passe le temoin sur 3 fenetres sur 3 ET que ses
  voisines la confirment**, alors la section 81 est **fausse** et je le dis en
  ces termes : le verdict tenait au defaut des stops, pas a l idee.
- Si la famille du gardien reste a 0 sur 12, la section 81 **tient**, et je le
  dis sans la rejouer une troisieme fois.
- Si les chiffres absolus bougent mais que les classements tiennent, je dis les
  deux : les comparaisons etaient valides, les chiffres ne l etaient pas.
- **Tout chiffre de ce depot anterieur au 17 decembre reste a lire comme celui
  d un robot casse**, quel que soit le resultat d aujourd hui.
