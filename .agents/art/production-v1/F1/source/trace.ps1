# Poses only. Exercise the project's timeline in memory with deterministic contact/no-contact callbacks.
#requires -Version 7.1
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../../..')).Path
$sourceFiles=@(
    Get-ChildItem (Join-Path $repo 'Assets/Scripts/Combat/*.cs') -File
    Get-Item (Join-Path $repo 'Assets/Scripts/World/WorldDefinition.cs')
)
Add-Type -Path $sourceFiles.FullName
$opts=[System.Text.Json.JsonSerializerOptions]::new()
$opts.IncludeFields=$true
$json=Get-Content -Raw -Encoding UTF8 (Join-Path $repo 'Assets/Data/CombatConfig.json')
$cfg=[System.Text.Json.JsonSerializer]::Deserialize($json,[DnfPixel.Combat.CombatConfig],$opts)
$types=@{X='swordsman_basic_attack';A='swordsman_chase';S='swordsman_break';D='swordsman_guard'}
$rows=foreach ($kind in 'X','A','S','D') {
    foreach ($contact in $true,$false) {
        $line=[DnfPixel.Combat.SkillTimeline]::new($cfg,$types[$kind])
        if (!$line.TryStart(1)) {throw $kind}
        $handler=[Func[DnfPixel.Combat.SkillEvent,bool]]{param($evt) return $contact}
        $tickMs=[single](1000/120)
        for($i=1; $i -le 100 -and $line.IsCasting; $i++) {
            $dt=$line.Advance($tickMs,$handler)
            [pscustomobject]@{action=$kind;hit=[int]$contact;tick=$i;segment=$line.SegmentId;ms=$line.ElapsedMs;freeze=[int]$line.IsFrozen;paused=$tickMs-$dt}
        }
    }
}
$rows | Export-Csv -NoTypeInformation -Path (Join-Path $PSScriptRoot '../ticks.csv') -Encoding utf8
