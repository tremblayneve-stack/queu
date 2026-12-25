# SON CHOIX du 21 decembre : le SL panier du CSG passe de 300 a 1 000 $.
# La confirmation aveugle a refute le 300 sur les trois fenetres (0 tenue sur 3) ;
# 1 000 est le seul des quatre niveaux qui ne ruine nulle part (3 sur 3).
#
# Ce script ne touche QU A CETTE CLE. Il attend deux choses ensemble :
#   - MT5 ferme, sinon MT5 reecrit chart01.chr en sortant et efface l edit
#   - le panier BTC a plat, parce que desserrer le stop d un panier DEJA
#     ouvert changerait la protection d un trade en cours
$ex   = 'C:\MT5_Demo2\terminal64.exe'
$chr  = 'C:\MT5_Demo2\MQL5\Profiles\Charts\Default\chart01.chr'
$pause= 'C:\MT5_work\tools\PAUSE_GARDIEN.txt'
$jrn  = 'C:\MT5_work\resultats\pose_sl1000.log'
function Dis($m) { "$(Get-Date -Format 'HH:mm:ss')  $m" | Tee-Object -FilePath $jrn -Append }

function PanierNet {
  $f = "C:\MT5_Demo2\logs\$(Get-Date -Format 'yyyyMMdd').log"
  if (-not (Test-Path $f)) { return $null }
  # MT5 garde son journal ouvert : il faut le partage en lecture ET ecriture.
  $fs = New-Object System.IO.FileStream($f, [System.IO.FileMode]::Open,
          [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
  $sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::Unicode)
  $t = $sr.ReadToEnd(); $sr.Close(); $fs.Close()
  $a = 0.0; $v = 0.0; $n = 0
  $ci = [System.Globalization.CultureInfo]::InvariantCulture
  foreach ($m in [regex]::Matches($t, 'deal #\d+ (buy|sell) ([0-9.]+) BTCUSD')) {
    $n++
    $lot = [double]::Parse($m.Groups[2].Value, $ci)
    if ($m.Groups[1].Value -eq 'buy') { $a += $lot } else { $v += $lot }
  }
  # Zero transaction lue = on ne conclut PAS que le panier est a plat.
  if ($n -eq 0) { return $null }
  return [math]::Abs($a - $v)
}

# LE GARDIEN RESTE ACTIF pendant toute l attente : s il relance MT5 parce que
# le proprietaire l a ferme avec des positions ouvertes, tant mieux -- le robot
# reprend la main sur le panier. Je ne le mets en pause a aucun moment.
Dis 'arme : j attends MT5 ferme ET le panier a plat (gardien laisse actif)'

$fin = (Get-Date).AddHours(12)
$pret = $false
while ((Get-Date) -lt $fin) {
  $ouvert = [bool](Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like 'C:\MT5_Demo2\*' })
  if (-not $ouvert) {
    $net = PanierNet
    if ($net -ne $null -and $net -lt 0.005) { $pret = $true; break }
    if ($net -eq $null) { Dis 'MT5 ferme mais journal illisible -- je ne conclus rien' }
    else { Dis ("MT5 ferme, panier a {0:N2} BTC -- j attends (le gardien relancera MT5)" -f $net) }
  }
  Start-Sleep -Seconds 20
}

if (-not $pret) { Dis 'delai depasse -- RIEN pose'; exit 1 }

$h = Get-Date -Format 'yyyyMMdd_HHmmss'
Copy-Item $chr "$chr.BON_$h" -Force
Dis "sauvegarde chart01.chr -> chart01.chr.BON_$h"

$x = [System.IO.File]::ReadAllText($chr, [System.Text.Encoding]::Unicode)
$cr0 = [regex]::Matches($x, "`r").Count
if ($x -notmatch '(?m)^InpStopPanierUSD=') { Dis 'InpStopPanierUSD ABSENTE de chart01 -- RIEN pose'; exit 2 }
$avant = [regex]::Match($x, '(?m)^InpStopPanierUSD=([^\r\n]*)').Groups[1].Value
$x = $x -replace '(?m)^InpStopPanierUSD=[^\r\n]*', 'InpStopPanierUSD=1000.0'
$cr1 = [regex]::Matches($x, "`r").Count
if ($cr1 -ne $cr0) { Dis "RETOUR CHARIOT PERDU ($cr0 -> $cr1) -- RIEN pose"; exit 3 }
[System.IO.File]::WriteAllText($chr, $x, [System.Text.Encoding]::Unicode)

$apres = [regex]::Match([System.IO.File]::ReadAllText($chr, [System.Text.Encoding]::Unicode),
                        '(?m)^InpStopPanierUSD=([^\r\n]*)').Groups[1].Value
Dis "SL panier : $avant -> $apres"
if ($apres -ne '1000.0') { Dis 'RELECTURE FAUSSE -- je restaure'; Copy-Item "$chr.BON_$h" $chr -Force }

Start-Process -FilePath $ex -ArgumentList '/portable' -WorkingDirectory 'C:\MT5_Demo2'
Dis 'MT5 relance'
Start-Sleep -Seconds 60

# CONTROLE APRES COUP : si MT5 s etait relance pendant que j ecrivais, il
# reecrirait chart01 en sortant et effacerait la valeur. Je relis.
$fin2 = [regex]::Match([System.IO.File]::ReadAllText($chr, [System.Text.Encoding]::Unicode),
                       '(?m)^InpStopPanierUSD=([^\r\n]*)').Groups[1].Value
Dis "relecture apres relance : InpStopPanierUSD=$fin2"
if ($fin2 -ne '1000.0') { Dis 'LA VALEUR N A PAS TENU -- a reprendre a la main' }
Dis 'fini'
