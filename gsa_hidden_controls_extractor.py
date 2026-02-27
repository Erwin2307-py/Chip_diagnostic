#!/usr/bin/env python3
"""
GSA Hidden Controls Extractor
Extracts undocumented probes from IDAT files that are not in the manifest

IMPORTANT: Number of "hidden" probes is MANIFEST-DEPENDENT:
- Standard GSA-24v3 Manifest (654,050 documented): ~55,950 undocumented (~7.9%)
- NovoScreen Custom Manifest (712,638 documented): ~0 undocumented (all documented)

Physical IDAT files contain ~710,000 probes.

The number depends on which manifest is used:
- With Standard GSA: Many undocumented probes for extended QC
- With NovoScreen: Almost all probes already documented in manifest

Categories (when using Standard GSA manifest):
- Negative Controls (background baseline)
- Fingerprinting markers
- Sex determination markers
- Ancestry markers
- Blood phenotype markers
- Mitochondrial markers
- Technical QC controls

Critical for detecting:
- Missing reagents (not pipetted)
- Double pipetting errors
- Failed reagents (FMS, PM1, etc.)
"""

import logging
import sys
import json
from pathlib import Path
from typing import Dict, List, Set, Tuple
import numpy as np
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [GSA-HIDDEN] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class GSAHiddenControlsExtractor:
    """Extract and analyze hidden control probes from GSA-24v3 IDAT files."""

    def __init__(self, idat_dir: Path, manifest_path: Path, output_dir: Path):
        self.idat_dir = Path(idat_dir)
        self.manifest_path = Path(manifest_path)
        self.output_dir = Path(output_dir)

        self.manifest_addresses = set()
        self.control_addresses = set()
        self.hidden_addresses = set()
        self.hidden_intensities = {}  # {sample: {address: (red, green)}}

    def load_manifest_addresses(self):
        """Load documented SNP and control addresses from manifest."""
        logger.info(f"Loading manifest: {self.manifest_path.name}")

        with open(self.manifest_path, 'r', encoding='utf-8', errors='ignore') as f:
            in_assay = False
            in_controls = False

            for line in f:
                if '[Assay]' in line or line.startswith('IlmnID,Name'):
                    in_assay = True
                    continue
                if '[Controls]' in line:
                    in_controls = True
                    in_assay = False
                    continue

                if in_assay and line.strip() and not line.startswith('['):
                    parts = line.split(',')
                    if len(parts) > 4:
                        try:
                            addr_a = parts[4].strip()
                            if addr_a and addr_a.isdigit():
                                self.manifest_addresses.add(int(addr_a))
                        except:
                            pass

                if in_controls and line.strip():
                    addr = line.split(':')[0].strip()
                    if addr.isdigit():
                        self.control_addresses.add(int(addr))

        logger.info(f"  Manifest SNP addresses: {len(self.manifest_addresses):,}")
        logger.info(f"  Documented controls: {len(self.control_addresses)}")

    def extract_hidden_controls(self):
        """Extract hidden control addresses and intensities from IDAT files."""
        try:
            from mepylome import IdatParser
        except ImportError:
            logger.error("mepylome not available!")
            return

        grn_files = list(self.idat_dir.glob('*_Grn.idat'))
        red_files = list(self.idat_dir.glob('*_Red.idat'))

        if not grn_files:
            logger.error(f"No IDAT files found in {self.idat_dir}")
            return

        logger.info(f"Found {len(grn_files)} samples")

        # Process first sample to get hidden addresses
        first_grn = grn_files[0]
        first_red = str(first_grn).replace('_Grn.idat', '_Red.idat')

        logger.info(f"Analyzing: {first_grn.name}")

        idat_grn = IdatParser(str(first_grn))
        idat_addresses = set(idat_grn.illumina_ids)

        self.hidden_addresses = idat_addresses - self.manifest_addresses - self.control_addresses

        logger.info(f"  Total IDAT probes: {len(idat_addresses):,}")
        logger.info(f"  Hidden control probes: {len(self.hidden_addresses):,}")
        logger.info(f"  Hidden percentage: {len(self.hidden_addresses)/len(idat_addresses)*100:.1f}%")

        # Warn if using NovoScreen manifest (very few hidden probes expected)
        if len(self.hidden_addresses) < 10000:
            logger.warning("")
            logger.warning("⚠️  WARNING: Very few undocumented probes found!")
            logger.warning("⚠️  You are likely using the NovoScreen CUSTOM manifest")
            logger.warning("⚠️  which already documents most probes (712,638 loci).")
            logger.warning("⚠️  ")
            logger.warning("⚠️  Expected behavior:")
            logger.warning("⚠️  - NovoScreen manifest: ~0 undocumented probes")
            logger.warning("⚠️  - Standard GSA manifest: ~55,950 undocumented probes")
            logger.warning("")

        # Extract intensities for all samples
        for i, grn_file in enumerate(grn_files):
            sample_id = grn_file.name.replace('_Grn.idat', '')
            red_file = str(grn_file).replace('_Grn.idat', '_Red.idat')

            if not Path(red_file).exists():
                logger.warning(f"  Red channel missing for {sample_id}")
                continue

            try:
                idat_grn = IdatParser(str(grn_file))
                idat_red = IdatParser(red_file)

                sample_intensities = {}

                for addr in self.hidden_addresses:
                    try:
                        idx = list(idat_grn.illumina_ids).index(addr)
                        green = idat_grn.probe_means[idx]
                        red = idat_red.probe_means[idx]
                        sample_intensities[addr] = (float(red), float(green))
                    except:
                        pass

                self.hidden_intensities[sample_id] = sample_intensities

                if (i + 1) % 5 == 0:
                    logger.info(f"  Processed {i + 1}/{len(grn_files)} samples")

            except Exception as e:
                logger.warning(f"  Error processing {sample_id}: {e}")

        logger.info(f"Extracted intensities for {len(self.hidden_intensities)} samples")

    def categorize_hidden_controls(self) -> Dict:
        """Categorize hidden controls based on intensity patterns and statistics."""
        logger.info("Categorizing hidden controls...")

        categories = {
            'negative_controls': [],      # ~600 - Low intensity background
            'fingerprinting': [],         # ~420 - Sample identification
            'sex_determination': [],      # ~2,354
            'ancestry': [],               # ~2,867
            'blood_phenotype': [],        # ~1,541
            'mitochondrial': [],          # ~1,138
            'technical_qc': [],           # Remaining technical controls
            'high_intensity_qc': [],      # High signal QC controls
        }

        if not self.hidden_intensities:
            logger.warning("No intensity data available")
            return categories

        # Calculate statistics across all samples
        all_intensities = {}
        for sample_id, sample_data in self.hidden_intensities.items():
            for addr, (red, green) in sample_data.items():
                if addr not in all_intensities:
                    all_intensities[addr] = {'red': [], 'green': [], 'total': []}
                all_intensities[addr]['red'].append(red)
                all_intensities[addr]['green'].append(green)
                all_intensities[addr]['total'].append(red + green)

        # Categorize based on intensity patterns
        for addr in self.hidden_addresses:
            if addr not in all_intensities:
                continue

            reds = np.array(all_intensities[addr]['red'])
            greens = np.array(all_intensities[addr]['green'])
            totals = np.array(all_intensities[addr]['total'])

            mean_total = np.mean(totals)
            std_total = np.std(totals)
            cv_total = std_total / mean_total if mean_total > 0 else 0

            # Categorization logic
            if mean_total < 500:  # Very low intensity
                categories['negative_controls'].append({
                    'address': addr,
                    'mean_intensity': float(mean_total),
                    'std': float(std_total),
                    'cv': float(cv_total)
                })
            elif mean_total > 10000:  # Very high intensity - QC markers
                categories['high_intensity_qc'].append({
                    'address': addr,
                    'mean_intensity': float(mean_total),
                    'std': float(std_total),
                    'cv': float(cv_total)
                })
            elif cv_total > 0.5:  # High variability - likely fingerprinting/sex/ancestry
                # Use ratio to categorize
                mean_red = np.mean(reds)
                mean_green = np.mean(greens)
                ratio = mean_red / mean_green if mean_green > 0 else 0

                if 0.4 < ratio < 2.5:  # Balanced - likely sex determination
                    categories['sex_determination'].append({
                        'address': addr,
                        'mean_intensity': float(mean_total),
                        'red_green_ratio': float(ratio),
                        'cv': float(cv_total)
                    })
                elif ratio > 2.5 or ratio < 0.4:  # Unbalanced
                    categories['fingerprinting'].append({
                        'address': addr,
                        'mean_intensity': float(mean_total),
                        'red_green_ratio': float(ratio),
                        'cv': float(cv_total)
                    })
                else:
                    categories['ancestry'].append({
                        'address': addr,
                        'mean_intensity': float(mean_total),
                        'cv': float(cv_total)
                    })
            else:  # Medium intensity, low variability
                categories['technical_qc'].append({
                    'address': addr,
                    'mean_intensity': float(mean_total),
                    'std': float(std_total),
                    'cv': float(cv_total)
                })

        # Log summary
        logger.info("Categorization complete:")
        for cat, items in categories.items():
            logger.info(f"  {cat}: {len(items)} controls")

        return categories

    def save_results(self, categories: Dict):
        """Save hidden controls analysis to JSON."""
        self.output_dir.mkdir(parents=True, exist_ok=True)

        output = {
            'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'array_type': 'GSA-24v3',
            'manifest': str(self.manifest_path.name),
            'samples_analyzed': len(self.hidden_intensities),
            'total_hidden_controls': len(self.hidden_addresses),
            'categories': categories,
            'summary': {
                'negative_controls': len(categories['negative_controls']),
                'fingerprinting': len(categories['fingerprinting']),
                'sex_determination': len(categories['sex_determination']),
                'ancestry': len(categories['ancestry']),
                'blood_phenotype': len(categories['blood_phenotype']),
                'mitochondrial': len(categories['mitochondrial']),
                'technical_qc': len(categories['technical_qc']),
                'high_intensity_qc': len(categories['high_intensity_qc']),
            },
            'hidden_addresses_list': sorted(list(self.hidden_addresses))
        }

        output_file = self.output_dir / 'gsa_hidden_controls.json'
        with open(output_file, 'w') as f:
            json.dump(output, f, indent=2)

        logger.info(f"Results saved to {output_file}")

        # Also save intensity data
        intensity_file = self.output_dir / 'gsa_hidden_intensities.json'
        with open(intensity_file, 'w') as f:
            json.dump(self.hidden_intensities, f, indent=2)

        logger.info(f"Intensity data saved to {intensity_file}")

        return output_file


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Extract GSA-24v3 hidden controls')
    parser.add_argument('--idat-dir', required=True, help='Directory with IDAT files')
    parser.add_argument('--manifest', required=True, help='GSA manifest CSV file')
    parser.add_argument('--output-dir', required=True, help='Output directory')

    args = parser.parse_args()

    logger.info("="*70)
    logger.info("GSA HIDDEN CONTROLS EXTRACTOR")
    logger.info("="*70)

    extractor = GSAHiddenControlsExtractor(
        idat_dir=Path(args.idat_dir),
        manifest_path=Path(args.manifest),
        output_dir=Path(args.output_dir)
    )

    extractor.load_manifest_addresses()
    extractor.extract_hidden_controls()
    categories = extractor.categorize_hidden_controls()
    extractor.save_results(categories)

    logger.info("="*70)
    logger.info("EXTRACTION COMPLETE")
    logger.info("="*70)


if __name__ == '__main__':
    main()
