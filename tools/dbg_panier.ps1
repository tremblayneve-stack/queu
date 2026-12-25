$jlog = 'C:\MT5_Demo2\logs\20261221.log'
$fs = New-Object System.IO.FileStream($jlog, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
$sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::Unicode)
$brut = $sr.ReadToEnd(); $sr.Close(); $fs.Close()
$a = 0.0; $v = 0.0; $n = 0
$ci = [System.Globalization.CultureInfo]::InvariantCulture
foreach ($m in [regex]::Matches($brut, 'deal #\d+ (buy|sell) ([0-9.]+) BTCUSD')) {
  $n++; $lot = [double]::Parse($m.Groups[2].Value, $ci)
  if ($m.Groups[1].Value -eq 'buy') { $a += $lot } else { $v += $lot }
}
"  {0} transactions | achats {1:N2} / ventes {2:N2} -> net {3:N2}" -f $n, $a, $v, [math]::Abs($a-$v)
if ($n -eq 0) { '  -> refus : rien de lu' }
elseif ([math]::Abs($a-$v) -lt 0.005) { '  -> A PLAT' } else { '  -> PAS A PLAT' }
