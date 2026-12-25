#requires -Version 7.4
param([Parameter(Mandatory)][string]$Assets)
$ErrorActionPreference = 'Stop'
$m4 = Split-Path $PSScriptRoot -Parent
$tmp = (Resolve-Path -LiteralPath "$PSScriptRoot/../../../tmp").Path
$assetsDir = (Resolve-Path -LiteralPath $Assets).Path
if (!$assetsDir.StartsWith("$tmp\m4-") -or (Split-Path -Leaf $assetsDir) -ne 'Assets' -or
    $assetsDir -match 'm4-(join-review|unity-join|play-build)\\') { throw 'Expected private test project' }
$dir = Join-Path $tmp 'm4-play-rescue'
if ((Get-Item -LiteralPath $dir -ErrorAction SilentlyContinue).LinkType) { throw 'No linked work directory' }
$probe = New-Item -ItemType Directory -Path (Join-Path $dir ('probe-' + [guid]::NewGuid().ToString('N')))
$env:TEMP = $env:TMP = $probe.FullName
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
    Get-Item -LiteralPath "$PSScriptRoot/RescueProbe.cs", "$m4/battle-join/BattlePilot.cs", $source
)
Write-Host "Private saves: $($probe.FullName)"
Add-Type -Path $paths.FullName
$route = (Get-Content -LiteralPath "$m4/journey/report.json" -Raw -Encoding UTF8 | ConvertFrom-Json).runs[0]
if ($route.template -ne 'chase' -or $route.branches -ne 'AAA') { throw 'Review reference route' }
[RescueProbe]::Run($probe.FullName, "$assetsDir/Data/CombatConfig.json", $route.operations)
