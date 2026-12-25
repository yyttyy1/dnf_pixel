#requires -Version 7.1
# Replays the existing game logic, without loading the Unity project or writing to Assets.
$ErrorActionPreference = 'Stop'
$out = Split-Path $PSScriptRoot
$root = Resolve-Path (Join-Path $out '../../../..')
$sources = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Combat/*.cs') -File
    Get-Item (Join-Path $root 'Assets/Scripts/World/WorldDefinition.cs')
    Get-Item (Join-Path $root 'Assets/Scripts/Training/TrainingRoom.cs')
)
Add-Type -Path $sources.FullName
$json = Get-Content -LiteralPath (Join-Path $root 'Assets/Data/CombatConfig.json') -Raw -Encoding UTF8
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $options)
$room = [DnfPixel.Training.TrainingRoom]::new($config)
$records = [Collections.Generic.List[object]]::new()
function sample($phase) {
    $t = $room.Targets[0]
    $records.Add([ordered]@{
        trace = $phase; tick = [math]::Round($room.ElapsedMs / [DnfPixel.Training.TrainingRoom]::TickMs)
        wave = $room.Wave; phase = $room.Phase.ToString(); hero = @($room.X,$room.Y)
        hp = $t.Health; xy = @($t.X,$t.Y); hits = $room.Hits; hearts = $room.Hearts
        segment = $room.Skill.SegmentId; frozen = $room.Skill.IsFrozen; flash = $t.FlashMs
        warning = $t.Warning; pulse = $t.PulseMs; damage = $t.Damage
    })
}
function step($x=0,$y=0,$attack=$false) {
    $room.Tick([DnfPixel.Training.PlayerCommand]::new($x,$y,$attack))
}
sample 'spawn'
1..61 | ForEach-Object {step 1}
foreach ($n in 1..3) {
    foreach ($tick in 1..90) {
        step 0 0 ($tick -eq 1)
        if ($tick -in 29,30,31,38,39,45,60,67,69,70,71,72,90) {sample "swing$n"}
    }
}
if ($room.Hits -ne 3 -or $room.Phase -ne 'Intermission') {throw 'Clear did not occur'}
1..88 | ForEach-Object {step}
sample 'before-new-wave'
1..3 | ForEach-Object {step}
sample 'wave-two'
if ($room.Wave -ne 2) {throw 'Expected second wave'}
1..40 | ForEach-Object {step 0 -1}
1..104 | ForEach-Object {step -1}
sample 'armed'
for ($i=0; $i -lt 120 -and $room.Targets[0].PulseMs -eq 0; $i++) {step}
sample 'pulse'
if ($room.Hearts -ne 2) {throw 'Missing pulse'}
$room.Reset()
sample 'retry'
if ($room.Targets[0].Health -ne 36 -or $room.Hits -ne 0 -or $room.Hearts -ne 3) {throw 'Reset'}
$records | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 (Join-Path $out 'trace.json')
$records | Where-Object { $_.trace -notlike 'swing*' -or $_.trace -eq 'swing3' } | ForEach-Object {[PSCustomObject]$_} | Format-Table trace,tick,phase,hero,hp,flash,frozen,warning,pulse
