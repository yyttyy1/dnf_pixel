#requires -Version 7.1
param([ValidateSet('both','original','fixed')][string]$Mode='both')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../../../../..").Path
$sim = "$root/Assets/Scripts/Combat/BattleSimulation.cs"
$candidate = "$root/.agents/plans/m4/reward-controls/working/Assets/Scripts/Progression/AdventureSession.cs"
$config = "$root/Assets/Data/CombatConfig.json"
if ($Mode -eq 'both') {
    foreach ($version in 'original','fixed') {
        & "$PSHOME/pwsh.exe" -NoProfile -File $PSCommandPath -Mode $version
        if ($LASTEXITCODE -ne 0 -and !($version -eq 'original' -and $LASTEXITCODE -eq 2)) { throw "failed: $version" }
    }
    return
}
$sources = @(Get-ChildItem -Path "$root/Assets/Scripts/Combat/*.cs","$root/Assets/Scripts/Progression/*.cs","$root/Assets/Scripts/World/*.cs" -File -Exclude 'AdventureSession.cs','BattleSimulation.cs').FullName
$sources += @($candidate, "$PSScriptRoot/RoomTiming.cs")
$temp = Join-Path $PSScriptRoot "BattleSimulation.$PID.tmp.cs"
try {
    if ($Mode -eq 'fixed') {
        # Isolated proposal. No modification to any upstream file, and no epsilon on the observed boundary.
        $src = Get-Content -LiteralPath $sim -Raw -Encoding utf8
        $src = $src.Replace('private float chaseWindowMs, hurtMs, transitionMs,', "private int transitionTicks;`n        private float chaseWindowMs, hurtMs,")
        $src = $src.Replace('transitionMs -= TickMs;', 'transitionTicks--;').Replace('if (transitionMs <= 0)', 'if (transitionTicks <= 0)')
        $src = $src.Replace('hurtMs = chaseWindowMs = transitionMs = 0;', "hurtMs = chaseWindowMs = 0;`n            transitionTicks = 0;")
        $src = $src.Replace('transitionMs = 850;', 'transitionTicks = (int)Math.Round(850d / TickMs);')
        if ($src.Contains('transitionMs') -or !$src.Contains('transitionTicks--;')) { throw 'Rebase the isolated proposal against the new core.' }
        Set-Content -LiteralPath $temp -Value $src -Encoding utf8
        $sources += $temp
    } else { $sources += $sim }
    Add-Type -Path $sources -CompilerOptions '/nowarn:0649,0414,0169'
} finally {
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp }
}
$options = [System.Text.Json.JsonSerializerOptions]::new()
$options.IncludeFields = $true
$cfg = [System.Text.Json.JsonSerializer]::Deserialize((Get-Content -LiteralPath $config -Raw -Encoding utf8),[DnfPixel.Combat.CombatConfig],$options)
$rows = @(foreach ($world in $false,$true) {
    foreach ($scenario in 'normal','saveRetry','inventoryFull') {
        $result = [RoomTiming]::Run($cfg,$world,$scenario)
        [ordered]@{service=if($world){'M3'}else{'M2'};result=$result}
    }
})
$misses = @($rows | Where-Object { $_.result.grants -and !$_.result.exact850ms }).Count
$report = [ordered]@{variant=$Mode;expectedTick=102;expectedMs=850;missedBoundaries=$misses;passed=($misses -eq 0);rows=$rows;sourceHashes=@{upstreamBattle=(Get-FileHash $sim).Hash;adventure=(Get-FileHash $candidate).Hash;config=(Get-FileHash $config).Hash}}
$report | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath "$PSScriptRoot/$Mode.json" -Encoding utf8
Write-Host "$Mode : $misses timing mismatches; $($rows.Count) reward + reentry cases passed."
if ($misses) { exit 2 }
