#!/usr/bin/env python3
"""
Simple IDAT probe count checker using struct to read binary format
"""
import struct
from pathlib import Path

def read_idat_probes_simple(idat_file):
    """Read probe addresses from IDAT file."""
    with open(idat_file, 'rb') as f:
        # Read header
        header = f.read(4)
        if header != b'IDAT':
            print(f"Not a valid IDAT: {header}")
            return []

        # Version (int32)
        version = struct.unpack('<i', f.read(4))[0]
        print(f"IDAT Version: {version}")

        # Number of fields (int32)
        n_fields = struct.unpack('<i', f.read(4))[0]
        print(f"Number of fields: {n_fields}")

        # Read field directory
        fields = {}
        for i in range(n_fields):
            field_code = struct.unpack('<H', f.read(2))[0]
            byte_offset = struct.unpack('<Q', f.read(8))[0]
            fields[field_code] = byte_offset

        print(f"Fields found: {sorted(fields.keys())}")

        # Field 102 = nSNPsRead (number of probes)
        # Field 1000 = Illumina IDs array
        if 102 in fields:
            f.seek(fields[102])
            n_probes = struct.unpack('<i', f.read(4))[0]
            print(f"\nNumber of probes (field 102): {n_probes:,}")
            return n_probes

        return 0

# Check IDAT file
idat_file = Path('C:/Users/ErwinSchimak/Desktop/idat/idat_1/208638430166_R01C01_Grn.idat')

if not idat_file.exists():
    print(f"ERROR: File not found: {idat_file}")
else:
    print(f"Analyzing: {idat_file.name}")
    print("=" * 70)
    n_probes = read_idat_probes_simple(idat_file)

    print("\n" + "=" * 70)
    print("MANIFEST COMPARISON:")
    print("=" * 70)
    print(f"IDAT Total Probes:        {n_probes:>10,}")
    print(f"Manifest SNPs:            {654027:>10,}")
    print(f"Manifest Controls:        {23:>10,}")
    print(f"---" + "-" * 67)
    print(f"Total Documented:         {654050:>10,}")
    print(f"HIDDEN/Undocumented:      {n_probes - 654050:>10,}")
    print("=" * 70)

    hidden = n_probes - 654050
    print(f"\n{'✓' if hidden > 0 else '✗'} Tatsächliche Anzahl versteckter Probes: {hidden:,}")
    if hidden != 86430:
        print(f"\n⚠ WARNUNG: Die dokumentierten ~86,430 versteckten Kontrollen")
        print(f"  stimmen NICHT mit den tatsächlichen {hidden:,} überein!")
