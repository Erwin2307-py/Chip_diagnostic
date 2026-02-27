#!/usr/bin/env python3
"""
Verify actual probe counts: IDAT vs Manifests
"""
from pathlib import Path

# Count NovoScreen Manifest entries
novoscreen_manifest = Path('ManifestFile/NovoScreen01_20032937X376089_A2.csv')

print("=" * 70)
print("MANIFEST ANALYSIS")
print("=" * 70)

if novoscreen_manifest.exists():
    with open(novoscreen_manifest, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()
        total_lines = len(lines)

        # Find [Assay] section
        in_assay = False
        assay_count = 0
        unique_addresses = set()

        for line in lines:
            if '[Assay]' in line or line.startswith('IlmnID,Name'):
                in_assay = True
                continue
            if in_assay and line.strip() and not line.startswith('['):
                assay_count += 1
                parts = line.split(',')
                if len(parts) > 4:
                    # AddressA_ID
                    addr_a = parts[4].strip()
                    if addr_a and addr_a.isdigit():
                        unique_addresses.add(int(addr_a))
                    # AddressB_ID
                    if len(parts) > 6:
                        addr_b = parts[6].strip()
                        if addr_b and addr_b.isdigit():
                            unique_addresses.add(int(addr_b))

        print(f"\nNovoScreen Manifest (NovoScreen01_20032937X376089_A2.csv):")
        print(f"  Total file lines: {total_lines:,}")
        print(f"  SNP entries in [Assay]: {assay_count:,}")
        print(f"  Unique probe addresses: {len(unique_addresses):,}")
        print(f"  Header says 'Loci Count': 712,638")

# Count Standard GSA Manifest
gsa_manifest = Path('illumina_manifests/GSA-24v3-0_A1.csv')
if gsa_manifest.exists():
    with open(gsa_manifest, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()

        in_assay = False
        gsa_assay_count = 0
        gsa_addresses = set()

        for line in lines:
            if '[Assay]' in line or line.startswith('IlmnID,Name'):
                in_assay = True
                continue
            if '[Controls]' in line:
                break
            if in_assay and line.strip() and not line.startswith('['):
                gsa_assay_count += 1
                parts = line.split(',')
                if len(parts) > 4:
                    addr_a = parts[4].strip()
                    if addr_a and addr_a.isdigit():
                        gsa_addresses.add(int(addr_a))

        print(f"\nStandard GSA Manifest (GSA-24v3-0_A1.csv):")
        print(f"  SNP entries: {gsa_assay_count:,}")
        print(f"  Unique probe addresses: {len(gsa_addresses):,}")
        print(f"  + 23 documented controls = {len(gsa_addresses) + 23:,} total")

print("\n" + "=" * 70)
print("IDAT FILE ANALYSIS (needs mepylome)")
print("=" * 70)

try:
    from mepylome import IdatParser

    idat_path = Path('C:/Users/ErwinSchimak/Desktop/idat/idat_1/208638430166_R01C01_Grn.idat')
    if idat_path.exists():
        print(f"\nAnalyzing: {idat_path.name}")
        idat = IdatParser(str(idat_path))
        idat_addresses = set(idat.illumina_ids)

        print(f"  Total probes in IDAT: {len(idat_addresses):,}")

        print("\n" + "=" * 70)
        print("COMPARISON")
        print("=" * 70)
        print(f"\nPhysical IDAT probes:     {len(idat_addresses):,}")
        print(f"NovoScreen documented:    {len(unique_addresses):,}")
        print(f"Standard GSA documented:  {len(gsa_addresses) + 23:,}")
        print(f"\nHidden with NovoScreen:   {len(idat_addresses) - len(unique_addresses):,}")
        print(f"Hidden with Standard GSA: {len(idat_addresses) - len(gsa_addresses) - 23:,}")

        print("\n" + "=" * 70)
        print("ANALYSIS")
        print("=" * 70)

        if len(unique_addresses) > len(idat_addresses):
            print("\n⚠️  NovoScreen Manifest dokumentiert MEHR Probes als im IDAT!")
            print("    Das bedeutet: Manifest enthält theoretische/nicht-gemessene Probes")
            print(f"    Differenz: {len(unique_addresses) - len(idat_addresses):,} Probes")

        # Check overlap
        idat_not_in_novoscreen = idat_addresses - unique_addresses
        novoscreen_not_in_idat = unique_addresses - idat_addresses

        print(f"\nProbes im IDAT, aber NICHT im NovoScreen: {len(idat_not_in_novoscreen):,}")
        print(f"Probes im NovoScreen, aber NICHT im IDAT: {len(novoscreen_not_in_idat):,}")

        if len(idat_not_in_novoscreen) > 0:
            print(f"\n✓ Es gibt {len(idat_not_in_novoscreen):,} ECHTE 'hidden controls'")
            print("  Diese sind manifest-unabhängig und immer vorhanden!")
    else:
        print(f"IDAT file not found: {idat_path}")

except ImportError:
    print("\nmepylome nicht installiert - kann IDAT nicht lesen")
    print("Bitte mit 'pip install mepylome' installieren")

print("\n" + "=" * 70)
