#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../../../..").Path
$sources = @(
    Get-ChildItem "$root/Assets/Scripts/Combat/*.cs" -File
    Get-Item "$root/Assets/Scripts/World/WorldDefinition.cs"
    Get-Item "$PSScriptRoot/EventBridge.cs"
    Get-Item "$PSScriptRoot/Replay.cs"
)
Add-Type -Path $sources.FullName
$opts = [System.Text.Json.JsonSerializerOptions]::new()
$opts.IncludeFields = $true
$configs = [System.Text.Json.JsonSerializer]::Deserialize([Console]::In.ReadToEnd(), [DnfPixel.Combat.CombatConfig[]], $opts)
$result = @(foreach ($config in $configs) { [CandidateReplay.Replay]::Run($config) })
ConvertTo-Json -InputObject $result -Compress -Depth 12
