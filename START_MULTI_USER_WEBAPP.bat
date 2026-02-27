@echo off
REM ============================================
REM NovoScreen Multi-User Web Application
REM Port 5013 mit Benutzer-Isolierung
REM ============================================

echo ================================================================================
echo NOVOSCREEN - MULTI-USER WEB APPLICATION
echo ================================================================================
echo.
echo Diese Web-Oberflaeche:
echo   - Authentifizierung fuer alle Benutzer (novogenia / Novo?1415!)
echo   - Erstellt automatisch Docker-Container fuer Analysen
echo   - Isoliert alle Benutzer-Sessions voneinander
echo   - Verwaltet Container und Ports automatisch
echo.
echo Benutzer-Zugriff:
echo   Lokal:    http://localhost:5013
echo   Netzwerk: http://10.50.11.114:5013
echo.
echo Zugangsdaten:
echo   Benutzername: novogenia
echo   Passwort:     Novo?1415!
echo.
echo Features:
echo   - Multi-Chip-Batch-Processing
echo   - Live-Analyse-Monitoring
echo   - Docker-Container-Management
echo   - 25-Schritt vollstaendige Pipeline
echo   - Sample QC Status Dashboard
echo.
echo HINWEIS: Firewall-Regeln muessen aktiviert sein!
echo          Fuehren Sie ENABLE_MULTI_USER_FIREWALL.bat als Admin aus.
echo.
echo ================================================================================
echo.

python webapp.py

pause
