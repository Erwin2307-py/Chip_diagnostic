#!/usr/bin/env python3
"""
Check for hidden control probes in GSA IDAT files
"""
from mepylome import IdatParser
from pathlib import Path
import sys

# Load GSA manifest addresses
manifest_file = Path('/data/illumina_manifests/GSA-24v3-0_A1.csv')
if not manifest_file.exists():
    manifest_file = Path('illumina_manifests/GSA-24v3-0_A1.csv')
if not manifest_file.exists():
    print("ERROR: GSA manifest not found!")
    sys.exit(1)

manifest_addresses = set()
control_addresses = set()

with open(manifest_file, 'r', encoding='utf-8', errors='ignore') as f:
    in_data = False
    in_controls = False
    for line in f:
        if '[Assay]' in line or line.startswith('IlmnID,Name'):
            in_data = True
            continue
        if '[Controls]' in line:
            in_controls = True
            in_data = False
            continue

        if in_data and line.strip() and not line.startswith('['):
            parts = line.strip().split(',')
            if len(parts) > 4:
                try:
                    addr_a = parts[4]
                    if addr_a and addr_a.isdigit():
                        manifest_addresses.add(int(addr_a))
                except:
                    pass

        if in_controls and line.strip():
            addr = line.split(':')[0]
            if addr.isdigit():
                control_addresses.add(int(addr))

print(f'Manifest SNP addresses: {len(manifest_addresses):,}')
print(f'Manifest control addresses: {len(control_addresses)}')
print(f'Documented controls: {sorted(control_addresses)}')
print()

# Check IDAT for additional probes
idat_dir = Path('/data/idats')
if not idat_dir.exists():
    idat_dir = Path('temp/filtered_idats_chip1')

idat_files = list(idat_dir.glob('*_Grn.idat'))
if not idat_files:
    print("ERROR: No IDAT files found!")
    sys.exit(1)

idat_file = idat_files[0]
print(f'Analyzing IDAT: {idat_file.name}')

idat = IdatParser(str(idat_file))
idat_addresses = set(idat.illumina_ids)

print(f'IDAT total addresses: {len(idat_addresses):,}')

# Find addresses in IDAT but not in manifest
hidden_addresses = idat_addresses - manifest_addresses - control_addresses

print()
print('=' * 70)
print(f'HIDDEN ADDRESSES (nicht im Manifest): {len(hidden_addresses):,}')
print('=' * 70)

if len(hidden_addresses) > 0:
    print(f'\nERSTE 100 Hidden Control Addresses:')
    for i, addr in enumerate(sorted(hidden_addresses)[:100]):
        print(f'  {i+1}. {addr}')

    print(f'\n... und {len(hidden_addresses) - 100} weitere' if len(hidden_addresses) > 100 else '')
else:
    print('KEINE hidden addresses gefunden - alle Probes sind im Manifest dokumentiert!')
