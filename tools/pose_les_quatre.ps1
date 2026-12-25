# Pose les quatre modeles qui TIENNENT (section 127 du registre), chacun dans son dossier.
# Ne se connecte a rien, ne saisit aucun mot de passe, laisse InpTradeEnabled=false.
$ErrorActionPreference = 'Stop'

$PLAN = @(
  @{ modele='elan_btc';    dossier='C:\MT5_Elan_BTC'   },
  @{ modele='elan_nas';    dossier='C:\MT5_Elan_NAS'   },
  @{ modele='replis_nas';  dossier='C:\MT5_Replis_NAS' },
  @{ modele='vmc_cassure'; dossier='C:\MT5_Vmc_BTC'    }
)

$libre = (Get-PSDrive C).Free / 1GB
"[pose] disque {0:N1} Go libres" -f $libre
if ($libre -lt 10) { '[pose] MOINS DE 10 Go -- j arrete'; exit 2 }

$p = Get-Process terminal64,metaeditor64 -EA SilentlyContinue | Where-Object { $_.Path -like 'C:\MT5_Demo5\*' }
if ($p) { "[pose] la source MT5_Demo5 est OUVERTE (PID $($p.Id)) -- j arrete"; exit 3 }

$ok = 0; $rate = 0
foreach ($e in $PLAN) {
  ''
  "=== $($e.modele) -> $($e.dossier) ==="
  & powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\MT5_work\queu\tools\pose_compte_demo.ps1' -Modele $e.modele -Dossier $e.dossier
  if ($LASTEXITCODE -eq 0) { $ok++ } else { $rate++; "  RATE (code $LASTEXITCODE)" }
}
''
"[pose] FINI : $ok posees, $rate ratees"
