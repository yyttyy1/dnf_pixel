$ErrorActionPreference = 'Stop'
$work = Join-Path $PSScriptRoot '../../../tmp/p4-duel'
$null = New-Item -ItemType Directory -Path $work -Force
$unity = 'D:/Unity/2022.3.62f3/Editor/Data'
$runtime = Join-Path $unity 'MonoBleedingEdge/bin/mono.exe'
$compiler = Join-Path $unity 'MonoBleedingEdge/lib/mono/4.5/csc.exe'
$managed = Join-Path $PSScriptRoot '../../../tmp/m4-sound-win64/Player/Campaign_Data/Managed'
$refs = @('Assembly-CSharp.dll','UnityEngine.CoreModule.dll','UnityEngine.IMGUIModule.dll','UnityEngine.TextRenderingModule.dll','netstandard.dll') | ForEach-Object { '/r:' + (Join-Path $managed $_) }
$src = (Get-ChildItem -Path "$PSScriptRoot/Runtime/*.cs").FullName
& $runtime $compiler /nologo /target:library /langversion:7.3 "/out:$work/Duel.dll" @refs @src
if ($LASTEXITCODE) { throw 'Duel runtime compile failed' }
& $runtime $compiler /nologo /langversion:7.3 "/out:$work/BellReplay.exe" "$PSScriptRoot/Runtime/BellRaid.cs" "$PSScriptRoot/Runtime/BellLink.cs" "$PSScriptRoot/BellReplay.cs"
if ($LASTEXITCODE) { throw 'Duel replay compile failed' }
& $runtime "$work/BellReplay.exe"
if ($LASTEXITCODE) { throw 'Duel replay failed' }
