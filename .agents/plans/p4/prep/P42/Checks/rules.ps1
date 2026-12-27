$ErrorActionPreference = 'Stop'
$packRoot = Split-Path $PSScriptRoot -Parent
$src = @("$packRoot/Runtime/MistContract.cs", "$packRoot/Runtime/MistVoyage.cs", "$PSScriptRoot/VoyageChecks.cs")
Add-Type -Path $src -CompilerOptions '/langversion:9.0'
[VoyageChecks]::Verify("$packRoot/Masks")
