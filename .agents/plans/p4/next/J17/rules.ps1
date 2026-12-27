$label = if ($Observe) {'trace'} elseif ($Extra) {'extra'} else {'clean'}
$out = (New-Item -ItemType Directory -Path $label).FullName
if ($Observe -or $Extra) {
    $source = if ($Observe) {'observe'} else {'samples'}
    $hooks = Get-ChildItem -LiteralPath $source -Filter '*.cs'
    $files = @($files | Where-Object {$_.Name -notin $hooks.Name}) + $hooks
}
Get-FileHash -LiteralPath $files.FullName | Select-Object Path,Hash | ConvertTo-Json | Set-Content -LiteralPath "$out/compiled.json" -Encoding UTF8
Add-Type -Path $files.FullName -CompilerOptions '/nowarn:0649,0414'
$plans = (Get-Content -Encoding UTF8 -Raw -LiteralPath 'route.json' | ConvertFrom-Json).runs
if ($plans.Count -ne 3) {throw 'Missing replay plans'}
[DnfPixel.Adventure.M4Game]::Init($out)
if ($Extra) {
    $json = 'Project/Assets/Data/Campaign.json'
    [RouteProbe]::Run((New-Item -ItemType Directory -Path "$out/backtrack").FullName,$json)
    [RescueProbe]::Run((New-Item -ItemType Directory -Path "$out/rescue").FullName,$json,$plans[0].operations)
    foreach ($plan in $plans) {
        [DnfPixel.Adventure.M4Game]::Samples($out,$plan.template,$plan.preset,$plan.operations,$plan.checkpoints.key,$plan.checkpoints.level,$plan.checkpoints.xp)
    }
    return
}
if ($Observe) {[RescueProbe]::InitJ02($out)}
foreach ($plan in $plans) {
    [DnfPixel.Adventure.M4Game]::PlayRoutes($out,$plan.template,$plan.preset,$plan.operations,$plan.checkpoints.key,$plan.checkpoints.level,$plan.checkpoints.xp)
}
if ($Observe) {[RescueProbe]::Cases()}
