@echo off
echo ======================================================================
echo     NOVOSCREEN SNP ANALYSIS - DOCKER CONTAINER
echo ======================================================================
echo.
echo Checking Docker status...
docker ps >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Docker is not running!
    echo Please start Docker Desktop first.
    pause
    exit /b 1
)
echo Docker is running.
echo.

echo Checking for Docker image...
docker images genome-studio-complete -q | findstr . >nul
if %ERRORLEVEL% NEQ 0 (
    echo Docker image not found. Building image...
    echo This may take several minutes...
    docker build -t genome-studio-complete .
    if %ERRORLEVEL% NEQ 0 (
        echo ERROR: Failed to build Docker image!
        pause
        exit /b 1
    )
)
echo Docker image ready.
echo.

echo Starting analysis in Docker container...
echo All processing happens inside the container.
echo.
echo Mount points:
echo   - IDATs:    %cd%\208491470155
echo   - Output:   %cd%\output_idat
echo   - Manifest: %cd%\ManifestFile
echo   - Temp:     %cd%\temp
echo.

docker run --rm ^
  -v "%cd%\208491470155:/data/idats" ^
  -v "%cd%\output_idat:/data/output" ^
  -v "%cd%\ManifestFile:/data/manifest" ^
  -v "%cd%\temp:/data/temp" ^
  genome-studio-complete

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ======================================================================
    echo ANALYSIS COMPLETE!
    echo ======================================================================
    echo.
    echo Results available in: output_idat\
    echo   - snp_results.csv - Complete SNP analysis results
    echo   - analysis_report.json - Detailed analysis report
    echo   - novoscreen_manifest_analysis.json - Manifest structure analysis
    echo.
) else (
    echo.
    echo ======================================================================
    echo ANALYSIS FAILED!
    echo ======================================================================
    echo Check the error messages above.
    echo.
)

pause
