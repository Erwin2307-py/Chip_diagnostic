#!/usr/bin/env python3
"""
NaOH Quality Detector - Erkennt abgelaufenes oder kontaminiertes NaOH

Typische Fehlerbilder bei defektem oder kontaminiertem NaOH:

1. Unvollstaendige Denaturierung:
   - Deutlich reduzierte Clusterzahl oder Hybridisierungseffizienz

2. Signalprobleme in IDAT/QC:
   - Ueberdurchschnittlich niedrige Gesamtsignale (niedrige Median/Mean-Intensitaeten)
   - Abnormale Signalverteilungen ueber den gesamten Chip
   - Haeufige Nicht-Detektion von Target-Proben

3. Batch-spezifische Muster:
   - Problem tritt batchspezifisch auf
   - Betrifft alle (oder die meisten) Proben eines Durchlaufs gleichmaessig
   - Ausreisser in der Datenstruktur

4. Globale Intensitaets-Shifts:
   - Massiver Shift/Mangel in globalen Intensitaeten
   - Signale bei anderen Runs/Chips oder nach Neukauf sind signifikant besser

Detection Criteria:
- Mean signal intensity < threshold (compared to reference/expected)
- High percentage of low-signal probes across ALL samples in batch
- Similar failure pattern across multiple samples (batch effect)
- Signal distribution abnormally skewed towards low values
- Call rate drop affecting majority of samples uniformly
"""

import logging
import json
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [NAOH-DETECTOR] %(message)s'
)
logger = logging.getLogger(__name__)


class NaOHQualityStatus(Enum):
    """NaOH quality status classification"""
    OK = "OK"
    WARNING = "WARNING"  # Possible degradation
    CRITICAL = "CRITICAL"  # Likely expired/contaminated
    UNKNOWN = "UNKNOWN"


@dataclass
class NaOHDiagnosticResult:
    """Result of NaOH quality diagnosis"""
    status: NaOHQualityStatus
    confidence: float  # 0.0 - 1.0
    indicators: List[str]
    affected_samples: List[str]
    batch_affected: bool
    recommendations: List[str]
    details: Dict


class NaOHQualityDetector:
    """
    Detects signs of expired or contaminated NaOH based on signal patterns
    """

    # Thresholds for detection
    THRESHOLDS = {
        # Signal intensity thresholds
        'min_mean_intensity': 500,  # Minimum expected mean signal intensity
        'min_median_intensity': 400,  # Minimum expected median signal intensity
        'low_signal_probe_pct_warning': 0.30,  # >30% low signal probes = warning
        'low_signal_probe_pct_critical': 0.50,  # >50% low signal probes = critical

        # Batch effect thresholds
        'batch_effect_sample_pct': 0.70,  # 70% samples affected = batch issue
        'uniform_failure_cv': 0.20,  # Low CV in failure rates suggests batch effect

        # Call rate thresholds
        'min_call_rate_warning': 0.90,  # Call rate < 90% is concerning
        'min_call_rate_critical': 0.80,  # Call rate < 80% is critical
        'batch_call_rate_drop_pct': 0.15,  # >15% drop from expected = batch issue

        # Signal distribution
        'expected_signal_skewness': 0.5,  # Expected skewness (moderate positive)
        'abnormal_skewness_threshold': 2.0,  # Highly skewed = problem
        'signal_cv_warning': 0.80,  # High CV in signals

        # Intensity comparison
        'intensity_drop_warning': 0.30,  # >30% drop from reference
        'intensity_drop_critical': 0.50,  # >50% drop from reference
    }

    def __init__(self, reference_intensities: Optional[Dict] = None):
        """
        Initialize detector

        Args:
            reference_intensities: Optional dict with reference signal intensities
                                   from known good runs for comparison
        """
        self.reference_intensities = reference_intensities or {}
        self.results = {}

    def analyze_batch(self,
                      beta_values: Dict[str, Dict[str, float]],
                      signal_intensities: Optional[Dict[str, Dict[str, float]]] = None,
                      call_rates: Optional[Dict[str, float]] = None) -> NaOHDiagnosticResult:
        """
        Analyze a batch of samples for NaOH quality issues

        Args:
            beta_values: {sample_id: {probe_id: beta_value}}
            signal_intensities: Optional {sample_id: {probe_id: intensity}}
            call_rates: Optional {sample_id: call_rate}

        Returns:
            NaOHDiagnosticResult with diagnosis
        """
        logger.info("="*70)
        logger.info("[NAOH-DETECTOR] Starting NaOH Quality Analysis")
        logger.info("="*70)

        indicators = []
        affected_samples = []
        details = {
            'sample_statistics': {},
            'batch_statistics': {},
            'signal_analysis': {},
            'detection_scores': {}
        }

        n_samples = len(beta_values)
        logger.info(f"Analyzing {n_samples} samples for NaOH quality issues...")

        # 1. Analyze beta value distribution per sample
        sample_stats = self._analyze_beta_distributions(beta_values)
        details['sample_statistics'] = sample_stats

        # 2. Check for batch-wide low signal patterns
        batch_low_signal = self._check_batch_low_signal(sample_stats)
        if batch_low_signal['is_batch_affected']:
            indicators.append(f"BATCH-WIDE LOW SIGNAL: {batch_low_signal['affected_pct']:.1%} samples affected")
            affected_samples.extend(batch_low_signal['affected_samples'])
        details['batch_statistics']['low_signal'] = batch_low_signal

        # 3. Analyze signal intensity if available
        if signal_intensities:
            intensity_analysis = self._analyze_signal_intensities(signal_intensities)
            details['signal_analysis'] = intensity_analysis

            if intensity_analysis['mean_intensity'] < self.THRESHOLDS['min_mean_intensity']:
                indicators.append(f"LOW MEAN INTENSITY: {intensity_analysis['mean_intensity']:.0f} (expected >{self.THRESHOLDS['min_mean_intensity']})")

            if intensity_analysis['intensity_drop_pct'] > self.THRESHOLDS['intensity_drop_warning']:
                indicators.append(f"INTENSITY DROP: {intensity_analysis['intensity_drop_pct']:.1%} below reference")

        # 4. Analyze call rates if available
        if call_rates:
            call_rate_analysis = self._analyze_call_rates(call_rates)
            details['batch_statistics']['call_rates'] = call_rate_analysis

            if call_rate_analysis['batch_affected']:
                indicators.append(f"BATCH CALL RATE DROP: {call_rate_analysis['mean_call_rate']:.1%} average")
                affected_samples.extend(call_rate_analysis['low_call_rate_samples'])

        # 5. Check for uniform failure pattern (batch effect indicator)
        uniform_failure = self._check_uniform_failure_pattern(sample_stats)
        if uniform_failure['is_uniform']:
            indicators.append(f"UNIFORM FAILURE PATTERN: CV={uniform_failure['failure_cv']:.3f} (suggests batch issue)")
        details['batch_statistics']['uniform_failure'] = uniform_failure

        # 6. Analyze signal distribution skewness
        skewness_analysis = self._analyze_signal_skewness(beta_values)
        if skewness_analysis['abnormal_skewness']:
            indicators.append(f"ABNORMAL SIGNAL DISTRIBUTION: Skewness={skewness_analysis['mean_skewness']:.2f}")
        details['signal_analysis']['skewness'] = skewness_analysis

        # 7. Calculate overall NaOH quality score
        detection_scores = self._calculate_detection_scores(
            batch_low_signal,
            uniform_failure,
            details.get('signal_analysis', {}),
            details['batch_statistics'].get('call_rates', {})
        )
        details['detection_scores'] = detection_scores

        # Determine final status
        status, confidence = self._determine_status(detection_scores, indicators)

        # Generate recommendations
        recommendations = self._generate_recommendations(status, indicators, details)

        # Remove duplicates from affected samples
        affected_samples = list(set(affected_samples))

        # Determine if batch is affected
        batch_affected = len(affected_samples) / n_samples > self.THRESHOLDS['batch_effect_sample_pct'] if n_samples > 0 else False

        result = NaOHDiagnosticResult(
            status=status,
            confidence=confidence,
            indicators=indicators,
            affected_samples=affected_samples,
            batch_affected=batch_affected,
            recommendations=recommendations,
            details=details
        )

        # Log results
        self._log_results(result)

        return result

    def _analyze_beta_distributions(self, beta_values: Dict) -> Dict:
        """Analyze beta value distributions per sample"""
        sample_stats = {}

        for sample_id, probes in beta_values.items():
            values = list(probes.values())
            if not values:
                continue

            values_arr = np.array(values)

            # Count low-signal indicators (beta values clustered near 0.5 with low variance
            # or extreme values near 0 or 1 that might indicate signal issues)
            near_zero = np.sum(values_arr < 0.1) / len(values_arr)
            near_one = np.sum(values_arr > 0.9) / len(values_arr)
            near_half = np.sum((values_arr > 0.4) & (values_arr < 0.6)) / len(values_arr)

            # Calculate NC rate (values in uncertain range)
            nc_like = np.sum((values_arr > 0.25) & (values_arr < 0.35) |
                            (values_arr > 0.65) & (values_arr < 0.75)) / len(values_arr)

            sample_stats[sample_id] = {
                'n_probes': len(values),
                'mean_beta': float(np.mean(values_arr)),
                'std_beta': float(np.std(values_arr)),
                'median_beta': float(np.median(values_arr)),
                'near_zero_pct': float(near_zero),
                'near_one_pct': float(near_one),
                'near_half_pct': float(near_half),
                'nc_like_pct': float(nc_like),
                'skewness': float(self._calculate_skewness(values_arr)),
                'low_signal_score': float(nc_like + near_half * 0.5)  # Combined low-signal indicator
            }

        return sample_stats

    def _check_batch_low_signal(self, sample_stats: Dict) -> Dict:
        """Check if low signal affects the entire batch"""
        if not sample_stats:
            return {'is_batch_affected': False, 'affected_pct': 0, 'affected_samples': []}

        affected_samples = []

        for sample_id, stats in sample_stats.items():
            # Sample is affected if it has high NC-like percentage or low signal score
            if stats['low_signal_score'] > self.THRESHOLDS['low_signal_probe_pct_warning']:
                affected_samples.append(sample_id)

        affected_pct = len(affected_samples) / len(sample_stats)

        return {
            'is_batch_affected': affected_pct > self.THRESHOLDS['batch_effect_sample_pct'],
            'affected_pct': affected_pct,
            'affected_samples': affected_samples,
            'total_samples': len(sample_stats)
        }

    def _analyze_signal_intensities(self, signal_intensities: Dict) -> Dict:
        """Analyze raw signal intensities"""
        all_intensities = []
        sample_means = []

        for sample_id, probes in signal_intensities.items():
            values = list(probes.values())
            if values:
                all_intensities.extend(values)
                sample_means.append(np.mean(values))

        if not all_intensities:
            return {'mean_intensity': 0, 'intensity_drop_pct': 0}

        mean_intensity = np.mean(all_intensities)
        median_intensity = np.median(all_intensities)

        # Compare to reference if available
        intensity_drop_pct = 0
        if self.reference_intensities:
            ref_mean = self.reference_intensities.get('mean', mean_intensity)
            if ref_mean > 0:
                intensity_drop_pct = max(0, (ref_mean - mean_intensity) / ref_mean)

        return {
            'mean_intensity': float(mean_intensity),
            'median_intensity': float(median_intensity),
            'std_intensity': float(np.std(all_intensities)),
            'sample_intensity_cv': float(np.std(sample_means) / np.mean(sample_means)) if sample_means else 0,
            'intensity_drop_pct': float(intensity_drop_pct),
            'low_intensity_pct': float(np.sum(np.array(all_intensities) < self.THRESHOLDS['min_mean_intensity']) / len(all_intensities))
        }

    def _analyze_call_rates(self, call_rates: Dict) -> Dict:
        """Analyze call rates for batch effects"""
        if not call_rates:
            return {'batch_affected': False, 'mean_call_rate': 1.0, 'low_call_rate_samples': []}

        rates = list(call_rates.values())
        mean_rate = np.mean(rates)
        std_rate = np.std(rates)

        low_call_rate_samples = [
            sample_id for sample_id, rate in call_rates.items()
            if rate < self.THRESHOLDS['min_call_rate_warning']
        ]

        critical_samples = [
            sample_id for sample_id, rate in call_rates.items()
            if rate < self.THRESHOLDS['min_call_rate_critical']
        ]

        # Batch is affected if majority have low call rates
        batch_affected = len(low_call_rate_samples) / len(call_rates) > self.THRESHOLDS['batch_effect_sample_pct']

        return {
            'batch_affected': batch_affected,
            'mean_call_rate': float(mean_rate),
            'std_call_rate': float(std_rate),
            'cv_call_rate': float(std_rate / mean_rate) if mean_rate > 0 else 0,
            'low_call_rate_samples': low_call_rate_samples,
            'critical_samples': critical_samples,
            'affected_pct': len(low_call_rate_samples) / len(call_rates)
        }

    def _check_uniform_failure_pattern(self, sample_stats: Dict) -> Dict:
        """Check if failures are uniformly distributed (batch effect indicator)"""
        if not sample_stats:
            return {'is_uniform': False, 'failure_cv': 1.0}

        low_signal_scores = [s['low_signal_score'] for s in sample_stats.values()]

        if not low_signal_scores:
            return {'is_uniform': False, 'failure_cv': 1.0}

        mean_score = np.mean(low_signal_scores)
        std_score = np.std(low_signal_scores)

        # Low CV in failure scores suggests uniform batch effect
        cv = std_score / mean_score if mean_score > 0 else 1.0

        return {
            'is_uniform': cv < self.THRESHOLDS['uniform_failure_cv'] and mean_score > 0.2,
            'failure_cv': float(cv),
            'mean_failure_score': float(mean_score),
            'std_failure_score': float(std_score)
        }

    def _analyze_signal_skewness(self, beta_values: Dict) -> Dict:
        """Analyze skewness of signal distributions"""
        sample_skewness = []

        for sample_id, probes in beta_values.items():
            values = np.array(list(probes.values()))
            if len(values) > 10:
                skew = self._calculate_skewness(values)
                sample_skewness.append(skew)

        if not sample_skewness:
            return {'abnormal_skewness': False, 'mean_skewness': 0}

        mean_skewness = np.mean(sample_skewness)

        return {
            'abnormal_skewness': abs(mean_skewness) > self.THRESHOLDS['abnormal_skewness_threshold'],
            'mean_skewness': float(mean_skewness),
            'std_skewness': float(np.std(sample_skewness)),
            'samples_with_abnormal_skew': sum(1 for s in sample_skewness if abs(s) > self.THRESHOLDS['abnormal_skewness_threshold'])
        }

    def _calculate_skewness(self, values: np.ndarray) -> float:
        """Calculate skewness of distribution"""
        if len(values) < 3:
            return 0
        mean = np.mean(values)
        std = np.std(values)
        if std == 0:
            return 0
        return float(np.mean(((values - mean) / std) ** 3))

    def _calculate_detection_scores(self, batch_low_signal: Dict,
                                   uniform_failure: Dict,
                                   signal_analysis: Dict,
                                   call_rate_analysis: Dict) -> Dict:
        """Calculate composite detection scores"""
        scores = {}

        # Batch effect score (0-1)
        batch_score = 0
        if batch_low_signal.get('is_batch_affected'):
            batch_score += 0.4
        if uniform_failure.get('is_uniform'):
            batch_score += 0.3
        if call_rate_analysis.get('batch_affected'):
            batch_score += 0.3
        scores['batch_effect_score'] = batch_score

        # Signal quality score (0-1, lower is worse)
        signal_score = 1.0
        if signal_analysis:
            if signal_analysis.get('intensity_drop_pct', 0) > self.THRESHOLDS['intensity_drop_critical']:
                signal_score -= 0.5
            elif signal_analysis.get('intensity_drop_pct', 0) > self.THRESHOLDS['intensity_drop_warning']:
                signal_score -= 0.25

            if signal_analysis.get('skewness', {}).get('abnormal_skewness'):
                signal_score -= 0.25
        scores['signal_quality_score'] = max(0, signal_score)

        # Overall NaOH quality score (0-1, lower is worse)
        naoh_score = 1.0 - (batch_score * 0.6 + (1 - signal_score) * 0.4)
        scores['naoh_quality_score'] = max(0, naoh_score)

        return scores

    def _determine_status(self, detection_scores: Dict, indicators: List[str]) -> Tuple[NaOHQualityStatus, float]:
        """Determine overall NaOH quality status"""
        naoh_score = detection_scores.get('naoh_quality_score', 1.0)
        batch_score = detection_scores.get('batch_effect_score', 0)

        if naoh_score < 0.3 or batch_score > 0.7:
            return NaOHQualityStatus.CRITICAL, min(1.0, batch_score + 0.2)
        elif naoh_score < 0.6 or batch_score > 0.4:
            return NaOHQualityStatus.WARNING, batch_score + 0.1
        elif len(indicators) == 0:
            return NaOHQualityStatus.OK, 0.9
        else:
            return NaOHQualityStatus.OK, 0.7

    def _generate_recommendations(self, status: NaOHQualityStatus,
                                 indicators: List[str],
                                 details: Dict) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []

        if status == NaOHQualityStatus.CRITICAL:
            recommendations.append("KRITISCH: NaOH-Qualitaet wahrscheinlich beeintraechtigt!")
            recommendations.append("1. NaOH-Loesung sofort ersetzen")
            recommendations.append("2. Haltbarkeitsdatum ueberpruefen")
            recommendations.append("3. Lagerungsbedingungen kontrollieren (kuehle, dunkle Lagerung)")
            recommendations.append("4. Betroffene Proben mit frischem NaOH wiederholen")
            recommendations.append("5. Kontamination der NaOH-Flasche ausschliessen")

        elif status == NaOHQualityStatus.WARNING:
            recommendations.append("WARNUNG: Moegliche NaOH-Qualitaetsprobleme erkannt")
            recommendations.append("1. NaOH-Haltbarkeitsdatum pruefen")
            recommendations.append("2. Bei naechstem Run neues NaOH verwenden")
            recommendations.append("3. Kritische Proben ggf. wiederholen")
            recommendations.append("4. Signalintensitaeten mit frueheren Runs vergleichen")

        else:
            recommendations.append("NaOH-Qualitaet scheint in Ordnung")
            recommendations.append("Routinemaessige Ueberwachung fortsetzen")

        # Add specific recommendations based on indicators
        if any('BATCH-WIDE' in ind for ind in indicators):
            recommendations.append("HINWEIS: Batch-weites Problem - alle Proben dieses Laufs betroffen")

        if any('INTENSITY DROP' in ind for ind in indicators):
            recommendations.append("HINWEIS: Signalintensitaet deutlich reduziert - Denaturierung pruefen")

        return recommendations

    def _log_results(self, result: NaOHDiagnosticResult):
        """Log analysis results"""
        logger.info("")
        logger.info("="*70)
        logger.info("[NAOH-DETECTOR] ANALYSIS RESULTS")
        logger.info("="*70)
        logger.info(f"Status: {result.status.value}")
        logger.info(f"Confidence: {result.confidence:.1%}")
        logger.info(f"Batch Affected: {result.batch_affected}")
        logger.info(f"Affected Samples: {len(result.affected_samples)}")
        logger.info("")

        if result.indicators:
            logger.info("Indicators:")
            for ind in result.indicators:
                logger.info(f"  - {ind}")
            logger.info("")

        logger.info("Recommendations:")
        for rec in result.recommendations:
            logger.info(f"  {rec}")
        logger.info("")

        # Log detection scores
        scores = result.details.get('detection_scores', {})
        logger.info("Detection Scores:")
        logger.info(f"  NaOH Quality Score: {scores.get('naoh_quality_score', 'N/A'):.2f}")
        logger.info(f"  Batch Effect Score: {scores.get('batch_effect_score', 'N/A'):.2f}")
        logger.info(f"  Signal Quality Score: {scores.get('signal_quality_score', 'N/A'):.2f}")
        logger.info("="*70)


def analyze_from_results_file(results_csv: str, output_file: str = None) -> NaOHDiagnosticResult:
    """
    Convenience function to analyze NaOH quality from SNP results CSV

    Args:
        results_csv: Path to snp_results.csv from Step 3
        output_file: Optional path to save JSON results

    Returns:
        NaOHDiagnosticResult
    """
    logger.info(f"Loading results from {results_csv}...")

    df = pd.read_csv(results_csv)

    # Extract beta values per sample
    beta_values = {}
    call_rates = {}

    for sample in df['sample'].unique():
        sample_data = df[df['sample'] == sample]
        beta_values[sample] = dict(zip(sample_data['probe_id'], sample_data['beta']))

        # Calculate call rate (non-NC genotypes)
        total = len(sample_data)
        nc_count = len(sample_data[sample_data['genotype'] == 'NC'])
        call_rates[sample] = (total - nc_count) / total if total > 0 else 0

    # Run analysis
    detector = NaOHQualityDetector()
    result = detector.analyze_batch(beta_values, call_rates=call_rates)

    # Save results if output file specified
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        result_dict = {
            'status': result.status.value,
            'confidence': result.confidence,
            'indicators': result.indicators,
            'affected_samples': result.affected_samples,
            'batch_affected': result.batch_affected,
            'recommendations': result.recommendations,
            'details': result.details
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result_dict, f, indent=2, ensure_ascii=False)

        logger.info(f"Results saved to {output_file}")

    return result


def main():
    """Command-line interface"""
    import argparse

    parser = argparse.ArgumentParser(description='NaOH Quality Detector')
    parser.add_argument('--results', required=True, help='Path to snp_results.csv')
    parser.add_argument('--output', help='Output JSON file for results')

    args = parser.parse_args()

    result = analyze_from_results_file(args.results, args.output)

    # Print summary
    print(f"\n{'='*60}")
    print(f"NaOH QUALITY STATUS: {result.status.value}")
    print(f"Confidence: {result.confidence:.1%}")
    print(f"Batch Affected: {result.batch_affected}")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    main()
