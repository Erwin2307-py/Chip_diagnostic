# NovoScreen SNP Analysis - Webapp Information

## Zugriff

| Typ | URL |
|-----|-----|
| Lokal | http://localhost:5013 |
| Netzwerk | http://10.50.11.114:5013 |

## Login-Daten

- **Benutzer:** `novogenia`
- **Passwort:** `Novo?1415!`

## Starten

```bash
# Standard Webapp
python webapp.py

# Oder via Batch-Datei
START_WEBAPP.bat
```

## Features

- IDAT-Ordner Auswahl (Dateibrowser)
- Excel-Upload für Sample-Mapping
- Live-Analyse-Monitoring mit Status-Updates
- 19-Step Pipeline mit Mode-Auswahl (1, 2, 3)
- Ergebnis-Download (CSV, Excel, VCF)
- Multi-Chip-Unterstützung via `chip_detector.py`

## API Endpoints

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/` | GET | Hauptseite |
| `/status` | GET | Analyse-Status (JSON) |
| `/start_analysis` | POST | Analyse starten |
| `/browse_folder` | GET | Ordner-Browser |
| `/update_config` | POST | Konfiguration aktualisieren |
| `/upload_excel` | POST | Excel-Datei hochladen |

## Docker-Images (Priorität)

1. `genome-studio-complete:latest` (lokal)
2. `erwin2307/genome-studio-complete:latest` (Docker Hub)
3. `novogenia/novoscreen-snp-analysis:latest` (Docker Hub)

## Konfiguration

Die Webapp nutzt `DOCKER_API_VERSION=1.44` für Docker-Kommunikation.

### Pfad-Konvertierung (Windows → Docker)

```
D:\Ordner\Daten → /d/Ordner/Daten
C:\Users\Test  → /c/Users/Test
```

Funktion: `convert_windows_path_to_docker()` in `webapp.py`

## Control-Probe Unterstützung

Die `epic_control_definitions.json` enthält:
- **EPIC Controls:** Standard Illumina EPIC Array
- **GSA Controls:** GSA/NovoScreen Array (ab Zeile 3987)

`step12_internal_control_extractor.py` lädt beide Control-Definitionen automatisch.

## Fehlerbehebung

| Problem | Lösung |
|---------|--------|
| Docker nicht gefunden | `DOCKER_API_VERSION=1.44` setzen |
| Port belegt | Anderen Port in `webapp.py` konfigurieren |
| Analyse hängt | Docker-Container prüfen: `docker ps` |
| Login fehlgeschlagen | Credentials: novogenia / Novo?1415! |

## Dateien

| Datei | Beschreibung |
|-------|--------------|
| `webapp.py` | Haupt-Webapp (Port 5013) |
| `webapp_advanced.py` | Erweiterte Version |
| `chip_detector.py` | Multi-Chip-Erkennung |
| `epic_control_definitions.json` | EPIC + GSA Control-Adressen |

---
*Stand: 02.01.2026*
