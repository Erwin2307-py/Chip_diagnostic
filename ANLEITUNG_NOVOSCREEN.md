# NovoScreen SNP-Analyse System - Vollständige Anleitung

## Inhaltsverzeichnis
1. [Übersicht](#übersicht)
2. [Systemanforderungen](#systemanforderungen)
3. [Installation und Setup](#installation-und-setup)
4. [Analyse-Modi](#analyse-modi)
5. [Schritt-für-Schritt Anleitung](#schritt-für-schritt-anleitung)
6. [Output-Formate](#output-formate)
7. [Qualitätsbericht-System](#qualitätsbericht-system)
8. [Erweiterte Funktionen](#erweiterte-funktionen)
9. [Fehlerbehebung](#fehlerbehebung)
10. [Beispiele](#beispiele)

---

## Übersicht

Das NovoScreen SNP-Analyse-System ist eine Docker-basierte Pipeline zur Analyse von Illumina BeadChip-Daten (IDAT-Dateien). Es bietet eine Alternative zu Illumina's proprietärer Genome Studio Software.

### Hauptfunktionen

✅ **SNP-Genotypisierung** - Automatische Genotyp-Bestimmung (AA, AB, BB, NC)
✅ **Shift-Erkennung** - Identifikation von allelic imbalance und Kopienzahl-Variationen
✅ **Qualitätsberichte** - Automatische Identifikation problematischer SNPs
✅ **Flexible Output-Formate** - Sample-weise oder SNP-weise Aggregation
✅ **Multiple Analyse-Modi** - Standard, Shift-Analyse, Umfassende Diagnostik
✅ **Manifest-Unterstützung** - Custom und offizielle Illumina-Manifeste

### Neue Features (Version 2.0)

🆕 **SNP-Weise Aggregation** - Kompakte Ausgabe mit einem SNP pro Zeile
🆕 **Automatischer Qualitätsbericht** - Excel-Report mit problematischen SNPs
🆕 **Erweiterte Diagnostik** - A/B/C/D Fehlerklassifikation in Modus 3
🆕 **Verbesserte Kompatibilität** - Funktioniert mit allen Output-Formaten

---

## Systemanforderungen

### Software
- **Docker Desktop** (Windows/Mac/Linux)
- **Mindestens 8 GB RAM** (16 GB empfohlen)
- **20 GB freier Festplattenspeicher**

### Unterstützte Array-Typen
- Illumina HumanMethylation450K
- Illumina HumanMethylationEPIC v1.0
- Illumina HumanMethylationEPIC v2.0
- Custom BeadChip Arrays (mit eigenem Manifest)

---

## Installation und Setup

### Schritt 1: Docker Image erstellen

```bash
cd C:\Users\IhrName\Desktop\genome_studio_docker
docker build -t genome-studio-complete .
```

**Erwartete Dauer:** 3-5 Minuten
**Output:** Erfolgsmeldung mit Image-ID

### Schritt 2: Verzeichnisstruktur vorbereiten

```
genome_studio_docker/
├── 208491470155/              # IDAT-Dateien hier
│   ├── *_Grn.idat
│   └── *_Red.idat
├── ManifestFile/              # Manifest-Dateien
│   └── NovoScreen01_*.csv
├── output_idat/               # Analyse-Ergebnisse
└── temp/                      # Temporäre Dateien
```

### Schritt 3: Verifikation

```bash
docker run --rm genome-studio-complete python -c "import pandas; print('Setup erfolgreich!')"
```

---

## Analyse-Modi

Das System bietet **3 Analyse-Modi** mit steigender Komplexität:

### Modus 1: Standard SNP-Analyse
**Beschreibung:** Basis-Genotypisierung ohne erweiterte Diagnostik
**Verwendung:** Schnelle SNP-Calls für qualitativ hochwertige Daten
**Output:** SNP-Ergebnisse + Qualitätsbericht
**Dauer:** ~15-30 Minuten (24 Samples)

```bash
docker run --rm \
  -v "C:\Users\...\208491470155:/data/idats" \
  -v "C:\Users\...\output_idat:/data/output" \
  -v "C:\Users\...\ManifestFile:/data/manifest" \
  -v "C:\Users\...\temp:/data/temp" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py --mode 1
```

### Modus 2: Standard + Shift-Analyse
**Beschreibung:** SNP-Calls plus grundlegende Shift-Statistiken
**Verwendung:** Wenn Beta-Wert-Verschiebungen erwartet werden
**Output:** SNP-Ergebnisse + Shift-Zusammenfassung + Qualitätsbericht
**Dauer:** ~20-35 Minuten (24 Samples)

```bash
docker run --rm \
  -v "C:\Users\...\208491470155:/data/idats" \
  -v "C:\Users\...\output_idat:/data/output" \
  -v "C:\Users\...\ManifestFile:/data/manifest" \
  -v "C:\Users\...\temp:/data/temp" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py --mode 2
```

### Modus 3: Umfassende Diagnostik
**Beschreibung:** Vollständige Analyse mit A/B/C/D Fehlerklassifikation
**Verwendung:** Für problematische Samples oder detaillierte QC
**Output:** Alle vorherigen + umfassender Diagnostik-Report
**Dauer:** ~30-50 Minuten (24 Samples)

```bash
docker run --rm \
  -v "C:\Users\...\208491470155:/data/idats" \
  -v "C:\Users\...\output_idat:/data/output" \
  -v "C:\Users\...\ManifestFile:/data/manifest" \
  -v "C:\Users\...\temp:/data/temp" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py --mode 3
```

---

## Schritt-für-Schritt Anleitung

### Standard-Analyse durchführen

#### 1. IDAT-Dateien vorbereiten
- Stellen Sie sicher, dass für jedes Sample sowohl `*_Grn.idat` als auch `*_Red.idat` vorhanden sind
- Beispiel: `208491470155_R01C01_Grn.idat` und `208491470155_R01C01_Red.idat`

#### 2. Analyse starten (Modus 1 mit SNP-weiser Aggregation)

```bash
docker run --rm \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\208491470155:/data/idats" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\output_idat:/data/output" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\ManifestFile:/data/manifest" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\temp:/data/temp" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py \
    --mode 1 \
    --aggregated-output
```

#### 3. Fortschritt überwachen

Die Analyse läuft durch **5 Schritte**:

```
STEP 1/5: MANIFEST PREPROCESSING
  └─ Lädt und verarbeitet das Array-Manifest

STEP 2/5: IDAT BETA VALUE EXTRACTION
  └─ Extrahiert Beta-Werte aus IDAT-Dateien

STEP 3/5: SNP ANALYSIS
  └─ Führt Genotyp-Calling durch

STEP 4/5: MODE-SPECIFIC PROCESSING
  └─ Erstellt Basis-Bericht

STEP 5/5: SNP QUALITY REPORT
  └─ Generiert Excel-Qualitätsbericht
```

#### 4. Ergebnisse überprüfen

Nach erfolgreicher Analyse finden Sie im `output_idat/` Verzeichnis:

```
output_idat/
├── snp_results.csv              # Haupt-Ergebnisdatei
├── SNP_Quality_Report.xlsx      # Excel-Qualitätsbericht (NEU)
├── problematic_snps.csv         # CSV mit problematischen SNPs (NEU)
├── analysis_report.json         # Strukturierter Report
└── ANALYSIS_SUMMARY.txt         # Lesbare Zusammenfassung
```

---

## Output-Formate

### Sample-Weise Ausgabe (Standard)

**Verwendung:** Wenn Sie Daten pro Sample benötigen
**Format:** Eine Zeile pro Sample-SNP-Kombination

```bash
# Ohne --aggregated-output Flag
python /analysis/run_analysis_with_diagnostics.py --mode 1
```

**Beispiel snp_results.csv:**
```csv
sample,probe_id,chr,position,beta,genotype,shift_score,has_shift
208491470155_R01C01,rs1000000,1,12345,0.05,AA,0.02,0
208491470155_R01C01,rs2000000,2,67890,0.52,AB,0.01,0
208491470155_R02C01,rs1000000,1,12345,0.08,AA,0.03,0
...
```

**Zeilen:** ~20.000.000 (bei 24 Samples, ~866k SNPs)

### SNP-Weise Aggregation (NEU)

**Verwendung:** Kompakte Ausgabe, schnellere Analyse
**Format:** Eine Zeile pro SNP mit Statistiken über alle Samples

```bash
# Mit --aggregated-output Flag
python /analysis/run_analysis_with_diagnostics.py --mode 1 --aggregated-output
```

**Beispiel snp_results.csv:**
```csv
snp_name,probe_id,chr,position,n_samples,n_AA,n_AB,n_BB,n_NC,mean_beta,median_beta,std_beta,min_beta,max_beta,shift_score,has_shift,Sample1_GT,Sample1_beta,Sample2_GT,Sample2_beta,...
rs1000000,rs1000000,1,12345,24,20,3,1,0,0.0823,0.0654,0.0421,0.0234,0.8123,0.02,0,AA,0.05,AA,0.08,...
rs2000000,rs2000000,2,67890,24,8,12,4,0,0.4823,0.5012,0.0623,0.0145,0.9234,0.01,0,AB,0.52,AB,0.48,...
...
```

**Zeilen:** ~866.000 (nur SNPs)

**Vorteile:**
- ✅ 95% kleinere Dateigröße
- ✅ Schnelleres Laden in Excel/R/Python
- ✅ Direkte Statistiken pro SNP
- ✅ Behält individuelle Sample-Daten in Extra-Spalten

---

## Qualitätsbericht-System

### Automatische Qualitätsprüfung (NEU)

**Step 5** läuft **automatisch nach jeder Analyse** und identifiziert problematische SNPs.

### Schweregrade

| Schweregrad | Call Rate | Varianz (Std) | Beschreibung |
|------------|-----------|---------------|--------------|
| 🔴 **KRITISCH** | < 50% | > 0.20 | Nicht verwendbar, sollte ausgeschlossen werden |
| 🟡 **WARNUNG** | < 80% | > 0.15 | Vorsicht geboten, manuelle Prüfung nötig |
| ⚪ **AUFFÄLLIG** | < 95% | > 0.10 | Leichte Qualitätsprobleme, akzeptabel |
| 🟢 **OK** | ≥ 95% | ≤ 0.10 | Gute Qualität |

### Qualitätskriterien

Das System prüft automatisch:

1. **Call Rate** - Prozentsatz der Samples mit gültigem Genotyp
2. **Beta-Varianz** - Standardabweichung der Beta-Werte
3. **Monomorphismus** - Alle Samples haben denselben Genotyp
4. **Ungültige Beta-Werte** - Werte außerhalb [0, 1]
5. **Shift-Häufigkeit** - Prozentsatz der Samples mit Shifts
6. **No-Call Rate** - Prozentsatz der NC (No Call) Genotypen

### Excel-Report (`SNP_Quality_Report.xlsx`)

**Sheet 1: Problematische SNPs**
- Nur SNPs mit Qualitätsproblemen
- Sortiert nach Schweregrad (KRITISCH → WARNUNG → AUFFÄLLIG)
- Detaillierte Problembeschreibungen

**Sheet 2: Alle SNPs**
- Vollständige Liste aller analysierten SNPs
- Qualitätsmetriken für jeden SNP
- Verwendbar für eigene Filterung

**Sheet 3: Zusammenfassung**
- Gesamtstatistiken
- Verteilung der Schweregrade
- Call Rate Übersicht
- Varianz-Statistiken

**Sheet 4: Problem-Kategorien**
- Häufigkeit verschiedener Problemtypen
- Hilft bei der Ursachenanalyse

### CSV-Export (`problematic_snps.csv`)

Identisch zu Sheet 1, aber als CSV für einfaches Filtern in Excel/R/Python.

### Beispiel-Interpretation

```
SNP: rs1234567
Schweregrad: KRITISCH
Call Rate: 45.8% (11/24 Samples)
Problem: Sehr niedrige Call Rate (45.8%); Hohe Varianz (std=0.234)
→ Aktion: SNP von der Analyse ausschließen
```

```
SNP: rs7654321
Schweregrad: WARNUNG
Call Rate: 75.0% (18/24 Samples)
Problem: Niedrige Call Rate (75.0%); Viele Shifts (67% der Samples)
→ Aktion: Manuelle Prüfung, eventuell CNV oder technisches Problem
```

---

## Erweiterte Funktionen

### Illumina-Manifest verwenden

Das System kann automatisch offizielle Illumina-Manifeste verwenden:

```bash
docker run --rm \
  -v "C:\Users\...\208491470155:/data/idats" \
  -v "C:\Users\...\output_idat:/data/output" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py \
    --mode 1 \
    --use-illumina-manifest
```

**Unterstützte Manifeste:**
- HumanMethylationEPIC_v2.0.csv (Priorität 1)
- HumanMethylationEPIC_v1.0.csv (Priorität 2)
- HumanMethylation450K.csv (Priorität 3)

### Eigenes Manifest verwenden

Platzieren Sie Ihr Custom-Manifest im `ManifestFile/` Verzeichnis:

```bash
# Wird automatisch erkannt, wenn kein --use-illumina-manifest Flag gesetzt ist
# Standard-Pfad: /data/manifest/NovoScreen01_20032937X376089_A2.csv
```

### Modus 3: Erweiterte Diagnostik

**Zusätzliche Outputs in Modus 3:**

```
output_idat/diagnostics/
├── diagnostic_report.txt        # Ausführlicher Textbericht
├── diagnostic_report.json       # Strukturierte Daten
├── error_classification.csv     # A/B/C/D Kategorien
└── shift_patterns.csv           # Detaillierte Shift-Muster
```

**Fehlerklassifikation:**
- **Typ A:** Technische Fehler (niedrige Intensität, Array-Qualität)
- **Typ B:** Threshold-Probleme (Genotyp-Calling Parameter)
- **Typ C:** Biologische Varianten (CNV, LOH)
- **Typ D:** Unklassifiziert (weitere Analyse nötig)

---

## Fehlerbehebung

### Problem: "IDAT files not found"

**Ursache:** Volume Mount nicht korrekt
**Lösung:**
```bash
# Prüfen Sie, ob Pfade existieren:
dir "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\208491470155"

# Verwenden Sie absolute Pfade im Docker-Befehl
# RICHTIG: -v "C:\Users\...\208491470155:/data/idats"
# FALSCH:  -v ".\208491470155:/data/idats"
```

### Problem: "ValueError: numpy.dtype size changed"

**Ursache:** Paket-Inkompatibilität (bereits behoben in neuester Version)
**Lösung:**
```bash
# Image neu erstellen
docker build -t genome-studio-complete .

# Überprüfen
docker run --rm genome-studio-complete python -c "import pandas; print('OK')"
```

### Problem: Analyse bleibt bei Step 2 hängen

**Ursache:** Zu wenig RAM oder viele Samples
**Lösung:**
```bash
# Docker Desktop RAM erhöhen auf mindestens 8 GB
# Settings → Resources → Memory → 8 GB
```

### Problem: "KeyError: 'beta'" in Step 4

**Ursache:** Alte Version (bereits behoben)
**Lösung:**
```bash
# Neueste Version des Codes verwenden
# step4_report_generator.py wurde aktualisiert für beide Formate
```

### Problem: Excel-Report wird nicht erstellt

**Ursache:** openpyxl nicht installiert
**Lösung:**
```bash
# In neuester Docker-Image Version bereits enthalten
docker build -t genome-studio-complete .
```

---

## Beispiele

### Beispiel 1: Schnelle Standard-Analyse (Modus 1, SNP-weise)

**Ziel:** Schnelle Genotypisierung mit minimalem Output

```bash
docker run --rm \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\208491470155:/data/idats" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\output_idat:/data/output" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\ManifestFile:/data/manifest" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\temp:/data/temp" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py \
    --mode 1 \
    --aggregated-output
```

**Output:**
- `snp_results.csv` - ~866k Zeilen (eine pro SNP)
- `SNP_Quality_Report.xlsx` - Qualitätsbericht
- `analysis_report.json` - Statistiken

**Dauer:** ~15-20 Minuten (24 Samples)

---

### Beispiel 2: Shift-Analyse für CNV-Detektion (Modus 2)

**Ziel:** Identifikation von Kopienzahl-Variationen

```bash
docker run --rm \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\208491470155:/data/idats" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\output_idat:/data/output" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\ManifestFile:/data/manifest" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\temp:/data/temp" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py \
    --mode 2 \
    --aggregated-output
```

**Output:**
- Alle Outputs von Modus 1, plus:
- `shift_summary.json` - Shift-Statistiken
  - `total_snps`: Anzahl analysierter SNPs
  - `total_shifts`: Anzahl detektierter Shifts
  - `shift_percentage`: Prozentsatz der SNPs mit Shifts
  - `probes_with_shifts`: Anzahl betroffener Probes

**Interpretation:**
```json
{
  "total_snps": 866342,
  "total_shifts": 12456,
  "shift_percentage": 1.44,
  "samples": 24,
  "probes_with_shifts": 8234
}
```
→ 1.44% der SNPs zeigen Shifts, könnte auf CNVs in spezifischen Regionen hinweisen

---

### Beispiel 3: Umfassende Diagnostik für problematische Samples (Modus 3)

**Ziel:** Detaillierte Fehleranalyse für QC

```bash
docker run --rm \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\208491470155:/data/idats" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\output_idat:/data/output" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\ManifestFile:/data/manifest" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\temp:/data/temp" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py \
    --mode 3 \
    --use-illumina-manifest
```

**Output:**
- Alle Outputs von Modus 1 + 2, plus:
- `diagnostics/diagnostic_report.txt` - Detaillierter Bericht
- `diagnostics/diagnostic_report.json` - Strukturierte Daten
- Fehlerklassifikation A/B/C/D

**Verwendung:** Für Samples mit niedriger Call Rate oder vielen Shifts

---

### Beispiel 4: Batch-Analyse mit Custom-Manifest

**Ziel:** Mehrere Analysen mit eigenem Manifest

```bash
# Manifest im richtigen Verzeichnis platzieren
copy "D:\Manifests\MyCustomArray.csv" "C:\Users\...\ManifestFile\NovoScreen01_20032937X376089_A2.csv"

# Analyse starten
docker run --rm \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\208491470155:/data/idats" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\output_idat:/data/output" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\ManifestFile:/data/manifest" \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\temp:/data/temp" \
  genome-studio-complete \
  python /analysis/run_analysis_with_diagnostics.py --mode 1 --aggregated-output
```

---

### Beispiel 5: Nur Qualitätsbericht für bestehende Ergebnisse

**Ziel:** Qualitätsbericht für bereits analysierte Daten erstellen

```bash
docker run --rm \
  -v "C:\Users\ErwinSchimak\Desktop\genome_studio_docker\output_idat:/data/output" \
  genome-studio-complete \
  python /analysis/step5_quality_report.py \
    --results /data/output/snp_results.csv \
    --output-dir /data/output \
    --total-samples 24
```

**Parameter:**
- `--results`: Pfad zur snp_results.csv
- `--output-dir`: Ausgabeverzeichnis
- `--total-samples`: Anzahl erwarteter Samples (für Call Rate Berechnung)

---

## Workflow-Empfehlungen

### Für Standard-Projekte
1. Start mit **Modus 1** + `--aggregated-output`
2. Qualitätsbericht prüfen (`SNP_Quality_Report.xlsx`)
3. KRITISCHE SNPs ausschließen
4. Bei Bedarf problematische Samples erneut analysieren

### Für CNV/LOH-Projekte
1. Start mit **Modus 2** + `--aggregated-output`
2. `shift_summary.json` analysieren
3. SNPs mit hohem `shift_score` identifizieren
4. Chromosomale Regionen auf Muster prüfen

### Für Qualitätskontrolle
1. **Modus 3** für alle Samples
2. Diagnostik-Reports prüfen
3. Fehlerklassifikation (A/B/C/D) analysieren
4. Samples mit >20% Typ-A-Fehlern ausschließen

### Für Large-Scale Projekte
1. **Modus 1** mit `--aggregated-output`
2. Batch-Verarbeitung in separaten Docker-Containern
3. Qualitätsberichte zusammenführen
4. Globale SNP-Ausschlussliste erstellen

---

## Technische Details

### Pipeline-Schritte im Detail

**STEP 1: Manifest Preprocessing**
- Lädt Array-Manifest (CSV)
- Filtert SNP-Probes (rs*-Prefix)
- Erstellt SNP-Lookup (JSON)
- Speichert: `temp/snp_lookup.json`

**STEP 2: IDAT Beta Value Extraction**
- Lädt gepaarte IDAT-Dateien (Grn + Red)
- Extrahiert Beta-Werte für SNP-Probes
- Low-Memory Verarbeitung (Chunk-basiert)
- Speichert: `temp/beta_values.json`

**STEP 3: SNP Analysis**
- Lädt Beta-Werte
- Genotyp-Calling (AA/AB/BB/NC)
- Shift-Detektion
- Speichert: `output/snp_results.csv`

**STEP 4: Report Generation**
- Berechnet Statistiken
- Erstellt JSON/TXT Reports
- Modus-spezifische Outputs
- Speichert: `output/analysis_report.json`

**STEP 5: Quality Report (NEU)**
- Analysiert SNP-Qualität
- Klassifiziert Probleme
- Erstellt Excel-Report
- Speichert: `output/SNP_Quality_Report.xlsx`

### Genotyp-Calling Thresholds

```python
if beta < 0.3:
    genotype = 'AA'  # Homozygot Allel A
elif beta > 0.7:
    genotype = 'BB'  # Homozygot Allel B
elif 0.3 <= beta <= 0.7:
    genotype = 'AB'  # Heterozygot
else:
    genotype = 'NC'  # No Call
```

### Shift-Detektion Algorithmus

```python
# Hohe Varianz
if std_beta > 0.15:
    has_shift = True
    shift_score = std_beta

# Distanz von erwarteten Clustern
distances = [abs(mean_beta - 0.0), abs(mean_beta - 0.5), abs(mean_beta - 1.0)]
min_distance = min(distances)
if min_distance > 0.2:
    has_shift = True
    shift_score = max(shift_score, min_distance)
```

---

## Referenz: Alle Command-Line Optionen

### run_analysis_with_diagnostics.py

```bash
python /analysis/run_analysis_with_diagnostics.py [OPTIONS]

Optionen:
  --mode {1,2,3}              Analyse-Modus (erforderlich)
                              1 = Standard
                              2 = Standard + Shift
                              3 = Umfassende Diagnostik

  --use-illumina-manifest     Verwendet offizielles Illumina-Manifest
                              statt Custom-Manifest

  --aggregated-output         SNP-weise Ausgabe (eine Zeile pro SNP)
                              statt Sample-weise (eine Zeile pro Sample-SNP)
```

### step5_quality_report.py

```bash
python /analysis/step5_quality_report.py [OPTIONS]

Optionen:
  --results PATH              Pfad zur SNP-Ergebnisdatei (erforderlich)
  --output-dir PATH           Ausgabeverzeichnis (erforderlich)
  --total-samples N           Anzahl erwarteter Samples (Standard: 24)
```

---

## FAQ

**F: Kann ich die Genotyp-Thresholds ändern?**
A: Ja, bearbeiten Sie `step3_snp_analyzer_aggregated.py` Zeilen 140-147.

**F: Wie viele Samples kann das System verarbeiten?**
A: Getestet mit bis zu 96 Samples. Bei mehr Samples RAM erhöhen.

**F: Funktioniert es mit anderen Array-Typen?**
A: Ja, solange Sie ein passendes Manifest im Illumina-CSV-Format haben.

**F: Kann ich die Qualitätskriterien anpassen?**
A: Ja, bearbeiten Sie `step5_quality_report.py` Zeilen 232-293.

**F: Was bedeutet "shift_score"?**
A: Maß für die Abweichung von erwarteten Beta-Wert-Clustern (0/0.5/1.0).

**F: Wie interpretiere ich monomorphe SNPs?**
A: Alle Samples haben denselben Genotyp - kann normal sein (fixiertes Allel in Population) oder auf technische Probleme hinweisen.

---

## Zusammenfassung der Output-Dateien

| Datei | Beschreibung | Immer vorhanden? |
|-------|-------------|------------------|
| `snp_results.csv` | Haupt-SNP-Daten | ✅ Ja |
| `SNP_Quality_Report.xlsx` | Excel-Qualitätsbericht (4 Sheets) | ✅ Ja (neu) |
| `problematic_snps.csv` | CSV mit problematischen SNPs | ✅ Ja (neu) |
| `analysis_report.json` | Strukturierte Statistiken | ✅ Ja |
| `ANALYSIS_SUMMARY.txt` | Lesbare Zusammenfassung | ✅ Ja |
| `shift_summary.json` | Shift-Statistiken | Nur Modus 2+3 |
| `diagnostics/diagnostic_report.txt` | Detaillierter Diagnostik-Report | Nur Modus 3 |
| `diagnostics/diagnostic_report.json` | Strukturierte Diagnostik-Daten | Nur Modus 3 |

---

## Support und Weiterentwicklung

**Version:** 2.0
**Letzte Aktualisierung:** November 2024

**Neue Features in v2.0:**
- ✅ SNP-weise Aggregation
- ✅ Automatischer Excel-Qualitätsbericht
- ✅ Erweiterte Fehlerklassifikation (Modus 3)
- ✅ Verbesserte Paket-Kompatibilität (numpy/pandas/scipy)
- ✅ Flexible Output-Formate

**Geplante Features (v2.1):**
- 🔲 Web-Interface für visuelle Exploration
- 🔲 VCF-Export für Downstream-Analysen
- 🔲 Automatische CNV-Calling
- 🔲 Multi-Sample Quality Control Dashboard

---

**Ende der Anleitung**

Bei Fragen oder Problemen: Siehe Abschnitt [Fehlerbehebung](#fehlerbehebung)
