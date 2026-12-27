#requires -Version 7.1
param([string] $MonoRoot = 'D:/Unity/2022.3.62f3/Editor/Data/MonoBleedingEdge')
$ErrorActionPreference = 'Stop'
$sources = @((Join-Path $PSScriptRoot 'Runtime/LanPeer.cs'), (Join-Path $PSScriptRoot 'LanTests.cs'))
Add-Type -Path $sources
[LanTests]::Main()
$mono = Join-Path $MonoRoot 'bin/mono.exe'
$compiler = Join-Path $MonoRoot 'lib/mono/4.5/csc.exe'
$out = New-Item -ItemType Directory -Force -Path (Join-Path $PSScriptRoot '../../../tmp/p4-lan')
$binary = Join-Path $out.FullName 'LanTests.exe'
& $mono $compiler -nologo "-out:$binary" @sources
if ($LASTEXITCODE) { throw 'Mono compilation failed' }
& $mono $binary
if ($LASTEXITCODE) { throw 'Mono loopback failed' }
