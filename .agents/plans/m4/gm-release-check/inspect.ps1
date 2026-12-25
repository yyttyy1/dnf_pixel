#requires -Version 7.4
param([string]$Data, [string]$Work, [string]$Old, [string]$Release, [string]$Dev,
      [string]$Fault, [string]$Probe, [string]$Config)
$ErrorActionPreference = 'Stop'
$folder = Get-Item -LiteralPath $Work
$expected = Get-Item -LiteralPath "$PSScriptRoot/../../../tmp/m4-gm-release-check"
if ($folder.LinkType -or $expected.LinkType -or $folder.Name -notlike 'run-*' -or
    $folder.Parent.FullName -ne $expected.FullName -or (Get-Location).Path -ne $folder.FullName) { throw 'Use verify.py' }
$cecil = "$Data/Managed/Unity.Cecil.dll"
Add-Type -Path $cecil
$refs = @(Get-ChildItem -LiteralPath "$PSHOME/ref" -Filter '*.dll' | Select-Object -ExpandProperty FullName)
Add-Type -Path "$PSScriptRoot/Inspect.cs" -ReferencedAssemblies ($refs + $cecil)
if ($Release) {
    [Inspect]::Assembly($Old, $false)
    [Inspect]::Assembly($Release, $false)
} elseif ($Dev) {
    [Inspect]::Assembly($Dev, $true)
} else {
    $src = if ($Fault) { $Fault } else { $Probe }
    $guarded = Join-Path $folder.FullName 'Guarded.dll'
    if (Test-Path -LiteralPath $guarded) { throw 'Fresh probe destination required' }
    [Inspect]::Instrument($src, $guarded)
    $temp = New-Item -ItemType Directory -Path (Join-Path $folder.FullName 'CampaignProfile')
    $before = @{}
    foreach ($file in 'save.json','save.json.bak','save.json.tmp','input.json') {
        $target = Join-Path $temp.FullName $file
        Set-Content -LiteralPath $target -Encoding utf8 -Value "synthetic canary: $file"
        $before[$file] = (Get-FileHash -LiteralPath $target).Hash
    }
    [void][Reflection.Assembly]::LoadFrom($guarded)
    $save = Join-Path $temp.FullName 'save.json'
    if ($Fault) {
        [MemoryProbe]::Run($save)
    } else {
        $opts = [System.Text.Json.JsonSerializerOptions]::new()
        $opts.IncludeFields = $true
        $json = Get-Content -Raw -Encoding utf8 -LiteralPath $Config
        $table = [System.Text.Json.JsonSerializer]::Deserialize($json, [DnfPixel.Combat.CombatConfig], $opts)
        [MemoryProbe]::Run($table, $save)
    }
    $files = @(Get-ChildItem -LiteralPath $temp.FullName -Force)
    if ($files.Count -ne $before.Count) { throw 'Unexpected profile file count' }
    foreach ($item in $files) {
        if ($before[$item.Name] -ne (Get-FileHash -LiteralPath $item.FullName).Hash) { throw "Modified $item" }
    }
    Write-Host 'PASS mock profile, backup, temp and input canaries byte-identical'
}
