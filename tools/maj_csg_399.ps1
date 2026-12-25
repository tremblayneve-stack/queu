<#  METTRE LE CSG DU 399 A JOUR, et inscrire les 11 entrees manquantes.

    CE QU IL FAIT, dans cet ordre, et SEULEMENT si les deux conditions sont vraies :
      - MT5 du 399 est FERME  (je ne peux pas le fermer moi-meme)
      - le panier BTC est A PLAT (verifie dans le journal du jour)

    1. sauvegarde horodatee de l .ex5, du .mq5 et de chart01.chr
    2. copie la source du depot dans Experts\ -- LE dossier que chart01 charge,
       pas Crib\ (le piege du 16 decembre : path=Experts\CANAL_SCALP_GRID_V2.ex5)
    3. compile avec /portable, et verifie que le binaire a ete REECRIT
    4. inscrit les 11 entrees manquantes dans chart01, a leur defaut compile
       -- donc SANS changer le comportement, juste pour l ecrire noir sur blanc
    5. relit chart01 et verifie

    N ARME RIEN. La securite du panier reste a InpSafetyNbMin=0 comme le
    proprietaire l a demande ; le gel garde ses defauts.
#>
param(
  [switch]$Compiler,                 # sans ce drapeau : aucune compilation
  [string]$Install = 'C:\MT5_Demo2'
)
$src = 'C:\MT5_work\queu\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2.mq5'
$chr = Join-Path $Install 'MQL5\Profiles\Charts\Default\chart01.chr'
$ex  = Join-Path $Install 'MQL5\Experts\CANAL_SCALP_GRID_V2.ex5'
$mq  = Join-Path $Install 'MQL5\Experts\CANAL_SCALP_GRID_V2.mq5'
$h   = Get-Date -Format 'yyyyMMdd_HHmmss'
function Dire($m) { "[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m }

# --- condition 1 : MT5 ferme
$p = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like "$Install\*" }
if ($p) { Dire ("ABANDON : MT5 du 399 est OUVERT (PID " + $p.Id + "). Ferme-le d abord."); exit 1 }
Dire 'MT5 du 399 est ferme'

# --- condition 2 : le panier est a plat, VU PAR LE ROBOT LUI-MEME
# Le 25 decembre : mon ancien compteur lisait les lignes « market sell X,
# close #N buy Y » du journal du terminal. Sur une fermeture PARTIELLE, Y est
# le volume D ORIGINE de la position, pas ce qui se ferme. Resultat : des
# volumes negatifs (-0,25 et -2,53 BTC), donc impossibles. Le cumul des deals
# sur toute l histoire donnait -3,92 BTC, impossible aussi.
# La seule source fiable est le robot : il imprime « nA=<achats> nV=<ventes> »
# a chaque mesure, compte par lui sur ses propres positions.
$jl = Join-Path $Install ('MQL5\Logs\' + (Get-Date -Format 'yyyyMMdd') + '.log')
if (-not (Test-Path $jl)) { Dire 'ABANDON : journal du robot introuvable, etat du panier inconnu'; exit 2 }
$etat = $null; $quand = $null
foreach ($l in (Get-Content $jl -Encoding Unicode)) {
  if ($l -match 'nA=(\d+) nV=(\d+)') { $etat = @([int]$Matches[1], [int]$Matches[2]); $quand = ($l -split "`t")[2] }
}
if ($null -eq $etat) { Dire 'ABANDON : le robot n a imprime aucun nA=/nV= aujourd hui'; exit 2 }
Dire ("dernier etat imprime par le robot a {0} : nA={1} nV={2}" -f $quand, $etat[0], $etat[1])
if ($etat[0] -ne 0 -or $etat[1] -ne 0) { Dire 'ABANDON : des positions BTC sont ouvertes'; exit 2 }
# Le journal s arrete a la fermeture de MT5 : sa derniere ligne EST l etat final.
Dire 'panier BTC a plat'
# --- sauvegardes
foreach ($f in $ex, $mq, $chr) {
  if (Test-Path $f) { Copy-Item $f ($f + '.avant_' + $h) -Force; Dire ('sauvegarde : ' + (Split-Path $f -Leaf) + '.avant_' + $h) }
}

# --- compilation, seulement avec -Compiler
if ($Compiler) {
  Copy-Item $src $mq -Force
  $avant = if (Test-Path $ex) { (Get-Item $ex).LastWriteTime } else { [datetime]0 }
  & (Join-Path $Install 'metaeditor64.exe') /portable /compile:"$mq" /log | Out-Null
  Start-Sleep -Seconds 5
  $lg = [System.IO.Path]::ChangeExtension($mq, '.log')
  if (Test-Path $lg) { Dire ((Get-Content $lg -Encoding Unicode | Select-String 'Result:') -join '') }
  if (-not (Test-Path $ex)) { Dire 'ABANDON : pas de binaire'; exit 3 }
  if ((Get-Item $ex).LastWriteTime -le $avant) {
    Dire 'ABANDON : binaire PAS REECRIT -- je restaure la sauvegarde'
    Copy-Item ($ex + '.avant_' + $h) $ex -Force
    exit 3
  }
  Dire ("binaire reecrit : {0:N0} o a {1:HH:mm:ss}" -f (Get-Item $ex).Length, (Get-Item $ex).LastWriteTime)
} else {
  Dire 'SANS -Compiler : aucune compilation. Les cles inscrites resteront inconnues du binaire du 16 decembre.'
}

# --- les 11 entrees manquantes, a leur defaut compile (aucun changement de comportement)
$ajout = [ordered]@{
  'InpTolEcart'          = 'false'
  'InpSensUnique'        = 'true'
  'InpFigeAuRetourne'    = 'true'
  'InpFigePenteMin'      = '0.5'
  'InpFigeSiHors'        = 'false'
  'InpSafetyNbMin'       = '0'
  'InpSafetyPlancherUSD' = '-50.0'
  'InpStopMode'          = '0'
  'InpStopCourse'        = '2.0'
  'InpStopResserre'      = '0.75'
  'InpStopPlancher'      = '0.30'
}
# chart01.chr : UTF-16LE AVEC BOM, CRLF pur, et SANS saut de ligne final.
# Verifie le 24 decembre sur une copie : WriteAllLines ajoute 4 octets a la fin.
# On reecrit donc a l octet pres, a la main.
$brut = [System.IO.File]::ReadAllBytes($chr)
if ($brut[0] -ne 0xFF -or $brut[1] -ne 0xFE) { Dire 'ABANDON : chart01 n a pas le BOM UTF-16LE attendu'; exit 4 }
$texte = [System.Text.Encoding]::Unicode.GetString($brut, 2, $brut.Length - 2)
$lignes = $texte -split "`r`n"
$deja = @{}
foreach ($l in $lignes) { if ($l -match '^(Inp\w+)=') { $deja[$Matches[1]] = $true } }
$ancres = @($lignes | Where-Object { $_ -match '^InpStopPanierUSD=' })
if ($ancres.Count -ne 1) { Dire ("ABANDON : l ancre InpStopPanierUSD apparait " + $ancres.Count + " fois"); exit 4 }
$sortie = New-Object System.Collections.Generic.List[string]
$pose = 0
foreach ($l in $lignes) {
  $sortie.Add($l)
  if ($l -match '^InpStopPanierUSD=') {
    foreach ($k in $ajout.Keys) {
      if (-not $deja.ContainsKey($k)) { $sortie.Add(($k + '=' + $ajout[$k])); $pose++ }
    }
  }
}
if ($pose -eq 0) { Dire 'aucune cle a inscrire (toutes deja presentes)' }
else {
  $neufTexte = [string]::Join("`r`n", $sortie)
  $octets = New-Object System.Collections.Generic.List[byte]
  $octets.Add(0xFF); $octets.Add(0xFE)
  $octets.AddRange([System.Text.Encoding]::Unicode.GetBytes($neufTexte))
  [System.IO.File]::WriteAllBytes($chr, $octets.ToArray())
  Dire ("{0} cle(s) inscrite(s) -- {1} octets avant, {2} apres" -f $pose, $brut.Length, (Get-Item $chr).Length)
}

# --- verification : on relit
$apres = @{}
foreach ($l in (Get-Content $chr -Encoding Unicode)) { if ($l -match '^(Inp\w+)=(.*)$') { $apres[$Matches[1]] = $Matches[2].Trim() } }
Dire ("chart01 declare maintenant {0} entrees" -f $apres.Count)
$rate = @()
foreach ($k in $ajout.Keys) { if (-not $apres.ContainsKey($k)) { $rate += $k } }
if ($rate.Count) { Dire ('MANQUE ENCORE : ' + ($rate -join ', ')) } else { Dire 'les 11 entrees sont inscrites' }
foreach ($k in 'InpSensUnique','InpTolEcart','InpSafetyNbMin','InpStopPanierUSD','InpCanalPeriode') {
  Dire ("  {0,-22} {1}" -f $k, $apres[$k])
}
Dire 'FINI'
