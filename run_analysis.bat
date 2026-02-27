@echo off
REM ============================================
REM  Genome Studio - Direct Analysis
REM ============================================

set "IDAT_DIR=%cd%\208491470155"
set "OUTPUT_DIR=%cd%\output_idat"

echo ============================================
echo  Genome Studio Analysis
echo ============================================
echo.
echo IDAT Directory: %IDAT_DIR%
echo Output Directory: %OUTPUT_DIR%
echo.

REM Create output directory
if not exist "%OUTPUT_DIR%" mkdir "%OUTPUT_DIR%"

echo Starting Docker container...
echo.

docker run -it --rm ^
    -v "%IDAT_DIR%:/data/idats" ^
    -v "%OUTPUT_DIR%:/data/output" ^
    genome-studio-complete ^
    python /analysis/genome_studio_complete.py ^
    --tool mepylome ^
    --idat-dir /data/idats ^
    --output /data/output

echo.
echo ============================================
echo  Analysis Complete!
echo ============================================
echo.
echo Results saved to: %OUTPUT_DIR%
echo.
pause
