<#
  LES TROIS BATTERIES, EN FILE, SUR UN SEUL BANC.

  Pourquoi un seul script : le 24 decembre, matrice2 et tfper2 ont tourne en
  meme temps sur C:\MT5_Demo3 pendant 86 secondes. Les deux lanceurs copient
  leur cellule dans LE MEME fichier
  MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2G.set : la passe C_cool a donc
  tourne avec les reglages de tfper. Verifie, pas suppose -- le rapport
  annoncait InpSortieSimple=true alors que sa cellule dit false.

  Ici tout est sequentiel dans un seul processus. Aucun recouvrement possible.
#>
$ErrorActionPreference = 'Stop'
$Install = 'C:\MT5_Demo3'
$Outils  = 'C:\MT5_work\queu\tools'
$Res     = 'C:\MT5_work\resultats'

$PLAN = @(
  @{ nom = 'csg_matrice2'; script = 'csg_matrice.ps1'; fen = @('2025.01.01-2025.05.01','2025.09.01-2026.01.01','2026.05.01-2026.09.01') },
  @{ nom = 'csg_tfper2';   script = 'csg_tfper.ps1';   fen = @('2025.01.01-2025.05.01','2025.09.01-2026.01.01','2026.05.01-2026.09.01') },
  @{ nom = 'csg_confirm2'; script = 'csg_matrice.ps1'; fen = @('2025.05.01-2025.09.01') }
)

function Dire($m) { Write-Output ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

# Garde 1 : le banc doit etre libre AVANT de commencer
$busy = Get-Process terminal64, metatester64 -EA SilentlyContinue | Where-Object { $_.Path -like "$Install\*" }
if ($busy) { Dire "ABANDON : $Install tourne deja (PID $($busy.Id -join ','))"; exit 3 }

# Garde 2 : le binaire doit etre plus recent que sa source
$src = Join-Path $Install 'MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5'
$ex5 = Join-Path $Install 'MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.ex5'
if (-not (Test-Path $ex5)) { Dire "ABANDON : $ex5 absent"; exit 4 }
if ((Get-Item $ex5).LastWriteTime -le (Get-Item $src).LastWriteTime) { Dire 'ABANDON : binaire perime'; exit 4 }
Dire ("binaire du {0}, source du {1} -- a jour" -f (Get-Item $ex5).LastWriteTime.ToString('MM-dd HH:mm'), (Get-Item $src).LastWriteTime.ToString('MM-dd HH:mm'))

# Garde 3 : tous les .set en CRLF propre
foreach ($e in $PLAN) {
  $d = Join-Path $Res $e.nom
  foreach ($s in Get-ChildItem (Join-Path $d '*.set') -EA SilentlyContinue) {
    $o = [IO.File]::ReadAllBytes($s.FullName)
    $cr = ($o | Where-Object { $_ -eq 13 }).Count
    $lf = ($o | Where-Object { $_ -eq 10 }).Count
    if ($cr -ne $lf) { Dire ("ABANDON : {0} a CR={1} LF={2}" -f $s.Name, $cr, $lf); exit 5 }
  }
  Dire ("{0} : {1} .set en CRLF propre" -f $e.nom, (Get-ChildItem (Join-Path $d '*.set') -EA SilentlyContinue).Count)
}

$t0 = Get-Date
foreach ($e in $PLAN) {
  $d = Join-Path $Res $e.nom
  foreach ($f in $e.fen) {
    Dire ("{0} -- fenetre {1}" -f $e.nom, $f)
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Outils $e.script) `
        -Install $Install -Sortie $d -Model 4 -Depot 10000 -Fenetres $f *>&1 |
        Out-File -Append -Encoding utf8 (Join-Path $d 'relance.log')
    $n = (Get-ChildItem $d -Recurse -Filter '*.htm' -EA SilentlyContinue).Count
    Dire ("{0} : {1} rapport(s), {2:N0} min ecoulees" -f $e.nom, $n, ((Get-Date) - $t0).TotalMinutes)
  }
}
Dire ("FINI en {0:N0} min" -f ((Get-Date) - $t0).TotalMinutes)
