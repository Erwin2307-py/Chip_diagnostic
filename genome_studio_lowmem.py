#!/usr/bin/env python3
"""
Universal IDAT Analyzer
Works with both standard Illumina arrays (via methylprep) and custom arrays (via methylprep with custom manifest)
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
    handlers=[logging.StreamHandler(sys.stderr)]
)
logger = logging.getLogger(__name__)


class UniversalIDATAnalyzer:
    """Universal analyzer that works with any Illumina array"""

    def __init__(self, idat_dir, manifest_file, output_dir):
        self.idat_dir = Path(idat_dir)
        self.manifest_file = Path(manifest_file) if manifest_file else None
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)

    def run(self):
        """Run analysis with automatic array detection"""
        try:
            logger.info("="*70)
            logger.info("UNIVERSAL IDAT ANALYZER")
            logger.info("="*70)
            logger.info(f"IDAT: {self.idat_dir}")
            logger.info(f"Manifest: {self.manifest_file if self.manifest_file else 'AUTO-DETECT'}")
            logger.info(f"Output: {self.output_dir}")
            logger.info("")

            # Check if custom manifest provided
            if self.manifest_file and self._is_custom_array():
                logger.info("✓ Custom array detected (NovoScreen)")
                logger.info("  Using direct IDAT reading with mepylome")
                return self._run_methylprep_with_custom_manifest()
            else:
                # Use methylprep with auto-detection for standard arrays
                logger.info("✓ Using methylprep with auto-detection")
                logger.info("  methylprep will automatically detect array type and download manifest")
                return self._run_methylprep_analysis()

        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def _is_custom_array(self):
        """Detect if this is a custom array"""
        if not self.manifest_file or not self.manifest_file.exists():
            return False

        # Check manifest filename
        manifest_name = self.manifest_file.name.lower()
        if 'novoscreen' in manifest_name or 'custom' in manifest_name:
            return True

        # Check manifest content for custom markers
        try:
            with open(self.manifest_file, 'r', encoding='utf-8') as f:
                first_lines = ''.join([f.readline() for _ in range(20)])
                if 'NovoScreen' in first_lines or 'Custom' in first_lines:
                    return True
        except:
            pass

        return False

    def _run_methylprep_analysis(self):
        """Run analysis using methylprep for standard arrays (auto-download manifest)"""
        try:
            import methylprep

            logger.info("\n[STEP 1/3] Running methylprep pipeline (auto-download manifest)...")

            # Run methylprep with standard pipeline - will auto-download manifest
            methylprep.run_pipeline(
                data_dir=str(self.idat_dir.absolute()),
                export=True,
                betas=True,
                save_uncorrected=False,
                save_control=False,
                make_sample_sheet=True
            )

            logger.info("\n[STEP 2/3] Loading beta values...")

            # Load beta values
            beta_file = self.idat_dir / "beta_values.csv"
            if not beta_file.exists():
                logger.error("Beta values file not found!")
                return False

            betas = pd.read_csv(beta_file, index_col=0)
            logger.info(f"Loaded beta values: {betas.shape[0]} probes, {betas.shape[1]} samples")

            logger.info("\n[STEP 3/3] Analyzing SNPs and detecting shifts...")

            # Load SNP info from manifest if available for metadata
            snp_lookup = None
            if self.manifest_file and self.manifest_file.exists():
                snp_lookup = self._load_snp_info_from_manifest()

            # Filter SNPs and analyze (with or without SNP lookup)
            results = self._analyze_betas_for_shifts(betas, snp_lookup)

            # Save results
            results_file = self.output_dir / "snp_results.csv"
            results.to_csv(results_file, index=False)
            logger.info(f"\n✅ Results saved: {results_file}")

            # Generate detailed analysis report
            self._generate_analysis_report(results)

            # Summary
            self._print_summary(results)
            return True

        except Exception as e:
            logger.error(f"methylprep analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def _run_methylprep_with_custom_manifest(self):
        """Run analysis for custom arrays using mepylome (direct IDAT reading)"""
        try:
            from mepylome import IdatParser, idat_basepaths

            logger.info("\n[STEP 1/5] Loading custom manifest...")
            snp_lookup = self._load_custom_manifest()
            if not snp_lookup:
                logger.error("Failed to load manifest!")
                return False
            logger.info(f"Loaded {len(snp_lookup)} SNP probes")

            logger.info("\n[STEP 2/5] Reading IDAT files...")
            basepaths = idat_basepaths(str(self.idat_dir))
            if len(basepaths) == 0:
                logger.error("No IDAT files found!")
                return False
            logger.info(f"Found {len(basepaths)} sample pairs")

            logger.info("\n[STEP 3/5] Extracting intensities...")
            all_betas = {}

            for i, basepath in enumerate(basepaths, 1):
                sample_name = Path(basepath).name
                logger.info(f"  [{i}/{len(basepaths)}] Processing {sample_name}...")

                try:
                    red_idat = IdatParser(f"{basepath}_Red.idat")
                    grn_idat = IdatParser(f"{basepath}_Grn.idat")

                    sample_betas = {}
                    for probe_id, info in snp_lookup.items():
                        try:
                            addr_a = info.get('address_a')
                            addr_b = info.get('address_b')

                            # Infinium I: Only AddressA_ID (AddressB_ID is NaN)
                            # Infinium II: Both AddressA_ID and AddressB_ID
                            if pd.isna(addr_a):
                                continue

                            # Check if this is Infinium I (only addr_a) or Infinium II (both)
                            if pd.isna(addr_b):
                                # Infinium I: Only use Red channel (AddressA_ID)
                                red_int = red_idat.intensities.get(int(addr_a), 0)
                                if red_int > 100:  # Minimum intensity threshold
                                    # For Infinium I, beta = normalized red intensity
                                    # We'll use a simple approach: treat as binary (0 or 1)
                                    # In reality, we'd need the unmethylated reference
                                    sample_betas[probe_id] = red_int / 10000.0  # Normalize
                            else:
                                # Infinium II: Use both channels
                                red_int = red_idat.intensities.get(int(addr_a), 0)
                                grn_int = grn_idat.intensities.get(int(addr_b), 0)

                                total = red_int + grn_int
                                if total > 100:  # Minimum intensity threshold
                                    beta = grn_int / total
                                    sample_betas[probe_id] = beta
                        except:
                            continue

                    all_betas[sample_name] = sample_betas
                    logger.info(f"    Extracted {len(sample_betas)} SNP betas")

                except Exception as e:
                    logger.warning(f"    Failed: {e}")
                    continue

            if len(all_betas) == 0:
                logger.error("No samples could be processed!")
                return False

            logger.info(f"\n[STEP 4/5] Analyzing {len(snp_lookup)} SNPs...")

            # Convert to DataFrame
            betas_df = pd.DataFrame(all_betas).T

            logger.info("\n[STEP 5/5] Detecting shifts...")
            results = self._analyze_betas_for_shifts(betas_df, snp_lookup)

            # Save
            results_file = self.output_dir / "snp_results.csv"
            results.to_csv(results_file, index=False)
            logger.info(f"\n✅ Results saved: {results_file}")

            self._print_summary(results)
            return True

        except Exception as e:
            logger.error(f"Custom analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def _load_custom_manifest(self):
        """Load SNP information from custom manifest"""
        try:
            # Find header
            with open(self.manifest_file, 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if line.startswith('IlmnID'):
                        skip_rows = i
                        break
                else:
                    return None

            snp_lookup = {}
            for chunk in pd.read_csv(
                self.manifest_file,
                skiprows=skip_rows,
                usecols=['IlmnID', 'AddressA_ID', 'AddressB_ID', 'Name', 'Chr', 'MapInfo', 'SNP'],
                dtype={'Chr': str, 'MapInfo': 'Int64'},
                chunksize=50000,
                low_memory=True,
                encoding='utf-8',
                on_bad_lines='skip'
            ):
                snp_mask = chunk['SNP'].str.contains(r'\[.+/.+\]', na=False, regex=True)
                for _, row in chunk[snp_mask].iterrows():
                    snp_lookup[row['IlmnID']] = {
                        'name': row['Name'],
                        'chr': row['Chr'],
                        'pos': row['MapInfo'],
                        'snp': row['SNP'],
                        'address_a': row.get('AddressA_ID'),
                        'address_b': row.get('AddressB_ID')
                    }

            return snp_lookup

        except Exception as e:
            logger.error(f"Error loading manifest: {e}")
            return None

    def _load_snp_info_from_manifest(self):
        """Load SNP information from manifest for metadata"""
        try:
            # Find header
            with open(self.manifest_file, 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if line.startswith('IlmnID'):
                        skip_rows = i
                        break
                else:
                    return {}

            snp_lookup = {}
            for chunk in pd.read_csv(
                self.manifest_file,
                skiprows=skip_rows,
                usecols=['IlmnID', 'Name', 'Chr', 'MapInfo', 'SNP'],
                dtype={'Chr': str, 'MapInfo': 'Int64'},
                chunksize=50000,
                low_memory=True,
                encoding='utf-8',
                on_bad_lines='skip'
            ):
                snp_mask = chunk['SNP'].str.contains(r'\[.+/.+\]', na=False, regex=True)
                for _, row in chunk[snp_mask].iterrows():
                    snp_lookup[row['IlmnID']] = {
                        'name': row['Name'],
                        'chr': row['Chr'],
                        'pos': row['MapInfo'],
                        'snp': row['SNP']
                    }

            logger.info(f"Loaded metadata for {len(snp_lookup)} SNPs from manifest")
            return snp_lookup

        except Exception as e:
            logger.warning(f"Could not load SNP metadata: {e}")
            return {}

    def _analyze_betas_for_shifts(self, betas_df, snp_lookup=None):
        """Analyze beta values and detect shifts"""
        results = []

        # Get SNP probes (those with 'rs' prefix typically)
        if snp_lookup:
            # Use SNPs from manifest
            snp_probes = [p for p in betas_df.columns if p in snp_lookup]
        else:
            # Try to identify SNPs by name pattern
            snp_probes = [p for p in betas_df.columns if 'rs' in str(p).lower() or 'snp' in str(p).lower()]

        if len(snp_probes) == 0:
            # If no SNPs found by pattern, use all probes
            logger.warning("No SNP pattern found, analyzing all probes")
            snp_probes = betas_df.columns.tolist()

        logger.info(f"Analyzing {len(snp_probes)} SNP probes out of {len(betas_df.columns)} total probes")

        for probe_id in snp_probes:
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

            # Get SNP info
            if snp_lookup and probe_id in snp_lookup:
                info = snp_lookup[probe_id]
                snp_name = info.get('name', '')
                chr_val = info.get('chr', '')
                pos_val = info.get('pos', '')
                snp_alleles = info.get('snp', '')
            else:
                snp_name = probe_id
                chr_val = ''
                pos_val = ''
                snp_alleles = ''

            results.append({
                'probe_id': probe_id,
                'snp_name': snp_name,
                'chr': chr_val,
                'pos': pos_val,
                'snp_alleles': snp_alleles,
                'n_samples': len(probe_betas),
                'mean_beta': mean_beta,
                'std_beta': std_beta,
                'has_shift': has_shift,
                'shift_score': shift_score
            })

        return pd.DataFrame(results)

    def _generate_analysis_report(self, results):
        """Generate comprehensive analysis report"""
        try:
            logger.info("\n[REPORT] Generating detailed analysis report...")

            # Save results first (if not already saved)
            snp_results_file = self.output_dir / "snp_results.csv"

            # Generate report using the standalone generator
            from analysis_report_generator import generate_analysis_report

            report = generate_analysis_report(str(snp_results_file), str(self.output_dir))

            # Save report
            report_file = self.output_dir / "analysis_report.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)

            logger.info(f"✅ Analysis report saved: {report_file}")
            logger.info(f"   - Total SNPs: {report['total_snps']}")
            logger.info(f"   - Shifts detected: {report['snps_with_shifts']} ({report['shift_percentage']}%)")
            logger.info(f"   - IDAT problems: {len(report['idat_problems'])}")

        except Exception as e:
            logger.error(f"Failed to generate analysis report: {e}")
            import traceback
            logger.error(traceback.format_exc())

    def _print_summary(self, results):
        """Print analysis summary"""
        total_snps = len(results)

        if total_snps == 0:
            logger.warning(f"\n{'='*70}")
            logger.warning(f"NO SNP DATA EXTRACTED")
            logger.warning(f"{'='*70}")
            logger.warning("No SNPs were successfully analyzed")
            logger.warning("Check that manifest and IDATs are compatible")
            return

        shifted_snps = results['has_shift'].sum()
        shift_rate = (shifted_snps / total_snps * 100) if total_snps > 0 else 0

        logger.info(f"\n{'='*70}")
        logger.info(f"ANALYSIS COMPLETE")
        logger.info(f"{'='*70}")
        logger.info(f"Total SNPs analyzed: {total_snps:,}")
        logger.info(f"SNPs with shifts: {shifted_snps:,} ({shift_rate:.2f}%)")
        logger.info(f"Output directory: {self.output_dir}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Universal IDAT Analyzer')
    parser.add_argument('--idat-dir', required=True)
    parser.add_argument('--manifest', required=False, default=None)
    parser.add_argument('--output', required=True)

    args = parser.parse_args()

    analyzer = UniversalIDATAnalyzer(
        idat_dir=args.idat_dir,
        manifest_file=args.manifest,
        output_dir=args.output
    )

    success = analyzer.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
