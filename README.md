# NovoScreen - Chip Diagnostic Pipeline

A comprehensive 25-step bioinformatics pipeline for analyzing Illumina genotyping array IDAT files. Serves as an open alternative to Illumina's proprietary Genome Studio software, with extended diagnostic capabilities for SNP genotyping, allelic shift detection, reagent quality assessment, and DNA quality control.

## Supported Arrays

| Array | Probes | Control Probes |
|-------|--------|----------------|
| Global Screening Array (GSA-24v3) | ~654,000 | 23 |
| EPIC v1 | ~866,000 | 635 |
| EPIC v2 | ~937,000 | 635 |
| 450K | ~485,000 | - |

Array type is automatically detected from IDAT files or manifest.

## Quick Start

### Option A: Docker (Recommended)

```bash
# 1. Build the container (~10-15 min first time)
docker build -t genome-studio-complete .

# 2. Run analysis (Windows)
START_ANALYSIS_MODE3.bat

# 3. Or run directly
docker run -it --rm \
  -e NOVO_API_KEY=NovoScreen2024! \
  -v "/path/to/idats:/data/idats" \
  -v "/path/to/output:/data/output" \
  -v "/path/to/manifest:/data/manifest" \
  -v "/path/to/temp:/data/temp" \
  genome-studio-complete
```

### Option B: Local Python

```bash
# Install dependencies
pip install -r requirements.txt
pip install git+https://github.com/Illumina/BeadArrayFiles.git
pip install --force-reinstall numpy==1.24.3 pandas==2.0.3

# Run full 25-step pipeline
python run_analysis_with_diagnostics.py --mode 3 --api-key NovoScreen2024!
```

### Option C: Web Interface

```bash
# Start the Flask web UI
python webapp.py
# Or on Windows:
START_WEBAPP.bat
```

Access at **http://localhost:5013** (Login: `novogenia` / `Novo?1415!`)

## Pipeline Overview

The pipeline runs up to 25 analysis steps depending on the selected mode:

| Mode | Steps | Description |
|------|-------|-------------|
| `--mode 1` | 5 | Standard SNP calling only |
| `--mode 2` | 6 | + Basic shift analysis |
| `--mode 3` | 25 | Full diagnostics (recommended) |

### 25-Step Pipeline (Mode 3)

```
Step  1    Manifest Preprocessing          Parse manifest CSV/BPM into SNP lookup
Step  2    IDAT Beta Extraction            Extract beta/theta/R values from IDAT pairs
Step  3    SNP Genotype Calling            Assign AA/AB/BB genotypes, detect shifts
Step  4    Report Generation               JSON/stats summary report
Step  5    Quality Report                  Excel report of problematic SNPs
Step  6    PCA Analysis                    Batch effect and outlier detection
Step  7    CNV Analysis                    Copy number variation via Log R Ratio
Step  8    HWE Analysis                    Hardy-Weinberg equilibrium tests
Step  9    Control Probe QC                Illumina control probe quality check
Step 10    Cluster Plots                   Aggregated Theta vs R cluster plots
Step 11    SNP Diagnostics                 A/B/C/D error classification
Step 12    Shift Root Cause                Technical vs biological shift analysis
Step 13    Control Probe Root Cause        Control probe correlation with shifts
Step 14    Internal Control Extraction     Illumina factory control analysis
Step 15    Comprehensive Summary           Aggregated analysis metadata (JSON)
Step 16    MethylAid QC Plots              QC visualizations (7 plot types)
Step 17    Comprehensive Dashboard         Main interactive HTML dashboard
Step 18    NaOH Quality Detection          Bisulfite conversion quality
Step 19    NaOH Dashboard                  NaOH quality HTML dashboard
Step 20    Reagent Quality Analysis        16 Illumina reagent assessment
Step 21    Chip Selector Dashboard         Multi-chip navigation overview
Step 22    Per-SNP Cluster Plots           GenomeStudio-style per-SNP plots
Step 23    Hidden Controls Extraction      Undocumented probe extraction
Step 24    Advanced Reagent Detection      Pipetting error detection
Step 25    Pre-Hybridization QC            DNA quality & purification issues
```

## Output

After analysis, the output directory contains:

| File / Directory | Description |
|------------------|-------------|
| `snp_results.csv` | Main genotype calls with beta values |
| `comprehensive_dashboard.html` | Interactive overview dashboard |
| `chip_selector_dashboard.html` | Multi-chip navigation |
| `reagent_quality_dashboard.html` | Reagent quality overview |
| `naoh_quality_dashboard.html` | NaOH quality dashboard |
| `SNP_Quality_Report.xlsx` | Excel report of problematic SNPs |
| `pca_analysis/` | PCA plots and outlier data |
| `cnv_analysis/` | Copy number variation results |
| `hwe_analysis/` | Hardy-Weinberg equilibrium tests |
| `diagnostics/` | A/B/C/D error classification |
| `reagent_quality/` | 16-reagent quality analysis |
| `pre_hybridization_qc/` | DNA quality assessment |

## Input Data Format

IDAT files must be organized as paired Red/Green files:

```
input_directory/
  ├── 208491470155_R01C01_Red.idat
  ├── 208491470155_R01C01_Grn.idat
  ├── 208491470155_R02C01_Red.idat
  ├── 208491470155_R02C01_Grn.idat
  └── ...
```

Each Illumina chip has 24 samples (12 rows x 2 columns: R01C01 to R12C02).

## System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| RAM | 8 GB | 16 GB |
| Storage | 20 GB free | 50 GB+ |
| CPU | Quad-core | 6-8 cores |
| OS | Windows 10, Linux, macOS | Windows 11 |
| Docker | Docker Desktop (latest) | - |
| Python | 3.8+ (local mode) | 3.11 |

## Architecture

```
run_analysis_with_diagnostics.py     Main 25-step orchestrator
webapp.py                            Flask web interface (port 5013)
array_type_detector.py               Auto-detect GSA/EPIC/450K arrays
chip_detector.py                     Multi-chip batch detection
epic_control_definitions.json        Control probe definitions (EPIC + GSA)

step1_manifest_preprocessor.py       Steps are named by creation order,
step2_idat_extractor_lowmem.py       NOT execution order. The orchestrator
step3_snp_analyzer_lowmem.py         defines the actual pipeline sequence.
...
```

**Key design decisions:**
- **No-abort policy**: Pipeline always continues on errors, generating partial results
- **Dual IDAT parser**: mepylome (preferred) with methylprep fallback
- **Array auto-detection**: 4 methods (filename, header, probe count, IDAT signature)
- **Automatic manifest selection**: Based on detected array type

## Multi-Chip Processing

For analyzing multiple chips at once:

```bash
# Windows
START_ALL_CHIPS_ANALYSIS.bat
# Always use SEQUENTIAL mode (default) - parallel mode causes OOM crashes
```

## Web Interface Features

- File browser with Windows path conversion
- Live analysis monitoring with real-time logs
- Progress tracking for all 25 pipeline steps
- Docker container management
- Multi-chip detection and batch processing
- Sample QC status dashboard
- Direct links to generated HTML dashboards
- Automatic port management (5013, fallback to 5014-5017)

## Configuration

| Setting | Value | Location |
|---------|-------|----------|
| API Key | `NovoScreen2024!` | `--api-key` flag or `NOVO_API_KEY` env var |
| Web Login | `novogenia` / `Novo?1415!` | `webapp.py:39-40` |
| Web Port | 5013 | `webapp.py` |
| Docker Image | `genome-studio-complete` | `Dockerfile` |

## Tech Stack

- **Python 3.11** - numpy, pandas, scipy, scikit-learn, plotly, matplotlib
- **Docker** - Containerized reproducible environment
- **Flask** - Web interface
- **mepylome / methylprep** - IDAT file parsing
- **Plotly** - Interactive HTML dashboards

## Documentation

| File | Description |
|------|-------------|
| [NOVOSCREEN_COMPLETE_GUIDE_ENGLISH.md](NOVOSCREEN_COMPLETE_GUIDE_ENGLISH.md) | Full user guide (English) |
| [ANLEITUNG_NOVOSCREEN.md](ANLEITUNG_NOVOSCREEN.md) | Benutzeranleitung (Deutsch) |
| [WEBAPP_INFO.md](WEBAPP_INFO.md) | Web interface details |
| [CLAUDE.md](CLAUDE.md) | Technical reference for AI-assisted development |

## License

Proprietary - Novogenia GmbH
