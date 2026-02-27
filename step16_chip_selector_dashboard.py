#!/usr/bin/env python3
"""
Step 16: Chip Selector Dashboard
Creates a main dashboard that shows all analyzed chips and allows chip selection.
Opens automatically after analysis completes.
"""

import argparse
import json
import logging
import os
import sys
import webbrowser
import platform
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


def detect_chips(output_dir: Path, idat_dir: Path = None) -> List[Dict]:
    """Detect all analyzed chips from output directory structure."""

    chips = []

    # Check for chip subdirectories in output
    for item in output_dir.iterdir():
        if item.is_dir() and item.name.startswith('chip'):
            chip_info = analyze_chip_output(item)
            if chip_info:
                chips.append(chip_info)

    # If no chip subdirs, treat output_dir as single chip
    if not chips:
        chip_info = analyze_chip_output(output_dir)
        if chip_info:
            chip_info['name'] = 'Main Analysis'
            chips.append(chip_info)

    return chips


def analyze_chip_output(chip_dir: Path) -> Optional[Dict]:
    """Analyze a single chip output directory."""

    chip_info = {
        'name': chip_dir.name,
        'path': str(chip_dir),
        'dashboards': {},
        'reports': {},
        'stats': {}
    }

    # Find dashboards
    dashboard_files = [
        ('comprehensive', 'comprehensive_dashboard.html'),
        ('controls', 'internal_controls_dashboard.html'),
        ('naoh', 'naoh_quality_dashboard.html'),
        ('cluster_plots', 'cluster_plots/cluster_plots_dashboard.html'),
        ('reagent', 'reagent_quality/reagent_quality_dashboard.html'),
    ]

    for key, filename in dashboard_files:
        path = chip_dir / filename
        if path.exists():
            chip_info['dashboards'][key] = str(path)

    # Find reports
    report_files = [
        ('final_report', 'reports/final_report.json'),
        ('quality_metrics', 'reports/quality_metrics.json'),
        ('snp_results', 'snp_analysis/snp_results.csv'),
    ]

    for key, filename in report_files:
        path = chip_dir / filename
        if path.exists():
            chip_info['reports'][key] = str(path)

    # Get statistics if available
    final_report_path = chip_dir / 'reports' / 'final_report.json'
    if final_report_path.exists():
        try:
            with open(final_report_path, 'r') as f:
                report = json.load(f)
            chip_info['stats'] = {
                'samples': report.get('total_samples', 0),
                'snps': report.get('total_snps', 0),
                'call_rate': report.get('overall_call_rate', 0),
                'status': report.get('overall_status', 'Unknown')
            }
        except:
            pass

    # Check if we found anything useful
    if chip_info['dashboards'] or chip_info['reports']:
        return chip_info

    return None


def generate_chip_selector_dashboard(chips: List[Dict], output_dir: Path) -> Path:
    """Generate main chip selector HTML dashboard."""

    # Create chip cards
    chip_cards_html = ""

    for i, chip in enumerate(chips):
        status = chip.get('stats', {}).get('status', 'Complete')
        status_class = 'pass' if status in ['PASS', 'Complete', 'Unknown'] else ('warning' if status == 'WARNING' else 'fail')

        samples = chip.get('stats', {}).get('samples', '-')
        snps = chip.get('stats', {}).get('snps', '-')
        call_rate = chip.get('stats', {}).get('call_rate', '-')
        if isinstance(call_rate, (int, float)):
            call_rate = f"{call_rate:.1f}%"

        # Dashboard links
        dashboard_links = ""
        dashboard_mapping = {
            'comprehensive': ('📊', 'Comprehensive Dashboard'),
            'controls': ('🔬', 'Internal Controls'),
            'cluster_plots': ('📈', 'Cluster Plots'),
            'reagent': ('🧪', 'Reagent Quality'),
            'naoh': ('⚗️', 'NaOH Analysis'),
        }

        for key, (icon, label) in dashboard_mapping.items():
            if key in chip.get('dashboards', {}):
                path = chip['dashboards'][key]
                # Convert to relative path for web
                dashboard_links += f'<a href="file:///{path}" target="_blank" class="dashboard-link">{icon} {label}</a>'

        chip_cards_html += f'''
        <div class="chip-card {status_class}">
            <div class="chip-header">
                <span class="chip-number">Chip {i+1}</span>
                <span class="chip-name">{chip['name']}</span>
                <span class="status-badge {status_class}">{status}</span>
            </div>
            <div class="chip-stats">
                <div class="stat">
                    <span class="stat-value">{samples}</span>
                    <span class="stat-label">Samples</span>
                </div>
                <div class="stat">
                    <span class="stat-value">{snps if snps != '-' else '-'}</span>
                    <span class="stat-label">SNPs</span>
                </div>
                <div class="stat">
                    <span class="stat-value">{call_rate}</span>
                    <span class="stat-label">Call Rate</span>
                </div>
            </div>
            <div class="dashboard-links">
                {dashboard_links if dashboard_links else '<span class="no-dashboards">No dashboards available</span>'}
            </div>
        </div>
        '''

    html_content = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NovoScreen SNP Analysis - Chip Selector</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
            color: #e0e0e0;
            min-height: 100vh;
            padding: 30px;
        }}
        .container {{ max-width: 1400px; margin: 0 auto; }}

        .header {{
            text-align: center;
            margin-bottom: 40px;
            padding: 30px;
            background: rgba(255,255,255,0.05);
            border-radius: 20px;
            border: 1px solid rgba(255,255,255,0.1);
        }}
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
            background: linear-gradient(90deg, #00d4ff, #7c3aed);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .header p {{ color: #888; font-size: 1.1em; }}

        .summary-bar {{
            display: flex;
            justify-content: center;
            gap: 40px;
            margin-bottom: 40px;
            padding: 20px;
            background: rgba(255,255,255,0.03);
            border-radius: 15px;
        }}
        .summary-item {{
            text-align: center;
        }}
        .summary-value {{
            font-size: 2.5em;
            font-weight: bold;
            color: #00d4ff;
        }}
        .summary-label {{ color: #888; font-size: 0.9em; }}

        .chips-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
            gap: 25px;
        }}

        .chip-card {{
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 25px;
            border-left: 5px solid #4ade80;
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        .chip-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 15px 40px rgba(0,0,0,0.4);
        }}
        .chip-card.warning {{ border-left-color: #fbbf24; }}
        .chip-card.fail {{ border-left-color: #f87171; }}

        .chip-header {{
            display: flex;
            align-items: center;
            gap: 15px;
            margin-bottom: 20px;
        }}
        .chip-number {{
            background: linear-gradient(135deg, #7c3aed, #00d4ff);
            color: white;
            padding: 8px 15px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 0.9em;
        }}
        .chip-name {{
            font-size: 1.3em;
            font-weight: bold;
            color: #fff;
            flex-grow: 1;
        }}
        .status-badge {{
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.8em;
            font-weight: bold;
        }}
        .status-badge.pass {{ background: rgba(74,222,128,0.2); color: #4ade80; }}
        .status-badge.warning {{ background: rgba(251,191,36,0.2); color: #fbbf24; }}
        .status-badge.fail {{ background: rgba(248,113,113,0.2); color: #f87171; }}

        .chip-stats {{
            display: flex;
            justify-content: space-around;
            margin-bottom: 20px;
            padding: 15px;
            background: rgba(0,0,0,0.2);
            border-radius: 10px;
        }}
        .stat {{ text-align: center; }}
        .stat-value {{
            font-size: 1.5em;
            font-weight: bold;
            color: #00d4ff;
        }}
        .stat-label {{ color: #888; font-size: 0.8em; }}

        .dashboard-links {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }}
        .dashboard-link {{
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 8px 15px;
            background: rgba(255,255,255,0.1);
            border-radius: 8px;
            color: #e0e0e0;
            text-decoration: none;
            font-size: 0.85em;
            transition: background 0.2s;
        }}
        .dashboard-link:hover {{
            background: rgba(0,212,255,0.2);
            color: #00d4ff;
        }}
        .no-dashboards {{
            color: #666;
            font-style: italic;
        }}

        .footer {{
            text-align: center;
            margin-top: 40px;
            padding: 20px;
            color: #666;
            font-size: 0.85em;
        }}

        @media (max-width: 500px) {{
            .chips-grid {{ grid-template-columns: 1fr; }}
            .chip-stats {{ flex-direction: column; gap: 10px; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🧬 NovoScreen SNP Analysis</h1>
            <p>Chip Selection Dashboard - Wählen Sie einen Chip zur detaillierten Analyse</p>
        </div>

        <div class="summary-bar">
            <div class="summary-item">
                <div class="summary-value">{len(chips)}</div>
                <div class="summary-label">Chips Analyzed</div>
            </div>
            <div class="summary-item">
                <div class="summary-value">{sum(c.get('stats', {}).get('samples', 0) for c in chips if isinstance(c.get('stats', {}).get('samples', 0), int))}</div>
                <div class="summary-label">Total Samples</div>
            </div>
            <div class="summary-item">
                <div class="summary-value">{datetime.now().strftime('%d.%m.%Y')}</div>
                <div class="summary-label">Analysis Date</div>
            </div>
        </div>

        <div class="chips-grid">
            {chip_cards_html if chip_cards_html else '<div class="chip-card"><p>Keine Chips gefunden</p></div>'}
        </div>

        <div class="footer">
            NovoScreen SNP Analysis Pipeline | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>
</body>
</html>'''

    # Save dashboard
    dashboard_path = output_dir / 'chip_selector.html'
    with open(dashboard_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    logger.info(f"Chip selector dashboard saved to: {dashboard_path}")
    return dashboard_path


def open_dashboard(dashboard_path: Path):
    """Open the dashboard in the default browser."""

    try:
        # Convert to proper file URL
        if platform.system() == 'Windows':
            # Use start command on Windows
            os.startfile(str(dashboard_path))
        elif platform.system() == 'Darwin':
            subprocess.run(['open', str(dashboard_path)])
        else:
            subprocess.run(['xdg-open', str(dashboard_path)])

        logger.info(f"Dashboard opened in browser: {dashboard_path}")
        return True
    except Exception as e:
        logger.warning(f"Could not open dashboard automatically: {e}")
        logger.info(f"Please open manually: {dashboard_path}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Chip Selector Dashboard Generator')
    parser.add_argument('--output-dir', type=str, default='/data/output',
                        help='Output directory containing analysis results')
    parser.add_argument('--idat-dir', type=str, default='/data/idats',
                        help='IDAT directory (for chip detection)')
    parser.add_argument('--open', action='store_true', default=True,
                        help='Open dashboard in browser after generation')
    parser.add_argument('--no-open', action='store_true',
                        help='Do not open dashboard automatically')

    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    idat_dir = Path(args.idat_dir) if args.idat_dir else None

    logger.info("=" * 60)
    logger.info("CHIP SELECTOR DASHBOARD GENERATOR")
    logger.info("=" * 60)
    logger.info(f"Output Directory: {output_dir}")

    # Detect chips
    logger.info("Detecting analyzed chips...")
    chips = detect_chips(output_dir, idat_dir)
    logger.info(f"Found {len(chips)} chip(s)")

    for chip in chips:
        logger.info(f"  - {chip['name']}: {len(chip.get('dashboards', {}))} dashboards")

    # Generate dashboard
    logger.info("Generating chip selector dashboard...")
    dashboard_path = generate_chip_selector_dashboard(chips, output_dir)

    # Open dashboard
    if args.open and not args.no_open:
        logger.info("Opening dashboard in browser...")
        open_dashboard(dashboard_path)

    logger.info("")
    logger.info("=" * 60)
    logger.info("DASHBOARD GENERATION COMPLETE")
    logger.info("=" * 60)
    logger.info(f"Dashboard: {dashboard_path}")

    return 0


if __name__ == '__main__':
    sys.exit(main())
