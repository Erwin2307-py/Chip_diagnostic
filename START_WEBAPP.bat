@echo off
echo ======================================================================
echo     NOVOSCREEN SNP ANALYSE - WEB INTERFACE
echo ======================================================================
echo.
echo Starte Webserver auf Port 5013...
echo.
echo Nach dem Start oeffnen Sie im Browser:
echo     Lokal:    http://localhost:5013
echo     Netzwerk: http://10.50.11.114:5013
echo.
echo Zugangsdaten:
echo     Benutzername: novogenia
echo     Passwort:     Novo?1415!
echo.
echo ======================================================================
echo.

python webapp.py

pause
