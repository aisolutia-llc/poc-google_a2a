@echo off
REM Batch script to install docker-compose standalone for Windows
REM This script installs docker-compose (standalone) to support docker-compose commands

echo Installing docker-compose standalone...

REM Get latest version (simplified - using fixed version for batch)
set VERSION=v2.24.0

REM Detect architecture
if "%PROCESSOR_ARCHITECTURE%"=="AMD64" (
    set ARCH=x86_64
) else (
    set ARCH=aarch64
)

echo Installing docker-compose version: %VERSION%

REM Download URL
set DOWNLOAD_URL=https://github.com/docker/compose/releases/download/%VERSION%/docker-compose-windows-%ARCH%.exe

REM Install location
set INSTALL_DIR=%ProgramFiles%\Docker
set INSTALL_PATH=%INSTALL_DIR%\docker-compose.exe

REM Create directory
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"

echo Downloading docker-compose...
powershell -Command "Invoke-WebRequest -Uri '%DOWNLOAD_URL%' -OutFile '%INSTALL_PATH%'"

if not exist "%INSTALL_PATH%" (
    echo Failed to download docker-compose
    exit /b 1
)

REM Add to PATH
setx PATH "%PATH%;%INSTALL_DIR%" /M >nul 2>&1

echo.
echo docker-compose installed successfully!
echo Installation location: %INSTALL_PATH%
echo.
echo Please restart your terminal for docker-compose to be available in PATH
echo.
