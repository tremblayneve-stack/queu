# Lance les deux reprises, un banc chacune. Demo3 : son idee de la bougie trop
# forte. Demo4 : le SL panier proportionnel aux lots. Jamais plus de deux bancs.
$t = @(
  @('C:\MT5_Demo3','rpic5','pk_off,pk_3x60,pk_5x60,pk_5x60r200'),
  @('C:\MT5_Demo4','rpress','r0_large,r1_fixe300,r2_prop,r3_resserre')
)
foreach ($x in $t) {
  $inst, $bat, $cel = $x
  Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass',
    '-File','C:\MT5_work\queu\tools\reprise.ps1','-Install',$inst,'-Part','0',
    '-Parts','1','-Batterie',$bat,'-Cellules',$cel `
    -WindowStyle Hidden `
    -RedirectStandardOutput "C:\MT5_work\resultats\$bat\lanceur.log" `
    -RedirectStandardError  "C:\MT5_work\resultats\$bat\lanceur.err"
  "  $bat lance sur $inst"
  Start-Sleep -Seconds 3
}
