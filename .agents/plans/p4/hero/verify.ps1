$ErrorActionPreference = 'Stop'
$outDir = New-Item -ItemType Directory -Path .agents/tmp/p4-hero -Force
$assets = '.agents/tmp/m4-sound-win64/Project/Assets'
if (!(Test-Path "$assets/Scripts/Combat")) { $assets = 'Assets' }
$sdkRoot = Split-Path (Get-Command dotnet).Source
$sdk = dotnet --version
$framework = Get-ChildItem "$sdkRoot/packs/Microsoft.NETCore.App.Ref/8.*/ref/net8.0" -Directory | Select-Object -Last 1
$references = Get-ChildItem "$framework/*.dll" | ForEach-Object { '/r:' + $_.FullName }
$combat = Get-ChildItem "$assets/Scripts/Combat/*.cs","$assets/Scripts/World/WorldDefinition.cs" | ForEach-Object FullName
dotnet "$sdkRoot/sdk/$sdk/Roslyn/bincore/csc.dll" /nologo /target:exe /nostdlib "/out:$outDir/Verify.dll" @references @combat "$PSScriptRoot/Runtime/BattleHeroPose.cs" "$PSScriptRoot/Verify.cs"
if ($LASTEXITCODE) { throw 'Compilation failed' }
'{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}' | Set-Content "$outDir/Verify.runtimeconfig.json" -Encoding ascii
dotnet "$outDir/Verify.dll" "$assets/Data/CombatConfig.json"
if ($LASTEXITCODE) { throw 'Pose test failed' }
