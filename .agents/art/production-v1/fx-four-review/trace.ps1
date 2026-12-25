#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$sources = @('Assets/Scripts/Combat/CombatConfig.cs', 'Assets/Scripts/Combat/SkillTimeline.cs', 'Assets/Scripts/World/WorldDefinition.cs')
Add-Type -Path (@($sources | ForEach-Object { Join-Path $repo $_ }) + @((Join-Path $PSScriptRoot 'Trace.cs')))
$json = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $repo '.agents/plans/m4/data-bridge/candidate/Assets/Data/CombatConfig.json')
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[FxTrace]::Run($config)
