#requires -Version 7.2
$ErrorActionPreference = 'Stop'
$basePath = (Resolve-Path "$PSScriptRoot/../../..").Path
$p4 = "$basePath/plans/p4"
$asset = "$basePath/tmp/m4-sound-win64/Project/Assets"
$capture = New-Item -ItemType Directory -Force -Path "$basePath/tmp/p4-artqa"
$hook = Get-Content "$asset/Scripts/Combat/BattleSimulation.cs" -Encoding utf8 -Raw
$hook = $hook.Replace('ResetCourt();','ResetCourt(); ResetBoss1();').Replace('if (inCourt) { AdvanceCourt(deltaMs); return; }','if (enemyAi) StepBoss1(deltaMs); if (inCourt) { AdvanceCourt(deltaMs); return; }')
if (!$hook.Contains('StepBoss1(') -or !$hook.Contains('ResetBoss1(')) { throw 'BattleSimulation hook missing' }
$hook | Set-Content "$capture/Simulation.cs" -Encoding utf8
$files = @(
    Get-ChildItem "$asset/Scripts/Combat/*.cs" -Exclude 'BattleSimulation.cs','MineEncounter.cs','RiftBattle.cs','CourtEncounter.cs'
    Get-Item "$asset/Scripts/World/WorldDefinition.cs"
    Get-Item "$capture/Simulation.cs","$PSScriptRoot/Snapshot.cs"
    Get-Item "$p4/hero/Runtime/BattleHeroPose.cs","$p4/monsters/Runtime/EnemyPose.cs"
    Get-Item "$p4/boss1/Runtime/GateBellFight.cs","$p4/boss2/Replace/Combat/MineEncounter.cs","$p4/boss3/Replace/Combat/RiftBattle.cs","$p4/boss4/Replace/Combat/CourtEncounter.cs"
)
Add-Type -Path $files.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$data = Get-Content "$asset/Data/CombatConfig.json" -Encoding utf8 -Raw
$config = [System.Text.Json.JsonSerializer]::Deserialize($data,[DnfPixel.Combat.CombatConfig],$options)
[SceneProbe]::Run($config, "$capture/frames.jsonl")
python -B -X utf8 "$PSScriptRoot/check.py" --replay
if ($LASTEXITCODE) { throw 'Image validation failed' }
