<#
  LE CONTROLE DE LA V2G : la VRAIE V2, memes reglages, memes fenetres.

  La mission d origine visait -5 964 $ (registre 24.2). Ce chiffre a ete
  mesure avec un canal M5/200 ; l utilisateur tourne maintenant en M1/80,
  donc il ne peut plus servir de controle. On mesure donc la V2 elle-meme,
  sur les memes fenetres et le meme .set que les variantes de la V2G. Si la
  variante "aucun garde-fou" de la V2G rend le meme net que cette V2, alors
  la V2G reproduit bien la V2 et tout le reste est lisible.
#>
param(
  [string]   $Install = 'C:\MT5_Demo3',
  [string]   $Symbole = 'BTCUSD',
  [string]   $TF      = 'M5',
  [int]      $Model   = 4,
  [string]   $Sortie  = 'C:\MT5_work\resultats\v2g_controle',
  [string[]] $Fenetres = @('2026.04.01-2026.08.01', '2026.08.01-2026.12.01')
)
$EA = 'CANAL_SCALP_GRID_V2'
$exe = Join-Path $Install 'terminal64.exe'
$deja = Get-Process terminal64 -EA SilentlyContinue | Where-Object { $_.Path -eq $exe }
if ($deja) { Write-Output "ABANDON : $Install tourne deja (PID $($deja.Id -join ','))."; exit 3 }

$reel = Join-Path $Install 'MQL5\Profiles\Tester\CRIB_CANAL_SCALP_GRID_V2.set'
if (-not (Test-Path $reel)) { Write-Output "ABANDON : reglages reels absents : $reel"; exit 3 }
New-Item -ItemType Directory -Force $Sortie | Out-Null

$liste = Join-Path $Sortie 'liste.csv'
'ea;relatif;symbole;timeframe' | Set-Content -Encoding ascii $liste
"$EA;Crib\$EA.mq5;$Symbole;$TF" | Add-Content -Encoding ascii $liste

foreach ($f in $Fenetres) {
  $du, $au = $f -split '-'
  $nom = 'f' + ($du -replace '\.','') + '_V2_reelle'
  $t0 = Get-Date
  & (Join-Path $PSScriptRoot 'criblage.ps1') -Install $Install -Liste $liste `
      -Sortie (Join-Path $Sortie $nom) -Du $du -Au $au -Model $Model 2>&1 | Out-Null
  $rap = Join-Path (Join-Path $Sortie $nom) "$EA.htm"
  Write-Output ("  {0} -> V2 reelle  {1,5:N0} s  {2}" -f $f, ((Get-Date) - $t0).TotalSeconds,
                $(if (Test-Path $rap) { 'rapport ok' } else { 'AUCUN RAPPORT' }))
}
