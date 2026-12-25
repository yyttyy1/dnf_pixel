#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$testRoot = (Resolve-Path -LiteralPath $Tree).Path
if ((Split-Path $testRoot -Parent) -ne $PSScriptRoot -or (Split-Path $testRoot -Leaf) -notlike 'run-*') {
    throw 'Expected a private run under battle-join.'
}
$files = @(
    Get-ChildItem -LiteralPath "$testRoot/Assets/Scripts" -Recurse -File -Filter '*.cs'
    Get-Item -LiteralPath "$PSScriptRoot/BattlePilot.cs", "$PSScriptRoot/JoinTests.cs"
    Get-Item -LiteralPath "$PSScriptRoot/../combat-input/InputReplay.cs", "$PSScriptRoot/../enemy-turns/EnemyTurnsTests.cs", "$PSScriptRoot/../skill-combined/CombinedTests.cs"
    Get-Item -LiteralPath "$PSScriptRoot/../../../../Tools/Tests/CombatCoreTests.cs", "$PSScriptRoot/../combat-c3/RiftChecks.cs", "$testRoot/MineTests.cs", "$testRoot/CourtTests.cs"
)
Add-Type -Path $files.FullName -CompilerOptions '/define:FIXED,M4'
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$raw = Get-Content -Raw -Encoding utf8 -LiteralPath "$testRoot/Assets/Data/CombatConfig.json"
$cfg = [System.Text.Json.JsonSerializer]::Deserialize($raw, [DnfPixel.Combat.CombatConfig], $options)
[CombatCoreTests]::Run($cfg)
[EnemyTurnsTests]::Run($cfg)
Write-Output 'PASS CombatCoreTests + EnemyTurnsTests'
[InputReplay]::Run($cfg)
[MineTests]::Run($cfg, "$PSScriptRoot/../combat-c2")
[RiftChecks]::Run($cfg, [int[]](Get-Content -Raw -LiteralPath "$testRoot/entry.json" | ConvertFrom-Json))
[CourtTests]::Run($cfg)
$required = Import-Csv -Encoding utf8 -LiteralPath "$testRoot/Planning/ExperienceLedger.csv" | Where-Object Required -eq '1'
$plan = Import-Csv -Encoding utf8 -LiteralPath "$testRoot/Planning/SkillPlan.csv"
[CombinedTests]::Run($cfg, "$testRoot/test-skills.json", [string[]]$required.RewardId, [int[]]$required.XP,
    [string[]]$plan.SkillId, [string[]]$plan.NoHiddenRewardId)
$regions = Import-Csv -Encoding utf8 -LiteralPath "$testRoot/Planning/Region.csv" | Select-Object Chapter, AreaId, EntryId, EntryLevel, ExitLevel
$nodes = Import-Csv -Encoding utf8 -LiteralPath "$testRoot/Planning/Node.csv" |
    Select-Object NodeId, AreaId, Name, EncounterKind, RequiredLevel, Next, Side, RewardIds, VisibleReturn
$ledger = Import-Csv -Encoding utf8 -LiteralPath "$testRoot/Planning/ExperienceLedger.csv" | Select-Object RewardId, Trigger
[JoinTests]::Run($cfg, [DnfPixel.World.RegionLink[]]$regions, [DnfPixel.World.NodeLink[]]$nodes, [DnfPixel.World.RewardLink[]]$ledger, $testRoot)
