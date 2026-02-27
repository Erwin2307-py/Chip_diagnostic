@echo off
echo ======================================================================
echo BUILDING DATA DOCKER IMAGES
echo ======================================================================
echo.
echo Diese Images speichern die Referenz-Daten in Docker statt auf der Festplatte.
echo Nach dem Build koennen die lokalen Dateien geloescht werden!
echo.
echo Images:
echo   1. illumina-manifests    (~1.1 GB) - Alle Illumina Manifeste
echo   2. reference-idats-epic  (~5.8 GB) - EPIC Referenz-IDATs (GSE125105)
echo   3. reference-idats-450k  (~5.1 GB) - 450K Referenz-IDATs (GSE51032)
echo.
echo ======================================================================

cd /d "%~dp0"

echo.
echo [1/3] Building illumina-manifests...
docker build -t illumina-manifests -f Dockerfile.manifests .
if %ERRORLEVEL% NEQ 0 (
    echo FEHLER beim Build von illumina-manifests!
    pause
    exit /b 1
)

echo.
echo [2/3] Building reference-idats-epic (GSE125105)...
echo       Dies kann einige Minuten dauern (~5.8 GB)...
docker build -t reference-idats-epic -f Dockerfile.reference-epic .
if %ERRORLEVEL% NEQ 0 (
    echo FEHLER beim Build von reference-idats-epic!
    pause
    exit /b 1
)

echo.
echo [3/3] Building reference-idats-450k (GSE51032)...
echo       Dies kann einige Minuten dauern (~5.1 GB)...
docker build -t reference-idats-450k -f Dockerfile.reference-450k .
if %ERRORLEVEL% NEQ 0 (
    echo FEHLER beim Build von reference-idats-450k!
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo ALLE IMAGES ERFOLGREICH GEBAUT!
echo ======================================================================
echo.
echo Docker Images:
docker images | findstr "illumina-manifests reference-idats"
echo.
echo ======================================================================
echo NUTZUNG:
echo ======================================================================
echo.
echo Die Daten koennen nun als Volumes verwendet werden:
echo.
echo   # Manifeste mounten:
echo   docker run --volumes-from illumina-manifests ...
echo.
echo   # Oder mit docker cp extrahieren:
echo   docker create --name manifest-data illumina-manifests
echo   docker cp manifest-data:/data/illumina_manifest ./manifests_extracted
echo   docker rm manifest-data
echo.
echo ======================================================================
echo LOKALE DATEIEN LOESCHEN (OPTIONAL):
echo ======================================================================
echo.
echo Nach erfolgreichem Build kannst du die lokalen Dateien loeschen:
echo   - manifests\              (~1.1 GB)
echo   - reference_idats\        (~11 GB)
echo   - *.tar Dateien           (~11 GB)
echo.
echo Gesamtersparnis: ~23 GB auf der Festplatte!
echo Die Daten bleiben in Docker gespeichert.
echo.
pause
