# Compile le FVGLE sur Demo3, HORS du bac a sable de Claude (voir §107 : lance
# depuis le shell de Claude, metaeditor64 meurt sans rien ecrire et le vieux
# journal fait croire a une compilation reussie).
$src = 'C:\MT5_work\queu\MQL5\Experts\Queu\FvgLiquidityEngine.mq5'
$dst = 'C:\MT5_Demo3\MQL5\Experts\Queu'
if (-not (Test-Path $dst)) { New-Item -ItemType Directory -Force $dst | Out-Null }
Copy-Item $src "$dst\FvgLiquidityEngine.mq5" -Force
$ex  = "$dst\FvgLiquidityEngine.ex5"
$log = "$dst\FvgLiquidityEngine_v.log"
Remove-Item $ex,$log -Force -EA SilentlyContinue
& 'C:\MT5_Demo3\metaeditor64.exe' /compile:"$dst\FvgLiquidityEngine.mq5" /log:$log | Out-Null
Start-Sleep -Seconds 4
if (Test-Path $log) {
  $t = Get-Content $log -Raw -Encoding Unicode
  ($t -split "`n") | Where-Object { $_ -match 'error|warning|Result' } | ForEach-Object { '  ' + $_.Trim() }
} else { '  AUCUN JOURNAL ECRIT' }
if (Test-Path $ex) {
  "  ex5 : {0:N0} o, ecrit a {1}" -f (Get-Item $ex).Length, (Get-Item $ex).LastWriteTime.ToString('HH:mm:ss')
} else { '  PAS DE BINAIRE -- la compilation a echoue' }
