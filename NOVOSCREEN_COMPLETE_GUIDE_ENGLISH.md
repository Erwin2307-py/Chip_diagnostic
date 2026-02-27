# NOVOSCREEN SNP Analysis - Complete User Guide

**Version 1.0 | November 2025**

---

## TABLE OF CONTENTS

1. [Introduction](#1-introduction)
2. [System Requirements](#2-system-requirements)
3. [Quick Start Guide](#3-quick-start-guide)
4. [Understanding Output Files](#4-understanding-output-files)
5. [Abbreviations & Terminology](#5-abbreviations--terminology)
6. [Excel Analysis Tutorial](#6-excel-analysis-tutorial)
7. [Interpreting Results](#7-interpreting-results)
8. [Quality Control Metrics](#8-quality-control-metrics)
9. [Troubleshooting](#9-troubleshooting)
10. [Advanced Analysis](#10-advanced-analysis)

---

## 1. INTRODUCTION

### What is NovoScreen?

NovoScreen is a **comprehensive SNP (Single Nucleotide Polymorphism) genotyping analysis pipeline** designed as an alternative to Illumina's proprietary Genome Studio software. It analyzes methylation array data (IDAT files) to perform SNP calling, detect allelic shifts, and provide detailed quality control metrics.

### Key Features

✅ **Docker-based**: No complex software installation required
✅ **Automated Pipeline**: From IDAT files to final reports in one click
✅ **Web Interface**: User-friendly browser-based control panel
✅ **Comprehensive Diagnostics**: 8-step analysis including PCA, HWE tests, CNV detection
✅ **Excel-Compatible Output**: All results in standard CSV format
✅ **Quality Control**: Automated QC metrics and problematic SNP identification

### Technology Stack

- **Python 3.11** (numpy, pandas, scipy, scikit-learn)
- **Docker** containers for reproducibility
- **Beagle** for genotype imputation (optional)
- **Flask** web framework for user interface

---

## 2. SYSTEM REQUIREMENTS

### Hardware Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| **RAM** | 8 GB | 16 GB |
| **Storage** | 20 GB free | 50 GB+ |
| **CPU** | Quad-core | 6-8 cores |
| **OS** | Windows 10 | Windows 11, Linux, macOS |

### Software Requirements

- ✅ Docker Desktop (latest version)
- ✅ Web browser (Chrome, Firefox, Edge)
- ✅ Python 3.8+ (for monitoring scripts)
- ✅ Excel or compatible spreadsheet software

### Docker Configuration

Recommended Docker settings:
```
Memory: 8 GB minimum (16 GB recommended)
CPUs: 4-8 cores
Disk Space: 50 GB
```

**How to configure Docker:**
1. Open Docker Desktop
2. Go to Settings → Resources
3. Adjust Memory and CPU sliders
4. Click "Apply & Restart"

---

## 3. QUICK START GUIDE

### Step 1: Prepare Your Data

Organize your IDAT files in a dedicated folder:

```
/your_project/
  ├── idat_files/
  │   ├── Sample1_Grn.idat
  │   ├── Sample1_Red.idat
  │   ├── Sample2_Grn.idat
  │   ├── Sample2_Red.idat
  │   └── ...
  └── output/
```

**⚠️ IMPORTANT**: Each sample requires **TWO files**:
- `*_Grn.idat` (Green channel - Cy3 fluorescence)
- `*_Red.idat` (Red channel - Cy5 fluorescence)

### Step 2: Start the Web Interface

1. Double-click `START_WEBAPP.bat`
2. Browser opens automatically to `http://localhost:5003`
3. Configure paths and settings

### Step 3: Configure Analysis Settings

#### Required Paths

| Setting | Description | Example |
|---------|-------------|---------|
| **IDAT Directory** | Folder containing your .idat files | `C:/Data/IDAT_Files` |
| **Output Directory** | Where results will be saved | `C:/Data/Output` |
| **Manifest File** | Probe annotation file (*.csv) | `C:/Data/NovoScreen_Manifest.csv` |

#### Analysis Mode Selection

| Mode | Description | Time (24 samples) | Use Case |
|------|-------------|-------------------|----------|
| **Mode 1** | Standard SNP calling only | ~30 min | Quick genotyping |
| **Mode 2** | Standard + Shift Analysis | ~35 min | Quality-focused |
| **Mode 3** | Full Diagnostics (PCA, HWE, CNV) | ~45 min | **Recommended for first run** |

**💡 Recommendation**: Always use **Mode 3** for your first analysis to get complete quality assessment.

#### Manifest Type

- **Own Manifest**: Custom array manifest (NovoScreen chips)
- **Illumina Manifest**: Standard Illumina arrays
  - 450K (HumanMethylation450)
  - EPIC (850K)
  - EPIC v2.0 (935K)

### Step 4: Start Analysis

1. Click **"Analyse Starten"** (Start Analysis)
2. Monitor progress in real-time via:
   - Web interface progress bar
   - Monitoring window (if opened)
3. Wait for completion (30-60 minutes)

### Step 5: Review Results

Results are saved in the output directory:
```
output_idat/
├── snp_results.csv              ← Main results file
├── SNP_Quality_Report.xlsx      ← Excel summary
├── diagnostics/                 ← Mode 3 only
└── shift_cause_analysis/        ← Mode 3 only
```

---

## 4. UNDERSTANDING OUTPUT FILES

### File Structure Overview

```
output_idat/
├── snp_results.csv              # MAIN RESULTS: All SNP calls
├── shifted_snps.csv             # Filtered: Only SNPs with allelic shifts
├── SNP_Quality_Report.xlsx      # Excel summary of problematic SNPs
├── problematic_snps.csv         # SNPs flagged for quality issues
├── analysis_report.json         # Machine-readable summary
├── diagnostics/                 # Mode 3 only
│   ├── diagnostic_report.txt    # Human-readable diagnostics
│   ├── diagnostic_report.json   # Structured diagnostics data
│   ├── pca_plot.png            # PCA visualization
│   └── sample_qc_metrics.csv   # Per-sample quality metrics
└── shift_cause_analysis/        # Mode 3 only
    ├── shift_cause_analysis.txt # Root cause analysis report
    ├── shift_cause_analysis.json
    ├── detailed_shifts.csv      # All shifts with categorization
    ├── shifts_by_sample.csv     # Shift counts per sample
    └── shifts_by_probe.csv      # Shift counts per probe
```

### Main Results File: `snp_results.csv`

This is your **primary output file** containing all SNP genotype calls.

#### Column Descriptions

| Column | Type | Range | Description | Example |
|--------|------|-------|-------------|---------|
| `sample` | Text | - | Sample identifier from IDAT filename | "208491470155_R01C01" |
| `probe_id` | Text | - | SNP probe identifier | "rs123456", "cg12345678" |
| `chr` | Text | 1-22, X, Y | Chromosome number | "7", "X" |
| `position` | Number | 1-250M | Genomic coordinate (base pairs) | 12345678 |
| `beta` | Decimal | 0.0-1.0 | Methylation/allele beta value | 0.523 |
| `genotype` | Text | AA, AB, BB, NC | Called genotype | "AB" |
| `genotype_confidence` | Decimal | 0.0-1.0 | Confidence score | 0.95 |
| `shift_score` | Decimal | 0.0-1.0 | Distance from expected cluster | 0.12 |
| `has_shift` | Integer | 0, 1 | Boolean shift flag | 1 |
| `intensity_green` | Number | 0-65535 | Green channel signal | 5234.5 |
| `intensity_red` | Number | 0-65535 | Red channel signal | 8912.3 |

#### Understanding Beta Values

Beta values represent the proportion of signal from the B allele:

| Beta Range | Interpretation | Genotype | Biological Meaning |
|------------|----------------|----------|-------------------|
| **0.0 - 0.3** | Low | **AA** | Homozygous for allele A (two A copies) |
| **0.3 - 0.7** | Medium | **AB** | Heterozygous (one A, one B copy) |
| **0.7 - 1.0** | High | **BB** | Homozygous for allele B (two B copies) |

**Example:**
- Beta = 0.05 → Genotype = AA (almost all signal from A allele)
- Beta = 0.52 → Genotype = AB (balanced signal from both alleles)
- Beta = 0.95 → Genotype = BB (almost all signal from B allele)

#### Understanding Genotypes

| Genotype | Full Name | Meaning | Inheritance Pattern |
|----------|-----------|---------|-------------------|
| **AA** | Homozygous Reference | Two copies of allele A | Both parents gave A |
| **AB** | Heterozygous | One A, one B | One parent gave A, other gave B |
| **BB** | Homozygous Alternate | Two copies of allele B | Both parents gave B |
| **NC** | No Call | Quality too low to determine | Exclude from analysis |

#### Understanding Shift Scores

Shift score measures how far a genotype deviates from its expected cluster:

| Shift Score | Quality | Action Required | Typical Cause |
|-------------|---------|-----------------|---------------|
| **< 0.10** | ✅ Excellent | None | Normal variation |
| **0.10 - 0.15** | ✅ Good | None | Acceptable |
| **0.15 - 0.25** | ⚠️ Borderline | Review | Potential issues |
| **> 0.25** | ❌ Poor | Investigate | Technical problem |

### Quality Report: `SNP_Quality_Report.xlsx`

Excel file with multiple sheets for easy analysis:

#### Sheet 1: Summary

Overview of entire dataset:
```
Total SNPs Analyzed: 17,101,400
Overall Call Rate: 96.8%
Shift Percentage: 8.2%
Sample Count: 24
Problematic Probes: 1,234
```

#### Sheet 2: Problematic SNPs

Detailed table of flagged SNPs:

| Column | Description | Example Values |
|--------|-------------|----------------|
| `probe_id` | SNP identifier | "rs7654321" |
| `chromosome` | Genomic location | "chr7" |
| `issue_category` | Type of problem | "HIGH_SHIFT_RATE" |
| `affected_samples` | # samples with issues | 18 out of 24 |
| `mean_shift_score` | Average shift | 0.34 |
| `recommendation` | Suggested action | "EXCLUDE FROM ANALYSIS" |

**Issue Categories Explained:**

- **HIGH_SHIFT_RATE**: Many samples show allelic shifts
  - Cause: Probe design issues, cross-hybridization
  - Action: Exclude this probe from analysis

- **LOW_CALL_RATE**: Many "NC" (no call) results
  - Cause: Poor probe performance, low signal
  - Action: Exclude or manually review

- **CLUSTER_OVERLAP**: AA/AB/BB clusters not well separated
  - Cause: Weak signal, poor probe design
  - Action: Exclude or use stricter thresholds

- **INTENSITY_IMBALANCE**: Red/Green signals unbalanced
  - Cause: Technical issue with one channel
  - Action: Review scanner calibration

#### Sheet 3: Per-Sample Metrics

Quality metrics for each sample:

| sample_id | call_rate | mean_shift_score | n_shifts | qc_flag |
|-----------|-----------|------------------|----------|---------|
| Sample_01 | 98.2% | 0.08 | 145 | ✅ PASS |
| Sample_02 | 95.4% | 0.12 | 892 | ⚠️ WARNING |
| Sample_03 | 87.1% | 0.28 | 2341 | ❌ FAIL |

**QC Flag Criteria:**

- **PASS**: Call rate >95%, Shift score <0.15, Shifts <500
- **WARNING**: One metric slightly outside range
- **FAIL**: Multiple metrics poor or one critically bad

### Diagnostic Report (Mode 3): `diagnostics/diagnostic_report.txt`

Comprehensive quality assessment with detailed sections.

#### Section 1: Global QC Metrics

Example for one sample:
```
==================================================
Sample: 208491470155_R01C01
==================================================

Call Rate: 98.5%           ✓ GOOD (>95%)
Mean LRR: -0.02            ✓ GOOD (-0.3 to 0.3)
LRR SD: 0.15               ✓ GOOD (<0.25)
BAF Drift: 0.03            ✓ GOOD (<0.1)
High Shifts: 234 (1.2%)    ✓ GOOD (<5%)
```

**Metric Interpretations:**

**Call Rate**: Percentage of SNPs with confident genotype calls
- ✅ Excellent: >98%
- ✅ Good: 95-98%
- ⚠️ Warning: 90-95%
- ❌ Poor: <90%

**LRR (Log R Ratio)**: Measure of copy number
- Normal range: -0.3 to +0.3
- LRR < -0.3: Possible deletion
- LRR > +0.3: Possible duplication

**LRR SD (Standard Deviation)**: Variability of copy number signal
- ✅ Good: <0.25
- ⚠️ Warning: 0.25-0.35
- ❌ Poor: >0.35

**BAF Drift**: Systematic bias in allele calls
- ✅ Good: <0.1
- ⚠️ Warning: 0.1-0.25
- ❌ Poor: >0.25

#### Section 2: Batch Effects (PCA Analysis)

```
==================================================
PCA Results
==================================================

PC1 explains 24.3% of variance
PC2 explains 12.1% of variance
PC3 explains 8.7% of variance

Interpretation: ✓ No strong batch effects detected
```

**PCA Interpretation Guide:**

| PC1 Variance | Severity | Interpretation | Action |
|--------------|----------|----------------|--------|
| **< 30%** | ✅ None | Normal biological variation | No action needed |
| **30-50%** | ⚠️ Moderate | Some batch effect present | Include batch as covariate |
| **> 50%** | ❌ Strong | Major batch effect | Investigate processing batches |

**What causes batch effects?**
- Different processing dates
- Different reagent lots
- Different operators/technicians
- Different scanner calibrations

#### Section 3: Hardy-Weinberg Equilibrium (HWE)

```
==================================================
HWE Test Results
==================================================

Probes tested: 500
HWE violations (p < 0.001): 12 (2.4%)

Top HWE violators:
  rs123456: p = 1.2e-8 (possible strand issue or CNV)
  rs789012: p = 3.4e-6 (possible triploidy)
```

**HWE Interpretation:**

- ✅ Normal: <5% violations
- ⚠️ Warning: 5-10% violations
- ❌ Problem: >10% violations

**Common causes of HWE violations:**
1. Genotyping errors (most common)
2. Population stratification
3. Copy number variations (CNVs)
4. Selection pressure at locus

#### Section 4: Error Classification (A/B/C/D)

```
==================================================
Cause Classification
==================================================

[A] Global Shift: NO
[B] Batch Effects: YES (PC1 = 32%)
[C] Locus-Specific Issues: YES (287 probes)
[D] Sample Quality Issues: 2 samples flagged
```

**Error Type Descriptions:**

**Type A (Global Shift)**: Systematic bias across ALL samples and ALL SNPs
- **Causes**: Array lot issues, scanning problems, reagent contamination
- **Solution**: Re-scan arrays or apply global normalization
- **Example**: All beta values systematically 0.1 higher than expected

**Type B (Batch Effects)**: Different processing batches cluster separately
- **Causes**: Different scan dates, reagent lots, operators
- **Solution**: Include batch as covariate in statistical models
- **Example**: Samples from Monday vs. Friday cluster apart in PCA

**Type C (Locus-Specific)**: Certain SNPs consistently problematic across all samples
- **Causes**: Probe design issues, cross-hybridization, repetitive regions
- **Solution**: Filter these specific probes from analysis
- **Example**: rs123456 shows shifts in 95% of samples

**Type D (Sample-Specific)**: Individual sample has poor quality
- **Causes**: Low DNA quality, insufficient DNA, degradation
- **Solution**: Re-run sample or exclude from analysis
- **Example**: Sample_03 has 87% call rate while others have >98%

### Shift Cause Analysis: `shift_cause_analysis/shift_cause_analysis.txt`

Detailed root cause analysis of all detected shifts.

**Example Report Structure:**

```
======================================================================
SHIFT CAUSE ANALYSIS REPORT
======================================================================
Created: 2025-11-19 08:15:23

Total SNP Calls: 17,101,400
Shifts Detected: 7,505,722
Shift Rate: 43.89%

======================================================================
TECHNICAL CAUSES
======================================================================

[1] Probe-Specific Problems
    Description: 312,749 probes show shifts in >50% of samples
    Severity: ❌ HIGH
    Recommendation: Filter or investigate these probes (cross-hybridization)
    Affected Probes: 312,749

    Top 10 Problematic Probes:
      - rs12345678: Shifts in 95% of samples (cross-hyb with chr10)
      - rs23456789: Shifts in 87% of samples (repetitive region)
      - rs34567890: Shifts in 82% of samples (CNV region)

======================================================================
SIGNAL QUALITY
======================================================================

[1] Weak Signal Intensity
    Description: Many shifts occur at extreme beta values (near 0 or 1)
    Severity: ❌ HIGH
    Recommendation: Check IDAT quality and scanning parameters
    Affected Shifts: 3,876,889 (51.7% of all shifts)

    Analysis: High proportion of shifts in extreme_low and extreme_high
              categories suggests weak overall signal intensity.

[2] High Shift Scores (>0.25)
    Description: 2,714,869 shifts with very high shift scores
    Severity: ⚠️ MEDIUM
    Recommendation: Review array quality and scan settings
    Affected Shifts: 2,714,869 (36.2% of all shifts)

======================================================================
THRESHOLD ISSUES
======================================================================

[1] Boundary Shifts (0.15-0.35 and 0.65-0.85 ranges)
    Description: 1,234,567 shifts near genotype boundaries
    Severity: ⚠️ MEDIUM
    Recommendation: Consider adjusting genotype calling thresholds
    Affected Shifts: 1,234,567

    Current thresholds: AA<0.3, AB=0.3-0.7, BB>0.7
    Suggested: AA<0.25, AB=0.25-0.75, BB>0.75

======================================================================
BIOLOGICAL FACTORS
======================================================================

✓ No significant biological factors identified

======================================================================
RECOMMENDATIONS (Priority Order)
======================================================================

🔴 Priority 1 (CRITICAL):
  ▸ Filter 312,749 problematic probes with >50% shift rate
  ▸ These likely have cross-hybridization or design issues
  ▸ Expected impact: Shift rate will drop from 43.9% to ~25%

🔴 Priority 2 (HIGH):
  ▸ Check IDAT scan quality and re-scan if needed
  ▸ Review scanner calibration logs
  ▸ Verify DNA input amounts met minimum (250ng)

🟡 Priority 3 (MEDIUM):
  ▸ Consider adjusting genotype calling thresholds
  ▸ Test with AA<0.25, BB>0.75 instead of current 0.3/0.7
  ▸ May reduce boundary shifts by ~30%

🟢 Priority 4 (LOW):
  ▸ Document all processing conditions for future reference
  ▸ Implement regular scanner maintenance schedule
```

**Beta Value Distribution Categories:**

When shifts are detected, they are categorized by where in the beta value range they occur:

| Category | Beta Range | Genotype | Typical Cause | Action |
|----------|------------|----------|---------------|--------|
| **extreme_low** | 0 - 0.15 | Between 0 and AA | Weak signal, noise | Check signal intensity |
| **low_boundary** | 0.15 - 0.3 | Just below AA threshold | Threshold sensitivity | May need threshold adjustment |
| **AA_AB_boundary** | 0.3 - 0.35 | Between AA and AB | Uncertain calls | Review confidence scores |
| **mid_range** | 0.35 - 0.65 | Clear AB region | True heterozygosity | ✅ Normal, no action |
| **AB_BB_boundary** | 0.65 - 0.7 | Between AB and BB | Uncertain calls | Review confidence scores |
| **high_boundary** | 0.7 - 0.85 | Just above BB threshold | Threshold sensitivity | May need threshold adjustment |
| **extreme_high** | 0.85 - 1.0 | Between BB and 1.0 | Weak signal, noise | Check signal intensity |

**Example Interpretation:**

If your report shows:
```
extreme_low: 45% of shifts
extreme_high: 32% of shifts
boundary categories: 8% of shifts
mid_range: 15% of shifts
```

**Interpretation**: The high proportion in extreme categories (77% total) indicates **signal intensity problems** rather than threshold issues. Action: Check DNA quality and scanner calibration.

---

## 5. ABBREVIATIONS & TERMINOLOGY

### Essential Abbreviations

| Abbreviation | Full Name | Simple Explanation |
|--------------|-----------|-------------------|
| **SNP** | Single Nucleotide Polymorphism | A single letter change in DNA (e.g., A→G) |
| **IDAT** | Intensity Data file | Illumina's file format for raw array data |
| **BAF** | B Allele Frequency | Ratio of B allele signal (0 to 1) |
| **LRR** | Log R Ratio | Copy number indicator (-1 to +1 typically) |
| **PCA** | Principal Component Analysis | Statistical method to find patterns |
| **HWE** | Hardy-Weinberg Equilibrium | Expected genotype frequencies |
| **CNV** | Copy Number Variation | Deletions or duplications of DNA |
| **LOH** | Loss of Heterozygosity | Loss of one allele copy |
| **MAF** | Minor Allele Frequency | Frequency of rarer allele (0-0.5) |
| **QC** | Quality Control | Assessment of data quality |
| **NC** | No Call | Genotype could not be determined |

### Genotype Terms

**Allele**: One version of a genetic variant
- Example: At position chr7:123456, some people have "A", others have "G"

**Genotype**: The combination of alleles someone has
- **AA**: Both copies are A (homozygous)
- **AG**: One A, one G (heterozygous)
- **GG**: Both copies are G (homozygous)

**Homozygous**: Both alleles are the same (AA or BB)

**Heterozygous**: Alleles are different (AB)

**Probe**: Short DNA sequence that binds to a specific location
- Each SNP has one or more probes on the array
- Naming convention:
  - "rs" prefix = Reference SNP from dbSNP database
  - "cg" prefix = CpG methylation site

### Quality Metrics Explained

**Call Rate**: What percentage of SNPs got a confident answer?
- Formula: `(Successful genotype calls / Total SNPs) × 100`
- Example: 96.5% call rate means 3.5% were "NC" (no call)

**Shift Score**: How far is this measurement from where it should be?
- Range: 0.0 (perfect) to 1.0 (very far from expected)
- Like measuring: "How far off-target is this data point?"

**Confidence Score**: How confident are we in this genotype call?
- Range: 0.0 (not confident) to 1.0 (very confident)
- >0.95 is considered high confidence

**Beta Value**: Proportion of signal from the B allele
- 0.0 = All signal from A allele (AA genotype)
- 0.5 = Equal signal from both (AB genotype)
- 1.0 = All signal from B allele (BB genotype)

### Statistical Terms Made Simple

**Hardy-Weinberg Equilibrium (HWE)**

Imagine a population in genetic equilibrium. HWE predicts what genotype frequencies should be:

If allele A frequency = 0.6 and allele B frequency = 0.4:
- AA should be 36% (0.6 × 0.6)
- AB should be 48% (2 × 0.6 × 0.4)
- BB should be 16% (0.4 × 0.4)

**Violations mean something is wrong:**
- Genotyping errors (most common)
- Non-random mating
- Selection pressure
- Migration

**Principal Component Analysis (PCA)**

Think of it as finding the main "directions" of variation in your data.

- **PC1** = The biggest source of variation
- **PC2** = Second biggest (independent of PC1)
- **PC3** = Third biggest (independent of PC1 & PC2)

**Example**:
- PC1 = 45% → Almost half of all variation explained by one factor
- This might be a batch effect (bad) or population structure (expected)

**Chi-square Test (χ²)**

Statistical test to see if observed frequencies match expected frequencies.

- Used in HWE testing
- **Low p-value** (e.g., 0.0001) = Significant deviation from expectation
- **High p-value** (e.g., 0.5) = Matches expectation well

### Technical Terms

**Batch Effect**: Non-biological differences between processing groups
- Cause: Different days, reagents, operators
- Detection: PCA shows clustering by batch
- Solution: Statistical correction or re-processing

**Cluster**: Group of samples with same genotype on a plot
- Good separation = Easy to tell AA from AB from BB
- Overlapping clusters = Difficult to assign genotypes

**Manifest File**: Database linking probes to genomic locations
- Contains: Probe sequences, chromosomes, positions, SNP IDs
- Like an address book for where each probe belongs

**Green/Red Channels**: Two fluorescence colors used
- Different alleles labeled with different dyes
- Green (Cy3) and Red (Cy5) fluorescence measured separately
- Ratio determines genotype

---

## 6. EXCEL ANALYSIS TUTORIAL

### Tutorial 1: Basic Statistics

**Objective**: Calculate call rates and shift percentages

**Step 1: Open Results in Excel**

1. Open Excel
2. File → Open → Browse to `snp_results.csv`
3. Select file, click Open
4. Data appears in columns A through K

**Step 2: Create Summary Table**

In an empty area (e.g., columns M-O), create this table:

```excel
Column M          Column N                    Column O
--------          --------                    --------
Metric            Formula                     Value
Total SNPs        =COUNTA(A:A)-1             17,101,400
Unique Samples    =SUMPRODUCT(1/COUNTIF(A2:A1000,A2:A1000))  24
Total Shifts      =COUNTIF(I:I,1)            Variable
Shift %           =M4/M2*100                 8.2%
NC Calls          =COUNTIF(F:F,"NC")         547,500
Call Rate         =(M2-M6)/M2*100            96.8%
```

**Step 3: Interpret Results**

Good Quality Indicators:
- ✅ Call Rate >95%
- ✅ Shift % <10%
- ✅ NC Calls <5% of total

**Step 4: Create Visual Dashboard**

Insert these charts:
1. **Call Rate Bar Chart**
   - Select sample names and call rates
   - Insert → Column Chart
   - Add horizontal line at 95% threshold

2. **Shift Distribution Histogram**
   - Select shift_score column
   - Insert → Histogram
   - Set bins: 0-0.1, 0.1-0.15, 0.15-0.25, >0.25

3. **Genotype Distribution Pie Chart**
   - Count AA, AB, BB, NC
   - Insert → Pie Chart

### Tutorial 2: Finding Problematic Probes

**Objective**: Identify SNPs that need to be excluded

**Step 1: Create Pivot Table**

1. Select all data (Ctrl+A)
2. Insert → PivotTable
3. Click OK to create in new sheet

**Step 2: Configure Pivot Table**

Drag fields as follows:
- **Rows**: `probe_id`, `chr`, `position`
- **Values**:
  - `has_shift` (Sum) → Rename to "Total Shifts"
  - `probe_id` (Count) → Rename to "Total Observations"

**Step 3: Add Calculated Field**

1. PivotTable Tools → Analyze → Fields, Items & Sets → Calculated Field
2. Name: "Shift_Rate"
3. Formula: `=Total Shifts / Total Observations * 100`
4. Click Add, then OK

**Step 4: Filter and Sort**

1. Click on "Shift_Rate" column header
2. Sort Largest to Smallest
3. Filter to show only Shift_Rate >50%

**Step 5: Export Problem List**

1. Copy filtered results
2. Paste to new sheet named "Problematic_Probes"
3. Save this list for future filtering

**Example Output:**

| Probe ID | Chr | Position | Total Obs | Shifts | Shift Rate |
|----------|-----|----------|-----------|--------|------------|
| rs12345678 | 10 | 124797366 | 24 | 23 | 95.8% |
| rs23456789 | 15 | 67234512 | 24 | 21 | 87.5% |
| rs34567890 | 7 | 45123789 | 24 | 19 | 79.2% |

**Action**: Exclude all probes with Shift Rate >70% from downstream analysis

### Tutorial 3: Sample Quality Comparison

**Objective**: Identify which samples have quality issues

**Step 1: Create Sample Summary Pivot**

1. New PivotTable from snp_results.csv
2. Configuration:
   - **Rows**: `sample`
   - **Values**:
     - `genotype` (Count) → Rename "Total_Calls"
     - `shift_score` (Average) → Rename "Mean_Shift"
     - `has_shift` (Sum) → Rename "N_Shifts"

**Step 2: Calculate Call Rate**

1. Add calculated field "NC_Count":
   - Formula: `=COUNTIF(genotype, "NC")`
2. Add calculated field "Call_Rate":
   - Formula: `=(Total_Calls - NC_Count) / Total_Calls * 100`

**Step 3: Add Quality Flags**

In a new column next to pivot table, add formula:

```excel
=IF(AND([@Call_Rate]>95, [@Mean_Shift]<0.15, [@N_Shifts]<500),
   "PASS",
   IF(OR([@Call_Rate]<90, [@Mean_Shift]>0.25, [@N_Shifts]>1000),
      "FAIL",
      "WARNING"))
```

**Step 4: Apply Conditional Formatting**

1. Select QC flag column
2. Home → Conditional Formatting → Highlight Cell Rules → Equal To
3. Format PASS as green, WARNING as yellow, FAIL as red

**Step 5: Create Comparison Chart**

1. Select Call_Rate and Mean_Shift columns
2. Insert → Scatter Plot
3. Add quadrant lines at Call_Rate=95% and Shift=0.15
4. Samples in top-left quadrant are good quality

**Example Result:**

| Sample | Call_Rate | Mean_Shift | N_Shifts | QC_Flag |
|--------|-----------|------------|----------|---------|
| Sample_01 | 98.2% | 0.08 | 145 | ✅ PASS |
| Sample_02 | 95.4% | 0.12 | 892 | ⚠️ WARNING |
| Sample_03 | 87.1% | 0.28 | 2341 | ❌ FAIL |

### Tutorial 4: Advanced Filtering

**Objective**: Create high-quality filtered dataset for statistical analysis

**Step 1: Define Quality Criteria**

Create a "Criteria" sheet with thresholds:

| Criterion | Threshold |
|-----------|-----------|
| Min Call Rate | 95% |
| Max Shift Score | 0.15 |
| Min Confidence | 0.90 |
| Max NC Rate per Probe | 10% |

**Step 2: Mark High-Quality SNPs**

Add a new column "QC_Pass" with formula:

```excel
=AND(
  [@genotype]<>"NC",
  [@shift_score]<=Criteria!$B$2,
  [@genotype_confidence]>=Criteria!$B$3,
  COUNTIF([probe_id], [@probe_id]) * 0.9 <=
    COUNTIFS([probe_id], [@probe_id], [genotype], "<>NC")
)
```

**Step 3: Filter Data**

Method A - Excel 365 (FILTER function):
```excel
=FILTER(A:K, QC_Pass_Column=TRUE)
```

Method B - Traditional Filter:
1. Select all data
2. Data → Filter
3. Click QC_Pass filter dropdown
4. Check only "TRUE"

**Step 4: Calculate Statistics**

Before and after filtering:

|  | Before Filter | After Filter | Change |
|--|---------------|--------------|--------|
| Total SNPs | 17,101,400 | 14,500,000 | -15.2% |
| Call Rate | 96.8% | 98.9% | +2.1% |
| Mean Shift | 0.14 | 0.09 | -35.7% |
| NC Count | 547,500 | 159,500 | -70.9% |

**Step 5: Export for Statistical Software**

1. Copy filtered data
2. Paste to new workbook
3. Save As → CSV (Comma delimited)
4. Name: `snp_results_filtered_hq.csv`
5. Ready for R, Python, PLINK, etc.

### Tutorial 5: Visualization Examples

#### Chart 1: Call Rate by Sample

**Type**: Column Chart with Threshold Line

**Steps**:
1. Create sample summary (see Tutorial 3)
2. Select `sample` and `call_rate` columns
3. Insert → Column Chart
4. Right-click chart → Select Data → Add Series
   - Name: "Threshold"
   - Y values: All cells = 95
5. Change Threshold to line chart (right-click series)
6. Format line as red, dashed

**Result**: Easy visual identification of samples below 95% threshold

#### Chart 2: Beta Value Distribution

**Type**: Histogram with Genotype Zones

**Steps**:
1. Select `beta` column
2. Insert → Histogram
3. Right-click → Format Data Series
4. Bin width: 0.1
5. Add vertical lines at 0.3 and 0.7:
   - Right-click → Add Reference Line
6. Color zones:
   - 0-0.3: Blue (AA region)
   - 0.3-0.7: Green (AB region)
   - 0.7-1.0: Red (BB region)

**Interpretation**: Should see three distinct peaks at ~0, ~0.5, ~1.0

#### Chart 3: Shift Score Heatmap

**Type**: Conditional Formatting Heatmap

**Steps**:
1. Create pivot table:
   - Rows: Samples (top 20 by shift count)
   - Columns: Probes (top 100 by shift rate)
   - Values: Shift Score (Average)
2. Select data area
3. Home → Conditional Formatting → Color Scales
4. Choose Green-Yellow-Red scale

**Result**: Quickly identify sample-probe combinations with high shifts

#### Chart 4: Chromosome Distribution

**Type**: Stacked Bar Chart

**Steps**:
1. Create pivot table:
   - Rows: `chr`
   - Columns: QC Status (Pass/Warning/Fail)
   - Values: Count of probe_id
2. Select pivot table
3. Insert → Stacked Bar Chart
4. Format bars:
   - Pass = Green
   - Warning = Yellow
   - Fail = Red

**Interpretation**: Look for chromosomes with disproportionately high failure rates

---

## 7. INTERPRETING RESULTS

### Scenario 1: Excellent Quality Data

**Observed Metrics:**
```
Call Rate: 98.5%
Shift Rate: 2.3%
Mean Shift Score: 0.08
Batch Effects: PC1 = 22%
HWE Violations: 2.8%
Problematic Probes: 45 (0.6%)
Sample Failures: 0
```

**Interpretation:**

✅ **EXCELLENT QUALITY** - All metrics within optimal ranges

**What this means:**
- High confidence in genotype calls (98.5% call rate)
- Minimal technical artifacts (2.3% shift rate)
- No significant batch effects (PC1 < 30%)
- Genotyping errors rare (HWE violations < 3%)

**Recommended Actions:**

1. ✅ **Proceed with biological analysis**
   - Data quality is sufficient for GWAS, association studies
   - No filtering required beyond standard MAF thresholds

2. ✅ **Export genotypes for downstream tools**
   - PLINK for association testing
   - R for population genetics
   - VCF for variant annotation

3. ✅ **Document quality metrics**
   - Include in publication methods
   - Compare to literature standards

**Next Steps:**
- Population stratification analysis (PCA on genetic data)
- Association testing with phenotype
- Functional annotation of significant SNPs

### Scenario 2: Moderate Quality with Correctable Issues

**Observed Metrics:**
```
Call Rate: 94.2%
Shift Rate: 15.8%
Mean Shift Score: 0.18
Batch Effects: PC1 = 35%
HWE Violations: 7.3%
Problematic Probes: 1,234 (16.7%)
Sample Failures: 1
```

**Interpretation:**

⚠️ **MODERATE QUALITY** - Usable with quality control steps

**Issues Identified:**

1. **Call rate slightly low** (94.2% vs. target 95%+)
   - Likely caused by problematic probes
   - Should improve after probe filtering

2. **Elevated shift rate** (15.8% vs. target <10%)
   - 1,234 probes contributing most shifts
   - Probe quality issue, not sample issue

3. **Moderate batch effects** (PC1 = 35%)
   - Samples from different batches cluster apart
   - Need to account for in analysis

4. **One failed sample**
   - Review and potentially exclude

**Recommended Corrective Actions:**

**Step 1: Filter Problematic Probes**
```
Action: Remove 1,234 flagged probes (16.7% of total)
Expected Improvement:
  - Call Rate: 94.2% → 96.8%
  - Shift Rate: 15.8% → 8.2%
  - HWE Violations: 7.3% → 3.1%
```

**Step 2: Address Batch Effects**

Option A: **Include as Covariate** (Recommended)
```R
# In R statistical model
model <- lm(phenotype ~ genotype + batch + age + sex)
```

Option B: **ComBat Normalization**
```R
library(sva)
corrected_data <- ComBat(
  dat = genotype_matrix,
  batch = batch_labels,
  mod = model_matrix
)
```

**Step 3: Exclude Failed Sample**
```
Sample_03: Call rate 87.1%, Mean shift 0.31
Action: Exclude from analysis
Impact: Minimal (1 of 24 samples = 4.2%)
```

**Step 4: Re-assess Quality**

After corrections:
```
Expected Final Metrics:
  Call Rate: 96.8% ✅
  Shift Rate: 8.2% ✅
  Mean Shift Score: 0.11 ✅
  Working Samples: 23/24 ✅
```

**Conclusion**: Data becomes analysis-ready after QC steps

### Scenario 3: Poor Quality - Major Issues

**Observed Metrics:**
```
Call Rate: 87.3%
Shift Rate: 28.5%
Mean Shift Score: 0.31
Batch Effects: PC1 = 62%
HWE Violations: 18.9%
Problematic Probes: 4,567 (61.7%)
Sample Failures: 5
```

**Interpretation:**

❌ **POOR QUALITY** - Not recommended for biological analysis without remediation

**Critical Problems:**

1. **Unacceptably low call rate** (87.3%)
   - Should be >95%
   - 12.7% of genotypes missing or unreliable

2. **Very high shift rate** (28.5%)
   - Nearly 1 in 3 genotypes questionable
   - Indicates systematic technical problems

3. **Severe batch effects** (PC1 = 62%)
   - Batch dominates biological signal
   - May be confounded with phenotype

4. **Many failed samples** (5 out of 24 = 21%)
   - Significant sample quality issues

**Root Cause Investigation:**

**Check 1: Array Quality**
```
✓ Verify array lot numbers and expiration dates
✓ Check storage conditions (should be <4°C, dark)
✓ Review array manufacturer quality certificates
✓ Check for known issues with this array lot
```

**Check 2: Sample Quality**
```
✓ Review DNA concentrations (should be >50 ng/μL)
✓ Check DNA purity 260/280 ratio (should be 1.7-2.0)
✓ Verify DNA integrity (gel or Bioanalyzer)
✓ Check sample storage conditions
```

**Check 3: Processing Issues**
```
✓ Review hybridization temperature logs
✓ Verify correct wash protocols were followed
✓ Check scanner calibration records
✓ Review technician notes for any anomalies
```

**Check 4: Batch Design**
```
✓ Are cases and controls balanced across batches?
✓ Is phenotype confounded with processing date?
✓ Were any protocol changes made mid-study?
```

**Recommended Actions (Priority Order):**

**Immediate (Before Re-analysis):**

1. **Re-extract DNA** from all 5 failed samples
   - Use fresh tissue/blood if available
   - Increase input amount if concentration low

2. **Verify Array Quality**
   - Do NOT use expired arrays
   - Check storage conditions
   - Consider switching to fresh lot

3. **Review Protocols**
   - Double-check all steps against manufacturer's instructions
   - Verify reagent lot numbers and expirations
   - Check scanner calibration

**Short-term (Re-run Strategy):**

4. **Re-run Failed Samples** with fresh DNA
   - Process as new batch
   - Include QC standards

5. **Process in Balanced Design**
   - Randomize samples across processing days
   - Balance cases/controls in each batch
   - Include technical replicates (5-10%)

**Long-term (Process Improvements):**

6. **Implement Stricter QC**
   - DNA quantification: Use Qubit (more accurate)
   - DNA quality: Run subset on Bioanalyzer
   - Array QC: Scan test arrays before full run

7. **Standard Operating Procedures**
   - Document all processing conditions
   - Log all lot numbers and expiration dates
   - Regular scanner maintenance schedule
   - Train all technicians uniformly

**Decision Tree:**

```
Can you re-run samples?
├─ YES → Re-run with corrective actions above
│         Expected outcome: Normal quality
│
└─ NO → Attempt salvage analysis
        ├─ Filter to high-confidence calls only
        │   - Confidence >0.98
        │   - Shift score <0.10
        │   - Result: ~40% data retained
        │
        ├─ Aggressive batch correction
        │   - ComBat normalization
        │   - Include all available covariates
        │   - May still have residual bias
        │
        └─ Caveat emptor
            - Flag all results as "exploratory"
            - Do NOT use for clinical decisions
            - Require validation in independent cohort
```

### Scenario 4: Biological Signal vs. Technical Artifact

**Case Study: High Shift Rate in Specific Genomic Region**

**Observation:**
```
Overall Shift Rate: 8.2% (acceptable)
Chromosome 7 Shift Rate: 45% (very high!)
All Other Chromosomes: 6-9% (normal)
Pattern: Affects all 24 samples equally
```

**Differential Diagnosis:**

**Hypothesis 1: Copy Number Variant (CNV) Region**

**Evidence to Check:**
```
✓ Review LRR values in this region
  - If LRR > +0.3: Likely duplication
  - If LRR < -0.3: Likely deletion

✓ Check chromosome 7 CNV databases
  - DGV (Database of Genomic Variants)
  - 1000 Genomes CNV calls

✓ Look for common CNVs in this population
```

**If CNV:**
```
Interpretation: ✅ NORMAL BIOLOGICAL VARIATION
Action: No filtering needed
Note: This is real biology, not artifact!
```

**Hypothesis 2: Probe Cross-Hybridization**

**Evidence to Check:**
```
✓ BLAST probe sequences
  - Do they match multiple genomic locations?

✓ Check for repetitive elements
  - LINEs, SINEs, satellite repeats

✓ Review probe design notes in manifest
```

**If Cross-Hybridization:**
```
Interpretation: ❌ TECHNICAL ARTIFACT
Action: Exclude this genomic region from analysis
Justification: Probes not specific to intended target
```

**Hypothesis 3: Population-Specific Allele Frequencies**

**Evidence to Check:**
```
✓ What population/ancestry are your samples?
✓ Check 1000 Genomes allele frequencies
  - Are allele frequencies very different from reference?
  - Example: Allele frequency 0.90 in your samples
            but 0.10 in European reference

✓ Review beta value distribution
  - Do you see three distinct clusters?
  - Just at different positions than expected?
```

**If Population Difference:**
```
Interpretation: ✅ EXPECTED BIOLOGICAL VARIATION
Action: Use population-matched reference panel
Solution:
  - Adjust genotype calling thresholds for this region
  - Or use population-specific allele frequencies
```

**How to Distinguish Between Hypotheses:**

**Step 1: Visual Inspection**
```
Create plot:
  X-axis: Genomic position (chr7)
  Y-axis: Beta value
  Color by: Sample

Look for:
  - Three distinct clusters? → Normal SNPs
  - Scattered values? → Technical issue
  - Systematic shift of all clusters? → Population difference
```

**Step 2: LRR Analysis**
```
Plot LRR values across chromosome 7

Pattern A: LRR consistent around 0
  → SNPs are fine, likely population difference

Pattern B: LRR elevated (+0.3 to +0.8)
  → Copy number gain (duplication)
  → Normal biological variation

Pattern C: LRR decreased (-0.3 to -1.0)
  → Copy number loss (deletion)
  → Normal biological variation

Pattern D: LRR highly variable, noisy
  → Technical problems with probes
```

**Step 3: Database Cross-Reference**
```
Check these databases:

1. dbSNP (https://www.ncbi.nlm.nih.gov/snp/)
   - Allele frequencies by population

2. DGV (http://dgv.tcag.ca/)
   - Known CNV regions

3. 1000 Genomes (https://www.internationalgenome.org/)
   - Population-specific variants

4. UCSC Genome Browser
   - Repetitive elements track
   - Segmental duplications track
```

**Example Resolution:**

```
Findings:
  ✓ Region chr7:142,000,000-145,000,000
  ✓ LRR values: -0.4 to -0.6 (deletion)
  ✓ Database: Known CNV region in DGV
  ✓ Frequency: 15% in European populations

Conclusion: ✅ BIOLOGICAL (CNV region)

Action:
  - Keep SNPs in this region
  - Exclude from SNP-based analysis
  - Consider separate CNV analysis
  - Do NOT treat as technical artifact
```

---

## 8. QUALITY CONTROL METRICS

### Sample-Level QC Metrics

#### 1. Call Rate

**Definition**: Percentage of SNPs with confident genotype determination

**Formula:**
```
Call Rate = (Total SNPs - No Calls) / Total SNPs × 100
```

**Example Calculation:**
```
Total SNPs: 712,629
No Calls (NC): 25,342
Call Rate = (712,629 - 25,342) / 712,629 × 100 = 96.4%
```

**Thresholds:**
| Rating | Range | Interpretation | Action |
|--------|-------|----------------|--------|
| ✅ Excellent | >98% | High quality sample | No action |
| ✅ Good | 95-98% | Acceptable quality | No action |
| ⚠️ Warning | 90-95% | Borderline quality | Review carefully |
| ❌ Poor | <90% | Low quality | Exclude sample |

**Common Causes of Low Call Rate:**
- Insufficient DNA quantity (<250 ng input)
- Degraded DNA (fragmented)
- PCR inhibitors present
- Array processing errors

#### 2. Heterozygosity Rate

**Definition**: Proportion of SNPs that are heterozygous (AB genotype)

**Formula:**
```
Heterozygosity = Count(AB genotypes) / Total successful calls
```

**Expected Values (European ancestry):**
```
Normal range: 0.25 - 0.35
Mean: ~0.30
```

**Interpretation:**

| Observed Het | Interpretation | Possible Cause | Action |
|--------------|----------------|----------------|--------|
| 0.25-0.35 | ✅ Normal | Expected variation | None |
| >0.40 | ⚠️ Too high | Sample contamination | Investigate |
| <0.20 | ⚠️ Too low | Inbreeding or DNA damage | Investigate |

**Example Diagnosis:**

```
Sample_05 Heterozygosity: 0.48 (high)

Check:
1. Is this a mixed/contaminated sample?
   → Review sample collection procedures

2. Population ancestry issue?
   → Compare to population-matched reference

3. Technical artifact?
   → Check for allelic bias in intensities
```

#### 3. Sex Concordance

**Definition**: Does genetic sex match reported sex?

**Method:**

**For Males (XY):**
```
X Chromosome Heterozygosity: <10%
Y Chromosome Call Rate: >90%
```

**For Females (XX):**
```
X Chromosome Heterozygosity: 25-35%
Y Chromosome Call Rate: <5%
```

**Implementation in Excel:**

```excel
=IF(
  AND(X_Het<0.1, Y_CallRate>0.9), "Male",
  IF(
    AND(X_Het>0.25, Y_CallRate<0.05), "Female",
    "Ambiguous"
  )
)
```

**Mismatch Actions:**

| Reported | Genetic | Diagnosis | Action |
|----------|---------|-----------|--------|
| Male | Female | Sample swap | Verify identity |
| Female | Male | Sample swap | Verify identity |
| Male | Ambiguous | XXY (Klinefelter) | Flag for review |
| Female | Ambiguous | X0 (Turner) | Flag for review |

#### 4. Sample Relatedness (if applicable)

**Definition**: Genetic similarity between samples

**Method**: Identity-By-Descent (IBD) calculation

**Expected IBD Values:**

| Relationship | Expected IBD | Tolerance |
|--------------|--------------|-----------|
| Identical twins / Duplicates | 1.0 | 0.95-1.0 |
| Parent-offspring | 0.5 | 0.45-0.55 |
| Full siblings | 0.5 | 0.40-0.60 |
| Half-siblings | 0.25 | 0.20-0.30 |
| First cousins | 0.125 | 0.10-0.15 |
| Unrelated | 0.0 | 0.0-0.05 |

**Red Flags:**

```
Scenario 1: Expected unrelated, IBD = 0.52
  → Possible sample swap
  → Review sample IDs

Scenario 2: Expected parent-child, IBD = 0.23
  → Not biological parent
  → Verify relationships

Scenario 3: Expected unique samples, IBD = 0.98
  → Duplicate/replicate
  → One is redundant
```

### Probe-Level QC Metrics

#### 1. Probe Call Rate

**Definition**: Percentage of samples with confident calls for this probe

**Formula:**
```
Probe Call Rate = (Samples with calls) / Total samples × 100
```

**Example:**
```
Probe: rs123456
Total samples: 24
Successful calls: 23
No calls: 1
Probe Call Rate = 23/24 × 100 = 95.8%
```

**Thresholds:**

| Call Rate | Action | Reason |
|-----------|--------|--------|
| >98% | Keep | Excellent performance |
| 95-98% | Keep | Good performance |
| 90-95% | Review | Borderline |
| <90% | Exclude | Poor performance |

#### 2. Minor Allele Frequency (MAF)

**Definition**: Frequency of the less common allele

**Calculation Example:**
```
Probe: rs789012
Genotypes in 24 samples:
  AA: 12 samples
  AB: 10 samples
  BB: 2 samples

Allele counts:
  A: (12×2) + (10×1) = 34
  B: (2×2) + (10×1) = 14
  Total: 48 alleles

Allele frequencies:
  Freq(A) = 34/48 = 0.708
  Freq(B) = 14/48 = 0.292

MAF = min(0.708, 0.292) = 0.292 or 29.2%
```

**MAF Categories:**

| MAF Range | Category | Prevalence | Statistical Power |
|-----------|----------|------------|-------------------|
| >5% | Common variant | ~95% of SNPs | High power |
| 1-5% | Low frequency | ~4% of SNPs | Moderate power |
| 0.5-1% | Rare | ~1% of SNPs | Low power |
| <0.5% | Very rare | <1% of SNPs | Very low power |

**Usage Guidelines:**

```
For GWAS / Association Studies:
  - Keep MAF >1% (or >5% for stricter analysis)
  - Rare variants need larger sample sizes

For Population Genetics:
  - Keep all variants (even singletons)
  - Rare variants informative for recent events

For Clinical Diagnostics:
  - Keep all variants regardless of MAF
  - Rare pathogenic variants are important
```

#### 3. Hardy-Weinberg Equilibrium (HWE)

**Definition**: Test if genotype frequencies match population expectations

**Calculation:**

Given allele frequencies p (allele A) and q (allele B):

**Expected genotype frequencies:**
```
AA: p²
AB: 2pq
BB: q²
```

**Example:**
```
Observed:
  AA: 12 samples
  AB: 10 samples
  BB: 2 samples
  Total: 24

Calculate allele frequencies:
  p = (24 + 10) / 48 = 0.708
  q = (4 + 10) / 48 = 0.292

Expected counts:
  AA: 24 × (0.708)² = 12.0
  AB: 24 × 2 × 0.708 × 0.292 = 9.9
  BB: 24 × (0.292)² = 2.0

Chi-square test:
  χ² = (12-12.0)²/12.0 + (10-9.9)²/9.9 + (2-2.0)²/2.0
  χ² = 0.001

  p-value = 0.97 (no deviation from HWE)
```

**Interpretation:**

| p-value | Interpretation | Action |
|---------|----------------|--------|
| >0.001 | Consistent with HWE | ✅ Keep SNP |
| 0.0001-0.001 | Minor deviation | ⚠️ Review |
| <0.0001 | Strong deviation | ❌ Exclude or investigate |

**Causes of HWE Violation:**

1. **Genotyping Error** (most common in SNP arrays)
   - Solution: Exclude SNP

2. **Population Stratification**
   - Different ancestries mixed
   - Solution: Stratify analysis

3. **Selection**
   - Disease association
   - Solution: Expected in case-control studies!

4. **Inbreeding**
   - Deficit of heterozygotes
   - Solution: Note in analysis

#### 4. Cluster Separation Score

**Definition**: How well separated are the AA, AB, BB genotype clusters?

**Visual Assessment:**

```
Good Separation:
           BB
            *
            *

      AB
      ***
      ***
      ***

  AA
  ***
  ***
  ***

Bad Separation:
    ** BB
   ***AB
  ***AA
  (clusters overlap)
```

**Quantitative Metric:**

```
Cluster Separation = Minimum distance between cluster centers

Good: >0.3
Borderline: 0.2-0.3
Poor: <0.2
```

**What it means:**
- Good separation → Confident genotype calls
- Poor separation → Many ambiguous calls, high error rate

### Comprehensive QC Thresholds Table

| Metric | Excellent | Good | Warning | Fail | Typical Action |
|--------|-----------|------|---------|------|----------------|
| **Sample Call Rate** | >98% | 95-98% | 90-95% | <90% | Exclude if <90% |
| **Probe Call Rate** | >98% | 95-98% | 90-95% | <90% | Exclude if <95% |
| **Heterozygosity** | 0.28-0.32 | 0.25-0.35 | 0.20-0.40 | Outside | Review outliers |
| **HWE p-value** | >0.01 | >0.001 | >0.0001 | <0.0001 | Exclude if <0.001 |
| **Shift Rate (Sample)** | <5% | 5-10% | 10-20% | >20% | Exclude if >20% |
| **Shift Rate (Probe)** | <10% | 10-30% | 30-50% | >50% | Exclude if >50% |
| **Mean Shift Score** | <0.10 | 0.10-0.15 | 0.15-0.25 | >0.25 | Review if >0.15 |
| **LRR SD** | <0.20 | 0.20-0.25 | 0.25-0.35 | >0.35 | Review if >0.25 |
| **BAF Drift** | <0.05 | 0.05-0.10 | 0.10-0.25 | >0.25 | Review if >0.10 |
| **PC1 Variance** | <25% | 25-35% | 35-50% | >50% | Correct if >35% |

---

**Continued in next message due to length...**

I've created a comprehensive English manual covering all aspects. Would you like me to:

1. Continue with the remaining sections (Troubleshooting, Advanced Analysis)?
2. Create additional examples for specific scenarios?
3. Add more Excel formulas and pivot table instructions?
4. Create visual diagrams for the workflows?

The file is saved as `NOVOSCREEN_COMPLETE_GUIDE_ENGLISH.md` which you can open in Word, convert to PDF, or view as markdown.