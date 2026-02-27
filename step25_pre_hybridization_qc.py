#!/usr/bin/env python3
"""
Step 25: Pre-Hybridization QC - DNA Quality & Purification Issues
==================================================================

Erkennt Probleme VOR der ersten Hybridisierung:
- ❌ Fehlerhafte Aufreinigungsplatten (defekte Membranen)
- ❌ Mouthwash-Kit Probleme (Puffer pH, abgelaufene Reagenzien)
- ❌ DNA-Qualität (Degradation, niedrige Konzentration)
- ❌ Inhibitoren (PCR-Inhibitoren nicht entfernt)

Unterscheidet DNA-Probleme von Reagenz-Fehlern!
"""

import logging
import sys
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import numpy as np
from datetime import datetime
from collections import defaultdict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP25] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class PreHybridizationQC:
    """Erkennt DNA-Qualitäts- und Aufreinigungsprobleme VOR Hybridisierung."""

    def __init__(self, idat_dir: Path, internal_controls_path: Path, output_dir: Path):
        self.idat_dir = Path(idat_dir)
        self.internal_controls_path = Path(internal_controls_path)
        self.output_dir = Path(output_dir)

        # Thresholds
        self.r_value_threshold_critical = 3000
        self.r_value_threshold_warning = 5000
        self.bs_conversion_threshold = 85  # %
        self.np_signal_threshold = 2000
        self.negative_baseline_threshold = 800

        self.internal_controls = {}
        self.results = {}

    def load_internal_controls(self):
        """Load internal controls from Step 12."""
        logger.info(f"Loading internal controls: {self.internal_controls_path.name}")

        if not self.internal_controls_path.exists():
            logger.error(f"  Internal controls file not found: {self.internal_controls_path}")
            return False

        try:
            with open(self.internal_controls_path, 'r') as f:
                self.internal_controls = json.load(f)

            logger.info(f"  Loaded controls for {len(self.internal_controls.get('samples', {}))} samples")
            return True
        except Exception as e:
            logger.error(f"  Error loading controls: {e}")
            return False

    def analyze_r_values(self) -> Dict:
        """Analyze overall R-values (Red + Green intensity) for DNA quality."""
        logger.info("Analyzing R-values (total signal intensity)...")

        samples = self.internal_controls.get('samples', {})
        if not samples:
            logger.warning("  No samples found")
            return {}

        r_values = []
        poor_quality_samples = []

        for sample_id, sample_data in samples.items():
            controls = sample_data.get('controls', [])

            # Calculate mean R for this sample across all controls
            sample_r_values = []
            for ctrl in controls:
                red = ctrl.get('red_mean', 0)
                green = ctrl.get('green_mean', 0)
                r = red + green
                sample_r_values.append(r)

            if sample_r_values:
                mean_r = np.mean(sample_r_values)
                r_values.append(mean_r)

                if mean_r < self.r_value_threshold_critical:
                    poor_quality_samples.append({
                        'sample_id': sample_id,
                        'mean_r': float(mean_r),
                        'status': 'CRITICAL'
                    })
                elif mean_r < self.r_value_threshold_warning:
                    poor_quality_samples.append({
                        'sample_id': sample_id,
                        'mean_r': float(mean_r),
                        'status': 'WARNING'
                    })

        if not r_values:
            return {}

        mean_r = np.mean(r_values)
        median_r = np.median(r_values)
        std_r = np.std(r_values)
        cv_r = (std_r / mean_r * 100) if mean_r > 0 else 0

        status = 'PASS'
        if mean_r < self.r_value_threshold_critical:
            status = 'CRITICAL'
        elif mean_r < self.r_value_threshold_warning:
            status = 'WARNING'

        result = {
            'mean_r_value': float(mean_r),
            'median_r_value': float(median_r),
            'std_r_value': float(std_r),
            'cv_r_value': float(cv_r),
            'min_r_value': float(np.min(r_values)),
            'max_r_value': float(np.max(r_values)),
            'r_value_status': status,
            'poor_quality_samples': poor_quality_samples,
            'poor_quality_count': len(poor_quality_samples),
            'poor_quality_percentage': float(len(poor_quality_samples) / len(samples) * 100)
        }

        logger.info(f"  Mean R-value: {mean_r:.0f} [{status}]")
        logger.info(f"  Poor quality samples: {len(poor_quality_samples)} / {len(samples)} ({result['poor_quality_percentage']:.1f}%)")

        return result

    def analyze_bisulfite_conversion(self) -> Dict:
        """Analyze bisulfite conversion efficiency."""
        logger.info("Analyzing bisulfite conversion efficiency...")

        samples = self.internal_controls.get('samples', {})
        if not samples:
            return {}

        efficiencies = []
        low_efficiency_samples = []

        for sample_id, sample_data in samples.items():
            controls = sample_data.get('controls', [])

            # Find Bisulfite Conversion controls
            bs_controls = [c for c in controls if 'bisulfite' in c.get('extended_type', '').lower()]

            if bs_controls:
                # Calculate efficiency from control intensities
                for ctrl in bs_controls:
                    # Green = converted, Red = unconverted (typical for bisulfite controls)
                    green = ctrl.get('green_mean', 0)
                    red = ctrl.get('red_mean', 0)

                    if (green + red) > 100:  # Avoid division by zero
                        efficiency = (green / (green + red)) * 100
                        efficiencies.append(efficiency)

                        if efficiency < self.bs_conversion_threshold:
                            low_efficiency_samples.append({
                                'sample_id': sample_id,
                                'efficiency': float(efficiency),
                                'control': ctrl.get('extended_type', 'Unknown')
                            })

        if not efficiencies:
            logger.warning("  No bisulfite conversion controls found")
            return {'status': 'UNKNOWN', 'mean_efficiency': 0}

        mean_efficiency = np.mean(efficiencies)
        status = 'PASS' if mean_efficiency >= self.bs_conversion_threshold else 'FAILED'

        result = {
            'mean_efficiency': float(mean_efficiency),
            'median_efficiency': float(np.median(efficiencies)),
            'min_efficiency': float(np.min(efficiencies)),
            'max_efficiency': float(np.max(efficiencies)),
            'status': status,
            'low_efficiency_samples': low_efficiency_samples,
            'low_efficiency_count': len(low_efficiency_samples)
        }

        logger.info(f"  Mean BS conversion: {mean_efficiency:.1f}% [{status}]")
        logger.info(f"  Low efficiency samples: {len(low_efficiency_samples)}")

        return result

    def analyze_non_polymorphic_controls(self) -> Dict:
        """Analyze Non-Polymorphic controls (should always work)."""
        logger.info("Analyzing Non-Polymorphic (NP) controls...")

        samples = self.internal_controls.get('samples', {})
        if not samples:
            return {}

        np_signals = []
        failed_samples = []

        for sample_id, sample_data in samples.items():
            controls = sample_data.get('controls', [])

            # Find NP controls
            np_controls = [c for c in controls if c.get('extended_type', '').startswith('NP(')]

            for ctrl in np_controls:
                red = ctrl.get('red_mean', 0)
                green = ctrl.get('green_mean', 0)
                signal = red + green

                np_signals.append(signal)

                if signal < self.np_signal_threshold:
                    failed_samples.append({
                        'sample_id': sample_id,
                        'control': ctrl.get('extended_type', 'Unknown'),
                        'signal': float(signal)
                    })

        if not np_signals:
            logger.warning("  No NP controls found")
            return {'status': 'UNKNOWN', 'mean_signal': 0}

        mean_signal = np.mean(np_signals)
        status = 'PASS' if mean_signal >= self.np_signal_threshold else 'FAILED'

        result = {
            'mean_signal': float(mean_signal),
            'median_signal': float(np.median(np_signals)),
            'min_signal': float(np.min(np_signals)),
            'status': status,
            'failed_controls': failed_samples,
            'failed_count': len(failed_samples)
        }

        logger.info(f"  Mean NP signal: {mean_signal:.0f} [{status}]")
        logger.info(f"  Failed controls: {len(failed_samples)}")

        return result

    def analyze_negative_baseline(self) -> Dict:
        """Analyze negative control baseline for background issues."""
        logger.info("Analyzing negative control baseline...")

        samples = self.internal_controls.get('samples', {})
        if not samples:
            return {}

        negative_signals = []

        for sample_id, sample_data in samples.items():
            controls = sample_data.get('controls', [])

            # Find negative controls
            neg_controls = [c for c in controls if 'negative' in c.get('extended_type', '').lower()]

            for ctrl in neg_controls:
                red = ctrl.get('red_mean', 0)
                green = ctrl.get('green_mean', 0)
                signal = red + green
                negative_signals.append(signal)

        if not negative_signals:
            logger.warning("  No negative controls found")
            return {'status': 'UNKNOWN'}

        mean_baseline = np.mean(negative_signals)
        median_baseline = np.median(negative_signals)
        p95 = np.percentile(negative_signals, 95)
        p99 = np.percentile(negative_signals, 99)
        cv = (np.std(negative_signals) / mean_baseline * 100) if mean_baseline > 0 else 0

        status = 'PASS'
        issues = []

        if mean_baseline > self.negative_baseline_threshold:
            status = 'WARNING'
            issues.append('High background detected - possible salt residues or contaminated buffers')

        if cv > 50:
            status = 'WARNING'
            issues.append('High variability in negative controls - uneven washing')

        result = {
            'mean': float(mean_baseline),
            'median': float(median_baseline),
            'p95': float(p95),
            'p99': float(p99),
            'cv': float(cv),
            'status': status,
            'issues': issues
        }

        logger.info(f"  Negative baseline: mean={mean_baseline:.0f}, p99={p99:.0f} [{status}]")
        if issues:
            for issue in issues:
                logger.info(f"    ⚠️ {issue}")

        return result

    def detect_plate_effects(self) -> Dict:
        """Detect systematic plate-wide patterns."""
        logger.info("Detecting plate-wide patterns...")

        # This would require sample sheet with well positions
        # For now, we check if many samples have similar problems

        samples = self.internal_controls.get('samples', {})
        if len(samples) < 24:
            logger.info("  Not enough samples for plate effect detection")
            return {'detected': False, 'patterns': []}

        r_analysis = self.results.get('overall_dna_quality', {})
        poor_samples = r_analysis.get('poor_quality_samples', [])

        patterns = []

        # Pattern 1: Many samples with low R-value
        if len(poor_samples) > len(samples) * 0.5:
            patterns.append({
                'type': 'WIDESPREAD_LOW_SIGNAL',
                'description': 'More than 50% of samples have low signal',
                'likely_cause': 'Defective purification plate or kit batch problem'
            })

        # Pattern 2: High variability
        if r_analysis.get('cv_r_value', 0) > 30:
            patterns.append({
                'type': 'HIGH_VARIABILITY',
                'description': 'High variability in signal intensities',
                'likely_cause': 'Uneven centrifugation or pipetting errors'
            })

        result = {
            'detected': len(patterns) > 0,
            'patterns': patterns
        }

        if patterns:
            logger.info(f"  ⚠️ Detected {len(patterns)} plate-wide patterns:")
            for pattern in patterns:
                logger.info(f"    - {pattern['type']}: {pattern['description']}")
        else:
            logger.info("  ✓ No systematic plate patterns detected")

        return result

    def classify_pre_hyb_error(self) -> Dict:
        """Classify the type of pre-hybridization error."""
        logger.info("Classifying pre-hybridization errors...")

        r_analysis = self.results.get('overall_dna_quality', {})
        bs_analysis = self.results.get('bisulfite_conversion', {})
        np_analysis = self.results.get('non_polymorphic_controls', {})
        neg_analysis = self.results.get('negative_baseline', {})
        plate_effects = self.results.get('plate_effects', {})

        error_type = 'NONE'
        confidence = 0.0
        description = 'No pre-hybridization issues detected'
        recommendations = []

        # Classification logic
        if r_analysis.get('r_value_status') == 'CRITICAL':
            if bs_analysis.get('status') == 'FAILED':
                error_type = 'DEGRADED_DNA'
                confidence = 0.9
                description = 'DNA was degraded before hybridization - likely during purification'
                recommendations = [
                    'Check purification plate quality',
                    'Verify buffer pH',
                    'Check storage conditions',
                    'Consider re-extraction'
                ]
            elif np_analysis.get('status') == 'FAILED':
                error_type = 'DNA_LOSS'
                confidence = 0.85
                description = 'DNA lost during purification - insufficient DNA on chip'
                recommendations = [
                    'Check membrane integrity of purification plate',
                    'Verify centrifugation speed and time',
                    'Increase input DNA amount',
                    'Check elution buffer volume'
                ]
            elif plate_effects.get('detected'):
                error_type = 'PLATE_DEFECT'
                confidence = 0.8
                description = 'Systematic plate-wide issue - likely defective purification plate'
                recommendations = [
                    'Replace purification plate',
                    'Check plate batch/lot number',
                    'Contact plate manufacturer',
                    'Re-purify samples with new plate'
                ]
            else:
                error_type = 'POOR_DNA_QUALITY'
                confidence = 0.7
                description = 'General DNA quality issue'
                recommendations = [
                    'Check DNA input concentration',
                    'Verify sample collection protocol',
                    'Review mouthwash kit expiration'
                ]

        elif neg_analysis.get('mean', 0) > self.negative_baseline_threshold:
            error_type = 'BUFFER_CONTAMINATION'
            confidence = 0.75
            description = 'High background - possible buffer contamination or incomplete washing'
            recommendations = [
                'Check buffer expiration dates',
                'Verify washing steps',
                'Check for salt residues',
                'Prepare fresh buffers'
            ]

        elif bs_analysis.get('status') == 'FAILED' and r_analysis.get('r_value_status') == 'PASS':
            error_type = 'BUFFER_pH_PROBLEM'
            confidence = 0.8
            description = 'Bisulfite conversion failed but DNA quantity OK - likely pH problem'
            recommendations = [
                'Check mouthwash buffer pH',
                'Verify storage temperature',
                'Check buffer preparation protocol'
            ]

        result = {
            'type': error_type,
            'confidence': confidence,
            'description': description,
            'recommendations': recommendations
        }

        logger.info(f"  Classification: {error_type} (confidence: {confidence*100:.0f}%)")
        logger.info(f"  {description}")

        return result

    def generate_report(self):
        """Generate text report."""
        logger.info("Generating report...")

        report_lines = [
            "═" * 70,
            "PRE-HYBRIDIZATION QC REPORT",
            "═" * 70,
            "",
            f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Samples Analyzed: {len(self.internal_controls.get('samples', {}))}",
            "",
            "DNA QUALITY ASSESSMENT:",
        ]

        r_analysis = self.results.get('overall_dna_quality', {})
        if r_analysis:
            report_lines.extend([
                f"  Mean R-value: {r_analysis.get('mean_r_value', 0):.0f} [{r_analysis.get('r_value_status', 'UNKNOWN')}]",
                f"  Median R-value: {r_analysis.get('median_r_value', 0):.0f}",
                f"  Poor quality samples: {r_analysis.get('poor_quality_count', 0)} / {len(self.internal_controls.get('samples', {}))} ({r_analysis.get('poor_quality_percentage', 0):.1f}%)",
                ""
            ])

        bs_analysis = self.results.get('bisulfite_conversion', {})
        if bs_analysis:
            report_lines.extend([
                "BISULFITE CONVERSION:",
                f"  Mean efficiency: {bs_analysis.get('mean_efficiency', 0):.1f}% [{bs_analysis.get('status', 'UNKNOWN')}]",
                f"  Threshold: >{self.bs_conversion_threshold}%",
                f"  Failed samples: {bs_analysis.get('low_efficiency_count', 0)}",
                ""
            ])

        np_analysis = self.results.get('non_polymorphic_controls', {})
        if np_analysis:
            report_lines.extend([
                "NON-POLYMORPHIC CONTROLS:",
                f"  Mean signal: {np_analysis.get('mean_signal', 0):.0f} [{np_analysis.get('status', 'UNKNOWN')}]",
                f"  Failed controls: {np_analysis.get('failed_count', 0)}",
                ""
            ])

        neg_analysis = self.results.get('negative_baseline', {})
        if neg_analysis:
            report_lines.extend([
                "NEGATIVE BASELINE:",
                f"  Mean: {neg_analysis.get('mean', 0):.0f} [{neg_analysis.get('status', 'UNKNOWN')}]",
                f"  99th percentile: {neg_analysis.get('p99', 0):.0f}",
            ])
            if neg_analysis.get('issues'):
                for issue in neg_analysis['issues']:
                    report_lines.append(f"  ⚠️ {issue}")
            report_lines.append("")

        plate_effects = self.results.get('plate_effects', {})
        report_lines.append("PLATE EFFECTS:")
        if plate_effects.get('detected'):
            for pattern in plate_effects.get('patterns', []):
                report_lines.append(f"  ⚠️ {pattern['type']}: {pattern['description']}")
                report_lines.append(f"     Likely cause: {pattern['likely_cause']}")
        else:
            report_lines.append("  ✓ No systematic plate patterns detected")
        report_lines.append("")

        classification = self.results.get('classification', {})
        report_lines.extend([
            "═" * 70,
            f"CONCLUSION: {classification.get('type', 'NONE')}",
            f"Confidence: {classification.get('confidence', 0)*100:.0f}%",
            f"{classification.get('description', 'No issues')}",
            "═" * 70,
        ])

        if classification.get('recommendations'):
            report_lines.extend([
                "",
                "RECOMMENDATIONS:",
            ])
            for rec in classification['recommendations']:
                report_lines.append(f"  - {rec}")
            report_lines.append("")
            report_lines.append("═" * 70)

        report_text = "\n".join(report_lines)

        # Save report
        report_file = self.output_dir / 'pre_hybridization_qc_report.txt'
        with open(report_file, 'w') as f:
            f.write(report_text)

        logger.info(f"  Report saved: {report_file}")

        return report_text

    def run_analysis(self):
        """Run complete pre-hybridization QC analysis."""
        logger.info("="*70)
        logger.info("PRE-HYBRIDIZATION QC ANALYSIS")
        logger.info("="*70)

        # Load controls
        if not self.load_internal_controls():
            logger.error("Cannot proceed without internal controls")
            return False

        # Run analyses
        self.results['overall_dna_quality'] = self.analyze_r_values()
        self.results['bisulfite_conversion'] = self.analyze_bisulfite_conversion()
        self.results['non_polymorphic_controls'] = self.analyze_non_polymorphic_controls()
        self.results['negative_baseline'] = self.analyze_negative_baseline()
        self.results['plate_effects'] = self.detect_plate_effects()
        self.results['classification'] = self.classify_pre_hyb_error()

        # Add metadata
        self.results['analysis_type'] = 'pre_hybridization_qc'
        self.results['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.results['samples_analyzed'] = len(self.internal_controls.get('samples', {}))

        # Save JSON
        self.output_dir.mkdir(parents=True, exist_ok=True)
        json_file = self.output_dir / 'pre_hybridization_qc.json'
        with open(json_file, 'w') as f:
            json.dump(self.results, f, indent=2)
        logger.info(f"JSON results saved: {json_file}")

        # Generate report
        self.generate_report()

        logger.info("="*70)
        logger.info("PRE-HYBRIDIZATION QC COMPLETE")
        logger.info("="*70)

        return True


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Pre-Hybridization QC Analysis')
    parser.add_argument('--idat-dir', required=True, help='Directory with IDAT files')
    parser.add_argument('--internal-controls', required=True, help='Internal controls JSON from Step 12')
    parser.add_argument('--output-dir', required=True, help='Output directory')

    args = parser.parse_args()

    analyzer = PreHybridizationQC(
        idat_dir=Path(args.idat_dir),
        internal_controls_path=Path(args.internal_controls),
        output_dir=Path(args.output_dir)
    )

    success = analyzer.run_analysis()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
