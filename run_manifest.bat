@echo off
REM ============================================
REM  NovoScreen01 Analysis with Manifest
REM ============================================

set "IDAT_DIR=%cd%\208491470155"
set "OUTPUT_DIR=%cd%\output_idat"
set "MANIFEST_DIR=%cd%\ManifestFile"

echo ============================================
echo  NovoScreen01 SNP Analysis
echo ============================================
echo.
echo IDAT: %IDAT_DIR%
echo Manifest: %MANIFEST_DIR%\NovoScreen01_20032937X376089_A2.csv
echo Output: %OUTPUT_DIR%
echo.

REM Create output directory
if not exist "%OUTPUT_DIR%" mkdir "%OUTPUT_DIR%"

echo Starting Docker analysis...
echo.

docker run --rm ^
    -v "%IDAT_DIR%:/data/idats" ^
    -v "%OUTPUT_DIR%:/data/output" ^
    -v "%MANIFEST_DIR%:/data/manifest" ^
    genome-studio-complete ^
    python /analysis/genome_studio_with_manifest.py ^
    --idat-dir /data/idats ^
    --output /data/output ^
    --manifest /data/manifest/NovoScreen01_20032937X376089_A2.csv

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ============================================
    echo  SUCCESS!
    echo ============================================
    echo.
    echo Results in: %OUTPUT_DIR%
    echo.

    REM Run shift analysis
    echo Running shift analysis...
    python analyze_shifts.py --results-dir output_idat
) else (
    echo.
    echo ============================================
    echo  FAILED!
    echo ============================================
)

echo.
pause
