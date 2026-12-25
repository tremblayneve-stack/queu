# Le « delai aleatoire » de MT5 change-t-il quelque chose ? La passe -1 d elan_nas
# a rendu un net a UN CENT pres de la passe sans delai. On sonde donc des delais
# fixes croissants pour savoir ce qui mord vraiment.
$ErrorActionPreference = 'Stop'
$Install = 'C:\MT5_Demo3'
$Sortie  = 'C:\MT5_work\resultats\sonde_delai'
New-Item -ItemType Directory -Force $Sortie | Out-Null

$p = Get-Process terminal64,metatester64 -EA SilentlyContinue | Where-Object { $_.Path -like "$Install\*" }
if ($p) { "[$Install] occupe (PID $($p.Id))"; exit 3 }

$tst = "$Install\MQL5\Profiles\Tester\CRIB_Elan.set"
$txt = [System.IO.File]::ReadAllText('C:\MT5_work\queu\MQL5\Presets\Elan_NAS100_H1.set')
$txt = $txt -replace '(?m)^InpTradeEnabled=false', 'InpTradeEnabled=true'
[System.IO.File]::WriteAllText($tst, ($txt -replace "`r?`n", "`r`n"))
if ([System.IO.File]::ReadAllText($tst) -notmatch '(?m)^InpTradeEnabled=true') { 'set du testeur non pris'; exit 6 }

$liste = Join-Path $Sortie '_liste.csv'
"ea;relatif;symbole;timeframe`nElan;Queu\Elan.mq5;NAS100.s;H1" | Out-File -FilePath $liste -Encoding ASCII

foreach ($ms in @(1000, 10000)) {
  $nom = "d$ms"
  $dos = Join-Path $Sortie $nom
  if (Test-Path (Join-Path $dos 'Elan.htm')) { "  $nom deja fait"; continue }
  & 'C:\MT5_work\queu\tools\criblage.ps1' -Install $Install -Liste $liste -Sortie $dos `
      -Du '2026.01.01' -Au '2026.12.16' -Depot 10000 -Model 4 -Execution $ms 2>&1 | Out-Null
  if (Test-Path (Join-Path $dos 'Elan.htm')) { "  $nom ECRIT" } else { "  $nom RATE" }
  foreach ($jd in "$Install\Tester\logs", "$Install\Tester\Agent-127.0.0.1-3000\logs") {
    if (Test-Path $jd) { Get-ChildItem $jd -File -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue }
  }
}
'  sonde finie'
