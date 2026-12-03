<#
  LE TEST DECISIF : les meilleurs du criblage, en TICKS REELS.

  POURQUOI

  Le criblage a tourne en Model=1 (OHLC M1), qui suppose un ordre favorable des
  mouvements a l interieur de chaque bougie. Pour une strategie qui decide a la
  cloture avec un stop large, l effet est nul -- verifie le 2026.11.29 sur une
  cellule de VModelBTC. Mais cette verification portait sur UNE cellule d une
  strategie de ce type-la : elle ne se transfere PAS a un scalpeur ou a une
  grille sur M5 avec des stops serres, ou l ordre intra-bougie decide de tout.

  CANAL_FIBO_V2 rend +181 % avec un Sharpe de 10,79 sur 2 612 trades. Un Sharpe
  de 10,79 n existe pas sur un marche reel. Avant de parler de performance, il
  faut savoir si ce chiffre survit a une simulation qui respecte l ordre des
  ticks. Si non, c est un artefact, et tout classement bati dessus est faux.

  Model=4 = ticks reels. Beaucoup plus lent, et c est le prix de la verite.
#>
param(
  [string]$Install = 'C:\MT5_Demo3',
  [string]$Sortie  = 'C:\MT5_work\resultats\ticks_reels',
  [string]$Du      = '2026.08.01',
  [string]$Au      = '2026.12.01'
)

$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }
New-Item -ItemType Directory -Force $Sortie | Out-Null

# Les seuls dont le resultat en Model=1 n est pas du bruit : un net positif ET
# un drawdown qui n annule pas le gain. Les autres n ont rien a confirmer.
$cibles = @(
  @{ ea='CANAL_FIBO_V2';       rel='Crib\CANAL_FIBO_V2';       sym='XAUUSD.s'; tf='M5' },
  @{ ea='VModelGold';          rel='Crib\VModelGold';          sym='XAUUSD.s'; tf='M5' },
  @{ ea='CANAL_SCALP_GRID_V3'; rel='Crib\CANAL_SCALP_GRID_V3'; sym='BTCUSD';   tf='M5' }
)

foreach ($c in $cibles) {
  $nom = $c.ea
  $ini = Join-Path $Install "tick_$nom.ini"
  $txt = @"
[Experts]
Enabled=1
AllowLiveTrading=0

[Tester]
Expert=$($c.rel)
ExpertParameters=CRIB_$nom.set
Symbol=$($c.sym)
Period=$($c.tf)
Model=4
Optimization=0
ForwardMode=0
FromDate=$Du
ToDate=$Au
Deposit=10000
Currency=USD
Leverage=1:100
ExecutionMode=0
Visual=0
Report=tick_$nom
ReplaceReport=1
ShutdownTerminal=1
"@
  [System.IO.File]::WriteAllText($ini, ($txt -replace "`r?`n", "`r`n"))

  $rap = Join-Path $Install "tick_$nom.htm"
  if (Test-Path $rap) { Remove-Item $rap -Force -EA SilentlyContinue }
  $t0 = Get-Date
  Start-Process -FilePath $exe -ArgumentList "/config:$ini", '/portable' -Wait | Out-Null
  $sec = ((Get-Date) - $t0).TotalSeconds

  if (Test-Path $rap) {
    Copy-Item $rap (Join-Path $Sortie "$nom.htm") -Force
    Get-ChildItem $Install -Filter "tick_$nom*.png" -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue
    Remove-Item $rap -Force -EA SilentlyContinue
    Write-Output ("{0,-24} {1,-10} {2,-4} ticks reels, {3,6:N0} s  rapport recupere" -f $nom, $c.sym, $c.tf, $sec)
  } else {
    Write-Output ("{0,-24} {1,-10} {2,-4} ticks reels, {3,6:N0} s  *** AUCUN RAPPORT ***" -f $nom, $c.sym, $c.tf, $sec)
  }
  Remove-Item $ini -Force -EA SilentlyContinue
}

Write-Output "Rapports dans $Sortie"
