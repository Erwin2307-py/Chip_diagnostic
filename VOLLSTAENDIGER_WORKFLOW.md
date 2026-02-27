# 🔬 Vollständiger Diagnostischer Workflow

## Übersicht

Kompletter Schritt-für-Schritt Diagnose-Workflow für SNP-Array Shift-Analyse basierend auf Best Practices und wissenschaftlichen Standards.

## 📋 10-Schritte Diagnose-Workflow

### Schritt 1: Datenbasis herstellen ✓
**Zweck:** Laden und Vorbereiten der Daten

**Input:**
- SNP Results CSV (probe_id, sample_id, batch, BAF, LRR, θ, R, Genotype)
- Manifest (Probe-Sequenz, TOP/BOT, Chr/Pos, A/B-Allele)

**Prozess:**
- Laden der SNP-Daten
- Batch-Informationen extrahieren/zuweisen
- LRR berechnen (falls nicht vorhanden)
- Daten-Struktur validieren

**Output:** `complete_diagnostic/01_data_basis.log`

---

### Schritt 2: Globale QC pro Sample ✓
**Zweck:** Sample-Qualität bewerten

**Metriken:**
- **Call Rate**: Prozentsatz erfolgreicher Genotype-Calls
- **LRR SD**: Standard-Abweichung des Log R Ratio
- **LRR Mean**: Mittelwert (Abweichung von 0 deutet auf globale CNV)
- **BAF Drift**: Abweichung von erwarteten Werten (0/0.5/1)
- **p10 GC**: 10. Perzentil des GenCall Scores

**Schwellenwerte:**
- Call Rate < 95% → LOW_CALL_RATE
- LRR SD > 0.35 → HIGH_LRR_SD
- BAF Drift > 0.15 → BAF_DRIFT

**Klassifizierung:**
- **GOOD**: Keine Issues
- **WARNING**: 1 Issue
- **FAIL**: 2+ Issues

**WGA vs. gDNA Erkennung:**
- LRR SD > 0.30 → WGA (Whole Genome Amplification)
- LRR SD ≤ 0.30 → gDNA (genomische DNA)

**Output:** `complete_diagnostic/01_sample_qc.csv`

**Ursachen bei FAIL:**
- WGA-Artefakte
- DNA-Degradation
- Zu geringe DNA-Menge
- Kontamination

**Empfehlung:** Samples mit Quality=FAIL ausschließen

---

### Schritt 3: Replikate & Kontroll-Samples ✓
**Zweck:** Technische Reproduzierbarkeit prüfen

**Prozess:**
- Identifizierung von Replikaten (basierend auf Namensmustern)
- Paarweiser Vergleich aller Replikate
- Berechnung von Genotype Concordance
- Berechnung von BAF-Korrelation

**Schwellenwerte:**
- Concordance < 99.7% → Systematisches Problem

**Output:** `complete_diagnostic/02_replicate_concordance.csv`

**Interpretation:**
- Hohe Concordance (>99.9%) → Prozess stabil
- Mittlere Concordance (99.0-99.7%) → Moderate Variabilität
- Niedrige Concordance (<99.0%) → Schwerwiegendes Problem

**Ursachen bei niedriger Concordance:**
- Batch-Effekte (verschiedene Platten/Scanner)
- Scanner-Drift über Zeit
- Prozess-Instabilität
- Sample-Mix-up

**Empfehlung:** Technische Duplikate über Batches/Scanner streuen

---

### Schritt 4: Batch-PCA auf BAF ✓
**Zweck:** Globale Batch-Effekte detektieren

**Prozess:**
1. BAF-Matrix erstellen (Samples × Probes)
2. Z-Transformation der BAF-Werte
3. Principal Component Analysis (PCA)
4. F-Test auf Batch-Clustering in PC1

**Schwellenwert:**
- p < 0.05 → Batch-Effekt detektiert

**Output:** `complete_diagnostic/03_batch_pca.csv`

**Interpretation:**
- **Batch-Clustering in PC1:** Globaler Shift (Kategorie A)
  - Ursachen: Dye-Normalisierung, Scanner-Kalibrierung, Prozess-Änderungen

**Empfehlungen bei Batch-Effekt:**
- Re-Normalisierung mit aktualisierter Referenz
- Scanner-Wartung/Kalibrierung
- Projekt-spezifisches Clustering (.egt)

---

### Schritt 5: Per-SNP Cluster-Check ✓
**Zweck:** Cluster-Qualität für jeden SNP bewerten

**Prozess:**
1. Für jeden SNP: Gaussian Mixture Model (GMM, k=3) auf BAF fitten
2. Cluster-Zentren extrahieren (sollten 0/0.5/1 sein)
3. **Shift-Score** berechnen: min(|center_i - expected_i|)
4. **Cluster-Separation** berechnen: Between/Within Variance Ratio
5. Batch-ANOVA auf BAF durchführen

**Schwellenwerte:**
- Shift-Score > 0.10 → Verschobene Cluster
- Separation < 6.0 → Schwache Trennung
- Batch-ANOVA p < 0.05 AND ΔBAF > 0.05 → Batch-Effekt

**Output:** `complete_diagnostic/04_cluster_analysis.csv`

**Spalten:**
- center_0, center_1, center_2: Cluster-Zentren
- shift_score: Maximale Abweichung von 0/0.5/1
- cluster_separation: Trennungs-Metrik
- batch_delta_baf: Max-Min BAF zwischen Batches
- batch_pvalue: ANOVA p-Wert

**Interpretation:**
- **Shift-Score > 0.10:** Cluster verschoben
  - Ursachen: Normalisierung, Dye-Bias, Probe-Design

- **Separation < 6:** Schwache Cluster-Trennung
  - Ursachen: Cross-Hybridisierung, Probe-Sequenz nicht eindeutig

- **Batch-Effekt:** Platten-spezifische Unterschiede
  - Ursachen: Reagenzien-Lot, Temperatur, Scanner, Zeitpunkt

---

### Schritt 6: Strand/Allele-Prüfung ✓
**Zweck:** Strand- und Allele-Mapping-Fehler detektieren

**Prozess:**
1. Hardy-Weinberg Equilibrium (HWE) Test pro SNP
2. Chi²-Test: Observed vs. Expected Genotyp-Frequenzen
3. Identifikation palindromischer SNPs (A/T, C/G)

**Schwellenwerte:**
- HWE p-value < 0.001 → HWE-Deviation
- Chi² > 10 → Potenzielles Strand-Problem

**Output:** `complete_diagnostic/05_hwe_strand_check.csv`

**Interpretation:**
- **Severe HWE Deviation:** Strand-/Allele-Mapping-Fehler
  - Besonders bei palindromischen SNPs (A/T, C/G)
  - TOP/BOT Strand falsch
  - A/B Allele-Mapping falsch

**Empfehlungen:**
- Manifest-Mapping überprüfen (TOP/BOT)
- A/B Allele gegen Referenz validieren
- Palindromische SNPs besonders prüfen

---

### Schritt 7: CNV-Kontext Analyse ✓
**Zweck:** Copy Number Variations detektieren

**Prozess:**
1. LRR-Metriken pro SNP berechnen (Mean, Variance, Median)
2. AB-Split Detection (Heterozygoten-Cluster-Splitting)
3. CNV-Likelihood klassifizieren

**Schwellenwerte:**
- |LRR Mean| > 0.2 → HIGH CNV Likelihood
- |LRR Mean| > 0.1 → MODERATE CNV Likelihood
- AB Split > 0.15 → AB-Cluster gespalten

**Output:** `complete_diagnostic/06_cnv_context.csv`

**Interpretation:**
- **LRR Mean < -0.2:** Deletion
- **LRR Mean > +0.2:** Duplication
- **AB Split > 0.15:** Heterozygoten-Cluster durch CNV gespalten

**"W"-Muster in BAF:**
- Deletion: BAF bei Hets verschoben
- Duplication: Zusätzliche BAF-Cluster

**Empfehlungen:**
- CNV-Regionen separat analysieren
- SNPs in CNV-Regionen filtern (für Standard-Genotyping)
- Dedizierte CNV-Calling Tools nutzen (PennCNV, CNVPartition)

---

### Schritt 8: Probe-Spezifische Probleme ✓
**Zweck:** Probe-Design-Fehler identifizieren

**Checks:**
1. **Polymorphic Probe Binding Sites:**
   - MAF > 1% innerhalb 10-20bp der Probe
   - Führt zu allel-spezifischer Hybridisierung

2. **Cross-Reactive Probes:**
   - Probe aligned zu multiplen Genomregionen
   - Alignment Score < 90%

3. **InDels in Probe Vicinity:**
   - InDels innerhalb 50bp
   - Beeinflussen Hybridisierung

**Output:** `complete_diagnostic/07_probe_specific_issues.csv`

**Empfehlungen:**
- Blacklist problematischer Probes
- Alternative Probes nutzen
- Hersteller-Support kontaktieren

**Note:** Vollständige Implementierung benötigt:
- Manifest mit Probe-Sequenzen
- Referenz-Genom
- Variant-Datenbank (dbSNP, 1000G)

---

### Schritt 9: Scanner/Platten-Kovariaten ✓
**Zweck:** Prozess-Variablen identifizieren

**Regression-Analyse:**
```
BAF residuals ~ Batch + Platte + Position + Datum + Scanner
```

**ANOVA pro SNP:**
- F-Test: Erklären Batch/Platte signifikant BAF-Varianz?

**Output:** `complete_diagnostic/08_scanner_plate_covariates.csv`

**Kovariaten-Typen:**
- **Batch:** Reagenzien-Lot, Prozess-Version
- **Platte:** Individuelle Platte-Effekte
- **Position:** Position im Rack (Temperatur-Gradient)
- **Datum:** Temporale Drift
- **Scanner:** Scanner-spezifische Kalibrierung

**Empfehlungen bei Signifikanz:**
- Prozess standardisieren
- Scanner-Kalibrierung überprüfen
- Batch-Correction anwenden (ComBat, SVA)

---

### Schritt 10: Root Cause Classification ✓
**Zweck:** Alle Befunde in A/B/C/D kategorisieren

#### **A: Global Shift**
**Symptome:**
- Batch-Clustering in PCA
- Alle Samples betroffen
- Systematische Verschiebung

**Ursachen:**
- Dye-Normalisierung fehlerhaft
- Scanner-Drift
- Veraltete Clusterdatei (.egt)
- Prozess-Änderung

**Empfehlungen:**
- Re-Normalisierung mit aktueller Referenz
- Scanner-Wartung/Kalibrierung
- Projekt-spezifisches Clustering erstellen

---

#### **B: Batch Shift**
**Symptome:**
- Platten-/Batch-spezifische Unterschiede
- ANOVA signifikant (p < 0.05)
- ΔBAF > 0.05 zwischen Batches

**Ursachen:**
- Reagenzien-Lot gewechselt
- Temperatur-Variation
- Scanner-Unterschiede
- Zeitliche Prozess-Drift

**Empfehlungen:**
- Batch-Correction (ComBat, limma)
- Prozess standardisieren
- Kontroll-Samples über Batches verteilen
- Randomisierung der Samples

---

#### **C: Locus Shift**
**Symptome:**
- SNP-spezifisch
- Immer verschoben (unabhängig von Sample/Batch)
- Schlechte Cluster-Qualität

**Ursachen:**
1. **Probe-Design:**
   - Cross-Hybridisierung
   - Nicht-eindeutige Sequenz
   - Polymorphismen in Bindestelle

2. **Strand-Mismatch:**
   - TOP/BOT vs. Referenz
   - Falsches A/B-Mapping
   - Palindromische SNPs

3. **CNV:**
   - Copy Number Variation am Locus
   - Deletion/Duplication

4. **Sequenz-Polymorphismen:**
   - InDels in Nähe (<50bp)
   - Häufige Varianten in Probe (MAF > 1%)

**Empfehlungen:**
- SNPs blacklisten/filtern
- Strand/Allele-Mapping korrigieren
- CNV-Regionen separat behandeln
- Alternative Probes nutzen

---

#### **D: Sample Shift**
**Symptome:**
- Einzelne Samples zeigen viele Shifts
- Niedrige Call Rate
- Hohe LRR SD
- BAF Drift

**Ursachen:**
1. **WGA vs. gDNA:**
   - Whole Genome Amplification-Artefakte
   - Allel-Dropout
   - Ungleichmäßige Amplifikation

2. **DNA-Qualität:**
   - Degradation (fragmentierte DNA)
   - Niedrige Menge (< empfohlenes Minimum)
   - Kontamination

3. **Technisch:**
   - Sample-Mix-up
   - Pipettier-Fehler
   - Unzureichende DNA-Konzentration

**Empfehlungen:**
- Samples mit Quality=FAIL ausschließen
- DNA-QC vor Array (Nanodrop, Qubit, Gel)
- WGA-korrigierte Analyse (falls WGA nötig)
- Mindest-DNA-Menge einhalten

---

## 📊 Output-Dateien

```
complete_diagnostic/
├── 01_sample_qc.csv                    # Sample Quality Control
├── 02_replicate_concordance.csv        # Replicate Analysis
├── 03_batch_pca.csv                    # Batch PCA Results
├── 04_cluster_analysis.csv             # Per-SNP Cluster Check
├── 05_hwe_strand_check.csv             # HWE & Strand Verification
├── 06_cnv_context.csv                  # CNV Context Analysis
├── 07_probe_specific_issues.csv        # Probe Design Issues
├── 08_scanner_plate_covariates.csv     # Covariate Analysis
├── 09_root_cause_classification.csv    # A/B/C/D Classification
├── 10_comprehensive_diagnostic_report.json  # Structured Report
└── 10_comprehensive_diagnostic_report.txt   # Human-Readable Report
```

## 🚀 Verwendung

### Standalone Ausführung:

```bash
python complete_diagnostic_workflow.py --results-dir output_idat
```

### Über Web-App:

1. **Advanced Web-App starten:**
   ```bash
   START_ADVANCED_WEBAPP.bat
   ```

2. **Browser öffnen:** `http://localhost:5001`

3. **Analyse-Typ wählen:** "Komplett" (beinhaltet vollständigen Workflow)

4. **Analyse starten**

5. **Ergebnisse ansehen:**
   - `output_idat/complete_diagnostic/`
   - Dashboard öffnen für interaktive Visualisierung

## 📈 Schwellenwerte (anpassbar)

```python
thresholds = {
    'shift_score': 0.10,           # Cluster-Zentren zu 0/0.5/1
    'cluster_separation': 6.0,      # Zwischen/Innerhalb Varianz
    'batch_delta_baf': 0.05,        # Batch-Unterschied
    'lrr_sd': 0.35,                 # Sample-Qualität
    'call_rate': 0.95,              # Minimum Call Rate
    'baf_drift': 0.15,              # BAF Drift
    'hwe_pvalue': 0.001,            # HWE Deviation
    'cnv_lrr_mean': 0.2,            # CNV Detection
    'ab_split': 0.15,               # AB Cluster Split
    'polymorphic_probe_maf': 0.01,  # MAF in Probe
    'cross_reactive_threshold': 0.9 # Probe Uniqueness
}
```

**Anpassung:**
- Sensibler: Schwellenwerte senken (mehr Detektion)
- Spezifischer: Schwellenwerte erhöhen (weniger False Positives)

## 🎯 Typische Workflows

### Workflow 1: Qualitäts-Screening
1. Schritt 2: Sample QC
2. → Samples mit FAIL ausschließen
3. Analyse wiederholen

### Workflow 2: Batch-Korrektur
1. Schritt 4: Batch PCA
2. Schritt 5: Cluster-Check (Batch-Effekte)
3. → Batch-Correction anwenden (ComBat)
4. Analyse wiederholen

### Workflow 3: SNP-Filterung
1. Schritt 5: Cluster-Check
2. Schritt 6: HWE-Check
3. Schritt 7: CNV-Context
4. → Problematische SNPs blacklisten
5. Analyse mit gefiltertem Set

### Workflow 4: Root Cause Analysis
1. Alle 10 Schritte durchführen
2. Schritt 10: Root Cause Classification
3. → Gezielte Maßnahmen basierend auf A/B/C/D

## 🔍 Häufige Probleme & Lösungen

### Problem 1: Viele Shifts (>10%)
**Diagnose:** Schritt 4 (Batch PCA) + Schritt 5 (Cluster-Check)
**Lösung:**
- Falls Batch-Effekt: Batch-Correction
- Falls Global: Re-Normalisierung

### Problem 2: Niedrige Replicate Concordance
**Diagnose:** Schritt 3 (Replicates)
**Lösung:**
- Prozess-Instabilität beheben
- Scanner-Kalibrierung
- Batch-Randomisierung

### Problem 3: Schlechte Sample Quality
**Diagnose:** Schritt 2 (Sample QC)
**Lösung:**
- DNA-QC vor Array verbessern
- Mindest-Qualität definieren
- WGA vermeiden (falls möglich)

### Problem 4: CNV-Regionen stören
**Diagnose:** Schritt 7 (CNV Context)
**Lösung:**
- CNV-Regionen separat analysieren
- SNPs in CNV filtern
- Dedizierte CNV-Tools nutzen

## 📚 Referenzen

- **HWE Testing:** Wigginton et al. (2005) Am J Hum Genet
- **Batch Correction:** Johnson et al. (2007) Biostatistics (ComBat)
- **CNV Detection:** Wang et al. (2007) Genome Res (PennCNV)
- **Cluster Analysis:** Ritchie et al. (2011) Bioinformatics

## ✅ Qualitätssicherung

**Der Workflow ist erfolgreich, wenn:**
- ✓ >95% Samples haben Quality=GOOD
- ✓ Replicate Concordance >99.7%
- ✓ <5% SNPs mit Shifts
- ✓ Keine signifikanten Batch-Effekte (oder korrigiert)
- ✓ HWE-Deviationen <1%

**Viel Erfolg! 🚀**
