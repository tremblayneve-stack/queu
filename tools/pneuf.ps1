<#
  LES SIX ROBOTS NEUFS AU BANC MT5, EN TICKS REELS.

  Ce que cette batterie teste : la PARITE DU PORTAGE, pas la strategie.
  Voir docs\PREENREGISTREMENT_SIX_ROBOTS_NEUFS.md -- quatre configurations sur
  neuf ont trop peu de trades pour qu un verdict soit possible dans un sens ou
  dans l autre.

  Gardes avant le premier calcul :
   1. l install ne tourne pas deja
   2. chaque .ex5 est plus recent que son .mq5
   3. chaque .set est en CRLF propre (CR == LF)
  Et le journal central du testeur est EFFACE apres chaque passe : le
  2026-12-24 il avait atteint 39 Go en 141 passes et rempli le disque.
#>
param(
  [string]$Install = 'C:\MT5_Demo3',
  [string]$Presets = 'C:\MT5_work\resultats\pneuf',
  [string]$Sortie  = 'C:\MT5_work\resultats\pneuf',
  [int]   $Depot   = 10000,
  [int]   $Model   = 4
)

function Dire($m) { Write-Output ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

# nom du preset ; EA ; symbole ; unite de temps du graphique
$PLAN = @(
  @{ nom='BtcBullSustainable'; ea='Queu\BtcRegimeEA';       sym='BTCUSD';    tf='H1' },
  @{ nom='BtcBullHarvest';     ea='Queu\BtcRegimeEA';       sym='BTCUSD';    tf='H1' },
  @{ nom='BtcBear';            ea='Queu\BtcRegimeEA';       sym='BTCUSD';    tf='H1' },
  @{ nom='BtcRange';           ea='Queu\BtcRegimeEA';       sym='BTCUSD';    tf='H1' },
  @{ nom='BtcRegimeEA_router'; ea='Queu\BtcRegimeEA';       sym='BTCUSD';    tf='H1' },
  @{ nom='NasOrbRegime';       ea='Queu\NasOrbRegime';      sym='NAS100.s';  tf='M5' },
  @{ nom='NasTrendPullback';   ea='Queu\NasTrendPullback';  sym='NAS100.s';  tf='H1' },
  @{ nom='NasEnsemble';        ea='Queu\NasEnsemble';       sym='NAS100.s';  tf='H1' },
  @{ nom='NasOvernightTrend';  ea='Queu\NasOvernightTrend'; sym='NAS100.s';  tf='M5' }
)
$ANS = @(
  @{ cle='a2025'; du='2025.01.01'; au='2026.01.01' },
  @{ cle='a2026'; du='2026.01.01'; au='2026.12.01' }
)

$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Dire "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))"; exit 3 }

# Garde 2 : binaires a jour
foreach ($e in ($PLAN | ForEach-Object { $_.ea } | Sort-Object -Unique)) {
  $src = Join-Path $Install ("MQL5\Experts\" + $e + '.mq5')
  $ex5 = Join-Path $Install ("MQL5\Experts\" + $e + '.ex5')
  if (-not (Test-Path $ex5)) { Dire "ABANDON : $e sans binaire"; exit 4 }
  if ((Get-Item $ex5).LastWriteTime -le (Get-Item $src).LastWriteTime) {
    Dire ("ABANDON : binaire perime pour {0}" -f $e); exit 4
  }
}
Dire ("binaires a jour : {0}" -f (($PLAN | ForEach-Object { $_.ea } | Sort-Object -Unique).Count))

# Garde 3 : format des presets
$dirT = Join-Path $Install 'MQL5\Profiles\Tester'
New-Item -ItemType Directory -Force $dirT | Out-Null
foreach ($p in $PLAN) {
  $s = Join-Path $Presets ($p.nom + '.set')
  if (-not (Test-Path $s)) { Dire ("ABANDON : preset absent : {0}" -f $s); exit 5 }
  $o = [System.IO.File]::ReadAllBytes($s)
  $cr = ($o | Where-Object { $_ -eq 13 }).Count
  $lf = ($o | Where-Object { $_ -eq 10 }).Count
  if ($cr -ne $lf) { Dire ("ABANDON : {0}.set a CR={1} LF={2}" -f $p.nom, $cr, $lf); exit 5 }
}
Dire ("{0} presets en CRLF propre" -f $PLAN.Count)

# Garde 4 : un preset a InpTradeEnabled=false ne fait AUCUN trade au banc.
# Payee le 24 decembre : 18 passes, 0 trade, rien mesure.
$eteints = @()
foreach ($p in $PLAN) {
  $s = Join-Path $Presets ($p.nom + '.set')
  if ((Get-Content $s -Raw) -match 'InpTradeEnabled\s*=\s*false') { $eteints += $p.nom }
}
if ($eteints.Count -gt 0) {
  Dire ("ABANDON : trading ETEINT dans {0} preset(s) : {1}" -f $eteints.Count, ($eteints -join ', '))
  Dire "Ces passes ne feraient AUCUN trade. Arme les .set du banc avant de relancer."
  exit 5
}
Dire "trading arme dans tous les presets du banc"

New-Item -ItemType Directory -Force $Sortie | Out-Null
$t0 = Get-Date
$fait = 0; $saute = 0
foreach ($an in $ANS) {
  Dire ("--- annee {0} : du {1} au {2} ---" -f $an.cle, $an.du, $an.au)
  foreach ($p in $PLAN) {
    $dest = Join-Path $Sortie ($an.cle + '_' + $p.nom)
    $cible = Join-Path $dest 'rapport.htm'
    if (Test-Path $cible) { $saute++; continue }
    New-Item -ItemType Directory -Force $dest | Out-Null

    Copy-Item (Join-Path $Presets ($p.nom + '.set')) (Join-Path $dirT ('CRIB_' + $p.nom + '.set')) -Force

    $rap = 'rap_' + $p.nom
    $rapF = Join-Path $Install ($rap + '.htm')
    if (Test-Path $rapF) { Remove-Item $rapF -Force -EA SilentlyContinue }

    $ini = Join-Path $Install ('pneuf_' + $p.nom + '.ini')
    $txt = @"
[Experts]
Enabled=1
AllowLiveTrading=0

[Tester]
Expert=$($p.ea)
ExpertParameters=CRIB_$($p.nom).set
Symbol=$($p.sym)
Period=$($p.tf)
Model=$Model
Optimization=0
ForwardMode=0
FromDate=$($an.du)
ToDate=$($an.au)
Deposit=$Depot
Currency=USD
Leverage=1:100
ExecutionMode=0
Visual=0
Report=$rap
ReplaceReport=1
ShutdownTerminal=1
"@
    [System.IO.File]::WriteAllText($ini, ($txt -replace "`r?`n", "`r`n"))

    $tp = Get-Date
    Start-Process -FilePath $exe -ArgumentList "/config:$ini", '/portable' -Wait | Out-Null
    $sec = ((Get-Date) - $tp).TotalSeconds

    if (Test-Path $rapF) {
      Copy-Item $rapF $cible -Force
      Get-ChildItem $Install -Filter ($rap + '*.png') -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue
      Remove-Item $rapF -Force -EA SilentlyContinue
      $fait++
      Dire ("{0,-20} {1,-9} {2,-3} {3,6:N0} s  rapport OK" -f $p.nom, $p.sym, $p.tf, $sec)
    } else {
      Dire ("{0,-20} {1,-9} {2,-3} {3,6:N0} s  AUCUN RAPPORT" -f $p.nom, $p.sym, $p.tf, $sec)
    }
    Remove-Item $ini -Force -EA SilentlyContinue

    # On GARDE une tranche du journal de la passe, puis on vide le journal central
    # (il grossit sans limite : 39 Go en 141 passes le 24 decembre).
    $jlog = Join-Path $Install ('Tester\logs\' + (Get-Date).ToString('yyyyMMdd') + '.log')
    if (Test-Path $jlog) {
      $plafond = 67108864L
      $taille  = (Get-Item $jlog).Length
      $jcopie  = Join-Path $dest 'passe.log.txt'
      if ($taille -le $plafond) {
        Copy-Item $jlog $jcopie -Force
      } else {
        Get-Content $jlog -TotalCount 40000 | Set-Content $jcopie -Encoding utf8
        Add-Content $jcopie ("... TRONQUE : journal de {0:N0} octets, 40000 premieres lignes gardees" -f $taille)
        if (-not (Test-Path $jcopie)) { Dire ("ALERTE : journal NON copie vers " + $jcopie) }
      }
      Remove-Item $jlog -Force -EA SilentlyContinue
    }
  }
}
Dire ("FINI en {0:N0} min : {1} passes, {2} sautees" -f ((Get-Date) - $t0).TotalMinutes, $fait, $saute)
