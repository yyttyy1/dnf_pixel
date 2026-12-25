#requires -Version 7.4
param([string]$Tape = (Join-Path $PSScriptRoot 'trials.json'), [string]$CompareTape, [switch]$WriteReport, [switch]$SelfTest)
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '../../../..')
$sources = @(
    foreach ($module in 'Combat','Progression','World') {
        Get-ChildItem -LiteralPath (Join-Path $root "Assets/Scripts/$module") -Filter '*.cs' -File
    }
    Get-ChildItem -LiteralPath $PSScriptRoot -Filter '*.cs' -File
)
Add-Type -Path $sources.FullName
$data = Join-Path $root 'Assets/Data/CombatConfig.json'
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize((Get-Content -LiteralPath $data -Raw -Encoding utf8), [DnfPixel.Combat.CombatConfig], $options)
function Read-Tape([string]$Path) {
    $strict = [System.Text.Json.JsonSerializerOptions]::new()
    $strict.UnmappedMemberHandling = 'Disallow'
    [System.Text.Json.JsonSerializer]::Deserialize((Get-Content -LiteralPath $Path -Raw -Encoding utf8), [M4.Replay.Tape], $strict)
}
$other = if ($CompareTape) { Read-Tape $CompareTape }
$route = [M4.Replay.Trials]::new()
$result = [M4.Replay.Replay]::Verify($config, (Read-Tape $Tape), $other, $route) | ConvertFrom-Json
if ($SelfTest) {
    $fixture = Join-Path $PSScriptRoot 'trials.json'
    $original = Read-Tape $fixture
    $changed = Get-Content -LiteralPath $fixture -Raw -Encoding utf8 | ConvertFrom-Json
    $changed.rooms[0].inputs[1].press = 'Guard'
    $variant = [System.Text.Json.JsonSerializer]::Deserialize(($changed | ConvertTo-Json -Depth 8), [M4.Replay.Tape])
    try {
        [void][M4.Replay.Replay]::Verify($config, $original, $variant, $route)
        throw 'Changed input went undetected'
    } catch {
        $difference = $_.Exception.GetBaseException().Message
        if ($difference -notlike 'first difference #2: expected layer=1 tick=124 ActionStarted *Break*actual layer=1 tick=124 ActionStarted *Guard*') { throw }
        $result | Add-Member -NotePropertyName inputMutationProbe -NotePropertyValue $difference
    }
}
$result | Add-Member -NotePropertyName configSha256 -NotePropertyValue (Get-FileHash -LiteralPath $data).Hash
$report = $result | ConvertTo-Json -Depth 10
if ($WriteReport) { Set-Content -LiteralPath (Join-Path $PSScriptRoot 'report.json') -Value $report -Encoding utf8 }
$report
