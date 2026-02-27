#!/usr/bin/env python3
"""
NovoScreen Analysis with Comprehensive Diagnostics - 25-STEP PIPELINE
Always runs full diagnostic workflow including advanced QC analyses

IMPORTANT: This pipeline NEVER aborts on bad data. It always continues
and generates partial results even when data quality is poor.

STEP 1:  Manifest Preprocessing
STEP 2:  IDAT Beta Value Extraction
STEP 3:  SNP Analysis & Genotype Calling
STEP 4:  Report Generation
STEP 5:  SNP Quality Report (Excel + CSV)
STEP 6:  PCA Analysis (Sample outlier detection, batch effects)
STEP 7:  CNV Analysis (Copy number variations, LOH detection)
STEP 8:  HWE Analysis (Hardy-Weinberg Equilibrium testing)
STEP 9:  Control Probe QC (Illumina built-in controls: Staining, Hyb, Extension)
STEP 10: Cluster Plots (GenomeStudio-style Genoplots: Theta vs R, ALL SNPs aggregated)
STEP 11: Comprehensive Diagnostics (A/B/C/D error classification)
STEP 12: Shift Cause Analysis
STEP 13: Control Probe Root Cause Analysis (17 control types with shift correlation)
STEP 14: Internal Control Probe Extraction (Hidden Illumina factory controls from IDAT)
STEP 15: Final Comprehensive Summary
STEP 16: MethylAid QC Plots (Interactive sample quality visualization)
STEP 17: Comprehensive Dashboard (CNV, HWE, PCA, Shift Cause, Internal Controls)
STEP 18: NaOH Quality Detection (Denaturation quality, reagent issues)
STEP 19: NaOH Quality Dashboard (Interactive NaOH analysis visualization)
STEP 20: Reagent Quality Analysis (ATM, SML, EML, FMS, MA1/MA2, NaOH, PB1/PB2, PM1, RA1, LX1/LX2, XC3/XC4)
STEP 21: Chip Selector Dashboard (Multi-chip overview, links to all dashboards)
STEP 22: Per-SNP Cluster Plots (GenomeStudio-style: ONE SNP per plot, all samples as dots)
STEP 23: Undocumented Probes Extraction (manifest-dependent: ~55,950 with standard GSA, ~0 with NovoScreen custom manifest)
STEP 24: Advanced Reagent Detection (Pipetting error detection: missing, double-pipetted, failed reagents)
STEP 25: Pre-Hybridization QC (DNA quality & purification: defective plates, buffer pH, degradation, inhibitors)
"""
import logging
import sys
import subprocess
import json
import argparse
import os
import hashlib
from pathlib import Path
from datetime import datetime

# Import array type detector for automatic array type recognition
sys.path.insert(0, str(Path(__file__).parent))
from array_type_detector import ArrayTypeDetector

# Password protection - SHA256 hash of the valid API key
# To generate a new hash: python -c "import hashlib; print(hashlib.sha256('YOUR_KEY'.encode()).hexdigest())"
VALID_API_KEY_HASH = "ee695a62506bfc482c60473e997e9e44e46eefbcbf981e9de85911ecfc6dc4f2"  # Default: "NovoScreen2024!"


def verify_api_key(api_key: str) -> bool:
    """Verify the API key against the stored hash."""
    if not api_key:
        return False
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    return key_hash == VALID_API_KEY_HASH

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


def run_step(cmd, step_name, critical=False):
    """
    Run a pipeline step with proper error handling.
    NEVER aborts the pipeline - always continues even on failure.

    Args:
        cmd: Command list to run
        step_name: Human readable step name for logging
        critical: If True, log as error; if False, log as warning

    Returns:
        tuple: (success: bool, return_code: int)
    """
    try:
        result = subprocess.run(cmd, capture_output=False)
        if result.returncode != 0:
            if critical:
                logger.error(f"  ⚠ {step_name} completed with warnings (exit code {result.returncode})")
            else:
                logger.warning(f"  ⚠ {step_name} completed with warnings (exit code {result.returncode})")
            logger.info(f"  → Continuing with next step despite warnings...")
            return False, result.returncode
        return True, 0
    except Exception as e:
        logger.warning(f"  ⚠ {step_name} encountered error: {e}")
        logger.info(f"  → Continuing with next step despite error...")
        return False, -1


def main():
    parser = argparse.ArgumentParser(description='NovoScreen 25-Step Analysis Pipeline')
    parser.add_argument('--mode', type=int, choices=[1, 2, 3], default=3,
                        help='Analysis mode: 1=Standard (5 steps), 2=Standard+Shift (6 steps), 3=Full (25 steps, DEFAULT)')
    parser.add_argument('--use-illumina-manifest', action='store_true',
                        help='Use Illumina manifest instead of custom manifest')
    parser.add_argument('--aggregated-output', action='store_true',
                        help='Use aggregated output format (one row per SNP instead of per sample)')
    parser.add_argument('--manifest-path', type=str, default=None,
                        help='Explicit path to manifest file (e.g., /manifests/gsa/GSA-24v3-0_A1.csv)')
    parser.add_argument('--api-key', type=str, default=None,
                        help='API key for authentication (or set NOVO_API_KEY environment variable)')

    args = parser.parse_args()

    # Authentication check
    api_key = args.api_key or os.environ.get('NOVO_API_KEY')
    if not verify_api_key(api_key):
        logger.error("="*70)
        logger.error("AUTHENTICATION FAILED")
        logger.error("="*70)
        logger.error("Invalid or missing API key.")
        logger.error("")
        logger.error("Please provide a valid API key using one of these methods:")
        logger.error("  1. Command line: --api-key YOUR_KEY")
        logger.error("  2. Environment variable: NOVO_API_KEY=YOUR_KEY")
        logger.error("")
        logger.error("Example:")
        logger.error("  docker run -e NOVO_API_KEY=your_key ...")
        logger.error("  python run_analysis_with_diagnostics.py --api-key your_key")
        logger.error("="*70)
        sys.exit(1)

    logger.info("✓ Authentication successful")

    logger.info("="*70)
    logger.info(f"NOVOSCREEN ANALYSIS - MODE {args.mode}")
    logger.info("="*70)
    logger.info(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"Manifest: {'Explicit Path' if args.manifest_path else ('Illumina Official' if args.use_illumina_manifest else 'Custom')}")
    logger.info(f"Output Format: {'SNP-wise (Aggregated)' if args.aggregated_output else 'Sample-wise'}")
    if args.manifest_path:
        logger.info(f"Manifest Path: {args.manifest_path}")
    logger.info("")

    # Define paths
    idat_dir = Path("/data/idats")
    output_dir = Path("/data/output")
    temp_dir = Path("/data/temp")

    # Select manifest - dynamically find CSV in /data/manifest
    manifest_dir = Path("/data/manifest")
    manifest_file = None

    # Priority 1: Explicit manifest path provided via --manifest-path
    if args.manifest_path:
        explicit_manifest = Path(args.manifest_path)
        if explicit_manifest.exists():
            manifest_file = explicit_manifest
            logger.info(f"Using explicit manifest path: {manifest_file}")
        else:
            logger.warning(f"Explicit manifest not found: {args.manifest_path}")
            logger.info("Falling back to auto-detection...")

    # Priority 2: Auto-detect array type and select appropriate manifest
    detected_array_type = None
    array_detector = None

    if not manifest_file and args.use_illumina_manifest:
        # Try to detect array type from IDAT files first
        logger.info("Auto-detecting array type from IDAT files...")
        array_detector = ArrayTypeDetector()
        array_type, confidence, metadata = array_detector.detect_from_idat(idat_dir)

        if confidence > 0.5:
            detected_array_type = array_type
            logger.info(f"✓ Detected array type: {array_type} (confidence: {confidence:.1%})")
        else:
            logger.info("Could not detect array type from IDAT, will try all manifests")

        # Try to find Illumina manifest in illumina_manifest directory
        illumina_dir = Path("/data/illumina_manifest")

        # Look for specific manifests based on detected array type
        manifest_priority = []

        if detected_array_type == ArrayTypeDetector.ARRAY_TYPE_GSA_24V3:
            # Prioritize GSA manifests
            manifest_priority = [
                "GSA-24v3-0_A1.csv",
                "GSA-24v3-0_A2.csv",
                "GlobalScreeningArray-24v3-0_A1.csv",
            ]
            logger.info("Prioritizing GSA-24v3 manifests for GSA array")

        elif detected_array_type == ArrayTypeDetector.ARRAY_TYPE_EPIC_V2:
            manifest_priority = [
                "EPIC-8v2-0_A1.csv",
                "EPIC-8v2-0_A2.csv",
                "HumanMethylationEPIC_v2.0.csv",
            ]
            logger.info("Prioritizing EPIC v2 manifests")

        elif detected_array_type == ArrayTypeDetector.ARRAY_TYPE_EPIC_V1:
            manifest_priority = [
                "infinium-methylationepic-v-1-0-b5-manifest-file.csv",
                "HumanMethylationEPIC_v1.0.csv",
                "EPIC-8v1-0_A1.csv",
            ]
            logger.info("Prioritizing EPIC v1 manifests")

        else:
            # Default priority if type unknown
            manifest_priority = [
                "GSA-24v3-0_A1.csv",  # Try GSA first (most common for NovoScreen)
                "EPIC-8v2-0_A1.csv",
                "infinium-methylationepic-v-1-0-b5-manifest-file.csv",
                "HumanMethylation450K.csv"
            ]

        for manifest_name in manifest_priority:
            candidate = illumina_dir / manifest_name
            if candidate.exists():
                manifest_file = candidate
                logger.info(f"Using Illumina manifest: {manifest_file.name}")
                break

        if not manifest_file:
            # Fallback: try any CSV in the illumina directory
            illumina_manifests = list(illumina_dir.glob("*.csv"))
            if illumina_manifests:
                # Sort by name to get consistent results
                illumina_manifests.sort()
                manifest_file = illumina_manifests[0]
                logger.info(f"Using Illumina manifest: {manifest_file.name}")

    # If still no manifest found, use the first CSV in /data/manifest
    if not manifest_file:
        # Dynamically find CSV files in the mounted manifest directory
        manifest_csvs = list(manifest_dir.glob("*.csv"))
        if manifest_csvs:
            # Sort by file size (largest first) - larger manifests are typically the main ones
            manifest_csvs.sort(key=lambda x: x.stat().st_size, reverse=True)
            manifest_file = manifest_csvs[0]
            logger.info(f"Using manifest from /data/manifest: {manifest_file.name}")
        else:
            # Ultimate fallback - check for NovoScreen in the image itself
            fallback_manifest = Path("/data/manifest/NovoScreen01_20032937X376089_A2.csv")
            if fallback_manifest.exists():
                manifest_file = fallback_manifest
                logger.warning("Using built-in NovoScreen manifest as fallback")
            else:
                logger.error("FEHLER: Kein Manifest gefunden in /data/manifest!")
                logger.error("Bitte ein Manifest-Verzeichnis mit CSV-Dateien mounten.")
                sys.exit(1)

    # Create directories
    temp_dir.mkdir(exist_ok=True, parents=True)
    output_dir.mkdir(exist_ok=True, parents=True)

    # Intermediate files
    snp_lookup_file = temp_dir / "snp_lookup.json"
    beta_values_file = temp_dir / "beta_values.json"
    results_file = output_dir / "snp_results.csv"
    array_type_file = temp_dir / "array_type_info.json"

    # Detect array type from manifest if not already detected
    if not array_detector:
        array_detector = ArrayTypeDetector()

    if manifest_file and (not detected_array_type or array_detector.confidence < 0.8):
        logger.info("")
        logger.info("="*70)
        logger.info("ARRAY TYPE DETECTION")
        logger.info("="*70)
        array_type, confidence, metadata = array_detector.detect_from_manifest(manifest_file)

        if confidence > 0.5:
            detected_array_type = array_type
            logger.info(f"✓ Confirmed array type: {array_type} (confidence: {confidence:.1%})")
            logger.info(f"  Detection method: {array_detector.detection_method}")
            logger.info(f"  Control addresses key: {array_detector.get_control_addresses_key()}")
        else:
            logger.warning(f"Could not reliably detect array type (confidence: {confidence:.1%})")
            logger.warning(f"Defaulting to universal control loading")

    # Save array type detection for use by other steps
    if array_detector and detected_array_type:
        array_detector.save_detection_result(array_type_file)
        logger.info(f"Array type info saved to {array_type_file}")
    else:
        logger.warning("Array type unknown - pipeline will use all available control definitions")

    try:
        # Determine total steps based on mode
        if args.mode == 1:
            total_steps = 5  # Standard only
        elif args.mode == 2:
            total_steps = 6  # Standard + Shift
        else:  # mode == 3
            total_steps = 25  # Full diagnostics + PCA/CNV/HWE/Control QC/Cluster Plots + Per-SNP Plots + Root Cause + QC Plots + Dashboards + NaOH + Reagent Quality + Chip Selector + Hidden Controls + Advanced Reagent Detection + Pre-Hybridization QC

        # Track step results for final summary
        step_results = {}

        # ===================================================================
        # STEP 1: Manifest Preprocessing (ALL MODES)
        # ===================================================================
        logger.info("")
        logger.info("="*70)
        logger.info(f"STEP 1/{total_steps}: MANIFEST PREPROCESSING")
        logger.info("="*70)

        success, rc = run_step([
            sys.executable,
            "/analysis/step1_manifest_preprocessor.py",
            "--manifest", str(manifest_file),
            "--output", str(snp_lookup_file)
        ], "Manifest Preprocessing", critical=True)
        step_results['step1'] = {'success': success, 'return_code': rc}

        # ===================================================================
        # STEP 2: IDAT Beta Value Extraction (ALL MODES)
        # ===================================================================
        logger.info("")
        logger.info("="*70)
        logger.info(f"STEP 2/{total_steps}: IDAT BETA VALUE EXTRACTION")
        logger.info("="*70)

        success, rc = run_step([
            sys.executable,
            "/analysis/step2_idat_extractor_lowmem.py",
            "--idat-dir", str(idat_dir),
            "--snp-lookup", str(snp_lookup_file),
            "--output", str(beta_values_file)
        ], "IDAT Beta Extraction", critical=True)
        step_results['step2'] = {'success': success, 'return_code': rc}

        # ===================================================================
        # STEP 3: SNP Analysis (ALL MODES)
        # ===================================================================
        logger.info("")
        logger.info("="*70)
        logger.info(f"STEP 3/{total_steps}: SNP ANALYSIS")
        logger.info("="*70)

        # Choose analyzer based on output format
        if args.aggregated_output:
            analyzer_script = "/analysis/step3_snp_analyzer_aggregated.py"
            logger.info("Using aggregated analyzer (one row per SNP)")
        else:
            analyzer_script = "/analysis/step3_snp_analyzer_lowmem.py"
            logger.info("Using sample-wise analyzer (one row per sample-SNP)")

        success, rc = run_step([
            sys.executable,
            analyzer_script,
            "--betas", str(beta_values_file),
            "--snp-lookup", str(snp_lookup_file),
            "--output", str(results_file)
        ], "SNP Analysis", critical=True)
        step_results['step3'] = {'success': success, 'return_code': rc}

        # ===================================================================
        # STEP 4: Report Generation (ALL MODES)
        # ===================================================================
        logger.info("")
        logger.info("="*70)
        logger.info(f"STEP 4/{total_steps}: REPORT GENERATION")
        logger.info("="*70)

        success, rc = run_step([
            sys.executable,
            "/analysis/step4_report_generator.py",
            "--results", str(results_file),
            "--output-dir", str(output_dir)
        ], "Report Generation", critical=False)
        step_results['step4'] = {'success': success, 'return_code': rc}

        # ===================================================================
        # STEP 5: SNP Quality Report (ALL MODES)
        # ===================================================================
        logger.info("")
        logger.info("="*70)
        logger.info(f"STEP 5/{total_steps}: SNP QUALITY REPORT")
        logger.info("="*70)
        logger.info("Generating Excel report of problematic SNPs...")

        success, rc = run_step([
            sys.executable,
            "/analysis/step5_quality_report_lowmem.py",
            "--results", str(results_file),
            "--output-dir", str(output_dir),
            "--chunk-size", "50000"
        ], "SNP Quality Report", critical=False)
        step_results['step5'] = {'success': success, 'return_code': rc}

        # ===================================================================
        # MODE-SPECIFIC ADDITIONAL ANALYSIS
        # ===================================================================

        if args.mode == 2:
            # Mode 2: Standard + Basic shift analysis
            # ===================================================================
            # STEP 6: SHIFT ANALYSIS SUMMARY (MODE 2 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 6/{total_steps}: SHIFT ANALYSIS SUMMARY")
            logger.info("="*70)
            logger.info("Generating shift analysis summary...")

            import pandas as pd
            df = pd.read_csv(results_file, on_bad_lines='warn', engine='python')

            shift_summary = {
                'total_snps': len(df),
                'total_shifts': df['has_shift'].sum(),
                'shift_percentage': (df['has_shift'].sum() / len(df) * 100),
                'samples': df['sample'].nunique(),
                'probes_with_shifts': df[df['has_shift'] == 1]['probe_id'].nunique()
            }

            with open(output_dir / 'shift_summary.json', 'w') as f:
                json.dump(shift_summary, f, indent=2)

            logger.info(f"  Shifts detected: {shift_summary['total_shifts']:,} ({shift_summary['shift_percentage']:.1f}%)")

        elif args.mode == 3:
            # Mode 3: Full diagnostics with PCA, CNV, HWE and A/B/C/D classification

            # ===================================================================
            # STEP 6: PCA ANALYSIS (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 6/{total_steps}: PCA ANALYSIS")
            logger.info("="*70)
            logger.info("Running Principal Component Analysis for sample QC...")

            pca_dir = output_dir / "pca_analysis"
            pca_dir.mkdir(exist_ok=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/step6_pca_analysis.py",
                "--results", str(results_file),
                "--output-dir", str(pca_dir)
            ], "PCA Analysis", critical=False)
            step_results['step6'] = {'success': success, 'return_code': rc}

            # ===================================================================
            # STEP 7: CNV ANALYSIS (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 7/{total_steps}: CNV ANALYSIS")
            logger.info("="*70)
            logger.info("Running Copy Number Variation analysis...")

            cnv_dir = output_dir / "cnv_analysis"
            cnv_dir.mkdir(exist_ok=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/step7_cnv_analysis.py",
                "--results", str(results_file),
                "--output-dir", str(cnv_dir)
            ], "CNV Analysis", critical=False)
            step_results['step7'] = {'success': success, 'return_code': rc}

            # ===================================================================
            # STEP 8: HWE ANALYSIS (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 8/{total_steps}: HWE ANALYSIS")
            logger.info("="*70)
            logger.info("Running Hardy-Weinberg Equilibrium analysis...")

            hwe_dir = output_dir / "hwe_analysis"
            hwe_dir.mkdir(exist_ok=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/step8_hwe_analysis.py",
                "--results", str(results_file),
                "--output-dir", str(hwe_dir)
            ], "HWE Analysis", critical=False)
            step_results['step8'] = {'success': success, 'return_code': rc}

            # ===================================================================
            # STEP 9: CONTROL PROBE QC (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 9/{total_steps}: CONTROL PROBE QC")
            logger.info("="*70)
            logger.info("Analyzing Illumina built-in control probes...")

            control_qc_dir = output_dir / "control_probe_qc"
            control_qc_dir.mkdir(exist_ok=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/step9_control_probe_qc.py",
                "--idat-dir", str(idat_dir),
                "--manifest", str(manifest_file),
                "--output-dir", str(control_qc_dir)
            ], "Control Probe QC", critical=False)
            step_results['step9'] = {'success': success, 'return_code': rc}

            # ===================================================================
            # STEP 10: CLUSTER PLOTS (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 10/{total_steps}: CLUSTER PLOTS (GENOPLOTS)")
            logger.info("="*70)
            logger.info("Generating GenomeStudio-style cluster plots (Theta vs R)...")

            cluster_plots_dir = output_dir / "cluster_plots"
            cluster_plots_dir.mkdir(exist_ok=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/step10_cluster_plots.py",
                "--results", str(results_file),
                "--output-dir", str(cluster_plots_dir)
            ], "Cluster Plots", critical=False)
            step_results['step10'] = {'success': success, 'return_code': rc}

            # ===================================================================
            # STEP 11: COMPREHENSIVE DIAGNOSTICS (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 11/{total_steps}: COMPREHENSIVE DIAGNOSTICS")
            logger.info("="*70)
            logger.info("Running comprehensive SNP diagnostics...")

            diagnostics_dir = output_dir / "diagnostics"
            diagnostics_dir.mkdir(exist_ok=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/comprehensive_snp_diagnostics.py",
                "--results", str(results_file),
                "--manifest", str(manifest_file),
                "--output-dir", str(diagnostics_dir)
            ], "Comprehensive Diagnostics", critical=False)
            step_results['step11'] = {'success': success, 'return_code': rc}

            # ===================================================================
            # STEP 12: SHIFT CAUSE ANALYSIS (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 12/{total_steps}: SHIFT CAUSE ANALYSIS")
            logger.info("="*70)
            logger.info("Analyzing root causes of SNP shifts...")

            shift_analysis_dir = output_dir / "shift_cause_analysis"
            shift_analysis_dir.mkdir(exist_ok=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/shift_cause_analyzer.py",
                "--results", str(results_file),
                "--output-dir", str(shift_analysis_dir)
            ], "Shift Cause Analysis", critical=False)
            step_results['step12'] = {'success': success, 'return_code': rc}

            # ===================================================================
            # STEP 13: CONTROL PROBE ROOT CAUSE ANALYSIS (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 13/{total_steps}: CONTROL PROBE ROOT CAUSE ANALYSIS")
            logger.info("="*70)
            logger.info("Analyzing 17 control probe types and correlating with SNP shifts...")

            control_root_cause_dir = output_dir / "control_probe_root_cause"
            control_root_cause_dir.mkdir(exist_ok=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/step11_control_probe_root_cause.py",
                "--idat-dir", str(idat_dir),
                "--snp-results", str(results_file),
                "--output-dir", str(control_root_cause_dir)
            ], "Control Probe Root Cause Analysis", critical=False)
            step_results['step13'] = {'success': success, 'return_code': rc}

            # ===================================================================
            # STEP 14: INTERNAL CONTROL PROBE EXTRACTION (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 14/{total_steps}: INTERNAL CONTROL PROBE EXTRACTION")
            logger.info("="*70)
            logger.info("Extracting hidden Illumina factory control probes from IDAT files...")

            internal_controls_dir = output_dir / "internal_controls"
            internal_controls_dir.mkdir(exist_ok=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/step12_internal_control_extractor.py",
                "--idat-dir", str(idat_dir),
                "--manifest", str(manifest_file),
                "--output-dir", str(internal_controls_dir)
            ], "Internal Control Probe Extraction", critical=False)
            step_results['step14'] = {'success': success, 'return_code': rc}

            if success:
                logger.info("  Internal control probes extracted")
            else:
                logger.warning("  Internal control extraction failed (non-critical)")

            # ===================================================================
            # STEP 15: FINAL COMPREHENSIVE SUMMARY (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 15/{total_steps}: FINAL COMPREHENSIVE SUMMARY")
            logger.info("="*70)
            logger.info("Creating final summary report...")

            # Create comprehensive summary combining all analyses
            summary = {
                'analysis_mode': 3,
                'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'manifest_type': 'Illumina Official' if args.use_illumina_manifest else 'Custom',
                'manifest_file': str(manifest_file) if manifest_file else None,
                'output_format': 'SNP-wise (Aggregated)' if args.aggregated_output else 'Sample-wise',
                'array_type': array_detector.get_array_info() if array_detector else None,
                'step_results': step_results,
                'output_files': {
                    'snp_results': str(results_file),
                    'analysis_report': str(output_dir / 'analysis_report.json'),
                    'quality_report': str(output_dir / 'SNP_Quality_Report.xlsx'),
                    'problem_snps': str(output_dir / 'problematic_snps.csv'),
                    'pca_analysis': str(pca_dir / 'pca_analysis.json'),
                    'cnv_analysis': str(cnv_dir / 'cnv_analysis.json'),
                    'hwe_analysis': str(hwe_dir / 'hwe_analysis.json'),
                    'control_probe_qc': str(control_qc_dir / 'control_probe_qc.json'),
                    'cluster_plots': str(cluster_plots_dir / 'cluster_plots_dashboard.html'),
                    'diagnostics_report': str(diagnostics_dir / 'diagnostic_report.txt'),
                    'diagnostics_json': str(diagnostics_dir / 'diagnostic_report.json'),
                    'shift_cause_analysis': str(shift_analysis_dir / 'shift_cause_analysis.txt'),
                    'shift_cause_json': str(shift_analysis_dir / 'shift_cause_analysis.json'),
                    'control_root_cause': str(control_root_cause_dir / 'control_probe_root_cause.json'),
                    'control_root_cause_report': str(control_root_cause_dir / 'control_probe_root_cause.txt'),
                    'internal_controls': str(internal_controls_dir / 'internal_control_analysis.json'),
                    'internal_controls_report': str(internal_controls_dir / 'internal_control_analysis.txt'),
                    'reagent_quality': str(output_dir / 'reagent_quality' / 'reagent_quality_analysis.json'),
                    'reagent_quality_report': str(output_dir / 'reagent_quality' / 'reagent_quality_report.txt'),
                    'reagent_quality_dashboard': str(output_dir / 'reagent_quality' / 'reagent_quality_dashboard.html'),
                    'hidden_controls': str(output_dir / 'hidden_controls' / 'gsa_hidden_controls.json'),
                    'hidden_intensities': str(output_dir / 'hidden_controls' / 'gsa_hidden_intensities.json'),
                    'advanced_reagent_detection': str(output_dir / 'advanced_reagent_detection' / 'reagent_detection_results.json'),
                    'advanced_reagent_report': str(output_dir / 'advanced_reagent_detection' / 'reagent_detection_report.txt'),
                    'pre_hybridization_qc': str(output_dir / 'pre_hybridization_qc' / 'pre_hybridization_qc.json'),
                    'pre_hybridization_report': str(output_dir / 'pre_hybridization_qc' / 'pre_hybridization_qc_report.txt')
                }
            }

            with open(output_dir / 'comprehensive_summary.json', 'w') as f:
                json.dump(summary, f, indent=2)

            logger.info("  Comprehensive summary created")
            step_results['step15'] = {'success': True, 'return_code': 0}

            # ===================================================================
            # STEP 16: METHYLAID QC PLOTS (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 16/{total_steps}: METHYLAID QC PLOTS")
            logger.info("="*70)
            logger.info("Generating interactive QC plots for each sample...")

            qc_plots_dir = output_dir / "qc_plots"
            qc_plots_dir.mkdir(exist_ok=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/methylaid_qc_plots.py",
                "--results-dir", str(output_dir),
                "--output-dir", str(qc_plots_dir)
            ], "MethylAid QC Plots", critical=False)
            step_results['step16'] = {'success': success, 'return_code': rc}

            if success:
                logger.info("  MethylAid QC plots generated")
            else:
                logger.info("  QC plots generation completed with warnings (optional step)")

            # ===================================================================
            # STEP 17: COMPREHENSIVE DASHBOARD (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 17/{total_steps}: COMPREHENSIVE ANALYSIS DASHBOARD")
            logger.info("="*70)
            logger.info("Generating comprehensive analysis dashboards...")
            logger.info("  - Main Dashboard: CNV, HWE, PCA, Shift Cause")
            logger.info("  - Internal Controls Dashboard")

            success, rc = run_step([
                sys.executable,
                "/analysis/step13_comprehensive_dashboard.py",
                "--output-dir", str(output_dir)
            ], "Comprehensive Dashboard", critical=False)
            step_results['step17'] = {'success': success, 'return_code': rc}

            if success:
                logger.info("  Comprehensive dashboards generated")
                logger.info(f"    - Main: {output_dir / 'comprehensive_dashboard.html'}")
                logger.info(f"    - Controls: {output_dir / 'internal_controls_dashboard.html'}")
            else:
                logger.info("  Dashboard generation completed with warnings (optional step)")

            # ===================================================================
            # STEP 18: NAOH QUALITY DETECTION (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 18/{total_steps}: NAOH QUALITY DETECTION")
            logger.info("="*70)
            logger.info("Analyzing NaOH/Denaturation quality from IDAT data...")
            logger.info("  - Checking Staining/Hybridization control probes")
            logger.info("  - Detecting batch-wide reagent issues")

            naoh_output = output_dir / "naoh_quality_analysis"
            naoh_output.mkdir(exist_ok=True, parents=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/naoh_quality_detector_improved.py",
                "--idat-dir", str(idat_dir),
                "--manifest", str(manifest_file),
                "--output", str(naoh_output / "naoh_quality_report.json")
            ], "NaOH Quality Detection", critical=False)
            step_results['step18'] = {'success': success, 'return_code': rc}

            if success:
                logger.info("  NaOH quality analysis completed")
                logger.info(f"    - Report: {naoh_output / 'naoh_quality_report.json'}")
            else:
                logger.info("  NaOH detection completed with warnings (optional step)")

            # ===================================================================
            # STEP 19: NAOH QUALITY DASHBOARD (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 19/{total_steps}: NAOH QUALITY DASHBOARD")
            logger.info("="*70)
            logger.info("Generating NaOH quality analysis dashboard...")

            success, rc = run_step([
                sys.executable,
                "/analysis/step14_naoh_dashboard.py",
                "--output-dir", str(output_dir)
            ], "NaOH Quality Dashboard", critical=False)
            step_results['step19'] = {'success': success, 'return_code': rc}

            if success:
                logger.info("  NaOH dashboard generated")
                logger.info(f"    - Dashboard: {output_dir / 'naoh_quality_dashboard.html'}")
            else:
                logger.info("  NaOH dashboard generation completed with warnings (optional step)")

            # ===================================================================
            # STEP 20: REAGENT QUALITY ANALYSIS (MODE 3 ONLY)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 20/{total_steps}: REAGENT QUALITY ANALYSIS")
            logger.info("="*70)
            logger.info("Analyzing reagent quality based on control probe intensities...")
            logger.info("  Reagents: ATM, SML, EML, FMS, MA1, MA2, MSM, NaOH, PB1, PB2, PM1, RA1, LX1, LX2, XC3, XC4")

            reagent_output = output_dir / "reagent_quality"
            reagent_output.mkdir(exist_ok=True, parents=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/step15_reagent_quality_analyzer.py",
                "--idat-dir", str(idat_dir),
                "--output-dir", str(output_dir)
            ], "Reagent Quality Analysis", critical=False)
            step_results['step20'] = {'success': success, 'return_code': rc}

            if success:
                logger.info("  Reagent quality analysis completed")
                logger.info(f"    - Report: {reagent_output / 'reagent_quality_report.txt'}")
                logger.info(f"    - Dashboard: {reagent_output / 'reagent_quality_dashboard.html'}")
            else:
                logger.info("  Reagent quality analysis completed with warnings (optional step)")

        # ===================================================================
        # STEP 21: Chip Selector Dashboard (opens after analysis)
        # ===================================================================
        if args.mode == 3:
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 21/{total_steps}: CHIP SELECTOR DASHBOARD")
            logger.info("="*70)
            logger.info("Generating chip selector dashboard...")

            success, rc = run_step([
                "python", "/analysis/step16_chip_selector_dashboard.py",
                "--output-dir", str(output_dir),
                "--idat-dir", str(idat_dir),
                "--no-open"  # Don't open inside Docker, will open after
            ], "Chip Selector Dashboard", critical=False)
            step_results['step21'] = {'success': success, 'return_code': rc}

            chip_selector_path = output_dir / 'chip_selector.html'
            if success and chip_selector_path.exists():
                logger.info("  Chip selector dashboard generated")
                logger.info(f"    - Dashboard: {chip_selector_path}")
            else:
                logger.info("  Chip selector dashboard generation completed with warnings")

            # ===================================================================
            # STEP 22: PER-SNP CLUSTER PLOTS (GenomeStudio-Style)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 22/{total_steps}: PER-SNP CLUSTER PLOTS (GenomeStudio-Style)")
            logger.info("="*70)
            logger.info("Generating per-SNP cluster plots (each SNP shows all samples)...")
            logger.info("  This is the standard GenomeStudio view for cluster quality assessment")

            per_snp_output = output_dir / "per_snp_plots"
            per_snp_output.mkdir(exist_ok=True, parents=True)

            success, rc = run_step([
                sys.executable,
                "/analysis/step17_per_snp_cluster_plots.py",
                "--results", str(results_file),
                "--output-dir", str(per_snp_output),
                "--max-snps", "500"
            ], "Per-SNP Cluster Plots", critical=False)
            step_results['step22'] = {'success': success, 'return_code': rc}

            if success:
                logger.info("  Per-SNP cluster plots generated")
                logger.info(f"    - Dashboard: {per_snp_output / 'per_snp_cluster_plots.html'}")
            else:
                logger.info("  Per-SNP cluster plots generation completed with warnings (optional step)")

            # ===================================================================
            # STEP 23: EXTRACT HIDDEN CONTROLS FROM GSA IDAT FILES
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 23/{total_steps}: EXTRACT HIDDEN CONTROLS")
            logger.info("="*70)
            logger.info("Extracting ~86,430 hidden control probes from GSA IDAT files...")
            logger.info("  Categories: Negative, Fingerprinting, Sex, Ancestry, Blood, Mitochondrial, Technical QC")

            hidden_controls_output = output_dir / "hidden_controls"
            hidden_controls_output.mkdir(exist_ok=True, parents=True)

            # Determine manifest path
            if manifest_file and manifest_file.exists():
                manifest_for_hidden = manifest_file
            else:
                # Try to find GSA manifest
                gsa_manifest_paths = [
                    Path("/data/illumina_manifest/GSA-24v3-0_A1.csv"),
                    Path("/manifests/GSA-24v3-0_A1.csv"),
                ]
                manifest_for_hidden = None
                for gsa_path in gsa_manifest_paths:
                    if gsa_path.exists():
                        manifest_for_hidden = gsa_path
                        break

                if not manifest_for_hidden:
                    logger.warning("  GSA manifest not found, skipping hidden controls extraction")
                    manifest_for_hidden = manifest_file

            success, rc = run_step([
                sys.executable,
                "/analysis/gsa_hidden_controls_extractor.py",
                "--idat-dir", str(idat_dir),
                "--manifest", str(manifest_for_hidden),
                "--output-dir", str(hidden_controls_output)
            ], "Hidden Controls Extraction", critical=False)
            step_results['step23'] = {'success': success, 'return_code': rc}

            if success:
                logger.info("  Hidden controls extraction completed")
                logger.info(f"    - Report: {hidden_controls_output / 'gsa_hidden_controls.json'}")
                logger.info(f"    - Intensities: {hidden_controls_output / 'gsa_hidden_intensities.json'}")
            else:
                logger.info("  Hidden controls extraction completed with warnings (optional step)")

            # ===================================================================
            # STEP 24: ADVANCED REAGENT DETECTION USING HIDDEN CONTROLS
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 24/{total_steps}: ADVANCED REAGENT DETECTION")
            logger.info("="*70)
            logger.info("Detecting pipetting errors and reagent failures...")
            logger.info("  Checking: Missing reagents, Double pipetting, Failed reagents (FMS, PM1, etc.)")

            reagent_detection_output = output_dir / "advanced_reagent_detection"
            reagent_detection_output.mkdir(exist_ok=True, parents=True)

            # Check if hidden controls were extracted
            hidden_controls_json = hidden_controls_output / "gsa_hidden_controls.json"

            success, rc = run_step([
                sys.executable,
                "/analysis/step18_advanced_reagent_detection.py",
                "--idat-dir", str(idat_dir),
                "--hidden-controls", str(hidden_controls_json) if hidden_controls_json.exists() else "",
                "--output-dir", str(reagent_detection_output)
            ], "Advanced Reagent Detection", critical=False)
            step_results['step24'] = {'success': success, 'return_code': rc}

            if success:
                logger.info("  Advanced reagent detection completed")
                logger.info(f"    - Report: {reagent_detection_output / 'reagent_detection_report.txt'}")
                logger.info(f"    - JSON: {reagent_detection_output / 'reagent_detection_results.json'}")
            else:
                logger.info("  Advanced reagent detection completed with warnings (optional step)")

            # ===================================================================
            # STEP 25: PRE-HYBRIDIZATION QC (DNA QUALITY & PURIFICATION)
            # ===================================================================
            logger.info("")
            logger.info("="*70)
            logger.info(f"STEP 25/{total_steps}: PRE-HYBRIDIZATION QC")
            logger.info("="*70)
            logger.info("Analyzing DNA quality and purification issues...")
            logger.info("  Detecting: Defective plates, buffer problems, DNA degradation, inhibitors")

            pre_hyb_output = output_dir / "pre_hybridization_qc"
            pre_hyb_output.mkdir(exist_ok=True, parents=True)

            # Path to internal controls from Step 12
            internal_controls_json = internal_controls_dir / 'internal_control_analysis.json'

            success, rc = run_step([
                sys.executable,
                "/analysis/step25_pre_hybridization_qc.py",
                "--idat-dir", str(idat_dir),
                "--internal-controls", str(internal_controls_json) if internal_controls_json.exists() else "",
                "--output-dir", str(pre_hyb_output)
            ], "Pre-Hybridization QC", critical=False)
            step_results['step25'] = {'success': success, 'return_code': rc}

            if success:
                logger.info("  Pre-hybridization QC completed")
                logger.info(f"    - Report: {pre_hyb_output / 'pre_hybridization_qc_report.txt'}")
                logger.info(f"    - JSON: {pre_hyb_output / 'pre_hybridization_qc.json'}")
            else:
                logger.info("  Pre-hybridization QC completed with warnings (optional step)")

        # ===================================================================
        # COMPLETION
        # ===================================================================
        logger.info("")
        logger.info("="*70)
        logger.info("ANALYSIS COMPLETE!")
        logger.info("="*70)
        logger.info(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("")

        # Show step results summary
        successful_steps = sum(1 for s in step_results.values() if s.get('success', False))
        total_run_steps = len(step_results)

        if successful_steps == total_run_steps:
            logger.info(f"✓ All {total_run_steps} steps completed successfully!")
        else:
            logger.info(f"⚠ {successful_steps}/{total_run_steps} steps completed successfully")
            logger.info("  Steps with warnings:")
            for step_name, result in step_results.items():
                if not result.get('success', True):
                    logger.info(f"    - {step_name}: exit code {result.get('return_code', 'unknown')}")
            logger.info("")
            logger.info("  Note: Pipeline completed despite warnings. Partial results available.")

        logger.info("")
        logger.info("Output Files:")
        logger.info(f"  - SNP Results:      {results_file}")
        logger.info(f"  - Analysis Report:  {output_dir / 'analysis_report.json'}")
        logger.info(f"  - Quality Report:   {output_dir / 'SNP_Quality_Report.xlsx'}")
        logger.info(f"  - Problem SNPs CSV: {output_dir / 'problematic_snps.csv'}")

        if args.mode == 2:
            logger.info("")
            logger.info("Mode 2 Additional Output:")
            logger.info(f"  - Shift Summary:    {output_dir / 'shift_summary.json'}")
        elif args.mode == 3:
            logger.info("")
            logger.info("Mode 3 Additional Output (22-Step Pipeline):")
            logger.info(f"  - PCA Analysis:          {output_dir / 'pca_analysis' / 'pca_analysis.json'}")
            logger.info(f"  - CNV Analysis:          {output_dir / 'cnv_analysis' / 'cnv_analysis.json'}")
            logger.info(f"  - HWE Analysis:          {output_dir / 'hwe_analysis' / 'hwe_analysis.json'}")
            logger.info(f"  - Control Probe QC:      {output_dir / 'control_probe_qc' / 'control_probe_qc.json'}")
            logger.info(f"  - Cluster Plots:         {output_dir / 'cluster_plots' / 'cluster_plots_dashboard.html'}")
            logger.info(f"  - Per-SNP Plots:         {output_dir / 'per_snp_plots' / 'per_snp_cluster_plots.html'}")
            logger.info(f"  - Diagnostics:           {output_dir / 'diagnostics' / 'diagnostic_report.txt'}")
            logger.info(f"  - Shift Cause Analysis:  {output_dir / 'shift_cause_analysis' / 'shift_cause_analysis.txt'}")
            logger.info(f"  - Control Root Cause:    {output_dir / 'control_probe_root_cause' / 'control_probe_root_cause.txt'}")
            logger.info(f"  - Comprehensive Summary: {output_dir / 'comprehensive_summary.json'}")
            logger.info(f"  - QC Plots (MethylAid):  {output_dir / 'qc_plots' / 'methylaid_qc_report.html'}")
            logger.info(f"  - Analysis Dashboard:    {output_dir / 'comprehensive_dashboard.html'}")
            logger.info(f"  - Controls Dashboard:    {output_dir / 'internal_controls_dashboard.html'}")
            logger.info(f"  - NaOH Quality Report:   {output_dir / 'naoh_quality_analysis' / 'naoh_quality_report.json'}")
            logger.info(f"  - NaOH Dashboard:        {output_dir / 'naoh_quality_dashboard.html'}")
            logger.info(f"  - Reagent Quality:       {output_dir / 'reagent_quality' / 'reagent_quality_analysis.json'}")
            logger.info(f"  - Reagent Dashboard:     {output_dir / 'reagent_quality' / 'reagent_quality_dashboard.html'}")
            logger.info(f"  - Chip Selector:         {output_dir / 'chip_selector.html'}")

        logger.info("")

        # ALWAYS return 0 - pipeline never fails, just generates partial results
        return 0

    except Exception as e:
        # Even on unexpected errors, try to complete gracefully
        logger.error(f"Unexpected error during analysis: {e}")
        import traceback
        logger.error(traceback.format_exc())
        logger.info("")
        logger.info("="*70)
        logger.info("ANALYSIS COMPLETED WITH ERRORS")
        logger.info("="*70)
        logger.info("Partial results may be available in the output directory.")
        logger.info("")
        # ALWAYS return 0 - pipeline never fails with exit code
        return 0


if __name__ == '__main__':
    sys.exit(main())
