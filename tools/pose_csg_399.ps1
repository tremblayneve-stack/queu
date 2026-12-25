# Pose sur le CSG du 399 ce que la recherche a tranche, a la premiere fenetre
# sure : MT5 ferme ET panier BTC a plat. Fenetre de 72 h.
#
# Le poseur du 21 decembre a expire sans rien faire : il attendait la meme
# chose mais sur 12 h, et le gardien a relance MT5 sans que le proprietaire le
# referme. 72 h couvrent plusieurs de ses fermetures.
#
# LE GARDIEN RESTE ACTIF pendant toute l attente. Il n est mis en pause que
# pendant les ~60 s du travail lui-meme, et relache dans un finally : si quoi
# que ce soit echoue, MT5 remonte quand meme et reprend la main sur le panier.

$ErrorActionPreference = 'Stop'
$chr   = 'C:\MT5_Demo2\MQL5\Profiles\Charts\Default\chart01.chr'
$mq5   = 'C:\MT5_Demo2\MQL5\Experts\CANAL_SCALP_GRID_V2.mq5'
$ex5   = 'C:\MT5_Demo2\MQL5\Experts\CANAL_SCALP_GRID_V2.ex5'
$src   = 'C:\MT5_work\queu\MQL5\Experts\Crib\CANAL_SCALP_GRID_V2.mq5'
$pause = 'C:\MT5_work\tools\PAUSE_GARDIEN.txt'
$jour  = 'C:\MT5_work\resultats\pose_csg_399.log'

function Dis($m) {
  $l = "{0}  {1}" -f (Get-Date -Format 'MM-dd HH:mm:ss'), $m
  $l; Add-Content -Path $jour -Value $l -Encoding utf8
}

# Ce que la recherche a tranche. Chaque valeur a sa raison ecrite.
$cles = @(
  @('InpStopPanierUSD', '1000.0'),  # son choix du 21 dec : seul niveau qui ne ruine nulle part (3/3)
  @('InpCanalFige',     'false'),   # gel REFUTE le 22 dec : 2 ruines sur 3 en aveugle
  @('InpSensUnique',    'true'),    # inerte au banc (chiffres identiques) mais il l a demande
  @('InpSafetyNbMin',   '0'),       # SA DECISION du 22 dec : « Laisse-la eteinte »
  @('InpTolEcart',      'false'),   # aucun avantage net : 2 fenetres sur 3 moins bonnes
  @('InpStopMode',      '0')        # dollars fixes ; le mode 1 n agit jamais (mesure du 16 dec)
)

function MT5Ouvert {
  [bool](Get-Process terminal64 -EA SilentlyContinue |
         Where-Object { $_.Path -like 'C:\MT5_Demo2\*' })
}

function PanierNet {
  # MT5 garde son journal ouvert : il faut le partage en lecture ET ecriture.
  $f = "C:\MT5_Demo2\logs\$(Get-Date -Format 'yyyyMMdd').log"
  if (-not (Test-Path $f)) { return $null }
  try {
    $fs = New-Object System.IO.FileStream($f, [System.IO.FileMode]::Open,
            [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
    $sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::Unicode)
    $t  = $sr.ReadToEnd()
  } finally {
    if ($sr) { $sr.Close() }; if ($fs) { $fs.Close() }
  }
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

Dis 'arme : j attends MT5 ferme ET le panier BTC a plat (gardien laisse actif)'

$fin = (Get-Date).AddHours(72)
$pret = $false
while ((Get-Date) -lt $fin) {
  if (-not (MT5Ouvert)) {
    $net = PanierNet
    if ($null -ne $net -and $net -lt 0.005) { $pret = $true; break }
  }
  Start-Sleep -Seconds 20
}
if (-not $pret) { Dis 'delai de 72 h depasse -- RIEN pose'; exit 1 }

Dis 'fenetre ouverte : MT5 ferme, panier a plat'
$h = Get-Date -Format 'MMdd_HHmmss'
try {
  New-Item -ItemType File -Path $pause -Force | Out-Null
  Dis 'gardien en pause pour la duree du travail'

  Copy-Item $chr "$chr.BON_$h" -Force
  if (Test-Path $ex5) { Copy-Item $ex5 "$ex5.avant_$h" -Force }
  $avant = if (Test-Path $ex5) { (Get-Item $ex5).LastWriteTime } else { [datetime]::MinValue }
  Dis "sauvegardes faites ($h)"

  Copy-Item $src $mq5 -Force
  # /inc : sans lui le compilateur ne trouve pas <Trade/Trade.mqh>, qui est
  # pourtant bien la. C est ce qui a fait echouer la pose du 21 decembre.
  & 'C:\MT5_Demo2\metaeditor64.exe' /compile:"$mq5" /inc:'C:\MT5_Demo2\MQL5' /log | Out-Null
  Start-Sleep -Seconds 3

  if (-not (Test-Path $ex5) -or (Get-Item $ex5).LastWriteTime -le $avant) {
    Dis 'BINAIRE PAS REECRIT -- je restaure et je ne touche a rien'
    if (Test-Path "$ex5.avant_$h") { Copy-Item "$ex5.avant_$h" $ex5 -Force }
    exit 2
  }
  Dis ("compile : {0:N0} o" -f (Get-Item $ex5).Length)

  $x = [System.IO.File]::ReadAllText($chr, [System.Text.Encoding]::Unicode)
  $crAvant = ([regex]::Matches($x, "`r")).Count
  foreach ($kv in $cles) {
    $k, $v = $kv
    # [^\r\n]* et non .* : en regex multiligne .*$ avale aussi le retour
    # chariot, ce qui melange les fins de ligne du fichier.
    if ($x -match "(?m)^$k=") {
      $x = $x -replace "(?m)^$k=[^\r\n]*", "$k=$v"
    } elseif ($x -match '(?m)^InpStopPanierUSD=') {
      $x = $x -replace '(?m)^(InpStopPanierUSD=[^\r\n]*)', "`$1`r`n$k=$v"
    } else {
      Dis "ni $k ni InpStopPanierUSD dans chart01 -- $k laissee au defaut compile"
    }
  }
  $crApres = ([regex]::Matches($x, "`r")).Count
  if ($crApres -lt $crAvant) {
    Dis "RETOURS CHARIOT PERDUS ($crAvant -> $crApres) -- je restaure"
    Copy-Item "$chr.BON_$h" $chr -Force
    exit 3
  }
  [System.IO.File]::WriteAllText($chr, $x, (New-Object System.Text.UnicodeEncoding($false, $true)))
  Dis "chart01 ecrit (retours chariot $crAvant -> $crApres)"

  $y = [System.IO.File]::ReadAllText($chr, [System.Text.Encoding]::Unicode)
  foreach ($kv in $cles) {
    $m = [regex]::Match($y, "(?m)^$($kv[0])=([^\r\n]*)")
    Dis ("  relu : {0}={1}" -f $kv[0], $(if ($m.Success) { $m.Groups[1].Value } else { 'ABSENTE' }))
  }
} finally {
  Remove-Item $pause -Force -EA SilentlyContinue
  Dis 'gardien relache'
}

Start-Process 'C:\MT5_Demo2\terminal64.exe' -EA SilentlyContinue
Start-Sleep -Seconds 60
Dis ("MT5 : {0}" -f $(if (MT5Ouvert) { 'remonte' } else { 'pas encore visible -- le gardien le reprendra' }))

# Seconde relecture : MT5 a pu se relancer pendant l ecriture et reecrire le .chr.
$z = [System.IO.File]::ReadAllText($chr, [System.Text.Encoding]::Unicode)
$m = [regex]::Match($z, "(?m)^InpStopPanierUSD=([^\r\n]*)")
Dis ("verification finale : InpStopPanierUSD={0}" -f $(if ($m.Success) { $m.Groups[1].Value } else { 'ABSENTE' }))
