#requires -Version 7.1
param([Parameter(Mandatory)][string]$UnityJson, [Parameter(Mandatory)][string]$Report)
$ErrorActionPreference = 'Stop'
$scripts = Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../../Assets/Scripts')
$files = @(
    Get-ChildItem -LiteralPath (Join-Path $scripts 'Combat') -File -Filter '*.cs'
    Get-Item -LiteralPath (Join-Path $scripts 'World/WorldDefinition.cs')
    Get-Item -LiteralPath (Join-Path $PSScriptRoot 'TimelineChecks.cs')
)
Add-Type -Path $files.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -LiteralPath $UnityJson -Raw -Encoding UTF8
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$reportData = Get-Content -LiteralPath $Report -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($skill in $reportData.skills) {
    [M4.TimelineChecks]::Check($config, $skill.id, $skill.cooldownMs, $skill.hitAtMs, $skill.durationMs, $false)
    [M4.TimelineChecks]::Check($config, $skill.id, $skill.cooldownMs, $skill.allHitAtMs, $skill.allHitDurationMs, $true)
}
Write-Output "PASS: real SkillTimeline at 120 Hz, $($reportData.skills.Count) skills x miss/all-hit, cooldown/reset"
