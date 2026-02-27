#!/usr/bin/env python3
"""Calculate actual call rates and shift rates from SNP results."""

import pandas as pd
import json
import sys

def main():
    csv_path = r"C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)\DAten\02.01.2026\Test_01\chip1\snp_results.csv"

    print(f"Loading SNP results...")
    df = pd.read_csv(csv_path, low_memory=False)

    print(f"Total measurements: {len(df):,}")
    print(f"Unique samples: {df['sample'].nunique()}")

    # Group by sample and calculate statistics
    sample_stats = df.groupby('sample').agg({
        'genotype': 'count',  # Total probes
        'has_shift': 'sum'    # Total shifts
    }).reset_index()

    sample_stats.columns = ['sample', 'total_probes', 'total_shifts']

    # Count NC (no call) genotypes per sample
    nc_counts = df[df['genotype'] == 'NC'].groupby('sample').size().reset_index(name='nc_count')
    sample_stats = sample_stats.merge(nc_counts, on='sample', how='left')
    sample_stats['nc_count'] = sample_stats['nc_count'].fillna(0).astype(int)

    # Calculate rates
    sample_stats['called'] = sample_stats['total_probes'] - sample_stats['nc_count']
    sample_stats['call_rate'] = sample_stats['called'] / sample_stats['total_probes']
    sample_stats['shift_rate'] = sample_stats['total_shifts'] / sample_stats['total_probes']

    # Extract position from sample name
    sample_stats['position'] = sample_stats['sample'].apply(lambda x: x.split('_')[-1] if '_' in x else x)
    sample_stats['chip_id'] = sample_stats['sample'].apply(lambda x: '_'.join(x.split('_')[:-1]) if '_' in x else '')

    print("\n=== Sample Statistics ===")
    print(f"{'Sample':<35} {'Call Rate':>10} {'Shift Rate':>11} {'Probes':>10}")
    print("-" * 70)

    for _, row in sample_stats.sort_values('sample').iterrows():
        print(f"{row['sample']:<35} {row['call_rate']*100:>9.2f}% {row['shift_rate']*100:>10.2f}% {row['total_probes']:>10,}")

    # Summary
    print("\n=== Summary ===")
    print(f"Average Call Rate:  {sample_stats['call_rate'].mean()*100:.2f}%")
    print(f"Min Call Rate:      {sample_stats['call_rate'].min()*100:.2f}%")
    print(f"Max Call Rate:      {sample_stats['call_rate'].max()*100:.2f}%")
    print(f"Average Shift Rate: {sample_stats['shift_rate'].mean()*100:.2f}%")
    print(f"Min Shift Rate:     {sample_stats['shift_rate'].min()*100:.2f}%")
    print(f"Max Shift Rate:     {sample_stats['shift_rate'].max()*100:.2f}%")

    # Save to JSON for dashboard use
    output = {
        'sample_metrics': sample_stats[['sample', 'position', 'chip_id', 'total_probes', 'called', 'nc_count', 'total_shifts', 'call_rate', 'shift_rate']].to_dict(orient='records')
    }

    output_path = r"C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)\DAten\02.01.2026\Test_01\chip1\sample_metrics.json"
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\nSaved to: {output_path}")

if __name__ == '__main__':
    main()
