#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../../../..").Path
$files = @(
    Get-ChildItem "$root/Assets/Scripts/Combat/*.cs" -File
    Get-Item "$root/Assets/Scripts/World/WorldDefinition.cs"
    Get-Item "$PSScriptRoot/../event-bridge/EventBridge.cs"
    Get-Item "$PSScriptRoot/../cost-adapter/CostAdapter.cs"
    Get-Item "$PSScriptRoot/InputBranches.cs"
)
Add-Type -Path $files.FullName
$codec = [System.Text.Json.JsonSerializerOptions]::new()
$codec.IncludeFields = $true
$json = [System.Text.Json.JsonSerializer]
$suite = $json::Deserialize([Console]::In.ReadToEnd(), [CandidateReplay.InputSuite], $codec)
$snapshot = $json::Serialize($suite, [CandidateReplay.InputSuite], $codec)
$results = $suite.Run()
if ($snapshot -cne $json::Serialize($suite, [CandidateReplay.InputSuite], $codec)) {
    throw 'Replay changed upstream definitions or input scripts'
}
[Console]::Write($json::Serialize($results, $results.GetType(), $codec))
