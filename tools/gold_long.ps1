<#
  LE SEUL SURVIVANT DU CRIBLAGE, SUR UNE FENETRE LONGUE.

  Ce que les ticks reels ont tranche :
    CANAL_FIBO_V2       +18 077 $ (OHLC)  ->  -5 973 $, drawdown 77 %
    CANAL_SCALP_GRID_V3   +199 $ (OHLC)  ->    -848 $
    VModelGold          +1 243 $ (OHLC)  ->  +1 185 $, PF 1,43, drawdown 4,9 %
  Deux s effondrent, un seul tient. Et celui qui tient est de la classe de
  strategies ou l equivalence OHLC / ticks reels avait justement ete verifiee :
  decision a la cloture de la bougie, stop large. Coherent, et c est ce qui
  rend le resultat credible plutot que suspect.

  MAIS QUATRE MOIS NE PROUVENT RIEN

  La meme famille d EA perd de l argent sur NAS100 sur 23 mois et sur BTC sur
  12 mois -- mesure et confirme. +11,85 % sur l or en quatre mois peut n etre
  qu un regime favorable. Le test qui compte est donc la MEME chose sur tout
  l historique disponible, dont la quasi-totalite n a joue aucun role dans ce
  criblage.

  Aucun parametre n est touche : l objet du test est de savoir si le resultat
  tient, pas de l ameliorer. Optimiser avant de confirmer, c est optimiser du
  bruit.
#>
param(
  [string]$Install = 'C:\MT5_Demo3',
  [string]$Sortie  = 'C:\MT5_work\resultats\gold_long'
)

$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }
New-Item -ItemType Directory -Force $Sortie | Out-Null

# Fenetres emboitees : la periode de criblage, puis ce qui la PRECEDE, puis le
# tout. La fenetre "avant" est le seul vrai hors-echantillon.
$fenetres = @(
  @{ nom='criblage_4mois'; du='2026.08.01'; au='2026.12.01' },
  @{ nom='avant_2025';     du='2025.01.02'; au='2026.08.01' },
  @{ nom='avant_2024';     du='2024.01.02'; au='2025.01.02' },
  @{ nom='tout';           du='2024.01.02'; au='2026.12.01' }
)

foreach ($f in $fenetres) {
  $nom = "VModelGold_$($f.nom)"
  $ini = Join-Path $Install "gl_$nom.ini"
  $txt = @"
[Experts]
Enabled=1
AllowLiveTrading=0

[Tester]
Expert=Crib\VModelGold
ExpertParameters=CRIB_VModelGold.set
Symbol=XAUUSD.s
Period=M5
Model=4
Optimization=0
ForwardMode=0
FromDate=$($f.du)
ToDate=$($f.au)
Deposit=10000
Currency=USD
Leverage=1:100
ExecutionMode=0
Visual=0
Report=gl_$nom
ReplaceReport=1
ShutdownTerminal=1
"@
  [System.IO.File]::WriteAllText($ini, ($txt -replace "`r?`n", "`r`n"))
  $rap = Join-Path $Install "gl_$nom.htm"
  if (Test-Path $rap) { Remove-Item $rap -Force -EA SilentlyContinue }
  $t0 = Get-Date
  Start-Process -FilePath $exe -ArgumentList "/config:$ini", '/portable' -Wait | Out-Null
  $sec = ((Get-Date) - $t0).TotalSeconds
  if (Test-Path $rap) {
    Copy-Item $rap (Join-Path $Sortie "$nom.htm") -Force
    Get-ChildItem $Install -Filter "gl_$nom*.png" -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue
    Remove-Item $rap -Force -EA SilentlyContinue
    Write-Output ("{0,-30} {1} -> {2}  {3,6:N0} s  rapport recupere" -f $f.nom, $f.du, $f.au, $sec)
  } else {
    Write-Output ("{0,-30} {1} -> {2}  {3,6:N0} s  *** AUCUN RAPPORT ***" -f $f.nom, $f.du, $f.au, $sec)
  }
  Remove-Item $ini -Force -EA SilentlyContinue
}
Write-Output "Rapports dans $Sortie"
