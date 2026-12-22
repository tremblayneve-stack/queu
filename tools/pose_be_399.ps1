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
# /inc : sans lui le compilateur ne trouve pas <Trade/Trade.mqh>, qui est
# pourtant bien la. Les lanceurs du banc le passent depuis toujours.
& 'C:\MT5_Demo2\metaeditor64.exe' /compile:"$mq5" /inc:'C:\MT5_Demo2\MQL5' /log:$log | Out-Null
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
  if ($txt -match "(?m)^$k=") { $txt = $txt -replace "(?m)^$k=[^\r\n]*", "$k=$v" }
  elseif ($txt -match '(?m)^InpSensUnique=') { $txt = $txt -replace '(?m)^(InpSensUnique=[^\r\n]*)', "`$1`r`n$k=$v" }
  else { "  ni $k ni InpSensUnique dans chart02 -- $k laissee au defaut compile" }
}
[System.IO.File]::WriteAllText($c2, $txt, [System.Text.Encoding]::Unicode)
($txt -split "`r`n") | Where-Object {
  $_ -match '^(InpBE_USD|InpRetourne|InpNavette|InpGestZone|InpSensUnique|InpRiskPct|InpSmartBE)='
} | ForEach-Object { '  chart02 : ' + $_ }

# ===================== LE CSG DU BTC =====================
# Son accord du 21 decembre : mettre le CSG a jour aussi. Le chemin est sain
# ici (chart01 porte path=Experts\CANAL_SCALP_GRID_V2.ex5, un seul binaire),
# mais le binaire en service date du 16 decembre et il manque SIX regles qu il
# a demandees. On ne pose que celles qu il a demandees COMME DES REGLES ; le
# gel et la tolerance d ecart restent eteints, faute de verdict.
#
# GARDE : si le panier BTC n etait pas a plat a la fermeture, on ne touche PAS
# au CSG. Changer le binaire au milieu d un panier, c est changer les regles
# pendant la partie.
$jour = Get-Date -Format 'yyyyMMdd'
$jlog = "C:\MT5_Demo2\logs\$jour.log"
$aplat = $true
if (-not (Test-Path $jlog)) {
  "  journal du jour introuvable ($jlog) -- je ne touche pas au CSG"
  $aplat = $false
}
if (Test-Path $jlog) {
  # MT5 garde son journal OUVERT : ReadAllText echoue avec « le processus ne
  # peut pas acceder au fichier ». Il faut ouvrir en PARTAGE de lecture ET
  # d ecriture, sinon on lit zero et on croit le panier a plat.
  $fs = New-Object System.IO.FileStream($jlog, [System.IO.FileMode]::Open,
          [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
  $sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::Unicode)
  $brut = $sr.ReadToEnd()
  $sr.Close(); $fs.Close()
  # Le format reel : « deal #358349926 buy 0.25 BTCUSD at 44791.75 done ».
  # PAS de « / volume » : une regex qui l exigeait ne trouvait rien et rendait
  # un faux « a plat ». Garde-fou : zero transaction trouvee = on ne conclut
  # PAS que le panier est a plat, on refuse de toucher au CSG.
  $achat = 0.0; $vente = 0.0; $trouve = 0
  $ci = [System.Globalization.CultureInfo]::InvariantCulture
  foreach ($m in [regex]::Matches($brut, 'deal #\d+ (buy|sell) ([0-9.]+) BTCUSD')) {
    $trouve++
    $lot = [double]::Parse($m.Groups[2].Value, $ci)
    if ($m.Groups[1].Value -eq 'buy') { $achat += $lot } else { $vente += $lot }
  }
  $net = [math]::Abs($achat - $vente)
  "  panier BTC : {0} transaction(s) | achats {1:N2} / ventes {2:N2} -> net {3:N2}" -f $trouve, $achat, $vente, $net
  if ($trouve -eq 0) {
    '  AUCUNE transaction BTC lue dans le journal -- je ne peux pas conclure'
    $aplat = $false
  } elseif ($net -ge 0.005) { $aplat = $false }
}
if (-not $aplat) {
  '  PANIER BTC PAS A PLAT -- le CSG n est PAS touche, seul le NAS est a jour'
} else {
  $cmq = "$dst\CANAL_SCALP_GRID_V2.mq5"
  $cex = "$dst\CANAL_SCALP_GRID_V2.ex5"
  foreach ($f in @($cmq, $cex)) { if (Test-Path $f) { Copy-Item $f "$f.avant_$h" -Force } }
  $cav = if (Test-Path $cex) { (Get-Item $cex).LastWriteTime } else { [datetime]'2000-01-01' }
  "  CSG avant : {0:N0} o du {1}" -f (Get-Item $cex).Length, $cav.ToString('MM-dd HH:mm')

  Copy-Item 'C:\MT5_work\queu\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2.mq5' $cmq -Force
  $clog = "$dst\CANAL_SCALP_GRID_V2_v.log"
  Remove-Item $clog -Force -EA SilentlyContinue
  & 'C:\MT5_Demo2\metaeditor64.exe' /compile:"$cmq" /inc:'C:\MT5_Demo2\MQL5' /log:$clog | Out-Null
  Start-Sleep -Seconds 5
  if (Test-Path $clog) {
    (Get-Content $clog -Raw -Encoding Unicode) -split "`n" |
      Where-Object { $_ -match 'error|warning|Result' } | ForEach-Object { '  CSG ' + $_.Trim() }
  }
  $cok = (Test-Path $cex) -and ((Get-Item $cex).Length -gt 80000) -and ((Get-Item $cex).LastWriteTime -gt $cav)
  if (-not $cok) {
    '  CSG PAS REECRIT -- je restaure sa source ET son binaire'
    if (Test-Path "$cex.avant_$h") { Copy-Item "$cex.avant_$h" $cex -Force }
    if (Test-Path "$cmq.avant_$h") { Copy-Item "$cmq.avant_$h" $cmq -Force }
  } else {
    "  CSG apres : {0:N0} o du {1}" -f (Get-Item $cex).Length, (Get-Item $cex).LastWriteTime.ToString('MM-dd HH:mm')
    $c1 = "$cd\chart01.chr"
    if (Test-Path $c1) {
      $x = [System.IO.File]::ReadAllText($c1, [System.Text.Encoding]::Unicode)
      # SON CHOIX du 21 decembre : le SL panier passe de 300 a 1 000 $. La
      # confirmation aveugle a refute le 300 sur les trois fenetres (0 tenue
      # sur 3) ; 1 000 est le seul niveau qui ne ruine nulle part (3 sur 3).
      foreach ($kv in @(@('InpStopPanierUSD','1000.0'),
                        @('InpSensUnique','true'), @('InpSafetyNbMin','4'),
                        @('InpSafetyPlancherUSD','-50.0'), @('InpFigeAuRetourne','false'),
                        @('InpFigeSiHors','false'), @('InpTolEcart','false'),
                        @('InpStopMode','0'))) {
        $k, $v = $kv
        if ($x -match "(?m)^$k=") { $x = $x -replace "(?m)^$k=[^\r\n]*", "$k=$v" }
        elseif ($x -match '(?m)^InpStopPanierUSD=') { $x = $x -replace '(?m)^(InpStopPanierUSD=[^\r\n]*)', "`$1`r`n$k=$v" }
        else { "  ni $k ni InpStopPanierUSD dans chart01 -- $k laissee au defaut" }
      }
      [System.IO.File]::WriteAllText($c1, $x, [System.Text.Encoding]::Unicode)
      ($x -split "`r`n") | Where-Object {
        $_ -match '^(InpSensUnique|InpSafetyNbMin|InpSafetyPlancherUSD|InpFigeAuRetourne|InpTolEcart|InpStopPanierUSD|InpStopMode|InpCanalFige)='
      } | ForEach-Object { '  chart01 : ' + $_ }
    }
  }
}

# --- relance du terminal, puis on rend la main au gardien
Start-Process -FilePath 'C:\MT5_Demo2\terminal64.exe' -ArgumentList '/portable' -WorkingDirectory 'C:\MT5_Demo2'
Start-Sleep -Seconds 20
$q = Get-CimInstance Win32_Process -Filter "Name='terminal64.exe'" -EA SilentlyContinue |
     Where-Object { $_.CommandLine -like '*C:\MT5_Demo2*' }
if ($q) { "  MT5 relance, PID $($q.ProcessId)" } else { '  MT5 PAS RELANCE -- le gardien s en chargera' }
Remove-Item $pause -Force -EA SilentlyContinue
'  gardien relache'
