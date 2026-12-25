#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../../../..").Path
$sources = @(
    Get-ChildItem "$root/Assets/Scripts/Combat/*.cs" -File
    Get-Item "$root/Assets/Scripts/World/WorldDefinition.cs"
    Get-Item "$PSScriptRoot/../event-bridge/EventBridge.cs"
    Get-Item "$PSScriptRoot/CostAdapter.cs"
    Get-Item "$PSScriptRoot/Fixture.cs"
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$type = [CandidateReplay.CostAdapter+Entry[]]
$rows = [System.Text.Json.JsonSerializer]::Deserialize([Console]::In.ReadToEnd(), $type, $options)
$before = [System.Text.Json.JsonSerializer]::Serialize($rows, $type, $options)
$result = [CandidateReplay.Fixture]::Run($rows, 25, 8) # TEST ONLY: isolated probe control
if ($before -cne [System.Text.Json.JsonSerializer]::Serialize($rows, $type, $options)) {
    throw 'Input definition mutated by replay'
}
ConvertTo-Json -InputObject $result -Compress -Depth 8
