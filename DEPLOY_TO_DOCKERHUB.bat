@echo off
SETLOCAL EnableDelayedExpansion

echo ============================================================
echo    NovoScreen - Push to Docker Hub
echo ============================================================
echo.

set /p USERNAME="Docker Hub Username: "
set /p REPO="Repository name (default: novoscreen-snp-analysis): "

if "%REPO%"=="" set REPO=novoscreen-snp-analysis

echo.
echo Logging into Docker Hub...
docker login

if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Docker Hub login failed!
    pause
    exit /b 1
)

echo.
echo Tagging image...
docker tag genome-studio-complete %USERNAME%/%REPO%:latest
docker tag genome-studio-complete %USERNAME%/%REPO%:v3.0

echo.
echo Pushing to Docker Hub...
docker push %USERNAME%/%REPO%:latest
docker push %USERNAME%/%REPO%:v3.0

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ============================================================
    echo SUCCESS! Image pushed to Docker Hub
    echo ============================================================
    echo.
    echo Users can now pull with:
    echo   docker pull %USERNAME%/%REPO%:latest
    echo.
    echo Docker Hub URL:
    echo   https://hub.docker.com/r/%USERNAME%/%REPO%
) else (
    echo.
    echo ERROR: Push failed!
)

pause
