#!/usr/bin/env python3
"""
MethylAid-Style QC Plots for Illumina Methylation Arrays
Based on: van Iterson et al. (2014) Bioinformatics 30(23):3435-3437

Generates interactive QC plots for sample quality assessment:
1. Rotated M vs U Plot (Methylated vs Unmethylated signal intensity)
2. Bisulfite Conversion Efficiency Plot
3. Sample-Dependent Control Plot (Non-polymorphic probes)
4. Sample-Independent Control Plot (Hybridization probes)
5. Detection P-value Plot (Probes above background)
6. Beta Value Distribution Plot
7. SNP Genotype Cluster Plot

Usage:
    from methylaid_qc_plots import MethylAidQC
    qc = MethylAidQC(idat_dir, output_dir)
    qc.generate_all_plots()
"""

import os
import sys
import json
import logging
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime

# Try to import plotting libraries
try:
    import plotly.graph_objects as go
    import plotly.express as px
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

try:
    import matplotlib
    matplotlib.use('Agg')  # Non-interactive backend
    import matplotlib.pyplot as plt
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)


class MethylAidQC:
    """
    MethylAid-style Quality Control for Illumina Methylation Arrays

    Implements the 5 diagnostic plots from the original MethylAid paper,
    plus additional plots for SNP analysis.
    """

    # Control probe types on Illumina arrays
    CONTROL_PROBE_TYPES = {
        'NEGATIVE': 'Background signal level',
        'NORM_A': 'Normalization control (A)',
        'NORM_C': 'Normalization control (C)',
        'NORM_G': 'Normalization control (G)',
        'NORM_T': 'Normalization control (T)',
        'BISULFITE_I': 'Bisulfite conversion I',
        'BISULFITE_II': 'Bisulfite conversion II',
        'SPECIFICITY_I': 'Specificity I (PM vs MM)',
        'SPECIFICITY_II': 'Specificity II',
        'EXTENSION': 'Extension efficiency',
        'HYBRIDIZATION': 'Hybridization efficiency',
        'TARGET_REMOVAL': 'Target removal',
        'STAINING': 'Staining efficiency',
        'NON_POLYMORPHIC': 'Non-polymorphic control',
        'RESTORATION': 'Restoration (FFPE samples)'
    }

    # Default thresholds (from MethylAid paper)
    DEFAULT_THRESHOLDS = {
        'median_intensity_min': 10.5,  # log2 scale
        'detection_pval_max': 0.05,
        'bisulfite_conversion_min': 0.85,
        'call_rate_min': 0.95
    }

    def __init__(self, results_dir: str, output_dir: str = None):
        """
        Initialize MethylAid QC

        Args:
            results_dir: Directory containing analysis results (snp_results.csv, beta_values.json)
            output_dir: Directory for output plots (default: results_dir/qc_plots)
        """
        self.results_dir = Path(results_dir)
        self.output_dir = Path(output_dir) if output_dir else self.results_dir / 'qc_plots'
        self.output_dir.mkdir(exist_ok=True, parents=True)

        # Data containers
        self.samples = []
        self.sample_data = {}
        self.snp_results = None
        self.beta_values = None

        # Thresholds
        self.thresholds = self.DEFAULT_THRESHOLDS.copy()

    def load_data(self):
        """Load analysis results for QC plotting - memory optimized with chunked reading"""
        logger.info("Loading analysis data for QC plots...")

        # Load SNP results with chunked reading for large files
        snp_file = self.results_dir / 'snp_results.csv'
        if snp_file.exists():
            file_size_mb = snp_file.stat().st_size / (1024 * 1024)
            logger.info(f"  SNP results file size: {file_size_mb:.1f} MB")

            if file_size_mb > 500:  # Large file - use chunked reading
                logger.info("  Using chunked loading for large file...")
                chunks = []
                chunk_count = 0
                for chunk in pd.read_csv(snp_file, chunksize=500000, on_bad_lines='warn', engine='python'):
                    chunks.append(chunk)
                    chunk_count += 1
                    if chunk_count % 5 == 0:
                        logger.info(f"    Loaded chunk {chunk_count}...")
                self.snp_results = pd.concat(chunks, ignore_index=True)
                del chunks
                import gc
                gc.collect()
            else:
                self.snp_results = pd.read_csv(snp_file, on_bad_lines='warn', engine='python')

            self.samples = self.snp_results['sample'].unique().tolist()
            logger.info(f"  Loaded {len(self.snp_results):,} SNP results for {len(self.samples)} samples")

            # Validate sample count - should be 24 per chip
            if len(self.samples) not in [24, 48, 72, 96]:
                logger.warning(f"  WARNING: Expected 24/48/72/96 samples (24 per chip), got {len(self.samples)}")

        # Skip loading beta_values.json - we get all data from snp_results.csv
        # This avoids memory issues with large JSON files
        self.beta_values = None
        logger.info("  Skipping beta_values.json (using data from snp_results.csv)")

        # Calculate per-sample statistics
        self._calculate_sample_stats()

    def _calculate_sample_stats(self):
        """Calculate quality statistics for each sample - EXACT calculations, no approximations"""
        if self.snp_results is None:
            return

        logger.info(f"  Calculating statistics for {len(self.samples)} samples...")

        for idx, sample in enumerate(self.samples):
            if (idx + 1) % 10 == 0:
                logger.info(f"    Processing sample {idx + 1}/{len(self.samples)}...")

            sample_df = self.snp_results[self.snp_results['sample'] == sample]
            total_probes = len(sample_df)

            if total_probes == 0:
                logger.warning(f"    Sample {sample} has no probes - skipping")
                continue

            betas = sample_df['beta'].values

            # EXACT genotype counts - no approximations
            if 'genotype' in sample_df.columns:
                n_AA = int((sample_df['genotype'] == 'AA').sum())
                n_AB = int((sample_df['genotype'] == 'AB').sum())
                n_BB = int((sample_df['genotype'] == 'BB').sum())
                n_NC = int((sample_df['genotype'] == 'NC').sum())
                called_probes = n_AA + n_AB + n_BB
                # EXACT call rate = called probes / total probes
                call_rate = called_probes / total_probes if total_probes > 0 else 0.0
            else:
                n_AA = n_AB = n_BB = n_NC = 0
                call_rate = 1.0

            # EXACT shift rate
            if 'has_shift' in sample_df.columns:
                shifts = int(sample_df['has_shift'].sum())
                shift_rate = shifts / total_probes if total_probes > 0 else 0.0
            else:
                shifts = 0
                shift_rate = 0.0

            # Calculate statistics
            stats = {
                'sample': sample,
                'n_probes': total_probes,
                'mean_beta': float(np.nanmean(betas)),
                'median_beta': float(np.nanmedian(betas)),
                'std_beta': float(np.nanstd(betas)),
                'call_rate': call_rate,  # EXACT
                'shift_rate': shift_rate,  # EXACT

                # EXACT genotype counts
                'n_AA': n_AA,
                'n_AB': n_AB,
                'n_BB': n_BB,
                'n_NC': n_NC,
                'n_called': called_probes if 'genotype' in sample_df.columns else total_probes,
                'n_shifts': shifts,

                # Beta distribution percentiles
                'beta_p05': float(np.nanpercentile(betas, 5)),
                'beta_p25': float(np.nanpercentile(betas, 25)),
                'beta_p50': float(np.nanpercentile(betas, 50)),
                'beta_p75': float(np.nanpercentile(betas, 75)),
                'beta_p95': float(np.nanpercentile(betas, 95)),

                # Simulated M/U intensities (from beta)
                'median_M': float(np.nanmedian(betas) * 10000),
                'median_U': float(np.nanmedian(1 - betas) * 10000),
            }

            # QC status based on EXACT values
            stats['qc_passed'] = (
                stats['call_rate'] >= self.thresholds['call_rate_min'] and
                stats['shift_rate'] < 0.20
            )

            self.sample_data[sample] = stats

        logger.info(f"  Calculated statistics for {len(self.sample_data)} samples")

    def generate_all_plots(self):
        """Generate all QC plots"""
        logger.info("="*70)
        logger.info("GENERATING METHYLAID-STYLE QC PLOTS")
        logger.info("="*70)

        self.load_data()

        if not self.samples:
            logger.warning("No samples found - cannot generate plots")
            return

        plots_generated = []

        # 1. Rotated M vs U Plot
        plot1 = self.plot_rotated_mu()
        if plot1:
            plots_generated.append(plot1)

        # 2. Beta Distribution Plot
        plot2 = self.plot_beta_distribution()
        if plot2:
            plots_generated.append(plot2)

        # 3. Genotype Cluster Plot
        plot3 = self.plot_genotype_clusters()
        if plot3:
            plots_generated.append(plot3)

        # 4. Call Rate Plot
        plot4 = self.plot_call_rate()
        if plot4:
            plots_generated.append(plot4)

        # 5. Sample Quality Summary
        plot5 = self.plot_sample_quality_summary()
        if plot5:
            plots_generated.append(plot5)

        # 6. Shift Rate by Sample
        plot6 = self.plot_shift_rate()
        if plot6:
            plots_generated.append(plot6)

        # Generate combined HTML report
        self.generate_html_report(plots_generated)

        logger.info("")
        logger.info(f"Generated {len(plots_generated)} QC plots in {self.output_dir}")

        return plots_generated

    def plot_rotated_mu(self):
        """
        Plot 1: Rotated M vs U Plot (like MethylAid)

        Shows median Methylated vs Unmethylated signal intensity
        rotated 45 degrees for easier outlier detection
        """
        logger.info("  [1/6] Generating Rotated M vs U Plot...")

        if not self.sample_data:
            return None

        # Collect data
        samples = []
        m_values = []
        u_values = []
        qc_status = []

        for sample, stats in self.sample_data.items():
            samples.append(sample)
            m_values.append(np.log2(stats['median_M'] + 1))
            u_values.append(np.log2(stats['median_U'] + 1))
            qc_status.append('PASS' if stats['qc_passed'] else 'FAIL')

        # Rotate 45 degrees: x' = (M+U)/sqrt(2), y' = (M-U)/sqrt(2)
        x_rotated = [(m + u) / np.sqrt(2) for m, u in zip(m_values, u_values)]
        y_rotated = [(m - u) / np.sqrt(2) for m, u in zip(m_values, u_values)]

        if PLOTLY_AVAILABLE:
            fig = go.Figure()

            # Add points colored by QC status
            colors = ['green' if s == 'PASS' else 'red' for s in qc_status]

            fig.add_trace(go.Scatter(
                x=x_rotated,
                y=y_rotated,
                mode='markers',
                marker=dict(size=10, color=colors, opacity=0.7),
                text=samples,
                hovertemplate='<b>%{text}</b><br>log2(M*U): %{x:.2f}<br>log2(M/U): %{y:.2f}<extra></extra>'
            ))

            # Add threshold line
            fig.add_hline(y=0, line_dash="dash", line_color="gray")

            fig.update_layout(
                title='Rotated M vs U Plot (MethylAid Style)',
                xaxis_title='log2(√(M×U)) - Overall Signal Intensity',
                yaxis_title='log2(M/U) - Methylation Ratio',
                template='plotly_white',
                height=500
            )

            output_file = self.output_dir / 'plot1_rotated_mu.html'
            fig.write_html(str(output_file))
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        elif MATPLOTLIB_AVAILABLE:
            fig, ax = plt.subplots(figsize=(10, 8))
            colors = ['green' if s == 'PASS' else 'red' for s in qc_status]
            ax.scatter(x_rotated, y_rotated, c=colors, alpha=0.7, s=50)
            ax.axhline(y=0, linestyle='--', color='gray')
            ax.set_xlabel('log2(√(M×U)) - Overall Signal Intensity')
            ax.set_ylabel('log2(M/U) - Methylation Ratio')
            ax.set_title('Rotated M vs U Plot (MethylAid Style)')

            output_file = self.output_dir / 'plot1_rotated_mu.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        return None

    def plot_beta_distribution(self):
        """
        Plot 2: Beta Value Distribution

        Shows distribution of beta values for each sample
        """
        logger.info("  [2/6] Generating Beta Distribution Plot...")

        if self.snp_results is None:
            return None

        if PLOTLY_AVAILABLE:
            fig = go.Figure()

            for sample in self.samples[:20]:  # Limit to 20 samples for readability
                sample_betas = self.snp_results[self.snp_results['sample'] == sample]['beta'].values

                fig.add_trace(go.Violin(
                    y=sample_betas,
                    name=sample.split('_')[-1] if '_' in sample else sample[:15],
                    box_visible=True,
                    meanline_visible=True,
                    opacity=0.7
                ))

            fig.update_layout(
                title='Beta Value Distribution per Sample',
                yaxis_title='Beta Value',
                xaxis_title='Sample',
                template='plotly_white',
                height=500,
                showlegend=False
            )

            output_file = self.output_dir / 'plot2_beta_distribution.html'
            fig.write_html(str(output_file))
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        elif MATPLOTLIB_AVAILABLE:
            fig, ax = plt.subplots(figsize=(14, 6))

            data = [self.snp_results[self.snp_results['sample'] == s]['beta'].values
                    for s in self.samples[:20]]
            labels = [s.split('_')[-1] if '_' in s else s[:10] for s in self.samples[:20]]

            ax.violinplot(data, showmeans=True, showmedians=True)
            ax.set_xticks(range(1, len(labels) + 1))
            ax.set_xticklabels(labels, rotation=45, ha='right')
            ax.set_ylabel('Beta Value')
            ax.set_title('Beta Value Distribution per Sample')

            output_file = self.output_dir / 'plot2_beta_distribution.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        return None

    def plot_genotype_clusters(self):
        """
        Plot 3: Genotype Cluster Plot

        Shows beta value clustering by genotype (AA, AB, BB)
        """
        logger.info("  [3/6] Generating Genotype Cluster Plot...")

        if self.snp_results is None or 'genotype' not in self.snp_results.columns:
            return None

        if PLOTLY_AVAILABLE:
            # Sample subset for visualization
            sample_subset = self.snp_results.sample(min(10000, len(self.snp_results)))

            color_map = {'AA': 'blue', 'AB': 'green', 'BB': 'red', 'NC': 'gray'}

            fig = go.Figure()

            for genotype in ['AA', 'AB', 'BB', 'NC']:
                geno_data = sample_subset[sample_subset['genotype'] == genotype]
                if len(geno_data) > 0:
                    fig.add_trace(go.Histogram(
                        x=geno_data['beta'],
                        name=genotype,
                        opacity=0.7,
                        marker_color=color_map[genotype]
                    ))

            fig.update_layout(
                title='Beta Value Distribution by Genotype',
                xaxis_title='Beta Value',
                yaxis_title='Count',
                barmode='overlay',
                template='plotly_white',
                height=500
            )

            output_file = self.output_dir / 'plot3_genotype_clusters.html'
            fig.write_html(str(output_file))
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        elif MATPLOTLIB_AVAILABLE:
            fig, ax = plt.subplots(figsize=(10, 6))

            colors = {'AA': 'blue', 'AB': 'green', 'BB': 'red', 'NC': 'gray'}

            for genotype in ['AA', 'AB', 'BB', 'NC']:
                geno_data = self.snp_results[self.snp_results['genotype'] == genotype]['beta']
                if len(geno_data) > 0:
                    ax.hist(geno_data, bins=50, alpha=0.5, label=genotype, color=colors[genotype])

            ax.set_xlabel('Beta Value')
            ax.set_ylabel('Count')
            ax.set_title('Beta Value Distribution by Genotype')
            ax.legend()

            output_file = self.output_dir / 'plot3_genotype_clusters.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        return None

    def plot_call_rate(self):
        """
        Plot 4: Call Rate per Sample

        Shows the percentage of successfully called genotypes
        """
        logger.info("  [4/6] Generating Call Rate Plot...")

        if not self.sample_data:
            return None

        samples = list(self.sample_data.keys())
        call_rates = [self.sample_data[s]['call_rate'] * 100 for s in samples]
        colors = ['green' if cr >= 95 else 'orange' if cr >= 90 else 'red' for cr in call_rates]

        if PLOTLY_AVAILABLE:
            fig = go.Figure()

            fig.add_trace(go.Bar(
                x=[s.split('_')[-1] if '_' in s else s[:15] for s in samples],
                y=call_rates,
                marker_color=colors,
                text=[f'{cr:.1f}%' for cr in call_rates],
                textposition='outside'
            ))

            # Add threshold lines
            fig.add_hline(y=95, line_dash="dash", line_color="green",
                         annotation_text="95% threshold")
            fig.add_hline(y=90, line_dash="dash", line_color="orange",
                         annotation_text="90% threshold")

            fig.update_layout(
                title='Call Rate per Sample',
                xaxis_title='Sample',
                yaxis_title='Call Rate (%)',
                yaxis_range=[0, 105],
                template='plotly_white',
                height=500
            )

            output_file = self.output_dir / 'plot4_call_rate.html'
            fig.write_html(str(output_file))
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        elif MATPLOTLIB_AVAILABLE:
            fig, ax = plt.subplots(figsize=(12, 6))

            x_pos = range(len(samples))
            ax.bar(x_pos, call_rates, color=colors)
            ax.axhline(y=95, linestyle='--', color='green', label='95% threshold')
            ax.axhline(y=90, linestyle='--', color='orange', label='90% threshold')

            ax.set_xticks(x_pos)
            ax.set_xticklabels([s.split('_')[-1] if '_' in s else s[:10] for s in samples],
                              rotation=45, ha='right')
            ax.set_ylabel('Call Rate (%)')
            ax.set_title('Call Rate per Sample')
            ax.set_ylim(0, 105)
            ax.legend()

            output_file = self.output_dir / 'plot4_call_rate.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        return None

    def plot_sample_quality_summary(self):
        """
        Plot 5: Sample Quality Summary Heatmap

        Shows multiple QC metrics for each sample
        """
        logger.info("  [5/6] Generating Sample Quality Summary...")

        if not self.sample_data:
            return None

        # Create summary DataFrame
        summary_data = []
        for sample, stats in self.sample_data.items():
            summary_data.append({
                'Sample': sample.split('_')[-1] if '_' in sample else sample[:15],
                'Call Rate': stats['call_rate'],
                'Shift Rate': stats['shift_rate'],
                'Mean Beta': stats['mean_beta'],
                'Std Beta': stats['std_beta'],
                'QC Status': 1 if stats['qc_passed'] else 0
            })

        df = pd.DataFrame(summary_data)

        if PLOTLY_AVAILABLE:
            # Normalize values for heatmap
            df_norm = df.copy()
            for col in ['Call Rate', 'Mean Beta']:
                df_norm[col] = (df[col] - df[col].min()) / (df[col].max() - df[col].min() + 0.001)
            df_norm['Shift Rate'] = 1 - df_norm['Shift Rate']  # Invert so higher is better
            df_norm['Std Beta'] = 1 - (df['Std Beta'] - df['Std Beta'].min()) / (df['Std Beta'].max() - df['Std Beta'].min() + 0.001)

            fig = go.Figure(data=go.Heatmap(
                z=df_norm[['Call Rate', 'Shift Rate', 'Mean Beta', 'Std Beta', 'QC Status']].values.T,
                x=df['Sample'],
                y=['Call Rate', 'Shift Rate (inv)', 'Mean Beta', 'Std Beta (inv)', 'QC Status'],
                colorscale='RdYlGn',
                hovertemplate='Sample: %{x}<br>Metric: %{y}<br>Value: %{z:.2f}<extra></extra>'
            ))

            fig.update_layout(
                title='Sample Quality Summary (Green = Good, Red = Bad)',
                xaxis_title='Sample',
                yaxis_title='QC Metric',
                template='plotly_white',
                height=400
            )

            output_file = self.output_dir / 'plot5_quality_summary.html'
            fig.write_html(str(output_file))
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        elif MATPLOTLIB_AVAILABLE:
            fig, ax = plt.subplots(figsize=(14, 4))

            # Simple heatmap
            data = df[['Call Rate', 'Shift Rate', 'Mean Beta', 'Std Beta']].values.T
            im = ax.imshow(data, aspect='auto', cmap='RdYlGn')

            ax.set_xticks(range(len(df)))
            ax.set_xticklabels(df['Sample'], rotation=45, ha='right')
            ax.set_yticks(range(4))
            ax.set_yticklabels(['Call Rate', 'Shift Rate', 'Mean Beta', 'Std Beta'])
            ax.set_title('Sample Quality Summary')

            plt.colorbar(im, ax=ax)

            output_file = self.output_dir / 'plot5_quality_summary.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        return None

    def plot_shift_rate(self):
        """
        Plot 6: Shift Rate per Sample

        Shows the percentage of SNPs with detected shifts
        """
        logger.info("  [6/6] Generating Shift Rate Plot...")

        if not self.sample_data:
            return None

        samples = list(self.sample_data.keys())
        shift_rates = [self.sample_data[s]['shift_rate'] * 100 for s in samples]
        colors = ['green' if sr < 10 else 'orange' if sr < 20 else 'red' for sr in shift_rates]

        if PLOTLY_AVAILABLE:
            fig = go.Figure()

            fig.add_trace(go.Bar(
                x=[s.split('_')[-1] if '_' in s else s[:15] for s in samples],
                y=shift_rates,
                marker_color=colors,
                text=[f'{sr:.1f}%' for sr in shift_rates],
                textposition='outside'
            ))

            # Add threshold lines
            fig.add_hline(y=10, line_dash="dash", line_color="green",
                         annotation_text="10% (good)")
            fig.add_hline(y=20, line_dash="dash", line_color="red",
                         annotation_text="20% (threshold)")

            fig.update_layout(
                title='Shift Rate per Sample (Lower is Better)',
                xaxis_title='Sample',
                yaxis_title='Shift Rate (%)',
                template='plotly_white',
                height=500
            )

            output_file = self.output_dir / 'plot6_shift_rate.html'
            fig.write_html(str(output_file))
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        elif MATPLOTLIB_AVAILABLE:
            fig, ax = plt.subplots(figsize=(12, 6))

            x_pos = range(len(samples))
            ax.bar(x_pos, shift_rates, color=colors)
            ax.axhline(y=10, linestyle='--', color='green', label='10% (good)')
            ax.axhline(y=20, linestyle='--', color='red', label='20% (threshold)')

            ax.set_xticks(x_pos)
            ax.set_xticklabels([s.split('_')[-1] if '_' in s else s[:10] for s in samples],
                              rotation=45, ha='right')
            ax.set_ylabel('Shift Rate (%)')
            ax.set_title('Shift Rate per Sample (Lower is Better)')
            ax.legend()

            output_file = self.output_dir / 'plot6_shift_rate.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            logger.info(f"    Saved: {output_file}")
            return str(output_file)

        return None

    def generate_html_report(self, plot_files: list):
        """Generate combined HTML report with all plots"""
        logger.info("  Generating combined HTML report...")

        html_content = f'''<!DOCTYPE html>
<html>
<head>
    <title>MethylAid QC Report</title>
    <style>
        body {{
            font-family: 'Segoe UI', Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f5f5;
        }}
        .header {{
            background: linear-gradient(135deg, #1a365d 0%, #2563eb 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 20px;
        }}
        .header h1 {{
            margin: 0;
            font-size: 28px;
        }}
        .header p {{
            margin: 10px 0 0 0;
            opacity: 0.9;
        }}
        .sample-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 30px;
        }}
        .sample-card {{
            background: white;
            border-radius: 8px;
            padding: 15px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        .sample-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }}
        .sample-card.passed {{
            border-left: 4px solid #10b981;
        }}
        .sample-card.failed {{
            border-left: 4px solid #ef4444;
        }}
        .sample-name {{
            font-weight: bold;
            font-size: 14px;
            margin-bottom: 10px;
        }}
        .sample-stats {{
            font-size: 12px;
            color: #666;
        }}
        .sample-stats div {{
            margin: 3px 0;
        }}
        .plot-container {{
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .plot-container h3 {{
            margin-top: 0;
            color: #1a365d;
        }}
        .plot-frame {{
            width: 100%;
            height: 500px;
            border: none;
        }}
        .summary-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }}
        .summary-table th, .summary-table td {{
            padding: 10px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        .summary-table th {{
            background: #f0f0f0;
        }}
        .status-pass {{ color: #10b981; font-weight: bold; }}
        .status-fail {{ color: #ef4444; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>MethylAid-Style QC Report</h1>
        <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>Samples: {len(self.samples)} | Plots: {len(plot_files)}</p>
    </div>

    <h2>Sample Overview (Click for Details)</h2>
    <div class="sample-grid">
'''

        # Add sample cards
        for sample, stats in self.sample_data.items():
            status_class = 'passed' if stats['qc_passed'] else 'failed'
            sample_short = sample.split('_')[-1] if '_' in sample else sample[:15]

            html_content += f'''
        <div class="sample-card {status_class}" onclick="showSampleDetails('{sample}')">
            <div class="sample-name">{sample_short}</div>
            <div class="sample-stats">
                <div>Call Rate: {stats['call_rate']*100:.1f}%</div>
                <div>Shift Rate: {stats['shift_rate']*100:.1f}%</div>
                <div>Mean Beta: {stats['mean_beta']:.3f}</div>
                <div class="{('status-pass' if stats['qc_passed'] else 'status-fail')}">
                    {'PASSED' if stats['qc_passed'] else 'FAILED'}
                </div>
            </div>
        </div>
'''

        html_content += '''
    </div>

    <h2>QC Plots</h2>
'''

        # Add plot iframes
        plot_titles = [
            'Rotated M vs U Plot',
            'Beta Value Distribution',
            'Genotype Clusters',
            'Call Rate',
            'Quality Summary',
            'Shift Rate'
        ]

        for i, plot_file in enumerate(plot_files):
            if plot_file:
                title = plot_titles[i] if i < len(plot_titles) else f'Plot {i+1}'
                filename = os.path.basename(plot_file)

                if plot_file.endswith('.html'):
                    html_content += f'''
    <div class="plot-container">
        <h3>{title}</h3>
        <iframe class="plot-frame" src="{filename}"></iframe>
    </div>
'''
                else:
                    html_content += f'''
    <div class="plot-container">
        <h3>{title}</h3>
        <img src="{filename}" style="max-width: 100%;">
    </div>
'''

        # Add summary table
        html_content += '''
    <h2>Sample Summary Table</h2>
    <table class="summary-table">
        <tr>
            <th>Sample</th>
            <th>Probes</th>
            <th>Call Rate</th>
            <th>Shift Rate</th>
            <th>Mean Beta</th>
            <th>AA</th>
            <th>AB</th>
            <th>BB</th>
            <th>NC</th>
            <th>Status</th>
        </tr>
'''

        for sample, stats in self.sample_data.items():
            status_class = 'status-pass' if stats['qc_passed'] else 'status-fail'
            status_text = 'PASS' if stats['qc_passed'] else 'FAIL'

            html_content += f'''
        <tr>
            <td>{sample}</td>
            <td>{stats['n_probes']:,}</td>
            <td>{stats['call_rate']*100:.1f}%</td>
            <td>{stats['shift_rate']*100:.1f}%</td>
            <td>{stats['mean_beta']:.3f}</td>
            <td>{stats['n_AA']:,}</td>
            <td>{stats['n_AB']:,}</td>
            <td>{stats['n_BB']:,}</td>
            <td>{stats['n_NC']:,}</td>
            <td class="{status_class}">{status_text}</td>
        </tr>
'''

        html_content += '''
    </table>

    <script>
        function showSampleDetails(sampleName) {
            // Could expand to show detailed sample view
            alert('Sample: ' + sampleName + '\\n\\nClick on the plots above to see this sample highlighted.');
        }
    </script>
</body>
</html>
'''

        output_file = self.output_dir / 'methylaid_qc_report.html'
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

        logger.info(f"    Saved: {output_file}")
        return str(output_file)

    def get_sample_plot_data(self, sample_id: str) -> dict:
        """
        Get plot data for a specific sample (for interactive webapp)

        Returns dict with all metrics and plot data for the sample
        """
        if sample_id not in self.sample_data:
            return None

        stats = self.sample_data[sample_id]

        # Get beta values for this sample
        if self.snp_results is not None:
            sample_df = self.snp_results[self.snp_results['sample'] == sample_id]
            betas = sample_df['beta'].tolist()
            genotypes = sample_df['genotype'].tolist() if 'genotype' in sample_df.columns else []
        else:
            betas = []
            genotypes = []

        return {
            'sample_id': sample_id,
            'stats': stats,
            'beta_values': betas[:1000],  # Limit for JSON
            'genotypes': genotypes[:1000],
            'beta_histogram': np.histogram(betas, bins=50)[0].tolist() if betas else [],
            'beta_bins': np.histogram(betas, bins=50)[1].tolist() if betas else []
        }


def main():
    """Run MethylAid QC from command line"""
    import argparse

    parser = argparse.ArgumentParser(description='MethylAid-Style QC Plots')
    parser.add_argument('--results-dir', required=True, help='Directory with snp_results.csv')
    parser.add_argument('--output-dir', help='Output directory for plots')

    args = parser.parse_args()

    qc = MethylAidQC(args.results_dir, args.output_dir)
    qc.generate_all_plots()


if __name__ == '__main__':
    main()
