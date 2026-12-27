#requires -Version 7.1
param([string]$UnityData='D:/Unity/2022.3.62f3/Editor/Data')
$ErrorActionPreference = 'Stop'
$agentRoot = (Resolve-Path "$PSScriptRoot/../../../..").Path
$baseline = "$agentRoot/tmp/m4-sound-win64/Project/Assets/Scripts"
$test = New-Item -ItemType Directory -Force -Path "$agentRoot/tmp/p4-boss2/compile"
$hud = Get-Content -LiteralPath "$baseline/Adventure/CampaignHud.cs" -Raw -Encoding UTF8
$hud.Replace('Panel(22,645,1236,60);','ShowBoss2(game.Battle); Panel(22,645,1236,60);') | Set-Content -LiteralPath "$test/CampaignHud.cs" -Encoding UTF8
$replacements = Get-ChildItem "$PSScriptRoot/../Replace" -Filter '*.cs' -Recurse
$argsList = @(
    '-nologo','-nostdlib','-langversion:9','-target:library','-nowarn:0649',"-out:`"$test/Campaign.dll`""
    "-r:`"$UnityData/NetStandard/ref/2.1.0/netstandard.dll`""
    Get-ChildItem "$UnityData/Managed/UnityEngine/UnityEngine*.dll" | ForEach-Object { '-r:"' + $_.FullName + '"' }
    Get-ChildItem $baseline -Filter '*.cs' -Recurse | Where-Object { $_.Name -notin $replacements.Name -and $_.Name -ne 'CampaignHud.cs' } | ForEach-Object { '"'+$_.FullName+'"' }
    $replacements | ForEach-Object { '"'+$_.FullName+'"' }
    "`"$PSScriptRoot/../Runtime/ForemanHud.cs`""
    "`"$test/CampaignHud.cs`""
)
Set-Content -LiteralPath "$test/build.rsp" -Value $argsList -Encoding UTF8
& "$UnityData/NetCoreRuntime/dotnet.exe" "$UnityData/DotNetSdkRoslyn/csc.dll" "@$test/build.rsp"
if ($LASTEXITCODE) { throw 'Compilation failed' }
Write-Output 'PASS Unity 2022.3.62f3 Roslyn: frozen campaign + ForemanHud + MineCues + MineEncounter'
