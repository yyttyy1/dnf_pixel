#requires -Version 7.1
param([Parameter(Mandatory)][string]$RunDir, [ValidateSet('old','candidate')][string]$Phase)
$ErrorActionPreference = 'Stop'
$dir = (Resolve-Path -LiteralPath $RunDir).Path
if (!(Split-Path -Parent $dir).Equals((Join-Path $PSScriptRoot '.tmp'))) { throw 'G02 private run folder required' }
$runtime = Join-Path $dir "$Phase/Assets/Campaign/Runtime"
$sources = @(
    foreach ($folder in 'Combat','Progression','World','SoloTrial') { Get-ChildItem "$runtime/$folder/*.cs" -File }
    foreach ($name in 'InputKey','InputActionCatalog','InputProfile','InputSettingsCodec','InputRouter','InputSettingsStore','ActionInputBuffer') {
        Get-Item "$runtime/Input/$name.cs"
    }
    foreach ($name in 'Campaign','CampaignTables','CampaignTown','CampaignMixer','CampaignSignals','CampaignPreferences','SoundBank',
        'CampaignControls','WorldDriver','TownWalkV02','TownMotion') { Get-Item "$runtime/Adventure/$name.cs" }
    foreach ($name in 'boss1/GateBellFight','hero/BattleHeroPose','saves/LegacyImport','roster/CharacterRoster',
        'wardrobe/WardrobeStore','bounty/BountyBook') {
        Get-Item "$runtime/Features/$name.cs"
    }
    Get-Item "$PSScriptRoot/$Phase.cs"
    Get-Item "$PSScriptRoot/NoKeyboard.cs"
)
$sha = [System.Security.Cryptography.SHA256]::Create()
$inputs = foreach ($src in ($sources | Sort-Object FullName)) {
    $src.Name + ':' + (Get-FileHash -LiteralPath $src.FullName -Algorithm SHA256).Hash
}
$cfg = Join-Path $dir "$Phase/Assets/Data/Campaign.json"
$inputs += 'Campaign.json:' + (Get-FileHash -LiteralPath $cfg -Algorithm SHA256).Hash
$hash = [Convert]::ToHexString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(($inputs -join "`n"))))
Write-Output "$Phase inputs SHA-256 $hash"
Add-Type -Path $sources.FullName -CompilerOptions '/nowarn:0649'
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize((Get-Content -Raw -Encoding UTF8 -LiteralPath $cfg), [DnfPixel.Combat.CombatConfig], $options)
[G02Replay]::Run($config,$dir)
