# NEXORA Video Studio bootstrap (Windows)
# Clones the reviewed MIT-licensed primary engine and asks before running its installer.
$ErrorActionPreference = 'Stop'
$RepoUrl = 'https://github.com/itsPremkumar/Automated-Video-Generator.git'
$Target = Join-Path $PSScriptRoot 'engine'

Write-Host 'NEXORA Video Studio - free-first setup' -ForegroundColor Cyan
Write-Host 'Primary engine: Automated-Video-Generator (MIT)'
Write-Host 'No paid API keys or paid services are configured by this bootstrap.'
Write-Host ''

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host 'Git is required. Install Git for Windows, then run this script again.' -ForegroundColor Yellow
    exit 1
}

if (-not (Test-Path (Join-Path $Target '.git'))) {
    if (Test-Path $Target) {
        Write-Host "Target folder exists but is not a Git checkout: $Target" -ForegroundColor Red
        exit 1
    }
    git clone $RepoUrl $Target
    if ($LASTEXITCODE -ne 0) { throw 'Git clone failed.' }
} else {
    Write-Host 'Engine checkout already exists; leaving it unchanged.' -ForegroundColor Green
}

Write-Host ''
Write-Host 'The upstream launcher may install Node.js/Python and npm/Python dependencies.'
Write-Host 'Review upstream code first if you want to inspect every install step.'
$answer = Read-Host 'Run the upstream setup launcher now? Type YES to continue'
if ($answer -cne 'YES') {
    Write-Host "Engine cloned. To start later, open: $Target"
    Write-Host 'Then run Start-Automated-Video-Generator.bat from that folder.'
    exit 0
}

$launcher = Join-Path $Target 'Start-Automated-Video-Generator.ps1'
if (-not (Test-Path $launcher)) { throw 'Expected upstream launcher was not found.' }
& $launcher
exit $LASTEXITCODE
