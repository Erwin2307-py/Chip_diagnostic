#!/usr/bin/env python3
"""
Fast NovoScreen Analyzer - Optimized for large manifests
"""
import logging
import sys
from pathlib import Path
import pandas as pd
import numpy as np
import json

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class FastNovoScreenAnalyzer:
    """Fast analyzer optimized for NovoScreen with minimal memory usage"""

    def __init__(self, idat_dir, manifest_file, output_dir):
        self.idat_dir = Path(idat_dir)
        self.manifest_file = Path(manifest_file)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)

    def run(self):
        """Run fast analysis"""
        try:
            logger.info("="*70)
            logger.info("FAST NOVOSCREEN ANALYZER")
            logger.info("="*70)
            logger.info(f"IDAT: {self.idat_dir}")
            logger.info(f"Manifest: {self.manifest_file}")
            logger.info(f"Output: {self.output_dir}")
            logger.info("")

            # Step 1: Load manifest with chunking
            logger.info("[1/4] Loading SNP manifest...")
            snp_lookup = self._load_manifest_fast()
            if not snp_lookup:
                logger.error("Failed to load manifest!")
                return False
            logger.info(f"Loaded {len(snp_lookup)} SNP probes")

            # Step 2: Find IDAT files
            logger.info("\n[2/4] Finding IDAT files...")
            from mepylome import idat_basepaths
            basepaths = idat_basepaths(str(self.idat_dir))
            if len(basepaths) == 0:
                logger.error("No IDAT files found!")
                return False
            logger.info(f"Found {len(basepaths)} sample pairs")

            # Step 3: Extract intensities
            logger.info("\n[3/4] Extracting SNP data...")
            all_betas = self._extract_betas_fast(basepaths, snp_lookup)

            if len(all_betas) == 0:
                logger.error("No SNP data extracted!")
                return False

            # Step 4: Analyze
            logger.info(f"\n[4/4] Analyzing {len(snp_lookup)} SNPs...")
            betas_df = pd.DataFrame(all_betas).T
            results = self._analyze_shifts(betas_df, snp_lookup)

            # Save
            results_file = self.output_dir / "snp_results.csv"
            results.to_csv(results_file, index=False)
            logger.info(f"\n✅ Results saved: {results_file}")

            # Generate report
            self._generate_report(results)

            # Summary
            self._print_summary(results)
            return True

        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def _load_manifest_fast(self):
        """Load manifest with minimal memory - only SNPs"""
        try:
            # Find header
            with open(self.manifest_file, 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if line.startswith('IlmnID'):
                        skip_rows = i
                        break
                else:
                    logger.error("No header found in manifest")
                    return None

            # Load only SNP rows with chunking
            snp_lookup = {}
            chunk_num = 0

            for chunk in pd.read_csv(
                self.manifest_file,
                skiprows=skip_rows,
                usecols=['IlmnID', 'AddressA_ID', 'AddressB_ID', 'Name', 'Chr', 'MapInfo', 'SNP'],
                dtype={'Chr': str, 'MapInfo': 'Int64'},
                chunksize=10000,  # Process 10k rows at a time
                low_memory=True,
                encoding='utf-8',
                on_bad_lines='skip'
            ):
                chunk_num += 1
                logger.info(f"  Processing chunk {chunk_num} ({len(chunk)} rows)...")

                # Filter SNPs only
                snp_mask = chunk['SNP'].str.contains(r'\[.+/.+\]', na=False, regex=True)
                snp_chunk = chunk[snp_mask]

                for _, row in snp_chunk.iterrows():
                    snp_lookup[row['IlmnID']] = {
                        'name': row['Name'],
                        'chr': row['Chr'],
                        'pos': row['MapInfo'],
                        'snp': row['SNP'],
                        'address_a': row.get('AddressA_ID'),
                        'address_b': row.get('AddressB_ID')
                    }

                logger.info(f"    Found {len(snp_chunk)} SNPs in this chunk (total: {len(snp_lookup)})")

            return snp_lookup

        except Exception as e:
            logger.error(f"Error loading manifest: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    def _extract_betas_fast(self, basepaths, snp_lookup):
        """Extract betas with progress reporting"""
        from mepylome import IdatParser

        all_betas = {}

        for i, basepath in enumerate(basepaths, 1):
            sample_name = Path(basepath).name
            logger.info(f"  [{i}/{len(basepaths)}] {sample_name}...")

            try:
                red_idat = IdatParser(f"{basepath}_Red.idat")
                grn_idat = IdatParser(f"{basepath}_Grn.idat")

                sample_betas = {}
                processed = 0

                for probe_id, info in snp_lookup.items():
                    try:
                        addr_a = info.get('address_a')
                        addr_b = info.get('address_b')

                        if pd.isna(addr_a):
                            continue

                        if pd.isna(addr_b):
                            # Infinium I
                            red_int = red_idat.intensities.get(int(addr_a), 0)
                            if red_int > 100:
                                sample_betas[probe_id] = red_int / 10000.0
                        else:
                            # Infinium II
                            red_int = red_idat.intensities.get(int(addr_a), 0)
                            grn_int = grn_idat.intensities.get(int(addr_b), 0)

                            total = red_int + grn_int
                            if total > 100:
                                beta = grn_int / total
                                sample_betas[probe_id] = beta

                        processed += 1
                        if processed % 10000 == 0:
                            logger.info(f"    Processed {processed}/{len(snp_lookup)} probes...")
                    except:
                        continue

                all_betas[sample_name] = sample_betas
                logger.info(f"    ✓ Extracted {len(sample_betas)} SNP betas")

            except Exception as e:
                logger.warning(f"    ✗ Failed: {e}")
                continue

        return all_betas

    def _analyze_shifts(self, betas_df, snp_lookup):
        """Analyze for shifts"""
        results = []

        for i, probe_id in enumerate(betas_df.columns, 1):
            if i % 1000 == 0:
                logger.info(f"  Analyzed {i}/{len(betas_df.columns)} SNPs...")

            probe_betas = betas_df[probe_id].dropna()

            if len(probe_betas) < 3:
                continue

            mean_beta = probe_betas.mean()
            std_beta = probe_betas.std()

            # Detect shifts
            has_shift = False
            shift_score = 0.0

            if std_beta > 0.15:
                has_shift = True
                shift_score = std_beta

            distances = [abs(mean_beta - 0.0), abs(mean_beta - 0.5), abs(mean_beta - 1.0)]
            min_distance = min(distances)
            if min_distance > 0.2:
                has_shift = True
                shift_score = max(shift_score, min_distance)

            # Get info
            if probe_id in snp_lookup:
                info = snp_lookup[probe_id]
                results.append({
                    'probe_id': probe_id,
                    'snp_name': info.get('name', ''),
                    'chr': info.get('chr', ''),
                    'pos': info.get('pos', ''),
                    'snp_alleles': info.get('snp', ''),
                    'n_samples': len(probe_betas),
                    'mean_beta': mean_beta,
                    'std_beta': std_beta,
                    'has_shift': has_shift,
                    'shift_score': shift_score
                })

        return pd.DataFrame(results)

    def _generate_report(self, results):
        """Generate analysis report"""
        try:
            from analysis_report_generator import generate_analysis_report

            snp_results_file = self.output_dir / "snp_results.csv"
            report = generate_analysis_report(str(snp_results_file), str(self.output_dir))

            report_file = self.output_dir / "analysis_report.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)

            logger.info(f"✅ Analysis report: {report_file}")
        except Exception as e:
            logger.warning(f"Could not generate report: {e}")

    def _print_summary(self, results):
        """Print summary"""
        total_snps = len(results)

        if total_snps == 0:
            logger.warning("\n" + "="*70)
            logger.warning("NO SNP DATA")
            logger.warning("="*70)
            return

        shifted_snps = results['has_shift'].sum()
        shift_rate = (shifted_snps / total_snps * 100) if total_snps > 0 else 0

        logger.info("\n" + "="*70)
        logger.info("ANALYSIS COMPLETE")
        logger.info("="*70)
        logger.info(f"Total SNPs: {total_snps:,}")
        logger.info(f"SNPs with shifts: {shifted_snps:,} ({shift_rate:.2f}%)")
        logger.info(f"Output: {self.output_dir}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Fast NovoScreen Analyzer')
    parser.add_argument('--idat-dir', required=True)
    parser.add_argument('--manifest', required=True)
    parser.add_argument('--output', required=True)

    args = parser.parse_args()

    analyzer = FastNovoScreenAnalyzer(
        idat_dir=args.idat_dir,
        manifest_file=args.manifest,
        output_dir=args.output
    )

    success = analyzer.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
