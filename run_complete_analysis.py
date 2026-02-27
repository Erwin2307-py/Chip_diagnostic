#!/usr/bin/env python3
"""
Complete NovoScreen Analysis - All-in-One Script for Docker
Runs the complete 4-step pipeline inside Docker container
"""
import logging
import sys
import subprocess
import json
from pathlib import Path
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


def main():
    logger.info("="*70)
    logger.info("NOVOSCREEN COMPLETE ANALYSIS - ALL-IN-ONE")
    logger.info("="*70)
    logger.info(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("")

    # Define paths (will be mounted in container)
    idat_dir = Path("/data/idats")
    manifest_file = Path("/data/manifest/NovoScreen01_20032937X376089_A2.csv")
    output_dir = Path("/data/output")
    temp_dir = Path("/data/temp")

    # Create temp directory
    temp_dir.mkdir(exist_ok=True, parents=True)
    output_dir.mkdir(exist_ok=True, parents=True)

    # Intermediate files
    snp_lookup_file = temp_dir / "snp_lookup.json"
    beta_values_file = temp_dir / "beta_values.json"
    results_file = output_dir / "snp_results.csv"

    try:
        # STEP 1: Manifest Preprocessing
        logger.info("")
        logger.info("="*70)
        logger.info("STEP 1/4: MANIFEST PREPROCESSING")
        logger.info("="*70)

        result = subprocess.run([
            sys.executable,
            "/analysis/step1_manifest_preprocessor.py",
            "--manifest", str(manifest_file),
            "--output", str(snp_lookup_file)
        ], check=True, capture_output=False)

        # STEP 2: IDAT Beta Value Extraction (FIXED VERSION)
        logger.info("")
        logger.info("="*70)
        logger.info("STEP 2/4: IDAT BETA VALUE EXTRACTION (FIXED)")
        logger.info("="*70)

        result = subprocess.run([
            sys.executable,
            "/analysis/step2_idat_extractor_lowmem.py",
            "--idat-dir", str(idat_dir),
            "--snp-lookup", str(snp_lookup_file),
            "--output", str(beta_values_file)
        ], check=True, capture_output=False)

        # STEP 3: SNP Analysis
        logger.info("")
        logger.info("="*70)
        logger.info("STEP 3/4: SNP ANALYSIS")
        logger.info("="*70)

        result = subprocess.run([
            sys.executable,
            "/analysis/step3_snp_analyzer_lowmem.py",
            "--betas", str(beta_values_file),
            "--snp-lookup", str(snp_lookup_file),
            "--output", str(results_file)
        ], check=True, capture_output=False)

        # STEP 4: Report Generation
        logger.info("")
        logger.info("="*70)
        logger.info("STEP 4/4: REPORT GENERATION")
        logger.info("="*70)

        result = subprocess.run([
            sys.executable,
            "/analysis/step4_report_generator.py",
            "--results", str(results_file),
            "--output-dir", str(output_dir)
        ], check=True, capture_output=False)

        logger.info("")
        logger.info("="*70)
        logger.info("ANALYSIS COMPLETE!")
        logger.info("="*70)
        logger.info(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("")
        logger.info("Output Files:")
        logger.info(f"  - SNP Results:      {results_file}")
        logger.info(f"  - Analysis Report:  {output_dir / 'analysis_report.json'}")
        logger.info(f"  - Summary:          {output_dir / 'ANALYSIS_SUMMARY.txt'}")
        logger.info("")

        return 0

    except subprocess.CalledProcessError as e:
        logger.error(f"Step failed with exit code {e.returncode}")
        return 1
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 1


if __name__ == '__main__':
    sys.exit(main())
