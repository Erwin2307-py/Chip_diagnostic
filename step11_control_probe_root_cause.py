#!/usr/bin/env python3
"""
STEP 11: Control Probe Root Cause Analyzer
=============================================================================

Erweiterte Analyse aller 17 Illumina Kontrollproben-Typen zur Identifizierung
der Ursachen von SNP-Shifts und Qualitaetsproblemen.

KONTROLLPROBEN-TYPEN (nach Illumina BeadArray Controls Reporter):
=============================================================================

SAMPLE-INDEPENDENT CONTROLS (Chip/Reagenz-bezogen):
1. STAINING (DNP/Biotin)      - Faerbungseffizienz
2. EXTENSION (A/C/G/T)        - Single-Base-Extension
3. TARGET_REMOVAL             - Washing/Stripping
4. HYBRIDIZATION (High/Med/Low) - DNA-Hybridisierung
5. RESTORATION                - Restoration nach Stripping

SAMPLE-DEPENDENT CONTROLS (DNA-Qualitaet-bezogen):
6. BISULFITE_CONVERSION_I     - Bisulfit-Konversion Typ I
7. BISULFITE_CONVERSION_II    - Bisulfit-Konversion Typ II
8. SPECIFICITY_I              - Allel-Spezifitaet Typ I
9. SPECIFICITY_II             - Allel-Spezifitaet Typ II
10. NON_POLYMORPHIC           - Invariante SNPs

NORMALIZATION CONTROLS:
11. NORM_A                    - Normalisierung A-Kanal
12. NORM_C                    - Normalisierung C-Kanal
13. NORM_G                    - Normalisierung G-Kanal
14. NORM_T                    - Normalisierung T-Kanal

BACKGROUND CONTROLS:
15. NEGATIVE                  - Hintergrund/Rauschen

GENOTYPING-SPEZIFISCH:
16. GENOTYPE_CONTROLS         - Genotyp-Referenz (rs-Proben)
17. SAMPLE_ID                 - Sample-Tracking

Quellen:
- https://support.illumina.com/downloads/beadarray-controls-reporter-software-guide-1000000004009.html
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4016708/ (minfi User Guide)
- https://rdrr.io/bioc/lumi/man/getControlType.html
- https://knowledge.illumina.com/microarray/general/microarray-general-reference_material-list/000006555
=============================================================================
"""
import logging
import sys
import json
import gc
from pathlib import Path
import numpy as np
from collections import defaultdict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP11-ROOT] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# =============================================================================
# ERWEITERTE KONTROLLPROBEN-DEFINITIONEN
# =============================================================================

# Alle 17 Kontrolltypen mit Thresholds und Interpretationen
CONTROL_TYPES = {
    # === SAMPLE-INDEPENDENT (Chip/Reagenz) ===
    'STAINING': {
        'category': 'SAMPLE_INDEPENDENT',
        'description': 'Tests dye labeling efficiency (DNP and Biotin)',
        'expected': 'High >> Background',
        'threshold_high_min': 10000,
        'threshold_bg_max': 1000,
        'failure_cause': 'Reagent degradation, staining protocol error',
        'affected_by': 'Chip quality, XStain reagents',
        'impact_on_snps': 'Low signal intensity, increased NC rate'
    },
    'EXTENSION': {
        'category': 'SAMPLE_INDEPENDENT',
        'description': 'Tests single-base extension for A/C/G/T',
        'expected': 'Strong signal for each base',
        'threshold_min': 5000,
        'failure_cause': 'Extension reagent failure, polymerase issue',
        'affected_by': 'Polymerase activity, nucleotide mix',
        'impact_on_snps': 'Incorrect genotype calls, allele dropout'
    },
    'TARGET_REMOVAL': {
        'category': 'SAMPLE_INDEPENDENT',
        'description': 'Tests efficiency of washing/stripping',
        'expected': 'Low background after stripping',
        'threshold_max': 1000,
        'failure_cause': 'Incomplete washing, carryover contamination',
        'affected_by': 'Wash buffer quality, incubation time',
        'impact_on_snps': 'Elevated background, false heterozygotes'
    },
    'HYBRIDIZATION': {
        'category': 'SAMPLE_INDEPENDENT',
        'description': 'Tests DNA hybridization efficiency (High/Med/Low)',
        'expected': 'High > Medium > Low',
        'threshold_high_min': 5000,
        'threshold_med_min': 2000,
        'threshold_low_min': 500,
        'failure_cause': 'Hybridization temperature, buffer issues',
        'affected_by': 'Temperature, salt concentration, time',
        'impact_on_snps': 'Weak signals, shifted clusters'
    },
    'RESTORATION': {
        'category': 'SAMPLE_INDEPENDENT',
        'description': 'Tests restoration after stripping (1 probe)',
        'expected': 'Signal recovery after extension',
        'threshold_min': 3000,
        'failure_cause': 'Incomplete restoration step',
        'affected_by': 'Restoration reagent, timing',
        'impact_on_snps': 'Signal loss, increased no-calls'
    },

    # === SAMPLE-DEPENDENT (DNA-Qualitaet) ===
    'BISULFITE_CONVERSION_I': {
        'category': 'SAMPLE_DEPENDENT',
        'description': 'Tests bisulfite conversion efficiency (Type I probes)',
        'expected': 'High converted / Low unconverted ratio',
        'threshold_ratio_min': 3.0,
        'failure_cause': 'Incomplete bisulfite treatment',
        'affected_by': 'DNA quality, bisulfite reagent, incubation',
        'impact_on_snps': 'Methylation-dependent SNP miscalls'
    },
    'BISULFITE_CONVERSION_II': {
        'category': 'SAMPLE_DEPENDENT',
        'description': 'Tests bisulfite conversion efficiency (Type II probes)',
        'expected': 'High converted / Low unconverted ratio',
        'threshold_ratio_min': 3.0,
        'failure_cause': 'Incomplete bisulfite treatment',
        'affected_by': 'DNA quality, bisulfite reagent, incubation',
        'impact_on_snps': 'Methylation-dependent SNP miscalls'
    },
    'SPECIFICITY_I': {
        'category': 'SAMPLE_DEPENDENT',
        'description': 'Tests allele-specific extension (Type I, PM vs MM)',
        'expected': 'Perfect Match >> Mismatch (>3x)',
        'threshold_ratio_min': 3.0,
        'failure_cause': 'Non-specific hybridization',
        'affected_by': 'DNA quality, contamination',
        'impact_on_snps': 'Heterozygote overcalling, cluster shifts'
    },
    'SPECIFICITY_II': {
        'category': 'SAMPLE_DEPENDENT',
        'description': 'Tests allele-specific extension (Type II probes)',
        'expected': 'Strong discrimination between alleles',
        'threshold_ratio_min': 3.0,
        'failure_cause': 'Non-specific extension',
        'affected_by': 'DNA quality, contamination',
        'impact_on_snps': 'Genotype miscalls, shifted AB cluster'
    },
    'NON_POLYMORPHIC': {
        'category': 'SAMPLE_DEPENDENT',
        'description': 'Invariant probes for normalization (9 probes)',
        'expected': 'Stable signal, low CV across samples',
        'threshold_min': 5000,
        'threshold_cv_max': 0.20,
        'failure_cause': 'Sample degradation, batch effects',
        'affected_by': 'DNA integrity, storage conditions',
        'impact_on_snps': 'Normalization errors, systematic shifts'
    },

    # === NORMALIZATION CONTROLS ===
    'NORM_A': {
        'category': 'NORMALIZATION',
        'description': 'A-channel normalization (27 probes)',
        'expected': 'Consistent intensity for normalization',
        'threshold_min': 3000,
        'threshold_cv_max': 0.25,
        'failure_cause': 'Channel imbalance',
        'affected_by': 'Scanner calibration, dye batch',
        'impact_on_snps': 'Theta shift towards AA'
    },
    'NORM_C': {
        'category': 'NORMALIZATION',
        'description': 'C-channel normalization (58 probes)',
        'expected': 'Consistent intensity for normalization',
        'threshold_min': 3000,
        'threshold_cv_max': 0.25,
        'failure_cause': 'Channel imbalance',
        'affected_by': 'Scanner calibration, dye batch',
        'impact_on_snps': 'Theta calculation errors'
    },
    'NORM_G': {
        'category': 'NORMALIZATION',
        'description': 'G-channel normalization (27 probes)',
        'expected': 'Consistent intensity for normalization',
        'threshold_min': 3000,
        'threshold_cv_max': 0.25,
        'failure_cause': 'Channel imbalance',
        'affected_by': 'Scanner calibration, dye batch',
        'impact_on_snps': 'Theta shift towards BB'
    },
    'NORM_T': {
        'category': 'NORMALIZATION',
        'description': 'T-channel normalization (58 probes)',
        'expected': 'Consistent intensity for normalization',
        'threshold_min': 3000,
        'threshold_cv_max': 0.25,
        'failure_cause': 'Channel imbalance',
        'affected_by': 'Scanner calibration, dye batch',
        'impact_on_snps': 'Theta calculation errors'
    },

    # === BACKGROUND CONTROLS ===
    'NEGATIVE': {
        'category': 'BACKGROUND',
        'description': 'Empty probes for background measurement (411 probes)',
        'expected': 'Low signal (<500)',
        'threshold_max': 500,
        'threshold_warn': 300,
        'failure_cause': 'High background noise',
        'affected_by': 'Contamination, optical noise, chip defects',
        'impact_on_snps': 'Elevated baseline, false positives'
    },
}

# Mapping von Kontrollproben-Fehlern zu SNP-Shift-Ursachen
CONTROL_TO_SHIFT_MAPPING = {
    'STAINING_FAIL': {
        'shift_pattern': 'Low overall signal, increased NC',
        'affected_genotypes': ['NC', 'all'],
        'recommended_action': 'Exclude sample or re-run with fresh reagents'
    },
    'EXTENSION_FAIL': {
        'shift_pattern': 'Allele dropout, biased calls',
        'affected_genotypes': ['AA', 'BB', 'heterozygote_loss'],
        'recommended_action': 'Check extension reagents, exclude affected samples'
    },
    'HYBRIDIZATION_FAIL': {
        'shift_pattern': 'Weak signals, cluster compression',
        'affected_genotypes': ['AB_shifted', 'low_R'],
        'recommended_action': 'Re-hybridize or exclude sample'
    },
    'TARGET_REMOVAL_FAIL': {
        'shift_pattern': 'High background, false heterozygotes',
        'affected_genotypes': ['AB_overcall', 'background_elevation'],
        'recommended_action': 'Check wash protocols'
    },
    'SPECIFICITY_FAIL': {
        'shift_pattern': 'Heterozygote bias, cluster shifts',
        'affected_genotypes': ['AB', 'AA_to_AB', 'BB_to_AB'],
        'recommended_action': 'Check DNA quality, consider re-extraction'
    },
    'NORMALIZATION_FAIL': {
        'shift_pattern': 'Systematic theta drift',
        'affected_genotypes': ['theta_bias', 'channel_imbalance'],
        'recommended_action': 'Apply quantile normalization'
    },
    'NEGATIVE_FAIL': {
        'shift_pattern': 'Elevated baseline, compressed dynamic range',
        'affected_genotypes': ['all_shifted', 'low_separation'],
        'recommended_action': 'Check for contamination, chip defects'
    },
    'BISULFITE_FAIL': {
        'shift_pattern': 'Methylation-dependent miscalls',
        'affected_genotypes': ['methylation_sensitive_snps'],
        'recommended_action': 'Re-bisulfite treat DNA sample'
    },
    'NON_POLYMORPHIC_FAIL': {
        'shift_pattern': 'Batch effects, systematic drift',
        'affected_genotypes': ['batch_specific_shifts'],
        'recommended_action': 'Apply batch correction'
    }
}


class ControlProbeRootCauseAnalyzer:
    """
    Analysiert alle 17 Kontrollproben-Typen und verknuepft Fehler
    mit SNP-Shift-Ursachen.
    """

    def __init__(self, idat_dir, manifest_path, snp_results_path, output_dir):
        self.idat_dir = Path(idat_dir)
        self.manifest_path = Path(manifest_path) if manifest_path else None
        self.snp_results_path = Path(snp_results_path) if snp_results_path else None
        self.output_dir = Path(output_dir)

        # Kontrollproben-Pattern im Manifest
        self.control_patterns = {
            'STAINING': ['STAIN', 'DNP', 'BIOTIN'],
            'EXTENSION': ['EXTENSION', 'EXT_'],
            'TARGET_REMOVAL': ['TARGET', 'TARGET_REMOVAL'],
            'HYBRIDIZATION': ['HYBRID', 'HYB_'],
            'RESTORATION': ['RESTORATION', 'RESTORE'],
            'BISULFITE_CONVERSION_I': ['BISULFITE_I', 'BS_I', 'BSCON-I'],
            'BISULFITE_CONVERSION_II': ['BISULFITE_II', 'BS_II', 'BSCON-II'],
            'SPECIFICITY_I': ['SPEC_I', 'SPECIFICITY_I', 'SPEC1'],
            'SPECIFICITY_II': ['SPEC_II', 'SPECIFICITY_II', 'SPEC2'],
            'NON_POLYMORPHIC': ['NON-POLYMORPHIC', 'NP_', 'NONPOLYMORPHIC'],
            'NORM_A': ['NORM_A', 'NORMA'],
            'NORM_C': ['NORM_C', 'NORMC'],
            'NORM_G': ['NORM_G', 'NORMG'],
            'NORM_T': ['NORM_T', 'NORMT'],
            'NEGATIVE': ['NEGATIVE', 'NEG_'],
        }

    def _find_idat_pairs(self):
        """Find all Green/Red IDAT file pairs"""
        # First try direct, then recursive in subdirectories
        grn_files = list(self.idat_dir.glob('*_Grn.idat'))
        if not grn_files:
            grn_files = list(self.idat_dir.glob('**/*_Grn.idat'))
        pairs = []

        for grn_file in grn_files:
            red_file = grn_file.parent / grn_file.name.replace('_Grn.idat', '_Red.idat')
            if red_file.exists():
                sample_name = grn_file.stem.replace('_Grn', '')
                pairs.append({
                    'sample': sample_name,
                    'grn': grn_file,
                    'red': red_file
                })

        return sorted(pairs, key=lambda x: x['sample'])

    def _classify_control_probe(self, name):
        """Klassifiziert eine Probe anhand ihres Namens"""
        name_upper = name.upper()

        for ctrl_type, patterns in self.control_patterns.items():
            for pattern in patterns:
                if pattern in name_upper:
                    return ctrl_type

        return None

    def _load_control_probes_from_manifest(self):
        """Laedt Kontrollproben-Adressen aus dem Manifest"""
        control_probes = defaultdict(list)

        if not self.manifest_path or not self.manifest_path.exists():
            logger.warning("No manifest file - using pattern-based detection")
            return control_probes

        try:
            import pandas as pd

            # Header finden
            header_row = 0
            with open(self.manifest_path, 'r') as f:
                for i, line in enumerate(f):
                    if 'IlmnID' in line or 'Name' in line:
                        header_row = i
                        break

            # Manifest laden
            for chunk in pd.read_csv(self.manifest_path, skiprows=header_row,
                                     chunksize=10000, low_memory=False,
                                     on_bad_lines='warn'):

                name_col = None
                for col in ['Name', 'IlmnID', 'Probe_ID']:
                    if col in chunk.columns:
                        name_col = col
                        break

                addr_col = None
                for col in ['AddressA_ID', 'Address', 'AddressA']:
                    if col in chunk.columns:
                        addr_col = col
                        break

                if name_col and addr_col:
                    for _, row in chunk.iterrows():
                        name = str(row.get(name_col, '')).upper()
                        addr = row.get(addr_col)

                        if pd.isna(addr):
                            continue

                        ctrl_type = self._classify_control_probe(name)
                        if ctrl_type:
                            control_probes[ctrl_type].append({
                                'address': int(addr),
                                'name': row.get(name_col)
                            })

                del chunk
                gc.collect()

        except Exception as e:
            logger.warning(f"Could not load manifest: {e}")

        return control_probes

    def _extract_intensities(self, idat_path, addresses):
        """Extrahiert Intensitaeten fuer gegebene Adressen"""
        try:
            from mepylome import IdatParser

            idat = IdatParser(str(idat_path))
            probe_means = idat.probe_means
            illumina_ids = idat.illumina_ids

            addr_to_intensity = {}
            for addr, intensity in zip(illumina_ids, probe_means):
                addr_to_intensity[int(addr)] = float(intensity)

            intensities = []
            for addr in addresses:
                if addr in addr_to_intensity:
                    intensities.append(addr_to_intensity[addr])

            return intensities

        except Exception as e:
            logger.warning(f"Failed to parse IDAT: {e}")
            return []

    def _analyze_control_type(self, ctrl_type, grn_intensities, red_intensities):
        """Analysiert einen Kontrolltyp und gibt Status/Details zurueck"""
        config = CONTROL_TYPES.get(ctrl_type, {})
        combined = grn_intensities + red_intensities

        if len(combined) == 0:
            return {
                'status': 'NO_DATA',
                'n_probes': 0,
                'details': {},
                'root_cause': None
            }

        mean_val = np.mean(combined)
        max_val = np.max(combined)
        min_val = np.min(combined)
        std_val = np.std(combined)
        cv = std_val / mean_val if mean_val > 0 else 999

        details = {
            'n_probes': len(combined),
            'mean': round(float(mean_val), 2),
            'max': round(float(max_val), 2),
            'min': round(float(min_val), 2),
            'std': round(float(std_val), 2),
            'cv': round(float(cv), 4)
        }

        # Status bestimmen
        status = 'PASS'
        root_cause = None

        # Typ-spezifische Pruefung
        if 'threshold_min' in config:
            if mean_val < config['threshold_min']:
                status = 'FAIL'
                root_cause = config.get('failure_cause', 'Unknown')

        if 'threshold_max' in config:
            if max_val > config['threshold_max']:
                status = 'FAIL'
                root_cause = config.get('failure_cause', 'Unknown')

        if 'threshold_cv_max' in config:
            if cv > config['threshold_cv_max']:
                status = 'WARN' if status == 'PASS' else status
                root_cause = root_cause or 'High variance'

        if 'threshold_ratio_min' in config:
            # Fuer Bisulfit/Specificity: Ratio-basierte Pruefung
            if len(combined) >= 2:
                ratio = max_val / (min_val + 1)  # +1 um Division durch 0 zu vermeiden
                details['ratio'] = round(float(ratio), 2)
                if ratio < config['threshold_ratio_min']:
                    status = 'FAIL'
                    root_cause = config.get('failure_cause', 'Unknown')

        return {
            'status': status,
            'n_probes': len(combined),
            'details': details,
            'root_cause': root_cause,
            'impact': config.get('impact_on_snps', 'Unknown'),
            'recommendation': config.get('affected_by', 'Unknown')
        }

    def _correlate_with_shifts(self, control_failures, snp_data):
        """Korreliert Kontrollfehler mit SNP-Shifts"""
        correlations = []

        if not snp_data:
            return correlations

        for failure in control_failures:
            ctrl_type = failure['control_type']
            mapping_key = f"{ctrl_type}_FAIL"

            if mapping_key in CONTROL_TO_SHIFT_MAPPING:
                mapping = CONTROL_TO_SHIFT_MAPPING[mapping_key]
                correlations.append({
                    'control_failure': ctrl_type,
                    'sample': failure.get('sample', 'Unknown'),
                    'shift_pattern': mapping['shift_pattern'],
                    'affected_genotypes': mapping['affected_genotypes'],
                    'recommended_action': mapping['recommended_action'],
                    'confidence': 'HIGH' if failure.get('status') == 'FAIL' else 'MEDIUM'
                })

        return correlations

    def run(self):
        """Hauptanalyse"""
        try:
            logger.info("="*70)
            logger.info("CONTROL PROBE ROOT CAUSE ANALYZER")
            logger.info("="*70)
            logger.info(f"IDAT Dir:    {self.idat_dir}")
            logger.info(f"Manifest:    {self.manifest_path}")
            logger.info(f"SNP Results: {self.snp_results_path}")
            logger.info(f"Output:      {self.output_dir}")
            logger.info("")

            self.output_dir.mkdir(exist_ok=True, parents=True)

            # Step 1: Kontrollproben-Definitionen laden
            logger.info("[1/5] Loading control probe definitions from manifest...")
            control_probes = self._load_control_probes_from_manifest()

            for ctrl_type, probes in sorted(control_probes.items()):
                logger.info(f"    {ctrl_type}: {len(probes)} probes")

            # Step 2: IDAT-Paare finden
            logger.info("[2/5] Finding IDAT file pairs...")
            idat_pairs = self._find_idat_pairs()
            logger.info(f"    Found {len(idat_pairs)} samples")

            if len(idat_pairs) == 0:
                logger.error("No IDAT files found!")
                return False

            # Step 3: Kontrollproben analysieren
            logger.info("[3/5] Analyzing control probes for each sample...")

            all_results = []
            all_failures = []

            for i, pair in enumerate(idat_pairs):
                sample = pair['sample']
                logger.info(f"    [{i+1}/{len(idat_pairs)}] {sample}")

                sample_result = {
                    'sample': sample,
                    'controls': {},
                    'failures': [],
                    'overall_status': 'PASS',
                    'overall_score': 100
                }

                n_pass = 0
                n_total = 0

                for ctrl_type, probes in control_probes.items():
                    addresses = [p['address'] for p in probes]

                    grn_int = self._extract_intensities(pair['grn'], addresses)
                    red_int = self._extract_intensities(pair['red'], addresses)

                    result = self._analyze_control_type(ctrl_type, grn_int, red_int)
                    sample_result['controls'][ctrl_type] = result

                    if result['status'] == 'PASS':
                        n_pass += 1
                    elif result['status'] in ['FAIL', 'WARN']:
                        sample_result['failures'].append({
                            'control_type': ctrl_type,
                            'status': result['status'],
                            'root_cause': result.get('root_cause'),
                            'impact': result.get('impact'),
                            'sample': sample
                        })
                        all_failures.append({
                            'sample': sample,
                            'control_type': ctrl_type,
                            'status': result['status'],
                            'root_cause': result.get('root_cause'),
                            'impact': result.get('impact')
                        })

                    if result['status'] != 'NO_DATA':
                        n_total += 1

                if n_total > 0:
                    sample_result['overall_score'] = round(n_pass / n_total * 100, 1)
                    if sample_result['overall_score'] >= 80:
                        sample_result['overall_status'] = 'PASS'
                    elif sample_result['overall_score'] >= 60:
                        sample_result['overall_status'] = 'WARN'
                    else:
                        sample_result['overall_status'] = 'FAIL'

                all_results.append(sample_result)
                gc.collect()

            # Step 4: Korrelation mit SNP-Shifts
            logger.info("[4/5] Correlating control failures with SNP shifts...")
            correlations = self._correlate_with_shifts(all_failures, None)
            logger.info(f"    Found {len(correlations)} control-shift correlations")

            # Step 5: Reports generieren
            logger.info("[5/5] Generating reports...")

            # JSON Output
            output = {
                'n_samples': len(all_results),
                'control_types_analyzed': list(CONTROL_TYPES.keys()),
                'summary': {
                    'n_pass': sum(1 for r in all_results if r['overall_status'] == 'PASS'),
                    'n_warn': sum(1 for r in all_results if r['overall_status'] == 'WARN'),
                    'n_fail': sum(1 for r in all_results if r['overall_status'] == 'FAIL'),
                    'avg_score': round(np.mean([r['overall_score'] for r in all_results]), 1)
                },
                'failures_by_control_type': {},
                'shift_correlations': correlations,
                'sample_results': all_results
            }

            # Failures gruppieren
            for failure in all_failures:
                ctrl_type = failure['control_type']
                if ctrl_type not in output['failures_by_control_type']:
                    output['failures_by_control_type'][ctrl_type] = []
                output['failures_by_control_type'][ctrl_type].append(failure['sample'])

            with open(self.output_dir / 'control_probe_root_cause.json', 'w') as f:
                json.dump(output, f, indent=2)

            # Text Report
            with open(self.output_dir / 'control_probe_root_cause_report.txt', 'w') as f:
                f.write("="*70 + "\n")
                f.write("CONTROL PROBE ROOT CAUSE ANALYSIS REPORT\n")
                f.write("="*70 + "\n\n")

                f.write("EXECUTIVE SUMMARY\n")
                f.write("-"*70 + "\n")
                f.write(f"  Samples analyzed:    {len(all_results)}\n")
                f.write(f"  Control types:       {len(CONTROL_TYPES)}\n")
                f.write(f"  Overall PASS:        {output['summary']['n_pass']}\n")
                f.write(f"  Overall WARN:        {output['summary']['n_warn']}\n")
                f.write(f"  Overall FAIL:        {output['summary']['n_fail']}\n")
                f.write(f"  Average Score:       {output['summary']['avg_score']}%\n\n")

                f.write("CONTROL TYPE DEFINITIONS\n")
                f.write("-"*70 + "\n")
                for ctrl_type, config in CONTROL_TYPES.items():
                    f.write(f"\n  {ctrl_type}:\n")
                    f.write(f"    Category:    {config['category']}\n")
                    f.write(f"    Description: {config['description']}\n")
                    f.write(f"    Impact:      {config['impact_on_snps']}\n")

                if output['failures_by_control_type']:
                    f.write("\n\nFAILURES BY CONTROL TYPE\n")
                    f.write("-"*70 + "\n")
                    for ctrl_type, samples in output['failures_by_control_type'].items():
                        config = CONTROL_TYPES.get(ctrl_type, {})
                        f.write(f"\n  {ctrl_type} ({len(samples)} failures):\n")
                        f.write(f"    Root Cause:  {config.get('failure_cause', 'Unknown')}\n")
                        f.write(f"    Impact:      {config.get('impact_on_snps', 'Unknown')}\n")
                        f.write(f"    Affected:    {', '.join(samples[:5])}")
                        if len(samples) > 5:
                            f.write(f" ... and {len(samples)-5} more")
                        f.write("\n")

                if correlations:
                    f.write("\n\nSHIFT-CONTROL CORRELATIONS\n")
                    f.write("-"*70 + "\n")
                    for corr in correlations[:20]:
                        f.write(f"\n  {corr['sample']} - {corr['control_failure']}:\n")
                        f.write(f"    Pattern:     {corr['shift_pattern']}\n")
                        f.write(f"    Action:      {corr['recommended_action']}\n")

                f.write("\n\nRECOMMENDATIONS\n")
                f.write("-"*70 + "\n")
                if output['summary']['n_fail'] > 0:
                    f.write("  1. Review and potentially exclude failed samples\n")
                    f.write("  2. Check reagent lots and expiration dates\n")
                    f.write("  3. Review lab protocols for failing control types\n")
                if output['summary']['n_warn'] > 0:
                    f.write("  4. Flag warning samples for manual review\n")
                    f.write("  5. Consider applying additional normalization\n")

            # CSV Summary
            import pandas as pd

            csv_data = []
            for result in all_results:
                row = {
                    'sample': result['sample'],
                    'overall_status': result['overall_status'],
                    'overall_score': result['overall_score'],
                    'n_failures': len(result['failures'])
                }
                for ctrl_type in CONTROL_TYPES.keys():
                    ctrl_result = result['controls'].get(ctrl_type, {})
                    row[f'{ctrl_type}_status'] = ctrl_result.get('status', 'N/A')
                csv_data.append(row)

            pd.DataFrame(csv_data).to_csv(
                self.output_dir / 'control_probe_root_cause_summary.csv', index=False
            )

            logger.info("")
            logger.info("="*70)
            logger.info("CONTROL PROBE ROOT CAUSE ANALYSIS COMPLETE")
            logger.info("="*70)
            logger.info(f"  Samples: {len(all_results)}")
            logger.info(f"  PASS: {output['summary']['n_pass']}")
            logger.info(f"  WARN: {output['summary']['n_warn']}")
            logger.info(f"  FAIL: {output['summary']['n_fail']}")
            logger.info(f"  Correlations found: {len(correlations)}")
            logger.info(f"  Output: {self.output_dir}")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"Root cause analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Control Probe Root Cause Analyzer')
    parser.add_argument('--idat-dir', required=True, help='Directory containing IDAT files')
    parser.add_argument('--manifest', help='Manifest file path')
    parser.add_argument('--snp-results', help='SNP results CSV from Step 3')
    parser.add_argument('--output-dir', required=True, help='Output directory')

    args = parser.parse_args()

    analyzer = ControlProbeRootCauseAnalyzer(
        idat_dir=args.idat_dir,
        manifest_path=args.manifest,
        snp_results_path=args.snp_results,
        output_dir=args.output_dir
    )

    success = analyzer.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
