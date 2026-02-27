# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Dockerized bioinformatics pipeline for analyzing Illumina methylation array IDAT files (EPIC, GSA, 450K) to perform SNP genotyping, detect allelic shifts, and export results in VCF format. Alternative to Illumina's proprietary Genome Studio software.

**Tech Stack:** Python 3.11, Docker, Flask web UI, mepylome/methylprep

**Supported Arrays:** GSA-24v3 (~654k probes, 23 controls), EPIC v1/v2 (~866k/937k probes, 635 controls), 450K (~485k probes). Array type auto-detected from IDAT files or manifest.

## Quick Start

```bash
# Build container (first time, ~10-15 min)
docker build -t genome-studio-complete .

# Run full 25-step analysis (recommended)
START_ANALYSIS_MODE3.bat

# Launch web interface (http://localhost:5013)
START_WEBAPP.bat

# Run locally without Docker
python run_analysis_with_diagnostics.py --mode 3 --api-key NovoScreen2024!

# Debug a specific step
python step3_snp_analyzer_lowmem.py --help
```

**Authentication:** API Key: `NovoScreen2024!` (SHA256 hash in `run_analysis_with_diagnostics.py:40`) | Web UI: `novogenia` / `Novo?1415!` (in `webapp.py:39-40`)

## Architecture

### Pipeline Data Flow

```
IDAT Files (Red/Grn pairs) + Manifest CSV
          |
[Step 1-3]   Core SNP Calling -> snp_results.csv
[Step 4-10]  Advanced QC (PCA, CNV, HWE, Control Probes)
[Step 11-14] Diagnostics & Root Cause Analysis
[Step 15-22] Interactive Dashboards & Visualizations
[Step 23-25] Advanced Reagent & Pre-Hybridization QC
```

### Key Architectural Decisions

**Step file numbers != execution order.** File names like `step11_*.py` reflect creation order. The orchestrator `run_analysis_with_diagnostics.py` defines the actual execution sequence. Example: `step11_control_probe_root_cause.py` runs as pipeline step 13.

**No-abort policy.** `run_step()` in the orchestrator always returns success. Every step logs warnings but never calls `sys.exit()`. Pipeline always generates partial results even with corrupt/missing data.

**Dual IDAT parser.** mepylome (preferred, lower memory) with methylprep fallback. Both install numpy 2.x which breaks pandas 2.0.3, so the Dockerfile force-reinstalls pinned versions after their installation.

**Webapp local mode.** `webapp.py` has `USE_LOCAL_MODE = True` by default - the web UI runs Python analysis directly, NOT via Docker containers. This is the current default behavior when using `START_WEBAPP.bat`.

### Pipeline Steps (Mode 3 = 25 Steps)

| Steps | Purpose | Key Scripts |
|-------|---------|-------------|
| 1-5 | Core SNP calling | `step1_manifest_preprocessor.py` -> `step2_idat_extractor_lowmem.py` -> `step3_snp_analyzer_lowmem.py` -> `step4_report_generator.py` -> `step5_quality_report_lowmem.py` |
| 6-10 | Advanced QC | `step6_pca_analysis.py`, `step7_cnv_analysis.py`, `step8_hwe_analysis.py`, `step9_control_probe_qc.py`, `step10_cluster_plots.py` |
| 11-14 | Diagnostics | `comprehensive_snp_diagnostics.py` (11), `shift_cause_analyzer.py` (12), `step11_control_probe_root_cause.py` (13), `step12_internal_control_extractor.py` (14) |
| 15-22 | Visualization | `methylaid_qc_plots.py` (16), `step13_comprehensive_dashboard.py` (17), `naoh_quality_detector_improved.py` (18), `step14_naoh_dashboard.py` (19), `step15_reagent_quality_analyzer.py` (20), `step16_chip_selector_dashboard.py` (21), `step17_per_snp_cluster_plots.py` (22) |
| 23-25 | Advanced analysis | `gsa_hidden_controls_extractor.py` (23), `step18_advanced_reagent_detection.py` (24), `step25_pre_hybridization_qc.py` (25) |

Pipeline modes: `--mode 1` (5 steps, SNP only), `--mode 2` (6 steps, + shift analysis), `--mode 3` (25 steps, full diagnostics, DEFAULT).

### Container Mount Points

| Mount | Purpose |
|-------|---------|
| `/data/idats` | Input IDAT files (read) |
| `/data/output` | Analysis results (write) |
| `/data/manifest` | Custom manifest CSV files (read) |
| `/data/temp` | Intermediate files (read/write) |
| `/data/illumina_manifest` | Official Illumina manifests (read) |

### Core SNP Calling Logic

```python
# Beta value thresholds (Illumina standard)
AA = beta < 0.3    # Genotype 0/0
AB = 0.3 <= beta <= 0.7  # Genotype 0/1
BB = beta > 0.7    # Genotype 1/1

# Theta/Beta calculation
theta = (2/pi) * arctan(Y/X)  # Y=Green (B-allele), X=Red (A-allele)
R = X + Y                      # Total intensity

# Shift detection: distance from expected (0, 0.5, 1.0), threshold=0.15
```

## Critical Implementation Details

### Two GSA Manifests

| Manifest | Probes | "Hidden" probes |
|----------|--------|-----------------|
| Standard Illumina `GSA-24v3-0_A1.csv` | 654,050 | ~55,950 (~7.9%) undocumented |
| NovoScreen Custom `NovoScreen01_20032937X376089_A2.csv` | 712,638 | ~0 (nearly all documented) |

Physical IDAT files contain ~710k probes. Pipeline default: NovoScreen manifest. Step 23 behavior (hidden controls extraction) depends entirely on which manifest is used.

### IDAT Address Matching (step2_idat_extractor_lowmem.py)

Five strategies tried in order: direct integer lookup, string conversion, hex string (8 digits), hex without leading zeros, reverse hex-to-integer. This logic is fragile - do not modify without thorough testing.

### Manifest Auto-Detection Priority

1. Explicit `--manifest-path` argument
2. Auto-detect array type from IDAT files (`array_type_detector.py` with 4 methods: filename pattern 95%, header metadata 90%, IDAT signature 85%, probe count 70%)
3. Array-specific manifest selection (GSA -> GSA CSV, EPIC v2 -> EPIC v2 CSV, etc.)
4. Fallback: largest CSV in `/data/manifest/`

Detection result saved to `/data/temp/array_type_info.json` for use by all downstream steps.

### Control Probes

Defined in `epic_control_definitions.json`: 635 EPIC controls + 23 GSA controls across 17 categories (Staining, Extension, Hybridization, Target Removal, Non-Polymorphic, Stringency, Bisulfite Conversion, Specificity).

`step12_internal_control_extractor.py` loads `array_type_info.json` and selects array-specific controls. Falls back to all controls if array type unknown.

### Error Classification (Step 11)

A/B/C/D taxonomy in `comprehensive_snp_diagnostics.py`:
- **A (Global)**: Scanner, dye bias, normalization
- **B (Batch)**: Reagents, temperature, lab conditions
- **C (Locus)**: Probe design, CNV, paralogous sequences
- **D (Sample)**: DNA quality, WGA artifacts

### JSON Serialization

Numpy/pandas types break `json.dumps()`. Use `NumpyEncoder` class from `step12_internal_control_extractor.py:840` or `_clean_for_json()` helpers.

### Version Pins (DO NOT CHANGE)

```
numpy==1.24.3, pandas==2.0.3, scipy==1.11.1, matplotlib<3.8
```

mepylome/methylprep force numpy 2.x upgrades. Dockerfile uses `--force-reinstall` to restore these pins. Changing these versions will break the pipeline.

## Web Application

Port 5013 with automatic cleanup of old processes and fallback to ports 5014-5017. Features: file browser, live analysis monitoring, progress tracking, Docker container management, multi-chip detection, sample QC dashboard, links to HTML dashboards.

**Path handling:** Windows paths convert to Docker format via `convert_windows_path_to_docker()` in `webapp.py:156` (`D:\folder\...` -> `/d/folder/...`).

**Excel upload:** Accepts `chip_bennenung.xlsx` format (Novogenia-specific layout: chip serials in columns 1,4,7,10 of row 1, sample data starts at row 4) for sample name mapping.

## Commands Reference

### Docker

```bash
docker build -t genome-studio-complete .
docker build --no-cache -t genome-studio-complete .  # Force rebuild

# Run container directly
docker run -it --rm -e NOVO_API_KEY=NovoScreen2024! \
  -v "$PWD/208491470155:/data/idats" \
  -v "$PWD/output_idat:/data/output" \
  -v "$PWD/ManifestFile:/data/manifest" \
  -v "$PWD/temp:/data/temp" \
  -v "$PWD/manifests:/data/illumina_manifest" \
  genome-studio-complete
```

### Pipeline Flags

```
--mode 1|2|3              # 5/6/25-step mode (default: 3)
--use-illumina-manifest   # Use official Illumina manifest
--aggregated-output       # One row per SNP instead of per sample
--manifest-path PATH      # Explicit manifest path
--api-key KEY             # API key (or NOVO_API_KEY env var)
```

### Individual Step Debugging

```bash
python step1_manifest_preprocessor.py --manifest /data/manifest/your.csv --output /data/temp/snp_lookup.json
python step2_idat_extractor_lowmem.py --idat-dir /data/idats --snp-lookup /data/temp/snp_lookup.json --output /data/temp/beta_values.json
python step3_snp_analyzer_lowmem.py --betas /data/temp/beta_values.json --snp-lookup /data/temp/snp_lookup.json --output /data/output/snp_results.csv
python array_type_detector.py /path/to/manifest_or_idat_dir
```

### Local Python Dependencies

```bash
pip install numpy==1.24.3 pandas==2.0.3 scipy==1.11.1
pip install mepylome methylprep scikit-learn plotly openpyxl
pip install "matplotlib<3.8"
```

## Multi-Chip Processing

**ALWAYS use SEQUENTIAL mode** (Option 3, now the default) for `START_ALL_CHIPS_ANALYSIS.bat`. Parallel mode causes OOM crashes unless Docker has 16+ GB RAM. `chip_detector.py` has a hard limit of 4 chips per scan. Chips must have exactly 24 samples (12 rows x 2 columns).

## Testing

There is no automated test suite. Testing is manual: run individual step scripts with small datasets (2-4 samples) using `--mode 1`. Verify intermediate files (`temp/snp_lookup.json`, `temp/beta_values.json`) and output (`output_idat/snp_results.csv`).

## Development Notes

### Adding a Pipeline Step

1. Create `stepN_description.py` with `argparse` CLI
2. Add step to `run_analysis_with_diagnostics.py` orchestrator
3. Add to Dockerfile `COPY` commands
4. Update step count in this file
5. Test with small dataset first

### Safe to Modify

- Step-specific thresholds (in individual step files)
- Dashboard HTML templates
- Output paths and filenames
- Logging levels

### Dangerous to Modify

- Version pins in Dockerfile
- Address matching strategies in `step2_idat_extractor_lowmem.py`
- Array type detection logic in `array_type_detector.py`
- Authentication hash (requires `hashlib.sha256("NewKey".encode()).hexdigest()` + update in orchestrator)

### Legacy Scripts (Not in Active Pipeline)

Several `genome_studio_*.py` files (`_complete.py`, `_fast.py`, `_lowmem.py`, `_robust.py`, `_with_manifest.py`), `pipeline_orchestrator.py`, `complete_diagnostic_workflow.py`, `run_complete_analysis.py` - these are superseded prototypes. The Dockerfile copies them but the orchestrator does not call them.

### Known Issues

- `multi_user_container_manager.py` is referenced by `CREATE_USER_CONTAINER.bat` but does not exist in the repo
- Beagle (`beagle.jar`) is downloaded in Dockerfile but no pipeline step calls it (dead weight)
- `START_ANALYSIS_MODE3.bat` comments say "8-STEP" but actually runs 25 steps (Docker CMD default)

## Troubleshooting

| Problem | Diagnosis | Fix |
|---------|-----------|-----|
| "EmptyDataError: No columns to parse" | Wrong manifest for array type, empty beta_values, corrupt IDATs | Verify manifest matches array type; check step 2 logs |
| "0 matched addresses" | Address format mismatch between manifest and IDAT | Check array type detection in logs; try `--manifest-path` |
| Multi-chip "unexpected EOF" | Parallel mode OOM | Use SEQUENTIAL mode (default) |
| Container exit code 137 | Docker OOM killed | Increase Docker memory (16GB+) or use `--mode 1` |
| "Array type: Unknown" | Corrupt manifest/IDAT | Run `python array_type_detector.py <path>` to debug |
| Control probes not matching | Wrong array type detected | Check `/data/temp/array_type_info.json` |
| Dashboard not generated | Corrupt JSON from numpy types | Use `NumpyEncoder`; check JSON with `python -m json.tool` |
| Webapp port conflict | Old process on 5013 | Automatic cleanup on restart; check `netstat -ano | findstr "5013"` |

## Key Documentation

- **NOVOSCREEN_COMPLETE_GUIDE_ENGLISH.md**: User-facing documentation
- **WEBAPP_INFO.md**: Web interface details
- German docs (`ANLEITUNG_NOVOSCREEN.md`, etc.): User guides in German
