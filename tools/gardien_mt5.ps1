<#
  LE GARDIEN DU TERMINAL DU 399
  =============================
  Demande du proprietaire, 17 decembre 2026 : « arrange toi quil arrete de
  fermer ou quil ce re ouvre toujours quand il fermer ».

  POURQUOI IL FERMAIT. Le 17 decembre, MT5 a cesse d ecrire a 18:50:59 sans
  ligne de fermeture, sans vidage de plantage et sans erreur Windows. A
  18:51:42, le journal Application enregistre « Claude VM Service stopped »,
  puis « starting » deux secondes plus tard. Un redemarrage du bac a sable, et
  une seule mort de MT5 dans la journee : les deux coincident. Le terminal
  lance depuis le shell de Claude est un processus ENFANT du bac a sable, donc
  il meurt avec lui.

  C est pour ca que ce gardien doit tourner DEHORS, par le planificateur de
  taches de Windows, et pas depuis une session de Claude.

  LA PAUSE. Pour compiler un .ex5, le terminal doit etre ferme. Tant que le
  fichier PAUSE_GARDIEN.txt existe a cote de ce script, le gardien ne relance
  rien. Claude le cree avant une compilation et l efface apres.
#>
$ErrorActionPreference = 'Stop'
$install = 'C:\MT5_Demo2'
$exe     = Join-Path $install 'terminal64.exe'
$ici     = Split-Path -Parent $MyInvocation.MyCommand.Path
$pause   = Join-Path $ici 'PAUSE_GARDIEN.txt'
$journal = Join-Path $ici 'gardien_mt5.log'

function Note($m) {
  "{0}  {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $m |
    Add-Content -Path $journal -Encoding utf8
}

if (Test-Path $pause) { exit 0 }      # en pause, on ne dit rien
if (-not (Test-Path $exe)) { Note "ARRET : $exe est introuvable"; exit 1 }

# Compter par Win32_Process : la lecture de .Path echoue parfois selon les droits,
# et un terminal vivant passerait alors pour mort.
$vivant = Get-CimInstance Win32_Process -Filter "Name='terminal64.exe'" -EA SilentlyContinue |
          Where-Object { $_.CommandLine -like "*$install*" }

if ($vivant) { exit 0 }               # tout va bien, on se tait

Note "terminal absent -- je relance"
try {
  Start-Process -FilePath $exe -ArgumentList '/portable' -WorkingDirectory $install
  Start-Sleep -Seconds 20
  $q = Get-CimInstance Win32_Process -Filter "Name='terminal64.exe'" -EA SilentlyContinue |
       Where-Object { $_.CommandLine -like "*$install*" }
  if ($q) { Note "relance OK, PID $($q.ProcessId)" } else { Note "ECHEC : rien apres 20 s" }
} catch {
  Note "ECHEC au lancement : $($_.Exception.Message)"
}
