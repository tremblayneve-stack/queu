<#
  PASSES DE BACKTEST V MODEL BTC - docs/MISSION_CLAUDE_CODE_VMODEL_BTC.md section 5.

  Une passe = une copie du preset + un .ini + un dossier de resultats.
  Le preset de reference n'est JAMAIS modifie : chaque passe ecrit son propre
  .set dans MQL5\Profiles\Tester, ou le testeur resout ExpertParameters.

  REGLES DE RISQUE INTOUCHEES (section 0.2 de la mission) : InpRiskPct 0.16,
  InpMaxTradesDay 7, InpMaxConsecLoss 4, InpDailyLossPct 2.8 ne sont surcharges
  par aucune passe.

  ANNONCES : InpNewsFilter=false sur toutes les passes. Les dates CPI/NFP de la
  periode ont ete decalees par les interruptions budgetaires de 2025 et 2026 et
  les pages du BLS se contredisent, donc le fichier d'annonces n'a pas pu etre
  construit de facon fiable. Consigne de la mission section 2.7 : le dire et
  lancer avec le filtre coupe. Les 8 dates FOMC 2026 sont fiables si une passe
  de sensibilite est demandee plus tard.

  Les anciens BT_VMBTC_*.csv sont DEPLACES (pas supprimes) avant chaque passe :
  l'EA ecrit en ajout, donc un residu melangerait deux passes.
#>
param(
  [string]$Install = 'C:\MT5_Demo3',
  [string]$Symbole = 'BTCUSD',
  [string]$Du      = '2025.11.01',
  [string]$Au      = '2026.10.31',
  [double]$Depot   = 10000,
  [int]$Model      = 4,                       # 4 = ticks reels, 1 = OHLC M1
  [string]$Racine  = 'C:\MT5_work\resultats',
  [string[]]$Passes = @('A')
)

$ErrorActionPreference = 'Continue'
$Common = "$env:APPDATA\MetaQuotes\Terminal\Common\Files"
$Preset = Join-Path $Install 'MQL5\Profiles\Tester'
$exe    = Join-Path $Install 'terminal64.exe'

# Surcharges propres a chaque passe, par-dessus le preset de reference.
$Surcharges = @{
  'A' = @()                                  # reference, mode signaux
  'B' = @('InpTradeEnabled=true')             # trading simule (testeur uniquement)
  'C' = @('InpRegMinOutPct=100.0')            # FVG entierement hors canal
  'D' = @('InpRegTF=10')                      # canal M10
  'E' = @('InpMRAllowPriceOutside=false')     # chemin A seul
  # Passe F : le filtre de spread en % du SL est le seul reglage desserre, et il
  # est COUPE, pas assoupli -- un seuil intermediaire ne dirait pas combien le
  # filtre coute, seulement combien coute un autre seuil. Le spread de 17.03 $
  # reste preleve sur chaque trade par le testeur, donc l'esperance des trades
  # ainsi reintegres est mesuree nette. Demande explicite de l'utilisateur le
  # 2026.11.29. Aucune regle de risque n'est touchee.
  'F' = @('InpMaxSpreadSLPct=100.0', 'InpTradeEnabled=true')
  # Passes G et H : l'avantage du canal sur la reference aleatoire a augmente
  # en passant de M5 (+0.008 R) a M10 (+0.046 R). Deux lectures possibles :
  # soit une structure qui se renforce avec l'echelle du canal, soit du bruit
  # qui a bien voulu pointer dans ce sens une fois. La seule facon de trancher
  # est de prolonger la serie : si l'avantage continue de croitre de facon
  # ordonnee en M15 puis M30, c'est une structure ; s'il repart dans tous les
  # sens, c'etait du bruit. Demande de l'utilisateur le 2026.11.29.
  'G' = @('InpRegTF=15')
  'H' = @('InpRegTF=30')
}
$Libelle = @{
  'A' = 'reference, mode signaux'
  'B' = 'trading simule'
  'C' = 'FVG a 100 % hors canal'
  'D' = 'canal M10'
  'E' = 'chemin A seul'
  'F' = 'filtre spread/SL coupe, trading simule'
  'G' = 'canal M15'
  'H' = 'canal M30'
}

# -- garde-fous : ne jamais lancer a l'aveugle --
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja)                 { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }
if (-not (Test-Path $exe)) { Write-Output "ABANDON : $exe introuvable."; exit 3 }
$ex5 = Join-Path $Install 'MQL5\Experts\Queu\VModelBTC.ex5'
if (-not (Test-Path $ex5)) { Write-Output "ABANDON : $ex5 introuvable (non compile ?)."; exit 3 }
$ref = Join-Path $Install 'MQL5\Presets\VModelBTC_M5.set'
if (-not (Test-Path $ref)) { Write-Output "ABANDON : preset de reference $ref introuvable."; exit 3 }

$horo = Get-Date -Format 'yyyyMMdd'
foreach ($p in $Passes) {
  if (-not $Surcharges.ContainsKey($p)) { Write-Output "Passe inconnue : $p"; continue }

  $dest = Join-Path $Racine ("btc_{0}_{1}" -f $horo, $p)
  New-Item -ItemType Directory -Force $dest | Out-Null

  # Deplacer les residus de la passe precedente.
  $vieux = Join-Path $Racine ("_residus_{0}_{1}" -f $horo, $p)
  $aDeplacer = @(Get-ChildItem $Common -Filter 'BT_VMBTC_*.csv' -EA SilentlyContinue)
  if ($aDeplacer.Count) {
    New-Item -ItemType Directory -Force $vieux | Out-Null
    $aDeplacer | ForEach-Object { Move-Item $_.FullName $vieux -Force }
    Write-Output "  ($($aDeplacer.Count) CSV residuels deplaces vers $vieux)"
  }
  Get-ChildItem (Join-Path $Install 'Tester\logs') -Filter '*.log' -EA SilentlyContinue |
    Remove-Item -Force -EA SilentlyContinue

  # Preset de la passe = reference + surcharges + filtre d'annonces coupe.
  $lignes = @(Get-Content $ref)
  $ajouts = @($Surcharges[$p]) + @('InpNewsFilter=false')
  foreach ($a in $ajouts) {
    $cle = ($a -split '=')[0]
    $lignes = @($lignes | Where-Object { $_ -notmatch "^\s*$cle\s*=" })
    $lignes += $a
  }
  $setNom = "VModelBTC_passe$p.set"
  $lignes -join "`r`n" | Set-Content (Join-Path $Preset $setNom) -Encoding ASCII
  Copy-Item (Join-Path $Preset $setNom) (Join-Path $dest $setNom) -Force

  $ini = Join-Path $Install "tester_vmbtc_$p.ini"
  @"
[Tester]
Expert=Queu\VModelBTC
ExpertParameters=$setNom
Symbol=$Symbole
Period=M5
Model=$Model
Optimization=0
ForwardMode=0
FromDate=$Du
ToDate=$Au
Deposit=$Depot
Currency=USD
Leverage=1:100
ExecutionMode=0
Report=reports\vmbtc_$p
ReplaceReport=1
ShutdownTerminal=1
Visual=0
"@ | Set-Content $ini -Encoding ASCII

  Write-Output ("===== PASSE {0} : {1} | {2} -> {3} | Model={4} =====" -f $p, $Libelle[$p], $Du, $Au, $Model)
  $t0 = Get-Date
  Start-Process -FilePath $exe -ArgumentList "/config:$ini",'/portable' -Wait | Out-Null
  $secs = [int]((Get-Date) - $t0).TotalSeconds

  # Recolte
  $n = 0
  Get-ChildItem $Common -Filter 'BT_VMBTC_*.csv' -EA SilentlyContinue | ForEach-Object {
    Move-Item $_.FullName (Join-Path $dest $_.Name) -Force; $n++
  }
  $jl = Get-ChildItem (Join-Path $Install 'Tester\logs') -Filter '*.log' -EA SilentlyContinue |
          Sort-Object LastWriteTime -Desc | Select-Object -First 1
  if ($jl) { Copy-Item $jl.FullName (Join-Path $dest 'tester.log') -Force }
  $rep = Join-Path $Install "reports\vmbtc_$p.html"
  if (Test-Path $rep) { Copy-Item $rep $dest -Force }

  Write-Output ("  termine en {0}s | {1} CSV recoltes -> {2}" -f $secs, $n, $dest)
  foreach ($f in @('BT_VMBTC_decisions.csv','BT_VMBTC_shadow.csv','BT_VMBTC_trades.csv')) {
    $fp = Join-Path $dest $f
    if (Test-Path $fp) {
      $l = (Get-Content $fp -ReadCount 0).Count
      Write-Output ("    {0,-22} {1,8} lignes" -f $f, ($l - 1))
    } else {
      Write-Output ("    {0,-22} ABSENT" -f $f)
    }
  }
}
Write-Output ''
Write-Output "Resultats sous $Racine. Preset de reference inchange : $ref"
