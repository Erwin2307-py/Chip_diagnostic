#!/usr/bin/env python3
"""
Step 13: Comprehensive Analysis Dashboard Generator
Generates interactive HTML dashboards for CNV, HWE, PCA, Shift Cause analysis
with empty sample detection and color-coded status.
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
import argparse

# Signal intensity thresholds for empty sample detection
EMPTY_SAMPLE_SIGNAL_THRESHOLD = 500_000_000  # 500M total signal = likely empty
LOW_SIGNAL_THRESHOLD = 1_000_000_000  # 1B total signal = warning

class ComprehensiveDashboardGenerator:
    """Generates comprehensive analysis dashboards with all QC metrics."""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.timestamp = datetime.now().isoformat()

        # Data containers
        self.pca_data = None
        self.cnv_data = None
        self.hwe_data = None
        self.shift_data = None
        self.analysis_report = None
        self.control_probe_qc = None
        self.control_root_cause = None
        self.diagnostics = None
        self.sample_signal_intensities = {}
        self.internal_controls_data = None  # Full internal controls JSON
        self.sample_metrics = {}  # NEW: actual call/shift rates per sample

    def load_all_data(self):
        """Load all analysis results from JSON files."""
        print("[STEP13] Loading analysis data...")

        # PCA Analysis
        pca_path = self.output_dir / "pca_analysis" / "pca_analysis.json"
        if pca_path.exists():
            with open(pca_path, 'r') as f:
                self.pca_data = json.load(f)
            print(f"  - PCA: {self.pca_data.get('n_samples', 0)} samples")

        # CNV Analysis
        cnv_path = self.output_dir / "cnv_analysis" / "cnv_analysis.json"
        if cnv_path.exists():
            with open(cnv_path, 'r') as f:
                self.cnv_data = json.load(f)
            print(f"  - CNV: {len(self.cnv_data.get('cnv_events', []))} events")

        # HWE Analysis
        hwe_path = self.output_dir / "hwe_analysis" / "hwe_analysis.json"
        if hwe_path.exists():
            with open(hwe_path, 'r') as f:
                self.hwe_data = json.load(f)
            print(f"  - HWE: {self.hwe_data.get('n_probes_tested', 0)} probes")

        # Shift Cause Analysis
        shift_path = self.output_dir / "shift_cause_analysis" / "shift_cause_analysis.json"
        if shift_path.exists():
            with open(shift_path, 'r') as f:
                self.shift_data = json.load(f)
            print(f"  - Shift: {self.shift_data.get('total_shifts', 0)} shifts")

        # Main Analysis Report
        report_path = self.output_dir / "analysis_report.json"
        if report_path.exists():
            with open(report_path, 'r') as f:
                self.analysis_report = json.load(f)
            print(f"  - Report: loaded")

        # Control Probe QC
        control_qc_path = self.output_dir / "control_probe_qc" / "control_probe_qc.json"
        if control_qc_path.exists():
            with open(control_qc_path, 'r') as f:
                self.control_probe_qc = json.load(f)
            print(f"  - Control QC: {self.control_probe_qc.get('n_samples', 0)} samples")

        # Control Probe Root Cause
        root_cause_path = self.output_dir / "control_probe_root_cause" / "control_probe_root_cause.json"
        if root_cause_path.exists():
            with open(root_cause_path, 'r') as f:
                self.control_root_cause = json.load(f)
            print(f"  - Root Cause: loaded")

        # Diagnostics
        diag_path = self.output_dir / "diagnostics" / "diagnostic_report.json"
        if diag_path.exists():
            with open(diag_path, 'r') as f:
                self.diagnostics = json.load(f)
            print(f"  - Diagnostics: loaded")

        # Sample signal intensities (from internal controls if available)
        internal_path = self.output_dir / "internal_controls" / "internal_control_analysis.json"
        if internal_path.exists():
            try:
                with open(internal_path, 'r') as f:
                    internal_data = json.load(f)
                    self.internal_controls_data = internal_data  # Store full data
                    if 'sample_signal_summary' in internal_data:
                        self.sample_signal_intensities = {
                            s['sample']: s.get('total_signal', 0)
                            for s in internal_data.get('sample_signal_summary', [])
                        }
                qc_summary = internal_data.get('qc_summary', {})
                n_controls = qc_summary.get('total_controls', qc_summary.get('matched_controls', 0))
                print(f"  - Internal Controls: {n_controls} control probes loaded")
            except json.JSONDecodeError as e:
                print(f"  - Internal Controls: WARNING - JSON corrupt ({e}), skipping")
                self.internal_controls_data = None
            except Exception as e:
                print(f"  - Internal Controls: WARNING - Failed to load ({e})")
                self.internal_controls_data = None

        # NEW: Load sample metrics (actual call rates and shift rates)
        metrics_path = self.output_dir / "sample_metrics.json"
        if metrics_path.exists():
            try:
                with open(metrics_path, 'r') as f:
                    metrics_data = json.load(f)
                    # Build lookup by sample name
                    for m in metrics_data.get('sample_metrics', []):
                        self.sample_metrics[m['sample']] = {
                            'call_rate': m.get('call_rate', 0),
                            'shift_rate': m.get('shift_rate', 0),
                            'total_probes': m.get('total_probes', 0),
                            'nc_count': m.get('nc_count', 0),
                            'total_shifts': m.get('total_shifts', 0)
                        }
                print(f"  - Sample Metrics: {len(self.sample_metrics)} samples with call/shift rates")
            except Exception as e:
                print(f"  - Sample Metrics: WARNING - Failed to load ({e})")

    def get_sample_status(self, sample_name: str, call_rate: float = None) -> dict:
        """
        Determine sample status based on signal intensity and call rate.
        Returns status dict with: status, color, reason
        """
        signal = self.sample_signal_intensities.get(sample_name, None)

        # Check signal intensity first (for empty samples)
        if signal is not None:
            if signal < EMPTY_SAMPLE_SIGNAL_THRESHOLD:
                return {
                    "status": "EMPTY",
                    "color": "#dc3545",  # Red
                    "bg_color": "#f8d7da",
                    "reason": f"Very low signal ({signal/1e6:.0f}M) - likely empty well"
                }
            elif signal < LOW_SIGNAL_THRESHOLD:
                return {
                    "status": "LOW_SIGNAL",
                    "color": "#fd7e14",  # Orange
                    "bg_color": "#fff3cd",
                    "reason": f"Low signal ({signal/1e9:.2f}B)"
                }

        # Check call rate
        if call_rate is not None:
            if call_rate < 0.90:
                return {
                    "status": "FAIL",
                    "color": "#dc3545",  # Red
                    "bg_color": "#f8d7da",
                    "reason": f"Call rate {call_rate*100:.1f}% < 90%"
                }
            elif call_rate < 0.95:
                return {
                    "status": "WARN",
                    "color": "#fd7e14",  # Orange
                    "bg_color": "#fff3cd",
                    "reason": f"Call rate {call_rate*100:.1f}% < 95%"
                }

        return {
            "status": "PASS",
            "color": "#28a745",  # Green
            "bg_color": "#d4edda",
            "reason": "OK"
        }

    def generate_main_dashboard(self) -> str:
        """Generate the main comprehensive analysis dashboard."""
        print("[STEP13] Generating main analysis dashboard...")

        # Collect ALL 24 samples for chip visualization (12 rows x 2 cols)
        samples_data = []
        found_samples = {}  # Track samples by position

        # First, collect all sample names from ALL available data sources
        all_sample_names = set()

        # From analysis report (top_100_shifted_measurements)
        if self.analysis_report and 'top_100_shifted_measurements' in self.analysis_report:
            for m in self.analysis_report['top_100_shifted_measurements']:
                if 'sample' in m:
                    all_sample_names.add(m['sample'])

        # From CNV data
        if self.cnv_data and 'sample_summary' in self.cnv_data:
            for s in self.cnv_data['sample_summary']:
                if 'sample' in s:
                    all_sample_names.add(s['sample'])

        # From PCA data
        if self.pca_data and 'samples' in self.pca_data:
            for s in self.pca_data['samples']:
                if 'sample' in s:
                    all_sample_names.add(s['sample'])

        # From control probe QC data
        if self.control_probe_qc and 'sample_results' in self.control_probe_qc:
            for s in self.control_probe_qc['sample_results']:
                if 'sample' in s:
                    all_sample_names.add(s['sample'])

        # From shift data
        if self.shift_data and 'sample_statistics' in self.shift_data:
            for s in self.shift_data['sample_statistics']:
                if 'sample' in s:
                    all_sample_names.add(s['sample'])

        print(f"[STEP13] Found {len(all_sample_names)} unique samples from all data sources")

        # Build samples_data from all found samples
        for sample_name in all_sample_names:
            # Extract row/col from sample name (e.g., 208638430166_R01C01)
            parts = sample_name.split('_')
            if len(parts) >= 2:
                pos = parts[-1]
                if pos.startswith('R') and 'C' in pos:
                    try:
                        row = int(pos[1:pos.index('C')])
                        col = int(pos[pos.index('C')+1:])

                        # Get CNV events if available
                        cnv_events = 0
                        lrr_sd = 0
                        quality = 'UNKNOWN'
                        if self.cnv_data and 'sample_summary' in self.cnv_data:
                            cnv_sample = next((s for s in self.cnv_data['sample_summary'] if s['sample'] == sample_name), None)
                            if cnv_sample:
                                cnv_events = cnv_sample.get('total_cnv_events', 0)
                                lrr_sd = cnv_sample.get('lrr_sd', 0)
                                quality = cnv_sample.get('quality', 'UNKNOWN')

                        # Get call rate from actual sample metrics
                        metrics = self.sample_metrics.get(sample_name, {})
                        call_rate = metrics.get('call_rate', None)
                        shift_rate = metrics.get('shift_rate', 0)
                        total_probes = metrics.get('total_probes', 0)
                        status = self.get_sample_status(sample_name, call_rate)

                        found_samples[(row, col)] = {
                            'name': sample_name,
                            'row': row,
                            'col': col,
                            'cnv_events': cnv_events,
                            'lrr_sd': lrr_sd,
                            'quality': quality,
                            'status': status,
                            'call_rate': call_rate if call_rate is not None else 0,
                            'shift_rate': shift_rate,
                            'total_probes': total_probes
                        }
                    except ValueError:
                        pass  # Skip samples with invalid row/col format

        # Ensure ALL 24 positions are filled (12 rows x 2 cols)
        # Extract chip ID from first found sample
        chip_id = ""
        if all_sample_names:
            first_sample = list(all_sample_names)[0]
            parts = first_sample.split('_')
            if len(parts) >= 2:
                chip_id = '_'.join(parts[:-1])  # Everything except last part (position)

        # Fill in any missing positions
        for row in range(1, 13):
            for col in range(1, 3):
                if (row, col) not in found_samples:
                    sample_name = f"{chip_id}_R{row:02d}C{col:02d}" if chip_id else f"UNKNOWN_R{row:02d}C{col:02d}"
                    status = {'status': 'NO_DATA', 'reason': 'No SNP data found', 'color': '#808080', 'bg_color': '#f0f0f0'}
                    found_samples[(row, col)] = {
                        'name': sample_name,
                        'row': row,
                        'col': col,
                        'cnv_events': 0,
                        'lrr_sd': 0,
                        'quality': 'NO_DATA',
                        'status': status,
                        'call_rate': 0,
                        'shift_rate': 0,
                        'total_probes': 0
                    }

        # Convert to list
        samples_data = list(found_samples.values())
        print(f"[STEP13] Chip visualization will show {len(samples_data)} sample positions")

        # Generate PCA scatter data
        pca_points = []
        if self.pca_data and 'samples' in self.pca_data:
            for s in self.pca_data['samples']:
                status = self.get_sample_status(s['sample'])
                pca_points.append({
                    'sample': s['sample'],
                    'pc1': s.get('PC1', 0),
                    'pc2': s.get('PC2', 0),
                    'pc3': s.get('PC3', 0),
                    'is_outlier': s.get('is_outlier', False),
                    'color': status['color']
                })

        # HWE chromosome summary
        hwe_chr_data = []
        if self.hwe_data and 'chromosome_summary' in self.hwe_data:
            for chr_name, data in self.hwe_data['chromosome_summary'].items():
                hwe_chr_data.append({
                    'chr': chr_name,
                    'total': data.get('total', 0),
                    'violations': data.get('violations', 0),
                    'warnings': data.get('warnings', 0),
                    'pass_rate': 100 * (1 - data.get('violations', 0) / max(data.get('total', 1), 1))
                })

        # CNV summary by sample
        cnv_summary = []
        if self.cnv_data and 'sample_summary' in self.cnv_data:
            for s in self.cnv_data['sample_summary']:
                cnv_summary.append({
                    'sample': s['sample'].split('_')[-1],  # Just R01C01 part
                    'deletions': s.get('n_deletions', 0),
                    'duplications': s.get('n_duplications', 0),
                    'loh': s.get('n_loh', 0),
                    'quality': s.get('quality', 'UNKNOWN')
                })

        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NovoScreen Comprehensive Analysis Dashboard</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            color: #e0e0e0;
        }}
        .container {{
            max-width: 1800px;
            margin: 0 auto;
            padding: 20px;
        }}
        .header {{
            text-align: center;
            padding: 30px;
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            margin-bottom: 30px;
            border: 1px solid rgba(255,255,255,0.1);
        }}
        .header h1 {{
            font-size: 2.5em;
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }}
        .header .timestamp {{
            color: #888;
            font-size: 0.9em;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(600px, 1fr));
            gap: 25px;
        }}
        .card {{
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(255,255,255,0.1);
            backdrop-filter: blur(10px);
        }}
        .card-title {{
            font-size: 1.3em;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid rgba(255,255,255,0.1);
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .card-title .icon {{
            font-size: 1.5em;
        }}
        .chip-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 8px;
            max-width: 500px;
            margin: 0 auto;
        }}
        .chip-well {{
            aspect-ratio: 1;
            border-radius: 8px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            font-size: 0.7em;
            cursor: pointer;
            transition: all 0.3s ease;
            border: 2px solid transparent;
        }}
        .chip-well:hover {{
            transform: scale(1.05);
            border-color: #00d4ff;
        }}
        .chip-well.pass {{
            background: linear-gradient(135deg, #28a745, #20c997);
        }}
        .chip-well.warn {{
            background: linear-gradient(135deg, #fd7e14, #ffc107);
        }}
        .chip-well.fail {{
            background: linear-gradient(135deg, #dc3545, #e74c3c);
        }}
        .chip-well.empty {{
            background: linear-gradient(135deg, #6c757d, #495057);
        }}
        .chip-well .pos {{
            font-weight: bold;
            font-size: 1.2em;
        }}
        .chip-well .events {{
            font-size: 0.9em;
            opacity: 0.8;
        }}
        .summary-stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}
        .stat-box {{
            background: rgba(255,255,255,0.05);
            padding: 15px;
            border-radius: 10px;
            text-align: center;
        }}
        .stat-box .value {{
            font-size: 2em;
            font-weight: bold;
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .stat-box .label {{
            font-size: 0.85em;
            color: #888;
            margin-top: 5px;
        }}
        .plot-container {{
            width: 100%;
            height: 400px;
        }}
        .legend {{
            display: flex;
            gap: 20px;
            justify-content: center;
            margin-top: 15px;
            flex-wrap: wrap;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.9em;
        }}
        .legend-color {{
            width: 20px;
            height: 20px;
            border-radius: 4px;
        }}
        .table-container {{
            max-height: 400px;
            overflow-y: auto;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        th, td {{
            padding: 10px;
            text-align: left;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        th {{
            background: rgba(255,255,255,0.05);
            position: sticky;
            top: 0;
        }}
        .status-badge {{
            padding: 3px 10px;
            border-radius: 15px;
            font-size: 0.85em;
            font-weight: bold;
        }}
        .status-pass {{ background: #28a745; color: white; }}
        .status-warn {{ background: #fd7e14; color: white; }}
        .status-fail {{ background: #dc3545; color: white; }}
        .tab-container {{
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }}
        .tab-btn {{
            padding: 10px 20px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            background: rgba(255,255,255,0.1);
            color: #e0e0e0;
            transition: all 0.3s ease;
        }}
        .tab-btn:hover, .tab-btn.active {{
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            color: white;
        }}
        .tab-content {{
            display: none;
        }}
        .tab-content.active {{
            display: block;
        }}
        .progress-bar {{
            height: 8px;
            background: rgba(255,255,255,0.1);
            border-radius: 4px;
            overflow: hidden;
            margin-top: 5px;
        }}
        .progress-fill {{
            height: 100%;
            border-radius: 4px;
            transition: width 0.5s ease;
        }}
        .nav-links {{
            display: flex;
            gap: 15px;
            margin-top: 20px;
            flex-wrap: wrap;
        }}
        .nav-link {{
            padding: 10px 20px;
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            border-radius: 8px;
            color: white;
            text-decoration: none;
            transition: transform 0.2s;
        }}
        .nav-link:hover {{
            transform: translateY(-2px);
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>NovoScreen Comprehensive Analysis Dashboard</h1>
            <p class="timestamp">Generated: {self.timestamp}</p>
            <div class="nav-links">
                <a href="internal_controls_dashboard.html" class="nav-link">Internal Controls Dashboard</a>
                <a href="cluster_plots/cluster_plots_dashboard.html" class="nav-link">Cluster Plots</a>
                <a href="qc_plots/methylaid_qc_report.html" class="nav-link">MethylAid QC</a>
            </div>
        </div>

        <!-- Summary Statistics -->
        <div class="card" style="margin-bottom: 25px;">
            <div class="card-title"><span class="icon">📊</span> Analysis Summary</div>
            <div class="summary-stats">
                <div class="stat-box">
                    <div class="value">{self.pca_data.get('n_samples', 0) if self.pca_data else 0}</div>
                    <div class="label">Total Samples</div>
                </div>
                <div class="stat-box">
                    <div class="value">{self.hwe_data.get('n_probes_tested', 0) if self.hwe_data else 0:,}</div>
                    <div class="label">Probes Tested</div>
                </div>
                <div class="stat-box">
                    <div class="value">{self.cnv_data.get('summary', {}).get('total_deletions', 0) + self.cnv_data.get('summary', {}).get('total_duplications', 0) if self.cnv_data else 0}</div>
                    <div class="label">CNV Events</div>
                </div>
                <div class="stat-box">
                    <div class="value">{self.shift_data.get('total_shifts', 0) if self.shift_data else 0}</div>
                    <div class="label">Shifts Detected</div>
                </div>
                <div class="stat-box">
                    <div class="value">{self.hwe_data.get('summary', {}).get('pass_rate', 0) if self.hwe_data else 0:.1f}%</div>
                    <div class="label">HWE Pass Rate</div>
                </div>
            </div>
        </div>

        <div class="grid">
            <!-- Chip Visualization -->
            <div class="card">
                <div class="card-title"><span class="icon">🔬</span> BeadChip Sample Status</div>
                <div class="chip-grid" id="chipGrid">
                    {self._generate_chip_html(samples_data)}
                </div>
                <div class="legend">
                    <div class="legend-item">
                        <div class="legend-color" style="background: linear-gradient(135deg, #28a745, #20c997);"></div>
                        <span>PASS</span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-color" style="background: linear-gradient(135deg, #fd7e14, #ffc107);"></div>
                        <span>WARNING</span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-color" style="background: linear-gradient(135deg, #dc3545, #e74c3c);"></div>
                        <span>FAIL / EMPTY</span>
                    </div>
                </div>
            </div>

            <!-- PCA Plot -->
            <div class="card">
                <div class="card-title"><span class="icon">📈</span> PCA Analysis</div>
                <div class="plot-container" id="pcaPlot"></div>
                <div style="text-align: center; margin-top: 10px; color: #888;">
                    Total Variance Explained: {self.pca_data.get('total_variance_explained', 0)*100 if self.pca_data else 0:.1f}%
                </div>
            </div>

            <!-- CNV Summary -->
            <div class="card">
                <div class="card-title"><span class="icon">🧬</span> CNV Analysis</div>
                <div class="plot-container" id="cnvPlot"></div>
            </div>

            <!-- HWE by Chromosome -->
            <div class="card">
                <div class="card-title"><span class="icon">⚖️</span> Hardy-Weinberg Equilibrium</div>
                <div class="plot-container" id="hwePlot"></div>
            </div>
        </div>

        <!-- Detailed Tables -->
        <div class="card" style="margin-top: 25px;">
            <div class="card-title"><span class="icon">📋</span> Detailed Analysis</div>
            <div class="tab-container">
                <button class="tab-btn active" onclick="showTab('cnvTab')">CNV Events</button>
                <button class="tab-btn" onclick="showTab('hweTab')">HWE Violations</button>
                <button class="tab-btn" onclick="showTab('pcaTab')">PCA Components</button>
            </div>

            <div id="cnvTab" class="tab-content active">
                <div class="table-container">
                    <table>
                        <thead>
                            <tr>
                                <th>Sample</th>
                                <th>Chromosome</th>
                                <th>Type</th>
                                <th>LRR</th>
                                <th>Probes</th>
                            </tr>
                        </thead>
                        <tbody>
                            {self._generate_cnv_table_rows()}
                        </tbody>
                    </table>
                </div>
            </div>

            <div id="hweTab" class="tab-content">
                <div class="table-container">
                    <table>
                        <thead>
                            <tr>
                                <th>Probe ID</th>
                                <th>Chr</th>
                                <th>AA</th>
                                <th>AB</th>
                                <th>BB</th>
                                <th>p-value</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            {self._generate_hwe_table_rows()}
                        </tbody>
                    </table>
                </div>
            </div>

            <div id="pcaTab" class="tab-content">
                <div class="table-container">
                    <table>
                        <thead>
                            <tr>
                                <th>Component</th>
                                <th>Variance Explained</th>
                                <th>Cumulative</th>
                            </tr>
                        </thead>
                        <tbody>
                            {self._generate_pca_table_rows()}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>

    <script>
        // PCA Plot
        var pcaData = {json.dumps(pca_points)};
        if (pcaData.length > 0) {{
            var trace = {{
                x: pcaData.map(d => d.pc1),
                y: pcaData.map(d => d.pc2),
                mode: 'markers+text',
                type: 'scatter',
                text: pcaData.map(d => d.sample.split('_').pop()),
                textposition: 'top center',
                marker: {{
                    size: 12,
                    color: pcaData.map(d => d.color),
                    line: {{ width: 1, color: '#fff' }}
                }},
                hovertemplate: '%{{text}}<br>PC1: %{{x:.2f}}<br>PC2: %{{y:.2f}}<extra></extra>'
            }};
            var layout = {{
                xaxis: {{ title: 'PC1', gridcolor: 'rgba(255,255,255,0.1)', color: '#e0e0e0' }},
                yaxis: {{ title: 'PC2', gridcolor: 'rgba(255,255,255,0.1)', color: '#e0e0e0' }},
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                font: {{ color: '#e0e0e0' }},
                margin: {{ l: 50, r: 20, t: 20, b: 50 }}
            }};
            Plotly.newPlot('pcaPlot', [trace], layout, {{responsive: true}});
        }}

        // CNV Plot
        var cnvData = {json.dumps(cnv_summary)};
        if (cnvData.length > 0) {{
            var traceDel = {{
                x: cnvData.map(d => d.sample),
                y: cnvData.map(d => d.deletions),
                name: 'Deletions',
                type: 'bar',
                marker: {{ color: '#e74c3c' }}
            }};
            var traceDup = {{
                x: cnvData.map(d => d.sample),
                y: cnvData.map(d => d.duplications),
                name: 'Duplications',
                type: 'bar',
                marker: {{ color: '#3498db' }}
            }};
            var layout = {{
                barmode: 'group',
                xaxis: {{ title: 'Sample', gridcolor: 'rgba(255,255,255,0.1)', color: '#e0e0e0', tickangle: 45 }},
                yaxis: {{ title: 'CNV Events', gridcolor: 'rgba(255,255,255,0.1)', color: '#e0e0e0' }},
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                font: {{ color: '#e0e0e0' }},
                legend: {{ orientation: 'h', y: 1.1 }},
                margin: {{ l: 50, r: 20, t: 40, b: 100 }}
            }};
            Plotly.newPlot('cnvPlot', [traceDel, traceDup], layout, {{responsive: true}});
        }}

        // HWE Plot
        var hweData = {json.dumps(hwe_chr_data)};
        if (hweData.length > 0) {{
            // Sort chromosomes
            var chrOrder = ['1','2','3','4','5','6','7','8','9','10','11','12','13','14','15','16','17','18','19','20','21','22','X','Y','MT','0','XY'];
            hweData.sort((a,b) => chrOrder.indexOf(a.chr) - chrOrder.indexOf(b.chr));

            var trace = {{
                x: hweData.map(d => 'Chr ' + d.chr),
                y: hweData.map(d => d.violations),
                type: 'bar',
                marker: {{
                    color: hweData.map(d => d.violations > 5000 ? '#e74c3c' : d.violations > 2000 ? '#fd7e14' : '#28a745')
                }},
                hovertemplate: 'Chr %{{x}}<br>Violations: %{{y}}<br>Total: %{{customdata}}<extra></extra>',
                customdata: hweData.map(d => d.total)
            }};
            var layout = {{
                xaxis: {{ title: 'Chromosome', gridcolor: 'rgba(255,255,255,0.1)', color: '#e0e0e0', tickangle: 45 }},
                yaxis: {{ title: 'HWE Violations', gridcolor: 'rgba(255,255,255,0.1)', color: '#e0e0e0' }},
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                font: {{ color: '#e0e0e0' }},
                margin: {{ l: 60, r: 20, t: 20, b: 100 }}
            }};
            Plotly.newPlot('hwePlot', [trace], layout, {{responsive: true}});
        }}

        // Tab switching
        function showTab(tabId) {{
            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.getElementById(tabId).classList.add('active');
            event.target.classList.add('active');
        }}
    </script>
</body>
</html>'''

        return html

    def _generate_chip_html(self, samples_data: list) -> str:
        """Generate HTML for chip visualization grid."""
        if not samples_data:
            return '<p style="text-align:center; color:#888;">No sample data available</p>'

        # Create 12x2 grid (rows 1-12, cols 1-2)
        grid_html = ""
        for row in range(1, 13):
            for col in range(1, 3):
                # Find sample at this position
                sample = next((s for s in samples_data if s['row'] == row and s['col'] == col), None)

                if sample:
                    status = sample['status']
                    status_class = 'fail' if status['status'] in ['FAIL', 'EMPTY'] else 'warn' if status['status'] in ['WARN', 'LOW_SIGNAL'] else 'pass'
                    grid_html += f'''
                    <div class="chip-well {status_class}" title="{sample['name']}&#10;{status['reason']}">
                        <div class="pos">R{row:02d}C{col:02d}</div>
                        <div class="events">{sample['cnv_events']} CNV</div>
                    </div>'''
                else:
                    grid_html += f'''
                    <div class="chip-well empty" title="No data">
                        <div class="pos">R{row:02d}C{col:02d}</div>
                        <div class="events">-</div>
                    </div>'''

        return grid_html

    def _generate_cnv_table_rows(self) -> str:
        """Generate table rows for CNV events."""
        if not self.cnv_data or 'cnv_events' not in self.cnv_data:
            return '<tr><td colspan="5" style="text-align:center;">No CNV data</td></tr>'

        rows = ""
        for event in self.cnv_data['cnv_events'][:50]:  # Limit to 50
            sample_short = event['sample'].split('_')[-1]
            type_class = 'fail' if event['type'] == 'DELETION' else 'warn'
            rows += f'''
            <tr>
                <td>{sample_short}</td>
                <td>{event.get('chromosome', '-')}</td>
                <td><span class="status-badge status-{type_class}">{event['type']}</span></td>
                <td>{event.get('lrr', 0):.3f}</td>
                <td>{event.get('n_probes', 0):,}</td>
            </tr>'''
        return rows

    def _generate_hwe_table_rows(self) -> str:
        """Generate table rows for HWE violations."""
        if not self.hwe_data or 'top_violations' not in self.hwe_data:
            return '<tr><td colspan="7" style="text-align:center;">No HWE data</td></tr>'

        rows = ""
        for v in self.hwe_data['top_violations'][:30]:  # Limit to 30
            rows += f'''
            <tr>
                <td>{v.get('probe_id', '-')[:40]}...</td>
                <td>{v.get('chr', '-')}</td>
                <td>{v.get('n_AA', 0)}</td>
                <td>{v.get('n_AB', 0)}</td>
                <td>{v.get('n_BB', 0)}</td>
                <td>{v.get('p_value', 0):.2e}</td>
                <td><span class="status-badge status-fail">{v.get('hwe_status', 'FAIL')}</span></td>
            </tr>'''
        return rows

    def _generate_pca_table_rows(self) -> str:
        """Generate table rows for PCA components."""
        if not self.pca_data or 'explained_variance' not in self.pca_data:
            return '<tr><td colspan="3" style="text-align:center;">No PCA data</td></tr>'

        rows = ""
        cumulative = 0
        for i, var in enumerate(self.pca_data['explained_variance'], 1):
            cumulative += var
            rows += f'''
            <tr>
                <td>PC{i}</td>
                <td>
                    {var*100:.2f}%
                    <div class="progress-bar">
                        <div class="progress-fill" style="width: {var*100}%; background: linear-gradient(90deg, #00d4ff, #7b2cbf);"></div>
                    </div>
                </td>
                <td>{cumulative*100:.2f}%</td>
            </tr>'''
        return rows

    def generate_internal_controls_dashboard(self) -> str:
        """Generate dashboard for internal controls and diagnostics."""
        print("[STEP13] Generating internal controls dashboard...")

        # Get control probe data
        control_results = []
        if self.control_root_cause and 'sample_results' in self.control_root_cause:
            control_results = self.control_root_cause['sample_results']
        elif self.control_probe_qc and 'sample_results' in self.control_probe_qc:
            control_results = self.control_probe_qc['sample_results']

        # Control types for tabs (based on intensity categories from internal controls)
        control_types = [
            'HIGH_INTENSITY', 'MEDIUM_INTENSITY', 'LOW_INTENSITY',
            'BACKGROUND', 'GREEN_CHANNEL', 'RED_CHANNEL'
        ]

        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NovoScreen Internal Controls Dashboard</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            color: #e0e0e0;
        }}
        .container {{
            max-width: 1600px;
            margin: 0 auto;
            padding: 20px;
        }}
        .header {{
            text-align: center;
            padding: 30px;
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            margin-bottom: 30px;
            border: 1px solid rgba(255,255,255,0.1);
        }}
        .header h1 {{
            font-size: 2.2em;
            background: linear-gradient(90deg, #ff6b6b, #feca57);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }}
        .back-link {{
            display: inline-block;
            padding: 10px 20px;
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            border-radius: 8px;
            color: white;
            text-decoration: none;
            margin-top: 15px;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
            gap: 25px;
        }}
        .card {{
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(255,255,255,0.1);
        }}
        .card-title {{
            font-size: 1.2em;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid rgba(255,255,255,0.1);
        }}
        .chip-layout {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 6px;
            max-width: 400px;
            margin: 0 auto;
        }}
        .chip-well {{
            padding: 15px 10px;
            border-radius: 8px;
            text-align: center;
            font-size: 0.8em;
            cursor: pointer;
            transition: all 0.3s ease;
        }}
        .chip-well:hover {{
            transform: scale(1.05);
            box-shadow: 0 0 15px rgba(0,212,255,0.3);
        }}
        .chip-well.pass {{
            background: linear-gradient(135deg, #28a745, #20c997);
        }}
        .chip-well.warn {{
            background: linear-gradient(135deg, #fd7e14, #ffc107);
            color: #000;
        }}
        .chip-well.fail {{
            background: linear-gradient(135deg, #dc3545, #e74c3c);
        }}
        .chip-well.empty {{
            background: linear-gradient(135deg, #343a40, #495057);
        }}
        .chip-well .score {{
            font-size: 1.5em;
            font-weight: bold;
        }}
        .control-types {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-bottom: 20px;
        }}
        .control-type-btn {{
            padding: 8px 16px;
            border: none;
            border-radius: 20px;
            cursor: pointer;
            background: rgba(255,255,255,0.1);
            color: #e0e0e0;
            font-size: 0.85em;
            transition: all 0.2s;
        }}
        .control-type-btn:hover, .control-type-btn.active {{
            background: linear-gradient(90deg, #ff6b6b, #feca57);
            color: #000;
        }}
        .plot-container {{
            width: 100%;
            height: 350px;
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 10px;
        }}
        .summary-item {{
            background: rgba(255,255,255,0.05);
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }}
        .summary-item .value {{
            font-size: 1.8em;
            font-weight: bold;
            color: #00d4ff;
        }}
        .summary-item .label {{
            font-size: 0.8em;
            color: #888;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}
        th, td {{
            padding: 10px;
            text-align: left;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        th {{
            background: rgba(255,255,255,0.05);
        }}
        .status-dot {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
            display: inline-block;
            margin-right: 8px;
        }}
        .status-dot.pass {{ background: #28a745; }}
        .status-dot.warn {{ background: #fd7e14; }}
        .status-dot.fail {{ background: #dc3545; }}
        .threshold-info {{
            background: rgba(255,255,255,0.05);
            padding: 15px;
            border-radius: 8px;
            margin-top: 20px;
        }}
        .threshold-item {{
            display: flex;
            justify-content: space-between;
            padding: 5px 0;
            border-bottom: 1px solid rgba(255,255,255,0.05);
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Internal Controls & Diagnostics Dashboard</h1>
            <p style="color: #888;">Illumina BeadChip Quality Control Analysis</p>
            <a href="comprehensive_dashboard.html" class="back-link">Back to Main Dashboard</a>
        </div>

        <!-- Summary -->
        <div class="card" style="margin-bottom: 25px;">
            <div class="card-title">Quality Control Summary</div>
            <div class="summary-grid">
                <div class="summary-item">
                    <div class="value">{self.control_root_cause.get('summary', {}).get('n_pass', 0) if self.control_root_cause else 0}</div>
                    <div class="label">Samples PASS</div>
                </div>
                <div class="summary-item">
                    <div class="value">{self.control_root_cause.get('summary', {}).get('n_warn', 0) if self.control_root_cause else 0}</div>
                    <div class="label">Samples WARN</div>
                </div>
                <div class="summary-item">
                    <div class="value">{self.control_root_cause.get('summary', {}).get('n_fail', 0) if self.control_root_cause else 0}</div>
                    <div class="label">Samples FAIL</div>
                </div>
                <div class="summary-item">
                    <div class="value">{self.control_root_cause.get('summary', {}).get('avg_score', 0) if self.control_root_cause else 0:.0f}%</div>
                    <div class="label">Avg QC Score</div>
                </div>
            </div>
        </div>

        <div class="grid">
            <!-- Chip QC Visualization -->
            <div class="card">
                <div class="card-title">BeadChip QC Status by Position</div>
                <div class="chip-layout">
                    {self._generate_control_chip_html(control_results)}
                </div>
                <div style="text-align: center; margin-top: 15px; color: #888; font-size: 0.9em;">
                    Click on a well to see detailed control metrics
                </div>
            </div>

            <!-- Control Type Selector -->
            <div class="card">
                <div class="card-title">Control Probe Categories</div>
                <div class="control-types">
                    {self._generate_control_type_buttons(control_types)}
                </div>
                <div class="plot-container" id="controlPlot"></div>
            </div>

            <!-- Threshold Reference -->
            <div class="card">
                <div class="card-title">QC Thresholds Reference</div>
                <div class="threshold-info">
                    {self._generate_threshold_reference()}
                </div>
            </div>

            <!-- Sample Details Table -->
            <div class="card">
                <div class="card-title">Sample QC Details</div>
                <div style="max-height: 400px; overflow-y: auto;">
                    <table>
                        <thead>
                            <tr>
                                <th>Sample</th>
                                <th>Status</th>
                                <th>Score</th>
                                <th>Issues</th>
                            </tr>
                        </thead>
                        <tbody>
                            {self._generate_control_table_rows(control_results)}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>

        <!-- Internal Controls Detail Section -->
        <div class="card" style="margin-top: 25px;">
            <div class="card-title">Illumina Internal Control Probes - Detailed Analysis</div>
            {self._generate_internal_controls_detail_html()}
        </div>
    </div>

    <script>
        // Control type data visualization
        var controlData = {json.dumps(self._get_control_type_data())};

        function updateControlPlot(controlType) {{
            var data = controlData[controlType] || {{}};
            var samples = Object.keys(data);
            var values = Object.values(data);

            var trace = {{
                x: samples.map(s => s.split('_').pop()),
                y: values,
                type: 'bar',
                marker: {{
                    color: values.map(v => v > 0.9 ? '#28a745' : v > 0.7 ? '#fd7e14' : '#dc3545')
                }}
            }};

            var layout = {{
                title: controlType + ' Control Probes',
                xaxis: {{ title: 'Sample', color: '#e0e0e0', tickangle: 45 }},
                yaxis: {{ title: 'Signal / Threshold', color: '#e0e0e0', gridcolor: 'rgba(255,255,255,0.1)' }},
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                font: {{ color: '#e0e0e0' }},
                margin: {{ l: 50, r: 20, t: 40, b: 100 }}
            }};

            Plotly.newPlot('controlPlot', [trace], layout, {{responsive: true}});
        }}

        // Initialize with first control type
        document.querySelectorAll('.control-type-btn').forEach((btn, i) => {{
            btn.addEventListener('click', function() {{
                document.querySelectorAll('.control-type-btn').forEach(b => b.classList.remove('active'));
                this.classList.add('active');
                updateControlPlot(this.dataset.type);
            }});
            if (i === 0) btn.click();
        }});
    </script>
</body>
</html>'''

        return html

    def _generate_control_chip_html(self, control_results: list) -> str:
        """Generate chip visualization for control results."""
        html = ""
        for row in range(1, 13):
            for col in range(1, 3):
                pos = f"R{row:02d}C{col:02d}"

                # Find sample at this position
                sample = None
                for s in control_results:
                    if pos in s.get('sample', ''):
                        sample = s
                        break

                if sample:
                    status = sample.get('overall_status', 'UNKNOWN')
                    score = sample.get('overall_score', 0)
                    status_class = 'pass' if status == 'PASS' else 'warn' if status == 'WARN' else 'fail' if status in ['FAIL', 'EMPTY'] else 'empty'

                    html += f'''
                    <div class="chip-well {status_class}" title="{sample.get('sample', pos)}">
                        <div class="pos">{pos}</div>
                        <div class="score">{score}</div>
                    </div>'''
                else:
                    html += f'''
                    <div class="chip-well empty">
                        <div class="pos">{pos}</div>
                        <div class="score">-</div>
                    </div>'''
        return html

    def _generate_control_type_buttons(self, control_types: list) -> str:
        """Generate buttons for control type selection."""
        html = ""
        for ct in control_types:
            html += f'<button class="control-type-btn" data-type="{ct}">{ct.replace("_", " ")}</button>'
        return html

    def _generate_threshold_reference(self) -> str:
        """Generate threshold reference information."""
        thresholds = {
            "High Intensity Probes": "> 10,000",
            "Medium Intensity Probes": "3,000 - 10,000",
            "Low Intensity Probes": "500 - 3,000",
            "Background Probes": "< 500",
            "Green Channel Mean": "2,000 - 8,000",
            "Red Channel Mean": "2,000 - 8,000",
            "Channel Balance Ratio": "0.5 - 2.0",
            "Total Controls": "> 5,000",
            "QC Pass Rate": "> 95%"
        }

        html = ""
        for name, value in thresholds.items():
            html += f'''
            <div class="threshold-item">
                <span>{name}</span>
                <span style="color: #00d4ff;">{value}</span>
            </div>'''
        return html

    def _generate_control_table_rows(self, control_results: list) -> str:
        """Generate table rows for control results."""
        if not control_results:
            return '<tr><td colspan="4" style="text-align:center;">No control data available</td></tr>'

        html = ""
        for sample in control_results:
            sample_name = sample.get('sample', '-').split('_')[-1]
            status = sample.get('overall_status', 'UNKNOWN')
            score = sample.get('overall_score', 0)
            failures = sample.get('failures', [])

            status_class = 'pass' if status == 'PASS' else 'warn' if status == 'WARN' else 'fail'
            issues = ', '.join(failures[:3]) if failures else 'None'

            html += f'''
            <tr>
                <td>{sample_name}</td>
                <td><span class="status-dot {status_class}"></span>{status}</td>
                <td>{score}%</td>
                <td style="font-size: 0.85em;">{issues}</td>
            </tr>'''
        return html

    def _get_control_type_data(self) -> dict:
        """Get control type data for plotting from internal controls analysis.

        Uses actual control types from step12_internal_control_extractor.py:
        STAINING, EXTENSION, HYBRIDIZATION, TARGET REMOVAL, BISULFITE CONVERSION I/II,
        SPECIFICITY I/II, NON-POLYMORPHIC, NEGATIVE, RESTORATION, NORM_A/T/C/G
        """
        # Initialize with actual Illumina control types
        result = {
            "STAINING": {},
            "EXTENSION": {},
            "HYBRIDIZATION": {},
            "TARGET_REMOVAL": {},
            "BISULFITE_CONVERSION": {},
            "SPECIFICITY": {},
            "NON_POLYMORPHIC": {},
            "NEGATIVE": {},
            "RESTORATION": {},
            "NORMALIZATION": {},
            "GREEN_CHANNEL": {},
            "RED_CHANNEL": {}
        }

        if not self.internal_controls_data:
            return result

        # Method 1: Use controls_by_type summary (preferred - from step12)
        controls_by_type = self.internal_controls_data.get('controls_by_type', {})
        if controls_by_type:
            # Expected thresholds for each control type
            thresholds = {
                "STAINING": 8000,
                "EXTENSION": 5000,
                "HYBRIDIZATION": 8000,
                "TARGET REMOVAL": 2000,
                "BISULFITE CONVERSION I": 5000,
                "BISULFITE CONVERSION II": 5000,
                "SPECIFICITY I": 5000,
                "SPECIFICITY II": 5000,
                "NON-POLYMORPHIC": 5000,
                "NEGATIVE": 500,  # Should be LOW
                "RESTORATION": 3000,
                "NORM_A": 5000,
                "NORM_T": 5000,
                "NORM_C": 5000,
                "NORM_G": 5000
            }

            for ctrl_type, data in controls_by_type.items():
                mean_intensity = data.get('mean_intensity', 0)
                count = data.get('count', 0)

                # Map to result keys (normalize control type names)
                result_key = ctrl_type.upper().replace(' ', '_').replace('-', '_')

                # Group bisulfite conversion types
                if 'BISULFITE' in result_key:
                    result_key = 'BISULFITE_CONVERSION'
                # Group specificity types
                elif 'SPECIFICITY' in result_key:
                    result_key = 'SPECIFICITY'
                # Group normalization types
                elif result_key.startswith('NORM_'):
                    result_key = 'NORMALIZATION'

                threshold = thresholds.get(ctrl_type, 5000)

                # For NEGATIVE controls, lower is better
                if ctrl_type == 'NEGATIVE':
                    # Invert the scale - low values should show as "good" (high normalized)
                    normalized = max(0, 1.0 - (mean_intensity / threshold)) if mean_intensity < threshold else 0
                else:
                    normalized = min(mean_intensity / threshold, 1.5)

                if result_key in result:
                    # Accumulate if multiple types map to same key
                    if result[result_key]:
                        existing = result[result_key]
                        total_count = existing.get('Count', 0) + count
                        # Weighted average
                        new_avg = (existing.get('Mean_Intensity', 0) * existing.get('Count', 0) +
                                   mean_intensity * count) / total_count if total_count > 0 else 0
                        result[result_key] = {
                            "Average": round(min(new_avg / threshold, 1.5), 3),
                            "Count": total_count,
                            "Mean_Intensity": round(new_avg, 0),
                            "Status": "PASS" if new_avg >= threshold * 0.6 else "WARNING"
                        }
                    else:
                        result[result_key] = {
                            "Average": round(normalized, 3),
                            "Count": count,
                            "Mean_Intensity": round(mean_intensity, 0),
                            "Status": "PASS" if normalized >= 0.6 else "WARNING"
                        }

        # Method 2: Fallback to control_analysis if controls_by_type not available
        if not controls_by_type:
            control_analysis = self.internal_controls_data.get('control_analysis', {})
            type_intensities = {}

            for ctrl_name, ctrl_data in control_analysis.items():
                # Skip meta entries (channel stats, etc.)
                if ctrl_name in ['GREEN_CHANNEL', 'RED_CHANNEL', 'CHANNEL_BALANCE',
                                 'MATCHED_CONTROLS', 'UNMATCHED_PROBES']:
                    continue

                ctrl_type = ctrl_data.get('control_type', 'UNKNOWN')
                if ctrl_type == 'Channel Statistics' or ctrl_type == 'Channel Balance' or ctrl_type == 'Control Matching':
                    continue

                if ctrl_type not in type_intensities:
                    type_intensities[ctrl_type] = []

                # Use max intensity for the probe
                max_intensity = ctrl_data.get('max_intensity', 0)
                if max_intensity == 0:
                    max_intensity = max(
                        ctrl_data.get('green_intensity', 0),
                        ctrl_data.get('red_intensity', 0)
                    )
                if max_intensity > 0:
                    type_intensities[ctrl_type].append(max_intensity)

            # Calculate averages
            for ctrl_type, intensities in type_intensities.items():
                if intensities:
                    avg_intensity = sum(intensities) / len(intensities)
                    result_key = ctrl_type.upper().replace(' ', '_').replace('-', '_')

                    if 'BISULFITE' in result_key:
                        result_key = 'BISULFITE_CONVERSION'
                    elif 'SPECIFICITY' in result_key:
                        result_key = 'SPECIFICITY'
                    elif result_key.startswith('NORM_'):
                        result_key = 'NORMALIZATION'

                    if result_key in result:
                        threshold = 5000
                        result[result_key] = {
                            "Average": round(min(avg_intensity / threshold, 1.5), 3),
                            "Count": len(intensities),
                            "Mean_Intensity": round(avg_intensity, 0)
                        }

        # Add QC summary data for channel statistics
        qc_summary = self.internal_controls_data.get('qc_summary', {})
        if qc_summary:
            green_mean = qc_summary.get('green_channel_mean', 0)
            red_mean = qc_summary.get('red_channel_mean', 0)
            if green_mean > 0:
                result["GREEN_CHANNEL"] = {
                    "Mean": round(green_mean / 5000, 3),
                    "Intensity": round(green_mean, 0),
                    "Status": "PASS" if green_mean > 1000 else "WARNING"
                }
            if red_mean > 0:
                result["RED_CHANNEL"] = {
                    "Mean": round(red_mean / 5000, 3),
                    "Intensity": round(red_mean, 0),
                    "Status": "PASS" if red_mean > 1000 else "WARNING"
                }

        return result

    def _generate_internal_controls_detail_html(self) -> str:
        """Generate detailed HTML table for all internal control probes from step12 data."""
        if not self.internal_controls_data:
            return '<p style="color: #888; text-align: center;">No internal controls data available</p>'

        html = '''
        <style>
            .controls-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(450px, 1fr)); gap: 20px; margin-top: 15px; }
            .control-category { background: rgba(255,255,255,0.03); border-radius: 10px; padding: 15px; border: 1px solid rgba(255,255,255,0.1); }
            .control-category h4 { color: #00d4ff; margin-bottom: 10px; font-size: 1.1em; border-bottom: 1px solid rgba(0,212,255,0.3); padding-bottom: 8px; }
            .control-probe { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,0.05); }
            .control-probe:last-child { border-bottom: none; }
            .probe-name { font-size: 0.9em; color: #e0e0e0; }
            .probe-values { display: flex; gap: 15px; font-size: 0.85em; }
            .probe-values .grn { color: #28a745; }
            .probe-values .red { color: #dc3545; }
            .probe-values .status { padding: 2px 8px; border-radius: 4px; font-size: 0.8em; }
            .probe-values .status.pass { background: #28a745; color: white; }
            .probe-values .status.warn { background: #fd7e14; color: white; }
            .probe-values .status.fail { background: #dc3545; color: white; }
            .qc-summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-bottom: 20px; }
            .qc-item { background: rgba(255,255,255,0.05); padding: 12px; border-radius: 8px; text-align: center; }
            .qc-item .value { font-size: 1.4em; font-weight: bold; color: #feca57; }
            .qc-item .label { font-size: 0.75em; color: #888; margin-top: 4px; }
        </style>
        '''

        # QC Summary
        qc_summary = self.internal_controls_data.get('qc_summary', {})
        total_hidden = qc_summary.get('total_hidden_probes', 0)
        matched = qc_summary.get('matched_controls', 0)
        unmatched = qc_summary.get('unmatched_probes', total_hidden - matched)
        html += f'''
        <div class="qc-summary">
            <div class="qc-item">
                <div class="value" style="color: #00d4ff;">{total_hidden:,}</div>
                <div class="label">Total Hidden Probes</div>
            </div>
            <div class="qc-item">
                <div class="value" style="color: #28a745;">{matched}</div>
                <div class="label">Matched Controls</div>
            </div>
            <div class="qc-item">
                <div class="value" style="color: #feca57;">{unmatched:,}</div>
                <div class="label">Classified by Intensity</div>
            </div>
            <div class="qc-item">
                <div class="value">{qc_summary.get('intensity_categories_found', qc_summary.get('control_types_found', 0))}</div>
                <div class="label">Intensity Categories</div>
            </div>
            <div class="qc-item">
                <div class="value" style="color: #28a745;">{qc_summary.get('green_channel_mean', 0):.0f}</div>
                <div class="label">Green Mean</div>
            </div>
            <div class="qc-item">
                <div class="value" style="color: #dc3545;">{qc_summary.get('red_channel_mean', 0):.0f}</div>
                <div class="label">Red Mean</div>
            </div>
            <div class="qc-item">
                <div class="value">{qc_summary.get('channel_ratio', 0):.2f}</div>
                <div class="label">Channel Ratio</div>
            </div>
            <div class="qc-item">
                <div class="value" style="color: {'#28a745' if qc_summary.get('channel_balanced', False) else '#dc3545'};">
                    {'✓' if qc_summary.get('channel_balanced', False) else '✗'}
                </div>
                <div class="label">Channel Balanced</div>
            </div>
        </div>
        '''

        # Controls by Type
        controls_by_type = self.internal_controls_data.get('controls_by_type', {})
        if controls_by_type:
            html += '<div class="controls-grid">'

            # Define expected thresholds for status determination
            thresholds = {
                'Staining': 8000, 'Extension': 5000, 'Hybridization': 5000,
                'Target Removal': 1000, 'Stringency': 3000, 'Non-Specific Binding': 1000,
                'Non-Polymorphic': 5000, 'Negative': 500, 'Restoration': 2000
            }

            for ctrl_type, data in controls_by_type.items():
                mean_int = data.get('mean_intensity', 0)
                threshold = thresholds.get(ctrl_type, 5000)

                # For negative/NSB, low is good
                if ctrl_type in ['Negative', 'Non-Specific Binding']:
                    status = 'pass' if mean_int < threshold else 'warn' if mean_int < threshold * 2 else 'fail'
                else:
                    status = 'pass' if mean_int >= threshold * 0.8 else 'warn' if mean_int >= threshold * 0.5 else 'fail'

                html += f'''
                <div class="control-category">
                    <h4>{ctrl_type} <span class="probe-values"><span class="status {status}">{status.upper()}</span></span></h4>
                    <div style="margin-bottom: 8px; color: #888; font-size: 0.85em;">
                        Count: {data.get('count', 0)} | Mean: {mean_int:.0f} | Threshold: {threshold}
                    </div>
                '''

                probes = data.get('probes', [])
                for probe in probes[:10]:  # Limit to 10 probes per type
                    ext_type = probe.get('extended_type', 'Unknown')
                    grn = probe.get('grn', 0)
                    red = probe.get('red', 0)
                    max_val = probe.get('max', max(grn, red))

                    html += f'''
                    <div class="control-probe">
                        <span class="probe-name">{ext_type}</span>
                        <span class="probe-values">
                            <span class="grn">G:{grn:.0f}</span>
                            <span class="red">R:{red:.0f}</span>
                            <span style="color:#feca57">Max:{max_val:.0f}</span>
                        </span>
                    </div>
                    '''

                html += '</div>'

            html += '</div>'

        # NEW: Intensity Categories for ALL Hidden Probes
        intensity_categories = self.internal_controls_data.get('intensity_categories', {})
        if intensity_categories:
            html += '''
            <div style="margin-top: 30px;">
                <h3 style="color: #feca57; margin-bottom: 15px; border-bottom: 2px solid #feca57; padding-bottom: 8px;">
                    🔬 Complete Hidden Probes Analysis (All {total} Probes Classified)
                </h3>
            </div>
            '''.format(total=qc_summary.get('total_hidden_probes', 0))

            # Category descriptions for tooltips
            category_info = {
                'HIGH_GREEN': {'color': '#28a745', 'desc': 'Strong green signal - likely C/G extension or Biotin staining controls'},
                'HIGH_RED': {'color': '#dc3545', 'desc': 'Strong red signal - likely A/T extension or DNP staining controls'},
                'HIGH_BALANCED': {'color': '#17a2b8', 'desc': 'Strong dual-channel signal - normalization or dual-labeled probes'},
                'MEDIUM_GREEN': {'color': '#5cb85c', 'desc': 'Medium green signal - various control types'},
                'MEDIUM_RED': {'color': '#d9534f', 'desc': 'Medium red signal - various control types'},
                'MEDIUM_BALANCED': {'color': '#5bc0de', 'desc': 'Medium dual-channel signal'},
                'LOW_SIGNAL': {'color': '#fd7e14', 'desc': 'Low but detectable signal - hybridization or specificity controls'},
                'NEGATIVE': {'color': '#6c757d', 'desc': 'Background/noise probes - negative controls or failed probes'},
                'OUTLIER_HIGH': {'color': '#e83e8c', 'desc': 'Extremely high signal - potential saturation'},
                'OUTLIER_LOW': {'color': '#343a40', 'desc': 'Near-zero signal - potential failed probes'}
            }

            html += '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 15px;">'

            for cat_name, cat_data in sorted(intensity_categories.items(), key=lambda x: x[1].get('count', 0), reverse=True):
                count = cat_data.get('count', 0)
                if count == 0:
                    continue

                info = category_info.get(cat_name, {'color': '#888', 'desc': 'Unknown category'})
                mean_grn = cat_data.get('mean_green', 0)
                mean_red = cat_data.get('mean_red', 0)
                mean_total = cat_data.get('mean_total', 0)
                std_grn = cat_data.get('std_green', 0)
                std_red = cat_data.get('std_red', 0)

                # Calculate percentage of total
                total_probes = qc_summary.get('total_hidden_probes', 1)
                percentage = (count / total_probes) * 100

                html += f'''
                <div style="background: rgba(255,255,255,0.03); border-radius: 10px; padding: 15px; border-left: 4px solid {info['color']};">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                        <h4 style="color: {info['color']}; margin: 0; font-size: 1em;">
                            {cat_name.replace('_', ' ').title()}
                        </h4>
                        <span style="background: {info['color']}; color: white; padding: 3px 10px; border-radius: 12px; font-size: 0.85em; font-weight: bold;">
                            {count:,} ({percentage:.1f}%)
                        </span>
                    </div>
                    <div style="font-size: 0.8em; color: #888; margin-bottom: 10px; font-style: italic;">
                        {info['desc']}
                    </div>
                    <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; font-size: 0.85em;">
                        <div style="background: rgba(40,167,69,0.1); padding: 8px; border-radius: 5px; text-align: center;">
                            <div style="color: #28a745; font-weight: bold;">{mean_grn:.0f}</div>
                            <div style="color: #666; font-size: 0.75em;">Green Mean (±{std_grn:.0f})</div>
                        </div>
                        <div style="background: rgba(220,53,69,0.1); padding: 8px; border-radius: 5px; text-align: center;">
                            <div style="color: #dc3545; font-weight: bold;">{mean_red:.0f}</div>
                            <div style="color: #666; font-size: 0.75em;">Red Mean (±{std_red:.0f})</div>
                        </div>
                        <div style="background: rgba(254,202,87,0.1); padding: 8px; border-radius: 5px; text-align: center;">
                            <div style="color: #feca57; font-weight: bold;">{mean_total:.0f}</div>
                            <div style="color: #666; font-size: 0.75em;">Total Mean</div>
                        </div>
                    </div>
                </div>
                '''

            html += '</div>'

            # Show sample probes from each category (expandable)
            html += '''
            <div style="margin-top: 20px;">
                <details>
                    <summary style="cursor: pointer; color: #00d4ff; font-size: 0.95em; padding: 10px; background: rgba(0,212,255,0.1); border-radius: 5px;">
                        📋 View Sample Probes (First 10 per Category)
                    </summary>
                    <div style="margin-top: 10px; max-height: 400px; overflow-y: auto;">
            '''

            for cat_name, cat_data in sorted(intensity_categories.items(), key=lambda x: x[1].get('count', 0), reverse=True):
                probes = cat_data.get('probes', [])
                if not probes:
                    continue

                info = category_info.get(cat_name, {'color': '#888', 'desc': ''})
                html += f'''
                <div style="margin-bottom: 15px;">
                    <h5 style="color: {info['color']}; margin-bottom: 5px;">{cat_name} ({len(probes)} sample probes)</h5>
                    <table style="width: 100%; font-size: 0.8em; border-collapse: collapse;">
                        <tr style="background: rgba(255,255,255,0.05);">
                            <th style="padding: 5px; text-align: left;">Address</th>
                            <th style="padding: 5px; text-align: right; color: #28a745;">Green</th>
                            <th style="padding: 5px; text-align: right; color: #dc3545;">Red</th>
                            <th style="padding: 5px; text-align: right;">Total</th>
                            <th style="padding: 5px; text-align: right;">Ratio</th>
                        </tr>
                '''
                for probe in probes[:10]:
                    addr = probe.get('address', 0)
                    grn = probe.get('grn', 0)
                    red = probe.get('red', 0)
                    total = probe.get('total', grn + red)
                    ratio = probe.get('ratio', 0)
                    if ratio == float('inf'):
                        ratio_str = '∞'
                    else:
                        ratio_str = f'{ratio:.2f}'

                    html += f'''
                        <tr style="border-bottom: 1px solid rgba(255,255,255,0.05);">
                            <td style="padding: 4px;">{addr}</td>
                            <td style="padding: 4px; text-align: right; color: #28a745;">{grn:.0f}</td>
                            <td style="padding: 4px; text-align: right; color: #dc3545;">{red:.0f}</td>
                            <td style="padding: 4px; text-align: right;">{total:.0f}</td>
                            <td style="padding: 4px; text-align: right;">{ratio_str}</td>
                        </tr>
                    '''
                html += '</table></div>'

            html += '</div></details></div>'

        # QC Issues
        qc_issues = self.internal_controls_data.get('qc_issues', [])
        if qc_issues:
            html += '''
            <div style="margin-top: 20px;">
                <h4 style="color: #ff6b6b; margin-bottom: 10px;">QC Issues Detected</h4>
            '''
            for issue in qc_issues:
                status = issue.get('status', 'WARNING')
                html += f'''
                <div style="background: rgba(220,53,69,0.1); padding: 10px; border-radius: 5px; margin-bottom: 8px; border-left: 3px solid #dc3545;">
                    <strong>{issue.get('control', 'Unknown')}</strong>: {issue.get('message', '')}
                    <span style="float: right; color: #888;">Intensity: {issue.get('intensity', 0):.0f}</span>
                </div>
                '''
            html += '</div>'

        return html

    def run(self):
        """Generate all dashboards."""
        print("="*70)
        print("STEP 13: COMPREHENSIVE DASHBOARD GENERATOR")
        print("="*70)

        # Load all data
        self.load_all_data()

        # Generate main dashboard
        main_html = self.generate_main_dashboard()
        main_path = self.output_dir / "comprehensive_dashboard.html"
        with open(main_path, 'w', encoding='utf-8') as f:
            f.write(main_html)
        print(f"[STEP13] Main dashboard: {main_path}")

        # Generate internal controls dashboard
        controls_html = self.generate_internal_controls_dashboard()
        controls_path = self.output_dir / "internal_controls_dashboard.html"
        with open(controls_path, 'w', encoding='utf-8') as f:
            f.write(controls_html)
        print(f"[STEP13] Controls dashboard: {controls_path}")

        print()
        print("="*70)
        print("DASHBOARDS GENERATED SUCCESSFULLY")
        print("="*70)
        print(f"  Main Dashboard:     {main_path}")
        print(f"  Controls Dashboard: {controls_path}")
        print("="*70)


def main():
    parser = argparse.ArgumentParser(description='Generate comprehensive analysis dashboards')
    parser.add_argument('--output-dir', default='/data/output', help='Output directory with analysis results')
    args = parser.parse_args()

    generator = ComprehensiveDashboardGenerator(args.output_dir)
    generator.run()


if __name__ == '__main__':
    main()
