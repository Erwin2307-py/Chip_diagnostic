#!/usr/bin/env python3
"""
Chip Detector - Erkennt Chip-Struktur aus IDAT-Verzeichnissen
"""
import os
import re
from pathlib import Path
from typing import Dict, List, Optional


class ChipDetector:
    """Erkennt und analysiert Chip-Struktur aus IDAT-Dateien"""

    SAMPLE_PATTERN = re.compile(r'(\d+)_R(\d{2})C(\d{2})_(Grn|Red)\.idat')

    def __init__(self):
        self.chips = {}

    def detect_chips(self, idat_root_dir: str) -> Dict[str, Dict]:
        """
        Erkennt Chip-Struktur aus Verzeichnis

        Args:
            idat_root_dir: Pfad zum IDAT-Root-Verzeichnis

        Returns:
            Dictionary mit Chip-Informationen:
            {
                'chip1': {
                    'serial': '208491470155',
                    'samples': ['R01C01', 'R01C02', ..., 'R12C02'],
                    'idat_dir': '/path/to/chip',
                    'idat_files': {...}
                },
                ...
            }
        """
        root_path = Path(idat_root_dir)

        if not root_path.exists():
            raise ValueError(f"IDAT directory not found: {idat_root_dir}")

        # Check if this is a single chip or multi-chip directory
        idat_files = list(root_path.glob("*.idat"))

        if idat_files:
            # Single chip (flat directory)
            chips = self._detect_single_chip(root_path)
        else:
            # Multi-chip (subdirectories)
            chips = self._detect_multi_chip(root_path)

        self.chips = chips
        return chips

    def _detect_single_chip(self, chip_dir: Path) -> Dict[str, Dict]:
        """Erkennt einzelnen Chip aus flachem Verzeichnis"""
        idat_files = list(chip_dir.glob("*.idat"))

        if not idat_files:
            return {}

        # Extract chip serial from first IDAT file
        match = self.SAMPLE_PATTERN.match(idat_files[0].name)
        if not match:
            return {}

        serial = match.group(1)

        # Collect all samples
        samples = self._extract_samples_from_idats(idat_files)

        return {
            'chip1': {
                'serial': serial,
                'samples': sorted(samples),
                'idat_dir': str(chip_dir),
                'idat_files': self._map_idat_files(idat_files)
            }
        }

    def _detect_multi_chip(self, root_dir: Path) -> Dict[str, Dict]:
        """Erkennt mehrere Chips aus Unterverzeichnissen"""
        chips = {}
        chip_idx = 1

        for subdir in sorted(root_dir.iterdir()):
            if not subdir.is_dir():
                continue

            idat_files = list(subdir.glob("*.idat"))
            if not idat_files:
                continue

            # Extract chip serial
            match = self.SAMPLE_PATTERN.match(idat_files[0].name)
            if not match:
                continue

            serial = match.group(1)
            samples = self._extract_samples_from_idats(idat_files)

            chips[f'chip{chip_idx}'] = {
                'serial': serial,
                'samples': sorted(samples),
                'idat_dir': str(subdir),
                'idat_files': self._map_idat_files(idat_files)
            }
            chip_idx += 1

            # Maximum 4 chips
            if chip_idx > 4:
                break

        return chips

    def _extract_samples_from_idats(self, idat_files: List[Path]) -> List[str]:
        """Extrahiert Sample-IDs aus IDAT-Dateinamen"""
        samples = set()

        for idat_file in idat_files:
            match = self.SAMPLE_PATTERN.match(idat_file.name)
            if match:
                row = match.group(2)
                col = match.group(3)
                sample_id = f"R{row}C{col}"
                samples.add(sample_id)

        return list(samples)

    def _map_idat_files(self, idat_files: List[Path]) -> Dict[str, Dict[str, str]]:
        """Mappt Sample-IDs zu ihren IDAT-Dateien"""
        mapping = {}

        for idat_file in idat_files:
            match = self.SAMPLE_PATTERN.match(idat_file.name)
            if match:
                row = match.group(2)
                col = match.group(3)
                channel = match.group(4)
                sample_id = f"R{row}C{col}"

                if sample_id not in mapping:
                    mapping[sample_id] = {}

                mapping[sample_id][channel.lower()] = str(idat_file)

        return mapping

    def get_sample_position(self, sample_id: str) -> tuple:
        """
        Gibt Grid-Position für Sample zurück

        Args:
            sample_id: z.B. 'R01C01'

        Returns:
            (row, col, display_number)
            z.B. R01C01 -> (1, 1, 1)
                 R01C02 -> (1, 2, 2)
                 R02C01 -> (2, 1, 3)
        """
        match = re.match(r'R(\d{2})C(\d{2})', sample_id)
        if not match:
            return (0, 0, 0)

        row = int(match.group(1))
        col = int(match.group(2))
        display_num = (row - 1) * 2 + col

        return (row, col, display_num)

    def validate_chip_completeness(self, chip_data: Dict) -> Dict[str, any]:
        """
        Validiert ob Chip vollständig ist (alle 24 Samples)

        Returns:
            {
                'complete': bool,
                'expected': 24,
                'found': int,
                'missing': [list of missing sample IDs]
            }
        """
        expected_samples = [f"R{str(r).zfill(2)}C{str(c).zfill(2)}"
                           for r in range(1, 13) for c in range(1, 3)]

        found_samples = set(chip_data.get('samples', []))
        missing_samples = [s for s in expected_samples if s not in found_samples]

        return {
            'complete': len(missing_samples) == 0,
            'expected': 24,
            'found': len(found_samples),
            'missing': missing_samples
        }


if __name__ == '__main__':
    # Test
    detector = ChipDetector()

    # Test with single chip
    chips = detector.detect_chips('208491470155')
    print(f"Detected {len(chips)} chip(s)")

    for chip_id, chip_data in chips.items():
        print(f"\n{chip_id}:")
        print(f"  Serial: {chip_data['serial']}")
        print(f"  Samples: {len(chip_data['samples'])}")
        print(f"  First 3: {chip_data['samples'][:3]}")

        validation = detector.validate_chip_completeness(chip_data)
        print(f"  Complete: {validation['complete']} ({validation['found']}/{validation['expected']})")
        if validation['missing']:
            print(f"  Missing: {validation['missing']}")
