#requires -Version 7.2
$ErrorActionPreference='Stop'
$agentRoot = (Resolve-Path "$PSScriptRoot/../../..").Path
$source = "$agentRoot/tmp/m4-sound-win64/Project/Assets"
$old = "$agentRoot/plans/m4"
$testdir = New-Item -ItemType Directory -Force -Path "$agentRoot/tmp/p4-boss3/run-$([guid]::NewGuid().ToString('N'))"
$unityData = 'D:/Unity/2022.3.62f3/Editor/Data'
$replacements = Get-ChildItem "$PSScriptRoot/Replace" -Filter *.cs -Recurse
$files = Get-ChildItem "$source/Scripts" -Recurse -Filter *.cs | Where-Object { $_.Name -notin $replacements.Name }
$refs = Get-ChildItem "$unityData/Managed/UnityEngine" -Filter '*.dll' | ForEach-Object { '-r:'+$_.FullName }
$hud = Get-ChildItem "$PSScriptRoot/Runtime" -Filter *.cs
& dotnet "$unityData/DotNetSdkRoslyn/csc.dll" -nologo -nostdlib+ -target:library -langversion:9 "-out:$testdir/Rift.dll" "-r:$unityData/NetStandard/ref/2.1.0/netstandard.dll" @refs $files.FullName $replacements.FullName $hud.FullName
if($LASTEXITCODE){throw 'Unity compilation failed'}
'PASS: all B runtime sources with C3 replacement and HUD compiled against Unity 2022.3.62f3'
Copy-Item "$old/play-rift-cues/Sink.cs.in" "$testdir/Sink.cs"
$replay = Get-Content "$old/play-rift-cues/Replay.cs.in" -Raw -Encoding utf8
$replay.Replace('&& Label("汲能 · 可破"), "missing long tell"', '&& Label("绕背 · 可破"), "missing long tell"') | Set-Content "$testdir/Replay.cs" -Encoding utf8
$view = Get-Content "$source/Scripts/Adventure/CombatSliceView.cs" -Raw -Encoding utf8
$position = [regex]::Match($view,'public static Vector3 Position[^;]+;').Value
"using UnityEngine; using DnfPixel.Combat; namespace DnfPixel.Adventure { internal sealed class CombatSliceView { const int PixelsPerUnit = 32; $position } }" | Set-Content "$testdir/ViewPosition.cs"
$rules = $files | Where-Object { $_.Directory.Name -in @('Combat','Progression','World') -or $_.Name -in @('InputActionCatalog.cs','InputKey.cs') }
$sources = @($rules.FullName) + $replacements.FullName + (Get-ChildItem "$testdir/*.cs").FullName + @("$old/combat-c3/RiftChecks.cs","$PSScriptRoot/Checks.cs")
Add-Type -Path $sources -CompilerOptions '/nowarn:0649'
$options=[System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields=$true
$config=[System.Text.Json.JsonSerializer]::Deserialize((Get-Content "$source/Data/CombatConfig.json" -Raw -Encoding utf8),[DnfPixel.Combat.CombatConfig],$options)
Push-Location $testdir
try {
    [Checks]::Run($config)
    [Replay]::Run($config)
    [RiftChecks]::Run($config,[int[]](36869,36949,38319,38399))
} finally { Pop-Location }
