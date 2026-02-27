#!/usr/bin/env python3
"""
Generate Enhanced Interactive HTML Dashboard for SNP Shift Analysis
Features:
- Interactive sample/SNP/batch selection
- Comprehensive results display
- Advanced filtering
- Visual charts and plots
- Data export capabilities
"""

import pandas as pd
import json
from pathlib import Path
import sys
import argparse

def load_all_data(results_dir):
    """Load all available analysis data"""
    results_dir = Path(results_dir)
    data = {}

    # SNP results (main)
    snp_file = results_dir / "snp_analysis" / "snp_results.csv"
    if snp_file.exists():
        print(f"Loading SNP results: {snp_file}")
        data['snp_results'] = pd.read_csv(snp_file)
    else:
        print(f"ERROR: SNP results not found: {snp_file}")
        return None

    # Advanced shift analysis directory
    advanced_dir = results_dir / "advanced_shift_analysis"

    if advanced_dir.exists():
        print(f"Loading advanced analysis from: {advanced_dir}")

        # Sample QC
        qc_file = advanced_dir / "sample_qc.csv"
        if qc_file.exists():
            data['sample_qc'] = pd.read_csv(qc_file)

        # Batch PCA
        pca_file = advanced_dir / "batch_pca.csv"
        if pca_file.exists():
            data['batch_pca'] = pd.read_csv(pca_file)

        # Cluster analysis
        cluster_file = advanced_dir / "cluster_analysis.csv"
        if cluster_file.exists():
            data['cluster_analysis'] = pd.read_csv(cluster_file)

        # Batch effects
        batch_file = advanced_dir / "batch_effects.csv"
        if batch_file.exists():
            data['batch_effects'] = pd.read_csv(batch_file)

        # HWE check
        hwe_file = advanced_dir / "hwe_check.csv"
        if hwe_file.exists():
            data['hwe_check'] = pd.read_csv(hwe_file)

        # CNV context
        cnv_file = advanced_dir / "cnv_context.csv"
        if cnv_file.exists():
            data['cnv_context'] = pd.read_csv(cnv_file)

        # Shift classification
        class_file = advanced_dir / "shift_classification.csv"
        if class_file.exists():
            data['shift_classification'] = pd.read_csv(class_file)

        # Comprehensive report
        report_file = advanced_dir / "comprehensive_report.json"
        if report_file.exists():
            with open(report_file) as f:
                data['report'] = json.load(f)

    return data


def generate_enhanced_dashboard(data, output_file):
    """Generate comprehensive interactive HTML dashboard"""

    snp_df = data.get('snp_results')
    sample_qc = data.get('sample_qc')
    batch_pca = data.get('batch_pca')
    cluster_analysis = data.get('cluster_analysis')
    batch_effects = data.get('batch_effects')
    hwe_check = data.get('hwe_check')
    cnv_context = data.get('cnv_context')
    shift_class = data.get('shift_classification')
    report = data.get('report', {})

    # Prepare data for JavaScript
    total_snps = len(snp_df)
    total_samples = snp_df['sample'].nunique() if 'sample' in snp_df.columns else 0
    shifted_count = snp_df['has_shift'].sum() if 'has_shift' in snp_df.columns else 0

    # Get unique values for filters
    samples_list = sorted(snp_df['sample'].unique().tolist()) if 'sample' in snp_df.columns else []
    probes_list = sorted(snp_df['probe_id'].unique().tolist()) if 'probe_id' in snp_df.columns else []
    chromosomes = sorted(snp_df['chr'].unique().tolist()) if 'chr' in snp_df.columns else []
    genotypes = sorted(snp_df['genotype'].unique().tolist()) if 'genotype' in snp_df.columns else []

    # Batches from sample_qc if available
    batches_list = []
    if sample_qc is not None and 'batch' in sample_qc.columns:
        batches_list = sorted(sample_qc['batch'].dropna().unique().tolist())

    # Convert DataFrames to JSON for JavaScript
    snp_data_json = snp_df.head(1000).to_json(orient='records')  # First 1000 for initial display

    sample_qc_json = sample_qc.to_json(orient='records') if sample_qc is not None else '[]'
    cluster_json = cluster_analysis.to_json(orient='records') if cluster_analysis is not None else '[]'
    batch_effects_json = batch_effects.to_json(orient='records') if batch_effects is not None else '[]'
    hwe_json = hwe_check.to_json(orient='records') if hwe_check is not None else '[]'
    cnv_json = cnv_context.to_json(orient='records') if cnv_context is not None else '[]'
    shift_class_json = shift_class.to_json(orient='records') if shift_class is not None else '[]'

    # Classification counts
    class_counts = {'A_GLOBAL': 0, 'B_BATCH': 0, 'C_LOCUS': 0, 'D_SAMPLE': 0}
    if shift_class is not None and 'categories' in shift_class.columns:
        for cat in class_counts.keys():
            class_counts[cat] = shift_class['categories'].str.contains(cat, na=False).sum()

    # Genotype distribution
    gt_dist = snp_df['genotype'].value_counts().to_dict() if 'genotype' in snp_df.columns else {}

    html = f"""<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NovoScreen01 Enhanced Dashboard</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}

        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}

        .header {{
            background: white;
            padding: 20px 30px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }}

        .header h1 {{
            color: #667eea;
            font-size: 28px;
            margin-bottom: 5px;
        }}

        .header p {{
            color: #666;
            font-size: 14px;
        }}

        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}

        .stat-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}

        .stat-card .label {{
            color: #666;
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 8px;
        }}

        .stat-card .value {{
            color: #333;
            font-size: 32px;
            font-weight: bold;
        }}

        .stat-card.purple {{ border-left: 4px solid #667eea; }}
        .stat-card.orange {{ border-left: 4px solid #f59e0b; }}
        .stat-card.green {{ border-left: 4px solid #10b981; }}
        .stat-card.red {{ border-left: 4px solid #ef4444; }}

        .tabs {{
            background: white;
            border-radius: 10px 10px 0 0;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            display: flex;
            overflow-x: auto;
        }}

        .tab {{
            padding: 15px 25px;
            cursor: pointer;
            border: none;
            background: transparent;
            font-size: 14px;
            font-weight: 500;
            color: #666;
            transition: all 0.3s;
            border-bottom: 3px solid transparent;
            white-space: nowrap;
        }}

        .tab:hover {{
            background: #f3f4f6;
        }}

        .tab.active {{
            color: #667eea;
            border-bottom-color: #667eea;
            background: #f9fafb;
        }}

        .tab-content {{
            background: white;
            padding: 25px;
            border-radius: 0 0 10px 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            display: none;
        }}

        .tab-content.active {{
            display: block;
        }}

        .filter-panel {{
            background: #f9fafb;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            border: 1px solid #e5e7eb;
        }}

        .filter-panel h3 {{
            margin-bottom: 15px;
            color: #333;
            font-size: 16px;
        }}

        .filter-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
        }}

        .filter-group {{
            display: flex;
            flex-direction: column;
        }}

        .filter-group label {{
            font-size: 12px;
            color: #666;
            margin-bottom: 5px;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .filter-group select,
        .filter-group input {{
            padding: 10px;
            border: 1px solid #d1d5db;
            border-radius: 6px;
            font-size: 14px;
            background: white;
        }}

        .filter-group select:focus,
        .filter-group input:focus {{
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }}

        .multi-select {{
            max-height: 150px;
            overflow-y: auto;
            border: 1px solid #d1d5db;
            border-radius: 6px;
            padding: 10px;
            background: white;
        }}

        .multi-select label {{
            display: block;
            padding: 5px;
            font-size: 13px;
            color: #333;
            text-transform: none;
            letter-spacing: normal;
            font-weight: normal;
            cursor: pointer;
        }}

        .multi-select label:hover {{
            background: #f3f4f6;
        }}

        .multi-select input[type="checkbox"] {{
            margin-right: 8px;
        }}

        .action-buttons {{
            display: flex;
            gap: 10px;
            margin-top: 15px;
        }}

        .btn {{
            padding: 10px 20px;
            border: none;
            border-radius: 6px;
            font-size: 14px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.3s;
        }}

        .btn-primary {{
            background: #667eea;
            color: white;
        }}

        .btn-primary:hover {{
            background: #5568d3;
            transform: translateY(-1px);
            box-shadow: 0 4px 8px rgba(102, 126, 234, 0.3);
        }}

        .btn-secondary {{
            background: #f3f4f6;
            color: #333;
        }}

        .btn-secondary:hover {{
            background: #e5e7eb;
        }}

        .btn-export {{
            background: #10b981;
            color: white;
        }}

        .btn-export:hover {{
            background: #059669;
        }}

        .table-container {{
            overflow-x: auto;
            margin-top: 20px;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }}

        thead {{
            background: #f9fafb;
            position: sticky;
            top: 0;
        }}

        th {{
            padding: 12px;
            text-align: left;
            font-weight: 600;
            color: #374151;
            border-bottom: 2px solid #e5e7eb;
            white-space: nowrap;
        }}

        td {{
            padding: 10px 12px;
            border-bottom: 1px solid #f3f4f6;
        }}

        tbody tr:hover {{
            background: #f9fafb;
        }}

        .badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
        }}

        .badge-success {{ background: #d1fae5; color: #065f46; }}
        .badge-warning {{ background: #fef3c7; color: #92400e; }}
        .badge-danger {{ background: #fee2e2; color: #991b1b; }}
        .badge-info {{ background: #dbeafe; color: #1e40af; }}

        .classification-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}

        .class-card {{
            background: white;
            border: 2px solid #e5e7eb;
            border-radius: 8px;
            padding: 15px;
            text-align: center;
        }}

        .class-card.active {{
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }}

        .class-card .class-label {{
            font-size: 12px;
            color: #666;
            margin-bottom: 5px;
        }}

        .class-card .class-count {{
            font-size: 28px;
            font-weight: bold;
            color: #333;
        }}

        .class-card .class-desc {{
            font-size: 11px;
            color: #999;
            margin-top: 5px;
        }}

        .chart-container {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
        }}

        .info-box {{
            background: #eff6ff;
            border-left: 4px solid #3b82f6;
            padding: 15px;
            border-radius: 6px;
            margin-bottom: 15px;
        }}

        .info-box h4 {{
            color: #1e40af;
            margin-bottom: 8px;
            font-size: 14px;
        }}

        .info-box p {{
            color: #1e3a8a;
            font-size: 13px;
            line-height: 1.5;
        }}

        .search-box {{
            width: 100%;
            padding: 12px;
            border: 2px solid #e5e7eb;
            border-radius: 8px;
            font-size: 14px;
            margin-bottom: 15px;
        }}

        .search-box:focus {{
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }}

        .loading {{
            text-align: center;
            padding: 40px;
            color: #666;
        }}

        .no-data {{
            text-align: center;
            padding: 40px;
            color: #999;
        }}

        @media (max-width: 768px) {{
            .stats-grid {{
                grid-template-columns: 1fr;
            }}

            .filter-grid {{
                grid-template-columns: 1fr;
            }}

            .tabs {{
                flex-direction: column;
            }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🧬 NovoScreen01 Shift Analysis Dashboard</h1>
        <p>Interaktive Analyse von SNP-Shifts mit umfassender Diagnostik</p>
    </div>

    <div class="stats-grid">
        <div class="stat-card purple">
            <div class="label">Total SNPs</div>
            <div class="value">{total_snps:,}</div>
        </div>
        <div class="stat-card orange">
            <div class="label">Samples</div>
            <div class="value">{total_samples}</div>
        </div>
        <div class="stat-card red">
            <div class="label">Shifted SNPs</div>
            <div class="value">{shifted_count:,}</div>
        </div>
        <div class="stat-card green">
            <div class="label">Shift Rate</div>
            <div class="value">{(shifted_count/total_snps*100 if total_snps > 0 else 0):.1f}%</div>
        </div>
    </div>

    <div class="tabs">
        <button class="tab active" onclick="switchTab('overview')">📊 Übersicht</button>
        <button class="tab" onclick="switchTab('snp-data')">🔬 SNP Daten</button>
        <button class="tab" onclick="switchTab('sample-qc')">✅ Sample QC</button>
        <button class="tab" onclick="switchTab('classifications')">🎯 Klassifizierung</button>
        <button class="tab" onclick="switchTab('batch-effects')">📦 Batch-Effekte</button>
        <button class="tab" onclick="switchTab('cluster-analysis')">🎨 Cluster-Analyse</button>
        <button class="tab" onclick="switchTab('hwe-cnv')">🧪 HWE & CNV</button>
    </div>

    <!-- Overview Tab -->
    <div id="tab-overview" class="tab-content active">
        <h2 style="margin-bottom: 20px; color: #333;">Shift-Klassifizierung</h2>

        <div class="classification-grid">
            <div class="class-card">
                <div class="class-label">A: GLOBAL</div>
                <div class="class-count">{class_counts['A_GLOBAL']}</div>
                <div class="class-desc">Dye/Scanner/Prozess</div>
            </div>
            <div class="class-card">
                <div class="class-label">B: BATCH</div>
                <div class="class-count">{class_counts['B_BATCH']}</div>
                <div class="class-desc">Platten-spezifisch</div>
            </div>
            <div class="class-card">
                <div class="class-label">C: LOCUS</div>
                <div class="class-count">{class_counts['C_LOCUS']}</div>
                <div class="class-desc">SNP-spezifisch</div>
            </div>
            <div class="class-card">
                <div class="class-label">D: SAMPLE</div>
                <div class="class-count">{class_counts['D_SAMPLE']}</div>
                <div class="class-desc">Sample-Qualität</div>
            </div>
        </div>

        <div class="info-box">
            <h4>ℹ️ Interpretation</h4>
            <p><strong>A (Global):</strong> Alle Samples betroffen → Normalisierung, Scanner-Kalibrierung prüfen<br>
            <strong>B (Batch):</strong> Batch-spezifisch → Reagenzien-Lot, Temperatur, Prozess-Drift<br>
            <strong>C (Locus):</strong> SNP-spezifisch → Probe-Design, CNV, Strand-Mismatch<br>
            <strong>D (Sample):</strong> Einzelne Samples → DNA-Qualität, WGA, Degradation</p>
        </div>

        <h3 style="margin: 30px 0 15px; color: #333;">Genotyp-Verteilung</h3>
        <div class="chart-container">
            <div style="display: flex; gap: 20px; flex-wrap: wrap;">
                {''.join([f'<div style="flex: 1; min-width: 150px;"><div style="font-size: 12px; color: #666; margin-bottom: 5px;">{gt}</div><div style="font-size: 24px; font-weight: bold; color: #667eea;">{count:,}</div></div>' for gt, count in gt_dist.items()])}
            </div>
        </div>
    </div>

    <!-- SNP Data Tab -->
    <div id="tab-snp-data" class="tab-content">
        <div class="filter-panel">
            <h3>🔍 Filter & Auswahl</h3>
            <div class="filter-grid">
                <div class="filter-group">
                    <label>Samples auswählen</label>
                    <div class="multi-select" id="sample-filter">
                        <label><input type="checkbox" value="all" checked onchange="toggleAllSamples(this)"> <strong>Alle auswählen</strong></label>
                        {''.join([f'<label><input type="checkbox" class="sample-check" value="{s}" checked> {s}</label>' for s in samples_list[:20]])}
                    </div>
                </div>

                <div class="filter-group">
                    <label>Chromosom</label>
                    <select id="chr-filter" onchange="applyFilters()">
                        <option value="">Alle Chromosomen</option>
                        {''.join([f'<option value="{c}">{c}</option>' for c in chromosomes])}
                    </select>
                </div>

                <div class="filter-group">
                    <label>Genotyp</label>
                    <select id="genotype-filter" onchange="applyFilters()">
                        <option value="">Alle Genotypen</option>
                        {''.join([f'<option value="{g}">{g}</option>' for g in genotypes])}
                    </select>
                </div>

                <div class="filter-group">
                    <label>Nur Shifts anzeigen</label>
                    <select id="shift-filter" onchange="applyFilters()">
                        <option value="">Alle</option>
                        <option value="yes">Ja</option>
                        <option value="no">Nein</option>
                    </select>
                </div>
            </div>

            <div class="filter-group" style="margin-top: 15px;">
                <label>Probe-ID oder SNP suchen</label>
                <input type="text" class="search-box" id="snp-search" placeholder="z.B. rs123456 oder cg123456..." onkeyup="applyFilters()">
            </div>

            <div class="action-buttons">
                <button class="btn btn-primary" onclick="applyFilters()">Filter anwenden</button>
                <button class="btn btn-secondary" onclick="resetFilters()">Zurücksetzen</button>
                <button class="btn btn-export" onclick="exportTableToCSV('snp-table', 'snp_data_filtered.csv')">📥 CSV Export</button>
            </div>
        </div>

        <div class="table-container">
            <table id="snp-table">
                <thead>
                    <tr>
                        <th>Probe ID</th>
                        <th>Sample</th>
                        <th>Chr</th>
                        <th>Position</th>
                        <th>Genotype</th>
                        <th>Beta</th>
                        <th>Shift</th>
                        <th>Shift Score</th>
                    </tr>
                </thead>
                <tbody id="snp-table-body">
                    <tr><td colspan="8" class="loading">Lade Daten...</td></tr>
                </tbody>
            </table>
        </div>
        <div id="snp-pagination" style="margin-top: 15px; text-align: center;"></div>
    </div>

    <!-- Sample QC Tab -->
    <div id="tab-sample-qc" class="tab-content">
        <h2 style="margin-bottom: 20px; color: #333;">Sample Quality Control</h2>

        <input type="text" class="search-box" id="qc-search" placeholder="Sample suchen..." onkeyup="filterTable('qc-table', 'qc-search')">

        <div class="table-container">
            <table id="qc-table">
                <thead>
                    <tr>
                        <th>Sample</th>
                        <th>Call Rate</th>
                        <th>LRR SD</th>
                        <th>BAF Drift</th>
                        <th>Quality</th>
                        <th>Issues</th>
                    </tr>
                </thead>
                <tbody id="qc-table-body">
                </tbody>
            </table>
        </div>
    </div>

    <!-- Classifications Tab -->
    <div id="tab-classifications" class="tab-content">
        <h2 style="margin-bottom: 20px; color: #333;">Shift-Klassifizierung Details</h2>

        <input type="text" class="search-box" id="class-search" placeholder="Probe-ID oder Sample suchen..." onkeyup="filterTable('class-table', 'class-search')">

        <div class="table-container">
            <table id="class-table">
                <thead>
                    <tr>
                        <th>Probe ID</th>
                        <th>Sample</th>
                        <th>Kategorien</th>
                        <th>Shift Score</th>
                        <th>Primary Cause</th>
                    </tr>
                </thead>
                <tbody id="class-table-body">
                </tbody>
            </table>
        </div>
    </div>

    <!-- Batch Effects Tab -->
    <div id="tab-batch-effects" class="tab-content">
        <h2 style="margin-bottom: 20px; color: #333;">Batch-Effekt Analyse</h2>

        <div class="info-box">
            <h4>📦 Batch-Effekte identifizieren</h4>
            <p>Diese Tabelle zeigt SNPs mit signifikanten Unterschieden zwischen Batches/Platten.
            Filter nach p-value < 0.05 und delta_baf > 0.05 für relevante Batch-Effekte.</p>
        </div>

        <input type="text" class="search-box" id="batch-search" placeholder="Probe-ID suchen..." onkeyup="filterTable('batch-table', 'batch-search')">

        <div class="table-container">
            <table id="batch-table">
                <thead>
                    <tr>
                        <th>Probe ID</th>
                        <th>Delta BAF</th>
                        <th>p-value</th>
                        <th>F-statistic</th>
                        <th>Levene p-value</th>
                        <th>Signifikant</th>
                    </tr>
                </thead>
                <tbody id="batch-table-body">
                </tbody>
            </table>
        </div>
    </div>

    <!-- Cluster Analysis Tab -->
    <div id="tab-cluster-analysis" class="tab-content">
        <h2 style="margin-bottom: 20px; color: #333;">Cluster-Analyse</h2>

        <div class="info-box">
            <h4>🎨 Cluster-Zentren Bewertung</h4>
            <p>Erwartete Zentren: 0.0 (AA), 0.5 (AB), 1.0 (BB).
            Shift-Score > 0.10 deutet auf verschobene Cluster hin.
            Cluster-Trennung < 6 zeigt schwache Separation.</p>
        </div>

        <input type="text" class="search-box" id="cluster-search" placeholder="Probe-ID oder Sample suchen..." onkeyup="filterTable('cluster-table', 'cluster-search')">

        <div class="table-container">
            <table id="cluster-table">
                <thead>
                    <tr>
                        <th>Probe ID</th>
                        <th>Sample</th>
                        <th>Center 0 (AA)</th>
                        <th>Center 1 (AB)</th>
                        <th>Center 2 (BB)</th>
                        <th>Shift Score</th>
                        <th>Cluster Sep.</th>
                    </tr>
                </thead>
                <tbody id="cluster-table-body">
                </tbody>
            </table>
        </div>
    </div>

    <!-- HWE & CNV Tab -->
    <div id="tab-hwe-cnv" class="tab-content">
        <h2 style="margin-bottom: 20px; color: #333;">HWE & CNV Analyse</h2>

        <h3 style="margin-bottom: 15px; color: #333;">Hardy-Weinberg Equilibrium Check</h3>
        <div class="info-box">
            <h4>🧪 HWE-Deviation</h4>
            <p>p-value < 0.001 deutet auf Strand-/Allele-Mapping-Fehler oder technische Artefakte hin.</p>
        </div>

        <input type="text" class="search-box" id="hwe-search" placeholder="Probe-ID suchen..." onkeyup="filterTable('hwe-table', 'hwe-search')">

        <div class="table-container" style="max-height: 400px; overflow-y: auto;">
            <table id="hwe-table">
                <thead>
                    <tr>
                        <th>Probe ID</th>
                        <th>Chi² Statistic</th>
                        <th>HWE p-value</th>
                        <th>AA Count</th>
                        <th>AB Count</th>
                        <th>BB Count</th>
                        <th>Deviation</th>
                    </tr>
                </thead>
                <tbody id="hwe-table-body">
                </tbody>
            </table>
        </div>

        <h3 style="margin: 30px 0 15px; color: #333;">Copy Number Variation Context</h3>
        <div class="info-box">
            <h4>🧬 CNV-Likelihood</h4>
            <p>LRR-Mean deutlich ≠ 0 deutet auf Deletion/Duplikation hin.
            AB-Split > 0.15 zeigt gespaltene Heterozygoten-Cluster.</p>
        </div>

        <input type="text" class="search-box" id="cnv-search" placeholder="Probe-ID suchen..." onkeyup="filterTable('cnv-table', 'cnv-search')">

        <div class="table-container" style="max-height: 400px; overflow-y: auto;">
            <table id="cnv-table">
                <thead>
                    <tr>
                        <th>Probe ID</th>
                        <th>LRR Mean</th>
                        <th>LRR Variance</th>
                        <th>AB Split</th>
                        <th>CNV Likelihood</th>
                    </tr>
                </thead>
                <tbody id="cnv-table-body">
                </tbody>
            </table>
        </div>
    </div>

    <script>
        // Data loaded from Python
        const snpData = {snp_data_json};
        const sampleQC = {sample_qc_json};
        const clusterData = {cluster_json};
        const batchEffects = {batch_effects_json};
        const hweData = {hwe_json};
        const cnvData = {cnv_json};
        const shiftClass = {shift_class_json};

        let currentPage = 1;
        const rowsPerPage = 50;
        let filteredData = [...snpData];

        // Tab switching
        function switchTab(tabId) {{
            // Hide all tabs
            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));

            // Show selected tab
            document.getElementById('tab-' + tabId).classList.add('active');
            event.target.classList.add('active');

            // Load data for tab
            loadTabData(tabId);
        }}

        function loadTabData(tabId) {{
            switch(tabId) {{
                case 'snp-data':
                    renderSNPTable();
                    break;
                case 'sample-qc':
                    renderSampleQCTable();
                    break;
                case 'classifications':
                    renderClassificationTable();
                    break;
                case 'batch-effects':
                    renderBatchEffectsTable();
                    break;
                case 'cluster-analysis':
                    renderClusterTable();
                    break;
                case 'hwe-cnv':
                    renderHWETable();
                    renderCNVTable();
                    break;
            }}
        }}

        // Sample selection
        function toggleAllSamples(checkbox) {{
            const checks = document.querySelectorAll('.sample-check');
            checks.forEach(c => c.checked = checkbox.checked);
            applyFilters();
        }}

        // Apply filters
        function applyFilters() {{
            const selectedSamples = Array.from(document.querySelectorAll('.sample-check:checked')).map(c => c.value);
            const chr = document.getElementById('chr-filter').value;
            const genotype = document.getElementById('genotype-filter').value;
            const shiftFilter = document.getElementById('shift-filter').value;
            const searchTerm = document.getElementById('snp-search').value.toLowerCase();

            filteredData = snpData.filter(row => {{
                if (selectedSamples.length > 0 && !selectedSamples.includes(row.sample)) return false;
                if (chr && row.chr != chr) return false;
                if (genotype && row.genotype != genotype) return false;
                if (shiftFilter === 'yes' && !row.has_shift) return false;
                if (shiftFilter === 'no' && row.has_shift) return false;
                if (searchTerm && !row.probe_id.toLowerCase().includes(searchTerm)) return false;
                return true;
            }});

            currentPage = 1;
            renderSNPTable();
        }}

        function resetFilters() {{
            document.querySelectorAll('.sample-check').forEach(c => c.checked = true);
            document.getElementById('chr-filter').value = '';
            document.getElementById('genotype-filter').value = '';
            document.getElementById('shift-filter').value = '';
            document.getElementById('snp-search').value = '';
            filteredData = [...snpData];
            currentPage = 1;
            renderSNPTable();
        }}

        // Render SNP table with pagination
        function renderSNPTable() {{
            const tbody = document.getElementById('snp-table-body');
            const start = (currentPage - 1) * rowsPerPage;
            const end = start + rowsPerPage;
            const pageData = filteredData.slice(start, end);

            if (pageData.length === 0) {{
                tbody.innerHTML = '<tr><td colspan="8" class="no-data">Keine Daten gefunden</td></tr>';
                return;
            }}

            tbody.innerHTML = pageData.map(row => `
                <tr>
                    <td>${{row.probe_id || 'N/A'}}</td>
                    <td>${{row.sample || 'N/A'}}</td>
                    <td>${{row.chr || 'N/A'}}</td>
                    <td>${{row.position || 'N/A'}}</td>
                    <td><span class="badge badge-info">${{row.genotype || 'NC'}}</span></td>
                    <td>${{row.beta !== null && row.beta !== undefined ? row.beta.toFixed(4) : 'N/A'}}</td>
                    <td>${{row.has_shift ? '<span class="badge badge-danger">Ja</span>' : '<span class="badge badge-success">Nein</span>'}}</td>
                    <td>${{row.shift_score !== null && row.shift_score !== undefined ? row.shift_score.toFixed(4) : 'N/A'}}</td>
                </tr>
            `).join('');

            // Pagination
            const totalPages = Math.ceil(filteredData.length / rowsPerPage);
            document.getElementById('snp-pagination').innerHTML = `
                <button class="btn btn-secondary" onclick="changePage(-1)" ${{currentPage === 1 ? 'disabled' : ''}}>← Zurück</button>
                <span style="margin: 0 15px; color: #666;">Seite ${{currentPage}} von ${{totalPages}} (${{filteredData.length}} Ergebnisse)</span>
                <button class="btn btn-secondary" onclick="changePage(1)" ${{currentPage === totalPages ? 'disabled' : ''}}>Weiter →</button>
            `;
        }}

        function changePage(delta) {{
            currentPage += delta;
            renderSNPTable();
        }}

        // Render Sample QC table
        function renderSampleQCTable() {{
            const tbody = document.getElementById('qc-table-body');

            if (sampleQC.length === 0) {{
                tbody.innerHTML = '<tr><td colspan="6" class="no-data">Keine QC-Daten verfügbar</td></tr>';
                return;
            }}

            tbody.innerHTML = sampleQC.map(row => {{
                const quality = row.quality || 'UNKNOWN';
                const qualityBadge = quality === 'GOOD' ? 'success' : quality === 'WARNING' ? 'warning' : 'danger';

                return `
                    <tr>
                        <td>${{row.sample}}</td>
                        <td>${{row.call_rate ? (row.call_rate * 100).toFixed(2) + '%' : 'N/A'}}</td>
                        <td>${{row.lrr_sd ? row.lrr_sd.toFixed(4) : 'N/A'}}</td>
                        <td>${{row.baf_drift ? row.baf_drift.toFixed(4) : 'N/A'}}</td>
                        <td><span class="badge badge-${{qualityBadge}}">${{quality}}</span></td>
                        <td>${{row.issues || 'None'}}</td>
                    </tr>
                `;
            }}).join('');
        }}

        // Render Classification table
        function renderClassificationTable() {{
            const tbody = document.getElementById('class-table-body');

            if (shiftClass.length === 0) {{
                tbody.innerHTML = '<tr><td colspan="5" class="no-data">Keine Klassifizierung verfügbar</td></tr>';
                return;
            }}

            tbody.innerHTML = shiftClass.map(row => `
                <tr>
                    <td>${{row.probe_id}}</td>
                    <td>${{row.sample || 'N/A'}}</td>
                    <td>${{row.categories || 'NONE'}}</td>
                    <td>${{row.shift_score ? row.shift_score.toFixed(4) : 'N/A'}}</td>
                    <td>${{row.primary_cause || 'N/A'}}</td>
                </tr>
            `).join('');
        }}

        // Render Batch Effects table
        function renderBatchEffectsTable() {{
            const tbody = document.getElementById('batch-table-body');

            if (batchEffects.length === 0) {{
                tbody.innerHTML = '<tr><td colspan="6" class="no-data">Keine Batch-Effekt-Daten verfügbar</td></tr>';
                return;
            }}

            tbody.innerHTML = batchEffects.map(row => {{
                const significant = row.p_value < 0.05 && row.delta_baf > 0.05;
                return `
                    <tr>
                        <td>${{row.probe_id}}</td>
                        <td>${{row.delta_baf ? row.delta_baf.toFixed(4) : 'N/A'}}</td>
                        <td>${{row.p_value ? row.p_value.toExponential(3) : 'N/A'}}</td>
                        <td>${{row.f_statistic ? row.f_statistic.toFixed(4) : 'N/A'}}</td>
                        <td>${{row.levene_p ? row.levene_p.toFixed(4) : 'N/A'}}</td>
                        <td>${{significant ? '<span class="badge badge-warning">Ja</span>' : '<span class="badge badge-success">Nein</span>'}}</td>
                    </tr>
                `;
            }}).join('');
        }}

        // Render Cluster table
        function renderClusterTable() {{
            const tbody = document.getElementById('cluster-table-body');

            if (clusterData.length === 0) {{
                tbody.innerHTML = '<tr><td colspan="7" class="no-data">Keine Cluster-Daten verfügbar</td></tr>';
                return;
            }}

            tbody.innerHTML = clusterData.map(row => `
                <tr>
                    <td>${{row.probe_id}}</td>
                    <td>${{row.sample}}</td>
                    <td>${{row.center_0 ? row.center_0.toFixed(4) : 'N/A'}}</td>
                    <td>${{row.center_1 ? row.center_1.toFixed(4) : 'N/A'}}</td>
                    <td>${{row.center_2 ? row.center_2.toFixed(4) : 'N/A'}}</td>
                    <td>${{row.shift_score ? row.shift_score.toFixed(4) : 'N/A'}}</td>
                    <td>${{row.cluster_separation ? row.cluster_separation.toFixed(2) : 'N/A'}}</td>
                </tr>
            `).join('');
        }}

        // Render HWE table
        function renderHWETable() {{
            const tbody = document.getElementById('hwe-table-body');

            if (hweData.length === 0) {{
                tbody.innerHTML = '<tr><td colspan="7" class="no-data">Keine HWE-Daten verfügbar</td></tr>';
                return;
            }}

            tbody.innerHTML = hweData.map(row => {{
                const deviated = row.hwe_p < 0.001;
                return `
                    <tr>
                        <td>${{row.probe_id}}</td>
                        <td>${{row.chi2_stat ? row.chi2_stat.toFixed(4) : 'N/A'}}</td>
                        <td>${{row.hwe_p ? row.hwe_p.toExponential(3) : 'N/A'}}</td>
                        <td>${{row.aa_count || 0}}</td>
                        <td>${{row.ab_count || 0}}</td>
                        <td>${{row.bb_count || 0}}</td>
                        <td>${{deviated ? '<span class="badge badge-warning">Ja</span>' : '<span class="badge badge-success">Nein</span>'}}</td>
                    </tr>
                `;
            }}).join('');
        }}

        // Render CNV table
        function renderCNVTable() {{
            const tbody = document.getElementById('cnv-table-body');

            if (cnvData.length === 0) {{
                tbody.innerHTML = '<tr><td colspan="5" class="no-data">Keine CNV-Daten verfügbar</td></tr>';
                return;
            }}

            tbody.innerHTML = cnvData.map(row => `
                <tr>
                    <td>${{row.probe_id}}</td>
                    <td>${{row.lrr_mean ? row.lrr_mean.toFixed(4) : 'N/A'}}</td>
                    <td>${{row.lrr_variance ? row.lrr_variance.toFixed(4) : 'N/A'}}</td>
                    <td>${{row.ab_split ? row.ab_split.toFixed(4) : 'N/A'}}</td>
                    <td>${{row.cnv_likelihood || 'LOW'}}</td>
                </tr>
            `).join('');
        }}

        // Generic table filter
        function filterTable(tableId, searchId) {{
            const input = document.getElementById(searchId);
            const filter = input.value.toLowerCase();
            const table = document.getElementById(tableId);
            const tr = table.getElementsByTagName('tr');

            for (let i = 1; i < tr.length; i++) {{
                const row = tr[i];
                const text = row.textContent || row.innerText;
                row.style.display = text.toLowerCase().includes(filter) ? '' : 'none';
            }}
        }}

        // Export table to CSV
        function exportTableToCSV(tableId, filename) {{
            const table = document.getElementById(tableId);
            let csv = [];
            const rows = table.querySelectorAll('tr');

            for (let row of rows) {{
                let cols = row.querySelectorAll('td, th');
                let csvrow = [];
                for (let col of cols) {{
                    csvrow.push('"' + col.textContent.replace(/"/g, '""') + '"');
                }}
                csv.push(csvrow.join(','));
            }}

            const csvContent = csv.join('\\n');
            const blob = new Blob([csvContent], {{ type: 'text/csv;charset=utf-8;' }});
            const link = document.createElement('a');
            const url = URL.createObjectURL(blob);
            link.setAttribute('href', url);
            link.setAttribute('download', filename);
            link.style.visibility = 'hidden';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        }}

        // Initialize on load
        window.addEventListener('DOMContentLoaded', () => {{
            renderSNPTable();
        }});
    </script>
</body>
</html>
"""

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"✓ Enhanced dashboard created: {output_file}")
    return True


def main():
    parser = argparse.ArgumentParser(description='Generate Enhanced HTML Dashboard')
    parser.add_argument('--results-dir', default='output_idat', help='Results directory')
    args = parser.parse_args()

    results_dir = Path(args.results_dir)

    if not results_dir.exists():
        print(f"ERROR: Results directory not found: {results_dir}")
        return 1

    print("="*70)
    print("  ENHANCED DASHBOARD GENERATOR")
    print("="*70)
    print()

    # Load all data
    data = load_all_data(results_dir)
    if data is None:
        return 1

    # Generate dashboard
    output_file = results_dir / "dashboard_enhanced.html"
    if generate_enhanced_dashboard(data, output_file):
        print()
        print("="*70)
        print("  DASHBOARD CREATED!")
        print("="*70)
        print(f"\nOpen: {output_file}")
        print()
        return 0
    else:
        return 1


if __name__ == "__main__":
    sys.exit(main())
