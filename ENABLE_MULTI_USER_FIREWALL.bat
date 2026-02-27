@echo off
REM Firewall-Regeln für Multi-User System
REM ADMIN-RECHTE ERFORDERLICH!

echo ================================================================================
echo NOVOSCREEN - FIREWALL REGELN FÜR MULTI-USER SYSTEM
echo ================================================================================
echo.
echo Diese Batch-Datei erstellt Firewall-Regeln für:
echo   - Port 5013: Multi-User Web-Oberfläche (webapp.py)
echo   - Ports 6000-6100: Benutzer-Container
echo.
echo ACHTUNG: Erfordert Administrator-Rechte!
echo.
pause

REM Port 5013 für Haupt-Web-App
echo.
echo [1/2] Erstelle Regel für Port 5013 (Multi-User Web-App)...
netsh advfirewall firewall delete rule name="NovoScreen Multi-User WebApp" >nul 2>&1

netsh advfirewall firewall add rule ^
    name="NovoScreen Multi-User WebApp" ^
    dir=in ^
    action=allow ^
    protocol=TCP ^
    localport=5013 ^
    profile=domain,private ^
    enable=yes

if %errorlevel% equ 0 (
    echo [OK] Port 5013 freigegeben
) else (
    echo [FEHLER] Konnte Port 5013 nicht freigeben
)

REM Ports 6000-6100 für Benutzer-Container
echo.
echo [2/2] Erstelle Regel für Ports 6000-6100 (Benutzer-Container)...
netsh advfirewall firewall delete rule name="NovoScreen User Container Ports" >nul 2>&1

netsh advfirewall firewall add rule ^
    name="NovoScreen User Container Ports" ^
    dir=in ^
    action=allow ^
    protocol=TCP ^
    localport=6000-6100 ^
    profile=domain,private ^
    enable=yes

if %errorlevel% equ 0 (
    echo [OK] Ports 6000-6100 freigegeben
) else (
    echo [FEHLER] Konnte Ports 6000-6100 nicht freigeben
)

echo.
echo ================================================================================
echo ZUSAMMENFASSUNG
echo ================================================================================
echo.
echo Folgende URLs sind jetzt im Firmennetzwerk erreichbar:
echo.
echo Haupt-Web-Interface (Port 5013):
echo   Lokal:    http://localhost:5013
echo   Netzwerk: http://10.50.11.114:5013
echo.
echo Zugangsdaten:
echo   Benutzername: novogenia
echo   Passwort:     Novo?1415!
echo.
echo Benutzer-Container (automatisch zugewiesen):
echo   http://10.50.11.114:6000
echo   http://10.50.11.114:6001
echo   etc.
echo.
echo ================================================================================
echo.
pause
