#requires -Version 7.1
# Invoke in a fresh pwsh. Legacy and Campaign have identical class names in separate assemblies.
[CmdletBinding()]
param([guid]$LegacyFixture = [guid]::Empty)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$legacy = $LegacyFixture -ne [guid]::Empty
if (!$legacy) { $LegacyFixture = [guid]::NewGuid() }
$dir = Join-Path $root ".agents/tmp/p4-regression/samples/$LegacyFixture"
if ($legacy) {
    New-Item -ItemType Directory -Path $dir | Out-Null
    $scripts = Join-Path $root 'Assets/Scripts'
    $configPath = Join-Path $root 'Assets/Data/CombatConfig.json'
} else {
    $scripts = Join-Path $root 'Assets/Campaign/Runtime'
    $configPath = Join-Path $root 'Assets/Data/Campaign.json'
    & pwsh -NoProfile -File $PSCommandPath -LegacyFixture $LegacyFixture
    if ($LASTEXITCODE -ne 0) { throw 'Failed to generate M3 samples' }
}
$sources = @(
    foreach ($folder in 'Combat','Progression','World') { Get-ChildItem "$scripts/$folder/*.cs" -File }
    foreach ($src in 'InputKey','InputActionCatalog','InputProfile','InputSettingsCodec') { Get-Item "$scripts/Input/$src.cs" }
    if ($legacy) {
        Get-Item "$PSScriptRoot/WriteLegacy.cs"
    } else {
        Get-Item "$scripts/Features/boss1/GateBellFight.cs"
        Get-Item "$scripts/Features/hero/BattleHeroPose.cs"
        Get-ChildItem "$scripts/SoloTrial/*.cs" -File
        foreach ($src in 'InputRouter','InputSettingsStore','ActionInputBuffer') { Get-Item "$scripts/Input/$src.cs" }
        foreach ($src in 'Campaign','CampaignTables','CampaignTown','CampaignMixer','CampaignSignals','CampaignPreferences','SoundBank',
            'CampaignControls','WorldDriver','TownWalkV02','TownMotion') {
            Get-Item "$scripts/Adventure/$src.cs"
        }
        Get-Item "$root/Tools/Tests/CombatCoreTests.cs"
        Get-Item "$PSScriptRoot/ReadCampaign.cs"
    }
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -LiteralPath $configPath -Raw -Encoding UTF8
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
if ($legacy) { [WriteLegacy]::Run($config,$dir) }
else {
    [CombatCoreTests]::Run($config)
    [ReadCampaign]::Run($config,$dir,(Join-Path $root 'Assets/Resources/TownV02'))
    Write-Output "PASS M1 combat on Campaign, M3 input and v2 bridge/clock -> v3, reopen, stale writes ($LegacyFixture)"
}
