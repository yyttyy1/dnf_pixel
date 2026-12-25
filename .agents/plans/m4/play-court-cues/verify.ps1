#requires -Version 7.1
param([Parameter(Mandatory)][string]$Run)
$ErrorActionPreference = 'Stop'
$scripts = Join-Path $Run 'Project/Assets/Scripts'
$inputs = @(
    Get-ChildItem (Join-Path $scripts 'Combat/*.cs') -File
    Get-Item (Join-Path $scripts 'World/WorldDefinition.cs')
    Get-Item (Join-Path $scripts 'Adventure/CourtCues.cs')
    Get-Item (Join-Path $Run 'Position.cs'), (Join-Path $Run 'CourtTests.cs')
    Get-Item (Join-Path $PSScriptRoot 'RenderProbe.cs'), (Join-Path $PSScriptRoot 'CueTests.cs')
)
Add-Type -Path $inputs.FullName
$opts = [System.Text.Json.JsonSerializerOptions]::new()
$opts.IncludeFields = $true
$json = Get-Content (Join-Path $Run 'CombatConfig.json') -Raw -Encoding UTF8
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $opts)
[CourtTests]::Run($config)
[CueTests]::Run($config)
