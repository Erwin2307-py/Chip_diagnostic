#!/usr/bin/env python3
"""
Multi-Chip Analysis Orchestrator
Runs analysis on multiple chips with different memory strategies
"""
import sys
import subprocess
import os
from pathlib import Path
from chip_detector import ChipDetector

def run_chip_analysis(chip_name, chip_info):
    """Run analysis for a single chip"""
    print(f"\n{'='*70}")
    print(f"Starting analysis for {chip_name}: {chip_info['serial']}")
    print(f"{'='*70}")

    idat_dir = chip_info['idat_dir']

    # Run docker container for this chip
    cmd = [
        'docker', 'run', '-it', '--rm',
        '--name', f'novoscreen-{chip_name}',
        '-e', 'NOVO_API_KEY=NovoScreen2024!',
        '-v', f"{idat_dir}:/data/idats",
        '-v', f"{os.getcwd()}/output_idat:/data/output",
        '-v', f"{os.getcwd()}/ManifestFile:/data/manifest",
        '-v', f"{os.getcwd()}/temp:/data/temp",
        '-v', f"{os.getcwd()}/manifests:/data/illumina_manifest",
        'genome-studio-complete'
    ]

    result = subprocess.run(cmd)

    if result.returncode == 0:
        print(f"\n✓ {chip_name} completed successfully!")
    else:
        print(f"\n⚠ {chip_name} completed with warnings (exit code {result.returncode})")

    return result.returncode

def run_parallel(chips):
    """Run all chips in parallel (HIGH MEMORY: 16+ GB)"""
    print("\n" + "="*70)
    print("PARALLEL MODE - Starting all chips simultaneously")
    print("WARNING: Requires 16+ GB Docker RAM!")
    print("="*70)

    processes = []
    for chip_name, chip_info in chips.items():
        idat_dir = chip_info['idat_dir']

        cmd = [
            'docker', 'run', '-d', '--rm',
            '--name', f'novoscreen-{chip_name}',
            '-e', 'NOVO_API_KEY=NovoScreen2024!',
            '-v', f"{idat_dir}:/data/idats",
            '-v', f"{os.getcwd()}/output_idat:/data/output",
            '-v', f"{os.getcwd()}/ManifestFile:/data/manifest",
            '-v', f"{os.getcwd()}/temp:/data/temp",
            '-v', f"{os.getcwd()}/manifests:/data/illumina_manifest",
            'genome-studio-complete'
        ]

        print(f"Launching {chip_name}...")
        subprocess.run(cmd)

    # Wait for all to complete
    print("\nWaiting for all chips to complete...")
    for chip_name in chips.keys():
        subprocess.run(['docker', 'wait', f'novoscreen-{chip_name}'])

    print("\n✓ All chips completed!")

def run_paired(chips):
    """Run 2 chips at a time (MEDIUM MEMORY: 12 GB)"""
    print("\n" + "="*70)
    print("PAIRED MODE - Running 2 chips at a time")
    print("Requires 12 GB Docker RAM")
    print("="*70)

    chip_list = list(chips.items())

    for i in range(0, len(chip_list), 2):
        pair = chip_list[i:i+2]

        print(f"\nStarting pair {i//2 + 1}...")
        processes = []

        for chip_name, chip_info in pair:
            idat_dir = chip_info['idat_dir']

            cmd = [
                'docker', 'run', '-d', '--rm',
                '--name', f'novoscreen-{chip_name}',
                '-e', 'NOVO_API_KEY=NovoScreen2024!',
                '-v', f"{idat_dir}:/data/idats",
                '-v', f"{os.getcwd()}/output_idat:/data/output",
                '-v', f"{os.getcwd()}/ManifestFile:/data/manifest",
                '-v', f"{os.getcwd()}/temp:/data/temp",
                '-v', f"{os.getcwd()}/manifests:/data/illumina_manifest",
                'genome-studio-complete'
            ]

            print(f"  Launching {chip_name}...")
            subprocess.run(cmd)

        # Wait for this pair to complete
        for chip_name, _ in pair:
            subprocess.run(['docker', 'wait', f'novoscreen-{chip_name}'])

        print(f"✓ Pair {i//2 + 1} completed!")

    print("\n✓ All chips completed!")

def run_sequential(chips):
    """Run chips one after another (LOW MEMORY: 8 GB) - SAFEST & DEFAULT"""
    print("\n" + "="*70)
    print("SEQUENTIAL MODE - Running chips one by one")
    print("Requires only 8 GB Docker RAM - SAFEST OPTION")
    print("="*70)

    results = {}
    for chip_name, chip_info in chips.items():
        returncode = run_chip_analysis(chip_name, chip_info)
        results[chip_name] = returncode

    # Summary
    print("\n" + "="*70)
    print("FINAL SUMMARY")
    print("="*70)
    for chip_name, returncode in results.items():
        status = "✓ SUCCESS" if returncode == 0 else f"⚠ WARNINGS (code {returncode})"
        print(f"{chip_name}: {status}")

    print("\n✓ All chips completed!")

def detect_memory_and_choose():
    """Auto-detect Docker memory and choose appropriate mode"""
    try:
        result = subprocess.run(
            ['docker', 'system', 'info'],
            capture_output=True,
            text=True
        )

        # Parse memory from output
        for line in result.stdout.split('\n'):
            if 'Total Memory' in line:
                memory_str = line.split(':')[1].strip()
                memory_gb = float(memory_str.replace('GiB', '').strip())

                print(f"\nDetected Docker Memory: {memory_gb:.1f} GB")

                if memory_gb >= 16:
                    print("→ Using PARALLEL mode (sufficient memory)")
                    return 'parallel'
                elif memory_gb >= 12:
                    print("→ Using PAIRED mode (moderate memory)")
                    return 'paired'
                else:
                    print("→ Using SEQUENTIAL mode (limited memory)")
                    return 'sequential'
    except:
        pass

    # Fallback to sequential (safest)
    print("\n⚠ Could not detect Docker memory")
    print("→ Using SEQUENTIAL mode (safest option)")
    return 'sequential'

def main():
    if len(sys.argv) < 2:
        mode = detect_memory_and_choose()
    else:
        mode = sys.argv[1].lower()

    # Detect chips
    print("\nDetecting chips...")
    detector = ChipDetector()

    # Check current directory for IDAT structure
    cwd = Path.cwd()

    # Try to find IDAT directories
    possible_roots = [
        cwd,
        cwd / "208491470155",
        cwd / "idats",
    ]

    chips = None
    for root in possible_roots:
        if root.exists():
            try:
                chips = detector.detect_chips(str(root))
                if chips:
                    break
            except:
                continue

    if not chips:
        print("\n⚠ ERROR: No chips detected!")
        print("Please ensure IDAT files are in the current directory or subdirectories.")
        sys.exit(1)

    print(f"\nDetected {len(chips)} chip(s):")
    for chip_name, chip_info in chips.items():
        print(f"  {chip_name}: {chip_info['serial']} ({len(chip_info['samples'])} samples)")

    # Run analysis based on mode
    if mode == 'parallel':
        run_parallel(chips)
    elif mode == 'paired':
        run_paired(chips)
    elif mode == 'sequential':
        run_sequential(chips)
    else:
        print(f"\n⚠ Unknown mode: {mode}")
        print("Valid modes: parallel, paired, sequential")
        sys.exit(1)

if __name__ == "__main__":
    main()
