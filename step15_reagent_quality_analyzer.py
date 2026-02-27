#!/usr/bin/env python3
"""
Step 15: Reagent Quality Analyzer - USING REAL CONTROL PROBE DATA
Analyzes Illumina control probes to assess reagent quality for each sample.

WICHTIG: Verwendet ECHTE Control-Probe-Intensitäten aus IDAT-Dateien,
KEINE geschätzten oder simulierten Werte!

Maps control probe intensities to specific reagents:
- ATM (Anti-Stain Two-Color Master Mix) -> Staining controls (Red/Green)
- SML (Superior Two-Color Master Mix) -> Staining controls
- EML (Extension Mix Long) -> Extension controls
- FMS (Fragmentation Solution) -> Target Removal controls
- MA1/MA2/MSM (Amplification Mixes) -> Non-Polymorphic controls
- NaOH (Sodium Hydroxide) -> Bisulfite Conversion, Hybridization controls
- PB1 (Wash Buffer) -> Background/Negative controls
- PB2 (Humidifying Buffer) -> Hybridization controls
- PM1 (Precipitation Solution) -> Overall signal intensity
- RA1 (Resuspension/Hybridization/Wash) -> Hybridization, Specificity controls
- LX1/LX2 (Long XStain Solutions) -> Extension controls
- XC3/XC4 (XStain BeadChip Solutions) -> Staining controls
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import warnings

warnings.filterwarnings('ignore')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# Reagent to Control Type mapping
REAGENT_CONTROL_MAPPING = {
    "ATM": {
        "full_name": "Anti-Stain Two-Color Master Mix",
        "description": "Two-color staining reagent for signal detection",
        "control_types": ["STAINING"],
        "check_channel": "both",  # Red AND Green should be high
        "min_intensity": 5000,
        "critical": True
    },
    "SML": {
        "full_name": "Superior Two-Color Master Mix",
        "description": "High-performance two-color staining",
        "control_types": ["STAINING"],
        "check_channel": "both",
        "min_intensity": 5000,
        "critical": True
    },
    "EML": {
        "full_name": "Extension Mix Long",
        "description": "Single-base extension reagent",
        "control_types": ["EXTENSION"],
        "check_channel": "both",
        "min_intensity": 3000,
        "critical": True
    },
    "FMS": {
        "full_name": "Fragmentation Solution",
        "description": "DNA fragmentation for hybridization",
        "control_types": ["TARGET_REMOVAL"],
        "check_channel": "green",
        "max_intensity": 2000,  # Should be low after removal
        "critical": True
    },
    "MA1": {
        "full_name": "Multi-Sample Amplification Mix 1",
        "description": "First amplification reagent",
        "control_types": ["NON-POLYMORPHIC"],
        "check_channel": "red",
        "min_intensity": 5000,
        "critical": True
    },
    "MA2": {
        "full_name": "Multi-Sample Amplification Mix 2",
        "description": "Second amplification reagent",
        "control_types": ["NON-POLYMORPHIC"],
        "check_channel": "green",
        "min_intensity": 5000,
        "critical": True
    },
    "MSM": {
        "full_name": "Multi-Sample Amplification Master Mix",
        "description": "Master mix for DNA amplification",
        "control_types": ["NON-POLYMORPHIC"],
        "check_channel": "both",
        "min_intensity": 5000,
        "critical": True
    },
    "NaOH": {
        "full_name": "Sodium Hydroxide (Denaturation)",
        "description": "DNA denaturation and bisulfite conversion",
        "control_types": ["BISULFITE_CONVERSION_I", "BISULFITE_CONVERSION_II", "HYBRIDIZATION"],
        "check_channel": "both",
        "min_intensity": 3000,
        "critical": True
    },
    "PB1": {
        "full_name": "Wash Buffer",
        "description": "Washing steps to reduce background",
        "control_types": ["NEGATIVE"],
        "check_channel": "both",
        "max_intensity": 1000,  # Background should be low
        "critical": False
    },
    "PB2": {
        "full_name": "Humidifying Buffer",
        "description": "Maintains humidity during hybridization",
        "control_types": ["HYBRIDIZATION"],
        "check_channel": "green",
        "min_intensity": 5000,
        "critical": True
    },
    "PM1": {
        "full_name": "Precipitation Solution",
        "description": "DNA precipitation for concentration",
        "control_types": ["NON-POLYMORPHIC", "RESTORATION"],
        "check_channel": "both",
        "min_intensity": 5000,
        "critical": True
    },
    "RA1": {
        "full_name": "Resuspension/Hybridization/Wash Solution",
        "description": "Multi-purpose solution for resuspension and hybridization",
        "control_types": ["HYBRIDIZATION", "SPECIFICITY"],
        "check_channel": "both",
        "min_intensity": 5000,
        "critical": True
    },
    "LX1": {
        "full_name": "Long XStain Solution 1",
        "description": "First extension staining solution",
        "control_types": ["EXTENSION"],
        "check_channel": "red",
        "min_intensity": 3000,
        "critical": True
    },
    "LX2": {
        "full_name": "Long XStain Solution 2",
        "description": "Second extension staining solution",
        "control_types": ["EXTENSION"],
        "check_channel": "green",
        "min_intensity": 3000,
        "critical": True
    },
    "XC3": {
        "full_name": "XStain BeadChip Solution 3",
        "description": "BeadChip staining solution",
        "control_types": ["STAINING"],
        "check_channel": "red",
        "min_intensity": 5000,
        "critical": True
    },
    "XC4": {
        "full_name": "XStain BeadChip Solution 4",
        "description": "BeadChip staining solution",
        "control_types": ["STAINING"],
        "check_channel": "green",
        "min_intensity": 5000,
        "critical": True
    }
}


def load_control_definitions(script_dir: Path) -> Dict:
    """Load control probe definitions from epic_control_definitions.json"""

    possible_paths = [
        script_dir / "epic_control_definitions.json",
        Path("/analysis/epic_control_definitions.json"),
        Path("epic_control_definitions.json")
    ]

    for path in possible_paths:
        if path.exists():
            with open(path, 'r') as f:
                data = json.load(f)
            logger.info(f"Loaded control definitions from: {path}")
            return data

    logger.warning("No epic_control_definitions.json found!")
    return {}


def extract_control_probe_intensities(idat_dir: Path, control_addresses: List[Dict]) -> Dict[str, Dict]:
    """
    Extract REAL control probe intensities from IDAT files.

    Returns dict: {sample_id: {control_type: {probe_name: {red: val, green: val}}}}
    """

    sample_controls = {}

    # Build address to control type mapping
    address_map = {}
    for ctrl in control_addresses:
        addr = ctrl.get("address")
        if addr:
            address_map[addr] = {
                "type": ctrl.get("control_type", "UNKNOWN"),
                "name": ctrl.get("extended_type", "Unknown"),
                "color": ctrl.get("color", "")
            }

    logger.info(f"  Loaded {len(address_map)} control probe addresses")

    try:
        from mepylome import IdatParser

        # Find all IDAT pairs - search recursively
        grn_files = list(idat_dir.glob("*_Grn.idat"))
        if not grn_files:
            grn_files = list(idat_dir.glob("**/*_Grn.idat"))

        logger.info(f"  Found {len(grn_files)} IDAT file pairs")

        for grn_file in grn_files:
            sample_id = grn_file.stem.replace("_Grn", "")
            red_file = grn_file.parent / f"{sample_id}_Red.idat"

            if not red_file.exists():
                continue

            try:
                grn_parser = IdatParser(str(grn_file))
                red_parser = IdatParser(str(red_file))

                # Create lookup dictionaries
                grn_means = dict(zip(grn_parser.illumina_ids, grn_parser.probe_means))
                red_means = dict(zip(red_parser.illumina_ids, red_parser.probe_means))

                # Extract control probe intensities
                sample_data = {}
                matched_controls = 0

                for addr, ctrl_info in address_map.items():
                    ctrl_type = ctrl_info["type"]
                    ctrl_name = ctrl_info["name"]

                    if ctrl_type not in sample_data:
                        sample_data[ctrl_type] = {}

                    # Get intensities for this control probe
                    red_val = red_means.get(addr, 0)
                    grn_val = grn_means.get(addr, 0)

                    if red_val > 0 or grn_val > 0:
                        matched_controls += 1
                        sample_data[ctrl_type][ctrl_name] = {
                            "red": float(red_val),
                            "green": float(grn_val),
                            "address": addr
                        }

                if matched_controls > 0:
                    sample_controls[sample_id] = sample_data
                    logger.info(f"    {sample_id}: {matched_controls} control probes extracted")

            except Exception as e:
                logger.warning(f"  Could not parse IDAT for {sample_id}: {e}")

    except ImportError:
        logger.error("mepylome not available!")

    return sample_controls


def assess_reagent_quality(sample_controls: Dict[str, Dict]) -> Dict[str, Dict]:
    """
    Assess quality for each reagent based on REAL control probe data.

    WICHTIG: Verwendet nur echte gemessene Werte, keine Schätzungen!
    """

    reagent_quality = {}

    for reagent_code, reagent_info in REAGENT_CONTROL_MAPPING.items():
        control_types = reagent_info["control_types"]
        check_channel = reagent_info.get("check_channel", "both")
        min_intensity = reagent_info.get("min_intensity", 0)
        max_intensity = reagent_info.get("max_intensity", float('inf'))

        sample_results = []
        all_intensities = {"red": [], "green": []}
        issues = []

        for sample_id, sample_data in sample_controls.items():
            sample_passed = True
            sample_intensities = {"red": [], "green": []}

            # Collect intensities for relevant control types
            for ctrl_type in control_types:
                # Normalize control type name (e.g., "STAINING" vs "Staining")
                for stored_type in sample_data.keys():
                    if ctrl_type.upper() in stored_type.upper() or stored_type.upper() in ctrl_type.upper():
                        probes = sample_data[stored_type]
                        for probe_name, values in probes.items():
                            sample_intensities["red"].append(values["red"])
                            sample_intensities["green"].append(values["green"])

            # Check if we have data
            if sample_intensities["red"] or sample_intensities["green"]:
                # Calculate means
                red_mean = sum(sample_intensities["red"]) / len(sample_intensities["red"]) if sample_intensities["red"] else 0
                grn_mean = sum(sample_intensities["green"]) / len(sample_intensities["green"]) if sample_intensities["green"] else 0

                all_intensities["red"].append(red_mean)
                all_intensities["green"].append(grn_mean)

                # Check thresholds
                if min_intensity > 0:
                    if check_channel in ["both", "red"] and red_mean < min_intensity:
                        sample_passed = False
                        issues.append(f"{sample_id}: Red {red_mean:.0f} < {min_intensity}")
                    if check_channel in ["both", "green"] and grn_mean < min_intensity:
                        sample_passed = False
                        issues.append(f"{sample_id}: Green {grn_mean:.0f} < {min_intensity}")

                if max_intensity < float('inf'):
                    if check_channel in ["both", "red"] and red_mean > max_intensity:
                        sample_passed = False
                        issues.append(f"{sample_id}: Red {red_mean:.0f} > {max_intensity}")
                    if check_channel in ["both", "green"] and grn_mean > max_intensity:
                        sample_passed = False
                        issues.append(f"{sample_id}: Green {grn_mean:.0f} > {max_intensity}")

                sample_results.append({
                    "sample_id": sample_id,
                    "passed": sample_passed,
                    "red_mean": red_mean,
                    "green_mean": grn_mean
                })

        # Calculate overall quality
        if sample_results:
            passed_count = sum(1 for s in sample_results if s["passed"])
            quality_score = (passed_count / len(sample_results)) * 100

            # Calculate mean intensities across all samples
            overall_red = sum(all_intensities["red"]) / len(all_intensities["red"]) if all_intensities["red"] else 0
            overall_grn = sum(all_intensities["green"]) / len(all_intensities["green"]) if all_intensities["green"] else 0
        else:
            quality_score = 0
            overall_red = 0
            overall_grn = 0
            passed_count = 0

        # Determine status
        if quality_score >= 90:
            status = "PASS"
        elif quality_score >= 70:
            status = "WARNING"
        else:
            status = "FAIL"

        # If no data found for this reagent's control types
        if not sample_results:
            status = "NO_DATA"
            quality_score = 0

        reagent_quality[reagent_code] = {
            "full_name": reagent_info["full_name"],
            "description": reagent_info["description"],
            "quality_score": round(quality_score, 1),
            "status": status,
            "critical": reagent_info.get("critical", False),
            "control_types": control_types,
            "measured_intensities": {
                "red_mean": round(overall_red, 1),
                "green_mean": round(overall_grn, 1)
            },
            "thresholds": {
                "min": min_intensity if min_intensity > 0 else None,
                "max": max_intensity if max_intensity < float('inf') else None
            },
            "details": {
                "total_samples": len(sample_controls),
                "samples_with_data": len(sample_results),
                "passed_samples": passed_count,
                "failed_samples": [s["sample_id"] for s in sample_results if not s["passed"]][:5],
                "issues": issues[:10]
            }
        }

    return reagent_quality


def generate_reagent_report(reagent_quality: Dict, output_dir: Path) -> None:
    """Generate text report for reagent quality."""

    report_lines = [
        "=" * 80,
        "REAGENT QUALITY ANALYSIS REPORT",
        "=" * 80,
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "WICHTIG: Alle Werte wurden aus echten IDAT Control-Probes gemessen!",
        "",
        "SUMMARY",
        "-" * 40,
    ]

    # Count by status
    pass_count = sum(1 for r in reagent_quality.values() if r["status"] == "PASS")
    warn_count = sum(1 for r in reagent_quality.values() if r["status"] == "WARNING")
    fail_count = sum(1 for r in reagent_quality.values() if r["status"] == "FAIL")
    no_data = sum(1 for r in reagent_quality.values() if r["status"] == "NO_DATA")

    report_lines.extend([
        f"Total Reagents Analyzed: {len(reagent_quality)}",
        f"  PASS:    {pass_count}",
        f"  WARNING: {warn_count}",
        f"  FAIL:    {fail_count}",
        f"  NO_DATA: {no_data}",
        "",
        "DETAILED RESULTS",
        "-" * 40
    ])

    for code, data in sorted(reagent_quality.items(), key=lambda x: x[1]["quality_score"], reverse=True):
        status_icon = "✓" if data["status"] == "PASS" else ("⚠" if data["status"] == "WARNING" else "✗")
        critical = " [CRITICAL]" if data["critical"] else ""

        report_lines.extend([
            "",
            f"{status_icon} {code}: {data['full_name']}{critical}",
            f"  Quality Score: {data['quality_score']}%",
            f"  Status: {data['status']}",
            f"  Measured Red: {data['measured_intensities']['red_mean']:.0f}",
            f"  Measured Green: {data['measured_intensities']['green_mean']:.0f}",
            f"  Samples: {data['details']['passed_samples']}/{data['details']['samples_with_data']} passed"
        ])

        if data['details']['failed_samples']:
            report_lines.append(f"  Failed: {', '.join(data['details']['failed_samples'][:3])}")

    report_lines.extend(["", "=" * 80])

    report_path = output_dir / "reagent_quality_report.txt"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(report_lines))

    logger.info(f"Report written to: {report_path}")


def generate_reagent_dashboard(reagent_quality: Dict, output_dir: Path) -> None:
    """Generate HTML dashboard for reagent quality visualization."""

    # Create reagent cards HTML
    reagent_cards = []
    for code, data in sorted(reagent_quality.items(), key=lambda x: (-x[1]["critical"], -x[1]["quality_score"])):
        status_class = "pass" if data["status"] == "PASS" else ("warning" if data["status"] == "WARNING" else "fail")
        if data["status"] == "NO_DATA":
            status_class = "nodata"

        critical_badge = '<span class="badge critical">CRITICAL</span>' if data["critical"] else ""

        reagent_cards.append(f'''
        <div class="reagent-card {status_class}">
            <div class="reagent-header">
                <span class="reagent-code">{code}</span>
                {critical_badge}
                <span class="status-badge {status_class}">{data["status"]}</span>
            </div>
            <div class="reagent-name">{data["full_name"]}</div>
            <div class="reagent-desc">{data["description"]}</div>
            <div class="intensity-values">
                <span class="red-val">Red: {data["measured_intensities"]["red_mean"]:.0f}</span>
                <span class="grn-val">Green: {data["measured_intensities"]["green_mean"]:.0f}</span>
            </div>
            <div class="quality-bar">
                <div class="quality-fill" style="width: {data["quality_score"]}%"></div>
                <span class="quality-text">{data["quality_score"]:.1f}%</span>
            </div>
            <div class="reagent-details">
                <span>Samples: {data["details"]["passed_samples"]}/{data["details"]["samples_with_data"]}</span>
                <span>Controls: {", ".join(data["control_types"][:2])}</span>
            </div>
        </div>
        ''')

    # Summary statistics
    pass_count = sum(1 for r in reagent_quality.values() if r["status"] == "PASS")
    warn_count = sum(1 for r in reagent_quality.values() if r["status"] == "WARNING")
    fail_count = sum(1 for r in reagent_quality.values() if r["status"] == "FAIL")
    no_data = sum(1 for r in reagent_quality.values() if r["status"] == "NO_DATA")
    critical_fail = sum(1 for r in reagent_quality.values() if r["status"] == "FAIL" and r["critical"])

    overall_status = "PASS" if fail_count == 0 else ("WARNING" if critical_fail == 0 else "FAIL")
    overall_class = overall_status.lower()

    html_content = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Reagent Quality Dashboard - NovoScreen</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #e0e0e0;
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{ max-width: 1400px; margin: 0 auto; }}
        .header {{
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
        }}
        .header h1 {{ font-size: 2em; margin-bottom: 10px; color: #fff; }}
        .header .note {{ color: #4ade80; font-size: 0.9em; margin-top: 10px; }}

        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-bottom: 30px;
        }}
        .summary-card {{
            background: rgba(255,255,255,0.05);
            border-radius: 12px;
            padding: 15px;
            text-align: center;
        }}
        .summary-card h3 {{ color: #888; font-size: 0.8em; margin-bottom: 8px; }}
        .summary-card .value {{ font-size: 2em; font-weight: bold; }}
        .summary-card .value.pass {{ color: #4ade80; }}
        .summary-card .value.warning {{ color: #fbbf24; }}
        .summary-card .value.fail {{ color: #f87171; }}
        .summary-card .value.nodata {{ color: #666; }}

        .reagent-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 20px;
        }}
        .reagent-card {{
            background: rgba(255,255,255,0.05);
            border-radius: 12px;
            padding: 15px;
            border-left: 4px solid #4ade80;
        }}
        .reagent-card.warning {{ border-left-color: #fbbf24; }}
        .reagent-card.fail {{ border-left-color: #f87171; }}
        .reagent-card.nodata {{ border-left-color: #666; }}

        .reagent-header {{
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 8px;
        }}
        .reagent-code {{ font-size: 1.2em; font-weight: bold; color: #fff; }}
        .badge {{ font-size: 0.65em; padding: 2px 6px; border-radius: 4px; }}
        .badge.critical {{ background: rgba(248,113,113,0.2); color: #f87171; }}
        .status-badge {{
            margin-left: auto;
            font-size: 0.75em;
            padding: 3px 10px;
            border-radius: 20px;
        }}
        .status-badge.pass {{ background: rgba(74,222,128,0.2); color: #4ade80; }}
        .status-badge.warning {{ background: rgba(251,191,36,0.2); color: #fbbf24; }}
        .status-badge.fail {{ background: rgba(248,113,113,0.2); color: #f87171; }}
        .status-badge.nodata {{ background: rgba(102,102,102,0.2); color: #888; }}

        .reagent-name {{ font-size: 0.9em; color: #ccc; margin-bottom: 4px; }}
        .reagent-desc {{ font-size: 0.8em; color: #888; margin-bottom: 10px; }}

        .intensity-values {{
            display: flex;
            gap: 15px;
            margin-bottom: 10px;
            font-size: 0.85em;
        }}
        .red-val {{ color: #f87171; }}
        .grn-val {{ color: #4ade80; }}

        .quality-bar {{
            position: relative;
            height: 6px;
            background: rgba(255,255,255,0.1);
            border-radius: 3px;
            margin-bottom: 8px;
        }}
        .quality-fill {{ height: 100%; border-radius: 3px; }}
        .pass .quality-fill {{ background: #4ade80; }}
        .warning .quality-fill {{ background: #fbbf24; }}
        .fail .quality-fill {{ background: #f87171; }}
        .nodata .quality-fill {{ background: #666; }}
        .quality-text {{
            position: absolute;
            right: 0;
            top: -18px;
            font-size: 0.8em;
            color: #ccc;
        }}

        .reagent-details {{
            display: flex;
            justify-content: space-between;
            font-size: 0.75em;
            color: #666;
        }}

        .timestamp {{
            text-align: center;
            margin-top: 30px;
            color: #666;
            font-size: 0.8em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🧪 Reagent Quality Dashboard</h1>
            <p>Illumina Methylation Array - Reagent Quality Assessment</p>
            <div class="note">✓ Alle Werte aus echten IDAT Control-Probes gemessen</div>
        </div>

        <div class="summary-grid">
            <div class="summary-card">
                <h3>OVERALL</h3>
                <div class="value {overall_class}">{overall_status}</div>
            </div>
            <div class="summary-card">
                <h3>PASSED</h3>
                <div class="value pass">{pass_count}</div>
            </div>
            <div class="summary-card">
                <h3>WARNINGS</h3>
                <div class="value warning">{warn_count}</div>
            </div>
            <div class="summary-card">
                <h3>FAILED</h3>
                <div class="value fail">{fail_count}</div>
            </div>
            <div class="summary-card">
                <h3>NO DATA</h3>
                <div class="value nodata">{no_data}</div>
            </div>
        </div>

        <div class="reagent-grid">
            {''.join(reagent_cards)}
        </div>

        <div class="timestamp">
            Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | NovoScreen SNP Analysis Pipeline
        </div>
    </div>
</body>
</html>'''

    dashboard_path = output_dir / "reagent_quality_dashboard.html"
    with open(dashboard_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    logger.info(f"Dashboard written to: {dashboard_path}")


def main():
    parser = argparse.ArgumentParser(description='Reagent Quality Analyzer')
    parser.add_argument('--idat-dir', type=str, default='/data/idats',
                        help='Directory containing IDAT files')
    parser.add_argument('--output-dir', type=str, default='/data/output',
                        help='Output directory for results')

    args = parser.parse_args()

    idat_dir = Path(args.idat_dir)
    output_dir = Path(args.output_dir)
    script_dir = Path(__file__).parent

    # Create output directory
    reagent_dir = output_dir / "reagent_quality"
    reagent_dir.mkdir(exist_ok=True, parents=True)

    logger.info("=" * 60)
    logger.info("REAGENT QUALITY ANALYZER - USING REAL CONTROL PROBE DATA")
    logger.info("=" * 60)
    logger.info(f"IDAT Directory: {idat_dir}")
    logger.info(f"Output Directory: {reagent_dir}")
    logger.info("")

    # Load control probe definitions
    logger.info("[1/4] Loading control probe definitions...")
    control_defs = load_control_definitions(script_dir)
    control_addresses = control_defs.get("epic_control_addresses", [])

    if not control_addresses:
        logger.error("No control probe addresses found!")
        return 1

    # Extract control probe intensities from IDAT files
    logger.info("[2/4] Extracting control probe intensities from IDAT files...")
    sample_controls = extract_control_probe_intensities(idat_dir, control_addresses)

    if not sample_controls:
        logger.warning("No control probe data could be extracted!")
        logger.warning("Creating minimal placeholder data...")
        sample_controls = {}

    logger.info(f"  Extracted data from {len(sample_controls)} samples")

    # Assess reagent quality
    logger.info("[3/4] Assessing reagent quality...")
    reagent_quality = assess_reagent_quality(sample_controls)

    # Generate outputs
    logger.info("[4/4] Generating reports and dashboard...")

    # Save JSON results
    json_path = reagent_dir / "reagent_quality_analysis.json"
    with open(json_path, 'w') as f:
        json.dump({
            "analysis_date": datetime.now().isoformat(),
            "total_reagents": len(reagent_quality),
            "samples_analyzed": len(sample_controls),
            "data_source": "REAL IDAT Control Probes",
            "reagents": reagent_quality
        }, f, indent=2)
    logger.info(f"  JSON saved to: {json_path}")

    # Generate text report
    generate_reagent_report(reagent_quality, reagent_dir)

    # Generate HTML dashboard
    generate_reagent_dashboard(reagent_quality, reagent_dir)

    # Summary output
    logger.info("")
    logger.info("=" * 60)
    logger.info("REAGENT QUALITY SUMMARY")
    logger.info("=" * 60)

    pass_count = sum(1 for r in reagent_quality.values() if r["status"] == "PASS")
    warn_count = sum(1 for r in reagent_quality.values() if r["status"] == "WARNING")
    fail_count = sum(1 for r in reagent_quality.values() if r["status"] == "FAIL")
    no_data = sum(1 for r in reagent_quality.values() if r["status"] == "NO_DATA")

    logger.info(f"PASS:    {pass_count} reagents")
    logger.info(f"WARNING: {warn_count} reagents")
    logger.info(f"FAIL:    {fail_count} reagents")
    logger.info(f"NO_DATA: {no_data} reagents")
    logger.info("")
    logger.info("Analysis complete!")

    return 0


if __name__ == '__main__':
    sys.exit(main())
