@echo off
SETLOCAL EnableDelayedExpansion

echo ============================================================
echo    NovoScreen 4-Chip Analysis Tool
echo ============================================================
echo.

REM Check Docker status
docker info >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo ERROR: Docker is not running!
    echo Please start Docker Desktop first.
    pause
    exit /b 1
)

REM Get Docker memory
FOR /F "tokens=3" %%a IN ('docker system info 2^>nul ^| findstr "Total Memory"') DO SET DOCKER_MEM=%%a
echo Docker Memory: %DOCKER_MEM%
echo.

echo Choose analysis mode:
echo   [1] PARALLEL   - All 4 chips at once (requires 16+ GB Docker RAM) - NOT RECOMMENDED!
echo   [2] PAIRED     - 2 chips at a time (requires 12 GB Docker RAM)
echo   [3] SEQUENTIAL - 1 chip at a time (safest, works with 8 GB) - RECOMMENDED!
echo   [4] AUTO       - Let the script decide based on available memory
echo.

set /p MODE="Enter choice (1-4, default=3): "

IF "%MODE%"=="" SET MODE=3

IF "%MODE%"=="1" (
    echo Starting PARALLEL mode...
    python run_all_chips_optimized.py parallel
) ELSE IF "%MODE%"=="2" (
    echo Starting PAIRED mode...
    python run_all_chips_optimized.py paired
) ELSE IF "%MODE%"=="3" (
    echo Starting SEQUENTIAL mode...
    python run_all_chips_optimized.py sequential
) ELSE (
    echo Starting AUTO mode...
    python run_all_chips_optimized.py
)

echo.
echo ============================================================
echo Analysis completed!
echo ============================================================
pause
