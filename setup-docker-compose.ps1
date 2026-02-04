# PowerShell script to install docker-compose standalone
# This script installs docker-compose (standalone) to support docker-compose commands

Write-Host "Installing docker-compose standalone..." -ForegroundColor Green

# Get latest version
try {
    $response = Invoke-RestMethod -Uri "https://api.github.com/repos/docker/compose/releases/latest" -ErrorAction Stop
    $version = $response.tag_name
} catch {
    Write-Host "Failed to get latest version, using v2.24.0" -ForegroundColor Yellow
    $version = "v2.24.0"
}

Write-Host "Installing docker-compose version: $version" -ForegroundColor Cyan

# Detect architecture
$arch = if ($env:PROCESSOR_ARCHITECTURE -eq "AMD64" -or $env:PROCESSOR_ARCHITECTURE -eq "x86_64") { "x86_64" } else { "aarch64" }

# Download URL
$downloadUrl = "https://github.com/docker/compose/releases/download/${version}/docker-compose-windows-${arch}.exe"

# Install location
$installDir = "$env:ProgramFiles\Docker"
$installPath = "$installDir\docker-compose.exe"

# Create directory if it doesn't exist
if (-not (Test-Path $installDir)) {
    New-Item -ItemType Directory -Path $installDir -Force | Out-Null
}

Write-Host "Downloading docker-compose from: $downloadUrl" -ForegroundColor Cyan
try {
    Invoke-WebRequest -Uri $downloadUrl -OutFile $installPath -ErrorAction Stop
    Write-Host "Download completed!" -ForegroundColor Green
} catch {
    Write-Host "Failed to download docker-compose: $_" -ForegroundColor Red
    exit 1
}

# Add to PATH if not already there
$currentPath = [Environment]::GetEnvironmentVariable("Path", "Machine")
if ($currentPath -notlike "*$installDir*") {
    Write-Host "Adding $installDir to system PATH..." -ForegroundColor Yellow
    [Environment]::SetEnvironmentVariable("Path", "$currentPath;$installDir", "Machine")
    $env:Path += ";$installDir"
}

# Verify installation
if (Test-Path $installPath) {
    Write-Host "docker-compose installed successfully!" -ForegroundColor Green
    Write-Host "Installation location: $installPath" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Please restart your terminal or run:" -ForegroundColor Yellow
    Write-Host "  `$env:Path += `";$installDir`"" -ForegroundColor Yellow
    Write-Host ""
    
    # Try to get version
    try {
        & $installPath --version
    } catch {
        Write-Host "Note: Please restart your terminal for docker-compose to be available" -ForegroundColor Yellow
    }
} else {
    Write-Host "Installation failed!" -ForegroundColor Red
    exit 1
}
