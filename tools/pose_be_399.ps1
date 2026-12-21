<#  METTRE A JOUR LE FVGLE DU 399 (21 decembre).

    LE CHEMIN QUI COMPTE : chart02.chr porte path=Experts\FvgLiquidityEngine.ex5,
    donc le robot en service est celui de la RACINE de Experts, PAS celui de
    Experts\Queu (copie morte du 9 decembre que rien ne charge). Verifie le
    21 decembre -- voir section 114 du registre.

    Choix du proprietaire : garder le comportement qui lui a fait +7 861 $ sur
    la semaine, donc retournement, navette et gestion par zone a false, et
    ajouter le break-even seul. Ce sont deja les defauts compiles ; on les
    ecrit quand meme dans chart02 pour qu ils soient VISIBLES dans sa boite
    de dialogue et non laisses a l implicite.

    Ne part que si MT5 est ferme. Restaure si le binaire n est pas reecrit.
    Ne touche RIEN du CSG : ni chart01, ni ses sources.
#>
# LE GARDIEN. Une tache planifiee relance MT5 des qu il disparait (sa demande
# du 17 decembre). Sans pause, il le relancerait pendant la compilation et
# verrouillerait le .ex5. Le fichier PAUSE_GARDIEN.txt est prevu pour ca.
$pause = 'C:\MT5_work\tools\PAUSE_GARDIEN.txt'
Set-Content -Path $pause -Value "pose du break-even, $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -Encoding utf8
'  gardien mis en pause'

$t = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like 'C:\MT5_Demo2\*' }
if ($t) {
  "  ABANDON : MT5 du 399 est OUVERT (PID $($t.Id -join ','))"
  Remove-Item $pause -Force -EA SilentlyContinue
  '  gardien relache'
  exit 1
}

$h  = Get-Date -Format 'yyyyMMdd_HHmmss'
$cd = 'C:\MT5_Demo2\MQL5\Profiles\Charts\Default'
foreach ($f in @('chart01.chr','chart02.chr')) {
  if (Test-Path "$cd\$f") { Copy-Item "$cd\$f" "$cd\$f.BON_$h" -Force; "  sauvegarde $f -> $f.BON_$h" }
}

$dst = 'C:\MT5_Demo2\MQL5\Experts'           # LA RACINE, celle que path= designe
$mq5 = "$dst\FvgLiquidityEngine.mq5"
$ex5 = "$dst\FvgLiquidityEngine.ex5"
foreach ($f in @($mq5, $ex5)) { if (Test-Path $f) { Copy-Item $f "$f.avant_$h" -Force } }
$avant = if (Test-Path $ex5) { (Get-Item $ex5).LastWriteTime } else { [datetime]'2000-01-01' }
"  avant : ex5 {0:N0} o du {1}" -f (Get-Item $ex5).Length, $avant.ToString('MM-dd HH:mm')

Copy-Item 'C:\MT5_work\queu\MQL5\Experts\Queu\FvgLiquidityEngine.mq5' $mq5 -Force
$log = "$dst\FvgLiquidityEngine_v.log"
Remove-Item $log -Force -EA SilentlyContinue
& 'C:\MT5_Demo2\metaeditor64.exe' /compile:"$mq5" /log:$log | Out-Null
Start-Sleep -Seconds 5
if (Test-Path $log) {
  (Get-Content $log -Raw -Encoding Unicode) -split "`n" |
    Where-Object { $_ -match 'error|warning|Result' } | ForEach-Object { '  ' + $_.Trim() }
}
$ok = (Test-Path $ex5) -and ((Get-Item $ex5).Length -gt 150000) -and ((Get-Item $ex5).LastWriteTime -gt $avant)
if (-not $ok) {
  '  BINAIRE PAS REECRIT -- je restaure la source ET le binaire'
  if (Test-Path "$ex5.avant_$h") { Copy-Item "$ex5.avant_$h" $ex5 -Force }
  if (Test-Path "$mq5.avant_$h") { Copy-Item "$mq5.avant_$h" $mq5 -Force }
  Remove-Item $pause -Force -EA SilentlyContinue
  '  gardien relache'
  exit 3
}
"  apres : ex5 {0:N0} o du {1}" -f (Get-Item $ex5).Length, (Get-Item $ex5).LastWriteTime.ToString('MM-dd HH:mm')

# --- les quatre cles decisives dans chart02 (le NAS). chart01 n est PAS touche.
$c2 = "$cd\chart02.chr"
if (-not (Test-Path $c2)) {
  '  chart02 absent -- les defauts compiles s appliqueront'
  Start-Process -FilePath 'C:\MT5_Demo2\terminal64.exe' -ArgumentList '/portable' -WorkingDirectory 'C:\MT5_Demo2'
  Remove-Item $pause -Force -EA SilentlyContinue
  exit 0
}
$txt = [System.IO.File]::ReadAllText($c2, [System.Text.Encoding]::Unicode)
foreach ($kv in @(@('InpBE_USD','100.0'), @('InpRetourne','false'),
                  @('InpNavette','false'), @('InpGestZone','false'))) {
  $k, $v = $kv
  if ($txt -match "(?m)^$k=") { $txt = $txt -replace "(?m)^$k=.*$", "$k=$v" }
  elseif ($txt -match '(?m)^InpSensUnique=') { $txt = $txt -replace '(?m)^(InpSensUnique=.*)$', "`$1`r`n$k=$v" }
  else { "  ni $k ni InpSensUnique dans chart02 -- $k laissee au defaut compile" }
}
[System.IO.File]::WriteAllText($c2, $txt, [System.Text.Encoding]::Unicode)
($txt -split "`r`n") | Where-Object {
  $_ -match '^(InpBE_USD|InpRetourne|InpNavette|InpGestZone|InpSensUnique|InpRiskPct|InpSmartBE)='
} | ForEach-Object { '  chart02 : ' + $_ }

# --- relance du terminal, puis on rend la main au gardien
Start-Process -FilePath 'C:\MT5_Demo2\terminal64.exe' -ArgumentList '/portable' -WorkingDirectory 'C:\MT5_Demo2'
Start-Sleep -Seconds 20
$q = Get-CimInstance Win32_Process -Filter "Name='terminal64.exe'" -EA SilentlyContinue |
     Where-Object { $_.CommandLine -like '*C:\MT5_Demo2*' }
if ($q) { "  MT5 relance, PID $($q.ProcessId)" } else { '  MT5 PAS RELANCE -- le gardien s en chargera' }
Remove-Item $pause -Force -EA SilentlyContinue
'  gardien relache'
