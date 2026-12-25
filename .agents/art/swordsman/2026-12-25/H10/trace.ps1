#requires -Version 7.1
# H10: run the actual simulation from an in-memory assembly. No project writes.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../../../../..')).Path
$sources = @(
    Get-ChildItem (Join-Path $root 'Assets/Scripts/Combat/*.cs') -File
    Get-Item (Join-Path $root 'Assets/Scripts/World/WorldDefinition.cs')
)
Add-Type -Path $sources.FullName
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$text = Get-Content -Raw -Encoding UTF8 (Join-Path $root 'Assets/Data/CombatConfig.json')
$config = [System.Text.Json.JsonSerializer]::Deserialize($text, [DnfPixel.Combat.CombatConfig], $options)
$impact = -1
$cases = [ordered]@{baseline=-1; air=0; front=4; hold=25; late=40; behind=4; turn=4}
$results = foreach ($case in $cases.Keys) {
    $sim = [DnfPixel.Combat.BattleSimulation]::new($config,$true,$null)
    $sim.StartRoom(1)
    $cast = if ($case -eq 'air') { 1 } elseif ($case -eq 'baseline') { -1 } else { $impact-$cases[$case] }
    for ($t=1; $t -le 500; $t++) {
        $facing = if ($case -in 'behind','turn' -and $t -eq $cast) { -1 } elseif ($case -eq 'turn' -and $t -eq $impact) { 1 } else { 0 }
        $sim.Tick([DnfPixel.Combat.CombatCommand]::new($facing,0,$false,$false,$false,($t -eq $cast),$false))
        $evt = [Activator]::CreateInstance([DnfPixel.Combat.CombatEvent])
        $events = @($(while ($sim.TryDrainEvent([ref]$evt)) { $evt.Type.ToString() }))
        if ($case -eq 'baseline') {
            if ('PlayerHurt' -notin $events) { continue }
            $impact = $t
        } elseif ($t -lt $cast) { continue }
        if ($t -eq $impact -and $case -ne 'air') {
            $expected = switch ($case) { 'hold' {'Blocked'} 'turn' {'PerfectBlocked'} 'front' {'PerfectBlocked'} default {'PlayerHurt'} }
            if ($expected -notin $events) { throw "Unexpected $case hit: $events" }
        }
        [pscustomobject]@{
            scenario=$case;tick=$t; cast_tick=if ($cast -gt 0) { $t-$cast+1 } else { 0 }
            action=$sim.Action;segment=$sim.SegmentId;progress=$sim.ActionProgress
            perfect=$sim.PerfectGuardActive;guard=$sim.GuardActive;facing=$sim.Facing
            x=$sim.X;y=$sim.Y;hp=$sim.Hp;mp=$sim.Mp;hurt_ms=$sim.HurtMs;events=$events -join '|'
        }
        if ($t -eq $impact -or ($case -eq 'air' -and $sim.Action -eq 'None')) { break }
    }
    if ($t -gt 500) { throw "No result for $case" }
}
$results | Export-Csv -Encoding utf8 -UseQuotes AsNeeded (Join-Path $PSScriptRoot 'ticks.csv')
$results | Where-Object { $_.tick -eq $impact -or ($_.scenario -eq 'air' -and $_.cast_tick -in 1,17,18,19,37,38,49,50) } | Format-Table scenario,tick,cast_tick,segment,progress,perfect,guard,facing,x,hp,events
