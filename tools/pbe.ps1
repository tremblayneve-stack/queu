<#  VERIFIER QUE LE BREAK-EVEN EN DOLLARS AGIT VRAIMENT (21 decembre).
    Deux cellules sur NAS100.s : InpBE_USD = 0 (temoin) et 100. On ne juge pas
    ici le rendement -- deux fenetres ne jugent rien -- on verifie que la regle
    se declenche, que le journal l annonce, et combien de fois le courtier refuse.
#>
param(
  [string]$Install = 'C:\MT5_Demo3',
  [int]   $Part = 0,
  [int]   $Parts = 1,
  [int]   $Depot = 10000,
  [string]$Suffixe = '',
  [string]$Cellules = 'be0,be100',
  [string]$Du = '2026.09.01',
  [string]$Au = '2026.11.01'
)
$sortie = 'C:\MT5_work\resultats\pbe' + $Suffixe
New-Item -ItemType Directory -Force $sortie | Out-Null

# --- garde 1 : le banc est-il libre ?
$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { "[$Install] ABANDON : le banc tourne deja (PID $($deja.Id -join ','))"; exit 3 }

# --- garde 2 : le binaire est-il plus recent que la source ?
$src = Join-Path $Install 'MQL5\Experts\Queu\FvgLiquidityEngine.mq5'
$ex5 = Join-Path $Install 'MQL5\Experts\Queu\FvgLiquidityEngine.ex5'
if (-not (Test-Path $ex5)) { "[$Install] ABANDON : pas de binaire"; exit 4 }
if ((Get-Item $src).LastWriteTime -gt (Get-Item $ex5).LastWriteTime) {
  "[$Install] ABANDON : la source est plus recente que le binaire"; exit 5
}
"[$Install] binaire : {0:N0} o du {1}" -f (Get-Item $ex5).Length, (Get-Item $ex5).LastWriteTime.ToString('HH:mm:ss')

# --- garde 3 : chaque preset porte-t-il son BOM ? (voir garde 6)
foreach ($c in @($Cellules -split ',')) {
  $s = Join-Path $Install "MQL5\Profiles\Tester\CRIB_FvgLiquidityEngine_$c.set"
  if (-not (Test-Path $s)) { "[$Install] ABANDON : preset absent : $s"; exit 6 }
  $b = [System.IO.File]::ReadAllBytes($s)
  if ($b[0] -ne 0xFF -or $b[1] -ne 0xFE) {
    "[$Install] ABANDON : $c n a pas de BOM UTF-16 -- MT5 l ignorerait en silence"; exit 7
  }
}
"[$Install] les deux presets portent leur BOM"

$fenetres = @(
  @('f20260901','2026.09.01','2026.10.01'),
  @('f20261001','2026.10.01','2026.11.01'),
  @('f20261101','2026.11.01','2026.12.01'),
  @('f20261201','2026.12.01','2026.12.20'),
  @('fLIVE','2026.12.11','2026.12.19')
)

$premiere = $true
foreach ($c in @($Cellules -split ',')) {
  foreach ($f in $fenetres) {
    $nom = "$c`_$($f[0])"
    $csv = Join-Path $sortie "liste_$nom.csv"
    "ea;relatif;symbole;timeframe;origine;inputs;lignes_code;source" | Set-Content $csv -Encoding UTF8
    "FvgLiquidityEngine_$c;Queu\FvgLiquidityEngine.mq5;NAS100.s;M5;pbe;103;2500;$src" | Add-Content $csv -Encoding UTF8

    & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $csv `
        -Sortie (Join-Path $sortie $nom) -Du $f[1] -Au $f[2] -Depot $Depot -Model 4

    if ($premiere) {
      $premiere = $false
      # --- garde 5 : la premiere passe a-t-elle vu des bougies ?
      $rap = Join-Path (Join-Path $sortie $nom) "FvgLiquidityEngine_$c.htm"
      if (Test-Path $rap) {
        $txt = Get-Content $rap -Raw -Encoding Unicode
        if ($txt -match '>Bars:<[^0-9]*0<') {
          "[$Install] ABANDON : la premiere passe n a vu AUCUNE bougie"; exit 8
        }
      }
      # --- garde 6 : LE PRESET A-T-IL SEULEMENT ETE LU ? (21 decembre)
      # Un .set en UTF-16 SANS BOM est ignore en silence par MT5, qui retombe
      # alors sur les defauts compiles -- dont InpTradeEnabled=false. La passe
      # rend un solde intact, zero trade, et PAS UNE SEULE ERREUR.
      $tr = Join-Path (Join-Path $sortie $nom) "FvgLiquidityEngine_$c.log.txt"
      if (Test-Path $tr) {
        $jt = [System.IO.File]::ReadAllText($tr, [System.Text.Encoding]::Unicode)
        if ($jt -match 'SIGNAUX SEULEMENT') {
          "[$Install] ABANDON : le robot tourne en SIGNAUX SEULEMENT -- preset non lu"; exit 9
        }
      }
    }
  }
}
"[$Install] pbe terminee"
