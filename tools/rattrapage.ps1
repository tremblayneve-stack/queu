# RATTRAPAGE, en UN SEUL lanceur. Le 16 decembre, trois lanceurs ont attendu
# que metatester64 disparaisse -- et il disparait entre DEUX passes, pas
# seulement a la fin. Ils se sont donc marche dessus : 14 rapports de cc sur 24
# et 1 des 5 du SL panier. Les reglages lus dans les rapports produits etaient
# bons (verifie dans le HTML), seuls des rapports MANQUENT. Ici, tout passe dans
# une seule boucle : aucune course possible.
$install = 'C:\MT5_Demo3'

# chaque entree : dossier de sortie, nom de cellule, EA, chemin relatif, du, au
$taches = @(
  @('cc','cc_h1_rsi4','CanalContact','Queu\CanalContact.mq5','2026.04.01','2026.08.01'),
  @('cc','cc_h1_deux','CanalContact','Queu\CanalContact.mq5','2026.04.01','2026.08.01'),
  @('cc','cc_m15_base','CanalContact','Queu\CanalContact.mq5','2026.08.01','2026.12.01'),
  @('cc','cc_m15_suivi','CanalContact','Queu\CanalContact.mq5','2026.08.01','2026.12.01'),
  @('cc','cc_m15_rsi4','CanalContact','Queu\CanalContact.mq5','2026.08.01','2026.12.01'),
  @('cc','cc_m15_deux','CanalContact','Queu\CanalContact.mq5','2026.08.01','2026.12.01'),
  @('cc','cc_h1_base','CanalContact','Queu\CanalContact.mq5','2026.08.01','2026.12.01'),
  @('cc','cc_h1_suivi','CanalContact','Queu\CanalContact.mq5','2026.08.01','2026.12.01'),
  @('cc','cc_h1_rsi4','CanalContact','Queu\CanalContact.mq5','2026.08.01','2026.12.01'),
  @('cc','cc_h1_deux','CanalContact','Queu\CanalContact.mq5','2026.08.01','2026.12.01'),
  @('pslpanier','sl0600','CANAL_SCALP_GRID_V2G','Crib\CANAL_SCALP_GRID_V2G.mq5','2026.08.01','2026.12.01'),
  @('pslpanier','sl1200','CANAL_SCALP_GRID_V2G','Crib\CANAL_SCALP_GRID_V2G.mq5','2026.08.01','2026.12.01'),
  @('pslpanier','sl2400','CANAL_SCALP_GRID_V2G','Crib\CANAL_SCALP_GRID_V2G.mq5','2026.08.01','2026.12.01'),
  @('pslpanier','sl3000','CANAL_SCALP_GRID_V2G','Crib\CANAL_SCALP_GRID_V2G.mq5','2026.08.01','2026.12.01')
)

while (Get-Process metatester64 -EA SilentlyContinue) { Start-Sleep -Seconds 20 }
while (Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -like "$install\*" }) { Start-Sleep -Seconds 20 }
"banc libre a $(Get-Date -Format HH:mm:ss) -- $($taches.Count) passe(s) a rattraper"

foreach ($t in $taches) {
  $dos = $t[0]; $cel = $t[1]; $ea = $t[2]; $rel = $t[3]; $du = $t[4]; $au = $t[5]
  $sortie = "C:\MT5_work\resultats\$dos"
  $sym = if ($ea -eq 'CanalContact') { 'BTCUSD' } else { 'BTCUSD' }
  $liste = Join-Path $sortie 'liste_rattrap.csv'
  "ea;relatif;symbole;timeframe`n$ea;$rel;$sym;M5" | Out-File -FilePath $liste -Encoding ASCII
  Copy-Item (Join-Path $sortie "$cel.set") "$install\MQL5\Profiles\Tester\CRIB_$ea.set" -Force
  $nom = 'f' + ($du -replace '\.','') + '_' + $cel
  $t0 = Get-Date
  & 'C:\MT5_work\queu\tools\criblage.ps1' -Install $install -Liste $liste `
      -Sortie (Join-Path $sortie $nom) -Du $du -Au $au -Depot 10000 -Model 4 2>&1 | Out-Null
  $rap = Join-Path (Join-Path $sortie $nom) "$ea.htm"
  "  {0,-11} {1,-14} {2,-11} {3,5:N0} s  {4}" -f $dos, $cel, $du, ((Get-Date) - $t0).TotalSeconds,
    $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' })
}
"fini a $(Get-Date -Format HH:mm:ss)"
