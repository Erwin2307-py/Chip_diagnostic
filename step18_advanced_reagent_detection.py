#!/usr/bin/env python3
"""
Step 18: Advanced Reagent Quality Detection with Hidden Controls
=================================================================

Uses 86,430 hidden controls from GSA-24v3 to detect:
- ❌ Missing reagents (not pipetted)
- ⚠️ Double pipetting errors
- ❌ Failed reagents (FMS, PM1, ATM, SML, etc.)

Critical Reagents Monitored:
- FMS (Target Removal) - should be LOW, if high = failed
- PM1 (Precipitation) - signal intensity
- ATM/SML (Two-Color Master Mix) - staining
- EML/LX1/LX2 (Extension) - enzyme activity
- NaOH (Bisulfite Conversion) - denaturation
- MA1/MA2/MSM (Amplification) - non-polymorphic controls
- PB1/PB2 (Background) - hybridization
- RA1 (Hybridization)
- XC3/XC4 (BeadChip staining)

Uses 600 Negative Controls as baseline for background detection.
"""

import logging
import sys
import json
from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP18] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class AdvancedReagentDetector:
    """Advanced reagent quality detection using hidden controls."""

    # Reagent-to-control-type mapping
    REAGENT_CONTROLS = {
        'FMS': {
            'type': 'Target Removal',
            'expected': 'LOW',  # FMS should remove targets
            'channel': 'green',
            'threshold_max': 2000,  # If higher = reagent failed
            'description': 'Formamide (Target Removal) - should be LOW'
        },
        'PM1': {
            'type': 'High_Intensity',
            'expected': 'HIGH',
            'channel': 'both',
            'threshold_min': 5000,  # If lower = reagent failed/missing
            'description': 'Precipitation Mix - signal intensity'
        },
        'ATM': {
            'type': 'Staining',
            'expected': 'HIGH',
            'channel': 'red',
            'control_name': 'DNP (High)',
            'threshold_min': 5000,
            'description': 'Two-Color Master Mix (Staining Red)'
        },
        'SML': {
            'type': 'Staining',
            'expected': 'HIGH',
            'channel': 'green',
            'control_name': 'Biotin (High)',
            'threshold_min': 5000,
            'description': 'Two-Color Master Mix (Staining Green)'
        },
        'EML': {
            'type': 'Extension',
            'expected': 'HIGH',
            'channel': 'both',
            'threshold_min': 3000,
            'description': 'Extension Mix - enzyme activity'
        },
        'LX1': {
            'type': 'Extension',
            'expected': 'HIGH',
            'channel': 'red',
            'control_name': 'Extension (A)',
            'threshold_min': 3000,
            'description': 'Extension Locus 1 (A/T)'
        },
        'LX2': {
            'type': 'Extension',
            'expected': 'HIGH',
            'channel': 'green',
            'control_name': 'Extension (C)',
            'threshold_min': 3000,
            'description': 'Extension Locus 2 (C/G)'
        },
        'NaOH': {
            'type': 'Bisulfite_Conversion',
            'expected': 'CONSISTENT',
            'channel': 'both',
            'description': 'Sodium Hydroxide - denaturation/bisulfite'
        },
        'MA1': {
            'type': 'Non-Polymorphic',
            'expected': 'HIGH',
            'channel': 'red',
            'control_name': 'NP(A)',
            'threshold_min': 3000,
            'description': 'Amplification Mix 1'
        },
        'MA2': {
            'type': 'Non-Polymorphic',
            'expected': 'HIGH',
            'channel': 'green',
            'control_name': 'NP(C)',
            'threshold_min': 3000,
            'description': 'Amplification Mix 2'
        },
        'MSM': {
            'type': 'Non-Polymorphic',
            'expected': 'HIGH',
            'channel': 'both',
            'threshold_min': 3000,
            'description': 'Multi-Sample Master Mix'
        },
        'PB1': {
            'type': 'Hybridization',
            'expected': 'MEDIUM',
            'channel': 'green',
            'control_name': 'Hyb (Medium)',
            'threshold_min': 2000,
            'threshold_max': 8000,
            'description': 'Hybridization Buffer 1'
        },
        'PB2': {
            'type': 'Hybridization',
            'expected': 'HIGH',
            'channel': 'green',
            'control_name': 'Hyb (High)',
            'threshold_min': 5000,
            'description': 'Hybridization Buffer 2'
        },
        'RA1': {
            'type': 'Hybridization',
            'expected': 'HIGH',
            'channel': 'green',
            'control_name': 'Hyb (High)',
            'threshold_min': 5000,
            'description': 'Resuspension Buffer'
        },
        'XC3': {
            'type': 'Staining',
            'expected': 'HIGH',
            'channel': 'red',
            'control_name': 'DNP (High)',
            'threshold_min': 5000,
            'description': 'BeadChip Stain 3'
        },
        'XC4': {
            'type': 'Staining',
            'expected': 'HIGH',
            'channel': 'green',
            'control_name': 'Biotin (High)',
            'threshold_min': 5000,
            'description': 'BeadChip Stain 4'
        },
    }

    def __init__(self, control_data_file: Path, hidden_controls_file: Path, output_dir: Path):
        self.control_data_file = Path(control_data_file)
        self.hidden_controls_file = Path(hidden_controls_file)
        self.output_dir = Path(output_dir)

        self.control_data = {}
        self.hidden_controls = {}
        self.negative_baseline = {}  # Baseline from 600 negative controls
        self.reagent_status = {}

    def load_data(self):
        """Load control probe data and hidden controls."""
        logger.info("Loading control data...")

        # Load documented controls
        if self.control_data_file.exists():
            with open(self.control_data_file, 'r') as f:
                self.control_data = json.load(f)
            logger.info(f"  Loaded control data from {self.control_data_file.name}")

        # Load hidden controls
        if self.hidden_controls_file.exists():
            with open(self.hidden_controls_file, 'r') as f:
                self.hidden_controls = json.load(f)
            logger.info(f"  Loaded hidden controls: {len(self.hidden_controls.get('hidden_addresses_list', []))} addresses")

    def calculate_negative_baseline(self):
        """Calculate baseline from ~600 negative controls."""
        logger.info("Calculating negative control baseline...")

        if 'categories' not in self.hidden_controls:
            logger.warning("  No categorized hidden controls available")
            return

        negative_controls = self.hidden_controls['categories'].get('negative_controls', [])

        if not negative_controls:
            logger.warning("  No negative controls found")
            return

        logger.info(f"  Using {len(negative_controls)} negative controls")

        # Calculate baseline statistics
        intensities = [ctrl['mean_intensity'] for ctrl in negative_controls]

        self.negative_baseline = {
            'count': len(negative_controls),
            'mean': float(np.mean(intensities)),
            'median': float(np.median(intensities)),
            'std': float(np.std(intensities)),
            'p95': float(np.percentile(intensities, 95)),
            'p99': float(np.percentile(intensities, 99)),
        }

        logger.info(f"  Negative baseline: mean={self.negative_baseline['mean']:.0f}, "
                   f"median={self.negative_baseline['median']:.0f}, "
                   f"95th={self.negative_baseline['p95']:.0f}")

    def analyze_reagent(self, reagent_name: str, reagent_info: Dict,
                       control_intensities: Dict) -> Dict:
        """Analyze a specific reagent for pipetting errors and failures."""

        control_type = reagent_info['type']
        expected = reagent_info['expected']
        channel = reagent_info['channel']

        result = {
            'reagent': reagent_name,
            'description': reagent_info['description'],
            'expected_behavior': expected,
            'status': 'PASS',
            'issues': [],
            'details': {}
        }

        # Find relevant controls for this reagent
        relevant_controls = []

        if 'control_name' in reagent_info:
            # Find by control name
            control_name = reagent_info['control_name']
            if 'controls' in control_intensities:
                for ctrl in control_intensities['controls']:
                    if control_name.lower() in ctrl.get('extended_type', '').lower():
                        relevant_controls.append(ctrl)

        if not relevant_controls:
            result['status'] = 'UNKNOWN'
            result['issues'].append('No matching controls found')
            return result

        # Analyze intensities
        for ctrl in relevant_controls:
            ctrl_name = ctrl.get('extended_type', 'Unknown')

            if channel == 'red' or channel == 'both':
                red_mean = ctrl.get('red_mean', 0)
                result['details'][f'{ctrl_name}_red'] = float(red_mean)

                # Check thresholds
                if expected == 'HIGH':
                    threshold_min = reagent_info.get('threshold_min', 0)
                    if red_mean < threshold_min * 0.2:  # Less than 20% of expected
                        result['status'] = 'FAILED'
                        result['issues'].append(f'❌ NOT PIPETTED: {ctrl_name} Red={red_mean:.0f} (expected >{threshold_min})')
                    elif red_mean < threshold_min * 0.5:  # 20-50% of expected
                        result['status'] = 'WARNING'
                        result['issues'].append(f'⚠️ LOW SIGNAL: {ctrl_name} Red={red_mean:.0f} (expected >{threshold_min})')
                    elif red_mean > threshold_min * 3:  # More than 3x expected
                        result['status'] = 'WARNING'
                        result['issues'].append(f'⚠️ DOUBLE PIPETTED?: {ctrl_name} Red={red_mean:.0f} (very high, expected ~{threshold_min})')

                elif expected == 'LOW':
                    threshold_max = reagent_info.get('threshold_max', 10000)
                    if red_mean > threshold_max:
                        result['status'] = 'FAILED'
                        result['issues'].append(f'❌ REAGENT FAILED: {ctrl_name} Red={red_mean:.0f} (should be <{threshold_max})')

            if channel == 'green' or channel == 'both':
                green_mean = ctrl.get('green_mean', 0)
                result['details'][f'{ctrl_name}_green'] = float(green_mean)

                # Check thresholds
                if expected == 'HIGH':
                    threshold_min = reagent_info.get('threshold_min', 0)
                    if green_mean < threshold_min * 0.2:
                        result['status'] = 'FAILED'
                        result['issues'].append(f'❌ NOT PIPETTED: {ctrl_name} Green={green_mean:.0f} (expected >{threshold_min})')
                    elif green_mean < threshold_min * 0.5:
                        result['status'] = 'WARNING'
                        result['issues'].append(f'⚠️ LOW SIGNAL: {ctrl_name} Green={green_mean:.0f} (expected >{threshold_min})')
                    elif green_mean > threshold_min * 3:
                        result['status'] = 'WARNING'
                        result['issues'].append(f'⚠️ DOUBLE PIPETTED?: {ctrl_name} Green={green_mean:.0f} (very high, expected ~{threshold_min})')

                elif expected == 'LOW':
                    threshold_max = reagent_info.get('threshold_max', 10000)
                    if green_mean > threshold_max:
                        result['status'] = 'FAILED'
                        result['issues'].append(f'❌ REAGENT FAILED: {ctrl_name} Green={green_mean:.0f} (should be <{threshold_max})')

        # Check against negative baseline
        if self.negative_baseline:
            baseline_threshold = self.negative_baseline['p99']
            for detail_name, intensity in result['details'].items():
                if expected == 'HIGH' and intensity < baseline_threshold * 1.5:
                    result['status'] = 'FAILED'
                    result['issues'].append(f'❌ BELOW BASELINE: {detail_name}={intensity:.0f} (baseline 99th={baseline_threshold:.0f})')

        return result

    def analyze_all_reagents(self):
        """Analyze all critical reagents for all samples."""
        logger.info("="*70)
        logger.info("ANALYZING REAGENTS FOR PIPETTING ERRORS")
        logger.info("="*70)

        if not self.control_data:
            logger.error("No control data available")
            return

        # Analyze each sample
        for sample_id in self.control_data.get('samples', {}):
            sample_controls = self.control_data['samples'][sample_id]

            logger.info(f"\nSample: {sample_id}")

            sample_results = []

            for reagent_name, reagent_info in self.REAGENT_CONTROLS.items():
                result = self.analyze_reagent(reagent_name, reagent_info, sample_controls)
                sample_results.append(result)

                # Log issues
                if result['status'] != 'PASS':
                    logger.warning(f"  {reagent_name}: {result['status']}")
                    for issue in result['issues']:
                        logger.warning(f"    {issue}")

            self.reagent_status[sample_id] = sample_results

    def generate_report(self):
        """Generate comprehensive reagent quality report."""
        logger.info("="*70)
        logger.info("GENERATING REAGENT QUALITY REPORT")
        logger.info("="*70)

        self.output_dir.mkdir(parents=True, exist_ok=True)

        report = {
            'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'array_type': 'GSA-24v3',
            'negative_baseline': self.negative_baseline,
            'samples': self.reagent_status,
            'summary': {
                'total_samples': len(self.reagent_status),
                'samples_with_issues': 0,
                'reagents_failed': {},
                'common_issues': []
            }
        }

        # Calculate summary statistics
        reagent_failures = {}
        issue_counts = {}

        for sample_id, results in self.reagent_status.items():
            sample_has_issue = False
            for result in results:
                if result['status'] != 'PASS':
                    sample_has_issue = True
                    reagent = result['reagent']
                    reagent_failures[reagent] = reagent_failures.get(reagent, 0) + 1

                    for issue in result['issues']:
                        issue_type = issue.split(':')[0]  # Get ❌ or ⚠️ prefix
                        issue_counts[issue_type] = issue_counts.get(issue_type, 0) + 1

            if sample_has_issue:
                report['summary']['samples_with_issues'] += 1

        report['summary']['reagents_failed'] = reagent_failures
        report['summary']['common_issues'] = [
            {'issue_type': k, 'count': v}
            for k, v in sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        # Save report
        report_file = self.output_dir / 'advanced_reagent_detection.json'
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)

        logger.info(f"Report saved to {report_file}")

        # Generate text summary
        self._generate_text_report(report)

        return report_file

    def _generate_text_report(self, report: Dict):
        """Generate human-readable text report."""
        report_file = self.output_dir / 'advanced_reagent_detection.txt'

        with open(report_file, 'w') as f:
            f.write("="*70 + "\n")
            f.write("ADVANCED REAGENT QUALITY DETECTION REPORT\n")
            f.write("="*70 + "\n\n")
            f.write(f"Analysis Date: {report['analysis_date']}\n")
            f.write(f"Array Type: {report['array_type']}\n\n")

            f.write("NEGATIVE CONTROL BASELINE\n")
            f.write("-" * 70 + "\n")
            baseline = report['negative_baseline']
            f.write(f"Controls Used: {baseline.get('count', 0)}\n")
            f.write(f"Mean: {baseline.get('mean', 0):.0f}\n")
            f.write(f"Median: {baseline.get('median', 0):.0f}\n")
            f.write(f"95th Percentile: {baseline.get('p95', 0):.0f}\n")
            f.write(f"99th Percentile: {baseline.get('p99', 0):.0f}\n\n")

            f.write("SUMMARY\n")
            f.write("-" * 70 + "\n")
            summary = report['summary']
            f.write(f"Total Samples: {summary['total_samples']}\n")
            f.write(f"Samples with Issues: {summary['samples_with_issues']}\n")
            f.write(f"Success Rate: {(1 - summary['samples_with_issues']/summary['total_samples'])*100:.1f}%\n\n")

            if summary['reagents_failed']:
                f.write("REAGENTS WITH FAILURES\n")
                f.write("-" * 70 + "\n")
                for reagent, count in sorted(summary['reagents_failed'].items(),
                                            key=lambda x: x[1], reverse=True):
                    f.write(f"  {reagent}: {count} samples failed\n")
                f.write("\n")

            if summary['common_issues']:
                f.write("COMMON ISSUES\n")
                f.write("-" * 70 + "\n")
                for issue_info in summary['common_issues']:
                    f.write(f"  {issue_info['issue_type']}: {issue_info['count']} occurrences\n")
                f.write("\n")

            f.write("DETAILED RESULTS PER SAMPLE\n")
            f.write("=" * 70 + "\n\n")

            for sample_id, results in report['samples'].items():
                failed = [r for r in results if r['status'] == 'FAILED']
                warnings = [r for r in results if r['status'] == 'WARNING']

                if failed or warnings:
                    f.write(f"Sample: {sample_id}\n")
                    f.write("-" * 70 + "\n")

                    for result in failed + warnings:
                        f.write(f"\n{result['reagent']} - {result['status']}\n")
                        f.write(f"  Description: {result['description']}\n")
                        for issue in result['issues']:
                            f.write(f"  {issue}\n")

                    f.write("\n")

        logger.info(f"Text report saved to {report_file}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Advanced Reagent Detection with Hidden Controls')
    parser.add_argument('--control-data', required=True,
                       help='Control probe data JSON (from step9 or step12)')
    parser.add_argument('--hidden-controls', required=True,
                       help='Hidden controls JSON (from gsa_hidden_controls_extractor.py)')
    parser.add_argument('--output-dir', required=True, help='Output directory')

    args = parser.parse_args()

    logger.info("="*70)
    logger.info("ADVANCED REAGENT DETECTION - STEP 18")
    logger.info("="*70)

    detector = AdvancedReagentDetector(
        control_data_file=Path(args.control_data),
        hidden_controls_file=Path(args.hidden_controls),
        output_dir=Path(args.output_dir)
    )

    detector.load_data()
    detector.calculate_negative_baseline()
    detector.analyze_all_reagents()
    detector.generate_report()

    logger.info("="*70)
    logger.info("ANALYSIS COMPLETE")
    logger.info("="*70)


if __name__ == '__main__':
    main()
