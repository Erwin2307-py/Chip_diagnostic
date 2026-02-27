#!/usr/bin/env python3
"""
NovoScreen to DRAGENA-compatible VCF Generator
Converts NovoScreen01 Illumina manifest to VCF format for DRAGENA
"""
import logging
import sys
from pathlib import Path
import pandas as pd
from datetime import datetime
import gzip

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)


class NovoScreenVCFGenerator:
    """Generate DRAGENA-compatible VCF from NovoScreen manifest"""

    def __init__(self, manifest_file, output_vcf):
        self.manifest_file = Path(manifest_file)
        self.output_vcf = Path(output_vcf)
        self.manifest_df = None

    def load_manifest(self):
        """Load NovoScreen manifest CSV"""
        logger.info(f"Loading manifest: {self.manifest_file}")

        # Find header line
        with open(self.manifest_file, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f):
                if line.startswith('IlmnID'):
                    skip_rows = i
                    break
            else:
                logger.error("Could not find manifest header (IlmnID)")
                return False

        # Load manifest
        try:
            self.manifest_df = pd.read_csv(
                self.manifest_file,
                skiprows=skip_rows,
                dtype={'Chr': str, 'MapInfo': 'Int64'},
                low_memory=False,
                encoding='utf-8',
                on_bad_lines='skip'
            )

            logger.info(f"Loaded {len(self.manifest_df):,} probes from manifest")

            # Filter SNPs only (those with [A/B] notation)
            snp_mask = self.manifest_df['SNP'].str.contains(r'\[.+/.+\]', na=False, regex=True)
            self.manifest_df = self.manifest_df[snp_mask].copy()

            logger.info(f"Filtered to {len(self.manifest_df):,} SNP probes")
            return True

        except Exception as e:
            logger.error(f"Failed to load manifest: {e}")
            return False

    def parse_snp_alleles(self, snp_string):
        """Parse SNP alleles from [A/B] notation"""
        # Extract alleles from [A/B] format
        import re
        match = re.search(r'\[(.)/(.)\]', snp_string)
        if match:
            return match.group(1), match.group(2)
        return None, None

    def generate_vcf(self):
        """Generate VCF file"""
        if self.manifest_df is None or len(self.manifest_df) == 0:
            logger.error("No SNP data to generate VCF")
            return False

        logger.info(f"Generating VCF: {self.output_vcf}")

        try:
            # Determine if output should be gzipped
            use_gzip = self.output_vcf.suffix == '.gz'

            if use_gzip:
                f = gzip.open(self.output_vcf, 'wt', encoding='utf-8')
            else:
                f = open(self.output_vcf, 'w', encoding='utf-8')

            # Write VCF header
            f.write("##fileformat=VCFv4.2\n")
            f.write(f"##fileDate={datetime.now().strftime('%Y%m%d')}\n")
            f.write(f"##source=NovoScreen01_to_VCF_Converter\n")
            f.write(f"##reference=GRCh38\n")
            f.write("##INFO=<ID=RS,Number=1,Type=String,Description=\"dbSNP ID\">\n")
            f.write("##INFO=<ID=PROBE,Number=1,Type=String,Description=\"Illumina Probe ID\">\n")
            f.write("##INFO=<ID=NAME,Number=1,Type=String,Description=\"Probe Name\">\n")
            f.write("##INFO=<ID=STRAND,Number=1,Type=String,Description=\"Illumina Strand\">\n")
            f.write("##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">\n")
            f.write("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE\n")

            # Write SNP entries
            written = 0
            skipped = 0

            for idx, row in self.manifest_df.iterrows():
                # Extract data
                chrom = row['Chr']
                pos = row['MapInfo']
                probe_id = row['IlmnID']
                name = row['Name']
                snp = row['SNP']
                strand = row.get('IlmnStrand', '.')

                # Skip if missing chr or pos
                if pd.isna(chrom) or pd.isna(pos) or pos <= 0:
                    skipped += 1
                    continue

                # Parse alleles
                ref, alt = self.parse_snp_alleles(snp)
                if not ref or not alt:
                    skipped += 1
                    continue

                # Format chromosome (remove 'chr' prefix if present, add if needed for output)
                chrom_clean = str(chrom).replace('chr', '')

                # VCF ID (use probe name or probe ID)
                vcf_id = name if pd.notna(name) else probe_id

                # INFO field
                info_parts = [
                    f"PROBE={probe_id}",
                    f"NAME={name}" if pd.notna(name) else "",
                    f"STRAND={strand}" if pd.notna(strand) else ""
                ]
                info = ";".join([p for p in info_parts if p])

                # Write VCF line
                vcf_line = f"{chrom_clean}\t{int(pos)}\t{vcf_id}\t{ref}\t{alt}\t.\tPASS\t{info}\tGT\t./.\n"
                f.write(vcf_line)

                written += 1

                if written % 10000 == 0:
                    logger.info(f"  Written {written:,} variants...")

            f.close()

            logger.info(f"✓ VCF generation complete")
            logger.info(f"  Written: {written:,} variants")
            logger.info(f"  Skipped: {skipped:,} (missing chr/pos/alleles)")
            logger.info(f"  Output: {self.output_vcf}")

            return True

        except Exception as e:
            logger.error(f"VCF generation failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def run(self):
        """Run complete VCF generation"""
        logger.info("="*70)
        logger.info("NovoScreen to DRAGENA-VCF Generator")
        logger.info("="*70)

        if not self.load_manifest():
            return False

        if not self.generate_vcf():
            return False

        logger.info("\n" + "="*70)
        logger.info("VCF GENERATION SUCCESSFUL")
        logger.info("="*70)
        return True


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description='Convert NovoScreen manifest to DRAGENA-compatible VCF'
    )
    parser.add_argument('--manifest', required=True,
                       help='Path to NovoScreen CSV manifest')
    parser.add_argument('--output', required=True,
                       help='Output VCF file path (.vcf or .vcf.gz)')
    parser.add_argument('--gzip', action='store_true',
                       help='Compress output with gzip')

    args = parser.parse_args()

    # Add .gz extension if gzip requested
    output_path = Path(args.output)
    if args.gzip and not output_path.suffix == '.gz':
        output_path = Path(str(output_path) + '.gz')

    generator = NovoScreenVCFGenerator(
        manifest_file=args.manifest,
        output_vcf=output_path
    )

    success = generator.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
