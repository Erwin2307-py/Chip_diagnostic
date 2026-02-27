@echo off
echo ======================================================================
echo     NOVOSCREEN WEB-INTERFACE - NETZWERKZUGRIFF AKTIVIEREN
echo ======================================================================
echo.
echo Dieses Script erstellt eine Windows Firewall-Regel,
echo damit Kollegen im Firmennetzwerk auf die Webseite zugreifen koennen.
echo.
echo ACHTUNG: Dieses Script muss als Administrator ausgefuehrt werden!
echo.
pause

echo.
echo Erstelle Firewall-Regel fuer Port 5013...
echo.

netsh advfirewall firewall delete rule name="NovoScreen WebApp" >nul 2>&1

netsh advfirewall firewall add rule name="NovoScreen WebApp (Port 5013)" dir=in action=allow protocol=TCP localport=5013 profile=domain,private

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ======================================================================
    echo ERFOLG!
    echo ======================================================================
    echo.
    echo Firewall-Regel wurde erstellt.
    echo.
    echo Kollegen koennen jetzt zugreifen auf:
    echo     Lokal:    http://localhost:5013
    echo     Netzwerk: http://10.50.11.114:5013
    echo.
    echo Zugangsdaten:
    echo     Benutzername: novogenia
    echo     Passwort:     Novo?1415!
    echo.
    echo WICHTIG:
    echo - Stellen Sie sicher, dass die Webapp laeuft (START_WEBAPP.bat)
    echo - Teilen Sie Ihren Kollegen die URL mit
    echo - Teilen Sie Ihren Kollegen die Zugangsdaten mit
    echo - Die Docker-Analyse laeuft weiterhin auf Ihrem Rechner
    echo.
) else (
    echo.
    echo ======================================================================
    echo FEHLER!
    echo ======================================================================
    echo.
    echo Die Firewall-Regel konnte nicht erstellt werden.
    echo.
    echo Moegliche Ursachen:
    echo - Script wurde nicht als Administrator ausgefuehrt
    echo - Firewall ist von der IT-Abteilung gesperrt
    echo.
    echo LOESUNG:
    echo 1. Rechtsklick auf diese Datei
    echo 2. "Als Administrator ausfuehren" waehlen
    echo.
    echo Falls das nicht funktioniert, kontaktieren Sie Ihre IT-Abteilung.
    echo.
)

pause
