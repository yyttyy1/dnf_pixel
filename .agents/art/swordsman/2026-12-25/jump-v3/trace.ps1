#requires -Version 7.1
# Run the actual battle core in memory. No Unity import or generated files outside H5.
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '../../../../..')
$sources = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Combat/*.cs') -File
    Get-Item (Join-Path $root 'Assets/Scripts/World/WorldDefinition.cs')
)
Add-Type -Path $sources.FullName
$configText = Get-Content -Raw -Encoding UTF8 (Join-Path $root 'Assets/Data/CombatConfig.json')
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$config = [System.Text.Json.JsonSerializer]::Deserialize($configText, [DnfPixel.Combat.CombatConfig], $options)
$traces = foreach ($case in 'stand','forward','left','diagonal','depth','turn') {
    $sim = [DnfPixel.Combat.BattleSimulation]::new($config,$false,$null)
    $end = 0
    for ($tick = 0; $tick -le 80; $tick++) {
        $x = switch ($case) {
            'forward' { 1 }
            'left' { -1 }
            'diagonal' { 1 }
            'turn' { if ($tick -le 34) { 1 } else { -1 } }
            default { 0 }
        }
        $depth = [int]($case -in 'depth','diagonal')
        if ($tick -gt 0) {
            $sim.Tick([DnfPixel.Combat.CombatCommand]::new($x,$depth,$false,$false,$false,$false,($tick -eq 1)))
            if ($sim.Action -ne 'None') { throw 'Unexpected combat action in jump' }
            if (-not $sim.IsJumping) { $end = $tick }
        }
        [pscustomobject]@{
            scenario=$case; tick=$tick; elapsed_ms=$sim.ElapsedMs; x=$sim.X; y=$sim.Y
            lift=$sim.JumpHeight; facing=$sim.Facing; jumping=[int]$sim.IsJumping; walking=[int]$sim.Walking
            shadow_x=[Math]::Round($sim.X); shadow_y=[Math]::Round($sim.Y)
            actor_y=[Math]::Round([float]($sim.Y - $sim.JumpHeight))
        }
        if ($end) { break }
    }
    if ($end -ne 68) { throw "Unexpected landing $case tick $end" }
}
$traces | Export-Csv -UseQuotes AsNeeded -Encoding utf8 (Join-Path $PSScriptRoot 'ticks.csv')
$traces | Where-Object { $_.tick -eq 68 -or ($_.scenario -eq 'stand' -and $_.tick -in 1,34,67) } | Format-Table
