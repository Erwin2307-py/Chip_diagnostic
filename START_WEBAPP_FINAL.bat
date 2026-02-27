@echo off
echo ======================================================================
echo     NOVOSCREEN SNP ANALYSE - WEB INTERFACE (Port 5013)
echo ======================================================================
echo.
echo Starte Webserver...
echo.
echo Nach dem Start oeffnen Sie im Browser:
echo     Lokal:    http://localhost:5013
echo     Netzwerk: http://10.50.11.114:5013
echo.
echo Zugangsdaten:
echo     Benutzername: novogenia
echo     Passwort:     Novo?1415!
echo.
echo Features:
echo   - Datei-Browser zum Suchen von IDATs
echo   - Live-Analyse-Monitoring
echo   - 3 Pipeline-Modi (Mode 1/2/3)
echo   - Vollstaendiger Diagnose-Workflow
echo   - Multi-Chip-Unterstuetzung
echo.
echo ======================================================================
echo.

python webapp.py

pause
