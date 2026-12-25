$n = 0
while ($n -lt 300) {
  if (-not (Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like 'C:\MT5_Demo5\*' })) { break }
  Start-Sleep -Seconds 20; $n++
}
Write-Output "Demo5 libre apres $([int]($n*20/60)) min"
& (Join-Path $PSScriptRoot 'csg_tienne.ps1')
