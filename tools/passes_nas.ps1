<#
  Les deux passes NAS100 de la comparaison, A LA SUITE.

  Sequentiel et non parallele : deux instances d'une meme installation portable
  ne cohabitent pas -- la seconde rend la main en silence, et on croirait avoir
  deux resultats alors qu'on n'en a qu'un.

  Garde-fou : on refuse de demarrer si C:\MT5_Demo3 tourne deja. On ne touche
  JAMAIS a C:\MT5_Demo2, ou le robot travaille en direct.
#>
$Install = 'C:\MT5_Demo3'
$exe     = Join-Path $Install 'terminal64.exe'
$Common  = "$env:APPDATA\MetaQuotes\Terminal\Common\Files"
$Sortie  = 'C:\MT5_work\resultats\nas_trail'

$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

New-Item -ItemType Directory -Force $Sortie | Out-Null

foreach ($p in @(
    @{ nom = 'REF';   ini = 'nas_REF.ini';   prefixe = 'VM22REF' },
    @{ nom = 'TRAIL'; ini = 'nas_TRAIL.ini'; prefixe = 'VM22TR'  })) {

  Write-Output ''
  Write-Output "===== PASSE $($p.nom) : $($p.ini) ====="

  # Residus d'une execution precedente : on les enleve pour ne pas lire
  # d'anciens resultats en croyant lire les nouveaux.
  Get-ChildItem $Common -Filter "BT_$($p.prefixe)*" -EA SilentlyContinue | Remove-Item -Force -EA SilentlyContinue

  $t0 = Get-Date
  Start-Process -FilePath $exe -ArgumentList "/config:$(Join-Path $Install $p.ini)", '/portable' -Wait | Out-Null
  $sec = ((Get-Date) - $t0).TotalSeconds
  Write-Output ("  terminee en {0:N0} s" -f $sec)

  $fichiers = @(Get-ChildItem $Common -Filter "BT_$($p.prefixe)*" -EA SilentlyContinue)
  if ($fichiers.Count -eq 0) {
    Write-Output '  *** AUCUN FICHIER PRODUIT : la passe n a rien ecrit ***'
    continue
  }
  foreach ($f in $fichiers) {
    $n = if ($f.Extension -eq '.csv') { (Get-Content $f.FullName -ReadCount 0).Count - 1 } else { 'n/a' }
    Write-Output ("  {0,-34} {1,10:N0} octets  {2} lignes" -f $f.Name, $f.Length, $n)
    Copy-Item $f.FullName (Join-Path $Sortie $f.Name) -Force
  }
}

Write-Output ''
Write-Output "===== RESULTATS COPIES DANS $Sortie ====="
Get-ChildItem $Sortie | ForEach-Object { Write-Output ("  {0,-34} {1,10:N0} octets" -f $_.Name, $_.Length) }
