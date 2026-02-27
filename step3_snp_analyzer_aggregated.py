#!/usr/bin/env python3
"""
STEP 3: SNP Analyzer - AGGREGATED VERSION
One row per SNP with statistics across all samples
"""
import logging
import sys
import json
from pathlib import Path
import pandas as pd
import numpy as np
import gc

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP3-AGG] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class SNPAnalyzerAggregated:
    """Analyze SNPs with one row per SNP (aggregated across samples)"""

    def __init__(self, beta_file, snp_lookup_file, output_file):
        self.beta_file = Path(beta_file)
        self.snp_lookup_file = Path(snp_lookup_file)
        self.output_file = Path(output_file)

    def run(self):
        """Analyze beta values and create SNP-wise output"""
        try:
            logger.info("="*70)
            logger.info("SNP ANALYZER - AGGREGATED VERSION (ONE SNP PER ROW)")
            logger.info("="*70)
            logger.info(f"Beta Values: {self.beta_file}")
            logger.info(f"SNP Lookup:  {self.snp_lookup_file}")
            logger.info(f"Output:      {self.output_file}")
            logger.info("")

            # Load SNP lookup
            logger.info("[1/4] Loading SNP metadata...")
            with open(self.snp_lookup_file, 'r', encoding='utf-8') as f:
                snp_lookup = json.load(f)
            logger.info(f"Loaded metadata for {len(snp_lookup):,} SNPs")

            # Discover samples and probes
            logger.info("\n[2/4] Discovering samples and probes...")
            sample_names = []
            probe_ids = set()

            with open(self.beta_file, 'r', encoding='utf-8') as f:
                f.readline()  # Skip "{"
                current_sample = None
                for line in f:
                    line = line.strip()
                    if line.startswith('"') and '": {' in line:
                        current_sample = line.split('"')[1]
                        sample_names.append(current_sample)
                        if len(sample_names) % 5 == 0:
                            logger.info(f"  Discovered {len(sample_names)} samples...")
                        continue
                    if line.startswith('"') and '":' in line and current_sample:
                        probe_id = line.split('"')[1]
                        probe_ids.add(probe_id)

            logger.info(f"Found {len(sample_names)} samples and {len(probe_ids):,} probes")
            probe_ids = sorted(probe_ids)

            # Prepare output
            self.output_file.parent.mkdir(exist_ok=True, parents=True)

            # Process in chunks
            logger.info("\n[3/4] Processing SNPs in chunks...")
            chunk_size = 10000
            total_snps = 0
            total_shifts = 0

            with open(self.output_file, 'w', encoding='utf-8') as out_f:
                # Write header - SNP-wise format
                header = 'snp_name,probe_id,chr,position,n_samples'
                # Add genotype counts
                header += ',n_AA,n_AB,n_BB,n_NC'
                # Add beta statistics
                header += ',mean_beta,median_beta,std_beta,min_beta,max_beta'
                # Add shift detection
                header += ',shift_score,has_shift'
                # Add individual sample genotypes (optional)
                for sample in sample_names:
                    header += f',{sample}_GT,{sample}_beta'
                header += '\n'
                out_f.write(header)

                for chunk_start in range(0, len(probe_ids), chunk_size):
                    chunk_end = min(chunk_start + chunk_size, len(probe_ids))
                    chunk_probes = set(probe_ids[chunk_start:chunk_end])

                    logger.info(f"  Processing SNPs {chunk_start:,} to {chunk_end:,}...")

                    # Load beta values for this chunk
                    chunk_betas = {sample: {} for sample in sample_names}

                    with open(self.beta_file, 'r', encoding='utf-8') as f:
                        f.readline()  # Skip "{"
                        current_sample = None
                        for line in f:
                            line = line.strip()
                            if line.startswith('"') and '": {' in line:
                                current_sample = line.split('"')[1]
                                continue
                            if line.startswith('"') and '":' in line and current_sample:
                                parts = line.split('"')
                                if len(parts) >= 3:
                                    probe_id = parts[1]
                                    if probe_id in chunk_probes:
                                        try:
                                            value_str = parts[2].replace(':', '').replace(',', '').strip()
                                            beta = float(value_str)
                                            chunk_betas[current_sample][probe_id] = beta
                                        except:
                                            pass

                    # Analyze each probe
                    for probe_id in sorted(chunk_probes):
                        # Get SNP info
                        snp_info = snp_lookup.get(probe_id, {})
                        snp_name = snp_info.get('name', probe_id)
                        chr_val = snp_info.get('chr', 'NA')
                        pos_val = snp_info.get('mapinfo', 'NA')

                        # Collect data across all samples
                        sample_data = []
                        genotype_counts = {'AA': 0, 'AB': 0, 'BB': 0, 'NC': 0}

                        for sample in sample_names:
                            if probe_id in chunk_betas[sample]:
                                beta = chunk_betas[sample][probe_id]

                                # Call genotype
                                if beta < 0.3:
                                    genotype = 'AA'
                                elif beta > 0.7:
                                    genotype = 'BB'
                                elif 0.3 <= beta <= 0.7:
                                    genotype = 'AB'
                                else:
                                    genotype = 'NC'

                                genotype_counts[genotype] += 1
                                sample_data.append({
                                    'sample': sample,
                                    'beta': beta,
                                    'genotype': genotype
                                })

                        # Skip if too few samples
                        if len(sample_data) < 3:
                            continue

                        # Calculate statistics
                        betas = [d['beta'] for d in sample_data]
                        mean_beta = np.mean(betas)
                        median_beta = np.median(betas)
                        std_beta = np.std(betas)
                        min_beta = np.min(betas)
                        max_beta = np.max(betas)

                        # Shift detection
                        has_shift = False
                        shift_score = 0.0

                        # High variance
                        if std_beta > 0.15:
                            has_shift = True
                            shift_score = std_beta

                        # Distance from expected clusters
                        distances = [abs(mean_beta - 0.0), abs(mean_beta - 0.5), abs(mean_beta - 1.0)]
                        min_distance = min(distances)
                        if min_distance > 0.2:
                            has_shift = True
                            shift_score = max(shift_score, min_distance)

                        # Write row
                        row = f'{snp_name},{probe_id},{chr_val},{pos_val},{len(sample_data)}'
                        row += f',{genotype_counts["AA"]},{genotype_counts["AB"]},{genotype_counts["BB"]},{genotype_counts["NC"]}'
                        row += f',{mean_beta:.6f},{median_beta:.6f},{std_beta:.6f},{min_beta:.6f},{max_beta:.6f}'
                        row += f',{shift_score:.4f},{int(has_shift)}'

                        # Add individual sample data
                        sample_dict = {d['sample']: d for d in sample_data}
                        for sample in sample_names:
                            if sample in sample_dict:
                                d = sample_dict[sample]
                                row += f',{d["genotype"]},{d["beta"]:.6f}'
                            else:
                                row += ',NA,NA'

                        row += '\n'
                        out_f.write(row)

                        total_snps += 1
                        if has_shift:
                            total_shifts += 1

                    # Free memory
                    del chunk_betas
                    gc.collect()

                    logger.info(f"    ✓ Chunk complete: {total_snps:,} SNPs processed")

            logger.info("")
            logger.info("[4/4] Creating summary statistics...")

            # Count lines in output
            with open(self.output_file, 'r') as f:
                line_count = sum(1 for line in f) - 1  # Subtract header

            logger.info("")
            logger.info("="*70)
            logger.info("STEP 3 COMPLETE - AGGREGATED FORMAT")
            logger.info("="*70)
            logger.info(f"SNPs analyzed: {line_count:,}")
            logger.info(f"Shifts detected: {total_shifts:,} ({100*total_shifts/line_count if line_count > 0 else 0:.1f}%)")
            logger.info(f"Samples per SNP: {len(sample_names)}")
            logger.info(f"Output file: {self.output_file}")
            logger.info(f"Output size: {self.output_file.stat().st_size / (1024*1024):.1f} MB")
            logger.info("")
            logger.info("Output format: One row per SNP with:")
            logger.info("  - SNP metadata (name, chr, position)")
            logger.info("  - Genotype counts (AA, AB, BB, NC)")
            logger.info("  - Beta statistics (mean, median, std, min, max)")
            logger.info("  - Shift detection (score, has_shift)")
            logger.info("  - Individual sample data (GT and beta for each sample)")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"SNP analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


def main():
    import argparse

    parser = argparse.ArgumentParser(description='SNP Analyzer - Aggregated Version')
    parser.add_argument('--betas', required=True, help='Beta values JSON from Step 2')
    parser.add_argument('--snp-lookup', required=True, help='SNP lookup JSON from Step 1')
    parser.add_argument('--output', required=True, help='Output CSV file')

    args = parser.parse_args()

    analyzer = SNPAnalyzerAggregated(
        beta_file=args.betas,
        snp_lookup_file=args.snp_lookup,
        output_file=args.output
    )

    success = analyzer.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
