#requires -Version 7.4
# Run after check.ps1. Use the same fully assembled M4 input/GUI doubles as sound-integration.
$ErrorActionPreference = 'Stop'
$root = Resolve-Path "$PSScriptRoot/../../../.."
$m4 = Join-Path $root '.agents/plans/m4'
$sound = Join-Path $m4 'sound-integration'
$work = Join-Path $root '.agents/tmp/p4-boss1'
$assets = Join-Path $root '.agents/tmp/m4-sound-win64/Project/Assets'
$Run = (New-Item -ItemType Directory -Path (Join-Path $work ('route-' + [guid]::NewGuid().ToString('N')))).FullName
$src = Get-Content "$sound/replay.ps1" -Raw -Encoding UTF8
$body = $src.Substring($src.IndexOf('$route='))
$body = $body.Replace('$PSScriptRoot','$sound')
$body = $body.Replace("'settings','campaign','routes','rescue','practice'", "'rescue'")
$body = $body.Replace('Add-Type -Path $src.FullName', @'
$src = @($src | Where-Object Name -ne 'BattleSimulation.cs') + @(Get-Item "$work/BattleSimulation.cs", "$PSScriptRoot/Runtime/GateBellFight.cs")
Add-Type -Path $src.FullName
'@.Replace('$PSScriptRoot', $PSScriptRoot))
Set-Content "$Run/route-test.ps1" -Encoding utf8 -Value $body
& "$Run/route-test.ps1"
