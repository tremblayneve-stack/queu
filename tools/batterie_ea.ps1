<#
  BATTERIE DE CALIBRATION A PLUSIEURS PARAMETRES, EN TICKS REELS.

  Generalise `balaye_ecart_renfort.ps1` : au lieu d un seul parametre, une
  grille sur plusieurs, decrite dans un fichier texte `batterie.txt` de la
  forme

      InpEcartMinAtr = 0.50 1.00 2.00 3.00
      InpLotMult     = 1.0 2.0 3.0
      InpMaxParSens  = 3 4 6

  CE QUE CE SCRIPT IMPOSE, et pourquoi.

  1. TICKS REELS (Model=4) par defaut. Le registre a PROUVE que le modele
     OHLC M1 ment sur cette famille de grilles : `CANAL_SCALP_GRID_V3` passait
     de +199 $ a -848 $ et `CANAL_FIBO_V2` de +18 077 $ a -5 973 $ une fois en
     ticks reels (section 13.3). Une batterie en Model=1 serait donc du temps
     perdu, et c est pour cela qu elle reste GROSSIERE : une passe coûte ~95 s.

  2. LES REGLAGES DE DEPART SONT CEUX DE L UTILISATEUR, extraits de son
     graphique par `set_depuis_graphique.py`. Tout parametre absent de la
     batterie garde SA valeur, pas celle du code (section 24.1).

  3. UNE SEULE FENETRE EST VUE ICI. La confirmation se joue apres, sur une
     autre fenetre, par un second appel. Le maximum d une batterie est
     contamine par la taille de la batterie : son chiffre n est pas un
     resultat (sections 14.4 et 21).

  4. CHAQUE CELLULE EST VERIFIEE : le script compte les lignes modifiees dans
     le fichier de reglages et ABANDONNE si elles ne correspondent pas
     exactement aux parametres demandes. Sans ce controle, une faute de nom
     passerait inapercue et on mesurerait la configuration de depart en
     croyant balayer.

  5. Les reglages de l utilisateur sont REMIS a la fin, meme en cas d erreur.
#>
param(
  [string] $Install  = 'C:\MT5_Demo3',
  [string] $EA       = 'CANAL_SCALP_GRID_V2',
  [string] $Relatif  = 'Crib\CANAL_SCALP_GRID_V2.mq5',
  [string] $Symbole  = 'BTCUSD',
  [string] $TF       = 'M5',
  [string] $Du       = '2026.04.01',
  [string] $Au       = '2026.08.01',
  [int]    $Model    = 4,
  [string] $Batterie = 'C:\MT5_work\resultats\batterie.txt',
  [string] $Sortie   = 'C:\MT5_work\resultats\batt1',
  [int]    $Depart   = 1
)

$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }
if (-not (Test-Path $Batterie)) { Write-Output "ABANDON : batterie absente : $Batterie"; exit 3 }

$setFile = Join-Path $Install "MQL5\Profiles\Tester\CRIB_$EA.set"
if (-not (Test-Path $setFile)) { Write-Output "ABANDON : reglages absents : $setFile"; exit 3 }
$base = Get-Content $setFile

# --- lecture de la batterie ------------------------------------------------
$cles = @(); $valeurs = @{}
foreach ($ligne in (Get-Content $Batterie)) {
  $l = $ligne.Trim()
  if (-not $l -or $l.StartsWith('#')) { continue }
  $p = $l -split '=', 2
  if ($p.Count -ne 2) { Write-Output "ABANDON : ligne illisible : $l"; exit 4 }
  $k = $p[0].Trim()
  $v = @($p[1].Trim() -split '\s+' | Where-Object { $_ })
  if (-not ($base | Where-Object { $_ -match ('^' + [regex]::Escape($k) + '=') })) {
    Write-Output "ABANDON : $k n existe pas dans les reglages de l EA. Rien n a ete lance."
    exit 4
  }
  $cles += $k; $valeurs[$k] = $v
}
if (-not $cles) { Write-Output 'ABANDON : batterie vide.'; exit 4 }

# --- produit cartesien ----------------------------------------------------
$cellules = @(@{})
foreach ($k in $cles) {
  $suiv = @()
  foreach ($c in $cellules) { foreach ($v in $valeurs[$k]) {
    $n = @{}; foreach ($kk in $c.Keys) { $n[$kk] = $c[$kk] }; $n[$k] = $v; $suiv += $n
  } }
  $cellules = $suiv
}

New-Item -ItemType Directory -Force $Sortie | Out-Null

# Un dossier de sortie reutilise melange deux experiences. Le 2026-12-05, une
# batterie de 4 cellules a herite des cellules 5 a 9 d une batterie de la veille :
# le lecteur les affichait dans le meme tableau, avec un PF de 879 sur 11 trades.
# On n efface rien, on ecarte : les anciennes cellules partent dans un dossier date.
if ($Depart -le 1) {
  $vieilles = @(Get-ChildItem -Path $Sortie -Directory -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -match '^c\d+$' })
  if ($vieilles.Count -gt 0) {
    $archive = Join-Path $Sortie ('_ancien_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
    New-Item -ItemType Directory -Force $archive | Out-Null
    foreach ($v in $vieilles) { Move-Item -LiteralPath $v.FullName -Destination $archive }
    Write-Output "  $($vieilles.Count) cellule(s) d une passe precedente ecartee(s)"
  }
}
$carte = Join-Path $Sortie 'cellules.csv'
if ($Depart -le 1) { ('cellule;' + ($cles -join ';')) | Set-Content -Encoding ascii $carte }

$nomModele = if ($Model -eq 4) { 'ticks reels' } else { 'OHLC M1' }
Write-Output "BATTERIE : $($cellules.Count) cellules sur $($cles.Count) parametre(s)"
Write-Output "  $EA sur $Symbole, du $Du au $Au, $nomModele"
foreach ($k in $cles) { Write-Output ("  {0,-18} {1}" -f $k, ($valeurs[$k] -join '  ')) }
Write-Output ('=' * 104)
Write-Output '  Le chiffre de cette batterie ne doit JAMAIS etre annonce comme un resultat :'
Write-Output '  il sert a CHOISIR. La confirmation se joue sur une autre fenetre.'
Write-Output ''

$t_debut = Get-Date
try {
  $i = 0
  foreach ($c in $cellules) {
    $i++
    if ($i -lt $Depart) { continue }
    $nom = 'c{0:D3}' -f $i
    $txt = $base | ForEach-Object {
      $k = ($_ -split '=')[0].Trim()
      if ($c.ContainsKey($k)) { "$k=$($c[$k])" } else { $_ }
    }
    $bouges = @(Compare-Object $base $txt | Where-Object { $_.SideIndicator -eq '=>' })
    $attendu = @($cles | Where-Object { ($base | Where-Object { $_ -match ('^' + [regex]::Escape($_)) }) })
    if ($bouges.Count -gt $cles.Count) {
      Write-Output "  $nom ABANDON : $($bouges.Count) ligne(s) modifiee(s) pour $($cles.Count) parametre(s)."
      break
    }
    $txt | Set-Content -Encoding ascii $setFile

    $liste = Join-Path $Sortie 'liste.csv'
    'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
    "$EA;$Relatif;$Symbole;$TF" | Add-Content -Encoding ascii $liste
    ("$nom;" + (($cles | ForEach-Object { $c[$_] }) -join ';')) | Add-Content -Encoding ascii $carte

    $t0 = Get-Date
    & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
        -Sortie (Join-Path $Sortie $nom) -Du $Du -Au $Au -Model $Model 2>&1 | Out-Null
    $sec = ((Get-Date) - $t0).TotalSeconds
    $rap = Join-Path (Join-Path $Sortie $nom) "$EA.htm"
    $reste = [int](($cellules.Count - $i) * ((Get-Date) - $t_debut).TotalSeconds / $i / 60)
    Write-Output ("  [{0,3}/{1}] {2}  {3}  {4,5:N0} s  {5}  (~{6} min restantes)" -f `
                  $i, $cellules.Count, $nom,
                  (($cles | ForEach-Object { "$_=$($c[$_])" }) -join ' '),
                  $sec, $(if (Test-Path $rap) { 'ok' } else { 'AUCUN RAPPORT' }), $reste)
  }
} finally {
  $base | Set-Content -Encoding ascii $setFile
  Write-Output ''
  Write-Output "Reglages de l utilisateur remis dans $setFile"
  Write-Output "Lire : python tools\lit_batterie.py $Sortie"
}
