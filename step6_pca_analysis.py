#!/usr/bin/env python3
"""
STEP 6: PCA (Principal Component Analysis) for Sample Quality Control
=============================================================================

PCA Analysis nach Illumina GenomeStudio Methodik:
- Identifiziert Ausreisser-Samples basierend auf genetischem Profil
- Erkennt Batch-Effekte zwischen Chips
- Visualisiert Sample-Clustering

Basierend auf:
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6171493/
- Illumina GenomeStudio Best Practices
=============================================================================
"""
import logging
import sys
import json
import gc
from pathlib import Path
import numpy as np
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP6-PCA] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class PCAAnalyzer:
    """PCA Analysis for SNP genotype data"""

    def __init__(self, results_file, output_dir):
        self.results_file = Path(results_file)
        self.output_dir = Path(output_dir)

    def run(self):
        """Run PCA analysis on SNP data"""
        try:
            logger.info("="*70)
            logger.info("PCA ANALYSIS - SAMPLE QUALITY CONTROL")
            logger.info("="*70)
            logger.info(f"Input:  {self.results_file}")
            logger.info(f"Output: {self.output_dir}")
            logger.info("")

            self.output_dir.mkdir(exist_ok=True, parents=True)

            # Load data in chunks
            logger.info("[1/4] Loading SNP data...")

            # Read sample-wise data
            chunk_size = 100000
            samples = set()
            probes = set()

            # First pass: get unique samples and probes
            for chunk in pd.read_csv(self.results_file, chunksize=chunk_size,
                                     usecols=['sample', 'probe_id', 'beta'],
                                     on_bad_lines='warn', engine='python'):
                samples.update(chunk['sample'].unique())
                probes.update(chunk['probe_id'].unique())
                del chunk
                gc.collect()

            samples = sorted(list(samples))
            probes = sorted(list(probes))

            n_samples = len(samples)
            n_probes = len(probes)

            logger.info(f"  Found {n_samples} samples and {n_probes:,} probes")

            if n_samples < 3:
                logger.warning("  Not enough samples for PCA (need >= 3)")
                self._save_empty_results("Not enough samples for PCA")
                return True

            # For PCA, we need a sample x probe matrix
            # Use top 10000 probes with highest variance for efficiency
            logger.info("[2/4] Building sample-probe matrix...")

            # Subsample probes for efficiency
            max_probes = min(10000, n_probes)
            sample_probes = np.random.choice(probes, max_probes, replace=False) if n_probes > max_probes else probes
            sample_probes_set = set(sample_probes)

            # Initialize matrix
            sample_idx = {s: i for i, s in enumerate(samples)}
            probe_idx = {p: i for i, p in enumerate(sample_probes)}

            beta_matrix = np.full((n_samples, len(sample_probes)), np.nan)

            # Second pass: fill matrix
            for chunk in pd.read_csv(self.results_file, chunksize=chunk_size,
                                     usecols=['sample', 'probe_id', 'beta'],
                                     on_bad_lines='warn', engine='python'):
                for _, row in chunk.iterrows():
                    if row['probe_id'] in sample_probes_set:
                        s_idx = sample_idx.get(row['sample'])
                        p_idx = probe_idx.get(row['probe_id'])
                        if s_idx is not None and p_idx is not None:
                            beta_matrix[s_idx, p_idx] = row['beta']
                del chunk
                gc.collect()

            logger.info(f"  Matrix shape: {beta_matrix.shape}")

            # Handle missing values
            logger.info("[3/4] Running PCA...")

            # Replace NaN with column mean
            col_means = np.nanmean(beta_matrix, axis=0)
            for i in range(beta_matrix.shape[1]):
                mask = np.isnan(beta_matrix[:, i])
                beta_matrix[mask, i] = col_means[i] if not np.isnan(col_means[i]) else 0.5

            # Standardize
            from sklearn.preprocessing import StandardScaler
            from sklearn.decomposition import PCA

            scaler = StandardScaler()
            beta_scaled = scaler.fit_transform(beta_matrix)

            # Run PCA
            n_components = min(10, n_samples - 1, beta_matrix.shape[1])
            pca = PCA(n_components=n_components)
            pca_result = pca.fit_transform(beta_scaled)

            explained_var = pca.explained_variance_ratio_

            logger.info(f"  PC1 explains {explained_var[0]*100:.1f}% of variance")
            logger.info(f"  PC2 explains {explained_var[1]*100:.1f}% of variance")
            logger.info(f"  Top 5 PCs explain {sum(explained_var[:5])*100:.1f}% of variance")

            # Detect outliers (samples > 3 SD from mean on PC1 or PC2)
            logger.info("[4/4] Detecting outliers...")

            pc1 = pca_result[:, 0]
            pc2 = pca_result[:, 1]

            pc1_zscore = (pc1 - np.mean(pc1)) / np.std(pc1)
            pc2_zscore = (pc2 - np.mean(pc2)) / np.std(pc2)

            outliers = []
            for i, sample in enumerate(samples):
                is_outlier = abs(pc1_zscore[i]) > 3 or abs(pc2_zscore[i]) > 3
                if is_outlier:
                    outliers.append({
                        'sample': sample,
                        'PC1': float(pc1[i]),
                        'PC2': float(pc2[i]),
                        'PC1_zscore': float(pc1_zscore[i]),
                        'PC2_zscore': float(pc2_zscore[i]),
                        'reason': 'PC1 outlier' if abs(pc1_zscore[i]) > 3 else 'PC2 outlier'
                    })

            logger.info(f"  Found {len(outliers)} outlier samples")

            # Detect batch effects (clustering by chip)
            chip_ids = {}
            for sample in samples:
                # Extract chip ID from sample name (format: CHIPID_R##C##)
                parts = sample.split('_')
                if len(parts) >= 1:
                    chip_id = parts[0]
                    if chip_id not in chip_ids:
                        chip_ids[chip_id] = []
                    chip_ids[chip_id].append(sample)

            batch_effects = []
            if len(chip_ids) > 1:
                # Check if chips cluster separately
                for chip_id, chip_samples in chip_ids.items():
                    chip_indices = [sample_idx[s] for s in chip_samples if s in sample_idx]
                    if chip_indices:
                        chip_pc1_mean = np.mean(pc1[chip_indices])
                        chip_pc2_mean = np.mean(pc2[chip_indices])
                        batch_effects.append({
                            'chip_id': chip_id,
                            'n_samples': len(chip_samples),
                            'PC1_mean': float(chip_pc1_mean),
                            'PC2_mean': float(chip_pc2_mean)
                        })

            # Save results
            results = {
                'n_samples': n_samples,
                'n_probes_used': len(sample_probes),
                'n_components': n_components,
                'explained_variance': [float(v) for v in explained_var],
                'total_variance_explained': float(sum(explained_var)),
                'outliers': outliers,
                'n_outliers': len(outliers),
                'batch_effects': batch_effects,
                'samples': []
            }

            for i, sample in enumerate(samples):
                results['samples'].append({
                    'sample': sample,
                    'PC1': float(pc1[i]),
                    'PC2': float(pc2[i]),
                    'PC3': float(pca_result[i, 2]) if n_components > 2 else 0,
                    'is_outlier': sample in [o['sample'] for o in outliers]
                })

            # Save JSON
            with open(self.output_dir / 'pca_analysis.json', 'w') as f:
                json.dump(results, f, indent=2)

            # Save CSV for plotting
            pca_df = pd.DataFrame({
                'sample': samples,
                'PC1': pc1,
                'PC2': pc2,
                'PC3': pca_result[:, 2] if n_components > 2 else 0,
                'is_outlier': [sample in [o['sample'] for o in outliers] for sample in samples]
            })
            pca_df.to_csv(self.output_dir / 'pca_coordinates.csv', index=False)

            # Save text report
            with open(self.output_dir / 'pca_report.txt', 'w') as f:
                f.write("="*70 + "\n")
                f.write("PCA ANALYSIS REPORT\n")
                f.write("="*70 + "\n\n")

                f.write("SUMMARY\n")
                f.write("-"*70 + "\n")
                f.write(f"Samples analyzed:     {n_samples}\n")
                f.write(f"Probes used:          {len(sample_probes):,}\n")
                f.write(f"Components computed:  {n_components}\n")
                f.write(f"Outliers detected:    {len(outliers)}\n\n")

                f.write("VARIANCE EXPLAINED\n")
                f.write("-"*70 + "\n")
                for i, var in enumerate(explained_var[:5]):
                    f.write(f"  PC{i+1}: {var*100:5.1f}%\n")
                f.write(f"\n  Total (top 5): {sum(explained_var[:5])*100:.1f}%\n\n")

                if outliers:
                    f.write("OUTLIER SAMPLES\n")
                    f.write("-"*70 + "\n")
                    for o in outliers:
                        f.write(f"  {o['sample']}: {o['reason']} (Z={o['PC1_zscore']:.2f}/{o['PC2_zscore']:.2f})\n")
                    f.write("\n")

                if batch_effects:
                    f.write("BATCH EFFECTS (by Chip)\n")
                    f.write("-"*70 + "\n")
                    for b in batch_effects:
                        f.write(f"  {b['chip_id']}: {b['n_samples']} samples, PC1 mean={b['PC1_mean']:.2f}, PC2 mean={b['PC2_mean']:.2f}\n")

            logger.info("")
            logger.info("="*70)
            logger.info("PCA ANALYSIS COMPLETE")
            logger.info("="*70)
            logger.info(f"  Variance explained (PC1+PC2): {(explained_var[0]+explained_var[1])*100:.1f}%")
            logger.info(f"  Outliers detected: {len(outliers)}")
            logger.info(f"  Output: {self.output_dir / 'pca_analysis.json'}")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"PCA analysis failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            self._save_empty_results(str(e))
            return False

    def _save_empty_results(self, reason):
        """Save empty results with error message"""
        results = {
            'error': reason,
            'n_samples': 0,
            'n_probes_used': 0,
            'outliers': [],
            'samples': []
        }
        self.output_dir.mkdir(exist_ok=True, parents=True)
        with open(self.output_dir / 'pca_analysis.json', 'w') as f:
            json.dump(results, f, indent=2)


def main():
    import argparse

    parser = argparse.ArgumentParser(description='PCA Analysis for SNP QC')
    parser.add_argument('--results', required=True, help='SNP results CSV from Step 3')
    parser.add_argument('--output-dir', required=True, help='Output directory')

    args = parser.parse_args()

    analyzer = PCAAnalyzer(
        results_file=args.results,
        output_dir=args.output_dir
    )

    success = analyzer.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
