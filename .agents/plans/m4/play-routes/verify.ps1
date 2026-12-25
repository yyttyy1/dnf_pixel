#requires -Version 7.4
param([Parameter(Mandatory)][string]$Assets)
$ErrorActionPreference = 'Stop'
$m4 = Split-Path $PSScriptRoot -Parent
$tmp = (Resolve-Path -LiteralPath "$PSScriptRoot/../../../tmp").Path
$assetsDir = (Resolve-Path -LiteralPath $Assets).Path
if (-not $assetsDir.StartsWith((Join-Path $tmp 'm4-')) -or (Split-Path -Leaf $assetsDir) -ne 'Assets') { throw 'Expected an isolated M4 project' }
$probe = New-Item -ItemType Directory -Path (Join-Path $tmp ('m4-play-routes/probe-' + [guid]::NewGuid().ToString('N')))
$env:TEMP = $probe.FullName
$env:TMP = $probe.FullName
$adapter = Get-Content -LiteralPath "$m4/unity-join/Probe.cs" -Encoding utf8 -Raw
$source = Join-Path $probe.FullName 'Keyboard.cs'
Set-Content -LiteralPath $source -Encoding utf8 -Value $adapter.Substring(0, $adapter.IndexOf('public static class CampaignProbe'))
$paths = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assetsDir/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($script in 'Campaign','CampaignControls','CampaignTables') {
        Get-Item -LiteralPath "$assetsDir/Scripts/Adventure/$script.cs"
    }
    Get-Item -LiteralPath "$PSScriptRoot/RouteProbe.cs", "$m4/battle-join/BattlePilot.cs", $source
)
Write-Host "Private route saves: $($probe.FullName)"
Add-Type -Path $paths.FullName
[RouteProbe]::Run($probe.FullName, "$assetsDir/Data/CombatConfig.json")
