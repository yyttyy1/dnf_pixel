#requires -Version 7.1
# Same in-memory compiler / JSON adapter as Tools/Tests/Run-CombatTests.ps1.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../../../..").Path
$sources = @(
    Get-ChildItem "$root/Assets/Scripts/Combat/*.cs" -File
    Get-Item "$root/Assets/Scripts/World/WorldDefinition.cs"
    Get-Item "$PSScriptRoot/Probe.cs"
)
Add-Type -Path $sources.FullName
$opts = [System.Text.Json.JsonSerializerOptions]::new()
$opts.IncludeFields = $true
$formal = [System.Text.Json.JsonSerializer]::Deserialize(
    (Get-Content "$root/Assets/Data/CombatConfig.json" -Encoding UTF8 -Raw),
    [DnfPixel.Combat.CombatConfig], $opts)
$cases = [System.Text.Json.JsonSerializer]::Deserialize(
    [Console]::In.ReadToEnd(), [DnfPixel.Combat.CombatConfig[]], $opts)
$result = [ordered]@{
    control = [Probe]::Control($formal)
    casts = @(foreach ($config in $cases) { [Probe]::Run($config, $formal) })
}
ConvertTo-Json -InputObject $result -Compress -Depth 10
