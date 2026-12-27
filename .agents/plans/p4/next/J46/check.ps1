#requires -Version 7.4
param([string]$Candidate = "$PSScriptRoot/../../../../tmp/p4-j16/Project")
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath $Candidate).Path
$runtime = "$project/Assets/Campaign/Runtime"
$sources = @(
    foreach ($part in 'Combat','Progression','World','SoloTrial') {
        Get-ChildItem -LiteralPath "$runtime/$part" -Filter '*.cs' -File
    }
    foreach ($unit in 'Adventure/CampaignTables','Features/boss1/GateBellFight','Input/InputActionCatalog','Input/InputKey') {
        Get-Item -LiteralPath "$runtime/$unit.cs"
    }
    Get-Item -LiteralPath "$PSScriptRoot/Projection.cs", "$PSScriptRoot/Probe.cs"
)
Add-Type -Path $sources.FullName -CompilerOptions '/nowarn:0649,0414'
[J46Probe]::Run("$project/Assets/Data/Campaign.json", "$PSScriptRoot/visuals.csv")
python -B "$PSScriptRoot/frames.py" --candidate $project
if ($LASTEXITCODE -ne 0) { throw 'Pose contract check failed' }
