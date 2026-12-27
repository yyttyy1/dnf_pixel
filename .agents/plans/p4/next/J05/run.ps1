#requires -Version 7.4
param([string]$OutDir, [string]$Config, [string]$Legacy)
$ErrorActionPreference = 'Stop'
$flags = @('/nowarn:0649,0414')
if ((Split-Path $OutDir -Leaf) -ne 'off') { $flags += '/define:MOBILITY' }
$sources = Get-Content -Encoding UTF8 -LiteralPath (Join-Path $OutDir 'files.txt')
Add-Type -Path $sources -CompilerOptions $flags
[J05]::Run($OutDir, $Config, $Legacy)
