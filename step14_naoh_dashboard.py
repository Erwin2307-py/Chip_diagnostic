#!/usr/bin/env python3
"""
Step 14: NaOH Quality Analysis Dashboard Generator
Generates an interactive HTML dashboard for NaOH/Denaturation quality analysis.

Visualizes:
- Overall NaOH quality status (OK, WARNING, FAIL, POSSIBLE_NAOH_ISSUE)
- Batch-wide statistics and indicators
- Per-sample signal intensities and failed fractions
- Staining and Hybridization control probe metrics
- Recommendations for remediation
"""

import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional


class NaOHDashboardGenerator:
    """Generates interactive NaOH quality analysis dashboard."""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.timestamp = datetime.now().isoformat()
        self.naoh_data = None

    def load_data(self) -> bool:
        """Load NaOH analysis results from JSON file."""
        print("[NAOH-DASHBOARD] Loading NaOH analysis data...")

        # Try multiple possible locations
        possible_paths = [
            self.output_dir / "naoh_quality_analysis" / "naoh_quality_report.json",
            self.output_dir / "naoh_quality_report.json",
            self.output_dir / "naoh_analysis.json"
        ]

        for path in possible_paths:
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    self.naoh_data = json.load(f)
                print(f"  - Loaded: {path}")
                return True

        print("  - WARNING: No NaOH analysis data found")
        return False

    def get_status_color(self, status: str) -> dict:
        """Get color scheme for status."""
        status_colors = {
            'OK': {
                'primary': '#28a745',
                'gradient': 'linear-gradient(135deg, #28a745, #20c997)',
                'bg': '#d4edda',
                'text': '#155724',
                'icon': '✅'
            },
            'WARNING': {
                'primary': '#ffc107',
                'gradient': 'linear-gradient(135deg, #ffc107, #fd7e14)',
                'bg': '#fff3cd',
                'text': '#856404',
                'icon': '⚠️'
            },
            'POSSIBLE_NAOH_ISSUE': {
                'primary': '#fd7e14',
                'gradient': 'linear-gradient(135deg, #fd7e14, #dc3545)',
                'bg': '#ffe5d0',
                'text': '#8a4000',
                'icon': '🧪'
            },
            'FAIL': {
                'primary': '#dc3545',
                'gradient': 'linear-gradient(135deg, #dc3545, #c82333)',
                'bg': '#f8d7da',
                'text': '#721c24',
                'icon': '❌'
            },
            'UNKNOWN': {
                'primary': '#6c757d',
                'gradient': 'linear-gradient(135deg, #6c757d, #495057)',
                'bg': '#e2e3e5',
                'text': '#383d41',
                'icon': '❓'
            }
        }
        return status_colors.get(status, status_colors['UNKNOWN'])

    def generate_dashboard(self) -> str:
        """Generate the NaOH quality dashboard HTML."""
        print("[NAOH-DASHBOARD] Generating dashboard...")

        if not self.naoh_data:
            return self._generate_no_data_html()

        status = self.naoh_data.get('status', 'UNKNOWN')
        confidence = self.naoh_data.get('confidence', 0)
        indicators = self.naoh_data.get('indicators', [])
        affected_samples = self.naoh_data.get('affected_samples', [])
        batch_affected = self.naoh_data.get('batch_affected', False)
        recommendations = self.naoh_data.get('recommendations', [])
        details = self.naoh_data.get('details', {})

        sample_results = details.get('sample_results', [])
        batch_stats = details.get('batch_statistics', {})

        status_colors = self.get_status_color(status)

        # Prepare sample data for visualization
        sample_data_js = json.dumps(sample_results)

        # Calculate summary statistics
        n_samples = len(sample_results)
        n_ok = sum(1 for s in sample_results if s.get('status') == 'OK')
        n_issues = sum(1 for s in sample_results if s.get('status') == 'POSSIBLE_NAOH_ISSUE')
        n_fail = sum(1 for s in sample_results if s.get('status') == 'FAIL')

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NaOH Quality Analysis Dashboard</title>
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
        .header .timestamp {{
            color: #888;
            font-size: 0.9em;
        }}
        .nav-links {{
            display: flex;
            gap: 15px;
            justify-content: center;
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

        /* Status Banner */
        .status-banner {{
            background: {status_colors['gradient']};
            border-radius: 15px;
            padding: 30px;
            margin-bottom: 25px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 20px;
        }}
        .status-main {{
            display: flex;
            align-items: center;
            gap: 20px;
        }}
        .status-icon {{
            font-size: 4em;
        }}
        .status-text h2 {{
            font-size: 2em;
            margin-bottom: 5px;
        }}
        .status-text .confidence {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        .status-details {{
            text-align: right;
        }}
        .status-details .batch-warning {{
            background: rgba(0,0,0,0.2);
            padding: 10px 20px;
            border-radius: 20px;
            font-weight: bold;
        }}

        /* Grid Layout */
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
            font-size: 1.3em;
        }}
        .card.full-width {{
            grid-column: 1 / -1;
        }}

        /* Summary Stats */
        .summary-stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}
        .stat-box {{
            background: rgba(255,255,255,0.05);
            padding: 20px;
            border-radius: 12px;
            text-align: center;
        }}
        .stat-box .value {{
            font-size: 2.2em;
            font-weight: bold;
            background: linear-gradient(90deg, #00d4ff, #7b2cbf);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .stat-box .value.warning {{
            background: linear-gradient(90deg, #ffc107, #fd7e14);
            -webkit-background-clip: text;
        }}
        .stat-box .value.danger {{
            background: linear-gradient(90deg, #dc3545, #c82333);
            -webkit-background-clip: text;
        }}
        .stat-box .value.success {{
            background: linear-gradient(90deg, #28a745, #20c997);
            -webkit-background-clip: text;
        }}
        .stat-box .label {{
            font-size: 0.85em;
            color: #888;
            margin-top: 8px;
        }}

        /* BeadChip Visualization */
        .chip-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 8px;
            max-width: 450px;
            margin: 0 auto;
        }}
        .chip-well {{
            aspect-ratio: 1.2;
            border-radius: 10px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            font-size: 0.75em;
            cursor: pointer;
            transition: all 0.3s ease;
            border: 2px solid transparent;
            padding: 8px;
        }}
        .chip-well:hover {{
            transform: scale(1.05);
            border-color: #00d4ff;
            box-shadow: 0 0 20px rgba(0,212,255,0.3);
        }}
        .chip-well.ok {{
            background: linear-gradient(135deg, #28a745, #20c997);
        }}
        .chip-well.warning {{
            background: linear-gradient(135deg, #ffc107, #fd7e14);
            color: #000;
        }}
        .chip-well.issue {{
            background: linear-gradient(135deg, #fd7e14, #dc3545);
        }}
        .chip-well.fail {{
            background: linear-gradient(135deg, #dc3545, #c82333);
        }}
        .chip-well.unknown {{
            background: linear-gradient(135deg, #6c757d, #495057);
        }}
        .chip-well .pos {{
            font-weight: bold;
            font-size: 1.1em;
        }}
        .chip-well .intensity {{
            font-size: 0.9em;
            opacity: 0.9;
        }}
        .chip-well .failed {{
            font-size: 0.85em;
            opacity: 0.8;
        }}

        /* Legend */
        .legend {{
            display: flex;
            gap: 20px;
            justify-content: center;
            margin-top: 20px;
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

        /* Indicators & Recommendations */
        .indicator-list, .recommendation-list {{
            list-style: none;
        }}
        .indicator-list li, .recommendation-list li {{
            padding: 12px 15px;
            margin-bottom: 10px;
            border-radius: 8px;
            display: flex;
            align-items: flex-start;
            gap: 12px;
        }}
        .indicator-list li {{
            background: rgba(220, 53, 69, 0.15);
            border-left: 4px solid #dc3545;
        }}
        .indicator-list li.warning {{
            background: rgba(255, 193, 7, 0.15);
            border-left-color: #ffc107;
        }}
        .recommendation-list li {{
            background: rgba(0, 212, 255, 0.1);
            border-left: 4px solid #00d4ff;
        }}
        .recommendation-list li.critical {{
            background: rgba(220, 53, 69, 0.15);
            border-left-color: #dc3545;
        }}
        .indicator-icon, .rec-icon {{
            font-size: 1.3em;
        }}

        /* Plot Container */
        .plot-container {{
            width: 100%;
            height: 350px;
        }}

        /* Table Styles */
        .table-container {{
            max-height: 400px;
            overflow-y: auto;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        th {{
            background: rgba(255,255,255,0.05);
            position: sticky;
            top: 0;
            font-weight: 600;
        }}
        .status-badge {{
            padding: 4px 12px;
            border-radius: 15px;
            font-size: 0.85em;
            font-weight: bold;
        }}
        .status-badge.ok {{ background: #28a745; color: white; }}
        .status-badge.warning {{ background: #ffc107; color: #000; }}
        .status-badge.issue {{ background: #fd7e14; color: white; }}
        .status-badge.fail {{ background: #dc3545; color: white; }}

        /* Thresholds Reference */
        .threshold-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }}
        .threshold-item {{
            background: rgba(255,255,255,0.03);
            padding: 15px;
            border-radius: 8px;
            border-left: 3px solid #00d4ff;
        }}
        .threshold-item .name {{
            font-size: 0.9em;
            color: #888;
            margin-bottom: 5px;
        }}
        .threshold-item .value {{
            font-size: 1.2em;
            font-weight: bold;
            color: #00d4ff;
        }}
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="header">
            <h1>🧪 NaOH Quality Analysis Dashboard</h1>
            <p class="timestamp">Generiert: {self.timestamp}</p>
            <div class="nav-links">
                <a href="comprehensive_dashboard.html" class="nav-link">Haupt-Dashboard</a>
                <a href="internal_controls_dashboard.html" class="nav-link">Internal Controls</a>
                <a href="cluster_plots/cluster_plots_dashboard.html" class="nav-link">Cluster Plots</a>
            </div>
        </div>

        <!-- Status Banner -->
        <div class="status-banner">
            <div class="status-main">
                <span class="status-icon">{status_colors['icon']}</span>
                <div class="status-text">
                    <h2>NaOH Status: {status}</h2>
                    <span class="confidence">Konfidenz: {confidence*100:.0f}%</span>
                </div>
            </div>
            <div class="status-details">
                {f'<div class="batch-warning">⚠️ BATCH-WEITES PROBLEM</div>' if batch_affected else ''}
                <div style="margin-top: 10px;">
                    {len(affected_samples)} von {n_samples} Samples betroffen
                </div>
            </div>
        </div>

        <!-- Summary Statistics -->
        <div class="card full-width" style="margin-bottom: 25px;">
            <div class="card-title"><span class="icon">📊</span> Batch-Statistiken</div>
            <div class="summary-stats">
                <div class="stat-box">
                    <div class="value">{n_samples}</div>
                    <div class="label">Samples Total</div>
                </div>
                <div class="stat-box">
                    <div class="value success">{n_ok}</div>
                    <div class="label">Samples OK</div>
                </div>
                <div class="stat-box">
                    <div class="value warning">{n_issues}</div>
                    <div class="label">Mögliche Probleme</div>
                </div>
                <div class="stat-box">
                    <div class="value danger">{n_fail}</div>
                    <div class="label">Fehlgeschlagen</div>
                </div>
                <div class="stat-box">
                    <div class="value">{batch_stats.get('batch_mean_intensity', 0):,.0f}</div>
                    <div class="label">Ø Intensität</div>
                </div>
                <div class="stat-box">
                    <div class="value {'danger' if batch_stats.get('batch_mean_failed_fraction', 0) > 0.10 else 'warning' if batch_stats.get('batch_mean_failed_fraction', 0) > 0.05 else ''}">{batch_stats.get('batch_mean_failed_fraction', 0)*100:.1f}%</div>
                    <div class="label">Ø Failed Probes</div>
                </div>
                <div class="stat-box">
                    <div class="value">{batch_stats.get('failed_fraction_cv', 0):.3f}</div>
                    <div class="label">Failed CV</div>
                </div>
                <div class="stat-box">
                    <div class="value {'danger' if batch_stats.get('uniform_failure_detected', False) else ''}">{('JA' if batch_stats.get('uniform_failure_detected', False) else 'NEIN')}</div>
                    <div class="label">Uniformes Problem</div>
                </div>
            </div>
        </div>

        <div class="grid">
            <!-- BeadChip Visualization -->
            <div class="card">
                <div class="card-title"><span class="icon">🔬</span> BeadChip NaOH-Status</div>
                <div class="chip-grid" id="chipGrid">
                    {self._generate_chip_html(sample_results)}
                </div>
                <div class="legend">
                    <div class="legend-item">
                        <div class="legend-color" style="background: linear-gradient(135deg, #28a745, #20c997);"></div>
                        <span>OK</span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-color" style="background: linear-gradient(135deg, #fd7e14, #dc3545);"></div>
                        <span>Mögliches Problem</span>
                    </div>
                    <div class="legend-item">
                        <div class="legend-color" style="background: linear-gradient(135deg, #dc3545, #c82333);"></div>
                        <span>Fehlgeschlagen</span>
                    </div>
                </div>
            </div>

            <!-- Indicators -->
            <div class="card">
                <div class="card-title"><span class="icon">🚨</span> Erkannte Probleme</div>
                {self._generate_indicators_html(indicators)}
            </div>

            <!-- Intensity Distribution -->
            <div class="card">
                <div class="card-title"><span class="icon">📈</span> Intensitätsverteilung</div>
                <div class="plot-container" id="intensityPlot"></div>
            </div>

            <!-- Failed Fraction Distribution -->
            <div class="card">
                <div class="card-title"><span class="icon">📉</span> Failed Probe Anteil</div>
                <div class="plot-container" id="failedPlot"></div>
            </div>

            <!-- Recommendations -->
            <div class="card full-width">
                <div class="card-title"><span class="icon">💡</span> Empfehlungen</div>
                {self._generate_recommendations_html(recommendations)}
            </div>

            <!-- Sample Details Table -->
            <div class="card full-width">
                <div class="card-title"><span class="icon">📋</span> Sample-Details</div>
                <div class="table-container">
                    <table>
                        <thead>
                            <tr>
                                <th>Sample</th>
                                <th>Status</th>
                                <th>Ø Intensität</th>
                                <th>Staining Ctrl</th>
                                <th>Hyb Ctrl</th>
                                <th>Failed %</th>
                                <th>Beads</th>
                                <th>Gründe</th>
                            </tr>
                        </thead>
                        <tbody>
                            {self._generate_sample_table_rows(sample_results)}
                        </tbody>
                    </table>
                </div>
            </div>

            <!-- Thresholds Reference -->
            <div class="card full-width">
                <div class="card-title"><span class="icon">📏</span> Schwellenwerte (Referenz)</div>
                <div class="threshold-grid">
                    <div class="threshold-item">
                        <div class="name">Min. Mittlere Intensität</div>
                        <div class="value">&gt; 5,000</div>
                    </div>
                    <div class="threshold-item">
                        <div class="name">Min. Staining Control</div>
                        <div class="value">&gt; 8,000</div>
                    </div>
                    <div class="threshold-item">
                        <div class="name">Min. Hybridization Control</div>
                        <div class="value">&gt; 4,000</div>
                    </div>
                    <div class="threshold-item">
                        <div class="name">Max. Failed Fraction (Warning)</div>
                        <div class="value">&lt; 5%</div>
                    </div>
                    <div class="threshold-item">
                        <div class="name">Max. Failed Fraction (Fail)</div>
                        <div class="value">&lt; 15%</div>
                    </div>
                    <div class="threshold-item">
                        <div class="name">Low Probe Intensity</div>
                        <div class="value">&lt; 1,000</div>
                    </div>
                    <div class="threshold-item">
                        <div class="name">Batch-Effekt Schwelle</div>
                        <div class="value">&gt; 70% Samples</div>
                    </div>
                    <div class="threshold-item">
                        <div class="name">Uniform Failure CV</div>
                        <div class="value">&lt; 0.20</div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        // Sample data for plots
        var sampleData = {sample_data_js};

        // Intensity Distribution Plot
        if (sampleData.length > 0) {{
            var intensityTrace = {{
                x: sampleData.map(s => s.sample_id.split('_').pop()),
                y: sampleData.map(s => s.mean_intensity),
                type: 'bar',
                marker: {{
                    color: sampleData.map(s =>
                        s.status === 'OK' ? '#28a745' :
                        s.status === 'POSSIBLE_NAOH_ISSUE' ? '#fd7e14' : '#dc3545'
                    )
                }},
                hovertemplate: '%{{x}}<br>Intensität: %{{y:,.0f}}<extra></extra>'
            }};

            // Add threshold line
            var thresholdLine = {{
                x: sampleData.map(s => s.sample_id.split('_').pop()),
                y: sampleData.map(() => 5000),
                type: 'scatter',
                mode: 'lines',
                name: 'Min. Schwelle',
                line: {{ color: '#ff6b6b', dash: 'dash', width: 2 }}
            }};

            var intensityLayout = {{
                xaxis: {{ title: 'Sample', color: '#e0e0e0', tickangle: 45, gridcolor: 'rgba(255,255,255,0.1)' }},
                yaxis: {{ title: 'Mittlere Intensität', color: '#e0e0e0', gridcolor: 'rgba(255,255,255,0.1)' }},
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                font: {{ color: '#e0e0e0' }},
                showlegend: true,
                legend: {{ orientation: 'h', y: 1.1 }},
                margin: {{ l: 60, r: 20, t: 40, b: 100 }}
            }};

            Plotly.newPlot('intensityPlot', [intensityTrace, thresholdLine], intensityLayout, {{responsive: true}});

            // Failed Fraction Plot
            var failedTrace = {{
                x: sampleData.map(s => s.sample_id.split('_').pop()),
                y: sampleData.map(s => s.failed_fraction * 100),
                type: 'bar',
                marker: {{
                    color: sampleData.map(s =>
                        s.failed_fraction < 0.05 ? '#28a745' :
                        s.failed_fraction < 0.15 ? '#fd7e14' : '#dc3545'
                    )
                }},
                hovertemplate: '%{{x}}<br>Failed: %{{y:.1f}}%<extra></extra>'
            }};

            // Threshold lines for failed fraction
            var warnLine = {{
                x: sampleData.map(s => s.sample_id.split('_').pop()),
                y: sampleData.map(() => 5),
                type: 'scatter',
                mode: 'lines',
                name: 'Warning (5%)',
                line: {{ color: '#ffc107', dash: 'dash', width: 2 }}
            }};

            var failLine = {{
                x: sampleData.map(s => s.sample_id.split('_').pop()),
                y: sampleData.map(() => 15),
                type: 'scatter',
                mode: 'lines',
                name: 'Fail (15%)',
                line: {{ color: '#dc3545', dash: 'dash', width: 2 }}
            }};

            var failedLayout = {{
                xaxis: {{ title: 'Sample', color: '#e0e0e0', tickangle: 45, gridcolor: 'rgba(255,255,255,0.1)' }},
                yaxis: {{ title: 'Failed Probes (%)', color: '#e0e0e0', gridcolor: 'rgba(255,255,255,0.1)' }},
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'rgba(0,0,0,0)',
                font: {{ color: '#e0e0e0' }},
                showlegend: true,
                legend: {{ orientation: 'h', y: 1.1 }},
                margin: {{ l: 60, r: 20, t: 40, b: 100 }}
            }};

            Plotly.newPlot('failedPlot', [failedTrace, warnLine, failLine], failedLayout, {{responsive: true}});
        }}
    </script>
</body>
</html>'''

        return html

    def _generate_chip_html(self, sample_results: List[Dict]) -> str:
        """Generate BeadChip visualization HTML."""
        if not sample_results:
            return '<p style="text-align:center; color:#888;">Keine Sample-Daten verfügbar</p>'

        # Create position lookup
        position_data = {}
        for sample in sample_results:
            sample_id = sample.get('sample_id', '')
            # Extract position from sample name (e.g., 208638430166_R01C01)
            parts = sample_id.split('_')
            if len(parts) >= 2:
                pos = parts[-1]
                if pos.startswith('R') and 'C' in pos:
                    try:
                        row = int(pos[1:pos.index('C')])
                        col = int(pos[pos.index('C')+1:])
                        position_data[(row, col)] = sample
                    except ValueError:
                        pass

        # Generate 12x2 grid
        html = ""
        for row in range(1, 13):
            for col in range(1, 3):
                sample = position_data.get((row, col))
                pos = f"R{row:02d}C{col:02d}"

                if sample:
                    status = sample.get('status', 'UNKNOWN')
                    intensity = sample.get('mean_intensity', 0)
                    failed = sample.get('failed_fraction', 0) * 100

                    status_class = 'ok' if status == 'OK' else 'issue' if status == 'POSSIBLE_NAOH_ISSUE' else 'fail' if status == 'FAIL' else 'unknown'

                    html += f'''
                    <div class="chip-well {status_class}" title="{sample.get('sample_id', pos)}">
                        <div class="pos">{pos}</div>
                        <div class="intensity">{intensity/1000:.1f}k</div>
                        <div class="failed">{failed:.1f}% fail</div>
                    </div>'''
                else:
                    html += f'''
                    <div class="chip-well unknown">
                        <div class="pos">{pos}</div>
                        <div class="intensity">-</div>
                        <div class="failed">-</div>
                    </div>'''

        return html

    def _generate_indicators_html(self, indicators: List[str]) -> str:
        """Generate indicators list HTML."""
        if not indicators:
            return '<p style="color: #28a745; padding: 20px; text-align: center;">✅ Keine Probleme erkannt</p>'

        html = '<ul class="indicator-list">'
        for indicator in indicators:
            is_warning = 'WARNING' in indicator.upper() or 'LOW' in indicator.upper()
            html += f'''
            <li class="{'warning' if is_warning else ''}">
                <span class="indicator-icon">{'⚠️' if is_warning else '🚨'}</span>
                <span>{indicator}</span>
            </li>'''
        html += '</ul>'
        return html

    def _generate_recommendations_html(self, recommendations: List[str]) -> str:
        """Generate recommendations list HTML."""
        if not recommendations:
            return '<p style="color: #888; padding: 20px; text-align: center;">Keine Empfehlungen</p>'

        html = '<ul class="recommendation-list">'
        for rec in recommendations:
            is_critical = 'KRITISCH' in rec.upper() or 'SOFORT' in rec.upper()
            html += f'''
            <li class="{'critical' if is_critical else ''}">
                <span class="rec-icon">{'🔴' if is_critical else '💡'}</span>
                <span>{rec}</span>
            </li>'''
        html += '</ul>'
        return html

    def _generate_sample_table_rows(self, sample_results: List[Dict]) -> str:
        """Generate sample details table rows."""
        if not sample_results:
            return '<tr><td colspan="8" style="text-align:center;">Keine Sample-Daten</td></tr>'

        html = ""
        for sample in sample_results:
            sample_id = sample.get('sample_id', '-')
            sample_short = sample_id.split('_')[-1] if '_' in sample_id else sample_id
            status = sample.get('status', 'UNKNOWN')
            intensity = sample.get('mean_intensity', 0)
            staining = sample.get('staining_mean', 0)
            hyb = sample.get('hyb_mean', 0)
            failed = sample.get('failed_fraction', 0) * 100
            n_beads = sample.get('n_beads', 0)
            reasons = ', '.join(sample.get('reasons', [])) or '-'

            status_class = 'ok' if status == 'OK' else 'issue' if status == 'POSSIBLE_NAOH_ISSUE' else 'fail'

            # Format values, handle NaN
            staining_str = f"{staining:,.0f}" if staining and staining == staining else "N/A"
            hyb_str = f"{hyb:,.0f}" if hyb and hyb == hyb else "N/A"

            html += f'''
            <tr>
                <td>{sample_short}</td>
                <td><span class="status-badge {status_class}">{status}</span></td>
                <td>{intensity:,.0f}</td>
                <td>{staining_str}</td>
                <td>{hyb_str}</td>
                <td>{failed:.2f}%</td>
                <td>{n_beads:,}</td>
                <td style="font-size: 0.85em; max-width: 200px; overflow: hidden; text-overflow: ellipsis;">{reasons}</td>
            </tr>'''

        return html

    def _generate_no_data_html(self) -> str:
        """Generate HTML for when no data is available."""
        return f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>NaOH Quality Dashboard - No Data</title>
    <style>
        body {{
            font-family: 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #1a1a2e, #16213e);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #e0e0e0;
        }}
        .message {{
            text-align: center;
            padding: 50px;
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
        }}
        .icon {{ font-size: 4em; margin-bottom: 20px; }}
        h1 {{ margin-bottom: 15px; }}
        a {{ color: #00d4ff; }}
    </style>
</head>
<body>
    <div class="message">
        <div class="icon">📊</div>
        <h1>Keine NaOH-Analysedaten verfügbar</h1>
        <p>Die NaOH-Qualitätsanalyse wurde noch nicht durchgeführt oder die Ergebnisse wurden nicht gefunden.</p>
        <p style="margin-top: 20px;"><a href="comprehensive_dashboard.html">Zurück zum Haupt-Dashboard</a></p>
    </div>
</body>
</html>'''

    def run(self):
        """Generate the NaOH dashboard."""
        print("="*70)
        print("STEP 14: NAOH QUALITY DASHBOARD GENERATOR")
        print("="*70)

        # Load data
        self.load_data()

        # Generate dashboard
        html = self.generate_dashboard()

        # Save to file
        output_path = self.output_dir / "naoh_quality_dashboard.html"
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)

        print(f"\n[NAOH-DASHBOARD] Dashboard saved: {output_path}")
        print("="*70)

        return output_path


def main():
    parser = argparse.ArgumentParser(description='Generate NaOH Quality Analysis Dashboard')
    parser.add_argument('--output-dir', default='/data/output', help='Output directory with analysis results')
    args = parser.parse_args()

    generator = NaOHDashboardGenerator(args.output_dir)
    generator.run()


if __name__ == '__main__':
    main()
