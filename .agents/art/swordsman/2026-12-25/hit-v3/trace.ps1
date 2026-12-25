#requires -Version 7.1
# Exercise the real 120 Hz core in memory; no test hooks or edits to game data.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../../../../..')).Path
$sources = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Combat/*.cs') -File
    Get-Item (Join-Path $root 'Assets/Scripts/World/WorldDefinition.cs')
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$configText = Get-Content -Raw -Encoding UTF8 (Join-Path $root 'Assets/Data/CombatConfig.json')
$config = [System.Text.Json.JsonSerializer]::Deserialize($configText, [DnfPixel.Combat.CombatConfig], $options)
$impact = -1
$traces = foreach ($scenario in 'stand','wall','turn','attack','jump','guard','perfect','defeat') {
    $sim = [DnfPixel.Combat.BattleSimulation]::new($config,$true,$null)
    $sim.StartRoom(1) # Stone throwers: predictable timing, no melee hit stop in these runs.
    $start = -1
    for ($t = 1; $t -le 6000; $t++) {
        $before = $sim.X
        $hpBefore = $sim.Hp
        $direction = if (($scenario -eq 'wall' -and $t -le 88) -or ($scenario -eq 'turn' -and $t -eq ($impact+15))) { -1 } else { 0 }
        $attack = $scenario -eq 'attack' -and $t -eq ($impact-11)
        $jump = $scenario -eq 'jump' -and $t -eq ($impact-15)
        $guard = ($scenario -eq 'guard' -and $t -eq ($impact-25)) -or ($scenario -eq 'perfect' -and $t -eq ($impact-4))
        $evt = [Activator]::CreateInstance([DnfPixel.Combat.CombatEvent])
        $retry = $sim.Finished -and $start -gt 0 -and ($t-$start) -eq 2
        if ($retry) { $sim.RetryRoom() }
        else { $sim.Tick([DnfPixel.Combat.CombatCommand]::new($direction,0,$attack,$false,$false,$guard,$jump)) }
        $events = @($(while ($sim.TryDrainEvent([ref]$evt)) { $evt.Type.ToString() }))
        if ($start -lt 0) {
            if ($scenario -eq 'defeat') {
                if ('Defeated' -notin $events) { continue }
                if ('PlayerHurt' -notin $events) { throw 'Missing lethal hit' }
            } elseif ($scenario -in 'guard','perfect') {
                if ($t -ne $impact) { continue }
                $expected = if ($scenario -eq 'guard') { 'Blocked' } else { 'PerfectBlocked' }
                if ($expected -notin $events -or $sim.HurtMs -or 'PlayerHurt' -in $events) { throw "Unexpected block: $events" }
            } elseif ('PlayerHurt' -notin $events) { continue }
            $start = $t
            if ($scenario -eq 'stand') { $impact = $t }
            if ($scenario -notin 'guard','perfect') {
                if ($sim.HurtMs -ne 360 -or $sim.X -ne [Math]::Max(68.0, [double]($before-34))) { throw "Wrong impact: $scenario" }
            }
            if ($scenario -eq 'wall' -and $before -ne 68) { throw 'Wall not reached' }
        }
        $i = $t - $start
        [pscustomobject]@{
            case=$scenario; source_tick=$t; tick=$i; elapsed_ms=$sim.ElapsedMs; hurt_ms=$sim.HurtMs
            x_before=$before; x=$sim.X; y=$sim.Y; facing=$sim.Facing; jump_height=$sim.JumpHeight
            hp_before=$hpBefore; hp=$sim.Hp; phase=$sim.Phase.ToString(); action=$sim.Action.ToString(); segment=$sim.SegmentId
            progress=$sim.ActionProgress; events=if ($retry) { 'RetryRoom' } else { $events -join '|' }
        }
        if ($scenario -in 'guard','perfect') { break }
        if ($scenario -eq 'defeat') {
            if ($retry) {
                if ($sim.HurtMs -or $sim.Hp -ne $sim.MaxHp -or $sim.Action -ne 'None' -or $sim.Phase -ne 'Fighting') { throw 'Retry failed' }
                break
            }
            if ($sim.HurtMs -ne 360 -or $sim.Phase -ne 'Defeated') { throw 'Defeat did not freeze' }
            continue
        }
        if ($i -lt 44 -and $sim.HurtMs -le 0) { throw "Early exit: $scenario" }
        if ($i -eq 44) {
            if ($sim.HurtMs -gt 0) { throw "Extra hurt ticks: $scenario" }
            if ($scenario -eq 'attack' -and $sim.Action -ne 'BasicAttack') { throw 'Attack lost' }
            if ($scenario -eq 'jump' -and -not $sim.IsJumping) { throw 'Jump lost' }
            if ($scenario -eq 'turn' -and $sim.Facing -ne -1) { throw 'Turn lost' }
            break
        }
    }
    if ($t -gt 6000) { throw "Missing event: $scenario" }
}
$traces | Export-Csv -UseQuotes AsNeeded -Encoding utf8 (Join-Path $PSScriptRoot 'ticks.csv')
$traces | Where-Object { $_.tick -in 0,44 -or $_.case -eq 'defeat' } | Format-Table case,source_tick,tick,hurt_ms,x_before,x,facing,jump_height,hp,phase,action,events
