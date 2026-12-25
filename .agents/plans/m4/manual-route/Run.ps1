#requires -Version 7.4
param(
    [Parameter(Mandatory)][string]$Tree,
    [Parameter(Mandatory)][ValidateSet('1', '2', '3', 'probe')][string]$Slot
)
$ErrorActionPreference = 'Stop'
$run = Get-Item -LiteralPath $Tree
if ($run.Parent.FullName -ne $PSScriptRoot -or $run.Name -notlike 'run-*' -or $run.LinkType) {
    throw 'Expected manual-route/run-*'
}
$saveDir = if ($Slot -eq 'probe') { $run.FullName } else { Join-Path $PSScriptRoot 'slots' }
$save = Join-Path $saveDir "$Slot.json"
foreach ($file in $saveDir, $save, "$save.bak", "$save.tmp", "$save.writer") {
    if ((Get-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue).LinkType) { throw '档位不接受文件或目录链接。' }
}
$sources = @(
    foreach ($module in 'Combat', 'Progression', 'World', 'Input', 'SoloTrial') {
        Get-ChildItem -LiteralPath "$Tree/Assets/Scripts/$module" -File -Filter '*.cs'
    }
    Get-Item -LiteralPath "$PSScriptRoot/Town.cs", "$PSScriptRoot/Workshop.cs", "$PSScriptRoot/Battle.cs", "$PSScriptRoot/Controls.cs"
)
Add-Type -Path $sources.FullName
$planning = Join-Path $Tree 'Planning'
$ledger = Import-Csv -LiteralPath "$planning/ExperienceLedger.csv" | Select-Object RewardId,Trigger,Kind,XP,Required,RepeatPolicy
$routes = Import-Csv -LiteralPath "$planning/RouteC1.csv"
$regions = Import-Csv -LiteralPath "$planning/Region.csv" | Select-Object Chapter,AreaId,EntryId,EntryLevel,ExitLevel
$map = Import-Csv -LiteralPath "$planning/Node.csv"
$nodes = $map | Select-Object NodeId,AreaId,EncounterKind,Next,Side,RewardIds,Name,VisibleReturn,RequiredLevel
$rules = Import-Csv -LiteralPath "$planning/Trial.csv"
$cues = Import-Csv -LiteralPath "$planning/Cue.csv"
[M4.ManualRoute.Town]::Play($save, "$Tree/Assets/Data/CombatConfig.json", [M4.ClaimPrototype.RewardRow[]]$ledger,
    [M4.ClaimPrototype.RouteRow[]]$routes, [DnfPixel.World.RegionLink[]]$regions, [DnfPixel.World.NodeLink[]]$nodes,
    [string[]]$map.PlayerSolutions, [M4.SoloTrial.TrialRules]$rules, [M4.SoloTrial.Cue[]]$cues)
