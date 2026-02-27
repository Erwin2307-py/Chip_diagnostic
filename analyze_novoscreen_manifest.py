#!/usr/bin/env python3
"""
NovoScreen Manifest Analyzer
Analyzes the NovoScreen01 manifest structure to understand its format
and compatibility with IDAT files
"""
import logging
import sys
import pandas as pd
import json
from pathlib import Path
from collections import Counter

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class NovoScreenManifestAnalyzer:
    """Analyze NovoScreen manifest structure"""

    def __init__(self, manifest_file):
        self.manifest_file = Path(manifest_file)
        self.manifest_data = None
        self.header_info = {}
        self.stats = {}

    def read_manifest(self):
        """Read manifest file and extract header"""
        logger.info("="*70)
        logger.info("NOVOSCREEN MANIFEST ANALYZER")
        logger.info("="*70)
        logger.info(f"Manifest: {self.manifest_file}")
        logger.info("")

        # Find header section
        logger.info("[1/5] Reading manifest header...")
        with open(self.manifest_file, 'r', encoding='utf-8') as f:
            lines = []
            header_row = 0
            for i, line in enumerate(f):
                if line.startswith('IlmnID'):
                    header_row = i
                    break
                if line.startswith('['):
                    section = line.strip()
                    logger.info(f"  Found section: {section}")
                elif ',' in line and not line.startswith('['):
                    key, value = line.strip().split(',', 1)
                    self.header_info[key] = value
                    if key in ['Descriptor File Name', 'Assay Format', 'Loci Count']:
                        logger.info(f"  {key}: {value}")

        logger.info(f"  Data starts at row: {header_row}")
        logger.info("")

        # Read data section
        logger.info("[2/5] Loading manifest data...")
        self.manifest_data = pd.read_csv(
            self.manifest_file,
            skiprows=header_row,
            low_memory=False,
            encoding='utf-8',
            on_bad_lines='skip'
        )
        logger.info(f"  Total probes: {len(self.manifest_data):,}")
        logger.info(f"  Columns: {len(self.manifest_data.columns)}")
        logger.info("")

    def analyze_structure(self):
        """Analyze manifest structure"""
        logger.info("[3/5] Analyzing manifest structure...")

        # Columns
        logger.info("\n  Available columns:")
        for col in self.manifest_data.columns[:15]:
            logger.info(f"    - {col}")
        if len(self.manifest_data.columns) > 15:
            logger.info(f"    ... and {len(self.manifest_data.columns) - 15} more")

        # Probe types
        logger.info("\n  Analyzing probe types...")

        # SNP probes (contain SNP column with [A/B] pattern)
        if 'SNP' in self.manifest_data.columns:
            snp_mask = self.manifest_data['SNP'].str.contains(r'\[.+/.+\]', na=False, regex=True)
            snp_probes = self.manifest_data[snp_mask]
            logger.info(f"    SNP probes: {len(snp_probes):,}")
            self.stats['snp_count'] = len(snp_probes)
        else:
            logger.info("    No SNP column found")
            self.stats['snp_count'] = 0

        # CpG probes (methylation)
        if 'Name' in self.manifest_data.columns:
            cpg_mask = self.manifest_data['Name'].str.startswith('cg', na=False)
            cpg_probes = self.manifest_data[cpg_mask]
            logger.info(f"    CpG probes: {len(cpg_probes):,}")
            self.stats['cpg_count'] = len(cpg_probes)

            # CNV probes
            cnv_mask = self.manifest_data['Name'].str.contains('CNV', na=False)
            cnv_probes = self.manifest_data[cnv_mask]
            logger.info(f"    CNV probes: {len(cnv_probes):,}")
            self.stats['cnv_count'] = len(cnv_probes)

        # Address analysis
        logger.info("\n  Analyzing address IDs...")
        if 'AddressA_ID' in self.manifest_data.columns:
            valid_addr_a = self.manifest_data['AddressA_ID'].notna().sum()
            logger.info(f"    AddressA_ID (valid): {valid_addr_a:,}")

        if 'AddressB_ID' in self.manifest_data.columns:
            valid_addr_b = self.manifest_data['AddressB_ID'].notna().sum()
            logger.info(f"    AddressB_ID (valid): {valid_addr_b:,}")

        # Chromosome distribution
        if 'Chr' in self.manifest_data.columns:
            logger.info("\n  Chromosome distribution:")
            chr_counts = self.manifest_data['Chr'].value_counts().head(10)
            for chr_name, count in chr_counts.items():
                logger.info(f"    Chr {chr_name}: {count:,} probes")

        logger.info("")

    def analyze_snp_probes(self):
        """Detailed SNP probe analysis"""
        logger.info("[4/5] Detailed SNP probe analysis...")

        if 'SNP' not in self.manifest_data.columns:
            logger.info("  No SNP column - skipping SNP analysis")
            return

        snp_mask = self.manifest_data['SNP'].str.contains(r'\[.+/.+\]', na=False, regex=True)
        snp_data = self.manifest_data[snp_mask].copy()

        if len(snp_data) == 0:
            logger.info("  No SNP probes found")
            return

        logger.info(f"\n  Total SNP probes: {len(snp_data):,}")

        # SNP types
        snp_patterns = Counter()
        for snp in snp_data['SNP'].dropna():
            snp_patterns[snp] += 1

        logger.info(f"  Unique SNP patterns: {len(snp_patterns)}")
        logger.info("\n  Most common SNP types:")
        for pattern, count in snp_patterns.most_common(10):
            logger.info(f"    {pattern}: {count:,}")

        # Chromosomal distribution
        if 'Chr' in snp_data.columns:
            logger.info("\n  SNP chromosome distribution:")
            chr_counts = snp_data['Chr'].value_counts().head(10)
            for chr_name, count in chr_counts.items():
                logger.info(f"    Chr {chr_name}: {count:,} SNPs")

        # Address coverage
        addr_a_coverage = snp_data['AddressA_ID'].notna().sum() / len(snp_data) * 100 if 'AddressA_ID' in snp_data.columns else 0
        addr_b_coverage = snp_data['AddressB_ID'].notna().sum() / len(snp_data) * 100 if 'AddressB_ID' in snp_data.columns else 0

        logger.info(f"\n  Address coverage:")
        logger.info(f"    AddressA_ID: {addr_a_coverage:.1f}%")
        logger.info(f"    AddressB_ID: {addr_b_coverage:.1f}%")

        # Sample SNP probes
        logger.info("\n  Sample SNP probes:")
        sample_snps = snp_data.head(5)
        for idx, row in sample_snps.iterrows():
            logger.info(f"\n    {row['Name']}:")
            logger.info(f"      IlmnID: {row['IlmnID']}")
            logger.info(f"      SNP: {row['SNP']}")
            if 'Chr' in row and pd.notna(row['Chr']):
                logger.info(f"      Chr: {row['Chr']}")
            if 'MapInfo' in row and pd.notna(row['MapInfo']):
                logger.info(f"      Position: {row['MapInfo']}")
            if 'AddressA_ID' in row and pd.notna(row['AddressA_ID']):
                logger.info(f"      AddressA_ID: {int(row['AddressA_ID'])}")
            if 'AddressB_ID' in row and pd.notna(row['AddressB_ID']):
                logger.info(f"      AddressB_ID: {int(row['AddressB_ID'])}")

        self.stats['snp_details'] = {
            'total': len(snp_data),
            'unique_patterns': len(snp_patterns),
            'addr_a_coverage': addr_a_coverage,
            'addr_b_coverage': addr_b_coverage
        }

        logger.info("")

    def generate_report(self, output_file):
        """Generate JSON report"""
        logger.info("[5/5] Generating report...")

        report = {
            'manifest_file': str(self.manifest_file),
            'header_info': self.header_info,
            'total_probes': len(self.manifest_data),
            'columns': list(self.manifest_data.columns),
            'statistics': self.stats,
            'compatibility': {
                'has_snp_column': 'SNP' in self.manifest_data.columns,
                'has_address_columns': 'AddressA_ID' in self.manifest_data.columns and 'AddressB_ID' in self.manifest_data.columns,
                'has_chromosome_info': 'Chr' in self.manifest_data.columns,
                'has_position_info': 'MapInfo' in self.manifest_data.columns,
            }
        }

        output_path = Path(output_file)
        output_path.parent.mkdir(exist_ok=True, parents=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)

        logger.info(f"  Report saved: {output_path}")
        logger.info("")

        logger.info("="*70)
        logger.info("ANALYSIS COMPLETE")
        logger.info("="*70)
        logger.info(f"Total probes: {len(self.manifest_data):,}")
        logger.info(f"SNP probes: {self.stats.get('snp_count', 0):,}")
        logger.info(f"CpG probes: {self.stats.get('cpg_count', 0):,}")
        logger.info(f"CNV probes: {self.stats.get('cnv_count', 0):,}")
        logger.info("")
        logger.info("COMPATIBILITY ASSESSMENT:")
        logger.info(f"  SNP analysis: {'✓ Compatible' if report['compatibility']['has_snp_column'] else '✗ Not compatible'}")
        logger.info(f"  Address mapping: {'✓ Compatible' if report['compatibility']['has_address_columns'] else '✗ Not compatible'}")
        logger.info(f"  Genomic coordinates: {'✓ Available' if report['compatibility']['has_chromosome_info'] and report['compatibility']['has_position_info'] else '✗ Not available'}")
        logger.info("="*70)

    def run(self, output_file):
        """Run complete analysis"""
        self.read_manifest()
        self.analyze_structure()
        self.analyze_snp_probes()
        self.generate_report(output_file)


def main():
    import argparse

    parser = argparse.ArgumentParser(description='NovoScreen Manifest Analyzer')
    parser.add_argument('--manifest', required=True, help='Path to NovoScreen manifest CSV file')
    parser.add_argument('--output', default='output_idat/novoscreen_manifest_analysis.json',
                       help='Output JSON report file')

    args = parser.parse_args()

    analyzer = NovoScreenManifestAnalyzer(args.manifest)
    analyzer.run(args.output)


if __name__ == '__main__':
    main()
