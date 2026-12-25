<#  Attend que le proprietaire ferme MT5, puis pose la mise a jour du FVGLE.
    Met le gardien en pause TOUT DE SUITE, pour qu il ne relance pas le
    terminal entre la fermeture et la compilation. Si rien ne se passe en
    6 heures, il relache le gardien et abandonne : on ne laisse jamais la
    pause en place sans surveillance.
#>
$pause = 'C:\MT5_work\tools\PAUSE_GARDIEN.txt'
Set-Content -Path $pause -Value "attente de fermeture, $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -Encoding utf8
"{0}  gardien en pause, j attends la fermeture" -f (Get-Date -Format 'HH:mm:ss')

$fin = (Get-Date).AddHours(6)
while ((Get-Date) -lt $fin) {
  $v = Get-CimInstance Win32_Process -Filter "Name='terminal64.exe'" -EA SilentlyContinue |
       Where-Object { $_.CommandLine -like '*C:\MT5_Demo2*' }
  if (-not $v) {
    "{0}  MT5 ferme -- je pose" -f (Get-Date -Format 'HH:mm:ss')
    Start-Sleep -Seconds 3
    & powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\MT5_work\queu\tools\pose_be_399.ps1'
    exit 0
  }
  Start-Sleep -Seconds 15
}
"{0}  six heures sans fermeture -- j abandonne et je relache le gardien" -f (Get-Date -Format 'HH:mm:ss')
Remove-Item $pause -Force -EA SilentlyContinue
