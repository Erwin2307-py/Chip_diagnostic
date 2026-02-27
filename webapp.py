#!/usr/bin/env python3
"""
NovoScreen SNP Analysis - Complete Web Interface
Mit Dateiauswahl, Einstellungen und Live-Monitoring

Primary Port: 5013 (automatic fallback to 5014, 5015, etc.)

Features:
- Automatic port cleanup: Kills old processes on port 5013 before starting
- Automatic port fallback: Tries alternative ports if 5013 is unavailable
- Cross-platform support: Windows, Linux, macOS
- Authentication: novogenia / Novo?1415!
- Docker container management
- Live analysis monitoring with real-time logs
- Multi-chip batch processing

Startup Behavior:
1. Kills all existing processes on port 5013 (Windows: taskkill, Linux/Mac: SIGTERM)
2. Waits 1 second for port to be fully released
3. Attempts to bind port 5013
4. If port 5013 is still unavailable, automatically tries ports 5014-5017
5. Provides clear error messages if no ports are available
"""
from flask import Flask, render_template_string, jsonify, request, send_file, Response
from functools import wraps
import os
import threading
import subprocess
import json
from pathlib import Path
from datetime import datetime
import time
import sys
import queue

# ============================================
# PASSWORT-SCHUTZ KONFIGURATION
# ============================================
APP_USERNAME = "novogenia"
APP_PASSWORD = "Novo?1415!"

def check_auth(username, password):
    """Prueft ob Benutzername und Passwort korrekt sind"""
    return username == APP_USERNAME and password == APP_PASSWORD

def authenticate():
    """Sendet 401 Response fuer Login-Aufforderung"""
    return Response(
        'Zugang verweigert. Bitte Login-Daten eingeben.\n'
        'Access denied. Please provide valid credentials.',
        401,
        {'WWW-Authenticate': 'Basic realm="Novogenia Genome Analyze - Login Required"'}
    )

def requires_auth(f):
    """Decorator fuer Passwort-geschuetzte Routen"""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated

# WICHTIG: Docker API Version setzen BEVOR docker verwendet wird
os.environ['DOCKER_API_VERSION'] = '1.44'

# Import chip detector for multi-chip support
sys.path.insert(0, str(Path(__file__).parent))
from chip_detector import ChipDetector

# Global queue for folder dialog results
folder_dialog_queue = queue.Queue()

app = Flask(__name__)


def convert_windows_path_to_docker(path: str) -> str:
    """
    Convert Windows path to Docker-compatible format for volume mounts.

    Examples:
        D:\\N10L6194\\208638430166 -> /d/N10L6194/208638430166
        C:\\Users\\Test -> /c/Users/Test
        D:/N10L6194/208638430166 -> /d/N10L6194/208638430166
    """
    if not path:
        return path

    # Normalize path: replace backslashes with forward slashes
    path = path.replace('\\', '/')

    # Check if it's a Windows drive letter path (e.g., D:/... or D:...)
    if len(path) >= 2 and path[1] == ':':
        drive_letter = path[0].lower()
        rest_of_path = path[2:]  # Skip the colon
        # Ensure rest_of_path starts with /
        if not rest_of_path.startswith('/'):
            rest_of_path = '/' + rest_of_path
        return f"/{drive_letter}{rest_of_path}"

    return path


# Docker image configuration - try multiple image names
# Local images first, then remote/hub images
DOCKER_IMAGE_NAMES = [
    'genome-studio-complete:latest',           # Local build - PRIORITY (has EPIC fix)
    'genome-studio-complete',                  # Without tag
    'erwin2307/genome-studio-complete:latest', # Docker Hub (secondary)
    'erwin2307/novogenia-genome-analyze:latest', # Docker Hub (legacy)
    'novogenia-genome-analyze:latest',
    'novoscreen-snp-analysis:latest',
    'genome-studio-pipeline:latest',
    'novoscreen-pipeline:latest'
]

def get_docker_image():
    """Find the first available Docker image from the list"""
    try:
        docker_env = os.environ.copy()
        docker_env['DOCKER_API_VERSION'] = '1.44'
        result = subprocess.run(['docker', 'images', '--format', '{{.Repository}}:{{.Tag}}'],
                               capture_output=True, text=True, env=docker_env)
        available_images = result.stdout.strip().split('\n')

        for image_name in DOCKER_IMAGE_NAMES:
            if image_name in available_images:
                return image_name

        # Fallback to first in list
        return DOCKER_IMAGE_NAMES[0]
    except:
        return DOCKER_IMAGE_NAMES[0]

# Cache the docker image name
DOCKER_IMAGE = None

def get_cached_docker_image():
    """Get cached Docker image name or detect it"""
    global DOCKER_IMAGE
    if DOCKER_IMAGE is None:
        DOCKER_IMAGE = get_docker_image()
        print(f"[INFO] Using Docker image: {DOCKER_IMAGE}")
    return DOCKER_IMAGE

# Global state
analysis_state = {
    'status': 'idle',  # idle, running, complete, error
    'progress': 0,
    'current_step': '',
    'log': [],
    'diagnostic_log': [],  # Separate diagnostic log for QC/PCA/CNV etc.
    'error': None,
    'start_time': None,
    'end_time': None,
    'results': {},
    'docker_process': None,
    'sample_qc_status': {}  # {chip_serial: {sample_id: {failed: bool, reason: str, details: str, call_rate: float}}}
}

# Keywords that indicate diagnostic/QC log entries
DIAGNOSTIC_KEYWORDS = [
    'PCA', 'CNV', 'HWE', 'cluster', 'DIAGNOSTIC', 'K-Means', 'Clustering',
    'comprehensive_snp', 'Batch', 'Quality', 'correlation', 'call_rate',
    'Call Rate', 'CallRate', 'variance', 'monomorphic', 'shift', 'SHIFT',
    'KRITISCH', 'WARNUNG', 'AUFFÄLLIG', 'ERROR', 'FAILED', 'LOW_QUALITY',
    'contamination', 'Kontamination', 'outlier', 'Ausreißer', 'heterozygosity',
    'Sample QC', 'Probe QC', 'failed samples', 'problematic', 'anomaly'
]

def is_diagnostic_entry(line: str) -> bool:
    """Check if a log line is a diagnostic entry"""
    return any(keyword.lower() in line.lower() for keyword in DIAGNOSTIC_KEYWORDS)

def parse_qc_from_log(line: str, chip_serial: str = None):
    """Parse QC information from log lines and update sample_qc_status"""
    global analysis_state

    line_lower = line.lower()
    import re

    # Parse sample processing status from Step 2 (IDAT Extraction)
    # Format: [1/24] 208646160007_R01C01 or [STEP2] [1/24] 208646160007_R01C01
    step2_match = re.search(r'\[(\d+)/24\]\s*(\d{12})_(R\d{2}C\d{2})', line)
    if step2_match:
        sample_num = int(step2_match.group(1))
        detected_chip_serial = step2_match.group(2)
        sample_id = step2_match.group(3)

        effective_chip_serial = chip_serial or detected_chip_serial

        if effective_chip_serial not in analysis_state['sample_qc_status']:
            analysis_state['sample_qc_status'][effective_chip_serial] = {}

        # Mark sample as "processing" (will be updated to passed/failed after Step 3)
        if sample_id not in analysis_state['sample_qc_status'][effective_chip_serial]:
            analysis_state['sample_qc_status'][effective_chip_serial][sample_id] = {
                'failed': False,
                'processing': True,
                'step': 'IDAT Extraction'
            }

    # Parse beta extraction results from Step 2
    # Format: Extracted 538,631 beta values (538,631 matched)
    beta_match = re.search(r'extracted\s+([\d,]+)\s+beta\s+values', line_lower)
    if beta_match:
        # Update last processed sample to show extraction complete
        pass  # Beta extraction info already logged

    # NEW: Parse [SAMPLE QC] format from step3_snp_analyzer_lowmem.py
    # Format: [SAMPLE QC] 208646160007_R01C01 R01C01 FAILED - Call Rate: 85.00% (< 90%)
    # Format: [SAMPLE QC] 208646160007_R01C01 R01C01 PASSED - Call Rate: 98.50%, Shift Rate: 5.0%
    # Format: [SAMPLE QC] 208646160007_R01C01 R01C01 WARNING - Call Rate: 93.00% (< 95%)
    if '[sample qc]' in line_lower:
        # Extract chip serial from full sample name (e.g., 208646160007_R01C01)
        full_sample_match = re.search(r'(\d{12})_(R\d{2}C\d{2})', line)
        if full_sample_match:
            detected_chip_serial = full_sample_match.group(1)
            sample_id = full_sample_match.group(2)

            # Use detected chip serial if none provided
            effective_chip_serial = chip_serial or detected_chip_serial

            if effective_chip_serial not in analysis_state['sample_qc_status']:
                analysis_state['sample_qc_status'][effective_chip_serial] = {}

            # Parse status and metrics
            if 'failed' in line_lower:
                # Extract call rate percentage
                call_rate_pct_match = re.search(r'call rate[:\s]*(\d+\.?\d*)%', line_lower)
                call_rate_pct = float(call_rate_pct_match.group(1)) if call_rate_pct_match else 0

                # Extract shift rate percentage
                shift_rate_pct_match = re.search(r'shift rate[:\s]*(\d+\.?\d*)%', line_lower)
                shift_rate_pct = float(shift_rate_pct_match.group(1)) if shift_rate_pct_match else 0

                if 'call rate' in line_lower and call_rate_pct < 90:
                    reason = 'Call Rate zu niedrig'
                    details = f'Call Rate: {call_rate_pct:.1f}% (< 90%)'
                elif 'shift rate' in line_lower and shift_rate_pct > 20:
                    reason = 'Hohe Shift-Rate'
                    details = f'Shift Rate: {shift_rate_pct:.1f}% (> 20%)'
                else:
                    reason = 'QC Fehler'
                    details = line[line.find('FAILED'):] if 'FAILED' in line else line[-80:]

                analysis_state['sample_qc_status'][effective_chip_serial][sample_id] = {
                    'failed': True,
                    'reason': reason,
                    'details': details,
                    'call_rate': call_rate_pct / 100 if call_rate_pct > 0 else None
                }

            elif 'warning' in line_lower:
                call_rate_pct_match = re.search(r'call rate[:\s]*(\d+\.?\d*)%', line_lower)
                call_rate_pct = float(call_rate_pct_match.group(1)) if call_rate_pct_match else 0

                analysis_state['sample_qc_status'][effective_chip_serial][sample_id] = {
                    'failed': False,
                    'warning': True,
                    'reason': 'Warnung',
                    'details': f'Call Rate: {call_rate_pct:.1f}% (< 95%)',
                    'call_rate': call_rate_pct / 100 if call_rate_pct > 0 else None
                }

            elif 'passed' in line_lower:
                call_rate_pct_match = re.search(r'call rate[:\s]*(\d+\.?\d*)%', line_lower)
                call_rate_pct = float(call_rate_pct_match.group(1)) if call_rate_pct_match else 100

                shift_rate_pct_match = re.search(r'shift rate[:\s]*(\d+\.?\d*)%', line_lower)
                shift_rate_pct = float(shift_rate_pct_match.group(1)) if shift_rate_pct_match else 0

                analysis_state['sample_qc_status'][effective_chip_serial][sample_id] = {
                    'failed': False,
                    'call_rate': call_rate_pct / 100,
                    'shift_rate': shift_rate_pct / 100
                }

            return  # Early return after parsing [SAMPLE QC] line

    # Pattern: Sample R01C01 failed - Call rate: 0.85 (< 0.90)
    # Call rate failure pattern (legacy format)
    call_rate_match = re.search(r'(R\d{2}C\d{2}).*(?:call[_\s]?rate|callrate)[:\s]*(\d+\.?\d*)', line_lower)
    if call_rate_match:
        sample_id = call_rate_match.group(1).upper()
        call_rate = float(call_rate_match.group(2))

        # Normalize call rate if it's a percentage (> 1)
        if call_rate > 1:
            call_rate = call_rate / 100

        if chip_serial:
            if chip_serial not in analysis_state['sample_qc_status']:
                analysis_state['sample_qc_status'][chip_serial] = {}

            if call_rate < 0.90:
                analysis_state['sample_qc_status'][chip_serial][sample_id] = {
                    'failed': True,
                    'reason': 'Call Rate zu niedrig',
                    'details': f'Call Rate: {call_rate:.2%} (< 90%)',
                    'call_rate': call_rate
                }
            else:
                analysis_state['sample_qc_status'][chip_serial][sample_id] = {
                    'failed': False,
                    'call_rate': call_rate
                }

    # Failed sample pattern
    failed_match = re.search(r'(R\d{2}C\d{2}).*(?:failed|fehler|error)', line_lower)
    if failed_match and 'call_rate' not in line_lower and '[sample qc]' not in line_lower:
        sample_id = failed_match.group(1).upper()
        if chip_serial:
            if chip_serial not in analysis_state['sample_qc_status']:
                analysis_state['sample_qc_status'][chip_serial] = {}

            # Determine failure reason
            if 'cluster' in line_lower or 'k-means' in line_lower:
                reason = 'Clustering-Fehler'
                details = 'Sample zeigt abnormales Clustering-Verhalten'
            elif 'contamination' in line_lower or 'kontamination' in line_lower:
                reason = 'Kontamination'
                details = 'Sample zeigt Anzeichen von Verunreinigung'
            elif 'outlier' in line_lower or 'ausreißer' in line_lower:
                reason = 'Ausreißer'
                details = 'Sample ist statistischer Ausreißer'
            elif 'heterozygosity' in line_lower:
                reason = 'Heterozygotie-Fehler'
                details = 'Unerwartete Heterozygotie-Rate'
            else:
                reason = 'QC Fehler'
                details = line[:100]

            analysis_state['sample_qc_status'][chip_serial][sample_id] = {
                'failed': True,
                'reason': reason,
                'details': details
            }

    # Low quality pattern
    low_quality_match = re.search(r'(R\d{2}C\d{2}).*(?:low[_\s]?quality|niedrige[_\s]?qualität|kritisch)', line_lower)
    if low_quality_match:
        sample_id = low_quality_match.group(1).upper()
        if chip_serial:
            if chip_serial not in analysis_state['sample_qc_status']:
                analysis_state['sample_qc_status'][chip_serial] = {}

            analysis_state['sample_qc_status'][chip_serial][sample_id] = {
                'failed': True,
                'reason': 'Niedrige Qualität',
                'details': 'Sample hat kritisch niedrige Qualitätswerte'
            }

    # Shift detection pattern
    shift_match = re.search(r'(R\d{2}C\d{2}).*shift.*(\d+\.?\d*)%', line_lower)
    if shift_match and '[sample qc]' not in line_lower:
        sample_id = shift_match.group(1).upper()
        shift_rate = float(shift_match.group(2))
        if chip_serial and shift_rate > 20:  # >20% shift rate is problematic
            if chip_serial not in analysis_state['sample_qc_status']:
                analysis_state['sample_qc_status'][chip_serial] = {}

            analysis_state['sample_qc_status'][chip_serial][sample_id] = {
                'failed': True,
                'reason': 'Hohe Shift-Rate',
                'details': f'Shift-Rate: {shift_rate:.1f}% (> 20%)'
            }

# ============================================
# LOKALER MODUS - Ohne Docker direkt auf dem System
# ============================================
# Wenn True: Analyse läuft direkt mit Python (ohne Docker)
# Wenn False: Analyse läuft im Docker-Container
USE_LOCAL_MODE = True  # LOKALER MODUS AKTIVIERT

# Configuration
# Get script directory for default paths
_script_dir = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/')

# Use local directories - im gleichen Ordner wie das Skript
config = {
    'idat_dir': f'{_script_dir}/208491470155',
    'manifest_file': f'{_script_dir}/ManifestFile/NovoScreen01_20032937X376089_A2.csv',
    'manifest_dir': f'{_script_dir}/ManifestFile',  # Konfigurierbar für Manifest-Ordner
    'output_dir': f'{_script_dir}/output_idat',  # Lokaler Output-Ordner
    'temp_dir': f'{_script_dir}/temp',  # Lokaler Temp-Ordner
    'illumina_manifest_dir': f'{_script_dir}/illumina_manifests',  # Lokale Illumina-Manifeste
    'manifest_type': 'custom',  # 'custom' = eigenes Manifest (Standard), 'auto' = automatisch, oder spezifisch: 'EPIC_v1', 'EPIC_v2', 'HM450', etc.
    'use_illumina_manifest': False,  # Wird automatisch auf True gesetzt wenn manifest_type != 'custom'
    'analysis_mode': 3  # 1=Standard(5 steps), 2=Standard+Shift(6 steps), 3=Full Diagnostics+PCA+CNV+HWE(12 steps) - DEFAULT: MODE 3
}

# Available manifest types
# NovoScreen manifest is embedded in Docker image at /data/manifest/
# Illumina manifests are in Docker container erwin2307/illumina-manifests on Docker Hub
# They are mounted via --volumes-from or via named volume
# Structure inside illumina-manifests container:
#   /manifests/gsa/         - GSA manifests
#   /manifests/epic_v1/     - EPIC v1.0 manifests
#   /manifests/epic_v2/     - EPIC v2.0 manifests
#   /manifests/novoscreen/  - NovoScreen manifest

# Docker Hub container for Illumina manifests
ILLUMINA_MANIFESTS_IMAGE = 'erwin2307/illumina-manifests:latest'
ILLUMINA_MANIFESTS_CONTAINER_NAME = 'illumina-manifests-data'

def ensure_illumina_manifests_container():
    """
    Stellt sicher, dass der illumina-manifests Container von Docker Hub läuft.
    Der Container wird als Data-Container verwendet und stellt Manifeste über --volumes-from bereit.
    Returns: Container-Name oder None bei Fehler
    """
    import subprocess
    docker_env = os.environ.copy()
    docker_env['DOCKER_API_VERSION'] = '1.44'

    # Prüfe ob Container bereits läuft oder existiert
    try:
        result = subprocess.run(
            ['docker', 'ps', '-a', '--filter', f'name={ILLUMINA_MANIFESTS_CONTAINER_NAME}', '--format', '{{.Names}}'],
            capture_output=True, text=True, env=docker_env
        )
        if ILLUMINA_MANIFESTS_CONTAINER_NAME in result.stdout:
            # Container existiert - prüfe ob er läuft
            result2 = subprocess.run(
                ['docker', 'ps', '--filter', f'name={ILLUMINA_MANIFESTS_CONTAINER_NAME}', '--format', '{{.Names}}'],
                capture_output=True, text=True, env=docker_env
            )
            if ILLUMINA_MANIFESTS_CONTAINER_NAME in result2.stdout:
                print(f"[INFO] Illumina-Manifests Container '{ILLUMINA_MANIFESTS_CONTAINER_NAME}' läuft bereits")
                return ILLUMINA_MANIFESTS_CONTAINER_NAME
            else:
                # Container existiert aber läuft nicht - starte ihn
                print(f"[INFO] Starte existierenden Illumina-Manifests Container...")
                subprocess.run(['docker', 'start', ILLUMINA_MANIFESTS_CONTAINER_NAME],
                              capture_output=True, env=docker_env)
                return ILLUMINA_MANIFESTS_CONTAINER_NAME
    except Exception as e:
        print(f"[WARN] Fehler beim Prüfen des Containers: {e}")

    # Container existiert nicht - ziehe Image und erstelle Container
    try:
        print(f"[INFO] Ziehe Illumina-Manifests Image von Docker Hub: {ILLUMINA_MANIFESTS_IMAGE}")
        pull_result = subprocess.run(
            ['docker', 'pull', ILLUMINA_MANIFESTS_IMAGE],
            capture_output=True, text=True, env=docker_env
        )
        if pull_result.returncode != 0:
            print(f"[ERROR] Docker pull fehlgeschlagen: {pull_result.stderr}")
            return None

        # Erstelle und starte Data-Container (läuft im Hintergrund mit tail -f /dev/null)
        print(f"[INFO] Erstelle Illumina-Manifests Data-Container...")
        create_result = subprocess.run(
            ['docker', 'run', '-d', '--name', ILLUMINA_MANIFESTS_CONTAINER_NAME,
             ILLUMINA_MANIFESTS_IMAGE, 'tail', '-f', '/dev/null'],
            capture_output=True, text=True, env=docker_env
        )
        if create_result.returncode != 0:
            print(f"[ERROR] Container-Erstellung fehlgeschlagen: {create_result.stderr}")
            return None

        print(f"[INFO] Illumina-Manifests Container '{ILLUMINA_MANIFESTS_CONTAINER_NAME}' erfolgreich gestartet")
        return ILLUMINA_MANIFESTS_CONTAINER_NAME

    except Exception as e:
        print(f"[ERROR] Fehler beim Erstellen des Containers: {e}")
        return None

def stop_illumina_manifests_container():
    """Stoppt den Illumina-Manifests Container (optional, für Cleanup)"""
    import subprocess
    docker_env = os.environ.copy()
    docker_env['DOCKER_API_VERSION'] = '1.44'
    try:
        subprocess.run(['docker', 'stop', ILLUMINA_MANIFESTS_CONTAINER_NAME],
                      capture_output=True, env=docker_env)
        print(f"[INFO] Illumina-Manifests Container gestoppt")
    except:
        pass

AVAILABLE_MANIFESTS = {
    'custom': {
        'name': 'NovoScreen (Custom) - Im Docker-Image',
        'description': 'NovoScreen Custom Array Manifest (bereits im Docker-Image enthalten)',
        'dir': None,  # None = use embedded manifest in Docker image, no mount needed
        'file': '/data/manifest/NovoScreen01_20032937X376089_A2.csv',  # Path inside container
        'embedded': True,  # Flag to indicate manifest is embedded in Docker image
        'docker_path': None  # No separate docker path needed
    },
    'GSA_A1': {
        'name': 'GSA v3.0 A1 (Global Screening Array)',
        'description': 'Illumina GSA v3.0 A1 - 654,027 Marker (aus Docker-Container)',
        'dir': None,  # Will be loaded from Docker container
        'file': 'GSA-24v3-0_A1.csv',
        'embedded': False,
        'docker_path': '/manifests/gsa/GSA-24v3-0_A1.csv'  # Path inside illumina-manifests container
    },
    'GSA_A2': {
        'name': 'GSA v3.0 A2 (Global Screening Array)',
        'description': 'Illumina GSA v3.0 A2 - 654,027 Marker (aus Docker-Container)',
        'dir': None,
        'file': 'GSA-24v3-0_A2.csv',
        'embedded': False,
        'docker_path': '/manifests/gsa/GSA-24v3-0_A2.csv'
    },
    'EPIC_B4': {
        'name': 'EPIC v1.0 B5 CSV (850k probes)',
        'description': 'Infinium MethylationEPIC v1.0 B5 - 866,553 CpG Sites (CSV format, aus Docker-Container)',
        'dir': None,
        'file': 'infinium-methylationepic-v-1-0-b5-manifest-file.csv',
        'embedded': False,
        'docker_path': '/manifests/epic_v1/infinium-methylationepic-v-1-0-b5-manifest-file.csv'
    },
    'EPIC_B5': {
        'name': 'EPIC v1.0 B5 (850k probes)',
        'description': 'Infinium MethylationEPIC v1.0 B5 - 866,553 CpG Sites (aus Docker-Container)',
        'dir': None,
        'file': 'infinium-methylationepic-v-1-0-b5-manifest-file.csv',
        'embedded': False,
        'docker_path': '/manifests/epic_v1/infinium-methylationepic-v-1-0-b5-manifest-file.csv'
    },
    'EPIC_v2_A1': {
        'name': 'EPIC v2.0 A1 (935k probes)',
        'description': 'Infinium MethylationEPIC v2.0 A1 - 937,055 CpG Sites (aus Docker-Container)',
        'dir': None,
        'file': 'EPIC-8v2-0_A1.csv',
        'embedded': False,
        'docker_path': '/manifests/epic_v2/EPIC-8v2-0_A1.csv'
    },
    'EPIC_v2_A2': {
        'name': 'EPIC v2.0 A2 (935k probes)',
        'description': 'Infinium MethylationEPIC v2.0 A2 - 937,690 CpG Sites (aus Docker-Container)',
        'dir': None,
        'file': 'EPIC-8v2-0_A2.csv',
        'embedded': False,
        'docker_path': '/manifests/epic_v2/EPIC-8v2-0_A2.csv'
    }
}

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NovoScreen SNP Analyse</title>
    <!-- Cache-Busting: Force browser to reload fresh content -->
    <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
    <meta http-equiv="Pragma" content="no-cache">
    <meta http-equiv="Expires" content="0">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
        }

        .header {
            background: white;
            padding: 20px 30px;
            border-radius: 10px 10px 0 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            text-align: center;
        }

        .header h1 {
            color: #667eea;
            font-size: 2em;
            margin-bottom: 5px;
        }

        .settings-panel {
            background: white;
            padding: 25px;
            border-top: 2px solid #e2e8f0;
        }

        .settings-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }

        .setting-group {
            display: flex;
            flex-direction: column;
        }

        .setting-group label {
            font-weight: 600;
            color: #334155;
            margin-bottom: 8px;
            font-size: 0.9em;
        }

        .setting-group input[type="text"] {
            padding: 10px;
            border: 2px solid #e2e8f0;
            border-radius: 5px;
            font-size: 0.9em;
            transition: border-color 0.3s;
        }

        .setting-group input[type="text"]:focus {
            outline: none;
            border-color: #667eea;
        }

        .setting-group select {
            width: 100%;
            padding: 10px;
            border: 2px solid #e2e8f0;
            border-radius: 5px;
            font-size: 0.9em;
            background: white;
            cursor: pointer;
            pointer-events: auto !important;
            -webkit-appearance: menulist;
            -moz-appearance: menulist;
            appearance: menulist;
            position: relative;
            z-index: 100;
            transition: border-color 0.3s;
        }

        .setting-group select:hover {
            border-color: #cbd5e1;
        }

        .setting-group select:focus {
            outline: none;
            border-color: #667eea;
        }

        .setting-group select option {
            background: white;
            color: #334155;
            padding: 10px;
        }

        .file-select-btn {
            background: #64748b;
            color: white;
            padding: 8px 15px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 0.85em;
            margin-top: 5px;
            transition: background 0.3s;
        }

        .file-select-btn:hover {
            background: #475569;
        }

        .control-panel {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-top: 20px;
            border-top: 2px solid #e2e8f0;
        }

        .btn-start {
            background: #10b981;
            color: white;
            padding: 15px 40px;
            border: none;
            border-radius: 8px;
            font-size: 1.1em;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.3s;
            box-shadow: 0 4px 6px rgba(16, 185, 129, 0.3);
        }

        .btn-start:hover:not(:disabled) {
            background: #059669;
        }

        .btn-start:disabled {
            background: #94a3b8;
            cursor: not-allowed;
            box-shadow: none;
        }

        .btn-refresh {
            background: #f59e0b;
            color: white;
            padding: 12px 30px;
            border: none;
            border-radius: 8px;
            font-size: 1em;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.3s;
            box-shadow: 0 4px 6px rgba(245, 158, 11, 0.3);
        }

        .btn-refresh:hover {
            background: #d97706;
        }

        .btn-stop {
            background: #ef4444;
            color: white;
            padding: 12px 30px;
            border: none;
            border-radius: 8px;
            font-size: 1em;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.3s;
        }

        .btn-stop:hover {
            background: #dc2626;
        }

        /* Chip/Sample Selection Panel Styles */
        .selection-panel {
            background: #f8fafc;
            padding: 20px;
            border-radius: 8px;
            margin: 15px 0;
            border: 2px solid #e2e8f0;
        }

        .selection-panel h3 {
            color: #334155;
            margin-bottom: 15px;
            font-size: 1.1em;
        }

        .selection-controls {
            margin-bottom: 15px;
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
        }

        .btn-select {
            background: #667eea;
            color: white;
            padding: 8px 16px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 0.9em;
            transition: background 0.3s;
        }

        .btn-select:hover {
            background: #5a67d8;
        }

        .btn-select.secondary {
            background: #94a3b8;
        }

        .btn-select.secondary:hover {
            background: #64748b;
        }

        .chip-checkbox-group {
            background: white;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 10px;
            border: 2px solid #e2e8f0;
            transition: border-color 0.3s;
        }

        .chip-checkbox-group:hover {
            border-color: #667eea;
        }

        .chip-checkbox-group.unchecked {
            opacity: 0.6;
            background: #f1f5f9;
        }

        .chip-checkbox-header {
            display: flex;
            align-items: center;
            gap: 12px;
            flex-wrap: wrap;
        }

        .chip-checkbox-header input[type="checkbox"] {
            width: 20px;
            height: 20px;
            cursor: pointer;
        }

        .chip-checkbox-header label {
            flex: 1;
            cursor: pointer;
            font-size: 0.95em;
        }

        .chip-checkbox-header label strong {
            color: #334155;
        }

        .btn-expand {
            background: #e2e8f0;
            color: #475569;
            padding: 6px 12px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 0.85em;
            transition: background 0.3s;
        }

        .btn-expand:hover {
            background: #cbd5e1;
        }

        .sample-checkboxes {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(100px, 1fr));
            gap: 8px;
            margin-top: 12px;
            padding-top: 12px;
            border-top: 1px solid #e2e8f0;
        }

        .sample-checkbox-label {
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 0.85em;
            color: #475569;
            cursor: pointer;
            padding: 4px;
            border-radius: 4px;
            transition: background 0.2s;
        }

        .sample-checkbox-label:hover {
            background: #f1f5f9;
        }

        .sample-checkbox-label input[type="checkbox"] {
            width: 16px;
            height: 16px;
            cursor: pointer;
        }

        .sample-checkbox-label.unchecked {
            opacity: 0.5;
            text-decoration: line-through;
        }

        .selection-summary {
            margin-top: 15px;
            padding: 10px 15px;
            background: #e0f2fe;
            border-radius: 6px;
            color: #0369a1;
            font-size: 0.9em;
        }

        .status-indicator {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 10px 20px;
            background: #f1f5f9;
            border-radius: 8px;
        }

        .status-dot {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }

        .status-idle { background: #94a3b8; }
        .status-running { background: #10b981; }
        .status-complete { background: #3b82f6; }
        .status-error { background: #ef4444; }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        .status-text {
            font-weight: 600;
            color: #334155;
        }

        .progress-container {
            background: white;
            padding: 20px;
            margin-top: 0;
            border-top: 2px solid #e2e8f0;
        }

        .progress-bar-container {
            background: #e2e8f0;
            height: 30px;
            border-radius: 15px;
            overflow: hidden;
            position: relative;
            margin-bottom: 10px;
        }

        .progress-bar {
            height: 100%;
            background: linear-gradient(90deg, #10b981, #3b82f6);
            transition: width 0.3s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: 600;
        }

        .progress-info {
            text-align: center;
            color: #64748b;
            font-size: 0.9em;
        }

        .logs-dual-container {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin-top: 0;
        }

        .log-window {
            background: #0a0e14;
            border-radius: 10px;
            overflow: hidden;
            border: 2px solid #1e293b;
        }

        .log-window-header {
            background: #1e293b;
            color: #10b981;
            padding: 10px 15px;
            font-weight: 600;
            font-family: 'Consolas', 'Monaco', monospace;
            border-bottom: 2px solid #10b981;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .log-container {
            background: #0a0e14;
            color: #10b981;
            padding: 20px;
            font-family: 'Consolas', 'Monaco', monospace;
            font-size: 0.85em;
            max-height: 500px;
            overflow-y: auto;
            line-height: 1.6;
        }

        .log-entry {
            margin-bottom: 5px;
            padding: 3px 0;
            color: #10b981;
        }

        .log-entry.error {
            color: #ff6b6b;
        }

        .log-entry.success {
            color: #51cf66;
        }

        .log-entry.info {
            color: #10b981;
        }

        .log-entry.warning {
            color: #ffd43b;
        }

        .chip-card {
            background: #f8fafc;
            border-radius: 10px;
            padding: 18px;
            border: 3px solid #e2e8f0;
            text-align: center;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
            box-sizing: border-box;
            min-height: 220px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: flex-start;
            flex: 0 1 auto;
            min-width: 280px;
            max-width: 320px;
        }

        .chip-card.active {
            border-color: #51cf66;
            background: #f0fdf4;
            box-shadow: 0 4px 12px rgba(81,207,102,0.2);
        }

        .chip-card.inactive {
            border-color: #cbd5e1;
            background: #f8fafc;
            opacity: 0.7;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        }

        .chip-title {
            font-weight: 600;
            color: #334155;
            margin: 0 0 12px 0;
            padding: 0;
            font-size: 0.9em;
            width: 100%;
        }

        .chip-grid {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            gap: 15px;
            width: 100%;
            max-width: 1600px;
            margin: 0 auto;
            padding: 0;
            box-sizing: border-box;
            justify-content: center;
            overflow-x: auto;
        }

        .chip-sample-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            grid-template-rows: repeat(12, 1fr);
            grid-auto-flow: column;
            gap: 2px;
            margin-top: 10px;
        }

        .chip-sample {
            width: 120px;
            height: 20px;
            border-radius: 5px;
            font-size: 0.75em;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }

        .chip-sample:hover {
            transform: scale(1.05);
            box-shadow: 0 4px 8px rgba(0,0,0,0.2);
        }

        .chip-sample.available {
            background: #51cf66;
        }

        .chip-sample.failed {
            background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
            color: white;
            border: 2px solid #b91c1c;
            box-shadow: 0 2px 8px rgba(239, 68, 68, 0.3), 0 0 0 3px rgba(239, 68, 68, 0.1);
            cursor: pointer;
        }

        .chip-sample.failed:hover {
            transform: translateY(-3px);
            box-shadow: 0 4px 12px rgba(239, 68, 68, 0.4), 0 0 0 4px rgba(239, 68, 68, 0.15);
            background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%);
        }

        .chip-sample.missing {
            background: #94a3b8;
        }

        .chip-sample.warning {
            background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%);
            color: #1e293b;
            border: 2px solid #d97706;
            box-shadow: 0 2px 8px rgba(251, 191, 36, 0.3), 0 0 0 3px rgba(251, 191, 36, 0.1);
            cursor: pointer;
        }

        .chip-sample.warning:hover {
            transform: translateY(-3px);
            box-shadow: 0 4px 12px rgba(251, 191, 36, 0.4), 0 0 0 4px rgba(251, 191, 36, 0.15);
            background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
        }

        .chip-sample.processing {
            background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
            color: white;
            border: 2px solid #1d4ed8;
            box-shadow: 0 2px 8px rgba(59, 130, 246, 0.3), 0 0 0 3px rgba(59, 130, 246, 0.1);
            animation: pulse-processing 1.5s infinite;
        }

        .chip-sample.processing:hover {
            transform: translateY(-3px);
            box-shadow: 0 4px 12px rgba(59, 130, 246, 0.4), 0 0 0 4px rgba(59, 130, 246, 0.15);
        }

        @keyframes pulse-processing {
            0%, 100% { opacity: 1; box-shadow: 0 2px 8px rgba(59, 130, 246, 0.3); }
            50% { opacity: 0.8; box-shadow: 0 2px 16px rgba(59, 130, 246, 0.5); }
        }

        .log-entry.diagnostic {
            color: #4dabf7;
        }

        .results-panel {
            background: white;
            padding: 30px;
            border-radius: 10px;
            margin-top: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }

        .results-panel h2 {
            color: #334155;
            margin-bottom: 20px;
            border-bottom: 3px solid #667eea;
            padding-bottom: 10px;
        }

        .results-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }

        .result-card {
            background: #f8fafc;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }

        .result-label {
            color: #64748b;
            font-size: 0.85em;
            text-transform: uppercase;
            margin-bottom: 8px;
        }

        .result-value {
            color: #334155;
            font-size: 1.8em;
            font-weight: bold;
        }

        .file-link {
            display: block;
            padding: 15px;
            background: #f1f5f9;
            border-radius: 8px;
            margin: 10px 0;
            text-decoration: none;
            color: #334155;
            transition: background 0.3s;
        }

        .file-link:hover {
            background: #e2e8f0;
        }

        .file-link strong {
            color: #667eea;
        }

        .error-box {
            background: #fee2e2;
            border-left: 4px solid #ef4444;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
        }

        .error-box h3 {
            color: #991b1b;
            margin-bottom: 10px;
        }

        .error-box p {
            color: #7f1d1d;
            line-height: 1.6;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🧬 NovoScreen SNP Analyse</h1>
            <p style="color: #64748b; margin-top: 10px;">Illumina Array Datenanalyse mit Docker</p>
        </div>

        <div class="settings-panel">
            <h3 style="color: #334155; margin-bottom: 20px;">⚙️ Konfiguration</h3>

            <div class="settings-grid">
                <div class="setting-group">
                    <label for="idatDir">IDAT-Verzeichnis</label>
                    <input type="text" id="idatDir" value="{{ config.idat_dir }}">
                    <button class="file-select-btn" onclick="selectDirectory('idat')">📁 Ordner wählen</button>
                </div>

                <div class="setting-group">
                    <label for="illuminaManifest">Manifest auswählen</label>
                    <select id="illuminaManifest" style="padding: 10px; border: 2px solid #e2e8f0; border-radius: 5px; font-size: 0.9em; width: 100%;">
                        <option value="custom" selected>NovoScreen (Custom) - Im Docker-Image (EMPFOHLEN)</option>
                        <optgroup label="--- Illumina GSA (Global Screening Array) ---">
                            <option value="GSA_A1">GSA v3.0 A1 - 654,027 Marker</option>
                            <option value="GSA_A2">GSA v3.0 A2 - 654,027 Marker</option>
                        </optgroup>
                        <optgroup label="--- Illumina EPIC v1.0 (850k) ---">
                            <option value="EPIC_B4">EPIC v1.0 B4 - 866,836 CpG Sites</option>
                            <option value="EPIC_B5">EPIC v1.0 B5 - 866,553 CpG Sites</option>
                        </optgroup>
                        <optgroup label="--- Illumina EPIC v2.0 (935k) ---">
                            <option value="EPIC_v2_A1">EPIC v2.0 A1 - 937,055 CpG Sites</option>
                            <option value="EPIC_v2_A2">EPIC v2.0 A2 - 937,690 CpG Sites</option>
                        </optgroup>
                    </select>
                    <div style="margin-top: 5px; font-size: 0.8em; color: #64748b;">
                        NovoScreen ist im Docker-Image enthalten. Illumina-Manifeste werden von D: gemountet.
                    </div>
                </div>

                <!-- Hidden fields for backwards compatibility -->
                <input type="hidden" id="manifestType" value="illumina">
                <input type="hidden" id="manifestDir" value="{{ config.manifest_dir }}">

                <div class="setting-group">
                    <label for="analysisMode">Analyse-Modus</label>
                    <select id="analysisMode" onchange="updateModeDescription()" style="padding: 10px; border: 2px solid #e2e8f0; border-radius: 5px; font-size: 0.9em;">
                        <option value="1">Modus 1: Standard SNP Calling (5 Schritte)</option>
                        <option value="2">Modus 2: Standard + Shift Analysis (6 Schritte)</option>
                        <option value="3" selected>Modus 3: Vollständige Analyse + PCA/CNV/HWE (12 Schritte) ⭐ EMPFOHLEN</option>
                    </select>
                    <div style="margin-top: 8px; font-size: 0.85em; color: #64748b;">
                        <div id="modeDescription">Illumina Call Rate & Shift Rate, PCA Outlier-Erkennung, CNV Detection, HWE Analyse, A/B/C/D Fehlerklassifizierung</div>
                    </div>
                </div>

                <div class="setting-group">
                    <label for="outputDir">Output-Verzeichnis</label>
                    <input type="text" id="outputDir" value="{{ config.output_dir }}">
                    <button class="file-select-btn" onclick="selectDirectory('output')">📁 Ordner wählen</button>
                </div>

                <div class="setting-group">
                    <label for="sampleNamingMode">Sample-Benennung (Optional)</label>
                    <select id="sampleNamingMode" onchange="handleSampleNamingChange()" style="padding: 10px; border: 2px solid #e2e8f0; border-radius: 5px; font-size: 0.9em;">
                        <option value="default">Standard (Position: 1-24)</option>
                        <option value="excel">Aus Excel-Datei laden</option>
                    </select>
                </div>

                <div class="setting-group" id="excelUploadGroup" style="display: none;">
                    <label for="excelFile">Excel-Datei mit Sample-Namen</label>
                    <input type="file" id="excelFile" accept=".xlsx,.xls" onchange="handleExcelUpload()" style="padding: 10px; border: 2px solid #e2e8f0; border-radius: 5px; font-size: 0.9em; width: 100%;">
                    <div style="margin-top: 8px; font-size: 0.85em; color: #64748b;">
                        <div>Format: Chip-Nr. in Spalte D, Sample-IDs in Spalte B</div>
                    </div>
                </div>
            </div>

            <div class="control-panel">
                <div class="status-indicator">
                    <div class="status-dot status-idle" id="statusDot"></div>
                    <span class="status-text" id="statusText">Bereit</span>
                </div>

                <div style="display: flex; gap: 15px;">
                    <button class="btn-start" id="btnStart" onclick="startAnalysis()" disabled title="Waehlen Sie erst ein IDAT-Verzeichnis aus">
                        ▶ Analyse Starten
                    </button>
                    <button class="btn-stop" id="btnStop" onclick="stopAnalysis()" style="display: none;">
                        ⏹ Stoppen
                    </button>
                    <button class="btn-refresh" onclick="refreshApplication()">
                        🔄 Neu Starten
                    </button>
                </div>
            </div>
        </div>

        <div class="progress-container" id="progressContainer" style="display: none;">
            <div class="progress-bar-container">
                <div class="progress-bar" id="progressBar" style="width: 0%;">
                    <span id="progressText">0%</span>
                </div>
            </div>
            <div class="progress-info" id="progressInfo">
                Initialisierung...
            </div>
        </div>

        <!-- Chip Visualization ABOVE logs - ALWAYS VISIBLE -->
        <div style="background: white; padding: 25px 20px; margin: 0 0 30px 0; border-top: 2px solid #e2e8f0;" id="chipVizContainer">
            <h3 style="color: #334155; margin: 0 0 20px 0; text-align: center;">🔬 Chip Status - Erkannte Chips im IDAT-Verzeichnis</h3>
            <div id="chipGrid" class="chip-grid">
                <div style="color: #64748b; padding: 20px; text-align: center;">Lade Chip-Informationen...</div>
            </div>
        </div>

        <!-- Chip/Sample Selection Panel -->
        <div id="chipSelectionPanel" class="selection-panel" style="display: none; background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%); margin: 0 0 30px 0; border: 3px solid #0ea5e9; border-radius: 12px; padding: 25px; box-shadow: 0 4px 15px rgba(14, 165, 233, 0.2);">
            <h3 style="color: #0369a1; margin-bottom: 20px; display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 1.5em;">&#128203;</span>
                Chip/Sample Auswahl fuer Analyse
                <span style="background: #0ea5e9; color: white; padding: 4px 10px; border-radius: 20px; font-size: 0.7em; font-weight: normal;">Bitte waehlen Sie</span>
            </h3>

            <div class="selection-controls">
                <button class="btn-select" onclick="selectAllChips()">
                    Alle Chips auswaehlen
                </button>
                <button class="btn-select secondary" onclick="deselectAllChips()">
                    Alle abwaehlen
                </button>
            </div>

            <div id="chipCheckboxes">
                <!-- Wird dynamisch durch JavaScript gefuellt -->
            </div>

            <div id="selectionSummary" class="selection-summary" style="display: none;">
                Ausgewaehlte Chips: <span id="selectedChipsCount">0</span> |
                Ausgewaehlte Samples: <span id="selectedSamplesCount">0</span>
            </div>
        </div>

        <!-- DUAL LOG WINDOWS - Side by Side -->
        <div style="background: white; padding: 20px; margin-top: 30px; border-top: 2px solid #e2e8f0;">
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px;">
                <!-- LIVE LOG -->
                <div style="background: #0a0e14; border-radius: 10px; overflow: hidden; border: 2px solid #10b981;">
                    <div style="background: #1e293b; color: #10b981; padding: 10px 15px; font-weight: 600; font-family: 'Consolas', 'Monaco', monospace; border-bottom: 2px solid #10b981; display: flex; align-items: center; gap: 8px;">
                        <span>📊</span>
                        <span>LIVE LOG - Analysis Progress</span>
                    </div>
                    <div style="background: #0a0e14; color: #10b981; padding: 20px; font-family: 'Consolas', 'Monaco', monospace; font-size: 0.85em; max-height: 500px; overflow-y: auto; line-height: 1.6;" id="logContainerLive">
                        <div style="margin-bottom: 5px; padding: 3px 0; color: #10b981;">Bereit für Analyse...</div>
                        <div style="margin-bottom: 5px; padding: 3px 0; color: #10b981;">Bitte konfigurieren Sie die Pfade und starten Sie die Analyse.</div>
                    </div>
                </div>
                <!-- DIAGNOSTICS LOG -->
                <div style="background: #0a0e14; border-radius: 10px; overflow: hidden; border: 2px solid #4dabf7;">
                    <div style="background: #1e293b; color: #4dabf7; padding: 10px 15px; font-weight: 600; font-family: 'Consolas', 'Monaco', monospace; border-bottom: 2px solid #4dabf7; display: flex; align-items: center; gap: 8px;">
                        <span>🔬</span>
                        <span>DIAGNOSTICS - Quality Control</span>
                    </div>
                    <div style="background: #0a0e14; color: #4dabf7; padding: 20px; font-family: 'Consolas', 'Monaco', monospace; font-size: 0.85em; max-height: 500px; overflow-y: auto; line-height: 1.6;" id="logContainerDiagnostics">
                        <div style="margin-bottom: 5px; padding: 3px 0; color: #4dabf7;">Diagnostics werden hier angezeigt...</div>
                        <div style="margin-bottom: 5px; padding: 3px 0; color: #4dabf7;">PCA, CNV, HWE und weitere QC-Metriken</div>
                    </div>
                </div>
            </div>
        </div>

        <div class="results-panel" id="resultsPanel" style="display: none;">
            <h2>📊 Analyse-Ergebnisse</h2>
            <div class="results-grid" id="resultsGrid"></div>
            <div id="fileLinks"></div>
        </div>

        <div class="error-box" id="errorBox" style="display: none;">
            <h3>⚠️ Fehler</h3>
            <p id="errorText"></p>
        </div>
    </div>

    <script>
        let refreshInterval = null;

        // Load chip information immediately on page load
        window.addEventListener('DOMContentLoaded', function() {
            fetch('/status')
                .then(response => response.json())
                .then(data => {
                    if (data.chips && Object.keys(data.chips).length > 0) {
                        updateChipVisualization(data.chips);
                    }
                })
                .catch(error => console.log('Chips not yet available:', error));
        });

        function handleManifestTypeChange() {
            const manifestType = document.getElementById('manifestType').value;
            const customGroup = document.getElementById('customManifestGroup');
            const illuminaGroup = document.getElementById('illuminaManifestGroup');

            if (manifestType === 'illumina') {
                customGroup.style.display = 'none';
                illuminaGroup.style.display = 'flex';
            } else {
                customGroup.style.display = 'flex';
                illuminaGroup.style.display = 'none';
            }

            updateConfig();
        }

        // Mode descriptions
        const modeDescriptions = {
            '1': 'Standard SNP-Genotypisierung (5 Schritte)',
            '2': 'Standard + Basis-Shift-Analyse (6 Schritte)',
            '3': 'VOLLSTÄNDIG (12 Schritte): Illumina Call Rate & Shift Rate, PCA Outlier-Erkennung, CNV Detection, HWE Analyse, A/B/C/D Fehlerklassifizierung, QC Plots'
        };

        function updateModeDescription() {
            const modeSelect = document.getElementById('analysisMode');
            const modeDesc = document.getElementById('modeDescription');
            modeDesc.textContent = modeDescriptions[modeSelect.value] || '';
            updateConfig();
        }

        //  Sample Naming Functions
        let sampleNamesMapping = {};  // Stores chip number → sample names mapping

        // Chip/Sample Selection Variables and Functions
        let selectedChips = {};
        let selectedSamples = {};
        let detectedChipsData = {};  // Store detected chips for reference

        function updateChipSelectionPanel(chips) {
            const panel = document.getElementById('chipSelectionPanel');
            const container = document.getElementById('chipCheckboxes');
            const summary = document.getElementById('selectionSummary');

            if (!chips || Object.keys(chips).length === 0) {
                panel.style.display = 'none';
                return;
            }

            panel.style.display = 'block';
            container.innerHTML = '';
            detectedChipsData = chips;

            // Initialize selection (all selected by default)
            selectedChips = {};
            selectedSamples = {};

            for (const [chipId, chipData] of Object.entries(chips)) {
                selectedChips[chipId] = true;
                selectedSamples[chipId] = {};

                const group = document.createElement('div');
                group.className = 'chip-checkbox-group';
                group.id = `chipGroup_${chipId}`;

                // Chip Header mit Checkbox
                const header = document.createElement('div');
                header.className = 'chip-checkbox-header';

                const checkbox = document.createElement('input');
                checkbox.type = 'checkbox';
                checkbox.id = `chip_${chipId}`;
                checkbox.checked = true;
                checkbox.onchange = function() { toggleChip(chipId); };

                const label = document.createElement('label');
                label.htmlFor = `chip_${chipId}`;
                label.innerHTML = `<strong>${chipData.serial}</strong> (${chipData.samples ? chipData.samples.length : 0} Samples)`;

                const expandBtn = document.createElement('button');
                expandBtn.className = 'btn-expand';
                expandBtn.textContent = 'Samples anzeigen';
                expandBtn.onclick = function(e) {
                    e.preventDefault();
                    toggleSampleList(chipId);
                };

                header.appendChild(checkbox);
                header.appendChild(label);
                header.appendChild(expandBtn);
                group.appendChild(header);

                // Sample-Checkboxen (eingeklappt)
                const sampleContainer = document.createElement('div');
                sampleContainer.id = `samples_${chipId}`;
                sampleContainer.className = 'sample-checkboxes';
                sampleContainer.style.display = 'none';

                if (chipData.samples) {
                    for (const sampleId of chipData.samples) {
                        selectedSamples[chipId][sampleId] = true;

                        const sampleLabel = document.createElement('label');
                        sampleLabel.className = 'sample-checkbox-label';
                        sampleLabel.id = `sampleLabel_${chipId}_${sampleId}`;

                        const sampleCheckbox = document.createElement('input');
                        sampleCheckbox.type = 'checkbox';
                        sampleCheckbox.id = `sample_${chipId}_${sampleId}`;
                        sampleCheckbox.checked = true;
                        sampleCheckbox.onchange = function() { toggleSample(chipId, sampleId); };

                        sampleLabel.appendChild(sampleCheckbox);
                        sampleLabel.appendChild(document.createTextNode(sampleId));
                        sampleContainer.appendChild(sampleLabel);
                    }
                }

                group.appendChild(sampleContainer);
                container.appendChild(group);
            }

            updateSelectionSummary();
            summary.style.display = 'block';
        }

        function toggleChip(chipId) {
            const checkbox = document.getElementById(`chip_${chipId}`);
            const group = document.getElementById(`chipGroup_${chipId}`);
            selectedChips[chipId] = checkbox.checked;

            // Update visual state
            if (checkbox.checked) {
                group.classList.remove('unchecked');
            } else {
                group.classList.add('unchecked');
            }

            // Toggle alle Samples des Chips
            const samples = selectedSamples[chipId];
            for (const sampleId in samples) {
                samples[sampleId] = checkbox.checked;
                const sampleCheckbox = document.getElementById(`sample_${chipId}_${sampleId}`);
                const sampleLabel = document.getElementById(`sampleLabel_${chipId}_${sampleId}`);
                if (sampleCheckbox) {
                    sampleCheckbox.checked = checkbox.checked;
                }
                if (sampleLabel) {
                    if (checkbox.checked) {
                        sampleLabel.classList.remove('unchecked');
                    } else {
                        sampleLabel.classList.add('unchecked');
                    }
                }
            }

            updateSelectionSummary();
        }

        function toggleSample(chipId, sampleId) {
            const checkbox = document.getElementById(`sample_${chipId}_${sampleId}`);
            const sampleLabel = document.getElementById(`sampleLabel_${chipId}_${sampleId}`);
            selectedSamples[chipId][sampleId] = checkbox.checked;

            // Update visual state
            if (checkbox.checked) {
                sampleLabel.classList.remove('unchecked');
            } else {
                sampleLabel.classList.add('unchecked');
            }

            // Update Chip-Checkbox basierend auf Sample-Status
            const allSelected = Object.values(selectedSamples[chipId]).every(v => v);
            const someSelected = Object.values(selectedSamples[chipId]).some(v => v);

            const chipCheckbox = document.getElementById(`chip_${chipId}`);
            const chipGroup = document.getElementById(`chipGroup_${chipId}`);
            chipCheckbox.checked = someSelected;
            chipCheckbox.indeterminate = someSelected && !allSelected;
            selectedChips[chipId] = someSelected;

            if (someSelected) {
                chipGroup.classList.remove('unchecked');
            } else {
                chipGroup.classList.add('unchecked');
            }

            updateSelectionSummary();
        }

        function toggleSampleList(chipId) {
            const container = document.getElementById(`samples_${chipId}`);
            const btn = container.previousElementSibling.querySelector('.btn-expand');
            if (container.style.display === 'none') {
                container.style.display = 'grid';
                btn.textContent = 'Samples ausblenden';
            } else {
                container.style.display = 'none';
                btn.textContent = 'Samples anzeigen';
            }
        }

        function selectAllChips() {
            for (const chipId in selectedChips) {
                selectedChips[chipId] = true;
                const chipCheckbox = document.getElementById(`chip_${chipId}`);
                const chipGroup = document.getElementById(`chipGroup_${chipId}`);
                if (chipCheckbox) {
                    chipCheckbox.checked = true;
                    chipCheckbox.indeterminate = false;
                }
                if (chipGroup) {
                    chipGroup.classList.remove('unchecked');
                }

                for (const sampleId in selectedSamples[chipId]) {
                    selectedSamples[chipId][sampleId] = true;
                    const cb = document.getElementById(`sample_${chipId}_${sampleId}`);
                    const lbl = document.getElementById(`sampleLabel_${chipId}_${sampleId}`);
                    if (cb) cb.checked = true;
                    if (lbl) lbl.classList.remove('unchecked');
                }
            }
            updateSelectionSummary();
        }

        function deselectAllChips() {
            for (const chipId in selectedChips) {
                selectedChips[chipId] = false;
                const chipCheckbox = document.getElementById(`chip_${chipId}`);
                const chipGroup = document.getElementById(`chipGroup_${chipId}`);
                if (chipCheckbox) {
                    chipCheckbox.checked = false;
                    chipCheckbox.indeterminate = false;
                }
                if (chipGroup) {
                    chipGroup.classList.add('unchecked');
                }

                for (const sampleId in selectedSamples[chipId]) {
                    selectedSamples[chipId][sampleId] = false;
                    const cb = document.getElementById(`sample_${chipId}_${sampleId}`);
                    const lbl = document.getElementById(`sampleLabel_${chipId}_${sampleId}`);
                    if (cb) cb.checked = false;
                    if (lbl) lbl.classList.add('unchecked');
                }
            }
            updateSelectionSummary();
        }

        function getSelectedChipsAndSamples() {
            const selection = {};
            for (const chipId in selectedChips) {
                if (selectedChips[chipId]) {
                    const selectedSamplesList = Object.keys(selectedSamples[chipId])
                        .filter(sampleId => selectedSamples[chipId][sampleId]);
                    if (selectedSamplesList.length > 0) {
                        selection[chipId] = selectedSamplesList;
                    }
                }
            }
            return selection;
        }

        function updateSelectionSummary() {
            const chipCount = Object.values(selectedChips).filter(v => v).length;
            let sampleCount = 0;
            for (const chipId in selectedSamples) {
                if (selectedChips[chipId]) {
                    sampleCount += Object.values(selectedSamples[chipId]).filter(v => v).length;
                }
            }

            document.getElementById('selectedChipsCount').textContent = chipCount;
            document.getElementById('selectedSamplesCount').textContent = sampleCount;
        }

        // Enable/disable chip selection controls during analysis
        function setChipSelectionEnabled(enabled) {
            const panel = document.getElementById('chipSelectionPanel');
            if (!panel) return;

            // Disable/enable all checkboxes
            const checkboxes = panel.querySelectorAll('input[type="checkbox"]');
            checkboxes.forEach(cb => cb.disabled = !enabled);

            // Disable/enable all buttons
            const buttons = panel.querySelectorAll('button');
            buttons.forEach(btn => btn.disabled = !enabled);

            // Visual feedback - dim the panel when disabled
            if (enabled) {
                panel.style.opacity = '1';
                panel.style.pointerEvents = 'auto';
            } else {
                panel.style.opacity = '0.6';
                panel.style.pointerEvents = 'none';
            }
        }

        function handleSampleNamingChange() {
            const mode = document.getElementById('sampleNamingMode').value;
            const excelGroup = document.getElementById('excelUploadGroup');

            if (mode === 'excel') {
                excelGroup.style.display = 'flex';
            } else {
                excelGroup.style.display = 'none';
                sampleNamesMapping = {};  // Clear mapping when switching back to default
            }
        }

        async function handleExcelUpload() {
            const fileInput = document.getElementById('excelFile');
            const file = fileInput.files[0];

            if (!file) return;

            const formData = new FormData();
            formData.append('file', file);

            try {
                const response = await fetch('/upload_excel', {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();

                if (data.success) {
                    sampleNamesMapping = data.mapping;
                    alert(`Excel erfolgreich geladen!\\n${Object.keys(sampleNamesMapping).length} Chip(s) gefunden`);
                    // Chip visualization will automatically use custom names on next update
                } else {
                    alert('Fehler beim Laden der Excel-Datei: ' + (data.error || 'Unbekannter Fehler'));
                }
            } catch (error) {
                console.error('Excel upload error:', error);
                alert('Fehler beim Hochladen der Excel-Datei');
            }
        }

        async function selectDirectory(type) {
            let inputId;
            if (type === 'idat') inputId = 'idatDir';
            else if (type === 'output') inputId = 'outputDir';
            else if (type === 'manifest') inputId = 'manifestDir';
            else inputId = 'outputDir';

            try {
                // Call Flask endpoint to open native Windows folder dialog
                const response = await fetch('/browse_folder');
                const data = await response.json();

                if (data.success && data.path) {
                    document.getElementById(inputId).value = data.path;
                    updateConfig();
                } else if (data.message) {
                    console.log('Keine Ordnerauswahl:', data.message);
                }
            } catch (error) {
                console.error('Fehler beim Öffnen des Ordner-Dialogs:', error);
                // Fallback to prompt if native dialog fails
                const currentPath = document.getElementById(inputId).value;
                const newPath = prompt('Geben Sie den vollständigen Pfad ein:', currentPath);
                if (newPath) {
                    document.getElementById(inputId).value = newPath;
                    updateConfig();
                }
            }
        }

        function selectFile(type) {
            const currentPath = document.getElementById('manifestFile').value;
            const newPath = prompt('Geben Sie den vollständigen Pfad zur Manifest-Datei ein:', currentPath);
            if (newPath) {
                document.getElementById('manifestFile').value = newPath;
                updateConfig();
            }
        }

        function updateConfig() {
            const config = {
                idat_dir: document.getElementById('idatDir').value,
                manifest_dir: document.getElementById('manifestDir').value,
                output_dir: document.getElementById('outputDir').value,
                use_illumina_manifest: document.getElementById('manifestType').value === 'illumina',
                illumina_manifest_type: document.getElementById('illuminaManifest').value,
                analysis_mode: parseInt(document.getElementById('analysisMode').value)
            };

            fetch('/update_config', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(config)
            }).then(() => {
                // Nach Config-Update die Chip-Visualisierung aktualisieren
                refreshStatus();
            });
        }

        function startAnalysis() {
            updateConfig();

            // Get selected chips/samples
            const selection = getSelectedChipsAndSamples();

            // Check if anything is selected
            if (Object.keys(selection).length === 0) {
                showError('Bitte waehlen Sie mindestens einen Chip oder ein Sample aus.');
                return;
            }

            fetch('/start_analysis', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    selected_chips: selection
                })
            })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        document.getElementById('btnStart').disabled = true;
                        document.getElementById('btnStop').style.display = 'block';
                        document.getElementById('progressContainer').style.display = 'block';
                        document.getElementById('resultsPanel').style.display = 'none';
                        document.getElementById('errorBox').style.display = 'none';
                        // Disable selection panel during analysis (but keep visible)
                        setChipSelectionEnabled(false);
                        startStatusRefresh();
                    } else {
                        showError(data.error || 'Fehler beim Starten der Analyse');
                    }
                });
        }

        function stopAnalysis() {
            if (confirm('Möchten Sie die laufende Analyse wirklich abbrechen?')) {
                fetch('/stop_analysis', {method: 'POST'})
                    .then(() => {
                        stopStatusRefresh();
                        document.getElementById('btnStart').disabled = false;
                        document.getElementById('btnStop').style.display = 'none';
                    });
            }
        }

        async function refreshApplication() {
            if (confirm('Möchten Sie die Anwendung wirklich neu starten? Dies beendet alle laufenden Prozesse auf Port 5003.')) {
                try {
                    const response = await fetch('/refresh', {method: 'POST'});
                    const data = await response.json();

                    if (data.success) {
                        alert('Anwendung wird neu gestartet...');
                        // Wait a moment for the restart
                        setTimeout(() => {
                            window.location.reload();
                        }, 2000);
                    } else {
                        alert('Fehler beim Neustarten: ' + (data.message || 'Unbekannter Fehler'));
                    }
                } catch (error) {
                    // Server is restarting, page will reload automatically
                    setTimeout(() => {
                        window.location.reload();
                    }, 3000);
                }
            }
        }

        function startStatusRefresh() {
            if (!refreshInterval) {
                refreshInterval = setInterval(refreshStatus, 1000);
            }
        }

        function stopStatusRefresh() {
            if (refreshInterval) {
                clearInterval(refreshInterval);
                refreshInterval = null;
            }
        }

        function refreshStatus() {
            fetch('/status')
                .then(response => response.json())
                .then(data => {
                    updateUI(data);
                });
        }

        function updateUI(data) {
            // Status indicator
            const statusDot = document.getElementById('statusDot');
            const statusText = document.getElementById('statusText');

            statusDot.className = 'status-dot status-' + data.status;

            const statusLabels = {
                'idle': 'Bereit',
                'running': 'Läuft...',
                'complete': 'Abgeschlossen',
                'error': 'Fehler'
            };
            statusText.textContent = statusLabels[data.status] || data.status;

            // Progress bar
            if (data.status === 'running') {
                document.getElementById('progressBar').style.width = data.progress + '%';
                document.getElementById('progressText').textContent = data.progress + '%';
                document.getElementById('progressInfo').textContent = data.current_step;
            }

            // Logs - separate Live and Diagnostics (now from backend)
            const logContainerLive = document.getElementById('logContainerLive');
            const logContainerDiagnostics = document.getElementById('logContainerDiagnostics');

            // Clear and populate Live Log
            logContainerLive.innerHTML = '';
            if (data.log && data.log.length > 0) {
                data.log.forEach(entry => {
                    const div = document.createElement('div');
                    div.className = 'log-entry';

                    // Add appropriate styling classes
                    if (entry.includes('ERROR') || entry.includes('✗') || entry.includes('FAILED')) {
                        div.classList.add('error');
                    } else if (entry.includes('✓') || entry.includes('COMPLETE') || entry.includes('SUCCESS')) {
                        div.classList.add('success');
                    } else if (entry.includes('WARNING') || entry.includes('WARNUNG')) {
                        div.classList.add('warning');
                    } else if (entry.includes('STEP') || entry.includes('[')) {
                        div.classList.add('info');
                    }

                    div.textContent = entry;
                    logContainerLive.appendChild(div);
                });
            } else {
                logContainerLive.innerHTML = '<div class="log-entry info">Bereit für Analyse...</div>';
            }

            // Clear and populate Diagnostics Log
            logContainerDiagnostics.innerHTML = '';
            if (data.diagnostic_log && data.diagnostic_log.length > 0) {
                data.diagnostic_log.forEach(entry => {
                    const div = document.createElement('div');
                    div.className = 'log-entry diagnostic';

                    // Color-code diagnostic entries
                    if (entry.includes('KRITISCH') || entry.includes('ERROR') || entry.includes('FAILED')) {
                        div.style.color = '#ff6b6b';
                    } else if (entry.includes('WARNUNG') || entry.includes('WARNING')) {
                        div.style.color = '#ffd43b';
                    } else if (entry.includes('OK') || entry.includes('PASSED') || entry.includes('✓')) {
                        div.style.color = '#51cf66';
                    } else {
                        div.style.color = '#4dabf7';
                    }

                    div.textContent = entry;
                    logContainerDiagnostics.appendChild(div);
                });
            } else {
                logContainerDiagnostics.innerHTML = '<div class="log-entry" style="color: #4dabf7;">Diagnostics werden während der Analyse angezeigt...</div><div class="log-entry" style="color: #4dabf7;">PCA, CNV, HWE, Call-Rate, Clustering und weitere QC-Metriken</div>';
            }

            // Auto-scroll both containers
            if (logContainerLive) {
                logContainerLive.scrollTop = logContainerLive.scrollHeight;
            }
            if (logContainerDiagnostics) {
                logContainerDiagnostics.scrollTop = logContainerDiagnostics.scrollHeight;
            }

            // Update chip visualization (always if chips available)
            if (data.chips && Object.keys(data.chips).length > 0) {
                document.getElementById('chipVizContainer').style.display = 'block';
                updateChipVisualization(data.chips);

                // ALWAYS show chip selection panel when chips are detected
                const panel = document.getElementById('chipSelectionPanel');
                const panelExists = document.getElementById('chipCheckboxes').children.length > 0;

                // Show panel immediately when chips detected
                if (panel) {
                    panel.style.display = 'block';
                }

                // Only re-generate checkboxes if not running (to preserve selection state)
                if (!panelExists || data.status !== 'running') {
                    updateChipSelectionPanel(data.chips);
                }

                // Disable/enable controls based on running status
                setChipSelectionEnabled(data.status !== 'running');

                // Enable start button only when chips are available and not running
                const btnStart = document.getElementById('btnStart');
                if (btnStart && data.status !== 'running') {
                    btnStart.disabled = false;
                }
            } else {
                // No chips found - disable start button
                const btnStart = document.getElementById('btnStart');
                if (btnStart) {
                    btnStart.disabled = true;
                }
            }

            // Results
            if (data.status === 'complete' && data.results) {
                showResults(data.results);
                document.getElementById('btnStart').disabled = false;
                document.getElementById('btnStop').style.display = 'none';
                stopStatusRefresh();
            }

            // Error
            if (data.status === 'error') {
                showError(data.error);
                document.getElementById('btnStart').disabled = false;
                document.getElementById('btnStop').style.display = 'none';
                stopStatusRefresh();
            }
        }

        function showResults(results) {
            const resultsPanel = document.getElementById('resultsPanel');
            const resultsGrid = document.getElementById('resultsGrid');
            const fileLinks = document.getElementById('fileLinks');

            resultsPanel.style.display = 'block';

            resultsGrid.innerHTML = `
                <div class="result-card">
                    <div class="result-label">SNP-Aufrufe</div>
                    <div class="result-value">${results.total_snps || 'N/A'}</div>
                </div>
                <div class="result-card">
                    <div class="result-label">Proben</div>
                    <div class="result-value">${results.samples || 'N/A'}</div>
                </div>
                <div class="result-card">
                    <div class="result-label">Dateigröße</div>
                    <div class="result-value">${results.file_size || 'N/A'}</div>
                </div>
                <div class="result-card">
                    <div class="result-label">Status</div>
                    <div class="result-value">${results.completion || 'N/A'}%</div>
                </div>
            `;

            if (results.files) {
                let linksHTML = '<h3 style="margin: 20px 0 10px 0;">📥 Download-Links</h3>';
                results.files.forEach(file => {
                    linksHTML += `
                        <a href="/download/${file.name}" class="file-link">
                            <strong>${file.name}</strong><br>
                            <span style="color: #64748b; font-size: 0.9em;">${file.size} - ${file.description}</span>
                        </a>
                    `;
                });
                fileLinks.innerHTML = linksHTML;
            }

            // Add dashboard links section
            if (results.dashboards && results.dashboards.length > 0) {
                let dashboardHTML = '<h3 style="margin: 20px 0 10px 0;">📊 Dashboards & Reports</h3>';
                dashboardHTML += '<div style="display: flex; flex-wrap: wrap; gap: 10px;">';
                results.dashboards.forEach(dashboard => {
                    dashboardHTML += `
                        <a href="/dashboard/${dashboard.file}" target="_blank"
                           class="file-link" style="flex: 1; min-width: 200px; text-align: center;">
                            <strong>${dashboard.name}</strong><br>
                            <span style="color: #64748b; font-size: 0.9em;">${dashboard.description}</span>
                        </a>
                    `;
                });
                dashboardHTML += '</div>';
                fileLinks.innerHTML += dashboardHTML;
            }
        }

        function showError(error) {
            const errorBox = document.getElementById('errorBox');
            const errorText = document.getElementById('errorText');
            errorBox.style.display = 'block';
            errorText.textContent = error;
        }

        // Auto-refresh every 2 seconds when running
        setInterval(() => {
            const statusDot = document.getElementById('statusDot');
            if (statusDot.classList.contains('status-running')) {
                refreshStatus();
            }
        }, 2000);

        function updateChipVisualization(chips) {
            const chipGrid = document.getElementById('chipGrid');
            if (!chipGrid || !chips) return;

            chipGrid.innerHTML = '';

            // Create up to 4 chip cards
            for (let i = 1; i <= 4; i++) {
                const chipId = `chip${i}`;
                const chipData = chips[chipId];
                const isActive = chipData !== undefined;

                const chipCard = document.createElement('div');
                chipCard.className = `chip-card ${isActive ? 'active' : 'inactive'}`;

                const chipTitle = document.createElement('div');
                chipTitle.className = 'chip-title';
                chipTitle.textContent = isActive ? `Chip ${i} (${chipData.serial})` : `Chip ${i}`;
                chipCard.appendChild(chipTitle);

                // Create 2x12 sample grid (vertical layout)
                const sampleGrid = document.createElement('div');
                sampleGrid.className = 'chip-sample-grid';

                // Get custom sample names from Excel mapping (if available)
                const chipSerial = isActive ? chipData.serial : null;
                const customNames = chipSerial && sampleNamesMapping[chipSerial] ? sampleNamesMapping[chipSerial] : [];

                for (let pos = 1; pos <= 24; pos++) {
                    const col = Math.floor((pos - 1) / 12) + 1;
                    const row = ((pos - 1) % 12) + 1;
                    const sampleId = `R${String(row).padStart(2, '0')}C${String(col).padStart(2, '0')}`;

                    // Convert R##C## to linear position (1-24) for Excel mapping
                    // R01C01=1, R02C01=2, ..., R12C01=12, R01C02=13, ..., R12C02=24
                    const linearPos = (row - 1) + (col - 1) * 12 + 1;

                    const sampleDiv = document.createElement('div');
                    sampleDiv.className = 'chip-sample';

                    // Use linear position for Excel array lookup
                    const customName = customNames[linearPos - 1];  // Array is 0-indexed
                    sampleDiv.textContent = customName || pos;

                    // Get QC status if available
                    const qcStatus = isActive && chipData.qc_status && chipData.qc_status[sampleId];

                    if (isActive && chipData.samples && chipData.samples.includes(sampleId)) {
                        // Check QC status: failed (red), warning (yellow), processing (blue), passed (green)
                        if (qcStatus && qcStatus.failed) {
                            sampleDiv.classList.add('failed');  // Red for failed QC
                            sampleDiv.title = `${customName || sampleId} - FAILED QC`;
                        } else if (qcStatus && qcStatus.warning) {
                            sampleDiv.classList.add('warning');  // Yellow for warning
                            sampleDiv.title = `${customName || sampleId} - WARNING`;
                        } else if (qcStatus && qcStatus.processing) {
                            sampleDiv.classList.add('processing');  // Blue pulsing for processing
                            sampleDiv.title = `${customName || sampleId} - Processing (${qcStatus.step || 'Step 2'})`;
                        } else if (qcStatus && (qcStatus.call_rate || qcStatus.shift_rate !== undefined)) {
                            sampleDiv.classList.add('available');  // Green for passed QC (has QC data)
                            sampleDiv.title = `${customName || sampleId} - PASSED`;
                        } else {
                            sampleDiv.classList.add('available');  // Green for available (QC pending)
                            sampleDiv.title = `${customName || sampleId} - Available`;
                        }
                    } else {
                        sampleDiv.classList.add('missing');
                        sampleDiv.title = `${sampleId} - Missing`;
                    }

                    // Add click handler with QC details
                    sampleDiv.addEventListener('click', function() {
                        let message = `Chip ${i}\\nPosition: ${pos}\\nSample ID: ${sampleId}`;

                        if (customName) {
                            message += `\\nSample Name: ${customName}`;
                        }

                        if (qcStatus) {
                            let statusText = qcStatus.failed ? 'FAILED' : (qcStatus.warning ? 'WARNING' : (qcStatus.processing ? 'PROCESSING' : 'PASSED'));
                            message += `\\n\\nQC Status: ${statusText}`;
                            if (qcStatus.processing) {
                                message += `\\nStep: ${qcStatus.step || 'IDAT Extraction'}`;
                            }
                            if (qcStatus.reason) {
                                message += `\\nReason: ${qcStatus.reason}`;
                            }
                            if (qcStatus.details) {
                                message += `\\nDetails: ${qcStatus.details}`;
                            }
                            if (qcStatus.call_rate) {
                                message += `\\nCall Rate: ${(qcStatus.call_rate * 100).toFixed(1)}%`;
                            }
                            if (qcStatus.shift_rate) {
                                message += `\\nShift Rate: ${(qcStatus.shift_rate * 100).toFixed(1)}%`;
                            }
                        } else if (sampleDiv.classList.contains('available')) {
                            message += `\\n\\nStatus: Available (QC pending)`;
                        } else {
                            message += `\\n\\nStatus: Missing`;
                        }

                        alert(message);
                    });

                    sampleGrid.appendChild(sampleDiv);
                }

                chipCard.appendChild(sampleGrid);
                chipGrid.appendChild(chipCard);
            }
        }

    </script>
</body>
</html>
"""

def run_docker_analysis():
    """Run the complete Docker analysis"""
    global analysis_state

    try:
        analysis_state['status'] = 'running'
        analysis_state['progress'] = 0
        analysis_state['current_step'] = 'Initialisierung...'
        analysis_state['log'] = []
        analysis_state['diagnostic_log'] = []  # Reset diagnostic log
        analysis_state['sample_qc_status'] = {}  # Reset QC status
        analysis_state['error'] = None
        analysis_state['start_time'] = datetime.now()

        # Detect chips in IDAT directory
        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Erkenne Chips...')
        chip_detector = ChipDetector()

        # Get IDAT directory path
        idat_dir_path = config['idat_dir'].strip('"')
        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] IDAT Pfad: {idat_dir_path}')

        try:
            chips = chip_detector.detect_chips(idat_dir_path)
            num_chips = len(chips)
        except Exception as chip_err:
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Chip-Erkennung fehlgeschlagen: {str(chip_err)}')
            chips = {}
            num_chips = 0

        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {num_chips} Chip(s) erkannt')
        if chips:
            for chip_name, chip_data in chips.items():
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}]   {chip_name}: {chip_data.get("serial", "?")} - {len(chip_data.get("samples", []))} Samples')

        # Filter chips based on user selection
        selected_chips = analysis_state.get('selected_chips')
        if selected_chips:
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Filtere nach Benutzerauswahl...')
            filtered_chips = {}
            for chip_name, chip_data in chips.items():
                if chip_name in selected_chips:
                    # Get selected samples for this chip
                    selected_samples = selected_chips[chip_name]
                    if selected_samples:
                        # Filter samples for this chip
                        original_samples = chip_data.get('samples', [])
                        filtered_samples = [s for s in original_samples if s in selected_samples]
                        chip_data_copy = chip_data.copy()
                        chip_data_copy['samples'] = filtered_samples
                        # Store original sample count for later IDAT filtering decision
                        chip_data_copy['original_sample_count'] = len(original_samples)
                        filtered_chips[chip_name] = chip_data_copy
                        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}]   {chip_name}: {len(filtered_samples)}/{len(original_samples)} Samples ausgewaehlt')
                    else:
                        # All samples selected for this chip
                        filtered_chips[chip_name] = chip_data
                        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}]   {chip_name}: Alle {len(chip_data.get("samples", []))} Samples ausgewaehlt')
            chips = filtered_chips
            num_chips = len(chips)
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Nach Filterung: {num_chips} Chip(s)')
        else:
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Keine Filterung - alle Chips werden analysiert')

        # Check if any chips remaining after filtering
        if num_chips == 0:
            analysis_state['status'] = 'error'
            analysis_state['error'] = 'Keine Chips/Samples ausgewaehlt'
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] FEHLER: Keine Chips/Samples zur Analyse ausgewaehlt')
            return

        # Prepare common paths - use selected manifest from AVAILABLE_MANIFESTS
        # Convert Windows paths to Docker-compatible format (e.g., D:\path -> /d/path)
        output_dir = convert_windows_path_to_docker(config['output_dir'].strip('"'))
        temp_dir = convert_windows_path_to_docker(config['temp_dir'].strip('"'))

        # WICHTIG: Manifest-Verzeichnis aus dem Dropdown auswählen
        # illumina_manifest_type enthält den Key aus AVAILABLE_MANIFESTS (z.B. 'custom', 'custom_mount', etc.)
        selected_manifest_type = config.get('illumina_manifest_type', 'custom')

        # Fallback auf 'custom' wenn der Typ nicht gefunden wird
        if selected_manifest_type not in AVAILABLE_MANIFESTS:
            selected_manifest_type = 'custom'
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] WARNUNG: Unbekannter Manifest-Typ, verwende NovoScreen (embedded in Docker)')

        # Hole das Manifest aus AVAILABLE_MANIFESTS
        selected_manifest = AVAILABLE_MANIFESTS[selected_manifest_type]
        is_embedded = selected_manifest.get('embedded', False)

        # Für embedded Manifests: kein Mount nötig (bereits im Docker-Image)
        # Für externe Manifests: Mount-Pfad berechnen
        use_docker_manifests = False  # Standardwert
        external_manifest_path = None  # Standardwert

        if is_embedded:
            manifest_dir = None  # Kein Mount nötig
            manifest_dir_windows = 'Eingebettet im Docker-Image'
            use_docker_manifests = False
            external_manifest_path = None
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Ausgewaehltes Manifest: {selected_manifest["name"]}')
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Manifest bereits im Docker-Image enthalten - kein Mount noetig')
        else:
            # Externe Manifeste nutzen jetzt docker_path (im illumina-manifests Container)
            docker_path = selected_manifest.get('docker_path')
            if docker_path:
                # Manifest ist im Docker-Container verfügbar (erwin2307/illumina-manifests)
                # Starte den illumina-manifests Container falls nötig
                manifests_container = ensure_illumina_manifests_container()
                if manifests_container:
                    manifest_dir = None  # Kein separater Mount nötig - kommt aus illumina-manifests Container
                    manifest_dir_windows = f'Docker-Container: {docker_path}'
                    use_docker_manifests = True  # Flag für --volumes-from
                    external_manifest_path = docker_path  # Speichere den Pfad im Container
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Ausgewaehltes Manifest: {selected_manifest["name"]}')
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Manifest aus Docker-Container: {docker_path}')
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Illumina-Manifests Container: {manifests_container}')
                else:
                    # Fallback wenn Container nicht gestartet werden konnte
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] FEHLER: Illumina-Manifests Container konnte nicht gestartet werden')
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Fallback auf eingebettetes NovoScreen Manifest')
                    manifest_dir = None
                    manifest_dir_windows = 'Eingebettet im Docker-Image (Fallback)'
                    use_docker_manifests = False
                    external_manifest_path = None
            else:
                # Fallback: lokales Manifest-Verzeichnis
                manifest_dir_windows = selected_manifest.get('dir', os.path.join(os.getcwd(), 'ManifestFile'))
                manifest_dir = convert_windows_path_to_docker(manifest_dir_windows)
                use_docker_manifests = False
                external_manifest_path = None
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Ausgewaehltes Manifest: {selected_manifest["name"]}')
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Manifest-Verzeichnis: {manifest_dir_windows}')

        # Illumina-Manifest-Verzeichnis wird nicht mehr separat benötigt - alles über AVAILABLE_MANIFESTS

        # Log paths for debugging (Docker format)
        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Docker-Pfade (konvertiert):')
        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}]   Output: {output_dir}')
        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}]   Manifest: {manifest_dir}')
        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}]   Temp: {temp_dir}')
        # Illumina-Verzeichnis wird nicht mehr separat verwendet - Manifest kommt aus AVAILABLE_MANIFESTS

        # Start containers based on number of chips
        if num_chips > 1:
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Starte {num_chips} parallele Container für {num_chips} Chips...')

            # Create a list to hold all processes
            processes = []
            chip_names = []

            # Start one container per chip
            for chip_name, chip_data in chips.items():
                # Get chip IDAT path
                original_chip_idat_dir = chip_data['idat_dir']
                chip_names.append(chip_name)

                # Check if we need to filter samples for this chip
                # Get filtered samples (already filtered in previous step)
                filtered_samples = chip_data.get('samples', [])
                # Get original sample count (stored during filtering, or equal to current if no filtering)
                original_sample_count = chip_data.get('original_sample_count', len(filtered_samples))

                # Determine if sample filtering is active - compare filtered vs original
                use_filtered_idats = len(filtered_samples) < original_sample_count

                if use_filtered_idats:
                    selected_samples = filtered_samples
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {chip_name}: Sample-Filterung aktiv - {len(filtered_samples)}/{original_sample_count} Samples ausgewaehlt')
                else:
                    selected_samples = filtered_samples

                # Mark all selected samples as 'processing' immediately
                # This ensures they turn blue in the chip visualization
                chip_serial = chip_data.get('serial', '')
                if chip_serial:
                    if chip_serial not in analysis_state['sample_qc_status']:
                        analysis_state['sample_qc_status'][chip_serial] = {}
                    for sample_id in selected_samples:
                        analysis_state['sample_qc_status'][chip_serial][sample_id] = {
                            'processing': True,
                            'step': 'Initialisierung'
                        }
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {chip_name}: {len(selected_samples)} Samples als "processing" markiert')

                if use_filtered_idats:
                    # Create temporary directory with only selected IDAT files
                    import shutil
                    temp_idat_dir = os.path.join(config['temp_dir'].strip('"'), f'filtered_idats_{chip_name}')
                    # Clean up old filtered directory if exists
                    if os.path.exists(temp_idat_dir):
                        shutil.rmtree(temp_idat_dir)
                    os.makedirs(temp_idat_dir, exist_ok=True)

                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {chip_name}: Kopiere {len(selected_samples)} ausgewaehlte Samples...')

                    # Get chip serial for building full IDAT filename
                    chip_serial = chip_data.get('serial', '')

                    # Copy only selected IDAT files
                    for sample_id in selected_samples:
                        # Build full sample name: e.g. "208638430166_R01C01"
                        # sample_id is like "R01C01", we need to prepend chip serial
                        full_sample_name = f"{chip_serial}_{sample_id}" if chip_serial else sample_id
                        # Each sample has _Grn.idat and _Red.idat files
                        for suffix in ['_Grn.idat', '_Red.idat']:
                            src_file = os.path.join(original_chip_idat_dir, f'{full_sample_name}{suffix}')
                            if os.path.exists(src_file):
                                dst_file = os.path.join(temp_idat_dir, f'{full_sample_name}{suffix}')
                                shutil.copy2(src_file, dst_file)

                    chip_idat_dir_windows = temp_idat_dir
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {chip_name}: {len(selected_samples)} Samples nach {temp_idat_dir} kopiert')
                else:
                    chip_idat_dir_windows = original_chip_idat_dir

                chip_idat_dir = convert_windows_path_to_docker(chip_idat_dir_windows)

                # Create chip-specific output directory (use Windows path for mkdir)
                chip_output_dir_windows = config['output_dir'].strip('"').replace('/', '\\') + '\\' + chip_name
                Path(chip_output_dir_windows).mkdir(parents=True, exist_ok=True)
                # Convert to Docker format for mount
                chip_output_dir = convert_windows_path_to_docker(chip_output_dir_windows)

                # Log the path conversion for debugging
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {chip_name}: {chip_idat_dir_windows} -> {chip_idat_dir}')

                # Build Docker command - manifest mount is optional (embedded manifests don't need it)
                cmd = [
                    'docker', 'run', '--rm',
                    '-v', f"{chip_idat_dir}:/data/idats",
                    '-v', f"{chip_output_dir}:/data/output",
                ]

                # Manifest handling:
                # 1. use_docker_manifests=True: Mount from illumina-manifests container via --volumes-from
                # 2. manifest_dir is not None: Mount local manifest directory
                # 3. Otherwise: Use embedded manifest in Docker image
                if use_docker_manifests:
                    # Mount Illumina manifests from external container
                    cmd.extend(['--volumes-from', ILLUMINA_MANIFESTS_CONTAINER_NAME])
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {chip_name}: Verwende Manifest aus Docker Hub Container (--volumes-from {ILLUMINA_MANIFESTS_CONTAINER_NAME})')
                elif manifest_dir is not None:
                    cmd.extend(['-v', f"{manifest_dir}:/data/manifest"])
                else:
                    # Embedded manifest - the image already has /data/manifest with NovoScreen manifest
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {chip_name}: Verwende eingebettetes Manifest im Docker-Image')

                cmd.extend([
                    '-v', f"{temp_dir}:/data/temp",
                    get_cached_docker_image(),
                    'python', '/analysis/run_analysis_with_diagnostics.py',
                    '--mode', str(config['analysis_mode']),
                    '--api-key', 'NovoScreen2024!'
                ])

                # Add manifest path argument if using external Docker manifests
                if use_docker_manifests and external_manifest_path:
                    cmd.extend(['--manifest-path', external_manifest_path])
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {chip_name}: Manifest-Pfad: {external_manifest_path}')

                if config.get('use_illumina_manifest', False):
                    cmd.append('--use-illumina-manifest')

                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Starte Container für {chip_name}...')

                # Start Docker process with proper encoding and environment
                docker_env = os.environ.copy()
                docker_env['DOCKER_API_VERSION'] = '1.44'
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding='utf-8',
                    errors='replace',
                    bufsize=1,
                    env=docker_env
                )
                processes.append((chip_name, process))
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Container {chip_name} gestartet (PID: {process.pid})')

            # Monitor all processes in parallel using threads
            import queue
            output_queue = queue.Queue()

            def monitor_process(chip_name, process, output_queue):
                for line in process.stdout:
                    line = line.strip()
                    if line:
                        output_queue.put((chip_name, line))
                output_queue.put((chip_name, None))  # Signal completion

            # Start monitoring threads
            threads = []
            for chip_name, process in processes:
                thread = threading.Thread(target=monitor_process, args=(chip_name, process, output_queue))
                thread.daemon = True
                thread.start()
                threads.append(thread)

            # Build chip serial mapping for QC parsing
            chip_serial_map = {}  # chip_name -> serial
            for chip_name, chip_data in chips.items():
                chip_serial_map[chip_name] = chip_data.get('serial')

            # Collect and log output from all containers
            completed_containers = set()
            while len(completed_containers) < len(processes):
                try:
                    chip_name, line = output_queue.get(timeout=0.5)

                    if line is None:
                        # Container completed
                        completed_containers.add(chip_name)
                        continue

                    full_log_entry = f'[{chip_name}] {line}'
                    analysis_state['log'].append(full_log_entry)

                    # Parse QC information from log
                    chip_serial = chip_serial_map.get(chip_name)
                    parse_qc_from_log(line, chip_serial)

                    # Add to diagnostic log if it's a diagnostic entry
                    if is_diagnostic_entry(line):
                        analysis_state['diagnostic_log'].append(full_log_entry)

                    # Update progress based on log output - Support all 8 steps for Mode 3
                    if 'STEP 1/' in line or 'STEP 1/8' in line or 'Processing chunk' in line:
                        analysis_state['current_step'] = f'{chip_name}: Step 1/8 - Manifest Preprocessing'
                        analysis_state['progress'] = min(analysis_state['progress'] + 1, 12)
                    elif 'STEP 2/' in line or 'STEP 2/8' in line:
                        analysis_state['current_step'] = f'{chip_name}: Step 2/8 - IDAT Extraction'
                        analysis_state['progress'] = min(analysis_state['progress'] + 1, 25)
                    elif 'STEP 3/' in line or 'STEP 3/8' in line:
                        analysis_state['current_step'] = f'{chip_name}: Step 3/8 - SNP Analysis'
                        analysis_state['progress'] = min(analysis_state['progress'] + 1, 40)
                    elif 'STEP 4/' in line or 'STEP 4/8' in line:
                        analysis_state['current_step'] = f'{chip_name}: Step 4/8 - Report Generation'
                        analysis_state['progress'] = min(analysis_state['progress'] + 1, 50)
                    elif 'STEP 5/' in line or 'STEP 5/8' in line or 'Quality' in line:
                        analysis_state['current_step'] = f'{chip_name}: Step 5/8 - Quality Report'
                        analysis_state['progress'] = min(analysis_state['progress'] + 1, 62)
                    elif 'STEP 6/' in line or 'STEP 6/8' in line or 'comprehensive' in line.lower():
                        analysis_state['current_step'] = f'{chip_name}: Step 6/8 - Comprehensive Diagnostics'
                        analysis_state['progress'] = min(analysis_state['progress'] + 1, 75)
                    elif 'STEP 7/' in line or 'STEP 7/8' in line or 'shift_cause' in line.lower():
                        analysis_state['current_step'] = f'{chip_name}: Step 7/8 - Shift Cause Analysis'
                        analysis_state['progress'] = min(analysis_state['progress'] + 1, 87)
                    elif 'STEP 8/' in line or 'STEP 8/8' in line or 'summary' in line.lower():
                        analysis_state['current_step'] = f'{chip_name}: Step 8/8 - Final Summary'
                        analysis_state['progress'] = min(analysis_state['progress'] + 1, 95)
                    elif 'ANALYSIS COMPLETE' in line:
                        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] ✓ {chip_name} abgeschlossen')

                except queue.Empty:
                    pass

            # Wait for all processes to complete
            all_success = True
            for chip_name, process in processes:
                return_code = process.wait()
                if return_code != 0:
                    all_success = False
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] ✗ {chip_name} fehlgeschlagen (Exit Code: {return_code})')
                else:
                    analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] ✓ {chip_name} erfolgreich (Exit Code: 0)')

            if all_success:
                analysis_state['status'] = 'complete'
                analysis_state['progress'] = 100
                analysis_state['current_step'] = f'Alle {num_chips} Chips abgeschlossen!'
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] ✓ Alle {num_chips} Container erfolgreich abgeschlossen!')
                # Auto-open chip selector dashboard
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Oeffne Chip-Selector Dashboard...')
                open_chip_selector_dashboard()
            else:
                analysis_state['status'] = 'error'
                analysis_state['error'] = 'Einige Container sind fehlgeschlagen'

        else:
            # Single chip - use original single container approach
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Starte einzelnen Container...')

            # Get the single chip data
            chip_name = list(chips.keys())[0]
            chip_data = chips[chip_name]

            # Check if sample filtering is needed for single chip
            filtered_samples = chip_data.get('samples', [])
            original_sample_count = chip_data.get('original_sample_count', len(filtered_samples))
            use_filtered_idats = len(filtered_samples) < original_sample_count

            # Mark all selected samples as 'processing' immediately
            # This ensures they turn blue in the chip visualization
            chip_serial = chip_data.get('serial', '')
            if chip_serial:
                if chip_serial not in analysis_state['sample_qc_status']:
                    analysis_state['sample_qc_status'][chip_serial] = {}
                for sample_id in filtered_samples:
                    analysis_state['sample_qc_status'][chip_serial][sample_id] = {
                        'processing': True,
                        'step': 'Initialisierung'
                    }
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {chip_name}: {len(filtered_samples)} Samples als "processing" markiert')

            if use_filtered_idats:
                # Create temporary directory with only selected IDAT files
                import shutil
                temp_idat_dir = os.path.join(config['temp_dir'].strip('"'), f'filtered_idats_{chip_name}')
                # Clean up old filtered directory if exists
                if os.path.exists(temp_idat_dir):
                    shutil.rmtree(temp_idat_dir)
                os.makedirs(temp_idat_dir, exist_ok=True)

                original_chip_idat_dir = chip_data['idat_dir']
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {chip_name}: Sample-Filterung aktiv - {len(filtered_samples)}/{original_sample_count} Samples')
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Kopiere {len(filtered_samples)} ausgewaehlte Samples...')

                # chip_serial already defined above for processing status

                # Copy only selected IDAT files
                for sample_id in filtered_samples:
                    # Build full sample name: e.g. "208638430166_R01C01"
                    # sample_id is like "R01C01", we need to prepend chip serial
                    full_sample_name = f"{chip_serial}_{sample_id}" if chip_serial else sample_id
                    for suffix in ['_Grn.idat', '_Red.idat']:
                        src_file = os.path.join(original_chip_idat_dir, f'{full_sample_name}{suffix}')
                        if os.path.exists(src_file):
                            dst_file = os.path.join(temp_idat_dir, f'{full_sample_name}{suffix}')
                            shutil.copy2(src_file, dst_file)

                idat_dir = convert_windows_path_to_docker(temp_idat_dir)
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] {len(filtered_samples)} Samples nach {temp_idat_dir} kopiert')
            else:
                # Convert IDAT path to Docker format
                idat_dir = convert_windows_path_to_docker(config['idat_dir'].strip('"'))

            # Build Docker command with conditional manifest handling
            cmd = [
                'docker', 'run', '--rm',
                '-v', f"{idat_dir}:/data/idats",
                '-v', f"{output_dir}:/data/output",
            ]

            # Manifest handling (same logic as multi-chip mode):
            # 1. use_docker_manifests=True: Mount from illumina-manifests container via --volumes-from
            # 2. manifest_dir is not None: Mount local manifest directory
            # 3. Otherwise: Use embedded manifest in Docker image
            if use_docker_manifests:
                # Mount Illumina manifests from external Docker Hub container
                cmd.extend(['--volumes-from', ILLUMINA_MANIFESTS_CONTAINER_NAME])
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Verwende Manifest aus Docker Hub Container (--volumes-from {ILLUMINA_MANIFESTS_CONTAINER_NAME})')
            elif manifest_dir is not None:
                cmd.extend(['-v', f"{manifest_dir}:/data/manifest"])
            else:
                # Embedded manifest - no additional mount needed
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Verwende eingebettetes Manifest im Docker-Image')

            cmd.extend([
                '-v', f"{temp_dir}:/data/temp",
                get_cached_docker_image(),
                'python', '/analysis/run_analysis_with_diagnostics.py',
                '--mode', str(config['analysis_mode']),
                '--api-key', 'NovoScreen2024!'
            ])

            # Add manifest path argument if using external Docker manifests
            if use_docker_manifests and external_manifest_path:
                cmd.extend(['--manifest-path', external_manifest_path])
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Manifest-Pfad: {external_manifest_path}')

            if config.get('use_illumina_manifest', False):
                cmd.append('--use-illumina-manifest')

            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Docker-Container wird gestartet...')
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Docker CMD: {" ".join(cmd[:8])}...')

            # Start Docker process with proper encoding and environment
            docker_env = os.environ.copy()
            docker_env['DOCKER_API_VERSION'] = '1.44'
            try:
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding='utf-8',
                    errors='replace',
                    bufsize=1,
                    env=docker_env
                )
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Docker-Prozess gestartet (PID: {process.pid})')
            except Exception as docker_err:
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Docker-Start fehlgeschlagen: {str(docker_err)}')
                raise

            analysis_state['docker_process'] = process

            # Get chip serial for QC parsing
            current_chip_serial = None
            try:
                chip_detector_temp = ChipDetector()
                chips_temp = chip_detector_temp.detect_chips(config['idat_dir'].strip('"'))
                if chips_temp:
                    current_chip_serial = list(chips_temp.values())[0].get('serial')
            except:
                pass

            # Monitor output
            for line in process.stdout:
                line = line.strip()
                if line:
                    analysis_state['log'].append(line)

                    # Parse QC information from log
                    parse_qc_from_log(line, current_chip_serial)

                    # Add to diagnostic log if it's a diagnostic entry
                    if is_diagnostic_entry(line):
                        analysis_state['diagnostic_log'].append(line)

                    if 'STEP 1/' in line:
                        analysis_state['progress'] = 10
                        analysis_state['current_step'] = 'Schritt 1/8: Manifest-Verarbeitung'
                    elif 'STEP 2/' in line:
                        analysis_state['progress'] = 25
                        analysis_state['current_step'] = 'Schritt 2/8: IDAT Beta-Werte'
                    elif 'STEP 3/' in line:
                        analysis_state['progress'] = 50
                        analysis_state['current_step'] = 'Schritt 3/8: SNP-Analyse'
                    elif 'STEP 4/' in line:
                        analysis_state['progress'] = 70
                        analysis_state['current_step'] = 'Schritt 4/8: Bericht'
                    elif 'STEP 5/' in line or 'Quality' in line:
                        analysis_state['progress'] = 80
                        analysis_state['current_step'] = 'Schritt 5/8: Quality Report'
                    elif 'STEP 6/' in line or 'comprehensive' in line.lower():
                        analysis_state['progress'] = 85
                        analysis_state['current_step'] = 'Schritt 6/8: Diagnostics'
                    elif 'STEP 7/' in line or 'shift_cause' in line.lower():
                        analysis_state['progress'] = 90
                        analysis_state['current_step'] = 'Schritt 7/8: Shift-Analyse'
                    elif 'STEP 8/' in line or 'summary' in line.lower():
                        analysis_state['progress'] = 95
                        analysis_state['current_step'] = 'Schritt 8/8: Zusammenfassung'
                    elif 'ANALYSIS COMPLETE' in line:
                        analysis_state['progress'] = 100
                        analysis_state['current_step'] = 'Abgeschlossen'

            process.wait()

            if process.returncode == 0:
                analysis_state['status'] = 'complete'
                analysis_state['end_time'] = datetime.now()
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] ✓ Analyse erfolgreich abgeschlossen!')
                # Auto-open chip selector dashboard
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Oeffne Chip-Selector Dashboard...')
                open_chip_selector_dashboard()
            else:
                analysis_state['status'] = 'error'
                analysis_state['error'] = f'Docker-Container endete mit Code {process.returncode}'
                analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] ✗ Fehler: Exit code {process.returncode}')


    except Exception as e:
        analysis_state['status'] = 'error'
        analysis_state['error'] = str(e)
        analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] ✗ Exception: {str(e)}')


@app.route('/')
@requires_auth
def index():
    return render_template_string(HTML_TEMPLATE, config=config)


@app.route('/update_config', methods=['POST'])
def update_config():
    global config
    data = request.json
    if data:
        config.update(data)
    return jsonify({'success': True})


@app.route('/start_analysis', methods=['POST'])
def start_analysis():
    if analysis_state['status'] == 'running':
        return jsonify({'success': False, 'error': 'Analyse läuft bereits'})

    # Get selected chips/samples from request body
    data = request.get_json() or {}
    selected_chips = data.get('selected_chips', None)

    # Store in global state for run_docker_analysis
    analysis_state['selected_chips'] = selected_chips

    # Log selection
    if selected_chips:
        chip_count = len(selected_chips)
        sample_count = sum(len(samples) for samples in selected_chips.values())
        print(f"[start_analysis] Ausgewaehlte Chips: {chip_count}, Samples: {sample_count}")
    else:
        print("[start_analysis] Alle Chips/Samples ausgewaehlt (keine Filterung)")

    # Check if any analysis containers are already running
    try:
        docker_image = get_cached_docker_image()
        docker_env = os.environ.copy()
        docker_env['DOCKER_API_VERSION'] = '1.44'
        result = subprocess.run(
            ['docker', 'ps', '-q', '--filter', f'ancestor={docker_image}'],
            capture_output=True,
            text=True,
            env=docker_env
        )
        running_containers = result.stdout.strip()
        if running_containers:
            return jsonify({
                'success': False,
                'error': 'Ein Docker-Container lauft bereits. Bitte warten Sie, bis die aktuelle Analyse abgeschlossen ist.'
            })
    except Exception as e:
        return jsonify({'success': False, 'error': f'Docker-Prufung fehlgeschlagen: {str(e)}'})

    # Start analysis in background thread
    thread = threading.Thread(target=run_docker_analysis, daemon=True)
    thread.start()

    return jsonify({'success': True})


@app.route('/stop_analysis', methods=['POST'])
def stop_analysis():
    if analysis_state.get('docker_process'):
        try:
            analysis_state['docker_process'].terminate()
            analysis_state['status'] = 'idle'
            analysis_state['log'].append(f'[{datetime.now().strftime("%H:%M:%S")}] Analyse wurde gestoppt')
        except:
            pass
    return jsonify({'success': True})


@app.route('/status')
def get_status():
    # Get chip information
    try:
        chip_detector = ChipDetector()
        idat_dir_path = config['idat_dir'].strip('"')
        chips = chip_detector.detect_chips(idat_dir_path)

        # Add QC status to each chip
        for chip_id, chip_data in chips.items():
            chip_serial = chip_data.get('serial')
            if chip_serial and chip_serial in analysis_state['sample_qc_status']:
                chip_data['qc_status'] = analysis_state['sample_qc_status'][chip_serial]
            else:
                chip_data['qc_status'] = {}
    except:
        chips = {}

    # Separate logs into live and diagnostic
    live_logs = []
    diagnostic_logs = []

    for entry in analysis_state['log'][-200:]:  # Last 200 lines
        if is_diagnostic_entry(entry):
            diagnostic_logs.append(entry)
        else:
            live_logs.append(entry)

    # Also include explicit diagnostic log entries
    diagnostic_logs.extend(analysis_state.get('diagnostic_log', [])[-100:])

    # Collect results when analysis is complete
    results = analysis_state.get('results', {})
    if analysis_state['status'] == 'complete' and not results:
        results = collect_analysis_results()
        analysis_state['results'] = results

    return jsonify({
        'chips': chips,
        'status': analysis_state['status'],
        'progress': analysis_state['progress'],
        'current_step': analysis_state['current_step'],
        'log': live_logs[-100:],  # Last 100 live log lines
        'diagnostic_log': diagnostic_logs[-100:],  # Last 100 diagnostic lines
        'error': analysis_state['error'],
        'results': results,
        'sample_qc_status': analysis_state.get('sample_qc_status', {})
    })


def open_folder_dialog_thread(result_queue, initial_dir):
    """Open folder dialog in a separate thread to avoid Flask blocking issues"""
    try:
        import tkinter as tk
        from tkinter import filedialog
        import ctypes

        # Create root window in this thread
        root = tk.Tk()
        root.withdraw()

        # Force window to front using Windows API
        try:
            # SetForegroundWindow trick - create a temporary visible window
            root.deiconify()
            root.lift()
            root.attributes('-topmost', True)
            root.update()

            # Use Windows API to force focus
            if hasattr(ctypes, 'windll'):
                ctypes.windll.user32.SetForegroundWindow(root.winfo_id())
        except Exception:
            pass

        root.withdraw()
        root.update()

        # Open folder selection dialog with parent set properly
        folder_path = filedialog.askdirectory(
            parent=root,
            title='IDAT-Verzeichnis auswaehlen',
            initialdir=initial_dir,
            mustexist=True
        )

        root.destroy()

        if folder_path:
            result_queue.put({'success': True, 'path': folder_path.replace('\\', '/')})
        else:
            result_queue.put({'success': False, 'message': 'Keine Auswahl getroffen'})
    except Exception as e:
        result_queue.put({'success': False, 'message': str(e)})


@app.route('/browse_folder', methods=['GET'])
def browse_folder():
    """Open native Windows folder dialog using a separate thread"""
    try:
        result_q = queue.Queue()
        initial_dir = config.get('idat_dir', 'C:/')

        # Start dialog in separate thread
        dialog_thread = threading.Thread(
            target=open_folder_dialog_thread,
            args=(result_q, initial_dir),
            daemon=True
        )
        dialog_thread.start()

        # Wait for result with timeout
        try:
            result = result_q.get(timeout=120)  # 2 minute timeout
            return jsonify(result)
        except queue.Empty:
            return jsonify({'success': False, 'message': 'Dialog-Timeout nach 2 Minuten'})

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/refresh', methods=['POST'])
def refresh_server():
    """Kill all processes on port 5013 and restart the application"""
    try:
        import sys

        # Kill all Python processes on port 5013
        subprocess.run(['cmd', '/c', 'for /f "tokens=5" %a in (\'netstat -ano ^| findstr :5013\') do taskkill /F /PID %a'],
                      shell=True, capture_output=True)

        # Give a moment for cleanup
        time.sleep(1)

        # Restart this script
        python = sys.executable
        os.execl(python, python, *sys.argv)

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/download/<filename>')
def download_file(filename):
    filepath = Path(config['output_dir']) / filename
    if filepath.exists() and filepath.is_file():
        return send_file(str(filepath), as_attachment=True)
    return "File not found", 404


@app.route('/dashboard/<path:filename>')
def serve_dashboard(filename):
    """Serve HTML dashboard files from output directory"""
    output_dir = Path(config['output_dir'])

    # Search in output dir and subdirectories
    possible_paths = [
        output_dir / filename,
        output_dir / 'qc_plots' / filename,
        output_dir / 'dashboards' / filename,
        output_dir / 'plots' / filename,
    ]

    for filepath in possible_paths:
        if filepath.exists() and filepath.is_file():
            return send_file(str(filepath))

    return "Dashboard not found", 404


def collect_analysis_results():
    """Collect all analysis results including dashboards and files"""
    output_dir = Path(config['output_dir'])
    results = {
        'total_snps': 'N/A',
        'samples': 'N/A',
        'file_size': 'N/A',
        'completion': 100,
        'files': [],
        'dashboards': []
    }

    if not output_dir.exists():
        return results

    # Look for snp_results.csv to get counts
    snp_results = output_dir / 'snp_results.csv'
    if snp_results.exists():
        try:
            import pandas as pd
            df = pd.read_csv(snp_results, nrows=1000)  # Sample first 1000 rows
            results['total_snps'] = f"{len(df):,}+"
            if 'Sample' in df.columns:
                results['samples'] = str(df['Sample'].nunique())
            results['file_size'] = f"{snp_results.stat().st_size / (1024*1024):.1f} MB"
        except:
            pass

    # Collect downloadable files
    important_files = [
        ('snp_results.csv', 'SNP Genotyping Ergebnisse'),
        ('SNP_Quality_Report.xlsx', 'Quality Report (Excel)'),
        ('all_snps_quality.csv', 'Alle SNPs mit Qualitaet'),
        ('problematic_snps.csv', 'Problematische SNPs'),
        ('analysis_report.json', 'Analyse-Bericht (JSON)'),
        ('comprehensive_summary.json', 'Zusammenfassung (JSON)'),
    ]

    for filename, desc in important_files:
        filepath = output_dir / filename
        if filepath.exists():
            size = filepath.stat().st_size
            if size > 1024*1024:
                size_str = f"{size/(1024*1024):.1f} MB"
            elif size > 1024:
                size_str = f"{size/1024:.1f} KB"
            else:
                size_str = f"{size} B"
            results['files'].append({
                'name': filename,
                'size': size_str,
                'description': desc
            })

    # Collect HTML dashboards
    dashboard_patterns = [
        ('comprehensive_dashboard.html', 'Comprehensive Dashboard', 'Interaktives Analyse-Dashboard'),
        ('qc_plots/methylaid_qc_report.html', 'MethylAid QC', 'Quality Control Plots'),
        ('dashboards/analysis_dashboard.html', 'Analysis Dashboard', 'Analyse-Uebersicht'),
        ('pca_plot.html', 'PCA Plot', 'Principal Component Analysis'),
        ('cnv_dashboard.html', 'CNV Dashboard', 'Copy Number Variation'),
        ('cluster_plots.html', 'Cluster Plots', 'Genotype Cluster Plots'),
    ]

    for rel_path, name, desc in dashboard_patterns:
        filepath = output_dir / rel_path
        if filepath.exists():
            results['dashboards'].append({
                'file': rel_path,
                'name': name,
                'description': desc
            })

    # Also search for any .html files in output
    for html_file in output_dir.glob('**/*.html'):
        rel_path = str(html_file.relative_to(output_dir))
        # Skip if already in list
        if not any(d['file'] == rel_path for d in results['dashboards']):
            name = html_file.stem.replace('_', ' ').title()
            results['dashboards'].append({
                'file': rel_path,
                'name': name,
                'description': 'HTML Report'
            })

    return results


@app.route('/upload_excel', methods=['POST'])
def upload_excel():
    """Upload and parse Excel file for sample naming

    Supports chip_bennenung.xlsx format:
    - Row 0: CHIP 1, BEAD CHIP Illumina, NaN, CHIP 2, ...
    - Row 1: NaN, 208646160007, NaN, NaN, 208646160015, ...  (Chip serials in columns 1, 4, 7, 10)
    - Row 2: Empty
    - Row 3: NaN, COLUMN 01, COLUMN 02, NaN, COLUMN 01, COLUMN 02, ...
    - Row 4-15: ROW 01-12 with sample names in columns 1,2 / 4,5 / 7,8 / 10,11
    """
    try:
        import pandas as pd
        from werkzeug.utils import secure_filename

        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'Keine Datei hochgeladen'})

        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'Keine Datei ausgewählt'})

        if not file.filename.endswith(('.xlsx', '.xls')):
            return jsonify({'success': False, 'error': 'Nur Excel-Dateien (.xlsx, .xls) erlaubt'})

        # Read Excel file WITHOUT header to get raw data
        df = pd.read_excel(file, engine='openpyxl' if file.filename.endswith('.xlsx') else None, header=None)

        mapping = {}

        # Check for chip_bennenung.xlsx format:
        # Row 1 contains chip serials in columns 1, 4, 7, 10
        chip_columns = []  # [(chip_serial, col1_idx, col2_idx), ...]

        if len(df) > 1:
            row1 = df.iloc[1]  # Row with chip serial numbers

            # Check columns 1, 4, 7, 10 for 12-digit chip serials
            for base_col in [1, 4, 7, 10]:
                if base_col < len(row1):
                    val = row1.iloc[base_col]
                    if pd.notna(val):
                        val_str = str(val).strip()
                        # Handle both string and numeric formats
                        if val_str.replace('.', '').replace('e', '').replace('+', '').isdigit():
                            # Convert scientific notation or float to int string
                            try:
                                val_int = int(float(val))
                                val_str = str(val_int)
                            except:
                                pass
                        if val_str.isdigit() and len(val_str) == 12:
                            # Sample columns are base_col and base_col+1
                            chip_columns.append((val_str, base_col, base_col + 1))

        if chip_columns:
            # chip_bennenung.xlsx format detected
            # Data starts at row 4 (0-indexed)
            data_start_row = 4

            for chip_serial, col1_idx, col2_idx in chip_columns:
                # First collect COLUMN 01 samples (positions 1-12)
                samples_col1 = []
                # Then collect COLUMN 02 samples (positions 13-24)
                samples_col2 = []

                # Read 12 rows (ROW 01 to ROW 12)
                for row_idx in range(data_start_row, min(data_start_row + 12, len(df))):
                    row = df.iloc[row_idx]

                    # Get sample from Column 01 (positions 1-12)
                    if col1_idx < len(row):
                        sample_col1 = row.iloc[col1_idx]
                        if pd.notna(sample_col1):
                            sample_str = str(sample_col1).strip()
                            if sample_str and not sample_str.startswith('ROW') and not sample_str.startswith('COLUMN'):
                                samples_col1.append(sample_str)

                    # Get sample from Column 02 (positions 13-24)
                    if col2_idx < len(row):
                        sample_col2 = row.iloc[col2_idx]
                        if pd.notna(sample_col2):
                            sample_str = str(sample_col2).strip()
                            if sample_str and not sample_str.startswith('ROW') and not sample_str.startswith('COLUMN'):
                                samples_col2.append(sample_str)

                # Combine: first all COLUMN 01 (1-12), then all COLUMN 02 (13-24)
                samples = samples_col1 + samples_col2

                if samples:
                    mapping[chip_serial] = samples

            if mapping:
                return jsonify({
                    'success': True,
                    'mapping': mapping,
                    'chip_count': len(mapping),
                    'format': 'chip_bennenung',
                    'message': f'{len(mapping)} Chips erkannt: {", ".join(mapping.keys())}'
                })

        # Fallback: Try old format (chip numbers in column D, sample names in column B)
        current_chip = None
        for idx, row in df.iterrows():
            # Check if this row has a chip number in column D (index 3)
            chip_val = row.iloc[3] if len(row) > 3 else None
            if pd.notna(chip_val):
                # Convert to string and clean
                try:
                    chip_str = str(int(float(chip_val)))
                except:
                    chip_str = str(chip_val).strip()
                if chip_str.isdigit() and len(chip_str) >= 10:
                    current_chip = chip_str
                    if current_chip not in mapping:
                        mapping[current_chip] = []

            # Extract sample name from column B (index 1)
            sample_val = row.iloc[1] if len(row) > 1 else None
            if pd.notna(sample_val) and current_chip:
                sample_str = str(sample_val).strip()
                if sample_str and not sample_str.startswith('BEAD') and not sample_str.startswith('CHIP'):
                    mapping[current_chip].append(sample_str)

        return jsonify({
            'success': True,
            'mapping': mapping,
            'chip_count': len(mapping),
            'format': 'column-based'
        })

    except Exception as e:
        import traceback
        return jsonify({'success': False, 'error': str(e), 'trace': traceback.format_exc()})


@app.route('/api/samples')
def get_samples_list():
    """Get list of all samples with their QC metrics from analysis results"""
    try:
        import pandas as pd
        output_dir = Path(config.get('output_dir', 'output_idat'))

        samples_data = []

        # Try to load from snp_results.csv
        for chip_dir in output_dir.iterdir():
            if chip_dir.is_dir() and chip_dir.name.startswith('chip'):
                snp_file = chip_dir / 'snp_results.csv'
                if snp_file.exists():
                    # Read only sample column and calculate stats in chunks
                    sample_stats = {}
                    for chunk in pd.read_csv(snp_file, chunksize=100000, usecols=['sample', 'genotype', 'has_shift', 'beta'], on_bad_lines='warn'):
                        for sample in chunk['sample'].unique():
                            sample_data = chunk[chunk['sample'] == sample]
                            if sample not in sample_stats:
                                sample_stats[sample] = {
                                    'total_probes': 0,
                                    'nc_calls': 0,
                                    'shifts': 0,
                                    'beta_sum': 0
                                }
                            sample_stats[sample]['total_probes'] += len(sample_data)
                            sample_stats[sample]['nc_calls'] += (sample_data['genotype'] == 'NC').sum()
                            sample_stats[sample]['shifts'] += sample_data['has_shift'].sum()
                            sample_stats[sample]['beta_sum'] += sample_data['beta'].sum()

                    # Convert to list
                    for sample, stats in sample_stats.items():
                        total = stats['total_probes']
                        call_rate = (total - stats['nc_calls']) / total if total > 0 else 0
                        shift_rate = stats['shifts'] / total if total > 0 else 0
                        mean_beta = stats['beta_sum'] / total if total > 0 else 0

                        samples_data.append({
                            'sample_id': sample,
                            'chip': chip_dir.name,
                            'total_probes': total,
                            'call_rate': round(call_rate * 100, 2),
                            'shift_rate': round(shift_rate * 100, 2),
                            'mean_beta': round(mean_beta, 4),
                            'qc_status': 'PASS' if call_rate >= 0.95 and shift_rate < 0.20 else 'FAIL'
                        })

        return jsonify({'success': True, 'samples': samples_data, 'count': len(samples_data)})

    except Exception as e:
        import traceback
        return jsonify({'success': False, 'error': str(e), 'trace': traceback.format_exc()})


@app.route('/api/sample/<sample_id>')
def get_sample_details(sample_id):
    """Get detailed data for a specific sample including all QC metrics"""
    try:
        import pandas as pd
        import numpy as np
        output_dir = Path(config.get('output_dir', 'output_idat'))

        sample_details = {
            'sample_id': sample_id,
            'found': False,
            'basic_stats': {},
            'genotype_distribution': {},
            'beta_distribution': {},
            'shift_analysis': {},
            'pca_components': {},
            'qc_metrics': {}
        }

        # Search for sample in chip directories
        for chip_dir in output_dir.iterdir():
            if chip_dir.is_dir() and chip_dir.name.startswith('chip'):
                snp_file = chip_dir / 'snp_results.csv'
                if not snp_file.exists():
                    continue

                # Read sample data in chunks
                sample_data = []
                for chunk in pd.read_csv(snp_file, chunksize=100000, on_bad_lines='warn'):
                    sample_chunk = chunk[chunk['sample'] == sample_id]
                    if len(sample_chunk) > 0:
                        sample_data.append(sample_chunk)

                if sample_data:
                    df = pd.concat(sample_data, ignore_index=True)
                    sample_details['found'] = True
                    sample_details['chip'] = chip_dir.name

                    # Basic stats - EXACT calculations
                    total_probes = len(df)
                    n_AA = int((df['genotype'] == 'AA').sum())
                    n_AB = int((df['genotype'] == 'AB').sum())
                    n_BB = int((df['genotype'] == 'BB').sum())
                    n_NC = int((df['genotype'] == 'NC').sum())
                    called = n_AA + n_AB + n_BB
                    shifts = int(df['has_shift'].sum())

                    sample_details['basic_stats'] = {
                        'total_probes': total_probes,
                        'called_probes': called,
                        'call_rate': round(called / total_probes * 100, 4) if total_probes > 0 else 0,
                        'shift_count': shifts,
                        'shift_rate': round(shifts / total_probes * 100, 4) if total_probes > 0 else 0
                    }

                    sample_details['genotype_distribution'] = {
                        'AA': n_AA,
                        'AB': n_AB,
                        'BB': n_BB,
                        'NC': n_NC,
                        'AA_pct': round(n_AA / total_probes * 100, 2) if total_probes > 0 else 0,
                        'AB_pct': round(n_AB / total_probes * 100, 2) if total_probes > 0 else 0,
                        'BB_pct': round(n_BB / total_probes * 100, 2) if total_probes > 0 else 0,
                        'NC_pct': round(n_NC / total_probes * 100, 2) if total_probes > 0 else 0
                    }

                    # Beta distribution
                    betas = df['beta'].values
                    sample_details['beta_distribution'] = {
                        'mean': round(float(np.nanmean(betas)), 4),
                        'median': round(float(np.nanmedian(betas)), 4),
                        'std': round(float(np.nanstd(betas)), 4),
                        'min': round(float(np.nanmin(betas)), 4),
                        'max': round(float(np.nanmax(betas)), 4),
                        'p05': round(float(np.nanpercentile(betas, 5)), 4),
                        'p25': round(float(np.nanpercentile(betas, 25)), 4),
                        'p50': round(float(np.nanpercentile(betas, 50)), 4),
                        'p75': round(float(np.nanpercentile(betas, 75)), 4),
                        'p95': round(float(np.nanpercentile(betas, 95)), 4)
                    }

                    # Shift analysis
                    if 'shift_score' in df.columns:
                        shift_scores = df['shift_score'].values
                        sample_details['shift_analysis'] = {
                            'mean_shift_score': round(float(np.nanmean(shift_scores)), 4),
                            'max_shift_score': round(float(np.nanmax(shift_scores)), 4),
                            'shifts_extreme_low': int(((betas < 0.15) & (df['has_shift'] == 1)).sum()),
                            'shifts_low_boundary': int(((betas >= 0.15) & (betas < 0.3) & (df['has_shift'] == 1)).sum()),
                            'shifts_high_boundary': int(((betas > 0.7) & (betas <= 0.85) & (df['has_shift'] == 1)).sum()),
                            'shifts_extreme_high': int(((betas > 0.85) & (df['has_shift'] == 1)).sum())
                        }

                    # QC metrics
                    call_rate = called / total_probes if total_probes > 0 else 0
                    shift_rate = shifts / total_probes if total_probes > 0 else 0
                    sample_details['qc_metrics'] = {
                        'call_rate_pass': call_rate >= 0.95,
                        'shift_rate_pass': shift_rate < 0.20,
                        'overall_pass': call_rate >= 0.95 and shift_rate < 0.20,
                        'qc_status': 'PASS' if (call_rate >= 0.95 and shift_rate < 0.20) else 'FAIL'
                    }

                    # Try to load PCA data from diagnostics
                    diag_file = chip_dir / 'diagnostics' / 'diagnostic_report.json'
                    if diag_file.exists():
                        try:
                            with open(diag_file, 'r') as f:
                                diag_data = json.load(f)
                                pca_data = diag_data.get('batch_effects', {}).get('pca', {}).get('components', {})
                                if sample_id in pca_data:
                                    sample_details['pca_components'] = pca_data[sample_id]
                        except:
                            pass

                    break  # Found the sample

        return jsonify(sample_details)

    except Exception as e:
        import traceback
        return jsonify({'success': False, 'error': str(e), 'trace': traceback.format_exc()})


def open_chip_selector_dashboard():
    """Open the chip selector dashboard in the default browser after analysis completes"""
    import webbrowser
    import platform

    output_dir = Path(config['output_dir'])
    chip_selector = output_dir / 'chip_selector.html'

    # Also check for chip-specific directories
    if not chip_selector.exists():
        for subdir in output_dir.iterdir():
            if subdir.is_dir():
                chip_selector = subdir / 'chip_selector.html'
                if chip_selector.exists():
                    break

    if chip_selector.exists():
        try:
            if platform.system() == 'Windows':
                os.startfile(str(chip_selector))
            elif platform.system() == 'Darwin':
                subprocess.run(['open', str(chip_selector)])
            else:
                subprocess.run(['xdg-open', str(chip_selector)])
            print(f"[DASHBOARD] Chip-Selector Dashboard geoeffnet: {chip_selector}")
            return True
        except Exception as e:
            print(f"[DASHBOARD] Konnte Dashboard nicht oeffnen: {e}")
            return False
    else:
        # Try to open comprehensive dashboard as fallback
        comprehensive = output_dir / 'comprehensive_dashboard.html'
        if comprehensive.exists():
            try:
                if platform.system() == 'Windows':
                    os.startfile(str(comprehensive))
                else:
                    webbrowser.open(f'file://{comprehensive}')
                print(f"[DASHBOARD] Comprehensive Dashboard geoeffnet: {comprehensive}")
                return True
            except:
                pass
        print(f"[DASHBOARD] Kein Dashboard gefunden in: {output_dir}")
        return False


def reset_analysis_state():
    """Reset the analysis state to initial values"""
    global analysis_state
    analysis_state['status'] = 'idle'
    analysis_state['progress'] = 0
    analysis_state['current_step'] = ''
    analysis_state['log'] = []
    analysis_state['diagnostic_log'] = []
    analysis_state['error'] = None
    analysis_state['results'] = {}
    analysis_state['sample_qc_status'] = {}
    analysis_state['selected_chips'] = None
    print("[RESET] Analysis-State zurueckgesetzt")


def cleanup_temp_directories():
    """Clean up locked temp directories from previous runs - AGGRESSIVE MODE with PowerShell"""
    import shutil
    import platform

    print("[CLEANUP] Bereinige temp-Verzeichnisse...")

    # Get current working directory
    base_dir = os.path.dirname(os.path.abspath(__file__))
    temp_dir = os.path.join(base_dir, 'temp')

    if not os.path.exists(temp_dir):
        print("[CLEANUP] Temp-Verzeichnis existiert nicht, erstelle es...")
        os.makedirs(temp_dir, exist_ok=True)
        return

    # On Windows: Use PowerShell for aggressive cleanup (works better with locked files)
    if platform.system() == 'Windows':
        try:
            print("[CLEANUP] Verwende PowerShell fuer aggressive Bereinigung...")
            # PowerShell command to force delete all filtered_idats_chip* directories
            ps_command = f"Get-ChildItem '{temp_dir}\\filtered_idats_chip*' -Directory | Remove-Item -Force -Recurse -ErrorAction SilentlyContinue"
            result = subprocess.run(
                ['powershell', '-Command', ps_command],
                capture_output=True,
                text=True,
                timeout=30
            )

            # Verify deletion
            remaining = [f for f in os.listdir(temp_dir) if f.startswith('filtered_idats_chip')]
            if not remaining:
                print("[CLEANUP] Alle filtered_idats_chip* Verzeichnisse geloescht")
            else:
                print(f"[CLEANUP] Warnung: {len(remaining)} Verzeichnisse konnten nicht geloescht werden")

        except subprocess.TimeoutExpired:
            print("[CLEANUP] Warnung: PowerShell Cleanup timeout")
        except Exception as e:
            print(f"[CLEANUP] Warnung bei PowerShell Cleanup: {e}")

        # Fallback: Try with Python shutil
        print("[CLEANUP] Fallback: Versuche mit Python shutil...")

    # Find and remove filtered_idats_chip* directories (all platforms or Windows fallback)
    try:
        for item in os.listdir(temp_dir):
            item_path = os.path.join(temp_dir, item)
            if item.startswith('filtered_idats_chip') and os.path.isdir(item_path):
                print(f"[CLEANUP] Versuche zu loeschen: {item}")
                try:
                    # Force remove with retries
                    for attempt in range(3):
                        try:
                            shutil.rmtree(item_path, ignore_errors=True)
                            if not os.path.exists(item_path):
                                print(f"[CLEANUP] Geloescht: {item}")
                                break
                            time.sleep(0.5)
                        except PermissionError:
                            if attempt < 2:
                                print(f"[CLEANUP] Zugriff verweigert bei Versuch {attempt+1}, wiederhole...")
                                time.sleep(1)
                            else:
                                print(f"[CLEANUP] Warnung: Konnte {item} nicht loeschen (gesperrt)")
                        except Exception as e:
                            print(f"[CLEANUP] Warnung: {item} - {e}")
                            break
                except Exception as e:
                    print(f"[CLEANUP] Warnung beim Loeschen von {item}: {e}")

        print("[CLEANUP] Temp-Verzeichnis bereinigt")

    except Exception as e:
        print(f"[CLEANUP] Warnung bei Temp-Bereinigung: {e}")


def kill_existing_on_port(port=5013):
    """Kill any existing process on the specified port before starting - AGGRESSIVE MODE"""
    import socket
    import platform
    import signal

    print(f"[CLEANUP] Pruefe Port {port} auf existierende Prozesse...")

    if platform.system() == 'Windows':
        try:
            # First: Find and kill ALL processes on this port
            result = subprocess.run(
                f'netstat -ano | findstr :{port}',
                shell=True, capture_output=True, text=True
            )
            if result.stdout:
                lines = result.stdout.strip().split('\n')
                pids = set()
                for line in lines:
                    parts = line.split()
                    if len(parts) >= 5 and 'LISTENING' in line:
                        pids.add(parts[-1])

                killed_count = 0
                for pid in pids:
                    if pid and pid != '0':
                        print(f"[CLEANUP] Beende Prozess PID {pid} auf Port {port}")
                        # Try /F (force) flag multiple times
                        for attempt in range(3):
                            result = subprocess.run(f'taskkill /F /PID {pid}', shell=True,
                                           capture_output=True, text=True)
                            if result.returncode == 0:
                                killed_count += 1
                                time.sleep(0.3)
                                break
                            else:
                                time.sleep(0.2)

                if killed_count > 0:
                    print(f"[CLEANUP] {killed_count} Prozess(e) auf Port {port} beendet")
                    time.sleep(2)  # Extra Zeit zum Freigeben des Ports
                else:
                    print(f"[CLEANUP] Keine aktiven Prozesse auf Port {port} gefunden")
            else:
                print(f"[CLEANUP] Port {port} ist frei")

            # Second: Kill ALL python.exe processes running webapp.py (aggressive cleanup)
            print(f"[CLEANUP] Pruefe auf alte webapp.py Prozesse...")
            result = subprocess.run(
                'wmic process where "name=\'python.exe\'" get ProcessId,CommandLine /format:csv',
                shell=True, capture_output=True, text=True
            )
            if result.stdout:
                killed_webapp = 0
                current_pid = os.getpid()
                for line in result.stdout.strip().split('\n'):
                    if 'webapp.py' in line and 'python' in line.lower():
                        parts = line.split(',')
                        if len(parts) >= 3:
                            pid_str = parts[-1].strip()
                            if pid_str.isdigit():
                                pid = int(pid_str)
                                # Don't kill ourselves!
                                if pid != current_pid:
                                    print(f"[CLEANUP] Beende alte webapp.py Instanz PID {pid}")
                                    subprocess.run(f'taskkill /F /PID {pid}', shell=True,
                                                 capture_output=True, text=True)
                                    killed_webapp += 1
                                    time.sleep(0.3)

                if killed_webapp > 0:
                    print(f"[CLEANUP] {killed_webapp} alte webapp.py Instanz(en) beendet")
                    time.sleep(1)

        except Exception as e:
            print(f"[CLEANUP] Warnung: {e}")

    elif platform.system() in ['Linux', 'Darwin']:  # Linux oder Mac
        try:
            # Find process using lsof
            result = subprocess.run(
                f'lsof -ti tcp:{port}',
                shell=True, capture_output=True, text=True
            )
            if result.stdout:
                pids = result.stdout.strip().split('\n')
                killed_count = 0
                for pid in pids:
                    if pid and pid.isdigit():
                        print(f"[CLEANUP] Beende Prozess PID {pid} auf Port {port}")
                        try:
                            os.kill(int(pid), signal.SIGTERM)
                            killed_count += 1
                            time.sleep(0.5)
                        except ProcessLookupError:
                            print(f"[CLEANUP] Prozess PID {pid} bereits beendet")
                        except PermissionError:
                            print(f"[CLEANUP] Warnung: Keine Berechtigung PID {pid} zu beenden")

                if killed_count > 0:
                    print(f"[CLEANUP] {killed_count} Prozess(e) auf Port {port} beendet")
                    time.sleep(1)
                else:
                    print(f"[CLEANUP] Port {port} ist frei")
            else:
                print(f"[CLEANUP] Port {port} ist frei")
        except Exception as e:
            print(f"[CLEANUP] Warnung: {e}")
    else:
        print(f"[CLEANUP] Unbekanntes Betriebssystem: {platform.system()}")


def is_port_available(port):
    """Check if a port is available for binding"""
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            s.bind(('0.0.0.0', port))
            return True
    except OSError:
        return False


def start_flask_with_retry(preferred_port=5013, max_attempts=5):
    """
    Start Flask app with automatic port retry if preferred port is unavailable.
    AGGRESSIVE CLEANUP: Kills ALL webapp processes and cleans ALL ports before starting.

    Args:
        preferred_port: First port to try (default: 5013)
        max_attempts: Maximum number of ports to try (default: 5)

    Returns:
        tuple: (success: bool, port: int or None)
    """
    import socket

    # AGGRESSIVE CLEANUP ON FIRST ATTEMPT: Clean ALL ports we might use
    print("\n[CLEANUP] AGGRESSIVE MODE - Bereinige alle moeglichen Ports...")
    for cleanup_port in range(preferred_port, preferred_port + max_attempts):
        kill_existing_on_port(cleanup_port)
    time.sleep(2)  # Extra Zeit zum vollstaendigen Freigeben aller Ports

    for attempt in range(max_attempts):
        port = preferred_port + attempt

        # Check if port is now available
        if is_port_available(port):
            print(f"\n[PORT] Port {port} ist verfuegbar")

            if port != preferred_port:
                print(f"[PORT] HINWEIS: Verwende alternativen Port {port} (bevorzugter Port {preferred_port} war belegt)")

            try:
                print(f"\n{'='*70}")
                print(f"Starte Webserver auf Port {port}...")
                print(f"\nOeffnen Sie im Browser:")
                print(f"  Lokal:    http://localhost:{port}")
                print(f"  Netzwerk: http://10.50.11.114:{port}")
                print(f"\nZugangsdaten:")
                print(f"  Benutzername: {APP_USERNAME}")
                print(f"  Passwort:     {APP_PASSWORD}")
                print(f"{'='*70}\n")

                # Start Flask
                app.run(host='0.0.0.0', port=port, debug=False)
                return True, port

            except OSError as e:
                if attempt < max_attempts - 1:
                    print(f"[PORT FEHLER] Port {port} konnte nicht gebunden werden: {e}")
                    print(f"[PORT] Versuche naechsten Port...")
                    continue
                else:
                    print(f"\n{'='*70}")
                    print(f"FEHLER: Konnte keinen freien Port finden!")
                    print(f"{'='*70}")
                    print(f"\nVersionsuch: Ports {preferred_port} bis {preferred_port + max_attempts - 1}")
                    print(f"\nMoegliche Loesungen:")
                    print(f"  1. Schliessen Sie alle anderen Flask-Instanzen")
                    print(f"  2. Starten Sie Ihren Computer neu")
                    print(f"  3. Prufen Sie mit: netstat -ano | findstr \"LISTENING\"")
                    print(f"{'='*70}\n")
                    return False, None

            except KeyboardInterrupt:
                print(f"\n[SHUTDOWN] Webserver auf Port {port} beendet durch Benutzer")
                return True, port

            except Exception as e:
                print(f"[FEHLER] Unerwarteter Fehler beim Starten auf Port {port}: {e}")
                if attempt < max_attempts - 1:
                    print(f"[PORT] Versuche naechsten Port...")
                    continue
                else:
                    return False, None
        else:
            if attempt == 0:
                print(f"[PORT] Port {port} ist immer noch belegt nach Cleanup")
            print(f"[PORT] Port {port} nicht verfuegbar, versuche naechsten Port...")

    print(f"\n{'='*70}")
    print(f"FEHLER: Alle Ports ({preferred_port} bis {preferred_port + max_attempts - 1}) sind belegt!")
    print(f"{'='*70}\n")
    return False, None


if __name__ == '__main__':
    print("="*70)
    print("NOVOSCREEN SNP ANALYSE - WEB INTERFACE")
    print("="*70)
    print()

    # AGGRESSIVE CLEANUP: Reset everything before starting
    print("[INIT] Fuehre vollstaendige Bereinigung durch...")

    # 1. Clean up temp directories
    cleanup_temp_directories()

    # 2. Reset analysis state
    reset_analysis_state()

    # 3. Kill all Docker containers that might be running
    print("[CLEANUP] Stoppe alle laufenden Docker-Container...")
    try:
        result = subprocess.run('docker ps -q', shell=True, capture_output=True, text=True)
        if result.stdout.strip():
            container_ids = result.stdout.strip().split('\n')
            for container_id in container_ids:
                print(f"[CLEANUP] Stoppe Container: {container_id}")
                subprocess.run(f'docker stop {container_id}', shell=True, capture_output=True)
            time.sleep(1)
            print("[CLEANUP] Alle Container gestoppt")
        else:
            print("[CLEANUP] Keine laufenden Container gefunden")
    except Exception as e:
        print(f"[CLEANUP] Warnung bei Container-Cleanup: {e}")

    # 4. Start Flask with automatic port management
    # - Kills existing processes on ALL ports (5013-5017)
    # - Automatically tries alternative ports if needed
    # - Provides clear error messages if no ports available
    success, used_port = start_flask_with_retry(preferred_port=5013, max_attempts=5)

    if not success:
        print("\n[FEHLER] Webapp konnte nicht gestartet werden!")
        print("Bitte alle anderen Instanzen schliessen und erneut versuchen.\n")
        sys.exit(1)
