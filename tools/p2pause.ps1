<#
  LE REJEU DES 24 DERNIERES HEURES, demande du 12 decembre.

  Deux cellules seulement -- le temoin (ce qui tourne sur le 399) et le meme avec
  le gardien 200 plus le SL de gel -- sur la journee que le proprietaire vient de
  vivre. Il attend que la batterie du gardien ait libere le banc : la machine n a
  que 15,7 Go et deux testeurs a la fois la mettent a genoux.
#>
$install = 'C:\MT5_Demo3'
$sortie  = 'C:\MT5_work\resultats\p2pause'
$cells   = @('pa_temoin', 'pa_15', 'pa_30', 'pa_60')
$fenetres = @(@('2026.04.01','2026.08.01'), @('2026.08.01','2026.12.01'))


# on attend que le banc soit libre
# il passe apres la batterie du gardien ET apres le rejeu de 24 h
while (-not (Test-Path 'C:\MT5_work\resultats\p24h\f20261211_h24_gardien\rapport.htm')) { Start-Sleep -Seconds 30 }
while (Get-Process metatester64 -EA SilentlyContinue) { Start-Sleep -Seconds 20 }
while (Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like "$install\*" }) { Start-Sleep -Seconds 20 }
"banc libre a $(Get-Date -Format 'HH:mm:ss')"
"$($cells.Count) cellule(s) x $($fenetres.Count) fenetre(s) = $($cells.Count * $fenetres.Count) passe(s)"

foreach ($f in $fenetres) {
$du = $f[0]; $au = $f[1]
foreach ($c in $cells) {
  $dir = Join-Path $sortie "f$($du -replace '\.','')_$c"
  New-Item -ItemType Directory -Force $dir | Out-Null
  $ini = Join-Path $dir 't.ini'
  @"
[Tester]
Expert=Crib\CANAL_SCALP_GRID_V2G.ex5
ExpertParameters=$c.set
Symbol=BTCUSD
Period=M5
Model=4
FromDate=$du
ToDate=$au
Deposit=10000
Currency=USD
Leverage=1:100
Optimization=0
ShutdownTerminal=1
Report=$dir\rapport
ReplaceReport=1
"@ | Out-File -FilePath $ini -Encoding ASCII
  Copy-Item (Join-Path $sortie "$c.set") "$install\MQL5\Profiles\Tester\$c.set" -Force
  $t0 = Get-Date
  & "$install\terminal64.exe" /portable /config:$ini | Out-Null
  $n = 0
  while ($n -lt 90 -and -not (Test-Path "$dir\rapport.htm")) { Start-Sleep -Seconds 4; $n++ }
  $s = [int]((Get-Date) - $t0).TotalSeconds
  if (Test-Path "$dir\rapport.htm") { "  $c  $s s  rapport ok" } else { "  $c  $s s  PAS DE RAPPORT" }
}
}
"fini a $(Get-Date -Format 'HH:mm:ss')"
