<#  L ECART ABSORBE : test apparie, 2 bras x 6 fenetres = 12 passes.

    base.set  InpTolEcart=false     bid.set  InpTolEcart=true
    Une seule ligne fonctionnelle differe. Geometrie en service sur le BTC du 399.

    Pre-enregistrement : docs/PREENREGISTREMENT_ECART_ABSORBE.md
    REPRENABLE : une passe dont le rapport existe deja est sautee.

    Toutes les gardes des batteries precedentes, plus deux neuves du 24 decembre :
      - /portable a la compilation (sinon les includes partent dans %APPDATA%)
      - trading arme dans les presets (pneuf : 18 passes a zero trade)
      - le journal de chaque passe est GARDE avant d etre efface
#>
param(
  [string]$Install = 'C:\MT5_Demo3'
)
$sortie = 'C:\MT5_work\resultats\pecart3'
$ea     = 'CANAL_SCALP_GRID_V2G'
$cells  = @('base','bid')
$fenetres = @(@('2025.01.01','2025.05.01'),
              @('2025.05.01','2025.09.01'),
              @('2025.09.01','2026.01.01'),
              @('2026.01.01','2026.05.01'),
              @('2026.05.01','2026.09.01'),
              @('2026.09.01','2026.11.01'))

function Dire($m) { "[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m }

# --- garde 0 : le disque
$libre = (Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'").FreeSpace / 1GB
if ($libre -lt 15) { Dire ("ABANDON : {0:N1} Go libres seulement" -f $libre); exit 4 }
Dire ("disque : {0:N1} Go libres" -f $libre)

# --- garde 1 : les ticks
$tk = "$Install\bases\PUPrime-Demo\ticks\BTCUSD"
$manque = @()
foreach ($f in $fenetres) {
  $a = [datetime]::ParseExact($f[0], 'yyyy.MM.dd', $null)
  $b = [datetime]::ParseExact($f[1], 'yyyy.MM.dd', $null)
  for ($m = $a; $m -lt $b; $m = $m.AddMonths(1)) {
    $n = '{0:yyyyMM}.tkc' -f $m
    if (-not (Test-Path (Join-Path $tk $n))) { $manque += $n }
  }
}
if ($manque.Count) { Dire ("TICKS MANQUANTS : " + ($manque -join ', ')); exit 1 }
Dire "ticks verifies sur les 6 fenetres"

# --- garde 2 : le binaire, avec /portable et verification d horodatage
Copy-Item 'C:\MT5_work\queu\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5' "$Install\MQL5\Experts\Crib\" -Force
$ex = "$Install\MQL5\Experts\Crib\$ea.ex5"
$avant = if (Test-Path $ex) { (Get-Item $ex).LastWriteTime } else { [datetime]0 }
& "$Install\metaeditor64.exe" /portable /compile:"$Install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5" /log | Out-Null
Start-Sleep -Seconds 4
$lg = "$Install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.log"
if (Test-Path $lg) { Dire ((Get-Content $lg -Encoding Unicode | Select-String 'Result:') -join '') }
if (-not (Test-Path $ex)) { Dire 'PAS DE BINAIRE'; exit 1 }
if ((Get-Item $ex).LastWriteTime -le $avant) { Dire 'BINAIRE PAS REECRIT'; exit 1 }
Dire ("binaire reecrit a {0:HH:mm:ss}" -f (Get-Item $ex).LastWriteTime)

# --- garde 3 : la fonctionnalite testee est bien dans la source
$s = "$Install\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2G.mq5"
$n = (Select-String -Path $s -Pattern 'InpTolEcart' -EA SilentlyContinue).Count
if ($n -lt 2) { Dire "LA SOURCE N A PAS l absorption de l ecart ($n occurrence)"; exit 1 }
Dire "source : absorption de l ecart presente ($n occurrences)"

# --- garde 4 : format des .set
foreach ($c in $cells) {
  $p = Join-Path $sortie "$c.set"
  if (-not (Test-Path $p)) { Dire "ABANDON : $c.set absent"; exit 6 }
  $o = [System.IO.File]::ReadAllBytes($p)
  $cr = 0; $lf = 0
  for ($i = 0; $i -lt $o.Length; $i++) { if ($o[$i] -eq 13) { $cr++ }; if ($o[$i] -eq 10) { $lf++ } }
  if ($cr -ne $lf) { Dire "ABANDON : $c.set a $cr CR pour $lf LF"; exit 6 }
}
Dire ("format des .set : {0} fichiers en CRLF propre" -f $cells.Count)

# --- garde 5 : les deux cellules ne different QUE par InpTolEcart
$a = Get-Content (Join-Path $sortie 'base.set') | Where-Object { $_ -notmatch '^;' }
$b = Get-Content (Join-Path $sortie 'bid.set')  | Where-Object { $_ -notmatch '^;' }
$d = Compare-Object $a $b | Where-Object { $_.InputObject -notmatch 'InpTolEcart' }
if ($d) { Dire ("ABANDON : les deux cellules different ailleurs : " + (($d.InputObject) -join ' | ')); exit 6 }
Dire "appariement verifie : seul InpTolEcart differe"

# --- garde 6 (24 decembre) : LA CELLULE EST-ELLE BIEN LE ROBOT EN SERVICE ?
#     Premier essai : j ai bati les cellules sur les defauts COMPILES de la V2G
#     en ne reprenant du chart01 que la geometrie. Resultat : InpCooldownH a 24 h
#     au lieu de 0, lots 0,01/0,01 au lieu de 0,05/0,1, sortie simple eteinte.
#     350 trades par fenetre au lieu de 4 000, et un robot qui n est pas le sien.
$chr = 'C:\MT5_Demo2\MQL5\Profiles\Charts\Default\chart01.chr'
if (Test-Path $chr) {
  $vivant = @{}
  foreach ($l in (Get-Content $chr -Encoding Unicode)) {
    if ($l -match '^(Inp\w+)=(.*)$') { $vivant[$Matches[1]] = $Matches[2].Trim() }
  }
  $ecarts = @()
  foreach ($l in (Get-Content (Join-Path $sortie 'base.set'))) {
    if ($l -match '^(Inp\w+)=(.*)$') {
      $k = $Matches[1]; $v = $Matches[2].Trim()
      if ($vivant.ContainsKey($k) -and $vivant[$k] -ne $v -and $k -ne 'InpMagic' -and $k -ne 'InpTolEcart') {
        $ecarts += ("{0} : chart01 {1}, cellule {2}" -f $k, $vivant[$k], $v)
      }
    }
  }
  if ($ecarts.Count) {
    Dire ("ABANDON : la cellule n est pas le robot en service -- " + ($ecarts -join ' ; '))
    exit 9
  }
  Dire ("cellule conforme au robot en service : {0} cles comparees a chart01" -f $vivant.Count)
} else { Dire 'AVERTISSEMENT : chart01 introuvable, comparaison au robot en service impossible' }

New-Item -ItemType Directory -Force $sortie | Out-Null
$setFile = "$Install\MQL5\Profiles\Tester\CRIB_$ea.set"
New-Item -ItemType Directory -Force (Split-Path $setFile) | Out-Null
$liste = Join-Path $sortie '_liste.csv'
"ea;relatif;symbole;timeframe`n$ea;Crib\$ea.mq5;BTCUSD;M5" | Out-File -FilePath $liste -Encoding ASCII

Dire ("toutes les gardes passees -- {0} cellules x {1} fenetres = {2} passes" -f $cells.Count, $fenetres.Count, ($cells.Count*$fenetres.Count))
$fait = 0; $saute = 0; $rate = 0; $t0 = Get-Date
$premiere = $true

foreach ($f in $fenetres) {
  $du = $f[0]; $au = $f[1]
  Dire ("--- fenetre {0} -> {1} ---" -f $du, $au)
  foreach ($c in $cells) {
    $nom  = 'f' + ($du -replace '\.','') + '_' + $c
    $dest = Join-Path $sortie $nom
    $rap  = Join-Path $dest "$ea.htm"
    if (Test-Path $rap) { $saute++; Dire ("  {0} deja fait" -f $nom); continue }
    Copy-Item (Join-Path $sortie "$c.set") $setFile -Force
    $tp = Get-Date
    & 'C:\MT5_work\queu\tools\criblage.ps1' -Install $Install -Liste $liste `
        -Sortie $dest -Du $du -Au $au -Depot 10000 -Model 4 2>&1 | Out-Null
    $sec = ((Get-Date) - $tp).TotalSeconds

    if (Test-Path $rap) {
      $fait++
      $txt = Get-Content $rap -Raw -Encoding Unicode
      if ($premiere) {
        $premiere = $false
        if ($txt -match '>Bars:<[^0-9]*0<' -or $txt -match 'Bars:</td>\s*<td[^>]*>\s*0\s*<') {
          Dire "ABANDON : la premiere passe n a vu AUCUNE bougie"; exit 8
        }
      }
      Dire ("  {0,-22} {1,6:N0} s  rapport OK" -f $nom, $sec)
    } else { $rate++; Dire ("  {0,-22} {1,6:N0} s  RATE" -f $nom, $sec) }

    # Le journal de la passe est GARDE, puis les journaux centraux sont vides.
    foreach ($jd in (Join-Path $Install 'Tester\logs'),
                    (Join-Path $Install 'Tester\Agent-127.0.0.1-3000\logs')) {
      if (Test-Path $jd) {
        Get-ChildItem $jd -File -EA SilentlyContinue | ForEach-Object {
          $jc = Join-Path $dest ('journal_' + $_.Name + '.txt')
          if ($_.Length -le 67108864L) { Copy-Item $_.FullName $jc -Force }
          else { Get-Content $_.FullName -TotalCount 40000 | Set-Content $jc -Encoding utf8 }
          Remove-Item $_.FullName -Force -EA SilentlyContinue
        }
      }
    }
  }
}
Dire ("FINI en {0:N0} min : {1} faites, {2} sautees, {3} ratees" -f ((Get-Date)-$t0).TotalMinutes, $fait, $saute, $rate)
