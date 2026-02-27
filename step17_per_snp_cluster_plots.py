#!/usr/bin/env python3
"""
Step 17: Per-SNP Cluster Plots (GenomeStudio-Style)
=============================================================================

Creates INTERACTIVE Per-SNP cluster plots EXACTLY like Illumina GenomeStudio.

DIFFERENCE TO STEP 10 (Aggregated):
- Step 10: All SNPs combined in one plot (overview)
- Step 17: ONE SNP per plot, all samples as dots (detail view)

GenomeStudio View:
- Select a SNP from dropdown/list
- See all 24 samples as individual dots
- Assess cluster quality for THAT specific SNP
- Identify shifted heterozygotes, poor clustering

VISUALISIERUNG:
- X-Achse: NORM THETA (0-1) - Allele frequency
- Y-Achse: NORM R (0-3) - Signal intensity
- Each DOT = ONE SAMPLE for the selected SNP
- Colors: AA (Red), AB (Purple), BB (Blue), NC (Black)

=============================================================================
"""
import logging
import sys
import json
import gc
from pathlib import Path
import numpy as np
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP17-PER-SNP] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# GenomeStudio Color Scheme
COLORS = {
    'AA': '#E31A1C',      # Red
    'AB': '#9B59B6',      # Purple
    'BB': '#3498DB',      # Blue
    'NC': '#2C3E50',      # Dark gray
}


class PerSNPClusterPlotGenerator:
    """
    Generates GenomeStudio-style per-SNP cluster plots.

    For each SNP: Shows all samples as individual dots.
    This is the standard GenomeStudio view for assessing cluster quality.
    """

    def __init__(self, results_file, output_dir, max_snps=1000):
        self.results_file = Path(results_file)
        self.output_dir = Path(output_dir)
        self.max_snps = max_snps  # Limit for performance

    def run(self):
        """Generate per-SNP cluster plots dashboard."""
        try:
            logger.info("="*70)
            logger.info("PER-SNP CLUSTER PLOTS (GenomeStudio-Style)")
            logger.info("="*70)
            logger.info(f"Input:  {self.results_file}")
            logger.info(f"Output: {self.output_dir}")
            logger.info("")
            logger.info("Creating per-SNP view: Each plot shows ALL SAMPLES for ONE SNP")
            logger.info("")

            self.output_dir.mkdir(exist_ok=True, parents=True)

            import pandas as pd

            # Load data
            logger.info("[1/5] Loading SNP data...")

            # Check if file exists and is not empty
            if not self.results_file.exists():
                logger.warning(f"Results file not found: {self.results_file}")
                logger.warning("Step 17 requires SNP results from Step 3 (snp_results.csv)")
                logger.warning("Skipping per-SNP cluster plots - continuing with next pipeline step")
                return

            file_size = self.results_file.stat().st_size
            if file_size == 0:
                logger.warning(f"Results file is empty: {self.results_file}")
                logger.warning("SNP results were not generated properly in earlier steps")
                logger.warning("Please check the logs from Step 3 (SNP Analysis)")
                logger.warning("Skipping per-SNP cluster plots - continuing with next pipeline step")
                return

            logger.info(f"  File size: {file_size:,} bytes")

            try:
                df = pd.read_csv(self.results_file, on_bad_lines='warn', engine='python')
            except pd.errors.EmptyDataError:
                logger.warning(f"Results file has no data: {self.results_file}")
                logger.warning("The CSV file exists but contains no columns or data")
                logger.warning("This usually means Step 3 (SNP Analysis) failed to generate results")
                logger.warning("Please check:")
                logger.warning("  1. IDAT files are present and valid")
                logger.warning("  2. Manifest file matches the array type")
                logger.warning("  3. Beta values were extracted successfully in Step 2")
                logger.warning("Skipping per-SNP cluster plots - continuing with next pipeline step")
                return

            logger.info(f"  Loaded {len(df):,} rows")
            logger.info(f"  Columns: {list(df.columns)}")

            # Ensure required columns
            if 'theta' not in df.columns and 'beta' in df.columns:
                df['theta'] = df['beta']

            if 'R' not in df.columns:
                logger.warning("  No R values - generating estimated values")
                df['R'] = self._estimate_R_values(df)

            # Get unique SNPs and samples
            snps = df['probe_id'].unique()
            samples = df['sample'].unique()

            logger.info(f"  Found {len(snps):,} unique SNPs")
            logger.info(f"  Found {len(samples)} samples")

            # Calculate per-SNP statistics
            logger.info("[2/5] Calculating per-SNP cluster statistics...")
            snp_stats = self._calculate_snp_statistics(df)

            # Identify problematic SNPs
            logger.info("[3/5] Identifying problematic SNPs...")
            problematic_snps = self._identify_problematic_snps(snp_stats)
            logger.info(f"  Found {len(problematic_snps)} problematic SNPs")

            # Select SNPs to display (prioritize problematic ones)
            logger.info("[4/5] Selecting SNPs for visualization...")
            selected_snps = self._select_snps_for_display(snp_stats, problematic_snps)
            logger.info(f"  Selected {len(selected_snps)} SNPs for display")

            # Generate interactive dashboard
            logger.info("[5/5] Generating interactive dashboard...")
            dashboard_path = self._generate_dashboard(df, snp_stats, selected_snps, samples)

            # Save statistics
            stats_output = {
                'total_snps': len(snps),
                'total_samples': len(samples),
                'problematic_snps_count': len(problematic_snps),
                'snp_stats': {k: v for k, v in list(snp_stats.items())[:100]}  # Sample
            }

            with open(self.output_dir / 'per_snp_stats.json', 'w') as f:
                json.dump(stats_output, f, indent=2, default=str)

            logger.info("")
            logger.info("="*70)
            logger.info("PER-SNP CLUSTER PLOTS COMPLETE")
            logger.info("="*70)
            logger.info(f"  Dashboard: {dashboard_path}")
            logger.info(f"  Statistics: {self.output_dir / 'per_snp_stats.json'}")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"Per-SNP cluster plot generation failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def _estimate_R_values(self, df):
        """Estimate R values when not available."""
        R_values = np.ones(len(df)) * 1.0

        for genotype, base_r in [('AA', 1.1), ('AB', 1.0), ('BB', 1.1), ('NC', 0.5)]:
            mask = df['genotype'] == genotype
            if mask.sum() > 0:
                R_values[mask] = base_r + np.random.normal(0, 0.15, mask.sum())

        return np.clip(R_values, 0.2, 2.5)

    def _calculate_snp_statistics(self, df):
        """Calculate cluster statistics for each SNP."""
        snp_stats = {}

        grouped = df.groupby('probe_id')
        total_snps = len(grouped)

        for i, (snp_id, group) in enumerate(grouped):
            if i % 10000 == 0:
                logger.info(f"    Processing SNP {i+1:,}/{total_snps:,}...")

            stats = {
                'n_samples': len(group),
                'genotype_counts': {},
                'cluster_means': {},
                'cluster_stds': {},
                'call_rate': 0,
                'cluster_sep': 0,
                'issues': []
            }

            # Count genotypes
            for gt in ['AA', 'AB', 'BB', 'NC']:
                count = (group['genotype'] == gt).sum()
                stats['genotype_counts'][gt] = int(count)

                if count > 0:
                    subset = group[group['genotype'] == gt]
                    stats['cluster_means'][gt] = {
                        'theta': float(subset['theta'].mean()),
                        'R': float(subset['R'].mean())
                    }
                    if count > 1:
                        stats['cluster_stds'][gt] = {
                            'theta': float(subset['theta'].std()),
                            'R': float(subset['R'].std())
                        }

            # Calculate call rate
            called = stats['genotype_counts'].get('AA', 0) + \
                     stats['genotype_counts'].get('AB', 0) + \
                     stats['genotype_counts'].get('BB', 0)
            stats['call_rate'] = called / len(group) * 100 if len(group) > 0 else 0

            # Calculate cluster separation
            stats['cluster_sep'] = self._calculate_cluster_separation(stats)

            # Identify issues
            stats['issues'] = self._identify_snp_issues(stats)

            snp_stats[snp_id] = stats

        return snp_stats

    def _calculate_cluster_separation(self, stats):
        """Calculate GenTrain-style cluster separation score."""
        means = stats.get('cluster_means', {})

        if 'AA' in means and 'BB' in means:
            aa_theta = means['AA']['theta']
            bb_theta = means['BB']['theta']
            separation = abs(bb_theta - aa_theta)
            return round(separation, 3)

        return 0

    def _identify_snp_issues(self, stats):
        """Identify quality issues for a SNP."""
        issues = []

        # Low call rate
        if stats['call_rate'] < 95:
            issues.append('LOW_CALL_RATE')

        # Poor cluster separation
        if stats['cluster_sep'] < 0.5:
            issues.append('POOR_SEPARATION')

        # Shifted heterozygotes
        if 'AB' in stats.get('cluster_means', {}):
            ab_theta = stats['cluster_means']['AB']['theta']
            if ab_theta < 0.35 or ab_theta > 0.65:
                issues.append('SHIFTED_HET')

        # Monomorphic (only one genotype called)
        called_genotypes = [gt for gt in ['AA', 'AB', 'BB']
                          if stats['genotype_counts'].get(gt, 0) > 0]
        if len(called_genotypes) == 1:
            issues.append('MONOMORPHIC')

        # High NC rate
        nc_rate = stats['genotype_counts'].get('NC', 0) / stats['n_samples'] * 100
        if nc_rate > 10:
            issues.append('HIGH_NC')

        return issues

    def _identify_problematic_snps(self, snp_stats):
        """Get list of problematic SNPs sorted by severity."""
        problematic = []

        for snp_id, stats in snp_stats.items():
            if stats['issues']:
                severity = len(stats['issues'])
                if 'SHIFTED_HET' in stats['issues']:
                    severity += 2  # Prioritize shifted heterozygotes
                if 'LOW_CALL_RATE' in stats['issues']:
                    severity += 1

                problematic.append({
                    'snp_id': snp_id,
                    'issues': stats['issues'],
                    'severity': severity,
                    'call_rate': stats['call_rate'],
                    'cluster_sep': stats['cluster_sep']
                })

        # Sort by severity
        problematic.sort(key=lambda x: x['severity'], reverse=True)

        return problematic

    def _select_snps_for_display(self, snp_stats, problematic_snps):
        """Select SNPs to include in the interactive dashboard."""
        selected = []

        # Add top problematic SNPs (up to 200)
        for p in problematic_snps[:200]:
            selected.append(p['snp_id'])

        # Add some random good SNPs for comparison (up to 100)
        good_snps = [snp_id for snp_id, stats in snp_stats.items()
                     if not stats['issues'] and stats['call_rate'] >= 99]

        import random
        random.seed(42)
        good_sample = random.sample(good_snps, min(100, len(good_snps)))
        selected.extend(good_sample)

        # Limit total
        return selected[:self.max_snps]

    def _generate_dashboard(self, df, snp_stats, selected_snps, samples):
        """Generate interactive HTML dashboard with per-SNP plots."""

        # Prepare data for JavaScript
        snp_data = {}
        for snp_id in selected_snps:
            snp_df = df[df['probe_id'] == snp_id]

            snp_data[snp_id] = {
                'samples': snp_df['sample'].tolist(),
                'theta': snp_df['theta'].tolist(),
                'R': snp_df['R'].tolist(),
                'genotype': snp_df['genotype'].tolist(),
                'stats': snp_stats.get(snp_id, {})
            }

        # Convert stats for JSON (handle numpy types)
        for snp_id in snp_data:
            stats = snp_data[snp_id]['stats']
            for key in ['genotype_counts', 'cluster_means', 'cluster_stds']:
                if key in stats:
                    for gt in stats[key]:
                        if isinstance(stats[key][gt], dict):
                            for k, v in stats[key][gt].items():
                                if hasattr(v, 'item'):
                                    stats[key][gt][k] = v.item()

        # Create SNP list with categories
        snp_list_html = ""
        problematic_ids = set(s['snp_id'] for s in self._identify_problematic_snps(snp_stats)[:200])

        for snp_id in selected_snps:
            stats = snp_stats.get(snp_id, {})
            issues = stats.get('issues', [])
            issue_class = 'problematic' if issues else 'good'
            issue_icons = ''
            if 'SHIFTED_HET' in issues:
                issue_icons += '<span class="issue-icon" title="Shifted Heterozygotes">&#8644;</span>'
            if 'LOW_CALL_RATE' in issues:
                issue_icons += '<span class="issue-icon" title="Low Call Rate">&#9888;</span>'
            if 'POOR_SEPARATION' in issues:
                issue_icons += '<span class="issue-icon" title="Poor Separation">&#9679;</span>'

            snp_list_html += f'''
            <div class="snp-item {issue_class}" onclick="selectSNP('{snp_id}')">
                <span class="snp-name">{snp_id}</span>
                <span class="snp-issues">{issue_icons}</span>
                <span class="snp-callrate">{stats.get('call_rate', 0):.0f}%</span>
            </div>
            '''

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Per-SNP Cluster Plots - GenomeStudio Style</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #eee;
            min-height: 100vh;
        }}
        .container {{
            display: grid;
            grid-template-columns: 300px 1fr;
            height: 100vh;
        }}

        /* Left sidebar - SNP list */
        .snp-sidebar {{
            background: rgba(0,0,0,0.3);
            border-right: 1px solid rgba(255,255,255,0.1);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }}
        .sidebar-header {{
            padding: 20px;
            background: rgba(0,212,255,0.1);
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        .sidebar-header h2 {{
            color: #00d4ff;
            font-size: 1.2em;
            margin-bottom: 10px;
        }}
        .search-box {{
            width: 100%;
            padding: 10px;
            border: 1px solid rgba(255,255,255,0.2);
            border-radius: 5px;
            background: rgba(0,0,0,0.3);
            color: #fff;
            font-size: 14px;
        }}
        .search-box::placeholder {{ color: #888; }}

        .filter-buttons {{
            display: flex;
            gap: 5px;
            margin-top: 10px;
        }}
        .filter-btn {{
            flex: 1;
            padding: 8px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 12px;
            transition: all 0.2s;
        }}
        .filter-btn.all {{ background: #3498db; color: white; }}
        .filter-btn.problematic {{ background: #e74c3c; color: white; }}
        .filter-btn.good {{ background: #2ecc71; color: white; }}
        .filter-btn:hover {{ opacity: 0.8; }}
        .filter-btn.active {{ box-shadow: 0 0 10px currentColor; }}

        .snp-list {{
            flex: 1;
            overflow-y: auto;
            padding: 10px;
        }}
        .snp-item {{
            display: flex;
            align-items: center;
            padding: 10px;
            margin-bottom: 5px;
            background: rgba(255,255,255,0.05);
            border-radius: 5px;
            cursor: pointer;
            transition: all 0.2s;
            border-left: 3px solid transparent;
        }}
        .snp-item:hover {{
            background: rgba(255,255,255,0.1);
        }}
        .snp-item.selected {{
            background: rgba(0,212,255,0.2);
            border-left-color: #00d4ff;
        }}
        .snp-item.problematic {{
            border-left-color: #e74c3c;
        }}
        .snp-item.good {{
            border-left-color: #2ecc71;
        }}
        .snp-name {{
            flex: 1;
            font-size: 13px;
            font-family: monospace;
        }}
        .snp-issues {{
            margin: 0 10px;
        }}
        .issue-icon {{
            color: #e74c3c;
            margin-right: 3px;
        }}
        .snp-callrate {{
            font-size: 12px;
            color: #888;
        }}

        /* Main content - Plot */
        .main-content {{
            display: flex;
            flex-direction: column;
            padding: 20px;
            overflow: hidden;
        }}
        .plot-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }}
        .plot-header h1 {{
            color: #00d4ff;
            font-size: 1.5em;
        }}
        .current-snp {{
            font-size: 1.2em;
            color: #ffd700;
            font-family: monospace;
        }}

        .plot-container {{
            flex: 1;
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 15px;
            min-height: 0;
        }}
        #plotDiv {{
            width: 100%;
            height: 100%;
        }}

        /* Stats panel */
        .stats-panel {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }}
        .stat-card {{
            background: rgba(255,255,255,0.05);
            border-radius: 10px;
            padding: 15px;
            text-align: center;
        }}
        .stat-value {{
            font-size: 1.8em;
            font-weight: bold;
            margin-bottom: 5px;
        }}
        .stat-label {{
            font-size: 0.85em;
            color: #888;
        }}
        .stat-aa {{ color: #E31A1C; }}
        .stat-ab {{ color: #9B59B6; }}
        .stat-bb {{ color: #3498DB; }}
        .stat-nc {{ color: #7f8c8d; }}
        .stat-good {{ color: #2ecc71; }}
        .stat-warn {{ color: #f39c12; }}
        .stat-bad {{ color: #e74c3c; }}

        /* Legend */
        .legend {{
            display: flex;
            justify-content: center;
            gap: 30px;
            margin-top: 15px;
            padding: 10px;
            background: rgba(0,0,0,0.2);
            border-radius: 10px;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .legend-color {{
            width: 16px;
            height: 16px;
            border-radius: 50%;
        }}

        /* Info box */
        .info-box {{
            background: rgba(0,212,255,0.1);
            border-left: 4px solid #00d4ff;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 0 10px 10px 0;
            font-size: 0.9em;
        }}

        .hidden {{ display: none !important; }}
    </style>
</head>
<body>
    <div class="container">
        <!-- Left sidebar - SNP list -->
        <div class="snp-sidebar">
            <div class="sidebar-header">
                <h2>SNP Auswahl</h2>
                <input type="text" class="search-box" id="snpSearch"
                       placeholder="SNP suchen (z.B. rs12345)..."
                       oninput="filterSNPs()">
                <div class="filter-buttons">
                    <button class="filter-btn all active" onclick="setFilter('all')">Alle</button>
                    <button class="filter-btn problematic" onclick="setFilter('problematic')">Probleme</button>
                    <button class="filter-btn good" onclick="setFilter('good')">OK</button>
                </div>
            </div>
            <div class="snp-list" id="snpList">
                {snp_list_html}
            </div>
        </div>

        <!-- Main content - Plot -->
        <div class="main-content">
            <div class="info-box">
                <strong>GenomeStudio Per-SNP View:</strong>
                Jeder Punkt = ein Sample. Wählen Sie links einen SNP aus, um die Cluster-Verteilung zu sehen.
                Problematische SNPs (verschobene Cluster, niedrige Call-Rate) sind rot markiert.
            </div>

            <div class="plot-header">
                <h1>Per-SNP Cluster Plot</h1>
                <span class="current-snp" id="currentSNP">Kein SNP ausgewählt</span>
            </div>

            <div class="plot-container">
                <div id="plotDiv"></div>
            </div>

            <div class="stats-panel" id="statsPanel">
                <div class="stat-card">
                    <div class="stat-value stat-aa" id="statAA">-</div>
                    <div class="stat-label">AA Samples</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value stat-ab" id="statAB">-</div>
                    <div class="stat-label">AB Samples</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value stat-bb" id="statBB">-</div>
                    <div class="stat-label">BB Samples</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value stat-nc" id="statNC">-</div>
                    <div class="stat-label">No Call</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" id="statCallRate">-</div>
                    <div class="stat-label">Call Rate</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" id="statClusterSep">-</div>
                    <div class="stat-label">Cluster Sep</div>
                </div>
            </div>

            <div class="legend">
                <div class="legend-item">
                    <div class="legend-color" style="background: #E31A1C;"></div>
                    <span>AA (Homozygot)</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background: #9B59B6;"></div>
                    <span>AB (Heterozygot)</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background: #3498DB;"></div>
                    <span>BB (Homozygot)</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background: #2C3E50;"></div>
                    <span>NC (No Call)</span>
                </div>
            </div>
        </div>
    </div>

    <script>
        // SNP data from Python
        const snpData = {json.dumps(snp_data, default=str)};

        const COLORS = {{
            'AA': '#E31A1C',
            'AB': '#9B59B6',
            'BB': '#3498DB',
            'NC': '#2C3E50'
        }};

        let currentFilter = 'all';
        let selectedSNP = null;

        function selectSNP(snpId) {{
            // Update selection
            document.querySelectorAll('.snp-item').forEach(el => el.classList.remove('selected'));
            event.currentTarget.classList.add('selected');

            selectedSNP = snpId;
            document.getElementById('currentSNP').textContent = snpId;

            // Get data for this SNP
            const data = snpData[snpId];
            if (!data) return;

            // Update stats
            const stats = data.stats || {{}};
            const counts = stats.genotype_counts || {{}};

            document.getElementById('statAA').textContent = counts.AA || 0;
            document.getElementById('statAB').textContent = counts.AB || 0;
            document.getElementById('statBB').textContent = counts.BB || 0;
            document.getElementById('statNC').textContent = counts.NC || 0;

            const callRate = stats.call_rate || 0;
            const callRateEl = document.getElementById('statCallRate');
            callRateEl.textContent = callRate.toFixed(1) + '%';
            callRateEl.className = 'stat-value ' + (callRate >= 99 ? 'stat-good' : callRate >= 95 ? 'stat-warn' : 'stat-bad');

            const clusterSep = stats.cluster_sep || 0;
            const clusterSepEl = document.getElementById('statClusterSep');
            clusterSepEl.textContent = clusterSep.toFixed(2);
            clusterSepEl.className = 'stat-value ' + (clusterSep >= 0.7 ? 'stat-good' : clusterSep >= 0.5 ? 'stat-warn' : 'stat-bad');

            // Create plot
            createPlot(data);
        }}

        function createPlot(data) {{
            const traces = [];

            // Group by genotype
            for (const gt of ['AA', 'AB', 'BB', 'NC']) {{
                const indices = data.genotype.map((g, i) => g === gt ? i : -1).filter(i => i >= 0);

                if (indices.length > 0) {{
                    traces.push({{
                        x: indices.map(i => data.theta[i]),
                        y: indices.map(i => data.R[i]),
                        text: indices.map(i => data.samples[i]),
                        mode: 'markers',
                        type: 'scatter',
                        name: gt + ' (n=' + indices.length + ')',
                        marker: {{
                            color: COLORS[gt],
                            size: 12,
                            opacity: 0.8,
                            line: {{ color: 'white', width: 1 }}
                        }},
                        hovertemplate: '<b>%{{text}}</b><br>' +
                                       'Genotype: ' + gt + '<br>' +
                                       'Theta: %{{x:.3f}}<br>' +
                                       'R: %{{y:.3f}}<extra></extra>'
                    }});
                }}
            }}

            // Calculate dynamic R range
            const allR = data.R.filter(r => r > 0);
            const rMax = Math.max(2.0, Math.min(4.0, Math.max(...allR) * 1.2));

            const layout = {{
                title: '',
                xaxis: {{
                    title: 'Norm Theta (Allele Frequency)',
                    range: [-0.05, 1.05],
                    tickvals: [0, 0.25, 0.5, 0.75, 1.0],
                    ticktext: ['0.0 (AA)', '0.25', '0.5 (AB)', '0.75', '1.0 (BB)'],
                    gridcolor: 'rgba(255,255,255,0.1)',
                    zerolinecolor: 'rgba(255,255,255,0.2)'
                }},
                yaxis: {{
                    title: 'Norm R (Signal Intensity)',
                    range: [0, rMax],
                    gridcolor: 'rgba(255,255,255,0.1)',
                    zerolinecolor: 'rgba(255,255,255,0.2)'
                }},
                plot_bgcolor: 'rgba(0,0,0,0)',
                paper_bgcolor: 'rgba(0,0,0,0)',
                font: {{ color: '#eee' }},
                legend: {{
                    orientation: 'h',
                    y: 1.1,
                    x: 0.5,
                    xanchor: 'center'
                }},
                margin: {{ t: 50, b: 60, l: 60, r: 30 }},
                shapes: [
                    // AA zone
                    {{ type: 'rect', x0: -0.05, x1: 0.30, y0: 0, y1: rMax,
                       fillcolor: 'rgba(227, 26, 28, 0.1)', line: {{ width: 0 }}, layer: 'below' }},
                    // AB zone
                    {{ type: 'rect', x0: 0.30, x1: 0.70, y0: 0, y1: rMax,
                       fillcolor: 'rgba(155, 89, 182, 0.1)', line: {{ width: 0 }}, layer: 'below' }},
                    // BB zone
                    {{ type: 'rect', x0: 0.70, x1: 1.05, y0: 0, y1: rMax,
                       fillcolor: 'rgba(52, 152, 219, 0.1)', line: {{ width: 0 }}, layer: 'below' }},
                    // Vertical lines
                    {{ type: 'line', x0: 0.30, x1: 0.30, y0: 0, y1: rMax,
                       line: {{ color: 'rgba(255,255,255,0.3)', width: 1, dash: 'dot' }} }},
                    {{ type: 'line', x0: 0.70, x1: 0.70, y0: 0, y1: rMax,
                       line: {{ color: 'rgba(255,255,255,0.3)', width: 1, dash: 'dot' }} }}
                ]
            }};

            Plotly.newPlot('plotDiv', traces, layout, {{responsive: true}});
        }}

        function filterSNPs() {{
            const searchTerm = document.getElementById('snpSearch').value.toLowerCase();

            document.querySelectorAll('.snp-item').forEach(el => {{
                const snpName = el.querySelector('.snp-name').textContent.toLowerCase();
                const matchesSearch = snpName.includes(searchTerm);
                const matchesFilter = currentFilter === 'all' ||
                                     (currentFilter === 'problematic' && el.classList.contains('problematic')) ||
                                     (currentFilter === 'good' && el.classList.contains('good'));

                el.classList.toggle('hidden', !(matchesSearch && matchesFilter));
            }});
        }}

        function setFilter(filter) {{
            currentFilter = filter;

            document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
            document.querySelector('.filter-btn.' + filter).classList.add('active');

            filterSNPs();
        }}

        // Select first SNP on load
        window.onload = function() {{
            const firstSNP = document.querySelector('.snp-item');
            if (firstSNP) {{
                firstSNP.click();
            }}
        }};
    </script>
</body>
</html>
'''

        dashboard_path = self.output_dir / 'per_snp_cluster_plots.html'
        with open(dashboard_path, 'w', encoding='utf-8') as f:
            f.write(html)

        return dashboard_path


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Generate per-SNP cluster plots (GenomeStudio-style)')
    parser.add_argument('--results', required=True, help='SNP results CSV from Step 3')
    parser.add_argument('--output-dir', required=True, help='Output directory')
    parser.add_argument('--max-snps', type=int, default=1000, help='Max SNPs to include in dashboard')

    args = parser.parse_args()

    generator = PerSNPClusterPlotGenerator(
        results_file=args.results,
        output_dir=args.output_dir,
        max_snps=args.max_snps
    )

    success = generator.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
