#!/usr/bin/env python3
"""
Generate detailed analysis report for web display
Shows: Shifts, IDAT problems, complete analysis summary
"""

import pandas as pd
import json
from pathlib import Path
import numpy as np


def generate_analysis_report(snp_results_file, output_dir):
    """Generate comprehensive analysis report"""

    report = {
        'status': 'success',
        'total_snps': 0,
        'snps_with_shifts': 0,
        'shift_percentage': 0.0,
        'shifts_detected': [],
        'idat_problems': [],
        'quality_metrics': {},
        'summary': {}
    }

    try:
        # Load SNP results
        if not Path(snp_results_file).exists():
            report['status'] = 'error'
            report['error'] = 'Keine Ergebnisdatei gefunden'
            return report

        df = pd.read_csv(snp_results_file)

        if len(df) == 0:
            report['status'] = 'warning'
            report['error'] = 'Keine SNP-Daten gefunden - möglicherweise Manifest-/IDAT-Inkompatibilität'
            return report

        # Basic stats
        report['total_snps'] = len(df)
        report['snps_with_shifts'] = int(df['has_shift'].sum())
        report['shift_percentage'] = round((report['snps_with_shifts'] / report['total_snps']) * 100, 2)

        # Detailed shift information
        shifts = df[df['has_shift'] == True].sort_values('shift_score', ascending=False)

        for _, row in shifts.head(20).iterrows():  # Top 20 shifts
            shift_info = {
                'snp_name': row['snp_name'] if pd.notna(row['snp_name']) else row['probe_id'],
                'probe_id': row['probe_id'],
                'chr': str(row['chr']) if pd.notna(row['chr']) else 'N/A',
                'pos': int(row['pos']) if pd.notna(row['pos']) else None,
                'shift_score': round(float(row['shift_score']), 3),
                'mean_beta': round(float(row['mean_beta']), 3),
                'std_beta': round(float(row['std_beta']), 3),
                'n_samples': int(row['n_samples']),
                'severity': 'HIGH' if row['shift_score'] > 0.3 else 'MEDIUM' if row['shift_score'] > 0.2 else 'LOW'
            }
            report['shifts_detected'].append(shift_info)

        # Quality metrics
        report['quality_metrics'] = {
            'mean_beta_overall': round(df['mean_beta'].mean(), 3),
            'mean_std_beta': round(df['std_beta'].mean(), 3),
            'samples_analyzed': int(df['n_samples'].iloc[0]) if len(df) > 0 else 0,
            'snps_analyzed': len(df)
        }

        # IDAT Quality Assessment
        high_variation_snps = df[df['std_beta'] > 0.3]
        low_signal_snps = df[df['mean_beta'].abs() < 0.1]

        if len(high_variation_snps) > len(df) * 0.1:  # More than 10% high variation
            report['idat_problems'].append({
                'type': 'HIGH_VARIATION',
                'severity': 'WARNING',
                'count': len(high_variation_snps),
                'description': f'{len(high_variation_snps)} SNPs zeigen hohe Variation (>0.3) - mögliche Qualitätsprobleme'
            })

        if len(low_signal_snps) > len(df) * 0.05:  # More than 5% low signal
            report['idat_problems'].append({
                'type': 'LOW_SIGNAL',
                'severity': 'WARNING',
                'count': len(low_signal_snps),
                'description': f'{len(low_signal_snps)} SNPs haben niedrige Signal-Intensität (<0.1)'
            })

        # Check for outlier samples (if sample-level data available)
        if 'n_samples' in df.columns:
            expected_samples = df['n_samples'].mode()[0] if len(df) > 0 else 0
            inconsistent = df[df['n_samples'] != expected_samples]
            if len(inconsistent) > 0:
                report['idat_problems'].append({
                    'type': 'INCONSISTENT_SAMPLES',
                    'severity': 'INFO',
                    'count': len(inconsistent),
                    'description': f'{len(inconsistent)} SNPs haben unerwartete Anzahl von Proben'
                })

        # Summary
        if report['snps_with_shifts'] == 0:
            status_msg = '✓ Keine Shifts erkannt - Daten sind konsistent'
            status_class = 'success'
        elif report['shift_percentage'] < 5:
            status_msg = f'⚠️ {report["shift_percentage"]}% der SNPs zeigen Shifts - Überprüfung empfohlen'
            status_class = 'warning'
        else:
            status_msg = f'❌ {report["shift_percentage"]}% der SNPs zeigen Shifts - IDAT-Qualitätsprobleme wahrscheinlich'
            status_class = 'danger'

        report['summary'] = {
            'status_message': status_msg,
            'status_class': status_class,
            'recommendation': get_recommendation(report)
        }

    except Exception as e:
        report['status'] = 'error'
        report['error'] = str(e)

    return report


def get_recommendation(report):
    """Generate recommendation based on analysis"""

    if report['snps_with_shifts'] == 0:
        return 'Die IDAT-Dateien sind von guter Qualität. Keine Maßnahmen erforderlich.'

    recommendations = []

    if report['shift_percentage'] > 10:
        recommendations.append('Hohe Anzahl von Shifts erkannt - Überprüfen Sie die IDAT-Datei-Qualität')
        recommendations.append('Möglicherweise stimmt das Manifest nicht mit dem Array-Typ überein')

    if len(report['idat_problems']) > 0:
        for problem in report['idat_problems']:
            if problem['severity'] == 'WARNING':
                recommendations.append(f'Qualitätsproblem: {problem["description"]}')

    if report['quality_metrics'].get('mean_std_beta', 0) > 0.2:
        recommendations.append('Hohe durchschnittliche Standardabweichung - Überprüfen Sie die Sample-Qualität')

    if not recommendations:
        recommendations.append('Geringe Anzahl von Shifts - Überprüfung einzelner Proben empfohlen')

    return ' | '.join(recommendations)


def save_report_json(report, output_file):
    """Save report as JSON"""
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)


if __name__ == '__main__':
    import sys

    if len(sys.argv) < 3:
        print("Usage: python analysis_report_generator.py <snp_results.csv> <output_dir>")
        sys.exit(1)

    snp_file = sys.argv[1]
    output_dir = sys.argv[2]

    report = generate_analysis_report(snp_file, output_dir)

    output_file = Path(output_dir) / 'analysis_report.json'
    save_report_json(report, output_file)

    print(f"Report generated: {output_file}")
