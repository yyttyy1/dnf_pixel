#requires -Version 7.1
param([string]$UnityData = 'D:/Unity/2022.3.62f3/Editor/Data')
$ErrorActionPreference = 'Stop'
$agentRoot = (Resolve-Path "$PSScriptRoot/../../../..").Path
$base = "$agentRoot/tmp/m4-sound-win64/Project/Assets"
$m4 = "$agentRoot/plans/m4"
$tmp = New-Item -ItemType Directory -Force -Path "$agentRoot/tmp/p4-boss4/compile"
$hud = Get-Content "$base/Scripts/Adventure/CampaignHud.cs" -Raw -Encoding UTF8
$hud.Replace('Panel(22,645,1236,60);','ShowBoss4(game.Battle); Panel(22,645,1236,60);') | Set-Content "$tmp/CampaignHud.cs" -Encoding UTF8
$replace = Get-ChildItem "$PSScriptRoot/../Replace" -Filter '*.cs' -Recurse
$references = @(
    '-nologo','-nostdlib','-langversion:9','-target:library','-nowarn:0649',"-out:`"$tmp/Campaign.dll`""
    "-r:`"$UnityData/NetStandard/ref/2.1.0/netstandard.dll`""
    Get-ChildItem "$UnityData/Managed/UnityEngine/UnityEngine*.dll" | ForEach-Object { '-r:"' + $_.FullName + '"' }
    Get-ChildItem "$base/Scripts" -Filter '*.cs' -Recurse | Where-Object { $_.Name -notin $replace.Name -and $_.Name -ne 'CampaignHud.cs' } | ForEach-Object { '"'+$_.FullName+'"' }
    $replace | ForEach-Object { '"'+$_.FullName+'"' }
    "`"$PSScriptRoot/../Runtime/KeeperHud.cs`""
    "`"$tmp/CampaignHud.cs`""
)
Set-Content "$tmp/build.rsp" -Value $references -Encoding UTF8
& "$UnityData/NetCoreRuntime/dotnet.exe" "$UnityData/DotNetSdkRoslyn/csc.dll" "@$tmp/build.rsp"
if ($LASTEXITCODE) { throw 'Compilation failed' }
Write-Output 'PASS Unity Roslyn: M4 + KeeperHud + CourtCues + CourtEncounter'
# Compile the actual game-space projection for the pixel checks.
$view = Get-Content "$base/Scripts/Adventure/CombatSliceView.cs" -Raw -Encoding UTF8
$position = [regex]::Match($view,'public static Vector3 Position\([^;]+;').Value
$ppu = [regex]::Match($view,'private const int PixelsPerUnit[^;]+;').Value
"using UnityEngine; using DnfPixel.Combat; namespace DnfPixel.Adventure { class CombatSliceView { $ppu $position } }" | Set-Content "$tmp/Position.cs" -Encoding UTF8
$cs = @(
    Get-ChildItem "$base/Scripts/Combat" -Filter '*.cs' -File | Where-Object Name -ne 'CourtEncounter.cs'
    Get-Item "$base/Scripts/World/WorldDefinition.cs"
    $replace
    Get-Item "$m4/battle-join/BattlePilot.cs", "$m4/play-court-cues/RenderProbe.cs", "$tmp/Position.cs", "$PSScriptRoot/KeeperTests.cs"
)
Add-Type -Path $cs.FullName
$opts = [System.Text.Json.JsonSerializerOptions]::new()
$opts.IncludeFields = $true
$json = Get-Content "$base/Data/CombatConfig.json" -Raw -Encoding UTF8
$cfg = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $opts)
[KeeperTests]::Run($cfg)
