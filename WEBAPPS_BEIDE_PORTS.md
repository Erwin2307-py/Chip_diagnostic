# Beide Webapps laufen jetzt!

**Datum:** 2025-11-20
**Status:** Beide Ports aktiv und funktionsfähig

---

## Port 5003: Complete Web Interface (EMPFOHLEN)

**URL:** http://localhost:5003
**Datei:** `webapp_complete.py`

### Features:
- **Analyse-Steuerung** - Start/Stop-Buttons, Progress-Tracking
- **Chip-Visualisierung** - 12×2 Grid für alle Samples
- **Dual-Logs** - Zwei separate Log-Fenster:
  - Links: Analysis Log (STEP1, STEP2, STEP3...)
  - Rechts: Diagnostics Log (PCA, CNV, HWE, Cluster...)
- **Echtzeit-Updates** - Alle 3 Sekunden
- **QC-Status** - Farb-Kodierung pro Sample:
  - Grün: > 700k betas, > 95% call rate, < 5% shift
  - Orange: 500k-700k betas, 90-95% call rate, 5-10% shift
  - Rot: < 500k betas, < 90% call rate, > 10% shift
  - Grau: Nicht verarbeitet
  - Blau: In Bearbeitung

### Funktionalität:
- **PCA auf ALLE 712,629 SNPs** (IncrementalPCA mit Batching)
- **Adaptive K-Means Clustering** (k=1, 2, oder 3 je nach Daten)
- **Chip-Detection** (automatisch 1-4 Chips)
- **Status-Tracking** (QC-Metriken pro Sample)
- **System-Diagnose** (IDAT-Check, Manifest-Check, etc.)

### Starten:
```bash
python webapp_complete.py
```

---

## Port 5004: Standalone Chip Visualization

**URL:** http://localhost:5004
**Datei:** `webapp_chip_viz_standalone.py`

### Features:
- **Chip-Visualisierung** - 12×2 Grid
- **Dual-Logs** - Analysis + Diagnostics
- **Echtzeit-Updates** - Alle 3 Sekunden
- **Keine Analyse-Steuerung** - Nur Anzeige

### Funktionalität:
- Liest Status aus `output_idat/sample_status.json`
- Zeigt Mock-Daten wenn noch keine Analyse lief
- Ideal für **zweiten Monitor** oder **separates Fenster**

### Starten:
```bash
python webapp_chip_viz_standalone.py
```

---

## Vergleich

| Feature | Port 5003 (Complete) | Port 5004 (Standalone) |
|---------|----------------------|------------------------|
| Analyse-Steuerung | ✅ Ja | ❌ Nein |
| Chip-Visualisierung | ✅ Ja | ✅ Ja |
| Dual-Logs | ✅ Ja | ✅ Ja |
| QC-Status | ✅ Ja | ✅ Ja |
| System-Diagnose | ✅ Ja | ❌ Nein |
| Progress Bar | ✅ Ja | ✅ Ja |
| Docker-Integration | ✅ Ja | ❌ Nein |
| Start/Stop-Buttons | ✅ Ja | ❌ Nein |

---

## Empfehlung für Nutzung

### Setup 1: Ein Monitor
- **Nutze Port 5003** - Alles in einem Interface

### Setup 2: Zwei Monitore
- **Monitor 1:** Port 5003 - Analyse-Steuerung + Logs
- **Monitor 2:** Port 5004 - Chip-Visualisierung (Fullscreen)

### Setup 3: Entwicklung/Debugging
- **Port 5003:** Hauptanalyse
- **Port 5004:** Backup-Visualisierung (falls Port 5003 neu startet)

---

## Was ist neu implementiert?

### 1. PCA auf ALLE SNPs ✅
- **Alt:** 5,000 zufällige Probes
- **Neu:** 712,629 Probes (ALLE)
- **Methode:** IncrementalPCA mit 10k Batches
- **Komponenten:** 10 statt 5
- **Location:** comprehensive_snp_diagnostics.py:305-412

### 2. Adaptive Cluster-Analyse ✅
- **Alt:** Festes K=3, scheitert bei monomorphen SNPs
- **Neu:** Adaptives K (1, 2, oder 3)
- **Logik:**
  - k=1 wenn std < 0.05 (monomorphic)
  - k=2 wenn range < 0.3 (zwei Genotypen)
  - k=3 sonst (drei Genotypen: AA, AB, BB)
- **Location:** comprehensive_snp_diagnostics.py:414-535

### 3. Chip-Visualisierung ✅
- **Neue Dateien:**
  - chip_detector.py - Auto-Detection 1-4 Chips
  - sample_status_tracker.py - QC-Status-Tracking
  - chip_visualization_dual_logs.html - Frontend-Template
- **Integration:**
  - webapp_complete.py - Vollständige Integration
  - webapp_chip_viz_standalone.py - Standalone-Version

### 4. Container mit allen Fixes ✅
- **Image:** genome-studio-complete
- **Includes:**
  - PCA-Fix
  - Cluster-Fix
  - Chip-Detector
  - Status-Tracker
  - HTML-Template

---

## Technische Details

### Integration in webapp_complete.py

#### Imports:
```python
from chip_detector import ChipDetector
from sample_status_tracker import SampleStatusTracker
```

#### Initialization:
```python
chip_detector = ChipDetector()
status_tracker = SampleStatusTracker(str(STATUS_FILE))
```

#### Chip Detection:
```python
chips = chip_detector.detect_chips(str(IDAT_DIR))
status_tracker.initialize_chips(chips)
```

#### API Endpoint:
```python
@app.route('/api/chip_status')
def api_chip_status():
    status_data = status_tracker.get_status()
    status_data['logs'] = {
        'analysis': [...],
        'diagnostics': [...]
    }
    return jsonify(status_data)
```

### Log-Routing

**Analysis Log (links):**
- STEP1, STEP2, STEP3, STEP4
- Docker-Commands
- Allgemeine Pipeline-Meldungen
- Fehler und Warnungen

**Diagnostics Log (rechts):**
- [DIAGNOSTICS] Prefix
- PCA-Analyse
- Cluster-Analyse
- CNV-Detection
- HWE-Tests
- Alle Zeilen mit "PCA", "CNV", "HWE", "cluster"

---

## Docker Container

**Image:** genome-studio-complete
**Command:**
```bash
docker run --rm \
  -v "C:/Users/.../208491470155:/data/idats" \
  -v "C:/Users/.../output_idat:/data/output" \
  -v "C:/Users/.../ManifestFile:/data/manifest" \
  -v "C:/Users/.../temp:/data/temp" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py --mode 3
```

**Mode 3:** Full Diagnostics
- Standard 4-Step Pipeline
- Comprehensive SNP Diagnostics
- PCA auf ALLE 712k SNPs
- Adaptive Cluster Analysis

---

## Status-Files

### sample_status.json
**Location:** `output_idat/sample_status.json`

**Format:**
```json
{
  "chips": {
    "chip1": {
      "serial": "208491470155",
      "samples": {
        "R01C01": {
          "status": "ok",
          "current_step": 8,
          "tooltip": "All quality checks passed",
          "metrics": {
            "n_betas": 712629,
            "call_rate": 0.98,
            "shift_rate": 0.03
          }
        }
      }
    }
  },
  "current_step": 8,
  "current_step_name": "Complete",
  "total_steps": 8,
  "start_time": 1700000000.0,
  "elapsed_seconds": 3600
}
```

---

## Testing

### Test 1: Chip-Visualisierung (ohne Analyse)
1. Öffne http://localhost:5003
2. Sollte Mock-Daten zeigen (alle Samples grau/pending)
3. Tooltip bei Hover über Sample sollte funktionieren

### Test 2: System-Diagnose
1. Öffne http://localhost:5003
2. Rechts sollte "System-Diagnose" Panel sein
3. Sollte IDAT-Check, Manifest-Check zeigen

### Test 3: Analyse starten
1. Klicke "Analyse Starten"
2. Progress Bar sollte sich bewegen
3. Linkes Log: Pipeline-Steps
4. Rechtes Log: Diagnostics (PCA, Cluster...)
5. Chip-Grid sollte sich farbig ändern

### Test 4: Dual-Logs
1. Warte bis STEP5 (Diagnostics)
2. Linkes Log sollte STEP-Meldungen haben
3. Rechtes Log sollte PCA/Cluster-Meldungen haben
4. Beide Logs sollten unabhängig scrollbar sein

---

## Nächste Schritte

1. **Teste Port 5003** - Öffne http://localhost:5003
2. **Prüfe Mock-Daten** - Chip-Grid sollte 24 Samples zeigen
3. **Starte Analyse** - Button klicken und Logs verfolgen
4. **Verifiziere PCA** - Im rechten Log nach "PCA COMPLETE - Analyzed ALL 712,629"
5. **Verifiziere Cluster** - Im rechten Log nach "Adaptive K-means" oder "k=1/2/3"

---

## Zusammenfassung

✅ **Port 5003:** Komplett-Lösung mit allem (NUTZE DIESEN!)
✅ **Port 5004:** Standalone Visualisierung (Optional für zweiten Monitor)
✅ **PCA Fix:** Alle 712k SNPs statt 5k
✅ **Cluster Fix:** Adaptives K statt festes K=3
✅ **Container:** Neugebaut mit allen Fixes
✅ **Beide Webapps laufen!**

---

**Bereit zum Testen!** 🚀

Öffne: **http://localhost:5003**
