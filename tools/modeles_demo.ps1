<#  LES CINQ MODELES DES NOUVEAUX COMPTES DEMO -- mission du 23 decembre 2026.

    Trois passes par modele : 2025 seule, 2026 seule, puis 2026 avec un delai
    d execution aleatoire. Ticks reels (Model 4), depot 10 000 $.

    InpTradeEnabled est force a TRUE dans la copie du testeur SEULEMENT. Le
    preset du depot, lui, reste a false : c est lui qui ira sur les comptes.

    REPRENABLE : une passe dont le rapport existe est sautee.
#>
param(
  [string]$Install = 'C:\MT5_Demo3',
  [int]$Part = 0,
  [int]$Parts = 1,
  [string]$Sortie = 'C:\MT5_work\resultats\modeles',
  [string]$Seulement = ''        # cles separees par des virgules ; vide = toutes
)

$ErrorActionPreference = 'Stop'

$MODELES = @(
  @{ cle='elan_btc';      ea='Elan';         sym='BTCUSD';   tf='M15'; preset='Elan_BTCUSD_M15.set' },
  @{ cle='elan_nas';      ea='Elan';         sym='NAS100.s'; tf='H1';  preset='Elan_NAS100_H1.set' },
  @{ cle='replis_nas';    ea='ReplisNAS';    sym='NAS100.s'; tf='H1';  preset='ReplisNAS_NAS100_H1.set' },
  @{ cle='canal_cassure'; ea='CanalCassure'; sym='BTCUSD';   tf='M30'; preset='CanalCassure_BTCUSD_M30_retrait.set' },
  @{ cle='vmc_cassure';   ea='VmcCassure';   sym='BTCUSD';   tf='M30'; preset='VmcCassure_BTCUSD_M30.set' }
)
$PASSES = @(
  @{ nom='p2025';  du='2025.01.01'; au='2026.01.01'; exec=0  },
  @{ nom='p2026';  du='2026.01.01'; au='2026.12.16'; exec=0  },
  @{ nom='p2026g'; du='2026.01.01'; au='2026.12.16'; exec=-1 }
)

if ($Seulement) {
  $garde = $Seulement -split ','
  $MODELES = @($MODELES | Where-Object { $garde -contains $_.cle })
  if (-not $MODELES.Count) { "[$Install] AUCUN modele ne correspond a '$Seulement'"; exit 5 }
}
"[$Install part $Part] modeles retenus : $(($MODELES | ForEach-Object { $_.cle }) -join ', ')"
New-Item -ItemType Directory -Force $Sortie | Out-Null
$libre = (Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'").FreeSpace / 1GB
if ($libre -lt 15) { "[$Install] ABANDON : {0:N1} Go libres" -f $libre; exit 4 }
"[$Install part $Part] disque {0:N1} Go libres" -f $libre

$p = Get-Process terminal64,metatester64 -EA SilentlyContinue | Where-Object { $_.Path -like "$Install\*" }
if ($p) { "[$Install] ABANDON : occupe (PID $($p.Id -join ','))"; exit 3 }

# --- garde : les ticks ET les barres couvrent 2025.01 a 2026.12
foreach ($s in (@($MODELES | ForEach-Object { $_.sym }) | Sort-Object -Unique)) {
  $tk = "$Install\bases\PUPrime-Demo\ticks\$s"
  $manque = @()
  for ($m = [datetime]'2025-01-01'; $m -lt [datetime]'2026-12-17'; $m = $m.AddMonths(1)) {
    $n = '{0:yyyyMM}.tkc' -f $m
    if (-not (Test-Path (Join-Path $tk $n))) { $manque += $n }
    elseif ((Get-Item (Join-Path $tk $n)).Length -lt 100000) { $manque += "$n (vide)" }
  }
  if ($manque.Count) { "[$Install] TICKS MANQUANTS $s : $($manque -join ', ')"; exit 1 }
  "[$Install] ticks $s : 24 mois presents"
}

# --- garde : les binaires sont reecrits et a jour de la source du depot
foreach ($m in (@($MODELES | ForEach-Object { $_.ea }) | Sort-Object -Unique)) {
  $ex = "$Install\MQL5\Experts\Queu\$m.ex5"
  $sr = "C:\MT5_work\queu\MQL5\Experts\Queu\$m.mq5"
  if (-not (Test-Path $ex)) { "[$Install] BINAIRE ABSENT : $m.ex5 -- compiler d abord"; exit 1 }
  if ((Get-Item $ex).LastWriteTime -lt (Get-Item $sr).LastWriteTime) {
    "[$Install] $m.ex5 est PLUS VIEUX que sa source -- recompiler"; exit 1
  }
  "[$Install] $m.ex5 : {0:N0} o du {1}" -f (Get-Item $ex).Length, (Get-Item $ex).LastWriteTime.ToString('MM-dd HH:mm')
}

# --- garde : chaque preset existe, est en CRLF propre, et dit TradeEnabled=false
foreach ($m in $MODELES) {
  $pp = "C:\MT5_work\queu\MQL5\Presets\$($m.preset)"
  if (-not (Test-Path $pp)) { "[$Install] PRESET ABSENT : $($m.preset)"; exit 6 }
  $o = [System.IO.File]::ReadAllBytes($pp)
  $cr = 0; $lf = 0
  foreach ($b in $o) { if ($b -eq 13) { $cr++ }; if ($b -eq 10) { $lf++ } }
  if ($cr -ne $lf) { "[$Install] $($m.preset) mal forme ($cr CR / $lf LF)"; exit 6 }
  $t = [System.IO.File]::ReadAllText($pp)
  if ($t -notmatch '(?m)^InpTradeEnabled=false') { "[$Install] $($m.preset) : InpTradeEnabled n est PAS false"; exit 6 }
}
"[$Install part $Part] presets : $($MODELES.Count) en CRLF propre, tous a TradeEnabled=false"

$total = $MODELES.Count * $PASSES.Count
$t00 = Get-Date; $fait = 0; $saute = 0; $rate = 0; $i = 0
foreach ($m in $MODELES) {
  foreach ($ps in $PASSES) {
    $i++
    if ((($i - 1) % $Parts) -ne $Part) { continue }
    $nom = "$($m.cle)_$($ps.nom)"
    $dossier = Join-Path $Sortie $nom
    $rap = Join-Path $dossier "$($m.ea).htm"
    if (Test-Path $rap) { $saute++; continue }

    # le .set du testeur : copie du preset, TradeEnabled force a true
    $tst = "$Install\MQL5\Profiles\Tester\CRIB_$($m.ea).set"
    $txt = [System.IO.File]::ReadAllText("C:\MT5_work\queu\MQL5\Presets\$($m.preset)")
    $txt = $txt -replace '(?m)^InpTradeEnabled=false', 'InpTradeEnabled=true'
    [System.IO.File]::WriteAllText($tst, ($txt -replace "`r?`n", "`r`n"))
    if ([System.IO.File]::ReadAllText($tst) -notmatch '(?m)^InpTradeEnabled=true') {
      "[$Install] $nom : le .set du testeur n a PAS pris TradeEnabled=true -- j arrete"; exit 6
    }

    $liste = Join-Path $Sortie "_liste_$Part.csv"
    "ea;relatif;symbole;timeframe`n$($m.ea);Queu\$($m.ea).mq5;$($m.sym);$($m.tf)" |
      Out-File -FilePath $liste -Encoding ASCII

    & 'C:\MT5_work\queu\tools\criblage.ps1' -Install $Install -Liste $liste `
        -Sortie $dossier -Du $ps.du -Au $ps.au -Depot 10000 -Model 4 -Execution $ps.exec 2>&1 | Out-Null

    if (Test-Path $rap) {
      $b = (Get-Item $rap).Length
      "[{0,2}/{1}] {2,-26} ECRIT {3:N0} o  {4:N1} min" -f $i, $total, $nom, $b, ((Get-Date) - $t00).TotalMinutes
      $fait++
    } else { $rate++; "[{0,2}/{1}] {2,-26} RATE" -f $i, $total, $nom }

    foreach ($jd in "$Install\Tester\logs", "$Install\Tester\Agent-127.0.0.1-3000\logs") {
      if (Test-Path $jd) { Get-ChildItem $jd -File -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue }
    }
  }
}
""
"[$Install part $Part] FINI : $fait ecrites, $saute sautees, $rate ratees en {0:N1} min" -f ((Get-Date) - $t00).TotalMinutes
