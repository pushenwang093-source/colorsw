param(
    [string]$Python = "python",
    [switch]$InstallDependencies
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

if ($InstallDependencies) {
    & $Python -m pip install -r requirements-build.txt
}

& $Python -m PyInstaller --clean --noconfirm ColorSW.spec

Write-Host ""
Write-Host "Build finished."
Write-Host "Executable folder: $Root\dist\ColorSW"
Write-Host "Run help with: $Root\dist\ColorSW\ColorSW.exe --help"

