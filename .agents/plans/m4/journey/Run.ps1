#requires -Version 7.4
$ErrorActionPreference = 'Stop'
$run = Get-Item -LiteralPath $PSScriptRoot
if ($run.Name -notlike 'run-*' -or $run.Parent.Name -ne 'journey' -or $run.LinkType) { throw 'Expected journey/run-*' }
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input', 'SoloTrial') {
        Get-ChildItem -LiteralPath "$PSScriptRoot/Assets/Scripts/$module" -Filter '*.cs' -File
    }
    Get-Item -LiteralPath "$PSScriptRoot/Tests/TrialInputs.cs"
    Get-Item -LiteralPath "$PSScriptRoot/BattlePilot.cs", "$PSScriptRoot/Journey.cs", "$PSScriptRoot/Trace.cs"
)
Add-Type -Path $sources.FullName
$planning = Join-Path $PSScriptRoot 'Planning'
$ledger = Import-Csv -LiteralPath "$planning/ExperienceLedger.csv" | Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$routes = Import-Csv -LiteralPath "$planning/RouteC1.csv"
$regions = Import-Csv -LiteralPath "$planning/Region.csv" | Select-Object Chapter,AreaId,EntryId,EntryLevel,ExitLevel
$nodes = Import-Csv -LiteralPath "$planning/Node.csv" | Select-Object NodeId,AreaId,EncounterKind,Next,Side,RewardIds,Name,VisibleReturn,RequiredLevel
$rules = Import-Csv -LiteralPath "$planning/Trial.csv"
$cues = Import-Csv -LiteralPath "$planning/Cue.csv"
[M4.Journey.Runner]::Run($PSScriptRoot, [M4.ClaimPrototype.RewardRow[]]$ledger,
    [M4.ClaimPrototype.RouteRow[]]$routes, [DnfPixel.World.RegionLink[]]$regions,
    [DnfPixel.World.NodeLink[]]$nodes, [M4.SoloTrial.TrialRules]$rules, [M4.SoloTrial.Cue[]]$cues)
