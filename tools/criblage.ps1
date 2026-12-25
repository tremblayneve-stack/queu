<#
  CRIBLAGE DE MASSE : un backtest de 4 mois par EA, reglages d ORIGINE.

  POURQUOI LES REGLAGES D ORIGINE, ET PAS OPTIMISES

  Classer N robots sur 4 mois en optimisant chacun, c est le surajustement le
  plus puissant possible : le gagnant serait le robot avec le plus de
  parametres, pas le meilleur. On crible donc AUX REGLAGES D ORIGINE, puis on
  n ajuste que les survivants -- et on mesure d abord ce que le hasard produit
  comme "meilleur de N".

  PRECAUTIONS, TOUTES APPRISES A MES DEPENS AUJOURD HUI

  - [Experts] AllowLiveTrading=0 : l installation Demo3 porte CINQ EA de
    l utilisateur dans son profil de graphiques. Ils se chargent a chaque
    demarrage du terminal. Sans cette ligne ils envoient de vrais ordres sur le
    compte demo -- ils en ont envoye 13 ce matin.
  - On refuse de demarrer si Demo3 tourne deja : deux instances d une meme
    installation portable ne cohabitent pas, la seconde rend la main en
    silence et on croirait avoir un resultat.
  - Model=1 (OHLC M1) et non 4 (ticks reels) : un criblage de 30 passes en
    ticks reels prendrait la nuit. L equivalence Model=1 / Model=4 a ete
    verifiee sur UNE cellule le 2026.11.29, donc n = 1 : a traiter comme une
    approximation, surtout pour les EA a grille ou martingale, dont le
    comportement intra-bougie compte.
  - Chaque EA garde ses propres valeurs par defaut : aucun .set n est fourni,
    donc le testeur prend les defauts compiles dans le source.
#>
param(
  [string]$Install  = 'C:\MT5_Demo3',
  [string]$Liste    = 'C:\MT5_work\resultats\criblage_liste.csv',
  [string]$Sortie   = 'C:\MT5_work\resultats\criblage',
  [string]$Du       = '2026.08.01',
  [string]$Au       = '2026.12.01',
  [int]   $Depot    = 10000,
  [string]$Seulement = '',
  [int]   $Model    = 1,         # 1 = OHLC M1 (rapide), 4 = ticks reels (la verite)
  [int]   $Execution = 0         # delai d execution : 0 = aucun, -1 = aleatoire, n = n ms
)

$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }
if (-not (Test-Path $Liste)) { Write-Output "ABANDON : liste introuvable : $Liste"; exit 3 }

New-Item -ItemType Directory -Force $Sortie | Out-Null
$rows = @(Import-Csv $Liste -Delimiter ';')   # @() : un seul element n est pas un tableau en PS 5.1
if ($Seulement) { $rows = $rows | Where-Object { $_.ea -eq $Seulement } }

$nomModele = if ($Model -eq 4) { 'ticks reels' } else { 'OHLC M1' }
Write-Output "CRIBLAGE : $($rows.Count) EA, du $Du au $Au, reglages d origine, $nomModele"
Write-Output ('=' * 110)

$i = 0
foreach ($r in $rows) {
  $i++
  $nom = $r.ea
  $rapport = "rap_$nom"                      # RELATIF : un chemin absolu echoue en silence
  $rapportFichier = Join-Path $Install "rap_$nom.htm"

  # Le source doit etre present et compile dans cette installation.
  $src = Join-Path $Install "MQL5\Experts\$($r.relatif)"
  if (-not (Test-Path $src)) {
    Write-Output ("[{0,2}/{1}] {2,-34} SOURCE ABSENT : {3}" -f $i, $rows.Count, $nom, $src)
    continue
  }

  $ini = Join-Path $Install "crib_$nom.ini"
  $txt = @"
[Experts]
Enabled=1
AllowLiveTrading=0

[Tester]
Expert=$($r.relatif -replace '\.mq5$','')
ExpertParameters=CRIB_$nom.set
Symbol=$($r.symbole)
Period=$($r.timeframe)
Model=$Model
Optimization=0
ForwardMode=0
FromDate=$Du
ToDate=$Au
Deposit=$Depot
Currency=USD
Leverage=1:100
ExecutionMode=$Execution
Visual=0
Report=$rapport
ReplaceReport=1
ShutdownTerminal=1
"@
  [System.IO.File]::WriteAllText($ini, ($txt -replace "`r?`n", "`r`n"))

  if (Test-Path $rapportFichier) { Remove-Item $rapportFichier -Force -EA SilentlyContinue }

  # Offset du journal du testeur AVANT la passe : il s ajoute, il ne se remplace
  # pas. Sans cela on relirait les 82 000 lignes des passes precedentes.
  $jdir = Join-Path $Install 'Tester\logs'
  $jour = (Get-Date).ToString('yyyyMMdd')
  $jlog = Join-Path $jdir "$jour.log"
  $offset = if (Test-Path $jlog) { (Get-Item $jlog).Length } else { 0 }

  $t0 = Get-Date
  Start-Process -FilePath $exe -ArgumentList "/config:$ini", '/portable' -Wait | Out-Null
  $sec = ((Get-Date) - $t0).TotalSeconds

  # Extraction de la tranche de journal propre a cette passe.
  $tranche = Join-Path $Sortie "$nom.log.txt"
  if (Test-Path $jlog) {
    $fs = [System.IO.File]::Open($jlog, 'Open', 'Read', 'ReadWrite')
    try {
      if ($offset -lt $fs.Length) {
        # DEFAUT CORRIGE le 2026-12-04 : New-Object byte[] prend un Int32. Une
        # passe qui ruine le compte fait tourner MT5 en "not enough money" a
        # chaque tick et le journal a atteint 4,08 Go -- l allocation debordait
        # et la batterie mourait apres la premiere cellule. On ne garde
        # desormais que la FIN de la tranche : le solde final y est.
        $taille  = $fs.Length - $offset
        $plafond = 67108864L                      # 64 Mo
        $debut   = $offset
        if ($taille -gt $plafond) {
          $debut  = $fs.Length - $plafond
          if ($debut % 2 -ne 0) { $debut++ }      # l UTF-16 se lit par paires
          $taille = $fs.Length - $debut
        }
        $fs.Seek($debut, 'Begin') | Out-Null
        $buf = New-Object byte[] ([int]$taille)
        $lu = 0
        while ($lu -lt $buf.Length) {
          $n = $fs.Read($buf, $lu, $buf.Length - $lu)
          if ($n -le 0) { break }
          $lu += $n
        }
        [System.IO.File]::WriteAllBytes($tranche, $buf[0..($lu - 1)])
      }
    } finally { $fs.Close() }
  }
  # Le rapport de MT5 porte ses propres chiffres (drawdown, facteur de profit,
  # Sharpe) : bien plus fiables que ma reconstruction depuis le journal, qui
  # rendait 0 % de drawdown presque partout.
  if (Test-Path $rapportFichier) {
    Copy-Item $rapportFichier (Join-Path $Sortie "$nom.htm") -Force
    Get-ChildItem $Install -Filter "rap_$nom*.png" -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue
    Remove-Item $rapportFichier -Force -EA SilentlyContinue
  }
  $etat = if (Test-Path $tranche) {
            $t = [System.IO.File]::ReadAllText($tranche, [System.Text.Encoding]::Unicode)
            if ($t -match 'final balance ([\d.]+)') { "solde final $($Matches[1])" } else { 'passe sans solde final' }
          } else { 'AUCUN JOURNAL' }
  Write-Output ("[{0,2}/{1}] {2,-34} {3,-12} {4,-7} {5,6:N0} s  {6}" -f `
                $i, $rows.Count, $nom, $r.symbole, $r.timeframe, $sec, $etat)
  Remove-Item $ini -Force -EA SilentlyContinue
}

Write-Output ('=' * 110)
Write-Output "Rapports dans $Sortie"
Get-ChildItem $Sortie -Filter '*.log.txt' | ForEach-Object {
  Write-Output ("  {0,-40} {1,9:N0} octets" -f $_.Name, $_.Length)
}
