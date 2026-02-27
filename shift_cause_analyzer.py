#!/usr/bin/env python3
"""
Shift Cause Analyzer - Detaillierte Ursachenanalyse für SNP-Shifts
Analysiert die Ursachen von Genotyp-Shifts und gibt konkrete Empfehlungen
"""

import pandas as pd
import numpy as np
from pathlib import Path
import json
import sys
import logging
from datetime import datetime
from scipy import stats

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [SHIFT_ANALYSIS] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class ShiftCauseAnalyzer:
    """Analysiert Ursachen von SNP-Shifts"""

    def __init__(self, snp_results_file, output_dir):
        self.snp_results_file = Path(snp_results_file)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)

        self.causes = {
            'technical': [],
            'biological': [],
            'threshold': [],
            'signal_quality': []
        }

    def analyze(self):
        """Führt vollständige Ursachenanalyse durch"""
        try:
            logger.info("="*70)
            logger.info("SHIFT URSACHENANALYSE / SHIFT CAUSE ANALYSIS")
            logger.info("="*70)
            logger.info("")

            # Load data with error handling - use sampling for large files
            logger.info("[1/6] Lade SNP-Ergebnisse...")

            # Check if file exists
            if not self.snp_results_file.exists():
                logger.warning(f"  ⚠ SNP results file not found: {self.snp_results_file}")
                logger.warning("  Shift analysis requires snp_results.csv from Step 3")
                logger.warning("  Skipping shift analysis - continuing with next pipeline step")
                return

            # Check file size first
            file_size_bytes = self.snp_results_file.stat().st_size
            file_size_mb = file_size_bytes / (1024*1024)
            logger.info(f"  Dateigröße: {file_size_mb:.1f} MB")

            # Check if file is empty
            if file_size_bytes == 0:
                logger.warning("  ⚠ SNP results file is empty")
                logger.warning("  Step 3 (SNP Analysis) did not generate any data")
                logger.warning("  Please check the logs from Step 3 for errors")
                logger.warning("  Common causes:")
                logger.warning("    - Empty beta_values.json from Step 2")
                logger.warning("    - No matching probes between manifest and IDAT files")
                logger.warning("    - Corrupted IDAT files")
                logger.warning("  Skipping shift analysis - continuing with next pipeline step")
                return

            # For very large files (>200MB), use sampling approach
            max_rows = 500000  # Maximum rows to analyze

            if file_size_mb > 200:
                logger.info(f"  ⚠ Große Datei erkannt - verwende Sampling ({max_rows:,} Zeilen)")

                # First count total rows and get sample/probe counts via chunked reading
                total_rows = 0
                samples = set()
                probes = set()
                chunk_size = 100000

                try:
                    for chunk in pd.read_csv(self.snp_results_file, chunksize=chunk_size, on_bad_lines='warn', engine='python', usecols=['sample', 'probe_id']):
                        total_rows += len(chunk)
                        samples.update(chunk['sample'].unique())
                        probes.update(chunk['probe_id'].unique())
                        if total_rows % 500000 == 0:
                            logger.info(f"    Counting rows: {total_rows:,}...")
                except pd.errors.EmptyDataError:
                    logger.warning("  ⚠ SNP results file has no columns or data")
                    logger.warning("  CSV file exists but is empty or corrupted")
                    logger.warning("  Skipping shift analysis - continuing with next pipeline step")
                    return

                logger.info(f"  Gesamt Zeilen: {total_rows:,}")
                logger.info(f"  Samples: {len(samples)}")
                logger.info(f"  SNPs: {len(probes):,}")

                # Now load sample for analysis
                try:
                    df = pd.read_csv(self.snp_results_file, nrows=max_rows, on_bad_lines='warn', engine='python')
                except pd.errors.EmptyDataError:
                    logger.warning("  ⚠ SNP results file has no columns or data")
                    logger.warning("  CSV file exists but is empty or corrupted")
                    logger.warning("  Skipping shift analysis - continuing with next pipeline step")
                    return
                logger.info(f"  Geladen (Sample): {len(df):,} SNP Calls für Analyse")

                # Store actual counts for reporting
                self._total_rows = total_rows
                self._total_samples = len(samples)
                self._total_probes = len(probes)
            else:
                try:
                    df = pd.read_csv(self.snp_results_file, on_bad_lines='warn', engine='python')
                except pd.errors.EmptyDataError:
                    logger.warning("  ⚠ SNP results file has no columns or data")
                    logger.warning("  CSV file exists but is empty or corrupted")
                    logger.warning("  Skipping shift analysis - continuing with next pipeline step")
                    return
                logger.info(f"  Geladen: {len(df):,} SNP Calls")
                self._total_rows = len(df)
                self._total_samples = df['sample'].nunique()
                self._total_probes = df['probe_id'].nunique()

            logger.info(f"  Samples: {self._total_samples}")
            logger.info(f"  SNPs: {self._total_probes:,}")

            # Ensure has_shift column exists
            if 'has_shift' not in df.columns:
                logger.info("  Berechne has_shift Spalte...")
                df['has_shift'] = df['shift_score'] > 0.15

            total_shifts = df['has_shift'].sum()
            shift_rate = total_shifts / len(df) * 100

            logger.info("")
            logger.info(f"  📊 Shifts erkannt: {total_shifts:,} / {len(df):,} ({shift_rate:.2f}%)")
            logger.info("")

            # Analysis steps
            logger.info("[2/6] Analysiere Beta-Wert-Verteilung...")
            self._analyze_beta_distribution(df)

            logger.info("")
            logger.info("[3/6] Analysiere Signal-Intensität...")
            self._analyze_signal_intensity(df)

            logger.info("")
            logger.info("[4/6] Analysiere Genotyp-Muster...")
            self._analyze_genotype_patterns(df)

            logger.info("")
            logger.info("[5/6] Analysiere Probe-spezifische Effekte...")
            self._analyze_probe_effects(df)

            logger.info("")
            logger.info("[6/6] Klassifiziere Ursachen...")
            self._classify_causes(df)

            # Generate reports
            logger.info("")
            logger.info("Generiere Berichte...")
            self._generate_reports(df)

            logger.info("")
            logger.info("="*70)
            logger.info("ANALYSE ABGESCHLOSSEN / ANALYSIS COMPLETE")
            logger.info("="*70)
            logger.info(f"Ausgabe: {self.output_dir}")
            logger.info("")

            return True

        except Exception as e:
            logger.error("")
            logger.error("="*70)
            logger.error("FEHLER / ERROR")
            logger.error("="*70)
            logger.error(f"Error: {e}")

            import traceback
            logger.error(traceback.format_exc())
            logger.error("")

            return False

    def _analyze_beta_distribution(self, df):
        """Analysiert Beta-Wert-Verteilung der Shifts"""
        shifts = df[df['has_shift'] == True].copy()

        if len(shifts) == 0:
            logger.warning("  ⚠ Keine Shifts gefunden - Analyse übersprungen")
            return

        # Kategorisiere Beta-Werte
        def categorize_beta(beta):
            if beta < 0.15:
                return 'extreme_low'
            elif beta < 0.3:
                return 'low_boundary'
            elif beta < 0.35:
                return 'AA_AB_boundary'
            elif beta < 0.65:
                return 'mid_range'
            elif beta < 0.7:
                return 'AB_BB_boundary'
            elif beta < 0.85:
                return 'high_boundary'
            else:
                return 'extreme_high'

        shifts['beta_category'] = shifts['beta'].apply(categorize_beta)

        # Count by category
        category_counts = shifts['beta_category'].value_counts()

        logger.info("  Beta-Wert Kategorien der Shifts:")
        for cat, count in category_counts.items():
            pct = count / len(shifts) * 100
            logger.info(f"    {cat:20s}: {count:6,} ({pct:5.1f}%)")

        # Identify primary cause based on distribution
        if category_counts.get('low_boundary', 0) + category_counts.get('high_boundary', 0) > len(shifts) * 0.4:
            self.causes['threshold'].append({
                'cause': 'Genotype calling thresholds zu streng',
                'description': 'Viele Shifts nahe den Schwellwerten (0.3, 0.7)',
                'recommendation': 'Erwägen Sie Anpassung der Genotyp-Schwellwerte',
                'severity': 'medium',
                'affected_shifts': int(category_counts.get('low_boundary', 0) + category_counts.get('high_boundary', 0))
            })

        if category_counts.get('extreme_low', 0) + category_counts.get('extreme_high', 0) > len(shifts) * 0.3:
            self.causes['signal_quality'].append({
                'cause': 'Schwache Signalintensität',
                'description': 'Viele Shifts bei extremen Beta-Werten (nahe 0 oder 1)',
                'recommendation': 'Überprüfen Sie IDAT-Qualität und Array-Scan-Parameter',
                'severity': 'high',
                'affected_shifts': int(category_counts.get('extreme_low', 0) + category_counts.get('extreme_high', 0))
            })

        if category_counts.get('mid_range', 0) > len(shifts) * 0.5:
            self.causes['biological'].append({
                'cause': 'Heterozygote Variation (AB Genotypen)',
                'description': 'Viele Shifts im mittleren Beta-Bereich (0.35-0.65)',
                'recommendation': 'Dies könnte echte biologische Heterozygotie sein',
                'severity': 'low',
                'affected_shifts': int(category_counts.get('mid_range', 0))
            })

    def _analyze_signal_intensity(self, df):
        """Analysiert Signal-Intensität (falls vorhanden)"""
        # Check if intensity columns exist
        has_intensity = 'intensity_a' in df.columns and 'intensity_b' in df.columns

        if not has_intensity:
            logger.info("  ⓘ Keine Intensitätsdaten verfügbar - verwende shift_score als Proxy")

            shifts = df[df['has_shift'] == True].copy()
            if len(shifts) == 0:
                return

            # Use shift_score as proxy for signal quality
            high_shift_scores = shifts[shifts['shift_score'] > 0.25]

            if len(high_shift_scores) > len(shifts) * 0.3:
                self.causes['signal_quality'].append({
                    'cause': 'Hohe Shift-Scores (>0.25)',
                    'description': f'{len(high_shift_scores)} Shifts mit sehr hohen Shift-Scores',
                    'recommendation': 'Überprüfen Sie die Array-Qualität und Scan-Parameter',
                    'severity': 'medium',
                    'affected_shifts': len(high_shift_scores)
                })

        else:
            logger.info("  Analysiere Intensitätsdaten...")
            shifts = df[df['has_shift'] == True].copy()

            if len(shifts) == 0:
                return

            # Calculate total intensity
            shifts['total_intensity'] = shifts['intensity_a'] + shifts['intensity_b']

            # Low intensity threshold
            low_intensity_threshold = shifts['total_intensity'].quantile(0.25)
            low_intensity_shifts = shifts[shifts['total_intensity'] < low_intensity_threshold]

            logger.info(f"  Niedrige Intensität (<Q25): {len(low_intensity_shifts)} Shifts")

            if len(low_intensity_shifts) > len(shifts) * 0.3:
                self.causes['signal_quality'].append({
                    'cause': 'Niedrige Signal-Intensität',
                    'description': f'{len(low_intensity_shifts)} Shifts mit niedriger Gesamtintensität',
                    'recommendation': 'Mögliche Probe-Qualitätsprobleme oder Array-Fehler',
                    'severity': 'high',
                    'affected_shifts': len(low_intensity_shifts)
                })

    def _analyze_genotype_patterns(self, df):
        """Analysiert Genotyp-Verteilungsmuster"""
        shifts = df[df['has_shift'] == True].copy()

        if len(shifts) == 0:
            return

        # Genotype distribution
        geno_dist = shifts['genotype'].value_counts()

        logger.info("  Genotyp-Verteilung bei Shifts:")
        for geno, count in geno_dist.items():
            pct = count / len(shifts) * 100
            logger.info(f"    {geno}: {count:6,} ({pct:5.1f}%)")

        # Check if shifts are concentrated in specific genotypes
        if geno_dist.get('AB', 0) > len(shifts) * 0.6:
            self.causes['biological'].append({
                'cause': 'Heterozygote Shifts dominieren',
                'description': 'Über 60% der Shifts sind AB-Genotypen',
                'recommendation': 'Könnte auf echte biologische Heterozygotie oder CNVs hinweisen',
                'severity': 'low',
                'affected_shifts': int(geno_dist.get('AB', 0))
            })

        if geno_dist.get('NC', 0) > len(shifts) * 0.2:
            self.causes['technical'].append({
                'cause': 'Viele No-Call (NC) Genotypen mit Shifts',
                'description': 'Über 20% der Shifts sind NC',
                'recommendation': 'Schlechte Datenqualität - überprüfen Sie IDAT-Dateien',
                'severity': 'high',
                'affected_shifts': int(geno_dist.get('NC', 0))
            })

    def _analyze_probe_effects(self, df):
        """Analysiert Probe-spezifische Effekte"""
        # Count shifts per probe
        probe_shift_counts = df[df['has_shift'] == True].groupby('probe_id').size()

        if len(probe_shift_counts) == 0:
            logger.info("  ⓘ Keine Probe-Effekte zu analysieren")
            return

        # Identify probes with many shifts
        total_samples = df['sample'].nunique()
        problematic_probes = probe_shift_counts[probe_shift_counts > total_samples * 0.5]

        logger.info(f"  Problematische Probes (>50% Samples mit Shift): {len(problematic_probes)}")

        if len(problematic_probes) > 0:
            logger.info(f"  Top 5 problematische Probes:")
            for probe, count in problematic_probes.nlargest(5).items():
                pct = count / total_samples * 100
                logger.info(f"    {probe}: {count}/{total_samples} ({pct:.1f}%)")

            self.causes['technical'].append({
                'cause': 'Probe-spezifische Probleme',
                'description': f'{len(problematic_probes)} Probes zeigen Shifts in >50% der Samples',
                'recommendation': 'Diese Probes sollten gefiltert oder näher untersucht werden (Cross-Hybridisierung, Probe-Design)',
                'severity': 'high',
                'affected_probes': len(problematic_probes),
                'top_probes': list(problematic_probes.nlargest(10).index)
            })

    def _classify_causes(self, df):
        """Klassifiziert die Hauptursachen"""
        logger.info("  Klassifiziere Haupt-Ursachen...")

        # Count causes by severity
        cause_summary = {
            'technical_high': len([c for c in self.causes['technical'] if c.get('severity') == 'high']),
            'technical_medium': len([c for c in self.causes['technical'] if c.get('severity') == 'medium']),
            'signal_quality_high': len([c for c in self.causes['signal_quality'] if c.get('severity') == 'high']),
            'signal_quality_medium': len([c for c in self.causes['signal_quality'] if c.get('severity') == 'medium']),
            'threshold_issues': len(self.causes['threshold']),
            'biological_factors': len(self.causes['biological'])
        }

        logger.info("")
        logger.info("  📋 Ursachen-Zusammenfassung:")
        logger.info(f"    Technische Probleme (hoch):        {cause_summary['technical_high']}")
        logger.info(f"    Technische Probleme (mittel):      {cause_summary['technical_medium']}")
        logger.info(f"    Signal-Qualität (hoch):            {cause_summary['signal_quality_high']}")
        logger.info(f"    Signal-Qualität (mittel):          {cause_summary['signal_quality_medium']}")
        logger.info(f"    Schwellwert-Probleme:              {cause_summary['threshold_issues']}")
        logger.info(f"    Biologische Faktoren:              {cause_summary['biological_factors']}")

    def _generate_reports(self, df):
        """Generiert Berichte"""
        # Use stored total counts for accurate reporting
        total_rows = getattr(self, '_total_rows', len(df))
        total_samples = getattr(self, '_total_samples', df['sample'].nunique() if 'sample' in df.columns else 1)
        total_probes = getattr(self, '_total_probes', df['probe_id'].nunique())

        # Estimate total shifts based on sample shift rate
        sample_shift_rate = df['has_shift'].sum() / len(df) if len(df) > 0 else 0
        estimated_total_shifts = int(total_rows * sample_shift_rate)

        # JSON report
        json_file = self.output_dir / 'shift_cause_analysis.json'
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'total_snps': total_rows,
            'total_samples': total_samples,
            'total_probes': total_probes,
            'analyzed_rows': len(df),
            'total_shifts': estimated_total_shifts,
            'shift_rate': float(sample_shift_rate),
            'causes': self.causes
        }

        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)

        logger.info(f"  ✓ JSON Bericht: {json_file}")

        # Text report
        txt_file = self.output_dir / 'shift_cause_analysis.txt'
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write("="*70 + "\n")
            f.write("SHIFT URSACHENANALYSE BERICHT\n")
            f.write("SHIFT CAUSE ANALYSIS REPORT\n")
            f.write("="*70 + "\n")
            f.write(f"Erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            f.write(f"Gesamt SNP Calls: {total_rows:,}\n")
            f.write(f"Samples: {total_samples}\n")
            f.write(f"SNPs: {total_probes:,}\n")
            f.write(f"Analysierte Zeilen (Sample): {len(df):,}\n")
            f.write(f"Shifts erkannt (geschätzt): {estimated_total_shifts:,}\n")
            f.write(f"Shift-Rate: {sample_shift_rate * 100:.2f}%\n\n")

            # Technical causes
            f.write("="*70 + "\n")
            f.write("TECHNISCHE URSACHEN / TECHNICAL CAUSES\n")
            f.write("="*70 + "\n\n")

            if len(self.causes['technical']) == 0:
                f.write("✓ Keine technischen Probleme erkannt\n\n")
            else:
                for i, cause in enumerate(self.causes['technical'], 1):
                    f.write(f"[{i}] {cause['cause']}\n")
                    f.write(f"    Beschreibung: {cause['description']}\n")
                    f.write(f"    Schweregrad: {cause['severity'].upper()}\n")
                    f.write(f"    Empfehlung: {cause['recommendation']}\n")
                    if 'affected_shifts' in cause:
                        f.write(f"    Betroffene Shifts: {cause['affected_shifts']:,}\n")
                    if 'affected_probes' in cause:
                        f.write(f"    Betroffene Probes: {cause['affected_probes']}\n")
                    if 'top_probes' in cause and len(cause['top_probes']) > 0:
                        f.write(f"    Top problematische Probes:\n")
                        for probe in cause['top_probes'][:5]:
                            f.write(f"      - {probe}\n")
                    f.write("\n")

            # Signal quality
            f.write("="*70 + "\n")
            f.write("SIGNAL-QUALITÄT / SIGNAL QUALITY\n")
            f.write("="*70 + "\n\n")

            if len(self.causes['signal_quality']) == 0:
                f.write("✓ Keine Signal-Qualitätsprobleme erkannt\n\n")
            else:
                for i, cause in enumerate(self.causes['signal_quality'], 1):
                    f.write(f"[{i}] {cause['cause']}\n")
                    f.write(f"    Beschreibung: {cause['description']}\n")
                    f.write(f"    Schweregrad: {cause['severity'].upper()}\n")
                    f.write(f"    Empfehlung: {cause['recommendation']}\n")
                    if 'affected_shifts' in cause:
                        f.write(f"    Betroffene Shifts: {cause['affected_shifts']:,}\n")
                    f.write("\n")

            # Threshold issues
            f.write("="*70 + "\n")
            f.write("SCHWELLWERT-PROBLEME / THRESHOLD ISSUES\n")
            f.write("="*70 + "\n\n")

            if len(self.causes['threshold']) == 0:
                f.write("✓ Keine Schwellwert-Probleme erkannt\n\n")
            else:
                for i, cause in enumerate(self.causes['threshold'], 1):
                    f.write(f"[{i}] {cause['cause']}\n")
                    f.write(f"    Beschreibung: {cause['description']}\n")
                    f.write(f"    Schweregrad: {cause['severity'].upper()}\n")
                    f.write(f"    Empfehlung: {cause['recommendation']}\n")
                    if 'affected_shifts' in cause:
                        f.write(f"    Betroffene Shifts: {cause['affected_shifts']:,}\n")
                    f.write("\n")

            # Biological factors
            f.write("="*70 + "\n")
            f.write("BIOLOGISCHE FAKTOREN / BIOLOGICAL FACTORS\n")
            f.write("="*70 + "\n\n")

            if len(self.causes['biological']) == 0:
                f.write("✓ Keine biologischen Faktoren identifiziert\n\n")
            else:
                for i, cause in enumerate(self.causes['biological'], 1):
                    f.write(f"[{i}] {cause['cause']}\n")
                    f.write(f"    Beschreibung: {cause['description']}\n")
                    f.write(f"    Schweregrad: {cause['severity'].upper()}\n")
                    f.write(f"    Empfehlung: {cause['recommendation']}\n")
                    if 'affected_shifts' in cause:
                        f.write(f"    Betroffene Shifts: {cause['affected_shifts']:,}\n")
                    f.write("\n")

            # Recommendations
            f.write("="*70 + "\n")
            f.write("EMPFEHLUNGEN / RECOMMENDATIONS\n")
            f.write("="*70 + "\n\n")

            # Prioritize recommendations
            all_causes = (
                self.causes['technical'] +
                self.causes['signal_quality'] +
                self.causes['threshold'] +
                self.causes['biological']
            )

            # Sort by severity
            severity_order = {'high': 0, 'medium': 1, 'low': 2}
            all_causes_sorted = sorted(all_causes, key=lambda x: severity_order.get(x.get('severity', 'low'), 3))

            if len(all_causes_sorted) > 0:
                f.write("PRIORITÄTEN / PRIORITIES:\n\n")
                for i, cause in enumerate(all_causes_sorted, 1):
                    severity_icon = "🔴" if cause.get('severity') == 'high' else "🟡" if cause.get('severity') == 'medium' else "🟢"
                    f.write(f"{severity_icon} [{i}] {cause['recommendation']}\n")
                f.write("\n")
            else:
                f.write("✓ Keine spezifischen Empfehlungen erforderlich\n")
                f.write("  Die Datenqualität erscheint gut.\n\n")

        logger.info(f"  ✓ Text Bericht: {txt_file}")

        # CSV with detailed shift information
        shifts = df[df['has_shift'] == True].copy()
        if len(shifts) > 0:
            csv_file = self.output_dir / 'detailed_shifts_with_causes.csv'
            shifts.to_csv(csv_file, index=False)
            logger.info(f"  ✓ Detaillierte Shifts CSV: {csv_file}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Shift Cause Analyzer')
    parser.add_argument('--results', required=True, help='SNP results CSV file')
    parser.add_argument('--output-dir', required=True, help='Output directory')

    args = parser.parse_args()

    analyzer = ShiftCauseAnalyzer(
        snp_results_file=args.results,
        output_dir=args.output_dir
    )

    success = analyzer.analyze()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
