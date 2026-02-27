#!/usr/bin/env python3
"""
STEP 8: HWE (Hardy-Weinberg Equilibrium) Analysis
=============================================================================

HWE Test nach Illumina GenomeStudio Methodik:
- Testet ob SNP-Genotyp-Verteilung dem HW-Gleichgewicht entspricht
- Identifiziert SNPs mit signifikanter Abweichung (Genotyping-Fehler)
- Berechnet Chi-Square Test und p-Werte

Hardy-Weinberg Equilibrium:
- p + q = 1 (p = Frequenz Allel A, q = Frequenz Allel B)
- Erwartete Genotyp-Frequenzen: AA = p^2, AB = 2pq, BB = q^2

HWE Verletzungen deuten auf:
- Genotyping-Fehler
- Population Stratification
- Selection Bias
- Inzucht

Quellen:
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6171493/
- Illumina GenomeStudio User Guide
=============================================================================
"""
import logging
import sys
import json
import gc
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP8-HWE] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# HWE Significance Thresholds
HWE_PVALUE_THRESHOLD = 0.001      # p < 0.001 = signifikante Abweichung
HWE_PVALUE_WARNING = 0.01         # p < 0.01 = Warnung
MIN_SAMPLES_FOR_HWE = 10          # Mindestens 10 Samples fuer HWE Test


def calculate_hwe_chisquare(n_aa, n_ab, n_bb):
    """
    Berechnet Chi-Square Test fuer Hardy-Weinberg Equilibrium.

    Args:
        n_aa: Anzahl AA Genotypen
        n_ab: Anzahl AB (heterozygot) Genotypen
        n_bb: Anzahl BB Genotypen

    Returns:
        tuple: (chi2, p_value, expected_aa, expected_ab, expected_bb)
    """
    n_total = n_aa + n_ab + n_bb

    if n_total < MIN_SAMPLES_FOR_HWE:
        return 0, 1.0, 0, 0, 0

    # Berechne Allel-Frequenzen
    # p = Frequenz A-Allel, q = Frequenz B-Allel
    p = (2 * n_aa + n_ab) / (2 * n_total)
    q = 1 - p

    if p == 0 or q == 0:
        # Monomorph - kein HWE Test moeglich
        return 0, 1.0, n_total, 0, 0

    # Erwartete Genotyp-Frequenzen nach HWE
    exp_aa = p * p * n_total
    exp_ab = 2 * p * q * n_total
    exp_bb = q * q * n_total

    # Chi-Square Test
    # chi2 = sum((observed - expected)^2 / expected)
    chi2 = 0

    if exp_aa > 0:
        chi2 += (n_aa - exp_aa) ** 2 / exp_aa
    if exp_ab > 0:
        chi2 += (n_ab - exp_ab) ** 2 / exp_ab
    if exp_bb > 0:
        chi2 += (n_bb - exp_bb) ** 2 / exp_bb

    # p-Wert (1 Freiheitsgrad fuer HWE)
    p_value = 1 - stats.chi2.cdf(chi2, df=1)

    return chi2, p_value, exp_aa, exp_ab, exp_bb


class HWEAnalyzer:
    """Hardy-Weinberg Equilibrium Analysis for SNP data"""

    def __init__(self, results_file, output_dir):
        self.results_file = Path(results_file)
        self.output_dir = Path(output_dir)

    def run(self):
        """Run HWE analysis on SNP data"""
        try:
            logger.info("="*70)
            logger.info("HARDY-WEINBERG EQUILIBRIUM (HWE) ANALYSIS")
            logger.info("="*70)
            logger.info(f"Input:  {self.results_file}")
            logger.info(f"Output: {self.output_dir}")
            logger.info("")

            self.output_dir.mkdir(exist_ok=True, parents=True)

            # Collect genotype counts per probe
            logger.info("[1/4] Collecting genotype counts...")

            chunk_size = 100000
            probe_genotypes = {}

            for chunk in pd.read_csv(self.results_file, chunksize=chunk_size,
                                     usecols=['probe_id', 'genotype', 'chr'],
                                     on_bad_lines='warn', engine='python'):

                for _, row in chunk.iterrows():
                    probe_id = row['probe_id']
                    genotype = row['genotype']

                    if probe_id not in probe_genotypes:
                        probe_genotypes[probe_id] = {
                            'AA': 0, 'AB': 0, 'BB': 0, 'NC': 0,
                            'chr': str(row.get('chr', 'NA'))
                        }

                    if genotype in ['AA', 'AB', 'BB', 'NC']:
                        probe_genotypes[probe_id][genotype] += 1

                del chunk
                gc.collect()

            n_probes = len(probe_genotypes)
            logger.info(f"  Found {n_probes:,} probes")

            # Calculate HWE for each probe
            logger.info("[2/4] Calculating HWE statistics...")

            hwe_results = []
            hwe_violations = []
            hwe_warnings = []

            for probe_id, counts in probe_genotypes.items():
                n_aa = counts['AA']
                n_ab = counts['AB']
                n_bb = counts['BB']
                n_nc = counts['NC']
                n_total = n_aa + n_ab + n_bb

                if n_total < MIN_SAMPLES_FOR_HWE:
                    continue

                # Calculate HWE
                chi2, p_value, exp_aa, exp_ab, exp_bb = calculate_hwe_chisquare(n_aa, n_ab, n_bb)

                # Allel-Frequenzen
                maf = min(
                    (2 * n_aa + n_ab) / (2 * n_total),
                    (2 * n_bb + n_ab) / (2 * n_total)
                ) if n_total > 0 else 0

                # Call Rate
                call_rate = n_total / (n_total + n_nc) if (n_total + n_nc) > 0 else 0

                result = {
                    'probe_id': probe_id,
                    'chr': counts['chr'],
                    'n_AA': n_aa,
                    'n_AB': n_ab,
                    'n_BB': n_bb,
                    'n_NC': n_nc,
                    'n_total': n_total,
                    'exp_AA': round(exp_aa, 1),
                    'exp_AB': round(exp_ab, 1),
                    'exp_BB': round(exp_bb, 1),
                    'chi2': round(chi2, 3),
                    'p_value': p_value,
                    'maf': round(maf, 4),
                    'call_rate': round(call_rate, 4),
                    'hwe_status': 'PASS'
                }

                if p_value < HWE_PVALUE_THRESHOLD:
                    result['hwe_status'] = 'FAIL'
                    hwe_violations.append(result)
                elif p_value < HWE_PVALUE_WARNING:
                    result['hwe_status'] = 'WARN'
                    hwe_warnings.append(result)

                hwe_results.append(result)

            logger.info(f"  Analyzed {len(hwe_results):,} probes (>= {MIN_SAMPLES_FOR_HWE} samples)")

            # Summary statistics
            logger.info("[3/4] Generating summary...")

            n_violations = len(hwe_violations)
            n_warnings = len(hwe_warnings)
            n_pass = len(hwe_results) - n_violations - n_warnings

            violation_rate = n_violations / len(hwe_results) * 100 if hwe_results else 0
            warning_rate = n_warnings / len(hwe_results) * 100 if hwe_results else 0

            # Group by chromosome
            chr_summary = {}
            for r in hwe_results:
                chr_val = r['chr']
                if chr_val not in chr_summary:
                    chr_summary[chr_val] = {'total': 0, 'violations': 0, 'warnings': 0}
                chr_summary[chr_val]['total'] += 1
                if r['hwe_status'] == 'FAIL':
                    chr_summary[chr_val]['violations'] += 1
                elif r['hwe_status'] == 'WARN':
                    chr_summary[chr_val]['warnings'] += 1

            logger.info(f"  HWE PASS:       {n_pass:,} ({100*n_pass/len(hwe_results):.1f}%)")
            logger.info(f"  HWE WARN:       {n_warnings:,} ({warning_rate:.1f}%)")
            logger.info(f"  HWE FAIL:       {n_violations:,} ({violation_rate:.1f}%)")

            # Save results
            logger.info("[4/4] Saving results...")

            results = {
                'n_probes_tested': len(hwe_results),
                'thresholds': {
                    'p_value_fail': HWE_PVALUE_THRESHOLD,
                    'p_value_warn': HWE_PVALUE_WARNING,
                    'min_samples': MIN_SAMPLES_FOR_HWE
                },
                'summary': {
                    'n_pass': n_pass,
                    'n_warn': n_warnings,
                    'n_fail': n_violations,
                    'pass_rate': round(100 * n_pass / len(hwe_results), 2) if hwe_results else 0,
                    'violation_rate': round(violation_rate, 2)
                },
                'chromosome_summary': chr_summary,
                'top_violations': sorted(hwe_violations, key=lambda x: x['p_value'])[:50]
            }

            with open(self.output_dir / 'hwe_analysis.json', 'w') as f:
                json.dump(results, f, indent=2)

            # Save all results CSV
            pd.DataFrame(hwe_results).to_csv(
                self.output_dir / 'hwe_all_probes.csv', index=False
            )

            # Save violations CSV
            if hwe_violations:
                pd.DataFrame(hwe_violations).to_csv(
                    self.output_dir / 'hwe_violations.csv', index=False
                )

            # Save text report
            with open(self.output_dir / 'hwe_report.txt', 'w') as f:
                f.write("="*70 + "\n")
                f.write("HARDY-WEINBERG EQUILIBRIUM (HWE) ANALYSIS REPORT\n")
                f.write("="*70 + "\n\n")

                f.write("THRESHOLDS\n")
                f.write("-"*70 + "\n")
                f.write(f"  HWE FAIL:  p < {HWE_PVALUE_THRESHOLD}\n")
                f.write(f"  HWE WARN:  p < {HWE_PVALUE_WARNING}\n")
                f.write(f"  Min samples for test: {MIN_SAMPLES_FOR_HWE}\n\n")

                f.write("SUMMARY\n")
                f.write("-"*70 + "\n")
                f.write(f"  Probes tested:  {len(hwe_results):,}\n")
                f.write(f"  HWE PASS:       {n_pass:,} ({100*n_pass/len(hwe_results):.1f}%)\n")
                f.write(f"  HWE WARN:       {n_warnings:,} ({warning_rate:.1f}%)\n")
                f.write(f"  HWE FAIL:       {n_violations:,} ({violation_rate:.1f}%)\n\n")

                f.write("INTERPRETATION\n")
                f.write("-"*70 + "\n")
                if violation_rate < 1:
                    f.write("  [OK] HWE Violation Rate < 1% = Gute Datenqualitaet\n")
                elif violation_rate < 5:
                    f.write("  [WARN] HWE Violation Rate 1-5% = Akzeptabel\n")
                else:
                    f.write("  [FAIL] HWE Violation Rate > 5% = Ueberpruefen Sie die Daten!\n")
                f.write("\n")

                f.write("HWE Verletzungen koennen auf folgende Probleme hinweisen:\n")
                f.write("  - Genotyping-Fehler\n")
                f.write("  - Population Stratification\n")
                f.write("  - Selection Bias\n")
                f.write("  - Inzucht\n")
                f.write("  - Echte biologische Selektion\n\n")

                if hwe_violations:
                    f.write("TOP 20 HWE VIOLATIONS (niedrigste p-Werte)\n")
                    f.write("-"*70 + "\n")
                    for v in sorted(hwe_violations, key=lambda x: x['p_value'])[:20]:
                        f.write(f"  {v['probe_id']}: chi2={v['chi2']:.1f}, p={v['p_value']:.2e}, "
                               f"AA/AB/BB={v['n_AA']}/{v['n_AB']}/{v['n_BB']}\n")

            logger.info("")
            logger.info("="*70)
            logger.info("HWE ANALYSIS COMPLETE")
            logger.info("="*70)
            logger.info(f"  HWE Violations: {n_violations} ({violation_rate:.1f}%)")
            logger.info(f"  Output: {self.output_dir / 'hwe_analysis.json'}")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"HWE analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


def main():
    import argparse

    parser = argparse.ArgumentParser(description='HWE Analysis for SNP data')
    parser.add_argument('--results', required=True, help='SNP results CSV from Step 3')
    parser.add_argument('--output-dir', required=True, help='Output directory')

    args = parser.parse_args()

    analyzer = HWEAnalyzer(
        results_file=args.results,
        output_dir=args.output_dir
    )

    success = analyzer.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
