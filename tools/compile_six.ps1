# Compile les six robots neufs dans le banc Demo3 et verifie que le .ex5 est REECRIT.
$ErrorActionPreference = 'Continue'
$me  = 'C:\MT5_Demo3\metaeditor64.exe'
$dir = 'C:\MT5_Demo3\MQL5\Experts\Queu'
$EA  = @('BtcRegimeEA','CanalMartingaleCalib','NasEnsemble','NasOrbRegime','NasOvernightTrend','NasTrendPullback')

function Dire($m) { Write-Output ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

if (-not (Test-Path $me)) { Dire "ABANDON : $me introuvable"; exit 2 }
Dire ("MetaEditor : {0}" -f (Get-Item $me).LastWriteTime.ToString('yyyy-MM-dd'))

$ok = 0; $ko = @()
foreach ($e in $EA) {
  $src = Join-Path $dir ($e + '.mq5')
  $ex5 = Join-Path $dir ($e + '.ex5')
  if (-not (Test-Path $src)) { Dire "$e : SOURCE ABSENTE"; $ko += $e; continue }
  if (Test-Path $ex5) { Remove-Item $ex5 -Force }
  $log = Join-Path $env:TEMP ($e + '_compile.log')
   & $me /portable /compile:$src /log:$log | Out-Null
  Start-Sleep -Milliseconds 400
  if (Test-Path $ex5) {
    Dire ("{0} : ex5 ECRIT, {1} o" -f $e, (Get-Item $ex5).Length)
    $ok++
  } else {
    Dire "$e : BINAIRE PAS ECRIT"
    $ko += $e
    if (Test-Path $log) {
      Get-Content $log -Encoding Unicode -Tail 12 | Where-Object { $_ -match 'error|warning' } | ForEach-Object { Dire ("    " + $_) }
    }
  }
}
Dire ("BILAN : {0} compiles, {1} rates" -f $ok, $ko.Count)
if ($ko.Count) { Dire ("rates : " + ($ko -join ', ')) }
