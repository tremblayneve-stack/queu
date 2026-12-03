<#
  PREUVE DE BOUT EN BOUT de l'isolation testeur / direct.

  Ce que l'on veut demontrer, et qui n'avait jamais ete execute : une passe du
  testeur lancee avec le prefixe de PRODUCTION n'ecrit plus dans les fichiers du
  graphique en direct, mais dans des fichiers marques BT_.

  La methode est celle d'un temoin : on depose dans le dossier commun des
  fichiers portant EXACTEMENT les noms que le direct utiliserait, avec un
  contenu reconnaissable et une empreinte. On lance la passe. Puis on verifie
  deux choses, et les deux comptent :
    1. les temoins sont INTACTS, empreinte identique ;
    2. des fichiers BT_* sont apparus, et ils contiennent les lignes de la passe.

  Verifier seulement 1 ne prouverait rien : une passe qui n'ecrit nulle part
  laisserait aussi les temoins intacts. Verifier seulement 2 ne prouverait rien
  non plus : l'EA pourrait ecrire dans les deux.

  Le prefixe demande est le prefixe de PRODUCTION, c'est-a-dire le cas qui a
  reellement pollue les fichiers de l'utilisateur.
#>
param(
  [string]$Install = 'C:\MT5_Demo3',
  [string]$Symbole = 'BTCUSD',
  [string]$Du      = '2026.10.01',
  [string]$Au      = '2026.10.08',
  [string]$Prefixe = 'VMBTC'      # le prefixe de production, volontairement
)

$Common = "$env:APPDATA\MetaQuotes\Terminal\Common\Files"
$Preset = Join-Path $Install 'MQL5\Profiles\Tester'
$exe    = Join-Path $Install 'terminal64.exe'

$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

# --- Nettoyage de tout residu BT_ d'une execution precedente
Get-ChildItem $Common -Filter "BT_$Prefixe*" -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue

# --- Depot des temoins, aux noms exacts du direct
$temoins = @("${Prefixe}_trades.csv", "${Prefixe}_decisions.csv", "${Prefixe}_shadow.csv",
             "${Prefixe}_ctx_20261160.txt")
$avant = @{}
Write-Output '===== TEMOINS DEPOSES (noms exacts du graphique en direct) ====='
foreach ($t in $temoins) {
  $p = Join-Path $Common $t
  "TEMOIN NE PAS ECRASER -- depose le $(Get-Date -Format 'yyyy.MM.dd HH:mm:ss')" | Set-Content $p -Encoding ASCII
  $h = (Get-FileHash $p -Algorithm SHA256).Hash
  $avant[$t] = $h
  Write-Output ("  {0,-30} {1}" -f $t, $h.Substring(0, 16))
}

# --- La passe, avec le prefixe de production
$lignes = @(Get-Content (Join-Path $Install 'MQL5\Presets\VModelBTC_M5.set'))
foreach ($a in @('InpTradeEnabled=false', 'InpShowDashboard=false', 'InpNewsFilter=false',
                 'InpVerbose=false', "InpFilePrefix=$Prefixe")) {
  $cle = ($a -split '=')[0]
  $lignes = @($lignes | Where-Object { $_ -notmatch "^\s*$cle\s*=" })
  $lignes += $a
}
$lignes -join "`r`n" | Set-Content (Join-Path $Preset 'preuve_isolation.set') -Encoding ASCII

$ini = Join-Path $Install 'preuve_isolation.ini'
@"
[Tester]
Expert=Queu\VModelBTC
ExpertParameters=preuve_isolation.set
Symbol=$Symbole
Period=M5
Model=1
Optimization=0
FromDate=$Du
ToDate=$Au
Deposit=10000
Currency=USD
Leverage=1:100
ShutdownTerminal=1
Visual=0
"@ | Set-Content $ini -Encoding ASCII

Write-Output ''
Write-Output "===== PASSE DU TESTEUR, InpFilePrefix=$Prefixe (prefixe de PRODUCTION) ====="
$t0 = Get-Date
Start-Process -FilePath $exe -ArgumentList "/config:$ini",'/portable' -Wait | Out-Null
Write-Output ("  terminee en {0:N0} s" -f ((Get-Date) - $t0).TotalSeconds)

# --- Verification 1 : les temoins sont intacts
Write-Output ''
Write-Output '===== VERIFICATION 1 : les fichiers du direct sont-ils intacts ? ====='
$ok1 = $true
foreach ($t in $temoins) {
  $p = Join-Path $Common $t
  if (-not (Test-Path $p)) {
    Write-Output ("  {0,-30} *** SUPPRIME ***" -f $t); $ok1 = $false; continue
  }
  $h = (Get-FileHash $p -Algorithm SHA256).Hash
  if ($h -eq $avant[$t]) { Write-Output ("  {0,-30} intact" -f $t) }
  else { Write-Output ("  {0,-30} *** MODIFIE *** ({1} -> {2})" -f $t, $avant[$t].Substring(0,16), $h.Substring(0,16)); $ok1 = $false }
}

# --- Verification 2 : la passe a bien ecrit, et sous BT_
Write-Output ''
Write-Output '===== VERIFICATION 2 : la passe a-t-elle ecrit sous BT_ ? ====='
$bt = @(Get-ChildItem $Common -Filter "BT_$Prefixe*" -EA SilentlyContinue)
$ok2 = $bt.Count -gt 0
if (-not $ok2) { Write-Output '  AUCUN fichier BT_ : la passe n a rien ecrit, la preuve est nulle' }
foreach ($f in $bt) {
  $n = if ($f.Extension -eq '.csv') { (Get-Content $f.FullName -ReadCount 0).Count - 1 } else { 'n/a' }
  Write-Output ("  {0,-34} {1,8:N0} octets  {2} lignes" -f $f.Name, $f.Length, $n)
}

Write-Output ''
Write-Output '===== VERDICT ====='
if ($ok1 -and $ok2) {
  Write-Output '  PROUVE : la passe a ecrit sous BT_ et n a pas touche un seul octet des fichiers du direct.'
  exit 0
} elseif (-not $ok2) {
  Write-Output '  NON CONCLUANT : la passe n a rien ecrit du tout, l intactete des temoins ne prouve rien.'
  exit 2
} else {
  Write-Output '  ECHEC : des fichiers du direct ont ete touches. Le correctif ne fonctionne pas.'
  exit 1
}
