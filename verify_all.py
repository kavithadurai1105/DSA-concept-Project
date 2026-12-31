"""Run and validate each independent project from the repository root."""

from __future__ import annotations

import argparse
import re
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
REQUIRED_FILES = ("README.md", "main.py", "test_project.py", "benchmark.py")
TEST_COUNT = re.compile(r"^Ran (\d+) tests? in ", flags=re.MULTILINE)


def run_project(
    project: str, commands: list[tuple[str, list[str]]], timeout: float
) -> tuple[int, list[str]]:
    """Return the verified test count and failures for one project."""
    location = ROOT / project
    missing = [name for name in REQUIRED_FILES if not (location / name).is_file()]
    if missing:
        return 0, [f"{project}: missing {', '.join(missing)}"]

    test_count = 0
    failures = []
    print(f"\n===== {project} =====", flush=True)
    for check, command in commands:
        print(f"$ python {' '.join(command)}", flush=True)
        try:
            completed = subprocess.run(
                [sys.executable, *command],
                cwd=location,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            failures.append(f"{project}: {check} ({error})")
            continue

        print(completed.stdout, end="", flush=True)
        if completed.returncode:
            failures.append(f"{project}: {check} exited {completed.returncode}")
        elif check == "tests":
            match = TEST_COUNT.search(completed.stdout)
            if not match or int(match.group(1)) == 0:
                failures.append(f"{project}: no tests executed")
            else:
                test_count = int(match.group(1))
    return test_count, failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--demos", action="store_true", help="also execute each main.py"
    )
    parser.add_argument(
        "--benchmarks", action="store_true", help="also execute each benchmark.py"
    )
    parser.add_argument(
        "--timeout", type=float, default=300, help="seconds allowed per check"
    )
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    commands = [("tests", ["-m", "unittest", "discover", "-v"])]
    if args.demos:
        commands.append(("demo", ["main.py"]))
    if args.benchmarks:
        commands.append(("benchmark", ["benchmark.py"]))

    failures: list[str] = []
    total = 0
    for project in PROJECTS:
        count, errors = run_project(project, commands, args.timeout)
        total += count
        failures.extend(errors)

    if failures:
        print("\nFailed checks:", *failures, sep="\n", file=sys.stderr)
        return 1
    print(f"\nAll checks passed in {len(PROJECTS)} projects. {total} tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
