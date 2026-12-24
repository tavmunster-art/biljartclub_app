param(
    [string]$AppName = "BiljartClubApp",
    [switch]$MigrationOnly,
    [switch]$Installed
)

$ErrorActionPreference = "Stop"

$dataDir = $PSScriptRoot
$tournament = $AppName -eq "BiljartToernooiApp"
$userDataFolder = if ($tournament) { "ToernooiApp" } else { "ClubApp" }
$storageRoot = if ($env:BILJART_STORAGE_ROOT) { $env:BILJART_STORAGE_ROOT } else { "C:\BiljartClub" }
$userDataDir = Join-Path $storageRoot $userDataFolder
$legacyRoot = Join-Path $env:USERPROFILE "BiljartClup"
$legacyDataDir = $legacyRoot
if ($tournament) { $legacyDataDir = Join-Path $legacyDataDir "ToernooiApp" }
$passwordFile = Join-Path $userDataDir "coordinator.password"
$secretFile = Join-Path $userDataDir "session.secret"

if (-not $Installed) {
    New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
    New-Item -ItemType Directory -Force -Path (Join-Path $dataDir "instance") | Out-Null
    $instanceDir = Join-Path $dataDir "instance"
    & icacls $instanceDir /grant "*S-1-5-32-545:(OI)(CI)M" /T /C | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Kan de toegangsrechten van de database niet instellen." }
}
New-Item -ItemType Directory -Force -Path (Join-Path $userDataDir "Backups") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $userDataDir "Rapporten") | Out-Null

function Copy-IfMissing([string]$Source, [string]$Destination) {
    if (-not (Test-Path -LiteralPath $Source -PathType Leaf)) { return }
    if (Test-Path -LiteralPath $Destination -PathType Leaf) { return }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Destination) | Out-Null
    [System.IO.File]::Copy($Source, $Destination, $false)
}

foreach ($folder in @("Backups", "Rapporten")) {
    $sourceFolder = Join-Path $legacyDataDir $folder
    if (Test-Path -LiteralPath $sourceFolder -PathType Container) {
        Get-ChildItem -LiteralPath $sourceFolder -File -Recurse | ForEach-Object {
            $relative = $_.FullName.Substring($sourceFolder.Length).TrimStart('\')
            Copy-IfMissing $_.FullName (Join-Path (Join-Path $userDataDir $folder) $relative)
        }
    }
}

foreach ($fileName in @("coordinator.password", "session.secret")) {
    $destination = Join-Path $userDataDir $fileName
    Copy-IfMissing (Join-Path $legacyDataDir $fileName) $destination
    Copy-IfMissing (Join-Path $dataDir $fileName) $destination
    if ($env:PROGRAMDATA) {
        Copy-IfMissing (Join-Path (Join-Path $env:PROGRAMDATA "BiljartClubApp") $fileName) $destination
    }
}
$sharedPlayers = Join-Path $storageRoot "biljartspelers.csv"
if (-not (Test-Path -LiteralPath $sharedPlayers)) {
    $snapshotCandidates = @(
        (Join-Path (Join-Path $storageRoot "ClubApp") "biljartspelers.csv"),
        (Join-Path $storageRoot "toernooi_spelers.csv"),
        (Join-Path $legacyRoot "biljartspelers.csv"),
        (Join-Path $legacyRoot "toernooi_spelers.csv")
    )
    $existingSnapshots = foreach ($candidate in $snapshotCandidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            Get-Item -LiteralPath $candidate
        }
    }
    $latestSnapshot = $existingSnapshots | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
    if ($latestSnapshot) { Copy-IfMissing $latestSnapshot.FullName $sharedPlayers }
}

if (-not (Test-Path $passwordFile)) {
    $password = -join ((33..126) | Get-Random -Count 16 | ForEach-Object {[char]$_})
    Set-Content -Path $passwordFile -Value $password -Encoding UTF8
}

if (-not (Test-Path $secretFile)) {
    $secret = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 64 | ForEach-Object {[char]$_})
    Set-Content -Path $secretFile -Value $secret -Encoding UTF8
}

if ($MigrationOnly) { return }

$currentPassword = (Get-Content -Path $passwordFile -Raw).Trim()
$message = "Coordinator wachtwoord:`n`n$currentPassword`n`nOpgeslagen in: $passwordFile`n`nBewaar dit wachtwoord."
Add-Type -AssemblyName PresentationFramework
[System.Windows.MessageBox]::Show($message, $AppName) | Out-Null
Write-Host ""
Write-Host "Coordinator wachtwoord: $currentPassword" -ForegroundColor Yellow
Write-Host "Opgeslagen in: $passwordFile" -ForegroundColor Cyan
Write-Host ""

Read-Host "Druk op Enter om af te sluiten"