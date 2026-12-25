$ErrorActionPreference = 'Stop'
$src = @(
    Get-ChildItem -Path 'Project/Assets/Scripts/Combat/*.cs'
    Get-Item 'Project/Assets/Scripts/World/WorldDefinition.cs', 'Project/Assets/Scripts/Adventure/MineCues.cs'
    Get-Item 'MineTests.cs','Position.cs'
    Get-ChildItem -Path "$PSScriptRoot/*.cs"
)
Add-Type -Path $src.FullName
$opts = [System.Text.Json.JsonSerializerOptions]::new()
$opts.IncludeFields = $true
$json = Get-Content -Raw -Encoding utf8 'Project/Assets/Data/CombatConfig.json'
$config = [System.Text.Json.JsonSerializer]::Deserialize($json,[DnfPixel.Combat.CombatConfig],$opts)
[MineTests]::Run($config,$PWD.Path)
[Probe]::Finish($config)
