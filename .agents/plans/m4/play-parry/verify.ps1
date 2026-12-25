#requires -Version 7.4
param([ValidatePattern('^m4-[A-Za-z0-9_-]+$')][string]$BuildName = 'm4-join-review')
$ErrorActionPreference = 'Stop'
$m4 = Split-Path -Parent $PSScriptRoot
$tmp = Get-Item -LiteralPath "$PSScriptRoot/../../../tmp"
$build = Get-Item -LiteralPath (Join-Path $tmp.FullName $BuildName)
if ($tmp.LinkType -or $build.LinkType -or $build.Parent.FullName -ne $tmp.FullName) { throw 'Expected isolated build under .agents/tmp' }
$assets = Join-Path $build.FullName 'Project/Assets'
$json = "$assets/Data/CombatConfig.json"
$routePath = "$m4/journey/report.json"
$route = (Get-Content -LiteralPath $routePath -Raw -Encoding utf8 | ConvertFrom-Json).runs[0]
if ($route.template -ne 'chase' -or $route.branches -ne 'AAA' -or $route.checkpoints.Count -ne 36) { throw 'Check reference route' }
$sources = @(
    foreach ($module in 'Combat','Progression','World','SoloTrial','Input') {
        Get-ChildItem -LiteralPath "$assets/Scripts/$module" -File -Filter '*.cs' |
            Where-Object Name -NotIn 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs'
    }
    foreach ($script in 'Campaign','CampaignControls','CampaignTables') {
        Get-Item -LiteralPath "$assets/Scripts/Adventure/$script.cs"
    }
    Get-Item -LiteralPath "$PSScriptRoot/ParryProbe.cs", "$m4/battle-join/BattlePilot.cs"
)
$out = Join-Path $tmp.FullName 'm4-play-parry'
if (!(Test-Path -LiteralPath $out)) { $null = New-Item -ItemType Directory -Path $out }
if ((Get-Item -LiteralPath $out).LinkType) { throw 'Expected private output directory' }
$run = New-Item -ItemType Directory -Path (Join-Path $out ([guid]::NewGuid().ToString('N')))
Write-Host "Isolated probe: $($run.FullName)"
$env:TEMP = $env:TMP = $run.FullName
$files = $sources.FullName + @($json, $routePath, $PSCommandPath)
Get-FileHash -LiteralPath $files | ForEach-Object { "$($_.Hash)  $($_.Path)" } |
    Set-Content -LiteralPath "$run/sources.sha256" -Encoding utf8
Add-Type -Path $sources.FullName
$report = [ParryProbe]::Run($run.FullName, $json, $route.operations, $route.checkpoints.level)
Set-Content -LiteralPath "$run/report.json" -Value $report -Encoding utf8
Write-Output $report
