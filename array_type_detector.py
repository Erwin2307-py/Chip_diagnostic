#!/usr/bin/env python3
"""
Array Type Detector - Automatic detection of Illumina array type
Supports: EPIC v1, EPIC v2, GSA-24v3, 450K, NovoScreen
"""
import logging
from pathlib import Path
from typing import Optional, Dict, Tuple
import json

logger = logging.getLogger(__name__)


class ArrayTypeDetector:
    """
    Detects Illumina array type from manifest, IDAT files, or control probes.

    Detection Methods:
    1. Manifest filename pattern matching
    2. Manifest header/metadata
    3. Probe count in manifest
    4. Control probe addresses in IDAT
    """

    # Array type constants
    ARRAY_TYPE_EPIC_V1 = "EPIC_v1"
    ARRAY_TYPE_EPIC_V2 = "EPIC_v2"
    ARRAY_TYPE_GSA_24V3 = "GSA_24v3"
    ARRAY_TYPE_450K = "450K"
    ARRAY_TYPE_NOVOSCREEN = "NovoScreen"
    ARRAY_TYPE_UNKNOWN = "Unknown"

    # Expected probe counts (approximate ranges)
    PROBE_COUNTS = {
        ARRAY_TYPE_EPIC_V1: (850000, 870000),      # ~866k probes
        ARRAY_TYPE_EPIC_V2: (920000, 950000),      # ~937k probes
        ARRAY_TYPE_GSA_24V3: (650000, 660000),     # ~654k probes
        ARRAY_TYPE_450K: (480000, 490000),         # ~485k probes
        ARRAY_TYPE_NOVOSCREEN: (650000, 660000),   # ~654k probes (same as GSA)
    }

    # Manifest filename patterns
    MANIFEST_PATTERNS = {
        ARRAY_TYPE_EPIC_V1: [
            "epic-8v1", "epic_v1", "humanmethylationepic_v-1-0",
            "infinium-methylationepic-v-1-0"
        ],
        ARRAY_TYPE_EPIC_V2: [
            "epic-8v2", "epic_v2", "humanmethylationepic_v-2-0",
            "infinium-methylationepic-v-2-0"
        ],
        ARRAY_TYPE_GSA_24V3: [
            "gsa-24v3", "gsa_24v3", "gsa-24", "globalscreeningarray",
            "global-screening-array"
        ],
        ARRAY_TYPE_450K: [
            "450k", "humanmethylation450", "infinium-humanmethylation450"
        ],
        ARRAY_TYPE_NOVOSCREEN: [
            "novoscreen", "novo_screen", "novoscreen01"
        ]
    }

    # Control probe signatures (unique addresses per array type)
    CONTROL_SIGNATURES = {
        ARRAY_TYPE_GSA_24V3: [
            27630314, 43603326, 41666334, 34648333,  # Staining controls
            17616306, 14607337, 12613307, 11603365   # Extension controls
        ],
        ARRAY_TYPE_EPIC_V1: [
            74738355, 51734365, 37730379, 34703347,  # Example EPIC controls
            10708332, 11708364, 12713376, 13723402
        ]
    }

    def __init__(self):
        self.detected_type = self.ARRAY_TYPE_UNKNOWN
        self.confidence = 0.0
        self.detection_method = None
        self.metadata = {}

    def detect_from_manifest(self, manifest_path: Path) -> Tuple[str, float, Dict]:
        """
        Detect array type from manifest file.

        Returns:
            Tuple of (array_type, confidence, metadata)
            confidence: 0.0 to 1.0
        """
        if not manifest_path.exists():
            logger.warning(f"Manifest not found: {manifest_path}")
            return self.ARRAY_TYPE_UNKNOWN, 0.0, {}

        logger.info(f"Detecting array type from manifest: {manifest_path.name}")

        # Method 1: Filename pattern matching
        manifest_name_lower = manifest_path.name.lower()
        for array_type, patterns in self.MANIFEST_PATTERNS.items():
            for pattern in patterns:
                if pattern in manifest_name_lower:
                    logger.info(f"  ✓ Detected {array_type} from filename pattern '{pattern}'")
                    self.detected_type = array_type
                    self.confidence = 0.95
                    self.detection_method = "filename_pattern"
                    self.metadata = {
                        "manifest_name": manifest_path.name,
                        "pattern_matched": pattern
                    }
                    return array_type, 0.95, self.metadata

        # Method 2: Read manifest header for metadata
        try:
            array_type, confidence, metadata = self._detect_from_manifest_header(manifest_path)
            if confidence > 0.5:
                self.detected_type = array_type
                self.confidence = confidence
                self.detection_method = "manifest_header"
                self.metadata = metadata
                return array_type, confidence, metadata
        except Exception as e:
            logger.warning(f"  Could not read manifest header: {e}")

        # Method 3: Count probes in manifest
        try:
            array_type, confidence, metadata = self._detect_from_probe_count(manifest_path)
            if confidence > 0.3:
                self.detected_type = array_type
                self.confidence = confidence
                self.detection_method = "probe_count"
                self.metadata = metadata
                return array_type, confidence, metadata
        except Exception as e:
            logger.warning(f"  Could not count probes: {e}")

        logger.warning(f"  Could not detect array type from manifest")
        return self.ARRAY_TYPE_UNKNOWN, 0.0, {}

    def _detect_from_manifest_header(self, manifest_path: Path) -> Tuple[str, float, Dict]:
        """Read manifest header to detect array type."""
        with open(manifest_path, 'r', encoding='utf-8', errors='ignore') as f:
            # Read first 50 lines for header
            header_lines = []
            for i in range(50):
                try:
                    line = f.readline()
                    if not line:
                        break
                    header_lines.append(line.strip())
                except:
                    break

        header_text = '\n'.join(header_lines).lower()

        # Check for array type indicators in header
        if 'gsa-24v3' in header_text or 'global screening array' in header_text:
            logger.info(f"  ✓ Detected GSA-24v3 from header")
            return self.ARRAY_TYPE_GSA_24V3, 0.90, {"source": "manifest_header"}

        if 'epic-8v2' in header_text or 'epic v2' in header_text:
            logger.info(f"  ✓ Detected EPIC v2 from header")
            return self.ARRAY_TYPE_EPIC_V2, 0.90, {"source": "manifest_header"}

        if 'epic-8v1' in header_text or 'methylationepic' in header_text:
            logger.info(f"  ✓ Detected EPIC v1 from header")
            return self.ARRAY_TYPE_EPIC_V1, 0.90, {"source": "manifest_header"}

        if '450k' in header_text or 'humanmethylation450' in header_text:
            logger.info(f"  ✓ Detected 450K from header")
            return self.ARRAY_TYPE_450K, 0.90, {"source": "manifest_header"}

        return self.ARRAY_TYPE_UNKNOWN, 0.0, {}

    def _detect_from_probe_count(self, manifest_path: Path) -> Tuple[str, float, Dict]:
        """Count probes in manifest to estimate array type."""
        logger.info(f"  Counting probes in manifest...")

        probe_count = 0
        in_data_section = False

        with open(manifest_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()

                # Detect data section start
                if line.startswith('[Assay]') or line.startswith('IlmnID,Name'):
                    in_data_section = True
                    continue

                # Detect section end
                if line.startswith('[') and in_data_section:
                    break

                # Count data lines
                if in_data_section and line and not line.startswith('IlmnID'):
                    probe_count += 1

        logger.info(f"  Found {probe_count:,} probes in manifest")

        # Match against expected counts
        for array_type, (min_count, max_count) in self.PROBE_COUNTS.items():
            if min_count <= probe_count <= max_count:
                confidence = 0.70  # Lower confidence than filename/header
                logger.info(f"  ✓ Probe count matches {array_type} ({min_count:,}-{max_count:,})")
                return array_type, confidence, {
                    "probe_count": probe_count,
                    "expected_range": (min_count, max_count)
                }

        logger.warning(f"  Probe count {probe_count:,} does not match any known array type")
        return self.ARRAY_TYPE_UNKNOWN, 0.0, {"probe_count": probe_count}

    def detect_from_idat(self, idat_dir: Path) -> Tuple[str, float, Dict]:
        """
        Detect array type from IDAT file control probes.

        This method reads actual IDAT files and checks which control probe
        addresses are present to determine the array type.
        """
        logger.info(f"Detecting array type from IDAT files in {idat_dir}")

        try:
            from mepylome import IdatParser
        except ImportError:
            logger.warning("  mepylome not available - cannot detect from IDAT")
            return self.ARRAY_TYPE_UNKNOWN, 0.0, {}

        # Find first IDAT file
        grn_files = list(idat_dir.glob('*_Grn.idat'))
        if not grn_files:
            logger.warning(f"  No IDAT files found in {idat_dir}")
            return self.ARRAY_TYPE_UNKNOWN, 0.0, {}

        try:
            # Parse first IDAT file to get probe addresses
            idat_file = grn_files[0]
            idat = IdatParser(str(idat_file))
            probe_addresses = set(idat.illumina_ids)

            logger.info(f"  Found {len(probe_addresses):,} probes in IDAT")

            # Check control probe signatures
            best_match_type = self.ARRAY_TYPE_UNKNOWN
            best_match_score = 0

            for array_type, signature_addresses in self.CONTROL_SIGNATURES.items():
                matches = sum(1 for addr in signature_addresses if addr in probe_addresses)
                match_score = matches / len(signature_addresses)

                if match_score > best_match_score:
                    best_match_score = match_score
                    best_match_type = array_type

                if matches > 0:
                    logger.info(f"  {array_type}: {matches}/{len(signature_addresses)} signature controls found")

            if best_match_score >= 0.75:  # At least 75% signature match
                confidence = min(0.85, best_match_score)
                logger.info(f"  ✓ Detected {best_match_type} with {best_match_score:.1%} signature match")
                self.detected_type = best_match_type
                self.confidence = confidence
                self.detection_method = "idat_signature"
                self.metadata = {
                    "idat_file": idat_file.name,
                    "total_probes": len(probe_addresses),
                    "signature_match_score": best_match_score
                }
                return best_match_type, confidence, self.metadata

            # Fallback: use total probe count
            for array_type, (min_count, max_count) in self.PROBE_COUNTS.items():
                if min_count <= len(probe_addresses) <= max_count:
                    confidence = 0.60
                    logger.info(f"  ✓ IDAT probe count matches {array_type}")
                    self.detected_type = array_type
                    self.confidence = confidence
                    self.detection_method = "idat_probe_count"
                    self.metadata = {
                        "idat_file": idat_file.name,
                        "total_probes": len(probe_addresses)
                    }
                    return array_type, confidence, self.metadata

        except Exception as e:
            logger.warning(f"  Error reading IDAT file: {e}")

        return self.ARRAY_TYPE_UNKNOWN, 0.0, {}

    def get_control_addresses_key(self, array_type: Optional[str] = None) -> str:
        """
        Get the correct control addresses key for epic_control_definitions.json

        Args:
            array_type: Optional override, uses self.detected_type if None

        Returns:
            Key name for control addresses ("epic_control_addresses" or "gsa_control_addresses")
        """
        atype = array_type or self.detected_type

        if atype in [self.ARRAY_TYPE_GSA_24V3, self.ARRAY_TYPE_NOVOSCREEN]:
            return "gsa_control_addresses"
        elif atype in [self.ARRAY_TYPE_EPIC_V1, self.ARRAY_TYPE_EPIC_V2, self.ARRAY_TYPE_450K]:
            return "epic_control_addresses"
        else:
            # Default to both (load all controls)
            return "all_control_addresses"

    def get_array_info(self) -> Dict:
        """Get complete array detection information."""
        return {
            "array_type": self.detected_type,
            "confidence": self.confidence,
            "detection_method": self.detection_method,
            "metadata": self.metadata,
            "control_addresses_key": self.get_control_addresses_key()
        }

    def save_detection_result(self, output_path: Path):
        """Save array type detection result to JSON."""
        info = self.get_array_info()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(info, f, indent=2)

        logger.info(f"Array type detection saved to {output_path}")

    @staticmethod
    def load_detection_result(json_path: Path) -> Optional['ArrayTypeDetector']:
        """Load previously saved array type detection."""
        if not json_path.exists():
            return None

        try:
            with open(json_path, 'r') as f:
                info = json.load(f)

            detector = ArrayTypeDetector()
            detector.detected_type = info.get('array_type', detector.ARRAY_TYPE_UNKNOWN)
            detector.confidence = info.get('confidence', 0.0)
            detector.detection_method = info.get('detection_method')
            detector.metadata = info.get('metadata', {})

            return detector
        except Exception as e:
            logger.warning(f"Could not load detection result from {json_path}: {e}")
            return None


def detect_array_type_auto(manifest_path: Optional[Path] = None,
                           idat_dir: Optional[Path] = None) -> Tuple[str, float, Dict]:
    """
    Convenience function for automatic array type detection.

    Args:
        manifest_path: Path to manifest file (optional)
        idat_dir: Path to IDAT directory (optional)

    Returns:
        Tuple of (array_type, confidence, metadata)
    """
    detector = ArrayTypeDetector()

    # Try manifest first (highest confidence)
    if manifest_path and manifest_path.exists():
        array_type, confidence, metadata = detector.detect_from_manifest(manifest_path)
        if confidence > 0.7:
            return array_type, confidence, metadata

    # Try IDAT files
    if idat_dir and idat_dir.exists():
        array_type, confidence, metadata = detector.detect_from_idat(idat_dir)
        if confidence > 0.5:
            return array_type, confidence, metadata

    return detector.ARRAY_TYPE_UNKNOWN, 0.0, {}


if __name__ == "__main__":
    # Test the detector
    import sys

    logging.basicConfig(level=logging.INFO, format='%(message)s')

    if len(sys.argv) > 1:
        test_path = Path(sys.argv[1])

        detector = ArrayTypeDetector()

        if test_path.is_dir():
            array_type, conf, meta = detector.detect_from_idat(test_path)
        else:
            array_type, conf, meta = detector.detect_from_manifest(test_path)

        print(f"\n{'='*60}")
        print(f"Array Type: {array_type}")
        print(f"Confidence: {conf:.1%}")
        print(f"Method: {detector.detection_method}")
        print(f"Metadata: {meta}")
        print(f"Control Key: {detector.get_control_addresses_key()}")
        print(f"{'='*60}")
    else:
        print("Usage: python array_type_detector.py <manifest_file_or_idat_dir>")
