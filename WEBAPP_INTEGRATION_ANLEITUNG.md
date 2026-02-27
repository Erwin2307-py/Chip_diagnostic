# Webapp Integration - Chip-Visualisierung

## Änderungen an webapp_with_logs.py

### 1. Imports hinzufügen (nach Zeile 10):

```python
from chip_detector import ChipDetector
from sample_status_tracker import SampleStatusTracker
```

### 2. Globale Variablen hinzufügen (nach Zeile 32):

```python
# Chip visualization
chip_detector = ChipDetector()
status_tracker = None
```

### 3. Neuer API-Endpoint für Chip-Status (vor @app.route('/')):

```python
@app.route('/api/chip_status')
def api_chip_status():
    """Returns current chip and sample status for visualization"""
    try:
        if status_tracker is None:
            return jsonify({
                'chips': {},
                'current_step': 0,
                'current_step_name': 'Not started',
                'total_steps': 8,
                'start_time': None,
                'elapsed_seconds': 0
            })

        return jsonify(status_tracker.get_all_status())
    except Exception as e:
        return jsonify({'error': str(e)}), 500
```

### 4. HTML-Template aktualisieren:

Ersetze das HTML-Template in der `index()` Funktion mit dem Inhalt von `chip_visualization_dual_logs.html`

### 5. Start-Analyse-Funktion erweitern (in `start_analysis_thread()`):

```python
def start_analysis_thread():
    global analysis_state, status_tracker

    try:
        log_message("Starting analysis...", "INFO")
        analysis_state['running'] = True
        analysis_state['start_time'] = time.time()

        # Initialize chip detection
        log_message("Detecting chips...", "INFO")
        chips = chip_detector.detect_chips(str(IDAT_DIR))
        log_message(f"Detected {len(chips)} chip(s)", "INFO")

        # Initialize status tracker
        status_file = OUTPUT_DIR / "sample_status.json"
        status_tracker = SampleStatusTracker(str(status_file))
        status_tracker.initialize_chips(chips)

        # Start analysis subprocess...
        # (existing code continues)
```

### 6. Dockerfile COPY Commands aktualisieren:

Füge hinzu (vor den anderen Python-Files):

```dockerfile
# Chip visualization components
COPY chip_detector.py /analysis/
COPY sample_status_tracker.py /analysis/
COPY chip_visualization_dual_logs.html /analysis/templates/
```

---

## Schnellstart-Integration

**Für sofortigen Test (ohne Docker-Rebuild):**

1. Kopiere `webapp_with_logs.py` zu `webapp_chip_viz.py`
2. Füge die obigen Änderungen ein
3. Starte mit: `python webapp_chip_viz.py`
4. Öffne: http://localhost:5003

**Für Production (mit Docker):**

1. Integriere Änderungen in `webapp_with_logs.py`
2. Update Dockerfile
3. Rebuild Container
4. Container startet automatisch mit Chip-Visualisierung

---

## Status-Tracking Integration

Die Pipeline-Scripts müssen Status-Updates senden:

### run_analysis_with_diagnostics.py:

```python
# Am Anfang
from sample_status_tracker import SampleStatusTracker

tracker = SampleStatusTracker('/data/output/sample_status.json')

# Nach Step 2 (für jedes Sample):
tracker.update_step2_status(chip_id, sample_id, n_betas=712493)

# Nach Step 3:
tracker.update_step3_status(chip_id, sample_id, call_rate=0.978)

# Nach Step 6:
tracker.update_step6_status(chip_id, sample_id,
    is_pca_outlier=False, shift_rate=0.023)
```

---

## Testing

```bash
# Test chip detection
python -c "from chip_detector import ChipDetector; cd = ChipDetector(); print(cd.detect_chips('208491470155'))"

# Test status tracker
python -c "from sample_status_tracker import SampleStatusTracker; st = SampleStatusTracker('test.json'); print(st.get_all_status())"

# Test webapp
python webapp_chip_viz.py
```

---

**Status:** Bereit für Integration
**Geschätzte Zeit:** 15 Minuten
