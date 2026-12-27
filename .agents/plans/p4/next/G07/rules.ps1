#requires -Version 7.4
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
if ((Get-Location).Path -ne $PSScriptRoot -or (Split-Path (Split-Path $PSScriptRoot -Parent) -Leaf) -ne 'p4-g07') {
    throw 'Use run.py with a private scratch directory'
}
$src = 'Assets/Campaign/Runtime'
$files = @(
    foreach ($part in 'Combat','Progression','World','SoloTrial') {
        Get-ChildItem -LiteralPath "$src/$part" -Filter '*.cs' -File
    }
    foreach ($unit in 'Adventure/CampaignTables','Features/boss1/GateBellFight','Input/InputActionCatalog','Input/InputKey') {
        Get-Item -LiteralPath "$src/$unit.cs"
    }
    Get-Item -LiteralPath 'Replay.cs'
)
Get-FileHash -LiteralPath $files.FullName | Select-Object Path, Hash | ConvertTo-Json | Set-Content 'compiled.json' -Encoding UTF8
Add-Type -Path $files.FullName -CompilerOptions '/nowarn:0649,0414'
[Replay]::Run()
