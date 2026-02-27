#!/usr/bin/env python3
"""
Illumina Reagent Failure Detector - Diagnose von Reagenz-Fehlern aus IDAT-Daten

Basiert auf Illumina Control-Probe Dokumentation und Best Practices.

Control-Probe Typen:
===================

1. SAMPLE-INDEPENDENT CONTROLS (Reagenz/Prozess-QC):
   - Staining Controls: Testen X-Stain/Faerbereagenzien
   - Extension Controls: Testen Single-Base-Extension + X-Stain-Enzyme
   - Hybridization Controls: Testen Hybridisierung/Stringenz/Washes
   - Target Removal Controls: Testen stringente Wasch-/Target-Removal-Schritte

2. SAMPLE-DEPENDENT CONTROLS (Sample-QC):
   - Bisulfite Conversion Controls
   - Specificity Controls
   - Non-Polymorphic Controls
   - Negative Controls

Diagnose-Faelle:
================

Fall 1: Alle Samples schwach (Batch-weit)
- Beide Kanaele niedrig
- Hyb Controls niedrig
- → Sample-independent failure: Hyb-Buffer, Wash, X-Stain, Chip/Ofen

Fall 2: Low Signal aber Hyb Controls normal
- Regulaere Probes schwach
- Hybridization Controls ok
- → Sample-dependent failure: NaOH/MA1/MA2/MSM-Block (WGA)

Fall 3: Staining Controls fallen
- Staining-Controls flach (kein High vs Background)
- → X-Stain/Faerbereagenzien Problem

Fall 4: Extension Controls fallen
- Extension-Controls verlieren kanalspezifisches Signal
- Staining evtl. ok
- → Single-Base-Extension oder X-Stain-Enzymmix Problem

Fall 5: Patchy/Inseln mit 0-Signal
- Lokale Low-Intensity Regionen
- → Flow/Bubbles/Dispense-Problem bei X-Stain/Wash/Hyb
"""

import logging
import json
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import struct

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [REAGENT-DETECTOR] %(message)s'
)
logger = logging.getLogger(__name__)


class ReagentFailureType(Enum):
    """Classification of reagent failure types"""
    NONE = "NONE"
    HYB_BUFFER = "HYB_BUFFER"  # Hybridization buffer/mix problem
    X_STAIN = "X_STAIN"  # X-Stain/coloring reagents
    EXTENSION = "EXTENSION"  # Single-base extension enzymes
    NAOH = "NAOH"  # NaOH degradation (user-supplied)
    WGA_REAGENTS = "WGA_REAGENTS"  # MA1/MA2/MSM - Whole Genome Amplification
    WASH = "WASH"  # Wash reagents/flow problems
    FLOW_BUBBLES = "FLOW_BUBBLES"  # Bubbles/dispense issues
    CHIP_OVEN = "CHIP_OVEN"  # Chip or oven/chamber problem
    UNKNOWN = "UNKNOWN"


class ControlProbeType(Enum):
    """Types of Illumina control probes"""
    STAINING = "STAINING"
    EXTENSION = "EXTENSION"
    HYBRIDIZATION = "HYBRIDIZATION"
    TARGET_REMOVAL = "TARGET_REMOVAL"
    BISULFITE_CONVERSION = "BISULFITE_CONVERSION"
    SPECIFICITY = "SPECIFICITY"
    NON_POLYMORPHIC = "NON_POLYMORPHIC"
    NEGATIVE = "NEGATIVE"
    RESTORATION = "RESTORATION"
    NORM_A = "NORM_A"  # Normalization controls
    NORM_C = "NORM_C"
    NORM_G = "NORM_G"
    NORM_T = "NORM_T"


@dataclass
class ControlProbeResult:
    """Result from analyzing a control probe group"""
    probe_type: ControlProbeType
    mean_green: float
    mean_red: float
    expected_green: str  # "high", "low", "background"
    expected_red: str
    status: str  # "OK", "WARNING", "FAILED"
    details: str


@dataclass
class ReagentDiagnosisResult:
    """Complete diagnosis result"""
    primary_failure: ReagentFailureType
    confidence: float
    secondary_failures: List[ReagentFailureType]
    control_probe_results: Dict[str, ControlProbeResult]
    channel_statistics: Dict[str, float]
    diagnosis_details: List[str]
    recommendations: List[str]
    affected_samples: List[str]
    batch_affected: bool
    raw_data: Dict[str, Any] = field(default_factory=dict)


class ReagentFailureDetector:
    """
    Detects and diagnoses Illumina reagent failures from IDAT data
    """

    # Control probe address ranges (approximate - actual values depend on manifest)
    # These are typical patterns for identifying control probes
    CONTROL_PROBE_PATTERNS = {
        ControlProbeType.STAINING: ['Staining', 'DNP', 'Biotin'],
        ControlProbeType.EXTENSION: ['Extension'],
        ControlProbeType.HYBRIDIZATION: ['Hyb', 'Hybridization'],
        ControlProbeType.TARGET_REMOVAL: ['Target', 'TargetRemoval'],
        ControlProbeType.BISULFITE_CONVERSION: ['BS', 'Bisulfite', 'BSConversion'],
        ControlProbeType.SPECIFICITY: ['Specificity', 'Spec'],
        ControlProbeType.NON_POLYMORPHIC: ['NP', 'NonPolymorphic'],
        ControlProbeType.NEGATIVE: ['Negative', 'Neg'],
        ControlProbeType.RESTORATION: ['Restoration', 'Restore'],
        ControlProbeType.NORM_A: ['Norm_A', 'NormA'],
        ControlProbeType.NORM_C: ['Norm_C', 'NormC'],
        ControlProbeType.NORM_G: ['Norm_G', 'NormG'],
        ControlProbeType.NORM_T: ['Norm_T', 'NormT'],
    }

    # Expected signal patterns for control probes
    # Format: (expected_green, expected_red) where values are "high", "low", "background", "varies"
    EXPECTED_PATTERNS = {
        ControlProbeType.STAINING: {
            'DNP_High': ('high', 'background'),
            'DNP_Bgnd': ('background', 'background'),
            'Biotin_High': ('background', 'high'),
            'Biotin_Bgnd': ('background', 'background'),
        },
        ControlProbeType.EXTENSION: {
            'Extension_A': ('high', 'background'),
            'Extension_T': ('high', 'background'),
            'Extension_C': ('background', 'high'),
            'Extension_G': ('background', 'high'),
        },
        ControlProbeType.HYBRIDIZATION: {
            'default': ('high', 'high'),  # Synthetic targets should show high in both
        },
        ControlProbeType.TARGET_REMOVAL: {
            'default': ('background', 'background'),  # Should be removed/low
        },
        ControlProbeType.NEGATIVE: {
            'default': ('background', 'background'),  # Should always be low
        },
    }

    # Thresholds for diagnosis
    THRESHOLDS = {
        'global_low_intensity_green': 300,  # Below this = low
        'global_low_intensity_red': 300,
        'control_high_min': 5000,  # Expected minimum for "high" controls
        'control_background_max': 500,  # Expected maximum for background
        'batch_affected_pct': 0.70,  # 70% samples = batch issue
        'patchy_threshold_pct': 0.10,  # 10% probes with 0 signal = patchy
        'channel_imbalance_ratio': 3.0,  # Red/Green ratio > 3 or < 0.33 = imbalanced
    }

    def __init__(self, manifest_path: Optional[str] = None):
        """
        Initialize detector

        Args:
            manifest_path: Path to manifest file for control probe identification
        """
        self.manifest_path = manifest_path
        self.control_probes = {}

        if manifest_path:
            self._load_control_probes_from_manifest(manifest_path)

    def _load_control_probes_from_manifest(self, manifest_path: str):
        """Load control probe information from manifest"""
        try:
            # Try to read manifest and identify control probes
            manifest_df = pd.read_csv(manifest_path, skiprows=7, low_memory=False)

            # Look for control probe columns
            for col in ['Name', 'IlmnID', 'Probe_ID']:
                if col in manifest_df.columns:
                    for idx, row in manifest_df.iterrows():
                        probe_name = str(row[col])
                        for ctrl_type, patterns in self.CONTROL_PROBE_PATTERNS.items():
                            if any(p.lower() in probe_name.lower() for p in patterns):
                                address = row.get('AddressA_ID') or row.get('Address')
                                if address:
                                    self.control_probes[int(address)] = {
                                        'type': ctrl_type,
                                        'name': probe_name
                                    }
                    break

            logger.info(f"Loaded {len(self.control_probes)} control probes from manifest")

        except Exception as e:
            logger.warning(f"Could not load control probes from manifest: {e}")

    def read_idat_intensities(self, idat_path: str) -> Dict[int, int]:
        """
        Read raw intensities from IDAT file

        Returns:
            Dict mapping probe address to intensity value
        """
        intensities = {}

        try:
            with open(idat_path, 'rb') as f:
                # IDAT file format
                magic = f.read(4)
                if magic != b'IDAT':
                    raise ValueError(f"Invalid IDAT file: {idat_path}")

                version = struct.unpack('<Q', f.read(8))[0]

                # Read field count
                field_count = struct.unpack('<I', f.read(4))[0]

                # Parse fields to find illumina IDs and intensities
                fields = {}
                for _ in range(field_count):
                    field_code = struct.unpack('<H', f.read(2))[0]
                    field_offset = struct.unpack('<Q', f.read(8))[0]
                    fields[field_code] = field_offset

                # Field codes:
                # 1000 = nSNPsRead (number of probes)
                # 102 = IlluminaID (probe addresses)
                # 104 = Mean (intensities)

                if 1000 in fields and 102 in fields and 104 in fields:
                    # Read number of probes
                    f.seek(fields[1000])
                    n_probes = struct.unpack('<I', f.read(4))[0]

                    # Read probe addresses
                    f.seek(fields[102])
                    addresses = struct.unpack(f'<{n_probes}I', f.read(4 * n_probes))

                    # Read intensities
                    f.seek(fields[104])
                    values = struct.unpack(f'<{n_probes}H', f.read(2 * n_probes))

                    intensities = dict(zip(addresses, values))

        except Exception as e:
            logger.error(f"Error reading IDAT file {idat_path}: {e}")

        return intensities

    def analyze_sample(self,
                      green_idat: str,
                      red_idat: str) -> Dict[str, Any]:
        """
        Analyze a single sample's IDAT files

        Args:
            green_idat: Path to green channel IDAT
            red_idat: Path to red channel IDAT

        Returns:
            Dictionary with analysis results
        """
        green_intensities = self.read_idat_intensities(green_idat)
        red_intensities = self.read_idat_intensities(red_idat)

        if not green_intensities or not red_intensities:
            return {'error': 'Could not read IDAT files'}

        # Calculate channel statistics
        green_values = list(green_intensities.values())
        red_values = list(red_intensities.values())

        stats = {
            'green_mean': np.mean(green_values),
            'green_median': np.median(green_values),
            'green_std': np.std(green_values),
            'red_mean': np.mean(red_values),
            'red_median': np.median(red_values),
            'red_std': np.std(red_values),
            'green_low_pct': np.sum(np.array(green_values) < self.THRESHOLDS['global_low_intensity_green']) / len(green_values),
            'red_low_pct': np.sum(np.array(red_values) < self.THRESHOLDS['global_low_intensity_red']) / len(red_values),
            'zero_signal_pct': np.sum((np.array(green_values) == 0) | (np.array(red_values) == 0)) / len(green_values),
        }

        # Analyze control probes if available
        control_results = {}
        if self.control_probes:
            for address, ctrl_info in self.control_probes.items():
                if address in green_intensities and address in red_intensities:
                    ctrl_type = ctrl_info['type']
                    if ctrl_type not in control_results:
                        control_results[ctrl_type] = {'green': [], 'red': [], 'names': []}
                    control_results[ctrl_type]['green'].append(green_intensities[address])
                    control_results[ctrl_type]['red'].append(red_intensities[address])
                    control_results[ctrl_type]['names'].append(ctrl_info['name'])

        # Summarize control probe results
        control_summary = {}
        for ctrl_type, data in control_results.items():
            control_summary[ctrl_type.value] = {
                'mean_green': np.mean(data['green']) if data['green'] else 0,
                'mean_red': np.mean(data['red']) if data['red'] else 0,
                'n_probes': len(data['green']),
            }

        return {
            'channel_stats': stats,
            'control_probes': control_summary,
            'n_probes': len(green_intensities),
        }

    def analyze_batch(self,
                     sample_results: List[Dict],
                     sample_names: List[str]) -> ReagentDiagnosisResult:
        """
        Analyze a batch of samples and diagnose reagent failures

        Args:
            sample_results: List of results from analyze_sample()
            sample_names: List of sample identifiers

        Returns:
            ReagentDiagnosisResult with complete diagnosis
        """
        logger.info("="*70)
        logger.info("[REAGENT-DETECTOR] Starting Batch Reagent Failure Analysis")
        logger.info("="*70)
        logger.info(f"Analyzing {len(sample_results)} samples...")

        diagnosis_details = []
        recommendations = []
        affected_samples = []

        # Aggregate statistics across batch
        batch_stats = {
            'green_means': [],
            'red_means': [],
            'green_medians': [],
            'red_medians': [],
            'low_signal_samples': [],
            'zero_signal_samples': [],
        }

        for i, result in enumerate(sample_results):
            if 'error' in result:
                continue

            stats = result.get('channel_stats', {})
            batch_stats['green_means'].append(stats.get('green_mean', 0))
            batch_stats['red_means'].append(stats.get('red_mean', 0))
            batch_stats['green_medians'].append(stats.get('green_median', 0))
            batch_stats['red_medians'].append(stats.get('red_median', 0))

            # Check for low signal
            if (stats.get('green_median', 0) < self.THRESHOLDS['global_low_intensity_green'] or
                stats.get('red_median', 0) < self.THRESHOLDS['global_low_intensity_red']):
                batch_stats['low_signal_samples'].append(sample_names[i])

            # Check for patchy/zero signal
            if stats.get('zero_signal_pct', 0) > self.THRESHOLDS['patchy_threshold_pct']:
                batch_stats['zero_signal_samples'].append(sample_names[i])

        # Calculate batch-level metrics
        n_samples = len(sample_results)
        n_low_signal = len(batch_stats['low_signal_samples'])
        n_zero_signal = len(batch_stats['zero_signal_samples'])

        batch_green_mean = np.mean(batch_stats['green_means']) if batch_stats['green_means'] else 0
        batch_red_mean = np.mean(batch_stats['red_means']) if batch_stats['red_means'] else 0

        # Determine failure type based on patterns
        primary_failure = ReagentFailureType.NONE
        secondary_failures = []
        confidence = 0.0

        # Aggregate control probe data across samples
        batch_controls = {}
        for result in sample_results:
            for ctrl_type, ctrl_data in result.get('control_probes', {}).items():
                if ctrl_type not in batch_controls:
                    batch_controls[ctrl_type] = {'green': [], 'red': []}
                batch_controls[ctrl_type]['green'].append(ctrl_data.get('mean_green', 0))
                batch_controls[ctrl_type]['red'].append(ctrl_data.get('mean_red', 0))

        # Average control probe values
        control_averages = {}
        for ctrl_type, data in batch_controls.items():
            control_averages[ctrl_type] = {
                'green': np.mean(data['green']) if data['green'] else 0,
                'red': np.mean(data['red']) if data['red'] else 0,
            }

        # ===== DIAGNOSIS LOGIC =====

        # Check batch-wide low signal
        batch_affected = n_low_signal / n_samples > self.THRESHOLDS['batch_affected_pct'] if n_samples > 0 else False

        if batch_affected:
            affected_samples = batch_stats['low_signal_samples']

            # Get hybridization control status
            hyb_controls = control_averages.get('HYBRIDIZATION', {})
            hyb_green = hyb_controls.get('green', 0)
            hyb_red = hyb_controls.get('red', 0)
            hyb_ok = (hyb_green > self.THRESHOLDS['control_high_min'] or
                     hyb_red > self.THRESHOLDS['control_high_min'])

            # Get staining control status
            staining_controls = control_averages.get('STAINING', {})
            staining_green = staining_controls.get('green', 0)
            staining_red = staining_controls.get('red', 0)
            staining_ok = (staining_green > self.THRESHOLDS['control_high_min'] or
                          staining_red > self.THRESHOLDS['control_high_min'])

            # Get extension control status
            extension_controls = control_averages.get('EXTENSION', {})
            extension_green = extension_controls.get('green', 0)
            extension_red = extension_controls.get('red', 0)
            extension_ok = (extension_green > self.THRESHOLDS['control_high_min'] or
                           extension_red > self.THRESHOLDS['control_high_min'])

            logger.info(f"Batch-wide low signal detected: {n_low_signal}/{n_samples} samples affected")
            logger.info(f"Hybridization Controls: Green={hyb_green:.0f}, Red={hyb_red:.0f}, OK={hyb_ok}")
            logger.info(f"Staining Controls: Green={staining_green:.0f}, Red={staining_red:.0f}, OK={staining_ok}")
            logger.info(f"Extension Controls: Green={extension_green:.0f}, Red={extension_red:.0f}, OK={extension_ok}")

            # FALL 1: Alle Samples schwach, Hyb Controls auch niedrig
            # → Sample-independent failure: Hyb-Buffer, Wash, X-Stain, Chip/Ofen
            if not hyb_ok:
                diagnosis_details.append("FALL 1: Batch-weites niedriges Signal + niedrige Hybridization Controls")
                diagnosis_details.append("→ Sample-independent failure nach/bei Hybridisierung")

                if not staining_ok:
                    primary_failure = ReagentFailureType.X_STAIN
                    confidence = 0.85
                    diagnosis_details.append("Staining Controls ebenfalls niedrig → X-Stain Reagenzien wahrscheinlich")
                    recommendations.append("X-Stain Reagenzien pruefen und ggf. ersetzen")
                    recommendations.append("Auf Blasen in Reagenzien achten")
                else:
                    primary_failure = ReagentFailureType.HYB_BUFFER
                    confidence = 0.80
                    diagnosis_details.append("Staining Controls OK → Problem bei Hyb-Buffer/Wash")
                    recommendations.append("Hyb-Mix/PB2/RA1 pruefen (alt? verdunstet?)")
                    recommendations.append("Ofen/Chamber auf Dichtheit pruefen")

                secondary_failures.append(ReagentFailureType.CHIP_OVEN)
                recommendations.append("Chip und Ofen/Chamber inspizieren")

            # FALL 2: Low Signal aber Hyb Controls normal
            # → Sample-dependent failure: NaOH/MA1/MA2/MSM-Block (WGA)
            elif hyb_ok:
                diagnosis_details.append("FALL 2: Niedriges Assay-Signal aber Hybridization Controls normal")
                diagnosis_details.append("→ Sample-dependent failure zwischen Amplifikation und Hybridisierung")

                primary_failure = ReagentFailureType.NAOH
                confidence = 0.75
                secondary_failures.append(ReagentFailureType.WGA_REAGENTS)

                diagnosis_details.append("NaOH-Block verdaechtig (user-supplied, muss frisch sein!)")
                diagnosis_details.append("Alternativ: MA1/MA2/MSM degradiert oder falsch gemischt")

                recommendations.append("KRITISCH: NaOH auf Alter/Qualitaet pruefen!")
                recommendations.append("NaOH muss frisch sein fuer korrekte DNA-Denaturierung")
                recommendations.append("MA1/MA2/MSM Reagenzien pruefen (degradiert? unterdosiert?)")
                recommendations.append("Pipettierfehler bei WGA-Schritt ausschliessen")

        # FALL 3: Staining Controls fallen spezifisch
        if not batch_affected and control_averages.get('STAINING'):
            staining = control_averages['STAINING']
            if staining['green'] < self.THRESHOLDS['control_background_max'] and staining['red'] < self.THRESHOLDS['control_background_max']:
                primary_failure = ReagentFailureType.X_STAIN
                confidence = 0.90
                diagnosis_details.append("FALL 3: Staining Controls zeigen kein Signal")
                diagnosis_details.append("→ X-Stain/Faerbereagenzien Problem")
                recommendations.append("Stain-Reagenzien sofort ersetzen")
                recommendations.append("Auf Blasen im Staining-Schritt achten")

        # FALL 4: Extension Controls fallen
        if not batch_affected and control_averages.get('EXTENSION'):
            extension = control_averages['EXTENSION']
            if extension['green'] < self.THRESHOLDS['control_background_max'] and extension['red'] < self.THRESHOLDS['control_background_max']:
                if primary_failure == ReagentFailureType.NONE:
                    primary_failure = ReagentFailureType.EXTENSION
                    confidence = 0.85
                else:
                    secondary_failures.append(ReagentFailureType.EXTENSION)
                diagnosis_details.append("FALL 4: Extension Controls niedrig")
                diagnosis_details.append("→ Single-Base-Extension oder X-Stain-Enzymmix Problem")
                recommendations.append("Extension-Enzyme pruefen")
                recommendations.append("X-Stain Enzymmix kontrollieren")

        # FALL 5: Patchy/Inseln mit 0-Signal
        if n_zero_signal > 0:
            pct_patchy = n_zero_signal / n_samples if n_samples > 0 else 0
            if pct_patchy > 0.1:
                if primary_failure == ReagentFailureType.NONE:
                    primary_failure = ReagentFailureType.FLOW_BUBBLES
                    confidence = 0.70
                else:
                    secondary_failures.append(ReagentFailureType.FLOW_BUBBLES)
                diagnosis_details.append(f"FALL 5: {n_zero_signal} Samples mit patchigen/null-Signal Regionen")
                diagnosis_details.append("→ Flow/Bubbles/Dispense-Problem wahrscheinlich")
                recommendations.append("Auf Blasen in X-Stain/Wash/Hyb Reagenzien pruefen")
                recommendations.append("Dispense-System kalibrieren")
                affected_samples.extend(batch_stats['zero_signal_samples'])

        # Kein Problem erkannt
        if primary_failure == ReagentFailureType.NONE:
            diagnosis_details.append("Keine offensichtlichen Reagenz-Probleme erkannt")
            confidence = 0.90
            recommendations.append("Routinemaessige QC-Ueberwachung fortsetzen")

        # Remove duplicate affected samples
        affected_samples = list(set(affected_samples))

        # Build control probe results
        control_probe_results = {}
        for ctrl_type, data in control_averages.items():
            status = "OK"
            if data['green'] < self.THRESHOLDS['control_background_max'] and data['red'] < self.THRESHOLDS['control_background_max']:
                status = "FAILED"
            elif data['green'] < self.THRESHOLDS['control_high_min'] and data['red'] < self.THRESHOLDS['control_high_min']:
                status = "WARNING"

            control_probe_results[ctrl_type] = ControlProbeResult(
                probe_type=ControlProbeType[ctrl_type] if ctrl_type in ControlProbeType.__members__ else ControlProbeType.NEGATIVE,
                mean_green=data['green'],
                mean_red=data['red'],
                expected_green="varies",
                expected_red="varies",
                status=status,
                details=f"Green={data['green']:.0f}, Red={data['red']:.0f}"
            )

        # Build channel statistics
        channel_statistics = {
            'batch_green_mean': batch_green_mean,
            'batch_red_mean': batch_red_mean,
            'batch_green_median': np.median(batch_stats['green_medians']) if batch_stats['green_medians'] else 0,
            'batch_red_median': np.median(batch_stats['red_medians']) if batch_stats['red_medians'] else 0,
            'low_signal_sample_count': n_low_signal,
            'zero_signal_sample_count': n_zero_signal,
            'total_samples': n_samples,
        }

        result = ReagentDiagnosisResult(
            primary_failure=primary_failure,
            confidence=confidence,
            secondary_failures=secondary_failures,
            control_probe_results=control_probe_results,
            channel_statistics=channel_statistics,
            diagnosis_details=diagnosis_details,
            recommendations=recommendations,
            affected_samples=affected_samples,
            batch_affected=batch_affected,
            raw_data={
                'batch_stats': batch_stats,
                'control_averages': control_averages,
            }
        )

        self._log_results(result)

        return result

    def _log_results(self, result: ReagentDiagnosisResult):
        """Log diagnosis results"""
        logger.info("")
        logger.info("="*70)
        logger.info("[REAGENT-DETECTOR] DIAGNOSIS RESULTS")
        logger.info("="*70)
        logger.info(f"Primary Failure: {result.primary_failure.value}")
        logger.info(f"Confidence: {result.confidence:.1%}")
        logger.info(f"Batch Affected: {result.batch_affected}")
        logger.info(f"Secondary Failures: {[f.value for f in result.secondary_failures]}")
        logger.info(f"Affected Samples: {len(result.affected_samples)}")
        logger.info("")

        logger.info("Channel Statistics:")
        for key, value in result.channel_statistics.items():
            logger.info(f"  {key}: {value}")
        logger.info("")

        if result.control_probe_results:
            logger.info("Control Probe Results:")
            for name, ctrl in result.control_probe_results.items():
                logger.info(f"  {name}: {ctrl.status} - {ctrl.details}")
            logger.info("")

        logger.info("Diagnosis Details:")
        for detail in result.diagnosis_details:
            logger.info(f"  {detail}")
        logger.info("")

        logger.info("Recommendations:")
        for rec in result.recommendations:
            logger.info(f"  → {rec}")
        logger.info("="*70)

    def analyze_from_beta_values(self,
                                beta_values: Dict[str, Dict[str, float]],
                                call_rates: Optional[Dict[str, float]] = None) -> ReagentDiagnosisResult:
        """
        Simplified analysis using beta values instead of raw IDAT

        This is a fallback when raw IDAT data is not available.
        Uses beta value distribution patterns to infer reagent issues.

        Args:
            beta_values: {sample_id: {probe_id: beta_value}}
            call_rates: Optional {sample_id: call_rate}

        Returns:
            ReagentDiagnosisResult
        """
        logger.info("="*70)
        logger.info("[REAGENT-DETECTOR] Starting Beta-Value Based Analysis")
        logger.info("="*70)
        logger.info("Note: Using beta values - limited control probe analysis")

        diagnosis_details = []
        recommendations = []
        affected_samples = []

        n_samples = len(beta_values)

        # Analyze beta value distributions
        sample_stats = {}
        low_quality_samples = []

        for sample_id, probes in beta_values.items():
            values = np.array(list(probes.values()))

            # Calculate distribution metrics
            near_zero = np.sum(values < 0.1) / len(values)
            near_one = np.sum(values > 0.9) / len(values)
            middle_cluster = np.sum((values > 0.4) & (values < 0.6)) / len(values)

            # A well-working assay should have clear clusters near 0 and 1 (homozygous)
            # and some in the middle (heterozygous)
            # If most values are in the middle or extreme low signal, it's a problem

            sample_stats[sample_id] = {
                'mean': np.mean(values),
                'std': np.std(values),
                'near_zero_pct': near_zero,
                'near_one_pct': near_one,
                'middle_pct': middle_cluster,
            }

            # High middle percentage with low extremes suggests hybridization/signal issues
            if middle_cluster > 0.5 and (near_zero + near_one) < 0.3:
                low_quality_samples.append(sample_id)

        # Determine batch effect
        batch_affected = len(low_quality_samples) / n_samples > 0.7 if n_samples > 0 else False

        primary_failure = ReagentFailureType.NONE
        secondary_failures = []
        confidence = 0.5  # Lower confidence without control probes

        if batch_affected:
            affected_samples = low_quality_samples

            # Check call rates to distinguish failure types
            if call_rates:
                low_call_rate_samples = [s for s, r in call_rates.items() if r < 0.90]
                call_rate_batch_affected = len(low_call_rate_samples) / n_samples > 0.7 if n_samples > 0 else False

                if call_rate_batch_affected:
                    # Low call rates + batch effect suggests sample-dependent failure
                    primary_failure = ReagentFailureType.NAOH
                    secondary_failures.append(ReagentFailureType.WGA_REAGENTS)
                    confidence = 0.65

                    diagnosis_details.append("Batch-weites niedriges Signal mit niedrigen Call Rates")
                    diagnosis_details.append("→ Sample-dependent failure wahrscheinlich")
                    diagnosis_details.append("NaOH/WGA-Block verdaechtig")

                    recommendations.append("KRITISCH: NaOH-Qualitaet pruefen!")
                    recommendations.append("MA1/MA2/MSM Reagenzien kontrollieren")
            else:
                # Without call rates, assume general reagent issue
                primary_failure = ReagentFailureType.UNKNOWN
                confidence = 0.50

                diagnosis_details.append("Batch-weites Signal-Problem erkannt")
                diagnosis_details.append("Ohne Control-Probe-Daten keine genaue Diagnose moeglich")

                recommendations.append("IDAT-Dateien mit Control-Probes analysieren fuer genauere Diagnose")
                recommendations.append("Alle Reagenzien auf Haltbarkeit pruefen")

        if primary_failure == ReagentFailureType.NONE:
            diagnosis_details.append("Keine offensichtlichen Reagenz-Probleme in Beta-Werten erkannt")
            confidence = 0.70
            recommendations.append("Fuer detaillierte Diagnose IDAT-Analyse mit Control-Probes durchfuehren")

        return ReagentDiagnosisResult(
            primary_failure=primary_failure,
            confidence=confidence,
            secondary_failures=secondary_failures,
            control_probe_results={},
            channel_statistics={
                'n_samples': n_samples,
                'low_quality_samples': len(low_quality_samples),
            },
            diagnosis_details=diagnosis_details,
            recommendations=recommendations,
            affected_samples=affected_samples,
            batch_affected=batch_affected,
            raw_data={'sample_stats': sample_stats}
        )


def analyze_from_results_file(results_csv: str,
                             output_file: str = None) -> ReagentDiagnosisResult:
    """
    Convenience function to analyze from SNP results CSV

    Args:
        results_csv: Path to snp_results.csv
        output_file: Optional path to save JSON results

    Returns:
        ReagentDiagnosisResult
    """
    logger.info(f"Loading results from {results_csv}...")

    df = pd.read_csv(results_csv)

    # Extract beta values per sample
    beta_values = {}
    call_rates = {}

    for sample in df['sample'].unique():
        sample_data = df[df['sample'] == sample]
        beta_values[sample] = dict(zip(sample_data['probe_id'], sample_data['beta']))

        # Calculate call rate
        total = len(sample_data)
        nc_count = len(sample_data[sample_data['genotype'] == 'NC'])
        call_rates[sample] = (total - nc_count) / total if total > 0 else 0

    # Run analysis
    detector = ReagentFailureDetector()
    result = detector.analyze_from_beta_values(beta_values, call_rates=call_rates)

    # Save results
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        result_dict = {
            'primary_failure': result.primary_failure.value,
            'confidence': result.confidence,
            'secondary_failures': [f.value for f in result.secondary_failures],
            'diagnosis_details': result.diagnosis_details,
            'recommendations': result.recommendations,
            'affected_samples': result.affected_samples,
            'batch_affected': result.batch_affected,
            'channel_statistics': result.channel_statistics,
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result_dict, f, indent=2, ensure_ascii=False)

        logger.info(f"Results saved to {output_file}")

    return result


def main():
    """Command-line interface"""
    import argparse

    parser = argparse.ArgumentParser(description='Illumina Reagent Failure Detector')
    parser.add_argument('--results', help='Path to snp_results.csv')
    parser.add_argument('--idat-dir', help='Directory containing IDAT files')
    parser.add_argument('--manifest', help='Path to manifest file')
    parser.add_argument('--output', help='Output JSON file')

    args = parser.parse_args()

    if args.results:
        result = analyze_from_results_file(args.results, args.output)
    else:
        print("Please provide --results or --idat-dir")
        return

    # Print summary
    print(f"\n{'='*60}")
    print(f"PRIMARY FAILURE: {result.primary_failure.value}")
    print(f"Confidence: {result.confidence:.1%}")
    print(f"Batch Affected: {result.batch_affected}")
    print(f"{'='*60}")
    print("\nRecommendations:")
    for rec in result.recommendations:
        print(f"  → {rec}")
    print()


if __name__ == '__main__':
    main()
