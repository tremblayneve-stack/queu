# Les quatre niveaux de SL panier sur TES lots fixes, fenetres aveugles.
$t = @(
  @('C:\MT5_Demo3', 0, 'pslconf', 'sp300,sp1000'),
  @('C:\MT5_Demo4', 1, 'pslconf', 'sp2000,sp3000')
)
foreach ($x in $t) {
  Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass',
    '-File','C:\MT5_work\queu\tools\confirme.ps1',
    '-Install',$x[0],'-Part',$x[1],'-Batterie',$x[2],'-Cellules',$x[3] `
    -WindowStyle Hidden
  "  lance : $($x[0]) -> $($x[3])"
  Start-Sleep -Seconds 3
}
