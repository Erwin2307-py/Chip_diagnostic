@echo off
REM ============================================
REM  Generate Enhanced Dashboard Only
REM  (Use if analysis already completed)
REM ============================================

echo ============================================
echo  Enhanced Dashboard Generator
echo ============================================
echo.

set "OUTPUT_DIR=%cd%\output_idat"

if not exist "%OUTPUT_DIR%\snp_analysis\snp_results.csv" (
    echo ERROR: SNP results not found!
    echo Please run analysis first: RUN_ANALYSIS_PYTHON.py
    echo.
    pause
    exit /b 1
)

echo Generating enhanced dashboard...
echo.

python generate_enhanced_dashboard.py --results-dir output_idat

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Dashboard generation failed!
    pause
    exit /b 1
)

echo.
echo ============================================
echo  DASHBOARD CREATED!
echo ============================================
echo.
echo Opening: %OUTPUT_DIR%\dashboard_enhanced.html
echo.

start "" "%OUTPUT_DIR%\dashboard_enhanced.html"

pause
