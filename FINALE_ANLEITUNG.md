# 🎯 FINALE ANLEITUNG - NovoScreen01 SNP Analyse

## ✅ Was funktioniert

1. **✓ IDAT-Dateien werden erkannt**: Alle 24 Samples (48 IDAT-Dateien)
2. **✓ Manifest geladen**: NovoScreen01 mit 712,629 SNP Probes
3. **✓ Chunk-based Processing**: Memory-optimierte Manifest-Verarbeitung
4. **✓ methylprep lädt IDATs**: Alle 24 Samples erfolgreich geladen
5. **✓ Docker-Setup**: Container gebaut und funktioniert
6. **✓ Erweiterte Shift-Analyse**: BAF/LRR/Batch-Effekte implementiert
7. **✓ HTML-Dashboard**: Interaktive Oberfläche erstellt

## 🚀 SCHNELLSTART

### Option 1: Python-Pipeline (EMPFOHLEN - kein Docker-RAM-Problem)

```bash
# 1. Python-Dependencies installieren (falls noch nicht vorhanden)
pip install pandas numpy scipy methylprep scikit-learn

# 2. Komplette Analyse ausführen
python RUN_ANALYSIS_PYTHON.py
```

Dies führt automatisch aus:
1. SNP-Analyse mit Low-Memory Manifest-Loading
2. Erweiterte Shift-Analyse (BAF/LRR/Batch)
3. HTML-Dashboard-Generierung
4. Öffnet dashboard.html im Browser

### Option 2: Batch-Datei (Windows)

```cmd
RUN_COMPLETE_ANALYSIS.bat
```

## 📊 Erstellte Tools und Features

### 1. SNP-Analyse-Pipelines

**`genome_studio_lowmem.py`** (Memory-optimiert)
- Chunk-based Manifest-Loading (50.000 Probes pro Chunk)
- Nur notwendige Spalten laden
- Funktioniert mit begrenztem RAM

**`genome_studio_with_manifest.py`** (Original mit Manifest)
- Vollständiges Manifest-Loading
- Benötigt mehr RAM

**`genome_studio_robust.py`** (Mit Fallbacks)
- methylprep als Primary
- mepylome als Fallback

### 2. Erweiterte Shift-Analyse

**`advanced_shift_analysis.py`**

Implementiert kompletten Diagnose-Workflow:

#### (a) Globale Effekte (Dye/Scanner/Prozess)
- Batch-PCA auf BAF
- F-Test für Batch-Clustering
- p < 0.05 → Batch-Effekt detektiert

#### (b) Batch/Platten-Effekte
- ANOVA auf BAF pro SNP über Batches
- Delta BAF > 0.05 → Batch-spezifisch
- Levene-Test für Varianz-Homogenität

#### (c) Locus-spezifische Ursachen
- **Probe**: 3-Cluster GMM auf BAF
- **Shift-Score**: min(dist zu {0, 0.5, 1})
- **CNV**: LRR-Mean, AB-Split-Pattern
- **HWE**: Chi²-Test, p < 0.001 → Strand/Allele-Problem

#### (d) Sample-spezifische Qualität
- **Call Rate**: < 0.95 → LOW_CALL_RATE
- **LRR SD**: > 0.35 → HIGH_LRR_SD
- **BAF Drift**: > 0.15 → BAF_DRIFT

**Schwellenwerte (anpassbar):**
```python
shift_score_threshold = 0.10        # Clusterzentren zu 0/0.5/1
cluster_separation_threshold = 6    # zwischen/innerhalb Varianz
batch_delta_baf_threshold = 0.05    # Batch-Unterschied
lrr_sd_threshold = 0.35             # Sample-Qualität
```

**Output-Dateien:**
- `sample_qc.csv` - QC pro Sample
- `batch_pca.csv` - PCA-Ergebnisse
- `cluster_analysis.csv` - Pro-SNP Cluster
- `batch_effects.csv` - Batch-spezifische Shifts
- `hwe_check.csv` - HWE-Deviationen
- `cnv_context.csv` - CNV-Likelihood
- `shift_classification.csv` - **A/B/C/D Klassifizierung**
- `comprehensive_report.json/txt` - Zusammenfassung

### 3. HTML-Dashboard

**`generate_enhanced_dashboard.py`** (NEU - Erweiterte Version)

Generiert umfassendes interaktives Dashboard mit allen Analyse-Ergebnissen:

**Features:**
- 📊 Statistik-Karten (Total SNPs, Samples, Shifts, Shift Rate)
- 🎨 Shift-Klassifizierung (A: Global, B: Batch, C: Locus, D: Sample)
- 🔬 **7 Interactive Tabs:**
  - **Übersicht**: Klassifizierung & Genotyp-Verteilung
  - **SNP Daten**: Alle SNPs mit Multi-Filter (Sample, Chr, Genotyp, Shift)
  - **Sample QC**: Call Rate, LRR SD, BAF Drift, Quality Badges
  - **Klassifizierung**: A/B/C/D Details mit Primary Cause
  - **Batch-Effekte**: Delta BAF, p-values, F-statistics
  - **Cluster-Analyse**: Cluster-Zentren, Shift-Scores, Separation
  - **HWE & CNV**: Hardy-Weinberg Tests & CNV-Likelihood
- ✅ **Sample-Auswahl**: Multi-Select für alle oder individuelle Samples
- 🔍 **Erweiterte Filter**: Chromosom, Genotyp, Shift Status
- 🔎 **Echtzeit-Suche**: In allen Tabellen nach Probe-ID/Sample
- 📥 **CSV Export**: Gefilterte Daten exportieren
- 📄 **Pagination**: 50 Zeilen pro Seite für Performance
- 📱 **Responsive Design**: Mobile/Tablet/Desktop optimiert

**Öffnen:**
```
output_idat/dashboard_enhanced.html
```

## 📁 Output-Struktur

```
output_idat/
├── snp_analysis/
│   ├── snp_results.csv              # Alle SNP-Calls mit Beta, Genotyp, Shift
│   ├── shifted_snps.csv             # Nur Shifts
│   └── demo_results.csv             # (Falls keine echten Daten)
│
├── vcf_files/
│   └── genotypes.vcf                # Standard VCF mit GT:BT Format
│
├── imputed/
│   └── imputed.vcf.gz               # Beagle-Imputation (falls erfolgreich)
│
├── reports/
│   ├── quality_metrics.json         # QC-Statistiken
│   ├── final_report.json            # Strukturierte Zusammenfassung
│   └── final_report.txt             # Human-readable
│
├── advanced_shift_analysis/
│   ├── sample_qc.csv                # ✓ Sample Quality (Call Rate, LRR SD, BAF Drift)
│   ├── batch_pca.csv                # ✓ PCA-Ergebnisse (PC1, PC2, Batch)
│   ├── cluster_analysis.csv         # ✓ Cluster-Zentren & Shift-Scores
│   ├── batch_effects.csv            # ✓ Batch-ANOVA (Delta BAF, p-values)
│   ├── hwe_check.csv                # ✓ HWE Chi², Strand-Probleme
│   ├── cnv_context.csv              # ✓ LRR-Mittel, AB-Split, CNV-Likelihood
│   ├── shift_classification.csv     # ✓ A/B/C/D Kategorien
│   ├── comprehensive_report.json    # ✓ Vollständiger Report
│   └── comprehensive_report.txt     # ✓ Text-Zusammenfassung
│
├── snp_lookup.json                  # Manifest-Lookup (wiederverwendbar)
├── dashboard.html                   # ✓ Basis-Dashboard (einfach)
└── dashboard_enhanced.html          # ✓ Erweitertes Dashboard (EMPFOHLEN)
```

## 🔧 Shift-Diagnose-Workflow

### 1. Dashboard öffnen
```
# Erweitertes Dashboard (EMPFOHLEN)
firefox output_idat/dashboard_enhanced.html

# Oder direkt via Python öffnen
python RUN_ANALYSIS_PYTHON.py  # Öffnet automatisch
```

**Dashboard-Navigation:**
- **Tab "Übersicht"**: Schneller Überblick über Klassifizierung
- **Tab "SNP Daten"**: Detaillierte Filterung nach Sample/Chr/Genotyp
- **Tab "Sample QC"**: Quality Control Metriken
- **Tab "Klassifizierung"**: A/B/C/D Details pro SNP
- **Tab "Batch-Effekte"**: Batch-ANOVA Ergebnisse
- **Tab "Cluster-Analyse"**: Cluster-Zentren und Shift-Scores
- **Tab "HWE & CNV"**: Hardy-Weinberg Tests und CNV-Likelihood

### 2. Shift-Klassifizierung prüfen
- **A (Global)**: Alle Samples betroffen → Dye-Bias, Scanner-Drift, Normalisierung
- **B (Batch)**: Platten-spezifisch → Reagenzien-Lot, Temperatur, Datum
- **C (Locus)**: SNP-spezifisch → Probe-Design, CNV, Strand-Mismatch
- **D (Sample)**: Einzelne Samples → WGA, Degradation, niedrige Menge

### 3. Sample QC überprüfen
Öffne: `advanced_shift_analysis/sample_qc.csv`

Problematische Samples:
- **LOW_CALL_RATE**: < 95% → DNA-Qualität/-Menge prüfen
- **HIGH_LRR_SD**: > 0.35 → Degradation, WGA-Artefakte
- **BAF_DRIFT**: > 0.15 → Normalisierung fehlgeschlagen

### 4. Batch-Effekte identifizieren
Öffne: `advanced_shift_analysis/batch_effects.csv`

Filter: `p_value < 0.05` AND `delta_baf > 0.05`
→ Diese SNPs zeigen signifikante Batch-Unterschiede

**Ursachen:**
- Färbung/Scanner unterschiedlich
- Reagenzien-Lot gewechselt
- Prozess-Änderung zwischen Batches

### 5. Locus-Probleme analysieren
Öffne: `advanced_shift_analysis/cnv_context.csv`

**CNV-Verdacht:**
- `lrr_mean` deutlich ≠ 0 (Deletion/Duplikation)
- `ab_split > 0.15` (AB-Cluster gespalten)

Öffne: `advanced_shift_analysis/hwe_check.csv`

**HWE-Deviation:**
- `hwe_p < 0.001` → Strand/Allele-Mapping-Fehler
- Besonders bei palindromischen SNPs (A/T, C/G)

### 6. Cluster-Zentren prüfen
Öffne: `advanced_shift_analysis/cluster_analysis.csv`

Erwartete Zentren: 0.0, 0.5, 1.0

**Shift-Score > 0.10:**
- `center_0 > 0.1` → AA verschoben
- `center_1 ≠ 0.5` → AB verschoben
- `center_2 < 0.9` → BB verschoben

## 🎨 HTML-Dashboard Nutzung (Enhanced)

### Navigation
1. **Summary Cards** (oben): Total SNPs, Samples, Shifted SNPs, Shift Rate
2. **7 Tabs**: Übersicht, SNP Daten, Sample QC, Klassifizierung, Batch-Effekte, Cluster-Analyse, HWE & CNV

### Tab "SNP Daten" - Interaktive Filter
**Sample-Auswahl:**
- Multi-Select Checkboxen für alle Samples
- "Alle auswählen" für schnelle Selektion
- Einzelne Samples an-/abwählen

**Filter:**
- **Chromosom**: Dropdown mit allen Chr
- **Genotyp**: AA, AB, BB, NC
- **Shift Status**: Alle / Nur Shifts / Keine Shifts
- **Probe-ID Suche**: Echtzeit-Filter nach Probe-ID oder SNP

**Aktionen:**
- **Filter anwenden**: Tabelle aktualisieren
- **Zurücksetzen**: Alle Filter löschen
- **CSV Export**: Gefilterte Daten als CSV herunterladen

**Pagination:**
- 50 Zeilen pro Seite
- "Zurück" / "Weiter" Navigation
- Anzahl Ergebnisse angezeigt

### Tab "Sample QC"
- Echtzeit-Suche nach Sample-Name
- Quality Badges: GOOD (grün), WARNING (gelb), FAIL (rot)
- Call Rate, LRR SD, BAF Drift Metriken
- Issues-Spalte mit erkannten Problemen

### Tab "Klassifizierung"
- A/B/C/D Kategorien pro SNP/Sample
- Primary Cause Identifikation
- Shift-Scores sortierbar

### Tab "Batch-Effekte"
- Delta BAF zwischen Batches
- p-values und F-statistics
- Levene-Test für Varianz-Homogenität
- Signifikanz-Badge (p < 0.05, delta > 0.05)

### Tab "Cluster-Analyse"
- Cluster-Zentren: 0 (AA), 1 (AB), 2 (BB)
- Shift-Scores: Abweichung von 0/0.5/1
- Cluster-Separation Metric

### Tab "HWE & CNV"
- **HWE**: Chi²-Statistic, p-values, Genotyp-Counts
- **CNV**: LRR-Mean/Variance, AB-Split, CNV-Likelihood

### Allgemeine Features
- **Echtzeit-Suche**: In allen Tabellen verfügbar
- **Sortierung**: Click auf Spalten-Header
- **Hover-Effekte**: Details bei Mouseover
- **Responsive**: Funktioniert auf Mobile/Tablet/Desktop
- **Badges**: Farbcodierte Quality/Status-Labels
- **Info-Boxen**: Interpretations-Hilfen in jedem Tab

## 🔍 Häufige Shift-Ursachen

### 1. Globale Shifts (Kategorie A)
**Symptom**: Alle Cluster verschoben, alle Samples betroffen

**Ursachen:**
- Dye-Normalisierung fehlerhaft
- Scanner-Kalibrierung
- Veraltete Clusterdatei (.egt)

**Lösung:**
- Neue Normalisierung mit aktueller Referenz
- Scanner-Wartung
- Projekt-spezifisches Clustering

### 2. Batch-Shifts (Kategorie B)
**Symptom**: Unterschied zwischen Platten/Batches

**Ursachen:**
- Reagenzien-Lot gewechselt
- Temperatur-Schwankungen
- Unterschiedliche Scanner
- Zeitliche Prozess-Drift

**Lösung:**
- Batch-Correction (z.B. ComBat)
- Prozess standardisieren
- Kontroll-Samples über Batches streuen

### 3. Locus-Shifts (Kategorie C)
**Symptom**: Spezifische SNPs immer verschoben

**Ursachen:**
- **Probe-Design**: Cross-Hybridisierung, nicht-eindeutige Sequenz
- **Strand-Mismatch**: TOP/BOT vs. Referenz, falsches A/B-Mapping
- **CNV**: Copy Number Variation am Locus
- **Polymorphismen**: In Sonden-Bindestelle (MAF > 1% innerhalb 20bp)

**Lösung:**
- SNPs mit Probe-Problemen ausschließen
- Strand/Allele-Mapping korrigieren
- CNV-Regionen separat behandeln

### 4. Sample-Shifts (Kategorie D)
**Symptom**: Einzelne Samples zeigen viele Shifts

**Ursachen:**
- **WGA vs. gDNA**: Whole Genome Amplification-Artefakte
- **Degradation**: Fragmentierte DNA
- **Niedrige Menge**: < Empfohlenes Minimum
- **Kontamination**: DNA-Mix

**Lösung:**
- Samples mit Quality < GOOD ausschließen
- DNA-QC vor Array (Nanodrop, Qubit)
- WGA-korrigierte Analyse

## 💡 Erweiterte Nutzung

### Parameter anpassen

**advanced_shift_analysis.py (Zeile 34-37):**
```python
self.shift_score_threshold = 0.10        # Sensitiver: 0.08, Spezifischer: 0.15
self.cluster_separation_threshold = 6    # Schwache Trennung
self.batch_delta_baf_threshold = 0.05    # Batch-Unterschied
self.lrr_sd_threshold = 0.35             # Sample-Qualität
```

**genome_studio_lowmem.py (Zeile 39):**
```python
self.shift_threshold = 0.15              # Standard, anpassbar 0.10-0.20
```

**Genotyp-Calling (Zeile 390-396):**
```python
def _call_genotype(self, beta):
    if pd.isna(beta):
        return "NC"
    if beta < 0.3:      # Ändern: 0.25 (strenger) oder 0.35 (lockerer)
        return "AA"
    elif beta > 0.7:    # Ändern: 0.65 oder 0.75
        return "BB"
    return "AB"
```

### Batch-Informationen hinzufügen

Falls Sie echte Batch/Platten-IDs haben, bearbeiten Sie:

**advanced_shift_analysis.py (Zeile 63-64):**
```python
# Ersetzen durch echte Batch-Info
df['batch'] = df['sample'].str.extract(r'Batch(\d+)', expand=False)
df['plate'] = df['sample'].str.extract(r'Plate(\d+)', expand=False)
```

## 📞 Troubleshooting

### Problem: Docker "Out of Memory"
**Lösung**: Python-Pipeline nutzen (kein Docker)
```bash
python RUN_ANALYSIS_PYTHON.py
```

### Problem: methylprep lädt falsches Manifest
**Symptom**: "Probe count (740480) falls outside..."

**Ursache**: methylprep erkennt NovoScreen nicht

**Lösung**: Manifest-Parameter übergeben (bereits implementiert in lowmem.py)

### Problem: Keine Shifts gefunden
**Prüfen:**
1. Shift-Threshold zu hoch? (Standard: 0.15)
2. Daten bereits normalisiert?
3. `shifted_snps.csv` leer aber `snp_results.csv` voll?

**Lösung**: Threshold senken auf 0.10

### Problem: Dashboard zeigt "No data"
**Prüfen:**
```bash
ls -lh output_idat/snp_analysis/snp_results.csv
```

Falls vorhanden:
```bash
python generate_dashboard.py --results-dir output_idat
```

## 🎯 Zusammenfassung

**Sie haben jetzt:**
1. ✅ Memory-optimierte SNP-Analyse-Pipeline
2. ✅ Erweiterte Shift-Diagnose (A/B/C/D Klassifizierung)
3. ✅ BAF/LRR/Batch-Effekt-Analyse
4. ✅ HWE/CNV/Strand-Checks
5. ✅ Interaktives HTML-Dashboard
6. ✅ Vollständige Dokumentation

**Ausführen:**
```bash
python RUN_ANALYSIS_PYTHON.py
```

**Dann:**
1. Dashboard öffnen: `output_idat/dashboard_enhanced.html` (öffnet automatisch)
2. **Tab "Übersicht"**: Shift-Klassifikation (A/B/C/D) prüfen
3. **Tab "SNP Daten"**: Samples/Chr/Genotypen filtern und exportieren
4. **Tab "Sample QC"**: Quality Metriken überprüfen
5. **Tab "Batch-Effekte"**: Signifikante Batch-Unterschiede identifizieren
6. **Tab "Cluster-Analyse"**: Verschobene Cluster erkennen
7. **Tab "HWE & CNV"**: Strand-Probleme und CNVs finden
8. Ursachen beheben basierend auf A/B/C/D-Kategorien

**Zusätzliche Features:**
- CSV-Export jeder gefilterten Tabelle
- Multi-Sample-Selektion für Vergleiche
- Echtzeit-Suche in allen Tabellen
- Interpretations-Hilfen in Info-Boxen

Viel Erfolg! 🚀
