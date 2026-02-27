#!/usr/bin/env python3
"""
Check actual number of probes in IDAT files vs manifest
"""
import struct
from pathlib import Path
import sys

def read_idat_probe_count(idat_file):
    """Read the number of probes directly from IDAT file."""
    try:
        with open(idat_file, 'rb') as f:
            # IDAT file format: header "IDAT" + version + num_fields
            header = f.read(4)
            if header != b'IDAT':
                print(f"ERROR: Not a valid IDAT file: {idat_file}")
                return None

            # Read version (4 bytes)
            version = struct.unpack('<I', f.read(4))[0]

            # Read number of fields (4 bytes)
            num_fields = struct.unpack('<I', f.read(4))[0]

            # Skip through fields to find probe count
            for _ in range(num_fields):
                field_code = struct.unpack('<H', f.read(2))[0]
                offset = struct.unpack('<Q', f.read(8))[0]  # 8-byte offset

                # Field code 102 = number of probes
                if field_code == 102:
                    current_pos = f.tell()
                    f.seek(offset)
                    num_probes = struct.unpack('<I', f.read(4))[0]
                    f.seek(current_pos)
                    return num_probes

            return None
    except Exception as e:
        print(f"ERROR reading {idat_file}: {e}")
        return None

# Read manifest
manifest_file = Path('illumina_manifests/GSA-24v3-0_A1.csv')
if not manifest_file.exists():
    manifest_file = Path('C:/Users/ErwinSchimak/OneDrive - Novogenia GmbH (1)/genome_studio_docker/illumina_manifests/GSA-24v3-0_A1.csv')

if not manifest_file.exists():
    print("ERROR: GSA manifest not found!")
    sys.exit(1)

print(f"Analyzing manifest: {manifest_file.name}")
print("=" * 70)

manifest_addresses = set()
control_addresses = set()
manifest_snps = 0

with open(manifest_file, 'r', encoding='utf-8', errors='ignore') as f:
    in_assay = False
    in_controls = False

    for line in f:
        if '[Assay]' in line or line.startswith('IlmnID,Name'):
            in_assay = True
            continue
        if '[Controls]' in line:
            in_controls = True
            in_assay = False
            continue

        if in_assay and line.strip() and not line.startswith('['):
            manifest_snps += 1
            parts = line.strip().split(',')
            if len(parts) > 4:
                try:
                    # AddressA_ID
                    addr_a = parts[4].strip()
                    if addr_a and addr_a.isdigit():
                        manifest_addresses.add(int(addr_a))
                    # AddressB_ID (if exists)
                    if len(parts) > 5:
                        addr_b = parts[5].strip()
                        if addr_b and addr_b.isdigit():
                            manifest_addresses.add(int(addr_b))
                except:
                    pass

        if in_controls and line.strip() and not line.startswith('['):
            addr = line.split(':')[0].strip()
            if addr.isdigit():
                control_addresses.add(int(addr))

print(f"Manifest SNPs: {manifest_snps:,}")
print(f"Manifest unique probe addresses: {len(manifest_addresses):,}")
print(f"Documented control probes: {len(control_addresses)}")
print(f"Total documented probes: {len(manifest_addresses) + len(control_addresses):,}")
print()

# Check IDAT files
idat_dir = Path('C:/Users/ErwinSchimak/Desktop/idat/idat_1')
if not idat_dir.exists():
    idat_dir = Path('temp/filtered_idats_chip1')

idat_files = list(idat_dir.glob('*_Grn.idat'))
if not idat_files:
    print("ERROR: No IDAT files found!")
    sys.exit(1)

print(f"Analyzing IDAT: {idat_files[0].name}")
print("=" * 70)

num_probes = read_idat_probe_count(idat_files[0])
if num_probes:
    print(f"Total probes in IDAT file: {num_probes:,}")
    print()

    documented = len(manifest_addresses) + len(control_addresses)
    hidden = num_probes - documented

    print("=" * 70)
    print(f"DOCUMENTED probes (Manifest + Controls): {documented:,}")
    print(f"HIDDEN/UNDOCUMENTED probes: {hidden:,}")
    print(f"Hidden percentage: {hidden/num_probes*100:.1f}%")
    print("=" * 70)

    if hidden > 0:
        print(f"\n✓ Es gibt tatsächlich {hidden:,} versteckte Probes")
        print(f"  Dies sind Probes die physisch auf dem Chip sind,")
        print(f"  aber NICHT im offiziellen Manifest dokumentiert sind.")
    else:
        print("\n✗ KEINE versteckten Probes gefunden!")
        print("  Alle Probes im IDAT sind im Manifest dokumentiert.")
