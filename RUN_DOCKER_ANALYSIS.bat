@echo off
REM ============================================
REM  Run NovoScreen01 Docker Analysis
REM ============================================

echo ============================================
echo  NovoScreen01 Docker Analysis
echo ============================================
echo.

set IDAT_DIR=C:\Users\ErwinSchimak\Desktop\genome_studio_docker\208491470155
set OUTPUT_DIR=C:\Users\ErwinSchimak\Desktop\genome_studio_docker\output_idat
set MANIFEST_DIR=C:\Users\ErwinSchimak\Desktop\genome_studio_docker\ManifestFile
set MANIFEST_FILE=NovoScreen01_20032937X376089_A2.csv

echo Starting Docker container...
echo.

docker run --rm ^
  -v "%IDAT_DIR%:/data/idats" ^
  -v "%OUTPUT_DIR%:/data/output" ^
  -v "%MANIFEST_DIR%:/data/manifest" ^
  genome-studio-complete ^
  python /analysis/genome_studio_lowmem.py ^
  --idat-dir /data/idats ^
  --output /data/output ^
  --manifest /data/manifest/%MANIFEST_FILE%

echo.
echo ============================================
echo  Analysis Complete
echo ============================================
echo.

pause
