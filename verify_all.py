"""Run each independent DSA project in its own working directory."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECTS = (
    "01_Graphs_Urban_Transit",
    "02_Trees_Inventory_System",
    "03_Hash_Tables_Claims",
    "04_Tries_Digital_Library",
    "05_DSU_Telecom_Network",
    "06_Queues_Airport_Operations",
    "07_Arrays_Retail_Analytics",
    "08_Stacks_Financial_Engine",
    "09_Linked_Lists_Logistics",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demos", action="store_true", help="also execute each main.py")
    parser.add_argument("--benchmarks", action="store_true", help="also execute each benchmark.py")
    args = parser.parse_args()

    commands = [[sys.executable, "-m", "unittest", "discover", "-v"]]
    if args.demos:
        commands.append([sys.executable, "main.py"])
    if args.benchmarks:
        commands.append([sys.executable, "benchmark.py"])

    failures: list[str] = []
    for project in PROJECTS:
        location = ROOT / project
        print(f"\n===== {project} =====", flush=True)
        for command in commands:
            print(f"$ {' '.join(command)}", flush=True)
            try:
                subprocess.run(command, cwd=location, check=True)
            except (OSError, subprocess.CalledProcessError) as exc:
                failures.append(f"{project}: {' '.join(command[1:])} ({exc})")
    if failures:
        print("\nFailed checks:", *failures, sep="\n", file=sys.stderr)
        return 1
    print(f"\nAll checks passed in {len(PROJECTS)} projects.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
