#!/usr/bin/env python3
"""
Quick check for current step in running containers
"""
import subprocess
import re
from datetime import datetime

containers = ['upbeat_shannon', 'zen_zhukovsky', 'elated_lewin', 'hardcore_brattain']

print("=" * 70)
print(f"STEP STATUS CHECK - {datetime.now().strftime('%H:%M:%S')}")
print("=" * 70)

for container in containers:
    try:
        # Get last 50 lines quickly
        result = subprocess.run(
            ['docker', 'logs', container, '--tail', '50'],
            capture_output=True,
            text=True,
            timeout=5
        )

        lines = (result.stdout + result.stderr).split('\n')

        # Find latest STEP mention
        current_step = "Unknown"
        for line in reversed(lines):
            if match := re.search(r'STEP (\d+)/25', line):
                current_step = f"Step {match.group(1)}/25"
                break
            elif match := re.search(r'\[STEP(\d+)\]', line):
                current_step = f"Step {match.group(1)}"
                break

        # Check for Step 23 specifically
        step23_found = any('23' in line and ('Hidden' in line or 'STEP 23' in line.upper())
                          for line in lines[-20:])

        marker = " ⭐ STEP 23!" if step23_found else ""
        print(f"{container:20} : {current_step}{marker}")

        if step23_found:
            print("\n  Last 10 lines:")
            for line in lines[-10:]:
                if line.strip():
                    print(f"    {line}")
            print()

    except Exception as e:
        print(f"{container:20} : Error - {e}")

print("=" * 70)
