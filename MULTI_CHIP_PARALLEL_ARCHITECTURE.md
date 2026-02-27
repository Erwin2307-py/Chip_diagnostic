# Multi-Chip Parallel Processing - Architektur

**Problem:** Bei 4 Chips (96 Samples) ist sequenzielle Verarbeitung langsam
**Lösung:** Parallele Container für jeden Chip + PCA-Besonderheiten

---

## Architektur-Optionen

### Option 1: Vollständig Parallel (Empfohlen für Steps 1-3)
```
┌─────────────────────────────────────────────────────┐
│              Orchestrator Container                  │
│  - Chip Detection                                   │
│  - Container-Koordination                           │
│  - Status-Aggregation                               │
└─────────────────────────────────────────────────────┘
            │
            ├───────────┬───────────┬───────────┐
            ▼           ▼           ▼           ▼
        Container1  Container2  Container3  Container4
        (Chip 1)    (Chip 2)    (Chip 3)    (Chip 4)
        24 Samples  24 Samples  24 Samples  24 Samples
            │           │           │           │
        Step 1-3    Step 1-3    Step 1-3    Step 1-3
            │           │           │           │
            └───────────┴───────────┴───────────┘
                        │
                        ▼
            Step 6: PCA (alle Samples zusammen!)
```

### Option 2: Hybrid (Parallel + Merged PCA)
```
Phase 1 (Parallel):
- Step 1: Manifest (1x, shared)
- Step 2: IDAT Extraction (4x parallel)
- Step 3: SNP Calling (4x parallel)

Phase 2 (Merged):
- Step 6: PCA auf ALLEN 96 Samples gleichzeitig
  → Batch-Effect-Detection braucht alle Samples!
```

---

## PCA-Problem bei Chip-Separation

### ❌ **FALSCH:** PCA pro Chip einzeln
```python
# BAD - verliert Inter-Chip-Varianz!
for chip in chips:
    pca_chip1 = PCA(chip1_data)  # 24 samples
    pca_chip2 = PCA(chip2_data)  # 24 samples
    # → Kann Batch-Effekte ZWISCHEN Chips nicht detektieren!
```

**Problem:**
- PCA detektiert nur Within-Chip-Varianz
- **Batch-Effekte zwischen Chips werden übersehen**
- Hauptgrund für PCA: Inter-Chip-Vergleich!

### ✅ **RICHTIG:** PCA über alle Chips
```python
# GOOD - erkennt Batch-Effekte zwischen Chips
all_samples = merge(chip1_data, chip2_data, chip3_data, chip4_data)
pca_all = PCA(all_samples)  # 96 samples

# PCA zeigt dann:
# - PC1: Chip-Batch-Effekt? (Chips clustern getrennt?)
# - PC2: Biologische Varianz
```

**Vorteil:**
- Erkennt systematische Unterschiede zwischen Chips
- Zeigt ob ein Chip "outlier" ist
- Kann Quality-Unterschiede zwischen Runs sehen

---

## Empfohlene Implementierung

### Variante A: Smart Hybrid (Empfohlen)

**Parallel Processing:**
```yaml
Steps 1-3 (Parallel):
  Chip1_Container:
    - Step2: IDAT Extraction (24 samples)
    - Step3: SNP Calling (24 samples)
    - Output: chip1_snp_results.csv

  Chip2_Container:
    - Step2: IDAT Extraction (24 samples)
    - Step3: SNP Calling (24 samples)
    - Output: chip2_snp_results.csv

  # ... Chip 3 & 4 parallel
```

**Merged Diagnostics:**
```yaml
Step 6 (Single Container, all chips):
  Input:
    - chip1_snp_results.csv (24 samples)
    - chip2_snp_results.csv (24 samples)
    - chip3_snp_results.csv (24 samples)
    - chip4_snp_results.csv (24 samples)

  Merge:
    all_samples = concat(chip1, chip2, chip3, chip4)  # 96 samples

  PCA:
    pca = PCA(all_samples)  # 96 samples × 5k probes
    # → Batch-Effect-Detection funktioniert!

  Output:
    - PCA zeigt Chip-Separation?
    - Farbe pro Sample: Grün/Rot basierend auf PCA-Outlier
```

**Performance:**
- Step 2+3: 4x schneller (parallel)
- Step 6 PCA: Einmalig auf allen 96 Samples (~5-10 Sekunden)
- **Total:** ~75% Zeitersparnis

---

### Variante B: Vollständig Parallel (Falls PCA optional)

```python
# Wenn PCA NICHT kritisch ist:
for chip in [1, 2, 3, 4]:
    run_container(
        chip=chip,
        steps=[1, 2, 3, 4, 5, 6],  # Alle Steps inklusive PCA
        mode=1  # Standard mode ohne Full Diagnostics
    )

# → 4x parallele Container, vollständig unabhängig
# → ABER: Keine Inter-Chip-Batch-Detection
```

**Vorteil:**
- Maximale Parallelisierung
- Einfachste Implementierung

**Nachteil:**
- PCA pro Chip verliert Inter-Chip-Varianz-Information
- Batch-Effekte zwischen Chips nicht detektierbar

---

## Docker-Compose Setup (Variante A)

### docker-compose-multi-chip.yml
```yaml
version: '3.8'

services:
  chip1:
    image: novoscreen-snp-analysis:latest
    container_name: snp_chip1
    volumes:
      - ./plates/chip1:/data/idats
      - ./ManifestFile:/data/manifest
      - ./output/chip1:/data/output
      - ./temp:/data/temp
    environment:
      - CHIP_ID=chip1
      - CHIP_SERIAL=208491470155
    command: >
      python /analysis/run_analysis_with_diagnostics.py
      --mode 1
      --chip-id chip1
      --skip-diagnostics

  chip2:
    image: novoscreen-snp-analysis:latest
    container_name: snp_chip2
    volumes:
      - ./plates/chip2:/data/idats
      - ./ManifestFile:/data/manifest
      - ./output/chip2:/data/output
      - ./temp:/data/temp
    environment:
      - CHIP_ID=chip2
      - CHIP_SERIAL=208491470156
    command: >
      python /analysis/run_analysis_with_diagnostics.py
      --mode 1
      --chip-id chip2
      --skip-diagnostics

  chip3:
    image: novoscreen-snp-analysis:latest
    container_name: snp_chip3
    volumes:
      - ./plates/chip3:/data/idats
      - ./ManifestFile:/data/manifest
      - ./output/chip3:/data/output
      - ./temp:/data/temp
    environment:
      - CHIP_ID=chip3
      - CHIP_SERIAL=208491470157
    command: >
      python /analysis/run_analysis_with_diagnostics.py
      --mode 1
      --chip-id chip3
      --skip-diagnostics

  chip4:
    image: novoscreen-snp-analysis:latest
    container_name: snp_chip4
    volumes:
      - ./plates/chip4:/data/idats
      - ./ManifestFile:/data/manifest
      - ./output/chip4:/data/output
      - ./temp:/data/temp
    environment:
      - CHIP_ID=chip4
      - CHIP_SERIAL=208491470158
    command: >
      python /analysis/run_analysis_with_diagnostics.py
      --mode 1
      --chip-id chip4
      --skip-diagnostics

  diagnostics:
    image: novoscreen-snp-analysis:latest
    container_name: snp_diagnostics
    depends_on:
      - chip1
      - chip2
      - chip3
      - chip4
    volumes:
      - ./output:/data/output
      - ./ManifestFile:/data/manifest
    command: >
      python /analysis/run_merged_diagnostics.py
      --chip-results /data/output/chip*/snp_results.csv
      --mode 3
```

**Starten:**
```bash
docker-compose -f docker-compose-multi-chip.yml up -d
```

---

## Orchestrator Script

### multi_chip_orchestrator.py
```python
#!/usr/bin/env python3
"""
Multi-Chip Parallel Processing Orchestrator
"""
import subprocess
import time
from pathlib import Path
from chip_detector import ChipDetector


class MultiChipOrchestrator:
    def __init__(self, plates_dir, output_dir):
        self.plates_dir = Path(plates_dir)
        self.output_dir = Path(output_dir)
        self.chip_detector = ChipDetector()

    def run_parallel_analysis(self):
        """
        Runs analysis for multiple chips in parallel
        """
        # Detect all chips
        chips = self.chip_detector.detect_chips(self.plates_dir)
        print(f"Detected {len(chips)} chips")

        # Phase 1: Parallel processing (Steps 1-3)
        processes = []
        for chip_id, chip_data in chips.items():
            proc = self._start_chip_container(chip_id, chip_data)
            processes.append((chip_id, proc))

        # Wait for all chips to complete
        for chip_id, proc in processes:
            proc.wait()
            print(f"{chip_id} completed")

        # Phase 2: Merged diagnostics (Step 6 with PCA on all samples)
        self._run_merged_diagnostics(chips)

    def _start_chip_container(self, chip_id, chip_data):
        """Starts Docker container for one chip"""
        cmd = [
            'docker', 'run', '--rm',
            '-v', f"{chip_data['idat_dir']}:/data/idats",
            '-v', f"{self.output_dir}/ManifestFile:/data/manifest",
            '-v', f"{self.output_dir}/{chip_id}:/data/output",
            '-e', f"CHIP_ID={chip_id}",
            '-e', f"CHIP_SERIAL={chip_data['serial']}",
            'novoscreen-snp-analysis:latest',
            'python', '/analysis/run_analysis_with_diagnostics.py',
            '--mode', '1',
            '--skip-diagnostics'
        ]

        print(f"Starting container for {chip_id}...")
        proc = subprocess.Popen(cmd)
        return proc

    def _run_merged_diagnostics(self, chips):
        """Runs diagnostics on merged data from all chips"""
        print("\nRunning merged diagnostics with PCA on all samples...")

        # Collect all SNP results
        chip_results = []
        for chip_id in chips.keys():
            result_file = self.output_dir / chip_id / "snp_results.csv"
            if result_file.exists():
                chip_results.append(str(result_file))

        if not chip_results:
            print("No chip results found!")
            return

        # Run diagnostics container with all data
        cmd = [
            'docker', 'run', '--rm',
            '-v', f"{self.output_dir}:/data/output",
            '-v', f"{self.output_dir}/ManifestFile:/data/manifest",
            'novoscreen-snp-analysis:latest',
            'python', '/analysis/run_merged_diagnostics.py',
            '--chip-results', ','.join(chip_results),
            '--output-dir', '/data/output/merged_diagnostics',
            '--mode', '3'
        ]

        subprocess.run(cmd)
        print("Merged diagnostics complete!")


if __name__ == '__main__':
    orchestrator = MultiChipOrchestrator(
        plates_dir='/path/to/plates',
        output_dir='/path/to/output'
    )
    orchestrator.run_parallel_analysis()
```

---

## Merged Diagnostics Script

### run_merged_diagnostics.py
```python
#!/usr/bin/env python3
"""
Merged Diagnostics - PCA über alle Chips
"""
import pandas as pd
import sys
from pathlib import Path
from comprehensive_snp_diagnostics import SNPDiagnostics


def run_merged_diagnostics(chip_result_files, output_dir):
    """
    Führt Diagnostics auf kombinierten Daten aus

    Wichtig: PCA wird auf ALLEN Samples gleichzeitig durchgeführt!
    """
    print("Loading chip results...")

    # Load and merge all chip results
    dfs = []
    for result_file in chip_result_files:
        df = pd.read_csv(result_file)
        chip_id = Path(result_file).parent.name
        df['chip_id'] = chip_id  # Tag samples with chip
        dfs.append(df)

    merged_df = pd.concat(dfs, ignore_index=True)
    print(f"Merged data: {merged_df['sample'].nunique()} samples, "
          f"{merged_df['probe_id'].nunique()} probes")

    # Save merged data
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    merged_file = output_path / "merged_snp_results.csv"
    merged_df.to_csv(merged_file, index=False)

    # Run diagnostics with PCA on ALL samples
    print("\nRunning PCA on all 96 samples...")
    diagnostics = SNPDiagnostics(
        snp_results_file=merged_file,
        manifest_file=None,
        output_dir=output_path
    )

    # Load data
    df = diagnostics._load_data()

    # Run PCA (this will use all samples!)
    diagnostics._batch_pca_analysis(df)

    # Check PCA results for batch effects
    pca_results = diagnostics.results.get('batch_effects', {}).get('pca', {})

    if 'components' in pca_results:
        # Analyze: Do chips cluster separately?
        # PC1 high variance → possible batch effect
        explained_var = pca_results['explained_variance']
        if explained_var[0] > 0.3:  # PC1 > 30%
            print("\n⚠ WARNING: High PC1 variance detected!")
            print("   Possible batch effect between chips!")
            print("   Consider batch correction (ComBat)")

    # Save diagnostics
    diagnostics._save_results()
    print(f"\nDiagnostics saved to: {output_path}")


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('--chip-results', required=True,
                       help='Comma-separated list of chip result CSV files')
    parser.add_argument('--output-dir', required=True)
    parser.add_argument('--mode', default='3')

    args = parser.parse_args()

    chip_files = args.chip_results.split(',')
    run_merged_diagnostics(chip_files, args.output_dir)
```

---

## Performance-Vergleich

### Sequenziell (Aktuell):
```
1 Chip (24 samples):  ~5 Minuten
4 Chips (96 samples): ~20 Minuten
```

### Parallel (Empfohlen):
```
4 Chips parallel:     ~5 Minuten (Steps 1-3)
Merged Diagnostics:   ~2 Minuten (PCA alle samples)
Total:                ~7 Minuten

→ 65% Zeitersparnis!
```

---

## Visualisierung mit Parallelen Containern

Die Chip-Visualisierung bleibt gleich:
- Webapp sammelt Status von allen 4 Containern
- Jeder Container schreibt in eigene `sample_status.json`
- Orchestrator aggregiert Status → ein API-Endpoint

```python
@app.route('/api/chip_status')
def api_chip_status():
    status = {}
    for chip_id in ['chip1', 'chip2', 'chip3', 'chip4']:
        chip_status_file = f'output/{chip_id}/sample_status.json'
        if Path(chip_status_file).exists():
            with open(chip_status_file) as f:
                status[chip_id] = json.load(f)
    return jsonify(status)
```

---

## Empfehlung

✅ **Variante A: Smart Hybrid**
- Steps 1-3: 4 parallele Container
- Step 6 PCA: 1 Container, alle 96 Samples
- **Bester Trade-off:** Performance + korrekte Batch-Detection

---

**Zusammenfassung:**
- ✅ Parallele Container für Steps 1-3 (IDAT + SNP)
- ✅ **Merged PCA** auf allen Samples (kritisch für Batch-Detection!)
- ✅ Chip-Visualisierung funktioniert mit beiden Architekturen
- ⚠ Niemals PCA pro Chip einzeln (verliert Inter-Chip-Varianz!)
