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

& $Python -m PyInstaller --clean --noconfirm ColorSW-GUI.spec

Write-Host ""
Write-Host "GUI build finished."
Write-Host "Executable folder: $Root\dist\ColorSW-GUI"
Write-Host "Run: $Root\dist\ColorSW-GUI\ColorSW-GUI.exe"

