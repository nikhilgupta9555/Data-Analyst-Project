#!/usr/bin/env python
"""End-to-end dynamic pipeline runner for Sales Performance Dashboard.

Examples:
    python run_pipeline.py
    python run_pipeline.py --seed 99 --orders 3000
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent


def run_step(cmd: list[str], label: str) -> None:
    print(f"\n=== {label} ===")
    result = subprocess.run(cmd, cwd=PROJECT_ROOT, check=False)
    if result.returncode != 0:
        raise SystemExit(f"Step failed ({label}) with exit code {result.returncode}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full Sales Performance Dashboard pipeline.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for synthetic data (default: 42)")
    parser.add_argument("--orders", type=int, default=2000, help="Number of sales transactions (default: 2000)")
    parser.add_argument("--skip-generate", action="store_true", help="Skip data generation and clean existing data/raw/ CSVs")
    args = parser.parse_args()

    py = sys.executable
    if not args.skip_generate:
        run_step(
            [py, "src/01_generate_data.py", "--seed", str(args.seed), "--orders", str(args.orders)],
            "Step 1: Generate Raw Data",
        )
    run_step([py, "src/02_clean_data.py"], "Step 2: Clean Data & Emit Audit Log")
    run_step([py, "src/build_data_dictionary.py"], "Step 3: Build Excel Data Dictionary")
    run_step([py, "src/03_load_sql.py"], "Step 4: Build SQLite Warehouse & Run 7 SQL Queries")
    run_step([py, "src/04_analysis_charts.py"], "Step 5: Compute KPIs & Export 4 PNG Charts")
    run_step([py, "tests/test_pipeline.py"], "Step 6: Run Automated Verification Tests")
    print("\nPipeline completed cleanly.")


if __name__ == "__main__":
    main()
