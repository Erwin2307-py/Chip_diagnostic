# DMRcate & ChAMP Evaluierung für SNP Genotyping Pipeline

## Zusammenfassung der Recherche

Ich habe DMRcate und ChAMP untersucht, um zu prüfen, ob sie für unsere SNP-Genotyping-Pipeline sinnvoll sind.

---

## DMRcate - Differentially Methylated Regions

### Was ist DMRcate?

**Hauptzweck:** De novo Identifizierung von differentiell methylierten Regionen (DMRs)

**Datenquellen:**
- Whole Genome Bisulfite Sequencing (WGBS)
- Illumina Infinium Arrays (450K, EPIC, EPICv2)

### Kernfunktionen:

1. **DMR Detection:**
   - Gaussian kernel smoothing über differentiell methylierte Signale
   - Räumliche Analyse über das Genom
   - Ranking der differentiell methylierten Regionen

2. **SNP/Cross-Hybridization Filtering:**
   - Filtert Sonden die durch SNPs beeinflusst werden
   - Filtert Cross-Hybridization

3. **Visualisierung:**
   - GRanges-Generierung
   - Plotting-Funktionen

### Methodik:
- Verwendet Gaussian Kernel für räumliche Glättung
- Basiert auf limma für robuste DM-Schätzungen
- Agnostisch zu allen Annotationen außer chromosomalen Koordinaten

### Performance:
- **Besser** als Bumphunter und Probe Lasso
- **Vergleichbar** mit comb-p
- Integration in ChAMP verfügbar

---

## ChAMP - Chip Analysis Methylation Pipeline

### Was ist ChAMP?

**Hauptzweck:** Umfassende End-to-End Methylierungs-Array-Analyse-Pipeline

**Unterstützte Arrays:**
- Illumina HumanMethylation450 (450K)
- Illumina MethylationEPIC (850K)
- Illumina MethylationEPIC v2.0 (935K)

### Vollständige Pipeline-Features:

#### 1. Data Import & QC
- **Input:** IDAT-Dateien ODER Beta-Value Matrix
- **Flexibilität:** Kann auch mit TCGA/GEO-Daten arbeiten (nur Beta-Values)
- **QC Plots:** Umfangreiche Quality Control Visualisierungen

#### 2. Normalization Methods
- **BMIQ** (Beta Mixture Quantile - DEFAULT)
- **SWAN** (Subset-quantile Within Array Normalization)
- **PBC** (Peak Based Correction)
- **Functional Normalization** (minfi)
- **Type-2 Probe Correction**

#### 3. Batch Effect Analysis
- **SVD** (Singular Value Decomposition) - Batch-Effekt-Analyse
- **ComBat** - Multi-Batch Correction

#### 4. Cell-Type Heterogeneity Correction
- **RefbaseEWAS** - Reference-based correction für Blutproben

#### 5. DMR Detection (Differentially Methylated Regions)
- **Probe Lasso** (neu)
- **Bumphunter**
- **DMRcate** (integriert!)

#### 6. Advanced Analysis
- **DMB Detection** (Differentially Methylated Blocks)
- **GSEA** (Gene Set Enrichment Analysis)
- **FEM** (Gene Module Detection)
- **CNV/CNA Detection** (Copy Number Aberrations) ⭐

#### 7. User Interface
- **Interactive GUIs** für alle Analysen

---

## ChAMP CNV Detection - Detailanalyse ⭐

### ChAMP für Copy Number Detection:

**Methode:**
- Nutzt Intensitätsdaten von Methylierungs-Arrays
- Summe von M+U Signalen als Proxy für Copy Number
- Vergleich mit Referenz-Samples

**Performance (aus Studien):**
- **450K Arrays:** 43.0% Reliability (cnAnalysis450k besser)
- **EPIC Arrays:** ChAMP ruft höchste Anzahl CNVs
- **Sensitivity:** ~0.7 (70%)
- **PPV:** ~0.75 (75%)

**Vergleich mit anderen Tools:**
- ChAMP CNV
- Conumee (57.6% Reliability auf EPIC - BESSER!)
- CN450K
- Epicopy

### Wichtige Erkenntnis:
**Conumee 2.0 ist besser für CNV Detection als ChAMP!**

---

## 🎯 EVALUIERUNG FÜR UNSERE PIPELINE

### Unsere Anforderungen:
1. ✅ **SNP Genotyping** (Hauptziel)
2. ✅ **Shift Detection** (Allelic Imbalance)
3. ❓ **CNV Detection** (Optional, kann Shifts erklären)
4. ❌ **DMR Detection** (NICHT unser Ziel!)
5. ❌ **Differential Methylation Analysis** (NICHT unser Ziel!)

---

## ❌ DMRcate - NICHT RELEVANT

### Warum NICHT integrieren?

**1. Falscher Anwendungsfall:**
- DMRcate ist für **Differential Methylation** Analysis
- Wir machen **SNP Genotyping**, nicht Methylierungs-Studien
- Unsere Pipeline interessiert sich nicht für methylierte vs unmethylierte CpG-Unterschiede

**2. Falsche Dateninterpretation:**
- DMRcate sucht nach Regionen mit unterschiedlicher Methylierung zwischen Gruppen
- Wir suchen nach SNP-Genotypen (AA/AB/BB) und Shifts

**3. Overhead ohne Nutzen:**
- DMRcate benötigt Phenotyp-Gruppen (Case vs Control)
- Wir haben keine Phenotyp-Gruppen - nur SNP-Calls

**4. Bereits abgedeckt:**
- SNP-Filtering: ✅ Bereits durch Zhou Lab Manifests
- Cross-Hybridization: ✅ Bereits durch Manifest-Annotationen

### ❌ EMPFEHLUNG: NICHT INTEGRIEREN
**Begründung:** Komplett falscher Use-Case für unsere SNP-Genotyping-Pipeline

---

## ⚠️ ChAMP - TEILWEISE RELEVANT

### Was wäre nützlich?

#### ✅ NÜTZLICH (bereits durch andere Tools abgedeckt):

**1. Normalization:**
- ChAMP bietet BMIQ, SWAN, PBC, Functional Norm
- ✅ **Bereits geplant:** ENmix (RELIC, RCP) + minfi (SWAN, Noob, Funnorm)
- **Verdict:** ChAMP bietet nichts Neues, was nicht schon durch ENmix/minfi abgedeckt ist

**2. Batch Effect Correction:**
- ChAMP bietet SVD Analysis + ComBat
- ✅ **Bereits geplant:** ComBat via sva package (direkter)
- **Verdict:** Kein Mehrwert

**3. QC & Data Import:**
- ChAMP kann IDAT-Dateien laden und QC durchführen
- ✅ **Bereits vorhanden:** minfi + ENmix machen das gleiche (besser!)
- **Verdict:** Redundant

#### ⭐ POTENZIELL NÜTZLICH:

**4. CNV Detection (ChAMP-CNV):**
- Könnte helfen, CNVs als Ursache für Shifts zu identifizieren
- **ABER:** Conumee 2.0 ist besser (57.6% vs ~43% Reliability)
- ✅ **Bereits geplant:** extended_root_cause_analysis.py hat CNV-Detection
- **ABER:** Unsere CNV-Detection ist simpel (intensity-based, kein Referenz-Set)

**Verdict:**
- ChAMP-CNV wäre nützlich
- **ABER:** Conumee 2.0 ist die bessere Wahl!
- **UND:** Conumee 2.0 bereits in Tool-Comparison erwähnt

#### ❌ NICHT NÜTZLICH:

**5. DMR Detection (Probe Lasso, Bumphunter, DMRcate):**
- Nicht relevant für SNP Genotyping

**6. GSEA, DMB, FEM:**
- Alles Methylierungs-Analyse-Features
- Nicht relevant für uns

**7. Cell-Type Heterogeneity Correction:**
- RefbaseEWAS ist für Blut-Methylierungs-Studien
- Nicht relevant für SNP Genotyping

### ⚠️ EMPFEHLUNG: NICHT INTEGRIEREN (ChAMP selbst)
**Begründung:**
- 90% der ChAMP-Features sind für Methylierungs-Studien, nicht SNP-Genotyping
- Normalization/Batch-Correction: Bereits durch ENmix/minfi/ComBat abgedeckt
- CNV-Detection: Conumee 2.0 ist besser

---

## ✅ CONUMEE 2.0 - SOLLTEN WIR STATTDESSEN INTEGRIEREN! ⭐

### Was ist Conumee?

**Zweck:** Copy Number Variation Detection aus Methylierungs-Arrays

**Paper:** Bioinformatics 2024 (aktuell!)

**Unterstützte Arrays:**
- 450K
- EPIC
- EPICv2 (NEU in Version 2.0!)

### Methodik:

1. **Tangent Normalization**
2. **Adjustable Genomic Binning**
3. **Weighted Circular Binary Segmentation**
4. **Vergleich mit Referenz-Samples**

### Performance:

**Validation (TCGA Lung Cancer, n=367):**
- **Pearson Correlation:** 0.91 mit SNP-Arrays
- **Sensitivity:** 60.9% für Deletionen (z.B. CDKN2A/B)
- **Specificity:** 98.6%

**Reliability:**
- EPIC: **57.6%** (BESTE!)
- 450K: 43% (cnAnalysis450k besser)

### Warum besser als ChAMP-CNV?

1. **Spezialisiert:** Conumee ist NUR für CNV, nicht Teil einer großen Pipeline
2. **Aktueller:** Version 2.0 (2024) mit EPICv2-Support
3. **Besser validiert:** Pearson 0.91 mit Gold-Standard
4. **Höhere Reliability:** 57.6% vs ~43% für ChAMP

### Integration in unsere Pipeline:

**Use-Case:**
- Erklärt CNV-bedingte Shifts
- Validiert CNV-Kandidaten aus extended_root_cause_analysis.py
- Findet chromosomale Aberrationen

**Workflow:**
```r
# Nach R Preprocessing:
library(conumee2)

# Load corrected data
mSet <- ... # from preprocessing

# CNV Analysis
cnv_results <- CNV.fit(
  query = mSet,
  ref = referenceSet,  # Benötigt Referenz-Samples!
  anno = "hg38"
)

# Plot
CNV.genomeplot(cnv_results)

# Export
CNV.write(cnv_results, "cnv_results.tsv")
```

**Herausforderung:**
- ⚠️ **Benötigt Referenz-Samples** (normale Proben ohne CNVs)
- Wenn keine Referenz verfügbar: Kann öffentliche Referenzen verwenden

---

## 📊 ZUSAMMENFASSUNG & EMPFEHLUNGEN

### ❌ DMRcate: NICHT INTEGRIEREN
**Grund:**
- Für Differential Methylation, nicht SNP Genotyping
- Komplett falscher Use-Case
- Kein Nutzen für unsere Pipeline

**Priorität:** KEINE

---

### ⚠️ ChAMP: NICHT INTEGRIEREN
**Grund:**
- 90% der Features sind für Methylierungs-Studien
- Normalization/Batch-Correction: Bereits durch ENmix/minfi/sva abgedeckt
- CNV-Feature: Conumee 2.0 ist besser
- Zu viel Overhead für minimalen Nutzen

**Priorität:** KEINE

**ABER:**
- Falls wir später Methylierungs-Studien machen wollen: ChAMP ist gut
- Für SNP Genotyping: Nicht relevant

---

### ✅ CONUMEE 2.0: SOLLTE INTEGRIERT WERDEN! ⭐

**Grund:**
- **Direkt relevant** für CNV-bedingte Shifts
- **Beste Performance** für CNV-Detection auf EPIC
- **Aktuell** (2024, EPICv2-Support)
- **Gut validiert** (0.91 Correlation mit SNP-Arrays)

**Use-Case in unserer Pipeline:**
- Erklärt Shifts durch CNVs
- Validiert CNV-Kandidaten
- Findet chromosomale Aberrationen

**Wann integrieren:**
- **Optional Feature** (nicht Kern-Pipeline)
- **Phase 3** (nach R-Integration, nach Extended Diagnostics)
- Nur wenn Referenz-Samples verfügbar

**Implementation:**
```python
# Optionales Step 11: CNV Detection (wenn Referenzen verfügbar)

if args.cnv_detection and reference_samples_available:
    logger.info("\n[STEP 11] CNV Detection (Conumee 2.0)...")
    subprocess.run([
        'Rscript', '/analysis/conumee_cnv_detection.R',
        '/data/temp',  # mSet from preprocessing
        '/data/references',  # Reference samples
        '/data/output/cnv_analysis'
    ])
```

**Priorität:** 🟡 MEDIUM (nützlich, aber nicht kritisch)

**Voraussetzung:**
- Referenz-Samples benötigt (normale Proben ohne CNVs)
- Oder: Verwendung öffentlicher Referenzen

---

## 🎯 FINALE EMPFEHLUNG

### Für sofortige Integration: KEINE

**DMRcate:** ❌ Nicht relevant
**ChAMP:** ⚠️ Nicht relevant (Redundant zu ENmix/minfi)

### Für zukünftige Integration: CONUMEE 2.0 ✅

**Wann:**
- Nach R-Integration (Phase 2)
- Nach Extended Diagnostics (Phase 1)
- Als optionales Feature (Phase 3)

**Warum:**
- Beste CNV-Detection für EPIC
- Direkt relevant für Shift-Ursachen
- Gut validiert, aktuell (2024)

**Wie:**
- Separates R-Script (conumee_cnv_detection.R)
- Optionaler Flag (--cnv-detection)
- Benötigt Referenz-Samples

**Priorität:**
- 🟡 MEDIUM (nach Kern-Features)
- Nicht kritisch für Basis-Funktionalität
- Wertvoll für umfassende Diagnostik

---

## 📋 AKTIONSPLAN

### Sofort: NICHTS
- DMRcate: Nicht integrieren
- ChAMP: Nicht integrieren

### Phase 3 (Optional): Conumee 2.0

**1. R-Script erstellen:**
```r
# File: conumee_cnv_detection.R
library(conumee2)
library(minfi)

# Load preprocessed data
mSet <- readRDS("mSet.rds")

# Load or download references
if (reference_available) {
  refSet <- loadReferences(...)
} else {
  # Use public references
  refSet <- downloadPublicReferences()
}

# CNV Analysis
cnv <- CNV.fit(mSet, refSet, anno="hg38")

# Plot and Export
CNV.genomeplot(cnv)
CNV.write(cnv, "cnv_results.tsv")
```

**2. Pipeline Integration:**
```python
# Optional Step 11 in orchestrator
if args.enable_cnv_detection:
    run_conumee_analysis()
```

**3. Dockerfile Update:**
```dockerfile
RUN Rscript -e "BiocManager::install('conumee2')"
```

---

## 📚 REFERENZEN

1. **DMRcate:**
   - Paper: Peters et al., Epigenetics & Chromatin 2015
   - Bioconductor: https://bioconductor.org/packages/DMRcate
   - Use-Case: Differential Methylation Analysis

2. **ChAMP:**
   - Paper: Tian et al., Bioinformatics 2017 (Update)
   - Paper: Morris et al., Bioinformatics 2014 (Original)
   - Bioconductor: https://bioconductor.org/packages/ChAMP
   - Use-Case: Comprehensive Methylation Array Analysis

3. **Conumee 2.0:**
   - Paper: Bioinformatics 2024
   - Paper: Genome Biology 2014 (Original)
   - Bioconductor: https://bioconductor.org/packages/conumee
   - GitHub: https://github.com/hovestadtlab/conumee2
   - Use-Case: CNV Detection from Methylation Arrays

4. **CNV Performance Studies:**
   - PMC7028453: Critical Evaluation of CNV Methods
   - PMC6479247: Measuring DNA Copy Number
   - PMC6498745: GenePattern Notebook for CNV

---

## 🔑 SCHLUSSFOLGERUNG

**Für unsere SNP-Genotyping-Pipeline:**

| Tool | Relevant? | Integrieren? | Grund |
|------|-----------|--------------|-------|
| **DMRcate** | ❌ Nein | ❌ Nein | Differential Methylation ≠ SNP Genotyping |
| **ChAMP** | ⚠️ Teilweise | ❌ Nein | Redundant zu ENmix/minfi, zu viel Overhead |
| **Conumee 2.0** | ✅ Ja | 🟡 Optional | Beste CNV-Detection, erklärt Shifts |

**Bottom Line:**
- DMRcate und ChAMP: **Nicht sinnvoll** für unsere Pipeline
- Conumee 2.0: **Sinnvoll als optionales Feature** (Phase 3, nach Kern-Features)

---

**Erstellt:** 2025-11-20
**Status:** Wartet auf Analyse-Fertigstellung für finale Integration
