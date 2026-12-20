# Compilation hors du bac a sable de Claude : lance depuis le terminal de
# l utilisateur, sinon metaeditor64 est un processus enfant du bac a sable et
# meurt sans ecrire ni .ex5 ni journal (memoire : MT5 meurt avec le bac a sable).
$src = 'C:\MT5_work\queu\MQL5\Experts\Crib'
foreach ($n in @('CANAL_SCALP_GRID_V2','CANAL_SCALP_GRID_V2G')) {
  Copy-Item "$src\$n.mq5" "C:\MT5_Demo3\MQL5\Experts\Crib\$n.mq5" -Force
  $ex  = "C:\MT5_Demo3\MQL5\Experts\Crib\$n.ex5"
  $log = "C:\MT5_Demo3\MQL5\Experts\Crib\${n}_v.log"
  Remove-Item $ex,$log -Force -EA SilentlyContinue
  & 'C:\MT5_Demo3\metaeditor64.exe' /compile:"C:\MT5_Demo3\MQL5\Experts\Crib\$n.mq5" /log:$log | Out-Null
  Start-Sleep -Seconds 3
  if (Test-Path $log) {
    $r = (Get-Content $log -Encoding Unicode | Where-Object { $_ -match 'Result:' }) -join ''
  } else { $r = 'PAS DE JOURNAL' }
  $s = if (Test-Path $ex) { (Get-Item $ex).Length } else { 0 }
  "  {0,-26} {1,8:N0} o  {2}" -f $n, $s, $r
}
