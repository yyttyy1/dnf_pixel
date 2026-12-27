#requires -Version 7.4
[CmdletBinding()]
param([switch]$Integrated)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../../../..").Path
$p4 = Split-Path $PSScriptRoot -Parent
$m4 = (Resolve-Path "$p4/../m4").Path
$assets = "$root/.agents/tmp/m4-sound-win64/Project/Assets"
$out = (New-Item -ItemType Directory -Path "$root/.agents/tmp/p4-routeqa/run-$([guid]::NewGuid().ToString('N'))").FullName
Write-Output "Working directory: $out"
function InsertOne([string]$src,[string]$anchor,[string]$substitute) {
    if ($src.IndexOf($anchor) -lt 0 -or $src.IndexOf($anchor) -ne $src.LastIndexOf($anchor)) { throw "Unexpected source anchor $anchor" }
    $src.Replace($anchor,$substitute)
}
function ReadCode([string]$path) { Get-Content -Raw -LiteralPath $path -Encoding UTF8 }
$scripts = "$assets/Scripts"
$config = "$assets/Data/CombatConfig.json"
if ($Integrated) {
    $scripts = "$root/Assets/Campaign/Runtime"
    $config = "$root/Assets/Data/Campaign.json"
    $game = ReadCode "$scripts/Combat/BattleSimulation.cs"
    if ($game -notmatch '(?m)^\s*ResetBoss1\(\);' -or $game -notmatch 'StepBoss1\(deltaMs\)') { throw 'C1 hooks missing' }
}
$trial = ReadCode "$m4/solo-trial/TrialChecks.cs"
$i = $trial.IndexOf('        static CombatCommand X()')
$j = $trial.IndexOf('        static string Replay(',$i)
$body = InsertOne (ReadCode "$m4/trial-gate/TrialInputs.cs.in") '// INPUTS' $trial.Substring($i,$j-$i)
Set-Content -LiteralPath "$out/TrialInputs.cs" -Value $body -Encoding utf8
$body = InsertOne (ReadCode "$m4/play-rescue/RescueProbe.cs") 'public sealed class RescueProbe' 'public sealed partial class RescueProbe'
$body = InsertOne $body 'var c = BattlePilot.Next(g.Battle, t);' 'Sample(g.Battle); var c = BattlePilot.Next(g.Battle, t);'
$probe = "$m4/unity-join/Probe.cs"
$routeProbe = "$m4/play-routes/RouteProbe.cs"
if ($Integrated) {
    # Q is the default updraft key. Use an unbound key for the independent remap fixtures.
    $body = $body -creplace '\bQ\b','V'
    foreach ($fixture in $probe,$routeProbe) {
        $source = (ReadCode $fixture) -creplace '\bQ\b','V'
        Set-Content -LiteralPath (Join-Path $out (Split-Path $fixture -Leaf)) -Value $source -Encoding utf8
    }
    $probe = "$out/Probe.cs"
    $routeProbe = "$out/RouteProbe.cs"
}
Set-Content -LiteralPath "$out/RescueProbe.cs" -Value $body -Encoding utf8
$overrides = @{}
if (!$Integrated) {
    $body = ReadCode "$scripts/Combat/BattleSimulation.cs"
    $body = InsertOne $body 'private void BeginRoom()' 'partial void ResetBoss1(); partial void StepBoss1(float ms); private void BeginRoom()'
    $body = InsertOne $body 'ResetCourt();' 'ResetCourt(); ResetBoss1();'
    $body = InsertOne $body 'if (inCourt) { AdvanceCourt(deltaMs); return; }' 'if (enemyAi) StepBoss1(deltaMs); if (inCourt) { AdvanceCourt(deltaMs); return; }'
    Set-Content -LiteralPath "$out/BattleSimulation.cs" -Value $body -Encoding utf8
    $overrides['BattleSimulation.cs'] = "$out/BattleSimulation.cs"
    $overrides['MineEncounter.cs'] = "$p4/boss2/Replace/Combat/MineEncounter.cs"
    $overrides['RiftBattle.cs'] = "$p4/boss3/Replace/Combat/RiftBattle.cs"
    $overrides['CourtEncounter.cs'] = "$p4/boss4/Replace/Combat/CourtEncounter.cs"
}
$files = @(
    foreach ($part in 'Combat','Progression','World','SoloTrial','Input') {
        foreach ($f in Get-ChildItem -LiteralPath "$scripts/$part" -File -Filter '*.cs') {
            if ($f.Name -in 'UnityKeyboardAdapter.cs','KeyBindingOverlay.cs','MenuKeys.cs') { continue }
            if ($overrides.ContainsKey($f.Name)) {Get-Item -LiteralPath $overrides[$f.Name]} else {$f}
        }
    }
    foreach ($name in 'Campaign','CampaignTables','CampaignControls','CampaignTown','WorldDriver','TownMotion','TownWalkV02','CampaignSignals','CampaignPreferences','SettingsSession','CampaignMixer','SoundBank') {
        Get-Item -LiteralPath "$scripts/Adventure/$name.cs"
    }
    if ($Integrated) {
        $gate = @(Get-ChildItem -LiteralPath $scripts -Recurse -Filter 'GateBellFight.cs')
        if ($gate.Count -ne 1) {throw 'Missing or ambiguous gate fight source'}
        $gate | Where-Object {$_.Directory.Name -ne 'Combat'}
    } else {Get-Item -LiteralPath "$p4/boss1/Runtime/GateBellFight.cs"}
    Get-Item -LiteralPath "$m4/battle-join/BattlePilot.cs",$probe,$routeProbe,"$out/TrialInputs.cs","$out/RescueProbe.cs","$PSScriptRoot/Matrix.cs"
)
Get-FileHash -LiteralPath ($files.FullName + @($config)) | Select-Object Path,Hash | ConvertTo-Json | Set-Content -LiteralPath "$out/inputs.json" -Encoding UTF8
Add-Type -Path $files.FullName -CompilerOptions '/nowarn:0649,0414'
$routes = ((ReadCode "$m4/journey/report.json") | ConvertFrom-Json).runs
$route = $routes[0]
if ($routes.Count -ne 3) {throw 'Missing builds'}
if ($route.template -ne 'chase' -or $route.branches -ne 'AAA' -or $route.checkpoints.Count -ne 36) {throw 'Unexpected chase route'}
foreach ($test in 'campaign','routes','rescue','matrix') {
    $folder = (New-Item -ItemType Directory -Path "$out/$test").FullName
    switch ($test) {
        'campaign' { [CampaignProbe]::Run($folder,$config,$route.operations,$route.checkpoints.level) }
        'routes' { [RouteProbe]::Run($folder,$config) }
        'rescue' { [RescueProbe]::Run($folder,$config,$route.operations) }
        'matrix' {
            Set-Content -LiteralPath "$folder/results.csv" -Encoding utf8 -Value 'template,preset,way,forks,seed,rooms,grants,c2Ticks,c3Ticks,c4Ticks,trialTicks,state'
            Set-Content -LiteralPath "$folder/visibility.csv" -Encoding utf8 -Value 'template,way,forks,chapter,combatTicks,phase2AliveTicks,mechanicVisibleTicks,warningOnsets,attacksStarted'
            foreach ($build in ($routes | Sort-Object template -Descending)) {
                [RescueProbe]::Matrix($folder,$config,$build.operations,$build.checkpoints.level,$build.template,$build.preset)
            }
        }
    }
}
if ($Integrated) { 'PASS integrated rules' }
else { 'PASS candidate rules: B + C1..C4' }
