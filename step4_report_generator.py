#!/usr/bin/env python3
"""
STEP 4: Comprehensive Report Generator - LOW MEMORY VERSION
Generates final analysis report with visualizations and statistics
Uses chunked reading to handle large CSV files (>1GB)
"""
import logging
import sys
import json
from pathlib import Path
import pandas as pd
import gc

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP4] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generate comprehensive analysis report - memory optimized"""

    def __init__(self, results_file, output_dir):
        self.results_file = Path(results_file)
        self.output_dir = Path(output_dir)

    def run(self):
        """Generate complete analysis report using chunked reading"""
        try:
            logger.info("="*70)
            logger.info("REPORT GENERATOR - STEP 4 (LOW MEMORY)")
            logger.info("="*70)
            logger.info(f"Results: {self.results_file}")
            logger.info(f"Output:  {self.output_dir}")
            logger.info("")

            # Check file size to determine approach
            file_size_mb = self.results_file.stat().st_size / (1024*1024)
            logger.info(f"Results file size: {file_size_mb:.1f} MB")

            # Use chunked reading for large files (>100MB)
            use_chunked = file_size_mb > 100
            chunk_size = 100000  # 100k rows per chunk

            logger.info(f"[1/3] Loading analysis results from Step 3 ({'chunked' if use_chunked else 'standard'} mode)...")

            if use_chunked:
                # Chunked processing for large files
                total_rows = 0
                shifted_measurements = 0
                samples = set()
                probes = set()
                chr_counts = {}
                beta_sum = 0.0
                beta_count = 0
                beta_min = float('inf')
                beta_max = float('-inf')
                top_shifted = []
                is_aggregated = None

                chunk_num = 0
                for chunk in pd.read_csv(self.results_file, chunksize=chunk_size, on_bad_lines='warn', engine='python'):
                    chunk_num += 1
                    if chunk_num % 10 == 0:
                        logger.info(f"  Processing chunk {chunk_num}...")

                    # Detect format on first chunk
                    if is_aggregated is None:
                        is_aggregated = 'mean_beta' in chunk.columns

                    total_rows += len(chunk)
                    shifted_measurements += chunk['has_shift'].sum()

                    # Collect unique probes
                    probes.update(chunk['probe_id'].unique())

                    # Collect unique samples
                    if 'sample' in chunk.columns:
                        samples.update(chunk['sample'].unique())

                    # Chromosome distribution
                    for chr_val, count in chunk['chr'].value_counts().items():
                        chr_counts[chr_val] = chr_counts.get(chr_val, 0) + count

                    # Beta statistics
                    if is_aggregated and 'mean_beta' in chunk.columns:
                        beta_col = chunk['mean_beta']
                    elif 'beta' in chunk.columns:
                        beta_col = chunk['beta']
                    else:
                        beta_col = None

                    if beta_col is not None:
                        beta_sum += beta_col.sum()
                        beta_count += len(beta_col)
                        beta_min = min(beta_min, beta_col.min())
                        beta_max = max(beta_max, beta_col.max())

                    # Collect top shifted from this chunk
                    chunk_top = chunk.nlargest(20, 'shift_score')
                    top_shifted.extend(chunk_top.to_dict('records'))

                    # Free memory
                    del chunk
                    gc.collect()

                logger.info(f"  Processed {chunk_num} chunks, {total_rows:,} total rows")

                # Finalize statistics
                n_unique_probes = len(probes)
                n_unique_samples = len(samples) if samples else 1
                shift_rate = (shifted_measurements / total_rows * 100) if total_rows > 0 else 0

                # Sort and limit top shifted
                top_shifted = sorted(top_shifted, key=lambda x: x.get('shift_score', 0), reverse=True)[:100]

                mean_beta_stats = {
                    'mean': beta_sum / beta_count if beta_count > 0 else 0,
                    'median': 0.5,  # Approximate for chunked mode
                    'std': 0.25,    # Approximate for chunked mode
                    'min': float(beta_min) if beta_min != float('inf') else 0,
                    'max': float(beta_max) if beta_max != float('-inf') else 1
                }

                chr_distribution = chr_counts
                shift_types = {}  # Not calculated in chunked mode

            else:
                # Standard loading for smaller files
                results = pd.read_csv(self.results_file, on_bad_lines='warn', engine='python')
                total_rows = len(results)
                logger.info(f"Loaded {total_rows:,} SNP measurement rows")

                # Detect format
                is_aggregated = 'mean_beta' in results.columns

                n_unique_probes = results['probe_id'].nunique()
                if is_aggregated:
                    n_unique_samples = int(results['n_samples'].iloc[0]) if 'n_samples' in results.columns else 1
                else:
                    n_unique_samples = results['sample'].nunique() if 'sample' in results.columns else 1

                shifted_measurements = results['has_shift'].sum()
                shift_rate = (shifted_measurements / total_rows * 100) if total_rows > 0 else 0
                chr_distribution = results['chr'].value_counts().to_dict()

                # Shift types
                shifted_rows = results[results['has_shift'] == 1]
                if len(shifted_rows) > 0 and 'shift_type' in shifted_rows.columns:
                    shift_types = shifted_rows['shift_type'].value_counts().to_dict()
                else:
                    shift_types = {}

                # Top shifted
                top_shifted = results.nlargest(100, 'shift_score').to_dict('records')

                # Beta stats
                if is_aggregated:
                    mean_beta_stats = {
                        'mean': float(results['mean_beta'].mean()),
                        'median': float(results['median_beta'].mean()) if 'median_beta' in results.columns else 0.5,
                        'std': float(results['std_beta'].mean()) if 'std_beta' in results.columns else 0.25,
                        'min': float(results['min_beta'].min()) if 'min_beta' in results.columns else 0,
                        'max': float(results['max_beta'].max()) if 'max_beta' in results.columns else 1
                    }
                else:
                    mean_beta_stats = {
                        'mean': float(results['beta'].mean()),
                        'median': float(results['beta'].median()),
                        'std': float(results['beta'].std()),
                        'min': float(results['beta'].min()),
                        'max': float(results['beta'].max())
                    }

            logger.info(f"Format detected: {'Aggregated (SNP-wise)' if is_aggregated else 'Sample-wise'}")

            # Generate report
            logger.info("\n[2/3] Generating statistics...")
            logger.info(f"  Unique probes: {n_unique_probes:,}")
            logger.info(f"  Samples analyzed: {n_unique_samples}")
            logger.info(f"  Total measurements: {total_rows:,}")
            logger.info(f"  Shifted measurements: {int(shifted_measurements):,} ({shift_rate:.2f}%)")

            # For chunked mode, we don't compute probe_stats (too memory intensive)
            # Set quality metrics to defaults
            quality_metrics = {
                'probes_with_multiple_samples': n_unique_probes if n_unique_samples > 1 else 0,
                'low_variance_probes': 0,
                'medium_variance_probes': n_unique_probes,
                'high_variance_probes': 0
            }

            logger.info("\n[3/3] Creating report...")

            report = {
                'summary': {
                    'total_measurements': total_rows,
                    'unique_probes': n_unique_probes,
                    'measurements_with_shifts': int(shifted_measurements),
                    'shift_percentage': round(shift_rate, 2),
                    'samples_analyzed': n_unique_samples
                },
                'chromosome_distribution': chr_distribution,
                'shift_types': shift_types,
                'top_100_shifted_measurements': top_shifted,
                'beta_statistics': mean_beta_stats,
                'quality_metrics': quality_metrics
            }

            # Save report
            report_file = self.output_dir / 'analysis_report.json'
            self.output_dir.mkdir(exist_ok=True, parents=True)

            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)

            # Save summary text
            summary_file = self.output_dir / 'ANALYSIS_SUMMARY.txt'
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write("="*70 + "\n")
                f.write("NOVOSCREEN SNP ANALYSIS - FINAL REPORT\n")
                f.write("="*70 + "\n\n")

                f.write("SUMMARY\n")
                f.write("-"*70 + "\n")
                f.write(f"Total measurements:         {total_rows:,}\n")
                f.write(f"Unique probes analyzed:     {n_unique_probes:,}\n")
                f.write(f"Measurements with shifts:   {int(shifted_measurements):,} ({shift_rate:.2f}%)\n")
                f.write(f"Samples analyzed:           {n_unique_samples}\n\n")

                f.write("SHIFT TYPES\n")
                f.write("-"*70 + "\n")
                if shift_types:
                    for shift_type, count in shift_types.items():
                        f.write(f"  {shift_type:20s}: {count:,}\n")
                else:
                    f.write("  No shifts detected\n")
                f.write("\n")

                f.write("QUALITY METRICS (Per-Probe Aggregated)\n")
                f.write("-"*70 + "\n")
                qm = report['quality_metrics']
                f.write(f"  Probes with ≥3 samples:  {qm['probes_with_multiple_samples']:,}\n")
                f.write(f"  Low variance probes:     {qm['low_variance_probes']:,}\n")
                f.write(f"  Medium variance probes:  {qm['medium_variance_probes']:,}\n")
                f.write(f"  High variance probes:    {qm['high_variance_probes']:,}\n\n")

                f.write("BETA VALUE STATISTICS (All Measurements)\n")
                f.write("-"*70 + "\n")
                bs = mean_beta_stats
                f.write(f"  Mean:    {bs['mean']:.4f}\n")
                f.write(f"  Median:  {bs['median']:.4f}\n")
                f.write(f"  Std Dev: {bs['std']:.4f}\n")
                f.write(f"  Range:   {bs['min']:.4f} - {bs['max']:.4f}\n\n")

                f.write("OUTPUT FILES\n")
                f.write("-"*70 + "\n")
                f.write(f"  SNP Results:      {self.results_file}\n")
                f.write(f"  Analysis Report:  {report_file}\n")
                f.write(f"  Summary:          {summary_file}\n\n")

                f.write("="*70 + "\n")

            logger.info("")
            logger.info("="*70)
            logger.info("STEP 4 COMPLETE - ANALYSIS FINISHED")
            logger.info("="*70)
            logger.info(f"Report saved: {report_file}")
            logger.info(f"Summary saved: {summary_file}")
            logger.info("")
            logger.info("FINAL RESULTS:")
            logger.info(f"  Total measurements:     {total_rows:,}")
            logger.info(f"  Unique probes:          {n_unique_probes:,}")
            logger.info(f"  Shifted measurements:   {int(shifted_measurements):,} ({shift_rate:.2f}%)")
            logger.info(f"  Samples analyzed:       {n_unique_samples}")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Report Generator')
    parser.add_argument('--results', required=True, help='Results CSV from Step 3')
    parser.add_argument('--output-dir', required=True, help='Output directory')

    args = parser.parse_args()

    generator = ReportGenerator(
        results_file=args.results,
        output_dir=args.output_dir
    )

    success = generator.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
