#requires -Version 7.1
param([string]$Tree, [string]$ConfigPath, [int]$Cap)
$ErrorActionPreference = 'Stop'
$env:TEMP = $env:TMP = $env:TMPDIR = $Tree
$files = @(
    foreach ($name in 'Combat', 'World', 'Progression') {
        Get-ChildItem -LiteralPath (Join-Path $Tree "Assets/Scripts/$name") -Filter '*.cs' -File
    }
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'DevSandboxTests.cs')
)
Add-Type -Path $files.FullName -CompilerOptions '/define:DEVELOPMENT_BUILD'
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
[DevSandboxTests]::Run($config, $Cap)
