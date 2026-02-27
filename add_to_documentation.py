# -*- coding: utf-8 -*-
"""
Script to ADD new sections to NOVOSCREEN_COMPLETE_GUIDE_ENGLISH_V2.docx
WITHOUT deleting any existing content
"""
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import datetime

# Open existing document
doc = Document('NOVOSCREEN_COMPLETE_GUIDE_ENGLISH_V2.docx')

# Add separator
doc.add_paragraph('_' * 80)

# ============================================================================
# 14. COMPLETE 14-STEP PIPELINE (NEW)
# ============================================================================
doc.add_heading('14. COMPLETE 14-STEP ANALYSIS PIPELINE', level=2)

doc.add_paragraph('The NovoScreen pipeline now includes 14 comprehensive analysis steps in Mode 3:')

steps_table = doc.add_table(rows=15, cols=3)
steps_table.style = 'Table Grid'
steps_table.rows[0].cells[0].text = 'Step'
steps_table.rows[0].cells[1].text = 'Script'
steps_table.rows[0].cells[2].text = 'Description'

steps = [
    ('1', 'step1_manifest_preprocessor.py', 'Extract SNP metadata from manifest file'),
    ('2', 'step2_idat_extractor_lowmem.py', 'Extract Theta values from IDAT files'),
    ('3', 'step3_snp_analyzer_lowmem.py', 'Genotype calling and shift detection'),
    ('4', 'step4_report_generator.py', 'Generate analysis reports'),
    ('5', 'step5_quality_report_lowmem.py', 'SNP quality report (Excel format)'),
    ('6', 'step6_pca_analysis.py', 'PCA for sample outlier detection'),
    ('7', 'step7_cnv_analysis.py', 'Copy Number Variation detection'),
    ('8', 'step8_hwe_analysis.py', 'Hardy-Weinberg Equilibrium test'),
    ('9', 'step9_control_probe_qc.py', 'Illumina BeadChip control probe QC'),
    ('10', 'step10_cluster_plots.py', 'GenomeStudio-style Genoplots'),
    ('11', 'comprehensive_snp_diagnostics.py', 'A/B/C/D error classification'),
    ('12', 'shift_cause_analyzer.py', 'Root cause analysis of shifts'),
    ('13', 'Final Summary', 'Combine all analyses into summary'),
    ('14', 'methylaid_qc_plots.py', 'Interactive MethylAid QC plots'),
]

for i, (step, script, desc) in enumerate(steps, 1):
    steps_table.rows[i].cells[0].text = step
    steps_table.rows[i].cells[1].text = script
    steps_table.rows[i].cells[2].text = desc

doc.add_paragraph('')

# ============================================================================
# 15. EXACT CALCULATION FORMULAS
# ============================================================================
doc.add_heading('15. EXACT CALCULATION FORMULAS WITH EXAMPLES', level=2)

doc.add_paragraph('All calculations follow the official Illumina GenomeStudio methodology.')

# 15.1 THETA FORMULA
doc.add_heading('15.1 Theta Formula (Illumina Official)', level=3)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('Illumina GenomeStudio Technical Note, PMC2572624\n\n')
p.add_run('Formula: ').bold = True
p.add_run('Theta = (2/pi) x arctan(Y/X)\n\n')
p.add_run('Where:\n')
p.add_run('- X = Red Channel Intensity (A-Allele signal from _Red.idat file)\n')
p.add_run('- Y = Green Channel Intensity (B-Allele signal from _Grn.idat file)\n')
p.add_run('- Theta = Normalized allele frequency (range 0.0 to 1.0)\n')

doc.add_heading('Theta Example Calculation:', level=4)
doc.add_paragraph('''Given: Red intensity X = 5000, Green intensity Y = 3000

Step 1: Calculate ratio Y/X = 3000/5000 = 0.6
Step 2: Calculate arctan(0.6) = 0.5404 radians
Step 3: Theta = (2/3.1416) x 0.5404 = 0.637 x 0.5404 = 0.344

Result: Theta = 0.344
Interpretation: This falls in the AB range (0.3-0.7), so Genotype = AB (heterozygous)''')

theta_table = doc.add_table(rows=4, cols=3)
theta_table.style = 'Table Grid'
theta_table.rows[0].cells[0].text = 'Theta Range'
theta_table.rows[0].cells[1].text = 'Genotype'
theta_table.rows[0].cells[2].text = 'Biological Meaning'
theta_table.rows[1].cells[0].text = '0.0 - 0.30'
theta_table.rows[1].cells[1].text = 'AA'
theta_table.rows[1].cells[2].text = 'Homozygous Reference (only A-allele present)'
theta_table.rows[2].cells[0].text = '0.30 - 0.70'
theta_table.rows[2].cells[1].text = 'AB'
theta_table.rows[2].cells[2].text = 'Heterozygous (both alleles present)'
theta_table.rows[3].cells[0].text = '0.70 - 1.0'
theta_table.rows[3].cells[1].text = 'BB'
theta_table.rows[3].cells[2].text = 'Homozygous Variant (only B-allele present)'

# 15.2 R FORMULA
doc.add_heading('15.2 R Formula (Combined Signal Intensity)', level=3)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('Illumina GenomeStudio User Guide\n\n')
p.add_run('Formula: ').bold = True
p.add_run('R = X + Y\n\n')
p.add_run('Where:\n')
p.add_run('- X = Red Channel Intensity\n')
p.add_run('- Y = Green Channel Intensity\n')
p.add_run('- R = Total combined signal intensity\n\n')
p.add_run('Higher R values indicate stronger, more reliable signals.\n')

doc.add_heading('R Value Example:', level=4)
doc.add_paragraph('''Given: X = 5000, Y = 3000
R = 5000 + 3000 = 8000

Threshold: R > 100 indicates sufficient signal for genotyping
Result: R = 8000 is well above threshold, indicating strong signal quality''')

# 15.3 CALL RATE
doc.add_heading('15.3 Call Rate Calculation', level=3)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('GenomeStudio Genotyping SOP v.1.6 (khp-informatics.github.io/COPILOT)\n\n')
p.add_run('Formula: ').bold = True
p.add_run('Call Rate = (Successfully Genotyped SNPs / Total SNPs) x 100%\n\n')

call_table = doc.add_table(rows=4, cols=2)
call_table.style = 'Table Grid'
call_table.rows[0].cells[0].text = 'Call Rate'
call_table.rows[0].cells[1].text = 'Quality Status'
call_table.rows[1].cells[0].text = '>= 95%'
call_table.rows[1].cells[1].text = 'PASS - Good quality sample'
call_table.rows[2].cells[0].text = '90% - 95%'
call_table.rows[2].cells[1].text = 'WARNING - Review sample'
call_table.rows[3].cells[0].text = '< 90%'
call_table.rows[3].cells[1].text = 'FAIL - Exclude sample'

doc.add_heading('Call Rate Example:', level=4)
doc.add_paragraph('''Total SNPs analyzed: 740,000
Successful genotype calls (AA + AB + BB): 710,600
No Calls (NC): 29,400

Call Rate = (710,600 / 740,000) x 100% = 96.0%
Result: PASS (above 95% threshold)''')

# 15.4 SHIFT DETECTION
doc.add_heading('15.4 Shift Detection (GenomeStudio Method)', level=3)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('GenomeStudio SOP v.1.6, PMC4441213\n\n')
p.add_run('Official GenomeStudio Shift Criteria:\n').bold = True
p.add_run('A SNP is classified as "shifted" when its theta value falls outside the expected range:\n')

shift_table = doc.add_table(rows=4, cols=3)
shift_table.style = 'Table Grid'
shift_table.rows[0].cells[0].text = 'Genotype'
shift_table.rows[0].cells[1].text = 'Normal Range'
shift_table.rows[0].cells[2].text = 'Shifted Condition'
shift_table.rows[1].cells[0].text = 'AA'
shift_table.rows[1].cells[1].text = 'Theta <= 0.30'
shift_table.rows[1].cells[2].text = 'Theta > 0.30 = SHIFTED'
shift_table.rows[2].cells[0].text = 'AB'
shift_table.rows[2].cells[1].text = '0.30 <= Theta <= 0.70'
shift_table.rows[2].cells[2].text = 'Theta < 0.30 OR > 0.70 = SHIFTED'
shift_table.rows[3].cells[0].text = 'BB'
shift_table.rows[3].cells[1].text = 'Theta >= 0.70'
shift_table.rows[3].cells[2].text = 'Theta < 0.70 = SHIFTED'

doc.add_heading('Shift Score Formula:', level=4)
doc.add_paragraph('''The shift score quantifies how far a theta value deviates from the threshold:

For AA genotype (if Theta > 0.30):
  Shift Score = (Theta - 0.30) / (1.0 - 0.30)

For AB genotype shifted low (if Theta < 0.30):
  Shift Score = (0.30 - Theta) / 0.30

For AB genotype shifted high (if Theta > 0.70):
  Shift Score = (Theta - 0.70) / (1.0 - 0.70)

For BB genotype (if Theta < 0.70):
  Shift Score = (0.70 - Theta) / 0.70''')

doc.add_heading('Shift Detection Example:', level=4)
doc.add_paragraph('''SNP rs12345 called as AA genotype with Theta = 0.38

Analysis:
- Expected range for AA: Theta <= 0.30
- Observed: Theta = 0.38
- Since 0.38 > 0.30 --> This SNP is SHIFTED

Shift Score Calculation:
Shift Score = (0.38 - 0.30) / (1.0 - 0.30) = 0.08 / 0.70 = 0.114

Expected Shift Rate: 1-5% for high-quality data''')

# 15.5 HWE
doc.add_heading('15.5 Hardy-Weinberg Equilibrium (HWE) Test', level=3)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('PMC6171493, Illumina GenomeStudio User Guide\n\n')
p.add_run('Chi-Square Formula: ').bold = True
p.add_run('Chi2 = Sum[(Observed - Expected)^2 / Expected]\n\n')

doc.add_paragraph('''Allele Frequency Calculation:
- p = (2 x n_AA + n_AB) / (2 x n_total)  [frequency of A allele]
- q = 1 - p  [frequency of B allele]

Expected Genotype Frequencies (under Hardy-Weinberg Equilibrium):
- Expected AA = p^2 x n_total
- Expected AB = 2pq x n_total
- Expected BB = q^2 x n_total

Degrees of Freedom: df = 1''')

hwe_table = doc.add_table(rows=4, cols=2)
hwe_table.style = 'Table Grid'
hwe_table.rows[0].cells[0].text = 'p-value'
hwe_table.rows[0].cells[1].text = 'HWE Status'
hwe_table.rows[1].cells[0].text = 'p >= 0.01'
hwe_table.rows[1].cells[1].text = 'PASS'
hwe_table.rows[2].cells[0].text = '0.001 <= p < 0.01'
hwe_table.rows[2].cells[1].text = 'WARNING'
hwe_table.rows[3].cells[0].text = 'p < 0.001'
hwe_table.rows[3].cells[1].text = 'FAIL (HWE violation)'

doc.add_heading('HWE Calculation Example:', level=4)
doc.add_paragraph('''Sample of 100 individuals with genotype counts:
Observed: AA = 40, AB = 35, BB = 25

Step 1: Calculate allele frequencies
p = (2 x 40 + 35) / (2 x 100) = (80 + 35) / 200 = 115/200 = 0.575
q = 1 - 0.575 = 0.425

Step 2: Calculate expected genotype frequencies
Expected AA = 0.575^2 x 100 = 0.3306 x 100 = 33.06
Expected AB = 2 x 0.575 x 0.425 x 100 = 0.4888 x 100 = 48.88
Expected BB = 0.425^2 x 100 = 0.1806 x 100 = 18.06

Step 3: Calculate Chi-Square statistic
Chi2 = (40-33.06)^2/33.06 + (35-48.88)^2/48.88 + (25-18.06)^2/18.06
Chi2 = 48.16/33.06 + 192.74/48.88 + 48.16/18.06
Chi2 = 1.46 + 3.94 + 2.67 = 8.07

Step 4: Determine p-value from Chi-Square distribution (df=1)
p-value = 0.0045

Result: WARNING (p-value between 0.001 and 0.01)''')

# 15.6 LRR/CNV
doc.add_heading('15.6 Log R Ratio (LRR) - CNV Detection', level=3)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('PMC2572624, PMC12259632\n\n')
p.add_run('Formula: ').bold = True
p.add_run('LRR = log2(R_observed / R_expected)\n\n')

doc.add_paragraph('''Where:
- R_observed = actual combined signal intensity for the sample
- R_expected = expected signal intensity for a normal diploid sample''')

lrr_table = doc.add_table(rows=5, cols=3)
lrr_table.style = 'Table Grid'
lrr_table.rows[0].cells[0].text = 'LRR Value'
lrr_table.rows[0].cells[1].text = 'Interpretation'
lrr_table.rows[0].cells[2].text = 'Copy Number'
lrr_table.rows[1].cells[0].text = 'LRR ~ 0'
lrr_table.rows[1].cells[1].text = 'Normal'
lrr_table.rows[1].cells[2].text = '2 copies (normal diploid)'
lrr_table.rows[2].cells[0].text = 'LRR < -0.3'
lrr_table.rows[2].cells[1].text = 'Deletion'
lrr_table.rows[2].cells[2].text = '1 copy (hemizygous)'
lrr_table.rows[3].cells[0].text = 'LRR ~ -1'
lrr_table.rows[3].cells[1].text = 'Homozygous Deletion'
lrr_table.rows[3].cells[2].text = '0 copies'
lrr_table.rows[4].cells[0].text = 'LRR > 0.3'
lrr_table.rows[4].cells[1].text = 'Duplication'
lrr_table.rows[4].cells[2].text = '3+ copies'

doc.add_paragraph('\nQuality Threshold: LRR SD (Standard Deviation) > 0.35 indicates poor sample quality')

# 15.7 PCA
doc.add_heading('15.7 Principal Component Analysis (PCA)', level=3)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('PMC6171493, scikit-learn documentation\n\n')
p.add_run('Purpose: ').bold = True
p.add_run('Detect sample outliers and batch effects\n\n')

doc.add_paragraph('''Method:
1. Build sample x probe matrix of theta values
2. Standardize data (mean=0, variance=1)
3. Compute principal components using SVD decomposition
4. Identify outliers based on Z-score calculation

Outlier Detection Formula:
Z-score = (PC_value - mean(PC_values)) / std(PC_values)

Outlier Criterion: |Z| > 3 for PC1 or PC2 indicates potential outlier''')

# 15.8 BAF
doc.add_heading('15.8 B Allele Frequency (BAF)', level=3)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('PMC2572624\n\n')
p.add_run('Formula: ').bold = True
p.add_run('BAF = N_B / (N_A + N_B)\n\n')

doc.add_paragraph('''Where:
- N_A = Number of A alleles
- N_B = Number of B alleles

Note: BAF is approximately equal to Theta for normalized data''')

baf_table = doc.add_table(rows=4, cols=2)
baf_table.style = 'Table Grid'
baf_table.rows[0].cells[0].text = 'BAF Value'
baf_table.rows[0].cells[1].text = 'Interpretation'
baf_table.rows[1].cells[0].text = '0.0'
baf_table.rows[1].cells[1].text = 'Homozygous AA (no B alleles)'
baf_table.rows[2].cells[0].text = '0.5'
baf_table.rows[2].cells[1].text = 'Heterozygous AB (equal A and B)'
baf_table.rows[3].cells[0].text = '1.0'
baf_table.rows[3].cells[1].text = 'Homozygous BB (no A alleles)'

# 15.9 Quality Score
doc.add_heading('15.9 Quality Score (GenCall Approximation)', level=3)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('Based on cluster distance calculation\n\n')
p.add_run('Formula: ').bold = True
p.add_run('Quality Score = 1.0 - (min_distance / 0.25)\n\n')

doc.add_paragraph('''Where:
- min_distance = minimum distance to nearest cluster center (0.0, 0.5, or 1.0)
- 0.25 = maximum expected distance (half distance between clusters)

A higher score indicates the value is closer to a cluster center.
Score range: 0.0 (poor) to 1.0 (excellent)''')

# 15.10 Cluster Separation
doc.add_heading('15.10 Cluster Separation Score', level=3)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('GenomeStudio SOP v.1.6\n\n')

doc.add_paragraph('''Cluster Separation measures the separation between the three genotype clusters
(AA, AB, BB) in the theta dimension.

Score Range: 0 to 1
- Higher score = better cluster separation
- Score < 0.35 = overlapping clusters (potential shift or quality issue)

Calculation Method:
1. Calculate mean theta for each genotype cluster
2. Calculate standard deviation for each cluster
3. Measure distance between cluster centers
4. Subtract overlapping cluster widths
5. Normalize to 0-1 range''')

doc.add_paragraph('_' * 80)

# ============================================================================
# 16. ILLUMINA BEADCHIP CONTROL PROBES
# ============================================================================
doc.add_heading('16. ILLUMINA BEADCHIP CONTROL PROBES (7 Types)', level=2)

p = doc.add_paragraph()
p.add_run('Source: ').bold = True
p.add_run('Illumina BeadChip Control Reporter User Guide\n\n')
p.add_run('Every Illumina BeadChip contains built-in control probes that monitor different aspects of the assay performance. The NovoScreen pipeline (Step 9) analyzes all 7 control probe types:\n')

ctrl_table = doc.add_table(rows=8, cols=4)
ctrl_table.style = 'Table Grid'
ctrl_table.rows[0].cells[0].text = 'Control Type'
ctrl_table.rows[0].cells[1].text = 'Threshold'
ctrl_table.rows[0].cells[2].text = 'Purpose'
ctrl_table.rows[0].cells[3].text = 'Failure Indicates'

controls = [
    ('STAINING', 'DNP/Biotin HIGH > 10,000', 'Tests staining efficiency', 'Staining reagent problem'),
    ('HYBRIDIZATION', 'HIGH > 5,000, MED > 2,000, LOW > 500', 'Tests target binding to probes', 'Hybridization buffer issue'),
    ('EXTENSION', '> 5,000', 'Tests single-base extension', 'Extension reagent problem'),
    ('TARGET REMOVAL', '< 1,000 (low is good)', 'Tests wash efficiency', 'Wash buffer contaminated'),
    ('SPECIFICITY', 'Ratio > 3.0', 'Tests cross-hybridization', 'Non-specific binding'),
    ('NEGATIVE', '< 500 (low is good)', 'Background signal level', 'High background noise'),
    ('NON-POLYMORPHIC', '> 5,000, CV < 20%', 'DNA quality indicator', 'Poor DNA quality'),
]

for i, (ctrl, thresh, purpose, failure) in enumerate(controls, 1):
    ctrl_table.rows[i].cells[0].text = ctrl
    ctrl_table.rows[i].cells[1].text = thresh
    ctrl_table.rows[i].cells[2].text = purpose
    ctrl_table.rows[i].cells[3].text = failure

doc.add_heading('Control Probe Interpretation Guide:', level=3)

doc.add_paragraph('''1. STAINING Controls (DNP and Biotin):
   - Tests if the staining step worked correctly
   - DNP (Red channel) and Biotin (Green channel) should both show HIGH signal (>10,000)
   - Background should be LOW (<1,000)
   - If failed: Check staining reagents, incubation time, temperature

2. HYBRIDIZATION Controls (High, Medium, Low):
   - Tests target DNA binding at different stringencies
   - High targets should show >5,000 signal
   - Medium targets should show >2,000 signal
   - Low targets should show >500 signal
   - If failed: Check hybridization temperature, time, buffer composition

3. EXTENSION Controls:
   - Tests single-nucleotide extension chemistry
   - All extension probes should show >5,000 signal
   - If failed: Check extension reagents (nucleotides, polymerase)

4. TARGET REMOVAL Controls:
   - Tests wash step efficiency (should remove unhybridized targets)
   - Signal should be LOW (<1,000) - high signal indicates poor washing
   - If failed: Check wash buffers, wash times

5. SPECIFICITY Controls:
   - Tests for cross-hybridization (mismatch vs perfect match)
   - Ratio of perfect match / mismatch should be >3.0
   - If failed: Indicates non-specific binding, possible contamination

6. NEGATIVE Controls:
   - Measures background noise level
   - Should be LOW (<500)
   - If failed: High background indicates contamination or imaging issues

7. NON-POLYMORPHIC Controls:
   - Tests overall DNA sample quality
   - Should show HIGH signal (>5,000) with LOW variation (CV <20%)
   - If failed: DNA quality is poor, may need re-extraction''')

doc.add_paragraph('_' * 80)

# ============================================================================
# 17. COMPLETE ABBREVIATIONS LIST
# ============================================================================
doc.add_heading('17. COMPLETE ABBREVIATIONS AND TERMINOLOGY LIST', level=2)

doc.add_paragraph('This comprehensive list includes all abbreviations used in the NovoScreen pipeline:')

abbr_table = doc.add_table(rows=41, cols=2)
abbr_table.style = 'Table Grid'
abbr_table.rows[0].cells[0].text = 'Abbreviation'
abbr_table.rows[0].cells[1].text = 'Full Meaning and Explanation'

abbreviations = [
    ('AA', 'Homozygous Reference - Both chromosomes carry the A (reference) allele'),
    ('AB', 'Heterozygous - One chromosome has A allele, other has B allele'),
    ('BB', 'Homozygous Variant - Both chromosomes carry the B (variant) allele'),
    ('NC', 'No Call - Genotype could not be confidently determined'),
    ('SNP', 'Single Nucleotide Polymorphism - Single base pair genetic variation'),
    ('IDAT', 'Intensity Data - Raw binary file format from Illumina scanner'),
    ('Grn', 'Green Channel - Cy3 fluorescence signal (B-allele)'),
    ('Red', 'Red Channel - Cy5 fluorescence signal (A-allele)'),
    ('Theta', 'Normalized allele frequency ratio: (2/pi) x arctan(Y/X)'),
    ('R', 'Combined signal intensity: R = X + Y'),
    ('BAF', 'B Allele Frequency - Proportion of B alleles at a locus'),
    ('LRR', 'Log R Ratio - log2(observed/expected) for copy number'),
    ('CNV', 'Copy Number Variation - Gain or loss of DNA segments'),
    ('LOH', 'Loss of Heterozygosity - Loss of one allele in a region'),
    ('HWE', 'Hardy-Weinberg Equilibrium - Population genetics test'),
    ('PCA', 'Principal Component Analysis - Dimensionality reduction method'),
    ('PC1', 'Principal Component 1 - Axis of maximum variance'),
    ('PC2', 'Principal Component 2 - Axis of second-most variance'),
    ('Call Rate', 'Percentage of SNPs with successful genotype calls'),
    ('Shift Rate', 'Percentage of SNPs with theta values outside expected range'),
    ('Shift Score', 'Magnitude of deviation from expected cluster position (0-1)'),
    ('Cluster Sep', 'Cluster Separation - Measure of genotype cluster distinctness'),
    ('GenCall', 'Illumina proprietary genotype confidence score'),
    ('GenTrain', 'Illumina cluster training algorithm score'),
    ('QC', 'Quality Control'),
    ('SD', 'Standard Deviation - Measure of data variability'),
    ('CV', 'Coefficient of Variation - SD/mean x 100%'),
    ('Manifest', 'Array design file with probe positions and sequences'),
    ('Probe', 'DNA oligonucleotide that binds to specific target sequence'),
    ('BeadChip', 'Illumina silica bead-based microarray platform'),
    ('Infinium', 'Illumina genotyping and methylation array chemistry'),
    ('Infinium I', 'Two-color chemistry with allele-specific extension'),
    ('Infinium II', 'Single-color chemistry with dual-nucleotide extension'),
    ('MethylAid', 'QC visualization tool for methylation/genotyping arrays'),
    ('Genoplot', 'Scatter plot of Theta vs R showing genotype clusters'),
    ('DNP', 'Dinitrophenyl - Hapten used in staining controls'),
    ('Biotin', 'Vitamin used as label in staining controls'),
    ('Cy3', 'Cyanine 3 - Green fluorescent dye'),
    ('Cy5', 'Cyanine 5 - Red fluorescent dye'),
    ('VCF', 'Variant Call Format - Standard genotype file format'),
]

for i, (abbr, meaning) in enumerate(abbreviations, 1):
    if i < len(abbr_table.rows):
        abbr_table.rows[i].cells[0].text = abbr
        abbr_table.rows[i].cells[1].text = meaning

doc.add_paragraph('_' * 80)

# ============================================================================
# 18. SCIENTIFIC SOURCES AND REFERENCES
# ============================================================================
doc.add_heading('18. SCIENTIFIC SOURCES AND REFERENCES', level=2)

doc.add_paragraph('All calculation methods are based on peer-reviewed publications and official Illumina documentation:')

doc.add_heading('Primary Scientific Publications:', level=3)
sources = [
    'PMC2572624 - "SNP genotyping using the Illumina Infinium assay" - Foundational paper on Illumina genotyping technology',
    'PMC6171493 - "Quality control measures for genotyping array data" - Comprehensive QC metrics and thresholds',
    'PMC4441213 - "Clustering and quality control for Illumina exome arrays" - Cluster analysis methods',
    'PMC12259632 - "Copy number variation detection from SNP arrays" - LRR and CNV detection methods',
]

for s in sources:
    doc.add_paragraph(s, style='List Bullet')

doc.add_heading('Official Illumina Documentation:', level=3)
illumina_docs = [
    'Illumina GenomeStudio Genotyping Module User Guide - Official software documentation',
    'GenomeStudio Genotyping SOP v.1.6 (khp-informatics.github.io/COPILOT) - Standard operating procedures',
    'Illumina BeadChip Control Reporter User Guide - Control probe interpretation',
    'Illumina Technical Note: Infinium Genotyping Data Analysis - Technical specifications',
    'Illumina Infinium Assay Lab Protocol - Wet lab procedures',
]

for d in illumina_docs:
    doc.add_paragraph(d, style='List Bullet')

doc.add_paragraph('_' * 80)

# Footer with update date
footer = doc.add_paragraph()
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('\n')
footer.add_run(f'Document updated: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}\n').italic = True
footer.add_run('NovoScreen SNP Analysis Pipeline v2.0 - 14-Step Analysis\n').italic = True
footer.add_run('Sections 14-18 added with detailed calculation methods and examples').italic = True

# Save document
doc.save('NOVOSCREEN_COMPLETE_GUIDE_ENGLISH_V2.docx')
print('SUCCESS: Document updated - 5 new sections added (14-18)')
print('  - Section 14: Complete 14-Step Pipeline')
print('  - Section 15: Exact Calculation Formulas with Examples')
print('  - Section 16: Illumina BeadChip Control Probes (7 Types)')
print('  - Section 17: Complete Abbreviations List (40 terms)')
print('  - Section 18: Scientific Sources and References')
