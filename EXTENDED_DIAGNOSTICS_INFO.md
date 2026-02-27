# Extended Root Cause Analysis for IDAT Files

## Übersicht

Das neue Modul `extended_root_cause_analysis.py` bietet umfassende Ursachenanalyse für Illumina Methylierungs-Array-Daten (IDAT-Dateien). Es kombiniert mehrere diagnostische Ansätze aus aktueller Forschung (2024-2025).

## Neue Analyse-Module

### 1. BATCH EFFECT DETECTION (Stapeleffekte)
**Zweck:** Erkennung von technischen Artefakten durch Verarbeitung an verschiedenen Tagen, Chips oder Positionen

**Methoden:**
- PCA-basierte Batch-Erkennung
- Control Probe Analyse
- Statistische Tests für Chip/Position-Effekte
- Schweregrad-Bewertung (minimal/mild/moderate/severe)

**Basiert auf:**
- Clinical Epigenetics 2022: "Batch-effect detection in Illumina HumanMethylation450 and MethylationEPIC BeadChip array data"
- BEclear (Bioconductor package)

**Output:**
- PCA Varianz-Erklärung
- Signifikante Batch-Faktoren
- Empfehlungen für Batch-Korrektur (ComBat, Harman)

---

### 2. PROBE QUALITY ANALYSIS (Sonden-Qualität)
**Zweck:** Umfassende Bewertung der Sonden-Qualität und Identifizierung technischer Probleme

**Untermore:**

#### A) Bisulfite Conversion Efficiency (Bisulfit-Konversionseffizienz)
- **Indikator für schlechte Konversion:** Übermäßige intermediate Beta-Werte (0.3-0.7)
- **Indikator für gute Konversion:** Klare bimodale Verteilung (Peaks bei 0 und 1)
- **Bewertung:** good / acceptable / poor

**Ursachen für schlechte Konversion:**
- Niedrige DNA-Qualität
- Zu wenig DNA-Input
- Abgelaufene Konversionsreagenzien
- Chip-Fehler

#### B) Dye Bias Detection (Farbstoff-Ungleichgewicht)
- **Problem:** Cy3 (grün) vs Cy5 (rot) Leistungsunterschiede
- **Auswirkung:** Verzerrte Beta-Werte
- **Schweregrade:** low / moderate / high

**Korrekturmethoden:**
- RELIC (R package)
- SWAN (minfi)
- Noob (minfi)

#### C) Probe Failure Patterns (Sonden-Ausfallmuster)
- Identifizierung systematisch fehlschlagender Sonden
- Schwellenwert: >50% No-Calls über alle Samples
- Liste der betroffenen Sonden-IDs

**Basiert auf:**
- Clinical Epigenetics 2024: "Technical and biological sources of unreliability of Infinium probes"
- Zymo Research: Bisulfite conversion best practices

---

### 3. COPY NUMBER VARIATION (CNV) DETECTION
**Zweck:** Erkennung von Kopienzahlvariationen aus Intensitätsdaten

**Methode:**
- Summe von methylierten + unmethylierten Signalen als CNV-Proxy
- Identifizierung konsekutiver aberranter Sonden (≥5 Sonden)
- Chromosomale Musteranalyse

**CNV-Indikatoren:**
- **Deletionen:** Abnormal hohe Beta-Werte (Verlust des unmethylierten Allels)
- **Amplifikationen:** Abnormal niedrige Beta-Werte in erwarteten methylierten Regionen

**Basiert auf:**
- Conumee 2.0 (Bioinformatics 2024): "Enhanced CNV analysis from DNA methylation arrays"
- ChAMP (R package)

**Output:**
- Anzahl CNV-Kandidatenregionen
- Chromosomale Position und Größe
- Betroffene Sonden pro Region

**Validierung:**
- Empfehlung: Validierung mit dediziertem CNV-Tool (conumee2, ChAMP)
- Vergleich mit Genotyping-Arrays falls verfügbar

---

### 4. CELL TYPE DECONVOLUTION (Zelltyp-Zusammensetzung)
**Zweck:** Schätzung der Zelltyp-Heterogenität in Proben

**Methode (vereinfacht):**
- Varianz der intermediate Beta-Werte (0.3-0.7) als Heterogenitäts-Proxy
- Hohe Varianz → gemischte Zellpopulationen

**Limitierung:**
- Vollständige Deconvolution benötigt Referenz-Bibliotheken
- Aktuelle Implementierung: Reference-free Ansatz

**Verfügbare Reference-based Methoden:**
- **EpiDISH** (R): Robust partial regression
- **IDOL** (R): Identifying Optimal Libraries
- **CIBERSORT** (R): Support vector regression

**Basiert auf:**
- Nature Communications 2021: "Enhanced cell deconvolution using DNA methylation"
- Genome Biology 2018: "Reference-based deconvolution for whole-blood"

**Anwendungen:**
- Blutproben: 12 Leukozyten-Subtypen
- Tumorproben: Tumor/Stroma/Immunzellen-Verhältnis
- Gehirnproben: Neuronen/Glia-Verhältnis

---

### 5. SNP ARTIFACT DETECTION (SNP-Artefakt-Erkennung)
**Zweck:** Identifizierung von Sonden, die durch SNPs beeinflusst werden

**Tri-modale Signatur:**
- SNPs an Sonden-Positionen erzeugen charakteristische Drei-Level-Muster:
  - **CC Genotyp:** Voll methyliert (Beta ≈ 1.0)
  - **CT Genotyp:** Teilweise methyliert (Beta ≈ 0.5)
  - **TT Genotyp:** Unmethyliert (Beta ≈ 0.0)

**Kriterium:**
- Tri-modal wenn alle drei Cluster >10% der Werte enthalten

**Basiert auf:**
- MethylToSNP (Epigenetics & Chromatin 2019): "Identifying SNPs in Illumina DNA methylation array data"
- MethylGenotyper (Genomics, Proteomics & Bioinformatics 2024)

**Empfehlung:**
- Filterung von Sonden mit bekannten SNPs
- Verwendung von Zhou Lab Manifests (enthalten SNP-Annotationen)

---

### 6. TECHNICAL ARTIFACTS (Technische Artefakte)
**Zweck:** Erkennung verschiedener technischer Probleme

#### A) Sample Quality Metrics
- **Call Rate:** <95% → niedrige Qualität
- **Beta-Verteilung:** Abnormal geringe Standardabweichung
- **Empfehlung:** Ausschluss oder Wiederholung

#### B) Sample Swap Detection
- Verdächtig hohe Genotyp-Konkordanz zwischen verschiedenen Samples (>99%)
- Mögliche Probenvertauschung

**Basiert auf:**
- BMC Bioinformatics 2018: "Identifying mislabeled and contaminated DNA methylation microarray data"
- Clinical Epigenetics QC guidelines

---

## Verwendung

### Kommandozeile

```bash
python extended_root_cause_analysis.py \
  --idat-dir /path/to/idats \
  --snp-results /path/to/snp_results.csv \
  --manifest /path/to/manifest.csv \
  --output-dir output/extended_diagnostics
```

### Parameter

| Parameter | Beschreibung | Erforderlich |
|-----------|--------------|--------------|
| --idat-dir | Verzeichnis mit IDAT-Dateien | Ja |
| --snp-results | Pfad zur SNP-Analyse CSV | Ja |
| --manifest | Pfad zur Manifest-Datei | Ja |
| --output-dir | Ausgabeverzeichnis | Nein (Standard: output/extended_diagnostics) |

### Integration in Pipeline (nach Analyse-Fertigstellung)

```python
# In run_analysis_with_diagnostics.py einfügen:

# STEP 9: Extended Root Cause Analysis (OPTIONAL)
if args.extended_diagnostics:
    logger.info("\n[STEP 9] Running Extended Root Cause Analysis...")
    try:
        result = subprocess.run([
            'python', '/analysis/extended_root_cause_analysis.py',
            '--idat-dir', '/data/idats',
            '--snp-results', '/data/output/snp_results.csv',
            '--manifest', manifest_path,
            '--output-dir', '/data/output/extended_diagnostics'
        ], check=True, capture_output=True, text=True)
        logger.info(result.stdout)
        logger.info("  ✓ Extended diagnostics completed")
    except Exception as e:
        logger.error(f"  ✗ Extended diagnostics failed: {e}")
```

---

## Output-Dateien

### 1. extended_diagnostics_report.json
Vollständiger JSON-Report mit allen Analyse-Ergebnissen:
```json
{
  "batch_effects": {
    "severity": "moderate",
    "pca_results": {...},
    "statistical_tests": {...}
  },
  "probe_quality": {
    "bisulfite_conversion": {"status": "good"},
    "dye_bias": {"severity": "low"},
    "failure_patterns": {...}
  },
  "cnv_analysis": {...},
  "cell_composition": {...},
  "snp_artifacts": {...},
  "technical_artifacts": {...},
  "summary": {...},
  "recommendations": [...]
}
```

### 2. extended_diagnostics_report.txt
Menschenlesbarer Text-Report:
```
================================================================================
EXTENDED ROOT CAUSE ANALYSIS - COMPREHENSIVE DIAGNOSTIC REPORT
================================================================================

Generated: 2025-11-20T10:15:00
Overall Quality: GOOD

================================================================================
MODULES COMPLETED
================================================================================

  ✓ Batch Effects
  ✓ Probe Quality
  ✓ Cnv Analysis
  ✓ Cell Composition
  ✓ Snp Artifacts
  ✓ Technical Artifacts

================================================================================
CRITICAL ISSUES
================================================================================

  ⚠ Batch effects detected: moderate

================================================================================
RECOMMENDATIONS
================================================================================

1. [HIGH] Batch Effects
   Issue: Batch effects detected (moderate)
   Recommendation: Apply batch correction methods before analysis
   Tools: sva::ComBat (R), Harman (R), BEclear (R)

2. [MEDIUM] Dye Bias
   Issue: Dye bias detected (moderate)
   Recommendation: Apply dye bias correction during normalization
   Tools: RELIC (R), SWAN (minfi), Noob (minfi)
```

### 3. extended_diagnostics_recommendations.json
Separate Empfehlungsdatei für einfache Verarbeitung:
```json
{
  "recommendations": [
    {
      "category": "batch_effects",
      "priority": "high",
      "issue": "Batch effects detected (severe)",
      "recommendation": "Apply batch correction methods",
      "tools": ["sva::ComBat (R)", "Harman (R)", "BEclear (R)"]
    }
  ]
}
```

---

## Wissenschaftliche Basis

### Hauptquellen (2024-2025)

1. **Bioinformatics 2024**
   - Conumee 2.0: Enhanced CNV analysis from DNA methylation arrays
   - https://academic.oup.com/bioinformatics/article/40/2/btae029/7582283

2. **Clinical Epigenetics 2024**
   - Technical and biological sources of unreliability of Infinium probes
   - https://clinicalepigeneticsjournal.biomedcentral.com/articles/10.1186/s13148-024-01739-2

3. **Genomics, Proteomics & Bioinformatics 2024**
   - MethylGenotyper: Accurate SNP genotypes from DNA methylation data
   - https://academic.oup.com/gpb/article/22/3/qzae044/7690748

4. **Clinical Epigenetics 2022**
   - Batch-effect detection in Illumina BeadChip array data
   - https://clinicalepigeneticsjournal.biomedcentral.com/articles/10.1186/s13148-022-01277-9

5. **Nature Communications 2021**
   - Enhanced cell deconvolution using DNA methylation
   - https://www.nature.com/articles/s41467-021-27864-7

6. **Epigenetics & Chromatin 2019**
   - MethylToSNP: identifying SNPs in Illumina DNA methylation array data
   - https://epigeneticsandchromatin.biomedcentral.com/articles/10.1186/s13072-019-0321-6

7. **BMC Bioinformatics 2018**
   - Identifying mislabeled and contaminated DNA methylation data
   - https://clinicalepigeneticsjournal.biomedcentral.com/articles/10.1186/s13148-018-0504-1

### Software-Tools Referenzen

**R/Bioconductor:**
- **minfi:** IDAT-Verarbeitung, Normalisierung (SWAN, Noob)
- **SeSAMe:** End-to-end Analyse, pOOBAH Methode
- **ENmix:** Qualitätskontrolle und Analyse
- **conumee2:** CNV-Detektion
- **ChAMP:** Methylierungsarray-Analyse-Pipeline
- **BEclear:** Batch-Effekt-Korrektur
- **EpiDISH:** Zelltyp-Deconvolution

**Python:**
- **mepylome:** IDAT-Verarbeitung
- **methylprep:** Preprocessing und Analyse
- **scikit-learn:** PCA, Clustering

---

## Empfohlener Workflow

### Phase 1: Diagnostik (AKTUELL)
```
1. Standard 8-Step Pipeline durchführen
2. Extended Root Cause Analysis ausführen
3. Diagnostik-Report prüfen
4. Kritische Issues identifizieren
```

### Phase 2: Korrektur (FALLS NÖTIG)
```
Falls Batch Effects (moderate/severe):
  → ComBat-Korrektur in R durchführen
  → Pipeline mit korrigierten Daten wiederholen

Falls Dye Bias (moderate/high):
  → SWAN oder Noob Normalisierung anwenden
  → Beta-Werte neu berechnen

Falls schlechte Bisulfite Conversion:
  → Samples mit höherem DNA-Input wiederholen
  → Frische Konversionsreagenzien verwenden

Falls niedrige Sample Quality:
  → Betroffene Samples ausschließen
  → Oder mit höherem DNA-Input wiederholen
```

### Phase 3: Validierung
```
1. Pipeline mit korrigierten Daten wiederholen
2. Extended Diagnostics erneut durchführen
3. Verbesserung der Qualitätsmetriken bestätigen
4. Biologische Interpretation fortsetzen
```

---

## Häufige Probleme und Lösungen

### Problem: "Severe Batch Effects"
**Ursache:** Proben an unterschiedlichen Tagen/Chips verarbeitet
**Lösung:**
- ComBat-Korrektur (sva package in R)
- Oder: Harman-Korrektur (für komplexe Designs)
- Bei zukünftigen Experimenten: Randomisierte Chip-Zuteilung

### Problem: "Poor Bisulfite Conversion"
**Ursache:** Unvollständige Umwandlung von unm ethyliertem Cytosin
**Lösung:**
- DNA-Qualität prüfen (Nanodrop, Bioanalyzer)
- DNA-Input erhöhen (empfohlen: 500ng-1μg)
- Frische Bisulfite-Reagenzien verwenden
- Inkubationszeit/Temperatur optimieren

### Problem: "High Dye Bias"
**Ursache:** Cy3/Cy5 Fluoreszenz-Ungleichgewicht
**Lösung:**
- RELIC-Normalisierung anwenden
- SWAN oder Noob in minfi verwenden
- Bei zukünftigen Experimenten: Dye-swap Design

### Problem: "Many CNV Candidate Regions"
**Ursache:** Echte biologische CNVs oder technische Artefakte
**Lösung:**
- Validierung mit conumee2 (höhere Auflösung)
- Vergleich mit Genotyping-Arrays
- Biologische Plausibilität prüfen

### Problem: "Low Sample Quality"
**Ursache:** Niedrige Call-Rate oder abnormale Beta-Verteilung
**Lösung:**
- Sample ausschließen (falls <95% Call-Rate)
- DNA-Qualität prüfen (möglicherweise degradiert)
- Sample mit frischer DNA wiederholen

---

## Zukünftige Erweiterungen

### Geplante Features:
1. **Integration mit R-Tools:** Direkter Aufruf von ComBat, SWAN, etc.
2. **Automatische Batch-Korrektur:** Integrierte Korrektur-Pipeline
3. **Reference-based Cell Deconvolution:** Integration von EpiDISH/IDOL
4. **Erweiterte CNV-Analyse:** Conumee2-Integration
5. **Visualisierungen:** PCA-Plots, Beta-Verteilungen, CNV-Karyogramme
6. **Control Probe Analysis:** Detaillierte Analyse der 850 Control-Sonden

### Mögliche R-Integration:
```r
# R-Skript für erweiterte Analysen
library(minfi)
library(sva)
library(conumee2)
library(EpiDISH)

# Batch-Korrektur
pheno <- pData(rgSet)
modcombat <- model.matrix(~1, data=pheno)
combat_meth <- ComBat(getBeta(mSet), batch=pheno$Batch, mod=modcombat)

# CNV-Analyse
cnv_results <- CNV.fit(query=mSet, ref=refSet, anno="hg38")

# Cell Deconvolution
cellCounts <- epidish(beta.m=getBeta(mSet), ref.m=ref.matrix)
```

---

## Zusammenfassung

Das Extended Root Cause Analysis Modul bietet:

✅ **6 Hauptanalyse-Module**
- Batch Effect Detection
- Probe Quality Analysis
- CNV Detection
- Cell Type Deconvolution
- SNP Artifact Detection
- Technical Artifacts

✅ **Basiert auf aktuellster Forschung (2024-2025)**

✅ **Actionable Recommendations**
- Priorisierte Empfehlungen (high/medium/low)
- Konkrete Tools und Methoden
- Schritt-für-Schritt Lösungen

✅ **Umfassende Reports**
- JSON (maschinenlesbar)
- TXT (menschenlesbar)
- Separate Empfehlungen

✅ **Einfache Integration**
- Standalone-Tool
- Pipeline-Integration vorbereitet
- Docker-kompatibel

---

## Kontakt & Support

Bei Fragen zur Extended Root Cause Analysis:
1. Diese Dokumentation konsultieren
2. Original-Paper der Methoden lesen
3. R/Bioconductor Dokumentation für Tools

**Wichtig:** Dieses Modul wird NACH Abschluss der aktuellen Analyse auf Port 5003 in die Pipeline integriert.
