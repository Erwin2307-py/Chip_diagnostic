# NEUSTART ANLEITUNG - NovoScreen SNP Analysis Pipeline

## Aktueller Stand (15.12.2025)

### Was bereits erledigt wurde:
- [x] Docker C: Speicher freigegeben (~58 GB VHDX gelöscht)
- [x] C: hat jetzt ~65 GB frei (vorher nur 10 GB)
- [x] Docker Desktop neu gestartet
- [x] genome-studio-complete Docker Image erfolgreich gebaut

### Was noch zu tun ist:
- [ ] Projekt von OneDrive auf D: kopieren
- [ ] Container auf Docker Hub hochladen (novogenia Space)

---

## SCHRITT 1: Nach dem Neustart

### 1.1 Docker Desktop starten
- Docker Desktop manuell starten
- Warten bis Docker vollständig läuft (grünes Icon)

### 1.2 Docker Image prüfen
```cmd
set DOCKER_API_VERSION=1.44
docker images genome-studio-complete
```

**Falls das Image NICHT vorhanden ist**, neu bauen:
```cmd
cd "C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)\genome_studio_docker"
set DOCKER_API_VERSION=1.44
docker build -t genome-studio-complete .
```
(Dauert ca. 5-10 Minuten)

---

## SCHRITT 2: Projekt auf D: kopieren

### 2.1 Zielordner erstellen
```cmd
mkdir D:\genome_studio_docker
```

### 2.2 Projekt kopieren
```cmd
xcopy /E /I /Y "C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)\genome_studio_docker" "D:\genome_studio_docker"
```

### 2.3 Ab jetzt von D: arbeiten
```cmd
cd D:\genome_studio_docker
```

---

## SCHRITT 3: Docker Hub Push

### 3.1 Bei Docker Hub anmelden
```cmd
docker login
```
(Username und Passwort eingeben)

### 3.2 Image taggen für Docker Hub
```cmd
:: Ersetze DOCKERHUB_USER mit deinem Docker Hub Benutzernamen (z.B. novogenia)
docker tag genome-studio-complete DOCKERHUB_USER/genome-studio-complete:latest
docker tag genome-studio-complete DOCKERHUB_USER/genome-studio-complete:v1.0
```

### 3.3 Image hochladen
```cmd
docker push DOCKERHUB_USER/genome-studio-complete:latest
docker push DOCKERHUB_USER/genome-studio-complete:v1.0
```

---

## SCHRITT 4: Webapp starten (optional)

### Von D: aus starten:
```cmd
cd D:\genome_studio_docker
python webapp.py
```

Dann im Browser öffnen: http://localhost:5013

---

## Wichtige Pfade

| Was | Pfad |
|-----|------|
| Projekt (OneDrive) | `C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)\genome_studio_docker` |
| Projekt (D: - NEU) | `D:\genome_studio_docker` |
| Manifeste | `D:\manifeste` |
| Manifest Container | `D:\illumina_manifests_container` |
| IDAT Daten | `C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)\DAten\N10L6194\` |

---

## Docker Befehle Referenz

```cmd
:: Docker API Version setzen (WICHTIG bei Windows!)
set DOCKER_API_VERSION=1.44

:: Images auflisten
docker images

:: Container auflisten
docker ps -a

:: Image bauen
docker build -t genome-studio-complete .

:: Analyse starten
docker run --rm ^
  -v "D:\idats:/data/idats" ^
  -v "D:\output:/data/output" ^
  -v "D:\genome_studio_docker\ManifestFile:/data/manifest" ^
  genome-studio-complete

:: Image auf Docker Hub pushen
docker push DOCKERHUB_USER/genome-studio-complete:latest
```

---

## Für Claude Code zum Fortsetzen

**Kontext für die nächste Session:**

1. Arbeitsverzeichnis: `D:\genome_studio_docker` (nach Kopieren)
2. Docker Image: `genome-studio-complete` (muss evtl. neu gebaut werden)
3. Nächste Aufgaben:
   - Projekt auf D: kopieren
   - Docker Hub Login
   - Image taggen und pushen
4. Docker Hub User: [HIER EINTRAGEN nach Login]

**Befehl zum Starten der nächsten Session:**
```
Wir haben vor dem Neustart das genome-studio-complete Docker Image gebaut.
Bitte:
1. Prüfe ob das Docker Image noch existiert
2. Kopiere das Projekt auf D:\genome_studio_docker
3. Pushe das Image auf Docker Hub
```

---

## Alte Dateien zum Löschen (optional, spart Speicher)

Nach erfolgreichem Setup auf D: können diese gelöscht werden:
- `D:\Docker_genome_studio\wsl\disk\docker_data.vhdx` (97 GB - alte Docker VHDX)
- Temporäre Output-Ordner in OneDrive (output_test, output_test_16step, etc.)

---

*Erstellt am: 15.12.2025*
*Projekt: NovoScreen SNP Analysis Pipeline*
