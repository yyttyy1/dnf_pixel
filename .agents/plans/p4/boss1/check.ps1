#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = Resolve-Path "$PSScriptRoot/../../../.."
$frozen = Join-Path $root '.agents/tmp/m4-sound-win64/Project/Assets'
$run = Join-Path $root '.agents/tmp/p4-boss1'
$null = New-Item -ItemType Directory -Force -Path $run
$src = Get-Content "$frozen/Scripts/Combat/BattleSimulation.cs" -Encoding utf8 -Raw
$src = $src.Replace('ResetCourt();', 'ResetCourt(); ResetBoss1();')
$src = $src.Replace('if (inCourt) { AdvanceCourt(deltaMs); return; }', 'if (enemyAi) StepBoss1(deltaMs); if (inCourt) { AdvanceCourt(deltaMs); return; }')
$src = $src.Replace('private void BeginRoom()', 'partial void ResetBoss1(); partial void StepBoss1(float ms); private void BeginRoom()')
Set-Content -LiteralPath "$run/BattleSimulation.cs" -Value $src -Encoding utf8
$files = @(
    Get-ChildItem "$frozen/Scripts/Combat/*.cs" -Exclude 'BattleSimulation.cs'
    Get-Item "$frozen/Scripts/World/WorldDefinition.cs"
    Get-Item "$run/BattleSimulation.cs"
    Get-Item "$PSScriptRoot/Runtime/GateBellFight.cs"
    Get-Item "$PSScriptRoot/../../m4/battle-join/BattlePilot.cs"
    Get-Item "$PSScriptRoot/Probe.cs"
)
Add-Type -Path $files.FullName
$opt = [System.Text.Json.JsonSerializerOptions]::new()
$opt.IncludeFields = $true
$json = Get-Content "$frozen/Data/CombatConfig.json" -Raw -Encoding utf8
$conf = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $opt)
[GateBellProbe]::Run($conf)

# Compile the entire frozen game with both hooks. No Editor, build or player launch.
$editor = 'D:/Unity/2022.3.62f3/Editor/Data'
$hud = Get-Content "$frozen/Scripts/Adventure/CampaignHud.cs" -Encoding utf8 -Raw
$hud = $hud.Replace('void FightHud()', 'partial void ShowBoss1(BattleSimulation battle); void FightHud()')
$hud = $hud.Replace('Panel(22,645,1236,60);', 'ShowBoss1(game.Battle); Panel(22,645,1236,60);')
Set-Content -LiteralPath "$run/CampaignHud.cs" -Value $hud -Encoding utf8
$rsp = @(
    '-nologo','-nostdlib','-langversion:9','-target:library','-nowarn:0649',"-out:`"$run/Campaign.dll`""
    "-r:`"$editor/NetStandard/ref/2.1.0/netstandard.dll`""
    Get-ChildItem "$editor/Managed/UnityEngine/UnityEngine*.dll" | ForEach-Object { '-r:"' + $_.FullName + '"' }
    Get-ChildItem "$frozen/Scripts" -Filter '*.cs' -Recurse | Where-Object Name -NotIn @('BattleSimulation.cs', 'CampaignHud.cs') | ForEach-Object { '"' + $_.FullName + '"' }
    Get-ChildItem "$PSScriptRoot/Runtime/*.cs" | ForEach-Object { '"' + $_.FullName + '"' }
    "`"$run/CampaignHud.cs`"", "`"$run/BattleSimulation.cs`""
)
Set-Content -LiteralPath "$run/boss1.rsp" -Value $rsp -Encoding utf8
& "$editor/NetCoreRuntime/dotnet.exe" "$editor/DotNetSdkRoslyn/csc.dll" "@$run/boss1.rsp"
if ($LASTEXITCODE) { throw 'Campaign compilation failed.' }
Write-Output 'PASS Unity Roslyn C# campaign with C1 combat and HUD'
