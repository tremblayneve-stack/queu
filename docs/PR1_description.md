<!--
  Texte pret a coller dans la description de la PR n° 1.
  Claude n'a pas pu la mettre a jour lui-meme : ni GitHub CLI ni jeton d'API
  sur ce poste (le push fonctionne parce que Git Credential Manager a les
  identifiants en cache, ce qui ne donne pas acces a l'API des PR).
-->

# V MODEL — NAS100, BTC et or

## État au 29 novembre 2026

### V MODEL BTC — mesuré sur données réelles, 12 mois

Première compilation sur un poste avec MetaEditor : **0 erreur**. L'unique
avertissement (`warning 39: expression not boolean`) n'était pas un bug ; la
comparaison a été rendue explicite dans les trois EA, code commun oblige.

Six passes sur **BTCUSD** chez PU Prime, du 2025.10.31 au 2026.10.30, en
**ticks réels** : A référence, B trading simulé, C seuil 100 %, D canal M10,
E chemin A seul, F filtre de spread coupé.

**Verdict : le BTC revient bien dans son canal de régression, mais ce retour ne
bat pas une entrée tirée au hasard.** Sur 3 077 retours, l'écart apparié par
heure de New York vaut **+0,008 R, IC 95 % [−0,043 ; +0,058]**. Le spread fixe
de **17,03 $** coûte 0,081 R par trade quand le retour en rapporte 0,0004 en
brut. Les deux populations perdent de l'argent. Les deux moitiés chronologiques
disent la même chose (−0,100 R puis −0,117 R) : ce n'est pas un accident de
régime.

En trades réels (passe B) : 1 055 trades, −0,0717 R d'espérance, −962,62 $ sur
10 000 $, profit factor 0,889, drawdown maximum 11,6 %.

### Réponses aux questions ouvertes

| Question | Réponse | Preuve |
|---|---|---|
| FVG à 50 % ou 100 % hors canal ? | **Sans objet** | 2 747 armements à 100 % contre 2 765 à 50 %. Le chemin B rattrape ce que le seuil écarte (A : 1 307 → 1 059, B : 1 458 → 1 688). Inopérant tant que `InpMRAllowPriceOutside=true`. |
| Chemin A ou B ? | Aucune différence | −0,111 R contre −0,104 R, intervalles superposés. Le B fournit 36 % du volume. |
| La condition FVG sert-elle ? | Non | 55 retours sans FVG sur 3 077, soit 1,8 % |
| Canal M5 ou M10 ? | **M10, mais insuffisant** | +0,046 R d'écart, stable sur les deux moitiés (+0,036 puis +0,053). Son avantage brut vaut 5,09 $ contre 17,03 $ de spread. |
| Le week-end vaut-il la peine ? | Non, mais pas à cause de la stratégie | ATR M5 de 120,40 $ en semaine contre 70,80 $ le week-end, donc le spread fixe passe de 8,48 % à 14,06 % de l'enjeu. Les entrées au hasard subissent la même pénalité. |
| Le filtre de spread sert-il ? | **Oui, à garder** | Passe F : sans lui, 1 350 trades à −0,0945 R et un drawdown qui double, de 11,6 % à 19,8 % |

### Qualité de la mesure

- **Parité EA ↔ simulateur : 100 %** sur `ARM` (186), `RETOUR_CANAL` (179),
  `SIGNAL` (109) et `REFUS_ENTREE` (70), appariés à la minute.
- 61 tests Python passés, 16/16 fichiers structurellement corrects.
- Les CSV de résultats ne sont pas versionnés (`resultats/**/*.csv`).

### Réserves à connaître

1. **La parité ne porte que sur 27 jours.** L'API Python de MetaTrader ne sert
   l'historique M1 de BTCUSD que depuis le 21 septembre 2026, même avec
   « Barres max. » à illimité, alors que le testeur lit bien les 12 mois depuis
   les mêmes fichiers `.hcc`.
2. **Filtre d'annonces coupé** sur toutes les passes. Les dates CPI et NFP de la
   période ont été décalées par les interruptions budgétaires de 2025 et 2026 et
   les pages du BLS se contredisent. Les 8 dates FOMC 2026 sont fiables si une
   passe de sensibilité est voulue.
3. **Contrôle visuel du canal non fait** (pas de contrôle d'écran sur le poste),
   remplacé par la vérification numérique des bornes et la parité à 100 %. Reste
   à confirmer à l'œil que ce canal est bien celui que l'utilisateur regarde.

### Recommandations

1. Ne pas faire tourner cette stratégie sur BTCUSD chez PU Prime. Le verdict
   porte sur le couple stratégie + courtier, pas sur l'idée de départ.
2. Tester **M15 et M30** : si l'avantage continue de croître avec l'échelle du
   canal, ce n'est pas du bruit, et il faut alors chercher un BTC moins cher.
3. `InpTradeWeekend=false` : réduit le coût, ne crée pas d'avantage.
4. Garder `InpMaxSpreadSLPct=12`.
5. Ne pas toucher à `InpRegMinOutPct` tant que le chemin B est actif.

Détail complet, chiffres et intervalles de confiance :
**`docs/VModelBTC_resultats_reels.md`**.

### Reste à faire

- V MODEL v2.3 NAS100 (`docs/MISSION_CLAUDE_CODE_VMODEL22.md`)
- V MODEL or (`docs/MISSION_CLAUDE_CODE_VMODEL_GOLD.md`)
- Parité BTC sur 12 mois, une fois l'historique M1 complet disponible
