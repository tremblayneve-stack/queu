# Compile les 5 modeles dans C:\MT5_Demo3 (JAMAIS Demo2). Verifie que chaque .ex5
# a vraiment ete reecrit : « 0 errors » sans reecriture est un piege deja paye.
param([string]$Install = 'C:\MT5_Demo3')
$ErrorActionPreference = 'Stop'
$inst = $Install
$src  = 'C:\MT5_work\queu\MQL5\Experts\Queu'
$dst  = "$inst\MQL5\Experts\Queu"
$me   = "$inst\metaeditor64.exe"

if (-not (Test-Path $me)) { "ABSENT : $me"; exit 1 }
$p = Get-Process terminal64,metatester64 -EA SilentlyContinue | Where-Object { $_.Path -like "$inst\*" }
if ($p) { "  Demo3 OCCUPE (PID $($p.Id)) -- j arrete"; exit 1 }

$modeles = @('Elan','ReplisNAS','CanalCassure','VmcCassure','RsiSuiviH4')
$ok = 0; $ko = @()

foreach ($m in $modeles) {
  Copy-Item "$src\$m.mq5" "$dst\$m.mq5" -Force
  $ex5 = "$dst\$m.ex5"
  $avant = if (Test-Path $ex5) { (Get-Item $ex5).LastWriteTime } else { [datetime]'2000-01-01' }
  Start-Sleep -Milliseconds 1100

  $log = "$env:TEMP\comp_$m.log"
  & $me /compile:"$dst\$m.mq5" /inc:"$inst\MQL5" /log:$log | Out-Null
  Start-Sleep -Seconds 2

  $txt = ''
  if (Test-Path $log) {
    $txt = (Get-Content $log -Encoding Unicode -EA SilentlyContinue) -join "`n"
    if ($txt -notmatch 'error') { $txt = (Get-Content $log -EA SilentlyContinue) -join "`n" }
  }
  $res = ($txt -split "`n" | Where-Object { $_ -match 'error|warning|Result' } | Select-Object -Last 3) -join ' | '

  if ((Test-Path $ex5) -and (Get-Item $ex5).LastWriteTime -gt $avant) {
    "  $m : REECRIT  {0:N0} o  $res" -f (Get-Item $ex5).Length
    $ok++
  } else {
    "  $m : PAS REECRIT -- $res"
    $ko += $m
  }
}
""
"  compiles : $ok / $($modeles.Count)"
if ($ko.Count) { "  ECHECS : $($ko -join ', ')" } else { "  AUCUN ECHEC" }
