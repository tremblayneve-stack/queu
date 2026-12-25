<#  PREPARE UNE INSTALL PORTABLE POUR UN NOUVEAU COMPTE DEMO.

    Usage :
      pose_compte_demo.ps1 -Modele elan_btc -Dossier C:\MT5_Elan_BTC [-Compte 700xxxxxx]

    Ce script NE SE CONNECTE A RIEN et ne saisit aucun mot de passe. Il prepare
    le dossier, le binaire, le preset et le graphique ; l utilisateur ouvre MT5
    et se connecte lui-meme. InpTradeEnabled est laisse a FALSE : il ne passe a
    true qu avec -Armer, et seulement sur un dossier qui n est pas MT5_Demo2.
#>
param(
  [Parameter(Mandatory=$true)][string]$Modele,
  [Parameter(Mandatory=$true)][string]$Dossier,
  [string]$Compte = '',
  [string]$Source = 'C:\MT5_Demo5',
  [switch]$Armer
)
$ErrorActionPreference = 'Stop'

$MODELES = @{
  elan_btc      = @{ ea='Elan';         sym='BTCUSD';   tf='M15'; preset='Elan_BTCUSD_M15.set';      magique='20261260' }
  elan_nas      = @{ ea='Elan';         sym='NAS100.s'; tf='H1';  preset='Elan_NAS100_H1.set';       magique='20261270' }
  replis_nas    = @{ ea='ReplisNAS';    sym='NAS100.s'; tf='H1';  preset='ReplisNAS_NAS100_H1.set';  magique='20261280' }
  canal_cassure = @{ ea='CanalCassure'; sym='BTCUSD';   tf='M30'; preset='CanalCassure_BTCUSD_M30_retrait.set'; magique='20261250' }
  vmc_cassure   = @{ ea='VmcCassure';   sym='BTCUSD';   tf='M30'; preset='VmcCassure_BTCUSD_M30.set'; magique='20261290' }
  rsi_h4        = @{ ea='RsiSuiviH4';   sym='BTCUSD';   tf='H4';  preset='';                          magique='20261230' }
}
if (-not $MODELES.ContainsKey($Modele)) { "Modele inconnu : $Modele. Connus : $($MODELES.Keys -join ', ')"; exit 5 }
$m = $MODELES[$Modele]

# --- garde : jamais l install du compte en service
foreach ($interdit in @('C:\MT5_Demo2')) {
  if ($Dossier -like "$interdit*") { "REFUS : $Dossier touche l install du compte en service"; exit 9 }
}
if (Test-Path (Join-Path $Dossier 'terminal64.exe')) {
  "  $Dossier existe deja -- je ne recopie pas l install, je mets juste le robot a jour"
} else {
  if (-not (Test-Path (Join-Path $Source 'terminal64.exe'))) { "SOURCE INVALIDE : $Source"; exit 1 }
  "  copie de $Source vers $Dossier (sans les donnees de marche)..."
  New-Item -ItemType Directory -Force $Dossier | Out-Null
  $exclus = @('bases', 'Tester', 'logs', 'MQL5\Logs', 'MQL5\Files')
  robocopy $Source $Dossier /E /XD ($exclus | ForEach-Object { Join-Path $Source $_ }) /NFL /NDL /NJH /NJS /NP | Out-Null
  # pas de compte herite : l utilisateur se connecte lui-meme
  Remove-Item (Join-Path $Dossier 'config\accounts.dat') -Force -EA SilentlyContinue
  "  install copiee : {0:N0} Mo" -f ((Get-ChildItem $Dossier -Recurse -File | Measure-Object Length -Sum).Sum / 1MB)
}

# --- le binaire, compile dans CE dossier
New-Item -ItemType Directory -Force (Join-Path $Dossier 'MQL5\Experts\Queu') | Out-Null
Copy-Item "C:\MT5_work\queu\MQL5\Experts\Queu\$($m.ea).mq5" (Join-Path $Dossier 'MQL5\Experts\Queu\') -Force
$ex = Join-Path $Dossier "MQL5\Experts\Queu\$($m.ea).ex5"
$avant = if (Test-Path $ex) { (Get-Item $ex).LastWriteTime } else { [datetime]'2000-01-01' }
Start-Sleep -Milliseconds 1100
$me  = Join-Path $Dossier 'metaeditor64.exe'
$src = Join-Path $Dossier "MQL5\Experts\Queu\$($m.ea).mq5"
$inc = Join-Path $Dossier 'MQL5'
$jrn = Join-Path $Dossier "MQL5\$($m.ea)_compile.log"
& $me "/compile:$src" "/inc:$inc" "/log:$jrn" | Out-Null
Start-Sleep -Seconds 3
if (-not (Test-Path $ex) -or (Get-Item $ex).LastWriteTime -le $avant) {
  "  BINAIRE PAS REECRIT -- voici ce que MetaEditor a dit :"
  if (Test-Path $jrn) { Get-Content $jrn -Encoding Unicode -Tail 12 | ForEach-Object { "    " + $_ } }
  exit 1
}
"  $($m.ea).ex5 : {0:N0} o du {1}" -f (Get-Item $ex).Length, (Get-Item $ex).LastWriteTime.ToString('MM-dd HH:mm')

# --- le preset, pose dans Profiles\Tester (MT5 le propose au chargement de l expert)
if ($m.preset) {
  New-Item -ItemType Directory -Force (Join-Path $Dossier 'MQL5\Profiles\Tester') | Out-Null
  $src = "C:\MT5_work\queu\MQL5\Presets\$($m.preset)"
  $txt = [System.IO.File]::ReadAllText($src)
  if ($Armer) {
    $txt = $txt -replace '(?m)^InpTradeEnabled=false', 'InpTradeEnabled=true'
    "  ARME : InpTradeEnabled=true (compte demo designe par l utilisateur)"
  } else {
    "  non arme : InpTradeEnabled reste false (signaux seulement)"
  }
  $cible = Join-Path $Dossier "MQL5\Profiles\Tester\$($m.ea).set"
  [System.IO.File]::WriteAllText($cible, ($txt -replace "`r?`n", "`r`n"))
  $v = [System.IO.File]::ReadAllText($cible)
  $etat = if ($v -match '(?m)^InpTradeEnabled=true') { 'true' } else { 'false' }
  $mg = ([regex]::Match($v, '(?m)^InpMagic=(\d+)')).Groups[1].Value
  "  preset relu : InpTradeEnabled=$etat, InpMagic=$mg (attendu $($m.magique))"
  if ($mg -ne $m.magique) { "  LE MAGIQUE NE CORRESPOND PAS -- j arrete"; exit 6 }
}

""
"  PRET. Ce qui reste a faire a la main, MT5 ferme puis ouvert :"
"    1. ouvrir $Dossier\terminal64.exe (raccourci avec /portable)"
"    2. se connecter au compte $(if ($Compte) { $Compte } else { '<numero>' }) (mot de passe : toi seul)"
"    3. ouvrir le graphique $($m.sym) en $($m.tf)"
"    4. y poser $($m.ea) et charger le preset $($m.ea).set"
"    5. verifier dans ses proprietes : InpMagic=$($m.magique), InpTradeEnabled=$(if ($Armer) { 'true' } else { 'false' })"
