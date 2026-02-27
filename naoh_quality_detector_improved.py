#!/usr/bin/env python3
"""
NaOH Quality Detector - Improved Version
Erkennt abgelaufenes oder kontaminiertes NaOH direkt aus IDAT + Manifest

Kombiniert:
- Direkte IDAT-Analyse (Raw-Intensitaeten)
- Control Probe Analysis (Staining, Hybridization)
- Manifest-Integration fuer Control-Type Mapping
- Batch-Effekt-Erkennung
- Call Rate und Beta-Distribution Analyse

Typische Fehlerbilder bei defektem oder kontaminiertem NaOH:
1. Unvollstaendige Denaturierung -> reduzierte Signale
2. Niedrige Staining-Control Werte
3. Niedrige Hybridization-Control Werte
4. Hoher Anteil an Failed Probes (Intensitaet < Threshold)
5. Batch-weite uniforme Fehler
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
    WARNING = "WARNING"
    FAIL = "FAIL"
    POSSIBLE_NAOH_ISSUE = "POSSIBLE_NAOH_ISSUE"
    UNKNOWN = "UNKNOWN"


@dataclass
class NaOHDiagnosticResult:
    """Result of NaOH quality diagnosis"""
    status: NaOHQualityStatus
    confidence: float
    indicators: List[str]
    affected_samples: List[str]
    batch_affected: bool
    recommendations: List[str]
    details: Dict


# =============================================================================
# THRESHOLDS - Kalibriert fuer Illumina BeadChip Arrays
# =============================================================================

THRESHOLDS = {
    # Raw Intensitaets-Schwellen (direkt aus IDAT)
    'min_mean_intensity': 5000,      # Globale mittlere Intensitaet
    'min_median_intensity': 4000,    # Globale mediane Intensitaet
    'min_staining_mean': 8000,       # Staining-Control-Mittel
    'min_hyb_mean': 4000,            # Hybridization-Control-Mittel
    'low_probe_intensity': 1000,     # Schwelle fuer "failed" Probes

    # Proben-basierte Schwellen
    'max_failed_fraction_warning': 0.05,   # >5% failed Probes = Warning
    'max_failed_fraction_fail': 0.15,      # >15% failed Probes = Fail

    # Batch-Effekt Schwellen
    'batch_effect_sample_pct': 0.70,  # 70% Samples betroffen = Batch-Problem
    'uniform_failure_cv': 0.20,       # Niedriger CV = uniformes Batch-Problem

    # Call Rate Schwellen
    'min_call_rate_warning': 0.95,    # <95% = Warning
    'min_call_rate_fail': 0.90,       # <90% = Fail

    # Beta Distribution
    'abnormal_skewness': 2.0,         # Stark schiefe Verteilung
    'nc_boundary_high_pct': 0.30,     # >30% in NC-Grenzbereichen
}


def robust_mean(values: np.ndarray, low_q: float = 0.05, high_q: float = 0.95) -> float:
    """
    Berechnet robusten Mittelwert mit Quantil-Trimming

    Args:
        values: Array von Werten
        low_q: Unteres Quantil zum Trimmen
        high_q: Oberes Quantil zum Trimmen

    Returns:
        Getrimmter Mittelwert
    """
    if len(values) == 0:
        return np.nan

    values = np.array(values)
    values = values[~np.isnan(values)]

    if len(values) == 0:
        return np.nan

    q_low, q_high = np.quantile(values, [low_q, high_q])
    trimmed = values[(values >= q_low) & (values <= q_high)]

    return float(np.mean(trimmed)) if len(trimmed) > 0 else float(np.mean(values))


class NaOHQualityDetectorImproved:
    """
    Verbesserter NaOH Quality Detector mit direkter IDAT-Analyse
    """

    def __init__(self, manifest_path: Optional[str] = None):
        """
        Initialize detector

        Args:
            manifest_path: Pfad zur Manifest-CSV fuer Control-Type Mapping
        """
        self.manifest_path = manifest_path
        self.addr2control = {}

        if manifest_path:
            self._load_manifest_control_types(manifest_path)

    def _load_manifest_control_types(self, manifest_path: str):
        """Lade Control-Type Mapping aus Manifest [Controls] Sektion.

        NovoScreen und andere Illumina Manifeste haben eine [Controls] Sektion am Ende:
        Format: address:address:address:address,control_type,color,extended_type
        Beispiel: 0027630314:0027630314:0027630314:0027630314,Staining,Red,DNP (High)
        """
        try:
            # Erst versuchen, [Controls] Sektion zu finden und parsen
            with open(manifest_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()

            controls_start = -1
            for i, line in enumerate(lines):
                if '[Controls]' in line:
                    controls_start = i + 1
                    break

            if controls_start != -1:
                # Parse [Controls] section
                logger.info(f"Found [Controls] section at line {controls_start}")

                for line in lines[controls_start:]:
                    line = line.strip()
                    if not line or line.startswith('['):
                        break

                    parts = line.split(',')
                    if len(parts) >= 2:
                        # Address format: 0027630314:0027630314:0027630314:0027630314
                        addr_str = parts[0].split(':')[0]
                        control_type = parts[1].strip()

                        try:
                            # Handle addresses with leading zeros
                            address = int(addr_str.lstrip('0') or '0')
                            self.addr2control[address] = control_type
                        except (ValueError, TypeError):
                            continue

                logger.info(f"Loaded {len(self.addr2control)} control mappings from [Controls] section")

                # Log control types found
                if self.addr2control:
                    control_types = set(self.addr2control.values())
                    logger.info(f"Control types: {', '.join(sorted(control_types))}")
                return

            # Fallback: Try column-based approach for older manifests
            logger.info("No [Controls] section found, trying column-based approach...")
            manifest = pd.read_csv(manifest_path, low_memory=False)

            # Finde Address-Spalten
            addr_cols = [c for c in manifest.columns if 'Address' in c and 'ID' in c]
            if not addr_cols:
                addr_cols = [c for c in manifest.columns if 'Address' in c]

            # Finde Control-Type Spalte
            control_cols = [c for c in manifest.columns
                          if 'Control' in c or 'control' in c or 'Type' in c]

            if addr_cols and control_cols:
                control_col = control_cols[0]
                logger.info(f"Using control column: {control_col}")

                for _, row in manifest.iterrows():
                    ctype = str(row[control_col]) if pd.notna(row[control_col]) else ""
                    for col in addr_cols:
                        addr = row.get(col)
                        if pd.notna(addr):
                            try:
                                self.addr2control[int(addr)] = ctype
                            except (ValueError, TypeError):
                                pass

                logger.info(f"Loaded {len(self.addr2control)} address->control mappings")
            else:
                logger.warning("No control type information found in manifest")

        except Exception as e:
            logger.warning(f"Could not load manifest control types: {e}")

    def analyze_idat_direct(self,
                           idat_dir: str,
                           output_file: Optional[str] = None) -> NaOHDiagnosticResult:
        """
        Analysiere IDATs direkt fuer NaOH-Qualitaet

        Args:
            idat_dir: Verzeichnis mit IDAT-Dateien
            output_file: Optional Output-Datei

        Returns:
            NaOHDiagnosticResult
        """
        try:
            # Versuche pyIDAT zu verwenden
            from pyIDAT import IDAT
            return self._analyze_with_pyidat(idat_dir, output_file)
        except ImportError:
            logger.warning("pyIDAT not available, trying mepylome...")
            try:
                from mepylome import IdatParser
                return self._analyze_with_mepylome(idat_dir, output_file)
            except ImportError:
                logger.error("Neither pyIDAT nor mepylome available for IDAT parsing")
                return self._create_unknown_result("IDAT parser not available")

    def _analyze_with_pyidat(self, idat_dir: str, output_file: Optional[str]) -> NaOHDiagnosticResult:
        """Analyse mit pyIDAT"""
        from pyIDAT import IDAT

        idat_path = Path(idat_dir)
        # First try direct, then recursive search in subdirectories
        green_files = sorted(idat_path.glob("*_Grn.idat")) + sorted(idat_path.glob("*Grn.idat"))
        red_files = sorted(idat_path.glob("*_Red.idat")) + sorted(idat_path.glob("*Red.idat"))
        if not green_files:
            logger.info("No IDAT files in root, searching subdirectories...")
            green_files = sorted(idat_path.glob("**/*_Grn.idat")) + sorted(idat_path.glob("**/*Grn.idat"))
            red_files = sorted(idat_path.glob("**/*_Red.idat")) + sorted(idat_path.glob("**/*Red.idat"))

        # Mapping nach Sample-ID
        def get_sample_id(p: Path) -> str:
            name = p.stem
            # Entferne _Grn oder _Red
            for suffix in ['_Grn', '_Red', 'Grn', 'Red']:
                if name.endswith(suffix):
                    name = name[:-len(suffix)]
            return name

        green_map = {get_sample_id(p): p for p in green_files}
        red_map = {get_sample_id(p): p for p in red_files}
        common_samples = sorted(set(green_map.keys()) & set(red_map.keys()))

        if not common_samples:
            return self._create_unknown_result("No IDAT pairs found")

        logger.info(f"Found {len(common_samples)} IDAT sample pairs")

        sample_results = []

        for sid in common_samples:
            logger.info(f"Processing {sid}...")

            try:
                grn = IDAT(green_map[sid])
                red = IDAT(red_map[sid])

                grn_addr = grn.data['IlluminaID'].astype(int)
                grn_int = grn.data['Mean'].astype(float)
                red_int = red.data['Mean'].astype(float)

                result = self._analyze_sample_intensities(
                    sid, grn_addr, grn_int, red_int
                )
                sample_results.append(result)

            except Exception as e:
                logger.warning(f"Error processing {sid}: {e}")

        return self._aggregate_results(sample_results, output_file)

    def _analyze_with_mepylome(self, idat_dir: str, output_file: Optional[str]) -> NaOHDiagnosticResult:
        """Analyse mit mepylome"""
        from mepylome import IdatParser

        idat_path = Path(idat_dir)
        green_files = sorted(idat_path.glob("*_Grn.idat")) + sorted(idat_path.glob("*Grn.idat"))

        sample_results = []

        for grn_path in green_files:
            # Finde korrespondierendes Red IDAT
            red_path = Path(str(grn_path).replace('_Grn.idat', '_Red.idat').replace('Grn.idat', 'Red.idat'))

            if not red_path.exists():
                continue

            sid = grn_path.stem.replace('_Grn', '').replace('Grn', '')
            logger.info(f"Processing {sid}...")

            try:
                grn = IdatParser(str(grn_path))
                red = IdatParser(str(red_path))

                grn_addr = grn.illumina_ids
                grn_int = grn.probe_means
                red_int = red.probe_means

                result = self._analyze_sample_intensities(
                    sid, grn_addr, grn_int, red_int
                )
                sample_results.append(result)

            except Exception as e:
                logger.warning(f"Error processing {sid}: {e}")

        if not sample_results:
            return self._create_unknown_result("No samples processed successfully")

        return self._aggregate_results(sample_results, output_file)

    def _analyze_sample_intensities(self,
                                    sample_id: str,
                                    addresses: np.ndarray,
                                    green_intensities: np.ndarray,
                                    red_intensities: np.ndarray) -> Dict:
        """
        Analysiere Intensitaeten eines Samples
        """
        # Globale Intensitaet
        all_intensities = np.concatenate([green_intensities, red_intensities])
        global_mean = float(np.nanmean(all_intensities))
        global_median = float(np.nanmedian(all_intensities))

        # Control Probe Analyse
        staining_values = []
        hyb_values = []

        for i, addr in enumerate(addresses):
            ctype = self.addr2control.get(int(addr), "").upper()
            if "STAIN" in ctype:
                staining_values.append(green_intensities[i])
            elif "HYB" in ctype:
                hyb_values.append(green_intensities[i])

        staining_mean = robust_mean(np.array(staining_values)) if staining_values else np.nan
        hyb_mean = robust_mean(np.array(hyb_values)) if hyb_values else np.nan

        # Failed Fraction (Probes unter Schwelle)
        failed_fraction = float(np.sum(green_intensities < THRESHOLDS['low_probe_intensity']) / len(green_intensities))

        # Status bestimmen
        reasons = []

        if not np.isnan(global_mean) and global_mean < THRESHOLDS['min_mean_intensity']:
            reasons.append("low_global_intensity")

        if not np.isnan(staining_mean) and staining_mean < THRESHOLDS['min_staining_mean']:
            reasons.append("low_staining_ctrl")

        if not np.isnan(hyb_mean) and hyb_mean < THRESHOLDS['min_hyb_mean']:
            reasons.append("low_hyb_ctrl")

        if failed_fraction > THRESHOLDS['max_failed_fraction_fail']:
            reasons.append("high_failed_fraction_critical")
        elif failed_fraction > THRESHOLDS['max_failed_fraction_warning']:
            reasons.append("high_failed_fraction_warning")

        # Status
        if len(reasons) >= 3:
            status = "FAIL"
        elif len(reasons) >= 1:
            status = "POSSIBLE_NAOH_ISSUE"
        else:
            status = "OK"

        return {
            'sample_id': sample_id,
            'mean_intensity': global_mean,
            'median_intensity': global_median,
            'staining_mean': staining_mean,
            'hyb_mean': hyb_mean,
            'failed_fraction': failed_fraction,
            'n_beads': len(green_intensities),
            'status': status,
            'reasons': reasons
        }

    def _aggregate_results(self,
                          sample_results: List[Dict],
                          output_file: Optional[str]) -> NaOHDiagnosticResult:
        """Aggregiere Sample-Ergebnisse zu Batch-Diagnose"""

        if not sample_results:
            return self._create_unknown_result("No sample results")

        indicators = []
        affected_samples = []

        n_samples = len(sample_results)
        fail_count = sum(1 for r in sample_results if r['status'] == 'FAIL')
        issue_count = sum(1 for r in sample_results if r['status'] == 'POSSIBLE_NAOH_ISSUE')

        # Sammle betroffene Samples
        for r in sample_results:
            if r['status'] != 'OK':
                affected_samples.append(r['sample_id'])

        # Batch-Statistiken
        mean_intensities = [r['mean_intensity'] for r in sample_results if not np.isnan(r['mean_intensity'])]
        failed_fractions = [r['failed_fraction'] for r in sample_results]

        batch_mean_intensity = np.mean(mean_intensities) if mean_intensities else 0
        batch_mean_failed = np.mean(failed_fractions) if failed_fractions else 0

        # Batch-Effekt pruefen
        affected_pct = len(affected_samples) / n_samples
        batch_affected = affected_pct > THRESHOLDS['batch_effect_sample_pct']

        # CV der Failed Fractions (niedriger CV = uniformes Problem)
        if failed_fractions:
            ff_std = np.std(failed_fractions)
            ff_mean = np.mean(failed_fractions)
            ff_cv = ff_std / ff_mean if ff_mean > 0 else 1.0
            uniform_failure = ff_cv < THRESHOLDS['uniform_failure_cv'] and ff_mean > 0.05
        else:
            ff_cv = 1.0
            uniform_failure = False

        # Indikatoren erstellen
        if batch_mean_intensity < THRESHOLDS['min_mean_intensity']:
            indicators.append(f"LOW BATCH INTENSITY: {batch_mean_intensity:.0f} (expected >{THRESHOLDS['min_mean_intensity']})")

        if batch_mean_failed > THRESHOLDS['max_failed_fraction_warning']:
            indicators.append(f"HIGH BATCH FAILED FRACTION: {batch_mean_failed:.1%}")

        if batch_affected:
            indicators.append(f"BATCH-WIDE ISSUE: {affected_pct:.1%} samples affected")

        if uniform_failure:
            indicators.append(f"UNIFORM FAILURE PATTERN: CV={ff_cv:.3f} (suggests batch-wide NaOH issue)")

        # Gesamtstatus bestimmen
        if fail_count > n_samples * 0.5 or (batch_affected and uniform_failure):
            status = NaOHQualityStatus.FAIL
            confidence = 0.9
        elif fail_count > 0 or issue_count > n_samples * 0.3:
            status = NaOHQualityStatus.POSSIBLE_NAOH_ISSUE
            confidence = 0.7
        elif issue_count > 0:
            status = NaOHQualityStatus.WARNING
            confidence = 0.5
        else:
            status = NaOHQualityStatus.OK
            confidence = 0.9

        # Empfehlungen
        recommendations = self._generate_recommendations(status, indicators, batch_affected)

        # Details
        details = {
            'sample_results': sample_results,
            'batch_statistics': {
                'n_samples': n_samples,
                'fail_count': fail_count,
                'issue_count': issue_count,
                'affected_pct': affected_pct,
                'batch_mean_intensity': batch_mean_intensity,
                'batch_mean_failed_fraction': batch_mean_failed,
                'failed_fraction_cv': ff_cv,
                'uniform_failure_detected': uniform_failure
            }
        }

        result = NaOHDiagnosticResult(
            status=status,
            confidence=confidence,
            indicators=indicators,
            affected_samples=affected_samples,
            batch_affected=batch_affected,
            recommendations=recommendations,
            details=details
        )

        # Logging
        self._log_results(result)

        # Save if output file specified
        if output_file:
            self._save_results(result, output_file)

        return result

    def analyze_from_beta_values(self,
                                beta_values: Dict[str, Dict[str, float]],
                                call_rates: Optional[Dict[str, float]] = None,
                                output_file: Optional[str] = None) -> NaOHDiagnosticResult:
        """
        Analysiere NaOH-Qualitaet aus Beta-Werten (Fallback wenn keine IDATs verfuegbar)

        Args:
            beta_values: {sample_id: {probe_id: beta}}
            call_rates: Optional {sample_id: call_rate}
            output_file: Optional output path

        Returns:
            NaOHDiagnosticResult
        """
        logger.info("="*70)
        logger.info("[NAOH-DETECTOR] Analyzing from Beta Values (indirect method)")
        logger.info("="*70)

        indicators = []
        affected_samples = []
        n_samples = len(beta_values)

        sample_stats = {}

        for sample_id, probes in beta_values.items():
            values = np.array(list(probes.values()))

            if len(values) == 0:
                continue

            # Analysiere Beta-Verteilung
            near_zero = np.sum(values < 0.1) / len(values)
            near_one = np.sum(values > 0.9) / len(values)
            near_half = np.sum((values > 0.4) & (values < 0.6)) / len(values)

            # NC-artige Werte (Grenzbereiche)
            nc_like = np.sum((values > 0.25) & (values < 0.35) |
                            (values > 0.65) & (values < 0.75)) / len(values)

            # Low-Signal Score
            low_signal_score = nc_like + near_half * 0.5

            sample_stats[sample_id] = {
                'n_probes': len(values),
                'mean_beta': float(np.mean(values)),
                'std_beta': float(np.std(values)),
                'near_zero_pct': float(near_zero),
                'near_one_pct': float(near_one),
                'near_half_pct': float(near_half),
                'nc_like_pct': float(nc_like),
                'low_signal_score': float(low_signal_score)
            }

            if low_signal_score > THRESHOLDS['nc_boundary_high_pct']:
                affected_samples.append(sample_id)

        # Batch-Analyse
        affected_pct = len(affected_samples) / n_samples if n_samples > 0 else 0
        batch_affected = affected_pct > THRESHOLDS['batch_effect_sample_pct']

        if batch_affected:
            indicators.append(f"BATCH-WIDE LOW SIGNAL: {affected_pct:.1%} samples affected")

        # Call Rate Analyse
        if call_rates:
            low_cr_samples = [s for s, cr in call_rates.items()
                            if cr < THRESHOLDS['min_call_rate_warning']]
            if len(low_cr_samples) / len(call_rates) > 0.5:
                indicators.append(f"BATCH CALL RATE DROP: {np.mean(list(call_rates.values())):.1%} average")
                batch_affected = True

        # Status bestimmen
        if batch_affected and len(indicators) >= 2:
            status = NaOHQualityStatus.POSSIBLE_NAOH_ISSUE
            confidence = 0.6
        elif len(indicators) > 0:
            status = NaOHQualityStatus.WARNING
            confidence = 0.5
        else:
            status = NaOHQualityStatus.OK
            confidence = 0.8

        recommendations = self._generate_recommendations(status, indicators, batch_affected)

        result = NaOHDiagnosticResult(
            status=status,
            confidence=confidence,
            indicators=indicators,
            affected_samples=affected_samples,
            batch_affected=batch_affected,
            recommendations=recommendations,
            details={
                'sample_statistics': sample_stats,
                'analysis_method': 'beta_values_indirect'
            }
        )

        self._log_results(result)

        if output_file:
            self._save_results(result, output_file)

        return result

    def _generate_recommendations(self,
                                 status: NaOHQualityStatus,
                                 indicators: List[str],
                                 batch_affected: bool) -> List[str]:
        """Generiere Empfehlungen"""
        recommendations = []

        if status == NaOHQualityStatus.FAIL:
            recommendations.extend([
                "KRITISCH: NaOH-Qualitaet sehr wahrscheinlich beeintraechtigt!",
                "1. NaOH-Loesung SOFORT ersetzen",
                "2. Haltbarkeitsdatum ueberpruefen",
                "3. Lagerungsbedingungen kontrollieren (kuehle, dunkle Lagerung)",
                "4. Betroffene Proben mit frischem NaOH wiederholen",
                "5. Kontamination der NaOH-Flasche ausschliessen"
            ])
        elif status == NaOHQualityStatus.POSSIBLE_NAOH_ISSUE:
            recommendations.extend([
                "WARNUNG: Moegliche NaOH-Qualitaetsprobleme erkannt",
                "1. NaOH-Haltbarkeitsdatum pruefen",
                "2. Bei naechstem Run neues NaOH verwenden",
                "3. Kritische Proben ggf. wiederholen",
                "4. Signalintensitaeten mit frueheren Runs vergleichen"
            ])
        elif status == NaOHQualityStatus.WARNING:
            recommendations.extend([
                "Leichte Auffaelligkeiten - NaOH ueberpruefen",
                "1. Haltbarkeitsdatum kontrollieren",
                "2. Bei weiteren Problemen neues NaOH verwenden"
            ])
        else:
            recommendations.extend([
                "NaOH-Qualitaet scheint in Ordnung",
                "Routinemaessige Ueberwachung fortsetzen"
            ])

        if batch_affected:
            recommendations.append("HINWEIS: Batch-weites Problem - alle Proben dieses Laufs betroffen")

        return recommendations

    def _create_unknown_result(self, reason: str) -> NaOHDiagnosticResult:
        """Erstelle Unknown-Result"""
        return NaOHDiagnosticResult(
            status=NaOHQualityStatus.UNKNOWN,
            confidence=0.0,
            indicators=[f"Could not analyze: {reason}"],
            affected_samples=[],
            batch_affected=False,
            recommendations=["Manual inspection recommended"],
            details={'error': reason}
        )

    def _log_results(self, result: NaOHDiagnosticResult):
        """Log Results"""
        logger.info("")
        logger.info("="*70)
        logger.info("[NAOH-DETECTOR] ANALYSIS RESULTS")
        logger.info("="*70)
        logger.info(f"Status: {result.status.value}")
        logger.info(f"Confidence: {result.confidence:.1%}")
        logger.info(f"Batch Affected: {result.batch_affected}")
        logger.info(f"Affected Samples: {len(result.affected_samples)}")

        if result.indicators:
            logger.info("\nIndicators:")
            for ind in result.indicators:
                logger.info(f"  - {ind}")

        logger.info("\nRecommendations:")
        for rec in result.recommendations:
            logger.info(f"  {rec}")
        logger.info("="*70)

    def _save_results(self, result: NaOHDiagnosticResult, output_file: str):
        """Save results to file"""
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
            json.dump(result_dict, f, indent=2, ensure_ascii=False, default=str)

        logger.info(f"Results saved to {output_file}")


# =============================================================================
# Convenience Functions
# =============================================================================

def analyze_idat_directory(idat_dir: str,
                          manifest_path: Optional[str] = None,
                          output_file: Optional[str] = None) -> NaOHDiagnosticResult:
    """
    Analysiere IDAT-Verzeichnis direkt

    Args:
        idat_dir: Pfad zu IDAT-Dateien
        manifest_path: Optional Manifest fuer Control-Type Mapping
        output_file: Optional Output JSON

    Returns:
        NaOHDiagnosticResult
    """
    detector = NaOHQualityDetectorImproved(manifest_path)
    return detector.analyze_idat_direct(idat_dir, output_file)


def analyze_from_snp_results(results_csv: str,
                            output_file: Optional[str] = None) -> NaOHDiagnosticResult:
    """
    Analysiere aus SNP Results CSV (Fallback)

    Args:
        results_csv: Pfad zu snp_results.csv
        output_file: Optional Output JSON

    Returns:
        NaOHDiagnosticResult
    """
    logger.info(f"Loading results from {results_csv}...")

    df = pd.read_csv(results_csv)

    beta_values = {}
    call_rates = {}

    for sample in df['sample'].unique():
        sample_data = df[df['sample'] == sample]
        beta_values[sample] = dict(zip(sample_data['probe_id'], sample_data['beta']))

        total = len(sample_data)
        nc_count = len(sample_data[sample_data['genotype'] == 'NC'])
        call_rates[sample] = (total - nc_count) / total if total > 0 else 0

    detector = NaOHQualityDetectorImproved()
    return detector.analyze_from_beta_values(beta_values, call_rates, output_file)


def main():
    """CLI Interface"""
    import argparse

    parser = argparse.ArgumentParser(description='Improved NaOH Quality Detector')
    parser.add_argument('--idat-dir', help='IDAT directory for direct analysis')
    parser.add_argument('--manifest', help='Manifest CSV for control type mapping')
    parser.add_argument('--results', help='SNP results CSV (alternative to IDAT)')
    parser.add_argument('--output', help='Output JSON file')

    args = parser.parse_args()

    if args.idat_dir:
        result = analyze_idat_directory(args.idat_dir, args.manifest, args.output)
    elif args.results:
        result = analyze_from_snp_results(args.results, args.output)
    else:
        parser.print_help()
        return

    print(f"\n{'='*60}")
    print(f"NaOH QUALITY STATUS: {result.status.value}")
    print(f"Confidence: {result.confidence:.1%}")
    print(f"Batch Affected: {result.batch_affected}")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    main()
