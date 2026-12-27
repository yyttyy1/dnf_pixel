$ErrorActionPreference = 'Stop'
$workspace = Join-Path $PSScriptRoot '../../../tmp/p4-lobby'
$unity = 'D:/Unity/2022.3.62f3/Editor/Data'
$runtime = Join-Path $unity 'MonoBleedingEdge/bin/mono.exe'
$compiler = Join-Path $unity 'MonoBleedingEdge/lib/mono/4.5/csc.exe'
$null = New-Item -ItemType Directory -Path $workspace -Force
$exe = Join-Path $workspace 'LobbyReplay.exe'
& $runtime $compiler /nologo /langversion:7.3 "/out:$exe" "$PSScriptRoot/../lan/Runtime/LanPeer.cs" "$PSScriptRoot/Runtime/LobbySession.cs" "$PSScriptRoot/Replay.cs" "$PSScriptRoot/../duel/Runtime/BellRaid.cs" "$PSScriptRoot/../duel/Runtime/BellLink.cs"
if ($LASTEXITCODE) { throw 'lobby compile failed' }
& $runtime $exe
if ($LASTEXITCODE) { throw 'lobby replay failed' }
