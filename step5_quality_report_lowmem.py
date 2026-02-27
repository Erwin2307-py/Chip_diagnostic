#!/usr/bin/env python3
"""
STEP 5: SNP Quality Report Generator - LOW MEMORY VERSION
Processes large datasets in chunks to avoid memory issues
"""
import logging
import sys
import argparse
import time
from pathlib import Path
import pandas as pd
import numpy as np

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP5-QUALITY] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class SNPQualityReporterLowMem:
    """Generate quality report with low memory usage"""

    def __init__(self, results_file, output_dir, total_samples=24, chunk_size=50000):
        self.results_file = Path(results_file)
        self.output_dir = Path(output_dir)
        self.total_samples = total_samples
        self.chunk_size = chunk_size

    def run(self):
        """Generate comprehensive SNP quality report"""
        try:
            logger.info("="*70)
            logger.info("SNP QUALITY REPORT GENERATOR - STEP 5 (LOW MEMORY)")
            logger.info("="*70)
            logger.info(f"Input:  {self.results_file}")
            logger.info(f"Output: {self.output_dir}")
            logger.info(f"Chunk size: {self.chunk_size:,}")
            logger.info("")

            # Prepare output directory
            self.output_dir.mkdir(exist_ok=True, parents=True)

            # Detect format
            logger.info("[1/5] Detecting file format...")
            sample_df = pd.read_csv(self.results_file, nrows=5, on_bad_lines='warn', engine='python')
            is_aggregated = 'mean_beta' in sample_df.columns
            logger.info(f"Format: {'Aggregated (SNP-wise)' if is_aggregated else 'Sample-wise'}")

            if is_aggregated:
                quality_df = self._analyze_aggregated_quality()
            else:
                quality_df = self._analyze_samplewise_quality_chunked()

            # Classify problems
            logger.info("\n[3/5] Classifying problematic SNPs...")
            quality_df = self._classify_problems(quality_df)

            # Save intermediate CSV (all quality metrics)
            logger.info("\n[4/5] Saving CSV files...")
            all_quality_file = self.output_dir / 'all_snps_quality.csv'
            quality_df.to_csv(all_quality_file, index=False)
            logger.info(f"  Saved: {all_quality_file}")

            # Filter problematic SNPs
            problematic = quality_df[quality_df['severity'] != 'OK'].copy()
            problematic_file = self.output_dir / 'problematic_snps.csv'
            problematic.to_csv(problematic_file, index=False)
            logger.info(f"  Saved: {problematic_file}")

            logger.info(f"\nFound {len(problematic):,} problematic SNPs:")
            logger.info(f"  Critical: {(quality_df['severity'] == 'KRITISCH').sum():,}")
            logger.info(f"  Warning:  {(quality_df['severity'] == 'WARNUNG').sum():,}")
            logger.info(f"  Notice:   {(quality_df['severity'] == 'AUFFÄLLIG').sum():,}")

            # Generate Excel report (only top problematic to save memory)
            logger.info("\n[5/5] Generating Excel report (top issues only)...")
            self._generate_excel_report_limited(quality_df, problematic)

            logger.info("")
            logger.info("="*70)
            logger.info("STEP 5 COMPLETE - QUALITY REPORT GENERATED")
            logger.info("="*70)
            logger.info(f"Excel Report: {self.output_dir / 'SNP_Quality_Report.xlsx'}")
            logger.info(f"CSV (All):    {all_quality_file}")
            logger.info(f"CSV (Issues): {problematic_file}")
            logger.info(f"Total SNPs analyzed:    {len(quality_df):,}")
            logger.info(f"Problematic SNPs found: {len(problematic):,} ({len(problematic)/len(quality_df)*100:.1f}%)")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"Quality report generation failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def _analyze_aggregated_quality(self):
        """Analyze quality metrics for aggregated data"""
        logger.info("\n[2/5] Analyzing aggregated quality metrics...")
        df = pd.read_csv(self.results_file, on_bad_lines='warn', engine='python')
        logger.info(f"  Loaded {len(df):,} SNP records")

        quality_data = []

        for idx, row in df.iterrows():
            if (idx + 1) % 10000 == 0:
                logger.info(f"  Processed {idx+1:,} / {len(df):,} SNPs...")

            n_samples = row.get('n_samples', 0)
            call_rate = n_samples / self.total_samples if self.total_samples > 0 else 0

            n_aa = row.get('n_AA', 0)
            n_ab = row.get('n_AB', 0)
            n_bb = row.get('n_BB', 0)
            n_nc = row.get('n_NC', 0)

            max_genotype = max(n_aa, n_ab, n_bb)
            is_monomorphic = max_genotype == n_samples and n_samples > 0

            quality_data.append({
                'snp_name': row.get('snp_name', row['probe_id']),
                'probe_id': row['probe_id'],
                'chr': row.get('chr', 'NA'),
                'position': row.get('position', 'NA'),
                'call_rate': call_rate,
                'n_samples': n_samples,
                'mean_beta': row.get('mean_beta', 0),
                'std_beta': row.get('std_beta', 0),
                'min_beta': row.get('min_beta', 0),
                'max_beta': row.get('max_beta', 0),
                'n_AA': n_aa,
                'n_AB': n_ab,
                'n_BB': n_bb,
                'n_NC': n_nc,
                'is_monomorphic': is_monomorphic,
                'shift_score': row.get('shift_score', 0),
                'has_shift': row.get('has_shift', 0)
            })

        return pd.DataFrame(quality_data)

    def _analyze_samplewise_quality_chunked(self):
        """Analyze sample-wise data in chunks to save memory"""
        logger.info("\n[2/5] Analyzing sample-wise quality metrics (chunked)...")

        # First pass: Count unique probes
        logger.info("  Pass 1: Counting unique probes...")
        probe_counts = {}
        chunk_num = 0

        for chunk in pd.read_csv(self.results_file, chunksize=self.chunk_size, on_bad_lines='warn', engine='python'):
            chunk_num += 1
            logger.info(f"    Chunk {chunk_num}: {len(chunk):,} rows")

            for probe_id in chunk['probe_id'].unique():
                probe_counts[probe_id] = probe_counts.get(probe_id, 0) + len(chunk[chunk['probe_id'] == probe_id])

        total_probes = len(probe_counts)
        logger.info(f"  Found {total_probes:,} unique probes")

        # Second pass: Calculate quality metrics per probe
        logger.info("  Pass 2: Calculating quality metrics...")

        quality_data = []
        probe_data = {}  # Temporary storage for each probe

        chunk_num = 0
        for chunk in pd.read_csv(self.results_file, chunksize=self.chunk_size, on_bad_lines='warn', engine='python'):
            chunk_num += 1
            logger.info(f"    Chunk {chunk_num}: {len(chunk):,} rows")

            # Group by probe within chunk
            for probe_id, group in chunk.groupby('probe_id'):
                if probe_id not in probe_data:
                    probe_data[probe_id] = {
                        'betas': [],
                        'genotypes': [],
                        'shifts': [],
                        'shift_scores': [],
                        'chr': group.iloc[0].get('chr', 'NA'),
                        'position': group.iloc[0].get('position', 'NA')
                    }

                probe_data[probe_id]['betas'].extend(group['beta'].values)
                probe_data[probe_id]['genotypes'].extend(group['genotype'].values)
                probe_data[probe_id]['shifts'].extend(group['has_shift'].values)
                probe_data[probe_id]['shift_scores'].extend(group['shift_score'].values)

            # Process completed probes (probes that we've seen all data for)
            completed_probes = []
            for probe_id, data in probe_data.items():
                if len(data['betas']) >= probe_counts[probe_id]:
                    completed_probes.append(probe_id)

            # Calculate metrics for completed probes
            for probe_id in completed_probes:
                data = probe_data[probe_id]

                betas = np.array(data['betas'])
                genotypes = pd.Series(data['genotypes'])

                n_samples = len(betas)
                call_rate = n_samples / self.total_samples if self.total_samples > 0 else 0

                genotype_counts = genotypes.value_counts()
                n_aa = genotype_counts.get('AA', 0)
                n_ab = genotype_counts.get('AB', 0)
                n_bb = genotype_counts.get('BB', 0)
                n_nc = genotype_counts.get('NC', 0)

                max_genotype = max(n_aa, n_ab, n_bb)
                is_monomorphic = max_genotype == n_samples and n_samples > 0

                quality_data.append({
                    'snp_name': probe_id,
                    'probe_id': probe_id,
                    'chr': data['chr'],
                    'position': data['position'],
                    'call_rate': call_rate,
                    'n_samples': n_samples,
                    'mean_beta': np.mean(betas),
                    'std_beta': np.std(betas),
                    'min_beta': np.min(betas),
                    'max_beta': np.max(betas),
                    'n_AA': n_aa,
                    'n_AB': n_ab,
                    'n_BB': n_bb,
                    'n_NC': n_nc,
                    'is_monomorphic': is_monomorphic,
                    'shift_score': np.mean(data['shift_scores']),
                    'has_shift': np.sum(data['shifts'])
                })

                # Remove from memory
                del probe_data[probe_id]

            if len(quality_data) % 10000 == 0 and len(quality_data) > 0:
                logger.info(f"      Processed {len(quality_data):,} / {total_probes:,} probes...")

        logger.info(f"  Completed: {len(quality_data):,} probes analyzed")
        return pd.DataFrame(quality_data)

    def _classify_problems(self, df):
        """Classify SNPs based on quality issues"""
        logger.info("  Classifying quality issues...")

        problems = []
        severities = []
        severity_codes = []

        for idx, row in df.iterrows():
            if (idx + 1) % 50000 == 0:
                logger.info(f"    Classified {idx+1:,} / {len(df):,} SNPs...")

            problem_list = []
            severity = 'OK'
            severity_code = 0

            # Check call rate
            if row['call_rate'] < 0.50:
                problem_list.append(f"Sehr niedrige Call Rate ({row['call_rate']*100:.1f}%)")
                severity = 'KRITISCH'
                severity_code = 3
            elif row['call_rate'] < 0.80:
                problem_list.append(f"Niedrige Call Rate ({row['call_rate']*100:.1f}%)")
                if severity_code < 2:
                    severity = 'WARNUNG'
                    severity_code = 2
            elif row['call_rate'] < 0.95:
                problem_list.append(f"Mäßige Call Rate ({row['call_rate']*100:.1f}%)")
                if severity_code < 1:
                    severity = 'AUFFÄLLIG'
                    severity_code = 1

            # Check variance
            if row['std_beta'] > 0.20:
                problem_list.append(f"Sehr hohe Varianz (std={row['std_beta']:.3f})")
                severity = 'KRITISCH'
                severity_code = 3
            elif row['std_beta'] > 0.15:
                problem_list.append(f"Hohe Varianz (std={row['std_beta']:.3f})")
                if severity_code < 2:
                    severity = 'WARNUNG'
                    severity_code = 2

            # Check monomorphic
            if row['is_monomorphic'] and row['n_samples'] >= 10:
                problem_list.append(f"Monomorph - keine Variation")
                if severity_code < 1:
                    severity = 'AUFFÄLLIG'
                    severity_code = 1

            # Check shift
            if row['has_shift'] > 0:
                shift_pct = (row['has_shift'] / row['n_samples'] * 100) if row['n_samples'] > 0 else 0
                if shift_pct > 50:
                    problem_list.append(f"Viele Shifts ({shift_pct:.0f}%)")
                    if severity_code < 2:
                        severity = 'WARNUNG'
                        severity_code = 2

            problems.append('; '.join(problem_list) if problem_list else 'Keine Probleme erkannt')
            severities.append(severity)
            severity_codes.append(severity_code)

        df['problem_type'] = problems
        df['severity'] = severities
        df['severity_code'] = severity_codes

        column_order = [
            'severity', 'snp_name', 'probe_id', 'chr', 'position',
            'call_rate', 'n_samples', 'problem_type',
            'std_beta', 'mean_beta', 'min_beta', 'max_beta',
            'n_AA', 'n_AB', 'n_BB', 'n_NC',
            'is_monomorphic', 'shift_score', 'has_shift', 'severity_code'
        ]

        return df[column_order]

    def _generate_excel_report_limited(self, quality_df, problematic):
        """Generate Excel report with limited data to avoid memory issues"""
        import time
        excel_file = self.output_dir / 'SNP_Quality_Report.xlsx'

        # Limit to top 10,000 problematic SNPs
        max_rows = 10000
        problematic_limited = problematic.sort_values(['severity_code', 'call_rate'], ascending=[False, True]).head(max_rows)

        logger.info(f"  Creating Excel with top {min(len(problematic), max_rows):,} issues...")

        # Try to delete old file if it exists (up to 3 attempts)
        for attempt in range(3):
            if excel_file.exists():
                try:
                    excel_file.unlink()
                    logger.info(f"  Deleted old Excel file")
                    break
                except PermissionError:
                    if attempt < 2:
                        logger.warning(f"  Excel file is locked, waiting 2 seconds... (attempt {attempt+1}/3)")
                        time.sleep(2)
                    else:
                        # Use alternative filename
                        from datetime import datetime
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        excel_file = self.output_dir / f'SNP_Quality_Report_{timestamp}.xlsx'
                        logger.warning(f"  ⚠ Original file is locked, using alternative: {excel_file.name}")
                        break

        try:
            with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
                # Sheet 1: Top problematic SNPs
                problematic_limited.to_excel(writer, sheet_name='Top Problematische SNPs', index=False)

                # Sheet 2: Summary statistics
                summary_df = self._generate_summary(quality_df)
                summary_df.to_excel(writer, sheet_name='Zusammenfassung', index=False)

                # Sheet 3: Problem categories
                problem_counts = quality_df[quality_df['severity'] != 'OK']['problem_type'].value_counts().reset_index()
                problem_counts.columns = ['Problem-Typ', 'Anzahl']
                problem_counts.head(50).to_excel(writer, sheet_name='Problem-Kategorien', index=False)

            logger.info(f"  ✓ Excel report created: {excel_file}")
            if len(problematic) > max_rows:
                logger.info(f"  Note: Excel contains top {max_rows:,} of {len(problematic):,} issues")
                logger.info(f"  Full list available in: problematic_snps.csv")

        except ImportError as e:
            logger.warning(f"  ⚠ openpyxl not available, skipping Excel report")
            logger.warning(f"  Install with: pip install openpyxl")
            logger.info(f"  CSV reports are still available:")
            logger.info(f"    - All SNPs:        all_snps_quality.csv")
            logger.info(f"    - Problematic SNPs: problematic_snps.csv")
        except Exception as e:
            logger.error(f"  ✗ Excel creation failed: {e}")
            logger.info(f"  CSV reports are still available:")
            logger.info(f"    - All SNPs:        all_snps_quality.csv")
            logger.info(f"    - Problematic SNPs: problematic_snps.csv")

    def _generate_summary(self, df):
        """Generate summary statistics"""
        total_snps = len(df)

        summary = [
            ['Metrik', 'Wert'],
            ['Gesamt analysierte SNPs', f'{total_snps:,}'],
            ['', ''],
            ['SCHWEREGRAD', ''],
            ['Kritische SNPs', f"{(df['severity'] == 'KRITISCH').sum():,} ({(df['severity'] == 'KRITISCH').sum()/total_snps*100:.1f}%)"],
            ['Warnungen', f"{(df['severity'] == 'WARNUNG').sum():,} ({(df['severity'] == 'WARNUNG').sum()/total_snps*100:.1f}%)"],
            ['Auffällig', f"{(df['severity'] == 'AUFFÄLLIG').sum():,} ({(df['severity'] == 'AUFFÄLLIG').sum()/total_snps*100:.1f}%)"],
            ['OK', f"{(df['severity'] == 'OK').sum():,} ({(df['severity'] == 'OK').sum()/total_snps*100:.1f}%)"],
            ['', ''],
            ['CALL RATE', ''],
            ['Durchschnittliche Call Rate', f"{df['call_rate'].mean()*100:.1f}%"],
            ['Median Call Rate', f"{df['call_rate'].median()*100:.1f}%"],
            ['SNPs mit Call Rate < 95%', f"{(df['call_rate'] < 0.95).sum():,}"],
            ['SNPs mit Call Rate < 80%', f"{(df['call_rate'] < 0.80).sum():,}"],
            ['', ''],
            ['VARIANZ', ''],
            ['Durchschnittliche Std', f"{df['std_beta'].mean():.4f}"],
            ['Median Std', f"{df['std_beta'].median():.4f}"],
            ['SNPs mit Std > 0.10', f"{(df['std_beta'] > 0.10).sum():,}"],
            ['SNPs mit Std > 0.15', f"{(df['std_beta'] > 0.15).sum():,}"],
            ['', ''],
            ['SONSTIGES', ''],
            ['Monomorphe SNPs', f"{df['is_monomorphic'].sum():,}"],
            ['SNPs mit Shifts', f"{(df['has_shift'] > 0).sum():,}"],
        ]

        return pd.DataFrame(summary)


def main():
    parser = argparse.ArgumentParser(description='SNP Quality Report Generator (Low Memory)')
    parser.add_argument('--results', required=True, help='SNP results CSV from Step 3')
    parser.add_argument('--output-dir', required=True, help='Output directory')
    parser.add_argument('--total-samples', type=int, default=24, help='Total number of samples expected')
    parser.add_argument('--chunk-size', type=int, default=50000, help='Chunk size for processing')

    args = parser.parse_args()

    reporter = SNPQualityReporterLowMem(
        results_file=args.results,
        output_dir=args.output_dir,
        total_samples=args.total_samples,
        chunk_size=args.chunk_size
    )

    success = reporter.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
