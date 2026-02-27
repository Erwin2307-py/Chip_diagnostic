#!/usr/bin/env python3
"""
Monitor Docker containers and alert when Step 23 (Hidden Controls) is reached
"""
import subprocess
import time
import sys
from datetime import datetime

def get_container_status():
    """Get current step from all running containers."""
    try:
        result = subprocess.run(
            ['docker', 'ps', '--format', '{{.Names}}'],
            capture_output=True,
            text=True,
            timeout=10
        )
        containers = result.stdout.strip().split('\n')
        containers = [c for c in containers if c]  # Remove empty

        statuses = {}
        for container in containers:
            # Get last 30 lines from container logs
            log_result = subprocess.run(
                ['docker', 'logs', container, '--tail', '30'],
                capture_output=True,
                text=True,
                timeout=10
            )

            # Find current step
            lines = (log_result.stdout + log_result.stderr).split('\n')
            current_step = None
            step23_found = False

            for line in reversed(lines):
                # Look for STEP indicators
                if 'STEP 23' in line.upper() or 'STEP23' in line.upper():
                    step23_found = True
                    current_step = 23
                    break
                elif '[STEP' in line:
                    try:
                        # Extract step number from [STEP2], [STEP3], etc.
                        step_str = line.split('[STEP')[1].split(']')[0]
                        current_step = int(step_str.strip())
                        break
                    except:
                        pass
                elif 'Step ' in line or 'STEP ' in line:
                    try:
                        # Try to extract step number
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if part.upper() in ['STEP', 'Step']:
                                if i + 1 < len(parts):
                                    current_step = int(parts[i + 1].replace(':', ''))
                                    break
                    except:
                        pass

            statuses[container] = {
                'step': current_step,
                'step23_reached': step23_found
            }

        return statuses, containers
    except Exception as e:
        print(f"Error: {e}")
        return {}, []

def main():
    print("=" * 70)
    print("MONITORING FOR STEP 23 (Hidden Controls Extraction)")
    print("=" * 70)
    print()

    step23_containers = []
    check_count = 0

    while True:
        check_count += 1
        now = datetime.now().strftime("%H:%M:%S")

        statuses, containers = get_container_status()

        if not containers:
            print(f"[{now}] No containers running. Exiting.")
            break

        # Check for Step 23
        newly_reached = []
        for container, status in statuses.items():
            if status['step23_reached'] and container not in step23_containers:
                newly_reached.append(container)
                step23_containers.append(container)

        # Print status every 10 checks (~ every 30 seconds)
        if check_count % 10 == 1 or newly_reached:
            print(f"[{now}] Status check #{check_count}")
            for container, status in statuses.items():
                step_info = f"Step {status['step']}" if status['step'] else "Unknown"
                marker = " ★ STEP 23 REACHED!" if status['step23_reached'] else ""
                print(f"  {container}: {step_info}{marker}")
            print()

        # Alert if Step 23 reached
        if newly_reached:
            print("=" * 70)
            print("🎯 STEP 23 REACHED!")
            print("=" * 70)
            for container in newly_reached:
                print(f"Container: {container}")
                print()
                print("Fetching Hidden Controls details...")

                # Get detailed logs for Step 23
                log_result = subprocess.run(
                    ['docker', 'logs', container, '--tail', '100'],
                    capture_output=True,
                    text=True,
                    timeout=10
                )

                lines = (log_result.stdout + log_result.stderr).split('\n')
                in_step23 = False
                for line in lines:
                    if 'STEP 23' in line.upper() or 'Hidden' in line:
                        in_step23 = True
                    if in_step23:
                        print(line)
                        if 'Hidden control probes:' in line or 'hidden probes' in line.lower():
                            # Try to extract the number
                            try:
                                import re
                                numbers = re.findall(r'[\d,]+', line)
                                if numbers:
                                    count = numbers[0].replace(',', '')
                                    print()
                                    print("=" * 70)
                                    print(f"🔍 HIDDEN CONTROLS FOUND: {numbers[0]}")
                                    print("=" * 70)
                            except:
                                pass
                print()

        # If all containers reached Step 23, we're done
        if len(step23_containers) == len(containers):
            print("=" * 70)
            print("✓ All containers have completed Step 23!")
            print("=" * 70)
            break

        # Wait 3 seconds before next check
        time.sleep(3)

    print("\nMonitoring complete.")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped by user.")
        sys.exit(0)
