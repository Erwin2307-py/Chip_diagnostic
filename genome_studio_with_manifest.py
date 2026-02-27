#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genome Studio Alternative - With Custom Manifest
Uses NovoScreen01 manifest directly
"""

import sys
import numpy as np
import pandas as pd
from pathlib import Path
import logging
import json
import subprocess
import struct

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)


class NovoScreenPipeline:
    """Pipeline using NovoScreen01 custom manifest"""

    def __init__(self, idat_dir, output_dir, manifest_file):
        self.idat_dir = Path(idat_dir)
        self.output_dir = Path(output_dir)
        self.manifest_file = Path(manifest_file)

        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.snp_dir = self.output_dir / "snp_analysis"
        self.vcf_dir = self.output_dir / "vcf_files"
        self.imputed_dir = self.output_dir / "imputed"
        self.reports_dir = self.output_dir / "reports"

        for d in [self.snp_dir, self.vcf_dir, self.imputed_dir, self.reports_dir]:
            d.mkdir(exist_ok=True)

        self.shift_threshold = 0.15
        self.min_call_rate = 0.95

    def run_full_pipeline(self):
        logger.info("="*70)
        logger.info("NOVOSCREEN01 SNP ANALYSIS PIPELINE")
        logger.info("="*70)
        logger.info(f"IDAT: {self.idat_dir}")
        logger.info(f"Manifest: {self.manifest_file}")
        logger.info(f"Output: {self.output_dir}")
        logger.info("")

        # Load manifest
        logger.info("[STEP 1/5] Loading Manifest...")
        manifest = self._load_manifest()
        if manifest is None:
            return False

        # Analyze with methylprep + manifest
        logger.info("\n[STEP 2/5] Analyzing IDAT files...")
        snp_results = self._analyze_with_methylprep(manifest)

        if snp_results is None or len(snp_results) == 0:
            logger.error("Analysis failed!")
            return False

        logger.info(f"\n[STEP 3/5] VCF Export")
        vcf_file = self._export_to_vcf(snp_results)

        logger.info(f"\n[STEP 4/5] Beagle Imputation")
        imputed_vcf = self._run_beagle(vcf_file)

        logger.info(f"\n[STEP 5/5] Report Generation")
        self._create_report(snp_results, vcf_file, imputed_vcf)

        logger.info("")
        logger.info("="*70)
        logger.info("PIPELINE SUCCESSFUL!")
        logger.info("="*70)
        logger.info(f"Results: {self.output_dir}")

        return True

    def _load_manifest(self):
        """Load NovoScreen01 manifest"""
        if not self.manifest_file.exists():
            logger.error(f"Manifest not found: {self.manifest_file}")
            return None

        try:
            logger.info(f"Reading: {self.manifest_file}")

            # Skip header lines until [Assay] section
            with open(self.manifest_file, 'r') as f:
                lines = f.readlines()

            # Find [Assay] section
            assay_start = None
            for i, line in enumerate(lines):
                if line.strip() == '[Assay]':
                    assay_start = i + 1
                    break

            if assay_start is None:
                logger.error("Could not find [Assay] section in manifest")
                return None

            # Read from [Assay] section - memory optimized
            # Only read columns we need
            usecols = ['IlmnID', 'Name', 'Chr', 'MapInfo', 'SNP']
            manifest = pd.read_csv(
                self.manifest_file,
                skiprows=assay_start,
                usecols=usecols,
                dtype={'Chr': str, 'MapInfo': 'Int64'},
                low_memory=True
            )

            logger.info(f"  Total probes: {len(manifest)}")

            # Filter SNP probes
            # NovoScreen format: SNP column has [A/G], [T/C], etc.
            snp_mask = manifest['SNP'].str.contains(r'\[.+/.+\]', na=False, regex=True)
            snp_manifest = manifest[snp_mask].copy()

            logger.info(f"  SNP probes: {len(snp_manifest)}")

            if len(snp_manifest) == 0:
                logger.error("No SNP probes found in manifest!")
                return None

            # Ensure required columns
            required_cols = ['IlmnID', 'Name', 'Chr', 'MapInfo', 'SNP']
            for col in required_cols:
                if col not in snp_manifest.columns:
                    logger.error(f"Missing column: {col}")
                    return None

            return snp_manifest

        except Exception as e:
            logger.error(f"Error loading manifest: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    def _analyze_with_methylprep(self, manifest):
        """Use methylprep with custom manifest"""
        try:
            import methylprep

            idat_files = list(self.idat_dir.glob("*.idat"))
            if len(idat_files) == 0:
                logger.error("No IDAT files found!")
                return None

            logger.info(f"Found {len(idat_files)} IDAT files")

            # Run methylprep pipeline with manifest
            try:
                logger.info("Running methylprep...")
                methylprep.run_pipeline(
                    data_dir=str(self.idat_dir.absolute()),
                    export=True,
                    betas=True,
                    save_uncorrected=False,
                    save_control=False,
                    make_sample_sheet=True,
                    manifest_filepath=str(self.manifest_file.absolute())
                )
                logger.info("methylprep completed")
            except Exception as e:
                logger.warning(f"methylprep pipeline issue: {e}")
                # Continue anyway - might have created beta file

            # Load beta values
            beta_file = self.idat_dir / "beta_values.pkl"
            if not beta_file.exists():
                logger.error(f"Beta file not created: {beta_file}")
                return None

            logger.info(f"Loading beta values from {beta_file}")
            beta_df = pd.read_pickle(beta_file)

            logger.info(f"Beta matrix: {beta_df.shape[0]} probes x {beta_df.shape[1]} samples")

            # Map probe IDs from beta_df to manifest
            # Create lookup from IlmnID to manifest info
            manifest_lookup = manifest.set_index('IlmnID')

            # Filter to probes in manifest
            common_probes = beta_df.index.intersection(manifest_lookup.index)
            logger.info(f"Common SNP probes: {len(common_probes)}")

            if len(common_probes) == 0:
                logger.error("No overlap between beta values and SNP manifest!")
                logger.info(f"Beta probes example: {beta_df.index[:5].tolist()}")
                logger.info(f"Manifest IDs example: {manifest_lookup.index[:5].tolist()}")
                return None

            snp_betas = beta_df.loc[common_probes]

            # Process each sample
            results = []
            for col in snp_betas.columns:
                logger.info(f"  Processing sample: {col}")

                sample_betas = snp_betas[col]

                # Build DataFrame with manifest info
                df_data = {
                    'sample': col,
                    'probe_id': sample_betas.index,
                    'beta': sample_betas.values
                }

                # Add manifest info
                df_data['chr'] = [manifest_lookup.loc[p, 'Chr'] if p in manifest_lookup.index else 'NA'
                                  for p in sample_betas.index]
                df_data['position'] = [manifest_lookup.loc[p, 'MapInfo'] if p in manifest_lookup.index else 0
                                       for p in sample_betas.index]
                df_data['snp'] = [manifest_lookup.loc[p, 'SNP'] if p in manifest_lookup.index else 'NA'
                                  for p in sample_betas.index]
                df_data['name'] = [manifest_lookup.loc[p, 'Name'] if p in manifest_lookup.index else 'NA'
                                   for p in sample_betas.index]

                df = pd.DataFrame(df_data)

                # Call genotypes
                df['genotype'] = df['beta'].apply(self._call_genotype)
                df['genotype_numeric'] = df['genotype'].map({'AA': 0, 'AB': 1, 'BB': 2, 'NC': -1})
                df['shift_score'] = df['beta'].apply(self._calc_shift)
                df['has_shift'] = df['shift_score'] > self.shift_threshold
                df['call_rate'] = (df['genotype'] != 'NC').astype(int)

                # Calculate statistics
                total = len(df)
                nc = (df['genotype'] == 'NC').sum()
                shifts = df['has_shift'].sum()
                call_rate = (total - nc) / total * 100 if total > 0 else 0

                logger.info(f"    SNPs: {total}, Call Rate: {call_rate:.1f}%, Shifts: {shifts}")
                logger.info(f"    AA={((df['genotype']=='AA').sum())}, "
                           f"AB={((df['genotype']=='AB').sum())}, "
                           f"BB={((df['genotype']=='BB').sum())}, "
                           f"NC={nc}")

                results.append(df)

            # Combine results
            combined = pd.concat(results, ignore_index=True)

            # Save results
            combined.to_csv(self.snp_dir / "snp_results.csv", index=False)
            logger.info(f"Saved: {self.snp_dir / 'snp_results.csv'}")

            shifted = combined[combined['has_shift']]
            if len(shifted) > 0:
                shifted.to_csv(self.snp_dir / "shifted_snps.csv", index=False)
                logger.info(f"Saved: {self.snp_dir / 'shifted_snps.csv'} ({len(shifted)} shifts)")

            self._save_quality_metrics(combined)

            # Summary
            logger.info("")
            logger.info("="*70)
            logger.info("SUMMARY:")
            logger.info(f"  Total SNP calls: {len(combined)}")
            logger.info(f"  Unique Probes: {len(combined['probe_id'].unique())}")
            logger.info(f"  Samples: {len(combined['sample'].unique())}")
            logger.info(f"  Shifted SNPs: {len(shifted)} ({len(shifted)/len(combined)*100:.1f}%)")

            for gt, count in combined['genotype'].value_counts().items():
                pct = count / len(combined) * 100
                logger.info(f"  {gt}: {count} ({pct:.1f}%)")

            logger.info("="*70)

            return combined

        except ImportError:
            logger.error("methylprep not installed!")
            return None
        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    def _save_quality_metrics(self, snp_data):
        """Save QC metrics"""
        metrics = {
            'total_snps': len(snp_data),
            'unique_probes': len(snp_data['probe_id'].unique()),
            'total_samples': len(snp_data['sample'].unique()),
            'genotype_distribution': snp_data['genotype'].value_counts().to_dict(),
            'shifted_snps': int(snp_data['has_shift'].sum()),
            'shift_percentage': float(snp_data['has_shift'].sum() / len(snp_data) * 100),
            'shift_threshold': self.shift_threshold
        }

        if 'call_rate' in snp_data.columns:
            metrics['call_rate_mean'] = float(snp_data['call_rate'].mean())

        # Per-sample statistics
        sample_stats = {}
        for sample in snp_data['sample'].unique():
            sample_data = snp_data[snp_data['sample'] == sample]
            total = len(sample_data)
            nc = (sample_data['genotype'] == 'NC').sum()
            shifts = sample_data['has_shift'].sum()

            sample_stats[str(sample)] = {
                'total_snps': int(total),
                'call_rate': float((total - nc) / total * 100) if total > 0 else 0,
                'shifts': int(shifts),
                'shift_rate': float(shifts / total * 100) if total > 0 else 0
            }

        metrics['per_sample'] = sample_stats

        with open(self.reports_dir / "quality_metrics.json", 'w') as f:
            json.dump(metrics, f, indent=2)

        logger.info(f"Saved: {self.reports_dir / 'quality_metrics.json'}")

    def _export_to_vcf(self, snp_data):
        """Export to VCF format"""
        vcf_file = self.vcf_dir / "genotypes.vcf"
        samples = sorted(snp_data['sample'].unique())

        with open(vcf_file, 'w') as f:
            f.write("##fileformat=VCFv4.2\n")
            f.write("##source=NovoScreen01Pipeline\n")
            f.write("##reference=GRCh38\n")
            f.write('##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n')
            f.write('##FORMAT=<ID=GQ,Number=1,Type=Integer,Description="Genotype Quality">\n')
            f.write('##FORMAT=<ID=BT,Number=1,Type=Float,Description="Beta Value">\n')

            header = "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t" + "\t".join(samples)
            f.write(header + "\n")

            written = 0
            for probe_id in sorted(snp_data['probe_id'].unique()):
                probe_data = snp_data[snp_data['probe_id'] == probe_id]

                chrom = str(probe_data['chr'].iloc[0])
                pos = int(probe_data['position'].iloc[0]) if pd.notna(probe_data['position'].iloc[0]) else 0

                # Clean chromosome name
                chrom = str(chrom).replace('chr', '')
                if chrom == 'NA' or chrom == 'nan':
                    chrom = '0'  # Unknown
                if pos == 0:
                    pos = written + 1  # Sequential positions

                # Extract alleles from SNP field if available
                snp_field = probe_data['snp'].iloc[0] if 'snp' in probe_data.columns else 'NA'
                ref, alt = 'A', 'B'  # Default
                if pd.notna(snp_field) and '[' in str(snp_field):
                    try:
                        alleles = str(snp_field).split('[')[1].split(']')[0].split('/')
                        if len(alleles) == 2:
                            ref, alt = alleles[0], alleles[1]
                    except:
                        pass

                genotypes = []
                for sample in samples:
                    sample_data = probe_data[probe_data['sample'] == sample]
                    if len(sample_data) > 0:
                        gt = sample_data['genotype'].iloc[0]
                        beta = sample_data['beta'].iloc[0]

                        if gt == 'AA':
                            gt_str = '0/0:99'
                        elif gt == 'AB':
                            gt_str = '0/1:99'
                        elif gt == 'BB':
                            gt_str = '1/1:99'
                        else:
                            gt_str = './.:0'

                        # Add beta value
                        if pd.notna(beta):
                            gt_str += f":{beta:.3f}"
                        else:
                            gt_str += ":."

                        genotypes.append(gt_str)
                    else:
                        genotypes.append('./.:0:.')

                line = f"{chrom}\t{pos}\t{probe_id}\t{ref}\t{alt}\t.\tPASS\t.\tGT:GQ:BT\t" + "\t".join(genotypes)
                f.write(line + "\n")
                written += 1

        logger.info(f"  VCF: {vcf_file} ({written} variants)")

        # Try to compress
        try:
            subprocess.run(["bgzip", "-f", str(vcf_file)], check=False, timeout=60)
            subprocess.run(["tabix", "-p", "vcf", f"{vcf_file}.gz"], check=False, timeout=60)
            compressed = Path(f"{vcf_file}.gz")
            if compressed.exists():
                logger.info(f"  Compressed: {compressed}")
                return compressed
        except:
            pass

        return vcf_file

    def _run_beagle(self, vcf_file):
        """Run Beagle imputation"""
        beagle_jar = "/opt/tools/beagle.jar"

        if not Path(beagle_jar).exists():
            logger.warning("Beagle not found - skipping imputation")
            return None

        logger.info("Running Beagle imputation...")

        try:
            cmd = ["java", "-Xmx4g", "-jar", beagle_jar,
                  f"gt={vcf_file}", f"out={self.imputed_dir / 'imputed'}", "nthreads=4"]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

            if result.returncode == 0:
                imputed_vcf = Path(f"{self.imputed_dir / 'imputed'}.vcf.gz")
                if imputed_vcf.exists():
                    logger.info(f"  Imputed: {imputed_vcf}")
                    return imputed_vcf
        except Exception as e:
            logger.error(f"  Beagle failed: {e}")

        return None

    def _create_report(self, snp_data, vcf_file, imputed_vcf):
        """Generate final report"""
        report = {
            'analysis': {
                'tool': 'NovoScreen01_Pipeline',
                'manifest': str(self.manifest_file),
                'timestamp': pd.Timestamp.now().isoformat(),
                'total_snp_calls': len(snp_data),
                'unique_probes': len(snp_data['probe_id'].unique()),
                'total_samples': len(snp_data['sample'].unique())
            },
            'genotypes': {
                'distribution': snp_data['genotype'].value_counts().to_dict(),
                'shifted_snps': int(snp_data['has_shift'].sum()),
                'shift_percentage': float(snp_data['has_shift'].sum() / len(snp_data) * 100),
                'shift_threshold': self.shift_threshold
            },
            'output': {
                'vcf_file': str(vcf_file) if vcf_file else None,
                'imputed_vcf': str(imputed_vcf) if imputed_vcf else None,
                'results_directory': str(self.output_dir)
            }
        }

        with open(self.reports_dir / "final_report.json", 'w') as f:
            json.dump(report, f, indent=2)

        with open(self.reports_dir / "final_report.txt", 'w') as f:
            f.write("="*70 + "\n")
            f.write("  NOVOSCREEN01 SNP ANALYSIS\n")
            f.write("="*70 + "\n\n")
            f.write(f"Manifest: {report['analysis']['manifest']}\n")
            f.write(f"Time: {report['analysis']['timestamp']}\n")
            f.write(f"Total SNP Calls: {report['analysis']['total_snp_calls']}\n")
            f.write(f"Unique Probes: {report['analysis']['unique_probes']}\n")
            f.write(f"Samples: {report['analysis']['total_samples']}\n\n")
            f.write("Genotypes:\n")
            for gt, count in report['genotypes']['distribution'].items():
                pct = count / report['analysis']['total_snp_calls'] * 100
                f.write(f"  {gt}: {count} ({pct:.1f}%)\n")
            f.write(f"\nShifted SNPs: {report['genotypes']['shifted_snps']} ")
            f.write(f"({report['genotypes']['shift_percentage']:.1f}%)\n")
            f.write(f"VCF: {report['output']['vcf_file']}\n")
            if report['output']['imputed_vcf']:
                f.write(f"Imputed VCF: {report['output']['imputed_vcf']}\n")

        logger.info(f"Saved: {self.reports_dir / 'final_report.txt'}")

    def _call_genotype(self, beta):
        """Call genotype from beta value"""
        if pd.isna(beta):
            return "NC"
        if beta < 0.3:
            return "AA"
        elif beta > 0.7:
            return "BB"
        return "AB"

    def _calc_shift(self, beta):
        """Calculate shift score"""
        if pd.isna(beta):
            return 0.0
        return min(abs(beta - 0.0), abs(beta - 0.5), abs(beta - 1.0))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="NovoScreen01 SNP Analysis Pipeline")
    parser.add_argument('--idat-dir', required=True, help='Directory with IDAT files')
    parser.add_argument('--output', required=True, help='Output directory')
    parser.add_argument('--manifest', required=True, help='Path to NovoScreen01 manifest CSV file')
    args = parser.parse_args()

    pipeline = NovoScreenPipeline(args.idat_dir, args.output, args.manifest)
    sys.exit(0 if pipeline.run_full_pipeline() else 1)
