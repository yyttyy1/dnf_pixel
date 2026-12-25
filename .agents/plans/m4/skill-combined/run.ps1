#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$sources = @(
    Get-ChildItem -Path "$PSScriptRoot/Assets/Scripts/*/*.cs" -File
    Get-Item -LiteralPath "$PSScriptRoot/CombinedTests.cs"
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath "$PSScriptRoot/Assets/Data/CombatConfig.json" -Raw -Encoding utf8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$mandatory = Import-Csv -LiteralPath "$PSScriptRoot/Planning/ExperienceLedger.csv" | Where-Object Required -eq '1'
$plan = Import-Csv -LiteralPath "$PSScriptRoot/Planning/SkillPlan.csv"
[CombinedTests]::Run($config, "$PSScriptRoot/save.json", [string[]]$mandatory.RewardId, [int[]]$mandatory.XP,
    [string[]]$plan.SkillId, [string[]]$plan.NoHiddenRewardId)
