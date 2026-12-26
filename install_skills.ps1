$ErrorActionPreference = "Stop"
$src = Join-Path $PSScriptRoot "skills"
$dst = Join-Path $env:USERPROFILE ".gemini\antigravity\skills"
New-Item -ItemType Directory -Force -Path $dst | Out-Null

Get-ChildItem $src -Directory | ForEach-Object {
    $target = Join-Path $dst $_.Name
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    Copy-Item (Join-Path $_.FullName "*") $target -Recurse -Force
    Write-Host "Installed skill: $($_.Name) -> $target"
}
Write-Host "All skills installed! Restart or open a new Antigravity chat to use them."
