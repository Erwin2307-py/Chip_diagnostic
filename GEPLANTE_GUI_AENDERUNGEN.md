# Geplante GUI-Aenderungen: Chip/Sample-Auswahl

## Zusammenfassung

Der Benutzer moechte die Moeglichkeit haben, nach dem Laden der IDAT-Dateien
auszuwaehlen, welche Chips bzw. welche Samples analysiert werden sollen.

## Aktuelle Struktur (webapp.py)

### Relevante Code-Stellen:

1. **Chip-Visualisierung** (Zeilen 1467-1578):
   - `updateChipVisualization(chips)` Funktion im JavaScript
   - Zeigt 4 Chip-Karten mit je 24 Sample-Positionen
   - Samples sind klickbar und zeigen QC-Status

2. **Chip-Erkennung** (Zeilen 1601-1618):
   - `ChipDetector` Klasse aus `chip_detector.py`
   - Erkennt Chips automatisch aus IDAT-Verzeichnis
   - Gibt Dict mit chip1, chip2, etc. zurueck

3. **Analyse-Start** (Zeilen 1637-1739):
   - Startet parallele Container fuer jeden Chip
   - Iteriert ueber `chips.items()` ohne Filter

4. **HTML-Template** (Zeilen 387-1583):
   - `chipGrid` Container fuer Chip-Visualisierung
   - Settings-Panel mit Konfigurationsoptionen

## Geplante Aenderungen

### 1. HTML/CSS Aenderungen (ca. Zeile 1020-1050)

```html
<!-- Neuer Bereich unter der Chip-Visualisierung -->
<div id="chipSelectionPanel" class="selection-panel" style="display: none;">
    <h3>Chip/Sample Auswahl</h3>

    <!-- Alle Chips Button -->
    <div class="selection-controls">
        <button id="selectAllChips" class="btn-select" onclick="selectAllChips()">
            Alle Chips auswaehlen
        </button>
        <button id="deselectAllChips" class="btn-select" onclick="deselectAllChips()">
            Alle abwaehlen
        </button>
    </div>

    <!-- Chip-Checkboxen werden dynamisch generiert -->
    <div id="chipCheckboxes" class="chip-checkboxes">
        <!-- Wird durch JavaScript gefuellt -->
    </div>
</div>
```

### 2. CSS Styles hinzufuegen (ca. Zeile 580-620)

```css
.selection-panel {
    background: #f8fafc;
    padding: 20px;
    border-radius: 8px;
    margin: 15px 0;
    border: 2px solid #e2e8f0;
}

.selection-controls {
    margin-bottom: 15px;
    display: flex;
    gap: 10px;
}

.btn-select {
    background: #667eea;
    color: white;
    padding: 8px 16px;
    border: none;
    border-radius: 5px;
    cursor: pointer;
}

.chip-checkbox-group {
    background: white;
    padding: 15px;
    border-radius: 5px;
    margin-bottom: 10px;
    border: 1px solid #e2e8f0;
}

.chip-checkbox-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 10px;
}

.sample-checkboxes {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 5px;
    margin-top: 10px;
}

.sample-checkbox-label {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 0.85em;
}
```

### 3. JavaScript Funktionen hinzufuegen (ca. Zeile 1430-1465)

```javascript
// Globale Variable fuer Auswahl
let selectedChips = {};
let selectedSamples = {};

function updateChipSelectionPanel(chips) {
    const panel = document.getElementById('chipSelectionPanel');
    const container = document.getElementById('chipCheckboxes');

    if (!chips || Object.keys(chips).length === 0) {
        panel.style.display = 'none';
        return;
    }

    panel.style.display = 'block';
    container.innerHTML = '';

    // Initialize selection
    selectedChips = {};
    selectedSamples = {};

    for (const [chipId, chipData] of Object.entries(chips)) {
        selectedChips[chipId] = true;
        selectedSamples[chipId] = {};

        const group = document.createElement('div');
        group.className = 'chip-checkbox-group';

        // Chip Header mit Checkbox
        const header = document.createElement('div');
        header.className = 'chip-checkbox-header';
        header.innerHTML = `
            <input type="checkbox" id="chip_${chipId}" checked
                   onchange="toggleChip('${chipId}')">
            <label for="chip_${chipId}">
                <strong>${chipData.serial}</strong> (${chipData.samples.length} Samples)
            </label>
            <button class="btn-expand" onclick="toggleSampleList('${chipId}')">
                Samples anzeigen
            </button>
        `;
        group.appendChild(header);

        // Sample-Checkboxen (eingeklappt)
        const sampleContainer = document.createElement('div');
        sampleContainer.id = `samples_${chipId}`;
        sampleContainer.className = 'sample-checkboxes';
        sampleContainer.style.display = 'none';

        for (const sampleId of chipData.samples) {
            selectedSamples[chipId][sampleId] = true;

            const label = document.createElement('label');
            label.className = 'sample-checkbox-label';
            label.innerHTML = `
                <input type="checkbox" id="sample_${chipId}_${sampleId}" checked
                       onchange="toggleSample('${chipId}', '${sampleId}')">
                ${sampleId}
            `;
            sampleContainer.appendChild(label);
        }

        group.appendChild(sampleContainer);
        container.appendChild(group);
    }
}

function toggleChip(chipId) {
    const checkbox = document.getElementById(`chip_${chipId}`);
    selectedChips[chipId] = checkbox.checked;

    // Alle Samples des Chips an/abwaehlen
    const samples = selectedSamples[chipId];
    for (const sampleId in samples) {
        samples[sampleId] = checkbox.checked;
        const sampleCheckbox = document.getElementById(`sample_${chipId}_${sampleId}`);
        if (sampleCheckbox) sampleCheckbox.checked = checkbox.checked;
    }
}

function toggleSample(chipId, sampleId) {
    const checkbox = document.getElementById(`sample_${chipId}_${sampleId}`);
    selectedSamples[chipId][sampleId] = checkbox.checked;

    // Chip-Checkbox aktualisieren
    const allSelected = Object.values(selectedSamples[chipId]).every(v => v);
    const someSelected = Object.values(selectedSamples[chipId]).some(v => v);

    const chipCheckbox = document.getElementById(`chip_${chipId}`);
    chipCheckbox.checked = someSelected;
    chipCheckbox.indeterminate = someSelected && !allSelected;
    selectedChips[chipId] = someSelected;
}

function toggleSampleList(chipId) {
    const container = document.getElementById(`samples_${chipId}`);
    container.style.display = container.style.display === 'none' ? 'grid' : 'none';
}

function selectAllChips() {
    for (const chipId in selectedChips) {
        selectedChips[chipId] = true;
        document.getElementById(`chip_${chipId}`).checked = true;
        for (const sampleId in selectedSamples[chipId]) {
            selectedSamples[chipId][sampleId] = true;
            const cb = document.getElementById(`sample_${chipId}_${sampleId}`);
            if (cb) cb.checked = true;
        }
    }
}

function deselectAllChips() {
    for (const chipId in selectedChips) {
        selectedChips[chipId] = false;
        document.getElementById(`chip_${chipId}`).checked = false;
        for (const sampleId in selectedSamples[chipId]) {
            selectedSamples[chipId][sampleId] = false;
            const cb = document.getElementById(`sample_${chipId}_${sampleId}`);
            if (cb) cb.checked = false;
        }
    }
}

function getSelectedChipsAndSamples() {
    const selection = {};
    for (const chipId in selectedChips) {
        if (selectedChips[chipId]) {
            selection[chipId] = Object.keys(selectedSamples[chipId])
                .filter(sampleId => selectedSamples[chipId][sampleId]);
        }
    }
    return selection;
}
```

### 4. startAnalysis() Funktion anpassen (ca. Zeile 1230)

```javascript
function startAnalysis() {
    updateConfig();

    // Ausgewaehlte Chips/Samples sammeln
    const selection = getSelectedChipsAndSamples();

    fetch('/start_analysis', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            selected_chips: selection
        })
    })
    .then(response => response.json())
    .then(data => {
        // ... existing code
    });
}
```

### 5. Backend: /start_analysis Route anpassen (ca. Zeile 1581)

```python
@app.route('/start_analysis', methods=['POST'])
def start_analysis():
    global analysis_state

    # Get selected chips/samples from request
    data = request.get_json() or {}
    selected_chips = data.get('selected_chips', None)

    # Store in global state for run_docker_analysis
    analysis_state['selected_chips'] = selected_chips

    # ... rest of existing code
```

### 6. run_docker_analysis() Funktion anpassen (ca. Zeile 1637)

```python
def run_docker_analysis():
    # ... existing initialization code ...

    # Get selected chips/samples
    selected_chips = analysis_state.get('selected_chips')

    # Filter chips based on selection
    if selected_chips:
        filtered_chips = {}
        for chip_name, chip_data in chips.items():
            if chip_name in selected_chips:
                # Filter samples if specific samples selected
                selected_samples = selected_chips[chip_name]
                if selected_samples:
                    chip_data['samples'] = [s for s in chip_data['samples']
                                           if s in selected_samples]
                filtered_chips[chip_name] = chip_data
        chips = filtered_chips
        num_chips = len(chips)

    # ... rest of existing code for starting containers ...
```

### 7. updateUI() in refreshStatus anpassen (ca. Zeile 1390)

```javascript
// In updateUI() hinzufuegen:
if (data.chips && Object.keys(data.chips).length > 0) {
    document.getElementById('chipVizContainer').style.display = 'block';
    updateChipVisualization(data.chips);

    // Chip-Auswahl Panel nur anzeigen wenn nicht analysiert wird
    if (data.status !== 'running') {
        updateChipSelectionPanel(data.chips);
    }
}
```

## Zusammenfassung der Dateiaenderungen

| Datei | Aenderung | Zeilen (ca.) |
|-------|-----------|--------------|
| webapp.py | HTML: Chip-Auswahl Panel | 1020-1050 |
| webapp.py | CSS: Selection Styles | 580-620 |
| webapp.py | JS: Selection Funktionen | 1430-1465 |
| webapp.py | JS: startAnalysis anpassen | 1230 |
| webapp.py | Python: /start_analysis Route | 1581 |
| webapp.py | Python: run_docker_analysis | 1637 |

## Benutzerablauf

1. Benutzer laedt IDAT-Verzeichnis
2. System erkennt automatisch 1-4 Chips mit Samples
3. Chip-Auswahl Panel erscheint mit:
   - "Alle Chips auswaehlen" / "Alle abwaehlen" Buttons
   - Pro Chip: Checkbox + Serial + Sample-Anzahl
   - "Samples anzeigen" Button zum Aufklappen einzelner Samples
4. Benutzer waehlt gewuenschte Chips/Samples
5. Klick auf "Analyse starten"
6. Nur ausgewaehlte Chips/Samples werden analysiert

## Status

IMPLEMENTIERT - 09.12.2025

### Implementierte Aenderungen:

1. **CSS Styles** (Zeile ~580-620): Selection Panel Styles hinzugefuegt
2. **HTML** (Zeile ~1185): Chip-Auswahl Panel mit chipCheckboxes Container
3. **JavaScript** (Zeile ~1296-1450):
   - `updateChipSelectionPanel(chips)` - Generiert Checkbox-UI dynamisch
   - `toggleChip(chipId)` - Schaltet Chip und alle Samples um
   - `toggleSample(chipId, sampleId)` - Schaltet einzelnes Sample um
   - `selectAllChips()` / `deselectAllChips()` - Bulk-Operationen
   - `getSelectedChipsAndSamples()` - Gibt Auswahl-Objekt fuer API zurueck
   - `updateSelectionSummary()` - Aktualisiert Zaehler-Anzeige
4. **startAnalysis()** (Zeile ~1642): Sendet selected_chips im Request-Body
5. **updateUI()** (Zeile ~1818): Zeigt/versteckt Selection Panel basierend auf Status
6. **Backend /start_analysis** (Zeile ~2354): Akzeptiert selected_chips aus Request
7. **Backend run_docker_analysis()** (Zeile ~2055): Filtert Chips basierend auf Auswahl

### Test:
Die Webapp muss neu gestartet werden um die Aenderungen zu aktivieren.
