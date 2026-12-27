#requires -Version 7.1
param([string]$UnityData = 'D:/Unity/2022.3.62f3/Editor/Data')
$ErrorActionPreference='Stop'
$agent = Resolve-Path "$PSScriptRoot/../../.."
$base = "$agent/tmp/m4-sound-win64/Project/Assets"
$test = New-Item -ItemType Directory -Force -Path "$agent/tmp/p4-report"
$files = @(
    Get-ChildItem "$base/Scripts/Combat/*.cs"
    Get-Item "$base/Scripts/World/WorldDefinition.cs"
    Get-Item "$PSScriptRoot/../../m4/battle-join/BattlePilot.cs"
    Get-Item "$PSScriptRoot/Runtime/BattleReport.cs"
    Get-Item "$PSScriptRoot/TestReport.cs"
)
Add-Type -Path $files.FullName
$opt=[System.Text.Json.JsonSerializerOptions]::new()
$opt.IncludeFields=$true
$config=[System.Text.Json.JsonSerializer]::Deserialize((Get-Content "$base/Data/CombatConfig.json" -Raw -Encoding utf8),[DnfPixel.Combat.CombatConfig],$opt)
[TestReport]::Check($config)
$main = Get-Content "$base/Scripts/Adventure/M4Game.cs" -Encoding UTF8 -Raw
$main.Replace('game.AudioCue = sounds.Queue;', 'game.AudioCue = sounds.Queue; game.Signal += ObserveReport;').Replace('SyncSound();','TickReport(Time.unscaledDeltaTime); SyncSound();') | Set-Content "$test/M4Game.cs" -Encoding UTF8
$hud = Get-Content "$base/Scripts/Adventure/CampaignHud.cs" -Encoding UTF8 -Raw
$hud.Replace('Panel(22,645,1236,60);','DrawReport(); Panel(22,645,1236,60);').Replace('Panel(302,165,676,310);','DrawReport(); Panel(302,165,676,310);') | Set-Content "$test/CampaignHud.cs" -Encoding UTF8
$rsp=@(
    '-nologo','-nostdlib','-langversion:9','-target:library','-nowarn:0649',"-out:`"$test/WithReport.dll`""
    "-r:`"$UnityData/NetStandard/ref/2.1.0/netstandard.dll`""
    Get-ChildItem "$UnityData/Managed/UnityEngine/UnityEngine*.dll" | ForEach-Object { '-r:"' + $_.FullName + '"' }
    Get-ChildItem "$base/Scripts" -Filter '*.cs' -Recurse | Where-Object Name -notin @('M4Game.cs','CampaignHud.cs') | ForEach-Object { '"'+$_.FullName+'"' }
    Get-ChildItem "$PSScriptRoot/Runtime/*.cs" | ForEach-Object { '"'+$_.FullName+'"' }
    "`"$test/M4Game.cs`"", "`"$test/CampaignHud.cs`""
)
Set-Content "$test/report.rsp" -Encoding UTF8 -Value $rsp
& "$UnityData/NetCoreRuntime/dotnet.exe" "$UnityData/DotNetSdkRoslyn/csc.dll" "@$test/report.rsp"
if ($LASTEXITCODE) {throw 'Compile failed'}
Write-Output 'PASS Unity 2022.3 M4 with Report hooks'
