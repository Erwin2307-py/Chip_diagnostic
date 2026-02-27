@echo off
echo ============================================
echo  Genome Studio Container Starter
echo ============================================
echo.

set /p IDAT="IDAT-Verzeichnis: "
set /p OUTPUT="Output-Verzeichnis: "

if not exist "%OUTPUT%" mkdir "%OUTPUT%"

echo.
echo Starte Container...
echo.

docker run -it --rm ^
    -v "%IDAT%:/data/idats" ^
    -v "%OUTPUT%:/data/output" ^
    genome-studio-complete

echo.
echo Fertig!
pause
