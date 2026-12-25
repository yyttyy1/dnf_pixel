#requires -Version 7.1
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../../../..").Path
Add-Type -Path @(
    "$root/Assets/Scripts/World/WorldDefinition.cs"
    "$root/Assets/Scripts/Combat/CombatConfig.cs"
    "$root/Assets/Scripts/Combat/SkillTimeline.cs"
    "$PSScriptRoot/Probe.cs"
)
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$cases = [System.Text.Json.JsonSerializer]::Deserialize(
    [Console]::In.ReadToEnd(), [DnfPixel.Combat.CombatConfig[]], $options)
$output = foreach ($case in $cases) {
    foreach ($skill in $case.skills) {
        [ShapeProbe]::Run($case, $skill, $false)
        [ShapeProbe]::Run($case, $skill, $true)
    }
}
ConvertTo-Json -InputObject $output -Compress -Depth 7
