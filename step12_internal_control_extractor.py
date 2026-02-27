#!/usr/bin/env python3
"""
Step 12: Internal Control Probe Extractor

Extracts and analyzes Illumina's factory-installed internal control probes
from IDAT files. These controls are NOT in the user manifest but are
present on every Illumina BeadChip.

This script:
1. Identifies hidden probes (in IDAT but not in manifest)
2. Reads control definitions from manifest [Controls] section
3. Maps control types to hidden probes using address patterns
4. Analyzes control probe intensities for QC
5. Generates comprehensive control probe QC report

Control Probe Types (Illumina):
- STAINING: DNP (Red channel), Biotin (Green channel)
- EXTENSION: A, T (Red), C, G (Green)
- TARGET_REMOVAL: Green channel
- HYBRIDIZATION: High, Medium, Low
- STRINGENCY: Perfect Match (PM), Mismatch (MM)
- NON_SPECIFIC_BINDING (NSB): Background controls
- NON_POLYMORPHIC: NP(A), NP(T), NP(C), NP(G)
- RESTORATION: Green channel
- NEGATIVE: Background controls (no signal expected)
- NORMALIZATION: NORM_A, NORM_T (Red), NORM_C, NORM_G (Green)

Author: NovoScreen Pipeline
Version: 1.0
"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Set
import numpy as np
import pandas as pd

# Import array type detector for loading correct controls
sys.path.insert(0, str(Path(__file__).parent))
from array_type_detector import ArrayTypeDetector


class NumpyEncoder(json.JSONEncoder):
    """Custom JSON encoder for numpy types."""
    def default(self, obj):
        if isinstance(obj, (np.integer, np.int64, np.int32)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64, np.float32)):
            return float(obj)
        elif isinstance(obj, (np.bool_, bool)):
            return bool(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class InternalControlExtractor:
    """
    Extracts and analyzes Illumina internal control probes from IDAT files.

    These probes are factory-installed on the BeadChip and are NOT part of
    the user-defined manifest probes. They monitor assay quality.
    """

    # Standard Illumina control types
    CONTROL_TYPES = {
        'Staining': 'Monitors staining efficiency (DNP/Biotin)',
        'Extension': 'Monitors extension reaction (A/T/C/G)',
        'Target Removal': 'Monitors target removal efficiency',
        'Hybridization': 'Monitors hybridization efficiency (High/Med/Low)',
        'Stringency': 'Monitors stringency wash (PM/MM)',
        'Non-Specific Binding': 'Monitors background binding (NSB)',
        'Non-Polymorphic': 'Monitors non-polymorphic sites (NP)',
        'Restoration': 'Monitors restoration step',
        'Negative': 'Background/noise controls',
        'Normalization': 'Normalization controls (NORM_A/C/G/T)',
        'Bisulfite Conversion I': 'Monitors bisulfite conversion efficiency (Type I)',
        'Bisulfite Conversion II': 'Monitors bisulfite conversion efficiency (Type II)',
        'Specificity I': 'Monitors assay specificity (Type I)',
        'Specificity II': 'Monitors assay specificity (Type II)'
    }

    # EPIC v1.0 internal control probe definitions (from EPIC manifest [Controls] section)
    # These are standardized across Illumina BeadChips and work for NovoScreen too
    # Format: address, control_type, color, extended_type
    EPIC_CONTROL_DEFINITIONS = [
        # STAINING controls - Monitor red/green channel staining efficiency
        {'address': 21630339, 'control_type': 'STAINING', 'color': 'Red', 'extended_type': 'DNP (20K)'},
        {'address': 24669308, 'control_type': 'STAINING', 'color': 'Green', 'extended_type': 'Biotin (5K)'},
        {'address': 27630314, 'control_type': 'STAINING', 'color': 'Red', 'extended_type': 'DNP (High)'},
        {'address': 12719506, 'control_type': 'STAINING', 'color': 'Green', 'extended_type': 'Biotin (High)'},
        {'address': 33630339, 'control_type': 'STAINING', 'color': 'Red', 'extended_type': 'DNP (Bgnd)'},
        {'address': 30630314, 'control_type': 'STAINING', 'color': 'Green', 'extended_type': 'Biotin (Bgnd)'},

        # EXTENSION controls - Monitor single-base extension efficiency
        {'address': 12719506, 'control_type': 'EXTENSION', 'color': 'Blue', 'extended_type': 'Extension (G)'},
        {'address': 21752326, 'control_type': 'EXTENSION', 'color': 'Purple', 'extended_type': 'Extension (T)'},
        {'address': 15648444, 'control_type': 'EXTENSION', 'color': 'Green', 'extended_type': 'Extension (C)'},
        {'address': 31648444, 'control_type': 'EXTENSION', 'color': 'Red', 'extended_type': 'Extension (A)'},

        # HYBRIDIZATION controls - Monitor hybridization efficiency at different levels
        {'address': 21771417, 'control_type': 'HYBRIDIZATION', 'color': 'Black', 'extended_type': 'Hyb (Low)'},
        {'address': 27771417, 'control_type': 'HYBRIDIZATION', 'color': 'Black', 'extended_type': 'Hyb (Medium)'},
        {'address': 33771417, 'control_type': 'HYBRIDIZATION', 'color': 'Black', 'extended_type': 'Hyb (High)'},

        # TARGET REMOVAL controls - Monitor target removal efficiency
        {'address': 39773404, 'control_type': 'TARGET REMOVAL', 'color': 'Green', 'extended_type': 'Target Removal 1'},
        {'address': 21773404, 'control_type': 'TARGET REMOVAL', 'color': 'Green', 'extended_type': 'Target Removal 2'},

        # BISULFITE CONVERSION I controls
        {'address': 14712358, 'control_type': 'BISULFITE CONVERSION I', 'color': 'Green', 'extended_type': 'BS Conversion I-C1'},
        {'address': 21712358, 'control_type': 'BISULFITE CONVERSION I', 'color': 'Green', 'extended_type': 'BS Conversion I-C2'},
        {'address': 27712358, 'control_type': 'BISULFITE CONVERSION I', 'color': 'Green', 'extended_type': 'BS Conversion I-C3'},
        {'address': 33712358, 'control_type': 'BISULFITE CONVERSION I', 'color': 'Red', 'extended_type': 'BS Conversion I-C4'},
        {'address': 39712358, 'control_type': 'BISULFITE CONVERSION I', 'color': 'Red', 'extended_type': 'BS Conversion I-C5'},

        # BISULFITE CONVERSION II controls
        {'address': 45712358, 'control_type': 'BISULFITE CONVERSION II', 'color': 'Red', 'extended_type': 'BS Conversion II-1'},
        {'address': 51712358, 'control_type': 'BISULFITE CONVERSION II', 'color': 'Red', 'extended_type': 'BS Conversion II-2'},
        {'address': 57712358, 'control_type': 'BISULFITE CONVERSION II', 'color': 'Red', 'extended_type': 'BS Conversion II-3'},
        {'address': 63712358, 'control_type': 'BISULFITE CONVERSION II', 'color': 'Red', 'extended_type': 'BS Conversion II-4'},

        # SPECIFICITY I controls
        {'address': 11687416, 'control_type': 'SPECIFICITY I', 'color': 'Green', 'extended_type': 'GT Mismatch 1 (PM)'},
        {'address': 17687416, 'control_type': 'SPECIFICITY I', 'color': 'Red', 'extended_type': 'GT Mismatch 1 (MM)'},
        {'address': 23687416, 'control_type': 'SPECIFICITY I', 'color': 'Green', 'extended_type': 'GT Mismatch 2 (PM)'},
        {'address': 29687416, 'control_type': 'SPECIFICITY I', 'color': 'Red', 'extended_type': 'GT Mismatch 2 (MM)'},
        {'address': 35687416, 'control_type': 'SPECIFICITY I', 'color': 'Green', 'extended_type': 'GT Mismatch 3 (PM)'},
        {'address': 41687416, 'control_type': 'SPECIFICITY I', 'color': 'Red', 'extended_type': 'GT Mismatch 3 (MM)'},

        # SPECIFICITY II controls
        {'address': 10679476, 'control_type': 'SPECIFICITY II', 'color': 'Red', 'extended_type': 'Specificity 1'},
        {'address': 16679476, 'control_type': 'SPECIFICITY II', 'color': 'Red', 'extended_type': 'Specificity 2'},
        {'address': 22679476, 'control_type': 'SPECIFICITY II', 'color': 'Red', 'extended_type': 'Specificity 3'},

        # NON-POLYMORPHIC controls
        {'address': 20640326, 'control_type': 'NON-POLYMORPHIC', 'color': 'Red', 'extended_type': 'NP (A)'},
        {'address': 26640326, 'control_type': 'NON-POLYMORPHIC', 'color': 'Red', 'extended_type': 'NP (T)'},
        {'address': 32640326, 'control_type': 'NON-POLYMORPHIC', 'color': 'Green', 'extended_type': 'NP (C)'},
        {'address': 38640326, 'control_type': 'NON-POLYMORPHIC', 'color': 'Green', 'extended_type': 'NP (G)'},

        # NEGATIVE controls - Background/noise controls (no signal expected)
        {'address': 47670422, 'control_type': 'NEGATIVE', 'color': 'Black', 'extended_type': 'Negative 1'},
        {'address': 53670422, 'control_type': 'NEGATIVE', 'color': 'Black', 'extended_type': 'Negative 2'},
        {'address': 59670422, 'control_type': 'NEGATIVE', 'color': 'Black', 'extended_type': 'Negative 3'},
        {'address': 65670422, 'control_type': 'NEGATIVE', 'color': 'Black', 'extended_type': 'Negative 4'},
        {'address': 71670422, 'control_type': 'NEGATIVE', 'color': 'Black', 'extended_type': 'Negative 5'},

        # RESTORATION controls
        {'address': 18651359, 'control_type': 'RESTORATION', 'color': 'Green', 'extended_type': 'Restore'},

        # NORMALIZATION controls
        {'address': 24655392, 'control_type': 'NORM_A', 'color': 'Red', 'extended_type': 'Norm_A'},
        {'address': 30655392, 'control_type': 'NORM_T', 'color': 'Red', 'extended_type': 'Norm_T'},
        {'address': 36655392, 'control_type': 'NORM_C', 'color': 'Green', 'extended_type': 'Norm_C'},
        {'address': 42655392, 'control_type': 'NORM_G', 'color': 'Green', 'extended_type': 'Norm_G'},
    ]

    # Expected intensity thresholds (typical ranges)
    INTENSITY_THRESHOLDS = {
        'Staining_High': {'min': 5000, 'expected': 10000},
        'Staining_Bgnd': {'max': 1000},
        'Extension': {'min': 3000, 'expected': 8000},
        'Target_Removal': {'min': 500, 'expected': 2000},
        'Hybridization_High': {'min': 8000, 'expected': 15000},
        'Hybridization_Medium': {'min': 3000, 'expected': 6000},
        'Hybridization_Low': {'min': 500, 'expected': 2000},
        'Stringency_PM': {'min': 3000},
        'Stringency_MM': {'max': 2000},  # Should be lower than PM
        'NSB': {'max': 1000},  # Should be low
        'Non-Polymorphic': {'min': 3000, 'expected': 8000},
        'Restoration': {'min': 1000, 'expected': 3000},
        'Negative': {'max': 500}  # Should be very low
    }

    def __init__(self, idat_dir: str, manifest_path: str, output_dir: str):
        """
        Initialize the internal control extractor.

        Args:
            idat_dir: Directory containing IDAT files
            manifest_path: Path to the manifest CSV file
            output_dir: Output directory for results
        """
        self.idat_dir = Path(idat_dir)
        self.manifest_path = Path(manifest_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Data storage
        self.manifest_addresses: Set[int] = set()
        self.control_definitions: List[Dict] = []
        self.hidden_addresses: Set[int] = set()
        self.control_results: Dict = {}

    def run(self) -> Dict:
        """
        Run the complete internal control extraction and analysis.

        Returns:
            Dictionary containing all results
        """
        logger.info("="*70)
        logger.info("STEP 12: INTERNAL CONTROL PROBE EXTRACTION")
        logger.info("="*70)

        # Step 1: Load manifest addresses
        logger.info("\n[1/5] Loading manifest addresses...")
        self.load_manifest_addresses()

        # Step 2: Load control definitions from [Controls] section
        logger.info("\n[2/5] Loading control definitions from manifest...")
        self.load_control_definitions()

        # Step 3: Extract hidden probes from IDAT files
        logger.info("\n[3/5] Extracting hidden control probes from IDAT files...")
        self.extract_hidden_probes()

        # Step 4: Analyze control probe intensities
        logger.info("\n[4/5] Analyzing control probe intensities...")
        self.analyze_control_intensities()

        # Step 5: Generate reports
        logger.info("\n[5/5] Generating control probe QC reports...")
        self.generate_reports()

        logger.info("\n" + "="*70)
        logger.info("INTERNAL CONTROL EXTRACTION COMPLETE")
        logger.info("="*70)

        return self.control_results

    def load_manifest_addresses(self):
        """Load all addresses from the manifest (AddressA_ID and AddressB_ID)."""
        logger.info(f"Loading manifest: {self.manifest_path}")

        # Find header row
        header_row = 0
        with open(self.manifest_path, 'r', encoding='utf-8', errors='ignore') as f:
            for i, line in enumerate(f):
                if 'IlmnID' in line or 'AddressA_ID' in line or 'Address' in line:
                    header_row = i
                    break

        # Load manifest - try different column name patterns
        try:
            df = pd.read_csv(
                self.manifest_path,
                skiprows=header_row,
                low_memory=False
            )
            logger.info(f"  Manifest columns: {list(df.columns[:10])}")
        except Exception as e:
            logger.error(f"  Failed to load manifest: {e}")
            return

        # Flexible column name detection for addresses
        address_columns = []
        for col in df.columns:
            col_upper = col.upper()
            if 'ADDRESS' in col_upper and ('A_ID' in col_upper or 'B_ID' in col_upper or col_upper == 'ADDRESSA' or col_upper == 'ADDRESSB'):
                address_columns.append(col)
            elif col_upper in ['ADDRESSA_ID', 'ADDRESSB_ID', 'ADDRESS_A', 'ADDRESS_B']:
                address_columns.append(col)

        if not address_columns:
            # Try simpler patterns
            for col in df.columns:
                if 'Address' in col:
                    address_columns.append(col)

        logger.info(f"  Found address columns: {address_columns}")

        # Collect all addresses
        for col in address_columns:
            try:
                addrs = df[col].dropna()
                # Convert to int, handling potential float values
                addrs = addrs.astype(float).astype(int).tolist()
                self.manifest_addresses.update(addrs)
            except Exception as e:
                logger.warning(f"  Could not process column {col}: {e}")

        logger.info(f"  Loaded {len(self.manifest_addresses):,} unique manifest addresses")

    def load_control_definitions(self):
        """Load control definitions from manifest based on detected array type.

        NEW BEHAVIOR: Uses array_type_info.json to determine which manifest to use
        for control definitions. GSA arrays use GSA manifest controls, EPIC uses EPIC.

        Priority order:
        1. Load array type from array_type_info.json (created by run_analysis_with_diagnostics.py)
        2. Use array-type-specific manifest for control definitions
        3. Fall back to embedded control definitions
        4. Last resort: try custom manifest [Controls] section
        """
        manifest_name = self.manifest_path.name
        logger.info(f"Analysis manifest: {manifest_name}")

        # Load detected array type
        array_type_file = Path("/data/temp/array_type_info.json")
        detected_array_type = None
        control_addresses_key = None

        if array_type_file.exists():
            try:
                with open(array_type_file, 'r') as f:
                    array_type_info = json.load(f)
                detected_array_type = array_type_info.get('array_type')
                control_addresses_key = array_type_info.get('control_addresses_key')
                confidence = array_type_info.get('confidence', 0)
                logger.info(f"  Detected array type: {detected_array_type} (confidence: {confidence:.1%})")
                logger.info(f"  Control addresses key: {control_addresses_key}")
            except Exception as e:
                logger.warning(f"  Could not load array type info: {e}")

        # Select manifest paths based on array type
        if detected_array_type == ArrayTypeDetector.ARRAY_TYPE_GSA_24V3:
            # GSA array detected - use GSA manifest
            logger.info("  Using GSA manifest for control definitions (GSA array detected)")
            manifest_paths = [
                Path("/data/illumina_manifest/GSA-24v3-0_A1.csv"),
                Path("/data/illumina_manifest/GSA-24v3-0_A2.csv"),
                Path("/manifests/GSA-24v3-0_A1.csv"),
            ]
        elif detected_array_type in [ArrayTypeDetector.ARRAY_TYPE_EPIC_V1, ArrayTypeDetector.ARRAY_TYPE_EPIC_V2]:
            # EPIC array detected - use EPIC manifest
            logger.info(f"  Using EPIC manifest for control definitions ({detected_array_type} array detected)")
            manifest_paths = [
                Path("/data/illumina_manifest/infinium-methylationepic-v-1-0-b5-manifest-file.csv"),
                Path("/data/illumina_manifest/HumanMethylationEPIC_v1.0.csv"),
                Path("/data/illumina_manifest/EPIC-8v2-0_A1.csv"),
                Path("/manifests/HumanMethylationEPIC_v1.0.csv"),
            ]
        else:
            # Unknown array type - try GSA first, then EPIC
            logger.info("  Array type unknown - trying GSA manifest first, then EPIC")
            manifest_paths = [
                Path("/data/illumina_manifest/GSA-24v3-0_A1.csv"),
                Path("/data/illumina_manifest/infinium-methylationepic-v-1-0-b5-manifest-file.csv"),
                Path("/data/illumina_manifest/HumanMethylationEPIC_v1.0.csv"),
            ]

        # Try to load controls from appropriate manifest
        for manifest_path in manifest_paths:
            if manifest_path.exists():
                logger.info(f"  Trying manifest for controls: {manifest_path.name}")
                if self._load_controls_from_manifest(manifest_path):
                    logger.info(f"  SUCCESS: Loaded {len(self.control_definitions)} control definitions from {manifest_path.name}")
                    return

        # Fall back to embedded control definitions
        logger.info("  No manifest found, using embedded control definitions...")
        self._use_embedded_control_definitions(control_addresses_key)

        if self.control_definitions:
            logger.info(f"  SUCCESS: Using {len(self.control_definitions)} embedded control definitions")
            return

        # Last resort: try custom manifest
        logger.info(f"  Trying custom manifest as fallback: {manifest_name}")
        if self._load_controls_from_manifest(self.manifest_path):
            logger.info(f"  Loaded control definitions from custom manifest: {manifest_name}")
            return

        logger.warning("  WARNING: No control definitions found! Internal control analysis may be incomplete.")
        logger.info(f"  Found {len(self.control_definitions)} control definitions")

    def _load_controls_from_manifest(self, manifest_path: Path) -> bool:
        """Try to load [Controls] section from a manifest file.

        Args:
            manifest_path: Path to manifest CSV file

        Returns:
            True if controls were loaded successfully, False otherwise
        """
        try:
            with open(manifest_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()

            controls_start = -1
            for i, line in enumerate(lines):
                if '[Controls]' in line:
                    controls_start = i + 1
                    break

            if controls_start == -1:
                logger.info(f"    No [Controls] section in {manifest_path.name}")
                return False

            logger.info(f"    Found [Controls] section at line {controls_start}")

            control_count = 0
            for line in lines[controls_start:]:
                line = line.strip()
                if not line or line.startswith('['):
                    break

                parts = line.split(',')
                if len(parts) >= 4:
                    addr_str = parts[0].split(':')[0]
                    try:
                        # Handle addresses with leading zeros (e.g., "0027630314")
                        address = int(addr_str.lstrip('0') or '0')
                    except ValueError:
                        continue

                    control_def = {
                        'address': address,
                        'control_type': parts[1].strip(),
                        'color': parts[2].strip(),
                        'extended_type': parts[3].strip() if len(parts) > 3 else ''
                    }
                    self.control_definitions.append(control_def)
                    control_count += 1

            if control_count > 0:
                logger.info(f"    Loaded {control_count} control definitions")
                # Log control types found
                control_types = set(cd['control_type'] for cd in self.control_definitions)
                logger.info(f"    Control types: {', '.join(sorted(control_types))}")
                return True

            return False

        except Exception as e:
            logger.warning(f"    Error reading manifest {manifest_path.name}: {e}")
            return False

    def _use_embedded_control_definitions(self, control_addresses_key=None):
        """Use embedded control definitions when manifest has no [Controls] section.

        Args:
            control_addresses_key: Optional key to specify which controls to load
                                  ("epic_control_addresses", "gsa_control_addresses", or None for all)

        Loads array-type-specific control definitions from epic_control_definitions.json
        to support different array types (EPIC, GSA, NovoScreen).
        """
        # Try to load from JSON file first
        json_paths = [
            Path("/analysis/epic_control_definitions.json"),
            Path(__file__).parent / "epic_control_definitions.json",
        ]

        for json_path in json_paths:
            if json_path.exists():
                try:
                    with open(json_path, 'r') as f:
                        data = json.load(f)

                    self.control_definitions = []

                    # Load controls based on array type
                    if control_addresses_key == "gsa_control_addresses":
                        # Load only GSA controls
                        if 'gsa_control_addresses' in data:
                            self.control_definitions = data['gsa_control_addresses']
                            logger.info(f"  Loaded {len(self.control_definitions)} GSA control definitions (GSA array)")
                    elif control_addresses_key == "epic_control_addresses":
                        # Load only EPIC controls
                        if 'epic_control_addresses' in data:
                            self.control_definitions = data['epic_control_addresses']
                            logger.info(f"  Loaded {len(self.control_definitions)} EPIC control definitions (EPIC array)")
                    else:
                        # Load BOTH if array type unknown
                        logger.info("  Loading BOTH EPIC and GSA controls (array type unknown)")
                        if 'epic_control_addresses' in data:
                            self.control_definitions.extend(data['epic_control_addresses'])
                            logger.info(f"  Loaded {len(data['epic_control_addresses'])} EPIC control definitions")
                        if 'gsa_control_addresses' in data:
                            self.control_definitions.extend(data['gsa_control_addresses'])
                            logger.info(f"  Loaded {len(data['gsa_control_addresses'])} GSA control definitions")

                    if self.control_definitions:
                        logger.info(f"  Total: {len(self.control_definitions)} control definitions from {json_path.name}")

                        # Also load thresholds if available
                        if 'control_types' in data:
                            self._load_thresholds_from_json(data['control_types'])
                        return

                except Exception as e:
                    logger.warning(f"  Error loading {json_path}: {e}")

        # Fallback to hardcoded definitions
        self.control_definitions = self.EPIC_CONTROL_DEFINITIONS.copy()
        logger.info(f"  Loaded {len(self.control_definitions)} hardcoded EPIC control definitions")

    def _load_thresholds_from_json(self, control_types: dict):
        """Load QC thresholds from JSON control_types section."""
        for ctrl_type, info in control_types.items():
            if 'thresholds' in info:
                thresholds = info['thresholds']
                # Update INTENSITY_THRESHOLDS with values from JSON
                if isinstance(thresholds, dict):
                    for sub_type, values in thresholds.items():
                        if isinstance(values, dict):
                            key = f"{ctrl_type}_{sub_type}".replace(' ', '_')
                            self.INTENSITY_THRESHOLDS[key] = values
        logger.info(f"  Updated QC thresholds from JSON")

    def extract_hidden_probes(self):
        """Extract probes that are in IDAT but not in manifest (hidden controls)."""
        try:
            from mepylome import IdatParser
        except ImportError:
            logger.error("mepylome not available - cannot extract IDAT data")
            return

        # Find IDAT files
        grn_files = list(self.idat_dir.glob('*_Grn.idat'))
        red_files = list(self.idat_dir.glob('*_Red.idat'))

        if not grn_files:
            logger.error(f"No IDAT files found in {self.idat_dir}")
            return

        logger.info(f"  Found {len(grn_files)} sample pairs")

        # Aggregate data across all samples
        all_sample_data = {}
        sample_names = []

        for grn_path in grn_files:
            red_path = Path(str(grn_path).replace('_Grn.idat', '_Red.idat'))
            if not red_path.exists():
                continue

            sample_name = grn_path.stem.replace('_Grn', '')
            sample_names.append(sample_name)

            try:
                # Load IDAT data
                grn_idat = IdatParser(str(grn_path))
                red_idat = IdatParser(str(red_path))

                # Get all IDAT addresses (use first sample to identify hidden addresses)
                if not self.hidden_addresses:
                    idat_addresses = set(grn_idat.illumina_ids)
                    self.hidden_addresses = idat_addresses - self.manifest_addresses
                    logger.info(f"  Total IDAT addresses: {len(idat_addresses):,}")
                    logger.info(f"  Manifest addresses: {len(self.manifest_addresses):,}")
                    logger.info(f"  >>> HIDDEN ADDRESSES: {len(self.hidden_addresses):,} <<<")

                # Store intensity data for hidden probes
                grn_addr_to_idx = {addr: idx for idx, addr in enumerate(grn_idat.illumina_ids)}
                red_addr_to_idx = {addr: idx for idx, addr in enumerate(red_idat.illumina_ids)}

                for addr in self.hidden_addresses:
                    grn_idx = grn_addr_to_idx.get(addr)
                    red_idx = red_addr_to_idx.get(addr)

                    grn_intensity = grn_idat.probe_means[grn_idx] if grn_idx is not None else 0
                    red_intensity = red_idat.probe_means[red_idx] if red_idx is not None else 0

                    if addr not in all_sample_data:
                        all_sample_data[addr] = {
                            'address': int(addr),
                            'grn_intensities': [],
                            'red_intensities': [],
                            'samples': []
                        }

                    all_sample_data[addr]['grn_intensities'].append(float(grn_intensity))
                    all_sample_data[addr]['red_intensities'].append(float(red_intensity))
                    all_sample_data[addr]['samples'].append(sample_name)

            except Exception as e:
                logger.warning(f"  Error processing {sample_name}: {e}")
                continue

        logger.info(f"  Processed {len(sample_names)} samples")

        # Calculate aggregate statistics for each hidden probe
        hidden_data = []
        for addr, data in all_sample_data.items():
            grn_mean = np.mean(data['grn_intensities']) if data['grn_intensities'] else 0
            red_mean = np.mean(data['red_intensities']) if data['red_intensities'] else 0
            grn_std = np.std(data['grn_intensities']) if len(data['grn_intensities']) > 1 else 0
            red_std = np.std(data['red_intensities']) if len(data['red_intensities']) > 1 else 0

            hidden_data.append({
                'address': int(addr),
                'grn_intensity': float(grn_mean),
                'red_intensity': float(red_mean),
                'grn_std': float(grn_std),
                'red_std': float(red_std),
                'total_intensity': float(grn_mean + red_mean),
                'sample_count': len(data['samples'])
            })

        self.control_results['hidden_probes'] = hidden_data
        self.control_results['hidden_count'] = len(self.hidden_addresses)
        self.control_results['sample_count'] = len(sample_names)
        self.control_results['samples'] = sample_names

        # Analyze intensity distribution
        if hidden_data:
            intensities = [d['total_intensity'] for d in hidden_data]
            self.control_results['intensity_stats'] = {
                'mean': float(np.mean(intensities)),
                'std': float(np.std(intensities)),
                'min': float(np.min(intensities)),
                'max': float(np.max(intensities)),
                'median': float(np.median(intensities))
            }

            logger.info(f"  Intensity statistics (aggregated across {len(sample_names)} samples):")
            logger.info(f"    Mean: {np.mean(intensities):.1f}")
            logger.info(f"    Std:  {np.std(intensities):.1f}")
            logger.info(f"    Min:  {np.min(intensities):.1f}")
            logger.info(f"    Max:  {np.max(intensities):.1f}")
        else:
            logger.warning("  No hidden probe data extracted")

    def analyze_control_intensities(self):
        """Analyze intensities of ALL hidden probes - both matched and unmatched.

        This method now analyzes ALL 5751+ hidden probes, not just the ~23 that
        match known control definitions. Unmatched probes are classified by
        intensity patterns to identify their likely function.
        """
        hidden_probes = self.control_results.get('hidden_probes', [])

        if not hidden_probes:
            logger.warning("  No hidden probes found - cannot analyze control intensities")
            return

        logger.info(f"  Analyzing ALL {len(hidden_probes)} hidden probes...")

        # Build lookup from address to control definition
        addr_to_control = {}
        for ctrl_def in self.control_definitions:
            addr_to_control[ctrl_def['address']] = ctrl_def

        logger.info(f"  Control definitions loaded: {len(addr_to_control)}")

        # Intensity thresholds for classification
        HIGH_THRESHOLD = 10000
        MEDIUM_THRESHOLD = 3000
        LOW_THRESHOLD = 500
        VERY_LOW_THRESHOLD = 100

        control_analysis = {}
        qc_issues = []

        # Track matched vs unmatched
        matched_controls = []
        unmatched_probes = []

        # Group by control type (for matched controls)
        controls_by_type = {}

        # NEW: Classification categories for ALL probes (matched + unmatched)
        intensity_categories = {
            'HIGH_GREEN': [],      # Strong green signal (likely Green channel controls)
            'HIGH_RED': [],        # Strong red signal (likely Red channel controls)
            'HIGH_BALANCED': [],   # Strong both channels (good signal probes)
            'MEDIUM_GREEN': [],    # Medium green signal
            'MEDIUM_RED': [],      # Medium red signal
            'MEDIUM_BALANCED': [], # Medium both channels
            'LOW_SIGNAL': [],      # Low but detectable signal
            'NEGATIVE': [],        # Very low signal (background/negative controls)
            'OUTLIER_HIGH': [],    # Extremely high signal (potential saturation)
            'OUTLIER_LOW': [],     # Near-zero signal (potential failed probes)
        }

        green_intensities = []
        red_intensities = []

        for probe in hidden_probes:
            addr = probe.get('address', 0)
            grn = probe.get('grn_intensity', 0)
            red = probe.get('red_intensity', 0)
            total = probe.get('total_intensity', grn + red)

            green_intensities.append(grn)
            red_intensities.append(red)

            max_intensity = max(grn, red)

            # Classify by intensity pattern
            category = self._classify_probe_by_intensity(grn, red, total)
            intensity_categories[category].append({
                'address': addr,
                'grn': float(grn),
                'red': float(red),
                'total': float(total),
                'ratio': float(grn / red) if red > 0 else float('inf') if grn > 0 else 0
            })

            # Try to match against control definitions
            ctrl_def = addr_to_control.get(addr)

            if ctrl_def:
                # MATCHED: Use control definition
                matched_controls.append(probe)
                control_type = ctrl_def['control_type']
                extended_type = ctrl_def['extended_type']
                color = ctrl_def['color']

                # Group by control type for summary
                if control_type not in controls_by_type:
                    controls_by_type[control_type] = []
                controls_by_type[control_type].append({
                    'address': addr,
                    'extended_type': extended_type,
                    'grn': grn,
                    'red': red,
                    'max': max_intensity,
                    'category': category
                })

                # Check QC status based on control type
                qc_result = self._check_control_qc(control_type, extended_type, max_intensity)

                key = f"{control_type}_{extended_type}".replace(' ', '_').replace('(', '').replace(')', '')
                control_analysis[key] = {
                    'address': addr,
                    'control_type': control_type,
                    'extended_type': extended_type,
                    'color': color,
                    'green_intensity': float(grn),
                    'red_intensity': float(red),
                    'max_intensity': float(max_intensity),
                    'intensity_category': category,
                    'qc_status': qc_result['status'],
                    'qc_message': qc_result['message']
                }

                if qc_result['status'] != 'PASS':
                    qc_issues.append({
                        'control': f"{control_type} - {extended_type}",
                        'status': qc_result['status'],
                        'message': qc_result['message'],
                        'intensity': max_intensity
                    })
            else:
                # UNMATCHED: Store with classification
                unmatched_probes.append({
                    **probe,
                    'intensity_category': category
                })

        logger.info(f"  Matched controls: {len(matched_controls)}")
        logger.info(f"  Unmatched hidden probes: {len(unmatched_probes)}")

        # Log intensity category distribution
        logger.info(f"\n  === INTENSITY CLASSIFICATION (ALL {len(hidden_probes)} hidden probes) ===")
        for cat, probes in sorted(intensity_categories.items()):
            if probes:
                mean_grn = np.mean([p['grn'] for p in probes])
                mean_red = np.mean([p['red'] for p in probes])
                logger.info(f"    {cat}: {len(probes):,} probes (mean G:{mean_grn:.0f}, R:{mean_red:.0f})")

        # Log controls by type
        for ctrl_type, probes in sorted(controls_by_type.items()):
            intensities = [p['max'] for p in probes]
            logger.info(f"    {ctrl_type}: {len(probes)} probes, mean intensity: {np.mean(intensities):.0f}")

        # Store controls_by_type summary in results
        self.control_results['controls_by_type'] = {
            ctrl_type: {
                'count': len(probes),
                'mean_intensity': float(np.mean([p['max'] for p in probes])),
                'probes': probes
            }
            for ctrl_type, probes in controls_by_type.items()
        }

        # NEW: Store intensity category analysis (ALL hidden probes classified)
        self.control_results['intensity_categories'] = {
            cat: {
                'count': len(probes),
                'mean_green': float(np.mean([p['grn'] for p in probes])) if probes else 0,
                'mean_red': float(np.mean([p['red'] for p in probes])) if probes else 0,
                'mean_total': float(np.mean([p['total'] for p in probes])) if probes else 0,
                'std_green': float(np.std([p['grn'] for p in probes])) if len(probes) > 1 else 0,
                'std_red': float(np.std([p['red'] for p in probes])) if len(probes) > 1 else 0,
                'probes': probes[:100] if len(probes) > 100 else probes  # Limit to first 100 for JSON size
            }
            for cat, probes in intensity_categories.items()
        }

        # Store ALL unmatched probes for detailed analysis
        self.control_results['all_unmatched_probes'] = unmatched_probes

        # Calculate channel statistics
        grn_mean = np.mean(green_intensities) if green_intensities else 0
        red_mean = np.mean(red_intensities) if red_intensities else 0
        grn_std = np.std(green_intensities) if green_intensities else 0
        red_std = np.std(red_intensities) if red_intensities else 0

        # Check channel balance (ideally ratio should be close to 1)
        channel_ratio = grn_mean / red_mean if red_mean > 0 else 0
        channel_balanced = 0.5 <= channel_ratio <= 2.0

        if not channel_balanced:
            qc_issues.append({
                'control': 'CHANNEL_BALANCE',
                'status': 'WARNING',
                'message': f'Channel imbalance: Green/Red ratio = {channel_ratio:.2f}',
                'intensity': channel_ratio
            })

        # Create synthetic control entries for dashboard display
        control_analysis['GREEN_CHANNEL'] = {
            'address': 0,
            'control_type': 'Channel Statistics',
            'extended_type': 'Green Channel',
            'intensity': float(grn_mean),
            'std': float(grn_std),
            'qc_status': 'PASS' if grn_mean > 1000 else 'WARNING',
            'qc_message': f'Mean: {grn_mean:.0f}, Std: {grn_std:.0f}'
        }

        control_analysis['RED_CHANNEL'] = {
            'address': 0,
            'control_type': 'Channel Statistics',
            'extended_type': 'Red Channel',
            'intensity': float(red_mean),
            'std': float(red_std),
            'qc_status': 'PASS' if red_mean > 1000 else 'WARNING',
            'qc_message': f'Mean: {red_mean:.0f}, Std: {red_std:.0f}'
        }

        control_analysis['CHANNEL_BALANCE'] = {
            'address': 0,
            'control_type': 'Channel Balance',
            'extended_type': 'Green/Red Ratio',
            'intensity': float(channel_ratio),
            'qc_status': 'PASS' if channel_balanced else 'WARNING',
            'qc_message': f'Ratio: {channel_ratio:.2f} (ideal: 0.5-2.0)'
        }

        control_analysis['MATCHED_CONTROLS'] = {
            'address': 0,
            'control_type': 'Control Matching',
            'extended_type': 'Matched Control Probes',
            'count': len(matched_controls),
            'qc_status': 'PASS' if len(matched_controls) > 0 else 'WARNING',
            'qc_message': f'{len(matched_controls)} probes matched to control definitions'
        }

        control_analysis['UNMATCHED_PROBES'] = {
            'address': 0,
            'control_type': 'Control Matching',
            'extended_type': 'Unmatched Hidden Probes',
            'count': len(unmatched_probes),
            'qc_status': 'PASS',
            'qc_message': f'{len(unmatched_probes)} hidden probes analyzed by intensity pattern'
        }

        # NEW: Add intensity category entries to control_analysis for dashboard
        for cat, probes in intensity_categories.items():
            if probes:
                cat_key = f"INTENSITY_{cat}"
                control_analysis[cat_key] = {
                    'address': 0,
                    'control_type': 'Intensity Classification',
                    'extended_type': cat.replace('_', ' ').title(),
                    'count': len(probes),
                    'mean_green': float(np.mean([p['grn'] for p in probes])),
                    'mean_red': float(np.mean([p['red'] for p in probes])),
                    'qc_status': 'PASS',
                    'qc_message': f'{len(probes):,} probes in this category'
                }

        self.control_results['control_analysis'] = control_analysis
        self.control_results['qc_issues'] = qc_issues
        self.control_results['qc_summary'] = {
            'total_hidden_probes': len(hidden_probes),
            'matched_controls': len(matched_controls),
            'unmatched_probes': len(unmatched_probes),
            'control_types_found': len(controls_by_type),
            'intensity_categories_found': len([c for c in intensity_categories.values() if c]),
            'green_channel_mean': float(grn_mean),
            'red_channel_mean': float(red_mean),
            'channel_ratio': float(channel_ratio),
            'channel_balanced': channel_balanced,
            'passed': len([c for c in control_analysis.values() if c.get('qc_status') == 'PASS']),
            'warnings': len([c for c in control_analysis.values() if c.get('qc_status') == 'WARNING']),
            'failed': len([c for c in control_analysis.values() if c.get('qc_status') == 'FAIL'])
        }

        logger.info(f"\n  === ANALYSIS COMPLETE ===")
        logger.info(f"  Total hidden probes analyzed: {len(hidden_probes):,}")
        logger.info(f"  Matched to known controls: {len(matched_controls)}")
        logger.info(f"  Classified by intensity: {len(unmatched_probes):,}")
        logger.info(f"  Control types found: {len(controls_by_type)}")
        logger.info(f"  Intensity categories: {len([c for c in intensity_categories.values() if c])}")
        logger.info(f"  QC Summary: PASS={self.control_results['qc_summary']['passed']}, "
                   f"WARNING={self.control_results['qc_summary']['warnings']}, "
                   f"FAIL={self.control_results['qc_summary']['failed']}")

    def _classify_probe_by_intensity(self, grn: float, red: float, total: float) -> str:
        """Classify a probe based on its intensity pattern.

        This method categorizes ALL hidden probes (not just matched controls) by
        their intensity characteristics to identify their likely function.

        Categories:
        - HIGH_GREEN: Strong green signal, likely Green channel controls (C/G extension, Biotin)
        - HIGH_RED: Strong red signal, likely Red channel controls (A/T extension, DNP)
        - HIGH_BALANCED: Strong both channels (good signal, dual-channel probes)
        - MEDIUM_GREEN/RED/BALANCED: Medium intensity signals
        - LOW_SIGNAL: Low but detectable (hybridization low, some controls)
        - NEGATIVE: Very low/background signal (negative controls)
        - OUTLIER_HIGH: Extremely high (potential saturation)
        - OUTLIER_LOW: Near-zero (failed probes)
        """
        # Thresholds
        VERY_HIGH = 20000
        HIGH = 10000
        MEDIUM = 3000
        LOW = 500
        VERY_LOW = 100

        # Check for outliers first
        if total > VERY_HIGH * 2:
            return 'OUTLIER_HIGH'
        if total < VERY_LOW / 2:
            return 'OUTLIER_LOW'

        # Calculate ratio for channel dominance
        if red > 0:
            ratio = grn / red
        else:
            ratio = float('inf') if grn > 0 else 1.0

        # Classify by intensity level and channel balance
        if total >= HIGH:
            if ratio > 2.0:
                return 'HIGH_GREEN'
            elif ratio < 0.5:
                return 'HIGH_RED'
            else:
                return 'HIGH_BALANCED'
        elif total >= MEDIUM:
            if ratio > 2.0:
                return 'MEDIUM_GREEN'
            elif ratio < 0.5:
                return 'MEDIUM_RED'
            else:
                return 'MEDIUM_BALANCED'
        elif total >= LOW:
            return 'LOW_SIGNAL'
        else:
            return 'NEGATIVE'

    def _check_control_qc(self, ctrl_type: str, ext_type: str, intensity: float) -> Dict:
        """Check if control probe intensity is within expected range."""
        status = 'PASS'
        message = 'Normal'

        # Define expected ranges based on control type
        if 'Staining' in ctrl_type:
            if 'High' in ext_type:
                if intensity < 5000:
                    status = 'FAIL'
                    message = f'Staining (High) too low: {intensity:.0f} < 5000'
                elif intensity < 8000:
                    status = 'WARNING'
                    message = f'Staining (High) borderline: {intensity:.0f}'
            elif 'Bgnd' in ext_type:
                if intensity > 2000:
                    status = 'WARNING'
                    message = f'Staining (Bgnd) elevated: {intensity:.0f} > 2000'

        elif 'Extension' in ctrl_type:
            if intensity < 3000:
                status = 'FAIL'
                message = f'Extension too low: {intensity:.0f} < 3000'
            elif intensity < 5000:
                status = 'WARNING'
                message = f'Extension borderline: {intensity:.0f}'

        elif 'Hybridization' in ctrl_type:
            if 'High' in ext_type:
                if intensity < 8000:
                    status = 'WARNING'
                    message = f'Hybridization (High) low: {intensity:.0f}'
            elif 'Medium' in ext_type:
                if intensity < 3000:
                    status = 'WARNING'
                    message = f'Hybridization (Medium) low: {intensity:.0f}'
            elif 'Low' in ext_type:
                if intensity < 500:
                    status = 'WARNING'
                    message = f'Hybridization (Low) very low: {intensity:.0f}'

        elif 'Non-Specific' in ctrl_type or 'NSB' in ctrl_type:
            if intensity > 1000:
                status = 'WARNING'
                message = f'NSB elevated: {intensity:.0f} > 1000'
            elif intensity > 2000:
                status = 'FAIL'
                message = f'NSB too high: {intensity:.0f} > 2000'

        elif 'Non-Polymorphic' in ctrl_type:
            if intensity < 3000:
                status = 'WARNING'
                message = f'Non-Polymorphic low: {intensity:.0f}'

        elif 'Target' in ctrl_type:
            if intensity < 500:
                status = 'WARNING'
                message = f'Target Removal low: {intensity:.0f}'

        elif 'Restoration' in ctrl_type:
            if intensity < 1000:
                status = 'WARNING'
                message = f'Restoration low: {intensity:.0f}'

        elif 'Stringency' in ctrl_type:
            # PM should be higher than MM
            pass  # Needs comparison between PM and MM

        return {'status': status, 'message': message}

    def _clean_for_json(self, obj):
        """Recursively convert numpy types to Python native types for JSON serialization."""
        if isinstance(obj, dict):
            return {k: self._clean_for_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._clean_for_json(item) for item in obj]
        elif isinstance(obj, (np.integer, np.int64, np.int32)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64, np.float32)):
            if np.isnan(obj) or np.isinf(obj):
                return None  # JSON doesn't support NaN/Inf
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, (np.bool_, bool)):
            return bool(obj)
        return obj

    def generate_reports(self):
        """Generate comprehensive control probe QC reports."""
        # JSON report - use NumpyEncoder to handle numpy types
        json_path = self.output_dir / 'internal_control_analysis.json'
        try:
            with open(json_path, 'w') as f:
                json.dump(self.control_results, f, indent=2, cls=NumpyEncoder)
            logger.info(f"  JSON report: {json_path}")
        except Exception as e:
            logger.error(f"  Failed to write JSON report: {e}")
            # Try fallback: convert all numpy types manually
            import copy
            clean_results = self._clean_for_json(copy.deepcopy(self.control_results))
            with open(json_path, 'w') as f:
                json.dump(clean_results, f, indent=2)
            logger.info(f"  JSON report (fallback): {json_path}")

        # Text report
        txt_path = self.output_dir / 'internal_control_analysis.txt'
        self._write_text_report(txt_path)
        logger.info(f"  Text report: {txt_path}")

        # CSV summary
        if 'control_analysis' in self.control_results:
            csv_path = self.output_dir / 'control_probe_intensities.csv'
            df = pd.DataFrame(self.control_results['control_analysis']).T
            df.to_csv(csv_path)
            logger.info(f"  CSV report: {csv_path}")

    def _write_text_report(self, path: Path):
        """Write human-readable text report."""
        with open(path, 'w') as f:
            f.write("="*70 + "\n")
            f.write("ILLUMINA INTERNAL CONTROL PROBE ANALYSIS\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("="*70 + "\n\n")

            # Summary
            f.write("SUMMARY\n")
            f.write("-"*40 + "\n")
            f.write(f"Hidden control probes found: {self.control_results.get('hidden_count', 0):,}\n")
            f.write(f"Defined control probes: {len(self.control_definitions)}\n")

            if 'qc_summary' in self.control_results:
                qc = self.control_results['qc_summary']
                f.write(f"\nQC Results:\n")
                f.write(f"  PASS:    {qc['passed']}\n")
                f.write(f"  WARNING: {qc['warnings']}\n")
                f.write(f"  FAIL:    {qc['failed']}\n")

            # Intensity statistics
            if 'intensity_stats' in self.control_results:
                stats = self.control_results['intensity_stats']
                f.write(f"\nHidden Probe Intensity Statistics:\n")
                f.write(f"  Mean:   {stats['mean']:.1f}\n")
                f.write(f"  Std:    {stats['std']:.1f}\n")
                f.write(f"  Min:    {stats['min']:.1f}\n")
                f.write(f"  Max:    {stats['max']:.1f}\n")
                f.write(f"  Median: {stats['median']:.1f}\n")

            # Control probe details
            if 'control_analysis' in self.control_results:
                f.write("\n" + "="*70 + "\n")
                f.write("CONTROL PROBE DETAILS\n")
                f.write("="*70 + "\n\n")

                for key, ctrl in sorted(self.control_results['control_analysis'].items()):
                    status_marker = "[OK]" if ctrl.get('qc_status') == 'PASS' else \
                                   "[!]" if ctrl.get('qc_status') == 'WARNING' else "[X]"
                    f.write(f"{status_marker} {key}\n")
                    f.write(f"    Type: {ctrl.get('control_type', 'Unknown')}\n")
                    f.write(f"    Extended: {ctrl.get('extended_type', '')}\n")
                    # Handle different intensity keys
                    intensity = ctrl.get('intensity', ctrl.get('max_intensity', ctrl.get('green_intensity', 0)))
                    if 'green_intensity' in ctrl:
                        f.write(f"    Green: {ctrl.get('green_intensity', 0):.1f}\n")
                        f.write(f"    Red: {ctrl.get('red_intensity', 0):.1f}\n")
                    elif 'count' in ctrl:
                        f.write(f"    Count: {ctrl.get('count', 0)}\n")
                    else:
                        f.write(f"    Intensity: {intensity:.1f}\n")
                    if ctrl.get('qc_status') != 'PASS':
                        f.write(f"    QC: {ctrl.get('qc_message', '')}\n")
                    f.write("\n")

            # QC Issues
            if 'qc_issues' in self.control_results and self.control_results['qc_issues']:
                f.write("\n" + "="*70 + "\n")
                f.write("QC ISSUES DETECTED\n")
                f.write("="*70 + "\n\n")

                for issue in self.control_results['qc_issues']:
                    f.write(f"[{issue['status']}] {issue['control']}\n")
                    f.write(f"  {issue['message']}\n")
                    f.write(f"  Intensity: {issue['intensity']:.1f}\n\n")


def main():
    """Main entry point for internal control extraction."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Extract and analyze Illumina internal control probes from IDAT files'
    )
    parser.add_argument('--idat-dir', default='/data/idats',
                       help='Directory containing IDAT files')
    parser.add_argument('--manifest', default='/data/manifest/NovoScreen01_20032937X376089_A2.csv',
                       help='Path to manifest CSV file')
    parser.add_argument('--output-dir', default='/data/output/internal_controls',
                       help='Output directory for results')

    args = parser.parse_args()

    extractor = InternalControlExtractor(
        idat_dir=args.idat_dir,
        manifest_path=args.manifest,
        output_dir=args.output_dir
    )

    results = extractor.run()

    # Print summary
    print("\n" + "="*70)
    print("INTERNAL CONTROL EXTRACTION COMPLETE")
    print("="*70)
    print(f"Hidden control probes: {results.get('hidden_count', 0):,}")
    if 'qc_summary' in results:
        qc = results['qc_summary']
        print(f"QC Results: {qc['passed']} PASS, {qc['warnings']} WARNING, {qc['failed']} FAIL")


if __name__ == '__main__':
    main()
