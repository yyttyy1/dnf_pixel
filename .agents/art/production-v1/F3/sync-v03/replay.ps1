#requires -Version 7.1
$ErrorActionPreference = "Stop"
$root=(Resolve-Path "$PSScriptRoot/../../../../..").Path
$turns="$root/.agents/plans/m4/enemy-turns"
$src="$root/Assets/Scripts"
# Observe the candidate without touching upstream code or its replay files.
$test=Get-Content "$turns/EnemyTurnsTests.cs" -Raw -Encoding utf8
$needle="b.Tick(cmd);"
if ($test.IndexOf($needle) -lt 0) {throw "Review upstream loop"}
$test=$test.Insert($test.IndexOf($needle)+$needle.Length," F3Samples.Push(test,t,b);")
$instrumented=Join-Path $PSScriptRoot "instrumented.tmp.cs"
try {
    [IO.File]::WriteAllText($instrumented, $test)
    $files=@(
        Get-ChildItem "$src/Combat/*.cs","$src/World/*.cs","$src/Progression/*.cs" -File -Exclude "EnemyBrain.cs"
        Get-Item "$turns/edit/Assets/Scripts/Combat/EnemyBrain.cs","$turns/BellTurnsTests.cs",$instrumented,"$PSScriptRoot/Samples.cs"
    )
    Add-Type -Path $files.FullName
    $options=[System.Text.Json.JsonSerializerOptions]::new()
    $options.IncludeFields=$true
    $cfg=[System.Text.Json.JsonSerializer]::Deserialize((Get-Content "$root/Assets/Data/CombatConfig.json" -Raw -Encoding utf8),[DnfPixel.Combat.CombatConfig],$options)
    $log=[EnemyTurnsTests]::Replay($cfg,$false)
    $bells=[BellTurnsTests]::Replay($cfg,$false)
    foreach($name in @("after","after-bell")){
        $got=if($name -eq "after"){$log}else{$bells}
        if($got.Replace("`r","").TrimEnd() -cne (Get-Content "$turns/$name.csv" -Raw -Encoding utf8).Replace("`r","").TrimEnd()) {throw "Observed events drifted: $name"}
    }
    [F3Samples]::Save("$PSScriptRoot/samples.json")
} finally {
    if (Test-Path -LiteralPath $instrumented) { Remove-Item -LiteralPath $instrumented }
}
