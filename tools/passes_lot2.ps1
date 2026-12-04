<#
  LOT 2 : la continuation reellement testee, et les bornes du stop.

  Quatre passes A LA SUITE. Sequentiel et non parallele : deux instances d'une
  meme installation portable ne cohabitent pas -- la seconde rend la main en
  silence, et on croirait avoir quatre resultats en n'en ayant que deux.

  Garde-fou : on refuse de demarrer si C:\MT5_Demo3 tourne deja. On ne touche
  JAMAIS a C:\MT5_Demo2, ou le robot travaille en direct.

  Les deux dernieres passes portent sur 2026 SEULEMENT : l'ATR M5 du NAS100
  passe de 15,7 a 24,8 entre 2025 et 2026, donc aucun couple de bornes FIXES ne
  peut servir les deux annees. La reference est refaite sur la meme fenetre
  plutot que decoupee dans la passe de 23 mois, pour que les compteurs de
  risque et l'etat de position partent du meme point des deux cotes.
#>
$Install = 'C:\MT5_Demo3'
$exe     = Join-Path $Install 'terminal64.exe'
$Common  = "$env:APPDATA\MetaQuotes\Terminal\Common\Files"
$Sortie  = 'C:\MT5_work\resultats\lot2'

$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

New-Item -ItemType Directory -Force $Sortie | Out-Null

$passes = @(
  @{ nom='NAS continuation (filtre canal coupe)'; ea='Queu\VModel22Hardened'; set='NAS_CONT2.set'
     prefixe='VM22CT2';  sym='NAS100.s'; du='2025.01.02'; au='2026.11.27'; lev='1:500' },
  @{ nom='BTC continuation (filtre canal coupe)'; ea='Queu\VModelBTC_Cont';  set='BTC_CONT2.set'
     prefixe='VMBTCCT2'; sym='BTCUSD';   du='2025.11.01'; au='2026.10.31'; lev='1:100' },
  @{ nom='NAS 2026, bornes SL 20-42 (reference)'; ea='Queu\VModel22Hardened'; set='NAS_SL_REF.set'
     prefixe='VM22SL0';  sym='NAS100.s'; du='2026.01.02'; au='2026.11.27'; lev='1:500' },
  @{ nom='NAS 2026, bornes SL 32-66 (deduites)';  ea='Queu\VModel22Hardened'; set='NAS_SL_NEUF.set'
     prefixe='VM22SL1';  sym='NAS100.s'; du='2026.01.02'; au='2026.11.27'; lev='1:500' }
)

foreach ($p in $passes) {
  Write-Output ''
  Write-Output "===== $($p.nom) ====="

  $ini = Join-Path $Install ("lot2_" + $p.prefixe + ".ini")
  $txt = "[Tester]`r`nExpert=$($p.ea)`r`nExpertParameters=$($p.set)`r`nSymbol=$($p.sym)`r`n" +
         "Period=M5`r`nModel=4`r`nOptimization=0`r`nForwardMode=0`r`n" +
         "FromDate=$($p.du)`r`nToDate=$($p.au)`r`nDeposit=10000`r`nCurrency=USD`r`n" +
         "Leverage=$($p.lev)`r`nExecutionMode=0`r`nVisual=0`r`nShutdownTerminal=1`r`n"
  [System.IO.File]::WriteAllText($ini, $txt)

  # Residus d'une execution precedente : enleves, pour ne pas lire d'anciens
  # resultats en croyant lire les nouveaux.
  Get-ChildItem $Common -Filter "BT_$($p.prefixe)*" -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue

  $t0 = Get-Date
  Start-Process -FilePath $exe -ArgumentList "/config:$ini", '/portable' -Wait | Out-Null
  Write-Output ("  {0} -> {1}, terminee en {2:N0} s" -f $p.du, $p.au, ((Get-Date) - $t0).TotalSeconds)

  $f = @(Get-ChildItem $Common -Filter "BT_$($p.prefixe)*" -EA SilentlyContinue)
  if ($f.Count -eq 0) { Write-Output '  *** AUCUN FICHIER PRODUIT ***'; continue }
  foreach ($x in $f) {
    $n = if ($x.Extension -eq '.csv') { (Get-Content $x.FullName -ReadCount 0).Count - 1 } else { 'n/a' }
    Write-Output ("  {0,-32} {1,10:N0} octets  {2} lignes" -f $x.Name, $x.Length, $n)
    Copy-Item $x.FullName (Join-Path $Sortie $x.Name) -Force
  }
  if (-not ($f | Where-Object { $_.Name -like '*_trades.csv' })) {
    Write-Output '  ATTENTION : aucun journal de trades -> cette passe n a pris AUCUNE position.'
  }
}

Write-Output ''
Write-Output "===== TOUT EST DANS $Sortie ====="
Get-ChildItem $Sortie | ForEach-Object { Write-Output ("  {0,-32} {1,10:N0} octets" -f $_.Name, $_.Length) }
