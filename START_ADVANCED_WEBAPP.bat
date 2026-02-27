@echo off
REM ============================================
REM  NovoScreen01 Advanced Web Application
REM  Port 5013 - Vollstaendige Pipeline
REM ============================================

echo ============================================
echo  NovoScreen01 Advanced Web-App
echo ============================================
echo.

REM Check Flask
python -c "import flask" 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo Flask nicht gefunden! Installiere Flask...
    pip install flask
    echo.
)

echo Starte Advanced Web-Server auf Port 5013...
echo.
echo ============================================
echo  Web-Interface verfuegbar unter:
echo  Lokal:    http://localhost:5013
echo  Netzwerk: http://10.50.11.114:5013
echo ============================================
echo.
echo Zugangsdaten:
echo   Benutzername: novogenia
echo   Passwort:     Novo?1415!
echo.
echo Features:
echo   - Datei-Browser zum Suchen von IDATs
echo   - Docker-Container-Management
echo   - 3 Analyse-Modi (Schnell/Standard/Komplett)
echo   - Vollstaendiger 25-Schritt Diagnose-Workflow
echo   - Live-Monitoring mit Echtzeit-Logs
echo   - Multi-Chip-Batch-Processing
echo.
echo Druecken Sie Ctrl+C zum Beenden
echo.

python webapp.py

pause
