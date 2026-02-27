#!/usr/bin/env python3
"""
STEP 9: Illumina Control Probe QC Analysis
=============================================================================

Illumina BeadChips enthalten ~850 eingebaute Kontroll-Probes zur QC:

1. STAINING CONTROLS (DNP/Biotin)
   - Testen die Effizienz der Faerbung
   - DNP (High/Background): Rot-Kanal
   - Biotin (High/Background): Gruen-Kanal
   - Erwartung: High >> Background

2. HYBRIDIZATION CONTROLS (High/Med/Low)
   - Testen die DNA-Hybridisierung
   - High/Med/Low Konzentrations-Targets
   - Erwartung: High > Med > Low

3. EXTENSION CONTROLS (A/C/G/T)
   - Testen Single-Base Extension
   - Fuer alle 4 Basen getrennt
   - Erwartung: Starkes Signal bei korrekter Base

4. TARGET REMOVAL CONTROLS
   - Testen das Waschen/Stripping
   - Background nach Target Removal sollte niedrig sein

5. SPECIFICITY CONTROLS (PM vs MM)
   - Perfect Match vs Mismatch
   - Erwartung: PM >> MM (>3x)

6. NEGATIVE CONTROLS
   - Leere Probes fuer Background-Messung
   - Erwartung: Niedriges Signal (<100-500)

7. NON-POLYMORPHIC CONTROLS (NP)
   - Invariante SNPs zur Normalisierung
   - Erwartung: Stabiles Signal ueber alle Samples

Quellen:
- Illumina BeadArray Controls Reporter Guide
- https://support.illumina.com/array/array_instruments/beadstation_500.html
- methylprep controls export feature
=============================================================================
"""
import logging
import sys
import json
import gc
from pathlib import Path
import numpy as np

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP9-CTRL] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# Control Probe Thresholds (nach Illumina Guidelines)
CONTROL_THRESHOLDS = {
    # Staining controls
    'STAINING_DNP_HIGH_MIN': 10000,      # DNP High Signal minimum
    'STAINING_BIOTIN_HIGH_MIN': 10000,   # Biotin High Signal minimum
    'STAINING_BG_MAX': 1000,             # Background maximum

    # Hybridization controls
    'HYB_HIGH_MIN': 5000,
    'HYB_MED_MIN': 2000,
    'HYB_LOW_MIN': 500,

    # Extension controls
    'EXTENSION_MIN': 5000,

    # Target removal
    'TARGET_REMOVAL_MAX': 1000,

    # Specificity (PM/MM ratio)
    'SPECIFICITY_RATIO_MIN': 3.0,

    # Negative controls
    'NEGATIVE_MAX': 500,

    # Non-polymorphic
    'NP_MIN': 5000,
    'NP_CV_MAX': 0.20,   # Coefficient of Variation max 20%
}


class IlluminaControlProbeQC:
    """
    Extracts and analyzes Illumina built-in control probes from IDAT files.

    Control probes are identified by specific address ranges and prefixes
    in the manifest file.
    """

    def __init__(self, idat_dir, manifest_path, output_dir):
        self.idat_dir = Path(idat_dir)
        self.manifest_path = Path(manifest_path) if manifest_path else None
        self.output_dir = Path(output_dir)

        # Control probe address patterns (Illumina internal)
        # These are typical ranges for control probes
        self.control_address_ranges = [
            (0, 1000),           # Low address range often contains controls
            (99000000, 99999999) # High address range for some control types
        ]

        # Control probe name patterns
        self.control_name_patterns = [
            'NEGATIVE',
            'NON-POLYMORPHIC',
            'NP ',
            'STAIN',
            'DNP',
            'BIOTIN',
            'HYBRIDIZATION',
            'HYB ',
            'EXTENSION',
            'EXT ',
            'TARGET',
            'SPECIFICITY',
            'SPEC ',
            'RESTORATION',
            'NORM_',
            'BISULFITE',
        ]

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

    def _load_control_probe_addresses(self):
        """
        Load control probe addresses from manifest file.
        Returns dict: {address: control_type}
        """
        control_probes = {}

        if not self.manifest_path or not self.manifest_path.exists():
            logger.warning("No manifest file - using address-based detection only")
            return control_probes

        try:
            import pandas as pd

            # Find header row
            header_row = 0
            with open(self.manifest_path, 'r') as f:
                for i, line in enumerate(f):
                    if 'IlmnID' in line or 'Name' in line:
                        header_row = i
                        break

            # Read manifest in chunks
            for chunk in pd.read_csv(self.manifest_path, skiprows=header_row,
                                     chunksize=10000, low_memory=False,
                                     on_bad_lines='warn'):

                # Look for control probes by name
                name_col = None
                for col in ['Name', 'IlmnID', 'Probe_ID', 'probe_id']:
                    if col in chunk.columns:
                        name_col = col
                        break

                addr_col = None
                for col in ['AddressA_ID', 'Address', 'AddressA', 'address']:
                    if col in chunk.columns:
                        addr_col = col
                        break

                if name_col and addr_col:
                    for _, row in chunk.iterrows():
                        name = str(row.get(name_col, '')).upper()
                        addr = row.get(addr_col)

                        if pd.isna(addr):
                            continue

                        # Check if this is a control probe
                        control_type = self._classify_control_probe(name)
                        if control_type:
                            control_probes[int(addr)] = {
                                'name': row.get(name_col),
                                'type': control_type
                            }

                del chunk
                gc.collect()

            logger.info(f"  Found {len(control_probes)} control probes in manifest")

        except Exception as e:
            logger.warning(f"Could not load manifest: {e}")

        return control_probes

    def _classify_control_probe(self, name):
        """Classify a probe by its name into control type"""
        name_upper = name.upper()

        if 'NEGATIVE' in name_upper:
            return 'NEGATIVE'
        elif 'NON-POLYMORPHIC' in name_upper or name_upper.startswith('NP '):
            return 'NON_POLYMORPHIC'
        elif 'STAIN' in name_upper or 'DNP' in name_upper or 'BIOTIN' in name_upper:
            return 'STAINING'
        elif 'HYBRID' in name_upper or name_upper.startswith('HYB '):
            return 'HYBRIDIZATION'
        elif 'EXTENSION' in name_upper or name_upper.startswith('EXT '):
            return 'EXTENSION'
        elif 'TARGET' in name_upper:
            return 'TARGET_REMOVAL'
        elif 'SPECIFIC' in name_upper or name_upper.startswith('SPEC '):
            return 'SPECIFICITY'
        elif 'NORM' in name_upper or 'RESTORATION' in name_upper:
            return 'NORMALIZATION'
        elif 'BISULFITE' in name_upper:
            return 'BISULFITE'

        return None

    def _extract_control_intensities(self, idat_path, control_addresses):
        """
        Extract intensity values for control probes from IDAT file.
        Uses mepylome IdatParser for direct access.
        """
        try:
            from mepylome import IdatParser

            idat = IdatParser(str(idat_path))
            probe_means = idat.probe_means
            illumina_ids = idat.illumina_ids

            # Build address -> intensity mapping
            intensities = {}

            for addr, intensity in zip(illumina_ids, probe_means):
                addr_int = int(addr)

                # Check if this is a known control probe
                if addr_int in control_addresses:
                    intensities[addr_int] = {
                        'intensity': float(intensity),
                        'info': control_addresses[addr_int]
                    }

                # Also check address ranges for controls
                for low, high in self.control_address_ranges:
                    if low <= addr_int <= high:
                        if addr_int not in intensities:
                            intensities[addr_int] = {
                                'intensity': float(intensity),
                                'info': {'type': 'UNKNOWN_CONTROL', 'name': f'addr_{addr_int}'}
                            }

            return intensities

        except Exception as e:
            logger.error(f"Failed to parse IDAT {idat_path}: {e}")
            return {}

    def _analyze_sample_controls(self, grn_intensities, red_intensities):
        """
        Analyze control probe intensities for a single sample.
        Returns QC metrics dict.
        """
        qc_results = {
            'staining': {'status': 'UNKNOWN', 'details': {}},
            'hybridization': {'status': 'UNKNOWN', 'details': {}},
            'extension': {'status': 'UNKNOWN', 'details': {}},
            'target_removal': {'status': 'UNKNOWN', 'details': {}},
            'specificity': {'status': 'UNKNOWN', 'details': {}},
            'negative': {'status': 'UNKNOWN', 'details': {}},
            'non_polymorphic': {'status': 'UNKNOWN', 'details': {}},
            'overall': {'status': 'UNKNOWN', 'score': 0}
        }

        # Group controls by type
        by_type = {}
        for addr, data in {**grn_intensities, **red_intensities}.items():
            ctrl_type = data['info'].get('type', 'UNKNOWN')
            if ctrl_type not in by_type:
                by_type[ctrl_type] = []
            by_type[ctrl_type].append(data['intensity'])

        n_pass = 0
        n_total = 0

        # Analyze each control type

        # 1. Negative controls
        if 'NEGATIVE' in by_type:
            neg_vals = by_type['NEGATIVE']
            neg_mean = np.mean(neg_vals)
            neg_max = np.max(neg_vals)

            qc_results['negative']['details'] = {
                'mean': float(neg_mean),
                'max': float(neg_max),
                'n_probes': len(neg_vals)
            }

            if neg_max <= CONTROL_THRESHOLDS['NEGATIVE_MAX']:
                qc_results['negative']['status'] = 'PASS'
                n_pass += 1
            else:
                qc_results['negative']['status'] = 'FAIL'
            n_total += 1

        # 2. Non-polymorphic controls
        if 'NON_POLYMORPHIC' in by_type:
            np_vals = by_type['NON_POLYMORPHIC']
            np_mean = np.mean(np_vals)
            np_std = np.std(np_vals)
            np_cv = np_std / np_mean if np_mean > 0 else 999

            qc_results['non_polymorphic']['details'] = {
                'mean': float(np_mean),
                'std': float(np_std),
                'cv': float(np_cv),
                'n_probes': len(np_vals)
            }

            if np_mean >= CONTROL_THRESHOLDS['NP_MIN'] and np_cv <= CONTROL_THRESHOLDS['NP_CV_MAX']:
                qc_results['non_polymorphic']['status'] = 'PASS'
                n_pass += 1
            else:
                qc_results['non_polymorphic']['status'] = 'FAIL'
            n_total += 1

        # 3. Staining controls
        if 'STAINING' in by_type:
            stain_vals = by_type['STAINING']
            stain_mean = np.mean(stain_vals)
            stain_max = np.max(stain_vals)

            qc_results['staining']['details'] = {
                'mean': float(stain_mean),
                'max': float(stain_max),
                'n_probes': len(stain_vals)
            }

            if stain_max >= CONTROL_THRESHOLDS['STAINING_DNP_HIGH_MIN']:
                qc_results['staining']['status'] = 'PASS'
                n_pass += 1
            else:
                qc_results['staining']['status'] = 'WARN'
            n_total += 1

        # 4. Hybridization controls
        if 'HYBRIDIZATION' in by_type:
            hyb_vals = by_type['HYBRIDIZATION']
            hyb_mean = np.mean(hyb_vals)
            hyb_max = np.max(hyb_vals)

            qc_results['hybridization']['details'] = {
                'mean': float(hyb_mean),
                'max': float(hyb_max),
                'n_probes': len(hyb_vals)
            }

            if hyb_max >= CONTROL_THRESHOLDS['HYB_HIGH_MIN']:
                qc_results['hybridization']['status'] = 'PASS'
                n_pass += 1
            else:
                qc_results['hybridization']['status'] = 'WARN'
            n_total += 1

        # 5. Extension controls
        if 'EXTENSION' in by_type:
            ext_vals = by_type['EXTENSION']
            ext_mean = np.mean(ext_vals)
            ext_max = np.max(ext_vals)

            qc_results['extension']['details'] = {
                'mean': float(ext_mean),
                'max': float(ext_max),
                'n_probes': len(ext_vals)
            }

            if ext_max >= CONTROL_THRESHOLDS['EXTENSION_MIN']:
                qc_results['extension']['status'] = 'PASS'
                n_pass += 1
            else:
                qc_results['extension']['status'] = 'WARN'
            n_total += 1

        # Calculate overall score
        if n_total > 0:
            score = n_pass / n_total * 100
            qc_results['overall']['score'] = round(score, 1)

            if score >= 80:
                qc_results['overall']['status'] = 'PASS'
            elif score >= 60:
                qc_results['overall']['status'] = 'WARN'
            else:
                qc_results['overall']['status'] = 'FAIL'

        return qc_results

    def run(self):
        """Run control probe QC analysis"""
        try:
            logger.info("="*70)
            logger.info("ILLUMINA CONTROL PROBE QC ANALYSIS")
            logger.info("="*70)
            logger.info(f"IDAT Dir:   {self.idat_dir}")
            logger.info(f"Manifest:   {self.manifest_path}")
            logger.info(f"Output:     {self.output_dir}")
            logger.info("")

            self.output_dir.mkdir(exist_ok=True, parents=True)

            # Step 1: Load control probe addresses
            logger.info("[1/4] Loading control probe definitions...")
            control_addresses = self._load_control_probe_addresses()

            # Count by type
            by_type = {}
            for addr, info in control_addresses.items():
                ctrl_type = info.get('type', 'UNKNOWN')
                by_type[ctrl_type] = by_type.get(ctrl_type, 0) + 1

            for ctrl_type, count in sorted(by_type.items()):
                logger.info(f"    {ctrl_type}: {count} probes")

            # Step 2: Find IDAT file pairs
            logger.info("[2/4] Finding IDAT file pairs...")
            idat_pairs = self._find_idat_pairs()
            logger.info(f"  Found {len(idat_pairs)} sample pairs")

            if len(idat_pairs) == 0:
                logger.error("No IDAT file pairs found!")
                return False

            # Step 3: Extract and analyze control probes
            logger.info("[3/4] Extracting control probe intensities...")

            all_results = []
            summary_by_type = {}

            for i, pair in enumerate(idat_pairs):
                sample = pair['sample']
                logger.info(f"  [{i+1}/{len(idat_pairs)}] {sample}")

                # Extract intensities
                grn_intensities = self._extract_control_intensities(
                    pair['grn'], control_addresses
                )
                red_intensities = self._extract_control_intensities(
                    pair['red'], control_addresses
                )

                # Analyze
                qc_results = self._analyze_sample_controls(grn_intensities, red_intensities)
                qc_results['sample'] = sample
                all_results.append(qc_results)

                # Track summary
                for ctrl_type in ['negative', 'non_polymorphic', 'staining',
                                  'hybridization', 'extension']:
                    if ctrl_type not in summary_by_type:
                        summary_by_type[ctrl_type] = {'pass': 0, 'warn': 0, 'fail': 0}

                    status = qc_results.get(ctrl_type, {}).get('status', 'UNKNOWN')
                    if status == 'PASS':
                        summary_by_type[ctrl_type]['pass'] += 1
                    elif status == 'WARN':
                        summary_by_type[ctrl_type]['warn'] += 1
                    elif status == 'FAIL':
                        summary_by_type[ctrl_type]['fail'] += 1

                gc.collect()

            # Step 4: Generate reports
            logger.info("[4/4] Generating reports...")

            # Calculate summary
            n_samples = len(all_results)
            n_pass = sum(1 for r in all_results if r['overall']['status'] == 'PASS')
            n_warn = sum(1 for r in all_results if r['overall']['status'] == 'WARN')
            n_fail = sum(1 for r in all_results if r['overall']['status'] == 'FAIL')

            avg_score = np.mean([r['overall']['score'] for r in all_results])

            # Save JSON results
            output = {
                'n_samples': n_samples,
                'n_control_probes': len(control_addresses),
                'control_types': by_type,
                'thresholds': CONTROL_THRESHOLDS,
                'summary': {
                    'n_pass': n_pass,
                    'n_warn': n_warn,
                    'n_fail': n_fail,
                    'avg_score': round(avg_score, 1),
                    'pass_rate': round(n_pass / n_samples * 100, 1) if n_samples > 0 else 0
                },
                'by_control_type': summary_by_type,
                'sample_results': all_results
            }

            with open(self.output_dir / 'control_probe_qc.json', 'w') as f:
                json.dump(output, f, indent=2)

            # Save text report
            with open(self.output_dir / 'control_probe_qc_report.txt', 'w') as f:
                f.write("="*70 + "\n")
                f.write("ILLUMINA CONTROL PROBE QC REPORT\n")
                f.write("="*70 + "\n\n")

                f.write("SUMMARY\n")
                f.write("-"*70 + "\n")
                f.write(f"  Samples analyzed:    {n_samples}\n")
                f.write(f"  Control probes:      {len(control_addresses)}\n")
                f.write(f"  Overall PASS:        {n_pass} ({n_pass/n_samples*100:.1f}%)\n")
                f.write(f"  Overall WARN:        {n_warn} ({n_warn/n_samples*100:.1f}%)\n")
                f.write(f"  Overall FAIL:        {n_fail} ({n_fail/n_samples*100:.1f}%)\n")
                f.write(f"  Average Score:       {avg_score:.1f}%\n\n")

                f.write("CONTROL TYPE SUMMARY\n")
                f.write("-"*70 + "\n")
                for ctrl_type, counts in sorted(summary_by_type.items()):
                    total = counts['pass'] + counts['warn'] + counts['fail']
                    if total > 0:
                        pass_rate = counts['pass'] / total * 100
                        f.write(f"  {ctrl_type.upper():20s}: {counts['pass']} pass, {counts['warn']} warn, {counts['fail']} fail ({pass_rate:.0f}% pass)\n")
                f.write("\n")

                f.write("THRESHOLDS USED\n")
                f.write("-"*70 + "\n")
                for thresh, value in CONTROL_THRESHOLDS.items():
                    f.write(f"  {thresh}: {value}\n")
                f.write("\n")

                # List problem samples
                problem_samples = [r for r in all_results if r['overall']['status'] in ['WARN', 'FAIL']]
                if problem_samples:
                    f.write("PROBLEM SAMPLES\n")
                    f.write("-"*70 + "\n")
                    for r in sorted(problem_samples, key=lambda x: x['overall']['score']):
                        f.write(f"  {r['sample']}: Score={r['overall']['score']:.1f}%, Status={r['overall']['status']}\n")
                        for ctrl_type in ['negative', 'staining', 'hybridization', 'extension', 'non_polymorphic']:
                            status = r.get(ctrl_type, {}).get('status', 'N/A')
                            if status in ['WARN', 'FAIL']:
                                f.write(f"      -> {ctrl_type}: {status}\n")

            # Save CSV summary
            import pandas as pd

            csv_data = []
            for r in all_results:
                row = {
                    'sample': r['sample'],
                    'overall_status': r['overall']['status'],
                    'overall_score': r['overall']['score'],
                }
                for ctrl_type in ['negative', 'staining', 'hybridization', 'extension', 'non_polymorphic']:
                    row[f'{ctrl_type}_status'] = r.get(ctrl_type, {}).get('status', 'N/A')
                    details = r.get(ctrl_type, {}).get('details', {})
                    row[f'{ctrl_type}_mean'] = details.get('mean', '')
                csv_data.append(row)

            pd.DataFrame(csv_data).to_csv(
                self.output_dir / 'control_probe_qc_summary.csv', index=False
            )

            logger.info("")
            logger.info("="*70)
            logger.info("CONTROL PROBE QC COMPLETE")
            logger.info("="*70)
            logger.info(f"  Samples: {n_samples}")
            logger.info(f"  PASS: {n_pass} ({n_pass/n_samples*100:.1f}%)")
            logger.info(f"  WARN: {n_warn} ({n_warn/n_samples*100:.1f}%)")
            logger.info(f"  FAIL: {n_fail} ({n_fail/n_samples*100:.1f}%)")
            logger.info(f"  Average Score: {avg_score:.1f}%")
            logger.info(f"  Output: {self.output_dir / 'control_probe_qc.json'}")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"Control probe QC failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Illumina Control Probe QC Analysis')
    parser.add_argument('--idat-dir', required=True, help='Directory containing IDAT files')
    parser.add_argument('--manifest', help='Manifest file (optional, for control probe names)')
    parser.add_argument('--output-dir', required=True, help='Output directory')

    args = parser.parse_args()

    analyzer = IlluminaControlProbeQC(
        idat_dir=args.idat_dir,
        manifest_path=args.manifest,
        output_dir=args.output_dir
    )

    success = analyzer.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
