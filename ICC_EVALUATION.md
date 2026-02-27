# ICC (Intraclass Correlation Coefficient) Evaluierung für IDAT-Analyse

## Zusammenfassung der Recherche

Ich habe evaluiert, ob die ICC-Analyse für unsere SNP-Genotyping-Pipeline aus IDAT-Dateien sinnvoll ist.

---

## Was ist ICC (Intraclass Correlation Coefficient)?

### Definition

**ICC = σ²ᵦ / (σ²ᵦ + σ²ᵥ)**

- σ²ᵦ = Between-subject variance (Varianz zwischen Proben)
- σ²ᵥ = Within-subject variance (Varianz innerhalb Proben/Replikate)

### Zweck

ICC misst die **Reproduzierbarkeit** von Messungen über technische Replikate hinweg.

**Interpretation:**
- ICC < 0.5: Poor reliability (Schlechte Reproduzierbarkeit)
- ICC 0.5-0.75: Moderate reliability (Mäßige Reproduzierbarkeit)
- ICC 0.75-0.9: Good reliability (Gute Reproduzierbarkeit)
- ICC > 0.9: Excellent reliability (Exzellente Reproduzierbarkeit)

---

## ICC für Methylierungs-Arrays: State-of-the-Art

### 1. Große Studie (Clinical Epigenetics 2023)

**Methodik:**
- 16 replizierte Proben (n=32 Samples)
- 666,485 Probes (EPIC Array)
- Two-way random effects, absolute agreement, single rater model
- Vergleich: Raw Data vs. SeSAMe 2 Normalisierung

**Ergebnisse:**

#### Raw Data (ohne Normalisierung):
```
ICC > 0.50: 301,103 probes (45.18%)
ICC > 0.75: 151,647 probes (22.75%)
ICC > 0.90:  53,262 probes ( 7.99%)
```

#### SeSAMe 2 Normalized Data:
```
ICC > 0.50: 408,917 probes (61.35%)  [+16.17% Verbesserung!]
ICC > 0.75: 256,710 probes (38.52%)  [+15.77% Verbesserung!]
ICC > 0.90: 117,470 probes (17.63%)  [+9.64% Verbesserung!]
```

**Schlussfolgerung der Studie:**
- SeSAMe 2 ist die beste Normalisierungsmethode
- ICC verbessert sich DRAMATISCH durch Normalisierung
- ~40% der EPIC-Probes zeigen schlechte Reproduzierbarkeit (ICC < 0.5)

### 2. ADNI Dementia Study (2024)

**Design:**
- 69 Blut-DNA Proben, 2x gemessen
- EPIC v1.0 Arrays
- Fokus: Probe-Reliability für Demenz-Forschung

**Key Findings:**
- **Höhere ICC:** Probes mit Beta-Werten 0.2-0.8
- **Niedrigere ICC:** Type I Probes, Promoter-Regionen, CpG Islands
- **Klinische Bedeutung:** Höhere ICC = konsistentere Effektgrößen in Studien

### 3. ENmix Package Implementation

**Tool:** `repicc()` Funktion in ENmix R-Package

**Benötigt:**
- Beta-Value Matrix
- Replicate-IDs (welche Samples von gleicher Person stammen)

**Output:**
- ICC-Wert pro Probe
- Identifikation von Probes mit schlechter Reproduzierbarkeit

---

## 🎯 EVALUIERUNG FÜR UNSERE SNP-GENOTYPING-PIPELINE

### Unsere Pipeline-Anforderungen

1. ✅ **SNP Genotyping** (Hauptziel)
2. ✅ **Shift Detection** (Allelic Imbalance)
3. ✅ **Root Cause Analysis** (Fehlerursachen finden)
4. ❓ **Reproduzierbarkeits-Analyse** (ICC)?

---

## ⚠️ KRITISCHE FRAGE: Haben wir technische Replikate?

### Was sind technische Replikate?

**Definition:**
- **Gleiche biologische Probe**, mehrfach gemessen
- Beispiel: DNA von Patient A auf 2 verschiedenen Arrays
- Oder: DNA von Patient A, 2x extrahiert und gemessen

**NICHT technische Replikate:**
- Verschiedene Patienten
- Verschiedene biologische Proben (z.B. Blut vs. Gewebe)
- Einzelmessungen pro Patient

### Unsere typische Daten-Situation:

**NovoScreen Custom Array (740,480 Probes):**
- 24 Samples pro Chip (24x1x4 Format)
- Jedes Sample = EINE biologische Probe
- **Typischerweise:** Keine technischen Replikate

**Illumina EPIC Arrays:**
- 8 Samples pro Chip
- Jedes Sample = EINE biologische Probe
- **Typischerweise:** Keine technischen Replikate

### ❌ PROBLEM: Keine Replikate = Keine ICC-Analyse möglich!

**ICC benötigt ZWINGEND:**
- Mindestens 2 Messungen der gleichen biologischen Probe
- Replicate-IDs (welche Samples zusammengehören)

**Wenn keine Replikate vorhanden:**
- ICC kann NICHT berechnet werden
- Die Methode ist nicht anwendbar

---

## 🔍 ABER: Wann KÖNNTE ICC sinnvoll sein?

### Szenario 1: QC-Studie mit Replikaten

**Wenn vorhanden:**
- Kontroll-DNA, mehrfach gemessen
- Technische Replikate zur Validierung

**Nutzen:**
- Bewertung der Array-Qualität
- Identifikation unzuverlässiger Probes
- Vergleich Raw vs. Normalized Data

**Anwendung:**
```r
library(ENmix)

# Load replicate data
beta_raw <- ... # Raw beta values
beta_norm <- ... # Normalized beta values (SeSAMe2, ENmix, etc.)

# Define replicates
repid <- data.frame(
  id = c("Sample1_Rep1", "Sample1_Rep2", "Sample2_Rep1", "Sample2_Rep2"),
  idx = c(1, 1, 2, 2)  # 1 = Person 1, 2 = Person 2
)

# Calculate ICC
icc_raw <- repicc(beta_raw, repid)
icc_norm <- repicc(beta_norm, repid)

# Compare
improvement <- mean(icc_norm$ICC > 0.5) - mean(icc_raw$ICC > 0.5)
```

### Szenario 2: SNP-Probe Reproduzierbarkeit

**Spezifischer Use-Case:**
- Wenn technische Replikate vorhanden
- Fokus auf SNP-Probes (rs*-Probes)
- Bewertung: Wie reproduzierbar sind unsere SNP-Calls?

**Vorteil:**
- Identifikation von SNP-Probes mit schlechter Reproduzierbarkeit
- Filterung unzuverlässiger SNPs
- QC-Flag für SNP-Calls

**Warnung (aus Literatur):**
- Probes mit Beta nahe 0 oder 1 zeigen niedrige ICC
- **ABER:** Das kann biologisch sein (Homozygot AA oder BB)!
- Niedrige ICC ≠ schlechte technische Qualität

### Szenario 3: Normalisierungs-Evaluation

**Wenn Replikate vorhanden:**
- Vergleich verschiedener Normalisierungsmethoden
- Raw vs. ENmix vs. SeSAMe2 vs. minfi

**Erwartung (basierend auf Literatur):**
- SeSAMe 2: +16% Probes mit ICC > 0.5
- ENmix: Ähnliche Verbesserung erwartet
- Quantile-Normalisierung: SCHLECHTER als Raw

---

## 📊 ICC FÜR SNP GENOTYPING: Spezielle Überlegungen

### Problem 1: Biologische vs. Technische Varianz

**Literatur-Finding:**
> "Probe reliability appears to largely be the result of biological variation rather than technical measurement variation."

**Für SNP Genotyping:**
- SNP-Probes zeigen **tri-modale Verteilung** (AA, AB, BB)
- Homozygote (AA/BB) haben Beta nahe 0 oder 1
- **Niedrige biologische Varianz** bei Homozygoten
- **Niedrige ICC** trotz perfekter technischer Qualität!

**Beispiel:**
```
Patient A: SNP rs123 = AA (Beta = 0.05)
Replicate 1: Beta = 0.04
Replicate 2: Beta = 0.06

Between-subject variance: 0 (gleiche Person)
Within-subject variance: 0.0001 (technisches Rauschen)

ICC ≈ 0 / (0 + 0.0001) = sehr niedrig!

ABER: Technisch perfekt reproduzierbar! (0.04 vs 0.06)
Problem: ICC interpretiert niedrige biologische Varianz als "schlecht"
```

### Problem 2: ICC für diskrete Genotypen

**SNP Genotyping erzeugt:**
- Diskrete Kategorien: AA, AB, BB, NC
- Nicht kontinuierliche Beta-Werte

**ICC ist designed für:**
- Kontinuierliche Messungen (Methylierung)
- Nicht für kategoriale Variablen

**Bessere Metrik für SNP-Calls:**
- **Concordance Rate** (Übereinstimmung zwischen Replikaten)
- Beispiel: 99.5% der SNP-Calls stimmen überein

### Problem 3: Shift-Interpretation

**Unsere Shifts:**
- Beta-Wert weicht von erwarteter Cluster-Mitte ab
- Kann biologisch sein (CNV, Allelic Imbalance)

**ICC würde zeigen:**
- Niedrige ICC für Samples mit Shifts
- **ABER:** Das ist biologisch interessant, nicht technisch schlecht!

**Gefahr:**
- ICC filtert Probes mit Shifts als "unzuverlässig"
- Wir WOLLEN aber genau diese Shifts finden!

---

## ✅ EMPFEHLUNG FÜR UNSERE PIPELINE

### ❌ NICHT INTEGRIEREN (Standard-Pipeline)

**Begründung:**

1. **Keine Replikate vorhanden**
   - Typische Daten: Einzelmessungen pro Patient
   - ICC nicht berechenbar ohne Replikate

2. **Falsche Metrik für SNP Genotyping**
   - ICC designed für kontinuierliche Methylierung
   - SNP-Calls sind kategorisch (AA/AB/BB)
   - Biologische Homozygotie → niedrige ICC (Fehlinterpretation)

3. **Shifts würden als "schlecht" klassifiziert**
   - Niedrige ICC bei Samples mit Shifts
   - Wir wollen Shifts aber FINDEN, nicht FILTERN!

4. **Bereits bessere Metriken vorhanden**
   - Call Rate (schon implementiert)
   - Shift Detection (schon implementiert)
   - Quality Metrics (schon implementiert)

### 🟡 OPTIONAL INTEGRIEREN (Nur mit Replikaten!)

**Wann sinnvoll:**

1. **QC-Studie mit technischen Replikaten**
   - Bewertung der Array-Qualität
   - Vergleich Normalisierungsmethoden
   - Research-Kontext

2. **Normalisierungs-Evaluation**
   - Vergleich Raw vs. Normalized Data
   - Quantifizierung der Verbesserung
   - Dokumentation der Datenqualität

3. **Probe-Reliability-Katalog**
   - Identifikation problematischer Probes (generell)
   - Annotation für Manifest
   - Langfristige QC-Datenbank

**Implementation (wenn Replikate vorhanden):**

```r
# Optional R script: icc_analysis.R

library(ENmix)
library(irr)

# STEP 1: Check if replicates exist
if (!file.exists("/data/replicate_info.csv")) {
  cat("No replicate information found. ICC analysis skipped.\n")
  quit()
}

# STEP 2: Load data
beta_raw <- read.csv("/data/temp/beta_values_raw.csv", row.names=1)
beta_norm <- read.csv("/data/output/r_qc/beta_values_corrected.csv", row.names=1)
repid <- read.csv("/data/replicate_info.csv")

# STEP 3: Calculate ICC (Raw)
cat("[ICC] Calculating ICC for raw data...\n")
icc_raw <- repicc(
  dat = beta_raw,
  repid = repid,
  mvalue = FALSE,
  qcflag = FALSE
)

# STEP 4: Calculate ICC (Normalized)
cat("[ICC] Calculating ICC for normalized data...\n")
icc_norm <- repicc(
  dat = beta_norm,
  repid = repid,
  mvalue = FALSE,
  qcflag = FALSE
)

# STEP 5: Compare
improvement <- data.frame(
  Threshold = c("ICC > 0.5", "ICC > 0.75", "ICC > 0.9"),
  Raw_Percent = c(
    mean(icc_raw$ICC > 0.5, na.rm=TRUE) * 100,
    mean(icc_raw$ICC > 0.75, na.rm=TRUE) * 100,
    mean(icc_raw$ICC > 0.9, na.rm=TRUE) * 100
  ),
  Normalized_Percent = c(
    mean(icc_norm$ICC > 0.5, na.rm=TRUE) * 100,
    mean(icc_norm$ICC > 0.75, na.rm=TRUE) * 100,
    mean(icc_norm$ICC > 0.9, na.rm=TRUE) * 100
  )
)
improvement$Improvement <- improvement$Normalized_Percent - improvement$Raw_Percent

# STEP 6: Export
write.csv(icc_raw, "/data/output/icc_analysis/icc_raw.csv", row.names=TRUE)
write.csv(icc_norm, "/data/output/icc_analysis/icc_normalized.csv", row.names=TRUE)
write.csv(improvement, "/data/output/icc_analysis/icc_improvement_summary.csv", row.names=FALSE)

# STEP 7: Generate Report
cat("\n=== ICC ANALYSIS SUMMARY ===\n")
print(improvement)
cat("\nLiterature benchmark (EPIC, SeSAMe2): +16.17% improvement in ICC > 0.5\n")
cat("Our improvement:", round(improvement$Improvement[1], 2), "%\n")
```

**Integration in Pipeline:**

```python
# In pipeline_orchestrator.py

# Optional Step: ICC Analysis (only if replicates exist)
if os.path.exists('/data/replicate_info.csv'):
    logger.info("\n[OPTIONAL] ICC Reproducibility Analysis...")
    subprocess.run([
        'Rscript', '/analysis/icc_analysis.R'
    ], check=False)  # Don't fail if this step fails
else:
    logger.info("\n[SKIPPED] ICC Analysis (no replicate info found)")
```

---

## 📚 WISSENSCHAFTLICHE BEGRÜNDUNG

### Studien, die ICC für Methylierung nutzen:

1. **Clinical Epigenetics 2023** (EPIC Arrays)
   - SeSAMe 2 beste Normalisierung
   - +16% Verbesserung in Probe-Reliability
   - ICC > 0.5 als Schwellwert

2. **ADNI Dementia Study 2024** (EPIC v1.0)
   - ICC korreliert mit konsistenten Effektgrößen
   - Type I Probes haben niedrigere ICC
   - Beta 0.2-0.8 zeigt höchste ICC

3. **ARIC Study 2014** (450K Arrays)
   - ICC zur Bewertung technischer Reproduzierbarkeit
   - Wichtig für Longitudinal-Studien

### Warum ICC NICHT ideal für SNP Genotyping:

1. **Tri-modale Verteilung**
   - SNPs zeigen 3 diskrete Cluster (AA/AB/BB)
   - ICC designed für kontinuierliche Werte

2. **Biologische Varianz**
   - Homozygote haben niedrige biologische Varianz
   - Führt zu niedrigen ICC (Fehlinterpretation)

3. **Shift-Detektion**
   - Shifts sind biologisch interessant
   - Niedrige ICC würde Shifts als "schlecht" filtern

---

## 🎯 ZUSAMMENFASSUNG

### Für unsere SNP-Genotyping-Pipeline:

| Aspekt | Bewertung | Begründung |
|--------|-----------|------------|
| **Technische Machbarkeit** | ⚠️ Möglich | Nur wenn technische Replikate vorhanden |
| **Wissenschaftliche Relevanz** | ❌ Gering | ICC designed für Methylierung, nicht SNP-Calls |
| **Praktischer Nutzen** | ❌ Minimal | Keine Replikate in typischen Daten |
| **Interpretierbarkeit** | ⚠️ Problematisch | Biologische Homozygotie → niedrige ICC |
| **Integration** | 🟡 Optional | Nur für QC-Studien mit Replikaten |

### ❌ EMPFEHLUNG: NICHT IN STANDARD-PIPELINE INTEGRIEREN

**Gründe:**
1. Keine technischen Replikate verfügbar (typischerweise)
2. ICC nicht geeignet für SNP Genotyping (kategorisch, tri-modal)
3. Biologische Homozygotie führt zu Fehlinterpretation
4. Shifts würden als "unzuverlässig" klassifiziert
5. Bereits bessere Metriken vorhanden (Call Rate, Shift Detection)

### 🟡 OPTIONAL: Integration nur für spezielle Use-Cases

**Wann:**
- QC-Studie mit technischen Replikaten
- Normalisierungs-Evaluation
- Research-Kontext

**Wie:**
- Separates R-Script (icc_analysis.R)
- Nur ausgeführt wenn replicate_info.csv existiert
- Nicht Teil der Standard-Pipeline

**Priorität:**
- 🔵 NIEDRIG (Research-Feature, nicht produktiv)
- Nur nach allen kritischen Features

---

## 📋 AKTIONSPLAN

### Sofort: NICHTS

**ICC-Analyse NICHT in Standard-Pipeline integrieren**

### Optional (Phase 4 - Research Features):

**Nur wenn:**
1. Technische Replikate verfügbar
2. QC-Studie geplant
3. Normalisierungs-Vergleich gewünscht

**Dann:**
1. R-Script erstellen (icc_analysis.R)
2. Replicate-Info-Format definieren (CSV)
3. ENmix repicc() Funktion nutzen
4. Vergleich Raw vs. Normalized
5. Report generieren

**Dockerfile-Ergänzung:**
```dockerfile
# Only needed if ICC analysis is desired
RUN Rscript -e "BiocManager::install('irr')"
```

**Replicate Info Format:**
```csv
id,idx
Sample1_Rep1,1
Sample1_Rep2,1
Sample2_Rep1,2
Sample2_Rep2,2
```

---

## 🔑 SCHLUSSFOLGERUNG

**Für unsere SNP-Genotyping-Pipeline:**

✅ **Besser geeignet:**
- Call Rate (bereits implementiert)
- Shift Detection (bereits implementiert)
- Quality Metrics (bereits implementiert)
- Concordance Rate (wenn Replikate vorhanden)

❌ **NICHT geeignet:**
- ICC (designed für Methylierung, nicht SNP-Calls)

**Bottom Line:**
- ICC ist eine exzellente Metrik für **Methylierungs-Studien**
- ICC ist **NICHT optimal** für **SNP Genotyping**
- Unsere Pipeline hat bereits **bessere Metriken**

**Wenn technische Replikate vorhanden:**
- Besser: **Concordance Rate** (% übereinstimmende SNP-Calls)
- Nicht: ICC (wird durch biologische Homozygotie verwirrt)

---

**Erstellt:** 2025-11-20
**Status:** Evaluierung abgeschlossen - NICHT für Standard-Pipeline empfohlen
**Priorität:** NIEDRIG (Optional für Research mit Replikaten)

