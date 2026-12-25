#requires -Version 7.4
param([Parameter(Mandatory)][string]$Work)
$ErrorActionPreference = 'Stop'
$m4 = Split-Path $PSScriptRoot -Parent
$base = Get-Item -LiteralPath "$PSScriptRoot/../../../tmp/m4-play-craft"
$run = Get-Item -LiteralPath $Work
if ($base.LinkType -or $run.LinkType -or $run.Parent.FullName -ne $base.FullName -or $run.Name -notlike 'run-*') {
    throw 'Require isolated m4-play-craft run directory'
}
$probe = New-Item -ItemType Directory -Path (Join-Path $run.FullName ('probe-' + [guid]::NewGuid().ToString('N')))
$env:TEMP = $env:TMP = $probe.FullName
$assets = Join-Path $run.FullName 'Project/Assets'
$adapter = Get-Content -Raw -Encoding utf8 -LiteralPath "$m4/unity-join/Probe.cs"
$source = Join-Path $probe.FullName 'CraftGuide.cs'
$partial = Get-Content -Raw -Encoding utf8 -LiteralPath "$PSScriptRoot/CraftGuide.part"
Set-Content -LiteralPath $source -Encoding utf8 -Value ($adapter.Substring(0,$adapter.IndexOf('public static class CampaignProbe')) + $partial)
$paths = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($script in 'Campaign','CampaignTables') {
        Get-Item -LiteralPath "$assets/Scripts/Adventure/$script.cs"
    }
    Get-Item -LiteralPath $source, "$PSScriptRoot/CraftProbe.cs"
)
Add-Type -Path $paths.FullName -CompilerOptions '/nowarn:0649'
[DnfPixel.Adventure.M4Game]::Probe($probe.FullName, "$assets/Data/CombatConfig.json")
