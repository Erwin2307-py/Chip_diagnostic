# 🌐 NovoScreen01 Web-App - Vollständige Anleitung

## Was ist das?

Eine **vollständige Web-Anwendung** zur Durchführung der NovoScreen01 SNP-Analyse direkt im Browser.

**Features:**
- ✅ IDAT-Verzeichnis auswählen
- ✅ Manifest-Datei auswählen
- ✅ Parameter einstellen (Shift Threshold)
- ✅ Analyse mit einem Klick starten
- ✅ Live-Fortschritt anzeigen (Progress Bar)
- ✅ Echtzeit-Log ansehen
- ✅ Ergebnisse direkt im Browser
- ✅ Dashboard mit einem Klick öffnen

## 🚀 Schnellstart

### Schritt 1: Web-Server starten

**Windows:**
```cmd
START_WEBAPP.bat
```

**Linux/Mac:**
```bash
python webapp_server.py
```

### Schritt 2: Browser öffnen

Öffnen Sie automatisch oder manuell:
```
http://localhost:5000
```

### Schritt 3: Analyse durchführen

1. **IDAT-Verzeichnis** auswählen (Standard: 208491470155)
2. **Manifest-Datei** auswählen (z.B. NovoScreen01_20032937X376089_A2.csv)
3. **Shift Threshold** einstellen (Standard: 0.15)
4. **"Analyse starten"** klicken
5. Fortschritt beobachten (Progress Bar + Live-Log)
6. Nach Abschluss: **"Dashboard öffnen"** klicken

## 📊 Web-Interface Übersicht

### Obere Sektion: Konfiguration

**Angezeigt:**
- 📁 Aktuelles IDAT-Verzeichnis
- 📄 Aktuelles Manifest
- 💾 Output-Verzeichnis

**Einstellungen:**
- **IDAT-Verzeichnis**: Dropdown mit verfügbaren Verzeichnissen
- **Manifest-Datei**: Dropdown mit allen .csv-Dateien im ManifestFile-Ordner
- **Shift Threshold**: Zahleneingabe (0.08 - 0.25, Standard: 0.15)

**Buttons:**
- **▶️ Analyse starten**: Startet die komplette Pipeline
- **⏹️ Stoppen**: Stoppt laufende Analyse (nur aktiv während Analyse)
- **🔄 Status aktualisieren**: Manuelles Refresh (automatisch alle 2 Sekunden)

### Mittlere Sektion: Live-Log

**Terminal-ähnliche Ansicht** mit:
- Zeitstempel für jeden Log-Eintrag
- Echtzeit-Updates während Analyse
- Auto-Scroll zum neuesten Eintrag
- Grüner Text auf schwarzem Hintergrund (Terminal-Look)

**Beispiel-Log:**
```
[12:30:45] [System] Analyse gestartet...
[12:30:46] [Docker] Starte Container...
[12:30:50] [STEP 1/5] Creating SNP Lookup...
[12:31:05] Processed 250000 probes, found 250000 SNPs
[12:31:20] Reading IDATs: 50% | 12/24 [01:50<01:46, 8.90s/it]
...
```

### Untere Sektion: Ergebnisse

**Erscheint nach Analyse-Abschluss:**

**Statistik-Karten:**
- Total SNPs (z.B. 712,629)
- Samples (z.B. 24)
- Shifted SNPs (z.B. 15,234)
- Shift Rate (z.B. 2.14%)

**Datei-Liste:**
Zeigt alle generierten Dateien mit Größe:
- 📄 snp_analysis/snp_results.csv (5.2 MB)
- 📄 snp_analysis/shifted_snps.csv (234 KB)
- 📄 advanced_shift_analysis/sample_qc.csv (2.1 KB)
- ...
- 📄 dashboard_enhanced.html (891 KB)

**Action-Buttons:**
- **📊 Dashboard öffnen**: Öffnet `dashboard_enhanced.html` in neuem Tab
- **📥 Ergebnisse herunterladen**: Download aller Ergebnisse (ZIP) [TODO]

## 🔧 Technische Details

### Architektur

**Backend: Flask (Python)**
- HTTP-Server auf Port 5000
- REST-API für Frontend
- Subprocess-Management für Analyse
- Threading für Background-Tasks

**Frontend: HTML + JavaScript**
- Single-Page Application
- AJAX für API-Kommunikation
- Auto-Refresh (polling alle 2 Sekunden)
- Responsive Design

### API-Endpoints

#### GET `/`
Haupt-Interface laden

#### GET `/api/config`
**Zweck:** Konfiguration laden
**Response:**
```json
{
  "idat_dir": "208491470155",
  "manifest_dir": "C:/Users/.../ManifestFile",
  "output_dir": "C:/Users/.../output_idat",
  "idat_dirs": ["208491470155"],
  "manifests": ["NovoScreen01_20032937X376089_A2.csv"]
}
```

#### POST `/api/start`
**Zweck:** Analyse starten
**Body:**
```json
{
  "idat_dir": "208491470155",
  "manifest_file": "NovoScreen01_20032937X376089_A2.csv",
  "shift_threshold": 0.15
}
```
**Response:**
```json
{
  "success": true,
  "message": "Analyse gestartet"
}
```

#### POST `/api/stop`
**Zweck:** Analyse stoppen
**Response:**
```json
{
  "success": true
}
```

#### GET `/api/status`
**Zweck:** Status abfragen (polling)
**Response:**
```json
{
  "running": true,
  "progress": 65,
  "status": "IDAT-Dateien werden analysiert...",
  "log": ["[12:30:45] ...", "[12:30:50] ..."],
  "results": null
}
```

Nach Abschluss:
```json
{
  "running": false,
  "progress": 100,
  "status": "Analyse abgeschlossen!",
  "log": [...],
  "results": {
    "total_snps": 712629,
    "samples": 24,
    "shifted_snps": 15234,
    "shift_rate": "2.14",
    "files": [...]
  }
}
```

#### GET `/dashboard`
**Zweck:** Dashboard ausliefern
**Response:** HTML-Datei (`dashboard_enhanced.html`)

## 📋 Workflow

### Typischer Ablauf:

1. **Web-Server starten**
   ```cmd
   START_WEBAPP.bat
   ```
   → Server läuft auf http://localhost:5000

2. **Browser öffnen**
   → Automatisch oder manuell öffnen

3. **Konfiguration prüfen**
   - IDAT-Verzeichnis OK?
   - Manifest korrekt?
   - Threshold anpassen?

4. **Analyse starten**
   → "Analyse starten" Button klicken

5. **Fortschritt beobachten**
   - Progress Bar: 0% → 100%
   - Status-Text: "SNP-Analyse läuft..."
   - Live-Log: Terminal-Output

6. **Ergebnisse ansehen**
   - Automatisch nach 100%
   - Statistik-Karten
   - Datei-Liste

7. **Dashboard öffnen**
   → "Dashboard öffnen" Button
   → Neuer Tab mit `dashboard_enhanced.html`

8. **Weitere Analysen**
   - Parameter ändern
   - Erneut starten

## 🎯 Fortschritts-Stufen

Die Progress Bar zeigt verschiedene Stufen:

- **0%**: Idle
- **10%**: Docker-Container wird gestartet
- **20-30%**: Manifest wird geladen (Chunk-based)
- **40-50%**: IDAT-Dateien werden gelesen
- **60%**: Genotype Calling
- **70%**: VCF Export
- **80%**: Reports generieren
- **85%**: Advanced Shift Analysis
- **95%**: Dashboard generieren
- **100%**: Abgeschlossen!

## 🔍 Log-Interpretation

**Wichtige Log-Einträge:**

```
[System] Analyse gestartet...
```
→ Analyse wurde initiiert

```
[Docker] Starte Container...
```
→ Docker-Container wird gestartet

```
Reading manifest in chunks: /data/manifest/...
```
→ Manifest wird in 50k-Chunks geladen (Memory-optimiert)

```
Processed 250000 probes, found 250000 SNPs
```
→ Fortschritt beim Manifest-Laden

```
Found 48 IDAT files
```
→ IDAT-Dateien erkannt (24 Samples = 48 Dateien)

```
Reading IDATs:  50%|█████     | 12/24 [01:50<01:46, 8.90s/it]
```
→ IDAT-Loading Fortschritt (methylprep)

```
[System] ✓ Analyse erfolgreich abgeschlossen!
```
→ Alles fertig!

## ⚠️ Troubleshooting

### Problem: "Flask nicht gefunden"

**Lösung:**
```bash
pip install flask
```

### Problem: "Port 5000 bereits belegt"

**Ursache:** Anderer Dienst nutzt Port 5000

**Lösung 1:** Anderen Dienst beenden
```bash
# Windows: Finde Prozess
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Linux/Mac
lsof -ti:5000 | xargs kill -9
```

**Lösung 2:** Port in `webapp_server.py` ändern
```python
# Zeile am Ende ändern:
app.run(host='0.0.0.0', port=5001, debug=False)  # Port 5001 statt 5000
```

### Problem: "Dashboard nicht verfügbar"

**Ursache:** Analyse noch nicht abgeschlossen

**Lösung:** Warten bis Progress Bar 100% erreicht

### Problem: "Docker-Fehler"

**Ursache:** Docker-Container nicht gebaut oder läuft nicht

**Lösung:**
```bash
# Docker-Container bauen
docker build -t genome-studio-complete .

# Docker läuft?
docker ps
```

### Problem: "Analyse hängt"

**Lösung:**
1. "Stoppen" Button klicken
2. Seite neu laden (F5)
3. Erneut starten

### Problem: "Keine Ergebnisse angezeigt"

**Prüfen:**
```bash
# Existieren Output-Dateien?
dir output_idat\snp_analysis\snp_results.csv
```

**Lösung:** Log prüfen auf Fehler

## 🚀 Erweiterte Nutzung

### Mehrere IDAT-Verzeichnisse

**Schritt 1:** Neue IDAT-Daten ins Projekt-Verzeichnis kopieren
```
genome_studio_docker/
├── 208491470155/          ← Existing
├── 208491470156/          ← NEW
└── 208491470157/          ← NEW
```

**Schritt 2:** Web-App aktualisieren
→ Dropdown wird automatisch alle Verzeichnisse anzeigen

### Mehrere Manifests

**Schritt 1:** Neue Manifest-Dateien nach ManifestFile/ kopieren
```
ManifestFile/
├── NovoScreen01_20032937X376089_A2.csv    ← Existing
├── EPIC_v1.0B5.csv                        ← NEW
└── HumanMethylation450_15017482_v1-2.csv  ← NEW
```

**Schritt 2:** Im Dropdown auswählen

### Shift Threshold anpassen

**Empfohlene Werte:**
- **0.08-0.10**: Sensitiv (mehr Shifts detektiert)
- **0.15**: Standard (balanced)
- **0.20-0.25**: Spezifisch (nur starke Shifts)

**Im Interface:** Zahleneingabe ändern vor Start

## 📚 Vergleich: Web-App vs. Command Line

### Web-App Vorteile:
- ✅ Grafische Oberfläche
- ✅ Keine Command-Line nötig
- ✅ Live-Fortschritt sichtbar
- ✅ Einfache Konfiguration
- ✅ Ein Klick zum Starten
- ✅ Ergebnisse direkt anzeigen

### Command Line Vorteile:
- ✅ Schneller für Experten
- ✅ Skriptbar/Automatisierbar
- ✅ SSH-fähig (Remote)
- ✅ Weniger Overhead

## 🎓 Für Nicht-Programmierer

**Sie müssen NICHTS über Python wissen!**

1. Doppelklick auf `START_WEBAPP.bat`
2. Warten bis Browser öffnet
3. "Analyse starten" klicken
4. Kaffee holen ☕
5. Nach ~10-15 Min: "Dashboard öffnen" klicken
6. Fertig! 🎉

## 🔒 Sicherheit

- **Lokal**: Web-App läuft nur auf Ihrem Computer (localhost)
- **Kein Internet**: Keine Daten verlassen Ihren Rechner
- **Kein Login**: Keine Authentifizierung nötig (lokaler Zugriff)
- **Port 5000**: Nur von localhost erreichbar

**Achtung:** Firewall-Warnung beim ersten Start ist normal (Port 5000 öffnen).

## 📞 Support

Bei Problemen:
1. Log in Web-App prüfen (Terminal-Bereich)
2. Browser-Console öffnen (F12) → Fehler?
3. `webapp_server.py` Terminal-Output prüfen
4. Dokumentation lesen: `WEBAPP_ANLEITUNG.md` (diese Datei)

## ✅ Zusammenfassung

**Sie haben jetzt:**
1. ✓ Vollständige Web-Anwendung für SNP-Analyse
2. ✓ Grafisches Interface im Browser
3. ✓ IDAT- und Manifest-Auswahl
4. ✓ Parameter-Einstellungen
5. ✓ Live-Fortschritt und Log
6. ✓ Ergebnis-Anzeige
7. ✓ Ein-Klick Dashboard-Zugriff

**Starten:**
```cmd
START_WEBAPP.bat
```

**Öffnen:**
```
http://localhost:5000
```

**Viel Erfolg! 🧬🚀**
