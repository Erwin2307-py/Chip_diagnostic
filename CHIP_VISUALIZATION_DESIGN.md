# Chip Visualization Design - Vorbereitung

**Erstellt:** 2025-11-20
**Status:** Vorbereitet, wartet auf Analyse-Ende für Implementierung

---

## Anforderungen

### Funktionale Anforderungen:

1. **Multi-Chip Support:**
   - Minimum: 1 Chip (24 Samples)
   - Maximum: 4 Chips (96 Samples)
   - Überordner mit Chip-Unterordnern

2. **Sample-Layout pro Chip:**
   - 12 Zeilen × 2 Spalten = 24 Samples
   - Format: R01C01 bis R12C02

3. **Echtzeit-Visualisierung:**
   - Grün: Sample OK (alle QC-Checks bestanden)
   - Rot: Sample mit Problemen
   - Grau: Sample noch nicht verarbeitet
   - Farbe ändert sich nach jedem Step

4. **Chip-Identifikation:**
   - Chip-Nummer/Serial unter jedem Grid anzeigen

5. **Integration:**
   - Neben Live-Log-Fenster
   - Auto-Update während Analyse

---

## Technische Architektur

### 1. Backend-Komponenten

#### A. Chip Discovery (`chip_detector.py`)
```python
class ChipDetector:
    """
    Erkennt Chip-Struktur aus IDAT-Verzeichnis
    """
    def detect_chips(self, idat_root_dir):
        """
        Input: /path/to/plates/
        Output: {
            'chip1': {
                'serial': '208491470155',
                'samples': ['R01C01', 'R01C02', ..., 'R12C02'],
                'idat_dir': '/path/to/plates/208491470155'
            },
            ...
        }
        """
```

**Erkennungs-Logik:**
- Fall 1: Einzelner Chip (flaches Verzeichnis mit IDATs)
- Fall 2: Multi-Chip (Unterordner, jeder mit IDATs)
- Identifikation via IDAT-Dateinamen: `{serial}_R{row}C{col}_{Grn|Red}.idat`

#### B. Sample Status Tracker (`sample_status_tracker.py`)
```python
class SampleStatusTracker:
    """
    Trackt QC-Status jedes Samples über alle Steps
    """
    def __init__(self):
        self.status = {}  # {sample_id: {'step1': 'ok', 'step2': 'warning', ...}}

    def update_sample_status(self, sample_id, step, status, metrics):
        """
        Status: 'ok', 'warning', 'error', 'pending', 'processing'
        Metrics: {'call_rate': 0.98, 'n_snps': 712493, ...}
        """

    def get_chip_status(self, chip_id):
        """
        Returns: {
            'R01C01': {'status': 'ok', 'current_step': 3, 'metrics': {...}},
            'R01C02': {'status': 'error', 'current_step': 2, 'metrics': {...}},
            ...
        }
        """
```

**QC-Kriterien pro Step:**

**Step 2 (IDAT Extraction):**
- ✓ OK: n_betas > 700,000
- ⚠ Warning: 500,000 < n_betas < 700,000
- ✗ Error: n_betas < 500,000

**Step 3 (SNP Calling):**
- ✓ OK: call_rate > 0.95
- ⚠ Warning: 0.90 < call_rate < 0.95
- ✗ Error: call_rate < 0.90

**Step 6 (Diagnostics):**
- ✓ OK: PCA nicht Outlier, shift_rate < 5%
- ⚠ Warning: shift_rate 5-10%
- ✗ Error: PCA Outlier oder shift_rate > 10%

#### C. Real-time Status API (`status_api_endpoints.py`)
```python
@app.route('/api/chip_status')
def get_chip_status():
    """
    Returns JSON:
    {
        "chips": {
            "chip1": {
                "serial": "208491470155",
                "samples": {
                    "R01C01": {"status": "ok", "step": 3, "tooltip": "Call rate: 98%"},
                    "R01C02": {"status": "error", "step": 2, "tooltip": "Low beta count"},
                    ...
                }
            },
            ...
        },
        "current_step": 3,
        "total_steps": 8
    }
    """
```

### 2. Frontend-Komponenten

#### A. HTML Structure (`chip_visualization.html`)
```html
<!DOCTYPE html>
<html>
<head>
    <title>SNP Analysis - Live Monitoring</title>
    <link rel="stylesheet" href="chip_styles.css">
</head>
<body>
    <div class="dashboard-container">
        <!-- Chip Visualization Area -->
        <div class="chip-area">
            <h2>Sample Quality Overview</h2>
            <div id="chip-grid-container">
                <!-- Dynamic chip grids will be inserted here -->
            </div>
        </div>

        <!-- Live Log Area -->
        <div class="log-area">
            <h2>Analysis Log</h2>
            <div id="log-output">
                <!-- Live log lines -->
            </div>
        </div>
    </div>

    <script src="chip_visualization.js"></script>
</body>
</html>
```

#### B. CSS Styling (`chip_styles.css`)
```css
.dashboard-container {
    display: grid;
    grid-template-columns: 60% 40%;
    gap: 20px;
    padding: 20px;
    height: 100vh;
}

.chip-area {
    overflow-y: auto;
}

.chip-grid-container {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 20px;
}

.chip {
    border: 2px solid #333;
    border-radius: 8px;
    padding: 10px;
    background: #f5f5f5;
}

.chip-header {
    text-align: center;
    font-weight: bold;
    margin-bottom: 10px;
    font-size: 16px;
}

.sample-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 4px;
}

.sample {
    width: 100%;
    aspect-ratio: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    font-weight: bold;
    border-radius: 4px;
    cursor: pointer;
    transition: all 0.3s ease;
}

/* Status Colors */
.sample.ok {
    background-color: #4CAF50;
    color: white;
}

.sample.warning {
    background-color: #FF9800;
    color: white;
}

.sample.error {
    background-color: #f44336;
    color: white;
}

.sample.pending {
    background-color: #9E9E9E;
    color: white;
}

.sample.processing {
    background-color: #2196F3;
    color: white;
    animation: pulse 1.5s infinite;
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.6; }
}

.sample:hover {
    transform: scale(1.1);
    box-shadow: 0 4px 8px rgba(0,0,0,0.2);
}

.chip-id {
    text-align: center;
    margin-top: 10px;
    font-size: 12px;
    color: #666;
}

.log-area {
    background: #1e1e1e;
    color: #00ff00;
    padding: 15px;
    border-radius: 8px;
    overflow-y: auto;
    font-family: 'Courier New', monospace;
    font-size: 12px;
}

#log-output {
    white-space: pre-wrap;
}
```

#### C. JavaScript Logic (`chip_visualization.js`)
```javascript
class ChipVisualizer {
    constructor() {
        this.chips = {};
        this.updateInterval = 3000; // 3 seconds
        this.init();
    }

    init() {
        this.startAutoUpdate();
    }

    async fetchChipStatus() {
        try {
            const response = await fetch('/api/chip_status');
            const data = await response.json();
            this.updateChipDisplay(data);
        } catch (error) {
            console.error('Failed to fetch chip status:', error);
        }
    }

    updateChipDisplay(data) {
        const container = document.getElementById('chip-grid-container');
        container.innerHTML = '';

        Object.entries(data.chips).forEach(([chipId, chipData]) => {
            const chipDiv = this.createChipElement(chipId, chipData);
            container.appendChild(chipDiv);
        });
    }

    createChipElement(chipId, chipData) {
        const chip = document.createElement('div');
        chip.className = 'chip';

        // Header
        const header = document.createElement('div');
        header.className = 'chip-header';
        header.textContent = `Chip ${chipId.replace('chip', '')}`;
        chip.appendChild(header);

        // Sample Grid
        const grid = document.createElement('div');
        grid.className = 'sample-grid';

        // Create 24 samples (R01C01 to R12C02)
        for (let row = 1; row <= 12; row++) {
            for (let col = 1; col <= 2; col++) {
                const sampleId = `R${String(row).padStart(2, '0')}C${String(col).padStart(2, '0')}`;
                const sampleData = chipData.samples[sampleId] || {status: 'pending', tooltip: 'Not started'};

                const sampleDiv = document.createElement('div');
                sampleDiv.className = `sample ${sampleData.status}`;
                sampleDiv.textContent = String(row * 2 - (2 - col)).padStart(2, '0');
                sampleDiv.title = `${sampleId}: ${sampleData.tooltip}`;

                // Click handler for details
                sampleDiv.onclick = () => this.showSampleDetails(chipId, sampleId, sampleData);

                grid.appendChild(sampleDiv);
            }
        }
        chip.appendChild(grid);

        // Chip ID
        const chipIdDiv = document.createElement('div');
        chipIdDiv.className = 'chip-id';
        chipIdDiv.textContent = chipData.serial;
        chip.appendChild(chipIdDiv);

        return chip;
    }

    showSampleDetails(chipId, sampleId, data) {
        // Modal or sidebar with detailed metrics
        alert(`${chipId} - ${sampleId}\n\nStatus: ${data.status}\nDetails: ${data.tooltip}`);
    }

    startAutoUpdate() {
        this.fetchChipStatus(); // Initial load
        setInterval(() => this.fetchChipStatus(), this.updateInterval);
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    new ChipVisualizer();
});
```

---

## Integration mit bestehender Webapp

### Modifikationen erforderlich:

#### 1. `webapp_server.py` oder aktuelle Webapp-Datei
```python
# Add new imports
from chip_detector import ChipDetector
from sample_status_tracker import SampleStatusTracker

# Initialize components
chip_detector = ChipDetector()
status_tracker = SampleStatusTracker()

# New API endpoints
@app.route('/api/chip_status')
def api_chip_status():
    """Returns current status of all chips and samples"""
    return jsonify(status_tracker.get_all_status())

# Modify analysis runner to update status
def run_analysis_with_status_tracking():
    # Detect chips
    chips = chip_detector.detect_chips(idat_root_dir)

    # Run analysis with status updates
    for step in steps:
        for chip_id, chip_data in chips.items():
            for sample_id in chip_data['samples']:
                # Update status before processing
                status_tracker.update_sample_status(
                    sample_id, step, 'processing', {}
                )

                # Process sample...
                result = process_sample(sample_id, step)

                # Update status after processing
                status_tracker.update_sample_status(
                    sample_id, step, result['status'], result['metrics']
                )
```

#### 2. Pipeline Scripts Integration

**Modifikation: `run_analysis_with_diagnostics.py`**
- Nach jedem Step: Status-Update schreiben
- JSON-File für Status: `/data/output/sample_status.json`

**Modifikation: `step2_idat_extractor.py`**
- Nach Sample-Verarbeitung: Metrics loggen

**Modifikation: `step3_snp_analyzer.py`**
- Nach Genotyp-Calling: Call Rate berechnen und loggen

**Modifikation: `comprehensive_snp_diagnostics.py`**
- Nach PCA/CNV: Outlier-Status loggen

---

## Beispiel-Output

### sample_status.json (während Analyse)
```json
{
  "chips": {
    "chip1": {
      "serial": "208491470155",
      "samples": {
        "R01C01": {
          "status": "ok",
          "current_step": 3,
          "metrics": {
            "step2_betas": 712493,
            "step3_call_rate": 0.978,
            "step3_genotypes": {
              "AA": 450120,
              "AB": 212349,
              "BB": 50024
            }
          },
          "tooltip": "Call rate: 97.8%, 712,493 SNPs"
        },
        "R01C02": {
          "status": "warning",
          "current_step": 3,
          "metrics": {
            "step2_betas": 702384,
            "step3_call_rate": 0.921,
            "step3_genotypes": {
              "AA": 438920,
              "AB": 207349,
              "BB": 56115
            }
          },
          "tooltip": "Call rate: 92.1% (below 95% threshold)"
        },
        "R02C01": {
          "status": "error",
          "current_step": 2,
          "metrics": {
            "step2_betas": 345678,
            "step2_error": "Low probe count"
          },
          "tooltip": "IDAT extraction failed: only 345k probes"
        },
        "R02C02": {
          "status": "pending",
          "current_step": 0,
          "metrics": {},
          "tooltip": "Waiting to be processed"
        }
      }
    }
  },
  "current_step": 3,
  "current_step_name": "SNP Analysis",
  "total_steps": 8,
  "start_time": "2025-11-20T10:26:12",
  "elapsed_seconds": 847
}
```

---

## Implementierungs-Reihenfolge

**Phase 1: Backend (nach Analyse-Ende)**
1. `chip_detector.py` - Chip-Erkennung
2. `sample_status_tracker.py` - Status-Tracking
3. Pipeline-Integration (Status-Updates einfügen)

**Phase 2: API**
4. Status-API-Endpoints in Webapp

**Phase 3: Frontend**
5. HTML-Template
6. CSS-Styling
7. JavaScript-Logik

**Phase 4: Testing**
8. Test mit 1 Chip
9. Test mit 4 Chips
10. Test Echtzeit-Updates

---

## Dateien zu erstellen

1. `chip_detector.py` - Backend
2. `sample_status_tracker.py` - Backend
3. `chip_visualization.html` - Frontend Template
4. `chip_styles.css` - Styling
5. `chip_visualization.js` - Client-Logik
6. `status_api_endpoints.py` - API-Integration

## Dateien zu modifizieren

1. `webapp_server.py` (oder aktuelle Webapp)
2. `run_analysis_with_diagnostics.py`
3. `step2_idat_extractor.py`
4. `step3_snp_analyzer.py`
5. `comprehensive_snp_diagnostics.py`

---

**Status:** ✓ Design komplett vorbereitet
**Nächster Schritt:** Warten auf Analyse-Ende, dann Implementierung starten
