#requires -Version 7.1
param([switch]$Report, [switch]$Play, [ValidateSet('plain','flow','guard','chase')][string]$Preset='guard',
    [string]$Bindings)
$ErrorActionPreference = 'Stop'
$root = Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')
$scripts = Join-Path $root 'Assets/Scripts'
$files = @(
    Get-ChildItem -LiteralPath (Join-Path $scripts 'Combat') -File -Filter '*.cs'
    Get-Item -LiteralPath (Join-Path $scripts 'World/WorldDefinition.cs')
    foreach ($name in 'InputActionCatalog','InputKey','InputProfile','InputSettingsCodec') {
        Get-Item -LiteralPath (Join-Path $scripts "Input/$name.cs")
    }
    foreach ($name in 'ProfileModels','CombatBuildFactory','ProgressionCatalog','DeterministicRng') {
        Get-Item -LiteralPath (Join-Path $scripts "Progression/$name.cs")
    }
    Get-ChildItem -LiteralPath $PSScriptRoot -File -Filter '*.cs'
)
Add-Type -Path $files.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$json = Get-Content -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$rules = [M4.SoloTrial.TrialRules](Import-Csv -LiteralPath (Join-Path $PSScriptRoot 'Trial.csv'))
$cues = [M4.SoloTrial.Cue[]](Import-Csv -LiteralPath (Join-Path $PSScriptRoot 'Cue.csv'))
$node = Import-Csv -LiteralPath (Join-Path $PSScriptRoot '../regions/nodes.csv') | Where-Object NodeId -eq $rules.Clear
if ($node.Next -cne $rules.Node -or $node.RewardIds -cne "$($rules.ClearReward)|$($rules.CloseReward)") {
    throw 'Region exit or required claims changed'
}
$level = Import-Csv -LiteralPath (Join-Path $PSScriptRoot '../progression/CharacterProgression.draft.csv') | Select-Object -Last 1
if ([int]$level.Level -ne $rules.RequiredLevel) { throw 'Level cap mismatch' }
$config.progression += [DnfPixel.Combat.CharacterLevelData]@{
    level=$level.Level; baseHp=$level.BaseHp; baseMp=$level.BaseMp; baseAttack=$level.BaseAttack
}
$gear = Join-Path $PSScriptRoot '../equipment'
$config.modifiers += [DnfPixel.Combat.ModifierDefinition[]](Import-Csv -LiteralPath (Join-Path $gear 'Modifier.delta.csv'))
$items = @{}
foreach ($path in (Join-Path $root 'Config/Item.csv'),(Join-Path $gear 'Item.delta.csv')) {
    foreach ($row in Import-Csv -LiteralPath $path) { $items[$row.Id] = $row }
}
# Test bridge only: the live factory can iterate four slots. Preserve all twelve
# slots' ordered effect IDs and stats in one in-memory item, then use its real cap logic.
$builds = [Collections.Generic.Dictionary[string,DnfPixel.Combat.CombatBuild]]::new()
$builds.Add('plain',[DnfPixel.Combat.CombatBuild]::new())
$factory = [DnfPixel.Progression.CombatBuildFactory]::new([DnfPixel.Progression.ProgressionCatalog]::new($config))
foreach ($loadout in Import-Csv -LiteralPath (Join-Path $gear 'Preset.csv')) {
    $stats = @()
    $effects = @()
    foreach ($slot in $loadout.PSObject.Properties | Select-Object -Skip 2) {
        $item = $items[$slot.Value]
        if ($item.Slot -cne $slot.Name) { throw "Invalid slot $($slot.Name)" }
        if ($item.EffectIds) { $effects += $item.EffectIds.Split('|') }
        foreach ($stat in $item.BaseStats.Split('|')) {
            if (!$stat) { continue }
            $key,$value = $stat.Split(':')
            $stats += [DnfPixel.Combat.StatModifierData]@{stat=$key; value=$value}
        }
    }
    $config.items += [DnfPixel.Combat.ItemDefinition]@{id=$loadout.Id; effectIds=$effects; baseStats=$stats}
    $profile = [DnfPixel.Progression.GameProfile]@{level=90}
    $profile.inventory.Add([DnfPixel.Progression.ItemInstance]@{instanceId='probe'; itemId=$loadout.Id})
    $profile.presets.Add([DnfPixel.Progression.EquipmentPreset]@{id=$profile.activePresetId; weapon='probe'})
    $builds.Add($loadout.Id,$factory.Create($profile))
}
if ($Play) {
    $keys = [DnfPixel.Input.InputProfile]::CreateDefault()
    if ($Bindings) { $keys = [DnfPixel.Input.InputSettingsCodec]::Decode((Get-Content -LiteralPath $Bindings -Raw -Encoding UTF8)) }
    $room = [M4.SoloTrial.TrialRoom]::new($config,$rules,$cues)
    [M4.SoloTrial.ConsoleTrial]::Play($room,$builds[$Preset],$keys)
    return
}
$results = [M4.SoloTrial.TrialChecks]::Run($config,$rules,$cues,$builds)
if ($Report) { $results | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'results.txt') -Encoding UTF8 }
$results
