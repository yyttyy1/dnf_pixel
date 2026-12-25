#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$dir = Get-Item -LiteralPath $Tree
if ($dir.Parent.FullName -ne $PSScriptRoot -or $dir.Name -notlike 'run-*' -or $dir.LinkType) {
    throw 'Use verify.py to create a trial-gate/run-* tree'
}
$sources = @(
    foreach ($module in 'Combat', 'Input', 'Progression', 'World', 'SoloTrial') {
        Get-ChildItem -LiteralPath (Join-Path $Tree "Assets/Scripts/$module") -File -Filter '*.cs'
    }
    Get-Item -LiteralPath (Join-Path $Tree 'Tests/TrialInputs.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'TrialGateTests.cs')
)
Add-Type -Path $sources.FullName
$opts = [System.Text.Json.JsonSerializerOptions]::new()
$opts.IncludeFields = $true
$json = Get-Content -Raw -Encoding utf8 -LiteralPath (Join-Path $Tree 'Assets/Data/CombatConfig.json')
$data = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $opts)
$regions = Import-Csv -LiteralPath (Join-Path $Tree 'Planning/Region.csv') |
    Select-Object Chapter,AreaId,EntryId,EntryLevel,ExitLevel
$nodes = Import-Csv -LiteralPath (Join-Path $Tree 'Planning/Node.csv') |
    Select-Object NodeId,AreaId,EncounterKind,Next,Side,RewardIds,Name,VisibleReturn,RequiredLevel
$ledger = Import-Csv -LiteralPath (Join-Path $Tree 'Planning/ExperienceLedger.csv') |
    Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$rules = [M4.SoloTrial.TrialRules](Import-Csv -LiteralPath (Join-Path $Tree 'Planning/Trial.csv'))
$cues = [M4.SoloTrial.Cue[]](Import-Csv -LiteralPath (Join-Path $Tree 'Planning/Cue.csv'))
$templates = Import-Csv -LiteralPath (Join-Path $Tree 'Config/Preset.csv')
[TrialGateTests]::Run($data, [DnfPixel.World.RegionLink[]]$regions, [DnfPixel.World.NodeLink[]]$nodes,
    [M4.ClaimPrototype.RewardRow[]]$ledger, $rules, $cues, [DnfPixel.Progression.EquipmentPreset[]]$templates, $Tree)
