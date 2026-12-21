<#  POSER LE BREAK-EVEN EN DOLLARS DANS LE 399 (21 decembre).
    Ne part que si MT5 est ferme. Sauvegarde les graphiques, la source et le
    binaire, compile, et RESTAURE si le binaire n a pas ete reecrit.
    N ecrit AUCUNE cle du CSG : seul chart02 (le NAS) est touche.
#>
$t = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like 'C:\MT5_Demo2\*' }
if ($t) { "  ABANDON : MT5 du 399 est OUVERT (PID $($t.Id -join ','))"; exit 1 }

$h  = Get-Date -Format 'yyyyMMdd_HHmmss'
$cd = 'C:\MT5_Demo2\MQL5\Profiles\Charts\Default'
foreach ($f in @('chart01.chr','chart02.chr')) {
  if (Test-Path "$cd\$f") { Copy-Item "$cd\$f" "$cd\$f.BON_$h" -Force; "  sauvegarde $f -> $f.BON_$h" }
}

# LE CHEMIN QUI COMPTE : chart02 porte path=Experts\FvgLiquidityEngine.ex5,
# donc le robot en service est celui de la RACINE de Experts, pas celui de
# Experts\Queu (copie morte du 9 decembre). Verifie le 21 decembre.
$dst = 'C:\MT5_Demo2\MQL5\Experts' 
if (-not (Test-Path $dst)) { New-Item -ItemType Directory -Force $dst | Out-Null }
$mq5 = "$dst\FvgLiquidityEngine.mq5"
$ex5 = "$dst\FvgLiquidityEngine.ex5"
foreach ($f in @($mq5, $ex5)) { if (Test-Path $f) { Copy-Item $f "$f.avant_$h" -Force } }
$avant = if (Test-Path $ex5) { (Get-Item $ex5).LastWriteTime } else { [datetime]'2000-01-01' }

Copy-Item 'C:\MT5_work\queu\MQL5\Experts\Queu\FvgLiquidityEngine.mq5' $mq5 -Force
$log = "$dst\FvgLiquidityEngine_v.log"
Remove-Item $log -Force -EA SilentlyContinue
& 'C:\MT5_Demo2\metaeditor64.exe' /compile:"$mq5" /log:$log | Out-Null
Start-Sleep -Seconds 4
if (Test-Path $log) {
  (Get-Content $log -Raw -Encoding Unicode) -split "`n" |
    Where-Object { $_ -match 'error|warning|Result' } | ForEach-Object { '  ' + $_.Trim() }
}
$ok = (Test-Path $ex5) -and ((Get-Item $ex5).Length -gt 150000) -and ((Get-Item $ex5).LastWriteTime -gt $avant)
if (-not $ok) {
  '  BINAIRE PAS REECRIT -- je restaure la sauvegarde'
  if (Test-Path "$ex5.avant_$h") { Copy-Item "$ex5.avant_$h" $ex5 -Force }
  if (Test-Path "$mq5.avant_$h") { Copy-Item "$mq5.avant_$h" $mq5 -Force }
  exit 3
}
"  ex5 : {0:N0} o, ecrit a {1}" -f (Get-Item $ex5).Length, (Get-Item $ex5).LastWriteTime.ToString('HH:mm:ss')

# --- la cle dans chart02 (le NAS), apres InpTrailBufferATR si elle manque
$c2 = "$cd\chart02.chr"
if (-not (Test-Path $c2)) { '  chart02 absent -- la cle prendra son defaut compile (100)'; exit 0 }
$txt = [System.IO.File]::ReadAllText($c2, [System.Text.Encoding]::Unicode)
if ($txt -match '(?m)^InpBE_USD=') { $txt = $txt -replace '(?m)^InpBE_USD=.*$', 'InpBE_USD=100.0' }
elseif ($txt -match '(?m)^InpTrailBufferATR=') { $txt = $txt -replace '(?m)^(InpTrailBufferATR=.*)$', "`$1`r`nInpBE_USD=100.0" }
else { '  ni InpBE_USD ni InpTrailBufferATR dans chart02 -- je n ecris rien'; exit 0 }
[System.IO.File]::WriteAllText($c2, $txt, [System.Text.Encoding]::Unicode)
($txt -split "`r`n") | Where-Object { $_ -match '^InpBE_USD=|^InpTrailBufferATR=|^InpSmartBE=' } | ForEach-Object { '  chart02 : ' + $_ }
