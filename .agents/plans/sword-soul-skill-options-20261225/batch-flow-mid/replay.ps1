# PowerShell 7; compile existing game classes into memory. No game assets or saves.
$ErrorActionPreference = 'Stop'
$sourceRoot = Resolve-Path "$PSScriptRoot/../../../../Assets/Scripts"
Add-Type -Path @("$sourceRoot/World/WorldDefinition.cs", "$sourceRoot/Combat/CombatConfig.cs", "$sourceRoot/Combat/SkillTimeline.cs")
$rows = Import-Csv "$PSScriptRoot/timelines.csv"
$jobs = $rows | Group-Object SkillId
foreach ($job in $jobs) {
    $id = $job.Name
    $data = Get-Content -Raw "$PSScriptRoot/rules/$id.json" | ConvertFrom-Json
    $definition = [DnfPixel.Combat.SkillDefinition]@{id=$id}
    $config = [DnfPixel.Combat.CombatConfig]@{skills=@($definition)}
    $config.animations = foreach ($row in $job.Group) {
        [DnfPixel.Combat.AnimationData]@{id=$row.Anim;frames=@($row.Anim);frameMs=$row.DurationMs}
    }
    $definition.segments = foreach ($s in $data.segments) {
        $events = foreach ($e in $data.events | Where-Object segmentIndex -eq $s.index) {
            [DnfPixel.Combat.SkillEvent]@{type=$e.type;active=$e.active;at=$e.at;hitstopMs=$e.hitstopMs}
        }
        [DnfPixel.Combat.SkillSegment]@{id=$s.id;anim=$s.anim;durationScale=$s.durationScale;chain=$s.chain;
            cancelWindow=$s.cancelWindowMs / 1000;events=@($events)}
    }
    $timeline = [DnfPixel.Combat.SkillTimeline]::new($config, $id)
    $expected = @($job.Group | Where-Object ImpactMs | ForEach-Object { [int]$_.ImpactMs })
    $duration = ($job.Group | Measure-Object -Property DurationMs -Sum).Sum
    foreach ($contact in @($false,$true)) {
        $timeline.Reset()
        if (!$timeline.TryStart()) { throw "Cannot start $id" }
        $times = [System.Collections.Generic.List[int]]::new()
        $sum = @{freeze=0}
        $record = [Func[DnfPixel.Combat.SkillEvent,bool]]{
            param($hit)
            $times.Add($ms - $sum.freeze)
            if ($contact) { $sum.freeze += [int]$hit.hitstopMs }
            return $contact
        }
        $ms = 0
        while ($timeline.IsCasting -and $ms -lt 2000) {
            $ms++
            $null = $timeline.Advance(1,$record)
        }
        if (($times -join ',') -ne ($expected -join ',') -or $ms -ne $duration + $sum.freeze) {
            throw "$id contact=$contact got $times, $ms ms"
        }
    }
    $timeline.Reset()
    $null = $timeline.TryStart()
    $null = $timeline.Advance([int]$job.Group[-1].CancelFromMs - 1, $null)
    if ($timeline.TryStart()) { throw "Early cancel $id" }
    $null = $timeline.Advance(1,$null)
    if (!$timeline.TryStart()) { throw "Missed cancel $id" }
    Write-Output "PASS $id impacts=$expected duration=$duration hitDuration=$ms"
}
