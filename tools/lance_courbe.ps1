<#  Attend que Demo6 se libere, puis lance la courbe de reponse.
    Lancer en arriere-plan : le script sonde toutes les 20 s, 40 min au plus. #>
$n = 0
while ($n -lt 120) {
  $p = Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -like 'C:\MT5_Demo6\*' }
  if (-not $p) { break }
  Start-Sleep -Seconds 20
  $n++
}
if (Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -like 'C:\MT5_Demo6\*' }) {
  Write-Output "ABANDON : Demo6 tourne encore apres $([int]($n*20/60)) min."
  exit 3
}
Write-Output "Demo6 libre apres $([int]($n*20/60)) min, lancement de la courbe."
& (Join-Path $PSScriptRoot 'csg_piccourbe.ps1')
