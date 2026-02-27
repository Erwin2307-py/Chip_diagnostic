#!/usr/bin/env python3
"""
Fix internal_control_analysis.json by adding intensity classification to all hidden probes.
This script applies the new classification logic to existing data without needing IDAT files.
"""

import json
import sys
from pathlib import Path

def classify_probe_by_intensity(grn: float, red: float, total: float) -> str:
    """Classify a probe based on its intensity pattern."""
    VERY_HIGH = 20000
    HIGH = 10000
    MEDIUM = 3000
    LOW = 500
    VERY_LOW = 100

    if total > VERY_HIGH * 2:
        return 'OUTLIER_HIGH'
    if total < VERY_LOW / 2:
        return 'OUTLIER_LOW'

    if red > 0:
        ratio = grn / red
    else:
        ratio = float('inf') if grn > 0 else 1.0

    if total >= HIGH:
        if ratio > 2.0:
            return 'HIGH_GREEN'
        elif ratio < 0.5:
            return 'HIGH_RED'
        else:
            return 'HIGH_BALANCED'
    elif total >= MEDIUM:
        if ratio > 2.0:
            return 'MEDIUM_GREEN'
        elif ratio < 0.5:
            return 'MEDIUM_RED'
        else:
            return 'MEDIUM_BALANCED'
    elif total >= LOW:
        return 'LOW_SIGNAL'
    else:
        return 'NEGATIVE'

def main():
    if len(sys.argv) < 2:
        json_path = Path(r"C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)\DAten\02.01.2026\Test_01\chip1\internal_controls\internal_control_analysis.json")
    else:
        json_path = Path(sys.argv[1])

    print(f"Processing: {json_path}")

    with open(json_path, 'r') as f:
        data = json.load(f)

    hidden_probes = data.get('hidden_probes', [])
    print(f"Found {len(hidden_probes):,} hidden probes")

    # Initialize intensity categories
    intensity_categories = {
        'HIGH_GREEN': [],
        'HIGH_RED': [],
        'HIGH_BALANCED': [],
        'MEDIUM_GREEN': [],
        'MEDIUM_RED': [],
        'MEDIUM_BALANCED': [],
        'LOW_SIGNAL': [],
        'NEGATIVE': [],
        'OUTLIER_HIGH': [],
        'OUTLIER_LOW': [],
    }

    # Classify all hidden probes
    for probe in hidden_probes:
        grn = probe.get('grn_intensity', 0)
        red = probe.get('red_intensity', 0)
        total = probe.get('total_intensity', grn + red)
        addr = probe.get('address', 0)

        category = classify_probe_by_intensity(grn, red, total)

        ratio = grn / red if red > 0 else (float('inf') if grn > 0 else 0)

        intensity_categories[category].append({
            'address': addr,
            'grn': float(grn),
            'red': float(red),
            'total': float(total),
            'ratio': float(ratio) if ratio != float('inf') else 999999
        })

    # Calculate statistics for each category
    import numpy as np
    intensity_categories_with_stats = {}
    for cat, probes in intensity_categories.items():
        if probes:
            intensity_categories_with_stats[cat] = {
                'count': len(probes),
                'mean_green': float(np.mean([p['grn'] for p in probes])),
                'mean_red': float(np.mean([p['red'] for p in probes])),
                'mean_total': float(np.mean([p['total'] for p in probes])),
                'std_green': float(np.std([p['grn'] for p in probes])) if len(probes) > 1 else 0,
                'std_red': float(np.std([p['red'] for p in probes])) if len(probes) > 1 else 0,
                'probes': probes[:100]  # Limit to first 100 for JSON size
            }
        else:
            intensity_categories_with_stats[cat] = {
                'count': 0,
                'mean_green': 0, 'mean_red': 0, 'mean_total': 0,
                'std_green': 0, 'std_red': 0,
                'probes': []
            }

    # Add to data
    data['intensity_categories'] = intensity_categories_with_stats

    # Update qc_summary
    if 'qc_summary' not in data:
        data['qc_summary'] = {}

    data['qc_summary']['total_hidden_probes'] = len(hidden_probes)
    data['qc_summary']['intensity_categories_found'] = len([c for c in intensity_categories.values() if c])
    data['qc_summary']['unmatched_probes'] = len(hidden_probes) - data['qc_summary'].get('matched_controls', 0)

    # Print summary
    print("\n=== Intensity Classification Summary ===")
    for cat, stats in sorted(intensity_categories_with_stats.items(), key=lambda x: x[1]['count'], reverse=True):
        if stats['count'] > 0:
            pct = (stats['count'] / len(hidden_probes)) * 100
            print(f"  {cat}: {stats['count']:,} probes ({pct:.1f}%) - Mean G:{stats['mean_green']:.0f}, R:{stats['mean_red']:.0f}")

    # Save updated JSON
    with open(json_path, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"\nUpdated JSON saved to: {json_path}")
    print(f"Total probes classified: {len(hidden_probes):,}")

if __name__ == '__main__':
    main()
