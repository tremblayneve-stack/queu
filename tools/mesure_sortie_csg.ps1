<#
  LA SORTIE EN DEUX ETAGES DE CANAL_SCALP_GRID_V2, MESUREE.

  Protocole fige d avance : docs\PREENREGISTREMENT_CSG_SORTIE_DEUX_ETAGES.md.
  Ce script n invente rien, il execute ce qui y est ecrit.

  Trois bras, deux fenetres. Chaque bras est une batterie d UNE cellule : on
  reutilise `batterie_ea.ps1` parce qu il verifie, pour chaque cellule, que
  les lignes modifiees dans le fichier de reglages correspondent exactement
  aux parametres demandes. Sans ce controle, une faute de nom mesurerait la
  configuration de depart en croyant mesurer un bras.

  POURQUOI UN TEMOIN PASSIF (bras C). L ancienne mecanique coupait les gains a
  0,0156 $. N importe quoi qui la desarme peut paraitre meilleur. Le bras C,
  qui n a aucune sortie active, dit si le bras B gagne par SA sortie ou
  seulement parce qu il a desarme l ancienne.

      powershell -File tools\mesure_sortie_csg.ps1
      powershell -File tools\mesure_sortie_csg.ps1 -Fenetre confirmation
#>
param(
  [ValidateSet('calibrage','confirmation','sensibilite','frein','frein_conf','entrees','entrees_conf','ecart','ecart_conf','ecart_t3','fin','fin_conf','fin_t3','bougie','bougie_conf','bougie_t3','bg2','bg2_conf','bg2_t3','tf','tf_conf','tf_t3','canal','canal_conf','canal_t3','verif_passif','sortie','sortie_conf','sortie_t3','dev','dev_conf','dev_t3')]
  [string] $Fenetre = 'calibrage',
  [string] $Install = 'C:\MT5_Demo3',
  [string] $Symbole = 'BTCUSD',
  [string] $TF      = 'M1',
  [string] $Racine  = 'C:\MT5_work\resultats\csg_sortie'
)

$ErrorActionPreference = 'Stop'
$ici = Split-Path -Parent $MyInvocation.MyCommand.Path

# --- les deux fenetres, telles que pre-enregistrees ------------------------
$periodes = @{
  calibrage    = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  confirmation = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  sensibilite  = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  frein        = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  frein_conf   = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  entrees      = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  entrees_conf = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  ecart        = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  ecart_conf   = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  # Troisieme fenetre, ANTERIEURE aux deux autres : les deux premieres sont
  # adjacentes dans le temps et peuvent partager un meme regime de marche.
  # Celle-ci est separee de la fenetre de calibrage, donc moins complaisante.
  ecart_t3     = @{ Du = '2026.01.01'; Au = '2026.06.01' }
  fin          = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  fin_conf     = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  fin_t3       = @{ Du = '2026.01.01'; Au = '2026.06.01' }
  bougie       = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  bougie_conf  = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  bougie_t3    = @{ Du = '2026.01.01'; Au = '2026.06.01' }
  bg2          = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  bg2_conf     = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  bg2_t3       = @{ Du = '2026.01.01'; Au = '2026.06.01' }
  tf           = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  tf_conf      = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  tf_t3        = @{ Du = '2026.01.01'; Au = '2026.06.01' }
  canal        = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  canal_conf   = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  canal_t3     = @{ Du = '2026.01.01'; Au = '2026.06.01' }
  # Verification d inertie du temoin passif : un mois suffit, on ne lit pas
  # le net mais les ETIQUETTES des paquets de sortie.
  verif_passif = @{ Du = '2026.06.01'; Au = '2026.07.01' }
  sortie       = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  sortie_conf  = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  sortie_t3    = @{ Du = '2026.01.01'; Au = '2026.06.01' }
  dev          = @{ Du = '2026.06.01'; Au = '2026.09.01' }
  dev_conf     = @{ Du = '2026.09.01'; Au = '2026.12.01' }
  dev_t3       = @{ Du = '2026.01.01'; Au = '2026.06.01' }
}

# --- ECART x MULTIPLICATEUR (5 decembre 2026) ------------------------------
# L utilisateur demande d eloigner l ecart entre renforts, « doubler peut-etre »,
# puis « essaye x1,5 a la place ». Le x1,5 peut viser l ecart ou le
# multiplicateur de lot : les deux sont en jeu dans la conversation. On croise
# donc les deux axes plutot que de deviner, ce qui repond aux deux lectures et
# montre en plus leur interaction -- un ecart plus large aide-t-il davantage
# quand le multiplicateur est deja calme ?
#
#   ecart   0,5 = ce qui tourne | 0,75 = x1,5 | 1,0 = x2
#   lot     1,0 = desarme       | 1,5 = x1,5  | 3,0 = ce qui tourne
#
# NEUF CELLULES. C est un BALAYAGE : son maximum est contamine par la taille
# de la grille (registre 14.4 et 21). Il sert a CHOISIR, la cellule choisie
# est ensuite rejouee sur la fenetre vierge. Le chiffre du maximum ne sera pas
# annonce comme un resultat.
#
# Le reste est cale sur ce qui tourne reellement sur le 399 au moment du test :
# verrou a 800 $ (valeur posee par l utilisateur a 18:15), sortie en deux
# etages, cinq renforts, une entree par bougie, graphique M5.
$ecarts = [ordered]@{
  'G_grille' = @(
    'InpEcartMinAtr      = 0.5 0.75 1.0'
    'InpLotMult          = 1.0 1.5 3.0'
    'InpMaxParSens       = 5'
    'InpEntreesParBougie = 1'
    'InpTracePaquets     = true'
    'InpSortieSimple     = true'
    'InpSortiePartMed    = 80.0'
    'InpVerrouDeclUSD    = 800.0'
    'InpFermTousVerts    = false'
    'InpTrailDollar      = 0.0'
    'InpCloseVert        = false'
  )
}

# --- LES ENTREES RESSERREES, demandees par l utilisateur le 2026-12-05 -----
# Cinq renforts au lieu de six, 0,8 ATR d ecart au lieu de 0,5, une entree par
# bougie au lieu de deux. C est un frein pose sur les ENTREES, la ou les bras
# precedents posaient un frein sur la TAILLE des lots.
#
# Les deux bras ne different QUE par InpLotMult, pour repondre a une question
# precise : des entrees plus rares et plus espacees suffisent-elles a elles
# seules a empecher l echelle d atteindre ses marches hautes, ou faut-il en
# plus desarmer le multiplicateur ? Avec cinq renforts et InpLotMult = 3,0,
# l echelle s arrete a 4,05 BTC au lieu de 14,58.
#
# La sortie est celle de l utilisateur (deux etages) dans les deux cas : c est
# son reglage qui est en service, et c est lui qu il veut voir mesure.
$entrees = [ordered]@{
  'E3_lotmult3' = @(
    'InpMaxParSens       = 5'
    'InpEcartMinAtr      = 0.8'
    'InpEntreesParBougie = 1'
    'InpLotMult          = 3.0'
    'InpTracePaquets     = true'
    'InpSortieSimple     = true'
    'InpSortiePartMed    = 80.0'
    'InpFermTousVerts    = false'
    'InpTrailDollar      = 0.0'
    'InpCloseVert        = false'
  )
  'E1_lotmult1' = @(
    'InpMaxParSens       = 5'
    'InpEcartMinAtr      = 0.8'
    'InpEntreesParBougie = 1'
    'InpLotMult          = 1.0'
    'InpTracePaquets     = true'
    'InpSortieSimple     = true'
    'InpSortiePartMed    = 80.0'
    'InpFermTousVerts    = false'
    'InpTrailDollar      = 0.0'
    'InpCloseVert        = false'
  )
}

# --- LES BRAS A FREIN (5 decembre 2026, apres la section 29) ---------------
# InpLotMult = 1,0 : la martingale est desarmee. Sans cela la taille des lots
# domine tout et la question de la sortie reste intestable (registre 29.6).
#
# Le bras D remplace le faux « temoin passif » de la premiere experience, qui
# executait l ancienne sortie mediane sans que je le sache (registre 29.3).
# D emprunte le MEME chemin de code que B, avec le seul etage median retire
# (`InpSortiePartMed = 0` est teste explicitement dans la condition). Il isole
# donc ce que l etage median apporte, au lieu de comparer deux ecritures de la
# meme politique.
#
# InpTracePaquets = true dans les trois bras : chaque fermeture ecrit son
# motif (MEDIANE / RESTE_BORDURE / BORDURE_OPPOSEE / VERROU) dans le journal
# du testeur. C est ce qui manquait pour VERIFIER qu un bras fait ce que son
# nom dit.
$freins = [ordered]@{
  'A_ancienne' = @(
    'InpLotMult       = 1.0'
    'InpTracePaquets  = true'
    'InpSortieSimple  = false'
    'InpFermTousVerts = true'
    'InpTrailDollar   = 100.0'
    'InpCloseVert     = true'
  )
  'B_deux_etages' = @(
    'InpLotMult       = 1.0'
    'InpTracePaquets  = true'
    'InpSortieSimple  = true'
    'InpSortiePartMed = 80.0'
    'InpFermTousVerts = false'
    'InpTrailDollar   = 0.0'
    'InpCloseVert     = false'
  )
  'D_bordure_seule' = @(
    'InpLotMult       = 1.0'
    'InpTracePaquets  = true'
    'InpSortieSimple  = true'
    'InpSortiePartMed = 0.0'
    'InpFermTousVerts = false'
    'InpTrailDollar   = 0.0'
    'InpCloseVert     = false'
  )
}

# --- les trois bras, tels que pre-enregistres ------------------------------
# Chaque bras donne UNE cellule : une seule valeur par parametre.
$bras = [ordered]@{
  'A_ancienne' = @(
    'InpSortieSimple  = false'
    'InpFermTousVerts = true'
    'InpTrailDollar   = 100.0'
    'InpCloseVert     = true'
  )
  'B_deux_etages' = @(
    'InpSortieSimple  = true'
    'InpSortiePartMed = 80.0'
    'InpFermTousVerts = false'
    'InpTrailDollar   = 0.0'
    'InpCloseVert     = false'
  )
  'C_temoin_passif' = @(
    'InpSortieSimple  = false'
    'InpFermTousVerts = false'
    'InpTrailDollar   = 0.0'
    'InpCloseVert     = false'
  )
}

# Le balayage de sensibilite est DECLARE EXPLORATOIRE dans le
# pre-enregistrement : il regarde la forme de la reponse, il ne choisit pas
# une valeur. Son maximum n est pas un resultat.
$sensibilite = @(
  'InpSortieSimple  = true'
  'InpSortiePartMed = 50.0 65.0 80.0 95.0'
  'InpFermTousVerts = false'
  'InpTrailDollar   = 0.0'
  'InpCloseVert     = false'
)

# --- LE CREUX EST-IL LARGE OU POINTU ? (6 decembre 2026) ------------------
# La section 32 a montre que 0,75 est un optimum INTERIEUR : ses deux voisines
# a 0,50 et 1,00 sont plus cheres des deux cotes, sur trois fenetres. Mais
# trois points de grille ne disent pas si le creux est large ou pointu.
#
# CRITERE ECRIT AVANT DE LANCER :
#   - creux LARGE  : au moins 3 des 4 valeurs (0,6 0,7 0,8 0,9) survivent aux
#                    TROIS fenetres. La propriete est reelle et c est une
#                    plage, pas un nombre.
#   - creux POINTU : 0,75 reste isole, ses voisines immediates meurent. Alors
#                    le resultat de la section 32 etait un pic de grille et il
#                    doit etre abandonne, malgre ses trois fenetres.
#
# Un seul multiplicateur ici, x3,0 : c est la seule colonne ou la question se
# pose, puisque c est la seule ou l on meurt.
$affine = [ordered]@{
  'F_creux' = @(
    'InpEcartMinAtr      = 0.6 0.7 0.8 0.9'
    'InpLotMult          = 3.0'
    'InpMaxParSens       = 5'
    'InpEntreesParBougie = 1'
    'InpTracePaquets     = true'
    'InpSortieSimple     = true'
    'InpSortiePartMed    = 80.0'
    'InpVerrouDeclUSD    = 800.0'
    'InpFermTousVerts    = false'
    'InpTrailDollar      = 0.0'
    'InpCloseVert        = false'
  )
}

# --- UNE OU DEUX ENTREES PAR BOUGIE (6 decembre 2026) ---------------------
# Toutes les grilles depuis `entrees` tournent a InpEntreesParBougie = 1, la
# valeur demandee par l utilisateur. La valeur de base du banc est 2, et les
# deux n ont JAMAIS ete comparees toutes choses egales.
#
# L enjeu n est pas le reglage mais la validite de la section 33 : le plancher
# « en dessous de 0,65 d ecart, le compte meurt a coup sur » a ete etabli
# entierement a 1 entree par bougie. Si le plancher disparait a 2, ce n est
# pas un plancher, c est un effet de la limite par bougie.
#
# Deux ecarts : 0,50 sous le plancher (mort certaine attendue), 0,80 au-dessus
# (la seule valeur survivante 3/3). Multiplicateur a 3,0, la seule colonne ou
# la survie se joue.
#
# CRITERE ECRIT AVANT DE LANCER : le plancher de la section 33 TIENT si, a
# 2 entrees par bougie, l ecart 0,50 meurt encore sur les trois fenetres. Il
# TOMBE si 0,50 survit ne serait-ce qu une fois.
$bougies = [ordered]@{
  'H_bougie' = @(
    'InpEcartMinAtr      = 0.5 0.8'
    'InpEntreesParBougie = 1 2'
    'InpLotMult          = 3.0'
    'InpMaxParSens       = 5'
    'InpTracePaquets     = true'
    'InpSortieSimple     = true'
    'InpSortiePartMed    = 80.0'
    'InpVerrouDeclUSD    = 800.0'
    'InpFermTousVerts    = false'
    'InpTrailDollar      = 0.0'
    'InpCloseVert        = false'
  )
}

# --- 1 CONTRE 2 PAR BOUGIE, A D AUTRES ECARTS (8 decembre 2026) -----------
# La section 34 conclut que 1 entree par bougie bat 2 sur les trois fenetres,
# mais a UN SEUL ecart utile (0,80), lui-meme situe sur la dent de scie de la
# section 33. Trois fenetres coherentes ne compensent pas un point unique pris
# sur une surface instable : c est exactement la configuration qui avait
# produit le faux optimum a 0,75.
#
# On rejoue donc a 0,70 et 0,90, de part et d autre de 0,80.
#
# CRITERE ECRIT AVANT DE LANCER. Six comparaisons nouvelles (2 ecarts x 3
# fenetres), comptees sur le NET :
#   - 5 ou 6 fois sur 6 pour 1    -> la regle est ETABLIE
#   - 4 fois sur 6                -> NON TRANCHE
#   - 3 fois ou moins             -> REFUTEE, et la section 34.3 tombe
$bougies2 = [ordered]@{
  'I_bougie2' = @(
    'InpEcartMinAtr      = 0.7 0.9'
    'InpEntreesParBougie = 1 2'
    'InpLotMult          = 3.0'
    'InpMaxParSens       = 5'
    'InpTracePaquets     = true'
    'InpSortieSimple     = true'
    'InpSortiePartMed    = 80.0'
    'InpVerrouDeclUSD    = 800.0'
    'InpFermTousVerts    = false'
    'InpTrailDollar      = 0.0'
    'InpCloseVert        = false'
  )
}

# --- L UNITE DE TEMPS DU GRAPHIQUE (8 decembre 2026) ----------------------
# Tout ce qui precede a tourne en M5 (et les toutes premieres passes en M1),
# sans que ce choix ait jamais ete justifie. L utilisateur demande de le
# tester.
#
# Ce que l unite de temps change ICI, et ce qu elle ne change pas :
#   - elle NE change PAS le canal : `InpCanalTF = 5` est fixe, la regression
#     est calculee en M5 quelle que soit l unite du graphique ;
#   - elle change le rythme des entrees, puisque `InpEntreesParBougie` compte
#     les bougies du GRAPHIQUE. Une entree par bougie M30 est six fois plus
#     lente qu une entree par bougie M5.
# L unite de temps est donc surtout un second levier sur la vitesse de
# remplissage de l echelle.
#
# TROIS ecarts par unite de temps, pas un seul. C est la regle tiree de la
# section 35 : valider sur plusieurs fenetres teste la robustesse au temps,
# pas au voisinage. Un effet d unite de temps vu a un seul ecart ne vaudrait
# rien, exactement comme « 1 par bougie bat 2 ».
#
# CRITERE ECRIT AVANT DE LANCER : un effet d unite de temps ne sera annonce
# que si le CLASSEMENT des unites par nombre de cellules ruinees est le MEME
# sur les trois fenetres. Sinon : non tranche.
$parTF = [ordered]@{
  'J_tf' = @(
    'InpEcartMinAtr      = 0.7 0.8 0.9'
    'InpLotMult          = 3.0'
    'InpEntreesParBougie = 1'
    'InpMaxParSens       = 5'
    'InpTracePaquets     = true'
    'InpSortieSimple     = true'
    'InpSortiePartMed    = 80.0'
    'InpVerrouDeclUSD    = 800.0'
    'InpFermTousVerts    = false'
    'InpTrailDollar      = 0.0'
    'InpCloseVert        = false'
  )
}

# --- LA VRAIE UNITE DE TEMPS : InpCanalTF (8 decembre 2026) ---------------
# Le balayage `tf` a donne QUATRE resultats identiques au centime pour M1, M5,
# M15 et M30. Ce n etait pas un bug du banc : le liste.csv portait bien les
# quatre unites et criblage.ps1 ecrit Period= dans le fichier du testeur.
#
# La cause est dans l EA. Ligne 1316 :
#     datetime bt = iTime(_Symbol, Tf(InpCanalTF), 0);
# le compteur de bougies tourne sur InpCanalTF, pas sur le graphique. Et
# l EA ne contient AUCUNE occurrence de _Period ni de PERIOD_CURRENT.
# L unite de temps du graphique est donc inerte : elle ne change rien.
#
# Le vrai levier est InpCanalTF, qui fixe a la fois la regression du canal et
# le rythme des entrees. Attention : InpCanalPeriode = 200 est en BOUGIES, donc
# passer de 5 a 30 allonge aussi le canal de 1 000 a 6 000 minutes. Les deux
# effets sont confondus dans ce balayage et ne peuvent pas etre separes ici.
#
# Trois ecarts par valeur, comme l exige la section 35.
$parCanal = [ordered]@{
  'K_canal' = @(
    'InpCanalTF          = 1 5 15 30'
    'InpEcartMinAtr      = 0.7 0.8 0.9'
    'InpLotMult          = 3.0'
    'InpEntreesParBougie = 1'
    'InpMaxParSens       = 5'
    'InpTracePaquets     = true'
    'InpSortieSimple     = true'
    'InpSortiePartMed    = 80.0'
    'InpVerrouDeclUSD    = 800.0'
    'InpFermTousVerts    = false'
    'InpTrailDollar      = 0.0'
    'InpCloseVert        = false'
  )
}

# --- CE QUE LA SORTIE APPORTE, MARTINGALE DESARMEE (8 decembre 2026) ------
# Registre section 37 point 5 : tant qu un vrai temoin SANS sortie n existe
# pas, on ne sait pas ce que la sortie apporte, seulement ce que le frein
# apporte. Le bras C de la section 29 croyait etre passif et executait en
# fait l ancienne sortie mediane (29.3). L EA a donc recu, ce jour, un
# InpSortieAucune qui coupe TOUTE sortie -- il ne reste que le plancher.
#
# Les quatre bras ne different QUE par la politique de sortie. Tout le reste
# est identique, verrou COMPRIS : il est a 0 partout. Un verrou qui solde le
# panier est lui-meme une sortie ; le laisser a 800 $ sur trois bras et a 0
# sur le passif aurait remesure le verrou en croyant mesurer la sortie.
#
# InpLotMult = 1,0 PARTOUT : c est la condition pour que la question soit
# posable (section 29.6). A 3,0 la martingale domine tout.
#
# Et le croisement avec trois ecarts applique la regle de 35.3 : un reglage
# n est pas annonce meilleur avant d avoir ete vu a trois valeurs du
# parametre le plus proche. 4 bras x 3 ecarts = 12 cellules par fenetre.
$commun = @(
  'InpEcartMinAtr      = 0.7 0.8 0.9'
  'InpLotMult          = 1.0'
  'InpMaxParSens       = 5'
  'InpEntreesParBougie = 1'
  'InpCanalTF          = 5'
  'InpTracePaquets     = true'
  'InpVerrouDeclUSD    = 0.0'
  'InpFermTousVerts    = false'
  'InpFermSiPositif    = false'
  'InpTrailDollar      = 0.0'
  'InpSLdollar         = 0.0'
  'InpCloseVert        = false'
  'InpIchiSortie       = 0'
  'InpMedSiProfit      = false'
  'InpModeSortie       = 0'
)
$sorties = [ordered]@{
  # P : AUCUNE sortie. Seul le plancher de perte ferme. Le zero.
  'P_passif'       = $commun + @('InpSortieAucune = true';  'InpSortieSimple = true';  'InpSortiePartMed = 0.0')
  # Q : un seul etage, 100 % a la bordure opposee.
  'Q_bordure'      = $commun + @('InpSortieAucune = false'; 'InpSortieSimple = true';  'InpSortiePartMed = 0.0')
  # R : deux etages, 80 % a la mediane puis le reste a la bordure. Le reglage
  #     de l utilisateur.
  'R_deux_etages'  = $commun + @('InpSortieAucune = false'; 'InpSortieSimple = true';  'InpSortiePartMed = 80.0')
  # S : l ancienne mecanique, pour reference.
  'S_ancienne'     = $commun + @('InpSortieAucune = false'; 'InpSortieSimple = false'; 'InpPartMediane   = 80.0')
}
# Une seule cellule, un seul mois : on verifie l INERTIE du bras P, pas son net.
$verifPassif = [ordered]@{
  'P_passif' = @(
    'InpEcartMinAtr      = 0.8'
    'InpLotMult          = 1.0'
    'InpMaxParSens       = 5'
    'InpEntreesParBougie = 1'
    'InpCanalTF          = 5'
    'InpTracePaquets     = true'
    'InpSortieAucune     = true'
    'InpSortieSimple     = true'
    'InpSortiePartMed    = 0.0'
    'InpVerrouDeclUSD    = 0.0'
    'InpFermTousVerts    = false'
    'InpTrailDollar      = 0.0'
    'InpCloseVert        = false'
  )
}

# --- LA LARGEUR DU CANAL (8 decembre 2026) --------------------------------
# Pre-enregistre dans docs\PREENREGISTREMENT_CSG_LARGEUR_DU_CANAL.md.
# L utilisateur observe que le prix touche la ligne basse sans que l EA bouge.
# Verifie : sa bordure basse est a 2 sigma, soit 165 $ sous la mediane, et le
# prix a manque de 62 $. La geometrie est etablie ; que la resserrer soit
# meilleur ne l est pas. InpCanalDev deplace les DEUX lignes -- celle qui fait
# sortir et celle qui fait entrer -- donc un canal serre veut aussi dire plus
# d entrees. A InpLotMult = 3,0 ce serait le mecanisme de ruine : on mesure
# donc a 1,0, et le registre dira que ca ne decrit pas le compte en service.
# Croise avec InpCanalPeriode, l autre moitie de la geometrie, comme 35.3 l exige.
$largeur = [ordered]@{
  'D_largeur' = @(
    'InpCanalDev         = 1.0 1.5 2.0 2.5'
    'InpCanalPeriode     = 120 200 300'
    'InpCanalTF          = 1'
    'InpTolAtr           = 0.15'
    'InpEcartMinAtr      = 0.5'
    'InpLotMult          = 1.0'
    'InpMaxParSens       = 6'
    'InpEntreesParBougie = 2'
    'InpTracePaquets     = true'
    'InpSortieAucune     = false'
    'InpSortieSimple     = true'
    'InpSortiePartMed    = 80.0'
    'InpVerrouDeclUSD    = 0.0'
    'InpStopPanierUSD    = 1000.0'
    'InpFermTousVerts    = false'
    'InpTrailDollar      = 0.0'
    'InpCloseVert        = false'
  )
}

$p = $periodes[$Fenetre]
$lots = switch ($Fenetre) {
  'sensibilite' { [ordered]@{ 'S_part_mediane' = $sensibilite } }
  'frein'       { $freins }
  'frein_conf'  { $freins }
  'entrees'     { $entrees }
  'entrees_conf'{ $entrees }
  'ecart'       { $ecarts }
  'ecart_conf'  { $ecarts }
  'ecart_t3'    { $ecarts }
  'fin'         { $affine }
  'fin_conf'    { $affine }
  'fin_t3'      { $affine }
  'bougie'      { $bougies }
  'bougie_conf' { $bougies }
  'bougie_t3'   { $bougies }
  'bg2'         { $bougies2 }
  'bg2_conf'    { $bougies2 }
  'bg2_t3'      { $bougies2 }
  'tf'          { $parTF }
  'tf_conf'     { $parTF }
  'tf_t3'       { $parTF }
  'canal'       { $parCanal }
  'canal_conf'  { $parCanal }
  'canal_t3'    { $parCanal }
  'verif_passif'{ $verifPassif }
  'sortie'      { $sorties }
  'sortie_conf' { $sorties }
  'sortie_t3'   { $sorties }
  'dev'         { $largeur }
  'dev_conf'    { $largeur }
  'dev_t3'      { $largeur }
  default       { $bras }
}

# Le journal du testeur est ecrit en continu dans un seul fichier par jour.
# Pour attribuer chaque ligne a un bras, on note la longueur du fichier avant
# la passe et on ne relit que ce qui a ete ajoute apres.
$dossierLog = Join-Path $Install 'Tester\logs'
function Longueur-Log {
  $f = Get-ChildItem $dossierLog -Filter '*.log' -EA SilentlyContinue |
       Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($f) { @{ Chemin = $f.FullName; Taille = $f.Length } } else { $null }
}

Write-Output "MESURE DE LA SORTIE : fenetre $Fenetre, du $($p.Du) au $($p.Au)"
Write-Output "  $Symbole $TF, ticks reels, $($lots.Count) bras"
Write-Output ('=' * 104)
Write-Output '  Le calibrage sert a CHOISIR. Seule la confirmation decide.'
Write-Output ''

$t0 = Get-Date
foreach ($nom in $lots.Keys) {
  $fich = Join-Path $env:TEMP "batterie_csg_$nom.txt"
  $lots[$nom] | Set-Content -Encoding ascii $fich
  $sortie = Join-Path $Racine "$Fenetre`_$nom"

  Write-Output ">>> bras $nom"
  $avant = Longueur-Log
  & (Join-Path $ici 'batterie_ea.ps1') `
      -Install $Install -EA 'CANAL_SCALP_GRID_V2' `
      -Relatif 'Crib\CANAL_SCALP_GRID_V2.mq5' `
      -Symbole $Symbole -TF $TF -Du $p.Du -Au $p.Au -Model 4 `
      -Batterie $fich -Sortie $sortie
  # --- la part du journal du testeur qui appartient a CE bras -------------
  if ($avant) {
    $apres = Longueur-Log
    if ($apres -and $apres.Chemin -eq $avant.Chemin -and $apres.Taille -gt $avant.Taille) {
      $fs = [IO.File]::Open($avant.Chemin, 'Open', 'Read', 'ReadWrite')
      $fs.Seek($avant.Taille, 'Begin') | Out-Null
      $buf = New-Object byte[] ($apres.Taille - $avant.Taille)
      $lu = $fs.Read($buf, 0, $buf.Length); $fs.Close()
      $txt = [Text.Encoding]::Unicode.GetString($buf, 0, $lu)
      $paq = @($txt -split "`n" | Where-Object { $_ -match 'PAQUET' })
      Set-Content -Encoding utf8 (Join-Path $sortie 'paquets.txt') $paq
      Write-Output "    $($paq.Count) ligne(s) PAQUET gardee(s)"
    }
  }
  Write-Output ''
}

Write-Output ("Termine en {0:N0} min." -f ((Get-Date) - $t0).TotalMinutes)
Write-Output "Lire : python tools\lit_rapports.py $Racine\$Fenetre`_<bras> CANAL_SCALP_GRID_V2"
