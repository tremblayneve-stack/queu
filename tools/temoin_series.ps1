<#
  Serie de temoins pour ConfluenceEA_NAS100 : une passe par graine.

  Un temoin unique ne dit rien -- c est l erreur que ce depot a deja payee.
  Il faut une DISTRIBUTION : on compare le resultat reel au nombre de temoins
  qui font aussi bien ou mieux, ce qui donne un p sans hypothese de forme.

  La probabilite d entree est calibree pour que le nombre de trades du temoin
  soit comparable a celui de l EA reel (803 sur 23 mois). Sans cela le temoin
  paye un nombre de spreads different et la comparaison est faussee -- la
  relation n est PAS lineaire a cause de la limite de positions : proba 1,0
  donne 10 549 trades, 0,0761 en donne 2 400, 0,025 en donne 931.
#>
param(
  [int]    $Graines = 30,
  [string] $Proba   = '0.0215',
  [string] $PartLongs = '0.5',
  [string] $Du      = '2025.01.02',
  [string] $Au      = '2026.12.01'
)
$set = 'C:\Users\pc\AppData\Local\Temp\claude\7fd359f8dfd04b2d\58d31573-e636-489e-8456-71fa501d6865\scratchpad\set_temoin.py'
$liste = 'C:\MT5_work\resultats\temoin_liste.csv'
Write-Output "TEMOINS : $Graines graines, proba $Proba, part d achats $PartLongs, du $Du au $Au, ticks reels"
foreach ($g in 1..$Graines) {
  python $set $g $Proba $PartLongs | Out-Null
  & 'C:\MT5_work\queu\tools\criblage.ps1' -Liste $liste -Sortie "C:\MT5_work\resultats\temoin_g$g" -Du $Du -Au $Au -Model 4 2>&1 |
    Select-String '\[ 1/' | ForEach-Object { Write-Output ("graine {0,-3} {1}" -f $g, $_.Line.Trim()) }
}
Write-Output 'TEMOINS : serie terminee'
