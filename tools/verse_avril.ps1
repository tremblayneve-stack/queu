<#  Deverse les bougies M1 qui PRECEDENT le 2026.08.01, pour couvrir avril a
    juillet 2026 -- la fenetre des 14 SL panier de la section 50.

    VERSE_M1 verse au PREMIER tick, et CopyRates au premier tick renvoie
    l historique qui PRECEDE le debut du test (constat du 11 decembre). Donc
    un test d un seul jour demarrant le 2026.08.01 suffit, et il est rapide.
#>
param(
  [string] $Install = 'C:\MT5_Demo3',
  [string] $Sortie  = 'C:\MT5_work\resultats\verse_avril'
)
$exe = Join-Path $Install 'terminal64.exe'
if (-not (Test-Path $exe)) { Write-Output "ABANDON : $exe absent."; exit 2 }
$deja = Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$Install\*" }
if ($deja) { Write-Output "ABANDON : $Install tourne deja."; exit 3 }

Copy-Item 'C:\MT5_work\queu\MQL5\Experts\Crib\VERSE_M1.mq5' (Join-Path $Install 'MQL5\Experts\Crib') -Force
& (Join-Path $Install 'metaeditor64.exe') /portable /compile:"$Install\MQL5\Experts\Crib\VERSE_M1.mq5" /log 2>&1 | Out-Null
Start-Sleep -Seconds 6
if (-not (Test-Path "$Install\MQL5\Experts\Crib\VERSE_M1.ex5")) { Write-Output 'ABANDON : EX5 absent.'; exit 4 }

$set = Join-Path $Install 'MQL5\Profiles\Tester\CRIB_VERSE_M1.set'
@('InpFichier=verse_avril.csv', 'InpMax=2000000') | Set-Content -Encoding utf8 $set

New-Item -ItemType Directory -Force $Sortie | Out-Null
$liste = Join-Path $Sortie 'liste.csv'
'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
'VERSE_M1;Crib\VERSE_M1.mq5;BTCUSD;M1' | Add-Content -Encoding ascii $liste

& (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
    -Sortie $Sortie -Du '2026.08.01' -Au '2026.08.02' -Depot 10000 -Model 4 2>&1 | Out-Null

$csv = 'C:\Users\pc\AppData\Roaming\MetaQuotes\Terminal\Common\Files\verse_avril.csv'
if (Test-Path $csv) {
  $o = Get-Item $csv
  Write-Output ("verse_avril.csv : {0:N0} octets, {1}" -f $o.Length, $o.LastWriteTime.ToString('HH:mm:ss'))
  Get-Content $csv -TotalCount 2 | ForEach-Object { '  ' + $_ }
  Write-Output ('  derniere : ' + (Get-Content $csv -Tail 1))
} else { Write-Output 'CSV ABSENT' }
