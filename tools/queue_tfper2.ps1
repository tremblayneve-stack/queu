<#
  Met csg_tfper2 en file DERRIERE csg_matrice2, sur le MEME banc (Demo3).
  Demo4 restait bloque : son agent demarrait puis ne testait rien. On ne
  cherche pas a le reparer ici, on utilise le banc qui marche, un a la fois.
#>
$ErrorActionPreference = 'Stop'
$Install = 'C:\MT5_Demo3'
$Sortie  = 'C:\MT5_work\resultats\csg_tfper2'
$Fen     = @('2025.01.01-2025.05.01', '2025.09.01-2026.01.01', '2026.05.01-2026.09.01')

Write-Output ("[{0}] attente que {1} se libere" -f (Get-Date -Format 'HH:mm:ss'), $Install)
while ($true) {
  $busy = Get-Process terminal64, metatester64 -EA SilentlyContinue |
          Where-Object { $_.Path -like "$Install\*" }
  if (-not $busy) { break }
  Start-Sleep -Seconds 60
}
Write-Output ("[{0}] banc libre, depart" -f (Get-Date -Format 'HH:mm:ss'))

# Le generateur de csg_tfper.ps1 a besoin du reglage de base dans l install
$base = Join-Path $Install 'MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2.set'
if (-not (Test-Path $base)) { Write-Output "ABANDON : $base absent"; exit 2 }

foreach ($f in $Fen) {
  $jrn = Join-Path $Sortie ("log_" + ($f -replace '[\.\-]', '') + ".txt")
  Write-Output ("[{0}] fenetre {1}" -f (Get-Date -Format 'HH:mm:ss'), $f)
  & powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\MT5_work\queu\tools\csg_tfper.ps1' `
      -Install $Install -Sortie $Sortie -Model 4 -Depot 10000 -Fenetres $f *>&1 |
      Out-File -Encoding utf8 $jrn
  $n = (Get-ChildItem $Sortie -Recurse -Filter '*.htm' -EA SilentlyContinue).Count
  Write-Output ("[{0}] {1} rapport(s) au total" -f (Get-Date -Format 'HH:mm:ss'), $n)
}
Write-Output ("[{0}] FINI" -f (Get-Date -Format 'HH:mm:ss'))
