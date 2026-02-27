#!/usr/bin/env python3
"""
Sample Status Tracker - Trackt QC-Status jedes Samples über alle Analysis-Steps
"""
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum


class SampleStatus(Enum):
    """Status-Levels für Samples"""
    PENDING = 'pending'
    PROCESSING = 'processing'
    OK = 'ok'
    WARNING = 'warning'
    ERROR = 'error'


class SampleStatusTracker:
    """Trackt und verwaltet Sample-Status über alle Pipeline-Steps"""

    # QC Thresholds
    THRESHOLDS = {
        'step2_min_betas': 700000,
        'step2_warn_betas': 500000,
        'step3_min_call_rate': 0.95,
        'step3_warn_call_rate': 0.90,
        'step6_max_shift_rate': 0.05,
        'step6_warn_shift_rate': 0.10,
    }

    def __init__(self, output_file: Optional[str] = None):
        """
        Args:
            output_file: Pfad zur JSON-Datei für Status-Persistierung
        """
        self.output_file = output_file or 'sample_status.json'
        self.status = {}
        self.chips = {}
        self.current_step = 0
        self.total_steps = 8
        self.start_time = None
        self.load_status()

    def initialize_chips(self, chip_data: Dict[str, Dict]):
        """
        Initialisiert Chip-Struktur

        Args:
            chip_data: Output von ChipDetector.detect_chips()
        """
        self.chips = chip_data
        self.start_time = datetime.now().isoformat()

        # Initialize all samples with pending status
        for chip_id, chip_info in chip_data.items():
            for sample_id in chip_info['samples']:
                full_sample_id = f"{chip_info['serial']}_{sample_id}"
                self.status[full_sample_id] = {
                    'chip_id': chip_id,
                    'sample_id': sample_id,
                    'serial': chip_info['serial'],
                    'status': SampleStatus.PENDING.value,
                    'current_step': 0,
                    'steps': {},
                    'metrics': {},
                    'tooltip': 'Waiting to be processed'
                }

        self.save_status()

    def update_sample_status(self, chip_id: str, sample_id: str,
                            step: int, status: str, metrics: Dict):
        """
        Aktualisiert Status eines Samples

        Args:
            chip_id: z.B. 'chip1'
            sample_id: z.B. 'R01C01'
            step: Step-Nummer (1-8)
            status: 'ok', 'warning', 'error', 'processing'
            metrics: Step-spezifische Metriken
        """
        serial = self.chips[chip_id]['serial']
        full_sample_id = f"{serial}_{sample_id}"

        if full_sample_id not in self.status:
            self.status[full_sample_id] = {
                'chip_id': chip_id,
                'sample_id': sample_id,
                'serial': serial,
                'status': status,
                'current_step': step,
                'steps': {},
                'metrics': {},
                'tooltip': ''
            }

        sample_data = self.status[full_sample_id]
        sample_data['current_step'] = step
        sample_data['steps'][f'step{step}'] = {
            'status': status,
            'metrics': metrics,
            'timestamp': datetime.now().isoformat()
        }

        # Update overall status (worst status from all steps)
        sample_data['status'] = self._calculate_overall_status(full_sample_id)

        # Update metrics
        sample_data['metrics'].update(metrics)

        # Generate tooltip
        sample_data['tooltip'] = self._generate_tooltip(full_sample_id, step, metrics)

        self.save_status()

    def update_step2_status(self, chip_id: str, sample_id: str, n_betas: int):
        """Helper für Step 2 (IDAT Extraction)"""
        if n_betas >= self.THRESHOLDS['step2_min_betas']:
            status = SampleStatus.OK.value
        elif n_betas >= self.THRESHOLDS['step2_warn_betas']:
            status = SampleStatus.WARNING.value
        else:
            status = SampleStatus.ERROR.value

        metrics = {
            'n_betas': n_betas,
            'step2_status': status
        }

        self.update_sample_status(chip_id, sample_id, 2, status, metrics)

    def update_step3_status(self, chip_id: str, sample_id: str,
                           call_rate: float, genotype_counts: Dict):
        """Helper für Step 3 (SNP Calling)"""
        if call_rate >= self.THRESHOLDS['step3_min_call_rate']:
            status = SampleStatus.OK.value
        elif call_rate >= self.THRESHOLDS['step3_warn_call_rate']:
            status = SampleStatus.WARNING.value
        else:
            status = SampleStatus.ERROR.value

        metrics = {
            'call_rate': call_rate,
            'genotype_counts': genotype_counts,
            'step3_status': status
        }

        self.update_sample_status(chip_id, sample_id, 3, status, metrics)

    def update_step6_status(self, chip_id: str, sample_id: str,
                           is_pca_outlier: bool, shift_rate: float):
        """Helper für Step 6 (Diagnostics)"""
        if is_pca_outlier or shift_rate > self.THRESHOLDS['step6_warn_shift_rate']:
            status = SampleStatus.ERROR.value
        elif shift_rate > self.THRESHOLDS['step6_max_shift_rate']:
            status = SampleStatus.WARNING.value
        else:
            status = SampleStatus.OK.value

        metrics = {
            'is_pca_outlier': is_pca_outlier,
            'shift_rate': shift_rate,
            'step6_status': status
        }

        self.update_sample_status(chip_id, sample_id, 6, status, metrics)

    def _calculate_overall_status(self, full_sample_id: str) -> str:
        """Berechnet Overall-Status aus allen Step-Status"""
        sample_data = self.status[full_sample_id]
        steps = sample_data.get('steps', {})

        if not steps:
            return SampleStatus.PENDING.value

        # Check if any step is processing
        if any(s['status'] == SampleStatus.PROCESSING.value for s in steps.values()):
            return SampleStatus.PROCESSING.value

        # Check if any step is error
        if any(s['status'] == SampleStatus.ERROR.value for s in steps.values()):
            return SampleStatus.ERROR.value

        # Check if any step is warning
        if any(s['status'] == SampleStatus.WARNING.value for s in steps.values()):
            return SampleStatus.WARNING.value

        # All steps OK
        return SampleStatus.OK.value

    def _generate_tooltip(self, full_sample_id: str, step: int, metrics: Dict) -> str:
        """Generiert Tooltip-Text für Sample"""
        sample_data = self.status[full_sample_id]
        sample_id = sample_data['sample_id']

        if step == 2:
            n_betas = metrics.get('n_betas', 0)
            return f"{sample_id}: {n_betas:,} beta values extracted"

        elif step == 3:
            call_rate = metrics.get('call_rate', 0)
            return f"{sample_id}: Call rate {call_rate:.1%}"

        elif step == 6:
            shift_rate = metrics.get('shift_rate', 0)
            is_outlier = metrics.get('is_pca_outlier', False)
            outlier_text = " (PCA outlier)" if is_outlier else ""
            return f"{sample_id}: Shift rate {shift_rate:.1%}{outlier_text}"

        return f"{sample_id}: Step {step}"

    def get_chip_status(self, chip_id: str) -> Dict:
        """
        Returns Status für alle Samples eines Chips

        Returns:
            {
                'R01C01': {'status': 'ok', 'current_step': 3, 'metrics': {...}, 'tooltip': '...'},
                ...
            }
        """
        if chip_id not in self.chips:
            return {}

        serial = self.chips[chip_id]['serial']
        result = {}

        for sample_id in self.chips[chip_id]['samples']:
            full_sample_id = f"{serial}_{sample_id}"
            if full_sample_id in self.status:
                sample_data = self.status[full_sample_id]
                result[sample_id] = {
                    'status': sample_data['status'],
                    'current_step': sample_data['current_step'],
                    'metrics': sample_data['metrics'],
                    'tooltip': sample_data['tooltip']
                }
            else:
                result[sample_id] = {
                    'status': SampleStatus.PENDING.value,
                    'current_step': 0,
                    'metrics': {},
                    'tooltip': 'Not started'
                }

        return result

    def get_all_status(self) -> Dict:
        """
        Returns kompletter Status für API

        Returns:
            {
                'chips': {
                    'chip1': {
                        'serial': '...',
                        'samples': {...}
                    },
                    ...
                },
                'current_step': 3,
                'current_step_name': 'SNP Analysis',
                'total_steps': 8,
                'start_time': '...',
                'elapsed_seconds': 123
            }
        """
        result = {
            'chips': {},
            'current_step': self.current_step,
            'current_step_name': self._get_step_name(self.current_step),
            'total_steps': self.total_steps,
            'start_time': self.start_time,
            'elapsed_seconds': self._calculate_elapsed_seconds()
        }

        for chip_id, chip_info in self.chips.items():
            result['chips'][chip_id] = {
                'serial': chip_info['serial'],
                'samples': self.get_chip_status(chip_id)
            }

        return result

    def _get_step_name(self, step: int) -> str:
        """Returns menschenlesbarer Step-Name"""
        step_names = {
            0: 'Initializing',
            1: 'Manifest Preprocessing',
            2: 'IDAT Extraction',
            3: 'SNP Analysis',
            4: 'Report Generation',
            5: 'Quality Report',
            6: 'Comprehensive Diagnostics',
            7: 'Shift Cause Analysis',
            8: 'Advanced Shift Analysis'
        }
        return step_names.get(step, f'Step {step}')

    def _calculate_elapsed_seconds(self) -> int:
        """Berechnet verstrichene Sekunden seit Start"""
        if not self.start_time:
            return 0

        start = datetime.fromisoformat(self.start_time)
        now = datetime.now()
        return int((now - start).total_seconds())

    def set_current_step(self, step: int):
        """Setzt aktuellen Pipeline-Step"""
        self.current_step = step
        self.save_status()

    def save_status(self):
        """Speichert Status in JSON-Datei"""
        data = {
            'chips': self.chips,
            'status': self.status,
            'current_step': self.current_step,
            'total_steps': self.total_steps,
            'start_time': self.start_time
        }

        with open(self.output_file, 'w') as f:
            json.dump(data, f, indent=2)

    def load_status(self):
        """Lädt Status aus JSON-Datei"""
        if not Path(self.output_file).exists():
            return

        try:
            with open(self.output_file, 'r') as f:
                data = json.load(f)

            self.chips = data.get('chips', {})
            self.status = data.get('status', {})
            self.current_step = data.get('current_step', 0)
            self.total_steps = data.get('total_steps', 8)
            self.start_time = data.get('start_time')
        except Exception as e:
            print(f"Warning: Could not load status file: {e}")


if __name__ == '__main__':
    # Test
    tracker = SampleStatusTracker('test_status.json')

    # Simulate chip detection
    chips = {
        'chip1': {
            'serial': '208491470155',
            'samples': ['R01C01', 'R01C02', 'R02C01'],
            'idat_dir': '/data/idats'
        }
    }

    tracker.initialize_chips(chips)
    tracker.set_current_step(2)

    # Simulate step 2 results
    tracker.update_step2_status('chip1', 'R01C01', 712493)
    tracker.update_step2_status('chip1', 'R01C02', 702384)
    tracker.update_step2_status('chip1', 'R02C01', 345678)  # Error

    # Get status
    status = tracker.get_all_status()
    print(json.dumps(status, indent=2))
