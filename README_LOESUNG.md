# Genome Studio Docker - Lösung und Anleitung

## Problem-Diagnose

Die IDAT-Dateien werden **erfolgreich erkannt** (24 Samples mit je 2 Dateien = 48 IDAT files), aber es gibt zwei technische Probleme:

1. **mepylome**: Fehler beim Laden des Array-Manifests (`KeyError: 'Probe_Type'`)
2. **methylprep**: Lädt die IDATs erfolgreich, aber Manifest-Download schlägt fehl

Das Array hat **740,480 Probes** - das ist ein **ungewöhnliches Array-Format**, das nicht standard EPIC/450K ist.

## Erstellte Tools

### 1. Analyse-Scripts

#### `run_docker_analysis.py`
Führt die Standard-Pipeline im Docker aus:
```bash
python run_docker_analysis.py
```

#### `run_robust_analysis.py`
Führt die robuste Version mit methylprep-Fallback aus:
```bash
python run_robust_analysis.py
```

#### `test_pipeline.py`
Testet die Pipeline lokal (ohne Docker):
```bash
python test_pipeline.py
```

### 2. Shift-Analyse Tool

#### `analyze_shifts.py`
**Detaillierte Shift-Ursachen-Analyse** (nutzt die SNP-Ergebnisse):

```bash
python analyze_shifts.py --results-dir output_idat
```

**Features:**
- Beta-Wert-Verteilung der Shifts
- Kategorisierung (extreme_low, boundary, mid_range, etc.)
- Signal-Intensitäts-Analyse
- Genotyp-Verteilung
- Chromosomale Verteilung
- Sample-spezifische Muster
- Probe-spezifische Muster
- Automatische Empfehlungen

**Output:**
- `shift_analysis/detailed_shifts.csv` - Alle Shifts mit Details
- `shift_analysis/shifts_by_sample.csv` - Shift-Counts pro Sample
- `shift_analysis/shifts_by_probe.csv` - Shift-Counts pro Probe
- `shift_analysis/shift_summary.json` - Zusammenfassung als JSON
- `shift_analysis/recommendations.json` - Automatische Empfehlungen

### 3. Batch-Dateien (Windows)

#### `run_analysis.bat`
Einfacher Start der Analyse:
```cmd
run_analysis.bat
```

#### `start.bat`
Interaktives Menu-System (bereits vorhanden)

## Lösungsansätze

### Option 1: Manifest-Problem beheben

Das Array-Manifest muss heruntergeladen werden. Mögliche Lösungen:

1. **Internet-Verbindung** im Container prüfen
2. **Manifest manuell** herunterladen und ins IDAT-Verzeichnis legen
3. **Array-Typ** explizit angeben

### Option 2: Alternative Tools

Wenn mepylome/methylprep nicht funktionieren:

1. **sesame** (R/Bioconductor) - sehr robust
2. **minfi** (R/Bioconductor) - Standard-Tool
3. **Eigene IDAT-Reader** - Direkter Zugriff auf Roh-Daten

### Option 3: Genome Studio (Original)

Falls die Docker-Lösung nicht funktioniert:
- Illumina Genome Studio herunterladen
- IDAT-Dateien laden
- SNP-Analyse durchführen
- Ergebnisse exportieren
- Dann `analyze_shifts.py` auf die exportierten Daten anwenden

## Wenn die Pipeline funktioniert

Sobald die SNP-Analyse erfolgreich läuft:

### 1. Ergebnisse prüfen

```bash
ls -lh output_idat/snp_analysis/
# snp_results.csv - Alle SNP-Calls
# shifted_snps.csv - Nur Shifts
```

### 2. Shift-Analyse durchführen

```bash
python analyze_shifts.py --results-dir output_idat
```

### 3. Ergebnisse interpretieren

Die Shift-Analyse zeigt:

**Beta-Kategorien:**
- `extreme_low` (0-0.15): Fast AA, aber nicht ganz → Schwaches Signal oder technische Variation
- `low_boundary` (0.15-0.3): Knapp unter AA-Grenze → Threshold-Problem
- `AA_AB_boundary` (0.3-0.35): Zwischen AA und AB → Unsichere Calls
- `mid_range` (0.35-0.65): Klar AB → Echte Heterozygotie
- `AB_BB_boundary` (0.65-0.7): Zwischen AB und BB → Unsichere Calls
- `high_boundary` (0.7-0.85): Knapp über BB-Grenze → Threshold-Problem
- `extreme_high` (0.85-1.0): Fast BB, aber nicht ganz → Schwaches Signal

**Signal-Intensität:**
- **Low signal**: Shifts durch schwache Hybridisierung
- **High imbalance**: Shifts durch unbalancierte Allel-Signale
- **Ratio-Probleme**: Methylated/Unmethylated-Verhältnis abnormal

**Sample-Muster:**
- Viele Shifts in einem Sample → **Sample-Qualität** prüfen
- Gleichmäßig verteilt → **Normale biologische Variation**

**Probe-Muster:**
- Probe in vielen Samples verschoben → **Probe-Design-Problem**
- SNP in repetitiver Region → **Falsche Hybridisierung**

## Shift-Ursachen (Biologie vs. Technik)

### Technische Ursachen:
1. **Schwache Signale** → Hybridisierungs-Probleme
2. **Threshold-Nähe** → Genotyp-Calling-Parameter anpassen
3. **Array-Qualität** → Scan-Probleme, Kratzer, Kontamination
4. **Probe-Design** → Cross-Hybridisierung, repetitive Sequenzen

### Biologische Ursachen:
1. **Copy Number Variations (CNV)** → Echte genomische Veränderungen
2. **Allelic Imbalance** → Loss of Heterozygosity (LOH)
3. **Mosaicism** → Zellpopulation mit unterschiedlichen Genotypen
4. **Sample Swap** → Probe-Verwechslung

## Dateien-Übersicht

```
genome_studio_docker/
├── 208491470155/                    # IDAT-Dateien (Input)
│   ├── *_Grn.idat                   # Green channel (24 files)
│   ├── *_Red.idat                   # Red channel (24 files)
│   └── *.xml, *.jpg, *.txt          # Metadata
│
├── output_idat/                     # Ergebnisse (Output)
│   ├── snp_analysis/
│   │   ├── snp_results.csv          # Alle SNP-Calls
│   │   └── shifted_snps.csv         # Nur Shifts
│   ├── vcf_files/
│   │   └── genotypes.vcf[.gz]       # VCF-Export
│   ├── imputed/
│   │   └── imputed.vcf.gz           # Beagle-Imputation
│   ├── reports/
│   │   ├── quality_metrics.json     # QC-Metriken
│   │   ├── final_report.json        # Zusammenfassung
│   │   └── final_report.txt         # Human-readable
│   └── shift_analysis/              # Shift-Analyse (neu!)
│       ├── detailed_shifts.csv      # Detaillierte Shift-Liste
│       ├── shifts_by_sample.csv     # Pro Sample
│       ├── shifts_by_probe.csv      # Pro Probe
│       ├── shift_summary.json       # JSON-Zusammenfassung
│       └── recommendations.json     # Empfehlungen
│
├── genome_studio_complete.py        # Original-Pipeline
├── genome_studio_robust.py          # Robuste Version (methylprep)
├── run_interactive.py               # Interaktives Menu
├── analyze_shifts.py                # Shift-Analyse-Tool ⭐
├── run_docker_analysis.py           # Docker-Wrapper
├── run_robust_analysis.py           # Robust Docker-Wrapper
├── test_pipeline.py                 # Lokaler Test
├── Dockerfile                       # Container-Definition
└── README_LOESUNG.md                # Diese Datei

Scripts im 12.11.2025/:
└── setup_genome_studio.py           # Production-Setup
```

## Nächste Schritte

### Sofort:
1. **Prüfen Sie**, ob `beta_values.pkl` im 208491470155-Ordner liegt
2. Wenn ja: `python analyze_shifts.py` direkt ausführen

### Kurzfristig:
1. **Array-Typ** identifizieren (welches Illumina-Array ist das?)
2. **Manifest** manuell herunterladen
3. **methylprep** mit explizitem Array-Typ neu ausführen

### Langfristig:
1. **R/Bioconductor** mit minfi/sesame testen
2. **Genome Studio** (Original) als Fallback
3. **Eigenen IDAT-Reader** entwickeln für dieses spezielle Array

## Kontakt und Support

Bei Problemen:
1. Prüfen Sie die Log-Ausgaben genau
2. Dokumentieren Sie die Fehlermeldungen
3. Prüfen Sie, welche Dateien tatsächlich erstellt wurden
4. Nutzen Sie `analyze_shifts.py` sobald SNP-Daten vorliegen

## Shift-Analyse Beispiel

Angenommen, die Pipeline läuft erfolgreich:

```bash
# 1. SNP-Analyse durchführen
python run_robust_analysis.py

# 2. Ergebnisse prüfen
ls -lh output_idat/snp_analysis/snp_results.csv

# 3. Shift-Analyse starten
python analyze_shifts.py --results-dir output_idat

# 4. Ergebnisse ansehen
cat output_idat/shift_analysis/shift_summary.json
cat output_idat/shift_analysis/recommendations.json

# 5. Detaillierte Shifts in Excel öffnen
# output_idat/shift_analysis/detailed_shifts.csv
```

Die Shift-Analyse gibt Ihnen:
- **Welche SNPs** verschieben sich
- **In welchen Samples**
- **Warum** (Signal-Probleme, Threshold, biologisch)
- **Was tun** (Empfehlungen)

## Wichtige Parameter

In `genome_studio_complete.py` / `genome_studio_robust.py`:

```python
self.shift_threshold = 0.15  # Shift-Empfindlichkeit (0.1-0.2)
self.min_call_rate = 0.95    # Minimale Call-Rate (0.9-0.98)

# Genotyp-Calling Thresholds:
# AA: beta < 0.3
# AB: 0.3 <= beta <= 0.7
# BB: beta > 0.7
```

**Anpassung:**
- Mehr Shifts finden: `shift_threshold = 0.1`
- Weniger False Positives: `shift_threshold = 0.2`
- Strengeres Calling: AA < 0.25, BB > 0.75
- Lockereres Calling: AA < 0.35, BB > 0.65
