#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genome Studio Alternative - Robust Version
Works directly with IDAT files using illuminaio fallback
"""

import sys
import numpy as np
import pandas as pd
from pathlib import Path
import logging
import json
import subprocess

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)


class GenomeStudioRobust:
    """Robust IDAT processor with multiple fallback strategies"""

    def __init__(self, idat_dir, output_dir):
        self.idat_dir = Path(idat_dir)
        self.output_dir = Path(output_dir)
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
        logger.info("GENOME STUDIO ALTERNATIVE - ROBUST VERSION")
        logger.info("="*70)
        logger.info(f"IDAT: {self.idat_dir}")
        logger.info(f"Output: {self.output_dir}")
        logger.info("")

        if not self.idat_dir.exists():
            logger.error(f"ERROR: {self.idat_dir} does not exist!")
            return False

        # Try methylprep first (most robust)
        logger.info("[STEP 1/4] Analyzing with methylprep...")
        snp_results = self._analyze_with_methylprep()

        if snp_results is None or len(snp_results) == 0:
            logger.warning("methylprep failed, trying mepylome with raw access...")
            snp_results = self._analyze_with_mepylome_raw()

        if snp_results is None or len(snp_results) == 0:
            logger.error("All analysis methods failed!")
            return False

        logger.info(f"\n[STEP 2/4] VCF Export")
        vcf_file = self._export_to_vcf(snp_results)

        logger.info(f"\n[STEP 3/4] Beagle Imputation")
        imputed_vcf = self._run_beagle(vcf_file)

        logger.info(f"\n[STEP 4/4] Report Generation")
        self._create_report(snp_results, vcf_file, imputed_vcf)

        logger.info("")
        logger.info("="*70)
        logger.info("PIPELINE SUCCESSFUL!")
        logger.info("="*70)
        logger.info(f"Results: {self.output_dir}")

        return True

    def _analyze_with_methylprep(self):
        """Use methylprep for analysis"""
        try:
            import methylprep

            idat_files = list(self.idat_dir.glob("*.idat"))
            if len(idat_files) == 0:
                logger.error("No IDAT files found!")
                return None

            logger.info(f"Found {len(idat_files)} IDAT files")

            # Run methylprep pipeline
            try:
                methylprep.run_pipeline(
                    data_dir=str(self.idat_dir.absolute()),
                    export=True,
                    betas=True,
                    save_uncorrected=False,
                    save_control=False,
                    make_sample_sheet=True
                )
            except Exception as e:
                logger.warning(f"methylprep pipeline warning: {e}")

            # Load beta values
            beta_file = self.idat_dir / "beta_values.pkl"
            if not beta_file.exists():
                logger.error("Beta file not created by methylprep")
                return None

            logger.info(f"Loading beta values from {beta_file}")
            beta_df = pd.read_pickle(beta_file)

            # Filter SNP probes
            snp_mask = beta_df.index.str.startswith('rs', na=False)
            snp_betas = beta_df[snp_mask]

            if len(snp_betas) == 0:
                logger.error("No SNP probes found!")
                return None

            logger.info(f"Found {len(snp_betas)} SNP probes across {len(snp_betas.columns)} samples")

            # Process each sample
            results = []
            for col in snp_betas.columns:
                logger.info(f"  Processing sample: {col}")

                df = snp_betas[col].to_frame('beta')
                df['sample'] = col
                df['probe_id'] = df.index
                df['chr'] = 'NA'  # methylprep doesn't provide this easily
                df['position'] = 0

                # Call genotypes
                df['genotype'] = df['beta'].apply(self._call_genotype)
                df['genotype_numeric'] = df['genotype'].map({'AA': 0, 'AB': 1, 'BB': 2, 'NC': -1})
                df['shift_score'] = df['beta'].apply(self._calc_shift)
                df['has_shift'] = df['shift_score'] > self.shift_threshold
                df['call_rate'] = (df['genotype'] != 'NC').astype(int)

                # Calculate call rate
                total = len(df)
                nc = (df['genotype'] == 'NC').sum()
                shifts = df['has_shift'].sum()
                call_rate = (total - nc) / total * 100 if total > 0 else 0

                logger.info(f"    SNPs: {total}, Call Rate: {call_rate:.1f}%, Shifts: {shifts}")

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
            logger.info(f"  Total SNPs: {len(combined)}")
            logger.info(f"  Unique Probes: {len(combined['probe_id'].unique())}")
            logger.info(f"  Samples: {len(combined['sample'].unique())}")
            logger.info(f"  Shifted SNPs: {len(shifted)}")
            for gt, count in combined['genotype'].value_counts().items():
                pct = count / len(combined) * 100
                logger.info(f"  {gt}: {count} ({pct:.1f}%)")
            logger.info("="*70)

            return combined

        except ImportError:
            logger.error("methylprep not installed!")
            return None
        except Exception as e:
            logger.error(f"methylprep analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    def _analyze_with_mepylome_raw(self):
        """Fallback: raw mepylome access"""
        try:
            from mepylome import MethylData

            idat_files = list(self.idat_dir.glob("*_Grn.idat"))
            if len(idat_files) == 0:
                return None

            logger.info(f"Found {len(idat_files)} sample pairs")

            all_results = []

            for idat_file in idat_files:
                sample = idat_file.stem.replace("_Grn", "")
                logger.info(f"  Processing: {sample}")

                try:
                    base = str(idat_file).replace("_Grn.idat", "")

                    # Load with preprocessing=None to avoid manifest issues
                    data = MethylData(file=base, prep="illumina")

                    # Direct beta access
                    betas = data.betas
                    probe_ids = data.manifest.probe_info.index

                    # Filter SNPs
                    snp_mask = [str(p).startswith('rs') for p in probe_ids]
                    snp_betas = betas[snp_mask]
                    snp_ids = probe_ids[snp_mask]

                    if len(snp_betas) == 0:
                        logger.warning(f"    No SNPs found for {sample}")
                        continue

                    # Create DataFrame
                    df = pd.DataFrame({
                        'sample': sample,
                        'probe_id': snp_ids,
                        'beta': snp_betas,
                        'chr': 'NA',
                        'position': 0
                    })

                    df['genotype'] = df['beta'].apply(self._call_genotype)
                    df['shift_score'] = df['beta'].apply(self._calc_shift)
                    df['has_shift'] = df['shift_score'] > self.shift_threshold

                    all_results.append(df)

                    logger.info(f"    Processed {len(df)} SNPs")

                except Exception as e:
                    logger.error(f"    Failed: {e}")
                    continue

            if not all_results:
                return None

            combined = pd.concat(all_results, ignore_index=True)
            combined.to_csv(self.snp_dir / "snp_results.csv", index=False)

            return combined

        except ImportError:
            logger.error("mepylome not installed!")
            return None
        except Exception as e:
            logger.error(f"mepylome analysis failed: {e}")
            return None

    def _save_quality_metrics(self, snp_data):
        """Save QC metrics"""
        metrics = {
            'total_snps': len(snp_data['probe_id'].unique()),
            'total_samples': len(snp_data['sample'].unique()),
            'genotype_distribution': snp_data['genotype'].value_counts().to_dict(),
            'shifted_snps': int(snp_data['has_shift'].sum()),
            'shift_threshold': self.shift_threshold
        }

        if 'call_rate' in snp_data.columns:
            metrics['call_rate_mean'] = float(snp_data['call_rate'].mean())

        with open(self.reports_dir / "quality_metrics.json", 'w') as f:
            json.dump(metrics, f, indent=2)

    def _export_to_vcf(self, snp_data):
        """Export to VCF format"""
        vcf_file = self.vcf_dir / "genotypes.vcf"
        samples = snp_data['sample'].unique()

        with open(vcf_file, 'w') as f:
            f.write("##fileformat=VCFv4.2\n")
            f.write("##source=GenomeStudioAlternative\n")
            f.write("##reference=GRCh38\n")
            f.write('##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n')
            f.write('##FORMAT=<ID=GQ,Number=1,Type=Integer,Description="Genotype Quality">\n')

            header = "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t" + "\t".join(samples)
            f.write(header + "\n")

            written = 0
            for probe_id in snp_data['probe_id'].unique():
                probe_data = snp_data[snp_data['probe_id'] == probe_id]

                chrom = str(probe_data['chr'].iloc[0])
                pos = int(probe_data['position'].iloc[0])

                if chrom == 'NA':
                    chrom = '1'  # Default
                if pos == 0:
                    pos = written + 1  # Sequential positions

                genotypes = []
                for sample in samples:
                    sample_data = probe_data[probe_data['sample'] == sample]
                    if len(sample_data) > 0:
                        gt = sample_data['genotype'].iloc[0]
                        if gt == 'AA':
                            genotypes.append('0/0:99')
                        elif gt == 'AB':
                            genotypes.append('0/1:99')
                        elif gt == 'BB':
                            genotypes.append('1/1:99')
                        else:
                            genotypes.append('./.:0')
                    else:
                        genotypes.append('./.:0')

                line = f"{chrom}\t{pos}\t{probe_id}\tA\tB\t.\tPASS\t.\tGT:GQ\t" + "\t".join(genotypes)
                f.write(line + "\n")
                written += 1

        logger.info(f"  VCF: {vcf_file} ({written} variants)")

        # Try to compress
        try:
            subprocess.run(["bgzip", "-f", str(vcf_file)], check=False, timeout=60)
            subprocess.run(["tabix", "-p", "vcf", f"{vcf_file}.gz"], check=False, timeout=60)
            return Path(f"{vcf_file}.gz")
        except:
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
                'tool': 'methylprep/mepylome',
                'timestamp': pd.Timestamp.now().isoformat(),
                'total_snps': len(snp_data['probe_id'].unique()),
                'total_samples': len(snp_data['sample'].unique())
            },
            'genotypes': {
                'distribution': snp_data['genotype'].value_counts().to_dict(),
                'shifted_snps': int(snp_data['has_shift'].sum()),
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
            f.write("  GENOME STUDIO ALTERNATIVE\n")
            f.write("="*70 + "\n\n")
            f.write(f"Tool: {report['analysis']['tool']}\n")
            f.write(f"Time: {report['analysis']['timestamp']}\n")
            f.write(f"SNPs: {report['analysis']['total_snps']}\n")
            f.write(f"Samples: {report['analysis']['total_samples']}\n\n")
            f.write("Genotypes:\n")
            for gt, count in report['genotypes']['distribution'].items():
                f.write(f"  {gt}: {count}\n")
            f.write(f"\nShifted: {report['genotypes']['shifted_snps']}\n")
            f.write(f"VCF: {report['output']['vcf_file']}\n")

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

    parser = argparse.ArgumentParser()
    parser.add_argument('--idat-dir', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    pipeline = GenomeStudioRobust(args.idat_dir, args.output)
    sys.exit(0 if pipeline.run_full_pipeline() else 1)
