#!/usr/bin/env python3
"""
Generate Multi-Chip Dashboard System - VOLLSTÄNDIG

Creates:
1. Main chip selector dashboard (index.html)
2. Per-chip comprehensive dashboards with ALL results
3. Per-chip internal controls dashboards
4. All 24 positions per chip evaluated
5. Complete navigation between all dashboards

Author: NovoScreen Pipeline
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import pandas as pd
import numpy as np

class MultiChipDashboardGenerator:
    """Generates complete dashboards for all chips with all 24 positions."""

    # All 24 positions on a chip
    ALL_POSITIONS = [f"R{r:02d}C{c:02d}" for r in range(1, 13) for c in range(1, 3)]

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.chips = {}  # chip_id -> full data
        self.internal_controls_data = None
        self.cnv_data = None
        self.hwe_data = None
        self.pca_data = None
        self.shift_data = None

    def load_data(self):
        """Load ALL analysis data and organize by chip."""
        print("="*70)
        print("MULTI-CHIP DASHBOARD GENERATOR - VOLLSTÄNDIG")
        print("="*70)

        # 1. Load SNP results
        snp_path = self.output_dir / "snp_results.csv"
        if snp_path.exists():
            print(f"\n[1/6] Loading SNP results...")
            self._load_snp_data(snp_path)

        # 2. Load CNV data
        cnv_path = self.output_dir / "cnv_analysis" / "cnv_analysis.json"
        if cnv_path.exists():
            print(f"[2/6] Loading CNV analysis...")
            with open(cnv_path, 'r') as f:
                self.cnv_data = json.load(f)
            print(f"    {len(self.cnv_data.get('cnv_events', []))} CNV events loaded")

        # 3. Load HWE data
        hwe_path = self.output_dir / "hwe_analysis" / "hwe_analysis.json"
        if hwe_path.exists():
            print(f"[3/6] Loading HWE analysis...")
            with open(hwe_path, 'r') as f:
                self.hwe_data = json.load(f)
            print(f"    HWE data loaded")

        # 4. Load PCA data
        pca_path = self.output_dir / "pca_analysis" / "pca_analysis.json"
        if pca_path.exists():
            print(f"[4/6] Loading PCA analysis...")
            with open(pca_path, 'r') as f:
                self.pca_data = json.load(f)
            print(f"    {self.pca_data.get('n_samples', 0)} samples in PCA")

        # 5. Load Internal Controls
        ic_path = self.output_dir / "internal_controls" / "internal_control_analysis.json"
        if ic_path.exists():
            print(f"[5/6] Loading internal controls...")
            with open(ic_path, 'r') as f:
                self.internal_controls_data = json.load(f)
            print(f"    Internal controls loaded")

        # 6. Load shift cause analysis
        shift_path = self.output_dir / "shift_cause_analysis" / "shift_cause_analysis.json"
        if shift_path.exists():
            print(f"[6/6] Loading shift cause analysis...")
            with open(shift_path, 'r') as f:
                self.shift_data = json.load(f)
            print(f"    Shift analysis loaded")

        # Ensure all 24 positions exist for each chip
        print(f"\n[INFO] Ensuring all 24 positions per chip...")
        for chip_id in self.chips:
            self._ensure_all_positions(chip_id)

        print(f"\n[SUMMARY] {len(self.chips)} Chips loaded:")
        for chip_id in sorted(self.chips.keys()):
            chip = self.chips[chip_id]
            n_with_data = len([p for p in chip['positions'] if chip['positions'][p]['has_data']])
            print(f"    {chip_id}: {n_with_data}/24 mit Daten, {24-n_with_data}/24 ohne Daten")

    def _load_snp_data(self, snp_path: Path):
        """Load and process SNP results by chip."""
        df = pd.read_csv(snp_path, low_memory=False)
        print(f"    {len(df):,} total measurements")

        # Initialize chips
        for sample in df['sample'].unique():
            parts = sample.rsplit('_', 1)
            if len(parts) == 2:
                chip_id, position = parts
                if chip_id not in self.chips:
                    self.chips[chip_id] = {
                        'positions': {},
                        'summary': {
                            'total_probes': 0,
                            'total_shifts': 0,
                            'total_nc': 0,
                            'avg_call_rate': 0,
                            'avg_shift_rate': 0
                        }
                    }

        # Calculate per-sample metrics
        sample_stats = df.groupby('sample').agg({
            'probe_id': 'count',
            'has_shift': 'sum',
            'genotype': lambda x: (x == 'NC').sum()
        }).reset_index()
        sample_stats.columns = ['sample', 'total_probes', 'total_shifts', 'nc_count']
        sample_stats['call_rate'] = (sample_stats['total_probes'] - sample_stats['nc_count']) / sample_stats['total_probes']
        sample_stats['shift_rate'] = sample_stats['total_shifts'] / sample_stats['total_probes']

        # Store per position
        for _, row in sample_stats.iterrows():
            sample = row['sample']
            parts = sample.rsplit('_', 1)
            if len(parts) == 2:
                chip_id, position = parts
                if chip_id in self.chips:
                    self.chips[chip_id]['positions'][position] = {
                        'sample_name': sample,
                        'has_data': True,
                        'total_probes': int(row['total_probes']),
                        'total_shifts': int(row['total_shifts']),
                        'nc_count': int(row['nc_count']),
                        'call_rate': float(row['call_rate']),
                        'shift_rate': float(row['shift_rate']),
                        'status': self._get_status(row['call_rate'], row['shift_rate'])
                    }
                    # Update chip summary
                    self.chips[chip_id]['summary']['total_probes'] += int(row['total_probes'])
                    self.chips[chip_id]['summary']['total_shifts'] += int(row['total_shifts'])
                    self.chips[chip_id]['summary']['total_nc'] += int(row['nc_count'])

        # Calculate averages
        for chip_id in self.chips:
            positions_with_data = [p for p in self.chips[chip_id]['positions'].values() if p.get('has_data')]
            if positions_with_data:
                self.chips[chip_id]['summary']['avg_call_rate'] = np.mean([p['call_rate'] for p in positions_with_data])
                self.chips[chip_id]['summary']['avg_shift_rate'] = np.mean([p['shift_rate'] for p in positions_with_data])

        print(f"    {len(self.chips)} chips identified")

    def _ensure_all_positions(self, chip_id: str):
        """Ensure all 24 positions exist for a chip."""
        for pos in self.ALL_POSITIONS:
            if pos not in self.chips[chip_id]['positions']:
                self.chips[chip_id]['positions'][pos] = {
                    'sample_name': f"{chip_id}_{pos}",
                    'has_data': False,
                    'total_probes': 0,
                    'total_shifts': 0,
                    'nc_count': 0,
                    'call_rate': 0,
                    'shift_rate': 0,
                    'status': 'NO_DATA'
                }

    def _get_status(self, call_rate: float, shift_rate: float) -> str:
        """Determine sample status based on metrics."""
        if call_rate < 0.90:
            return 'FAIL'
        elif call_rate < 0.95:
            return 'WARN_CALL'
        elif shift_rate > 0.25:
            return 'CRITICAL_SHIFT'
        elif shift_rate > 0.15:
            return 'WARN_SHIFT'
        else:
            return 'OK'

    def generate_all_dashboards(self):
        """Generate all dashboards."""
        print("\n" + "="*70)
        print("GENERATING DASHBOARDS")
        print("="*70)

        # Create dashboards directory
        dashboards_dir = self.output_dir / "dashboards"
        dashboards_dir.mkdir(exist_ok=True)

        # Generate main chip selector
        print("\n[1] Main chip selector (index.html)...")
        self.generate_chip_selector(dashboards_dir)

        # Generate per-chip dashboards
        for i, chip_id in enumerate(sorted(self.chips.keys()), 2):
            print(f"\n[{i}] Chip {chip_id}...")
            chip_dir = dashboards_dir / chip_id
            chip_dir.mkdir(exist_ok=True)

            self.generate_chip_overview(chip_id, chip_dir)
            self.generate_chip_samples_detail(chip_id, chip_dir)
            self.generate_chip_internal_controls(chip_id, chip_dir)
            self.generate_chip_shift_analysis(chip_id, chip_dir)
            self.generate_chip_cnv_analysis(chip_id, chip_dir)
            self.generate_chip_hwe_analysis(chip_id, chip_dir)
            self.generate_chip_pca_analysis(chip_id, chip_dir)
            self.generate_chip_cluster_plots(chip_id, chip_dir)
            self.generate_chip_methylaid(chip_id, chip_dir)
            self.generate_chip_naoh(chip_id, chip_dir)
            self.generate_chip_quality_report(chip_id, chip_dir)

        print("\n" + "="*70)
        print("ALLE DASHBOARDS GENERIERT")
        print("="*70)
        main_path = dashboards_dir / 'index.html'
        print(f"\nHauptdashboard: {main_path}")

        return main_path

    def generate_chip_selector(self, dashboards_dir: Path):
        """Generate main chip selector dashboard."""
        chip_cards = ""
        for chip_id in sorted(self.chips.keys()):
            chip = self.chips[chip_id]
            positions = chip['positions']
            n_with_data = len([p for p in positions.values() if p['has_data']])
            summary = chip['summary']

            # Status
            if n_with_data == 24:
                status_color, status_text = "#28a745", "VOLLSTÄNDIG"
            elif n_with_data >= 18:
                status_color, status_text = "#17a2b8", "FAST VOLLSTÄNDIG"
            elif n_with_data >= 12:
                status_color, status_text = "#fd7e14", "TEILWEISE"
            else:
                status_color, status_text = "#dc3545", "UNVOLLSTÄNDIG"

            # Mini grid (24 positions)
            mini_grid = '<div style="display: grid; grid-template-columns: repeat(2, 18px); gap: 2px;">'
            for pos in self.ALL_POSITIONS:
                p_data = positions.get(pos, {})
                if not p_data.get('has_data'):
                    color = "#6c757d"
                elif p_data.get('shift_rate', 0) > 0.25:
                    color = "#dc3545"
                elif p_data.get('shift_rate', 0) > 0.15:
                    color = "#fd7e14"
                else:
                    color = "#28a745"
                mini_grid += f'<div style="width:18px;height:10px;background:{color};border-radius:2px;" title="{pos}"></div>'
            mini_grid += '</div>'

            chip_cards += f'''
            <div class="chip-card" onclick="window.location.href='{chip_id}/overview.html'">
                <div class="chip-header">
                    <span class="chip-id">{chip_id}</span>
                    <span class="chip-status" style="background:{status_color};">{status_text}</span>
                </div>
                <div class="chip-grid">{mini_grid}</div>
                <div class="chip-stats">
                    <div class="stat"><span class="val">{n_with_data}/24</span><span class="lbl">Samples</span></div>
                    <div class="stat"><span class="val">{summary['avg_call_rate']*100:.1f}%</span><span class="lbl">Call Rate</span></div>
                    <div class="stat"><span class="val">{summary['avg_shift_rate']*100:.1f}%</span><span class="lbl">Shift Rate</span></div>
                    <div class="stat"><span class="val">{summary['total_probes']:,}</span><span class="lbl">Probes</span></div>
                </div>
                <div class="chip-actions">
                    <span>→ Übersicht</span>
                    <span>→ Samples</span>
                    <span>→ Shifts</span>
                    <span>→ Kontrollen</span>
                </div>
            </div>'''

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>NovoScreen - Chip Auswahl</title>
    <style>
        * {{ margin:0; padding:0; box-sizing:border-box; }}
        body {{ font-family:system-ui,sans-serif; background:linear-gradient(135deg,#1a1a2e,#16213e,#0f3460); min-height:100vh; color:#e0e0e0; padding:30px; }}
        .header {{ text-align:center; margin-bottom:40px; }}
        .header h1 {{ font-size:2.5em; color:#00d4ff; }}
        .header p {{ color:#888; margin-top:10px; }}
        .chips {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:25px; max-width:1400px; margin:0 auto; }}
        .chip-card {{ background:rgba(255,255,255,0.05); border-radius:15px; padding:20px; cursor:pointer; transition:all 0.3s; border:1px solid rgba(255,255,255,0.1); }}
        .chip-card:hover {{ transform:translateY(-5px); border-color:#00d4ff; box-shadow:0 10px 30px rgba(0,212,255,0.2); }}
        .chip-header {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:15px; }}
        .chip-id {{ font-size:1.1em; font-weight:bold; color:#fff; }}
        .chip-status {{ padding:4px 12px; border-radius:20px; font-size:0.7em; font-weight:bold; color:#fff; }}
        .chip-grid {{ display:flex; justify-content:center; margin:15px 0; }}
        .chip-stats {{ display:grid; grid-template-columns:repeat(4,1fr); gap:10px; padding:15px 0; border-top:1px solid rgba(255,255,255,0.1); }}
        .stat {{ text-align:center; }}
        .stat .val {{ display:block; font-size:1.2em; font-weight:bold; color:#feca57; }}
        .stat .lbl {{ font-size:0.7em; color:#888; }}
        .chip-actions {{ display:flex; justify-content:space-around; padding-top:15px; border-top:1px solid rgba(255,255,255,0.1); font-size:0.8em; color:#00d4ff; }}
        .legend {{ max-width:1400px; margin:40px auto 0; padding:20px; background:rgba(255,255,255,0.03); border-radius:10px; }}
        .legend h3 {{ color:#00d4ff; margin-bottom:15px; }}
        .legend-items {{ display:flex; gap:30px; flex-wrap:wrap; }}
        .legend-item {{ display:flex; align-items:center; gap:8px; }}
        .legend-color {{ width:20px; height:12px; border-radius:2px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>NovoScreen SNP Analysis</h1>
        <p>Wählen Sie einen Chip - Alle 24 Positionen werden ausgewertet</p>
        <p style="color:#feca57; margin-top:10px;">{len(self.chips)} Chips verfügbar</p>
    </div>
    <div class="chips">{chip_cards}</div>
    <div class="legend">
        <h3>Legende</h3>
        <div class="legend-items">
            <div class="legend-item"><div class="legend-color" style="background:#28a745;"></div><span>OK (Shift &lt;15%)</span></div>
            <div class="legend-item"><div class="legend-color" style="background:#fd7e14;"></div><span>Warnung (15-25%)</span></div>
            <div class="legend-item"><div class="legend-color" style="background:#dc3545;"></div><span>Kritisch (&gt;25%)</span></div>
            <div class="legend-item"><div class="legend-color" style="background:#6c757d;"></div><span>Keine Daten</span></div>
        </div>
    </div>
    <p style="text-align:center; margin-top:30px; color:#666; font-size:0.85em;">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''

        with open(dashboards_dir / "index.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    Created: index.html")

    def _get_nav_html(self, chip_id: str, active: str) -> str:
        """Generate navigation bar HTML."""
        other_chips = [c for c in sorted(self.chips.keys()) if c != chip_id]
        other_nav = " | ".join([f'<a href="../{c}/overview.html">{c[-6:]}</a>' for c in other_chips])

        links = [
            ('overview.html', 'Übersicht'),
            ('samples.html', 'Samples'),
            ('shifts.html', 'Shifts'),
            ('cnv.html', 'CNV'),
            ('hwe.html', 'HWE'),
            ('pca.html', 'PCA'),
            ('cluster_plots.html', 'Cluster'),
            ('methylaid.html', 'MethylAID'),
            ('naoh.html', 'NaOH'),
            ('internal_controls.html', 'Kontrollen'),
            ('quality.html', 'Qualität')
        ]
        nav_links = " ".join([f'<a href="{url}" class="{"active" if name==active else ""}">{name}</a>' for url, name in links])

        return f'''
        <div class="nav">
            <a href="../index.html" class="back">← Chip-Auswahl</a>
            <div class="nav-links">{nav_links}</div>
            <div class="other-chips">Andere: {other_nav}</div>
        </div>'''

    def _get_common_styles(self) -> str:
        """Get common CSS styles."""
        return '''
        * { margin:0; padding:0; box-sizing:border-box; }
        body { font-family:system-ui,sans-serif; background:linear-gradient(135deg,#1a1a2e,#16213e,#0f3460); min-height:100vh; color:#e0e0e0; padding:20px; }
        .nav { display:flex; justify-content:space-between; align-items:center; padding:15px; background:rgba(0,0,0,0.3); border-radius:10px; margin-bottom:20px; flex-wrap:wrap; gap:10px; }
        .nav a { color:#00d4ff; text-decoration:none; padding:8px 12px; border-radius:5px; font-size:0.9em; }
        .nav a:hover { background:rgba(0,212,255,0.2); }
        .nav a.active { background:rgba(0,212,255,0.3); font-weight:bold; }
        .nav a.back { color:#feca57; }
        .nav-links { display:flex; gap:5px; }
        .other-chips { font-size:0.8em; }
        .other-chips a { padding:4px 8px; }
        .header { text-align:center; margin-bottom:25px; }
        .header h1 { font-size:1.8em; color:#00d4ff; }
        .header .chip-id { font-size:1.4em; color:#feca57; }
        .summary { display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:15px; margin-bottom:25px; }
        .summary-card { background:rgba(255,255,255,0.05); border-radius:10px; padding:15px; text-align:center; }
        .summary-card .val { font-size:1.6em; font-weight:bold; color:#feca57; }
        .summary-card .lbl { font-size:0.8em; color:#888; margin-top:5px; }
        .section { margin:25px 0; }
        .section h2 { color:#00d4ff; margin-bottom:15px; padding-bottom:10px; border-bottom:2px solid rgba(0,212,255,0.3); }
        .grid-24 { display:grid; grid-template-columns:repeat(2,1fr); gap:8px; max-width:900px; margin:0 auto; }
        .sample-cell { background:rgba(255,255,255,0.05); border:2px solid; border-radius:8px; padding:12px; }
        .sample-cell.ok { border-color:#28a745; background:rgba(40,167,69,0.15); }
        .sample-cell.warn { border-color:#fd7e14; background:rgba(253,126,20,0.15); }
        .sample-cell.critical { border-color:#dc3545; background:rgba(220,53,69,0.15); }
        .sample-cell.nodata { border-color:#6c757d; background:rgba(108,117,125,0.15); }
        .sample-cell .pos { font-weight:bold; color:#fff; }
        .sample-cell .status { font-size:0.75em; font-weight:bold; margin:5px 0; }
        .sample-cell .metrics { font-size:0.75em; color:#aaa; }
        .timestamp { text-align:center; margin-top:30px; color:#666; font-size:0.8em; }
        '''

    def generate_chip_overview(self, chip_id: str, chip_dir: Path):
        """Generate chip overview with all 24 positions."""
        chip = self.chips[chip_id]
        positions = chip['positions']
        summary = chip['summary']
        n_with_data = len([p for p in positions.values() if p['has_data']])

        # Generate 24-position grid
        grid_html = ""
        for pos in self.ALL_POSITIONS:
            p = positions[pos]
            if not p['has_data']:
                css_class = "nodata"
                status_text = "KEINE DATEN"
                status_color = "#6c757d"
                metrics = "<div>Kein IDAT</div>"
            else:
                if p['status'] == 'OK':
                    css_class, status_color = "ok", "#28a745"
                elif p['status'] in ['WARN_CALL', 'WARN_SHIFT']:
                    css_class, status_color = "warn", "#fd7e14"
                else:
                    css_class, status_color = "critical", "#dc3545"
                status_text = p['status']
                metrics = f'''
                    <div>Call: {p['call_rate']*100:.1f}%</div>
                    <div>Shift: {p['shift_rate']*100:.1f}%</div>
                    <div>Probes: {p['total_probes']:,}</div>
                '''

            grid_html += f'''
            <div class="sample-cell {css_class}">
                <div class="pos">{pos}</div>
                <div class="status" style="color:{status_color};">{status_text}</div>
                <div class="metrics">{metrics}</div>
            </div>'''

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - Übersicht</title>
    <style>{self._get_common_styles()}</style>
</head>
<body>
    {self._get_nav_html(chip_id, 'Übersicht')}
    <div class="header">
        <h1>Chip Übersicht</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="summary">
        <div class="summary-card"><div class="val">{n_with_data}/24</div><div class="lbl">Samples mit Daten</div></div>
        <div class="summary-card"><div class="val">{24-n_with_data}</div><div class="lbl">Ohne Daten</div></div>
        <div class="summary-card"><div class="val">{summary['avg_call_rate']*100:.1f}%</div><div class="lbl">Ø Call Rate</div></div>
        <div class="summary-card"><div class="val">{summary['avg_shift_rate']*100:.1f}%</div><div class="lbl">Ø Shift Rate</div></div>
        <div class="summary-card"><div class="val">{summary['total_probes']:,}</div><div class="lbl">Total Probes</div></div>
        <div class="summary-card"><div class="val">{summary['total_shifts']:,}</div><div class="lbl">Total Shifts</div></div>
    </div>
    <div class="section">
        <h2>Alle 24 Chip-Positionen</h2>
        <div class="grid-24">{grid_html}</div>
    </div>
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''

        with open(chip_dir / "overview.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - overview.html")

    def generate_chip_samples_detail(self, chip_id: str, chip_dir: Path):
        """Generate detailed samples table."""
        chip = self.chips[chip_id]
        positions = chip['positions']

        # Table rows
        rows = ""
        for pos in self.ALL_POSITIONS:
            p = positions[pos]
            if p['has_data']:
                status_color = "#28a745" if p['status'] == 'OK' else "#fd7e14" if 'WARN' in p['status'] else "#dc3545"
                rows += f'''
                <tr>
                    <td><strong>{pos}</strong></td>
                    <td>{p['sample_name']}</td>
                    <td style="color:{status_color}; font-weight:bold;">{p['status']}</td>
                    <td>{p['total_probes']:,}</td>
                    <td>{p['call_rate']*100:.2f}%</td>
                    <td>{p['nc_count']:,}</td>
                    <td>{p['shift_rate']*100:.2f}%</td>
                    <td>{p['total_shifts']:,}</td>
                </tr>'''
            else:
                rows += f'''
                <tr style="color:#6c757d;">
                    <td><strong>{pos}</strong></td>
                    <td>{p['sample_name']}</td>
                    <td>KEINE DATEN</td>
                    <td>-</td>
                    <td>-</td>
                    <td>-</td>
                    <td>-</td>
                    <td>-</td>
                </tr>'''

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - Alle Samples</title>
    <style>
        {self._get_common_styles()}
        table {{ width:100%; border-collapse:collapse; background:rgba(255,255,255,0.03); border-radius:10px; overflow:hidden; }}
        th, td {{ padding:12px; text-align:left; border-bottom:1px solid rgba(255,255,255,0.1); }}
        th {{ background:rgba(0,212,255,0.2); color:#00d4ff; font-weight:bold; }}
        tr:hover {{ background:rgba(255,255,255,0.05); }}
    </style>
</head>
<body>
    {self._get_nav_html(chip_id, 'Alle Samples')}
    <div class="header">
        <h1>Alle 24 Sample-Positionen</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="section">
        <table>
            <tr>
                <th>Position</th>
                <th>Sample Name</th>
                <th>Status</th>
                <th>Probes</th>
                <th>Call Rate</th>
                <th>NC Count</th>
                <th>Shift Rate</th>
                <th>Shifts</th>
            </tr>
            {rows}
        </table>
    </div>
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''

        with open(chip_dir / "samples.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - samples.html")

    def generate_chip_shift_analysis(self, chip_id: str, chip_dir: Path):
        """Generate shift analysis dashboard."""
        chip = self.chips[chip_id]
        positions = chip['positions']

        # Shift distribution
        shift_categories = {'low': 0, 'medium': 0, 'high': 0, 'critical': 0, 'nodata': 0}
        for p in positions.values():
            if not p['has_data']:
                shift_categories['nodata'] += 1
            elif p['shift_rate'] < 0.10:
                shift_categories['low'] += 1
            elif p['shift_rate'] < 0.15:
                shift_categories['medium'] += 1
            elif p['shift_rate'] < 0.25:
                shift_categories['high'] += 1
            else:
                shift_categories['critical'] += 1

        # Shift bars
        shift_bars = ""
        for pos in self.ALL_POSITIONS:
            p = positions[pos]
            if p['has_data']:
                sr = p['shift_rate']
                bar_width = min(sr * 400, 100)  # Scale to max 100%
                if sr > 0.25:
                    bar_color = "#dc3545"
                elif sr > 0.15:
                    bar_color = "#fd7e14"
                else:
                    bar_color = "#28a745"
                shift_bars += f'''
                <div class="shift-bar-row">
                    <span class="pos">{pos}</span>
                    <div class="bar-container">
                        <div class="bar" style="width:{bar_width}%; background:{bar_color};"></div>
                    </div>
                    <span class="val">{sr*100:.1f}%</span>
                </div>'''
            else:
                shift_bars += f'''
                <div class="shift-bar-row nodata">
                    <span class="pos">{pos}</span>
                    <div class="bar-container"><div class="bar" style="width:0%;"></div></div>
                    <span class="val">-</span>
                </div>'''

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - Shift-Analyse</title>
    <style>
        {self._get_common_styles()}
        .shift-summary {{ display:grid; grid-template-columns:repeat(5,1fr); gap:15px; margin-bottom:25px; }}
        .shift-cat {{ background:rgba(255,255,255,0.05); border-radius:10px; padding:15px; text-align:center; }}
        .shift-cat .val {{ font-size:1.8em; font-weight:bold; }}
        .shift-cat .lbl {{ font-size:0.8em; color:#888; }}
        .shift-bars {{ max-width:800px; margin:0 auto; }}
        .shift-bar-row {{ display:flex; align-items:center; margin:8px 0; }}
        .shift-bar-row.nodata {{ opacity:0.5; }}
        .shift-bar-row .pos {{ width:60px; font-weight:bold; }}
        .bar-container {{ flex:1; height:20px; background:rgba(255,255,255,0.1); border-radius:10px; margin:0 15px; overflow:hidden; }}
        .bar {{ height:100%; border-radius:10px; transition:width 0.3s; }}
        .shift-bar-row .val {{ width:60px; text-align:right; }}
    </style>
</head>
<body>
    {self._get_nav_html(chip_id, 'Shift-Analyse')}
    <div class="header">
        <h1>Shift-Analyse</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="shift-summary">
        <div class="shift-cat"><div class="val" style="color:#28a745;">{shift_categories['low']}</div><div class="lbl">Niedrig (&lt;10%)</div></div>
        <div class="shift-cat"><div class="val" style="color:#17a2b8;">{shift_categories['medium']}</div><div class="lbl">Mittel (10-15%)</div></div>
        <div class="shift-cat"><div class="val" style="color:#fd7e14;">{shift_categories['high']}</div><div class="lbl">Hoch (15-25%)</div></div>
        <div class="shift-cat"><div class="val" style="color:#dc3545;">{shift_categories['critical']}</div><div class="lbl">Kritisch (&gt;25%)</div></div>
        <div class="shift-cat"><div class="val" style="color:#6c757d;">{shift_categories['nodata']}</div><div class="lbl">Keine Daten</div></div>
    </div>
    <div class="section">
        <h2>Shift Rate pro Position (alle 24)</h2>
        <div class="shift-bars">{shift_bars}</div>
    </div>
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''

        with open(chip_dir / "shifts.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - shifts.html")

    def generate_chip_internal_controls(self, chip_id: str, chip_dir: Path):
        """Generate internal controls dashboard for chip."""
        ic = self.internal_controls_data or {}
        qc = ic.get('qc_summary', {})
        categories = ic.get('intensity_categories', {})

        cat_html = ""
        cat_info = {
            'HIGH_GREEN': ('#28a745', 'Grün hoch'), 'HIGH_RED': ('#dc3545', 'Rot hoch'),
            'HIGH_BALANCED': ('#17a2b8', 'Ausgewogen hoch'), 'MEDIUM_GREEN': ('#5cb85c', 'Grün mittel'),
            'MEDIUM_RED': ('#d9534f', 'Rot mittel'), 'MEDIUM_BALANCED': ('#5bc0de', 'Ausgewogen mittel'),
            'LOW_SIGNAL': ('#fd7e14', 'Niedrig'), 'NEGATIVE': ('#6c757d', 'Hintergrund')
        }
        total = qc.get('total_hidden_probes', 1)

        for cat, data in sorted(categories.items(), key=lambda x: x[1].get('count', 0), reverse=True):
            count = data.get('count', 0)
            if count == 0:
                continue
            info = cat_info.get(cat, ('#888', cat))
            pct = count / total * 100
            cat_html += f'''
            <div class="cat-card" style="border-left-color:{info[0]};">
                <div class="cat-header"><span style="color:{info[0]};">{info[1]}</span><span>{count:,} ({pct:.1f}%)</span></div>
                <div class="cat-vals">G: {data.get('mean_green',0):.0f} | R: {data.get('mean_red',0):.0f}</div>
            </div>'''

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - Interne Kontrollen</title>
    <style>
        {self._get_common_styles()}
        .cat-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:15px; }}
        .cat-card {{ background:rgba(255,255,255,0.05); border-radius:10px; padding:15px; border-left:4px solid; }}
        .cat-header {{ display:flex; justify-content:space-between; font-weight:bold; margin-bottom:8px; }}
        .cat-vals {{ font-size:0.85em; color:#888; }}
    </style>
</head>
<body>
    {self._get_nav_html(chip_id, 'Int. Kontrollen')}
    <div class="header">
        <h1>Interne Kontrollen</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="summary">
        <div class="summary-card"><div class="val">{qc.get('total_hidden_probes',0):,}</div><div class="lbl">Hidden Probes</div></div>
        <div class="summary-card"><div class="val">{qc.get('matched_controls',0)}</div><div class="lbl">Matched</div></div>
        <div class="summary-card"><div class="val">{qc.get('green_channel_mean',0):.0f}</div><div class="lbl">Green Mean</div></div>
        <div class="summary-card"><div class="val">{qc.get('red_channel_mean',0):.0f}</div><div class="lbl">Red Mean</div></div>
        <div class="summary-card"><div class="val">{qc.get('channel_ratio',0):.2f}</div><div class="lbl">Ratio</div></div>
    </div>
    <div class="section">
        <h2>Intensitäts-Klassifizierung</h2>
        <div class="cat-grid">{cat_html}</div>
    </div>
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''

        with open(chip_dir / "internal_controls.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - internal_controls.html")


    def generate_chip_cnv_analysis(self, chip_id: str, chip_dir: Path):
        """Generate CNV analysis dashboard for chip."""
        chip = self.chips[chip_id]
        positions = chip['positions']

        # Filter CNV events for this chip
        chip_samples = [p['sample_name'] for p in positions.values() if p['has_data']]
        cnv_events = []
        if self.cnv_data and 'cnv_events' in self.cnv_data:
            cnv_events = [e for e in self.cnv_data['cnv_events'] if e.get('sample') in chip_samples]

        # CNV summary per sample
        cnv_by_sample = {}
        for e in cnv_events:
            sample = e.get('sample', '')
            if sample not in cnv_by_sample:
                cnv_by_sample[sample] = {'deletions': 0, 'duplications': 0, 'loh': 0}
            cnv_type = e.get('cnv_type', '').lower()
            if 'del' in cnv_type:
                cnv_by_sample[sample]['deletions'] += 1
            elif 'dup' in cnv_type:
                cnv_by_sample[sample]['duplications'] += 1
            elif 'loh' in cnv_type:
                cnv_by_sample[sample]['loh'] += 1

        # Generate table rows for all 24 positions
        rows = ""
        for pos in self.ALL_POSITIONS:
            p = positions[pos]
            if p['has_data']:
                cnv = cnv_by_sample.get(p['sample_name'], {'deletions': 0, 'duplications': 0, 'loh': 0})
                total = cnv['deletions'] + cnv['duplications'] + cnv['loh']
                rows += f'''<tr>
                    <td><strong>{pos}</strong></td>
                    <td>{cnv['deletions']}</td>
                    <td>{cnv['duplications']}</td>
                    <td>{cnv['loh']}</td>
                    <td><strong>{total}</strong></td>
                </tr>'''
            else:
                rows += f'''<tr style="color:#6c757d;">
                    <td><strong>{pos}</strong></td><td>-</td><td>-</td><td>-</td><td>-</td>
                </tr>'''

        total_del = sum(c['deletions'] for c in cnv_by_sample.values())
        total_dup = sum(c['duplications'] for c in cnv_by_sample.values())
        total_loh = sum(c['loh'] for c in cnv_by_sample.values())

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - CNV Analyse</title>
    <style>
        {self._get_common_styles()}
        table {{ width:100%; border-collapse:collapse; background:rgba(255,255,255,0.03); }}
        th, td {{ padding:10px; text-align:center; border-bottom:1px solid rgba(255,255,255,0.1); }}
        th {{ background:rgba(0,212,255,0.2); color:#00d4ff; }}
    </style>
</head>
<body>
    {self._get_nav_html(chip_id, 'CNV')}
    <div class="header">
        <h1>CNV Analyse</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="summary">
        <div class="summary-card"><div class="val">{len(cnv_events)}</div><div class="lbl">CNV Events</div></div>
        <div class="summary-card"><div class="val" style="color:#dc3545;">{total_del}</div><div class="lbl">Deletionen</div></div>
        <div class="summary-card"><div class="val" style="color:#28a745;">{total_dup}</div><div class="lbl">Duplikationen</div></div>
        <div class="summary-card"><div class="val" style="color:#fd7e14;">{total_loh}</div><div class="lbl">LOH</div></div>
    </div>
    <div class="section">
        <h2>CNV Events pro Position (alle 24)</h2>
        <table>
            <tr><th>Position</th><th>Deletionen</th><th>Duplikationen</th><th>LOH</th><th>Total</th></tr>
            {rows}
        </table>
    </div>
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''
        with open(chip_dir / "cnv.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - cnv.html")

    def generate_chip_hwe_analysis(self, chip_id: str, chip_dir: Path):
        """Generate HWE analysis dashboard for chip."""
        hwe = self.hwe_data or {}
        chr_summary = hwe.get('chromosome_summary', {})

        # Generate chromosome table
        chr_rows = ""
        total_probes = 0
        total_violations = 0
        for chr_name in sorted(chr_summary.keys(), key=lambda x: (0, int(x)) if x.isdigit() else (1, x)):
            data = chr_summary[chr_name]
            probes = data.get('total', 0)
            violations = data.get('violations', 0)
            warnings = data.get('warnings', 0)
            pass_rate = 100 * (1 - violations / max(probes, 1))
            total_probes += probes
            total_violations += violations

            color = "#28a745" if pass_rate >= 95 else "#fd7e14" if pass_rate >= 90 else "#dc3545"
            chr_rows += f'''<tr>
                <td><strong>Chr {chr_name}</strong></td>
                <td>{probes:,}</td>
                <td>{violations:,}</td>
                <td>{warnings:,}</td>
                <td style="color:{color}; font-weight:bold;">{pass_rate:.1f}%</td>
            </tr>'''

        overall_pass = 100 * (1 - total_violations / max(total_probes, 1))

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - HWE Analyse</title>
    <style>
        {self._get_common_styles()}
        table {{ width:100%; border-collapse:collapse; background:rgba(255,255,255,0.03); }}
        th, td {{ padding:10px; text-align:center; border-bottom:1px solid rgba(255,255,255,0.1); }}
        th {{ background:rgba(0,212,255,0.2); color:#00d4ff; }}
    </style>
</head>
<body>
    {self._get_nav_html(chip_id, 'HWE')}
    <div class="header">
        <h1>Hardy-Weinberg Equilibrium</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="summary">
        <div class="summary-card"><div class="val">{total_probes:,}</div><div class="lbl">Probes getestet</div></div>
        <div class="summary-card"><div class="val" style="color:#dc3545;">{total_violations:,}</div><div class="lbl">Violations</div></div>
        <div class="summary-card"><div class="val" style="color:#28a745;">{overall_pass:.1f}%</div><div class="lbl">Pass Rate</div></div>
    </div>
    <div class="section">
        <h2>HWE pro Chromosom</h2>
        <table>
            <tr><th>Chromosom</th><th>Probes</th><th>Violations</th><th>Warnings</th><th>Pass Rate</th></tr>
            {chr_rows}
        </table>
    </div>
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''
        with open(chip_dir / "hwe.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - hwe.html")

    def generate_chip_pca_analysis(self, chip_id: str, chip_dir: Path):
        """Generate PCA analysis dashboard for chip."""
        chip = self.chips[chip_id]
        positions = chip['positions']
        chip_samples = [p['sample_name'] for p in positions.values() if p['has_data']]

        # Filter PCA data for this chip
        pca_samples = []
        if self.pca_data and 'samples' in self.pca_data:
            pca_samples = [s for s in self.pca_data['samples'] if s.get('sample') in chip_samples]

        # Generate PCA table
        pca_rows = ""
        for pos in self.ALL_POSITIONS:
            p = positions[pos]
            if p['has_data']:
                pca = next((s for s in pca_samples if s.get('sample') == p['sample_name']), None)
                if pca:
                    outlier = "JA" if pca.get('is_outlier') else "NEIN"
                    outlier_color = "#dc3545" if pca.get('is_outlier') else "#28a745"
                    pca_rows += f'''<tr>
                        <td><strong>{pos}</strong></td>
                        <td>{pca.get('PC1', 0):.4f}</td>
                        <td>{pca.get('PC2', 0):.4f}</td>
                        <td>{pca.get('PC3', 0):.4f}</td>
                        <td style="color:{outlier_color}; font-weight:bold;">{outlier}</td>
                    </tr>'''
                else:
                    pca_rows += f'''<tr><td><strong>{pos}</strong></td><td>-</td><td>-</td><td>-</td><td>-</td></tr>'''
            else:
                pca_rows += f'''<tr style="color:#6c757d;"><td><strong>{pos}</strong></td><td>-</td><td>-</td><td>-</td><td>KEINE DATEN</td></tr>'''

        n_outliers = len([s for s in pca_samples if s.get('is_outlier')])

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - PCA Analyse</title>
    <style>
        {self._get_common_styles()}
        table {{ width:100%; border-collapse:collapse; background:rgba(255,255,255,0.03); }}
        th, td {{ padding:10px; text-align:center; border-bottom:1px solid rgba(255,255,255,0.1); }}
        th {{ background:rgba(0,212,255,0.2); color:#00d4ff; }}
    </style>
</head>
<body>
    {self._get_nav_html(chip_id, 'PCA')}
    <div class="header">
        <h1>PCA Analyse</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="summary">
        <div class="summary-card"><div class="val">{len(pca_samples)}</div><div class="lbl">Samples in PCA</div></div>
        <div class="summary-card"><div class="val" style="color:#dc3545;">{n_outliers}</div><div class="lbl">Outliers</div></div>
        <div class="summary-card"><div class="val" style="color:#28a745;">{len(pca_samples) - n_outliers}</div><div class="lbl">Normal</div></div>
    </div>
    <div class="section">
        <h2>PCA Komponenten pro Position (alle 24)</h2>
        <table>
            <tr><th>Position</th><th>PC1</th><th>PC2</th><th>PC3</th><th>Outlier</th></tr>
            {pca_rows}
        </table>
    </div>
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''
        with open(chip_dir / "pca.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - pca.html")

    def generate_chip_cluster_plots(self, chip_id: str, chip_dir: Path):
        """Generate cluster plots dashboard for chip."""
        chip = self.chips[chip_id]
        positions = chip['positions']

        # Find cluster plot files for this chip
        cluster_dir = self.output_dir / "cluster_plots"

        # Collect available cluster plots for this chip
        plot_cards = ""
        found_plots = []

        if cluster_dir.exists():
            for pos in self.ALL_POSITIONS:
                # Look for cluster_plot_{chip_id}_{position}.html
                plot_file = cluster_dir / f"cluster_plot_{chip_id}_{pos}.html"
                if plot_file.exists():
                    found_plots.append((pos, plot_file.name))

                    p_data = positions.get(pos, {})
                    has_data = p_data.get('has_data', False)
                    call_rate = p_data.get('call_rate', 0) if has_data else 0
                    shift_rate = p_data.get('shift_rate', 0) if has_data else 0

                    # Determine status color
                    if shift_rate > 0.25:
                        status_color = "#dc3545"
                        border_color = "#dc3545"
                    elif shift_rate > 0.15:
                        status_color = "#fd7e14"
                        border_color = "#fd7e14"
                    else:
                        status_color = "#28a745"
                        border_color = "#28a745"

                    plot_cards += f'''
                    <a href="../../cluster_plots/{plot_file.name}" class="plot-card" style="border-color:{border_color};" target="_blank">
                        <div class="plot-pos">{pos}</div>
                        <div class="plot-stats">
                            <span style="color:{status_color};">Call: {call_rate*100:.1f}%</span>
                            <span>Shift: {shift_rate*100:.1f}%</span>
                        </div>
                        <div class="plot-link">Cluster Plot öffnen →</div>
                    </a>'''

        # Also check for all_samples plot
        all_samples_plot = cluster_dir / "cluster_plot_all_samples.html"
        has_all_samples = all_samples_plot.exists()

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - Cluster Plots</title>
    <style>
        {self._get_common_styles()}
        .plot-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:15px; max-width:1200px; margin:0 auto; }}
        .plot-card {{ background:rgba(255,255,255,0.05); border:2px solid; border-radius:10px; padding:15px; text-decoration:none; color:#e0e0e0; transition:all 0.3s; }}
        .plot-card:hover {{ background:rgba(255,255,255,0.1); transform:translateY(-3px); }}
        .plot-pos {{ font-size:1.2em; font-weight:bold; color:#fff; margin-bottom:8px; }}
        .plot-stats {{ font-size:0.85em; color:#aaa; margin-bottom:8px; }}
        .plot-stats span {{ margin-right:15px; }}
        .plot-link {{ font-size:0.85em; color:#00d4ff; }}
        .all-samples-card {{ background:linear-gradient(135deg,rgba(0,212,255,0.2),rgba(254,202,87,0.2)); border:2px solid #00d4ff; text-align:center; }}
        .no-plots {{ text-align:center; padding:50px; color:#888; font-size:1.1em; }}
    </style>
</head>
<body>
    {self._get_nav_html(chip_id, 'Cluster Plots')}
    <div class="header">
        <h1>Cluster Plots</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="summary">
        <div class="summary-card"><div class="val">{len(found_plots)}</div><div class="lbl">Verfügbare Plots</div></div>
        <div class="summary-card"><div class="val">24</div><div class="lbl">Chip Positionen</div></div>
    </div>
    {'<div class="section"><h2>Alle Samples Cluster Plot</h2><div class="plot-grid"><a href="../../cluster_plots/cluster_plot_all_samples.html" class="plot-card all-samples-card" target="_blank"><div class="plot-pos">Alle Samples</div><div class="plot-stats">Gesamtübersicht aller 66 Samples</div><div class="plot-link">Vollständigen Cluster Plot öffnen →</div></a></div></div>' if has_all_samples else ''}
    <div class="section">
        <h2>Cluster Plots für Chip {chip_id}</h2>
        {'<div class="plot-grid">' + plot_cards + '</div>' if found_plots else '<div class="no-plots">Keine Cluster Plots für diesen Chip gefunden.<br>Cluster Plots werden für Samples mit genügend Daten generiert.</div>'}
    </div>
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''
        with open(chip_dir / "cluster_plots.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - cluster_plots.html")

    def generate_chip_methylaid(self, chip_id: str, chip_dir: Path):
        """Generate MethylAID QC plots dashboard for chip."""
        chip = self.chips[chip_id]
        positions = chip['positions']

        # Check for available QC plot files
        qc_dir = self.output_dir / "qc_plots"

        plots = [
            ('plot1_rotated_mu.html', 'Rotated M/U Plot', 'Methylierte vs Unmethylierte Signale'),
            ('plot2_beta_distribution.html', 'Beta Distribution', 'Verteilung der Beta-Werte'),
            ('plot3_genotype_clusters.html', 'Genotype Clusters', 'SNP Genotyp-Cluster Visualisierung'),
            ('plot4_call_rate.html', 'Call Rate Plot', 'Call Rate pro Sample'),
            ('plot5_quality_summary.html', 'Quality Summary', 'Qualitaets-Zusammenfassung'),
            ('plot6_shift_rate.html', 'Shift Rate Plot', 'Shift Rate pro Sample'),
        ]

        # Build plot cards
        plot_cards = ""
        available_count = 0
        for filename, title, description in plots:
            plot_path = qc_dir / filename
            if plot_path.exists():
                available_count += 1
                plot_cards += f'''
                <a href="../../qc_plots/{filename}" class="plot-card" target="_blank">
                    <div class="plot-title">{title}</div>
                    <div class="plot-desc">{description}</div>
                    <div class="plot-link">Plot oeffnen →</div>
                </a>'''
            else:
                plot_cards += f'''
                <div class="plot-card unavailable">
                    <div class="plot-title">{title}</div>
                    <div class="plot-desc">{description}</div>
                    <div class="plot-link">Nicht verfuegbar</div>
                </div>'''

        # Check for main QC report
        qc_report = qc_dir / "methylaid_qc_report.html"
        has_report = qc_report.exists()

        # Get chip-specific samples for filtering info
        chip_samples = [pos for pos in self.ALL_POSITIONS if positions[pos]['has_data']]

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - MethylAID QC</title>
    <style>
        {self._get_common_styles()}
        .plot-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:20px; max-width:1200px; margin:0 auto; }}
        .plot-card {{ background:rgba(255,255,255,0.05); border:2px solid #00d4ff; border-radius:12px; padding:20px; text-decoration:none; color:#e0e0e0; transition:all 0.3s; }}
        .plot-card:hover {{ background:rgba(0,212,255,0.15); transform:translateY(-3px); box-shadow:0 10px 30px rgba(0,212,255,0.2); }}
        .plot-card.unavailable {{ border-color:#6c757d; opacity:0.5; cursor:not-allowed; }}
        .plot-title {{ font-size:1.2em; font-weight:bold; color:#00d4ff; margin-bottom:10px; }}
        .plot-desc {{ font-size:0.9em; color:#aaa; margin-bottom:15px; }}
        .plot-link {{ font-size:0.85em; color:#feca57; }}
        .main-report {{ background:linear-gradient(135deg,rgba(0,212,255,0.2),rgba(254,202,87,0.2)); border:2px solid #feca57; text-align:center; margin-bottom:30px; padding:25px; border-radius:12px; }}
        .main-report a {{ color:#feca57; text-decoration:none; font-size:1.1em; }}
        .info-box {{ background:rgba(0,212,255,0.1); border-left:4px solid #00d4ff; padding:15px; margin:20px 0; border-radius:0 8px 8px 0; }}
    </style>
</head>
<body>
    {self._get_nav_html(chip_id, 'MethylAID')}
    <div class="header">
        <h1>MethylAID QC Plots</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="summary">
        <div class="summary-card"><div class="val">{available_count}/6</div><div class="lbl">Verfuegbare Plots</div></div>
        <div class="summary-card"><div class="val">{len(chip_samples)}</div><div class="lbl">Samples auf Chip</div></div>
    </div>
    <div class="info-box">
        <strong>Hinweis:</strong> Die MethylAID QC Plots zeigen Daten fuer ALLE analysierten Samples.
        Chip {chip_id} enthaelt {len(chip_samples)} von 24 moeglichen Sample-Positionen.
    </div>
    {'<div class="main-report"><a href="../../qc_plots/methylaid_qc_report.html" target="_blank">Vollstaendiger MethylAID QC Report oeffnen →</a></div>' if has_report else ''}
    <div class="section">
        <h2>QC Visualisierungen</h2>
        <div class="plot-grid">{plot_cards}</div>
    </div>
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''
        with open(chip_dir / "methylaid.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - methylaid.html")

    def generate_chip_naoh(self, chip_id: str, chip_dir: Path):
        """Generate NaOH quality dashboard for chip."""
        chip = self.chips[chip_id]
        positions = chip['positions']

        # Load NaOH analysis data if available
        naoh_dir = self.output_dir / "naoh_quality_analysis"
        naoh_json = naoh_dir / "naoh_quality_analysis.json"
        naoh_data = None

        if naoh_json.exists():
            with open(naoh_json, 'r') as f:
                naoh_data = json.load(f)

        # Check for main NaOH dashboard
        naoh_dashboard = self.output_dir / "naoh_quality_dashboard.html"
        has_dashboard = naoh_dashboard.exists()

        # Get chip-specific samples
        chip_samples = [pos for pos in self.ALL_POSITIONS if positions[pos]['has_data']]

        # Try to extract chip-specific NaOH data
        chip_naoh_info = ""
        if naoh_data:
            samples = naoh_data.get('sample_results', {})
            chip_sample_data = []

            for sample_id, data in samples.items():
                # Check if this sample belongs to this chip
                if chip_id in sample_id:
                    quality = data.get('naoh_quality', 'UNKNOWN')
                    score = data.get('quality_score', 0)
                    if quality == 'GOOD':
                        color = '#28a745'
                    elif quality == 'ACCEPTABLE':
                        color = '#fd7e14'
                    else:
                        color = '#dc3545'
                    chip_sample_data.append((sample_id, quality, score, color))

            if chip_sample_data:
                chip_naoh_info = '<div class="section"><h2>NaOH Qualitaet pro Sample</h2><div class="naoh-grid">'
                for sample_id, quality, score, color in chip_sample_data:
                    # Extract position from sample_id
                    pos = sample_id.split('_')[-1] if '_' in sample_id else sample_id[-6:]
                    chip_naoh_info += f'''
                    <div class="naoh-card" style="border-color:{color};">
                        <div class="naoh-pos">{pos}</div>
                        <div class="naoh-status" style="color:{color};">{quality}</div>
                        <div class="naoh-score">Score: {score:.1f}%</div>
                    </div>'''
                chip_naoh_info += '</div></div>'

        # Summary stats
        summary = naoh_data.get('summary', {}) if naoh_data else {}
        good_pct = summary.get('good_percentage', 0)
        acceptable_pct = summary.get('acceptable_percentage', 0)
        poor_pct = summary.get('poor_percentage', 0)

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - NaOH Qualitaet</title>
    <style>
        {self._get_common_styles()}
        .main-dashboard {{ background:linear-gradient(135deg,rgba(40,167,69,0.2),rgba(254,202,87,0.2)); border:2px solid #28a745; text-align:center; margin-bottom:30px; padding:25px; border-radius:12px; }}
        .main-dashboard a {{ color:#28a745; text-decoration:none; font-size:1.1em; font-weight:bold; }}
        .info-box {{ background:rgba(0,212,255,0.1); border-left:4px solid #00d4ff; padding:15px; margin:20px 0; border-radius:0 8px 8px 0; }}
        .naoh-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:15px; max-width:1000px; margin:0 auto; }}
        .naoh-card {{ background:rgba(255,255,255,0.05); border:2px solid; border-radius:10px; padding:15px; text-align:center; }}
        .naoh-pos {{ font-weight:bold; color:#fff; font-size:1.1em; }}
        .naoh-status {{ font-weight:bold; margin:8px 0; }}
        .naoh-score {{ font-size:0.85em; color:#aaa; }}
        .quality-bar {{ display:flex; height:30px; border-radius:5px; overflow:hidden; margin:20px 0; }}
        .quality-bar div {{ display:flex; align-items:center; justify-content:center; color:#fff; font-weight:bold; font-size:0.85em; }}
    </style>
</head>
<body>
    {self._get_nav_html(chip_id, 'NaOH')}
    <div class="header">
        <h1>NaOH Denaturierungs-Qualitaet</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="summary">
        <div class="summary-card"><div class="val" style="color:#28a745;">{good_pct:.0f}%</div><div class="lbl">GUT</div></div>
        <div class="summary-card"><div class="val" style="color:#fd7e14;">{acceptable_pct:.0f}%</div><div class="lbl">AKZEPTABEL</div></div>
        <div class="summary-card"><div class="val" style="color:#dc3545;">{poor_pct:.0f}%</div><div class="lbl">SCHLECHT</div></div>
        <div class="summary-card"><div class="val">{len(chip_samples)}</div><div class="lbl">Samples</div></div>
    </div>
    <div class="info-box">
        <strong>NaOH Qualitaet:</strong> Bewertet die Effizienz der Bisulfit-Konvertierung basierend auf
        den internen Kontrollproben. Gute NaOH-Qualitaet ist essentiell fuer zuverlaessige Methylierungsdaten.
    </div>
    {'<div class="main-dashboard"><a href="../../naoh_quality_dashboard.html" target="_blank">Vollstaendiges NaOH Dashboard oeffnen →</a></div>' if has_dashboard else '<div class="info-box" style="border-color:#fd7e14;">NaOH Dashboard nicht verfuegbar</div>'}
    <div class="section">
        <h2>Qualitaetsverteilung (Alle Samples)</h2>
        <div class="quality-bar">
            <div style="width:{good_pct}%; background:#28a745;">GUT {good_pct:.0f}%</div>
            <div style="width:{acceptable_pct}%; background:#fd7e14;">OK {acceptable_pct:.0f}%</div>
            <div style="width:{poor_pct}%; background:#dc3545;">SCHLECHT {poor_pct:.0f}%</div>
        </div>
    </div>
    {chip_naoh_info}
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''
        with open(chip_dir / "naoh.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - naoh.html")

    def generate_chip_quality_report(self, chip_id: str, chip_dir: Path):
        """Generate quality report dashboard for chip."""
        chip = self.chips[chip_id]
        positions = chip['positions']
        summary = chip['summary']

        n_with_data = len([p for p in positions.values() if p['has_data']])
        n_ok = len([p for p in positions.values() if p.get('status') == 'OK'])
        n_warn = len([p for p in positions.values() if 'WARN' in p.get('status', '')])
        n_critical = len([p for p in positions.values() if p.get('status') in ['FAIL', 'CRITICAL_SHIFT']])
        n_nodata = 24 - n_with_data

        # Quality score
        quality_score = (n_ok * 100 + n_warn * 50) / max(n_with_data, 1)

        # Detailed quality table
        quality_rows = ""
        for pos in self.ALL_POSITIONS:
            p = positions[pos]
            if p['has_data']:
                issues = []
                if p['call_rate'] < 0.95:
                    issues.append(f"Call Rate niedrig ({p['call_rate']*100:.1f}%)")
                if p['shift_rate'] > 0.20:
                    issues.append(f"Shift Rate hoch ({p['shift_rate']*100:.1f}%)")
                if p['total_probes'] < 100000:
                    issues.append(f"Wenig Probes ({p['total_probes']:,})")

                status_color = "#28a745" if p['status'] == 'OK' else "#fd7e14" if 'WARN' in p['status'] else "#dc3545"
                issues_text = ", ".join(issues) if issues else "Keine"

                quality_rows += f'''<tr>
                    <td><strong>{pos}</strong></td>
                    <td style="color:{status_color}; font-weight:bold;">{p['status']}</td>
                    <td>{p['call_rate']*100:.2f}%</td>
                    <td>{p['shift_rate']*100:.2f}%</td>
                    <td>{p['total_probes']:,}</td>
                    <td style="font-size:0.85em;">{issues_text}</td>
                </tr>'''
            else:
                quality_rows += f'''<tr style="color:#6c757d;">
                    <td><strong>{pos}</strong></td>
                    <td>KEINE DATEN</td><td>-</td><td>-</td><td>-</td><td>Kein IDAT vorhanden</td>
                </tr>'''

        score_color = "#28a745" if quality_score >= 80 else "#fd7e14" if quality_score >= 60 else "#dc3545"

        html = f'''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Chip {chip_id} - Qualitätsbericht</title>
    <style>
        {self._get_common_styles()}
        table {{ width:100%; border-collapse:collapse; background:rgba(255,255,255,0.03); }}
        th, td {{ padding:10px; text-align:left; border-bottom:1px solid rgba(255,255,255,0.1); }}
        th {{ background:rgba(0,212,255,0.2); color:#00d4ff; text-align:center; }}
        td:first-child, td:nth-child(2), td:nth-child(3), td:nth-child(4), td:nth-child(5) {{ text-align:center; }}
    </style>
</head>
<body>
    {self._get_nav_html(chip_id, 'Qualität')}
    <div class="header">
        <h1>Qualitätsbericht</h1>
        <div class="chip-id">{chip_id}</div>
    </div>
    <div class="summary">
        <div class="summary-card"><div class="val" style="color:{score_color}; font-size:2em;">{quality_score:.0f}</div><div class="lbl">Quality Score</div></div>
        <div class="summary-card"><div class="val" style="color:#28a745;">{n_ok}</div><div class="lbl">OK</div></div>
        <div class="summary-card"><div class="val" style="color:#fd7e14;">{n_warn}</div><div class="lbl">Warnung</div></div>
        <div class="summary-card"><div class="val" style="color:#dc3545;">{n_critical}</div><div class="lbl">Kritisch</div></div>
        <div class="summary-card"><div class="val" style="color:#6c757d;">{n_nodata}</div><div class="lbl">Keine Daten</div></div>
    </div>
    <div class="section">
        <h2>Qualitätsdetails pro Position (alle 24)</h2>
        <table>
            <tr><th>Position</th><th>Status</th><th>Call Rate</th><th>Shift Rate</th><th>Probes</th><th>Probleme</th></tr>
            {quality_rows}
        </table>
    </div>
    <p class="timestamp">Generiert: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
</body>
</html>'''
        with open(chip_dir / "quality.html", 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"    - quality.html")


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Generate multi-chip dashboards')
    parser.add_argument('--output-dir', required=True, help='Directory with analysis results')
    args = parser.parse_args()

    generator = MultiChipDashboardGenerator(args.output_dir)
    generator.load_data()
    main_path = generator.generate_all_dashboards()

    # Open main dashboard
    print(f"\nÖffne Hauptdashboard...")
    import subprocess
    subprocess.run(['start', '', str(main_path)], shell=True)


if __name__ == '__main__':
    main()
