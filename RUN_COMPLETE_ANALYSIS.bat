@echo off
REM ============================================
REM  COMPLETE NOVOSCREEN01 ANALYSIS
REM ============================================

echo ============================================
echo  NovoScreen01 Complete Pipeline
echo ============================================
echo.

set "BASE_DIR=%cd%"
set "IDAT_DIR=%cd%\208491470155"
set "OUTPUT_DIR=%cd%\output_idat"
set "MANIFEST_DIR=%cd%\ManifestFile"

echo Step 1: Docker Build
echo ============================================
docker build -t genome-studio-complete .

echo.
echo Step 2: Clean Output
echo ============================================
if exist "%OUTPUT_DIR%" rmdir /s /q "%OUTPUT_DIR%"
mkdir "%OUTPUT_DIR%"

echo.
echo Step 3: Running SNP Analysis (Low Memory)
echo ============================================
docker run --rm ^
    -v "%IDAT_DIR%:/data/idats" ^
    -v "%OUTPUT_DIR%:/data/output" ^
    -v "%MANIFEST_DIR%:/data/manifest" ^
    genome-studio-complete ^
    python /analysis/genome_studio_lowmem.py ^
    --idat-dir /data/idats ^
    --output /data/output ^
    --manifest /data/manifest/NovoScreen01_20032937X376089_A2.csv

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: SNP Analysis failed!
    pause
    exit /b 1
)

echo.
echo Step 4: Advanced Shift Analysis
echo ============================================
python advanced_shift_analysis.py --results-dir output_idat

echo.
echo Step 5: Generate Enhanced HTML Dashboard
echo ============================================
python generate_enhanced_dashboard.py --results-dir output_idat

echo.
echo ============================================
echo  ANALYSIS COMPLETE!
echo ============================================
echo.
echo Results:
echo   - SNP Results: %OUTPUT_DIR%\snp_analysis\
echo   - Shift Analysis: %OUTPUT_DIR%\advanced_shift_analysis\
echo   - HTML Dashboard: %OUTPUT_DIR%\dashboard_enhanced.html
echo.
echo Open dashboard_enhanced.html in your browser!
echo.

start "" "%OUTPUT_DIR%\dashboard_enhanced.html"

pause
