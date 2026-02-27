#!/usr/bin/env python3
"""
STEP 1: Manifest Preprocessor
Reads large NovoScreen manifest in chunks and extracts SNP information to JSON
Supports both CSV and BPM (Illumina Binary Manifest) formats
"""
import logging
import sys
import json
from pathlib import Path
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [STEP1] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class ManifestPreprocessor:
    """Preprocess manifest and extract SNP information"""

    def __init__(self, manifest_file, output_file):
        self.manifest_file = Path(manifest_file)
        self.output_file = Path(output_file)

    def _process_bpm_file(self):
        """Process Illumina BPM (Binary Manifest) file using IlluminaBeadArrayFiles library"""
        logger.info("Detected BPM file format - using IlluminaBeadArrayFiles for parsing...")

        snp_lookup = {}

        try:
            # Try to use Illumina's official BeadArrayFiles library
            try:
                from IlluminaBeadArrayFiles import BeadPoolManifest
                logger.info("Using IlluminaBeadArrayFiles.BeadPoolManifest")
            except ImportError:
                # Fallback: try to import from local module or alternative name
                try:
                    from BeadArrayFiles import BeadPoolManifest
                    logger.info("Using BeadArrayFiles.BeadPoolManifest")
                except ImportError:
                    logger.error("IlluminaBeadArrayFiles not installed!")
                    logger.error("Install with: pip install IlluminaBeadArrayFiles")
                    logger.info("Trying fallback binary parsing...")
                    return self._process_bpm_file_fallback()

            # Load BPM manifest using Illumina's official parser
            logger.info(f"Loading BPM manifest: {self.manifest_file}")
            bpm = BeadPoolManifest(str(self.manifest_file))

            # Get probe information
            logger.info(f"Manifest name: {bpm.manifest_name}")
            logger.info(f"Number of loci: {bpm.num_loci}")

            snp_count = 0
            for i in range(bpm.num_loci):
                name = bpm.names[i] if i < len(bpm.names) else ''
                snp_val = bpm.snps[i] if i < len(bpm.snps) else ''
                chrom = bpm.chroms[i] if i < len(bpm.chroms) else ''
                map_info = bpm.map_infos[i] if i < len(bpm.map_infos) else 0
                address = bpm.addresses[i] if i < len(bpm.addresses) else 0

                # Check if this is a SNP probe (name starts with 'rs' or has [A/B] format)
                if name and (name.startswith('rs') or '[' in str(snp_val)):
                    snp_lookup[name] = {
                        'name': name,
                        'chr': str(chrom) if chrom else '',
                        'pos': int(map_info) if map_info else 0,
                        'snp': str(snp_val) if snp_val else '',
                        'address_a': int(address) if address else 0,
                        'address_b': None  # BPM typically only has one address per locus
                    }
                    snp_count += 1

            logger.info(f"Extracted {snp_count} SNP probes from BPM manifest")
            return snp_lookup

        except Exception as e:
            logger.error(f"Failed to parse BPM file with BeadPoolManifest: {e}")
            import traceback
            logger.error(traceback.format_exc())
            logger.info("Trying fallback binary parsing...")
            return self._process_bpm_file_fallback()

    def _process_bpm_file_fallback(self):
        """Fallback BPM parser using direct binary reading"""
        logger.info("Using fallback binary BPM parser...")

        snp_lookup = {}

        try:
            import struct

            with open(self.manifest_file, 'rb') as f:
                # Read and validate header
                header = f.read(3)
                if header != b'BPM':
                    logger.error(f"Invalid BPM header: {header}")
                    return None

                # Read version
                version = struct.unpack('<B', f.read(1))[0]
                logger.info(f"BPM version: {version}")

                if version < 3 or version > 5:
                    logger.warning(f"Unsupported BPM version {version}, attempting to parse anyway...")

                # Skip version-specific header bytes
                f.read(4)  # Skip additional header bytes

                # Read manifest name (null-terminated string)
                manifest_name = b''
                while True:
                    char = f.read(1)
                    if char == b'\x00' or char == b'':
                        break
                    manifest_name += char
                manifest_name = manifest_name.decode('utf-8', errors='replace')
                logger.info(f"Manifest name: {manifest_name}")

                # Read control config (null-terminated string)
                control_config = b''
                while True:
                    char = f.read(1)
                    if char == b'\x00' or char == b'':
                        break
                    control_config += char

                # Read number of loci
                num_loci = struct.unpack('<I', f.read(4))[0]
                logger.info(f"Number of loci: {num_loci}")

                # For large manifests, we'll read probe info
                # This is a simplified parser - real BPM files have complex structure
                logger.info("Parsing loci (this may take a while for large manifests)...")

                snp_count = 0
                # Note: Full BPM parsing requires understanding the complete binary format
                # This fallback provides basic info - for full support use IlluminaBeadArrayFiles

                logger.warning("Fallback parser has limited functionality.")
                logger.warning("For full BPM support, install: pip install IlluminaBeadArrayFiles")
                logger.info(f"Found {num_loci} total loci in manifest header")

            return snp_lookup if snp_lookup else None

        except Exception as e:
            logger.error(f"Fallback BPM parsing failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    def _detect_manifest_columns(self, header_line):
        """Detect which column names are present in the manifest"""
        columns = [col.strip() for col in header_line.split(',')]

        # Column mapping for different manifest formats
        # NovoScreen/GSA style: Chr, MapInfo, SNP
        # EPIC style: CHR, MAPINFO (no SNP column, uses Name for CpG probes)

        col_map = {
            'ilmnid': None,
            'name': None,
            'chr': None,
            'mapinfo': None,
            'snp': None,
            'address_a': None,
            'address_b': None
        }

        for col in columns:
            col_lower = col.lower()
            if col_lower == 'ilmnid':
                col_map['ilmnid'] = col
            elif col_lower == 'name':
                col_map['name'] = col
            elif col_lower == 'chr':
                col_map['chr'] = col
            elif col_lower == 'mapinfo':
                col_map['mapinfo'] = col
            elif col_lower == 'snp':
                col_map['snp'] = col
            elif col_lower == 'addressa_id':
                col_map['address_a'] = col
            elif col_lower == 'addressb_id':
                col_map['address_b'] = col

        return col_map

    def _process_csv_file(self):
        """Process CSV manifest file"""
        logger.info("Processing CSV manifest file...")

        snp_lookup = {}

        # Try different encodings
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']

        for encoding in encodings:
            try:
                logger.info(f"[1/3] Finding manifest header (encoding: {encoding})...")
                skip_rows = None
                header_line = None

                with open(self.manifest_file, 'r', encoding=encoding) as f:
                    for i, line in enumerate(f):
                        if line.startswith('IlmnID') or line.startswith('Name,'):
                            skip_rows = i
                            header_line = line
                            break
                        if i > 100:  # Don't search too far
                            break

                if skip_rows is None:
                    logger.warning(f"No header found with encoding {encoding}")
                    continue

                logger.info(f"Header found at row {skip_rows}")

                # Detect column names
                logger.info("[2/3] Detecting column names...")
                col_map = self._detect_manifest_columns(header_line)
                logger.info(f"Column mapping: {col_map}")

                # Determine which columns to use
                usecols = []
                if col_map['ilmnid']:
                    usecols.append(col_map['ilmnid'])
                if col_map['name']:
                    usecols.append(col_map['name'])
                if col_map['address_a']:
                    usecols.append(col_map['address_a'])
                if col_map['address_b']:
                    usecols.append(col_map['address_b'])
                if col_map['chr']:
                    usecols.append(col_map['chr'])
                if col_map['mapinfo']:
                    usecols.append(col_map['mapinfo'])
                if col_map['snp']:
                    usecols.append(col_map['snp'])

                # Check if we have minimum required columns
                if not col_map['ilmnid'] and not col_map['name']:
                    logger.warning(f"Missing required columns (IlmnID or Name) with encoding {encoding}")
                    continue

                if not col_map['address_a']:
                    logger.warning(f"Missing AddressA_ID column with encoding {encoding}")
                    continue

                logger.info(f"Using columns: {usecols}")

                # Build dtype dict
                dtype_dict = {}
                if col_map['chr']:
                    dtype_dict[col_map['chr']] = str
                if col_map['mapinfo']:
                    dtype_dict[col_map['mapinfo']] = 'Int64'

                # Load manifest in chunks
                logger.info("\n[3/3] Loading manifest in chunks (10,000 rows/chunk)...")
                chunk_num = 0
                total_rows = 0
                is_methylation_array = col_map['snp'] is None  # EPIC/450K don't have SNP column

                for chunk in pd.read_csv(
                    self.manifest_file,
                    skiprows=skip_rows,
                    usecols=usecols,
                    dtype=dtype_dict if dtype_dict else None,
                    chunksize=10000,
                    low_memory=True,
                    encoding=encoding,
                    on_bad_lines='skip'
                ):
                    chunk_num += 1
                    total_rows += len(chunk)

                    # Determine ID column
                    id_col = col_map['ilmnid'] if col_map['ilmnid'] else col_map['name']
                    name_col = col_map['name'] if col_map['name'] else col_map['ilmnid']
                    chr_col = col_map['chr']
                    mapinfo_col = col_map['mapinfo']
                    snp_col = col_map['snp']
                    addr_a_col = col_map['address_a']
                    addr_b_col = col_map['address_b']

                    if is_methylation_array:
                        # For EPIC/450K: include all CpG probes (cg*) and SNP probes (rs*)
                        # Filter out control probes
                        name_series = chunk[name_col].astype(str)
                        probe_mask = (
                            name_series.str.startswith('cg') |
                            name_series.str.startswith('ch') |
                            name_series.str.startswith('rs')
                        )
                        filtered_chunk = chunk[probe_mask]
                    else:
                        # For SNP arrays: filter by SNP column format [A/B]
                        snp_mask = chunk[snp_col].str.contains(r'\[.+/.+\]', na=False, regex=True)
                        filtered_chunk = chunk[snp_mask]

                    # Extract probe info
                    for _, row in filtered_chunk.iterrows():
                        addr_a = row.get(addr_a_col) if addr_a_col else None
                        addr_b = row.get(addr_b_col) if addr_b_col else None

                        if pd.notna(addr_a):
                            addr_a = int(addr_a)
                        else:
                            addr_a = None

                        if pd.notna(addr_b):
                            addr_b = int(addr_b)
                        else:
                            addr_b = None

                        chr_val = ''
                        if chr_col and chr_col in row.index:
                            chr_val = row[chr_col] if pd.notna(row[chr_col]) else ''

                        pos_val = 0
                        if mapinfo_col and mapinfo_col in row.index:
                            pos_val = int(row[mapinfo_col]) if pd.notna(row[mapinfo_col]) else 0

                        snp_val = ''
                        if snp_col and snp_col in row.index:
                            snp_val = row[snp_col] if pd.notna(row[snp_col]) else ''
                        elif is_methylation_array:
                            # For methylation arrays, use probe name as identifier
                            snp_val = str(row[name_col]) if pd.notna(row[name_col]) else ''

                        snp_lookup[row[id_col]] = {
                            'name': row[name_col] if name_col and name_col in row.index else row[id_col],
                            'chr': str(chr_val),
                            'pos': pos_val,
                            'snp': snp_val,
                            'address_a': addr_a,
                            'address_b': addr_b
                        }

                    probe_type = "probes" if is_methylation_array else "SNPs"
                    logger.info(f"Chunk {chunk_num}: {len(chunk)} rows, {len(filtered_chunk)} {probe_type} (Total: {len(snp_lookup):,} {probe_type})")

                logger.info(f"Total manifest rows processed: {total_rows:,}")
                return snp_lookup

            except UnicodeDecodeError:
                logger.warning(f"Encoding {encoding} failed, trying next...")
                continue
            except Exception as e:
                logger.warning(f"Error with encoding {encoding}: {e}")
                import traceback
                logger.warning(traceback.format_exc())
                continue

        logger.error("Could not read CSV file with any encoding!")
        return None

    def run(self):
        """Process manifest and save SNP lookup"""
        try:
            logger.info("="*70)
            logger.info("MANIFEST PREPROCESSOR - STEP 1")
            logger.info("="*70)
            logger.info(f"Input:  {self.manifest_file}")
            logger.info(f"Output: {self.output_file}")
            logger.info("")

            # Detect file type and process accordingly
            file_ext = self.manifest_file.suffix.lower()
            logger.info(f"File extension: {file_ext}")

            if file_ext == '.bpm':
                snp_lookup = self._process_bpm_file()
            elif file_ext in ['.csv', '.txt']:
                snp_lookup = self._process_csv_file()
            else:
                # Try to detect by reading first bytes
                logger.info("Unknown extension, detecting file type...")
                with open(self.manifest_file, 'rb') as f:
                    header = f.read(20)

                # BPM files have specific binary header
                if b'BPM' in header or header[0:4] == b'\x01\x00\x00\x00':
                    logger.info("Detected binary BPM format")
                    snp_lookup = self._process_bpm_file()
                else:
                    logger.info("Assuming CSV/text format")
                    snp_lookup = self._process_csv_file()

            if snp_lookup is None or len(snp_lookup) == 0:
                logger.error("No SNPs extracted from manifest!")
                return False

            # Save to JSON
            logger.info(f"\nSaving SNP lookup to {self.output_file}...")
            self.output_file.parent.mkdir(exist_ok=True, parents=True)

            with open(self.output_file, 'w', encoding='utf-8') as f:
                json.dump(snp_lookup, f, indent=2, ensure_ascii=False)

            logger.info("")
            logger.info("="*70)
            logger.info("STEP 1 COMPLETE")
            logger.info("="*70)
            logger.info(f"Total SNPs extracted: {len(snp_lookup):,}")
            logger.info(f"Output file size: {self.output_file.stat().st_size / (1024*1024):.1f} MB")
            logger.info("")

            return True

        except Exception as e:
            logger.error(f"Preprocessing failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Manifest Preprocessor')
    parser.add_argument('--manifest', required=True, help='Input manifest CSV')
    parser.add_argument('--output', required=True, help='Output JSON file')

    args = parser.parse_args()

    preprocessor = ManifestPreprocessor(
        manifest_file=args.manifest,
        output_file=args.output
    )

    success = preprocessor.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
