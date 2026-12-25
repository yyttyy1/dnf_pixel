#requires -Version 7.1
param([ValidateSet('original','fixed','stack')][string]$Mode)
$ErrorActionPreference = 'Stop'
$root = (Get-Location).Path
if ((Split-Path $root -Parent) -ne $PSScriptRoot -or (Split-Path $root -Leaf) -notlike 'run-*') {
    throw 'Use verify.py to prepare a disposable tree.'
}
$symbols = @{ original = 'ORIGINAL'; fixed = 'FIXED'; stack = 'FIXED,M4' }
$src = Get-ChildItem -LiteralPath $root -File -Recurse -Filter '*.cs'
Add-Type -Path $src.FullName -CompilerOptions "/define:$($symbols[$Mode])"
$json = Get-Content -Raw -Encoding utf8 -LiteralPath 'Assets/Data/CombatConfig.json'
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[InputReplay]::Run($config)
if ($Mode -eq 'fixed') {
    [CombatCoreTests]::Run($config)
    [InputMappingTests]::Run($config)
    Write-Output 'PASS CombatCoreTests + InputMappingTests'
}
if ($Mode -eq 'stack') {
    $mandatory = Import-Csv 'Planning/ExperienceLedger.csv' | Where-Object Required -eq '1'
    $plan = Import-Csv 'Planning/SkillPlan.csv'
    [CombinedTests]::Run($config, "$root/save.json", [string[]]$mandatory.RewardId, [int[]]$mandatory.XP,
        [string[]]$plan.SkillId, [string[]]$plan.NoHiddenRewardId)
    $m4 = Split-Path $PSScriptRoot -Parent
    $regions = Import-Csv "$m4/regions/regions.csv" | Select-Object Chapter, AreaId, EntryId, EntryLevel, ExitLevel
    $nodes = Import-Csv "$m4/regions/nodes.csv" |
        Select-Object NodeId, AreaId, EncounterKind, Next, Side, RewardIds, Name, VisibleReturn, RequiredLevel
    $ledger = Import-Csv "$m4/chapter-encounters/chapter1-experience-ledger.csv", "$m4/regions/experience-ledger.csv" |
        Select-Object RewardId, Trigger
    [ChapterRouteTests]::Run($config, [DnfPixel.World.RegionLink[]]$regions,
        [DnfPixel.World.NodeLink[]]$nodes, [DnfPixel.World.RewardLink[]]$ledger, $root)
}
