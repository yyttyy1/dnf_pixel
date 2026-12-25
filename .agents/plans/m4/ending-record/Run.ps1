#requires -Version 7.1
param([Parameter(Mandatory)][string]$Tree)
$ErrorActionPreference = 'Stop'
$dir = Get-Item -LiteralPath $Tree
if ($dir.Parent.FullName -ne $PSScriptRoot -or $dir.Name -notlike 'run-*' -or $dir.LinkType) {
    throw 'Use verify.py to create a private ending-record/run-* tree'
}
$sources = @(
    foreach ($module in 'Combat', 'Input', 'Progression', 'World', 'SoloTrial') {
        Get-ChildItem -LiteralPath (Join-Path $Tree "Assets/Scripts/$module") -File -Filter '*.cs'
    }
    Get-Item -LiteralPath "$Tree/Tests/TrialInputs.cs", "$PSScriptRoot/EndingTests.cs"
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -Raw -Encoding utf8 -LiteralPath "$Tree/Assets/Data/CombatConfig.json"
$data = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$regions = Import-Csv -LiteralPath "$Tree/Planning/Region.csv" | Select-Object Chapter,AreaId,EntryId,EntryLevel,ExitLevel
$nodes = Import-Csv -LiteralPath "$Tree/Planning/Node.csv" | Select-Object NodeId,AreaId,EncounterKind,Next,Side,RewardIds,Name,VisibleReturn,RequiredLevel
$ledger = Import-Csv -LiteralPath "$Tree/Planning/ExperienceLedger.csv" | Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$rules = Import-Csv -LiteralPath "$Tree/Planning/Trial.csv"
$cues = Import-Csv -LiteralPath "$Tree/Planning/Cue.csv"
[EndingTests]::Run($Tree, $data, [DnfPixel.World.RegionLink[]]$regions, [DnfPixel.World.NodeLink[]]$nodes,
    [M4.ClaimPrototype.RewardRow[]]$ledger, [M4.SoloTrial.TrialRules]$rules, [M4.SoloTrial.Cue[]]$cues)
