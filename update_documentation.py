# -*- coding: utf-8 -*-
"""
Script to update NOVOSCREEN_COMPLETE_GUIDE_ENGLISH.docx
with all calculation methods, formulas, sources, and examples
"""
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import datetime

# Create new document
doc = Document()

# Set document title
title = doc.add_heading('NOVOSCREEN SNP Analysis - Complete Technical Guide', 0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

# Version info
version = doc.add_paragraph()
version.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = version.add_run('Version 2.0 | December 2025')
run.italic = True
version.add_run('\n')
run = version.add_run('14-Step Analysis Pipeline with GenomeStudio-Compatible Methods')
run.italic = True

doc.add_paragraph('_' * 80)

# TABLE OF CONTENTS
doc.add_heading('TABLE OF CONTENTS', level=1)
toc_items = [
    '1. Introduction',
    '2. System Requirements',
    '3. 14-Step Analysis Pipeline Overview',
    '4. Calculation Methods and Formulas',
    '5. Abbreviations and Terminology',
    '6. Quality Control Thresholds',
    '7. Output Files Description',
    '8. Interpretation Guide',
    '9. Scientific Sources',
    '10. Troubleshooting'
]
for item in toc_items:
    doc.add_paragraph(item, style='List Number')

doc.add_paragraph('_' * 80)

# 1. INTRODUCTION
doc.add_heading('1. INTRODUCTION', level=1)

doc.add_heading('What is NovoScreen?', level=2)
intro = doc.add_paragraph()
intro.add_run('NovoScreen is a comprehensive SNP (Single Nucleotide Polymorphism) genotyping analysis pipeline designed as an alternative to Illumina\'s proprietary Genome Studio software. It analyzes Illumina methylation array data (IDAT files) to perform SNP calling, detect allelic shifts, and provide detailed quality control metrics.\n\n')
intro.add_run('The pipeline implements the EXACT same calculation methods as Illumina GenomeStudio, ensuring scientifically accurate and comparable results.')

doc.add_heading('Key Features', level=2)
features = [
    '14-Step Analysis Pipeline: Comprehensive analysis from IDAT to final reports',
    'GenomeStudio-Compatible: Uses identical Illumina formulas for Theta, Call Rate, Shift Detection',
    '7 Control Probe Types: Full Illumina BeadChip quality control',
    'Docker-based: Reproducible, no complex installation required',
    'Web Interface: Browser-based control panel on port 5013'
]
for f in features:
    p = doc.add_paragraph()
    p.add_run('[OK] ').bold = True
    p.add_run(f)

doc.add_paragraph('_' * 80)

# 2. SYSTEM REQUIREMENTS
doc.add_heading('2. SYSTEM REQUIREMENTS', level=1)

doc.add_heading('Hardware Requirements', level=2)
hw_table = doc.add_table(rows=4, cols=3)
hw_table.style = 'Table Grid'
hw_table.rows[0].cells[0].text = 'Component'
hw_table.rows[0].cells[1].text = 'Minimum'
hw_table.rows[0].cells[2].text = 'Recommended'
hw_table.rows[1].cells[0].text = 'RAM'
hw_table.rows[1].cells[1].text = '8 GB'
hw_table.rows[1].cells[2].text = '16 GB'
hw_table.rows[2].cells[0].text = 'CPU Cores'
hw_table.rows[2].cells[1].text = '4'
hw_table.rows[2].cells[2].text = '8'
hw_table.rows[3].cells[0].text = 'Disk Space'
hw_table.rows[3].cells[1].text = '50 GB'
hw_table.rows[3].cells[2].text = '100 GB'

doc.add_heading('Software Requirements', level=2)
doc.add_paragraph('- Docker Desktop (latest version)\n- Web browser (Chrome, Firefox, Edge)\n- Excel or compatible spreadsheet software')

doc.add_paragraph('_' * 80)

# 3. 14-STEP ANALYSIS PIPELINE
doc.add_heading('3. 14-STEP ANALYSIS PIPELINE OVERVIEW', level=1)

doc.add_paragraph('Mode 3 (recommended) runs the complete 14-step pipeline:')

steps_table = doc.add_table(rows=15, cols=3)
steps_table.style = 'Table Grid'
steps_table.rows[0].cells[0].text = 'Step'
steps_table.rows[0].cells[1].text = 'Script'
steps_table.rows[0].cells[2].text = 'Description'

steps = [
    ('1', 'step1_manifest_preprocessor.py', 'Extract SNP metadata from manifest'),
    ('2', 'step2_idat_extractor_lowmem.py', 'Extract Theta values from IDAT files'),
    ('3', 'step3_snp_analyzer_lowmem.py', 'Genotype calling and shift detection'),
    ('4', 'step4_report_generator.py', 'Generate analysis reports'),
    ('5', 'step5_quality_report_lowmem.py', 'SNP quality report (Excel)'),
    ('6', 'step6_pca_analysis.py', 'PCA for sample outlier detection'),
    ('7', 'step7_cnv_analysis.py', 'Copy Number Variation detection'),
    ('8', 'step8_hwe_analysis.py', 'Hardy-Weinberg Equilibrium test'),
    ('9', 'step9_control_probe_qc.py', 'Illumina control probe QC'),
    ('10', 'step10_cluster_plots.py', 'GenomeStudio-style Genoplots'),
    ('11', 'comprehensive_snp_diagnostics.py', 'A/B/C/D error classification'),
    ('12', 'shift_cause_analyzer.py', 'Root cause analysis of shifts'),
    ('13', 'Final Summary', 'Combine all analyses'),
    ('14', 'methylaid_qc_plots.py', 'Interactive MethylAid QC plots'),
]

for i, (step, script, desc) in enumerate(steps, 1):
    steps_table.rows[i].cells[0].text = step
    steps_table.rows[i].cells[1].text = script
    steps_table.rows[i].cells[2].text = desc

doc.add_paragraph('_' * 80)

# 4. CALCULATION METHODS & FORMULAS
doc.add_heading('4. CALCULATION METHODS AND FORMULAS', level=1)

# 4.1 THETA FORMULA
doc.add_heading('4.1 THETA FORMULA (Illumina Official)', level=2)

doc.add_paragraph('Source: Illumina GenomeStudio Technical Note, PMC2572624')

p = doc.add_paragraph()
p.add_run('Formula: ').bold = True
p.add_run('Theta = (2/pi) x arctan(Y/X)')

doc.add_paragraph('Where:\n- X = Red Channel Intensity (A-Allele signal from _Red.idat)\n- Y = Green Channel Intensity (B-Allele signal from _Grn.idat)\n- Theta = Theta value (range 0.0 to 1.0)')

doc.add_heading('Theta Interpretation:', level=3)
theta_table = doc.add_table(rows=4, cols=3)
theta_table.style = 'Table Grid'
theta_table.rows[0].cells[0].text = 'Theta Value'
theta_table.rows[0].cells[1].text = 'Genotype'
theta_table.rows[0].cells[2].text = 'Meaning'
theta_table.rows[1].cells[0].text = '0.0 - 0.3'
theta_table.rows[1].cells[1].text = 'AA'
theta_table.rows[1].cells[2].text = 'Homozygous Reference (only A-allele)'
theta_table.rows[2].cells[0].text = '0.3 - 0.7'
theta_table.rows[2].cells[1].text = 'AB'
theta_table.rows[2].cells[2].text = 'Heterozygous (both alleles)'
theta_table.rows[3].cells[0].text = '0.7 - 1.0'
theta_table.rows[3].cells[1].text = 'BB'
theta_table.rows[3].cells[2].text = 'Homozygous Variant (only B-allele)'

doc.add_heading('Example Calculation:', level=3)
doc.add_paragraph('''Given: Red intensity X = 5000, Green intensity Y = 3000

Step 1: Calculate ratio Y/X = 3000/5000 = 0.6
Step 2: Calculate arctan(0.6) = 0.5404 radians
Step 3: Theta = (2/pi) x 0.5404 = (2/3.1416) x 0.5404 = 0.344

Result: Theta = 0.344 --> Genotype = AB (heterozygous)''')

# 4.2 R FORMULA
doc.add_heading('4.2 R FORMULA (Combined Signal)', level=2)

doc.add_paragraph('Source: Illumina GenomeStudio User Guide')

p = doc.add_paragraph()
p.add_run('Formula: ').bold = True
p.add_run('R = X + Y')

doc.add_paragraph('Where:\n- X = Red Channel Intensity\n- Y = Green Channel Intensity\n- R = Combined signal intensity (higher = stronger signal)')

doc.add_heading('Example:', level=3)
doc.add_paragraph('Given: X = 5000, Y = 3000\nR = 5000 + 3000 = 8000\n\nInterpretation: R > 100 indicates sufficient signal for genotyping')

# 4.3 CALL RATE
doc.add_heading('4.3 CALL RATE CALCULATION', level=2)

doc.add_paragraph('Source: GenomeStudio Genotyping SOP v.1.6 (khp-informatics.github.io)')

p = doc.add_paragraph()
p.add_run('Formula: ').bold = True
p.add_run('Call Rate = (Successfully Genotyped SNPs / Total SNPs) x 100%')

doc.add_paragraph('''Thresholds (per Illumina):
- Call Rate >= 95%: PASS (good quality)
- Call Rate 90-95%: WARNING (review sample)
- Call Rate < 90%: FAIL (exclude sample)''')

doc.add_heading('Example:', level=3)
doc.add_paragraph('''Total SNPs analyzed: 740,000
Successful genotype calls (AA, AB, BB): 710,600
No Calls (NC): 29,400

Call Rate = (710,600 / 740,000) x 100% = 96.0%
Result: PASS (>=95%)''')

# 4.4 SHIFT DETECTION
doc.add_heading('4.4 SHIFT DETECTION (GenomeStudio Method)', level=2)

doc.add_paragraph('Source: GenomeStudio SOP v.1.6, PMC4441213')

doc.add_paragraph('''OFFICIAL GENOMESTUDIO SHIFT CRITERIA:
A SNP is classified as "shifted" when its theta value falls outside the expected range for its genotype:''')

shift_table = doc.add_table(rows=4, cols=3)
shift_table.style = 'Table Grid'
shift_table.rows[0].cells[0].text = 'Genotype'
shift_table.rows[0].cells[1].text = 'Normal Range'
shift_table.rows[0].cells[2].text = 'Shifted Condition'
shift_table.rows[1].cells[0].text = 'AA'
shift_table.rows[1].cells[1].text = 'Theta <= 0.30'
shift_table.rows[1].cells[2].text = 'Theta > 0.30 --> SHIFTED'
shift_table.rows[2].cells[0].text = 'AB'
shift_table.rows[2].cells[1].text = '0.30 <= Theta <= 0.70'
shift_table.rows[2].cells[2].text = 'Theta < 0.30 or Theta > 0.70 --> SHIFTED'
shift_table.rows[3].cells[0].text = 'BB'
shift_table.rows[3].cells[1].text = 'Theta >= 0.70'
shift_table.rows[3].cells[2].text = 'Theta < 0.70 --> SHIFTED'

doc.add_heading('Shift Score Calculation:', level=3)
doc.add_paragraph('''For each genotype, the shift score measures how far the theta value deviates from the threshold:

AA: shift_score = (Theta - 0.30) / (1.0 - 0.30) if Theta > 0.30
AB_low: shift_score = (0.30 - Theta) / 0.30 if Theta < 0.30
AB_high: shift_score = (Theta - 0.70) / (1.0 - 0.70) if Theta > 0.70
BB: shift_score = (0.70 - Theta) / 0.70 if Theta < 0.70''')

doc.add_heading('Example:', level=3)
doc.add_paragraph('''SNP rs12345 called as AA with Theta = 0.38

Since Theta > 0.30 for AA genotype --> SHIFTED
Shift Score = (0.38 - 0.30) / (1.0 - 0.30) = 0.08 / 0.70 = 0.114

Expected Shift Rate: 1-5% for high-quality data''')

# 4.5 HWE
doc.add_heading('4.5 HARDY-WEINBERG EQUILIBRIUM (HWE) TEST', level=2)

doc.add_paragraph('Source: PMC6171493, Illumina GenomeStudio User Guide')

p = doc.add_paragraph()
p.add_run('Chi-Square Formula: ').bold = True
p.add_run('Chi2 = Sum[(Observed - Expected)^2 / Expected]')

doc.add_paragraph('''Allele Frequency Calculation:
- p = (2 x n_AA + n_AB) / (2 x n_total) [frequency of A allele]
- q = 1 - p [frequency of B allele]

Expected Genotype Frequencies (under HWE):
- Expected AA = p^2 x n_total
- Expected AB = 2pq x n_total
- Expected BB = q^2 x n_total

Degrees of Freedom: df = 1''')

doc.add_heading('HWE Thresholds:', level=3)
hwe_table = doc.add_table(rows=4, cols=2)
hwe_table.style = 'Table Grid'
hwe_table.rows[0].cells[0].text = 'p-value'
hwe_table.rows[0].cells[1].text = 'Status'
hwe_table.rows[1].cells[0].text = 'p >= 0.01'
hwe_table.rows[1].cells[1].text = 'PASS'
hwe_table.rows[2].cells[0].text = '0.001 <= p < 0.01'
hwe_table.rows[2].cells[1].text = 'WARNING'
hwe_table.rows[3].cells[0].text = 'p < 0.001'
hwe_table.rows[3].cells[1].text = 'FAIL (HWE violation)'

doc.add_heading('Example:', level=3)
doc.add_paragraph('''Sample of 100 individuals:
Observed: AA=40, AB=35, BB=25

Step 1: Calculate allele frequencies
p = (2x40 + 35) / (2x100) = 115/200 = 0.575
q = 1 - 0.575 = 0.425

Step 2: Calculate expected frequencies
Expected AA = 0.575^2 x 100 = 33.06
Expected AB = 2 x 0.575 x 0.425 x 100 = 48.88
Expected BB = 0.425^2 x 100 = 18.06

Step 3: Calculate Chi-Square
Chi2 = (40-33.06)^2/33.06 + (35-48.88)^2/48.88 + (25-18.06)^2/18.06
Chi2 = 1.46 + 3.94 + 2.66 = 8.06

Step 4: p-value from Chi-Square distribution (df=1)
p = 0.0045 --> WARNING (between 0.001 and 0.01)''')

# 4.6 LRR/CNV
doc.add_heading('4.6 LOG R RATIO (LRR) - CNV Detection', level=2)

doc.add_paragraph('Source: PMC2572624, PMC12259632')

p = doc.add_paragraph()
p.add_run('Formula: ').bold = True
p.add_run('LRR = log2(R_observed / R_expected)')

doc.add_paragraph('Where:\n- R_observed = actual combined signal intensity\n- R_expected = expected signal for normal diploid sample')

lrr_table = doc.add_table(rows=5, cols=3)
lrr_table.style = 'Table Grid'
lrr_table.rows[0].cells[0].text = 'LRR Value'
lrr_table.rows[0].cells[1].text = 'Interpretation'
lrr_table.rows[0].cells[2].text = 'Copy Number'
lrr_table.rows[1].cells[0].text = 'LRR approx 0'
lrr_table.rows[1].cells[1].text = 'Normal'
lrr_table.rows[1].cells[2].text = '2 copies (diploid)'
lrr_table.rows[2].cells[0].text = 'LRR < -0.3'
lrr_table.rows[2].cells[1].text = 'Deletion'
lrr_table.rows[2].cells[2].text = '1 copy (hemizygous)'
lrr_table.rows[3].cells[0].text = 'LRR approx -1'
lrr_table.rows[3].cells[1].text = 'Homozygous Deletion'
lrr_table.rows[3].cells[2].text = '0 copies'
lrr_table.rows[4].cells[0].text = 'LRR > 0.3'
lrr_table.rows[4].cells[1].text = 'Duplication'
lrr_table.rows[4].cells[2].text = '3+ copies'

doc.add_heading('Quality Threshold:', level=3)
doc.add_paragraph('LRR SD (Standard Deviation) > 0.35 indicates poor sample quality')

# 4.7 PCA
doc.add_heading('4.7 PRINCIPAL COMPONENT ANALYSIS (PCA)', level=2)

doc.add_paragraph('Source: PMC6171493, scikit-learn documentation')

doc.add_paragraph('''Purpose: Detect sample outliers and batch effects

Method:
1. Build sample x probe matrix of theta values
2. Standardize data (mean=0, variance=1)
3. Compute principal components
4. Identify outliers (Z-score > 3 on PC1 or PC2)''')

doc.add_heading('Outlier Detection:', level=3)
doc.add_paragraph('''Z-score calculation:
Z = (PC_value - mean(PC_values)) / std(PC_values)

Outlier criterion: |Z| > 3 for PC1 or PC2''')

# 4.8 CONTROL PROBES
doc.add_heading('4.8 ILLUMINA BEADCHIP CONTROL PROBES (7 Types)', level=2)

doc.add_paragraph('Source: Illumina BeadChip Control Reporter User Guide')

doc.add_paragraph('The pipeline analyzes 7 types of internal control probes built into every Illumina BeadChip:')

ctrl_table = doc.add_table(rows=8, cols=3)
ctrl_table.style = 'Table Grid'
ctrl_table.rows[0].cells[0].text = 'Control Type'
ctrl_table.rows[0].cells[1].text = 'Threshold'
ctrl_table.rows[0].cells[2].text = 'Purpose'
ctrl_table.rows[1].cells[0].text = 'STAINING (DNP/Biotin)'
ctrl_table.rows[1].cells[1].text = 'HIGH > 10,000'
ctrl_table.rows[1].cells[2].text = 'Staining efficiency'
ctrl_table.rows[2].cells[0].text = 'HYBRIDIZATION'
ctrl_table.rows[2].cells[1].text = 'HIGH > 5,000'
ctrl_table.rows[2].cells[2].text = 'Target binding'
ctrl_table.rows[3].cells[0].text = 'EXTENSION'
ctrl_table.rows[3].cells[1].text = '> 5,000'
ctrl_table.rows[3].cells[2].text = 'Single-base extension'
ctrl_table.rows[4].cells[0].text = 'TARGET REMOVAL'
ctrl_table.rows[4].cells[1].text = '< 1,000'
ctrl_table.rows[4].cells[2].text = 'Wash efficiency'
ctrl_table.rows[5].cells[0].text = 'SPECIFICITY'
ctrl_table.rows[5].cells[1].text = 'Ratio > 3.0'
ctrl_table.rows[5].cells[2].text = 'Cross-hybridization'
ctrl_table.rows[6].cells[0].text = 'NEGATIVE'
ctrl_table.rows[6].cells[1].text = '< 500'
ctrl_table.rows[6].cells[2].text = 'Background level'
ctrl_table.rows[7].cells[0].text = 'NON-POLYMORPHIC'
ctrl_table.rows[7].cells[1].text = '> 5,000, CV < 20%'
ctrl_table.rows[7].cells[2].text = 'Sample quality'

# 4.9 BAF
doc.add_heading('4.9 B ALLELE FREQUENCY (BAF)', level=2)

doc.add_paragraph('Source: PMC2572624')

p = doc.add_paragraph()
p.add_run('Formula: ').bold = True
p.add_run('BAF = N_B / (N_A + N_B)')

doc.add_paragraph('Where:\n- N_A = Number of A alleles\n- N_B = Number of B alleles\n\nNote: BAF is approximately equal to Theta for normalized data')

doc.add_heading('BAF Interpretation:', level=3)
baf_table = doc.add_table(rows=4, cols=2)
baf_table.style = 'Table Grid'
baf_table.rows[0].cells[0].text = 'BAF Value'
baf_table.rows[0].cells[1].text = 'Interpretation'
baf_table.rows[1].cells[0].text = '0.0'
baf_table.rows[1].cells[1].text = 'Homozygous AA'
baf_table.rows[2].cells[0].text = '0.5'
baf_table.rows[2].cells[1].text = 'Heterozygous AB'
baf_table.rows[3].cells[0].text = '1.0'
baf_table.rows[3].cells[1].text = 'Homozygous BB'

# 4.10 GenCall Score
doc.add_heading('4.10 QUALITY SCORE (GenCall Approximation)', level=2)

doc.add_paragraph('Source: Based on cluster distance calculation')

p = doc.add_paragraph()
p.add_run('Formula: ').bold = True
p.add_run('Quality Score = 1.0 - (min_distance / 0.25)')

doc.add_paragraph('Where:\n- min_distance = minimum distance to cluster center (0.0, 0.5, or 1.0)\n- 0.25 = maximum expected distance (half distance between clusters)\n\nA higher score indicates the value is closer to a cluster center.')

# 4.11 Cluster Separation
doc.add_heading('4.11 CLUSTER SEPARATION SCORE', level=2)

doc.add_paragraph('Source: GenomeStudio SOP v.1.6')

doc.add_paragraph('''Cluster Sep measures the separation between the three genotype clusters (AA, AB, BB) in the theta dimension.

- Score range: 0 to 1
- Higher score = better separation
- Score < 0.35 indicates overlapping clusters (potential shift)

Calculation:
1. Calculate mean theta for each genotype cluster
2. Calculate standard deviation for each cluster
3. Measure distance between cluster centers minus cluster widths
4. Normalize to 0-1 range''')

doc.add_paragraph('_' * 80)

# 5. ABBREVIATIONS
doc.add_heading('5. ABBREVIATIONS AND TERMINOLOGY', level=1)

abbr_table = doc.add_table(rows=35, cols=2)
abbr_table.style = 'Table Grid'
abbreviations = [
    ('AA', 'Homozygous for Reference Allele (both chromosomes have A allele)'),
    ('AB', 'Heterozygous (one A allele, one B allele)'),
    ('BB', 'Homozygous for Variant Allele (both chromosomes have B allele)'),
    ('NC', 'No Call - genotype could not be determined'),
    ('SNP', 'Single Nucleotide Polymorphism - single base pair variation'),
    ('IDAT', 'Intensity Data file - raw Illumina scanner output'),
    ('Grn', 'Green channel (Cy3 fluorescence, B-allele)'),
    ('Red', 'Red channel (Cy5 fluorescence, A-allele)'),
    ('Theta', 'Allele frequency ratio: (2/pi) x arctan(Y/X)'),
    ('R', 'Combined signal intensity (R = X + Y)'),
    ('BAF', 'B Allele Frequency - proportion of B alleles'),
    ('LRR', 'Log R Ratio - log2 ratio for copy number'),
    ('CNV', 'Copy Number Variation - gain or loss of DNA segments'),
    ('LOH', 'Loss of Heterozygosity - loss of one allele'),
    ('HWE', 'Hardy-Weinberg Equilibrium - population genetics test'),
    ('PCA', 'Principal Component Analysis - dimensionality reduction'),
    ('PC1/PC2', 'Principal Component 1/2 - axes of maximum variance'),
    ('Call Rate', 'Percentage of SNPs with successful genotype calls'),
    ('Shift Rate', 'Percentage of SNPs with allelic shifts'),
    ('Shift Score', 'Magnitude of deviation from expected cluster position'),
    ('Cluster Sep', 'Cluster Separation score (0-1, higher = better)'),
    ('GenCall', 'Illumina proprietary confidence score'),
    ('GenTrain', 'Illumina training algorithm score'),
    ('QC', 'Quality Control'),
    ('SD', 'Standard Deviation'),
    ('CV', 'Coefficient of Variation (CV = SD / mean x 100%)'),
    ('Manifest', 'Array design file with probe positions and sequences'),
    ('Probe', 'DNA oligonucleotide that binds to target sequence'),
    ('BeadChip', 'Illumina microarray technology platform'),
    ('Infinium', 'Illumina genotyping/methylation array chemistry'),
    ('Infinium I', 'Two-color single nucleotide extension chemistry'),
    ('Infinium II', 'Single-color two nucleotide extension chemistry'),
    ('MethylAid', 'Quality control visualization tool for methylation arrays'),
    ('Genoplot', 'Cluster plot showing Theta vs R (GenomeStudio style)'),
]

for i, (abbr, meaning) in enumerate(abbreviations):
    abbr_table.rows[i].cells[0].text = abbr
    abbr_table.rows[i].cells[1].text = meaning

doc.add_paragraph('_' * 80)

# 6. QC THRESHOLDS
doc.add_heading('6. QUALITY CONTROL THRESHOLDS', level=1)

doc.add_heading('6.1 Sample-Level QC', level=2)

sample_qc = doc.add_table(rows=5, cols=4)
sample_qc.style = 'Table Grid'
sample_qc.rows[0].cells[0].text = 'Metric'
sample_qc.rows[0].cells[1].text = 'PASS'
sample_qc.rows[0].cells[2].text = 'WARNING'
sample_qc.rows[0].cells[3].text = 'FAIL'
sample_qc.rows[1].cells[0].text = 'Call Rate'
sample_qc.rows[1].cells[1].text = '>= 95%'
sample_qc.rows[1].cells[2].text = '90-95%'
sample_qc.rows[1].cells[3].text = '< 90%'
sample_qc.rows[2].cells[0].text = 'Shift Rate'
sample_qc.rows[2].cells[1].text = '< 5%'
sample_qc.rows[2].cells[2].text = '5-20%'
sample_qc.rows[2].cells[3].text = '> 20%'
sample_qc.rows[3].cells[0].text = 'LRR SD'
sample_qc.rows[3].cells[1].text = '< 0.25'
sample_qc.rows[3].cells[2].text = '0.25-0.35'
sample_qc.rows[3].cells[3].text = '> 0.35'
sample_qc.rows[4].cells[0].text = 'PCA Outlier'
sample_qc.rows[4].cells[1].text = '|Z| < 3'
sample_qc.rows[4].cells[2].text = '-'
sample_qc.rows[4].cells[3].text = '|Z| > 3'

doc.add_heading('6.2 SNP-Level QC', level=2)

snp_qc = doc.add_table(rows=4, cols=3)
snp_qc.style = 'Table Grid'
snp_qc.rows[0].cells[0].text = 'Metric'
snp_qc.rows[0].cells[1].text = 'Good'
snp_qc.rows[0].cells[2].text = 'Exclude'
snp_qc.rows[1].cells[0].text = 'Cluster Separation'
snp_qc.rows[1].cells[1].text = '>= 0.35'
snp_qc.rows[1].cells[2].text = '< 0.35'
snp_qc.rows[2].cells[0].text = 'GenTrain Score'
snp_qc.rows[2].cells[1].text = '>= 0.70'
snp_qc.rows[2].cells[2].text = '< 0.70'
snp_qc.rows[3].cells[0].text = 'HWE p-value'
snp_qc.rows[3].cells[1].text = '>= 0.001'
snp_qc.rows[3].cells[2].text = '< 0.001'

doc.add_paragraph('_' * 80)

# 7. OUTPUT FILES
doc.add_heading('7. OUTPUT FILES DESCRIPTION', level=1)

doc.add_paragraph('''Main Output Directory Structure:

output/
  snp_results.csv           # All SNP genotype calls
  SNP_Quality_Report.xlsx   # Excel quality report
  analysis_report.json      # Summary statistics
  pca/                      # PCA analysis results
  cnv/                      # CNV detection results
  hwe/                      # Hardy-Weinberg test results
  control_probes/           # Control probe QC
  cluster_plots/            # Genoplots (Theta vs R)
  diagnostics/              # Error classification
  shift_cause_analysis/     # Root cause analysis
  qc_plots/                 # MethylAid visualizations''')

doc.add_heading('7.1 snp_results.csv Columns', level=2)

cols_table = doc.add_table(rows=9, cols=2)
cols_table.style = 'Table Grid'
cols = [
    ('sample', 'Sample identifier (ChipID_Position)'),
    ('probe_id', 'SNP probe identifier (rs number)'),
    ('chr', 'Chromosome location'),
    ('position', 'Genomic position (base pairs)'),
    ('beta', 'Theta/Beta value (0.0 to 1.0)'),
    ('genotype', 'Called genotype (AA, AB, BB, NC)'),
    ('shift_score', 'Shift magnitude (0.0 to 1.0)'),
    ('has_shift', '1 if shifted, 0 if normal'),
]

for i, (col, desc) in enumerate(cols):
    cols_table.rows[i].cells[0].text = col
    cols_table.rows[i].cells[1].text = desc

doc.add_paragraph('_' * 80)

# 8. INTERPRETATION
doc.add_heading('8. INTERPRETATION GUIDE', level=1)

doc.add_heading('8.1 Understanding Genotypes in VCF Format', level=2)

vcf_table = doc.add_table(rows=5, cols=3)
vcf_table.style = 'Table Grid'
vcf_table.rows[0].cells[0].text = 'Genotype'
vcf_table.rows[0].cells[1].text = 'VCF Format'
vcf_table.rows[0].cells[2].text = 'Meaning'
vcf_table.rows[1].cells[0].text = 'AA'
vcf_table.rows[1].cells[1].text = '0/0'
vcf_table.rows[1].cells[2].text = 'Homozygous Reference'
vcf_table.rows[2].cells[0].text = 'AB'
vcf_table.rows[2].cells[1].text = '0/1'
vcf_table.rows[2].cells[2].text = 'Heterozygous'
vcf_table.rows[3].cells[0].text = 'BB'
vcf_table.rows[3].cells[1].text = '1/1'
vcf_table.rows[3].cells[2].text = 'Homozygous Variant'
vcf_table.rows[4].cells[0].text = 'NC'
vcf_table.rows[4].cells[1].text = './.'
vcf_table.rows[4].cells[2].text = 'No Call (missing data)'

doc.add_heading('8.2 Error Classification (A/B/C/D)', level=2)

err_table = doc.add_table(rows=5, cols=3)
err_table.style = 'Table Grid'
err_table.rows[0].cells[0].text = 'Type'
err_table.rows[0].cells[1].text = 'Description'
err_table.rows[0].cells[2].text = 'Solution'
err_table.rows[1].cells[0].text = 'A - Global'
err_table.rows[1].cells[1].text = 'Systematic bias across all samples/SNPs'
err_table.rows[1].cells[2].text = 'Re-scan or global normalization'
err_table.rows[2].cells[0].text = 'B - Batch'
err_table.rows[2].cells[1].text = 'Different batches cluster separately'
err_table.rows[2].cells[2].text = 'Include batch as covariate'
err_table.rows[3].cells[0].text = 'C - Locus'
err_table.rows[3].cells[1].text = 'Specific probes consistently problematic'
err_table.rows[3].cells[2].text = 'Filter these probes'
err_table.rows[4].cells[0].text = 'D - Sample'
err_table.rows[4].cells[1].text = 'Individual sample has poor quality'
err_table.rows[4].cells[2].text = 'Re-run or exclude sample'

doc.add_paragraph('_' * 80)

# 9. SCIENTIFIC SOURCES
doc.add_heading('9. SCIENTIFIC SOURCES', level=1)

sources = [
    'PMC2572624 - Illumina Infinium genotyping technology fundamentals',
    'PMC6171493 - Quality control metrics for genotyping arrays',
    'PMC4441213 - Illumina human exome genotyping array clustering and QC',
    'PMC12259632 - Copy number variation detection methods',
    'Illumina GenomeStudio Genotyping Module User Guide',
    'GenomeStudio Genotyping SOP v.1.6 (khp-informatics.github.io/COPILOT)',
    'Illumina BeadChip Control Reporter User Guide',
    'Illumina Technical Note: Infinium Genotyping Data Analysis',
]

for source in sources:
    doc.add_paragraph(source, style='List Bullet')

doc.add_paragraph('_' * 80)

# 10. TROUBLESHOOTING
doc.add_heading('10. TROUBLESHOOTING', level=1)

doc.add_heading('Common Issues:', level=2)

issues = [
    ('Low Call Rate (<90%)', 'Check DNA quality, concentration, and integrity. Consider re-extraction.'),
    ('High Shift Rate (>20%)', 'May indicate batch effects, contamination, or array issues.'),
    ('PCA Outliers', 'Sample may be contaminated, wrong individual, or technical failure.'),
    ('HWE Violations (>10%)', 'Check for genotyping errors, population stratification, or CNVs.'),
    ('Control Probe Failures', 'Review array processing - staining, hybridization, or washing issues.'),
]

for issue, solution in issues:
    p = doc.add_paragraph()
    p.add_run(f'{issue}: ').bold = True
    p.add_run(solution)

doc.add_paragraph('_' * 80)

# Footer
footer = doc.add_paragraph()
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run(f'\nDocument generated: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}\n')
footer.add_run('NovoScreen SNP Analysis Pipeline v2.0')

# Save document
doc.save('NOVOSCREEN_COMPLETE_GUIDE_ENGLISH.docx')
print('SUCCESS: Document saved as NOVOSCREEN_COMPLETE_GUIDE_ENGLISH.docx')
