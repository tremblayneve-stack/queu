<#
  GRILLE canal x palier de FVG, periode courte.

  Deux variables croisees, tout le reste fixe :
    - l'unite de temps du CANAL de regression : InpRegTF, de M1 a M10 ;
    - le palier de FVG qui peut ARMER : M5, M15, M30 ou H1.

  AUCUNE MODIFICATION DU CODE N'EST NECESSAIRE. IsArmTF() de l'EA n'arme que
  sur M5, M15, M30 et H1, et chaque palier a son seuil de taille minimale
  exprime en ATR M5. Mettre 1e9 ATR sur trois paliers les rend inatteignables
  et isole le quatrieme. Les autres paliers (M1, H4) ne servent qu'aux scores,
  pas a l'armement, donc on n'y touche pas.

  InpRegTF est un ENUM_TIMEFRAMES : les valeurs MT5 de PERIOD_M1 a PERIOD_M30
  valent exactement le nombre de minutes (1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30),
  donc elles s'ecrivent telles quelles dans le .set. MT5 n'a pas de M7, M8 ni M9 :
  la demande "de 1M a 10M et tout ce qui est entre" donne donc 7 valeurs.

  A LIRE AVANT D'INTERPRETER : 7 x 4 = 28 cellules sur 6 mois. Avec une erreur
  type d'environ 0.04 R par cellule a ce nombre de retours, la MEILLEURE des 28
  ressortira autour de +0.08 R par le seul effet du maximum, meme si aucune
  cellule n'a d'avantage. Le script affiche donc, a cote du resultat, ce que le
  simple hasard produit sur 28 tirages. C'est un ECRAN, pas une preuve.

  La periode 2026.05.01 -> 2026.10.31 recouvre la moitie de validation du test
  de 12 mois : ces cellules ne constituent donc pas un hors-echantillon.
#>
param(
  [string]$Install  = 'C:\MT5_Demo3',
  [string]$Symbole  = 'BTCUSD',
  [string]$Du       = '2026.05.01',
  [string]$Au       = '2026.10.31',
  [double]$Depot    = 10000,
  [int]$Model       = 4,
  [string]$Racine   = 'C:\MT5_work\grille',
  [int[]]$CanalMin  = @(1, 2, 3, 4, 5, 6, 10),
  [string[]]$FvgTF  = @('M5', 'M15', 'M30', 'H1')
)

$ErrorActionPreference = 'Continue'
$Common = "$env:APPDATA\MetaQuotes\Terminal\Common\Files"
$Preset = Join-Path $Install 'MQL5\Profiles\Tester'
$exe    = Join-Path $Install 'terminal64.exe'
New-Item -ItemType Directory -Force $Racine, $Preset | Out-Null

$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja)                 { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }
if (-not (Test-Path $exe)) { Write-Output "ABANDON : $exe introuvable."; exit 3 }
$ex5 = Join-Path $Install 'MQL5\Experts\Queu\VModelBTC.ex5'
if (-not (Test-Path $ex5)) { Write-Output "ABANDON : $ex5 introuvable."; exit 3 }
$ref = Join-Path $Install 'MQL5\Presets\VModelBTC_M5.set'
if (-not (Test-Path $ref)) { Write-Output "ABANDON : preset $ref introuvable."; exit 3 }

$HORS = '1000000000'      # 1e9 ATR : palier inatteignable
$csv  = Join-Path $Racine 'grille.csv'
$res  = @()

Write-Output ("GRILLE {0} cellules | {1} -> {2} | Model={3} | {4}" -f ($CanalMin.Count*$FvgTF.Count), $Du, $Au, $Model, $Symbole)
Write-Output ''

foreach ($cm in $CanalMin) {
  foreach ($ft in $FvgTF) {
    $tag    = "C{0}F{1}" -f $cm, $ft
    $prefix = "GR_$tag"
    # Le testeur prefixe ses journaux avec InpTestPrefix (BT_ par defaut) pour ne
    # jamais ecraser ceux du graphique en direct : la collecte doit en tenir compte.
    $lu     = "BT_$prefix"

    Get-ChildItem $Common -Filter "$lu*" -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue
    Get-ChildItem (Join-Path $Install 'Tester\logs') -Filter '*.log' -EA SilentlyContinue |
      Remove-Item -Force -EA SilentlyContinue

    # Un seul palier de FVG reste atteignable.
    $seuils = @{ 'M5' = $HORS; 'M15' = $HORS; 'M30' = $HORS; 'H1' = $HORS }
    $seuils[$ft] = '0'

    $lignes = @(Get-Content $ref)
    $ajouts = @(
      'InpTradeEnabled=false'
      'InpShowDashboard=false'
      'InpNewsFilter=false'
      'InpVerbose=false'
      "InpRegTF=$cm"
      "InpFvgMinM5=$($seuils['M5'])"
      "InpFvgMinM15=$($seuils['M15'])"
      "InpFvgMinM30=$($seuils['M30'])"
      "InpFvgMinH1=$($seuils['H1'])"
      "InpFilePrefix=$prefix"
    )
    foreach ($a in $ajouts) {
      $cle = ($a -split '=')[0]
      $lignes = @($lignes | Where-Object { $_ -notmatch "^\s*$cle\s*=" })
      $lignes += $a
    }
    $setNom = "VModelBTC_$tag.set"
    $lignes -join "`r`n" | Set-Content (Join-Path $Preset $setNom) -Encoding ASCII

    $ini = Join-Path $Install "gr_$tag.ini"
    @"
[Tester]
Expert=Queu\VModelBTC
ExpertParameters=$setNom
Symbol=$Symbole
Period=M5
Model=$Model
Optimization=0
ForwardMode=0
FromDate=$Du
ToDate=$Au
Deposit=$Depot
Currency=USD
Leverage=1:100
ExecutionMode=0
Visual=0
ShutdownTerminal=1
"@ | Set-Content $ini -Encoding ASCII

    $t0 = Get-Date
    Start-Process -FilePath $exe -ArgumentList "/config:$ini",'/portable' -Wait | Out-Null
    $secs = [int]((Get-Date) - $t0).TotalSeconds

    Get-ChildItem $Common -Filter "$lu*.csv" -EA SilentlyContinue |
      ForEach-Object { Move-Item $_.FullName (Join-Path $Racine $_.Name) -Force }

    $o = [ordered]@{ canal = "M$cm"; canal_min = $cm; fvg = $ft
                     retours = 0; armes = 0; signaux = 0
                     brut = $null; net = $null; hasard_brut = $null; hasard_net = $null
                     ecart_brut = $null; secs = $secs }

    $fs = Join-Path $Racine "${lu}_shadow.csv"
    if (Test-Path $fs) {
      $s = @(Import-Csv $fs -Delimiter ';' -EA SilentlyContinue)
      $ret = @($s | Where-Object { $_.code -ne 'HASARD' -and ([double]$_.r_pts) -gt 0 })
      $haz = @($s | Where-Object { $_.code -eq 'HASARD' -and ([double]$_.r_pts) -gt 0 })
      $o.retours = $ret.Count
      if ($ret.Count -gt 0) {
        $o.brut = [math]::Round((($ret | ForEach-Object { [double]$_.r_final } | Measure-Object -Average).Average), 4)
        $o.net  = [math]::Round((($ret | ForEach-Object { [double]$_.r_final - [double]$_.spread_pts/[double]$_.r_pts } | Measure-Object -Average).Average), 4)
      }
      if ($haz.Count -gt 0) {
        $o.hasard_brut = [math]::Round((($haz | ForEach-Object { [double]$_.r_final } | Measure-Object -Average).Average), 4)
        $o.hasard_net  = [math]::Round((($haz | ForEach-Object { [double]$_.r_final - [double]$_.spread_pts/[double]$_.r_pts } | Measure-Object -Average).Average), 4)
      }
      if ($null -ne $o.brut -and $null -ne $o.hasard_brut) {
        $o.ecart_brut = [math]::Round($o.brut - $o.hasard_brut, 4)
      }
    }
    $fd = Join-Path $Racine "${lu}_decisions.csv"
    if (Test-Path $fd) {
      $d = @(Import-Csv $fd -Delimiter ';' -EA SilentlyContinue)
      $o.armes   = @($d | Where-Object { $_.evenement -eq 'ARM' }).Count
      $o.signaux = @($d | Where-Object { $_.evenement -eq 'SIGNAL' }).Count
    }

    $res += [pscustomobject]$o
    $res | Export-Csv $csv -NoTypeInformation -Delimiter ';' -Encoding UTF8
    Write-Output ("-- canal M{0,-3} FVG {1,-4} | {2,5} retours | {3,4} armes | {4,4} signaux | brut {5,8} | ecart {6,8} | {7,4}s" -f `
      $cm, $ft, $o.retours, $o.armes, $o.signaux, $o.brut, $o.ecart_brut, $secs)
  }
}

Write-Output ''
Write-Output '===== CLASSEMENT par ecart brut contre le hasard ====='
$res | Where-Object { $null -ne $_.ecart_brut } | Sort-Object { -[double]$_.ecart_brut } |
  Format-Table canal, fvg, retours, armes, signaux, brut, hasard_brut, ecart_brut, net -AutoSize |
  Out-String | Write-Output

Write-Output "Detail : $csv"
Write-Output "ECRAN, PAS PREUVE : sur 28 cellules, la meilleure ressort haut par le seul"
Write-Output "effet du maximum. Comparer au controle par permutation avant toute conclusion."
