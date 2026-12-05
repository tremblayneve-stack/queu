# Transfert de FvgLiquidityEngine d un actif a l autre.
# Deux fenetres par actif, les MEMES que pour le NAS100 :
#   calibrage  2026.06.01 -> 2026.12.01   (celle ou tout a ete choisi)
#   confirmation 2026.01.01 -> 2026.06.01 (jamais touchee)
# La question n est pas "quel actif rapporte le plus" : c est "le classement
# tient-il d une fenetre a l autre". Le meilleur de N a toujours l air bon.
$actifs = @('XAUUSD.s','BTCUSD','GER40.s','US2000.s')
$fenetres = @(@{n='calib'; du='2026.06.01'; au='2026.12.01'},
              @{n='confirm'; du='2026.01.01'; au='2026.06.01'})
foreach ($a in $actifs) {
  foreach ($f in $fenetres) {
    $nom = ($a -replace '\.','') + '_' + $f.n
    Write-Output "=== $a / $($f.n) ==="
    & powershell -ExecutionPolicy Bypass -File 'C:\MT5_work\queu\tools\batterie_ea.ps1' `
      -Install 'C:\MT5_Demo3' -EA 'FvgLiquidityEngine' -Relatif 'Queu\FvgLiquidityEngine.mq5' `
      -Symbole $a -TF 'M5' -Du $f.du -Au $f.au -Model 4 `
      -Batterie 'C:\MT5_work\resultats\batterie_confirme.txt' `
      -Sortie "C:\MT5_work\resultats\fvgle_multi\$nom" 2>&1 | Select-String -Pattern 'ok|echec|ERREUR'
  }
}
Write-Output 'TERMINE'
