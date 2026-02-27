#!/usr/bin/env python3
"""
NovoScreen Analysis Pipeline Orchestrator
Coordinates the 4-step analysis pipeline with proper error handling and logging
"""
import logging
import sys
import subprocess
from pathlib import Path
import time
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [ORCHESTRATOR] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class PipelineOrchestrator:
    """Orchestrates the complete 4-step analysis pipeline"""

    def __init__(self, idat_dir, manifest_file, output_dir, temp_dir):
        self.idat_dir = Path(idat_dir)
        self.manifest_file = Path(manifest_file)
        self.output_dir = Path(output_dir)
        self.temp_dir = Path(temp_dir)

        # Create directories
        self.output_dir.mkdir(exist_ok=True, parents=True)
        self.temp_dir.mkdir(exist_ok=True, parents=True)

        # Intermediate files
        self.snp_lookup_file = self.temp_dir / 'snp_lookup.json'
        self.beta_values_file = self.temp_dir / 'beta_values.json'
        self.results_file = self.output_dir / 'snp_results.csv'

    def run_step(self, step_num, step_name, command):
        """Run a pipeline step with error handling"""
        logger.info("")
        logger.info("="*70)
        logger.info(f"STARTING STEP {step_num}: {step_name}")
        logger.info("="*70)
        logger.info(f"Command: {' '.join(command)}")
        logger.info("")

        start_time = time.time()

        try:
            result = subprocess.run(
                command,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding='utf-8'
            )

            # Print output
            print(result.stdout)

            elapsed = time.time() - start_time
            logger.info("")
            logger.info(f"✓ Step {step_num} completed successfully in {elapsed:.1f} seconds")
            logger.info("")

            return True

        except subprocess.CalledProcessError as e:
            elapsed = time.time() - start_time
            logger.error(f"✗ Step {step_num} FAILED after {elapsed:.1f} seconds")
            logger.error(f"Exit code: {e.returncode}")
            logger.error(f"Output:\n{e.output}")
            return False

        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"✗ Step {step_num} FAILED after {elapsed:.1f} seconds")
            logger.error(f"Error: {e}")
            return False

    def run(self):
        """Execute the complete pipeline"""
        try:
            pipeline_start = time.time()

            logger.info("="*70)
            logger.info("NOVOSCREEN ANALYSIS PIPELINE")
            logger.info("="*70)
            logger.info(f"IDAT Directory:   {self.idat_dir}")
            logger.info(f"Manifest File:    {self.manifest_file}")
            logger.info(f"Output Directory: {self.output_dir}")
            logger.info(f"Temp Directory:   {self.temp_dir}")
            logger.info(f"Start Time:       {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            logger.info("")

            # STEP 1: Manifest Preprocessing
            if not self.run_step(
                step_num=1,
                step_name="Manifest Preprocessing",
                command=[
                    sys.executable,
                    "step1_manifest_preprocessor.py",
                    "--manifest", str(self.manifest_file),
                    "--output", str(self.snp_lookup_file)
                ]
            ):
                logger.error("Pipeline ABORTED at Step 1")
                return False

            # STEP 2: IDAT Beta Value Extraction
            if not self.run_step(
                step_num=2,
                step_name="IDAT Beta Value Extraction",
                command=[
                    sys.executable,
                    "step2_idat_extractor.py",
                    "--idat-dir", str(self.idat_dir),
                    "--snp-lookup", str(self.snp_lookup_file),
                    "--output", str(self.beta_values_file)
                ]
            ):
                logger.error("Pipeline ABORTED at Step 2")
                return False

            # STEP 3: SNP Analysis
            if not self.run_step(
                step_num=3,
                step_name="SNP Shift Analysis",
                command=[
                    sys.executable,
                    "step3_snp_analyzer.py",
                    "--betas", str(self.beta_values_file),
                    "--snp-lookup", str(self.snp_lookup_file),
                    "--output", str(self.results_file)
                ]
            ):
                logger.error("Pipeline ABORTED at Step 3")
                return False

            # STEP 4: Report Generation
            if not self.run_step(
                step_num=4,
                step_name="Report Generation",
                command=[
                    sys.executable,
                    "step4_report_generator.py",
                    "--results", str(self.results_file),
                    "--output-dir", str(self.output_dir)
                ]
            ):
                logger.error("Pipeline ABORTED at Step 4")
                return False

            # Pipeline completed
            total_elapsed = time.time() - pipeline_start

            logger.info("")
            logger.info("="*70)
            logger.info("PIPELINE COMPLETED SUCCESSFULLY")
            logger.info("="*70)
            logger.info(f"Total Time: {total_elapsed/60:.1f} minutes")
            logger.info(f"End Time:   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            logger.info("")
            logger.info("OUTPUT FILES:")
            logger.info(f"  - SNP Results:      {self.results_file}")
            logger.info(f"  - Analysis Report:  {self.output_dir / 'analysis_report.json'}")
            logger.info(f"  - Summary:          {self.output_dir / 'ANALYSIS_SUMMARY.txt'}")
            logger.info("")
            logger.info("INTERMEDIATE FILES (can be deleted):")
            logger.info(f"  - SNP Lookup:       {self.snp_lookup_file}")
            logger.info(f"  - Beta Values:      {self.beta_values_file}")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"Pipeline orchestration failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


def main():
    import argparse

    parser = argparse.ArgumentParser(description='NovoScreen Analysis Pipeline Orchestrator')
    parser.add_argument('--idat-dir', required=True, help='IDAT directory')
    parser.add_argument('--manifest', required=True, help='Manifest CSV file')
    parser.add_argument('--output', required=True, help='Output directory')
    parser.add_argument('--temp', default='temp', help='Temporary directory (default: temp)')

    args = parser.parse_args()

    orchestrator = PipelineOrchestrator(
        idat_dir=args.idat_dir,
        manifest_file=args.manifest,
        output_dir=args.output,
        temp_dir=args.temp
    )

    success = orchestrator.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
